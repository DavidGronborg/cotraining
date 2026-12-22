"""AC-6.2: reliability is verified over planned sessions in the rolling window, an integer 0 to 100.

Expected scores are written by hand (BRIEF.md:50, 70); the window is 8 weeks under the defaults.
"""

from __future__ import annotations

from datetime import timedelta

from cotraining.domain.game_facts import GameFact
from cotraining.domain.reliability import reliability
from cotraining.settings import DEFAULTS, Settings
from tests.domain.game_samples import DUE, A, B, missed, verified

AS_OF = DUE + timedelta(days=3)
EIGHT_WEEKS = timedelta(weeks=8)


def score(facts: list[GameFact], user: str = A, settings: Settings = DEFAULTS) -> int:
    return reliability(facts, user, AS_OF, settings)


def test_no_session_is_100() -> None:
    assert score([]) == 100


def test_three_verified_one_missed_is_75() -> None:
    facts: list[GameFact] = [
        verified(seq=1, session_id="s-1"),
        verified(seq=2, session_id="s-2", due_at=DUE - timedelta(days=1)),
        verified(seq=3, session_id="s-3", due_at=DUE - timedelta(days=2)),
        missed(seq=4, session_id="s-4", due_at=DUE - timedelta(days=3)),
    ]
    assert score(facts) == 75


def test_two_verified_one_missed_is_66_floored() -> None:
    facts: list[GameFact] = [
        verified(seq=1, session_id="s-1"),
        verified(seq=2, session_id="s-2", due_at=DUE - timedelta(days=1)),
        missed(seq=3, session_id="s-3", due_at=DUE - timedelta(days=2)),
    ]
    assert score(facts) == 66


def test_only_missed_is_0() -> None:
    facts: list[GameFact] = [
        missed(seq=1, session_id="s-1"),
        missed(seq=2, session_id="s-2", due_at=DUE - timedelta(days=1)),
    ]
    assert score(facts) == 0


def test_window_is_open_at_its_start_and_closed_at_as_of() -> None:
    edge = AS_OF - EIGHT_WEEKS
    facts: list[GameFact] = [
        verified(seq=1, session_id="s-in"),
        missed(seq=2, session_id="s-too-old", due_at=edge - timedelta(seconds=1)),
        missed(seq=3, session_id="s-at-edge", due_at=edge),
        missed(seq=4, session_id="s-future", due_at=AS_OF + timedelta(seconds=1)),
    ]
    assert score(facts) == 100
    inside = [*facts, missed(seq=5, session_id="s-just-in", due_at=edge + timedelta(seconds=1))]
    assert score(inside) == 50


def test_session_due_exactly_at_as_of_counts() -> None:
    assert score([missed(due_at=AS_OF)]) == 0


def test_rescue_does_not_count_and_the_rescued_partner_still_drops() -> None:
    facts: list[GameFact] = [
        missed(seq=1, session_id="s-b", owner_id=B),
        verified(seq=2, session_id="s-rescue", owner_id=A, verifier_id=B, is_rescue=True),
        verified(seq=3, session_id="s-b-2", owner_id=B, verifier_id=A),
    ]
    assert score(facts, user=B) == 50
    assert score(facts, user=A) == 100  # the rescue is not a planned session of A's


def test_auto_approved_and_manual_check_in_count_as_verified() -> None:
    facts: list[GameFact] = [
        verified(seq=1, session_id="s-auto", verifier_id=None),
        verified(seq=2, session_id="s-manual", snap_count=0, due_at=DUE - timedelta(days=1)),
        missed(seq=3, session_id="s-missed", due_at=DUE - timedelta(days=2)),
        missed(seq=4, session_id="s-missed-2", due_at=DUE - timedelta(days=3)),
    ]
    assert score(facts) == 50


def test_other_users_sessions_do_not_change_the_score() -> None:
    facts: list[GameFact] = [
        verified(seq=1, session_id="s-a"),
        missed(seq=2, session_id="s-b", owner_id=B),
        missed(seq=3, session_id="s-b-2", owner_id=B, due_at=DUE - timedelta(days=1)),
    ]
    assert score(facts) == 100


def test_window_comes_from_settings() -> None:
    facts: list[GameFact] = [
        verified(seq=1, session_id="s-1"),
        missed(seq=2, session_id="s-old", due_at=AS_OF - timedelta(weeks=2)),
    ]
    assert score(facts) == 50
    assert score(facts, settings=Settings(reliability_window_weeks=1)) == 100


def test_a_repeated_fact_counts_once() -> None:
    facts: list[GameFact] = [
        verified(seq=1, session_id="s-1"),
        missed(seq=2, session_id="s-2", due_at=DUE - timedelta(days=1)),
        missed(seq=2, session_id="s-2", due_at=DUE - timedelta(days=1)),
    ]
    assert score(facts) == 50


def test_verified_then_later_missed_is_missed_in_either_arrival_order() -> None:
    v = verified(seq=1, session_id="s-1")  # verified 4h35m after the slot start
    m = missed(seq=2, session_id="s-1", missed_after=timedelta(hours=5))
    assert score([v, m]) == 0
    assert score([m, v]) == 0


def test_missed_then_later_verified_is_verified_in_either_arrival_order() -> None:
    m = missed(seq=1, session_id="s-1", missed_after=timedelta(hours=1))
    v = verified(seq=2, session_id="s-1")
    assert score([m, v]) == 100
    assert score([v, m]) == 100


def test_scale_comes_from_settings() -> None:
    facts: list[GameFact] = [
        verified(seq=1, session_id="s-1"),
        verified(seq=2, session_id="s-2", due_at=DUE - timedelta(days=1)),
        verified(seq=3, session_id="s-3", due_at=DUE - timedelta(days=2)),
        missed(seq=4, session_id="s-4", due_at=DUE - timedelta(days=3)),
    ]
    assert score(facts, settings=Settings(reliability_scale=10)) == 7  # 7.5 floored
    assert score([], settings=Settings(reliability_scale=10)) == 10
