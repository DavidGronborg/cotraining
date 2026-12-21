"""AC-X2 against the real database: one command, one row, in its transaction, as ct_api."""

from __future__ import annotations

import contextlib
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from cotraining.adapters.db.roles import API, READONLY
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.events import EventCountError, NewEvent, run_command
from cotraining.app.ports import UnitOfWork
from tests.db.support import TestDb
from tests.fakes import FixedClock

AT = datetime(2026, 12, 21, 9, 30, tzinfo=UTC)
EVENT = NewEvent(
    type="test_event_recorded",
    pact_id=uuid.UUID(int=31),
    actor_id=uuid.UUID(int=32),
    payload={"pact_ref": "pact-demo-1", "display": "user-synthetic-a"},
)


@pytest.fixture
async def api_engine(migrated_db: TestDb) -> AsyncIterator[AsyncEngine]:
    engine = migrated_db.engine(API)
    yield engine
    await engine.dispose()


async def _count(db: TestDb) -> int:
    engine = db.engine(READONLY)
    try:
        async with engine.connect() as conn:
            value = (await conn.execute(text("SELECT count(*) FROM domain_events"))).scalar_one()
            return int(value)
    finally:
        await engine.dispose()


async def test_run_command_writes_exactly_one_row(
    migrated_db: TestDb, api_engine: AsyncEngine
) -> None:
    before = await _count(migrated_db)

    async def handler(_: UnitOfWork) -> tuple[str, NewEvent]:
        return "done", EVENT

    result, seq = await run_command(lambda: SqlUnitOfWork(api_engine), FixedClock(AT), handler)

    assert result == "done"
    assert await _count(migrated_db) == before + 1
    engine = migrated_db.engine(READONLY)
    try:
        async with engine.connect() as conn:
            row = (
                (await conn.execute(text("SELECT * FROM domain_events WHERE seq = :s"), {"s": seq}))
                .mappings()
                .one()
            )
    finally:
        await engine.dispose()
    assert row["type"] == EVENT.type
    assert row["pact_id"] == EVENT.pact_id
    assert row["actor_id"] == EVENT.actor_id
    assert row["payload"] == dict(EVENT.payload)
    assert row["occurred_at"] == AT


async def test_failed_command_writes_no_row(migrated_db: TestDb, api_engine: AsyncEngine) -> None:
    before = await _count(migrated_db)

    async def handler(_: UnitOfWork) -> tuple[str, NewEvent]:
        raise LookupError("synthetic failure")

    with pytest.raises(LookupError):
        await run_command(lambda: SqlUnitOfWork(api_engine), FixedClock(AT), handler)

    assert await _count(migrated_db) == before


async def test_handler_append_is_refused_and_writes_nothing(
    migrated_db: TestDb, api_engine: AsyncEngine
) -> None:
    # The handler's own append is refused before it reaches the database.
    before = await _count(migrated_db)

    async def handler(uow: UnitOfWork) -> tuple[str, NewEvent]:
        await uow.append(EVENT, AT)
        return "done", EVENT

    with pytest.raises(EventCountError):
        await run_command(lambda: SqlUnitOfWork(api_engine), FixedClock(AT), handler)

    assert await _count(migrated_db) == before


async def test_handler_swallowing_the_refusal_still_writes_nothing(
    migrated_db: TestDb, api_engine: AsyncEngine
) -> None:
    before = await _count(migrated_db)

    async def handler(uow: UnitOfWork) -> tuple[str, NewEvent]:
        with contextlib.suppress(EventCountError):
            await uow.append(EVENT, AT)
        return "done", EVENT

    with pytest.raises(EventCountError):
        await run_command(lambda: SqlUnitOfWork(api_engine), FixedClock(AT), handler)

    assert await _count(migrated_db) == before


async def test_rollback_discards_every_row_the_transaction_wrote(
    migrated_db: TestDb, api_engine: AsyncEngine
) -> None:
    # Two rows really reach the database inside one transaction; the rollback removes both.
    before = await _count(migrated_db)
    async with SqlUnitOfWork(api_engine) as uow:
        first = await uow.append(EVENT, AT)
        second = await uow.append(EVENT, AT)
        assert second > first
        await uow.rollback()

    assert await _count(migrated_db) == before
