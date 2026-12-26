"""The tick's planning steps on the fakes: auto-plan and plan-lock (AC-3.1 to AC-3.3, AC-X3, D6).

Frozen clock, fake unit of work. Each step is run twice and must leave the same state and the
same event count (AC-X3, one test per step). Nothing is sent: no ``PushSender`` exists here.
"""

from __future__ import annotations

import copy
from dataclasses import replace
from datetime import date, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from cotraining.app.outbox import dedupe_key
from cotraining.app.ports import PactWeekRecord, PlannedSessionRecord
from cotraining.domain.push_copy import Trigger, render
from cotraining.domain.zone_time import local_to_utc
from tests.app.planning_support import (
    FIRST,
    KOLKATA,
    SECOND,
    Pair,
    PlanningWorld,
    locked,
    planned,
    slots,
)

ONE_SECOND = timedelta(seconds=1)


@pytest.fixture
def world() -> PlanningWorld:
    return PlanningWorld()


@pytest.fixture
async def pair(world: PlanningWorld) -> Pair:
    return await world.pair()


def _state(world: PlanningWorld) -> tuple[object, object, int]:
    return (
        copy.deepcopy(world.planning_store.tables),
        copy.deepcopy(world.outbox.tables),
        len(world.events),
    )


def _sessions(world: PlanningWorld, user: object, week_id: object) -> list[PlannedSessionRecord]:
    rows = [
        s
        for s in world.planning_store.tables.sessions.values()
        if s.user_id == user and s.pact_week_id == week_id
    ]
    return sorted(rows, key=lambda s: s.slot_start_at)


def _week(world: PlanningWorld, pair: Pair, week: object = FIRST) -> PactWeekRecord:
    found = [
        w
        for w in world.planning_store.tables.weeks.values()
        if w.pact_id == pair.pact_id and w.week_start == week
    ]
    assert len(found) == 1, found
    return found[0]


async def _second_week_due(world: PlanningWorld, pair: Pair) -> None:
    """The first week locked with both plans; A plans the second week by hand, B does not; then
    the clock moves to the second week's lock."""
    await locked(world, pair)
    await world.planning.put_plan(pair.a, pair.pact_id, SECOND, slots(pair, SECOND, (0, 2, 4), 7))
    world.at(world.lock_instant(pair, SECOND))


# --- auto-plan (AC-3.3) ------------------------------------------------------------------------


async def test_auto_plan_step_is_idempotent(world: PlanningWorld, pair: Pair) -> None:
    # AC-X3: B planned the first week (two sessions), not the second; two runs, one auto-plan.
    await _second_week_due(world, pair)
    events = len(world.events)

    assert await world.tick.auto_plan_due() == 1
    week = _week(world, pair, SECOND)
    plan = world.planning_store.tables.plans[(week.id, pair.b)]
    assert (plan.source, plan.target, plan.placed) == ("auto", 2, 2)
    placed = _sessions(world, pair.b, week.id)
    last_week = _sessions(world, pair.b, _week(world, pair).id)
    assert [s.slot_start_at for s in placed] == [
        s.slot_start_at + timedelta(weeks=1) for s in last_week
    ]
    assert [s.label for s in placed] == [s.label for s in last_week]
    assert world.event_types()[events:] == ["plan_auto_set"]
    payload = dict(world.events[-1].payload)
    assert payload["placed"] == 2 and payload["shortfall"] == 0
    assert "label" not in str(payload)
    first_run = _state(world)

    assert await world.tick.auto_plan_due() == 0
    assert _state(world) == first_run


async def test_auto_plan_with_no_history_records_the_shortfall(
    world: PlanningWorld, pair: Pair
) -> None:
    # D-10: in the first week B has no previous week, so nothing is placed; the gap is recorded.
    await world.planning.put_plan(pair.a, pair.pact_id, FIRST, slots(pair, FIRST, (0, 2, 4), 7))
    world.at(world.lock_instant(pair))
    assert await world.tick.auto_plan_due() == 1
    week = _week(world, pair)
    plan = world.planning_store.tables.plans[(week.id, pair.b)]
    assert (plan.source, plan.placed) == ("auto", 0)
    assert world.events[-1].type == "plan_auto_set"
    assert dict(world.events[-1].payload)["shortfall"] == 2
    first_run = _state(world)
    assert await world.tick.auto_plan_due() == 0
    assert _state(world) == first_run


async def test_auto_plan_does_not_run_before_the_lock(world: PlanningWorld, pair: Pair) -> None:
    world.at(world.lock_instant(pair) - ONE_SECOND)
    before = _state(world)
    assert await world.tick.auto_plan_due() == 0
    assert _state(world) == before


# --- plan lock (AC-3.1, AC-3.2) ---------------------------------------------------------------


async def test_plan_lock_step_is_idempotent(world: PlanningWorld, pair: Pair) -> None:
    # AC-X3: two runs at the lock instant, one week_locked event, two outbox rows.
    await planned(world, pair)
    world.at(world.lock_instant(pair))
    events = len(world.events)

    assert await world.tick.lock_due() == 1
    week = _week(world, pair)
    assert week.status == "locked" and week.locked_at == world.clock.at
    assert world.event_types()[events:] == ["week_locked"]
    assert len(world.outbox.tables.rows) == 2
    first_run = _state(world)

    assert await world.tick.lock_due() == 0
    assert _state(world) == first_run
    assert len(world.outbox.tables.rows) == 2


async def test_at_lock_each_members_sessions_equal_their_target_and_both_see_both(
    world: PlanningWorld, pair: Pair
) -> None:
    # AC-3.1: A plans the second week by hand; B is auto-planned from the first week. After one
    # tick beat (auto-plan, then lock) each has exactly their weekly target, and both see both.
    await _second_week_due(world, pair)

    await world.tick.auto_plan_due()
    await world.tick.lock_due()

    week = _week(world, pair, SECOND)
    assert week.status == "locked"
    targets = {pair.a: 3, pair.b: 2}
    for member, target in targets.items():
        assert len(_sessions(world, member, week.id)) == target
    for viewer in (pair.a, pair.b):
        view = await world.planning.week(viewer, pair.pact_id, SECOND)
        assert {p.user_id: len(p.sessions) for p in view.plans} == targets
        assert all(p.sessions_visible for p in view.plans)


async def test_lock_refuses_a_week_with_a_member_without_a_plan(
    world: PlanningWorld, pair: Pair
) -> None:
    await world.planning.put_plan(pair.a, pair.pact_id, FIRST, slots(pair, FIRST, (0, 2, 4), 7))
    world.at(world.lock_instant(pair))
    before = _state(world)
    assert await world.tick.lock_due() == 0
    assert _state(world) == before
    assert _week(world, pair).status == "planning"


async def test_lock_refuses_a_member_whose_sessions_differ_from_the_plan(
    world: PlanningWorld, pair: Pair
) -> None:
    await planned(world, pair)
    week = _week(world, pair)
    tables = world.planning_store.tables
    dropped = _sessions(world, pair.a, week.id)[0]
    del tables.sessions[dropped.id]
    world.at(world.lock_instant(pair))
    before = _state(world)
    assert await world.tick.lock_due() == 0
    assert _state(world) == before
    assert _week(world, pair).status == "planning"


@pytest.mark.parametrize("timezone", ["Europe/Copenhagen", KOLKATA])
# The weeks after the 2026 DST changes: their locks fall on the DST Sundays.
@pytest.mark.parametrize("week", [FIRST, date(2026, 3, 30), date(2026, 10, 26)])
async def test_plan_locks_at_sunday_20_in_the_pact_zone(
    world: PlanningWorld, timezone: str, week: date
) -> None:
    # AC-3.2: sign so the pact's first week is ``week``; the lock is Sunday 20:00 local.
    world.at(local_to_utc(week - timedelta(days=7), time(9, 30), ZoneInfo(timezone)))
    pair = await world.pair(timezone=timezone)
    assert world.pact_store.tables.pacts[pair.pact_id].starts_on == week
    await planned(world, pair, week)
    lock = world.lock_instant(pair, week)
    sunday = week - timedelta(days=1)
    assert lock == local_to_utc(sunday, time(20, 0), pair.tz)

    world.at(lock - ONE_SECOND)
    assert await world.tick.lock_due() == 0
    assert _week(world, pair, week).status == "planning"
    world.at(lock)
    assert await world.tick.lock_due() == 1
    assert _week(world, pair, week).status == "locked"
    assert await world.tick.lock_due() == 0


async def test_a_late_tick_still_locks_the_current_week(world: PlanningWorld, pair: Pair) -> None:
    await planned(world, pair)
    world.at(local_to_utc(FIRST, time(9, 0), pair.tz))
    assert await world.tick.lock_due() == 1
    assert _week(world, pair).status == "locked"


async def test_paused_and_ended_pacts_are_not_planned(world: PlanningWorld, pair: Pair) -> None:
    # D-6: only an active pact is auto-planned and locked.
    await planned(world, pair)
    await world.pacts.request_pause(pair.a, pair.pact_id)
    await world.pacts.consent_pause(pair.b, pair.pact_id)
    world.at(world.lock_instant(pair))
    before = _state(world)
    assert await world.tick.auto_plan_due() == 0
    assert await world.tick.lock_due() == 0
    assert _state(world) == before


# --- plan_locked in the outbox (AC-3.3, D6) ----------------------------------------------------


async def test_plan_locked_is_queued_for_both_with_its_dedupe_key(
    world: PlanningWorld, pair: Pair
) -> None:
    await locked(world, pair)
    week = _week(world, pair)
    rows = {r.message.user_id: r.message for r in world.outbox.tables.rows.values()}
    assert set(rows) == {pair.a, pair.b}
    for member, partner in ((pair.a, "user-synthetic-b"), (pair.b, "user-synthetic-a")):
        message = rows[member]
        assert message.kind == Trigger.plan_locked.value
        assert message.dedupe_key == dedupe_key(Trigger.plan_locked, week.id, member)
        assert message.payload["body"] == render(Trigger.plan_locked, "da", 0, partner)
        assert message.payload["quiet"] == "hold"
        assert message.payload["tz"] == "Europe/Copenhagen"
        assert message.send_after == week.locked_at


async def test_a_partner_without_a_display_name_is_named_by_the_fallback(
    world: PlanningWorld, pair: Pair
) -> None:
    # D-7: render refuses an empty name; the lock step uses the neutral fallback words instead.
    users = world.store.tables.users
    users[pair.b] = replace(users[pair.b], display_name=None)
    users[pair.a] = replace(users[pair.a], locale="en")
    await locked(world, pair)
    rows = {r.message.user_id: r.message for r in world.outbox.tables.rows.values()}
    assert rows[pair.a].payload["body"] == render(Trigger.plan_locked, "en", 0, "your partner")
    assert rows[pair.b].payload["body"] == render(Trigger.plan_locked, "da", 0, "user-synthetic-a")
