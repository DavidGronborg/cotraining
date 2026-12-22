"""AC-6.3: each of the five Brief badges is awarded once, on its trigger (BRIEF.md:71).

Thresholds are written by hand here (4 weeks, 10 weeks, 50 verifications), never read from
``DEFAULTS``.
"""

from __future__ import annotations

from collections import Counter
from datetime import timedelta

from cotraining.domain.badges import Badge, BadgeAward, BadgeOwner, fold_badges
from cotraining.domain.game_facts import GameFact
from cotraining.settings import DEFAULTS, Settings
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


def awards(facts: list[GameFact], badge: Badge, settings: Settings = DEFAULTS) -> list[BadgeAward]:
    return sorted(
        (a for a in fold_badges(facts, settings) if a.badge is badge),
        key=lambda a: (a.owner_kind, a.owner_id),
    )


def weeks(outcomes: list[bool], *, pact_id: str = PACT, seq0: int = 100) -> list[GameFact]:
    return [
        week_closed(
            seq=seq0 + i, pact_id=pact_id, week_start=WEEK + timedelta(weeks=i), succeeded=ok
        )
        for i, ok in enumerate(outcomes)
    ]


# --- first verified session: user badge for the owner ---


def test_first_verified_session_is_awarded_at_the_earliest_verified_fact() -> None:
    first = verified(seq=7, session_id="s-1", due_at=DUE)
    later = verified(seq=3, session_id="s-2", due_at=DUE + timedelta(days=1))
    got = awards([later, first], Badge.FIRST_VERIFIED_SESSION)
    assert got == [
        BadgeAward(
            badge=Badge.FIRST_VERIFIED_SESSION,
            owner_kind=BadgeOwner.USER,
            owner_id=A,
            at=first.verified_at,
            seq=7,
        )
    ]


def test_manual_check_in_with_zero_snaps_triggers_first_verified_session() -> None:
    got = awards([verified(snap_count=0)], Badge.FIRST_VERIFIED_SESSION)
    assert [(a.owner_kind, a.owner_id) for a in got] == [(BadgeOwner.USER, A)]


def test_a_missed_session_triggers_nothing() -> None:
    assert fold_badges([missed()], DEFAULTS) == frozenset()


def test_each_owner_gets_their_own_first_verified_session() -> None:
    facts: list[GameFact] = [
        verified(seq=1, session_id="s-a", owner_id=A, verifier_id=B),
        verified(seq=2, session_id="s-b", owner_id=B, verifier_id=A),
    ]
    got = awards(facts, Badge.FIRST_VERIFIED_SESSION)
    assert [a.owner_id for a in got] == [A, B]


# --- first rescue: pact badge ---


def test_first_rescue_is_a_pact_badge_awarded_once() -> None:
    first = verified(seq=1, session_id="r-1", is_rescue=True)
    second = verified(seq=2, session_id="r-2", is_rescue=True, due_at=DUE + timedelta(days=7))
    got = awards([second, first], Badge.FIRST_RESCUE)
    assert [(a.owner_kind, a.owner_id, a.seq) for a in got] == [(BadgeOwner.PACT, PACT, 1)]


def test_a_planned_session_is_not_a_rescue() -> None:
    assert awards([verified()], Badge.FIRST_RESCUE) == []


# --- 4-week pact completed: pact badge ---


def test_pact_completed_at_4_weeks_or_more_awards_the_badge() -> None:
    facts: list[GameFact] = [
        pact_completed(seq=1, pact_id=PACT, length_weeks=4),
        pact_completed(seq=2, pact_id=PACT_2, length_weeks=8),
    ]
    got = awards(facts, Badge.PACT_COMPLETED_4_WEEKS)
    assert [(a.owner_kind, a.owner_id) for a in got] == [
        (BadgeOwner.PACT, PACT),
        (BadgeOwner.PACT, PACT_2),
    ]


def test_pact_completed_at_3_weeks_awards_nothing() -> None:
    assert awards([pact_completed(length_weeks=3)], Badge.PACT_COMPLETED_4_WEEKS) == []


# --- 10-week streak: pact badge ---


def test_ten_succeeded_weeks_award_on_the_tenth() -> None:
    facts = weeks([True] * 10)
    got = awards(facts, Badge.STREAK_10_WEEKS)
    assert [(a.owner_kind, a.owner_id, a.seq) for a in got] == [(BadgeOwner.PACT, PACT, 109)]


def test_nine_then_a_failed_week_then_nine_award_nothing() -> None:
    assert awards(weeks([True] * 9 + [False] + [True] * 9), Badge.STREAK_10_WEEKS) == []


def test_nine_then_a_failed_week_then_ten_award_on_the_last() -> None:
    got = awards(weeks([True] * 9 + [False] + [True] * 10), Badge.STREAK_10_WEEKS)
    assert [a.seq for a in got] == [119]


def test_twenty_succeeded_weeks_award_once_on_week_ten() -> None:
    got = awards(weeks([True] * 20), Badge.STREAK_10_WEEKS)
    assert [a.seq for a in got] == [109]


def test_streak_follows_week_start_not_arrival_order() -> None:
    facts = weeks([True] * 10)
    got = awards(list(reversed(facts)), Badge.STREAK_10_WEEKS)
    assert [a.seq for a in got] == [109]


# --- 50 verifications given: user badge for the verifier ---


def given(n: int, *, verifier: str | None = B, seq0: int = 1) -> list[GameFact]:
    return [
        verified(
            seq=seq0 + i,
            session_id=f"v-{seq0 + i}",
            verifier_id=verifier,
            due_at=DUE + timedelta(hours=i),
            verify_after_submit=timedelta(hours=10),  # slow: speed does not matter
        )
        for i in range(n)
    ]


def test_fifty_verifications_award_the_verifier_at_the_fiftieth() -> None:
    got = awards(given(50), Badge.VERIFICATIONS_GIVEN_50)
    assert [(a.owner_kind, a.owner_id, a.seq) for a in got] == [(BadgeOwner.USER, B, 50)]


def test_forty_nine_verifications_award_nothing() -> None:
    assert awards(given(49), Badge.VERIFICATIONS_GIVEN_50) == []


def test_an_auto_approval_is_not_a_verification_given() -> None:
    facts = given(49) + given(1, verifier=None, seq0=50)
    assert awards(facts, Badge.VERIFICATIONS_GIVEN_50) == []


def test_a_repeated_verification_counts_once() -> None:
    facts = given(49)
    assert awards(facts + facts, Badge.VERIFICATIONS_GIVEN_50) == []


def test_another_verifiers_count_is_separate() -> None:
    facts = given(25) + given(25, verifier=C, seq0=26)
    assert awards(facts, Badge.VERIFICATIONS_GIVEN_50) == []


# --- once per owner ---


def test_every_badge_is_awarded_at_most_once_per_owner() -> None:
    facts: list[GameFact] = [
        *given(60),
        *[verified(seq=200 + i, session_id=f"r-{i}", is_rescue=True) for i in range(3)],
        *weeks([True] * 25),
        pact_completed(seq=300, length_weeks=6),
        pact_completed(seq=301, length_weeks=6),
    ]
    result = fold_badges(facts, DEFAULTS)
    counts = Counter((a.badge, a.owner_kind, a.owner_id) for a in result)
    assert set(counts.values()) == {1}
    assert {a.badge for a in result} == set(Badge)
    assert len(Badge) == 5


# --- a gap between closed weeks breaks the streak (review F-m1) ---


def test_a_week_with_no_closed_fact_breaks_the_streak() -> None:
    first = weeks([True] * 9)
    after_gap = [week_closed(seq=200, week_start=WEEK + timedelta(weeks=10))]
    assert awards(first + after_gap, Badge.STREAK_10_WEEKS) == []


def test_the_run_restarts_after_a_gap() -> None:
    first = weeks([True] * 5)  # weeks 0 to 4; week 5 has no closed fact
    after_gap: list[GameFact] = [
        week_closed(seq=200 + i, week_start=WEEK + timedelta(weeks=6 + i)) for i in range(10)
    ]
    got = awards(first + after_gap, Badge.STREAK_10_WEEKS)
    assert [a.seq for a in got] == [209]


# --- conflicting facts for one subject: the later by (at, seq) wins (review F-m2, F-m3) ---


def test_verified_then_later_missed_triggers_nothing_in_either_arrival_order() -> None:
    v = verified(seq=1)  # verified 4h35m after the slot start
    m = missed(seq=2, missed_after=timedelta(hours=5))
    assert awards([v, m], Badge.FIRST_VERIFIED_SESSION) == []
    assert awards([m, v], Badge.FIRST_VERIFIED_SESSION) == []


def test_a_week_reclosed_failed_breaks_the_streak_in_either_arrival_order() -> None:
    ten = weeks([True] * 10)
    reclosed = week_closed(seq=500, week_start=WEEK + timedelta(weeks=9), succeeded=False)
    assert awards([*ten, reclosed], Badge.STREAK_10_WEEKS) == []
    assert awards([reclosed, *reversed(ten)], Badge.STREAK_10_WEEKS) == []


# --- thresholds come from settings (review F-m4) ---


def test_streak_threshold_comes_from_settings() -> None:
    got = awards(weeks([True] * 3), Badge.STREAK_10_WEEKS, Settings(badge_streak_weeks=3))
    assert [a.seq for a in got] == [102]
    assert awards(weeks([True] * 3), Badge.STREAK_10_WEEKS) == []


def test_verifications_threshold_comes_from_settings() -> None:
    got = awards(given(2), Badge.VERIFICATIONS_GIVEN_50, Settings(badge_verifications_given=2))
    assert [(a.owner_id, a.seq) for a in got] == [(B, 2)]


def test_pact_weeks_threshold_comes_from_settings() -> None:
    six = Settings(badge_pact_weeks=6)
    assert awards([pact_completed(length_weeks=5)], Badge.PACT_COMPLETED_4_WEEKS, six) == []
    assert len(awards([pact_completed(length_weeks=6)], Badge.PACT_COMPLETED_4_WEEKS, six)) == 1
