"""Check-in refusals (W7, wp5-manual-checkin-api).

The member commands and the tick steps refuse with ``PlanningConflict`` and
``PlanningNotFound`` from ``cotraining.app.planning.model``, so the HTTP mapping is W6's (409 with
the code as ``detail``, 404 with one body). The codes are the session and week machines'
``RefusalReason`` values, the planning codes (``pact_not_active``, ``week_not_locked``,
``not_session_owner``), the week-close codes and the rescue claim's codes below (W7c; the
machine adds ``no_rescue_available`` and ``window_closed``).
"""

from __future__ import annotations

import enum


class CheckInCode(enum.StrEnum):
    """Refusals the check-in adds; the tick counts each as a no-op."""

    SESSIONS_OPEN = "sessions_open"  # week close: a session of the week is not terminal yet
    EARLIER_WEEK_OPEN = "earlier_week_open"  # week close: an earlier week is still locked
    NOT_DUE = "not_due"  # tick: nothing to do for this candidate yet
    OWNER_CANNOT_RESCUE = "owner_cannot_rescue"  # rescue claim: the caller owns the missed session
    ALREADY_RESCUED = "already_rescued"  # rescue claim: this missed session has a rescue row
    NOT_RESCUABLE = "not_rescuable"  # rescue claim: not missed, or itself a rescue row
