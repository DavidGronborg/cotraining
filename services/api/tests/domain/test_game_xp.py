"""AC-6.1: pact XP per the Brief's XP table and the level rule ``100 x N^1.5``.

Every expected number is written by hand from the Brief (BRIEF.md:69, 75-82), never read from
``DEFAULTS`` or from ``xp.py``: a changed settings value or a wrong rule fails here.
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from cotraining.domain.game_facts import GameFact
from cotraining.domain.xp import XpKind, fold_xp, level_for
from cotraining.settings import DEFAULTS, Settings
from tests.domain.game_samples import (
    PACT,
    PACT_2,
    WEEK,
    A,
    B,
    missed,
    pact_completed,
    verified,
    week_closed,
)


@pytest.mark.parametrize(
    ("xp", "level"),
    [(0, 0), (99, 0), (100, 1), (282, 1), (283, 2), (799, 3), (800, 4), (2699, 8), (2700, 9)],
)
def test_level_boundaries(xp: int, level: int) -> None:
    assert level_for(xp, DEFAULTS) == level


def total(*facts: GameFact) -> int:
    result = fold_xp(facts, DEFAULTS)
    return result[PACT].total if PACT in result else 0


def test_session_verified_alone_is_10() -> None:
    fact = verified(
        start_after=timedelta(minutes=31),
        verify_after_submit=timedelta(hours=3),
    )
    assert total(fact) == 10


def test_started_exactly_30_minutes_after_slot_start_earns_the_bonus() -> None:
    assert total(verified(start_after=timedelta(minutes=30))) == 15


def test_started_before_slot_start_earns_the_bonus() -> None:
    assert total(verified(start_after=timedelta(minutes=-10))) == 15


def test_verification_within_2_hours_earns_3_for_the_verifier() -> None:
    fact = verified(verify_after_submit=timedelta(hours=2))
    result = fold_xp([fact], DEFAULTS)
    assert result[PACT].total == 13
    given = [e for e in result[PACT].entries if e.kind is XpKind.VERIFICATION_GIVEN]
    assert len(given) == 1
    assert given[0].earned_by == B
    assert given[0].xp == 3


def test_verification_one_second_late_earns_nothing() -> None:
    fact = verified(verify_after_submit=timedelta(hours=2, seconds=1))
    assert total(fact) == 10


def test_auto_approval_earns_no_verification_xp() -> None:
    fact = verified(verifier_id=None, verify_after_submit=timedelta(minutes=5))
    result = fold_xp([fact], DEFAULTS)
    assert result[PACT].total == 10
    assert all(e.kind is not XpKind.VERIFICATION_GIVEN for e in result[PACT].entries)


def test_manual_check_in_with_zero_snaps_is_a_verified_session() -> None:
    # D8: verified with zero snaps counts as a verified session.
    fact = verified(snap_count=0, start_after=timedelta(minutes=30))
    assert total(fact) == 15


def test_rescue_session_earns_30_and_no_fast_proof_bonus() -> None:
    fact = verified(is_rescue=True, start_after=timedelta(0))
    assert total(fact) == 30


def test_perfect_week_earns_25() -> None:
    assert total(week_closed(succeeded=True, rescue_count=0)) == 25


def test_succeeded_week_with_a_rescue_is_not_perfect() -> None:
    assert total(week_closed(succeeded=True, rescue_count=1)) == 0


def test_failed_week_earns_nothing() -> None:
    assert total(week_closed(succeeded=False, rescue_count=0)) == 0


def test_pact_completed_earns_100() -> None:
    assert total(pact_completed()) == 100


def test_missed_session_earns_nothing() -> None:
    assert total(missed()) == 0


def test_xp_lands_on_each_facts_own_pact() -> None:
    facts: list[GameFact] = [
        verified(seq=1, pact_id=PACT, session_id="s-1"),
        verified(seq=2, pact_id=PACT_2, session_id="s-2", owner_id=B, verifier_id=A),
        pact_completed(seq=3, pact_id=PACT_2),
    ]
    result = fold_xp(facts, DEFAULTS)
    assert result[PACT].total == 10
    assert result[PACT_2].total == 110


def test_a_pact_at_100_xp_has_level_1() -> None:
    result = fold_xp([pact_completed()], DEFAULTS)
    assert result[PACT].total == 100
    assert result[PACT].level == 1


def test_sums_across_facts_and_credits_a_repeated_fact_once() -> None:
    session = verified(seq=1, start_after=timedelta(minutes=5), verify_after_submit=timedelta(1))
    facts: list[GameFact] = [
        session,
        session,
        verified(seq=2, session_id="session-2"),
        week_closed(seq=3, week_start=WEEK),
        week_closed(seq=3, week_start=WEEK),
    ]
    # 15 (on time; verified after a day) + 10 + 25
    assert total(*facts) == 50


# --- non-default exponents (review F-M1): hand-computed from 100 x N^p ---


@pytest.mark.parametrize(
    ("exponent", "xp", "level"),
    [
        # 100 x 2^1.3 = 246.2..., 100 x 3^1.3 = 417.1..., 100 x 10^1.3 = 1995.2...
        (1.3, 246, 1),
        (1.3, 247, 2),
        (1.3, 417, 2),
        (1.3, 418, 3),
        (1.3, 1995, 9),
        (1.3, 1996, 10),
        # 100 x 2^1.6 = 303.1..., 100 x 3^1.6 = 579.9...
        (1.6, 303, 1),
        (1.6, 304, 2),
        (1.6, 579, 2),
        (1.6, 580, 3),
    ],
)
def test_a_non_dyadic_exponent_finishes_with_the_exact_level(
    exponent: float, xp: int, level: int
) -> None:
    assert level_for(xp, Settings(level_exponent=exponent)) == level


def test_fold_uses_the_configured_exponent() -> None:
    # 100 (completion) + 10 x 15 (ten on-time verified sessions) = 250: level 2 at 1.3, 1 at 1.5
    facts: list[GameFact] = [
        pact_completed(seq=100),
        *[verified(seq=i, session_id=f"s-{i}", start_after=timedelta(0)) for i in range(10)],
    ]
    assert fold_xp(facts, Settings(level_exponent=1.3))[PACT].level == 2
    assert fold_xp(facts, DEFAULTS)[PACT].level == 1


# --- conflicting facts for one subject: the later by (at, seq) wins (review F-m2, F-m3) ---


def test_verified_then_later_missed_earns_nothing_in_either_arrival_order() -> None:
    v = verified(seq=1)  # verified 4h35m after the slot start
    m = missed(seq=2, missed_after=timedelta(hours=5))
    assert total(v, m) == 0
    assert total(m, v) == 0


def test_missed_then_later_verified_earns_the_session() -> None:
    m = missed(seq=1, missed_after=timedelta(hours=1))
    v = verified(seq=2)
    assert total(m, v) == 10
    assert total(v, m) == 10


def test_a_perfect_week_reclosed_failed_loses_its_xp_in_either_arrival_order() -> None:
    perfect = week_closed(seq=3, succeeded=True)
    failed = week_closed(seq=4, succeeded=False)  # same closing instant, later seq
    assert total(perfect, failed) == 0
    assert total(failed, perfect) == 0
    assert total(week_closed(seq=4, succeeded=True), week_closed(seq=3, succeeded=False)) == 25
