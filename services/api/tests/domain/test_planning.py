"""Plan validation, the planning window and the tick's candidate weeks: written before the code.

Every instant is synthetic. Zones are the test-only rule zones (tests/domain/zones.py): Europe/
Copenhagen across both 2026 DST changes, and Asia/Kolkata, a non-whole-hour zone (AC-X5).
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta, tzinfo

import pytest

from cotraining.domain.planning import (
    PlanRefusal,
    SlotInput,
    current_week_start,
    due_week_starts,
    planning_open,
    scheduled_day,
    validate_plan,
    week_in_pact,
)
from cotraining.domain.planning_rules import plan_lock_at
from cotraining.domain.zone_time import local_to_utc
from cotraining.settings import Settings
from tests.domain.zones import COPENHAGEN, KOLKATA

SETTINGS = Settings()
ONE_SECOND = timedelta(seconds=1)
# The weeks after each 2026 DST change in Copenhagen (the locks fall on the DST Sundays).
SPRING = date(2026, 3, 30)
AUTUMN = date(2026, 10, 26)
ORDINARY = date(2026, 12, 28)


def _slot(day: date, hour: int, tz: tzinfo, label: str = "label-synthetic") -> SlotInput:
    return SlotInput(start_at=local_to_utc(day, time(hour, 0), tz), label=label, tags=())


def _before_lock(week: date, tz: tzinfo) -> datetime:
    return plan_lock_at(week, tz, SETTINGS) - timedelta(hours=1)


# --- validate_plan -----------------------------------------------------------------------------


@pytest.mark.parametrize("tz", [COPENHAGEN, KOLKATA])
@pytest.mark.parametrize("week", [SPRING, AUTUMN, ORDINARY])
def test_a_plan_of_exactly_the_target_on_distinct_days_is_accepted(week: date, tz: tzinfo) -> None:
    slots = [_slot(week, 7, tz), _slot(week + timedelta(days=2), 18, tz)]
    assert validate_plan(slots, _before_lock(week, tz), week, 2, tz, SETTINGS) is None


def test_the_count_must_equal_the_target() -> None:
    now = _before_lock(ORDINARY, COPENHAGEN)
    one = [_slot(ORDINARY, 7, COPENHAGEN)]
    three = [_slot(ORDINARY + timedelta(days=d), 7, COPENHAGEN) for d in range(3)]
    assert validate_plan(one, now, ORDINARY, 2, COPENHAGEN, SETTINGS) is PlanRefusal.COUNT_MISMATCH
    got = validate_plan(three, now, ORDINARY, 2, COPENHAGEN, SETTINGS)
    assert got is PlanRefusal.COUNT_MISMATCH


def test_a_start_at_or_before_now_is_refused() -> None:
    slot = _slot(ORDINARY, 7, COPENHAGEN)
    got = validate_plan([slot], slot.start_at, ORDINARY, 1, COPENHAGEN, SETTINGS)
    assert got is PlanRefusal.START_IN_PAST
    earlier = slot.start_at - ONE_SECOND
    assert validate_plan([slot], earlier, ORDINARY, 1, COPENHAGEN, SETTINGS) is None


@pytest.mark.parametrize("tz", [COPENHAGEN, KOLKATA])
def test_a_start_outside_the_local_week_is_refused(tz: tzinfo) -> None:
    now = _before_lock(ORDINARY, tz) - timedelta(days=3)
    next_monday = ORDINARY + timedelta(weeks=1)
    inside_last = SlotInput(
        start_at=local_to_utc(next_monday, time.min, tz) - ONE_SECOND, label="l", tags=()
    )
    at_end = SlotInput(start_at=local_to_utc(next_monday, time.min, tz), label="l", tags=())
    before = SlotInput(
        start_at=local_to_utc(ORDINARY, time.min, tz) - ONE_SECOND, label="l", tags=()
    )
    assert validate_plan([inside_last], now, ORDINARY, 1, tz, SETTINGS) is None
    assert validate_plan([at_end], now, ORDINARY, 1, tz, SETTINGS) is PlanRefusal.OUTSIDE_WEEK
    assert validate_plan([before], now, ORDINARY, 1, tz, SETTINGS) is PlanRefusal.OUTSIDE_WEEK


def test_two_sessions_on_one_local_day_are_refused() -> None:
    now = _before_lock(ORDINARY, COPENHAGEN)
    slots = [_slot(ORDINARY, 7, COPENHAGEN), _slot(ORDINARY, 19, COPENHAGEN)]
    got = validate_plan(slots, now, ORDINARY, 2, COPENHAGEN, SETTINGS)
    assert got is PlanRefusal.TWO_ON_ONE_DAY


def test_the_day_is_the_pact_zones_day() -> None:
    # 23:30 UTC on Sunday 3 January 2027 is Monday 04 January 05:00 in Kolkata.
    start = datetime(2027, 1, 3, 23, 30, tzinfo=UTC)
    assert scheduled_day(start, KOLKATA) == date(2027, 1, 4)
    assert scheduled_day(start, COPENHAGEN) == date(2027, 1, 4)
    assert scheduled_day(start - timedelta(hours=1), COPENHAGEN) == date(2027, 1, 3)


def test_a_target_outside_the_range_is_a_programming_error() -> None:
    now = _before_lock(ORDINARY, COPENHAGEN)
    with pytest.raises(ValueError, match="weekly_target_range"):
        validate_plan([], now, ORDINARY, SETTINGS.weekly_target_range.max + 1, COPENHAGEN, SETTINGS)
    with pytest.raises(ValueError, match="Monday"):
        validate_plan([], now, ORDINARY + timedelta(days=1), 1, COPENHAGEN, SETTINGS)


# --- the planning window ---------------------------------------------------------------------


@pytest.mark.parametrize("tz", [COPENHAGEN, KOLKATA])
@pytest.mark.parametrize("week", [SPRING, AUTUMN, ORDINARY])
def test_planning_is_open_until_the_lock_instant(week: date, tz: tzinfo) -> None:
    lock = plan_lock_at(week, tz, SETTINGS)
    assert planning_open(lock - ONE_SECOND, week, tz, SETTINGS) is True
    assert planning_open(lock, week, tz, SETTINGS) is False


# --- weeks of a pact ---------------------------------------------------------------------------


def _pact(first: date, weeks: int, tz: tzinfo) -> tuple[date, datetime]:
    return first, local_to_utc(first + timedelta(weeks=weeks), time.min, tz)


def test_a_week_is_in_the_pact_from_its_first_monday_to_its_end() -> None:
    starts_on, ends_at = _pact(ORDINARY, 2, COPENHAGEN)
    assert week_in_pact(ORDINARY, starts_on, ends_at, COPENHAGEN) is True
    assert week_in_pact(ORDINARY + timedelta(weeks=1), starts_on, ends_at, COPENHAGEN) is True
    assert week_in_pact(ORDINARY + timedelta(weeks=2), starts_on, ends_at, COPENHAGEN) is False
    assert week_in_pact(ORDINARY - timedelta(weeks=1), starts_on, ends_at, COPENHAGEN) is False
    assert week_in_pact(ORDINARY + timedelta(days=1), starts_on, ends_at, COPENHAGEN) is False


def test_the_current_week_is_the_first_week_until_the_pact_starts() -> None:
    starts_on, ends_at = _pact(ORDINARY, 2, COPENHAGEN)
    before = local_to_utc(date(2026, 12, 23), time(12, 0), COPENHAGEN)
    assert current_week_start(before, starts_on, ends_at, COPENHAGEN) == ORDINARY
    second = local_to_utc(date(2027, 1, 6), time(12, 0), COPENHAGEN)
    assert current_week_start(second, starts_on, ends_at, COPENHAGEN) == date(2027, 1, 4)
    assert current_week_start(ends_at, starts_on, ends_at, COPENHAGEN) is None


# --- the tick's candidate weeks ----------------------------------------------------------------


@pytest.mark.parametrize("tz", [COPENHAGEN, KOLKATA])
@pytest.mark.parametrize("week", [SPRING, AUTUMN, ORDINARY])
def test_a_week_is_due_from_its_lock_instant(week: date, tz: tzinfo) -> None:
    starts_on, ends_at = _pact(week, 4, tz)
    lock = plan_lock_at(week, tz, SETTINGS)
    assert due_week_starts(lock - ONE_SECOND, starts_on, ends_at, tz, SETTINGS) == ()
    assert due_week_starts(lock, starts_on, ends_at, tz, SETTINGS) == (week,)


def test_the_current_week_stays_due_after_its_lock_so_a_late_tick_locks_it() -> None:
    starts_on, ends_at = _pact(ORDINARY, 4, COPENHAGEN)
    monday_morning = local_to_utc(ORDINARY, time(9, 0), COPENHAGEN)
    assert due_week_starts(monday_morning, starts_on, ends_at, COPENHAGEN, SETTINGS) == (ORDINARY,)


def test_on_sunday_evening_both_the_current_and_the_next_week_are_due() -> None:
    starts_on, ends_at = _pact(ORDINARY, 4, COPENHAGEN)
    second = ORDINARY + timedelta(weeks=1)
    sunday_evening = plan_lock_at(second, COPENHAGEN, SETTINGS)
    got = due_week_starts(sunday_evening, starts_on, ends_at, COPENHAGEN, SETTINGS)
    assert got == (ORDINARY, second)


def test_no_week_after_the_pact_is_due() -> None:
    starts_on, ends_at = _pact(ORDINARY, 1, COPENHAGEN)
    sunday_evening = plan_lock_at(ORDINARY + timedelta(weeks=1), COPENHAGEN, SETTINGS)
    got = due_week_starts(sunday_evening, starts_on, ends_at, COPENHAGEN, SETTINGS)
    assert got == (ORDINARY,)
    assert due_week_starts(ends_at, starts_on, ends_at, COPENHAGEN, SETTINGS) == ()
