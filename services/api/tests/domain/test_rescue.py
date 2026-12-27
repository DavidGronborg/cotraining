"""The rescue's week-close helpers (SPEC AC-5.6, AC-5.7; W7c)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

from cotraining.domain.rescue import open_rescue_deadlines, rescue_tallies
from cotraining.domain.week_close import MemberTally
from cotraining.settings import Settings

SETTINGS = Settings()
A = "user-synthetic-a"
B = "user-synthetic-b"
MISSED = datetime(2026, 3, 8, 23, 0, tzinfo=UTC)  # synthetic


def test_tallies_are_ordered_by_member_and_carry_both_counts() -> None:
    tallies = rescue_tallies({B: 3, A: 2}, {A: 1, B: 3}, {A: 1})
    assert tallies == (
        MemberTally(member_id=A, target=2, verified=1, rescued=1),
        MemberTally(member_id=B, target=3, verified=3, rescued=0),
    )


def test_a_member_without_counts_has_zero() -> None:
    assert rescue_tallies({A: 2}, {}, {}) == (
        MemberTally(member_id=A, target=2, verified=0, rescued=0),
    )


def test_one_deadline_per_miss_while_a_rescue_is_left() -> None:
    later = MISSED + timedelta(hours=5)
    window = timedelta(hours=SETTINGS.rescue_window_hours)
    assert open_rescue_deadlines([MISSED, later], 0, SETTINGS) == (MISSED + window, later + window)


def test_no_deadline_once_the_weeks_rescues_are_used() -> None:
    used = SETTINGS.rescues_per_week
    assert open_rescue_deadlines([MISSED], used, SETTINGS) == ()


def test_more_rescues_per_week_keep_the_windows_open() -> None:
    settings = replace(SETTINGS, rescues_per_week=SETTINGS.rescues_per_week + 1)
    used = SETTINGS.rescues_per_week
    window = timedelta(hours=settings.rescue_window_hours)
    assert open_rescue_deadlines([MISSED], used, settings) == (MISSED + window,)


def test_no_miss_no_deadline() -> None:
    assert open_rescue_deadlines([], 0, SETTINGS) == ()
