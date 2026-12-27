"""The shared streak and its display state (SPEC AC-5.7, AC-6.7; A14).

The streak is a count of weeks: +1 when a week succeeds, 0 when it fails (AC-5.7). Its
``streak_state`` is one of ``building``, ``at_risk``, ``rescued``, ``lost`` and ``milestone``
(AC-6.7), computed from pact-level inputs only: no argument names a member or a viewer, so both
partners always see the same state. When states overlap the precedence is
``lost > milestone > at_risk > rescued > building`` (W3 decisions); ``lost`` and ``milestone``
show from the close until the current week's first verified session.

Nothing here reads a snap count, so a manual check-in with zero snaps (cotraining-D8) moves the
streak like any other verified session.

Pure: no I/O, no clock, no random.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

from cotraining.domain.pact_week import WeekOutcome
from cotraining.domain.planning_rules import is_past
from cotraining.domain.state_machine import require_aware
from cotraining.settings import Settings


class StreakState(StrEnum):
    BUILDING = "building"
    AT_RISK = "at_risk"
    RESCUED = "rescued"
    LOST = "lost"
    MILESTONE = "milestone"


def next_streak(count: int, outcome: WeekOutcome) -> int:
    """The streak after a week closes: +1 on success, 0 on failure (AC-5.7)."""
    if count < 0:
        raise ValueError(f"the streak count must not be negative, got {count}")
    if outcome is WeekOutcome.SUCCEEDED:
        return count + 1
    return 0


def fold_streak(outcomes: Iterable[WeekOutcome]) -> int:
    """The streak replayed from the week outcomes in order, from zero (AC-6.6, AC-6.7)."""
    count = 0
    for outcome in outcomes:
        count = next_streak(count, outcome)
    return count


@dataclass(frozen=True, slots=True, kw_only=True)
class StreakInputs:
    """The pact-level facts ``streak_state`` reads; the projection supplies them from events.

    ``last_close`` is the outcome of the last closed week (``None`` before the first close).
    ``verified_since_close`` is whether the current week has a verified session yet.
    ``owed_deadlines`` holds, for each session or rescue still owed in the current week, the
    instant it stops being possible: the week end for a planned session, the later of the week
    end and its rescue window for a rescue row, and the window end for an open rescue deadline.
    """

    count: int
    last_close: WeekOutcome | None
    verified_since_close: bool
    rescue_used_this_week: bool
    owed_deadlines: tuple[datetime, ...]


def _at_risk(deadlines: Iterable[datetime], now: datetime, settings: Settings) -> bool:
    window = timedelta(hours=settings.streak_risk_hours)
    return any(is_past(now, d - window) and not is_past(now, d) for d in deadlines)


def streak_state(inputs: StreakInputs, *, now: datetime, settings: Settings) -> StreakState:
    """The shared streak's display state at ``now`` (AC-6.7)."""
    require_aware(now, "now")
    if inputs.count < 0:
        raise ValueError(f"the streak count must not be negative, got {inputs.count}")
    if not inputs.verified_since_close:
        if inputs.last_close is WeekOutcome.FAILED:
            return StreakState.LOST
        if (
            inputs.last_close is WeekOutcome.SUCCEEDED
            and inputs.count in settings.streak_milestones
        ):
            return StreakState.MILESTONE
    if _at_risk(inputs.owed_deadlines, now, settings):
        return StreakState.AT_RISK
    if inputs.rescue_used_this_week:
        return StreakState.RESCUED
    return StreakState.BUILDING
