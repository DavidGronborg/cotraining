"""UUIDv7 ids: version 7, RFC variant, time-ordered across clock values, unique."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from cotraining.adapters.auth.ids import Uuid7Ids
from tests.fakes import SettableClock

NOW = datetime(2026, 12, 21, 9, 30, tzinfo=UTC)


def test_version_variant_and_timestamp() -> None:
    value = Uuid7Ids(SettableClock(NOW)).new_id()
    assert value.version == 7
    assert value.variant == uuid.RFC_4122
    assert value.int >> 80 == int(NOW.timestamp() * 1000)


def test_time_ordered_for_increasing_clock_values() -> None:
    clock = SettableClock(NOW)
    ids = Uuid7Ids(clock)
    drawn = []
    for _ in range(50):
        drawn.append(ids.new_id())
        clock.advance(timedelta(milliseconds=1))
    assert drawn == sorted(drawn, key=lambda u: u.int)


def test_unique_over_many_draws_at_one_instant() -> None:
    ids = Uuid7Ids(SettableClock(NOW))
    drawn = {ids.new_id() for _ in range(5000)}
    assert len(drawn) == 5000
