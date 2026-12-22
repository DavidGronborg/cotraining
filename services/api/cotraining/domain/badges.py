"""The five Brief badges as a pure fold over game facts (SPEC AC-6.3, AC-6.6; BRIEF.md:71).

Each badge is awarded once per owner, at the fact that triggers it:

- ``first_verified_session`` (user: the session's owner): the owner's earliest verified session;
  a manual check-in with zero snaps is one (D8);
- ``first_rescue`` (pact): the pact's earliest verified rescue session;
- ``pact_completed_4_weeks`` (pact): a pact completed at full length whose length is at least
  ``badge_pact_weeks``;
- ``streak_10_weeks`` (pact): the closed week, in ``week_start`` order, at which the run of
  consecutive succeeded weeks reaches ``badge_streak_weeks`` (a failed week resets the run, and
  so does a gap: a week with no closed fact breaks the run);
- ``verifications_given_50`` (user: the verifier): the fact at which the verifier's count of
  distinct sessions verified reaches ``badge_verifications_given``, at any speed; an
  auto-approval is nobody's verification.

The enum values name the Brief's milestones; the thresholds come from ``Settings``. The fold is
order- and duplicate-independent: it reads ``resolved(events)``, one fact per subject, the later
by ``(at, seq)`` (the rule XP and reliability use too), applied in ``(at, seq)`` order, and weeks
in ``week_start`` order. A session verified and later missed triggers nothing. The streak run is
counted here over closed weeks, not taken from
``dom-week-close-streak-verdict``'s streak module.
Decisions: docs/DECISIONS.md, W3 slice dom-game-projections, items 1, 9 and 11 to 13.

Pure: no I/O, no clock, no random.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from enum import StrEnum

from cotraining.domain.game_facts import (
    GameFact,
    PactCompletedFact,
    SessionVerifiedFact,
    WeekClosedFact,
    resolved,
)
from cotraining.settings import Settings


class Badge(StrEnum):
    FIRST_VERIFIED_SESSION = "first_verified_session"
    PACT_COMPLETED_4_WEEKS = "pact_completed_4_weeks"
    STREAK_10_WEEKS = "streak_10_weeks"
    FIRST_RESCUE = "first_rescue"
    VERIFICATIONS_GIVEN_50 = "verifications_given_50"


class BadgeOwner(StrEnum):
    PACT = "pact"
    USER = "user"


@dataclass(frozen=True, slots=True, kw_only=True)
class BadgeAward:
    """A badge awarded to a pact or a user at the triggering fact's instant and ``seq``."""

    badge: Badge
    owner_kind: BadgeOwner
    owner_id: str
    at: datetime
    seq: int


def fold_badges(events: Iterable[GameFact], settings: Settings) -> frozenset[BadgeAward]:
    """Every badge awarded by the facts, once per ``(badge, owner)``, in any input order."""
    awarded: dict[tuple[Badge, BadgeOwner, str], BadgeAward] = {}

    def award(badge: Badge, kind: BadgeOwner, owner_id: str, fact: GameFact) -> None:
        awarded.setdefault(
            (badge, kind, owner_id),
            BadgeAward(badge=badge, owner_kind=kind, owner_id=owner_id, at=fact.at, seq=fact.seq),
        )

    verified_by: dict[str, set[str]] = {}
    weeks: dict[str, dict[date, WeekClosedFact]] = {}
    for fact in resolved(events):
        match fact:
            case SessionVerifiedFact():
                award(Badge.FIRST_VERIFIED_SESSION, BadgeOwner.USER, fact.owner_id, fact)
                if fact.is_rescue:
                    award(Badge.FIRST_RESCUE, BadgeOwner.PACT, fact.pact_id, fact)
                if fact.verifier_id is not None:
                    sessions = verified_by.setdefault(fact.verifier_id, set())
                    sessions.add(fact.session_id)
                    if len(sessions) >= settings.badge_verifications_given:
                        award(Badge.VERIFICATIONS_GIVEN_50, BadgeOwner.USER, fact.verifier_id, fact)
            case PactCompletedFact():
                if fact.length_weeks >= settings.badge_pact_weeks:
                    award(Badge.PACT_COMPLETED_4_WEEKS, BadgeOwner.PACT, fact.pact_id, fact)
            case WeekClosedFact():
                # One fact per week stands (resolved): the later by (at, seq).
                weeks.setdefault(fact.pact_id, {})[fact.week_start] = fact
            case _:
                pass

    one_week = timedelta(weeks=1)
    for pact_id in sorted(weeks):
        run = 0
        previous: date | None = None
        for week_start in sorted(weeks[pact_id]):
            week = weeks[pact_id][week_start]
            if previous is not None and week_start - previous != one_week:
                run = 0  # a week with no closed fact breaks the run
            previous = week_start
            run = run + 1 if week.succeeded else 0
            if run >= settings.badge_streak_weeks:
                award(Badge.STREAK_10_WEEKS, BadgeOwner.PACT, pact_id, week)
                break
    return frozenset(awarded.values())
