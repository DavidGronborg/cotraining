"""The test-only rule zones agree with published IANA transitions, and with ``ZoneInfo``."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pytest

from tests.domain.zones import ADELAIDE, COPENHAGEN, KOLKATA, ZONES, RuleZone

CET = timedelta(hours=1)
CEST = timedelta(hours=2)
ACST = timedelta(hours=9, minutes=30)
ACDT = timedelta(hours=10, minutes=30)
IST = timedelta(hours=5, minutes=30)


@pytest.mark.parametrize(
    ("zone", "instant", "offset"),
    [
        (COPENHAGEN, datetime(2027, 3, 28, 0, 59, 59, tzinfo=UTC), CET),
        (COPENHAGEN, datetime(2027, 3, 28, 1, 0, 0, tzinfo=UTC), CEST),
        (COPENHAGEN, datetime(2026, 10, 25, 0, 59, 59, tzinfo=UTC), CEST),
        (COPENHAGEN, datetime(2026, 10, 25, 1, 0, 0, tzinfo=UTC), CET),
        (COPENHAGEN, datetime(2026, 12, 21, 9, 0, tzinfo=UTC), CET),
        (ADELAIDE, datetime(2026, 10, 3, 16, 29, 59, tzinfo=UTC), ACST),
        (ADELAIDE, datetime(2026, 10, 3, 16, 30, 0, tzinfo=UTC), ACDT),
        (ADELAIDE, datetime(2027, 4, 3, 16, 29, 59, tzinfo=UTC), ACDT),
        (ADELAIDE, datetime(2027, 4, 3, 16, 30, 0, tzinfo=UTC), ACST),
        (ADELAIDE, datetime(2026, 12, 31, 23, 0, tzinfo=UTC), ACDT),
        (KOLKATA, datetime(2026, 1, 1, 0, 0, tzinfo=UTC), IST),
        (KOLKATA, datetime(2026, 7, 1, 0, 0, tzinfo=UTC), IST),
    ],
)
def test_known_offsets(zone: RuleZone, instant: datetime, offset: timedelta) -> None:
    assert instant.astimezone(zone).utcoffset() == offset


def test_gap_fold_zero_takes_the_offset_before_the_transition() -> None:
    gap = datetime(2027, 3, 28, 2, 30, tzinfo=COPENHAGEN)
    assert gap.utcoffset() == CET
    assert gap.replace(fold=1).utcoffset() == CEST
    assert gap.astimezone(UTC) == datetime(2027, 3, 28, 1, 30, tzinfo=UTC)


def test_overlap_fold_zero_is_the_first_occurrence() -> None:
    overlap = datetime(2026, 10, 25, 2, 30, tzinfo=COPENHAGEN)
    assert overlap.utcoffset() == CEST
    assert overlap.replace(fold=1).utcoffset() == CET
    assert overlap.astimezone(UTC) == datetime(2026, 10, 25, 0, 30, tzinfo=UTC)
    second = datetime(2026, 10, 25, 1, 30, tzinfo=UTC).astimezone(COPENHAGEN)
    assert (second.hour, second.minute, second.fold) == (2, 30, 1)


@pytest.mark.parametrize("key", sorted(ZONES))
def test_rule_zone_agrees_with_zoneinfo(key: str) -> None:
    try:
        real = ZoneInfo(key)
    except ZoneInfoNotFoundError:
        pytest.skip(
            "no tz database in this environment "
            "(docs/DECISIONS.md, W2 decisions for slice dom-time-rules, decision 1)"
        )
    rule = ZONES[key]
    instant = datetime(2026, 1, 1, tzinfo=UTC)
    stop = datetime(2029, 1, 1, tzinfo=UTC)
    step = timedelta(minutes=30)
    while instant < stop:
        assert instant.astimezone(rule).utcoffset() == instant.astimezone(real).utcoffset(), (
            key,
            instant,
        )
        instant += step


@pytest.mark.parametrize("key", sorted(ZONES))
def test_rule_zone_local_to_utc_agrees_with_zoneinfo_on_transition_days(key: str) -> None:
    try:
        real = ZoneInfo(key)
    except ZoneInfoNotFoundError:
        pytest.skip(
            "no tz database in this environment "
            "(docs/DECISIONS.md, W2 decisions for slice dom-time-rules, decision 1)"
        )
    rule = ZONES[key]
    instant = datetime(2026, 1, 1, tzinfo=UTC)
    stop = datetime(2029, 1, 1, tzinfo=UTC)
    step = timedelta(minutes=30)
    days = {date(2026, 7, 1)}  # a plain day too, so Kolkata (no transitions) is checked
    while instant < stop:
        if instant.astimezone(real).utcoffset() != (instant + step).astimezone(real).utcoffset():
            days.add((instant + step).astimezone(real).date())
        instant += step
    if key != "Asia/Kolkata":
        assert len(days) == 7, (key, sorted(days))
    for day in sorted(days):
        wall = datetime(day.year, day.month, day.day)
        end = wall + timedelta(days=1)
        while wall < end:
            for fold in (0, 1):
                ours = wall.replace(tzinfo=rule, fold=fold).astimezone(UTC)
                theirs = wall.replace(tzinfo=real, fold=fold).astimezone(UTC)
                assert ours == theirs, (key, wall, fold)
            wall += timedelta(minutes=15)
