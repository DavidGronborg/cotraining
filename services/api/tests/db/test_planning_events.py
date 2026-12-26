"""AC-X2 and AC-X3 for the planning on the real database (W6, wp3-planning-api).

The member commands run as ``ct_api`` and the tick's steps as ``ct_jobs``. Each command adds
exactly one ``domain_events`` row in its transaction and a refusal adds none and writes no
projection row; each tick step run twice leaves the same rows and the same event count (the
database twins of ``tests/app/test_planning_tick.py``), and the lock writes its two
``plan_locked`` outbox rows as ``ct_jobs`` (D-9: ``INSERT ... ON CONFLICT (dedupe_key)``).

Each test gets its own database: the tick reads every active pact, so pacts of other tests
would change its counts.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator, Awaitable
from dataclasses import dataclass, replace
from datetime import date, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine

from cotraining.adapters.auth.ids import Uuid7Ids
from cotraining.adapters.db.roles import API, JOBS
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.outbox import dedupe_key
from cotraining.app.planning.commands import PlanningService
from cotraining.app.planning.model import PlanningConflict
from cotraining.app.planning.tick import PlanningTick
from cotraining.app.ports import OutboxMessage
from cotraining.domain.planning import SlotInput
from cotraining.domain.planning_rules import plan_lock_at
from cotraining.domain.push_copy import Trigger
from cotraining.domain.zone_time import local_to_utc
from cotraining.settings import DEFAULTS
from tests.db.support import INSUFFICIENT_PRIVILEGE, TestDb, sqlstate, upgrade
from tests.db.test_pact_events import PactRig

TABLES = (
    "domain_events",
    "pact_weeks",
    "week_plans",
    "planned_sessions",
    "reschedule_requests",
    "notification_outbox",
)


@dataclass
class PlanningRig(PactRig):
    jobs: AsyncEngine | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        assert self.jobs is not None
        jobs = self.jobs
        self.planning = PlanningService(
            uow_factory=lambda: SqlUnitOfWork(self.engine),
            clock=self.clock,
            ids=Uuid7Ids(self.clock),
            settings=DEFAULTS,
        )
        self.tick = PlanningTick(
            uow_factory=lambda: SqlUnitOfWork(jobs),
            clock=self.clock,
            ids=Uuid7Ids(self.clock),
            settings=DEFAULTS,
        )

    async def counts(self) -> dict[str, int]:
        superuser = self.db.engine()
        try:
            async with superuser.connect() as conn:
                out = {}
                for table in TABLES:
                    value = (await conn.execute(text(f"SELECT count(*) FROM {table}"))).scalar()  # noqa: S608 - constant names
                    out[table] = int(value or 0)
                return out
        finally:
            await superuser.dispose()

    async def two_week_pair(self) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID, ZoneInfo]:
        a, b = await self.user(), await self.user()
        pact = await self.pacts.create(a, 2, None)
        invite = await self.pacts.issue_invite(a, pact.id)
        await self.pacts.accept_invite(b, invite.code)
        await self.pacts.sign(a, pact.id, 3)
        view = await self.pacts.sign(b, pact.id, 2)
        return a, b, view.id, ZoneInfo(view.timezone)


def _slots(tz: ZoneInfo, week: date, days: tuple[int, ...], hour: int) -> list[SlotInput]:
    return [
        SlotInput(
            start_at=local_to_utc(week + timedelta(days=d), time(hour, 0), tz),
            label="label-synthetic",
            tags=("tag-synthetic",),
        )
        for d in days
    ]


@pytest.fixture
async def rig(fresh_db: TestDb) -> AsyncIterator[PlanningRig]:
    await asyncio.to_thread(upgrade, fresh_db.name)
    api = fresh_db.engine(API)
    jobs = fresh_db.engine(JOBS)
    yield PlanningRig(engine=api, db=fresh_db, jobs=jobs)
    await api.dispose()
    await jobs.dispose()


async def test_each_member_command_writes_exactly_one_event(rig: PlanningRig) -> None:
    a, b, pact_id, tz = await rig.two_week_pair()
    pact = await rig.pacts.get(a, pact_id)
    assert pact.starts_on is not None
    week = pact.starts_on

    async def one(command: Awaitable[object]) -> None:
        before = await rig.counts()
        await command
        after = await rig.counts()
        assert after["domain_events"] == before["domain_events"] + 1

    await one(rig.planning.put_plan(a, pact_id, week, _slots(tz, week, (0, 2, 4), 7)))
    assert await rig.last_event_type() == "week_planned"
    await one(rig.planning.put_plan(a, pact_id, week, _slots(tz, week, (1, 3, 5), 7)))
    assert (await rig.counts())["planned_sessions"] == 3
    await one(rig.planning.put_plan(b, pact_id, week, _slots(tz, week, (1, 3), 18)))

    rig.clock.at = plan_lock_at(week, tz, DEFAULTS)
    assert await rig.tick.lock_due() == 1
    assert await rig.last_event_type() == "week_locked"

    view = await rig.planning.week(a, pact_id, week)
    first = next(p for p in view.plans if p.user_id == a).sessions[0]
    tuesday_morning = first.slot_start_at - timedelta(hours=1)
    await one(rig.planning.request_reschedule(a, first.id, tuesday_morning))
    assert await rig.last_event_type() == "reschedule_requested"
    await one(rig.planning.respond_reschedule(b, first.id, approve=False))
    assert await rig.last_event_type() == "reschedule_declined"
    await one(rig.planning.request_reschedule(a, first.id, tuesday_morning))
    await one(rig.planning.respond_reschedule(b, first.id, approve=True))
    assert await rig.last_event_type() == "reschedule_approved"
    moved = await rig.planning.session(a, first.id)
    assert moved.slot_start_at == tuesday_morning
    assert moved.rescheduled_from == first.slot_start_at


async def test_refusals_write_nothing(rig: PlanningRig) -> None:
    a, _, pact_id, tz = await rig.two_week_pair()
    pact = await rig.pacts.get(a, pact_id)
    assert pact.starts_on is not None
    week = pact.starts_on
    before = await rig.counts()
    with pytest.raises(PlanningConflict):
        await rig.planning.put_plan(a, pact_id, week, _slots(tz, week, (0, 2), 7))
    with pytest.raises(PlanningConflict):
        await rig.planning.put_plan(a, pact_id, week, _slots(tz, week, (0, 0, 2), 7))
    rig.clock.at = plan_lock_at(week, tz, DEFAULTS)
    with pytest.raises(PlanningConflict):
        await rig.planning.put_plan(a, pact_id, week, _slots(tz, week, (0, 2, 4), 7))
    assert await rig.counts() == before


async def test_tick_steps_as_ct_jobs_are_idempotent(rig: PlanningRig) -> None:
    # AC-X3 on the database: A planned, B did not and has no history (D-10: placed 0).
    a, b, pact_id, tz = await rig.two_week_pair()
    pact = await rig.pacts.get(a, pact_id)
    assert pact.starts_on is not None
    week = pact.starts_on
    await rig.planning.put_plan(a, pact_id, week, _slots(tz, week, (0, 2, 4), 7))
    rig.clock.at = plan_lock_at(week, tz, DEFAULTS)

    before = await rig.counts()
    assert await rig.tick.auto_plan_due() == 1
    planned = await rig.counts()
    assert planned["domain_events"] == before["domain_events"] + 1
    assert planned["week_plans"] == before["week_plans"] + 1
    assert await rig.tick.auto_plan_due() == 0
    assert await rig.counts() == planned

    assert await rig.tick.lock_due() == 1
    locked = await rig.counts()
    assert locked["domain_events"] == planned["domain_events"] + 1
    assert locked["notification_outbox"] == planned["notification_outbox"] + 2
    assert await rig.tick.lock_due() == 0
    assert await rig.counts() == locked
    assert await rig.last_event_type() == "week_locked"


async def test_ct_jobs_enqueues_once_per_key(rig: PlanningRig) -> None:
    # D-9: the second insert with the same dedupe key is a no-op for ct_jobs too.
    a, b, pact_id, tz = await rig.two_week_pair()
    pact = await rig.pacts.get(a, pact_id)
    assert pact.starts_on is not None and rig.jobs is not None
    week_start = pact.starts_on
    await rig.planning.put_plan(a, pact_id, week_start, _slots(tz, week_start, (0, 2, 4), 7))
    await rig.planning.put_plan(b, pact_id, week_start, _slots(tz, week_start, (1, 3), 18))
    rig.clock.at = plan_lock_at(week_start, tz, DEFAULTS)
    assert await rig.tick.lock_due() == 1
    view = await rig.planning.week(a, pact_id, week_start)
    assert view.week_id is not None
    message = OutboxMessage(
        id=uuid.uuid4(),
        user_id=a,
        kind=Trigger.plan_locked.value,
        payload={"body": "synthetic", "tz": "Europe/Copenhagen", "quiet": "hold"},
        send_after=rig.clock.at,
        dedupe_key=dedupe_key(Trigger.plan_locked, view.week_id, a),
        created_at=rig.clock.at,
    )
    async with SqlUnitOfWork(rig.jobs) as uow:
        assert await uow.outbox.insert(message) is False
        fresh = replace(message, id=uuid.uuid4(), dedupe_key="probe:x:y")
        assert await uow.outbox.insert(fresh) is True


async def test_the_conflict_column_needs_select_for_ct_jobs(rig: PlanningRig) -> None:
    # D-9, recorded: without SELECT (dedupe_key) PostgreSQL refuses ct_jobs's
    # INSERT ... ON CONFLICT (dedupe_key), so revision 0005 grants it.
    a, _, _, _ = await rig.two_week_pair()
    superuser = rig.db.engine()
    try:
        async with superuser.begin() as conn:
            await conn.execute(
                text("REVOKE SELECT (dedupe_key) ON notification_outbox FROM ct_jobs")
            )
    finally:
        await superuser.dispose()
    assert rig.jobs is not None
    message = OutboxMessage(
        id=uuid.uuid4(),
        user_id=a,
        kind=Trigger.plan_locked.value,
        payload={"body": "synthetic", "tz": "Europe/Copenhagen", "quiet": "hold"},
        send_after=rig.clock.at,
        dedupe_key="probe:without:select",
        created_at=rig.clock.at,
    )
    with pytest.raises(DBAPIError) as caught:
        async with SqlUnitOfWork(rig.jobs) as uow:
            await uow.outbox.insert(message)
    assert sqlstate(caught.value) == INSUFFICIENT_PRIVILEGE
