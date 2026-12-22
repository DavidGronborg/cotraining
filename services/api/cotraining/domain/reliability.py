"""A user's reliability score as a pure fold over game facts (SPEC AC-6.2; BRIEF.md:50, 70).

Reliability is verified sessions over planned sessions, an integer from 0 to
``reliability_scale``, over the planned sessions whose slot start (``due_at``) falls in the
``reliability_window_weeks`` weeks ending at ``as_of``: the window ``(as_of - window, as_of]``.

- Only resolved sessions count (verified or missed): a session still in progress does not lower
  the score.
- A verified session counts whether a partner or the auto-approval verified it, and a manual
  check-in with zero snaps counts (D8).
- Rescue sessions are extra, not planned (AC-5.6): they count for nobody, and the rescued
  partner's missed session still lowers that partner's score (BRIEF.md:50).
- No resolved session in the window gives the full scale: no penalty without evidence.
- The score is floored (``verified x scale // planned``): it never overstates.

A session id counts once: the fold reads ``resolved(events)``, so a repeated fact is one session,
and if one session has both a verified and a missed fact, the later by ``(at, seq)`` wins (the
rule XP and badges use too), so the order the facts arrive in does not matter. The slow-verifier
penalty of AC-5.3 is not modelled (no formula exists; DECISIONS).
Decisions: docs/DECISIONS.md, W3 slice dom-game-projections, items 1 and 3 to 6.

Pure: no I/O, no clock, no random; ``as_of`` is an argument.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, timedelta

from cotraining.domain.game_facts import (
    GameFact,
    SessionMissedFact,
    SessionVerifiedFact,
    resolved,
)
from cotraining.settings import Settings


def reliability(
    events: Iterable[GameFact], user_id: str, as_of: datetime, settings: Settings
) -> int:
    """The user's reliability at ``as_of``, an integer 0 to ``reliability_scale``."""
    window_start = as_of - timedelta(weeks=settings.reliability_window_weeks)
    counted: dict[str, bool] = {}
    for fact in resolved(events):
        if not isinstance(fact, SessionVerifiedFact | SessionMissedFact):
            continue
        if fact.owner_id != user_id or not window_start < fact.due_at <= as_of:
            continue
        if isinstance(fact, SessionVerifiedFact):
            if fact.is_rescue:
                continue
            counted[fact.session_id] = True
        else:
            counted[fact.session_id] = False
    planned = len(counted)
    if planned == 0:
        return settings.reliability_scale
    verified = sum(1 for ok in counted.values() if ok)
    return verified * settings.reliability_scale // planned
