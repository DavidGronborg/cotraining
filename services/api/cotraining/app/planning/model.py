"""Planning values, views and refusals (W6, wp3-planning-api)."""

from __future__ import annotations

import enum
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID


class PlanningCode(enum.StrEnum):
    """Refusals the planning handlers add to ``PlanRefusal``, ``RescheduleCheck``,
    ``LockDecision`` and the week machine's ``RefusalReason`` (W6 decision 7)."""

    PACT_NOT_ACTIVE = "pact_not_active"  # only an active pact is planned (D-6)
    WEEK_OUTSIDE_PACT = "week_outside_pact"  # not a Monday of one of the pact's weeks
    TOO_LATE = "too_late"  # the week's plan has locked
    WEEK_NOT_LOCKED = "week_not_locked"  # before the lock a member plans again (D-12)
    SESSION_NOT_PLANNED = "session_not_planned"  # only a planned session is rescheduled
    NOT_SESSION_OWNER = "not_session_owner"  # a member reschedules only their own session
    NOT_PARTNER = "not_partner"  # the partner answers, never the requester
    RESCHEDULE_PENDING = "reschedule_pending"  # one open request per session
    NO_PENDING_REQUEST = "no_pending_request"  # nothing to answer
    ALREADY_ANSWERED = "already_answered"  # the request was answered before
    WINDOW_CLOSED = "window_closed"  # approved too late: the original stands (AC-3.4)
    ALREADY_PLANNED = "already_planned"  # tick: the member has a plan (auto-plan no-op)
    WEEK_NOT_PLANNING = "week_not_planning"  # tick: the week has locked (auto-plan no-op)
    PLAN_INCOMPLETE = "plan_incomplete"  # tick: a member has no plan, so no lock (D-5)
    PLAN_MISMATCH = "plan_mismatch"  # tick: a plan's sessions differ from it (D-5)


class PlanningNotFound(Exception):
    """No such pact, week or session for this caller: absent, or the caller may not see it.

    One refusal for every case, so a caller learns nothing about what it cannot see (AC-X7).
    """


class PlanningConflict(Exception):
    """A command the planning state refuses. ``code`` is a stable value for clients."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class RescheduleView:
    id: UUID
    requested_by: UUID
    new_start_at: datetime
    status: str
    requested_at: datetime
    responded_by: UUID | None
    responded_at: datetime | None


@dataclass(frozen=True, slots=True)
class SessionView:
    """One planned session, addressable by id (cotraining-D8: the manual check-in extends it)."""

    id: UUID
    pact_id: UUID
    pact_week_id: UUID
    week_start: date
    user_id: UUID
    scheduled_day: date
    slot_start_at: datetime
    status: str
    label: str
    tags: Sequence[str]
    rescheduled_from: datetime | None
    reschedule: RescheduleView | None  # the latest request on it, if any


@dataclass(frozen=True, slots=True)
class MemberPlanView:
    """One member's plan of the week as the caller may see it (D-11).

    Before the lock a member sees their own sessions and only whether the partner has planned;
    from the lock on both plans are visible to both (AC-3.1)."""

    user_id: UUID
    weekly_target: int | None
    planned: bool
    source: str | None
    placed: int | None
    sessions_visible: bool
    sessions: Sequence[SessionView]


@dataclass(frozen=True, slots=True)
class WeekView:
    """A pact week: ``week_id`` is ``None`` while nobody has planned it yet."""

    pact_id: UUID
    week_id: UUID | None
    week_start: date
    status: str
    locks_at: datetime
    locked_at: datetime | None
    plans: Sequence[MemberPlanView]
