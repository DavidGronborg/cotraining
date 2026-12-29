"""The planned-session state machine, with ``live`` (SPEC 6A State machines; AC-2.6, AC-4.12,
AC-4.15, AC-5.1, AC-5.3, AC-5.5).

``planned -> due -> live -> submitted -> verified``; ``live -> missed`` only when the session
ends below ``session_min_minutes``; ``submitted -> disputed -> live`` for one re-proof (a new
Start); a second dispute, or a dispute still open at the day end, gives ``missed``; ``due ->
missed`` at the day end, ``missed -> rescued`` inside the rescue window; ``live -> missed``
(``pact_ended``) when a block ends the pact (``EndForPact``, AC-9.1, W10). A live session at the
day end continues. A Start (or re-proof) at or after ``day_ends_at`` is refused
``window_closed`` (AC-5.5, AC-4.15), so a late Start cannot beat ``MarkMissed`` or
``ExpireDispute``. The partner's Approve and Dispute are refused ``window_closed`` from
``ended_at + verify_timeout_hours``, the instant ``AutoApprove`` stops being ``too_early``, so a
late Dispute cannot race the automatic approval (AC-5.3). ``Rescue`` accepts a missed session
whatever its missed reason: the rescue is a new session with its own proof, and the caller counts
``rescues_per_week`` (AC-5.6). Terminal: ``verified``, ``missed`` (except ``Rescue``) and
``rescued``.

``due_at`` and ``day_ends_at`` arrive on the state, computed in the pact's timezone by
``dom-time-rules``. The re-proof limit has no settings key yet: ``decide`` takes it as a
parameter (W2 decisions).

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


class SessionStatus(StrEnum):
    PLANNED = "planned"
    DUE = "due"
    LIVE = "live"
    SUBMITTED = "submitted"
    DISPUTED = "disputed"
    VERIFIED = "verified"
    MISSED = "missed"
    RESCUED = "rescued"


TERMINAL: frozenset[SessionStatus] = frozenset(
    {SessionStatus.VERIFIED, SessionStatus.MISSED, SessionStatus.RESCUED}
)


class SessionMissedReason(StrEnum):
    BELOW_MINIMUM = "below_minimum"
    DAY_ENDED = "day_ended"
    DISPUTED_AGAIN = "disputed_again"
    DISPUTE_EXPIRED = "dispute_expired"
    PACT_ENDED = "pact_ended"  # a block ended the pact during the live session (AC-9.1, W10)


class SessionCommandKind(StrEnum):
    BECOME_DUE = "become_due"
    START = "start"
    END = "end"
    APPROVE = "approve"
    AUTO_APPROVE = "auto_approve"
    DISPUTE = "dispute"
    EXPIRE_DISPUTE = "expire_dispute"
    MARK_MISSED = "mark_missed"
    RESCUE = "rescue"
    END_FOR_PACT = "end_for_pact"


class SessionEventKind(StrEnum):
    SESSION_BECAME_DUE = "session_became_due"
    SESSION_STARTED = "session_started"
    SESSION_SUBMITTED = "session_submitted"
    SESSION_VERIFIED = "session_verified"
    SESSION_DISPUTED = "session_disputed"
    SESSION_MISSED = "session_missed"
    SESSION_RESCUED = "session_rescued"


@dataclass(frozen=True, slots=True, kw_only=True)
class PlannedSessionState:
    session_id: str
    owner_id: str
    partner_id: str
    status: SessionStatus
    due_at: datetime
    day_ends_at: datetime
    started_at: datetime | None = None
    ended_at: datetime | None = None
    missed_at: datetime | None = None
    reproof_count: int = 0
    missed_reason: SessionMissedReason | None = None


# --- commands ------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class BecomeDue:
    at: datetime
    kind: SessionCommandKind = field(default=SessionCommandKind.BECOME_DUE, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class Start:
    """Start (or re-proof). ``consent`` is the owner's camera consent for the session."""

    consent: bool
    at: datetime
    kind: SessionCommandKind = field(default=SessionCommandKind.START, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class End:
    """End by the owner or by the auto-end worker: the machine treats both alike."""

    at: datetime
    kind: SessionCommandKind = field(default=SessionCommandKind.END, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class Approve:
    actor_id: str
    at: datetime
    kind: SessionCommandKind = field(default=SessionCommandKind.APPROVE, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class AutoApprove:
    at: datetime
    kind: SessionCommandKind = field(default=SessionCommandKind.AUTO_APPROVE, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class Dispute:
    actor_id: str
    reason: str
    at: datetime
    kind: SessionCommandKind = field(default=SessionCommandKind.DISPUTE, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class ExpireDispute:
    at: datetime
    kind: SessionCommandKind = field(default=SessionCommandKind.EXPIRE_DISPUTE, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class MarkMissed:
    at: datetime
    kind: SessionCommandKind = field(default=SessionCommandKind.MARK_MISSED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class Rescue:
    """``rescue_available`` is supplied by the caller, which counts ``rescues_per_week``."""

    rescue_available: bool
    at: datetime
    kind: SessionCommandKind = field(default=SessionCommandKind.RESCUE, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class EndForPact:
    """A block ended the session's pact while it was live (AC-9.1, W10 wp9-report-block-admin):
    the session ends ``missed`` with ``pact_ended``, which no game fact counts against anyone."""

    at: datetime
    kind: SessionCommandKind = field(default=SessionCommandKind.END_FOR_PACT, init=False)


type SessionCommand = (
    BecomeDue
    | Start
    | End
    | Approve
    | AutoApprove
    | Dispute
    | ExpireDispute
    | MarkMissed
    | Rescue
    | EndForPact
)


# --- events --------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class SessionBecameDue:
    session_id: str
    at: datetime
    kind: SessionEventKind = field(default=SessionEventKind.SESSION_BECAME_DUE, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class SessionStarted:
    session_id: str
    reproof: bool
    at: datetime
    kind: SessionEventKind = field(default=SessionEventKind.SESSION_STARTED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class SessionSubmitted:
    session_id: str
    at: datetime
    kind: SessionEventKind = field(default=SessionEventKind.SESSION_SUBMITTED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class SessionVerified:
    """``by`` is the approving partner, or ``None`` for the automatic approval (AC-5.3)."""

    session_id: str
    by: str | None
    at: datetime
    kind: SessionEventKind = field(default=SessionEventKind.SESSION_VERIFIED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class SessionDisputed:
    session_id: str
    actor_id: str
    reason: str
    at: datetime
    kind: SessionEventKind = field(default=SessionEventKind.SESSION_DISPUTED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class SessionMissed:
    """``dispute_reason`` keeps the partner's text when a second dispute ends the session."""

    session_id: str
    reason: SessionMissedReason
    at: datetime
    dispute_reason: str | None = None
    kind: SessionEventKind = field(default=SessionEventKind.SESSION_MISSED, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class SessionRescued:
    session_id: str
    at: datetime
    kind: SessionEventKind = field(default=SessionEventKind.SESSION_RESCUED, init=False)


type SessionEvent = (
    SessionBecameDue
    | SessionStarted
    | SessionSubmitted
    | SessionVerified
    | SessionDisputed
    | SessionMissed
    | SessionRescued
)
type SessionDecision = Decision[PlannedSessionState, SessionEvent]


@dataclass(frozen=True, slots=True, kw_only=True)
class _Context:
    settings: Settings
    reproof_limit: int


# --- transitions ---------------------------------------------------------------------------------


def _refuse(state: PlannedSessionState, reason: RefusalReason, detail: str) -> SessionDecision:
    return Refused(state=state, reason=reason, detail=detail)


def _missed(
    state: PlannedSessionState,
    reason: SessionMissedReason,
    at: datetime,
    dispute_reason: str | None = None,
) -> SessionDecision:
    return Transitioned(
        state=replace(state, status=SessionStatus.MISSED, missed_at=at, missed_reason=reason),
        events=(
            SessionMissed(
                session_id=state.session_id, reason=reason, at=at, dispute_reason=dispute_reason
            ),
        ),
    )


def _become_due(
    state: PlannedSessionState, command: SessionCommand, ctx: _Context
) -> SessionDecision:
    cmd = expect(command, BecomeDue)
    if cmd.at < state.due_at:
        return _refuse(state, RefusalReason.TOO_EARLY, "the session is not due yet")
    return Transitioned(
        state=replace(state, status=SessionStatus.DUE),
        events=(SessionBecameDue(session_id=state.session_id, at=cmd.at),),
    )


def _start(state: PlannedSessionState, command: SessionCommand, ctx: _Context) -> SessionDecision:
    cmd = expect(command, Start)
    if not cmd.consent:
        return _refuse(state, RefusalReason.CONSENT_REQUIRED, "the session needs consent")
    if cmd.at >= state.day_ends_at:
        return _refuse(state, RefusalReason.WINDOW_CLOSED, "the session's day has ended")
    return Transitioned(
        state=replace(state, status=SessionStatus.LIVE, started_at=cmd.at),
        events=(SessionStarted(session_id=state.session_id, reproof=False, at=cmd.at),),
    )


def _reproof(state: PlannedSessionState, command: SessionCommand, ctx: _Context) -> SessionDecision:
    cmd = expect(command, Start)
    if not cmd.consent:
        return _refuse(state, RefusalReason.CONSENT_REQUIRED, "the re-proof needs consent")
    if cmd.at >= state.day_ends_at:
        return _refuse(state, RefusalReason.WINDOW_CLOSED, "the session's day has ended")
    if state.reproof_count >= ctx.reproof_limit:
        return _refuse(state, RefusalReason.REPROOF_LIMIT_REACHED, "no re-proof is left")
    return Transitioned(
        state=replace(
            state,
            status=SessionStatus.LIVE,
            started_at=cmd.at,
            ended_at=None,
            reproof_count=state.reproof_count + 1,
        ),
        events=(SessionStarted(session_id=state.session_id, reproof=True, at=cmd.at),),
    )


def _end(state: PlannedSessionState, command: SessionCommand, ctx: _Context) -> SessionDecision:
    cmd = expect(command, End)
    started = state.started_at if state.started_at is not None else cmd.at
    if cmd.at < started:
        return _refuse(state, RefusalReason.TOO_EARLY, "the session ends before it started")
    if cmd.at - started < timedelta(minutes=ctx.settings.session_min_minutes):
        return _missed(state, SessionMissedReason.BELOW_MINIMUM, cmd.at)
    return Transitioned(
        state=replace(state, status=SessionStatus.SUBMITTED, ended_at=cmd.at),
        events=(SessionSubmitted(session_id=state.session_id, at=cmd.at),),
    )


def _verifier_refusal(state: PlannedSessionState, actor_id: str) -> SessionDecision | None:
    if actor_id == state.owner_id:
        return _refuse(state, RefusalReason.OWNER_CANNOT_VERIFY, "the owner cannot verify")
    if actor_id != state.partner_id:
        return _refuse(state, RefusalReason.NOT_A_MEMBER, f"{actor_id} is not the partner")
    return None


def _verify_deadline(state: PlannedSessionState, at: datetime, settings: Settings) -> datetime:
    """The instant the verify timeout runs out: from then AutoApprove decides, and the partner's
    Approve and Dispute are refused ``window_closed`` (AC-5.3). One helper for all three, so the
    two sides of the boundary stay exact complements."""
    ended = state.ended_at if state.ended_at is not None else at
    return ended + timedelta(hours=settings.verify_timeout_hours)


def _approve(state: PlannedSessionState, command: SessionCommand, ctx: _Context) -> SessionDecision:
    cmd = expect(command, Approve)
    refusal = _verifier_refusal(state, cmd.actor_id)
    if refusal is not None:
        return refusal
    if cmd.at >= _verify_deadline(state, cmd.at, ctx.settings):
        return _refuse(state, RefusalReason.WINDOW_CLOSED, "the verify timeout has run out")
    return Transitioned(
        state=replace(state, status=SessionStatus.VERIFIED),
        events=(SessionVerified(session_id=state.session_id, by=cmd.actor_id, at=cmd.at),),
    )


def _auto_approve(
    state: PlannedSessionState, command: SessionCommand, ctx: _Context
) -> SessionDecision:
    cmd = expect(command, AutoApprove)
    if cmd.at < _verify_deadline(state, cmd.at, ctx.settings):
        return _refuse(state, RefusalReason.TOO_EARLY, "the verify timeout has not run out")
    return Transitioned(
        state=replace(state, status=SessionStatus.VERIFIED),
        events=(SessionVerified(session_id=state.session_id, by=None, at=cmd.at),),
    )


def _dispute(state: PlannedSessionState, command: SessionCommand, ctx: _Context) -> SessionDecision:
    cmd = expect(command, Dispute)
    refusal = _verifier_refusal(state, cmd.actor_id)
    if refusal is not None:
        return refusal
    if cmd.at >= _verify_deadline(state, cmd.at, ctx.settings):
        return _refuse(state, RefusalReason.WINDOW_CLOSED, "the verify timeout has run out")
    if not cmd.reason.strip():
        return _refuse(state, RefusalReason.REASON_REQUIRED, "a dispute needs a reason")
    if state.reproof_count >= ctx.reproof_limit:
        return _missed(state, SessionMissedReason.DISPUTED_AGAIN, cmd.at, cmd.reason)
    return Transitioned(
        state=replace(state, status=SessionStatus.DISPUTED),
        events=(
            SessionDisputed(
                session_id=state.session_id, actor_id=cmd.actor_id, reason=cmd.reason, at=cmd.at
            ),
        ),
    )


def _expire_dispute(
    state: PlannedSessionState, command: SessionCommand, ctx: _Context
) -> SessionDecision:
    cmd = expect(command, ExpireDispute)
    if cmd.at < state.day_ends_at:
        return _refuse(state, RefusalReason.TOO_EARLY, "the day has not ended")
    return _missed(state, SessionMissedReason.DISPUTE_EXPIRED, cmd.at)


def _mark_missed(
    state: PlannedSessionState, command: SessionCommand, ctx: _Context
) -> SessionDecision:
    cmd = expect(command, MarkMissed)
    if cmd.at < state.day_ends_at:
        return _refuse(state, RefusalReason.TOO_EARLY, "the day has not ended")
    return _missed(state, SessionMissedReason.DAY_ENDED, cmd.at)


def _rescue(state: PlannedSessionState, command: SessionCommand, ctx: _Context) -> SessionDecision:
    cmd = expect(command, Rescue)
    if not cmd.rescue_available:
        return _refuse(state, RefusalReason.NO_RESCUE_AVAILABLE, "no rescue is left this week")
    missed_at = state.missed_at if state.missed_at is not None else cmd.at
    if cmd.at >= missed_at + timedelta(hours=ctx.settings.rescue_window_hours):
        return _refuse(state, RefusalReason.WINDOW_CLOSED, "the rescue window has closed")
    return Transitioned(
        state=replace(state, status=SessionStatus.RESCUED),
        events=(SessionRescued(session_id=state.session_id, at=cmd.at),),
    )


def _end_for_pact(
    state: PlannedSessionState, command: SessionCommand, ctx: _Context
) -> SessionDecision:
    cmd = expect(command, EndForPact)
    return _missed(state, SessionMissedReason.PACT_ENDED, cmd.at)


type SessionRule = Rule[PlannedSessionState, SessionCommand, _Context, SessionEvent]

_ILLEGAL = Deny(reason=RefusalReason.ILLEGAL_TRANSITION)
_TERMINAL = Deny(reason=RefusalReason.TERMINAL_STATE)

_S = SessionStatus
_K = SessionCommandKind

RULES: Mapping[tuple[SessionStatus, SessionCommandKind], SessionRule] = {
    (_S.PLANNED, _K.BECOME_DUE): Allow(apply=_become_due),
    (_S.PLANNED, _K.START): _ILLEGAL,
    (_S.PLANNED, _K.END): _ILLEGAL,
    (_S.PLANNED, _K.APPROVE): _ILLEGAL,
    (_S.PLANNED, _K.AUTO_APPROVE): _ILLEGAL,
    (_S.PLANNED, _K.DISPUTE): _ILLEGAL,
    (_S.PLANNED, _K.EXPIRE_DISPUTE): _ILLEGAL,
    (_S.PLANNED, _K.MARK_MISSED): _ILLEGAL,
    (_S.PLANNED, _K.RESCUE): _ILLEGAL,
    (_S.PLANNED, _K.END_FOR_PACT): _ILLEGAL,
    (_S.DUE, _K.BECOME_DUE): _ILLEGAL,
    (_S.DUE, _K.START): Allow(apply=_start),
    (_S.DUE, _K.END): _ILLEGAL,
    (_S.DUE, _K.APPROVE): _ILLEGAL,
    (_S.DUE, _K.AUTO_APPROVE): _ILLEGAL,
    (_S.DUE, _K.DISPUTE): _ILLEGAL,
    (_S.DUE, _K.EXPIRE_DISPUTE): _ILLEGAL,
    (_S.DUE, _K.MARK_MISSED): Allow(apply=_mark_missed),
    (_S.DUE, _K.RESCUE): _ILLEGAL,
    (_S.DUE, _K.END_FOR_PACT): _ILLEGAL,
    (_S.LIVE, _K.BECOME_DUE): _ILLEGAL,
    (_S.LIVE, _K.START): _ILLEGAL,
    (_S.LIVE, _K.END): Allow(apply=_end),
    (_S.LIVE, _K.APPROVE): _ILLEGAL,
    (_S.LIVE, _K.AUTO_APPROVE): _ILLEGAL,
    (_S.LIVE, _K.DISPUTE): _ILLEGAL,
    (_S.LIVE, _K.EXPIRE_DISPUTE): _ILLEGAL,
    (_S.LIVE, _K.MARK_MISSED): Deny(reason=RefusalReason.LIVE_SESSION),  # AC-5.5
    (_S.LIVE, _K.RESCUE): _ILLEGAL,
    (_S.LIVE, _K.END_FOR_PACT): Allow(apply=_end_for_pact),
    (_S.SUBMITTED, _K.BECOME_DUE): _ILLEGAL,
    (_S.SUBMITTED, _K.START): _ILLEGAL,
    (_S.SUBMITTED, _K.END): _ILLEGAL,
    (_S.SUBMITTED, _K.APPROVE): Allow(apply=_approve),
    (_S.SUBMITTED, _K.AUTO_APPROVE): Allow(apply=_auto_approve),
    (_S.SUBMITTED, _K.DISPUTE): Allow(apply=_dispute),
    (_S.SUBMITTED, _K.EXPIRE_DISPUTE): _ILLEGAL,
    (_S.SUBMITTED, _K.MARK_MISSED): _ILLEGAL,  # a submitted session is never missed (AC-5.2)
    (_S.SUBMITTED, _K.RESCUE): _ILLEGAL,
    (_S.SUBMITTED, _K.END_FOR_PACT): _ILLEGAL,
    (_S.DISPUTED, _K.BECOME_DUE): _ILLEGAL,
    (_S.DISPUTED, _K.START): Allow(apply=_reproof),
    (_S.DISPUTED, _K.END): _ILLEGAL,
    (_S.DISPUTED, _K.APPROVE): _ILLEGAL,
    (_S.DISPUTED, _K.AUTO_APPROVE): _ILLEGAL,
    (_S.DISPUTED, _K.DISPUTE): _ILLEGAL,
    (_S.DISPUTED, _K.EXPIRE_DISPUTE): Allow(apply=_expire_dispute),
    (_S.DISPUTED, _K.MARK_MISSED): _ILLEGAL,
    (_S.DISPUTED, _K.RESCUE): _ILLEGAL,
    (_S.DISPUTED, _K.END_FOR_PACT): _ILLEGAL,
    (_S.VERIFIED, _K.BECOME_DUE): _TERMINAL,
    (_S.VERIFIED, _K.START): _TERMINAL,
    (_S.VERIFIED, _K.END): _TERMINAL,
    (_S.VERIFIED, _K.APPROVE): _TERMINAL,
    (_S.VERIFIED, _K.AUTO_APPROVE): _TERMINAL,
    (_S.VERIFIED, _K.DISPUTE): _TERMINAL,
    (_S.VERIFIED, _K.EXPIRE_DISPUTE): _TERMINAL,
    (_S.VERIFIED, _K.MARK_MISSED): _TERMINAL,
    (_S.VERIFIED, _K.RESCUE): _TERMINAL,
    (_S.VERIFIED, _K.END_FOR_PACT): _TERMINAL,
    (_S.MISSED, _K.BECOME_DUE): _TERMINAL,
    (_S.MISSED, _K.START): _TERMINAL,
    (_S.MISSED, _K.END): _TERMINAL,
    (_S.MISSED, _K.APPROVE): _TERMINAL,
    (_S.MISSED, _K.AUTO_APPROVE): _TERMINAL,
    (_S.MISSED, _K.DISPUTE): _TERMINAL,
    (_S.MISSED, _K.EXPIRE_DISPUTE): _TERMINAL,
    (_S.MISSED, _K.MARK_MISSED): _TERMINAL,
    (_S.MISSED, _K.RESCUE): Allow(apply=_rescue),
    (_S.MISSED, _K.END_FOR_PACT): _TERMINAL,
    (_S.RESCUED, _K.BECOME_DUE): _TERMINAL,
    (_S.RESCUED, _K.START): _TERMINAL,
    (_S.RESCUED, _K.END): _TERMINAL,
    (_S.RESCUED, _K.APPROVE): _TERMINAL,
    (_S.RESCUED, _K.AUTO_APPROVE): _TERMINAL,
    (_S.RESCUED, _K.DISPUTE): _TERMINAL,
    (_S.RESCUED, _K.EXPIRE_DISPUTE): _TERMINAL,
    (_S.RESCUED, _K.MARK_MISSED): _TERMINAL,
    (_S.RESCUED, _K.RESCUE): _TERMINAL,
    (_S.RESCUED, _K.END_FOR_PACT): _TERMINAL,
}


def decide(
    state: PlannedSessionState,
    command: SessionCommand,
    settings: Settings,
    *,
    reproof_limit: int,
) -> SessionDecision:
    """Apply ``command`` to ``state``: a transition with one event, or a typed refusal.

    ``reproof_limit`` is how many re-proofs a disputed session gets (AC-4.15: once); it is a
    parameter because ``Settings`` has no key for it yet."""
    return decide_by_table(
        RULES, state, command, _Context(settings=settings, reproof_limit=reproof_limit)
    )
