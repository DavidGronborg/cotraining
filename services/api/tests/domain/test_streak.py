"""The shared streak and ``streak_state`` (SPEC AC-5.7, AC-6.7): a test per state and per
transition, with a frozen clock."""

from __future__ import annotations

import inspect
from dataclasses import fields, replace
from datetime import UTC, datetime, timedelta

import pytest

from cotraining.domain.pact_week import WeekOutcome
from cotraining.domain.streak import (
    StreakInputs,
    StreakState,
    fold_streak,
    next_streak,
    streak_state,
)
from cotraining.settings import Settings

SETTINGS = Settings()
NOW = datetime(2026, 3, 5, 12, 0, tzinfo=UTC)  # synthetic frozen clock
RISK = timedelta(hours=SETTINGS.streak_risk_hours)
ONE_US = timedelta(microseconds=1)
S = WeekOutcome.SUCCEEDED
F = WeekOutcome.FAILED
MILESTONE = SETTINGS.streak_milestones[0]
NOT_MILESTONE = MILESTONE + 1
assert NOT_MILESTONE not in SETTINGS.streak_milestones


def inputs(**overrides: object) -> StreakInputs:
    base = StreakInputs(
        count=NOT_MILESTONE,
        last_close=S,
        verified_since_close=True,
        rescue_used_this_week=False,
        owed_deadlines=(),
    )
    return replace(base, **overrides)  # type: ignore[arg-type]


def state(**overrides: object) -> StreakState:
    return streak_state(inputs(**overrides), now=NOW, settings=SETTINGS)


# --- the count ----------------------------------------------------------------------------------


def test_success_adds_one_and_failure_resets() -> None:
    assert next_streak(3, S) == 4
    assert next_streak(3, F) == 0
    assert next_streak(0, F) == 0


def test_a_negative_count_is_refused() -> None:
    with pytest.raises(ValueError):
        next_streak(-1, S)
    with pytest.raises(ValueError):
        state(count=-1)


def test_fold_replays_the_outcomes() -> None:
    assert fold_streak([]) == 0
    assert fold_streak([S, S, F, S]) == 1
    assert fold_streak([S, S, S]) == 3


# --- one test per state -------------------------------------------------------------------------


def test_building_when_on_track() -> None:
    assert state() is StreakState.BUILDING


def test_building_before_the_first_close() -> None:
    assert state(count=0, last_close=None, verified_since_close=False) is StreakState.BUILDING


def test_at_risk_inside_the_risk_window() -> None:
    assert state(owed_deadlines=(NOW + RISK,)) is StreakState.AT_RISK
    assert state(owed_deadlines=(NOW + ONE_US,)) is StreakState.AT_RISK


def test_not_at_risk_before_the_window_or_after_the_deadline() -> None:
    assert state(owed_deadlines=(NOW + RISK + ONE_US,)) is StreakState.BUILDING
    assert state(owed_deadlines=(NOW,)) is StreakState.BUILDING


def test_rescued_when_the_week_used_its_rescue() -> None:
    assert state(rescue_used_this_week=True) is StreakState.RESCUED


def test_lost_after_a_failed_close() -> None:
    assert state(count=0, last_close=F, verified_since_close=False) is StreakState.LOST


def test_milestone_when_the_count_reaches_one() -> None:
    assert state(count=MILESTONE, verified_since_close=False) is StreakState.MILESTONE


def test_every_configured_milestone_counts() -> None:
    for value in SETTINGS.streak_milestones:
        assert state(count=value, verified_since_close=False) is StreakState.MILESTONE


def test_a_count_off_the_list_is_no_milestone() -> None:
    assert state(count=NOT_MILESTONE, verified_since_close=False) is StreakState.BUILDING


# --- precedence ---------------------------------------------------------------------------------


def test_lost_outranks_risk_and_rescue() -> None:
    assert (
        state(
            count=0,
            last_close=F,
            verified_since_close=False,
            rescue_used_this_week=True,
            owed_deadlines=(NOW + ONE_US,),
        )
        is StreakState.LOST
    )


def test_milestone_outranks_risk_and_rescue() -> None:
    assert (
        state(
            count=MILESTONE,
            verified_since_close=False,
            rescue_used_this_week=True,
            owed_deadlines=(NOW + ONE_US,),
        )
        is StreakState.MILESTONE
    )


def test_at_risk_outranks_rescued() -> None:
    assert state(rescue_used_this_week=True, owed_deadlines=(NOW + ONE_US,)) is StreakState.AT_RISK


# --- transitions --------------------------------------------------------------------------------


def test_lost_to_building_on_the_first_verified_session() -> None:
    before = state(count=0, last_close=F, verified_since_close=False)
    after = state(count=0, last_close=F, verified_since_close=True)
    assert (before, after) == (StreakState.LOST, StreakState.BUILDING)


def test_milestone_to_building_on_the_first_verified_session() -> None:
    before = state(count=MILESTONE, verified_since_close=False)
    after = state(count=MILESTONE, verified_since_close=True)
    assert (before, after) == (StreakState.MILESTONE, StreakState.BUILDING)


def test_building_to_at_risk_as_the_clock_reaches_the_window() -> None:
    deadline = NOW + RISK
    owed = inputs(owed_deadlines=(deadline,))
    assert streak_state(owed, now=NOW - ONE_US, settings=SETTINGS) is StreakState.BUILDING
    assert streak_state(owed, now=NOW, settings=SETTINGS) is StreakState.AT_RISK


def test_at_risk_to_rescued_when_the_rescue_lands() -> None:
    before = state(owed_deadlines=(NOW + ONE_US,))
    after = state(rescue_used_this_week=True, owed_deadlines=())
    assert (before, after) == (StreakState.AT_RISK, StreakState.RESCUED)


def test_at_risk_to_building_when_the_owed_session_is_verified() -> None:
    before = state(owed_deadlines=(NOW + ONE_US,))
    after = state(owed_deadlines=())
    assert (before, after) == (StreakState.AT_RISK, StreakState.BUILDING)


def test_building_to_lost_and_to_milestone_at_the_close() -> None:
    assert state(count=MILESTONE - 1) is StreakState.BUILDING
    after_success = next_streak(MILESTONE - 1, S)
    assert (
        state(count=after_success, last_close=S, verified_since_close=False)
        is StreakState.MILESTONE
    )
    after_failure = next_streak(MILESTONE - 1, F)
    assert state(count=after_failure, last_close=F, verified_since_close=False) is StreakState.LOST


def test_rescued_to_building_when_a_new_week_starts() -> None:
    assert state(rescue_used_this_week=True) is StreakState.RESCUED
    assert state(rescue_used_this_week=False) is StreakState.BUILDING


# --- shared view and purity ---------------------------------------------------------------------


def test_no_member_or_viewer_input() -> None:
    names = set(inspect.signature(streak_state).parameters) | {f.name for f in fields(StreakInputs)}
    assert not any("member" in n or "viewer" in n or "user" in n for n in names)


def test_a_naive_clock_is_refused() -> None:
    with pytest.raises(ValueError):
        streak_state(inputs(), now=datetime(2026, 3, 5, 12, 0), settings=SETTINGS)  # noqa: DTZ001
