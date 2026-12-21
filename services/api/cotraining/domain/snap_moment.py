"""The snap-moment state machine (SPEC 6A State machines; AC-2.6, AC-4.8, AC-4.10).

``scheduled -> triggered -> captured | missed``; ``scheduled -> missed (not_reached)`` when the
session ends before the moment fires. Triggering opens a window of ``snap_window_seconds``; the
window expiring or a failed capture gives ``missed``.

``fire_at`` is secret until the moment fires (ADR-01): it is a ``SecretInstant``, kept out of
``repr``, out of every event and out of generic serialisation (``dataclasses.asdict``, ``copy``
and ``pickle`` raise ``TypeError``); a store reads it only through ``reveal()``. ``Trigger`` is
server-only: the scheduler sends it, never a client. A Trigger before ``fire_at`` is refused
``illegal_transition`` with the same detail as a declared refusal, so the refusal reveals nothing
about ``fire_at``; the scheduler logs an early fire itself.
The draw of ``fire_at`` is ``dom-moment-draw``'s; ``snap_window.py`` is not imported here.

Pure: no I/O, no clock, no random; numbers come from ``Settings``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any, NoReturn, final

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
    require_aware,
)
from cotraining.settings import Settings

_NOT_SERIALISABLE = "fire_at is secret (ADR-01)"


@final
class SecretInstant:
    """An aware instant that stays out of every generic view of the state (ADR-01).

    ``repr`` and ``str`` are redacted; ``copy``, ``deepcopy`` (so ``dataclasses.asdict``) and
    ``pickle`` raise ``TypeError``. Equality and hashing compare the instant, so states still
    compare by value. ``reveal()`` is the one way to read it."""

    __slots__ = ("_value",)

    def __init__(self, value: datetime) -> None:
        require_aware(value, "fire_at")
        self._value = value

    def reveal(self) -> datetime:
        return self._value

    def __repr__(self) -> str:
        return "SecretInstant(<redacted>)"

    def __str__(self) -> str:
        return "<redacted>"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, SecretInstant):
            return NotImplemented
        return self._value == other._value

    def __hash__(self) -> int:
        return hash(self._value)

    def __copy__(self) -> NoReturn:
        raise TypeError(_NOT_SERIALISABLE)

    def __deepcopy__(self, memo: dict[int, Any]) -> NoReturn:
        raise TypeError(_NOT_SERIALISABLE)

    def __reduce__(self) -> NoReturn:
        raise TypeError(_NOT_SERIALISABLE)


class MomentStatus(StrEnum):
    SCHEDULED = "scheduled"
    TRIGGERED = "triggered"
    CAPTURED = "captured"
    MISSED = "missed"


TERMINAL: frozenset[MomentStatus] = frozenset({MomentStatus.CAPTURED, MomentStatus.MISSED})


class MomentMissedReason(StrEnum):
    WINDOW_EXPIRED = "window_expired"
    CAPTURE_FAILED = "capture_failed"
    NOT_REACHED = "not_reached"


class MomentCommandKind(StrEnum):
    TRIGGER = "trigger"
    CAPTURE = "capture"
    CAPTURE_FAILED = "capture_failed"
    EXPIRE_WINDOW = "expire_window"
    MARK_NOT_REACHED = "mark_not_reached"


class MomentEventKind(StrEnum):
    MOMENT_TRIGGERED = "moment_triggered"
    MOMENT_CAPTURED = "moment_captured"
    MOMENT_MISSED = "moment_missed"


@dataclass(frozen=True, slots=True, kw_only=True)
class SnapMomentState:
    moment_id: str
    session_id: str
    status: MomentStatus
    fire_at: SecretInstant = field(repr=False)
    window_ends_at: datetime | None = None
    missed_reason: MomentMissedReason | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Trigger:
    """Server-only (ADR-01): sent by the scheduler at ``fire_at``. Before ``fire_at`` it is
    refused exactly like an illegal pair (``illegal_transition``, the declared-refusal detail),
    so the refusal says nothing about the secret instant."""

    at: datetime
    kind: MomentCommandKind = field(default=MomentCommandKind.TRIGGER, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class Capture:
    at: datetime
    kind: MomentCommandKind = field(default=MomentCommandKind.CAPTURE, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class CaptureFailed:
    at: datetime
    kind: MomentCommandKind = field(default=MomentCommandKind.CAPTURE_FAILED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class ExpireWindow:
    at: datetime
    kind: MomentCommandKind = field(default=MomentCommandKind.EXPIRE_WINDOW, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class MarkNotReached:
    at: datetime
    kind: MomentCommandKind = field(default=MomentCommandKind.MARK_NOT_REACHED, init=False)


type MomentCommand = Trigger | Capture | CaptureFailed | ExpireWindow | MarkNotReached


@dataclass(frozen=True, slots=True, kw_only=True)
class MomentTriggered:
    moment_id: str
    window_ends_at: datetime
    at: datetime
    kind: MomentEventKind = field(default=MomentEventKind.MOMENT_TRIGGERED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class MomentCaptured:
    moment_id: str
    at: datetime
    kind: MomentEventKind = field(default=MomentEventKind.MOMENT_CAPTURED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class MomentMissed:
    moment_id: str
    reason: MomentMissedReason
    at: datetime
    kind: MomentEventKind = field(default=MomentEventKind.MOMENT_MISSED, init=False)


type MomentEvent = MomentTriggered | MomentCaptured | MomentMissed
type MomentDecision = Decision[SnapMomentState, MomentEvent]


def _refuse(state: SnapMomentState, reason: RefusalReason, detail: str) -> MomentDecision:
    return Refused(state=state, reason=reason, detail=detail)


def _missed(state: SnapMomentState, reason: MomentMissedReason, at: datetime) -> MomentDecision:
    return Transitioned(
        state=replace(state, status=MomentStatus.MISSED, missed_reason=reason),
        events=(MomentMissed(moment_id=state.moment_id, reason=reason, at=at),),
    )


def _window_end(state: SnapMomentState, at: datetime) -> datetime:
    return state.window_ends_at if state.window_ends_at is not None else at


def _trigger(state: SnapMomentState, command: MomentCommand, settings: Settings) -> MomentDecision:
    cmd = expect(command, Trigger)
    if cmd.at < state.fire_at.reveal():
        # The same reason and detail as a declared Deny (state_machine.decide_by_table): ADR-01.
        return _refuse(
            state, RefusalReason.ILLEGAL_TRANSITION, f"{state.status} does not accept {cmd.kind}"
        )
    ends = cmd.at + timedelta(seconds=settings.snap_window_seconds)
    return Transitioned(
        state=replace(state, status=MomentStatus.TRIGGERED, window_ends_at=ends),
        events=(MomentTriggered(moment_id=state.moment_id, window_ends_at=ends, at=cmd.at),),
    )


def _capture(state: SnapMomentState, command: MomentCommand, settings: Settings) -> MomentDecision:
    cmd = expect(command, Capture)
    if cmd.at >= _window_end(state, cmd.at):
        return _refuse(state, RefusalReason.WINDOW_CLOSED, "the capture window has closed")
    return Transitioned(
        state=replace(state, status=MomentStatus.CAPTURED),
        events=(MomentCaptured(moment_id=state.moment_id, at=cmd.at),),
    )


def _capture_failed(
    state: SnapMomentState, command: MomentCommand, settings: Settings
) -> MomentDecision:
    cmd = expect(command, CaptureFailed)
    return _missed(state, MomentMissedReason.CAPTURE_FAILED, cmd.at)


def _expire_window(
    state: SnapMomentState, command: MomentCommand, settings: Settings
) -> MomentDecision:
    cmd = expect(command, ExpireWindow)
    if cmd.at < _window_end(state, cmd.at):
        return _refuse(state, RefusalReason.TOO_EARLY, "the capture window is still open")
    return _missed(state, MomentMissedReason.WINDOW_EXPIRED, cmd.at)


def _mark_not_reached(
    state: SnapMomentState, command: MomentCommand, settings: Settings
) -> MomentDecision:
    cmd = expect(command, MarkNotReached)
    return _missed(state, MomentMissedReason.NOT_REACHED, cmd.at)


type MomentRule = Rule[SnapMomentState, MomentCommand, Settings, MomentEvent]

_ILLEGAL = Deny(reason=RefusalReason.ILLEGAL_TRANSITION)
_TERMINAL = Deny(reason=RefusalReason.TERMINAL_STATE)

_S = MomentStatus
_K = MomentCommandKind

RULES: Mapping[tuple[MomentStatus, MomentCommandKind], MomentRule] = {
    (_S.SCHEDULED, _K.TRIGGER): Allow(apply=_trigger),
    (_S.SCHEDULED, _K.CAPTURE): _ILLEGAL,
    (_S.SCHEDULED, _K.CAPTURE_FAILED): _ILLEGAL,
    (_S.SCHEDULED, _K.EXPIRE_WINDOW): _ILLEGAL,
    (_S.SCHEDULED, _K.MARK_NOT_REACHED): Allow(apply=_mark_not_reached),
    (_S.TRIGGERED, _K.TRIGGER): _ILLEGAL,
    (_S.TRIGGERED, _K.CAPTURE): Allow(apply=_capture),
    (_S.TRIGGERED, _K.CAPTURE_FAILED): Allow(apply=_capture_failed),
    (_S.TRIGGERED, _K.EXPIRE_WINDOW): Allow(apply=_expire_window),
    (_S.TRIGGERED, _K.MARK_NOT_REACHED): _ILLEGAL,
    (_S.CAPTURED, _K.TRIGGER): _TERMINAL,
    (_S.CAPTURED, _K.CAPTURE): _TERMINAL,
    (_S.CAPTURED, _K.CAPTURE_FAILED): _TERMINAL,
    (_S.CAPTURED, _K.EXPIRE_WINDOW): _TERMINAL,
    (_S.CAPTURED, _K.MARK_NOT_REACHED): _TERMINAL,
    (_S.MISSED, _K.TRIGGER): _TERMINAL,
    (_S.MISSED, _K.CAPTURE): _TERMINAL,
    (_S.MISSED, _K.CAPTURE_FAILED): _TERMINAL,
    (_S.MISSED, _K.EXPIRE_WINDOW): _TERMINAL,
    (_S.MISSED, _K.MARK_NOT_REACHED): _TERMINAL,
}


def decide(state: SnapMomentState, command: MomentCommand, settings: Settings) -> MomentDecision:
    """Apply ``command`` to ``state``: a transition with one event, or a typed refusal."""
    return decide_by_table(RULES, state, command, settings)
