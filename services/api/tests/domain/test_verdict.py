"""The automatic verdict (SPEC AC-5.3, AC-5.7; F-M4; cotraining-D8)."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta

import pytest

from cotraining.domain.planned_session import (
    Approve,
    PlannedSessionState,
    SessionStatus,
    SessionVerified,
    decide,
)
from cotraining.domain.state_machine import RefusalReason, Refused, Transitioned
from cotraining.domain.verdict import auto_verdict, snap_counts_consistent, verdict_due
from tests.domain.machine_samples import BASE, REPROOF_LIMIT, SESSION, SETTINGS

ONE_US = timedelta(microseconds=1)
TIMEOUT = timedelta(hours=SETTINGS.verify_timeout_hours)


def submitted() -> PlannedSessionState:
    state: PlannedSessionState = SESSION.sample_state(SessionStatus.SUBMITTED)
    return state


def deadline(state: PlannedSessionState) -> datetime:
    assert state.ended_at is not None
    return state.ended_at + TIMEOUT


def test_due_exactly_at_the_verify_deadline() -> None:
    state = submitted()
    assert verdict_due(state, deadline(state) - ONE_US, SETTINGS) is False
    assert verdict_due(state, deadline(state), SETTINGS) is True


@pytest.mark.parametrize("status", [s for s in SessionStatus if s is not SessionStatus.SUBMITTED])
def test_never_due_unless_submitted(status: SessionStatus) -> None:
    state: PlannedSessionState = SESSION.sample_state(status)
    assert verdict_due(state, BASE + timedelta(weeks=1), SETTINGS) is False


def test_auto_verdict_approves_at_the_deadline_without_a_verifier() -> None:
    state = submitted()
    result = auto_verdict(state, deadline(state), SETTINGS, reproof_limit=REPROOF_LIMIT)
    assert isinstance(result, Transitioned)
    assert result.state.status is SessionStatus.VERIFIED
    assert result.events == (
        SessionVerified(session_id=state.session_id, by=None, at=deadline(state)),
    )


def test_auto_verdict_is_too_early_before_the_deadline() -> None:
    state = submitted()
    result = auto_verdict(state, deadline(state) - ONE_US, SETTINGS, reproof_limit=REPROOF_LIMIT)
    assert isinstance(result, Refused)
    assert result.reason is RefusalReason.TOO_EARLY
    assert result.state == state


def test_auto_verdict_twice_changes_nothing_the_second_time() -> None:
    state = submitted()
    first = auto_verdict(state, deadline(state), SETTINGS, reproof_limit=REPROOF_LIMIT)
    assert isinstance(first, Transitioned)
    again = auto_verdict(first.state, deadline(state), SETTINGS, reproof_limit=REPROOF_LIMIT)
    assert isinstance(again, Refused)
    assert again.reason is RefusalReason.TERMINAL_STATE
    assert again.state == first.state


def test_partner_window_and_auto_verdict_are_complements() -> None:
    """F-M4: at the instant the verdict becomes due, the partner's Approve is window_closed."""
    state = submitted()
    approve = decide(
        state,
        Approve(actor_id=state.partner_id, at=deadline(state)),
        SETTINGS,
        reproof_limit=REPROOF_LIMIT,
    )
    assert isinstance(approve, Refused)
    assert approve.reason is RefusalReason.WINDOW_CLOSED
    assert verdict_due(state, deadline(state), SETTINGS)


@pytest.mark.parametrize("status", [s for s in SessionStatus if s is not SessionStatus.SUBMITTED])
def test_auto_verdict_refuses_every_state_but_submitted(status: SessionStatus) -> None:
    state: PlannedSessionState = SESSION.sample_state(status)
    result = auto_verdict(state, BASE + timedelta(weeks=1), SETTINGS, reproof_limit=REPROOF_LIMIT)
    assert isinstance(result, Refused)
    assert result.state == state


def test_a_manual_check_in_with_zero_snaps_is_auto_approved() -> None:
    """cotraining-D8: the session state carries no snap fields; a manual check-in with no
    moments drawn is submitted and approved like any other."""
    started = BASE + timedelta(hours=1)
    manual = replace(
        submitted(),
        session_id="session-manual-1",
        started_at=started,
        ended_at=started + timedelta(minutes=SETTINGS.session_min_minutes),
    )
    assert snap_counts_consistent(snap_count=0, missed_count=0, drawn=0)
    assert verdict_due(manual, deadline(manual), SETTINGS)
    result = auto_verdict(manual, deadline(manual), SETTINGS, reproof_limit=REPROOF_LIMIT)
    assert isinstance(result, Transitioned)
    assert result.state.status is SessionStatus.VERIFIED


@pytest.mark.parametrize(
    ("snap_count", "missed_count", "drawn", "expected"),
    [
        (0, 0, 0, True),
        (2, 1, 3, True),
        (0, 3, 3, True),
        (1, 1, 3, False),
        (-1, 1, 0, False),
    ],
)
def test_snap_counts_consistent(
    snap_count: int, missed_count: int, drawn: int, expected: bool
) -> None:
    assert (
        snap_counts_consistent(snap_count=snap_count, missed_count=missed_count, drawn=drawn)
        is expected
    )
