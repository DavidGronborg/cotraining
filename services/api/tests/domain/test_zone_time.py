"""Zone arithmetic: written before the domain code (domain logic test first)."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta, timezone, tzinfo

import pytest

from cotraining.domain.zone_time import (
    as_utc,
    date_in_week,
    local_date,
    local_to_utc,
    next_day_start,
    require_aware,
    week_end,
    week_start,
    week_start_date,
    weekday_of,
)
from cotraining.settings import Weekday
from tests.domain.zones import ADELAIDE, COPENHAGEN, KOLKATA
from tests.fakes import FixedClock

ONE_SECOND = timedelta(seconds=1)
NEW_YORK_WINTER = timezone(timedelta(hours=-5))  # a fixed zone west of UTC


def test_require_aware_rejects_a_naive_datetime() -> None:
    with pytest.raises(ValueError):
        require_aware(datetime(2026, 12, 21, 10, 0), "now")  # naive on purpose
    with pytest.raises(ValueError):
        as_utc(datetime(2026, 12, 21, 10, 0))  # naive on purpose


def test_as_utc_normalises_to_utc() -> None:
    local = datetime(2026, 12, 21, 10, 0, tzinfo=COPENHAGEN)
    assert as_utc(local) == datetime(2026, 12, 21, 9, 0, tzinfo=UTC)
    assert as_utc(local).utcoffset() == timedelta(0)


@pytest.mark.parametrize(
    ("day", "at", "zone", "expected"),
    [
        # Copenhagen spring forward: 02:30 does not exist, it shifts to 03:30 CEST
        (date(2027, 3, 28), time(2, 30), COPENHAGEN, datetime(2027, 3, 28, 1, 30, tzinfo=UTC)),
        # Copenhagen fall back: 02:30 occurs twice, the first (CEST) is taken
        (date(2026, 10, 25), time(2, 30), COPENHAGEN, datetime(2026, 10, 25, 0, 30, tzinfo=UTC)),
        (date(2026, 12, 21), time(10, 0), COPENHAGEN, datetime(2026, 12, 21, 9, 0, tzinfo=UTC)),
        # Kolkata, +05:30: local midnight is the previous UTC date
        (date(2026, 12, 21), time(0, 0), KOLKATA, datetime(2026, 12, 20, 18, 30, tzinfo=UTC)),
        # Adelaide spring forward (+09:30 to +10:30): 02:30 does not exist
        (date(2026, 10, 4), time(2, 30), ADELAIDE, datetime(2026, 10, 3, 17, 0, tzinfo=UTC)),
        # Adelaide fall back: 02:30 occurs twice, the first (+10:30) is taken
        (date(2027, 4, 4), time(2, 30), ADELAIDE, datetime(2027, 4, 3, 16, 0, tzinfo=UTC)),
    ],
)
def test_local_to_utc(day: date, at: time, zone: tzinfo, expected: datetime) -> None:
    result = local_to_utc(day, at, zone)
    assert result == expected
    assert result.utcoffset() == timedelta(0)


def test_local_to_utc_ignores_the_fold_of_the_time_given() -> None:
    second = time(2, 30, fold=1)
    assert local_to_utc(date(2026, 10, 25), second, COPENHAGEN) == datetime(
        2026, 10, 25, 0, 30, tzinfo=UTC
    )


def test_gap_result_reads_back_as_three_thirty_local() -> None:
    result = local_to_utc(date(2027, 3, 28), time(2, 30), COPENHAGEN)
    local = result.astimezone(COPENHAGEN)
    assert (local.hour, local.minute) == (3, 30)


def test_week_in_an_ordinary_week() -> None:
    now = FixedClock(datetime(2026, 12, 23, 12, 0, tzinfo=UTC)).now()
    assert week_start(now, COPENHAGEN) == datetime(2026, 12, 20, 23, 0, tzinfo=UTC)
    assert week_end(now, COPENHAGEN) == datetime(2026, 12, 27, 23, 0, tzinfo=UTC)
    assert week_end(now, COPENHAGEN) - week_start(now, COPENHAGEN) == timedelta(hours=168)


def test_spring_forward_week_is_167_hours_and_ends_at_local_midnight() -> None:
    now = FixedClock(datetime(2027, 3, 25, 12, 0, tzinfo=UTC)).now()
    start = week_start(now, COPENHAGEN)
    end = week_end(now, COPENHAGEN)
    assert start == datetime(2027, 3, 21, 23, 0, tzinfo=UTC)
    assert end == datetime(2027, 3, 28, 22, 0, tzinfo=UTC)
    assert end - start == timedelta(hours=167)
    local_end = end.astimezone(COPENHAGEN)
    assert (local_end.date(), local_end.time()) == (date(2027, 3, 29), time(0, 0))


def test_fall_back_week_is_169_hours_and_ends_at_local_midnight() -> None:
    now = FixedClock(datetime(2026, 10, 22, 12, 0, tzinfo=UTC)).now()
    start = week_start(now, COPENHAGEN)
    end = week_end(now, COPENHAGEN)
    assert start == datetime(2026, 10, 18, 22, 0, tzinfo=UTC)
    assert end == datetime(2026, 10, 25, 23, 0, tzinfo=UTC)
    assert end - start == timedelta(hours=169)
    local_end = end.astimezone(COPENHAGEN)
    assert (local_end.date(), local_end.time()) == (date(2026, 10, 26), time(0, 0))


def test_sunday_last_second_and_monday_midnight_belong_to_different_weeks() -> None:
    monday = datetime(2026, 12, 21, 0, 0, tzinfo=COPENHAGEN)
    sunday_last = FixedClock(monday - ONE_SECOND).now()
    monday_now = FixedClock(monday).now()
    assert week_end(sunday_last, COPENHAGEN) == as_utc(monday)
    assert week_start(monday_now, COPENHAGEN) == as_utc(monday)
    assert week_start(sunday_last, COPENHAGEN) == as_utc(monday) - timedelta(weeks=1)


def test_monday_locally_while_sunday_in_utc() -> None:
    # Kolkata Monday 2026-12-21 03:00 local is Sunday 2026-12-20 21:30 UTC
    now = FixedClock(datetime(2026, 12, 20, 21, 30, tzinfo=UTC)).now()
    assert local_date(now, KOLKATA) == date(2026, 12, 21)
    assert week_start_date(now, KOLKATA) == date(2026, 12, 21)
    assert week_start(now, KOLKATA) == datetime(2026, 12, 20, 18, 30, tzinfo=UTC)


def test_sunday_locally_while_monday_in_utc() -> None:
    # UTC-5 Sunday 2026-12-20 22:00 local is Monday 2026-12-21 03:00 UTC
    now = FixedClock(datetime(2026, 12, 21, 3, 0, tzinfo=UTC)).now()
    assert local_date(now, NEW_YORK_WINTER) == date(2026, 12, 20)
    assert week_start_date(now, NEW_YORK_WINTER) == date(2026, 12, 14)
    assert week_start(now, NEW_YORK_WINTER) == datetime(2026, 12, 14, 5, 0, tzinfo=UTC)
    assert week_end(now, NEW_YORK_WINTER) == datetime(2026, 12, 21, 5, 0, tzinfo=UTC)


def test_next_day_start_across_the_copenhagen_transition_days() -> None:
    spring = date(2027, 3, 28)
    autumn = date(2026, 10, 25)
    assert next_day_start(spring, COPENHAGEN) == datetime(2027, 3, 28, 22, 0, tzinfo=UTC)
    assert next_day_start(spring, COPENHAGEN) - local_to_utc(
        spring, time.min, COPENHAGEN
    ) == timedelta(hours=23)
    assert next_day_start(autumn, COPENHAGEN) == datetime(2026, 10, 25, 23, 0, tzinfo=UTC)
    assert next_day_start(autumn, COPENHAGEN) - local_to_utc(
        autumn, time.min, COPENHAGEN
    ) == timedelta(hours=25)


def test_week_functions_reject_naive_now() -> None:
    naive = datetime(2026, 12, 21, 10, 0)  # naive on purpose
    with pytest.raises(ValueError):
        week_start(naive, COPENHAGEN)
    with pytest.raises(ValueError):
        week_end(naive, COPENHAGEN)
    with pytest.raises(ValueError):
        local_date(naive, COPENHAGEN)


def test_weekday_helpers() -> None:
    assert weekday_of(date(2026, 12, 21)) is Weekday.MONDAY
    assert weekday_of(date(2026, 12, 27)) is Weekday.SUNDAY
    assert date_in_week(date(2026, 12, 21), Weekday.SUNDAY) == date(2026, 12, 27)
    assert date_in_week(date(2026, 12, 21), Weekday.MONDAY) == date(2026, 12, 21)
