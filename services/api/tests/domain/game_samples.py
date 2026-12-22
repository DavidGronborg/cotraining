"""Test helper: builders for the game-projection facts, with synthetic ids and fixed aware
instants in December 2026, so a test states only what matters. Not a test module."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from cotraining.domain.game_facts import (
    PactCompletedFact,
    SessionMissedFact,
    SessionVerifiedFact,
    WeekClosedFact,
)

PACT = "pact-demo-1"
PACT_2 = "pact-demo-2"
A = "user-synthetic-a"
B = "user-synthetic-b"
C = "user-synthetic-c"
DUE = datetime(2026, 12, 7, 7, 0, tzinfo=UTC)  # synthetic slot start
WEEK = date(2026, 12, 7)  # synthetic Monday


def verified(
    *,
    seq: int = 1,
    pact_id: str = PACT,
    session_id: str = "session-1",
    owner_id: str = A,
    verifier_id: str | None = B,
    is_rescue: bool = False,
    due_at: datetime = DUE,
    start_after: timedelta = timedelta(minutes=45),
    submit_after_start: timedelta = timedelta(minutes=50),
    verify_after_submit: timedelta = timedelta(hours=3),
    snap_count: int = 2,
) -> SessionVerifiedFact:
    """A verified session; by default started too late for the fast-proof bonus and verified too
    late for verification XP, so it is worth only the session XP."""
    started_at = due_at + start_after
    submitted_at = started_at + submit_after_start
    return SessionVerifiedFact(
        seq=seq,
        pact_id=pact_id,
        session_id=session_id,
        owner_id=owner_id,
        verifier_id=verifier_id,
        is_rescue=is_rescue,
        due_at=due_at,
        started_at=started_at,
        submitted_at=submitted_at,
        verified_at=submitted_at + verify_after_submit,
        snap_count=snap_count,
    )


def missed(
    *,
    seq: int = 1,
    pact_id: str = PACT,
    session_id: str = "session-1",
    owner_id: str = A,
    due_at: datetime = DUE,
    missed_after: timedelta = timedelta(hours=5),
) -> SessionMissedFact:
    return SessionMissedFact(
        seq=seq,
        pact_id=pact_id,
        session_id=session_id,
        owner_id=owner_id,
        due_at=due_at,
        missed_at=due_at + missed_after,
    )


def week_closed(
    *,
    seq: int = 1,
    pact_id: str = PACT,
    week_start: date = WEEK,
    succeeded: bool = True,
    rescue_count: int = 0,
) -> WeekClosedFact:
    return WeekClosedFact(
        seq=seq,
        pact_id=pact_id,
        week_start=week_start,
        closed_at=datetime.combine(week_start + timedelta(days=7), datetime.min.time(), UTC),
        succeeded=succeeded,
        rescue_count=rescue_count,
    )


def pact_completed(
    *,
    seq: int = 1,
    pact_id: str = PACT,
    length_weeks: int = 4,
    completed_at: datetime = datetime(2027, 1, 4, 0, 0, tzinfo=UTC),
) -> PactCompletedFact:
    return PactCompletedFact(
        seq=seq, pact_id=pact_id, length_weeks=length_weeks, completed_at=completed_at
    )
