"""Test helper: one sample state per status and one sample command per kind for each of the five
domain state machines. A sample state satisfies every guard of its status's ``Allow`` rules and a
sample command satisfies the guards for the state it is built from, so an ``Allow`` pair with
sample inputs must transition. Synthetic ids and instants only. Not a test module.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any

from cotraining.domain import media_asset, pact, pact_week, planned_session, snap_moment
from cotraining.domain.state_machine import Decision, Rule
from cotraining.settings import Settings

SETTINGS = Settings()
REPROOF_LIMIT = 1  # AC-4.15: one re-proof
RETRY_LIMIT = 2  # synthetic: Settings has no media retry key yet (W2 decisions)
BASE = datetime(2026, 3, 2, 6, 0, tzinfo=UTC)  # synthetic instant
A = "user-synthetic-a"
B = "user-synthetic-b"
ONE_SECOND = timedelta(seconds=1)


@dataclass(frozen=True, slots=True, kw_only=True)
class MachineCase:
    """One machine, seen through ``Any``: the table tests treat the five alike."""

    name: str
    statuses: Sequence[StrEnum]
    kinds: Sequence[StrEnum]
    rules: Mapping[Any, Rule[Any, Any, Any, Any]]
    terminal: frozenset[Any]
    terminal_exceptions: frozenset[tuple[Any, Any]]
    sample_state: Callable[[Any], Any]
    sample_command: Callable[[Any, Any], Any]
    decide: Callable[[Any, Any], Decision[Any, Any]]
    start: StrEnum


# --- pact ----------------------------------------------------------------------------------------


def _pact_state(status: pact.PactStatus) -> pact.PactState:
    target = SETTINGS.weekly_target_range.min
    signed = frozenset() if status is pact.PactStatus.PENDING else frozenset({A, B})
    return pact.PactState(
        pact_id="pact-demo-1",
        status=status,
        member_ids=(A, B),
        signed_by=signed,
        weekly_targets=tuple((m, target) for m in (A, B) if m in signed),
        ends_at=BASE + timedelta(weeks=4),
        pause_requested_by=A if status is pact.PactStatus.ACTIVE else None,
        paused_until=(
            BASE + timedelta(days=SETTINGS.pause_max_days)
            if status is pact.PactStatus.PAUSED
            else None
        ),
        activated_at=None if status is pact.PactStatus.PENDING else BASE - timedelta(weeks=1),
    )


def _pact_command(kind: pact.PactCommandKind, state: pact.PactState) -> pact.PactCommand:
    K = pact.PactCommandKind
    unsigned = [m for m in state.member_ids if m not in state.signed_by]
    consenter = B if state.pause_requested_by != B else A
    commands: dict[pact.PactCommandKind, pact.PactCommand] = {
        K.SIGN: pact.Sign(
            member_id=unsigned[0] if unsigned else A,
            weekly_target=SETTINGS.weekly_target_range.min,
            at=BASE,
        ),
        K.REQUEST_PAUSE: pact.RequestPause(member_id=A, at=BASE),
        K.CONSENT_PAUSE: pact.ConsentPause(member_id=consenter, live_session=False, at=BASE),
        K.RESUME: pact.Resume(member_id=A, at=BASE),
        K.COMPLETE: pact.Complete(at=state.ends_at or BASE),
        K.LEAVE: pact.Leave(member_id=A, at=BASE),
        K.RENEW: pact.Renew(member_id=A, at=BASE),
    }
    return commands[kind]


PACT = MachineCase(
    name="pact",
    statuses=list(pact.PactStatus),
    kinds=list(pact.PactCommandKind),
    rules=pact.RULES,
    terminal=pact.TERMINAL,
    terminal_exceptions=frozenset(
        {
            (pact.PactStatus.COMPLETED, pact.PactCommandKind.RENEW),
            (pact.PactStatus.ENDED, pact.PactCommandKind.RENEW),
        }
    ),
    sample_state=_pact_state,
    sample_command=_pact_command,
    decide=lambda s, c: pact.decide(s, c, SETTINGS),
    start=pact.PactStatus.PENDING,
)


# --- pact week -----------------------------------------------------------------------------------


def _week_state(status: pact_week.WeekStatus) -> pact_week.PactWeekState:
    return pact_week.PactWeekState(
        pact_id="pact-demo-1", week_start=BASE.date(), status=status, locks_at=BASE
    )


def _week_command(
    kind: pact_week.WeekCommandKind, state: pact_week.PactWeekState
) -> pact_week.WeekCommand:
    if kind is pact_week.WeekCommandKind.LOCK:
        return pact_week.Lock(at=state.locks_at)
    return pact_week.Close(
        outcome=pact_week.WeekOutcome.SUCCEEDED, at=state.locks_at + timedelta(weeks=1)
    )


WEEK = MachineCase(
    name="pact_week",
    statuses=list(pact_week.WeekStatus),
    kinds=list(pact_week.WeekCommandKind),
    rules=pact_week.RULES,
    terminal=pact_week.TERMINAL,
    terminal_exceptions=frozenset(),
    sample_state=_week_state,
    sample_command=_week_command,
    decide=lambda s, c: pact_week.decide(s, c),
    start=pact_week.WeekStatus.PLANNING,
)


# --- planned session -----------------------------------------------------------------------------


def _session_state(
    status: planned_session.SessionStatus,
) -> planned_session.PlannedSessionState:
    S = planned_session.SessionStatus
    started = BASE + timedelta(hours=1)
    ended = started + timedelta(minutes=SETTINGS.session_min_minutes)
    state = planned_session.PlannedSessionState(
        session_id="session-demo-1",
        owner_id=A,
        partner_id=B,
        status=status,
        due_at=BASE,
        day_ends_at=BASE + timedelta(hours=17),
    )
    if status in {S.LIVE, S.SUBMITTED, S.DISPUTED, S.VERIFIED}:
        state = replace(state, started_at=started)
    if status in {S.SUBMITTED, S.DISPUTED, S.VERIFIED}:
        state = replace(state, ended_at=ended)
    if status in {S.MISSED, S.RESCUED}:
        state = replace(
            state,
            missed_at=state.day_ends_at,
            missed_reason=planned_session.SessionMissedReason.DAY_ENDED,
        )
    return state


def _session_command(
    kind: planned_session.SessionCommandKind, state: planned_session.PlannedSessionState
) -> planned_session.SessionCommand:
    K = planned_session.SessionCommandKind
    p = planned_session
    started = state.started_at or state.due_at
    ended = state.ended_at or started
    commands: dict[planned_session.SessionCommandKind, planned_session.SessionCommand] = {
        K.BECOME_DUE: p.BecomeDue(at=state.due_at),
        K.START: p.Start(consent=True, at=started),
        K.END: p.End(at=started + timedelta(minutes=SETTINGS.session_min_minutes)),
        K.APPROVE: p.Approve(actor_id=state.partner_id, at=ended),
        K.AUTO_APPROVE: p.AutoApprove(at=ended + timedelta(hours=SETTINGS.verify_timeout_hours)),
        K.DISPUTE: p.Dispute(actor_id=state.partner_id, reason="synthetic reason", at=ended),
        K.EXPIRE_DISPUTE: p.ExpireDispute(at=state.day_ends_at),
        K.MARK_MISSED: p.MarkMissed(at=state.day_ends_at),
        K.RESCUE: p.Rescue(rescue_available=True, at=state.missed_at or state.day_ends_at),
        K.END_FOR_PACT: p.EndForPact(at=started),
    }
    return commands[kind]


SESSION = MachineCase(
    name="planned_session",
    statuses=list(planned_session.SessionStatus),
    kinds=list(planned_session.SessionCommandKind),
    rules=planned_session.RULES,
    terminal=planned_session.TERMINAL,
    terminal_exceptions=frozenset(
        {(planned_session.SessionStatus.MISSED, planned_session.SessionCommandKind.RESCUE)}
    ),
    sample_state=_session_state,
    sample_command=_session_command,
    decide=lambda s, c: planned_session.decide(s, c, SETTINGS, reproof_limit=REPROOF_LIMIT),
    start=planned_session.SessionStatus.PLANNED,
)


# --- snap moment ---------------------------------------------------------------------------------


def _moment_state(status: snap_moment.MomentStatus) -> snap_moment.SnapMomentState:
    fire_at = BASE + timedelta(minutes=17)
    window = (
        None
        if status is snap_moment.MomentStatus.SCHEDULED
        else fire_at + timedelta(seconds=SETTINGS.snap_window_seconds)
    )
    return snap_moment.SnapMomentState(
        moment_id="moment-demo-1",
        session_id="session-demo-1",
        status=status,
        fire_at=snap_moment.SecretInstant(fire_at),
        window_ends_at=window,
    )


def _moment_command(
    kind: snap_moment.MomentCommandKind, state: snap_moment.SnapMomentState
) -> snap_moment.MomentCommand:
    K = snap_moment.MomentCommandKind
    m = snap_moment
    fire_at = state.fire_at.reveal()
    window_end = state.window_ends_at or fire_at
    commands: dict[snap_moment.MomentCommandKind, snap_moment.MomentCommand] = {
        K.TRIGGER: m.Trigger(at=fire_at),
        K.CAPTURE: m.Capture(at=window_end - ONE_SECOND),
        K.CAPTURE_FAILED: m.CaptureFailed(at=fire_at),
        K.EXPIRE_WINDOW: m.ExpireWindow(at=window_end),
        K.MARK_NOT_REACHED: m.MarkNotReached(at=fire_at),
    }
    return commands[kind]


MOMENT = MachineCase(
    name="snap_moment",
    statuses=list(snap_moment.MomentStatus),
    kinds=list(snap_moment.MomentCommandKind),
    rules=snap_moment.RULES,
    terminal=snap_moment.TERMINAL,
    terminal_exceptions=frozenset(),
    sample_state=_moment_state,
    sample_command=_moment_command,
    decide=lambda s, c: snap_moment.decide(s, c, SETTINGS),
    start=snap_moment.MomentStatus.SCHEDULED,
)


# --- media asset ---------------------------------------------------------------------------------


def _media_state(status: media_asset.MediaStatus) -> media_asset.MediaAssetState:
    retention = timedelta(days=SETTINGS.media_retention_days)
    expires = BASE + retention if status is media_asset.MediaStatus.READY else None
    return media_asset.MediaAssetState(
        asset_id="asset-demo-1", status=status, captured_at=BASE, expires_at=expires, retry_count=0
    )


def _media_command(
    kind: media_asset.MediaCommandKind, state: media_asset.MediaAssetState
) -> media_asset.MediaCommand:
    K = media_asset.MediaCommandKind
    m = media_asset
    at = state.captured_at + timedelta(minutes=1)
    expires = state.expires_at or state.captured_at + timedelta(days=SETTINGS.media_retention_days)
    commands: dict[media_asset.MediaCommandKind, media_asset.MediaCommand] = {
        K.UPLOAD_COMPLETED: m.UploadCompleted(at=at),
        K.PROCESSING_SUCCEEDED: m.ProcessingSucceeded(at=at),
        K.PROCESSING_FAILED: m.ProcessingFailed(at=at),
        K.RETRY: m.Retry(at=at),
        K.EXPIRE: m.Expire(at=expires),
    }
    return commands[kind]


MEDIA = MachineCase(
    name="media_asset",
    statuses=list(media_asset.MediaStatus),
    kinds=list(media_asset.MediaCommandKind),
    rules=media_asset.RULES,
    terminal=media_asset.TERMINAL,
    terminal_exceptions=frozenset(),
    sample_state=_media_state,
    sample_command=_media_command,
    decide=lambda s, c: media_asset.decide(s, c, SETTINGS, retry_limit=RETRY_LIMIT),
    start=media_asset.MediaStatus.PENDING_UPLOAD,
)


MACHINES: tuple[MachineCase, ...] = (PACT, WEEK, SESSION, MOMENT, MEDIA)
