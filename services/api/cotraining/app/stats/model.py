"""Stats views and refusals (W7, wp6-projections-stats-api; AC-6.4, AC-6.7).

No view carries a snap (none exist before the WP4 gate, D6; the recap's best snap is W15's) or a
forfeit amount or currency (E6-4: no code reads them).
"""

from __future__ import annotations

import enum
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID


class StatsCode(enum.StrEnum):
    """Refusals of the creditor's settle (409, the code as ``detail``)."""

    NOT_CREDITOR = "not_creditor"  # only the entry's creditor settles it (AC-6.4)
    ALREADY_SETTLED = "already_settled"  # an entry is settled once


class StatsNotFound(Exception):
    """No such pact, week or forfeit entry for this caller: one refusal for every case (AC-X7)."""


class StatsConflict(Exception):
    """A settle the ledger refuses. ``code`` is a ``StatsCode`` value."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class BadgeView:
    badge: str
    awarded_at: datetime


@dataclass(frozen=True, slots=True)
class MemberStatsView:
    """A current member's reliability (0 to ``reliability_scale``, AC-6.2) and badges (AC-6.3)."""

    user_id: UUID
    reliability: int
    badges: Sequence[BadgeView]


@dataclass(frozen=True, slots=True)
class PactStatsView:
    """The ``pact_stats`` read model (AC-6.7): computed from the projection rows when read, the
    same for both members. ``milestone`` is the streak count when it is one of
    ``streak_milestones``, else ``None``."""

    pact_id: UUID
    xp: int
    level: int
    streak: int
    streak_state: str
    milestone: int | None
    badges: Sequence[BadgeView]
    members: Sequence[MemberStatsView]


@dataclass(frozen=True, slots=True)
class ForfeitView:
    """A forfeit ledger entry (AC-6.4): the pact's forfeit text, owed to the creditor."""

    id: UUID
    pact_week_id: UUID
    week_start: date | None
    user_id: UUID
    creditor_id: UUID | None
    forfeit_text: str | None
    created_at: datetime
    settled_at: datetime | None
    settled_by: UUID | None


@dataclass(frozen=True, slots=True)
class MemberRecapView:
    """A member's week: target, verified, missed and rescued sessions (their own planned ones; a
    rescued session is no longer missed), reliability at the week's end."""

    user_id: UUID
    target: int | None
    verified: int
    missed: int
    reliability: int
    rescued: int


@dataclass(frozen=True, slots=True)
class WeekRecapView:
    """One week's recap (AC-6.5 without the snap): the members, the week's outcome, the pact's
    streak once it closed and the XP the week's sessions and outcome earned."""

    pact_id: UUID
    week_start: date
    status: str
    closed_at: datetime | None
    streak: int | None
    xp: int
    members: Sequence[MemberRecapView]
    forfeits: Sequence[ForfeitView]
