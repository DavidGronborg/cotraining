"""Planning commands on the fakes: plan, view, a session by id, reschedule (AC-3.1, AC-3.4, AC-X2).

Every successful command writes exactly one event; every refusal writes nothing at all.
"""

from __future__ import annotations

import copy
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import time, timedelta

import pytest

from cotraining.app.planning.model import PlanningConflict, PlanningNotFound
from cotraining.domain.planning import SlotInput
from cotraining.domain.zone_time import local_to_utc
from tests.app.planning_support import (
    FIRST,
    SECOND,
    Pair,
    PlanningWorld,
    locked,
    planned,
    slots,
)

LABEL_WORD = "label-synthetic"


@pytest.fixture
def world() -> PlanningWorld:
    return PlanningWorld()


@pytest.fixture
async def pair(world: PlanningWorld) -> Pair:
    return await world.pair()


async def _refused(
    world: PlanningWorld,
    call: Callable[[], Awaitable[object]],
    error: type[Exception] = PlanningConflict,
    code: str = "",
) -> None:
    """``call`` raises ``error`` (with ``code`` for a conflict) and writes nothing at all."""
    events = len(world.events)
    tables = copy.deepcopy(world.planning_store.tables)
    outbox = copy.deepcopy(world.outbox.tables)
    with pytest.raises(error) as caught:
        await call()
    if code:
        assert isinstance(caught.value, PlanningConflict)
        assert caught.value.code == code
    assert len(world.events) == events
    assert world.planning_store.tables == tables
    assert world.outbox.tables == outbox


def _last(world: PlanningWorld) -> tuple[str, dict[str, object]]:
    event = world.events[-1]
    return event.type, dict(event.payload)


# --- plan (put_plan) ---------------------------------------------------------------------------


async def test_put_plan_writes_the_plan_and_one_event(world: PlanningWorld, pair: Pair) -> None:
    before = len(world.events)
    view = await world.planning.put_plan(
        pair.a, pair.pact_id, FIRST, slots(pair, FIRST, (0, 2, 4), 7)
    )
    assert len(world.events) == before + 1
    kind, payload = _last(world)
    assert kind == "week_planned"
    week = world.planning_store.tables.weeks[view.week_id] if view.week_id else None
    assert week is not None and week.status == "planning"
    assert payload == {
        "pact_id": str(pair.pact_id),
        "user_id": str(pair.a),
        "week_id": str(week.id),
        "week_start": FIRST.isoformat(),
        "sessions": 3,
    }
    assert LABEL_WORD not in str(payload)
    plan = world.planning_store.tables.plans[(week.id, pair.a)]
    assert (plan.source, plan.target, plan.placed) == ("member", 3, 3)
    mine = next(p for p in view.plans if p.user_id == pair.a)
    assert [s.scheduled_day for s in mine.sessions] == [
        FIRST,
        FIRST + timedelta(days=2),
        FIRST + timedelta(days=4),
    ]
    assert all(s.status == "planned" and s.label == LABEL_WORD for s in mine.sessions)
    assert week.locks_at == world.lock_instant(pair)


async def test_a_second_put_replaces_the_plan_and_writes_one_more_event(
    world: PlanningWorld, pair: Pair
) -> None:
    await world.planning.put_plan(pair.a, pair.pact_id, FIRST, slots(pair, FIRST, (0, 2, 4), 7))
    before = len(world.events)
    view = await world.planning.put_plan(
        pair.a, pair.pact_id, FIRST, slots(pair, FIRST, (1, 3, 5), 9)
    )
    assert len(world.events) == before + 1
    sessions = [s for s in world.planning_store.tables.sessions.values() if s.user_id == pair.a]
    assert sorted(s.scheduled_day for s in sessions) == [
        FIRST + timedelta(days=d) for d in (1, 3, 5)
    ]
    assert len(world.planning_store.tables.weeks) == 1
    assert view.week_id is not None


@pytest.mark.parametrize(
    ("days", "hour", "code"),
    [
        ((0, 2), 7, "count_mismatch"),
        ((0, 2, 4, 5), 7, "count_mismatch"),
        ((0, 0, 4), 7, "two_on_one_day"),
        ((0, 2, 7), 7, "outside_week"),
    ],
)
async def test_an_invalid_plan_is_refused(
    world: PlanningWorld, pair: Pair, days: tuple[int, ...], hour: int, code: str
) -> None:
    plan = slots(pair, FIRST, days, hour)
    await _refused(
        world, lambda: world.planning.put_plan(pair.a, pair.pact_id, FIRST, plan), code=code
    )


async def test_a_start_in_the_past_is_refused(world: PlanningWorld, pair: Pair) -> None:
    plan = slots(pair, FIRST, (0, 2, 4), 7)
    world.at(plan[0].start_at - timedelta(days=2))
    # Move the first slot to before now, still inside the week's bounds.
    early = [SlotInput(start_at=world.clock.at - timedelta(hours=1), label="l", tags=()), *plan[1:]]
    await _refused(
        world,
        lambda: world.planning.put_plan(pair.a, pair.pact_id, FIRST, early),
        code="start_in_past",
    )


async def test_after_the_lock_a_plan_is_too_late(world: PlanningWorld, pair: Pair) -> None:
    world.at(world.lock_instant(pair))
    plan = slots(pair, FIRST, (0, 2, 4), 7)
    await _refused(
        world, lambda: world.planning.put_plan(pair.a, pair.pact_id, FIRST, plan), code="too_late"
    )


@pytest.mark.parametrize(
    "week",
    [FIRST - timedelta(weeks=1), FIRST + timedelta(weeks=4), FIRST + timedelta(days=1)],
)
async def test_a_week_outside_the_pact_is_refused(
    world: PlanningWorld, pair: Pair, week: object
) -> None:
    plan = slots(pair, FIRST, (0, 2, 4), 7)
    await _refused(
        world,
        lambda: world.planning.put_plan(pair.a, pair.pact_id, week, plan),  # type: ignore[arg-type]
        code="week_outside_pact",
    )


async def test_a_pact_that_is_not_active_is_not_planned(world: PlanningWorld) -> None:
    a = await world.user("a")
    b = await world.user("b")
    pact = await world.joined(a, b)
    plan = [SlotInput(start_at=world.clock.at + timedelta(days=8), label="l", tags=())]
    await _refused(
        world,
        lambda: world.planning.put_plan(a, pact.id, FIRST, plan),
        code="pact_not_active",
    )


async def test_a_non_member_cannot_plan(world: PlanningWorld, pair: Pair) -> None:
    c = await world.user("c")
    plan = slots(pair, FIRST, (0, 2, 4), 7)
    await _refused(
        world, lambda: world.planning.put_plan(c, pair.pact_id, FIRST, plan), PlanningNotFound
    )
    await _refused(
        world,
        lambda: world.planning.put_plan(c, uuid.uuid4(), FIRST, plan),
        PlanningNotFound,
    )


async def test_a_handler_that_fails_leaves_no_planning_row(
    world: PlanningWorld, pair: Pair, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def boom(*args: object) -> None:
        raise RuntimeError("synthetic failure")

    monkeypatch.setattr(world.planning_store, "update_week_plan", boom)
    monkeypatch.setattr(world.planning_store, "insert_week_plan", boom)
    plan = slots(pair, FIRST, (0, 2, 4), 7)
    await _refused(
        world, lambda: world.planning.put_plan(pair.a, pair.pact_id, FIRST, plan), RuntimeError
    )
    assert world.planning_store.tables.weeks == {}


# --- view (week, current_week) -----------------------------------------------------------------


async def test_before_lock_a_member_sees_only_whether_the_partner_planned(
    world: PlanningWorld, pair: Pair
) -> None:
    view = await world.planning.week(pair.a, pair.pact_id, FIRST)
    assert view.week_id is None and view.status == "planning"
    assert {p.user_id: p.planned for p in view.plans} == {pair.a: False, pair.b: False}
    await planned(world, pair)
    view = await world.planning.week(pair.a, pair.pact_id, FIRST)
    mine = next(p for p in view.plans if p.user_id == pair.a)
    theirs = next(p for p in view.plans if p.user_id == pair.b)
    assert len(mine.sessions) == 3 and mine.sessions_visible
    assert theirs.planned is True
    assert theirs.sessions == [] and not theirs.sessions_visible and theirs.placed is None


async def test_after_lock_both_plans_are_visible_to_both(world: PlanningWorld, pair: Pair) -> None:
    await locked(world, pair)
    for viewer in (pair.a, pair.b):
        view = await world.planning.week(viewer, pair.pact_id, FIRST)
        assert view.status == "locked"
        counts = {p.user_id: len(p.sessions) for p in view.plans}
        assert counts == {pair.a: 3, pair.b: 2}


async def test_the_current_week_is_the_first_until_the_pact_starts(
    world: PlanningWorld, pair: Pair
) -> None:
    view = await world.planning.current_week(pair.a, pair.pact_id)
    assert view.week_start == FIRST
    world.at(local_to_utc(SECOND + timedelta(days=2), time(12, 0), pair.tz))
    view = await world.planning.current_week(pair.a, pair.pact_id)
    assert view.week_start == SECOND


async def test_a_week_outside_the_pact_is_not_found(world: PlanningWorld, pair: Pair) -> None:
    with pytest.raises(PlanningNotFound):
        await world.planning.week(pair.a, pair.pact_id, FIRST - timedelta(weeks=1))


async def test_a_pending_pact_has_no_current_week(world: PlanningWorld) -> None:
    a = await world.user("a")
    b = await world.user("b")
    pact = await world.joined(a, b)
    with pytest.raises(PlanningConflict) as caught:
        await world.planning.current_week(a, pact.id)
    assert caught.value.code == "pact_not_active"


# --- a session by id ---------------------------------------------------------------------------


async def test_a_session_is_addressable_by_id(world: PlanningWorld, pair: Pair) -> None:
    await planned(world, pair)
    session = next(s for s in world.planning_store.tables.sessions.values() if s.user_id == pair.a)
    view = await world.planning.session(pair.a, session.id)
    assert view.id == session.id and view.pact_id == pair.pact_id and view.user_id == pair.a
    assert view.slot_start_at == session.slot_start_at and view.status == "planned"
    # Before the lock the partner cannot see it, after it they can.
    with pytest.raises(PlanningNotFound):
        await world.planning.session(pair.b, session.id)
    world.at(world.lock_instant(pair))
    await world.tick.lock_due()
    assert (await world.planning.session(pair.b, session.id)).id == session.id


async def test_a_non_member_and_an_unknown_id_get_the_same_refusal(
    world: PlanningWorld, pair: Pair
) -> None:
    await locked(world, pair)
    session_id = next(iter(world.planning_store.tables.sessions))
    c = await world.user("c")
    for user_id, target in ((c, session_id), (pair.a, uuid.uuid4())):
        with pytest.raises(PlanningNotFound):
            await world.planning.session(user_id, target)
        assert await world.planning.can_see_session(user_id, target) is False
    assert await world.planning.can_see_session(pair.b, session_id) is True


# --- reschedule (AC-3.4) -----------------------------------------------------------------------


def _first_session(world: PlanningWorld, pair: Pair, user: uuid.UUID) -> uuid.UUID:
    rows = [s for s in world.planning_store.tables.sessions.values() if s.user_id == user]
    return min(rows, key=lambda s: s.slot_start_at).id


async def test_reschedule_request_and_approval_move_the_start(
    world: PlanningWorld, pair: Pair
) -> None:
    await locked(world, pair)
    session_id = _first_session(world, pair, pair.a)
    original = world.planning_store.tables.sessions[session_id].slot_start_at
    new_start = local_to_utc(FIRST + timedelta(days=1), time(7, 0), pair.tz)

    before = len(world.events)
    view = await world.planning.request_reschedule(pair.a, session_id, new_start)
    assert len(world.events) == before + 1
    kind, payload = _last(world)
    assert kind == "reschedule_requested"
    assert payload["session_id"] == str(session_id) and "new_start_at" in payload
    assert view.reschedule is not None and view.reschedule.status == "pending"
    assert world.planning_store.tables.sessions[session_id].slot_start_at == original

    view = await world.planning.respond_reschedule(pair.b, session_id, approve=True)
    assert len(world.events) == before + 2
    assert world.events[-1].type == "reschedule_approved"
    assert view.slot_start_at == new_start
    assert view.rescheduled_from == original
    assert view.scheduled_day == FIRST + timedelta(days=1)


async def test_only_the_owner_requests_and_only_the_partner_answers(
    world: PlanningWorld, pair: Pair
) -> None:
    await locked(world, pair)
    session_id = _first_session(world, pair, pair.a)
    new_start = local_to_utc(FIRST + timedelta(days=1), time(7, 0), pair.tz)
    await _refused(
        world,
        lambda: world.planning.request_reschedule(pair.b, session_id, new_start),
        code="not_session_owner",
    )
    await world.planning.request_reschedule(pair.a, session_id, new_start)
    await _refused(
        world,
        lambda: world.planning.respond_reschedule(pair.a, session_id, approve=True),
        code="not_partner",
    )
    await _refused(
        world,
        lambda: world.planning.request_reschedule(pair.a, session_id, new_start),
        code="reschedule_pending",
    )


async def test_the_quota_is_one_per_week_and_a_decline_frees_it(
    world: PlanningWorld, pair: Pair
) -> None:
    await locked(world, pair)
    rows = sorted(
        (s for s in world.planning_store.tables.sessions.values() if s.user_id == pair.a),
        key=lambda s: s.slot_start_at,
    )
    first, second = rows[0].id, rows[1].id
    tuesday = local_to_utc(FIRST + timedelta(days=1), time(7, 0), pair.tz)
    thursday = local_to_utc(FIRST + timedelta(days=3), time(7, 0), pair.tz)
    await world.planning.request_reschedule(pair.a, first, tuesday)
    await _refused(
        world,
        lambda: world.planning.request_reschedule(pair.a, second, thursday),
        code="quota_exhausted",
    )
    await world.planning.respond_reschedule(pair.b, first, approve=False)
    assert world.events[-1].type == "reschedule_declined"
    await world.planning.request_reschedule(pair.a, second, thursday)
    assert world.events[-1].type == "reschedule_requested"


async def test_answering_twice_is_refused(world: PlanningWorld, pair: Pair) -> None:
    await locked(world, pair)
    session_id = _first_session(world, pair, pair.a)
    await _refused(
        world,
        lambda: world.planning.respond_reschedule(pair.b, session_id, approve=True),
        code="no_pending_request",
    )
    new_start = local_to_utc(FIRST + timedelta(days=1), time(7, 0), pair.tz)
    await world.planning.request_reschedule(pair.a, session_id, new_start)
    await world.planning.respond_reschedule(pair.b, session_id, approve=False)
    await _refused(
        world,
        lambda: world.planning.respond_reschedule(pair.b, session_id, approve=True),
        code="already_answered",
    )


async def test_a_late_approval_is_refused_and_the_original_stands(
    world: PlanningWorld, pair: Pair
) -> None:
    await locked(world, pair)
    session_id = _first_session(world, pair, pair.a)
    original = world.planning_store.tables.sessions[session_id].slot_start_at
    new_start = local_to_utc(FIRST + timedelta(days=1), time(7, 0), pair.tz)
    await world.planning.request_reschedule(pair.a, session_id, new_start)
    world.at(original)
    await _refused(
        world,
        lambda: world.planning.respond_reschedule(pair.b, session_id, approve=True),
        code="window_closed",
    )
    assert world.planning_store.tables.sessions[session_id].slot_start_at == original


@pytest.mark.parametrize(
    ("offset", "code"),
    [
        (timedelta(days=7), "new_outside_week"),
        # Wednesday 10:00 local: A already trains on Wednesday (one session a day).
        (timedelta(days=2, hours=3), "two_on_one_day"),
    ],
)
async def test_a_new_start_the_rules_refuse(
    world: PlanningWorld, pair: Pair, offset: timedelta, code: str
) -> None:
    await locked(world, pair)
    session_id = _first_session(world, pair, pair.a)
    target = world.planning_store.tables.sessions[session_id].slot_start_at + offset
    await _refused(
        world,
        lambda: world.planning.request_reschedule(pair.a, session_id, target),
        code=code,
    )


async def test_a_session_no_longer_planned_is_not_rescheduled(
    world: PlanningWorld, pair: Pair
) -> None:
    await locked(world, pair)
    session_id = _first_session(world, pair, pair.a)
    tables = world.planning_store.tables
    tables.sessions[session_id] = replace(tables.sessions[session_id], status="due")
    new_start = local_to_utc(FIRST + timedelta(days=1), time(7, 0), pair.tz)
    await _refused(
        world,
        lambda: world.planning.request_reschedule(pair.a, session_id, new_start),
        code="session_not_planned",
    )


async def test_a_start_that_passed_or_a_new_start_in_the_past_is_refused(
    world: PlanningWorld, pair: Pair
) -> None:
    await locked(world, pair)
    session_id = _first_session(world, pair, pair.a)
    original = world.planning_store.tables.sessions[session_id].slot_start_at
    world.at(original - timedelta(hours=2))
    await _refused(
        world,
        lambda: world.planning.request_reschedule(
            pair.a, session_id, world.clock.at - timedelta(minutes=1)
        ),
        code="new_in_past",
    )
    world.at(original)
    await _refused(
        world,
        lambda: world.planning.request_reschedule(pair.a, session_id, original + timedelta(days=1)),
        code="slot_started",
    )


async def test_a_session_in_an_unlocked_week_is_changed_by_planning_again(
    world: PlanningWorld, pair: Pair
) -> None:
    await planned(world, pair)
    session_id = _first_session(world, pair, pair.a)
    new_start = local_to_utc(FIRST + timedelta(days=1), time(7, 0), pair.tz)
    await _refused(
        world,
        lambda: world.planning.request_reschedule(pair.a, session_id, new_start),
        code="week_not_locked",
    )


async def test_a_non_member_cannot_reschedule(world: PlanningWorld, pair: Pair) -> None:
    await locked(world, pair)
    session_id = _first_session(world, pair, pair.a)
    c = await world.user("c")
    new_start = local_to_utc(FIRST + timedelta(days=1), time(7, 0), pair.tz)
    await _refused(
        world,
        lambda: world.planning.request_reschedule(c, session_id, new_start),
        PlanningNotFound,
    )
    await _refused(
        world,
        lambda: world.planning.respond_reschedule(c, session_id, approve=True),
        PlanningNotFound,
    )
