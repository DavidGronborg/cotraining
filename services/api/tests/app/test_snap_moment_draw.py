"""The draw at Start on the fakes (W12a, wp4-session-start-draw; SPEC AC-4.5, AC-4.6, AC-X2; D6).

A Start that carries ``planned_minutes`` draws the session's 2-3 snap moments with the landed
pure ``draw_moments`` over the injected (here seeded) source and stores them server-side through
the write-only ``uow.snap_moments``, in the Start's one transaction. A Start without it, and every
re-proof, is the manual Start of cotraining-D8, unchanged. A refusal writes nothing: no session
change, no moment, no event. Nothing is scheduled, pushed or captured.
"""

from __future__ import annotations

import copy
from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import UTC, timedelta

import pytest

from cotraining.app.checkin.commands import CheckInService
from cotraining.app.planning.model import PlanningConflict
from cotraining.domain.moment_draw import draw_moments
from tests.app.checkin_support import (
    CONSENT,
    CONSENT_KEYS,
    DRAW_SEED,
    CheckInWorld,
    first_session,
    locked_week,
    submitted,
)
from tests.app.planning_support import Pair
from tests.fakes import SeededRandom

REASON = "reason-synthetic: no proof of the run"
# The pre-slice payload keys of session_started (characterisation of the manual Start).
STARTED_KEYS = {"pact_id", "user_id", "session_id", "owner_id", "mode", "reproof", "started_at"}


@pytest.fixture
def world() -> CheckInWorld:
    return CheckInWorld()


@pytest.fixture
async def ready(world: CheckInWorld) -> Pair:
    pair = await world.pair()
    await locked_week(world, pair)
    return pair


def _planned(world: CheckInWorld) -> int:
    """A planned length in range that fits the maximum count: the longest session allowed."""
    return world.settings.session_max_hours * int(timedelta(hours=1) / timedelta(minutes=1))


async def _refused_writing_nothing(
    world: CheckInWorld, call: Callable[[], Awaitable[object]], code: str
) -> None:
    events = len(world.events)
    tables = copy.deepcopy(world.planning_store.tables)
    moments = dict(world.snap_store.rows)
    with pytest.raises(PlanningConflict) as caught:
        await call()
    assert caught.value.code == code
    assert len(world.events) == events
    assert world.planning_store.tables == tables
    assert world.snap_store.rows == moments


async def test_a_drawn_start_stores_two_or_three_moments_inside_the_margins_and_gaps(
    world: CheckInWorld, ready: Pair
) -> None:
    settings = world.settings
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    planned = _planned(world)

    view = await world.checkin.start(ready.a, session.id, planned, **CONSENT)

    assert view.status == "live"
    assert view.check_in_mode == "camera"
    assert view.snap_count == 0  # counts captures, not moments (W12a decision 4)
    row = world.row(session.id)
    assert row.planned_minutes == planned
    assert row.check_in_mode == "camera"
    stored = world.snap_store.of(session.id)
    assert settings.snaps_per_session_min <= len(stored) <= settings.snaps_per_session_max
    assert [m.seq for m in stored] == list(range(1, len(stored) + 1))
    assert all(m.created_at == session.slot_start_at for m in stored)
    assert len({m.id for m in stored}) == len(stored)
    instants = world.snap_store.drawn(session.id)
    margin = timedelta(minutes=settings.snap_edge_margin_minutes)
    end = session.slot_start_at + timedelta(minutes=planned)
    assert all(session.slot_start_at + margin <= t <= end - margin for t in instants)
    gap = timedelta(minutes=settings.snap_min_gap_minutes)
    assert all(b - a >= gap for a, b in zip(instants, instants[1:], strict=False))
    assert all(t.tzinfo is not None and t.utcoffset() == timedelta(0) for t in instants)


async def test_the_service_draws_from_the_injected_source(world: CheckInWorld, ready: Pair) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    planned = _planned(world)

    await world.checkin.start(ready.a, session.id, planned, **CONSENT)

    expected = draw_moments(SeededRandom(DRAW_SEED), session.slot_start_at, planned, world.settings)
    assert tuple(world.snap_store.drawn(session.id)) == expected


async def test_a_body_less_start_is_the_manual_start_unchanged(
    world: CheckInWorld, ready: Pair
) -> None:
    # cotraining-D8 characterisation: manual, no snap, no moment, the pre-slice event payload.
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    events = len(world.events)

    view = await world.checkin.start(ready.a, session.id)

    assert view.status == "live"
    assert view.check_in_mode == "manual"
    assert view.snap_count == 0
    assert world.row(session.id).planned_minutes is None
    assert world.snap_store.of(session.id) == []
    assert world.event_types()[events:] == ["session_started"]
    payload = dict(world.events[-1].payload)
    assert set(payload) == STARTED_KEYS
    assert payload["mode"] == "manual"
    assert payload["reproof"] is False
    assert payload["started_at"] == session.slot_start_at.isoformat()


@pytest.mark.parametrize("offset", [-1, 1])
async def test_a_planned_length_outside_the_session_bounds_is_refused(
    world: CheckInWorld, ready: Pair, offset: int
) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    edge = world.settings.session_min_minutes if offset < 0 else _planned(world)
    await _refused_writing_nothing(
        world,
        lambda: world.checkin.start(ready.a, session.id, edge + offset, **CONSENT),
        "planned_minutes_out_of_range",
    )
    assert world.row(session.id).status == "planned"


@pytest.mark.parametrize("planned", [0, -5, 10**12])
async def test_absurd_planned_lengths_are_refused_before_the_draw(
    world: CheckInWorld, ready: Pair, planned: int
) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    await _refused_writing_nothing(
        world,
        lambda: world.checkin.start(ready.a, session.id, planned, **CONSENT),
        "planned_minutes_out_of_range",
    )


async def test_a_session_too_short_for_the_minimum_count_is_refused(
    world: CheckInWorld, ready: Pair
) -> None:
    # A margin so wide that even the longest allowed session fits fewer than the minimum.
    planned = _planned(world)
    wide = replace(world.settings, snap_edge_margin_minutes=planned)
    service = CheckInService(
        uow_factory=world.uow,
        clock=world.clock,
        ids=world.ids,
        settings=wide,
        planning=world.planning,
        random=SeededRandom(DRAW_SEED),
    )
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    await _refused_writing_nothing(
        world, lambda: service.start(ready.a, session.id, planned, **CONSENT), "session_too_short"
    )
    assert world.row(session.id).status == "planned"


async def test_a_re_proof_draws_nothing_and_keeps_the_first_moments(
    world: CheckInWorld, ready: Pair
) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    planned = _planned(world)
    await world.checkin.start(ready.a, session.id, planned, **CONSENT)
    first = world.snap_store.of(session.id)
    world.at(session.slot_start_at + timedelta(minutes=world.settings.session_min_minutes))
    await world.checkin.end(ready.a, session.id)
    await world.checkin.dispute(ready.b, session.id, REASON)
    world.at(world.clock.at + timedelta(minutes=world.settings.snap_min_gap_minutes))

    view = await world.checkin.start(ready.a, session.id, planned, **CONSENT)

    assert view.status == "live"
    assert view.reproof_count == 1
    assert view.check_in_mode == "manual"  # the re-proof is the manual Start (W12a decision 6)
    assert world.snap_store.of(session.id) == first
    payload = dict(world.events[-1].payload)
    assert payload["reproof"] is True
    # W15a: the re-proof is manual, so it records no consent even when one is sent.
    assert set(payload) == STARTED_KEYS


async def test_a_camera_start_stores_the_consent_version_and_locale_with_the_time(
    world: CheckInWorld, ready: Pair
) -> None:
    # W15a (AC-4.5, AC-9.5, T8): the session_started payload records the sheet's text version.
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)

    await world.checkin.start(ready.a, session.id, _planned(world), **CONSENT)

    payload = dict(world.events[-1].payload)
    assert payload["consent_version"] == CONSENT["consent_version"]
    assert payload["consent_locale"] == CONSENT["consent_locale"]
    assert payload["started_at"] == session.slot_start_at.isoformat()
    assert payload["mode"] == "camera"


async def test_a_camera_start_without_a_consent_version_is_refused_before_the_draw(
    world: CheckInWorld, ready: Pair
) -> None:
    # W15a decision 2: consent_required from the machine, before any moment, push or event.
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    outbox = len(world.outbox.rows)

    await _refused_writing_nothing(
        world,
        lambda: world.checkin.start(ready.a, session.id, _planned(world)),
        "consent_required",
    )

    assert world.snap_store.rows == {}
    assert len(world.outbox.rows) == outbox
    assert world.row(session.id).status == "planned"


async def test_one_event_per_drawn_start_and_it_carries_no_instant_and_no_count(
    world: CheckInWorld, ready: Pair
) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    events = len(world.events)

    await world.checkin.start(ready.a, session.id, _planned(world), **CONSENT)

    assert world.event_types()[events:] == ["session_started"]
    payload = dict(world.events[-1].payload)
    assert set(payload) == STARTED_KEYS | CONSENT_KEYS
    assert payload["mode"] == "camera"
    text = str(payload)
    for instant in world.snap_store.drawn(session.id):
        assert instant.isoformat() not in text
        assert instant.astimezone(UTC).isoformat() not in text
        assert instant.replace(tzinfo=None).isoformat() not in text
    assert "fire_at" not in text
    assert "moment" not in text


async def test_a_drawn_start_enqueues_one_session_started_row_that_names_no_moment(
    world: CheckInWorld, ready: Pair
) -> None:
    # Round 3 (wp7 on main): wp7's producer is the Start's own push, so a drawn Start writes one
    # event and one outbox row for the partner, due at the Start and never at a moment.
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    events = len(world.events)
    before = {r.message.id for r in world.outbox.rows}

    await world.checkin.start(ready.a, session.id, _planned(world), **CONSENT)

    assert world.event_types()[events:] == ["session_started"]
    assert dict(world.events[-1].payload)["mode"] == "camera"
    added = [r.message for r in world.outbox.rows if r.message.id not in before]
    assert [(m.kind, m.user_id) for m in added] == [("session_started", ready.b)]
    (row,) = added
    assert row.send_after == session.slot_start_at.astimezone(UTC)
    text = f"{row.payload} {row.dedupe_key}"
    drawn = world.snap_store.drawn(session.id)
    assert drawn
    for instant in drawn:
        assert instant.isoformat() not in text
        assert instant.astimezone(UTC).isoformat() not in text
        assert instant.replace(tzinfo=None).isoformat() not in text
    assert "fire_at" not in text
    assert "moment" not in text


async def test_a_second_start_is_refused_by_the_machine_and_draws_nothing(
    world: CheckInWorld, ready: Pair
) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    planned = _planned(world)
    await world.checkin.start(ready.a, session.id, planned, **CONSENT)
    first = world.snap_store.of(session.id)
    events = len(world.events)

    with pytest.raises(PlanningConflict):
        await world.checkin.start(ready.a, session.id, planned, **CONSENT)

    assert world.snap_store.of(session.id) == first
    assert len(world.events) == events


async def test_a_failed_start_rolls_the_moments_back(world: CheckInWorld, ready: Pair) -> None:
    # The moments share the Start's transaction: a failure after the insert leaves none (AC-X2).
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)

    async def broken(_session: object) -> None:
        raise RuntimeError("synthetic failure after the draw")

    world.planning_store.update_session_progress = broken  # type: ignore[method-assign,assignment]
    with pytest.raises(RuntimeError):
        await world.checkin.start(ready.a, session.id, _planned(world), **CONSENT)

    assert world.snap_store.rows == {}
    assert world.row(session.id).status == "planned"


async def test_a_manual_session_still_ends_and_is_approved(
    world: CheckInWorld, ready: Pair
) -> None:
    # The manual path end to end, after the slice (cotraining-D8): start, end, approve.
    session = await submitted(world, ready.a, first_session(world, ready.a))
    assert session.status == "submitted"
    view = await world.checkin.approve(ready.b, session.id)
    assert view.status == "verified"
    assert world.snap_store.rows == {}


async def test_a_drawn_session_ends_like_a_manual_one(world: CheckInWorld, ready: Pair) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    planned = _planned(world)
    await world.checkin.start(ready.a, session.id, planned, **CONSENT)
    world.at(session.slot_start_at + timedelta(minutes=world.settings.session_min_minutes))

    view = await world.checkin.end(ready.a, session.id)

    assert view.status == "submitted"
    assert world.row(session.id).planned_minutes == planned  # round-trips through the tick's write
