"""``SqlIdentityStore`` against the real tables, as ``ct_api`` (the grants of revision 0002)."""

from __future__ import annotations

import hashlib
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine

from cotraining.adapters.db.identity import SqlIdentityStore
from cotraining.adapters.db.roles import API, READONLY
from cotraining.app.ports import (
    DeviceRecord,
    IdentityTaken,
    MagicLinkRecord,
    RefreshTokenRecord,
    UserRecord,
)
from tests.db.support import INSUFFICIENT_PRIVILEGE, TestDb, sqlstate

AT = datetime(2026, 12, 21, 9, 30, tzinfo=UTC)
LATER = AT + timedelta(days=1)


def _digest(label: str) -> bytes:
    return hashlib.sha256(label.encode()).digest()


def _user(n: int, email: str | None = None) -> UserRecord:
    return UserRecord(
        id=uuid.UUID(int=n),
        email=email,
        display_name=None,
        timezone="Europe/Copenhagen",
        locale="da",
        created_at=AT,
    )


def _refresh(n: int, family: int, user: int) -> RefreshTokenRecord:
    return RefreshTokenRecord(
        id=uuid.UUID(int=n),
        family_id=uuid.UUID(int=family),
        user_id=uuid.UUID(int=user),
        token_hash=_digest(f"refresh-{n}"),
        issued_at=AT,
        expires_at=LATER,
        family_expires_at=LATER,
    )


def _device(n: int, user: int, push: str) -> DeviceRecord:
    return DeviceRecord(
        id=uuid.UUID(int=n),
        user_id=uuid.UUID(int=user),
        expo_push_token=push,
        platform="ios",
        dual_capture="simultaneous",
        os_version="18.2",
        app_version="0.1.0",
        last_seen_at=AT,
    )


@pytest.fixture
async def api_engine(migrated_db: TestDb) -> AsyncIterator[AsyncEngine]:
    engine = migrated_db.engine(API)
    yield engine
    await engine.dispose()


async def test_users_and_identities_round_trip(api_engine: AsyncEngine) -> None:
    async with api_engine.begin() as conn:
        store = SqlIdentityStore(conn)
        user = _user(101, "user-synthetic-a@example.test")
        await store.insert_user(user)
        await store.insert_identity(uuid.UUID(int=1101), user.id, "apple", "sub-101", AT)

        assert await store.get_user(user.id) == user
        assert await store.find_user_by_identity("apple", "sub-101") == user
        assert await store.find_user_by_identity("google", "sub-101") is None

        await store.update_profile(user.id, {"timezone": "America/New_York", "locale": "en"})
        updated = await store.get_user(user.id)
        assert updated is not None
        assert (updated.timezone, updated.locale) == ("America/New_York", "en")
        with pytest.raises(ValueError, match="not a profile column"):
            await store.update_profile(user.id, {"id": "x"})


async def test_refresh_mark_used_once_and_revoke_family(api_engine: AsyncEngine) -> None:
    async with api_engine.begin() as conn:
        store = SqlIdentityStore(conn)
        await store.insert_user(_user(201))
        await store.insert_user(_user(202))
        for record in (_refresh(2001, 2000, 201), _refresh(2002, 2000, 201)):
            await store.insert_refresh_token(record)
        other = _refresh(2101, 2100, 202)
        await store.insert_refresh_token(other)

        found = await store.find_refresh_token(_digest("refresh-2001"))
        assert found == _refresh(2001, 2000, 201)
        assert await store.mark_refresh_used(uuid.UUID(int=2001), AT) is True
        assert await store.mark_refresh_used(uuid.UUID(int=2001), AT) is False
        assert await store.family_has_live_token(uuid.UUID(int=2000)) is True

        assert await store.revoke_family(uuid.UUID(int=2000), LATER) == 2
        assert await store.revoke_family(uuid.UUID(int=2000), LATER) == 0
        assert await store.family_has_live_token(uuid.UUID(int=2000)) is False
        for n in (2001, 2002):
            row = await store.find_refresh_token(_digest(f"refresh-{n}"))
            assert row is not None and row.revoked_at == LATER
        untouched = await store.find_refresh_token(other.token_hash)
        assert untouched is not None and untouched.revoked_at is None
        assert await store.mark_refresh_used(uuid.UUID(int=2002), LATER) is False


async def test_magic_link_consumed_once(api_engine: AsyncEngine) -> None:
    async with api_engine.begin() as conn:
        store = SqlIdentityStore(conn)
        link = MagicLinkRecord(
            id=uuid.UUID(int=301),
            email="user-synthetic-b@example.test",
            token_hash=_digest("link-301"),
            issued_at=AT,
            expires_at=LATER,
        )
        await store.insert_magic_link(link)
        assert await store.find_magic_link(link.token_hash) == link
        assert await store.consume_magic_link(link.id, AT) is True
        assert await store.consume_magic_link(link.id, AT) is False
        consumed = await store.find_magic_link(link.token_hash)
        assert consumed is not None and consumed.consumed_at == AT


async def test_device_token_moves_between_users_and_deletes(api_engine: AsyncEngine) -> None:
    async with api_engine.begin() as conn:
        store = SqlIdentityStore(conn)
        await store.insert_user(_user(401))
        await store.insert_user(_user(402))
        first = await store.upsert_device(_device(4001, 401, "push-synthetic-401"))
        assert first.user_id == uuid.UUID(int=401)

        moved = await store.upsert_device(_device(4002, 402, "push-synthetic-401"))
        assert moved.id == first.id
        assert moved.user_id == uuid.UUID(int=402)
        assert await store.list_devices(uuid.UUID(int=401)) == []
        assert [d.id for d in await store.list_devices(uuid.UUID(int=402))] == [first.id]

        assert await store.delete_device(uuid.UUID(int=401), first.id) is False
        assert await store.delete_device(uuid.UUID(int=402), first.id) is True
        assert await store.list_devices(uuid.UUID(int=402)) == []


@pytest.mark.parametrize(
    ("table", "column"),
    [
        ("refresh_tokens", "token_hash"),
        ("magic_links", "token_hash"),
        ("magic_links", "email"),
        ("users", "email"),
        ("devices", "expo_push_token"),
        # The address, for the email provider (review F-M1).
        ("auth_identities", "subject"),
    ],
)
async def test_readonly_cannot_read_secret_columns(
    migrated_db: TestDb, table: str, column: str
) -> None:
    engine = migrated_db.engine(READONLY)
    try:
        with pytest.raises(DBAPIError) as caught:
            async with engine.connect() as conn:
                await conn.execute(text(f"SELECT {column} FROM {table}"))  # noqa: S608 - constant names
        assert sqlstate(caught.value) == INSUFFICIENT_PRIVILEGE
        async with engine.connect() as conn:
            await conn.execute(text(f"SELECT id FROM {table}"))  # noqa: S608 - constant names
    finally:
        await engine.dispose()


async def test_api_cannot_delete_users(migrated_db: TestDb) -> None:
    engine = migrated_db.engine(API)
    try:
        with pytest.raises(DBAPIError) as caught:
            async with engine.begin() as conn:
                await conn.execute(text("DELETE FROM users"))
        assert sqlstate(caught.value) == INSUFFICIENT_PRIVILEGE
    finally:
        await engine.dispose()


async def test_a_taken_identity_or_address_raises_identity_taken(api_engine: AsyncEngine) -> None:
    # The unique indexes surface as the port's IdentityTaken, so the service can retry (F-m3).
    async with api_engine.connect() as conn:
        transaction = await conn.begin()
        store = SqlIdentityStore(conn)
        await store.insert_user(_user(501, "user-synthetic-t@example.test"))
        await store.insert_identity(uuid.UUID(int=1501), uuid.UUID(int=501), "apple", "sub-501", AT)
        with pytest.raises(IdentityTaken):
            await store.insert_identity(
                uuid.UUID(int=1502), uuid.UUID(int=501), "apple", "sub-501", AT
            )
        await transaction.rollback()
    async with api_engine.connect() as conn:
        transaction = await conn.begin()
        store = SqlIdentityStore(conn)
        await store.insert_user(_user(502, "user-synthetic-t@example.test"))
        with pytest.raises(IdentityTaken):
            await store.insert_user(_user(503, "USER-SYNTHETIC-T@example.test"))
        await transaction.rollback()
