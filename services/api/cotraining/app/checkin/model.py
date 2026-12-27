"""Check-in refusals (W7, wp5-manual-checkin-api).

The member commands and the tick steps refuse with ``PlanningConflict`` and
``PlanningNotFound`` from ``cotraining.app.planning.model``, so the HTTP mapping is W6's (409 with
the code as ``detail``, 404 with one body). The codes are the session and week machines'
``RefusalReason`` values, the planning codes (``pact_not_active``, ``week_not_locked``,
``not_session_owner``) and the week-close codes below.
"""

from __future__ import annotations

import enum


class CheckInCode(enum.StrEnum):
    """Refusals the check-in adds; the tick counts each as a no-op."""

    SESSIONS_OPEN = "sessions_open"  # week close: a session of the week is not terminal yet
    EARLIER_WEEK_OPEN = "earlier_week_open"  # week close: an earlier week is still locked
    NOT_DUE = "not_due"  # tick: nothing to do for this candidate yet
