"""The manual loop's product events (W12b, wp10-metrics-analytics; AC-10.2 part).

Each committed check-in command records exactly one product event for its actor, after the
commit; a refused command records none; a failing sink fails no command. The sink is a recording
fake with consent granted, so nothing is sent; synthetic members and a test-time key only.
"""

from __future__ import annotations

import secrets
from datetime import UTC, timedelta

import pytest

from cotraining.app.analytics import AnalyticsRecorder, pseudonymise
from cotraining.app.checkin.commands import CheckInService
from cotraining.app.planning.model import PlanningConflict
from tests.app.checkin_support import CONSENT, CheckInWorld, first_session, locked_week, submitted
from tests.app.planning_support import Pair
from tests.app.rescue_support import locked_week_days, missed_at_day_end, planned_rows
from tests.fakes import GrantedConsent, RecordingAnalytics

REASON = "reason-synthetic: no proof of the run"
MANUAL = {"mode": "manual"}


class AnalyticsWorld(CheckInWorld):
    """``CheckInWorld`` whose check-in service records into a ``RecordingAnalytics``."""

    sink: RecordingAnalytics
    pseudonym_material: bytes

    def wire(self, sink: RecordingAnalytics) -> None:
        self.sink = sink
        self.pseudonym_material = secrets.token_bytes(self.settings.signing_key_min_bytes)
        self.checkin = CheckInService(
            uow_factory=self.uow,
            clock=self.clock,
            ids=self.ids,
            settings=self.settings,
            planning=self.planning,
            random=self.random,
            analytics=AnalyticsRecorder(
                sink=sink,
                consent=GrantedConsent(),
                pseudonym_key=self.pseudonym_material,
                clock=self.clock,
            ),
        )

    def captured(self, since: int = 0) -> list[tuple[str, dict[str, str | bool]]]:
        return [(e.value, p) for e, _id, p, _at, _t in self.sink.calls[since:]]


@pytest.fixture
def world() -> AnalyticsWorld:
    world = AnalyticsWorld()
    world.wire(RecordingAnalytics())
    return world


@pytest.fixture
async def ready(world: AnalyticsWorld) -> Pair:
    pair = await world.pair()
    await locked_week(world, pair)
    return pair


async def test_start_records_session_started(world: AnalyticsWorld, ready: Pair) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    await world.checkin.start(ready.a, session.id)
    assert world.captured() == [("session_started", {"mode": "manual", "reproof": False})]


async def test_reproof_start_records_reproof_true(world: AnalyticsWorld, ready: Pair) -> None:
    session = await submitted(world, ready.a, first_session(world, ready.a))
    await world.checkin.dispute(ready.b, session.id, REASON)
    world.at(world.clock.at + timedelta(minutes=5))
    since = len(world.sink.calls)
    await world.checkin.start(ready.a, session.id)
    assert world.captured(since) == [("session_started", {"mode": "manual", "reproof": True})]


def _longest(world: AnalyticsWorld) -> int:
    """A planned length in range that fits the maximum count: the longest session allowed."""
    return world.settings.session_max_hours * int(timedelta(hours=1) / timedelta(minutes=1))


async def test_a_drawn_start_records_camera_and_no_moment(
    world: AnalyticsWorld, ready: Pair
) -> None:
    """W12a union review RT2: a drawn Start reports the mode it wrote, and nothing of a moment."""
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    await world.checkin.start(ready.a, session.id, _longest(world), **CONSENT)
    assert world.captured() == [("session_started", {"mode": "camera", "reproof": False})]
    assert set(world.captured()[0][1]) == {"mode", "reproof"}
    text = str(world.sink.calls)
    drawn = world.snap_store.drawn(session.id)
    assert drawn
    for instant in drawn:
        assert instant.isoformat() not in text
        assert instant.astimezone(UTC).isoformat() not in text
        assert instant.replace(tzinfo=None).isoformat() not in text
    assert "fire_at" not in text
    assert "moment" not in text


async def test_a_reproof_of_a_drawn_session_records_manual(
    world: AnalyticsWorld, ready: Pair
) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    planned = _longest(world)
    await world.checkin.start(ready.a, session.id, planned, **CONSENT)
    world.at(session.slot_start_at + timedelta(minutes=world.settings.session_min_minutes))
    await world.checkin.end(ready.a, session.id)
    await world.checkin.dispute(ready.b, session.id, REASON)
    world.at(world.clock.at + timedelta(minutes=world.settings.snap_min_gap_minutes))
    since = len(world.sink.calls)
    await world.checkin.start(ready.a, session.id, planned, **CONSENT)
    assert world.captured(since) == [("session_started", {"mode": "manual", "reproof": True})]


async def test_end_records_submitted(world: AnalyticsWorld, ready: Pair) -> None:
    await submitted(world, ready.a, first_session(world, ready.a))
    assert [name for name, _ in world.captured()] == ["session_started", "session_submitted"]
    assert world.captured()[-1] == ("session_submitted", MANUAL)


async def test_early_end_records_missed(world: AnalyticsWorld, ready: Pair) -> None:
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    await world.checkin.start(ready.a, session.id)
    world.at(session.slot_start_at + timedelta(minutes=1))
    since = len(world.sink.calls)
    view = await world.checkin.end(ready.a, session.id)
    assert view.status == "missed"
    assert world.captured(since) == [("session_missed", MANUAL)]


async def test_approve_records_verified(world: AnalyticsWorld, ready: Pair) -> None:
    session = await submitted(world, ready.a, first_session(world, ready.a))
    since = len(world.sink.calls)
    await world.checkin.approve(ready.b, session.id)
    assert world.captured(since) == [("session_verified", MANUAL)]


async def test_dispute_records_disputed(world: AnalyticsWorld, ready: Pair) -> None:
    session = await submitted(world, ready.a, first_session(world, ready.a))
    since = len(world.sink.calls)
    await world.checkin.dispute(ready.b, session.id, REASON)
    assert world.captured(since) == [("session_disputed", MANUAL)]
    assert "reason-synthetic" not in str(world.sink.calls)


async def test_second_dispute_records_missed(world: AnalyticsWorld, ready: Pair) -> None:
    session = await submitted(world, ready.a, first_session(world, ready.a))
    await world.checkin.dispute(ready.b, session.id, REASON)
    world.at(world.clock.at + timedelta(minutes=5))
    await world.checkin.start(ready.a, session.id)
    world.at(world.clock.at + timedelta(minutes=world.settings.session_min_minutes))
    await world.checkin.end(ready.a, session.id)
    since = len(world.sink.calls)
    view = await world.checkin.dispute(ready.b, session.id, REASON)
    assert view.status == "missed"
    assert world.captured(since) == [("session_missed", MANUAL)]


async def test_rescue_records_rescue_claimed(world: AnalyticsWorld) -> None:
    pair = await world.pair()
    await locked_week_days(world, pair)
    missed = await missed_at_day_end(world, pair, planned_rows(world, pair.a)[0])
    assert missed.missed_at is not None
    world.at(missed.missed_at + timedelta(hours=2))
    since = len(world.sink.calls)
    await world.checkin.rescue(pair.b, missed.id)
    assert world.captured(since) == [("rescue_claimed", {})]
    assert world.sink.calls[-1][1] == pseudonymise(world.pseudonym_material, pair.b)


async def test_a_refused_command_records_nothing(world: AnalyticsWorld, ready: Pair) -> None:
    session = await submitted(world, ready.a, first_session(world, ready.a))
    since = len(world.sink.calls)
    with pytest.raises(PlanningConflict):
        await world.checkin.approve(ready.a, session.id)  # the owner may never verify (AC-5.1)
    assert world.sink.calls[since:] == []


async def test_the_distinct_id_is_the_pseudonym_of_the_actor(
    world: AnalyticsWorld, ready: Pair
) -> None:
    session = await submitted(world, ready.a, first_session(world, ready.a))
    await world.checkin.approve(ready.b, session.id)
    ids = [distinct for _e, distinct, _p, _at, _t in world.sink.calls]
    owner = pseudonymise(world.pseudonym_material, ready.a)
    partner = pseudonymise(world.pseudonym_material, ready.b)
    assert ids == [owner, owner, partner]
    for distinct in ids:
        assert str(ready.a) not in distinct
        assert str(ready.b) not in distinct


async def test_a_failing_sink_keeps_the_command_and_its_event(
    world: AnalyticsWorld, ready: Pair
) -> None:
    world.wire(RecordingAnalytics(fail=True))
    session = first_session(world, ready.a)
    world.at(session.slot_start_at)
    events = len(world.events)
    view = await world.checkin.start(ready.a, session.id)
    assert view.status == "live"
    assert world.event_types()[events:] == ["session_started"]
    assert world.sink.calls == []


async def test_without_a_recorder_nothing_is_recorded() -> None:
    plain = CheckInWorld()
    pair = await plain.pair()
    await locked_week(plain, pair)
    session = await submitted(plain, pair.a, first_session(plain, pair.a))
    await plain.checkin.approve(pair.b, session.id)
    assert plain.row(session.id).status == "verified"
    assert plain.checkin._analytics is None  # noqa: SLF001 - the default wiring under test
