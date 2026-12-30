"""Event types and refusal codes of the notify package (W12a, wp7-triggers-nudges).

A refusal raises ``PlanningConflict`` with one of these codes (409, the code as ``detail``) or
``PlanningNotFound`` (404), from ``cotraining.app.planning.model``, so the HTTP mapping is W6's.
The tick counts a refusal as a no-op: the reminder was queued already or is no longer due.
"""

from __future__ import annotations

import enum

from cotraining.domain.notify import CallOutRefusal

# The one event of each command (AC-X2): ids and instants only, never text.
REMINDER_QUEUED = "reminder_queued"  # the tick enqueued one scheduled reminder for one recipient
NUDGE_SENT = "nudge_sent"  # a member nudged their partner
CALL_OUT_SENT = "call_out_sent"  # a member called out their partner's overdue session

# The ``partner_nudges.kind`` codes (revision 0013).
NUDGE = "nudge"
CALL_OUT = "call_out"


class NotifyCode(enum.StrEnum):
    """The stable refusal codes the notify commands add."""

    NUDGE_LIMIT_REACHED = "nudge_limit_reached"  # nudges_per_day reached for this partner today
    CALL_OUT_NOT_UNLOCKED = CallOutRefusal.NOT_UNLOCKED.value  # not yet overdue, or started
    CALL_OUT_ALREADY_SENT = CallOutRefusal.ALREADY_SENT.value  # one call-out per session
    NOT_A_PARTNER = "not_a_partner"  # a member calls out only the partner's session
    ALREADY_QUEUED = "already_queued"  # tick: this reminder is in the outbox already
    NOT_DUE = "not_due"  # tick: the reminder is not, or no longer, due
