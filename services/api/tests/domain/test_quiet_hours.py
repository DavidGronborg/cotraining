"""AC-7.3: a push due inside the recipient's quiet hours, in their time zone, waits for the end."""

from __future__ import annotations

from datetime import UTC, datetime, tzinfo
from zoneinfo import ZoneInfo

import pytest

from cotraining.domain.quiet_hours import MINUTES_PER_DAY, QuietPolicy, in_quiet_window, release_at
from cotraining.settings import DEFAULTS

CPH = ZoneInfo("Europe/Copenhagen")
NYC = ZoneInfo("America/New_York")
START = DEFAULTS.quiet_hours_start_minute
END = DEFAULTS.quiet_hours_end_minute


def _release(due: datetime, tz: tzinfo = CPH, policy: QuietPolicy = QuietPolicy.hold) -> datetime:
    return release_at(due, tz, start_minute=START, end_minute=END, policy=policy)


def _cph(day: int, hour: int, minute: int, month: int = 12, fold: int = 0) -> datetime:
    return datetime(2026, month, day, hour, minute, fold=fold, tzinfo=CPH)


def test_the_defaults_are_22_to_07() -> None:
    assert (START, END) == (22 * 60, 7 * 60)
    assert MINUTES_PER_DAY == 24 * 60


@pytest.mark.parametrize(
    ("due", "expected"),
    [
        pytest.param(_cph(15, 21, 59), _cph(15, 21, 59), id="21:59-unchanged"),
        pytest.param(_cph(15, 22, 0), _cph(16, 7, 0), id="22:00-next-morning"),
        pytest.param(_cph(15, 23, 59), _cph(16, 7, 0), id="23:59-next-morning"),
        pytest.param(_cph(16, 0, 0), _cph(16, 7, 0), id="00:00-same-morning"),
        pytest.param(_cph(16, 6, 59), _cph(16, 7, 0), id="06:59-same-morning"),
        pytest.param(_cph(16, 7, 0), _cph(16, 7, 0), id="07:00-unchanged"),
    ],
)
def test_a_message_inside_the_window_waits_for_its_end(due: datetime, expected: datetime) -> None:
    released = _release(due)
    assert released == expected
    assert released.tzinfo is UTC


def test_an_exempt_message_is_never_held() -> None:
    due = _cph(15, 23, 0)
    assert _release(due, policy=QuietPolicy.exempt) == due


def test_a_same_day_window() -> None:
    due = _cph(15, 11, 0)
    released = release_at(due, CPH, start_minute=600, end_minute=720, policy=QuietPolicy.hold)
    assert released == _cph(15, 12, 0)
    later = _cph(15, 12, 0)
    assert release_at(later, CPH, start_minute=600, end_minute=720, policy=QuietPolicy.hold) == (
        later
    )


def test_an_empty_window_holds_nothing() -> None:
    due = _cph(15, 23, 0)
    assert release_at(due, CPH, start_minute=END, end_minute=END, policy=QuietPolicy.hold) == due


def test_spring_forward_releases_at_local_seven() -> None:
    # 2026-03-29: Copenhagen moves from CET to CEST; 07:00 CEST is 05:00 UTC.
    released = _release(_cph(28, 23, 0, month=3))
    assert released == datetime(2026, 3, 29, 5, 0, tzinfo=UTC)


@pytest.mark.parametrize("fold", [0, 1])
def test_fall_back_overlap_releases_at_local_seven(fold: int) -> None:
    # 2026-10-25: 02:00 to 03:00 happens twice; 07:00 CET is 06:00 UTC.
    released = _release(_cph(25, 2, 30, month=10, fold=fold))
    assert released == datetime(2026, 10, 25, 6, 0, tzinfo=UTC)


def test_the_recipients_zone_decides_not_copenhagen() -> None:
    # 03:00 UTC: 04:00 in Copenhagen (quiet), 22:00 the evening before in New York (quiet too).
    due = datetime(2026, 12, 16, 3, 0, tzinfo=UTC)
    assert _release(due, NYC) == datetime(2026, 12, 16, 7, 0, tzinfo=NYC)
    # 20:00 UTC: 21:00 in Copenhagen (not quiet), 15:00 in New York (not quiet).
    afternoon = datetime(2026, 12, 16, 20, 0, tzinfo=UTC)
    assert _release(afternoon, NYC) == afternoon
    # 22:30 UTC: 23:30 in Copenhagen (quiet), 17:30 in New York (not quiet).
    evening = datetime(2026, 12, 16, 22, 30, tzinfo=UTC)
    assert _release(evening, CPH) == _cph(17, 7, 0)
    assert _release(evening, NYC) == evening


def test_a_naive_due_is_refused() -> None:
    with pytest.raises(ValueError, match="due"):
        _release(datetime(2026, 12, 15, 23, 0))  # naive on purpose


@pytest.mark.parametrize("minute", [-1, 24 * 60])
def test_a_minute_outside_the_day_is_refused(minute: int) -> None:
    due = _cph(15, 23, 0)
    with pytest.raises(ValueError, match="start_minute"):
        release_at(due, CPH, start_minute=minute, end_minute=END, policy=QuietPolicy.hold)
    with pytest.raises(ValueError, match="end_minute"):
        release_at(due, CPH, start_minute=START, end_minute=minute, policy=QuietPolicy.hold)


# --- W12a (wp7-triggers-nudges): the silent policy and the pure window test (AC-7.3) ----------


def test_a_silent_message_is_never_held() -> None:
    # A partner's live snap inside quiet hours goes at once, without sound: not held (AC-7.3).
    due = _cph(15, 23, 0)
    assert _release(due, policy=QuietPolicy.silent) == due
    assert _release(_cph(15, 11, 0), policy=QuietPolicy.silent) == _cph(15, 11, 0)


def _inside(at: datetime, tz: tzinfo = CPH) -> bool:
    return in_quiet_window(at, tz, start_minute=START, end_minute=END)


@pytest.mark.parametrize(
    ("at", "inside"),
    [
        pytest.param(_cph(15, 21, 59), False, id="21:59"),
        pytest.param(_cph(15, 22, 0), True, id="22:00"),
        pytest.param(_cph(16, 0, 0), True, id="00:00"),
        pytest.param(_cph(16, 6, 59), True, id="06:59"),
        pytest.param(_cph(16, 7, 0), False, id="07:00"),
        pytest.param(_cph(16, 12, 0), False, id="12:00"),
    ],
)
def test_in_quiet_window_agrees_with_release_at_across_midnight(at: datetime, inside: bool) -> None:
    assert _inside(at) is inside
    assert (_release(at) != at) is inside


def test_in_quiet_window_on_a_same_day_window_and_an_empty_one() -> None:
    def same_day(at: datetime) -> bool:
        return in_quiet_window(at, CPH, start_minute=600, end_minute=720)

    assert not same_day(_cph(15, 9, 59))
    assert same_day(_cph(15, 10, 0))
    assert not same_day(_cph(15, 12, 0))
    assert not in_quiet_window(_cph(15, 23, 0), CPH, start_minute=600, end_minute=600)


def test_in_quiet_window_reads_the_recipients_zone_and_refuses_a_naive_instant() -> None:
    at = datetime(2026, 12, 15, 22, 30, tzinfo=UTC)  # 23:30 Copenhagen, 17:30 New York
    assert _inside(at, CPH)
    assert not _inside(at, NYC)
    with pytest.raises(ValueError, match="timezone-aware"):
        _inside(datetime(2026, 12, 15, 23, 0))  # noqa: DTZ001 - the naive instant is the test
