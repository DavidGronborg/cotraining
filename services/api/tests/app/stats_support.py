"""A ``CheckInWorld`` whose units share one stats store and one event log, plus synthetic weeks.

Every command of the world runs ``run_command``'s projection hook on the shared
``InMemoryStatsStore``; the shared ``InMemoryEventLog`` numbers ``seq`` across units and keeps the
committed events, so a test replays exactly what the hook saw. Names are synthetic
(``user-synthetic-a``, ``user-synthetic-b``); the pact is ``planning_support``'s.

The rescue weeks (round 2) use ``rescue_support``'s plan (A Monday, Thursday and Sunday, B Tuesday
and Friday) and drive the real claim, start, end, approve or auto-approve and week close.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from cotraining.app.checkin.rescue import week_rescue_counts
from cotraining.app.stats.service import StatsService
from tests.app.checkin_support import CheckInWorld, submitted
from tests.app.planning_support import FIRST, Pair, locked, planned
from tests.app.rescue_support import (
    beat,
    finish,
    locked_week_days,
    missed_at_day_end,
    partner_of,
    planned_rows,
    verify_rescue,
)
from tests.fakes import FakeUnitOfWork, InMemoryEventLog, InMemoryStatsStore

REASON = "reason-synthetic: no proof of the run"


@dataclass
class StatsWorld(CheckInWorld):
    """``CheckInWorld`` plus the shared stats store, the event log and the stats service."""

    def __post_init__(self) -> None:
        self.event_log = InMemoryEventLog()
        super().__post_init__()
        self.stats_store = InMemoryStatsStore(self.planning_store, self.settings)
        self.stats = StatsService(uow_factory=self.uow, clock=self.clock, settings=self.settings)

    def uow(self) -> FakeUnitOfWork:
        return FakeUnitOfWork(
            identity=self.store,
            log=self.events,
            pacts=self.pact_store,
            outbox=self.outbox,
            planning=self.planning_store,
            stats=self.stats_store,
            event_log=self.event_log,
            trust=self.trust_store,
        )


async def verify_week(world: StatsWorld, pair: Pair, week: date = FIRST) -> None:
    """Both members' sessions of ``week`` started at the slot, ended at the minimum and approved
    by the partner at once, in start order: a succeeded week once closed."""
    sessions = sorted(
        world.sessions_of(pair.a, week) + world.sessions_of(pair.b, week),
        key=lambda s: s.slot_start_at,
    )
    for session in sessions:
        partner = pair.b if session.user_id == pair.a else pair.a
        done = await submitted(world, session.user_id, session)
        await world.checkin.approve(partner, done.id)


async def rescue_wait(world: StatsWorld, pair: Pair, week: date = FIRST) -> datetime | None:
    """The last rescue deadline the week's close waits for, if any (W7c, wp5-rescue-api 8)."""
    record = world.week_record(pair, week)
    sessions = await world.planning_store.sessions(record.id)
    rescues = await world.planning_store.rescue_sessions(record.id)
    _, deadlines = week_rescue_counts(sessions, rescues, world.settings)
    return max(deadlines) if deadlines else None


async def close(world: StatsWorld, pair: Pair, week: date = FIRST) -> None:
    """Move to the week's local end, miss what is left and close it, after the last open rescue
    window when a miss still has one (the close waits for it)."""
    week_end = world.week_end(pair, week)
    world.at(week_end)
    await world.checkin_tick.mark_missed()
    wait = await rescue_wait(world, pair, week)
    if wait is not None and wait > week_end:
        world.at(wait)
    assert await world.checkin_tick.close_weeks() == 1


async def mixed_week(world: StatsWorld, pair: Pair) -> None:
    """The first week through every mapped path, closed failed with two forfeit entries.

    A (target 3): Monday approved by B at once; Wednesday auto-approved after
    ``verify_timeout_hours``; Friday never started, missed at its day end. B (target 2): Tuesday
    disputed twice by A, so missed; Thursday ended below ``session_min_minutes``, missed."""
    settings = world.settings
    await locked(world, pair)
    a_mon, a_wed, a_fri = world.sessions_of(pair.a)
    b_tue, b_thu = world.sessions_of(pair.b)

    done = await submitted(world, pair.a, a_mon)
    await world.checkin.approve(pair.b, done.id)

    done = await submitted(world, pair.b, b_tue)
    await world.checkin.dispute(pair.a, done.id, REASON)
    assert done.ended_at is not None
    world.at(done.ended_at + timedelta(minutes=1))
    await world.checkin.start(pair.b, done.id)
    world.at(done.ended_at + timedelta(minutes=1 + settings.session_min_minutes))
    await world.checkin.end(pair.b, done.id)
    await world.checkin.dispute(pair.a, done.id, REASON)

    done = await submitted(world, pair.a, a_wed)
    assert done.ended_at is not None
    world.at(done.ended_at + timedelta(hours=settings.verify_timeout_hours))
    assert await world.checkin_tick.auto_approve() == 1

    world.at(b_thu.slot_start_at)
    await world.checkin.start(pair.b, b_thu.id)
    world.at(b_thu.slot_start_at + timedelta(minutes=1))
    await world.checkin.end(pair.b, b_thu.id)

    world.at(world.day_end(pair, a_fri))
    assert await world.checkin_tick.mark_missed() == 1
    await close(world, pair)


async def perfect_weeks(world: StatsWorld, pair: Pair, weeks: int) -> list[date]:
    """``weeks`` consecutive weeks from the first, every session verified, each closed."""
    starts = [FIRST + timedelta(weeks=n) for n in range(weeks)]
    await locked(world, pair, FIRST)
    for n, week in enumerate(starts):
        await verify_week(world, pair, week)
        if n + 1 < len(starts):
            # The next week is planned and locks on this week's Sunday, before this week closes.
            await lock_next(world, pair, starts[n + 1])
        await close(world, pair, week)
    return starts


async def lock_next(world: StatsWorld, pair: Pair, week: date) -> None:
    """Both members plan ``week`` an hour before its lock, and the lock runs at its instant (the
    Sunday before). The clock may move back to do it; the fakes allow that."""
    world.at(world.lock_instant(pair, week) - timedelta(hours=1))
    await planned(world, pair, week)
    world.at(world.lock_instant(pair, week))
    await world.tick.auto_plan_due()
    assert await world.tick.lock_due() == 1


@dataclass(frozen=True)
class Rescued:
    """The ids of a rescue scenario: the missed planned session and its rescue row."""

    missed_id: uuid.UUID
    rescue_id: uuid.UUID


async def verify_all_but(world: StatsWorld, pair: Pair, skip: uuid.UUID) -> None:
    """Every planned session of the first week verified by the partner at once, but ``skip``."""
    rows = sorted(
        planned_rows(world, pair.a) + planned_rows(world, pair.b), key=lambda s: s.slot_start_at
    )
    for row in rows:
        if row.id == skip:
            continue
        done = await finish(world, row.user_id, row.id, row.slot_start_at)
        await world.checkin.approve(partner_of(pair, row.user_id), done.id)


async def rescued_week(world: StatsWorld, pair: Pair, *, auto: bool = False) -> Rescued:
    """The first week saved by a rescue and closed succeeded.

    A misses Sunday at the week's end; on Monday morning B claims the rescue, starts and ends it,
    and A approves it at once (``auto``: nobody answers and the tick auto-approves it after
    ``verify_timeout_hours``); then the close runs (the allowance is used, so it waits no more).
    Every other planned session is verified. A has 2 verified plus 1 rescued of 3, B 2 of 2."""
    await locked_week_days(world, pair)
    sunday = planned_rows(world, pair.a)[-1]
    await verify_all_but(world, pair, sunday.id)
    week_end = world.week_end(pair)
    world.at(week_end)
    await beat(world)  # Sunday is missed at the week's end; the close waits for its window
    assert world.row(sunday.id).status == "missed"
    world.at(week_end + timedelta(hours=9))
    rescue = await world.checkin.rescue(pair.b, sunday.id)
    if auto:
        done = await finish(world, pair.b, rescue.id, rescue.slot_start_at)
        assert done.ended_at is not None
        world.at(done.ended_at + timedelta(hours=world.settings.verify_timeout_hours))
        assert await world.checkin_tick.auto_approve() == 1
    else:
        await verify_rescue(world, pair, rescue.id)
    assert world.row(sunday.id).status == "rescued"
    assert await world.checkin_tick.close_weeks() == 1
    assert world.week_record(pair).status == "succeeded"
    return Rescued(missed_id=sunday.id, rescue_id=rescue.id)


async def monday_rescued(world: StatsWorld, pair: Pair) -> Rescued:
    """Mid-week: A's Monday missed at its day end, B claims and verifies the rescue at once (A
    approves); the week is still open, nothing else done."""
    await locked_week_days(world, pair)
    missed = await missed_at_day_end(world, pair, planned_rows(world, pair.a)[0])
    rescue = await world.checkin.rescue(pair.b, missed.id)
    await verify_rescue(world, pair, rescue.id)
    assert world.row(missed.id).status == "rescued"
    return Rescued(missed_id=missed.id, rescue_id=rescue.id)
