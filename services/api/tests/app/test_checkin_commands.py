"""The manual check-in commands on the fakes (cotraining-D8; AC-5.1, AC-4.15, AC-X2, D6).

Start and end by the owner, approve and dispute by the partner only. Every successful command
writes exactly one event; every refusal writes nothing at all: no event, no row, no outbox row.
Nothing is sent: the outbox only holds the messages.
"""

from __future__ import annotations

import copy
from collections.abc import Awaitable, Callable
from datetime import UTC, timedelta

import pytest

from cotraining.app.checkin.commands import PlanningLiveSessions
from cotraining.app.outbox import dedupe_key
from cotraining.app.planning.model import PlanningConflict, PlanningNotFound
from cotraining.domain import push_copy
from cotraining.domain.push_copy import Trigger
from tests.app.checkin_support import CheckInWorld, first_session, locked_week, submitted
from tests.app.planning_support import Pair, planned

ONE_SECOND = timedelta(seconds=1)
REASON = "reason-synthetic: no proof of the run"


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


async def _refused(
    world: CheckInWorld,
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


def _outbox(world: CheckInWorld) -> list[tuple[str, object, str]]:
    return sorted(
        (r.message.kind, r.message.user_id, r.message.dedupe_key)
        for r in world.outbox.tables.rows.values()
    )


# --- start ---------------------------------------------------------------------------------


async def test_a_start_at_slot_time_is_live_manual_with_no_snap(
    world: CheckInWorld, ready: Pair
) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    events = len(world.events)
    outbox = _outbox(world)

    view = await world.checkin.start(ready.a, session.id)

    assert view.status == "live"
    assert view.check_in_mode == "manual"
    assert view.snap_count == 0
    assert view.started_at == session.slot_start_at
    assert world.event_types()[events:] == ["session_started"]
    payload = dict(world.events[-1].payload)
    assert payload["session_id"] == str(session.id)
    assert payload["mode"] == "manual"
    assert payload["reproof"] is False
    assert "label" not in str(payload)
    # W12a: a Start tells the partner (session_started), keyed by session, and nobody else.
    assert _outbox(world) == sorted(
        [*outbox, ("session_started", ready.b, f"session_started:{session.id}:{ready.b}")]
    )


async def test_a_manual_start_records_no_consent_even_when_one_is_given(
    world: CheckInWorld, ready: Pair
) -> None:
    # W15a characterisation: the manual Start has no camera, so no consent key in its event.
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)

    view = await world.checkin.start(
        ready.a, session.id, consent_version="s1-1", consent_locale="da"
    )

    assert view.check_in_mode == "manual"
    payload = dict(world.events[-1].payload)
    assert "consent_version" not in payload
    assert "consent_locale" not in payload


async def test_a_start_tells_the_partner_once_and_a_reproof_adds_nothing(
    world: CheckInWorld, ready: Pair
) -> None:
    # W12a (AC-7.2): session_started goes to the partner at once, also for the manual mode, with
    # the partner named; a re-proof's Start shares the first key, so it adds no second push.
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    before = _outbox(world)
    await world.checkin.start(ready.a, session.id)
    added = sorted(set(_outbox(world)) - set(before))
    key = dedupe_key(Trigger.session_started, session.id, ready.b)
    assert added == [("session_started", ready.b, key)]
    row = next(r for r in world.outbox.rows if r.message.dedupe_key == key)
    assert row.message.payload["quiet"] == "hold"
    assert row.message.payload["body"] == push_copy.render(
        Trigger.session_started, "da", 0, "user-synthetic-a"
    )
    assert row.message.send_after == session.slot_start_at.astimezone(UTC)

    world.at(session.slot_start_at + timedelta(minutes=world.settings.session_min_minutes))
    await world.checkin.end(ready.a, session.id)
    await world.checkin.dispute(ready.b, session.id, REASON)
    world.at(world.clock.at + timedelta(minutes=5))
    before = _outbox(world)
    await world.checkin.start(ready.a, session.id)  # the one re-proof
    assert _outbox(world) == before


async def test_session_started_rotates_its_copy_per_partner(
    world: CheckInWorld, ready: Pair
) -> None:
    # W12a (AC-7.2): the second Start's push to the partner takes the next variant.
    first, second = world.sessions_of(ready.a)[:2]
    for session in (first, second):
        world.at(session.slot_start_at)
        await world.checkin.start(ready.a, session.id)
        world.at(session.slot_start_at + timedelta(minutes=world.settings.session_min_minutes))
        await world.checkin.end(ready.a, session.id)
    bodies = [
        r.message.payload["body"] for r in world.outbox.rows if r.message.kind == "session_started"
    ]
    assert bodies == [
        push_copy.render(Trigger.session_started, "da", i, "user-synthetic-a") for i in (0, 1)
    ]


async def test_a_start_before_the_slot_is_too_early(world: CheckInWorld, ready: Pair) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at - ONE_SECOND)
    await _refused(world, lambda: world.checkin.start(ready.a, session.id), code="too_early")


async def test_a_start_at_the_day_end_is_window_closed(world: CheckInWorld, ready: Pair) -> None:
    session = first_session(world, ready.a)
    world.at(world.day_end(ready, session))
    await _refused(world, lambda: world.checkin.start(ready.a, session.id), code="window_closed")


async def test_only_the_owner_starts_and_ends(world: CheckInWorld, ready: Pair) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    await _refused(
        world, lambda: world.checkin.start(ready.b, session.id), code="not_session_owner"
    )
    await world.checkin.start(ready.a, session.id)
    await _refused(world, lambda: world.checkin.end(ready.b, session.id), code="not_session_owner")


async def test_no_start_before_the_week_locks(world: CheckInWorld, pair: Pair) -> None:
    await planned(world, pair)
    session = first_session(world, pair.a)
    world.at(session.slot_start_at - timedelta(days=2))
    await _refused(world, lambda: world.checkin.start(pair.a, session.id), code="week_not_locked")
    # The partner may not even see the session before the lock (AC-X7).
    await _refused(world, lambda: world.checkin.start(pair.b, session.id), PlanningNotFound)


# --- end -----------------------------------------------------------------------------------


async def test_an_end_from_the_minimum_submits_and_asks_the_partner(
    world: CheckInWorld, ready: Pair
) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    await world.checkin.start(ready.a, session.id)
    ended = session.slot_start_at + timedelta(minutes=world.settings.session_min_minutes)
    world.at(ended)
    events = len(world.events)
    before = _outbox(world)

    view = await world.checkin.end(ready.a, session.id)

    assert view.status == "submitted"
    assert view.ended_at == ended
    assert view.snap_count == 0
    assert world.event_types()[events:] == ["session_submitted"]
    assert dict(world.events[-1].payload)["auto_ended"] is False
    added = sorted(set(_outbox(world)) - set(before))
    key = dedupe_key(Trigger.session_finished, session.id, ready.b)
    assert added == [("session_finished", ready.b, key)]


async def test_an_end_below_the_minimum_is_missed(world: CheckInWorld, ready: Pair) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    await world.checkin.start(ready.a, session.id)
    world.at(session.slot_start_at + timedelta(minutes=world.settings.session_min_minutes))
    world.at(world.clock.at - ONE_SECOND)
    before = _outbox(world)

    view = await world.checkin.end(ready.a, session.id)

    assert view.status == "missed"
    assert view.missed_reason == "below_minimum"
    assert world.events[-1].type == "session_missed"
    # The only push is the rescue offer to the partner (W7c, AC-5.6).
    added = [row for row in _outbox(world) if row not in before]
    assert [(row[0], row[1]) for row in added] == [("session_missed", ready.b)]


async def test_a_late_end_is_capped_at_the_maximum_length(world: CheckInWorld, ready: Pair) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    await world.checkin.start(ready.a, session.id)
    limit = session.slot_start_at + timedelta(hours=world.settings.session_max_hours)
    world.at(limit + timedelta(minutes=30))
    view = await world.checkin.end(ready.a, session.id)
    assert view.status == "submitted"
    assert view.ended_at == limit


async def test_an_end_of_a_session_not_live_is_refused(world: CheckInWorld, ready: Pair) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    await _refused(world, lambda: world.checkin.end(ready.a, session.id), code="illegal_transition")


# --- approve and dispute (AC-5.1) ------------------------------------------------------------


async def test_the_owner_can_never_approve_or_dispute_their_own_session(
    world: CheckInWorld, ready: Pair
) -> None:
    # AC-5.1: only the partner verifies. The owner's verdict writes no event, no row change and
    # no outbox row.
    session = await submitted(world, ready.a, first_session(world, ready.a))
    await _refused(
        world, lambda: world.checkin.approve(ready.a, session.id), code="owner_cannot_verify"
    )
    await _refused(
        world,
        lambda: world.checkin.dispute(ready.a, session.id, REASON),
        code="owner_cannot_verify",
    )
    assert world.row(session.id).status == "submitted"


async def test_the_partner_approves_with_one_event(world: CheckInWorld, ready: Pair) -> None:
    session = await submitted(world, ready.a, first_session(world, ready.a))
    world.at(world.clock.at + timedelta(hours=1))
    events = len(world.events)
    before = _outbox(world)

    view = await world.checkin.approve(ready.b, session.id)

    assert view.status == "verified"
    assert view.verdict_source == "partner"
    assert view.verified_at == world.clock.at
    assert world.row(session.id).verified_by == ready.b
    assert world.event_types()[events:] == ["session_verified"]
    payload = dict(world.events[-1].payload)
    assert payload["by"] == str(ready.b)
    assert payload["source"] == "partner"
    added = sorted(set(_outbox(world)) - set(before))
    key = dedupe_key(Trigger.proof_approved, session.id, ready.a)
    assert added == [("proof_approved", ready.a, key)]
    # A second approval is refused: the session is verified (terminal).
    await _refused(world, lambda: world.checkin.approve(ready.b, session.id), code="terminal_state")


@pytest.mark.parametrize("reason", ["", "   "])
async def test_a_dispute_needs_a_reason(world: CheckInWorld, ready: Pair, reason: str) -> None:
    session = await submitted(world, ready.a, first_session(world, ready.a))
    await _refused(
        world,
        lambda: world.checkin.dispute(ready.b, session.id, reason),
        code="reason_required",
    )


async def test_the_partner_disputes_with_one_event_and_no_text_in_it(
    world: CheckInWorld, ready: Pair
) -> None:
    session = await submitted(world, ready.a, first_session(world, ready.a))
    events = len(world.events)
    before = _outbox(world)

    view = await world.checkin.dispute(ready.b, session.id, f"  {REASON}  ")

    assert view.status == "disputed"
    assert view.dispute_reason == REASON
    assert world.row(session.id).disputed_at == world.clock.at
    assert world.event_types()[events:] == ["session_disputed"]
    assert "reason-synthetic" not in str(dict(world.events[-1].payload))
    added = sorted(set(_outbox(world)) - set(before))
    key = dedupe_key(Trigger.proof_disputed, session.id, ready.a)
    assert added == [("proof_disputed", ready.a, key)]
    # Both members see the reason.
    assert (await world.planning.session(ready.a, session.id)).dispute_reason == REASON


async def test_a_disputed_session_gets_one_re_proof_then_a_second_dispute_misses_it(
    world: CheckInWorld, ready: Pair
) -> None:
    # AC-4.15: one re-proof by a new Start; a second dispute gives missed.
    session = await submitted(world, ready.a, first_session(world, ready.a))
    await world.checkin.dispute(ready.b, session.id, REASON)
    world.at(world.clock.at + timedelta(minutes=5))

    view = await world.checkin.start(ready.a, session.id)
    assert view.status == "live"
    assert view.reproof_count == 1
    assert dict(world.events[-1].payload)["reproof"] is True
    world.at(world.clock.at + timedelta(minutes=world.settings.session_min_minutes))
    assert (await world.checkin.end(ready.a, session.id)).status == "submitted"

    events = len(world.events)
    view = await world.checkin.dispute(ready.b, session.id, REASON)
    assert view.status == "missed"
    assert view.missed_reason == "disputed_again"
    assert world.event_types()[events:] == ["session_missed"]
    assert "reason-synthetic" not in str(dict(world.events[-1].payload))


async def test_no_verdict_from_the_partner_once_the_timeout_ran_out(
    world: CheckInWorld, ready: Pair
) -> None:
    session = await submitted(world, ready.a, first_session(world, ready.a))
    assert session.ended_at is not None
    world.at(session.ended_at + timedelta(hours=world.settings.verify_timeout_hours))
    await _refused(world, lambda: world.checkin.approve(ready.b, session.id), code="window_closed")
    await _refused(
        world, lambda: world.checkin.dispute(ready.b, session.id, REASON), code="window_closed"
    )


async def test_a_verdict_on_a_live_session_is_refused(world: CheckInWorld, ready: Pair) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    await world.checkin.start(ready.a, session.id)
    await _refused(
        world, lambda: world.checkin.approve(ready.b, session.id), code="illegal_transition"
    )


# --- the live-session probe (AC-2.4) -------------------------------------------------------


async def test_a_pact_is_live_while_a_session_is_live(world: CheckInWorld, ready: Pair) -> None:
    probe = PlanningLiveSessions(world.uow)
    session = first_session(world, ready.a)
    assert await probe.is_live(ready.pact_id) is False
    world.at(session.slot_start_at)
    await world.checkin.start(ready.a, session.id)
    assert await probe.is_live(ready.pact_id) is True
    world.at(session.slot_start_at + timedelta(minutes=world.settings.session_min_minutes))
    await world.checkin.end(ready.a, session.id)
    assert await probe.is_live(ready.pact_id) is False
