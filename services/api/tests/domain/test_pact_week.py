"""The pact-week machine (BRIEF state machines; SPEC AC-2.6): written before the module."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest

from cotraining.domain.pact_week import (
    RULES,
    TERMINAL,
    Close,
    Lock,
    PactWeekState,
    WeekClosed,
    WeekCommand,
    WeekCommandKind,
    WeekLocked,
    WeekOutcome,
    WeekStatus,
    decide,
)
from cotraining.domain.state_machine import Deny, RefusalReason, Refused, Transitioned
from cotraining.settings import Settings

SETTINGS = Settings()
LOCKS_AT = datetime(2026, 3, 1, 19, 0, tzinfo=UTC)  # synthetic: Sunday 20:00 in Copenhagen
WEEK_START = date(2026, 3, 2)


def planning() -> PactWeekState:
    return PactWeekState(
        pact_id="pact-demo-1",
        week_start=WEEK_START,
        status=WeekStatus.PLANNING,
        locks_at=LOCKS_AT,
    )


def locked() -> PactWeekState:
    return replace(planning(), status=WeekStatus.LOCKED)


def test_lock_at_the_lock_instant() -> None:
    result = decide(planning(), Lock(at=LOCKS_AT), SETTINGS)
    assert isinstance(result, Transitioned)
    assert result.state.status is WeekStatus.LOCKED
    assert result.events == (WeekLocked(pact_id="pact-demo-1", week_start=WEEK_START, at=LOCKS_AT),)


def test_lock_before_the_lock_instant_is_refused() -> None:
    state = planning()
    result = decide(state, Lock(at=LOCKS_AT - timedelta(seconds=1)), SETTINGS)
    assert isinstance(result, Refused)
    assert result.reason is RefusalReason.TOO_EARLY
    assert result.state is state


@pytest.mark.parametrize("outcome", list(WeekOutcome))
def test_close_takes_the_callers_outcome(outcome: WeekOutcome) -> None:
    at = LOCKS_AT + timedelta(weeks=1)
    result = decide(locked(), Close(outcome=outcome, at=at), SETTINGS)
    assert isinstance(result, Transitioned)
    assert result.state.status.value == outcome.value
    assert result.events == (
        WeekClosed(pact_id="pact-demo-1", week_start=WEEK_START, outcome=outcome, at=at),
    )


def test_a_repeated_lock_is_refused_and_changes_nothing() -> None:
    first = decide(planning(), Lock(at=LOCKS_AT), SETTINGS)
    assert isinstance(first, Transitioned)
    again = decide(first.state, Lock(at=LOCKS_AT), SETTINGS)
    assert isinstance(again, Refused)
    assert again.state is first.state


def _command(kind: WeekCommandKind) -> WeekCommand:
    if kind is WeekCommandKind.LOCK:
        return Lock(at=LOCKS_AT)
    return Close(outcome=WeekOutcome.SUCCEEDED, at=LOCKS_AT)


DENIED = [(pair, rule.reason) for pair, rule in RULES.items() if isinstance(rule, Deny)]


@pytest.mark.parametrize(
    ("pair", "reason"), DENIED, ids=[f"{s.value}-{k.value}" for (s, k), _ in DENIED]
)
def test_declared_refusal(pair: tuple[WeekStatus, WeekCommandKind], reason: RefusalReason) -> None:
    status, kind = pair
    state = replace(planning(), status=status)
    result = decide(state, _command(kind), SETTINGS)
    assert isinstance(result, Refused)
    assert result.reason is reason
    assert result.state is state


def test_declared_refusal_reasons() -> None:
    reasons = dict(DENIED)
    assert reasons[(WeekStatus.PLANNING, WeekCommandKind.CLOSE)] is (
        RefusalReason.ILLEGAL_TRANSITION
    )
    assert reasons[(WeekStatus.LOCKED, WeekCommandKind.LOCK)] is RefusalReason.ILLEGAL_TRANSITION
    for status in TERMINAL:
        for kind in WeekCommandKind:
            assert reasons[(status, kind)] is RefusalReason.TERMINAL_STATE
    assert len(DENIED) == 8 - 2
