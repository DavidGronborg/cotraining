"""The snap window: written before the domain code (domain logic test first)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from cotraining.domain.snap_window import in_window, window_end
from cotraining.settings import Settings
from tests.fakes import FixedClock

SETTINGS = Settings()
TRIGGER = datetime(2026, 3, 29, 7, 30, tzinfo=UTC)  # synthetic instant, a DST-change morning
WINDOW = timedelta(seconds=SETTINGS.snap_window_seconds)
ONE_SECOND = timedelta(seconds=1)


def test_window_end_is_trigger_plus_snap_window_seconds() -> None:
    assert window_end(TRIGGER, SETTINGS) == TRIGGER + WINDOW


def test_window_end_follows_the_setting() -> None:
    short = Settings(snap_window_seconds=30)
    assert window_end(TRIGGER, short) == TRIGGER + timedelta(seconds=30)


def test_in_window_at_the_trigger() -> None:
    now = FixedClock(TRIGGER).now()
    assert in_window(now, TRIGGER, SETTINGS)


def test_in_window_one_second_before_the_end() -> None:
    now = FixedClock(TRIGGER + WINDOW - ONE_SECOND).now()
    assert in_window(now, TRIGGER, SETTINGS)


def test_not_in_window_at_the_end() -> None:
    now = FixedClock(TRIGGER + WINDOW).now()
    assert not in_window(now, TRIGGER, SETTINGS)


def test_not_in_window_before_the_trigger() -> None:
    now = FixedClock(TRIGGER - ONE_SECOND).now()
    assert not in_window(now, TRIGGER, SETTINGS)


def test_naive_datetimes_are_refused() -> None:
    naive = datetime(2026, 3, 29, 7, 30)  # naive on purpose: the point of the test
    with pytest.raises(ValueError):
        window_end(naive, SETTINGS)
    with pytest.raises(ValueError):
        in_window(naive, TRIGGER, SETTINGS)
    with pytest.raises(ValueError):
        in_window(TRIGGER, naive, SETTINGS)
