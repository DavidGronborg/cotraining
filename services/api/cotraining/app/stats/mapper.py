"""The one mapper from a stored domain event to a game fact (W7, wp6-projections-stats-api).

``cotraining.domain.game_facts`` prescribes it: the folds read small facts, and an ``app`` mapper
joins a stored event with the session and pact rows the event names. The live projection hook and
the replay both call ``map_event``, so a fact is the same whichever wrote it (AC-6.6).

Mapped types: ``session_verified`` and ``session_missed`` (the planned session's row gives the
slot start, the Start and the submit), ``week_closed`` (the payload gives the week and its
outcome; the week's planned sessions give its rescued count) and ``pact_completed`` (the pact's
``length_weeks``). Every other type maps to ``None``.

A session's terminal fields do not change after ``verified`` or ``missed``, so the row read at
replay gives what the row gave live. Where a field the fact needs is empty on the row (a session
verified without a recorded Start or End), the event's ``occurred_at`` stands in, live and on
replay alike.

Rescue (W7c, ``wp5-rescue-api``; round 2 of this slice) is three rules over the same rows:

- a verified rescue row (``rescue_of`` set) is ``is_rescue``, so the folds give it the rescue XP,
  no fast-proof bonus, no reliability weight and the ``first_rescue`` badge;
- a rescue row's own miss maps to ``None``: a rescue counts for nobody's reliability (W3 item 5),
  while the original's miss keeps its fact and still counts against the missed member;
- a closed week's ``rescue_count`` is the number of its planned sessions now ``rescued``, the
  count the week close itself tallied (``app.checkin.rescue.week_rescue_counts``).

A closed week's session statuses and a terminal rescue row do not change (the close waits until
every session and rescue row is terminal), so replay reads the counts live read.

Pure: no I/O, no clock, no random.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
from uuid import UUID

from cotraining.app.ports import PlannedSessionRecord
from cotraining.domain.game_facts import (
    GameFact,
    PactCompletedFact,
    SessionMissedFact,
    SessionVerifiedFact,
    WeekClosedFact,
)
from cotraining.domain.pact import PactEventKind
from cotraining.domain.pact_week import WeekEventKind, WeekOutcome
from cotraining.domain.planned_session import SessionEventKind


class Needs(StrEnum):
    """What a mapped event needs beside itself."""

    SESSION = "session"
    WEEK = "week"
    PACT = "pact"
    NOTHING = "nothing"


MAPPED: Mapping[str, Needs] = {
    SessionEventKind.SESSION_VERIFIED.value: Needs.SESSION,
    SessionEventKind.SESSION_MISSED.value: Needs.SESSION,
    WeekEventKind.WEEK_CLOSED.value: Needs.WEEK,
    PactEventKind.PACT_COMPLETED.value: Needs.PACT,
}


@dataclass(frozen=True, slots=True)
class StoredEvent:
    """A ``domain_events`` row as the mapper reads it."""

    seq: int
    type: str
    pact_id: UUID | None
    payload: Mapping[str, object]
    occurred_at: datetime


def session_id_of(event: StoredEvent) -> UUID | None:
    value = event.payload.get("session_id")
    return UUID(value) if isinstance(value, str) else None


def map_event(
    event: StoredEvent,
    *,
    session: PlannedSessionRecord | None = None,
    length_weeks: int | None = None,
    rescued: int | None = None,
) -> GameFact | None:
    """The event's fact; ``None`` for a type no fold reads, a mapped one whose row is gone, or a
    rescue row's miss. ``rescued`` is a closed week's count of planned sessions now rescued."""
    needs = MAPPED.get(event.type)
    if needs is None or event.pact_id is None:
        return None
    pact_id = str(event.pact_id)
    at = event.occurred_at
    if event.type == SessionEventKind.SESSION_VERIFIED.value:
        if session is None:
            return None
        verifier = event.payload.get("by")
        return SessionVerifiedFact(
            seq=event.seq,
            pact_id=pact_id,
            session_id=str(session.id),
            owner_id=str(session.user_id),
            verifier_id=verifier if isinstance(verifier, str) else None,
            is_rescue=session.rescue_of is not None,
            due_at=session.slot_start_at,
            started_at=session.started_at or at,
            submitted_at=session.ended_at or at,
            verified_at=at,
            snap_count=session.snap_count,
        )
    if event.type == SessionEventKind.SESSION_MISSED.value:
        if session is None or session.rescue_of is not None:
            return None
        return SessionMissedFact(
            seq=event.seq,
            pact_id=pact_id,
            session_id=str(session.id),
            owner_id=str(session.user_id),
            due_at=session.slot_start_at,
            missed_at=at,
        )
    if event.type == WeekEventKind.WEEK_CLOSED.value:
        week_start = event.payload.get("week_start")
        if not isinstance(week_start, str) or rescued is None:
            return None
        return WeekClosedFact(
            seq=event.seq,
            pact_id=pact_id,
            week_start=date.fromisoformat(week_start),
            closed_at=at,
            succeeded=event.payload.get("outcome") == WeekOutcome.SUCCEEDED.value,
            rescue_count=rescued,
        )
    if length_weeks is None:
        return None
    return PactCompletedFact(
        seq=event.seq, pact_id=pact_id, length_weeks=length_weeks, completed_at=at
    )
