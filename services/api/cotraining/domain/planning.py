"""A member's weekly plan in the pact's time zone: validation, the planning window, pact weeks.

WP3 (AC-3.1, AC-3.2) and AC-X5. Pure: the instant arrives as ``now``, the zone as a ``tzinfo``,
every number in a ``Settings`` argument. Builds on ``planning_rules`` (the lock instant) and
``zone_time`` (local weeks and days); the choices behind it are docs/DECISIONS.md, W6 decisions
for slice wp3-planning-api.

- A plan holds exactly the member's weekly target of slots, each starting after ``now``, inside
  the local week ``[Monday 00:00, next Monday 00:00)``, at most one per local day (W6 decision 6).
- A plan may be set or replaced while ``now`` is before the week's plan lock.
- A pact's weeks are the local Mondays from ``starts_on`` whose midnight is before ``ends_at``.
- The tick considers the current and the next local week; a week is due from its lock instant,
  so a tick that was down across the lock still locks the current week late.
"""

from __future__ import annotations

import enum
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, tzinfo

from cotraining.domain.planning_rules import plan_lock_at
from cotraining.domain.zone_time import (
    as_utc,
    local_date,
    local_to_utc,
    week_start_date,
    weekday_of,
)
from cotraining.settings import Settings, Weekday

_WEEK = timedelta(weeks=1)


class PlanRefusal(enum.StrEnum):
    """Why a plan is refused, in the order the checks run."""

    COUNT_MISMATCH = "count_mismatch"
    START_IN_PAST = "start_in_past"
    OUTSIDE_WEEK = "outside_week"
    TWO_ON_ONE_DAY = "two_on_one_day"


@dataclass(frozen=True, slots=True, kw_only=True)
class SlotInput:
    """One slot a member plans: when it starts, what it is and its preset tags."""

    start_at: datetime
    label: str
    tags: tuple[str, ...]


def _require_monday(day: date) -> None:
    if weekday_of(day) is not Weekday.MONDAY:
        raise ValueError("week_start_day must be a Monday")


def scheduled_day(start_at: datetime, tz: tzinfo) -> date:
    """The local day a session starting at ``start_at`` is scheduled on."""
    return local_date(start_at, tz)


def week_bounds(week_start_day: date, tz: tzinfo) -> tuple[datetime, datetime]:
    """The UTC instants of local Monday 00:00 and of the next local Monday 00:00."""
    _require_monday(week_start_day)
    return (
        local_to_utc(week_start_day, time.min, tz),
        local_to_utc(week_start_day + _WEEK, time.min, tz),
    )


def validate_plan(
    slots: Sequence[SlotInput],
    now: datetime,
    week_start_day: date,
    target: int,
    tz: tzinfo,
    settings: Settings,
) -> PlanRefusal | None:
    """``None`` when ``slots`` are a valid plan for the week; else the first reason it is not."""
    allowed = settings.weekly_target_range
    if not allowed.min <= target <= allowed.max:
        raise ValueError("target is outside weekly_target_range")
    start, end = week_bounds(week_start_day, tz)
    current = as_utc(now, "now")
    if len(slots) != target:
        return PlanRefusal.COUNT_MISMATCH
    for slot in slots:
        if as_utc(slot.start_at, "start_at") <= current:
            return PlanRefusal.START_IN_PAST
    for slot in slots:
        if not start <= as_utc(slot.start_at, "start_at") < end:
            return PlanRefusal.OUTSIDE_WEEK
    days = [scheduled_day(slot.start_at, tz) for slot in slots]
    if len(set(days)) != len(days):
        return PlanRefusal.TWO_ON_ONE_DAY
    return None


def planning_open(now: datetime, week_start_day: date, tz: tzinfo, settings: Settings) -> bool:
    """Whether a member may still set or replace the plan of the week: before its lock."""
    return as_utc(now, "now") < plan_lock_at(week_start_day, tz, settings)


def week_in_pact(week_start_day: date, starts_on: date, ends_at: datetime, tz: tzinfo) -> bool:
    """Whether the Monday ``week_start_day`` starts one of the pact's weeks."""
    if weekday_of(week_start_day) is not Weekday.MONDAY or week_start_day < starts_on:
        return False
    return local_to_utc(week_start_day, time.min, tz) < as_utc(ends_at, "ends_at")


def current_week_start(
    now: datetime, starts_on: date, ends_at: datetime, tz: tzinfo
) -> date | None:
    """The pact week a member sees as current: the first week until the pact starts, the week
    holding ``now`` while it runs, ``None`` once it has ended."""
    week = max(week_start_date(now, tz), starts_on)
    return week if week_in_pact(week, starts_on, ends_at, tz) else None


def due_week_starts(
    now: datetime, starts_on: date, ends_at: datetime, tz: tzinfo, settings: Settings
) -> tuple[date, ...]:
    """The pact weeks the tick handles at ``now``: the current and next local week, each from
    its plan lock instant on, inside the pact. Oldest first."""
    current = week_start_date(now, tz)
    return tuple(
        week
        for week in (current, current + _WEEK)
        if week_in_pact(week, starts_on, ends_at, tz)
        and plan_lock_at(week, tz, settings) <= as_utc(now, "now")
    )
