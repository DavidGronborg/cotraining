"""Revision 0004 creates the notification outbox with its constraints and grants, and reverses."""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

from cotraining.adapters.db.roles import API, JOBS, OWNER, READONLY
from tests.db.support import (
    HEAD_REVISION,
    INSUFFICIENT_PRIVILEGE,
    TestDb,
    downgrade,
    sqlstate,
    upgrade,
)

AT = datetime(2026, 12, 26, 9, 30, tzinfo=UTC)
USER = uuid.UUID(int=1)
MESSAGE = uuid.UUID(int=2)

type Statement = tuple[str, dict[str, object]]


async def _scalar(db: TestDb, sql: str, user: str | None = None) -> object:
    engine = db.engine() if user is None else db.engine(user)
    try:
        async with engine.connect() as conn:
            return (await conn.execute(text(sql))).scalar()
    finally:
        await engine.dispose()


async def _exec(db: TestDb, *statements: Statement, user: str | None = None) -> None:
    engine = db.engine() if user is None else db.engine(user)
    try:
        async with engine.begin() as conn:
            for sql, params in statements:
                await conn.execute(text(sql), params)
    finally:
        await engine.dispose()


def _user() -> Statement:
    return (
        "INSERT INTO users (id, email, display_name, timezone, locale, created_at) "
        "VALUES (:id, NULL, NULL, 'Europe/Copenhagen', 'da', :at)",
        {"id": USER, "at": AT},
    )


def _device() -> Statement:
    return (
        "INSERT INTO devices (id, user_id, expo_push_token, platform, dual_capture, last_seen_at) "
        "VALUES (:id, :u, 'push-synthetic-1', 'ios', 'none', :at)",
        {"id": uuid.UUID(int=9), "u": USER, "at": AT},
    )


def _message(n: int, key: str = "proof_approved:cause:user") -> Statement:
    return (
        "INSERT INTO notification_outbox "
        "(id, user_id, kind, payload, send_after, created_at, dedupe_key) "
        "VALUES (:id, :u, 'proof_approved', CAST('{\"body\": \"synthetic\"}' AS jsonb), :at, :at, "
        ":key)",
        {"id": uuid.UUID(int=n), "u": USER, "at": AT, "key": key},
    )


async def _seeded(db: TestDb) -> None:
    await asyncio.to_thread(upgrade, db.name)
    await _exec(db, _user(), _device(), _message(2))


async def _refused(db: TestDb, user: str, sql: str) -> None:
    with pytest.raises(DBAPIError) as caught:
        await _exec(db, (sql, {}), user=user)
    assert sqlstate(caught.value) == INSUFFICIENT_PRIVILEGE, sql


async def test_upgrade_creates_the_outbox_owned_by_ct_owner(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    owner = await _scalar(
        fresh_db, "SELECT tableowner FROM pg_tables WHERE tablename = 'notification_outbox'"
    )
    assert owner == OWNER
    index = await _scalar(
        fresh_db,
        "SELECT count(*) FROM pg_indexes WHERE indexname = 'notification_outbox_due_idx'",
    )
    assert index == 1
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION


async def test_a_duplicate_dedupe_key_is_refused(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    with pytest.raises(IntegrityError, match="notification_outbox_dedupe_key_key"):
        await _exec(fresh_db, _message(3))


async def test_sent_and_given_up_are_exclusive(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    with pytest.raises(IntegrityError, match="ck_notification_outbox_settled"):
        await _exec(
            fresh_db,
            (
                "UPDATE notification_outbox SET sent_at = :at, given_up_at = :at WHERE id = :id",
                {"at": AT, "id": MESSAGE},
            ),
        )
    with pytest.raises(IntegrityError, match="ck_notification_outbox_attempts"):
        await _exec(
            fresh_db,
            ("UPDATE notification_outbox SET attempts = -1 WHERE id = :id", {"id": MESSAGE}),
        )


async def test_downgrade_to_0003_drops_the_outbox_and_the_token_grant(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    tokens = await _scalar(fresh_db, "SELECT count(expo_push_token) FROM devices", user=JOBS)
    assert tokens == 1

    await asyncio.to_thread(downgrade, fresh_db.name, "0003")

    exists = await _scalar(fresh_db, "SELECT to_regclass('public.notification_outbox') IS NOT NULL")
    assert exists is False
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == "0003"
    await _refused(fresh_db, JOBS, "SELECT expo_push_token FROM devices")
    # The identity rows are untouched by the downgrade.
    assert await _scalar(fresh_db, "SELECT count(*) FROM devices") == 1

    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION


async def test_ct_readonly_never_reads_the_push_text(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _refused(fresh_db, READONLY, "SELECT payload FROM notification_outbox")
    counted = await _scalar(
        fresh_db, "SELECT count(dedupe_key) FROM notification_outbox", user=READONLY
    )
    assert counted == 1


async def test_ct_jobs_updates_only_the_delivery_columns(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _exec(
        fresh_db,
        (
            "UPDATE notification_outbox SET attempts = 1, last_error = 'retryable' WHERE id = :id",
            {"id": MESSAGE},
        ),
        user=JOBS,
    )
    await _refused(fresh_db, JOBS, "UPDATE notification_outbox SET payload = '{}'::jsonb")
    # Since revision 0010 (W10) retention deletes delivered rows as ct_jobs; ct_api never deletes.
    await _refused(fresh_db, API, "DELETE FROM notification_outbox")


async def test_at_0008_ct_jobs_cannot_delete_the_outbox(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name, "0008")
    await _exec(fresh_db, _user(), _device(), _message(2))
    await _refused(fresh_db, JOBS, "DELETE FROM notification_outbox")


async def test_at_0004_ct_jobs_neither_inserts_nor_reads_the_key(fresh_db: TestDb) -> None:
    # Revision 0005 (W6, wp3-planning-api) gives ct_jobs INSERT and SELECT (dedupe_key) for the
    # plan-lock step's enqueue; at 0004 it has neither (W5 decision 6).
    await asyncio.to_thread(upgrade, fresh_db.name, "0004")
    await _exec(fresh_db, _user(), _device(), _message(2))
    await _refused(fresh_db, JOBS, "SELECT dedupe_key FROM notification_outbox")
    await _refused(
        fresh_db,
        JOBS,
        "INSERT INTO notification_outbox (id, user_id, kind, payload, send_after, created_at, "
        "dedupe_key) VALUES (gen_random_uuid(), gen_random_uuid(), 'k', '{}'::jsonb, now(), now(), "
        "'k')",
    )


async def test_ct_jobs_reads_only_push_tokens_on_devices(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    for column in ("id", "platform", "dual_capture", "os_version", "app_version", "last_seen_at"):
        await _refused(fresh_db, JOBS, f"SELECT {column} FROM devices")  # noqa: S608 - constant names
    await _refused(fresh_db, JOBS, "SELECT email FROM users")


async def test_ct_api_inserts_and_reads_but_never_updates_or_deletes(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _exec(fresh_db, _message(4, key="proof_approved:other:user"), user=API)
    assert await _scalar(fresh_db, "SELECT count(*) FROM notification_outbox", user=API) == 2
    await _refused(fresh_db, API, "UPDATE notification_outbox SET attempts = 1")
    await _refused(fresh_db, API, "DELETE FROM notification_outbox")
