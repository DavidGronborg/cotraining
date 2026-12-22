"""The automatic verdict when the verify window closes (SPEC AC-5.2, AC-5.3, AC-5.7).

A submitted session the partner neither approves nor disputes is approved automatically once
``verify_timeout_hours`` have passed since it ended (AC-5.3). ``auto_verdict`` applies the
planned-session machine's ``AutoApprove`` and adds no guard of its own, so the machine stays the
one source of the boundary: from the instant ``AutoApprove`` stops being ``too_early``, the
partner's Approve and Dispute are refused ``window_closed`` (F-M4, W2 decisions).
``verdict_due`` tells the job whether that instant has come. Q9 is open, so the verdict applies
to every submitted session whatever its missed count.

A manual check-in submitted with zero snaps (cotraining-D8) is auto-approved like any other
session: nothing here reads a snap count, and ``snap_counts_consistent`` holds for ``0 + 0 == 0``.

Pure: no I/O, no clock, no random.
"""

from __future__ import annotations

from datetime import datetime

from cotraining.domain import planned_session
from cotraining.domain.planned_session import (
    AutoApprove,
    PlannedSessionState,
    SessionDecision,
    SessionStatus,
)
from cotraining.domain.planning_rules import is_past, verify_deadline
from cotraining.domain.state_machine import require_aware
from cotraining.settings import Settings


def verdict_due(state: PlannedSessionState, now: datetime, settings: Settings) -> bool:
    """Whether a submitted session's verify window has closed at ``now`` (AC-5.3)."""
    require_aware(now, "now")
    if state.status is not SessionStatus.SUBMITTED or state.ended_at is None:
        return False
    return is_past(now, verify_deadline(state.ended_at, settings))


def auto_verdict(
    state: PlannedSessionState,
    now: datetime,
    settings: Settings,
    *,
    reproof_limit: int,
) -> SessionDecision:
    """Apply the automatic approval: ``verified`` with ``by=None`` once the window has closed,
    ``too_early`` before it, and the machine's refusal for any state that is not submitted.

    ``reproof_limit`` passes through because ``planned_session.decide`` requires it."""
    return planned_session.decide(state, AutoApprove(at=now), settings, reproof_limit=reproof_limit)


def snap_counts_consistent(*, snap_count: int, missed_count: int, drawn: int) -> bool:
    """A submitted session's ``missed_count`` plus ``snap_count`` equals its drawn moments
    (AC-5.7); true for a manual check-in with no moments drawn (cotraining-D8)."""
    if snap_count < 0 or missed_count < 0 or drawn < 0:
        return False
    return snap_count + missed_count == drawn
