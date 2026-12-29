"""Reports, blocks and legal holds: the pure rules (AC-9.1, ARCHITECTURE 6; W10).

A report names what it is about by a closed ``ReportTargetKind`` and an id. Before the WP4 gate
(D6, cotraining-D9) only two kinds exist: ``profile`` (the pact partner) and ``session`` (a manual
check-in the reporter may see). ``snap`` and ``chat_message`` are the later values: a follow-up
revision widens ``ck_reports_target_kind`` and this enum together, and no code for them exists
here. A report carries a reason code and never free text (THREAT-MODEL T13).

The 24-hour review target (AC-9.1) is ``due_at``, set when the report is filed, and an overdue
flag computed when read from the injected clock; nothing pushes (D6).

Pure: no I/O, no clock, no random; numbers come from ``Settings``.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from enum import StrEnum

from cotraining.settings import Settings


class ReportTargetKind(StrEnum):
    """What a report is about. Later values (after the WP4 gate): ``snap``, ``chat_message``."""

    PROFILE = "profile"
    SESSION = "session"


class ReportReason(StrEnum):
    """The closed reason codes; the copy awaits David's and counsel's read (UX-SPEC [C2])."""

    HARASSMENT = "harassment"
    UNSAFE = "unsafe"
    OTHER = "other"


class ReportStatus(StrEnum):
    OPEN = "open"
    CLOSED = "closed"


class ReportOutcome(StrEnum):
    """How an admin closed a report."""

    NO_ACTION = "no_action"
    ACTION_TAKEN = "action_taken"


class HoldSubjectKind(StrEnum):
    """What a legal hold freezes: today a report's target; a media asset after the WP4 gate."""

    REPORT_TARGET = "report_target"


def due_at(created_at: datetime, settings: Settings) -> datetime:
    """The instant a report should have been reviewed by: ``report_review_hours`` after filing."""
    return created_at + timedelta(hours=settings.report_review_hours)


def is_overdue(due: datetime, now: datetime) -> bool:
    """Whether the review target has passed: from ``due`` on, never before."""
    return now >= due
