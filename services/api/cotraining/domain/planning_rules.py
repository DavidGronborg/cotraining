"""Planning rules in the pact's time zone: plan lock, auto-plan, reschedule and deadlines.

WP3 (AC-3.1 to AC-3.4 as far as the rules go) and AC-X5. Pure: the instant arrives as ``now``,
the zone as a ``tzinfo``, every number in a ``Settings`` argument (the last positional one). Every
instant returned is aware UTC. Wall-clock rules (week, day, lock) go through ``zone_time``;
elapsed-time rules (call-out, verify, rescue) add an exact duration to a UTC instant. The choices
behind them are docs/DECISIONS.md, W2 decisions for slice dom-time-rules.
"""

from __future__ import annotations

import enum
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, tzinfo

from cotraining.domain.zone_time import (
    as_utc,
    date_in_week,
    local_to_utc,
    next_day_start,
    week_end,
    week_start,
    weekday_of,
)
from cotraining.settings import Settings, Weekday


def _require_monday(day: date, name: str) -> None:
    if weekday_of(day) is not Weekday.MONDAY:
        raise ValueError(f"{name} must be a Monday")


# --- plan lock --------------------------------------------------------------------------------


class LockDecision(enum.Enum):
    """What the lock run does for one week."""

    NOT_YET = "not_yet"
    LOCK = "lock"
    ALREADY_LOCKED = "already_locked"


def plan_lock_at(week_start_day: date, tz: tzinfo, settings: Settings) -> datetime:
    """The instant the plan for the week starting on Monday ``week_start_day`` locks.

    It is the last ``settings.plan_lock`` weekday and time before that Monday, in ``tz``
    (the default: Sunday 20:00 of the preceding week).
    """
    _require_monday(week_start_day, "week_start_day")
    lock = settings.plan_lock
    weekdays = list(Weekday)
    days_before = len(weekdays) - weekdays.index(lock.weekday)
    day = week_start_day - timedelta(days=days_before)
    return local_to_utc(day, time(lock.hour, lock.minute), tz)


def decide_lock(now: datetime, lock_at: datetime, already_locked: bool) -> LockDecision:
    """Lock at or after ``lock_at``; a second run is a no-op (AC-3.2)."""
    current = as_utc(now, "now")
    deadline = as_utc(lock_at, "lock_at")
    if already_locked:
        return LockDecision.ALREADY_LOCKED
    return LockDecision.LOCK if current >= deadline else LockDecision.NOT_YET


# --- auto-plan --------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True, kw_only=True)
class SlotTemplate:
    """A locked slot of last week, reduced to what carries over: weekday and local start."""

    weekday: Weekday
    local_start: time
    label: str
    tags: tuple[str, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class PlacedSlot:
    """A slot placed in the new week."""

    start_at: datetime
    label: str
    tags: tuple[str, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class AutoPlan:
    """The automatic plan and how many sessions short of the target it is."""

    slots: tuple[PlacedSlot, ...]
    shortfall: int


def slot_template(
    start_at: datetime, tz: tzinfo, label: str, tags: tuple[str, ...]
) -> SlotTemplate:
    """The template of a slot that started at ``start_at``, read in ``tz``."""
    local = as_utc(start_at, "start_at").astimezone(tz)
    return SlotTemplate(
        weekday=weekday_of(local.date()),
        local_start=local.time().replace(fold=0),
        label=label,
        tags=tags,
    )


def auto_plan(
    last_week: Sequence[SlotTemplate],
    week_start_day: date,
    target: int,
    tz: tzinfo,
    settings: Settings,
) -> AutoPlan:
    """The plan for a user with no plan at lock (AC-3.3): last week's days and local times.

    Chronological; truncated to ``target`` by dropping the latest; no day is invented, so a
    shorter week reports a ``shortfall``.
    """
    _require_monday(week_start_day, "week_start_day")
    allowed = settings.weekly_target_range
    if not allowed.min <= target <= allowed.max:
        raise ValueError("target is outside weekly_target_range")
    placed = sorted(
        (
            PlacedSlot(
                start_at=local_to_utc(
                    date_in_week(week_start_day, template.weekday), template.local_start, tz
                ),
                label=template.label,
                tags=template.tags,
            )
            for template in last_week
        ),
        key=lambda slot: slot.start_at,
    )
    kept = tuple(placed[:target])
    return AutoPlan(slots=kept, shortfall=max(target - len(kept), 0))


# --- reschedule -------------------------------------------------------------------------------


class RescheduleCheck(enum.Enum):
    """Whether a reschedule request may be made, or the first reason it may not."""

    ALLOWED = "allowed"
    SLOT_STARTED = "slot_started"
    QUOTA_EXHAUSTED = "quota_exhausted"
    NEW_IN_PAST = "new_in_past"
    NEW_OUTSIDE_WEEK = "new_outside_week"


def check_reschedule(
    now: datetime,
    slot_start: datetime,
    new_start: datetime,
    used_this_week: int,
    tz: tzinfo,
    settings: Settings,
) -> RescheduleCheck:
    """AC-3.4: only before the slot starts, at most ``reschedules_per_user_per_week``, to a
    future start inside the original slot's pact week. Reasons are checked in that order.
    ``used_this_week`` counts the user's approved and pending requests in that week."""
    current = as_utc(now, "now")
    original = as_utc(slot_start, "slot_start")
    proposed = as_utc(new_start, "new_start")
    if current >= original:
        return RescheduleCheck.SLOT_STARTED
    if used_this_week >= settings.reschedules_per_user_per_week:
        return RescheduleCheck.QUOTA_EXHAUSTED
    if proposed <= current:
        return RescheduleCheck.NEW_IN_PAST
    if not week_start(original, tz) <= proposed < week_end(original, tz):
        return RescheduleCheck.NEW_OUTSIDE_WEEK
    return RescheduleCheck.ALLOWED


def resolve_reschedule(
    slot_start: datetime, new_start: datetime, approved_at: datetime | None
) -> datetime:
    """The effective start: the new one only when the partner approved strictly before both
    the original and the new start (the earlier of the two); otherwise the original stands
    (AC-3.4). An approval after the new start has passed has nothing left to approve."""
    original = as_utc(slot_start, "slot_start")
    proposed = as_utc(new_start, "new_start")
    if approved_at is not None and as_utc(approved_at, "approved_at") < min(original, proposed):
        return proposed
    return original


# --- deadlines --------------------------------------------------------------------------------


def slot_overdue_at(slot_start: datetime, settings: Settings) -> datetime:
    """When a partner may call out a session that has not started (elapsed minutes)."""
    return as_utc(slot_start, "slot_start") + timedelta(minutes=settings.callout_after_minutes)


def day_close_at(day: date, tz: tzinfo) -> datetime:
    """When a session scheduled on ``day`` without proof is missed: the next local midnight."""
    return next_day_start(day, tz)


def verify_deadline(submitted_at: datetime, settings: Settings) -> datetime:
    """When an unverified session stops waiting for the partner (elapsed hours)."""
    return as_utc(submitted_at, "submitted_at") + timedelta(hours=settings.verify_timeout_hours)


def rescue_deadline(missed_at: datetime, settings: Settings) -> datetime:
    """The end of the rescue window after a miss (elapsed hours)."""
    return as_utc(missed_at, "missed_at") + timedelta(hours=settings.rescue_window_hours)


def week_close_at(week_end_at: datetime, rescue_deadlines: Iterable[datetime]) -> datetime:
    """The week closes at its end or, later, when the last open rescue window ends."""
    close = as_utc(week_end_at, "week_end_at")
    for deadline in rescue_deadlines:
        close = max(close, as_utc(deadline, "rescue_deadline"))
    return close


def is_past(now: datetime, deadline: datetime) -> bool:
    """Whether ``deadline`` has been reached: true at the deadline itself."""
    return as_utc(now, "now") >= as_utc(deadline, "deadline")
