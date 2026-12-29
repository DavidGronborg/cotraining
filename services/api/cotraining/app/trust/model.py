"""Report and admin values, results and refusals (W10, wp9-report-block-admin)."""

from __future__ import annotations

import enum
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


class TrustCode(enum.StrEnum):
    """Stable 409 codes of the admin commands."""

    REPORT_CLOSED = "report_closed"  # the report is already closed
    HOLD_ACTIVE = "hold_active"  # the report's target already has an active legal hold
    NO_HOLD = "no_hold"  # the report's target has no active legal hold to release


class ReportTargetNotFound(Exception):
    """The target is absent, or not one the reporter can reach: one 404 for every case (AC-X7)."""


class ReportNotFound(Exception):
    """No such report (admin routes): 404."""


class AdminNotFound(Exception):
    """The admin sign-in is refused: not allow-listed, no such user, or a bad provider token.

    One refusal for every case, answered 404 like every admin route (ARCHITECTURE 6)."""


class TrustConflict(Exception):
    """An admin command the report's state refuses; ``code`` is a ``TrustCode`` value."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class ReportReceipt:
    """What the reporter gets back: the report's id, nothing else."""

    id: UUID


@dataclass(frozen=True, slots=True)
class AdminReportView:
    """A report as the admin queue shows it: metadata only, never a name or text (ARCH 6)."""

    id: UUID
    target_kind: str
    target_id: UUID
    pact_id: UUID | None
    reason: str
    status: str
    created_at: datetime
    due_at: datetime
    overdue: bool
    on_hold: bool
    closed_at: datetime | None
    outcome: str | None


@dataclass(frozen=True, slots=True)
class AdminToken:
    """The admin access token: no refresh token (ARCHITECTURE 6)."""

    access: str
    expires_in_seconds: int
