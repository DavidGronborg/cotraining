"""The pact state machine (BRIEF state machines; SPEC AC-2.3 to AC-2.6).

``pending -> active`` once every member has signed; ``active <-> paused`` (one member requests,
the partner consents, never during a live session; the pause ends after ``pause_max_days`` or
when a member resumes); ``active -> completed`` at the end date; ``pending | active | paused ->
ended`` when a member leaves. ``Renew`` by a member on a completed or ended pact records
``renewed_at``, emits ``PactRenewed`` and leaves it terminal: the next period is a new pact with
the same members. A pact renews once; a second ``Renew`` is refused ``already_renewed``, so a
retried request cannot create a second pact. A pact that ended from ``pending``, before every
member signed, never became active (``activated_at`` is ``None``): its ``Renew`` is refused
``never_activated``.

The last signature emits ``PactActivated`` and no ``PactSigned``: one event per command (AC-X2).
``PactActivated`` carries the last signer's ``member_id`` and ``weekly_target``, so a projection
of signatures folds ``PactSigned`` and ``PactActivated`` alike.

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


class PactStatus(StrEnum):
    PENDING = "pending"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ENDED = "ended"


TERMINAL: frozenset[PactStatus] = frozenset({PactStatus.COMPLETED, PactStatus.ENDED})


class PactCommandKind(StrEnum):
    SIGN = "sign"
    REQUEST_PAUSE = "request_pause"
    CONSENT_PAUSE = "consent_pause"
    RESUME = "resume"
    COMPLETE = "complete"
    LEAVE = "leave"
    RENEW = "renew"


class PactEventKind(StrEnum):
    PACT_SIGNED = "pact_signed"
    PACT_ACTIVATED = "pact_activated"
    PAUSE_REQUESTED = "pause_requested"
    PACT_PAUSED = "pact_paused"
    PACT_RESUMED = "pact_resumed"
    PACT_COMPLETED = "pact_completed"
    PACT_ENDED = "pact_ended"
    PACT_RENEWED = "pact_renewed"


@dataclass(frozen=True, slots=True, kw_only=True)
class PactState:
    """A pact. ``weekly_targets`` holds ``(member_id, target)`` pairs in signing order; the pause
    carries no reason field (AC-2.4). ``ends_at`` is set by the caller (no settings key yet)."""

    pact_id: str
    status: PactStatus
    member_ids: tuple[str, ...]
    signed_by: frozenset[str] = frozenset()
    weekly_targets: tuple[tuple[str, int], ...] = ()
    ends_at: datetime | None = None
    pause_requested_by: str | None = None
    paused_until: datetime | None = None
    renewed_at: datetime | None = None
    activated_at: datetime | None = None


# --- commands ------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class Sign:
    member_id: str
    weekly_target: int
    at: datetime
    kind: PactCommandKind = field(default=PactCommandKind.SIGN, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class RequestPause:
    member_id: str
    at: datetime
    kind: PactCommandKind = field(default=PactCommandKind.REQUEST_PAUSE, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class ConsentPause:
    """The partner's consent. ``live_session`` is supplied by the caller: live sessions belong
    to another aggregate."""

    member_id: str
    live_session: bool
    at: datetime
    kind: PactCommandKind = field(default=PactCommandKind.CONSENT_PAUSE, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class Resume:
    """A member resumes early, or ``member_id=None`` when the pause runs out at ``paused_until``."""

    member_id: str | None
    at: datetime
    kind: PactCommandKind = field(default=PactCommandKind.RESUME, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class Complete:
    at: datetime
    kind: PactCommandKind = field(default=PactCommandKind.COMPLETE, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class Leave:
    member_id: str
    at: datetime
    kind: PactCommandKind = field(default=PactCommandKind.LEAVE, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class Renew:
    member_id: str
    at: datetime
    kind: PactCommandKind = field(default=PactCommandKind.RENEW, init=False)


type PactCommand = Sign | RequestPause | ConsentPause | Resume | Complete | Leave | Renew


# --- events --------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class PactSigned:
    pact_id: str
    member_id: str
    weekly_target: int
    at: datetime
    kind: PactEventKind = field(default=PactEventKind.PACT_SIGNED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class PactActivated:
    """The last signature: the pact becomes active (AC-2.3). It is that member's signature too
    (no ``PactSigned`` follows it): a projection of signatures folds it like ``PactSigned``."""

    pact_id: str
    member_id: str
    weekly_target: int
    at: datetime
    kind: PactEventKind = field(default=PactEventKind.PACT_ACTIVATED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class PauseRequested:
    pact_id: str
    member_id: str
    at: datetime
    kind: PactEventKind = field(default=PactEventKind.PAUSE_REQUESTED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class PactPaused:
    pact_id: str
    member_id: str
    paused_until: datetime
    at: datetime
    kind: PactEventKind = field(default=PactEventKind.PACT_PAUSED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class PactResumed:
    pact_id: str
    member_id: str | None
    at: datetime
    kind: PactEventKind = field(default=PactEventKind.PACT_RESUMED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class PactCompleted:
    pact_id: str
    at: datetime
    kind: PactEventKind = field(default=PactEventKind.PACT_COMPLETED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class PactEnded:
    pact_id: str
    member_id: str
    at: datetime
    kind: PactEventKind = field(default=PactEventKind.PACT_ENDED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class PactRenewed:
    pact_id: str
    member_id: str
    at: datetime
    kind: PactEventKind = field(default=PactEventKind.PACT_RENEWED, init=False)


type PactEvent = (
    PactSigned
    | PactActivated
    | PauseRequested
    | PactPaused
    | PactResumed
    | PactCompleted
    | PactEnded
    | PactRenewed
)
type PactDecision = Decision[PactState, PactEvent]


# --- transitions ---------------------------------------------------------------------------------


def _refuse(state: PactState, reason: RefusalReason, detail: str) -> PactDecision:
    return Refused(state=state, reason=reason, detail=detail)


def _sign(state: PactState, command: PactCommand, settings: Settings) -> PactDecision:
    cmd = expect(command, Sign)
    if cmd.member_id not in state.member_ids:
        return _refuse(state, RefusalReason.NOT_A_MEMBER, f"{cmd.member_id} is not a member")
    if cmd.member_id in state.signed_by:
        return _refuse(state, RefusalReason.ALREADY_SIGNED, f"{cmd.member_id} has signed")
    bounds = settings.weekly_target_range
    if not bounds.min <= cmd.weekly_target <= bounds.max:
        return _refuse(
            state,
            RefusalReason.TARGET_OUT_OF_RANGE,
            f"weekly target {cmd.weekly_target} is outside {bounds.min}..{bounds.max}",
        )
    signed_by = state.signed_by | {cmd.member_id}
    targets = (*state.weekly_targets, (cmd.member_id, cmd.weekly_target))
    if len(signed_by) == len(state.member_ids):
        return Transitioned(
            state=replace(
                state,
                status=PactStatus.ACTIVE,
                signed_by=signed_by,
                weekly_targets=targets,
                activated_at=cmd.at,
            ),
            events=(
                PactActivated(
                    pact_id=state.pact_id,
                    member_id=cmd.member_id,
                    weekly_target=cmd.weekly_target,
                    at=cmd.at,
                ),
            ),
        )
    return Transitioned(
        state=replace(state, signed_by=signed_by, weekly_targets=targets),
        events=(
            PactSigned(
                pact_id=state.pact_id,
                member_id=cmd.member_id,
                weekly_target=cmd.weekly_target,
                at=cmd.at,
            ),
        ),
    )


def _request_pause(state: PactState, command: PactCommand, settings: Settings) -> PactDecision:
    cmd = expect(command, RequestPause)
    if cmd.member_id not in state.member_ids:
        return _refuse(state, RefusalReason.NOT_A_MEMBER, f"{cmd.member_id} is not a member")
    return Transitioned(
        state=replace(state, pause_requested_by=cmd.member_id),
        events=(PauseRequested(pact_id=state.pact_id, member_id=cmd.member_id, at=cmd.at),),
    )


def _consent_pause(state: PactState, command: PactCommand, settings: Settings) -> PactDecision:
    cmd = expect(command, ConsentPause)
    if cmd.member_id not in state.member_ids:
        return _refuse(state, RefusalReason.NOT_A_MEMBER, f"{cmd.member_id} is not a member")
    if state.pause_requested_by is None:
        return _refuse(state, RefusalReason.NO_PAUSE_REQUEST, "no pause has been requested")
    if state.pause_requested_by == cmd.member_id:
        return _refuse(
            state, RefusalReason.OWN_PAUSE_REQUEST, "the partner must consent to the pause"
        )
    if cmd.live_session:
        return _refuse(state, RefusalReason.LIVE_SESSION, "a live session cannot be paused")
    until = cmd.at + timedelta(days=settings.pause_max_days)
    return Transitioned(
        state=replace(state, status=PactStatus.PAUSED, pause_requested_by=None, paused_until=until),
        events=(
            PactPaused(
                pact_id=state.pact_id, member_id=cmd.member_id, paused_until=until, at=cmd.at
            ),
        ),
    )


def _resume(state: PactState, command: PactCommand, settings: Settings) -> PactDecision:
    cmd = expect(command, Resume)
    if cmd.member_id is None:
        if state.paused_until is None:
            return _refuse(state, RefusalReason.TOO_EARLY, "the pause has no end date")
        if cmd.at < state.paused_until:
            return _refuse(state, RefusalReason.TOO_EARLY, "the pause has not run out")
    elif cmd.member_id not in state.member_ids:
        return _refuse(state, RefusalReason.NOT_A_MEMBER, f"{cmd.member_id} is not a member")
    return Transitioned(
        state=replace(state, status=PactStatus.ACTIVE, paused_until=None),
        events=(PactResumed(pact_id=state.pact_id, member_id=cmd.member_id, at=cmd.at),),
    )


def _complete(state: PactState, command: PactCommand, settings: Settings) -> PactDecision:
    cmd = expect(command, Complete)
    if state.ends_at is None:
        return _refuse(state, RefusalReason.TOO_EARLY, "the pact has no end date")
    if cmd.at < state.ends_at:
        return _refuse(state, RefusalReason.TOO_EARLY, "the pact has not reached its end date")
    return Transitioned(
        state=replace(state, status=PactStatus.COMPLETED, pause_requested_by=None),
        events=(PactCompleted(pact_id=state.pact_id, at=cmd.at),),
    )


def _leave(state: PactState, command: PactCommand, settings: Settings) -> PactDecision:
    cmd = expect(command, Leave)
    if cmd.member_id not in state.member_ids:
        return _refuse(state, RefusalReason.NOT_A_MEMBER, f"{cmd.member_id} is not a member")
    return Transitioned(
        state=replace(state, status=PactStatus.ENDED, pause_requested_by=None, paused_until=None),
        events=(PactEnded(pact_id=state.pact_id, member_id=cmd.member_id, at=cmd.at),),
    )


def _renew(state: PactState, command: PactCommand, settings: Settings) -> PactDecision:
    cmd = expect(command, Renew)
    if cmd.member_id not in state.member_ids:
        return _refuse(state, RefusalReason.NOT_A_MEMBER, f"{cmd.member_id} is not a member")
    if state.activated_at is None:
        return _refuse(state, RefusalReason.NEVER_ACTIVATED, "the pact never became active")
    if state.renewed_at is not None:
        return _refuse(state, RefusalReason.ALREADY_RENEWED, "the pact has been renewed")
    return Transitioned(
        state=replace(state, renewed_at=cmd.at),
        events=(PactRenewed(pact_id=state.pact_id, member_id=cmd.member_id, at=cmd.at),),
    )


type PactRule = Rule[PactState, PactCommand, Settings, PactEvent]

_ILLEGAL = Deny(reason=RefusalReason.ILLEGAL_TRANSITION)
_TERMINAL = Deny(reason=RefusalReason.TERMINAL_STATE)

_S = PactStatus
_K = PactCommandKind

RULES: Mapping[tuple[PactStatus, PactCommandKind], PactRule] = {
    (_S.PENDING, _K.SIGN): Allow(apply=_sign),
    (_S.PENDING, _K.REQUEST_PAUSE): _ILLEGAL,
    (_S.PENDING, _K.CONSENT_PAUSE): _ILLEGAL,
    (_S.PENDING, _K.RESUME): _ILLEGAL,
    (_S.PENDING, _K.COMPLETE): _ILLEGAL,
    (_S.PENDING, _K.LEAVE): Allow(apply=_leave),
    (_S.PENDING, _K.RENEW): _ILLEGAL,
    (_S.ACTIVE, _K.SIGN): Deny(reason=RefusalReason.ALREADY_SIGNED),
    (_S.ACTIVE, _K.REQUEST_PAUSE): Allow(apply=_request_pause),
    (_S.ACTIVE, _K.CONSENT_PAUSE): Allow(apply=_consent_pause),
    (_S.ACTIVE, _K.RESUME): _ILLEGAL,
    (_S.ACTIVE, _K.COMPLETE): Allow(apply=_complete),
    (_S.ACTIVE, _K.LEAVE): Allow(apply=_leave),
    (_S.ACTIVE, _K.RENEW): _ILLEGAL,
    (_S.PAUSED, _K.SIGN): _ILLEGAL,
    (_S.PAUSED, _K.REQUEST_PAUSE): _ILLEGAL,
    (_S.PAUSED, _K.CONSENT_PAUSE): _ILLEGAL,
    (_S.PAUSED, _K.RESUME): Allow(apply=_resume),
    (_S.PAUSED, _K.COMPLETE): _ILLEGAL,  # a paused pact resumes before it completes
    (_S.PAUSED, _K.LEAVE): Allow(apply=_leave),
    (_S.PAUSED, _K.RENEW): _ILLEGAL,
    (_S.COMPLETED, _K.SIGN): _TERMINAL,
    (_S.COMPLETED, _K.REQUEST_PAUSE): _TERMINAL,
    (_S.COMPLETED, _K.CONSENT_PAUSE): _TERMINAL,
    (_S.COMPLETED, _K.RESUME): _TERMINAL,
    (_S.COMPLETED, _K.COMPLETE): _TERMINAL,
    (_S.COMPLETED, _K.LEAVE): _TERMINAL,
    (_S.COMPLETED, _K.RENEW): Allow(apply=_renew),
    (_S.ENDED, _K.SIGN): _TERMINAL,
    (_S.ENDED, _K.REQUEST_PAUSE): _TERMINAL,
    (_S.ENDED, _K.CONSENT_PAUSE): _TERMINAL,
    (_S.ENDED, _K.RESUME): _TERMINAL,
    (_S.ENDED, _K.COMPLETE): _TERMINAL,
    (_S.ENDED, _K.LEAVE): _TERMINAL,
    (_S.ENDED, _K.RENEW): Allow(apply=_renew),
}


def decide(state: PactState, command: PactCommand, settings: Settings) -> PactDecision:
    """Apply ``command`` to ``state``: a transition with one event, or a typed refusal."""
    return decide_by_table(RULES, state, command, settings)
