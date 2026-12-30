"""The tick's check-in steps on the fakes (cotraining-D8; AC-5.3, AC-5.5, AC-5.7, AC-5.8, AC-X3).

Frozen clock, fake unit of work. Each step has one AC-X3 test of the same shape: run it once,
take the planning tables, the outbox and the event count, run it again and replay the same
candidate through its per-candidate method (a stale candidate listed before another run handled
it), and see nothing change. Nothing is sent: no ``PushSender`` exists here.
"""

from __future__ import annotations

import uuid
from dataclasses import replace
from datetime import date, timedelta

import pytest

from cotraining.app.ports import PlannedSessionRecord
from cotraining.domain.pact_week import WeekOutcome
from cotraining.domain.streak import fold_streak
from tests.app.checkin_support import (
    CheckInWorld,
    first_session,
    locked_week,
    state,
    submitted,
)
from tests.app.planning_support import FIRST, SECOND, Pair, planned

ONE_SECOND = timedelta(seconds=1)
REASON = "reason-synthetic: no proof of the run"
FORFEIT = "forfeit-synthetic: buy the coffee"


@pytest.fixture
def world() -> CheckInWorld:
    return CheckInWorld()


@pytest.fixture
async def pair(world: CheckInWorld) -> Pair:
    return await world.pair()


@pytest.fixture
async def ready(world: CheckInWorld, pair: Pair) -> Pair:
    await locked_week(world, pair)
    return pair


async def _verified(world: CheckInWorld, pair: Pair, owner: uuid.UUID, week: date) -> None:
    """Every session of ``owner`` in ``week`` started at its slot, ended at the minimum and
    approved by the partner at once."""
    partner = pair.b if owner == pair.a else pair.a
    for session in world.sessions_of(owner, week):
        done = await submitted(world, owner, session)
        await world.checkin.approve(partner, done.id)


def _rescue_windows_end(world: CheckInWorld, pair: Pair, week: date = FIRST) -> None:
    """The clock at the week's end plus ``rescue_window_hours``: a session missed at the week end
    keeps its week open until its rescue window has ended (AC-5.6, W7c)."""
    world.at(world.week_end(pair, week) + timedelta(hours=world.settings.rescue_window_hours))


async def _verify_week(world: CheckInWorld, pair: Pair, week: date = FIRST) -> None:
    """Both members' sessions of ``week`` verified, in start order."""
    sessions = sorted(
        world.sessions_of(pair.a, week) + world.sessions_of(pair.b, week),
        key=lambda s: s.slot_start_at,
    )
    for session in sessions:
        partner = pair.b if session.user_id == pair.a else pair.a
        done = await submitted(world, session.user_id, session)
        await world.checkin.approve(partner, done.id)


# --- AC-X3: one test per step ----------------------------------------------------------------


async def test_end_overdue_is_idempotent(world: CheckInWorld, ready: Pair) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    await world.checkin.start(ready.a, session.id)
    limit = session.slot_start_at + timedelta(hours=world.settings.session_max_hours)
    world.at(limit - ONE_SECOND)
    assert await world.checkin_tick.end_overdue() == 0
    world.at(limit)
    events = len(world.events)

    assert await world.checkin_tick.end_overdue() == 1
    row = world.row(session.id)
    assert (row.status, row.ended_at) == ("submitted", limit)
    assert world.event_types()[events:] == ["session_submitted"]
    assert dict(world.events[-1].payload)["auto_ended"] is True
    kinds = [r.message.kind for r in world.outbox.tables.rows.values()]
    assert kinds.count("session_finished") == 1
    first_run = state(world)

    assert await world.checkin_tick.end_overdue() == 0
    assert await world.checkin_tick.end_session(session.id) is False
    assert state(world) == first_run


async def test_expire_disputes_is_idempotent(world: CheckInWorld, ready: Pair) -> None:
    session = await submitted(world, ready.a, first_session(world, ready.a))
    await world.checkin.dispute(ready.b, session.id, REASON)
    world.at(world.day_end(ready, session) - ONE_SECOND)
    assert await world.checkin_tick.expire_disputes() == 0
    world.at(world.day_end(ready, session))
    events = len(world.events)

    assert await world.checkin_tick.expire_disputes() == 1
    row = world.row(session.id)
    assert (row.status, row.missed_reason) == ("missed", "dispute_expired")
    assert world.event_types()[events:] == ["session_missed"]
    first_run = state(world)

    assert await world.checkin_tick.expire_disputes() == 0
    assert await world.checkin_tick.expire_dispute(session.id) is False
    assert state(world) == first_run


async def test_mark_missed_is_idempotent(world: CheckInWorld, ready: Pair) -> None:
    session = first_session(world, ready.a)
    world.at(world.day_end(ready, session))
    events = len(world.events)

    assert await world.checkin_tick.mark_missed() == 1  # only Monday's session has a day end
    row = world.row(session.id)
    assert (row.status, row.missed_reason, row.missed_at) == (
        "missed",
        "day_ended",
        world.clock.at,
    )
    assert world.event_types()[events:] == ["session_missed"]
    first_run = state(world)

    assert await world.checkin_tick.mark_missed() == 0
    assert await world.checkin_tick.mark_missed_session(session.id) is False
    assert state(world) == first_run


async def test_auto_approve_is_idempotent(world: CheckInWorld, ready: Pair) -> None:
    session = await submitted(world, ready.a, first_session(world, ready.a))
    assert session.ended_at is not None
    world.at(session.ended_at + timedelta(hours=world.settings.verify_timeout_hours))
    events = len(world.events)

    assert await world.checkin_tick.auto_approve() == 1
    assert world.event_types()[events:] == ["session_verified"]
    first_run = state(world)

    assert await world.checkin_tick.auto_approve() == 0
    assert await world.checkin_tick.auto_approve_session(session.id) is False
    assert state(world) == first_run


async def test_close_weeks_is_idempotent(world: CheckInWorld, ready: Pair) -> None:
    world.at(world.week_end(ready))
    assert await world.checkin_tick.mark_missed() == 5
    _rescue_windows_end(world, ready)
    week = world.week_record(ready)
    events = len(world.events)

    assert await world.checkin_tick.close_weeks() == 1
    closed = world.week_record(ready)
    assert (closed.status, closed.streak_after, closed.closed_at) == (
        "failed",
        0,
        world.clock.at,
    )
    assert world.event_types()[events:] == ["week_closed"]
    assert len(world.planning_store.tables.forfeits) == 2
    first_run = state(world)

    assert await world.checkin_tick.close_weeks() == 0
    assert await world.checkin_tick.close_week(week.id) is False
    assert state(world) == first_run


# --- auto-approve (AC-5.3) -------------------------------------------------------------------


async def test_auto_approve_at_the_verify_timeout_marks_the_verdict_auto(
    world: CheckInWorld, ready: Pair
) -> None:
    session = await submitted(world, ready.a, first_session(world, ready.a))
    assert session.ended_at is not None
    deadline = session.ended_at + timedelta(hours=world.settings.verify_timeout_hours)
    world.at(deadline - ONE_SECOND)
    assert await world.checkin_tick.auto_approve() == 0
    assert await world.checkin_tick.auto_approve_session(session.id) is False  # too early
    assert world.row(session.id).status == "submitted"

    world.at(deadline)
    outbox = len(world.outbox.tables.rows)
    assert await world.checkin_tick.auto_approve() == 1
    row = world.row(session.id)
    assert (row.status, row.verdict_source, row.verified_by, row.verified_at) == (
        "verified",
        "auto",
        None,
        deadline,
    )
    assert row.check_in_mode == "manual" and row.snap_count == 0
    payload = dict(world.events[-1].payload)
    assert payload["by"] is None and payload["source"] == "auto"
    assert len(world.outbox.tables.rows) == outbox  # no push for an automatic verdict


# --- mark-missed (AC-5.5) --------------------------------------------------------------------


async def test_a_planned_session_is_missed_at_its_local_day_end_not_before(
    world: CheckInWorld, ready: Pair
) -> None:
    session = first_session(world, ready.a)
    day_end = world.day_end(ready, session)
    # The next local midnight in the pact's zone: Tuesday 00:00 Copenhagen is 23:00 UTC.
    assert day_end.hour == 23 and day_end.date() == session.scheduled_day
    world.at(day_end - ONE_SECOND)
    assert await world.checkin_tick.mark_missed() == 0
    assert world.row(session.id).status == "planned"
    world.at(day_end)
    assert await world.checkin_tick.mark_missed() == 1
    assert world.row(session.id).status == "missed"


async def test_a_live_session_continues_at_the_day_end(world: CheckInWorld, ready: Pair) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    await world.checkin.start(ready.a, session.id)
    world.at(world.day_end(ready, session))
    assert await world.checkin_tick.mark_missed() == 0
    assert await world.checkin_tick.mark_missed_session(session.id) is False
    assert world.row(session.id).status == "live"


async def test_a_paused_pact_is_skipped(world: CheckInWorld, ready: Pair) -> None:
    session = first_session(world, ready.a)
    world.at(world.day_end(ready, session))
    pact = world.pact_store.tables.pacts[ready.pact_id]
    world.pact_store.tables.pacts[ready.pact_id] = replace(pact, status="paused")
    assert await world.checkin_tick.mark_missed() == 0
    assert await world.checkin_tick.mark_missed_session(session.id) is False
    assert world.row(session.id).status == "planned"


# --- week close, streak and forfeits (AC-5.7, AC-5.8) ----------------------------------------


async def test_a_week_does_not_close_before_its_end_or_while_a_session_is_open(
    world: CheckInWorld, ready: Pair
) -> None:
    await _verify_week(world, ready)
    world.at(world.week_end(ready) - ONE_SECOND)
    assert await world.checkin_tick.close_weeks() == 0
    week = world.week_record(ready)
    assert await world.checkin_tick.close_week(week.id) is False  # too early
    assert world.week_record(ready).status == "locked"

    # One session back to submitted: the week is not counted while it is open.
    last = world.sessions_of(ready.a)[-1]
    world.planning_store.tables.sessions[last.id] = replace(last, status="submitted")
    world.at(world.week_end(ready))
    assert await world.checkin_tick.close_weeks() == 0
    assert world.week_record(ready).status == "locked"


async def test_a_week_where_every_member_meets_target_succeeds(
    world: CheckInWorld, ready: Pair
) -> None:
    await _verify_week(world, ready)
    world.at(world.week_end(ready))
    events = len(world.events)
    outbox = len(world.outbox.tables.rows)

    assert await world.checkin_tick.close_weeks() == 1
    week = world.week_record(ready)
    assert (week.status, week.streak_after) == ("succeeded", 1)
    assert world.planning_store.tables.forfeits == {}
    assert world.event_types()[events:] == ["week_closed"]
    payload = dict(world.events[-1].payload)
    assert (payload["outcome"], payload["streak"], payload["short"]) == ("succeeded", 1, [])
    assert len(world.outbox.tables.rows) == outbox  # no push at week close
    view = await world.planning.week(ready.a, ready.pact_id, FIRST)
    assert (view.status, view.streak, view.closed_at) == ("succeeded", 1, world.clock.at)


async def test_one_member_short_fails_the_week_with_one_forfeit_entry(
    world: CheckInWorld, ready: Pair
) -> None:
    await _verified(world, ready, ready.a, FIRST)  # A: 3 of 3
    b_sessions = world.sessions_of(ready.b)
    done = await submitted(world, ready.b, b_sessions[0])
    await world.checkin.approve(ready.a, done.id)  # B: 1 of 2, the second never started
    world.at(world.week_end(ready))
    assert await world.checkin_tick.mark_missed() == 1
    _rescue_windows_end(world, ready)

    assert await world.checkin_tick.close_weeks() == 1
    week = world.week_record(ready)
    assert (week.status, week.streak_after) == ("failed", 0)
    entries = list(world.planning_store.tables.forfeits.values())
    assert len(entries) == 1
    entry = entries[0]
    assert (entry.user_id, entry.creditor_id, entry.forfeit_text, entry.pact_week_id) == (
        ready.b,
        ready.a,
        FORFEIT,
        week.id,
    )
    payload = dict(world.events[-1].payload)
    assert payload["short"] == [str(ready.b)]
    assert FORFEIT not in str(payload)


async def test_the_stored_streak_replays_from_the_outcomes(world: CheckInWorld, pair: Pair) -> None:
    # Week one fails (nothing done), week two succeeds: the streak is 0, then 1, and fold_streak
    # over the closed weeks' outcomes gives the last stored streak.
    await planned(world, pair, SECOND)
    await locked_week(world, pair)
    world.at(world.week_end(pair))
    await world.checkin_tick.mark_missed()
    _rescue_windows_end(world, pair)
    assert await world.checkin_tick.close_weeks() == 1
    world.at(world.lock_instant(pair, SECOND))
    await world.tick.auto_plan_due()
    assert await world.tick.lock_due() == 1
    await _verify_week(world, pair, SECOND)
    world.at(world.week_end(pair, SECOND))
    assert await world.checkin_tick.close_weeks() == 1

    weeks = [world.week_record(pair, FIRST), world.week_record(pair, SECOND)]
    assert [(w.status, w.streak_after) for w in weeks] == [("failed", 0), ("succeeded", 1)]
    outcomes = [WeekOutcome(w.status) for w in weeks]
    assert fold_streak(outcomes) == weeks[-1].streak_after


async def test_the_streak_grows_from_the_previous_week_and_resets_on_a_failure(
    world: CheckInWorld, pair: Pair
) -> None:
    # Weeks one and two succeed, week three (auto-planned, nothing done) fails: the streak reads
    # the previous closed week's stored streak, 1 then 2, and falls back to 0 (AC-5.8).
    third = SECOND + timedelta(weeks=1)
    await planned(world, pair, SECOND)
    await locked_week(world, pair)
    await _verify_week(world, pair)
    world.at(world.week_end(pair))
    assert await world.checkin_tick.close_weeks() == 1
    world.at(world.lock_instant(pair, SECOND))
    await world.tick.auto_plan_due()
    assert await world.tick.lock_due() == 1
    await _verify_week(world, pair, SECOND)
    world.at(world.week_end(pair, SECOND))
    assert await world.checkin_tick.close_weeks() == 1

    weeks = [world.week_record(pair, FIRST), world.week_record(pair, SECOND)]
    assert [w.streak_after for w in weeks] == [1, 2]
    view = await world.planning.week(pair.a, pair.pact_id, SECOND)
    assert (view.status, view.streak) == ("succeeded", 2)
    assert dict(world.events[-1].payload)["streak"] == 2

    world.at(world.lock_instant(pair, third))
    await world.tick.auto_plan_due()
    assert await world.tick.lock_due() == 1
    world.at(world.week_end(pair, third))
    await world.checkin_tick.mark_missed()
    _rescue_windows_end(world, pair, third)
    assert await world.checkin_tick.close_weeks() == 1
    closed = world.week_record(pair, third)
    assert (closed.status, closed.streak_after) == ("failed", 0)
    outcomes = [WeekOutcome(w.status) for w in [*weeks, closed]]
    assert fold_streak(outcomes) == 0


async def test_a_week_waits_for_an_earlier_open_week(world: CheckInWorld, pair: Pair) -> None:
    # Week one keeps a live session (never ended, the auto-end step not run); week two is done.
    await planned(world, pair, SECOND)
    await locked_week(world, pair)
    session = first_session(world, pair.a)
    world.at(session.slot_start_at)
    await world.checkin.start(pair.a, session.id)
    world.at(world.lock_instant(pair, SECOND))
    await world.tick.auto_plan_due()
    assert await world.tick.lock_due() == 1
    world.at(world.week_end(pair, SECOND))
    await world.checkin_tick.mark_missed()
    second = world.week_record(pair, SECOND)
    assert all(
        s.status == "missed"
        for s in world.planning_store.tables.sessions.values()
        if s.pact_week_id == second.id
    )

    assert await world.checkin_tick.close_weeks() == 0
    assert world.week_record(pair, FIRST).status == "locked"
    assert world.week_record(pair, SECOND).status == "locked"


# --- isolation and completion after the last week (W12a) ------------------------------------


async def test_a_candidate_that_raises_is_skipped_and_counted_by_class(
    world: CheckInWorld, ready: Pair, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Two candidates at Tuesday's day end: A's Monday and B's Tuesday session. A's command raises
    # an unexpected error; it is rolled back and counted, and B's is still missed (W12a decision 2).
    monday = first_session(world, ready.a)
    tuesday = first_session(world, ready.b)
    world.at(world.day_end(ready, tuesday))
    store = world.planning_store
    real = store.update_session_progress

    async def failing(session: PlannedSessionRecord) -> None:
        if session.id == monday.id:
            raise RuntimeError("synthetic fault")
        await real(session)

    monkeypatch.setattr(store, "update_session_progress", failing)
    events = len(world.events)

    assert await world.checkin_tick.mark_missed() == 1
    assert world.row(tuesday.id).status == "missed"
    assert world.row(monday.id).status == monday.status
    assert world.event_types()[events:] == ["session_missed"]
    assert world.checkin_tick.take_failures() == ["RuntimeError"]
    assert world.checkin_tick.take_failures() == []

    # The next beat retries it once the fault is gone (AC-X3: the other is not missed twice).
    monkeypatch.setattr(store, "update_session_progress", real)
    assert await world.checkin_tick.mark_missed() == 1
    assert world.row(monday.id).status == "missed"
    assert world.checkin_tick.take_failures() == []


async def test_the_pact_completes_only_after_its_last_week_closes(world: CheckInWorld) -> None:
    pair = await world.pair(length_weeks=1)
    await locked_week(world, pair)
    await _verify_week(world, pair)
    world.at(world.week_end(pair))
    pact = world.pact_store.tables.pacts[pair.pact_id]
    assert pact.ends_at == world.clock.at  # the pact ends where its only week ends

    # its week is still locked: refused weeks_open, which is not a failure
    report = await world.pacts.complete_ended()
    assert (report.done, report.failures) == (0, ())
    assert world.pact_store.tables.pacts[pair.pact_id].status == "active"
    assert await world.checkin_tick.close_weeks() == 1
    week = world.week_record(pair)
    assert (week.status, week.streak_after) == ("succeeded", 1)
    report = await world.pacts.complete_ended()
    assert (report.done, report.failures) == (1, ())
    assert world.pact_store.tables.pacts[pair.pact_id].status == "completed"
    assert world.event_types()[-2:] == ["week_closed", "pact_completed"]
    first_run = state(world)

    assert await world.checkin_tick.close_weeks() == 0
    assert (await world.pacts.complete_ended()).done == 0
    assert state(world) == first_run
