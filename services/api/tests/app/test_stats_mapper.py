"""The one event-to-fact mapper (W7, wp6-projections-stats-api): one case per mapped type, an
unmapped type, a missing row, the empty-timestamp fallback and the three rescue rules (round 2).
Pure: no store, no clock."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, timedelta

from cotraining.app.ports import PlannedSessionRecord
from cotraining.app.stats.mapper import MAPPED, StoredEvent, map_event
from cotraining.domain.game_facts import (
    PactCompletedFact,
    SessionMissedFact,
    SessionVerifiedFact,
    WeekClosedFact,
)

PACT = uuid.UUID(int=1)
OWNER = uuid.UUID(int=2)
PARTNER = uuid.UUID(int=3)
SESSION = uuid.UUID(int=4)
SLOT = datetime(2026, 12, 28, 6, 0, tzinfo=UTC)
AT = SLOT + timedelta(hours=2)


def _session(**changes: object) -> PlannedSessionRecord:
    fields: dict[str, object] = {
        "id": SESSION,
        "pact_week_id": uuid.UUID(int=5),
        "user_id": OWNER,
        "scheduled_day": date(2026, 12, 28),
        "slot_start_at": SLOT,
        "label": "label-synthetic",
        "tags": ("tag-synthetic",),
        "status": "verified",
        "created_at": SLOT - timedelta(days=3),
        "started_at": SLOT + timedelta(minutes=5),
        "ended_at": SLOT + timedelta(minutes=50),
        "check_in_mode": "manual",
    }
    fields.update(changes)
    return PlannedSessionRecord(**fields)  # type: ignore[arg-type]


def _event(kind: str, **payload: object) -> StoredEvent:
    return StoredEvent(
        seq=7,
        type=kind,
        pact_id=PACT,
        payload={"pact_id": str(PACT), "session_id": str(SESSION), **payload},
        occurred_at=AT,
    )


def test_a_partner_verified_session_maps_with_the_row_instants() -> None:
    fact = map_event(_event("session_verified", by=str(PARTNER)), session=_session())
    assert fact == SessionVerifiedFact(
        seq=7,
        pact_id=str(PACT),
        session_id=str(SESSION),
        owner_id=str(OWNER),
        verifier_id=str(PARTNER),
        is_rescue=False,
        due_at=SLOT,
        started_at=SLOT + timedelta(minutes=5),
        submitted_at=SLOT + timedelta(minutes=50),
        verified_at=AT,
        snap_count=0,
    )


def test_an_auto_approval_has_no_verifier() -> None:
    fact = map_event(_event("session_verified", by=None), session=_session())
    assert isinstance(fact, SessionVerifiedFact)
    assert fact.verifier_id is None


def test_an_empty_start_or_end_falls_back_to_the_event_instant() -> None:
    fact = map_event(
        _event("session_verified", by=str(PARTNER)),
        session=_session(started_at=None, ended_at=None),
    )
    assert isinstance(fact, SessionVerifiedFact)
    assert (fact.started_at, fact.submitted_at) == (AT, AT)


def test_a_missed_session_maps_due_at_its_slot() -> None:
    fact = map_event(
        _event("session_missed", reason="day_ended"), session=_session(status="missed")
    )
    assert fact == SessionMissedFact(
        seq=7,
        pact_id=str(PACT),
        session_id=str(SESSION),
        owner_id=str(OWNER),
        due_at=SLOT,
        missed_at=AT,
    )


def test_a_closed_week_maps_its_outcome() -> None:
    succeeded = map_event(
        _event("week_closed", week_start="2026-12-28", outcome="succeeded"), rescued=0
    )
    failed = map_event(_event("week_closed", week_start="2026-12-28", outcome="failed"), rescued=0)
    assert succeeded == WeekClosedFact(
        seq=7,
        pact_id=str(PACT),
        week_start=date(2026, 12, 28),
        closed_at=AT,
        succeeded=True,
        rescue_count=0,
    )
    assert isinstance(failed, WeekClosedFact)
    assert failed.succeeded is False


def test_a_completed_pact_maps_its_length() -> None:
    fact = map_event(_event("pact_completed"), length_weeks=4)
    assert fact == PactCompletedFact(seq=7, pact_id=str(PACT), length_weeks=4, completed_at=AT)


def test_an_unmapped_type_or_a_missing_row_maps_to_nothing() -> None:
    assert "session_started" not in MAPPED
    assert map_event(_event("session_started"), session=_session()) is None
    assert map_event(_event("forfeit_settled")) is None
    assert map_event(_event("session_verified", by=None)) is None
    assert map_event(_event("pact_completed")) is None


RESCUED = uuid.UUID(int=6)


def test_a_verified_rescue_row_is_a_rescue() -> None:
    row = _session(user_id=PARTNER, rescue_of=RESCUED)
    fact = map_event(_event("session_verified", by=str(OWNER)), session=row)
    assert isinstance(fact, SessionVerifiedFact)
    assert fact.is_rescue is True
    assert fact.owner_id == str(PARTNER)


def test_a_rescue_rows_miss_maps_to_nothing() -> None:
    row = _session(user_id=PARTNER, rescue_of=RESCUED, status="missed")
    assert map_event(_event("session_missed", reason="day_ended"), session=row) is None


def test_a_planned_miss_still_maps_when_rescue_is_modelled() -> None:
    fact = map_event(
        _event("session_missed", reason="day_ended"), session=_session(status="rescued")
    )
    assert isinstance(fact, SessionMissedFact)
    assert fact.owner_id == str(OWNER)


def test_a_closed_week_carries_its_rescued_count() -> None:
    fact = map_event(_event("week_closed", week_start="2026-12-28", outcome="succeeded"), rescued=1)
    assert isinstance(fact, WeekClosedFact)
    assert fact.rescue_count == 1


def test_a_closed_week_without_its_rows_maps_to_nothing() -> None:
    assert map_event(_event("week_closed", week_start="2026-12-28", outcome="succeeded")) is None


def test_the_trust_events_map_to_no_fact() -> None:
    # W10 (wp9-report-block-admin): a block's pact_ended miss and the report and hold events give
    # no reliability, XP or badge fact, so they count against nobody (plan Open Decision 1).
    for kind in (
        "user_blocked",
        "report_filed",
        "report_closed",
        "legal_hold_placed",
        "legal_hold_released",
        "admin_signed_in",
    ):
        assert kind not in MAPPED
        assert map_event(_event(kind), session=_session(status="missed")) is None


def test_the_chat_events_map_to_no_fact() -> None:
    # W12a (wp4b-pair-chat-api): a chat message or reaction gives no reliability, XP or badge fact.
    for kind in ("chat_message_sent", "chat_reaction_added"):
        assert kind not in MAPPED
        assert map_event(_event(kind)) is None
