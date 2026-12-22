"""The in-process magic-link limiter (W3 decision 8)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from cotraining.app.identity.rate_limit import SlidingWindowLimiter
from tests.fakes import SettableClock

NOW = datetime(2026, 12, 21, 9, 30, tzinfo=UTC)
WINDOW = timedelta(minutes=60)


def test_limit_reached_refuses_and_the_window_frees_it() -> None:
    clock = SettableClock(NOW)
    limiter = SlidingWindowLimiter(clock, 3, WINDOW)
    assert [limiter.allow("a") for _ in range(4)] == [True, True, True, False]

    clock.advance(WINDOW - timedelta(seconds=1))
    assert not limiter.allow("a")
    clock.advance(timedelta(seconds=1))
    assert limiter.allow("a")


def test_keys_are_independent() -> None:
    limiter = SlidingWindowLimiter(SettableClock(NOW), 1, WINDOW)
    assert limiter.allow("a")
    assert limiter.allow("b")
    assert not limiter.allow("a")


def test_refusals_are_not_counted_and_old_keys_are_pruned() -> None:
    clock = SettableClock(NOW)
    limiter = SlidingWindowLimiter(clock, 1, WINDOW)
    assert limiter.allow("a")
    for _ in range(10):
        assert not limiter.allow("a")
    clock.advance(WINDOW)
    assert limiter.allow("b")
    assert limiter.allow("a")
    clock.advance(WINDOW)
    limiter.prune()
    assert limiter._hits == {}


def test_exhausted_peeks_without_counting() -> None:
    clock = SettableClock(NOW)
    limiter = SlidingWindowLimiter(clock, 2, WINDOW)
    for _ in range(5):
        assert not limiter.exhausted("a")
    assert limiter.allow("a")
    assert limiter.allow("a")
    assert limiter.exhausted("a")
    clock.advance(WINDOW)
    assert not limiter.exhausted("a")
