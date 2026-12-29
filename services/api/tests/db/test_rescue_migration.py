"""Revision 0007 adds ``planned_sessions.rescue_of`` with its constraints, and reverses (W7c)."""

from __future__ import annotations

import asyncio
import uuid
from datetime import date

import pytest
from sqlalchemy.exc import DBAPIError, IntegrityError

from cotraining.adapters.db.roles import READONLY
from tests.db.support import HEAD_REVISION, TestDb, downgrade, upgrade
from tests.db.test_planning_migration import (
    AT,
    MONDAY,
    SESSION,
    USER,
    WEEK,
    Statement,
    _exec,
    _scalar,
    _seeded,
    _session,
)

RESCUE = uuid.UUID(int=60)


def _rescue(
    rescue_id: uuid.UUID = RESCUE, rescue_of: uuid.UUID = SESSION, day: date = MONDAY
) -> Statement:
    """A rescue row of the same member and day as the seeded session (one synthetic user)."""
    return (
        "INSERT INTO planned_sessions (id, pact_week_id, user_id, scheduled_day, slot_start_at, "
        "label, tags, status, created_at, rescue_of) VALUES (:id, :w, :u, :d, :at, '', "
        "ARRAY[]::text[], 'due', :at, :of)",
        {"id": rescue_id, "w": WEEK, "u": USER, "d": day, "at": AT, "of": rescue_of},
    )


async def test_head_and_a_planned_row_reads_rescue_of_null(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
    assert await _scalar(fresh_db, "SELECT rescue_of IS NULL FROM planned_sessions") is True


async def test_a_0006_row_reads_rescue_of_null_after_the_upgrade(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await asyncio.to_thread(downgrade, fresh_db.name, "0006")
    assert await _scalar(fresh_db, "SELECT count(*) FROM planned_sessions") == 1
    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT rescue_of IS NULL FROM planned_sessions") is True


async def test_the_constraints_hold(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    with pytest.raises(IntegrityError, match="ck_planned_sessions_rescue_self"):
        await _exec(fresh_db, _rescue(RESCUE, RESCUE))
    # A rescue row may share the member's day with a planned session...
    await _exec(fresh_db, _rescue())
    # ...but one missed session has one rescue row,
    with pytest.raises(IntegrityError, match="uq_planned_sessions_rescue"):
        await _exec(fresh_db, _rescue(uuid.UUID(int=61)))
    # and two planned sessions of one member and day are still refused.
    with pytest.raises(IntegrityError, match="uq_planned_sessions_day"):
        await _exec(fresh_db, _session(uuid.UUID(int=62)))
    with pytest.raises(IntegrityError, match="planned_sessions_rescue_of_fkey"):
        await _exec(fresh_db, _rescue(uuid.UUID(int=63), uuid.UUID(int=64)))


async def test_ct_readonly_reads_rescue_of(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _exec(fresh_db, _rescue())
    count = await _scalar(
        fresh_db,
        "SELECT count(*) FROM planned_sessions WHERE rescue_of IS NOT NULL",
        user=READONLY,
    )
    assert count == 1


async def test_the_downgrade_refuses_while_rescue_rows_exist(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _exec(fresh_db, _rescue())
    with pytest.raises(DBAPIError, match="rescue sessions exist"):
        await asyncio.to_thread(downgrade, fresh_db.name, "0006")
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
    assert await _scalar(fresh_db, "SELECT count(*) FROM planned_sessions") == 2


async def test_the_downgrade_restores_0006(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await asyncio.to_thread(downgrade, fresh_db.name, "0006")
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == "0006"
    column = await _scalar(
        fresh_db,
        "SELECT count(*) FROM information_schema.columns WHERE table_schema = 'public' AND "
        "table_name = 'planned_sessions' AND column_name = 'rescue_of'",
    )
    assert column == 0
    kind = await _scalar(
        fresh_db,
        "SELECT contype::text FROM pg_constraint WHERE conname = 'uq_planned_sessions_day'",
    )
    assert kind == "u"  # 0005's UNIQUE constraint again, not a partial index
    with pytest.raises(IntegrityError, match="uq_planned_sessions_day"):
        await _exec(fresh_db, _session(uuid.UUID(int=62)))
    assert await _scalar(fresh_db, "SELECT count(*) FROM planned_sessions") == 1
    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
