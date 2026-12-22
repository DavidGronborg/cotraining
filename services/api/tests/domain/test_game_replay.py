"""Folding twice, in replayed order or with every fact replayed again gives the same result
(task; SPEC AC-6.6; BRIEF.md:84). ``domain_events.seq`` has gaps and is not commit order (W2
decision 9 of wp2-event-store-roles), so the folds must not depend on the input order.

Fixed permutations only: no random. One hand-written total keeps the equalities from passing on
an empty fold.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import timedelta

import pytest

from cotraining.domain.badges import Badge, fold_badges
from cotraining.domain.game_facts import GameFact
from cotraining.domain.reliability import reliability
from cotraining.domain.xp import PactXp, fold_xp
from cotraining.settings import DEFAULTS
from tests.domain.game_samples import (
    DUE,
    PACT,
    PACT_2,
    WEEK,
    A,
    B,
    C,
    missed,
    pact_completed,
    verified,
    week_closed,
)

AS_OF = DUE + timedelta(days=30)


def _history() -> list[GameFact]:
    facts: list[GameFact] = []
    seq = 0

    def next_seq() -> int:
        nonlocal seq
        seq += 1
        return seq

    # pact-demo-1: twenty planned sessions worth 10 each, three with a twist.
    for i in range(20):
        owner, partner = (A, B) if i % 2 == 0 else (B, A)
        facts.append(
            verified(
                seq=next_seq(),
                pact_id=PACT,
                session_id=f"p1-s{i}",
                owner_id=owner,
                # i == 1: auto-approval, no +3
                verifier_id=None if i == 1 else partner,
                due_at=DUE + timedelta(days=i),
                # i == 0: manual check-in (D8), started on time: +5
                snap_count=0 if i == 0 else 2,
                start_after=timedelta(minutes=5 if i == 0 else 45),
                # i == 2: verified within an hour: +3
                verify_after_submit=timedelta(hours=1 if i == 2 else 3),
            )
        )
    facts.append(
        verified(
            seq=next_seq(),
            pact_id=PACT,
            session_id="p1-rescue",
            owner_id=A,
            verifier_id=B,
            is_rescue=True,
            due_at=DUE + timedelta(days=3, hours=6),
        )
    )
    for i in range(3):
        facts.append(
            missed(
                seq=next_seq(),
                pact_id=PACT,
                session_id=f"p1-m{i}",
                owner_id=B,
                due_at=DUE + timedelta(days=i, hours=12),
            )
        )
    for i in range(10):
        facts.append(
            week_closed(seq=next_seq(), pact_id=PACT, week_start=WEEK + timedelta(weeks=i))
        )
    facts.append(
        week_closed(
            seq=next_seq(), pact_id=PACT, week_start=WEEK + timedelta(weeks=10), succeeded=False
        )
    )
    facts.append(pact_completed(seq=next_seq(), pact_id=PACT, length_weeks=12))

    # pact-demo-2: C's sessions verified by A, two missed, three weeks (one with a rescue).
    for i in range(10):
        facts.append(
            verified(
                seq=next_seq(),
                pact_id=PACT_2,
                session_id=f"p2-s{i}",
                owner_id=C,
                verifier_id=A,
                due_at=DUE + timedelta(days=i, hours=2),
            )
        )
    for i in range(2):
        facts.append(
            missed(
                seq=next_seq(),
                pact_id=PACT_2,
                session_id=f"p2-m{i}",
                owner_id=C,
                due_at=DUE + timedelta(days=i, hours=20),
            )
        )
    for i in range(3):
        facts.append(
            week_closed(
                seq=next_seq(),
                pact_id=PACT_2,
                week_start=WEEK + timedelta(weeks=i),
                rescue_count=1 if i == 0 else 0,
            )
        )
    return facts


HISTORY = _history()


def _orders(history: list[GameFact]) -> dict[str, list[GameFact]]:
    return {
        "as recorded": history,
        "reversed": list(reversed(history)),
        "rotated 7": history[7:] + history[:7],
        "rotated 19": history[19:] + history[:19],
        "rotated 33": history[33:] + history[:33],
        "even then odd": history[::2] + history[1::2],
        "replayed twice": history + history,
    }


def _xp(facts: list[GameFact]) -> Mapping[str, PactXp]:
    return dict(fold_xp(facts, DEFAULTS))


def _reliability(facts: list[GameFact]) -> object:
    return tuple(reliability(facts, user, AS_OF, DEFAULTS) for user in (A, B, C))


def _badges(facts: list[GameFact]) -> object:
    return fold_badges(facts, DEFAULTS)


FOLDS: dict[str, Callable[[list[GameFact]], object]] = {
    "xp": _xp,
    "reliability": _reliability,
    "badges": _badges,
}


def test_history_has_the_expected_shape() -> None:
    assert len(HISTORY) == 51  # 36 facts of pact-demo-1, 15 of pact-demo-2
    assert len(set(HISTORY)) == len(HISTORY)


def test_pact_demo_1_total_is_written_by_hand() -> None:
    # 20 sessions x 10, +5 on-time manual check-in, +3 fast verification, rescue 10 + 20,
    # 10 perfect weeks x 25, pact completed 100: 200 + 5 + 3 + 30 + 250 + 100 = 588.
    # Level 3: 100 x 3^1.5 = 519.6 <= 588 < 800 = 100 x 4^1.5.
    result = fold_xp(HISTORY, DEFAULTS)[PACT]
    assert result.total == 588
    assert result.level == 3


def test_reliability_is_written_by_hand() -> None:
    # A: 10 planned verified (the rescue is extra) = 100; B: 10 verified, 3 missed = 76;
    # C: 10 verified, 2 missed = 83.
    assert _reliability(HISTORY) == (100, 76, 83)


def test_badges_are_written_by_hand() -> None:
    got = {(a.badge, a.owner_id) for a in fold_badges(HISTORY, DEFAULTS)}
    assert got == {
        (Badge.FIRST_VERIFIED_SESSION, A),
        (Badge.FIRST_VERIFIED_SESSION, B),
        (Badge.FIRST_VERIFIED_SESSION, C),
        (Badge.FIRST_RESCUE, PACT),
        (Badge.PACT_COMPLETED_4_WEEKS, PACT),
        (Badge.STREAK_10_WEEKS, PACT),
    }


@pytest.mark.parametrize("fold", sorted(FOLDS))
def test_folding_twice_gives_the_same_result(fold: str) -> None:
    run = FOLDS[fold]
    assert run(HISTORY) == run(HISTORY)


@pytest.mark.parametrize("order", sorted(_orders(HISTORY)))
@pytest.mark.parametrize("fold", sorted(FOLDS))
def test_any_order_or_duplicate_replay_gives_the_same_result(fold: str, order: str) -> None:
    run = FOLDS[fold]
    assert run(_orders(HISTORY)[order]) == run(HISTORY)
