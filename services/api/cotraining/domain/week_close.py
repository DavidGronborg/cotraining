"""Week close: count the week and close it (SPEC AC-5.6, AC-5.7, AC-5.8; E5-5, E5-6).

A week succeeds only if every member's verified plus rescued count meets that member's target
(AC-5.7). At most ``rescues_per_week`` rescues per pact per week (AC-5.6): ``rescue_available``
is the value the planned-session machine's ``Rescue`` command expects from its caller, and a
tally that claims more rescues than that is a caller bug, refused with ``ValueError``. The week
closes at its end or, later, when its last open rescue window ends (AC-5.6): the week machine's
``Close`` has no timing guard, so ``close_week`` holds it for a locked week and then delegates to
``pact_week.decide``; any other week goes to the machine first, whose terminal refusal makes a
second close a no-op before the time or the tallies are read (AC-X3, AC-5.7).

The counts arrive from the caller (W3 decisions): a manual check-in session with zero snaps
(cotraining-D8) counts like any other verified session, and nothing here reads a snap count.

Pure: no I/O, no clock, no random.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime

from cotraining.domain import pact_week
from cotraining.domain.pact_week import (
    Close,
    PactWeekState,
    WeekDecision,
    WeekOutcome,
    WeekStatus,
)
from cotraining.domain.planning_rules import is_past, week_close_at
from cotraining.domain.state_machine import RefusalReason, Refused, require_aware
from cotraining.settings import Settings


@dataclass(frozen=True, slots=True, kw_only=True)
class MemberTally:
    """One member's week: their target and how many of their sessions were verified or rescued.

    A slot counts once: the caller classifies it as verified or rescued, never both."""

    member_id: str
    target: int
    verified: int
    rescued: int

    @property
    def total(self) -> int:
        return self.verified + self.rescued


def rescue_available(rescues_used: int, settings: Settings) -> bool:
    """Whether the pact may still rescue a missed session this week (AC-5.6)."""
    if rescues_used < 0:
        raise ValueError(f"rescues_used must not be negative, got {rescues_used}")
    return rescues_used < settings.rescues_per_week


def validate_tallies(tallies: Sequence[MemberTally], settings: Settings) -> None:
    """Raise ``ValueError`` on a tally the pact rules cannot produce."""
    if not tallies:
        raise ValueError("a week needs at least one member tally")
    ids = [t.member_id for t in tallies]
    if len(set(ids)) != len(ids):
        raise ValueError(f"duplicate member in the tallies: {ids}")
    target_range = settings.weekly_target_range
    for t in tallies:
        if t.verified < 0 or t.rescued < 0:
            raise ValueError(f"{t.member_id}: counts must not be negative")
        if not target_range.min <= t.target <= target_range.max:
            raise ValueError(
                f"{t.member_id}: target {t.target} is outside "
                f"{target_range.min}..{target_range.max}"
            )
    rescued = sum(t.rescued for t in tallies)
    if rescued > settings.rescues_per_week:
        raise ValueError(f"{rescued} rescues exceed rescues_per_week ({settings.rescues_per_week})")


def week_outcome(tallies: Sequence[MemberTally], settings: Settings) -> WeekOutcome:
    """Succeeded only if every member's verified plus rescued count meets target (AC-5.7)."""
    validate_tallies(tallies, settings)
    if all(t.total >= t.target for t in tallies):
        return WeekOutcome.SUCCEEDED
    return WeekOutcome.FAILED


def members_short(tallies: Sequence[MemberTally]) -> tuple[str, ...]:
    """The members who missed their target, in input order: one forfeit entry each (AC-5.8)."""
    return tuple(t.member_id for t in tallies if t.total < t.target)


def week_close_ready_at(week_end_at: datetime, rescue_deadlines: Iterable[datetime]) -> datetime:
    """When the week may close: its end, or later the last open rescue deadline (AC-5.6)."""
    return week_close_at(week_end_at, rescue_deadlines)


def close_week(
    state: PactWeekState,
    tallies: Sequence[MemberTally],
    *,
    now: datetime,
    week_end_at: datetime,
    rescue_deadlines: Iterable[datetime],
    settings: Settings,
) -> WeekDecision:
    """Close the week with its counted outcome, or refuse ``too_early`` before it may close.

    The machine's own refusal comes first: a week that is not locked (still planning, or already
    closed) gets ``pact_week.decide``'s refusal whatever the time and the tallies, so a second
    call on the closed state is ``terminal_state`` with the state unchanged and no event (AC-5.7
    idempotence), and its tallies are not read. Only a locked week is timed and counted."""
    require_aware(now, "now")
    if state.status is not WeekStatus.LOCKED:
        # Every non-locked pair in pact_week.RULES is a Deny, which never reads the outcome.
        return pact_week.decide(state, Close(outcome=WeekOutcome.FAILED, at=now))
    if not is_past(now, week_close_ready_at(week_end_at, rescue_deadlines)):
        return Refused(
            state=state,
            reason=RefusalReason.TOO_EARLY,
            detail="the week or its last rescue window has not ended",
        )
    return pact_week.decide(state, Close(outcome=week_outcome(tallies, settings), at=now))
