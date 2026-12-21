"""Snap-moment timing (AC-4.6 draw, AC-4.7 window): written before the domain code."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta, tzinfo

import pytest

from cotraining.domain.moment_draw import SessionTooShort, draw_moments, in_window, window_end
from cotraining.settings import Settings
from tests.fakes import FixedClock, SeededRandom

SETTINGS = Settings()
START = datetime(2026, 3, 29, 7, 0, tzinfo=UTC)  # synthetic instant
ONE_SECOND = timedelta(seconds=1)
LONGEST_PLANNED = 240
DRAWS = 10_000


def _fit(planned_minutes: int, s: Settings) -> int:
    """How many moments a session of whole minutes can hold under the margins and the gap."""
    span = planned_minutes - 2 * s.snap_edge_margin_minutes
    if span < 0:
        return 0
    return span // s.snap_min_gap_minutes + 1


def _first_fit(s: Settings) -> int:
    planned = 1
    while _fit(planned, s) < s.snaps_per_session_min:
        planned += 1
    return planned


def _assert_valid(
    moments: Sequence[datetime], started_at: datetime, planned_minutes: int, s: Settings
) -> None:
    assert s.snaps_per_session_min <= len(moments)
    assert len(moments) <= min(s.snaps_per_session_max, _fit(planned_minutes, s))
    for moment in moments:
        assert moment.tzinfo is not None
        assert moment.microsecond == 0
    margin = timedelta(minutes=s.snap_edge_margin_minutes)
    assert moments[0] >= started_at + margin
    assert moments[-1] <= started_at + timedelta(minutes=planned_minutes) - margin
    gap = timedelta(minutes=s.snap_min_gap_minutes)
    for earlier, later in zip(moments, moments[1:], strict=False):
        assert later > earlier
        assert later - earlier >= gap, "gap rule broken"


WIDE = Settings(
    snaps_per_session_min=1,
    snaps_per_session_max=6,
    snap_edge_margin_minutes=3,
    snap_min_gap_minutes=7,
)


@pytest.mark.parametrize("s", [SETTINGS, WIDE], ids=["defaults", "wide"])
def test_ten_thousand_seeded_draws_hold_count_margins_and_gap(s: Settings) -> None:
    rng = SeededRandom(20261221)
    planned_values = list(range(_first_fit(s), LONGEST_PLANNED + 1))
    counts_when_max_fits: set[int] = set()
    for i in range(DRAWS):
        planned = planned_values[i % len(planned_values)]
        moments = draw_moments(rng, START, planned, s)
        _assert_valid(moments, START, planned, s)
        if _fit(planned, s) >= s.snaps_per_session_max:
            counts_when_max_fits.add(len(moments))
    expected = set(range(s.snaps_per_session_min, s.snaps_per_session_max + 1))
    assert counts_when_max_fits == expected


def _offsets_seconds(moments: Sequence[datetime], s: Settings) -> list[int]:
    """Each moment's distance from the earliest instant it may take, in whole seconds."""
    earliest = START + timedelta(minutes=s.snap_edge_margin_minutes)
    return [(moment - earliest) // ONE_SECOND for moment in moments]


def test_single_moment_spreads_over_every_second_of_its_slack() -> None:
    # One minute of slack: the moment may fire at any of 61 seconds, both margins included.
    s = Settings(snaps_per_session_min=1, snaps_per_session_max=1)
    planned = 2 * s.snap_edge_margin_minutes + 1
    slack = 60
    rng = SeededRandom(20261221)
    seen: dict[int, int] = {}
    for _ in range(DRAWS):
        (offset,) = _offsets_seconds(draw_moments(rng, START, planned, s), s)
        seen[offset] = seen.get(offset, 0) + 1
    assert set(seen) == set(range(slack + 1)), "placement does not cover its slack"
    expected = DRAWS / (slack + 1)
    assert min(seen.values()) > expected / 2
    assert max(seen.values()) < expected * 3 / 2


def test_two_moments_reach_both_margins_and_are_uniform_over_placements() -> None:
    # One minute of slack for two moments: 61 * 62 / 2 = 1891 valid placements. Uniform
    # placement puts the pair exactly one gap apart in 61 of them (about 3.2 %); sorting two
    # independent draws would do it half as often (1 in 61, about 1.6 %).
    s = Settings(snaps_per_session_min=2, snaps_per_session_max=2)
    planned = 2 * s.snap_edge_margin_minutes + s.snap_min_gap_minutes + 1
    slack = 60
    gap_s = s.snap_min_gap_minutes * 60
    rng = SeededRandom(20261221)
    firsts: set[int] = set()
    lasts: set[int] = set()
    exactly_one_gap = 0
    for _ in range(DRAWS):
        first, last = _offsets_seconds(draw_moments(rng, START, planned, s), s)
        firsts.add(first)
        lasts.add(last - gap_s)
        exactly_one_gap += last - first == gap_s
    assert 0 in firsts, "the start margin is never reached"
    assert slack in lasts, "the end margin is never reached"
    assert len(firsts) > slack // 2
    assert len(lasts) > slack // 2
    placements = (slack + 1) * (slack + 2) // 2
    expected = DRAWS * (slack + 1) / placements
    assert expected * 3 / 4 < exactly_one_gap < expected * 5 / 4, "placement is not uniform"


class _SpringForward(tzinfo):
    """A synthetic zone that jumps from UTC+1 to UTC+2 at 02:00 wall time on 29 March 2026."""

    _JUMP = datetime(2026, 3, 29, 2, 0)  # naive on purpose: compared with wall time

    def utcoffset(self, dt: datetime | None) -> timedelta:
        if dt is not None and dt.replace(tzinfo=None) >= self._JUMP:
            return timedelta(hours=2)
        return timedelta(hours=1)

    def dst(self, dt: datetime | None) -> timedelta:
        return self.utcoffset(dt) - timedelta(hours=1)

    def tzname(self, dt: datetime | None) -> str:
        return "SYNTHETIC"


def test_non_utc_start_keeps_the_rules_in_absolute_time() -> None:
    # 01:30 wall time is 00:30 UTC; the session crosses the jump, so wall-clock arithmetic
    # would put moments before the start margin (or before the start) in absolute time.
    local_start = datetime(2026, 3, 29, 1, 30, tzinfo=_SpringForward())
    utc_start = local_start.astimezone(UTC)
    planned = 60
    for seed in range(200):
        moments = draw_moments(SeededRandom(seed), local_start, planned, SETTINGS)
        assert all(moment.utcoffset() == timedelta(0) for moment in moments)
        _assert_valid(moments, utc_start, planned, SETTINGS)
        assert moments == draw_moments(SeededRandom(seed), utc_start, planned, SETTINGS)


def test_default_minimum_session_draws_two_moments_at_the_edges() -> None:
    moments = draw_moments(SeededRandom(1), START, SETTINGS.session_min_minutes, SETTINGS)
    assert moments == (START + timedelta(minutes=5), START + timedelta(minutes=10))


def test_exact_refusal_boundary_draws_min_pinned() -> None:
    s = Settings(snaps_per_session_min=3, snaps_per_session_max=3)
    planned = 2 * s.snap_edge_margin_minutes + 2 * s.snap_min_gap_minutes
    moments = draw_moments(SeededRandom(1), START, planned, s)
    assert moments == (
        START + timedelta(minutes=5),
        START + timedelta(minutes=10),
        START + timedelta(minutes=15),
    )


def test_short_session_draws_fewer_than_max() -> None:
    s = Settings(snaps_per_session_min=2, snaps_per_session_max=6)
    planned = 2 * s.snap_edge_margin_minutes + 2 * s.snap_min_gap_minutes
    rng = SeededRandom(3)
    counts = set()
    for _ in range(200):
        moments = draw_moments(rng, START, planned, s)
        _assert_valid(moments, START, planned, s)
        counts.add(len(moments))
    assert max(counts) == 3


def test_session_that_cannot_fit_min_is_refused() -> None:
    with pytest.raises(SessionTooShort) as caught:
        draw_moments(SeededRandom(1), START, SETTINGS.session_min_minutes - 1, SETTINGS)
    message = str(caught.value)
    assert "2026" not in message
    assert ":" not in message
    assert caught.value.fits == 1
    assert caught.value.minimum == SETTINGS.snaps_per_session_min


class _NoRandom:
    def randbelow(self, n: int) -> int:
        raise AssertionError("refusal must come before any random call")


def test_refusal_needs_no_random_call() -> None:
    with pytest.raises(SessionTooShort):
        draw_moments(_NoRandom(), START, SETTINGS.session_min_minutes - 1, SETTINGS)


def test_same_seed_same_draw() -> None:
    first = draw_moments(SeededRandom(7), START, 60, SETTINGS)
    second = draw_moments(SeededRandom(7), START, 60, SETTINGS)
    assert first == second


@pytest.mark.parametrize(
    ("started_at", "planned", "s"),
    [
        (datetime(2026, 3, 29, 7, 0), 60, SETTINGS),  # naive on purpose
        (START, 0, SETTINGS),
        (START, -1, SETTINGS),
        (START, 60, Settings(snaps_per_session_min=3, snaps_per_session_max=2)),
        (START, 60, Settings(snaps_per_session_min=0)),
        (START, 60, Settings(snap_min_gap_minutes=0)),
        (START, 60, Settings(snap_edge_margin_minutes=-1)),
    ],
    ids=[
        "naive",
        "zero-minutes",
        "negative-minutes",
        "min-above-max",
        "min-zero",
        "gap-zero",
        "margin-negative",
    ],
)
def test_invalid_arguments_raise_value_error(
    started_at: datetime, planned: int, s: Settings
) -> None:
    with pytest.raises(ValueError):
        draw_moments(SeededRandom(1), started_at, planned, s)


# --- AC-4.7 capture window (absorbed from W0's snap_window tests, unchanged) ---

TRIGGER = datetime(2026, 3, 29, 7, 30, tzinfo=UTC)  # synthetic instant, a DST-change morning
WINDOW = timedelta(seconds=SETTINGS.snap_window_seconds)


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
