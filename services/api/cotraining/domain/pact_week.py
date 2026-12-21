"""The pact-week state machine (BRIEF state machines; SPEC AC-2.6).

``planning -> locked`` at the plan lock; ``locked -> succeeded | failed`` when the week closes.
The lock instant (``locks_at``) is computed in the pact's timezone by ``dom-time-rules`` and the
close outcome is counted by ``dom-week-close-streak-verdict`` (AC-5.7): this machine only checks
that the steps happen in order. A repeated step is refused and changes nothing (AC-X3).

Pure: no I/O, no clock, no random.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from enum import StrEnum

from cotraining.domain.state_machine import (
    Allow,
    Decision,
    Deny,
    RefusalReason,
    Refused,
    Rule,
    Transitioned,
    decide_by_table,
    expect,
)
from cotraining.settings import Settings


class WeekStatus(StrEnum):
    PLANNING = "planning"
    LOCKED = "locked"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


TERMINAL: frozenset[WeekStatus] = frozenset({WeekStatus.SUCCEEDED, WeekStatus.FAILED})


class WeekOutcome(StrEnum):
    """The close outcome, supplied by the caller that counted the week."""

    SUCCEEDED = "succeeded"
    FAILED = "failed"


class WeekCommandKind(StrEnum):
    LOCK = "lock"
    CLOSE = "close"


class WeekEventKind(StrEnum):
    WEEK_LOCKED = "week_locked"
    WEEK_CLOSED = "week_closed"


@dataclass(frozen=True, slots=True, kw_only=True)
class PactWeekState:
    pact_id: str
    week_start: date
    status: WeekStatus
    locks_at: datetime


@dataclass(frozen=True, slots=True, kw_only=True)
class Lock:
    at: datetime
    kind: WeekCommandKind = field(default=WeekCommandKind.LOCK, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class Close:
    outcome: WeekOutcome
    at: datetime
    kind: WeekCommandKind = field(default=WeekCommandKind.CLOSE, init=False)


type WeekCommand = Lock | Close


@dataclass(frozen=True, slots=True, kw_only=True)
class WeekLocked:
    pact_id: str
    week_start: date
    at: datetime
    kind: WeekEventKind = field(default=WeekEventKind.WEEK_LOCKED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class WeekClosed:
    pact_id: str
    week_start: date
    outcome: WeekOutcome
    at: datetime
    kind: WeekEventKind = field(default=WeekEventKind.WEEK_CLOSED, init=False)


type WeekEvent = WeekLocked | WeekClosed
type WeekDecision = Decision[PactWeekState, WeekEvent]

_OUTCOME_STATUS: Mapping[WeekOutcome, WeekStatus] = {
    WeekOutcome.SUCCEEDED: WeekStatus.SUCCEEDED,
    WeekOutcome.FAILED: WeekStatus.FAILED,
}


def _lock(state: PactWeekState, command: WeekCommand, settings: Settings) -> WeekDecision:
    cmd = expect(command, Lock)
    if cmd.at < state.locks_at:
        return Refused(state=state, reason=RefusalReason.TOO_EARLY, detail="before the plan lock")
    return Transitioned(
        state=replace(state, status=WeekStatus.LOCKED),
        events=(WeekLocked(pact_id=state.pact_id, week_start=state.week_start, at=cmd.at),),
    )


def _close(state: PactWeekState, command: WeekCommand, settings: Settings) -> WeekDecision:
    cmd = expect(command, Close)
    return Transitioned(
        state=replace(state, status=_OUTCOME_STATUS[cmd.outcome]),
        events=(
            WeekClosed(
                pact_id=state.pact_id,
                week_start=state.week_start,
                outcome=cmd.outcome,
                at=cmd.at,
            ),
        ),
    )


type WeekRule = Rule[PactWeekState, WeekCommand, Settings, WeekEvent]

_ILLEGAL = Deny(reason=RefusalReason.ILLEGAL_TRANSITION)
_TERMINAL = Deny(reason=RefusalReason.TERMINAL_STATE)

_S = WeekStatus
_K = WeekCommandKind

RULES: Mapping[tuple[WeekStatus, WeekCommandKind], WeekRule] = {
    (_S.PLANNING, _K.LOCK): Allow(apply=_lock),
    (_S.PLANNING, _K.CLOSE): _ILLEGAL,
    (_S.LOCKED, _K.LOCK): _ILLEGAL,
    (_S.LOCKED, _K.CLOSE): Allow(apply=_close),
    (_S.SUCCEEDED, _K.LOCK): _TERMINAL,
    (_S.SUCCEEDED, _K.CLOSE): _TERMINAL,
    (_S.FAILED, _K.LOCK): _TERMINAL,
    (_S.FAILED, _K.CLOSE): _TERMINAL,
}


def decide(state: PactWeekState, command: WeekCommand, settings: Settings) -> WeekDecision:
    """Apply ``command`` to ``state``: a transition with one event, or a typed refusal.

    ``settings`` is unused today; it keeps the five machines' ``decide`` signatures alike."""
    return decide_by_table(RULES, state, command, settings)
