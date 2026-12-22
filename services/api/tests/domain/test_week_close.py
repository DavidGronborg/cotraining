"""Week close (SPEC AC-5.6, AC-5.7, AC-5.8): counting, the rescue gate and the close guard."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest

from cotraining.domain.pact_week import (
    PactWeekState,
    WeekClosed,
    WeekOutcome,
    WeekStatus,
)
from cotraining.domain.state_machine import RefusalReason, Refused, Transitioned
from cotraining.domain.week_close import (
    MemberTally,
    close_week,
    members_short,
    rescue_available,
    validate_tallies,
    week_close_ready_at,
    week_outcome,
)
from cotraining.settings import Settings

SETTINGS = Settings()
A = "user-synthetic-a"
B = "user-synthetic-b"
WEEK_END = datetime(2026, 3, 8, 23, 0, tzinfo=UTC)  # synthetic: Sunday 24:00 in Copenhagen
ONE_US = timedelta(microseconds=1)


def tally(member: str, target: int, verified: int, rescued: int = 0) -> MemberTally:
    return MemberTally(member_id=member, target=target, verified=verified, rescued=rescued)


def locked_week() -> PactWeekState:
    return PactWeekState(
        pact_id="pact-demo-1",
        week_start=date(2026, 3, 2),
        status=WeekStatus.LOCKED,
        locks_at=datetime(2026, 3, 1, 19, 0, tzinfo=UTC),
    )


def test_total_is_verified_plus_rescued() -> None:
    assert tally(A, 3, 2, 1).total == 3


def test_rescue_available_counts_rescues_per_week() -> None:
    assert rescue_available(0, SETTINGS) is True
    assert rescue_available(SETTINGS.rescues_per_week, SETTINGS) is False
    assert rescue_available(0, replace(SETTINGS, rescues_per_week=0)) is False


def test_rescue_available_refuses_a_negative_count() -> None:
    with pytest.raises(ValueError, match="negative"):
        rescue_available(-1, SETTINGS)


def test_every_member_meeting_target_succeeds() -> None:
    assert week_outcome([tally(A, 3, 3), tally(B, 2, 1, 1)], SETTINGS) is WeekOutcome.SUCCEEDED


def test_one_member_short_fails() -> None:
    tallies = [tally(A, 3, 5), tally(B, 2, 1)]
    assert week_outcome(tallies, SETTINGS) is WeekOutcome.FAILED
    assert members_short(tallies) == (B,)


def test_members_short_is_empty_on_success_and_keeps_input_order() -> None:
    assert members_short([tally(A, 3, 3), tally(B, 2, 2)]) == ()
    assert members_short([tally(B, 2, 0), tally(A, 3, 0)]) == (B, A)


def test_more_rescues_than_allowed_is_a_caller_bug() -> None:
    with pytest.raises(ValueError, match="rescues_per_week"):
        week_outcome([tally(A, 2, 1, 1), tally(B, 2, 1, 1)], SETTINGS)


@pytest.mark.parametrize(
    "tallies",
    [
        [],
        [tally(A, 2, 2), tally(A, 2, 2)],
        [tally(A, 2, -1)],
        [tally(A, 2, 1, -1)],
        [tally(A, 0, 0)],
        [tally(A, SETTINGS.weekly_target_range.max + 1, 0)],
    ],
)
def test_malformed_tallies_are_refused(tallies: list[MemberTally]) -> None:
    with pytest.raises(ValueError):
        validate_tallies(tallies, SETTINGS)


def test_a_manual_check_in_counts_like_any_verified_session() -> None:
    """cotraining-D8: a verified manual check-in has no snaps; the tally only sees 'verified'."""
    manual_only = [tally(A, 1, 1), tally(B, 1, 1)]
    assert week_outcome(manual_only, SETTINGS) is WeekOutcome.SUCCEEDED


def test_ready_at_is_the_later_of_week_end_and_rescue_deadlines() -> None:
    later = WEEK_END + timedelta(hours=5)
    assert week_close_ready_at(WEEK_END, []) == WEEK_END
    assert week_close_ready_at(WEEK_END, [WEEK_END - timedelta(hours=1), later]) == later


def test_close_before_the_week_end_is_too_early() -> None:
    state = locked_week()
    result = close_week(
        state,
        [tally(A, 1, 1)],
        now=WEEK_END - ONE_US,
        week_end_at=WEEK_END,
        rescue_deadlines=[],
        settings=SETTINGS,
    )
    assert isinstance(result, Refused)
    assert result.reason is RefusalReason.TOO_EARLY
    assert result.state == state


def test_close_waits_for_an_open_rescue_window() -> None:
    rescue_end = WEEK_END + timedelta(hours=SETTINGS.rescue_window_hours)
    early = close_week(
        locked_week(),
        [tally(A, 1, 1)],
        now=WEEK_END,
        week_end_at=WEEK_END,
        rescue_deadlines=[rescue_end],
        settings=SETTINGS,
    )
    assert isinstance(early, Refused)
    assert early.reason is RefusalReason.TOO_EARLY
    on_time = close_week(
        locked_week(),
        [tally(A, 1, 1)],
        now=rescue_end,
        week_end_at=WEEK_END,
        rescue_deadlines=[rescue_end],
        settings=SETTINGS,
    )
    assert isinstance(on_time, Transitioned)


def test_close_at_the_week_end_records_the_outcome_once() -> None:
    first = close_week(
        locked_week(),
        [tally(A, 2, 1), tally(B, 2, 2)],
        now=WEEK_END,
        week_end_at=WEEK_END,
        rescue_deadlines=[],
        settings=SETTINGS,
    )
    assert isinstance(first, Transitioned)
    assert first.state.status is WeekStatus.FAILED
    assert first.events == (
        WeekClosed(
            pact_id="pact-demo-1",
            week_start=date(2026, 3, 2),
            outcome=WeekOutcome.FAILED,
            at=WEEK_END,
        ),
    )
    again = close_week(
        first.state,
        [tally(A, 2, 1), tally(B, 2, 2)],
        now=WEEK_END + timedelta(hours=1),
        week_end_at=WEEK_END,
        rescue_deadlines=[],
        settings=SETTINGS,
    )
    assert isinstance(again, Refused)
    assert again.reason is RefusalReason.TERMINAL_STATE
    assert again.state == first.state


@pytest.mark.parametrize("status", [WeekStatus.SUCCEEDED, WeekStatus.FAILED])
def test_a_closed_week_is_terminal_whatever_the_time_and_tallies(status: WeekStatus) -> None:
    closed = replace(locked_week(), status=status)
    for now, tallies in [
        (WEEK_END - timedelta(days=1), [tally(A, 1, 1)]),  # before the ready instant
        (WEEK_END, []),  # malformed: no tally
        (WEEK_END, [tally(A, 1, -1)]),  # malformed: negative count
    ]:
        result = close_week(
            closed,
            tallies,
            now=now,
            week_end_at=WEEK_END,
            rescue_deadlines=[],
            settings=SETTINGS,
        )
        assert isinstance(result, Refused)
        assert result.reason is RefusalReason.TERMINAL_STATE
        assert result.state == closed


def test_a_planning_week_cannot_close() -> None:
    planning = replace(locked_week(), status=WeekStatus.PLANNING)
    result = close_week(
        planning,
        [],
        now=WEEK_END - timedelta(days=1),
        week_end_at=WEEK_END,
        rescue_deadlines=[],
        settings=SETTINGS,
    )
    assert isinstance(result, Refused)
    assert result.reason is RefusalReason.ILLEGAL_TRANSITION
    assert result.state == planning


def test_close_refuses_a_naive_now() -> None:
    with pytest.raises(ValueError):
        close_week(
            locked_week(),
            [tally(A, 1, 1)],
            now=datetime(2026, 3, 9, 0, 0),  # noqa: DTZ001 - naive on purpose
            week_end_at=WEEK_END,
            rescue_deadlines=[],
            settings=SETTINGS,
        )
