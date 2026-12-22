"""The input facts of the game projections (SPEC AC-6.1 to AC-6.3, AC-6.6; cotraining-D8).

The XP, reliability and badge folds read these small facts, not the state-machine events:
``SessionVerified`` and friends (``planned_session.py``) carry no owner, pact, rescue flag, due
instant or submit instant, and the week outcome is counted by ``dom-week-close-streak-verdict``.
An ``app`` mapper joins the stored events with session and pact state into facts; the domain
stays pure.

Every fact carries ``seq`` (the event store's order key) and exposes ``at`` (its instant), so a
fold can order "first" and "Nth" by ``(at, seq)`` whatever order the facts arrive in. Ids are
synthetic strings; instants are aware datetimes.

One rule settles conflicting facts for every fold (``resolved``): each fact is about a subject (a
session, a pact week, a pact's completion), and of several facts about one subject the later by
``(at, seq)`` wins. So a session with a verified and a later missed fact is missed for XP,
reliability and badges alike, and a week closed perfect and later re-closed failed is failed.

D8: a manually checked-in session is a ``SessionVerifiedFact`` with ``snap_count == 0``. It is a
verified session for every rule: no fold reads ``snap_count``.

Pure: no I/O, no clock, no random.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class SessionVerifiedFact:
    """A planned or rescue session that reached ``verified``.

    ``verifier_id`` is the partner who approved it, or ``None`` for the auto-approval after
    ``verify_timeout_hours`` (AC-5.3). ``due_at`` is the planned slot start (for a rescue, the
    instant it was planned); ``started_at`` is the session's Start, entered by hand for a manual
    check-in; ``submitted_at`` is when proof was submitted; ``verified_at`` when it was verified.
    ``snap_count`` is carried for the record and read by no rule (D8).
    """

    seq: int
    pact_id: str
    session_id: str
    owner_id: str
    verifier_id: str | None
    is_rescue: bool
    due_at: datetime
    started_at: datetime
    submitted_at: datetime
    verified_at: datetime
    snap_count: int

    @property
    def at(self) -> datetime:
        return self.verified_at


@dataclass(frozen=True, slots=True, kw_only=True)
class SessionMissedFact:
    """A planned session that reached ``missed``; ``due_at`` is its planned slot start."""

    seq: int
    pact_id: str
    session_id: str
    owner_id: str
    due_at: datetime
    missed_at: datetime

    @property
    def at(self) -> datetime:
        return self.missed_at


@dataclass(frozen=True, slots=True, kw_only=True)
class WeekClosedFact:
    """A pact week closed: ``succeeded`` when both partners hit target (AC-5.7), and the number
    of rescue sessions in the week. Supplied by the caller that counted the week."""

    seq: int
    pact_id: str
    week_start: date
    closed_at: datetime
    succeeded: bool
    rescue_count: int

    @property
    def at(self) -> datetime:
        return self.closed_at


@dataclass(frozen=True, slots=True, kw_only=True)
class PactCompletedFact:
    """A pact completed at full length (``PactCompleted``; an early exit is ``PactEnded`` and
    gives no fact). ``length_weeks`` is the pact's configured length."""

    seq: int
    pact_id: str
    length_weeks: int
    completed_at: datetime

    @property
    def at(self) -> datetime:
        return self.completed_at


type GameFact = SessionVerifiedFact | SessionMissedFact | WeekClosedFact | PactCompletedFact


type Subject = tuple[str, ...]


def ordered(events: Iterable[GameFact]) -> list[GameFact]:
    """The distinct facts in ``(at, seq)`` order; ``repr`` breaks a tie between distinct facts
    with the same instant and ``seq``, so the order never depends on the input order."""
    return sorted(set(events), key=lambda f: (f.at, f.seq, repr(f)))


def subject(fact: GameFact) -> Subject:
    """What the fact is about: its session, its pact week or its pact's completion."""
    match fact:
        case SessionVerifiedFact() | SessionMissedFact():
            return ("session", fact.session_id)
        case WeekClosedFact():
            return ("week", fact.pact_id, fact.week_start.isoformat())
        case PactCompletedFact():
            return ("pact_completed", fact.pact_id)


def resolved(events: Iterable[GameFact]) -> list[GameFact]:
    """The one fact per subject that stands, the later by ``(at, seq)``, in ``(at, seq)`` order.

    Every fold reads its input through this, so the projections agree on a conflict and none
    depends on the order the facts arrive in."""
    latest: dict[Subject, GameFact] = {}
    for fact in ordered(events):
        latest[subject(fact)] = fact
    return ordered(latest.values())
