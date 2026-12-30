"""The tick and the rescue on the fakes (W7c; AC-5.6, AC-5.7, AC-5.8, AC-X3).

The rescue offer at the tick's misses, the auto-approval of a rescue row, and the week close that
waits for an open rescue window and counts verified plus rescued. Each AC-X3 test runs a step,
takes the tables, runs it again and replays the stale candidate, and sees nothing change.
"""

from __future__ import annotations

import uuid
from datetime import timedelta

import pytest

from cotraining.app.ports import PlannedSessionRecord
from tests.app.checkin_support import CheckInWorld, state
from tests.app.planning_support import FIRST, SECOND, Pair
from tests.app.rescue_support import (
    beat,
    finish,
    locked_week_days,
    missed_at_day_end,
    offers,
    partner_of,
    planned_rows,
    rescue_rows,
    verify_rescue,
)

ONE_MINUTE = timedelta(minutes=1)
REASON = "reason-synthetic: no proof of the run"


@pytest.fixture
def world() -> CheckInWorld:
    return CheckInWorld()


@pytest.fixture
async def ready(world: CheckInWorld) -> Pair:
    pair = await world.pair()
    await locked_week_days(world, pair)
    return pair


async def _verify_all_but(world: CheckInWorld, pair: Pair, skip: uuid.UUID) -> None:
    """Every planned session of the week verified by the partner at once, except ``skip``."""
    rows = sorted(
        planned_rows(world, pair.a) + planned_rows(world, pair.b), key=lambda s: s.slot_start_at
    )
    for row in rows:
        if row.id == skip:
            continue
        done = await finish(world, row.user_id, row.id, row.slot_start_at)
        await world.checkin.approve(partner_of(pair, row.user_id), done.id)


def _sunday(world: CheckInWorld, pair: Pair) -> PlannedSessionRecord:
    return planned_rows(world, pair.a)[-1]


# --- the offer at the tick's misses ------------------------------------------------------------


async def test_mark_missed_offers_the_rescue_once(world: CheckInWorld, ready: Pair) -> None:
    session = planned_rows(world, ready.a)[0]
    world.at(world.day_end(ready, session))
    assert await world.checkin_tick.mark_missed() == 1
    assert offers(world) == [(ready.b, f"session_missed:{session.id}:{ready.b}")]
    first_run = state(world)

    assert await world.checkin_tick.mark_missed() == 0
    assert await world.checkin_tick.mark_missed_session(session.id) is False
    assert state(world) == first_run


async def test_expire_dispute_offers_the_rescue_once(world: CheckInWorld, ready: Pair) -> None:
    session = planned_rows(world, ready.b)[0]
    done = await finish(world, ready.b, session.id, session.slot_start_at)
    await world.checkin.dispute(ready.a, done.id, REASON)
    world.at(world.day_end(ready, session))
    assert await world.checkin_tick.expire_disputes() == 1
    assert world.row(session.id).missed_reason == "dispute_expired"
    assert offers(world) == [(ready.a, f"session_missed:{session.id}:{ready.a}")]
    first_run = state(world)

    assert await world.checkin_tick.expire_disputes() == 0
    assert await world.checkin_tick.expire_dispute(session.id) is False
    assert state(world) == first_run


async def test_a_rescue_row_missed_at_its_day_end_offers_nothing(
    world: CheckInWorld, ready: Pair
) -> None:
    missed = await missed_at_day_end(world, ready, planned_rows(world, ready.a)[0])
    rescue = await world.checkin.rescue(ready.b, missed.id)
    before = offers(world)
    world.at(world.day_end(ready, world.row(rescue.id)))
    assert await world.checkin_tick.mark_missed_session(rescue.id) is True
    assert world.row(rescue.id).status == "missed"
    assert offers(world) == before


async def test_no_tick_offer_once_the_weeks_rescue_is_used(
    world: CheckInWorld, ready: Pair
) -> None:
    first, second = planned_rows(world, ready.a)[:2]
    missed = await missed_at_day_end(world, ready, first)
    await world.checkin.rescue(ready.b, missed.id)
    before = offers(world)
    world.at(world.day_end(ready, second))
    assert await world.checkin_tick.mark_missed_session(second.id) is True
    assert offers(world) == before


# --- auto-approve of a rescue row --------------------------------------------------------------


async def test_an_auto_approved_rescue_flips_the_original(world: CheckInWorld, ready: Pair) -> None:
    missed = await missed_at_day_end(world, ready, planned_rows(world, ready.a)[0])
    rescue = await world.checkin.rescue(ready.b, missed.id)
    done = await finish(world, ready.b, rescue.id, rescue.slot_start_at)
    assert done.ended_at is not None
    world.at(done.ended_at + timedelta(hours=world.settings.verify_timeout_hours))
    events = len(world.events)

    assert await world.checkin_tick.auto_approve() == 1
    assert world.row(rescue.id).status == "verified"
    assert world.row(missed.id).status == "rescued"
    assert world.event_types()[events:] == ["session_verified"]
    assert dict(world.events[-1].payload)["rescued_session_id"] == str(missed.id)
    first_run = state(world)

    assert await world.checkin_tick.auto_approve() == 0
    assert await world.checkin_tick.auto_approve_session(rescue.id) is False
    assert state(world) == first_run


# --- week close (AC-5.6, AC-5.7, AC-5.8) -------------------------------------------------------


async def test_week_close_waits_for_the_rescue_window(world: CheckInWorld, ready: Pair) -> None:
    sunday = _sunday(world, ready)
    await _verify_all_but(world, ready, sunday.id)
    week_end = world.week_end(ready)
    world.at(week_end)
    await beat(world)  # the Sunday session is missed at the week's end
    missed = world.row(sunday.id)
    assert (missed.status, missed.missed_at) == ("missed", week_end)

    world.at(week_end + ONE_MINUTE)
    await beat(world)
    assert world.week_record(ready).status == "locked"
    deadline = week_end + timedelta(hours=world.settings.rescue_window_hours)
    world.at(deadline - ONE_MINUTE)
    assert await world.checkin_tick.close_weeks() == 0
    assert world.week_record(ready).status == "locked"

    # F-m2: at the deadline instant itself the window has closed, so the close is allowed.
    world.at(deadline)
    assert await world.checkin_tick.close_weeks() == 1
    closed = world.week_record(ready)
    assert (closed.status, closed.closed_at) == ("failed", deadline)
    first_run = state(world)
    assert await world.checkin_tick.close_weeks() == 0
    assert await world.checkin_tick.close_week(closed.id) is False
    assert state(world) == first_run


async def test_a_rescue_after_sunday_counts_for_its_week(world: CheckInWorld, ready: Pair) -> None:
    sunday = _sunday(world, ready)
    await _verify_all_but(world, ready, sunday.id)
    week_end = world.week_end(ready)
    world.at(week_end)
    await beat(world)
    world.at(week_end + timedelta(hours=9))  # Monday morning of the next week
    rescue = await world.checkin.rescue(ready.b, sunday.id)
    await verify_rescue(world, ready, rescue.id)
    assert world.row(sunday.id).status == "rescued"
    events = len(world.events)

    assert await beat(world) == 1  # the close no longer waits: the allowance is used
    week = world.week_record(ready)
    assert (week.status, week.streak_after) == ("succeeded", 1)
    assert world.planning_store.tables.forfeits == {}
    assert world.event_types()[events:] == ["week_closed"]
    assert dict(world.events[-1].payload)["short"] == []


async def test_a_monday_rescue_row_belongs_to_its_missed_week_only(
    world: CheckInWorld, ready: Pair
) -> None:
    # F-m1: a claim on the Monday after a Sunday miss dates the rescue row on a day of the next
    # week, but the row stays in the missed week: the next week's views and auto-plan ignore it.
    sunday = _sunday(world, ready)
    week_end = world.week_end(ready)
    world.at(week_end)
    await beat(world)
    world.at(week_end + timedelta(hours=9))  # Monday morning of the next week
    rescue = await world.checkin.rescue(ready.b, sunday.id)
    row = world.row(rescue.id)
    assert row.scheduled_day == SECOND
    assert row.pact_week_id == world.week_record(ready).id

    await world.tick.auto_plan_due()
    assert rescue.id not in {s.id for s in world.sessions_of(ready.b, SECOND)}
    assert all(s.rescue_of is None for s in world.sessions_of(ready.b, SECOND))
    for user in (ready.a, ready.b):
        following = await world.planning.week(user, ready.pact_id, SECOND)
        assert list(following.rescues) == []
        assert rescue.id not in {s.id for p in following.plans for s in p.sessions}
        missed_week = await world.planning.week(user, ready.pact_id, FIRST)
        assert [r.id for r in missed_week.rescues] == [rescue.id]


async def test_a_pending_rescue_row_holds_the_week_open(world: CheckInWorld, ready: Pair) -> None:
    sunday = _sunday(world, ready)
    await _verify_all_but(world, ready, sunday.id)
    week_end = world.week_end(ready)
    world.at(week_end)
    await beat(world)
    world.at(week_end + timedelta(hours=9))
    rescue = await world.checkin.rescue(ready.b, sunday.id)
    await world.checkin.start(ready.b, rescue.id)  # live, never ended by hand

    world.at(week_end + timedelta(hours=world.settings.rescue_window_hours + 1))
    assert await world.checkin_tick.close_week(world.week_record(ready).id) is False  # open
    assert world.week_record(ready).status == "locked"
    # The tick ends it after session_max_hours (submitted), the missed member never answers,
    # and auto-approve verifies it: then the week closes, succeeded.
    rescue_row = world.row(rescue.id)
    assert rescue_row.started_at is not None
    ended = rescue_row.started_at + timedelta(hours=world.settings.session_max_hours)
    world.at(ended + timedelta(hours=world.settings.verify_timeout_hours))
    await beat(world)
    await beat(world)
    assert world.row(rescue.id).status == "verified"
    assert world.week_record(ready).status == "succeeded"


async def test_a_verified_rescue_counts_for_nobodys_verified(
    world: CheckInWorld, ready: Pair
) -> None:
    # A misses Monday and B rescues it; B misses Tuesday. A: 2 verified + 1 rescued = 3 of 3.
    # B: 1 verified of 2; B's verified rescue row does not count for B. B gets the forfeit.
    a_rows, b_rows = planned_rows(world, ready.a), planned_rows(world, ready.b)
    missed = await missed_at_day_end(world, ready, a_rows[0])
    rescue = await world.checkin.rescue(ready.b, missed.id)
    await verify_rescue(world, ready, rescue.id)
    for row in (*a_rows[1:], b_rows[1]):
        done = await finish(world, row.user_id, row.id, row.slot_start_at)
        await world.checkin.approve(partner_of(ready, row.user_id), done.id)
    world.at(world.day_end(ready, b_rows[0]))
    await world.checkin_tick.mark_missed_session(b_rows[0].id)
    world.at(world.week_end(ready))

    assert await beat(world) == 1
    week = world.week_record(ready)
    assert (week.status, week.streak_after) == ("failed", 0)
    entries = list(world.planning_store.tables.forfeits.values())
    assert [(e.user_id, e.creditor_id) for e in entries] == [(ready.b, ready.a)]
    assert len(rescue_rows(world)) == 1


async def test_every_check_in_step_is_idempotent_with_rescue_rows(
    world: CheckInWorld, ready: Pair
) -> None:
    missed = await missed_at_day_end(world, ready, planned_rows(world, ready.a)[0])
    rescue = await world.checkin.rescue(ready.b, missed.id)
    await finish(world, ready.b, rescue.id, rescue.slot_start_at)
    for hours in range(0, 24 * 9, 6):
        world.at(world.week_end(ready) - timedelta(days=6) + timedelta(hours=hours))
        await beat(world)
        first_run = state(world)
        await beat(world)
        assert state(world) == first_run
    assert world.week_record(ready).status in {"succeeded", "failed"}


async def test_completion_waits_for_the_last_weeks_rescue_window(world: CheckInWorld) -> None:
    # A one-week pact whose Sunday session is missed at the week's end, the week's rescue unused:
    # the pact ends there, but it completes only after the rescue window has closed the week, so
    # the week keeps its outcome, streak and forfeit entry (W12a decision 3).
    pair = await world.pair(length_weeks=1)
    await locked_week_days(world, pair)
    sunday = _sunday(world, pair)
    await _verify_all_but(world, pair, sunday.id)
    week_end = world.week_end(pair)
    assert world.pact_store.tables.pacts[pair.pact_id].ends_at == week_end
    deadline = week_end + timedelta(hours=world.settings.rescue_window_hours)

    for instant in (week_end, deadline - timedelta(seconds=1)):
        world.at(instant)
        await beat(world)  # the first beat misses the Sunday session
        assert (await world.pacts.complete_ended()).done == 0
        assert world.week_record(pair).status == "locked"
        assert world.pact_store.tables.pacts[pair.pact_id].status == "active"

    world.at(deadline)
    assert await beat(world) == 1  # the week closes (beat runs the check-in steps only)
    assert (await world.pacts.complete_ended()).done == 1  # then the pact completes
    week = world.week_record(pair)
    assert (week.status, week.streak_after) == ("failed", 0)
    assert len(world.planning_store.tables.forfeits) == 1
    assert world.pact_store.tables.pacts[pair.pact_id].status == "completed"
    assert world.event_types()[-2:] == ["week_closed", "pact_completed"]
