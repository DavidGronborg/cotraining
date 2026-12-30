"""``SqlNudgeStore`` on the real database as ``ct_api`` (W12a, wp7-triggers-nudges; AC-7.4).

The twin of ``InMemoryNudgeStore``: an insert, the daily count per sender, recipient and local
day (nudges only), and the one call-out per session answered by ``ON CONFLICT DO NOTHING``
(false, the transaction still usable), never a unique violation.
"""

from __future__ import annotations

import uuid
from datetime import date, timedelta

from cotraining.adapters.db.roles import API
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.ports import NudgeRecord
from tests.db.support import TestDb
from tests.db.test_nudge_migration import OTHER, _other_user
from tests.db.test_planning_migration import AT, PACT, SESSION, USER, _exec, _seeded

DAY = date(2026, 12, 26)


def _record(
    kind: str = "nudge", *, session: uuid.UUID | None = None, day: date = DAY
) -> NudgeRecord:
    return NudgeRecord(
        id=uuid.uuid4(),
        pact_id=PACT,
        sender_id=USER,
        recipient_id=OTHER,
        kind=kind,
        session_id=session,
        local_day=day,
        created_at=AT,
    )


async def _ready(db: TestDb) -> None:
    await _seeded(db)
    await _exec(db, _other_user())


async def test_insert_and_count_per_local_day_as_ct_api(fresh_db: TestDb) -> None:
    await _ready(fresh_db)
    engine = fresh_db.engine(API)
    try:
        async with SqlUnitOfWork(engine) as uow:
            for record in (_record(), _record(), _record(day=DAY + timedelta(days=1))):
                assert await uow.nudges.insert(record) is True
            assert await uow.nudges.insert(_record("call_out", session=SESSION)) is True
            await uow.commit()
        async with SqlUnitOfWork(engine) as uow:
            assert await uow.nudges.count_sent(USER, OTHER, DAY) == 2  # the call-out is no nudge
            assert await uow.nudges.count_sent(USER, OTHER, DAY + timedelta(days=1)) == 1
            assert await uow.nudges.count_sent(OTHER, USER, DAY) == 0
    finally:
        await engine.dispose()


async def test_a_second_call_out_writes_nothing_and_keeps_the_transaction(
    fresh_db: TestDb,
) -> None:
    await _ready(fresh_db)
    engine = fresh_db.engine(API)
    try:
        async with SqlUnitOfWork(engine) as uow:
            assert await uow.nudges.called_out(SESSION) is False
            assert await uow.nudges.insert(_record("call_out", session=SESSION)) is True
            assert await uow.nudges.insert(_record("call_out", session=SESSION)) is False
            assert await uow.nudges.called_out(SESSION) is True
            assert await uow.nudges.count_sent(USER, OTHER, DAY) == 0  # still usable
            await uow.commit()
    finally:
        await engine.dispose()


async def test_a_rolled_back_unit_leaves_no_nudge(fresh_db: TestDb) -> None:
    await _ready(fresh_db)
    engine = fresh_db.engine(API)
    try:
        async with SqlUnitOfWork(engine) as uow:
            await uow.nudges.insert(_record())
        async with SqlUnitOfWork(engine) as uow:
            assert await uow.nudges.count_sent(USER, OTHER, DAY) == 0
    finally:
        await engine.dispose()
