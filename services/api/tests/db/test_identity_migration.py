"""Revision 0002 creates the identity tables with their constraints and reverses to 0001 cleanly."""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from cotraining.adapters.db.roles import ALL_ROLES, OWNER
from tests.db.support import HEAD_REVISION, TestDb, downgrade, upgrade

IDENTITY_TABLES = ("users", "auth_identities", "refresh_tokens", "magic_links", "devices")
AT = datetime(2026, 12, 21, 9, 30, tzinfo=UTC)


async def _scalar(db: TestDb, sql: str) -> object:
    engine = db.engine()
    try:
        async with engine.connect() as conn:
            return (await conn.execute(text(sql))).scalar()
    finally:
        await engine.dispose()


type Statement = tuple[str, dict[str, object]]


async def _exec(db: TestDb, *statements: Statement) -> None:
    engine = db.engine()
    try:
        async with engine.begin() as conn:
            for sql, params in statements:
                await conn.execute(text(sql), params)
    finally:
        await engine.dispose()


async def _exec_rolled_back(db: TestDb, *statements: Statement) -> None:
    """Run ``statements`` in one transaction and roll it back: they must all succeed."""
    engine = db.engine()
    try:
        async with engine.connect() as conn:
            transaction = await conn.begin()
            for sql, params in statements:
                await conn.execute(text(sql), params)
            await transaction.rollback()
    finally:
        await engine.dispose()


async def _exists(db: TestDb, table: str) -> bool:
    return await _scalar(db, f"SELECT to_regclass('public.{table}') IS NOT NULL") is True


_USER = (
    "INSERT INTO users (id, email, display_name, timezone, locale, created_at) "
    "VALUES (:id, :email, NULL, 'Europe/Copenhagen', :locale, :at)"
)
_IDENTITY = (
    "INSERT INTO auth_identities (id, user_id, provider, subject, created_at) "
    "VALUES (:id, :user_id, :provider, 'sub-a', :at)"
)
_REFRESH = (
    "INSERT INTO refresh_tokens (id, family_id, user_id, token_hash, issued_at, expires_at, "
    "family_expires_at) VALUES (:id, :id, :user_id, :hash, :at, "
    ":at, :at)"
)
_LINK = (
    "INSERT INTO magic_links (id, email, token_hash, issued_at, expires_at) "
    "VALUES (:id, :email, :hash, :at, :at)"
)
_DEVICE = (
    "INSERT INTO devices (id, user_id, expo_push_token, platform, dual_capture, last_seen_at) "
    "VALUES (:id, :user_id, :push, :platform, :dual, :at)"
)


def _u(n: int) -> uuid.UUID:
    return uuid.UUID(int=n)


def _user(n: int, email: str | None = None, locale: str = "da") -> Statement:
    return _USER, {"id": _u(n), "email": email, "locale": locale, "at": AT}


def _identity(n: int, user: int, provider: str = "apple") -> Statement:
    return _IDENTITY, {"id": _u(n), "user_id": _u(user), "provider": provider, "at": AT}


def _refresh(n: int, user: int) -> Statement:
    return _REFRESH, {"id": _u(n), "user_id": _u(user), "hash": b"\x01", "at": AT}


def _link(n: int, email: str) -> Statement:
    return _LINK, {"id": _u(n), "email": email, "hash": b"\x02", "at": AT}


def _device(n: int, user: int, platform: str = "ios", dual: str = "none") -> Statement:
    params: dict[str, object] = {
        "id": _u(n),
        "user_id": _u(user),
        "push": "push-synthetic-1",
        "platform": platform,
        "dual": dual,
        "at": AT,
    }
    return _DEVICE, params


async def test_upgrade_creates_the_identity_tables_owned_by_ct_owner(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    for table in IDENTITY_TABLES:
        assert await _exists(fresh_db, table), table
        owner = await _scalar(
            fresh_db,
            f"SELECT tableowner FROM pg_tables WHERE tablename = '{table}'",  # noqa: S608 - constant names
        )
        assert owner == OWNER


@pytest.mark.parametrize(
    "statements",
    [
        pytest.param([_user(1, locale="de")], id="users.locale"),
        pytest.param(
            [_user(1, "user-synthetic-a@example.test"), _user(2, "USER-SYNTHETIC-A@example.test")],
            id="users lower(email) unique",
        ),
        pytest.param([_user(1), _identity(11, 1, "github")], id="auth_identities.provider"),
        pytest.param(
            [_user(1), _identity(11, 1), _identity(12, 1)],
            id="auth_identities (provider, subject) unique",
        ),
        pytest.param([_identity(11, 9)], id="auth_identities.user_id references users"),
        pytest.param(
            [_user(1), _refresh(21, 1), _refresh(22, 1)], id="refresh_tokens.token_hash unique"
        ),
        pytest.param([_refresh(21, 9)], id="refresh_tokens.user_id references users"),
        pytest.param(
            [
                _link(31, "user-synthetic-a@example.test"),
                _link(32, "user-synthetic-b@example.test"),
            ],
            id="magic_links.token_hash unique",
        ),
        pytest.param([_user(1), _device(41, 1, platform="web")], id="devices.platform"),
        pytest.param([_user(1), _device(41, 1, dual="maybe")], id="devices.dual_capture"),
        pytest.param(
            [_user(1), _device(41, 1), _device(42, 1, platform="android")],
            id="devices.expo_push_token unique",
        ),
    ],
)
async def test_constraints_refuse(migrated_db: TestDb, statements: list[Statement]) -> None:
    # Positive control (review F-m12): every statement before the refused one succeeds alone,
    # so the IntegrityError below comes from the last statement, not from a broken base row.
    await _exec_rolled_back(migrated_db, *statements[:-1])
    # One transaction per case, rolled back by the failure: the cases do not see each other.
    with pytest.raises(IntegrityError):
        await _exec(migrated_db, *statements)


async def test_valid_rows_are_accepted(migrated_db: TestDb) -> None:
    # Positive control for the single-statement cases above: the same builders with valid values.
    await _exec_rolled_back(
        migrated_db,
        _user(1, "user-synthetic-a@example.test"),
        _user(2, "user-synthetic-b@example.test", locale="en"),
        _identity(11, 1),
        _identity(12, 2, "google"),
        _refresh(21, 1),
        _link(31, "user-synthetic-a@example.test"),
        _device(41, 1, platform="android", dual="simultaneous"),
    )


async def test_downgrade_to_0001_keeps_the_event_store(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    await asyncio.to_thread(downgrade, fresh_db.name, "0001")

    for table in IDENTITY_TABLES:
        assert not await _exists(fresh_db, table), table
    assert await _exists(fresh_db, "domain_events")
    triggers = await _scalar(
        fresh_db,
        "SELECT count(*) FROM pg_trigger "
        "WHERE tgrelid = 'public.domain_events'::regclass AND NOT tgisinternal",
    )
    assert triggers == 2
    for role in ALL_ROLES:
        found = await _scalar(fresh_db, f"SELECT count(*) FROM pg_roles WHERE rolname = '{role}'")  # noqa: S608 - constant role names
        assert found == 1, role
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == "0001"

    await asyncio.to_thread(upgrade, fresh_db.name)
    for table in IDENTITY_TABLES:
        assert await _exists(fresh_db, table), table
    # The head is the planning revision now (W6); the identity tables are unchanged by it.
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
