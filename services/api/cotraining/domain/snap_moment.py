"""The snap-moment state machine (SPEC 6A State machines; AC-2.6, AC-4.8, AC-4.10).

``scheduled -> triggered -> captured | missed``; ``scheduled -> missed (not_reached)`` when the
session ends before the moment fires. Triggering opens a window of ``snap_window_seconds``; the
window expiring or a failed capture gives ``missed``.

``fire_at`` is secret until the moment fires (ADR-01): it is kept out of ``repr`` and out of
every event. ``Trigger`` is server-only: the scheduler sends it, never a client, and its
``too_early`` refusal (which would tell whether ``fire_at`` has passed) must never reach a client.
The draw of ``fire_at`` is ``dom-moment-draw``'s; ``snap_window.py`` is not imported here.

Pure: no I/O, no clock, no random; numbers come from ``Settings``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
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
    fire_at: datetime = field(repr=False)
    window_ends_at: datetime | None = None
    missed_reason: MomentMissedReason | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Trigger:
    """Server-only (ADR-01): sent by the scheduler at ``fire_at``; its refusal never reaches a
    client, because ``too_early`` would reveal whether the secret ``fire_at`` has passed."""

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
    if cmd.at < state.fire_at:
        return _refuse(state, RefusalReason.TOO_EARLY, "the moment has not fired")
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
