"""Nudges and call-outs on the fakes (W12a, wp7-triggers-nudges; AC-7.4, AC-X2).

At most ``nudges_per_day`` nudges per partner per local day of the partner, then
``nudge_limit_reached``; a call-out only from ``callout_after_minutes`` after an unstarted slot,
once per session, never one's own. Each accepted command writes one ``partner_nudges`` row, one
outbox row (``hold``) and one event; each refusal writes nothing. Synthetic names, frozen clock.
"""

from __future__ import annotations

import copy
from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import timedelta

import pytest

from cotraining.app.planning.model import PlanningConflict, PlanningNotFound
from cotraining.domain import push_copy
from cotraining.domain.push_copy import Trigger
from cotraining.domain.zone_time import local_date
from tests.app.checkin_support import first_session, locked_week
from tests.app.notify_support import NotifyWorld
from tests.app.planning_support import Pair

ONE_SECOND = timedelta(seconds=1)


@pytest.fixture
def world() -> NotifyWorld:
    return NotifyWorld()


@pytest.fixture
async def pair(world: NotifyWorld) -> Pair:
    return await world.pair()


@pytest.fixture
async def ready(world: NotifyWorld, pair: Pair) -> Pair:
    await locked_week(world, pair)
    return pair


async def _refused(
    world: NotifyWorld,
    call: Callable[[], Awaitable[object]],
    error: type[Exception] = PlanningConflict,
    code: str = "",
) -> None:
    """``call`` raises ``error`` (with ``code``) and writes no row, no push and no event."""
    events = len(world.events)
    nudges = copy.deepcopy(world.nudge_store.tables)
    outbox = copy.deepcopy(world.outbox.tables)
    with pytest.raises(error) as caught:
        await call()
    if code:
        assert isinstance(caught.value, PlanningConflict)
        assert caught.value.code == code
    assert len(world.events) == events
    assert world.nudge_store.tables == nudges
    assert world.outbox.tables == outbox


# --- nudges ---------------------------------------------------------------------------------------


async def test_a_nudge_writes_one_record_one_held_push_and_one_event(
    world: NotifyWorld, pair: Pair
) -> None:
    events = len(world.events)
    view = await world.nudges.nudge(pair.a, pair.pact_id)

    assert view.kind == "nudge"
    assert view.recipient_id == pair.b
    assert view.session_id is None
    (record,) = world.nudge_store.rows
    assert (record.sender_id, record.recipient_id, record.kind) == (pair.a, pair.b, "nudge")
    assert record.local_day == local_date(world.clock.now(), pair.tz)
    (row,) = world.pushes("nudge")
    assert row.message.user_id == pair.b
    assert row.message.dedupe_key == f"nudge:{record.id}:{pair.b}"
    assert row.message.payload["quiet"] == "hold"  # partner-sent: held to 07:00 (AC-7.3)
    assert row.message.payload["body"] == push_copy.render(
        Trigger.nudge, "da", 0, "user-synthetic-a"
    )
    assert world.event_types()[events:] == ["nudge_sent"]
    payload = dict(world.events[-1].payload)
    assert payload == {
        "pact_id": str(pair.pact_id),
        "user_id": str(pair.a),
        "nudge_id": str(record.id),
        "recipient_id": str(pair.b),
        "local_day": record.local_day.isoformat(),
    }


async def test_three_nudges_a_day_then_the_limit(world: NotifyWorld, pair: Pair) -> None:
    for _ in range(world.settings.nudges_per_day):
        await world.nudges.nudge(pair.a, pair.pact_id)
    await _refused(
        world, lambda: world.nudges.nudge(pair.a, pair.pact_id), code="nudge_limit_reached"
    )
    # The limit is per sender: the partner may still nudge back.
    await world.nudges.nudge(pair.b, pair.pact_id)
    bodies = [
        r.message.payload["body"] for r in world.pushes("nudge") if r.message.user_id == pair.b
    ]
    assert bodies == [  # the copy rotates
        push_copy.render(Trigger.nudge, "da", i, "user-synthetic-a") for i in range(3)
    ]


async def test_the_limit_resets_on_the_partners_next_local_day(
    world: NotifyWorld, pair: Pair
) -> None:
    for _ in range(world.settings.nudges_per_day):
        await world.nudges.nudge(pair.a, pair.pact_id)
    today = local_date(world.clock.now(), pair.tz)
    world.at(world.clock.now() + timedelta(days=1))
    assert local_date(world.clock.now(), pair.tz) > today
    await world.nudges.nudge(pair.a, pair.pact_id)
    assert len(world.nudge_store.rows) == world.settings.nudges_per_day + 1


async def test_a_non_member_is_refused_as_not_found(world: NotifyWorld, pair: Pair) -> None:
    stranger = await world.user("c")
    await _refused(world, lambda: world.nudges.nudge(stranger, pair.pact_id), PlanningNotFound)


async def test_a_nudge_in_a_paused_pact_is_refused(world: NotifyWorld, pair: Pair) -> None:
    pact = world.pact_store.tables.pacts[pair.pact_id]
    world.pact_store.tables.pacts[pair.pact_id] = replace(pact, status="paused")
    await _refused(world, lambda: world.nudges.nudge(pair.a, pair.pact_id), code="pact_not_active")


# --- call-outs ------------------------------------------------------------------------------------


async def test_a_call_out_unlocks_at_60_minutes_and_goes_once(
    world: NotifyWorld, ready: Pair
) -> None:
    session = first_session(world, ready.b)
    overdue = timedelta(minutes=world.settings.callout_after_minutes)
    world.at(session.slot_start_at + overdue - ONE_SECOND)
    await _refused(
        world,
        lambda: world.nudges.call_out(ready.a, session.id),
        code="call_out_not_unlocked",
    )

    world.at(session.slot_start_at + overdue)
    events = len(world.events)
    view = await world.nudges.call_out(ready.a, session.id)
    assert (view.kind, view.recipient_id, view.session_id) == ("call_out", ready.b, session.id)
    (row,) = world.pushes("call_out")
    assert row.message.user_id == ready.b
    assert row.message.dedupe_key == f"call_out:{session.id}:{ready.b}"
    assert world.event_types()[events:] == ["call_out_sent"]
    assert dict(world.events[-1].payload)["session_id"] == str(session.id)

    world.at(session.slot_start_at + overdue + timedelta(minutes=5))
    await _refused(
        world,
        lambda: world.nudges.call_out(ready.a, session.id),
        code="call_out_already_sent",
    )


async def test_a_call_out_is_refused_once_the_session_started(
    world: NotifyWorld, ready: Pair
) -> None:
    session = first_session(world, ready.b)
    world.at(session.slot_start_at)
    await world.checkin.start(ready.b, session.id)
    world.at(session.slot_start_at + timedelta(minutes=world.settings.callout_after_minutes))
    await _refused(
        world,
        lambda: world.nudges.call_out(ready.a, session.id),
        code="call_out_not_unlocked",
    )


async def test_a_member_cannot_call_out_their_own_session(world: NotifyWorld, ready: Pair) -> None:
    session = first_session(world, ready.b)
    world.at(session.slot_start_at + timedelta(hours=2))
    await _refused(world, lambda: world.nudges.call_out(ready.b, session.id), code="not_a_partner")


async def test_a_non_member_call_out_is_not_found(world: NotifyWorld, ready: Pair) -> None:
    session = first_session(world, ready.b)
    stranger = await world.user("c")
    world.at(session.slot_start_at + timedelta(hours=2))
    await _refused(world, lambda: world.nudges.call_out(stranger, session.id), PlanningNotFound)


async def test_a_call_out_is_no_nudge_and_does_not_count_against_the_limit(
    world: NotifyWorld, ready: Pair
) -> None:
    session = first_session(world, ready.b)
    world.at(session.slot_start_at + timedelta(minutes=world.settings.callout_after_minutes))
    await world.nudges.call_out(ready.a, session.id)
    for _ in range(world.settings.nudges_per_day):
        await world.nudges.nudge(ready.a, ready.pact_id)
    assert len(world.nudge_store.rows) == world.settings.nudges_per_day + 1
