"""Pact XP and level as a pure fold over game facts (SPEC AC-6.1, AC-6.6; BRIEF.md:69, 75-82).

XP is pact XP (BRIEF.md:69): every entry lands on its fact's pact, and ``earned_by`` keeps who
earned it. The Brief's rows, each its own entry and each value from ``Settings``:

- a verified session earns ``xp_session_verified`` for its owner (AC-6.1: "proof submitted"
  means a verified session; D8: a manual check-in with zero snaps is one);
- a planned session started no later than ``fast_proof_minutes`` after its slot start earns
  ``xp_fast_proof_bonus`` (measured from Start, not from submit; rescues have no slot to be
  early for);
- a partner who verified within ``fast_verification_hours`` of the submit earns
  ``xp_verification_given``; an auto-approval earns none (nobody verified);
- a verified rescue session earns ``xp_rescue_session`` beside the session XP;
- a succeeded week with zero rescues earns ``xp_perfect_week``;
- a pact completed at full length earns ``xp_pact_completed``.

Level N needs ``level_xp_base x N^level_exponent`` XP; the level is the largest N whose
requirement is met (0 below the first), decided with exact integer arithmetic. The exponent is
read as the decimal it is written as (1.3 is 13/10), never as the float's binary value.

The fold is order- and duplicate-independent: it reads ``resolved(events)``, one fact per
subject, the later by ``(at, seq)`` (the rule reliability and badges use too), so a repeated fact
credits once, a session verified and later missed earns nothing, and a week re-closed failed
loses its perfect-week XP, whatever order the facts arrive in (``domain_events.seq`` is not
commit order). Decisions: docs/DECISIONS.md, W3 slice dom-game-projections, items 1, 2, 7 to 10
and 13.

Pure: no I/O, no clock, no random.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import timedelta
from enum import StrEnum
from fractions import Fraction
from types import MappingProxyType

from cotraining.domain.game_facts import (
    GameFact,
    PactCompletedFact,
    SessionMissedFact,
    SessionVerifiedFact,
    WeekClosedFact,
    resolved,
)
from cotraining.settings import Settings


class XpKind(StrEnum):
    SESSION_VERIFIED = "session_verified"
    FAST_PROOF = "fast_proof"
    VERIFICATION_GIVEN = "verification_given"
    RESCUE_SESSION = "rescue_session"
    PERFECT_WEEK = "perfect_week"
    PACT_COMPLETED = "pact_completed"


@dataclass(frozen=True, slots=True, kw_only=True)
class XpEntry:
    """One XP event: ``subject_id`` is the session, ``<pact>:<week start>`` or the pact."""

    kind: XpKind
    subject_id: str
    xp: int
    earned_by: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class PactXp:
    pact_id: str
    total: int
    level: int
    entries: tuple[XpEntry, ...]


def level_for(xp: int, settings: Settings) -> int:
    """The largest N with ``level_xp_base x N^level_exponent <= xp``, exactly.

    With the exponent as ``p/q``, ``base x N^(p/q) <= xp`` is ``base^q x N^p <= xp^q`` for
    non-negative values, so no float root can land one level low at a boundary. ``p/q`` comes
    from the exponent's decimal text: ``Fraction(1.3)`` would be the float's binary value, with
    a denominator near 2^52, and the powers would never finish.
    """
    exponent = Fraction(str(settings.level_exponent))
    p, q = exponent.numerator, exponent.denominator
    base_q = settings.level_xp_base**q
    xp_q = max(xp, 0) ** q
    level = 0
    while base_q * (level + 1) ** p <= xp_q:
        level += 1
    return level


def _entries(fact: GameFact, settings: Settings) -> list[tuple[str, XpEntry]]:
    match fact:
        case SessionVerifiedFact():
            out = [
                (
                    fact.pact_id,
                    XpEntry(
                        kind=XpKind.SESSION_VERIFIED,
                        subject_id=fact.session_id,
                        xp=settings.xp_session_verified,
                        earned_by=fact.owner_id,
                    ),
                )
            ]
            if fact.is_rescue:
                out.append(
                    (
                        fact.pact_id,
                        XpEntry(
                            kind=XpKind.RESCUE_SESSION,
                            subject_id=fact.session_id,
                            xp=settings.xp_rescue_session,
                            earned_by=fact.owner_id,
                        ),
                    )
                )
            elif fact.started_at <= fact.due_at + timedelta(minutes=settings.fast_proof_minutes):
                out.append(
                    (
                        fact.pact_id,
                        XpEntry(
                            kind=XpKind.FAST_PROOF,
                            subject_id=fact.session_id,
                            xp=settings.xp_fast_proof_bonus,
                            earned_by=fact.owner_id,
                        ),
                    )
                )
            fast = timedelta(hours=settings.fast_verification_hours)
            if fact.verifier_id is not None and fact.verified_at - fact.submitted_at <= fast:
                out.append(
                    (
                        fact.pact_id,
                        XpEntry(
                            kind=XpKind.VERIFICATION_GIVEN,
                            subject_id=fact.session_id,
                            xp=settings.xp_verification_given,
                            earned_by=fact.verifier_id,
                        ),
                    )
                )
            return out
        case WeekClosedFact():
            if not fact.succeeded or fact.rescue_count != 0:
                return []
            entry = XpEntry(
                kind=XpKind.PERFECT_WEEK,
                subject_id=f"{fact.pact_id}:{fact.week_start.isoformat()}",
                xp=settings.xp_perfect_week,
                earned_by=None,
            )
            return [(fact.pact_id, entry)]
        case PactCompletedFact():
            entry = XpEntry(
                kind=XpKind.PACT_COMPLETED,
                subject_id=fact.pact_id,
                xp=settings.xp_pact_completed,
                earned_by=None,
            )
            return [(fact.pact_id, entry)]
        case SessionMissedFact():
            return []


def fold_xp(events: Iterable[GameFact], settings: Settings) -> Mapping[str, PactXp]:
    """Each pact's XP total, level and entries, from the facts in any order."""
    credited: dict[tuple[str, XpKind, str], XpEntry] = {}
    for fact in resolved(events):
        for pact_id, entry in _entries(fact, settings):
            credited.setdefault((pact_id, entry.kind, entry.subject_id), entry)
    by_pact: dict[str, list[XpEntry]] = {}
    for (pact_id, _kind, _subject), entry in credited.items():
        by_pact.setdefault(pact_id, []).append(entry)
    result: dict[str, PactXp] = {}
    for pact_id in sorted(by_pact):
        entries = tuple(sorted(by_pact[pact_id], key=lambda e: (e.kind, e.subject_id)))
        xp_total = sum(e.xp for e in entries)
        result[pact_id] = PactXp(
            pact_id=pact_id,
            total=xp_total,
            level=level_for(xp_total, settings),
            entries=entries,
        )
    return MappingProxyType(result)
