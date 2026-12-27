"""The partner's rescue claim and the rescue row's life on the fakes (W7c; AC-5.6, AC-X2, AC-X7).

A rescue is its own manual session (cotraining-D8): the claim inserts it, the landed start, end,
approve and dispute run it, and the approval that verifies it flips the original to ``rescued``.
"""

from __future__ import annotations

import uuid
from datetime import timedelta

import pytest

from cotraining.app.planning.model import PlanningConflict, PlanningNotFound
from tests.app.checkin_support import CheckInWorld, state
from tests.app.planning_support import FIRST, Pair
from tests.app.rescue_support import (
    finish,
    locked_week_days,
    missed_at_day_end,
    offers,
    planned_rows,
    rescue_rows,
)

ONE_SECOND = timedelta(seconds=1)
REASON = "reason-synthetic: no proof of the run"


@pytest.fixture
def world() -> CheckInWorld:
    return CheckInWorld()


@pytest.fixture
async def ready(world: CheckInWorld) -> Pair:
    pair = await world.pair()
    await locked_week_days(world, pair)
    return pair


async def _refused(world: CheckInWorld, code: str, user: uuid.UUID, session_id: uuid.UUID) -> None:
    before = state(world)
    with pytest.raises(PlanningConflict) as caught:
        await world.checkin.rescue(user, session_id)
    assert caught.value.code == code
    assert state(world) == before  # a refusal writes nothing


async def test_the_partner_claims_a_due_rescue_session(world: CheckInWorld, ready: Pair) -> None:
    missed = await missed_at_day_end(world, ready, planned_rows(world, ready.a)[0])
    assert missed.missed_at is not None
    world.at(missed.missed_at + timedelta(hours=2))
    events = len(world.events)

    view = await world.checkin.rescue(ready.b, missed.id)

    assert (view.user_id, view.status, view.rescue_of) == (ready.b, "due", missed.id)
    assert view.pact_week_id == missed.pact_week_id
    assert view.slot_start_at == world.clock.at
    assert view.scheduled_day == world.clock.at.astimezone(ready.tz).date()
    assert view.label == ""
    assert world.event_types()[events:] == ["rescue_claimed"]
    payload = dict(world.events[-1].payload)
    assert payload == {
        "pact_id": str(ready.pact_id),
        "user_id": str(ready.b),
        "session_id": str(view.id),
        "rescue_of": str(missed.id),
        "owner_id": str(ready.b),
        "missed_owner_id": str(ready.a),
        "claimed_at": world.clock.at.isoformat(),
    }
    # Planning never sees the rescue row: B's plan is still two sessions.
    week = await world.planning.week(ready.b, ready.pact_id, FIRST)
    b_plan = next(p for p in week.plans if p.user_id == ready.b)
    assert len(b_plan.sessions) == 2
    # The original stays missed until the rescue row is verified.
    assert world.row(missed.id).status == "missed"


async def test_the_owner_cannot_rescue_their_own_miss(world: CheckInWorld, ready: Pair) -> None:
    missed = await missed_at_day_end(world, ready, planned_rows(world, ready.a)[0])
    await _refused(world, "owner_cannot_rescue", ready.a, missed.id)


async def test_a_non_member_gets_not_found(world: CheckInWorld, ready: Pair) -> None:
    missed = await missed_at_day_end(world, ready, planned_rows(world, ready.a)[0])
    stranger = await world.user("c")
    with pytest.raises(PlanningNotFound):
        await world.checkin.rescue(stranger, missed.id)


async def test_only_a_missed_planned_session_is_rescuable(world: CheckInWorld, ready: Pair) -> None:
    first = planned_rows(world, ready.a)[0]
    await _refused(world, "not_rescuable", ready.b, first.id)  # still planned
    missed = await missed_at_day_end(world, ready, first)
    rescue = await world.checkin.rescue(ready.b, missed.id)
    await _refused(world, "not_rescuable", ready.a, rescue.id)  # a rescue row is never rescued


async def test_one_rescue_per_missed_session(world: CheckInWorld, ready: Pair) -> None:
    missed = await missed_at_day_end(world, ready, planned_rows(world, ready.a)[0])
    await world.checkin.rescue(ready.b, missed.id)
    await _refused(world, "already_rescued", ready.b, missed.id)


async def test_at_most_rescues_per_week(world: CheckInWorld, ready: Pair) -> None:
    first, second = planned_rows(world, ready.a)[:2]
    missed = await missed_at_day_end(world, ready, first)
    await world.checkin.rescue(ready.b, missed.id)
    other = await missed_at_day_end(world, ready, second)
    await _refused(world, "no_rescue_available", ready.b, other.id)
    assert len(rescue_rows(world)) == world.settings.rescues_per_week


async def test_the_claim_must_come_within_the_rescue_window(
    world: CheckInWorld, ready: Pair
) -> None:
    missed = await missed_at_day_end(world, ready, planned_rows(world, ready.a)[0])
    assert missed.missed_at is not None
    deadline = missed.missed_at + timedelta(hours=world.settings.rescue_window_hours)
    world.at(deadline)
    await _refused(world, "window_closed", ready.b, missed.id)
    world.at(deadline - ONE_SECOND)
    view = await world.checkin.rescue(ready.b, missed.id)
    assert view.rescue_of == missed.id


async def test_a_verified_rescue_flips_the_original_in_one_event(
    world: CheckInWorld, ready: Pair
) -> None:
    missed = await missed_at_day_end(world, ready, planned_rows(world, ready.a)[0])
    assert missed.missed_at is not None
    world.at(missed.missed_at + timedelta(hours=1))
    rescue = await world.checkin.rescue(ready.b, missed.id)
    done = await finish(world, ready.b, rescue.id, rescue.slot_start_at)
    assert done.status == "submitted"
    events = len(world.events)

    view = await world.checkin.approve(ready.a, rescue.id)  # the missed member verifies it

    assert view.status == "verified"
    assert world.row(missed.id).status == "rescued"
    assert world.event_types()[events:] == ["session_verified"]
    payload = dict(world.events[-1].payload)
    assert payload["session_id"] == str(rescue.id)
    assert payload["rescued_session_id"] == str(missed.id)


async def test_the_rescuer_cannot_verify_their_own_rescue(world: CheckInWorld, ready: Pair) -> None:
    missed = await missed_at_day_end(world, ready, planned_rows(world, ready.a)[0])
    rescue = await world.checkin.rescue(ready.b, missed.id)
    await finish(world, ready.b, rescue.id, rescue.slot_start_at)
    with pytest.raises(PlanningConflict) as caught:
        await world.checkin.approve(ready.b, rescue.id)
    assert caught.value.code == "owner_cannot_verify"
    assert world.row(missed.id).status == "missed"


async def test_a_failed_rescue_leaves_the_original_missed_and_uses_the_allowance(
    world: CheckInWorld, ready: Pair
) -> None:
    first, second = planned_rows(world, ready.a)[:2]
    missed = await missed_at_day_end(world, ready, first)
    rescue = await world.checkin.rescue(ready.b, missed.id)
    await finish(world, ready.b, rescue.id, rescue.slot_start_at)
    await world.checkin.dispute(ready.a, rescue.id, REASON)
    at = world.clock.at + ONE_SECOND
    await finish(world, ready.b, rescue.id, at)  # the one re-proof
    before = offers(world)
    await world.checkin.dispute(ready.a, rescue.id, REASON)

    assert world.row(rescue.id).status == "missed"
    assert world.row(missed.id).status == "missed"
    assert offers(world) == before  # a rescue row's miss offers nothing
    other = await missed_at_day_end(world, ready, second)
    await _refused(world, "no_rescue_available", ready.b, other.id)


async def test_a_member_end_below_the_minimum_offers_the_rescue(
    world: CheckInWorld, ready: Pair
) -> None:
    session = planned_rows(world, ready.a)[0]
    world.at(session.slot_start_at)
    await world.checkin.start(ready.a, session.id)
    world.at(world.clock.at + timedelta(minutes=world.settings.session_min_minutes) - ONE_SECOND)
    await world.checkin.end(ready.a, session.id)

    assert world.row(session.id).status == "missed"
    assert offers(world) == [(ready.b, f"session_missed:{session.id}:{ready.b}")]


async def test_a_second_dispute_offers_the_rescue_to_the_owners_partner(
    world: CheckInWorld, ready: Pair
) -> None:
    session = planned_rows(world, ready.b)[0]
    done = await finish(world, ready.b, session.id, session.slot_start_at)
    await world.checkin.dispute(ready.a, done.id, REASON)
    await finish(world, ready.b, session.id, world.clock.at + ONE_SECOND)
    events = len(world.events)
    await world.checkin.dispute(ready.a, session.id, REASON)

    assert world.row(session.id).status == "missed"
    assert world.event_types()[events:] == ["session_missed"]  # one event (AC-X2)
    # The partner of the missed session's owner is A, who also disputed it: A may rescue it.
    assert offers(world) == [(ready.a, f"session_missed:{session.id}:{ready.a}")]


async def test_no_offer_once_the_weeks_rescue_is_used(world: CheckInWorld, ready: Pair) -> None:
    first, second = planned_rows(world, ready.a)[:2]
    missed = await missed_at_day_end(world, ready, first)
    await world.checkin.rescue(ready.b, missed.id)
    before = offers(world)
    await missed_at_day_end(world, ready, second)
    assert offers(world) == before


async def test_a_claim_late_in_the_window_verified_after_it_counts(
    world: CheckInWorld, ready: Pair
) -> None:
    missed = await missed_at_day_end(world, ready, planned_rows(world, ready.a)[0])
    assert missed.missed_at is not None
    window = timedelta(hours=world.settings.rescue_window_hours)
    world.at(missed.missed_at + window - timedelta(hours=1))  # hour 23 of 24
    rescue = await world.checkin.rescue(ready.b, missed.id)
    await finish(world, ready.b, rescue.id, rescue.slot_start_at)
    world.at(missed.missed_at + window + timedelta(hours=16))  # hour 40
    await world.checkin.approve(ready.a, rescue.id)
    assert world.row(missed.id).status == "rescued"
