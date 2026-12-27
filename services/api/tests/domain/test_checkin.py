"""The manual check-in's pure helpers (cotraining-D8; AC-5.5, AC-5.7, AC-5.8; W7)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

from cotraining.domain.checkin import (
    CheckInMode,
    VerdictSource,
    all_terminal,
    decide_now,
    member_tallies,
)
from cotraining.domain.planned_session import (
    End,
    MarkMissed,
    PlannedSessionState,
    SessionMissed,
    SessionMissedReason,
    SessionStarted,
    SessionStatus,
    Start,
)
from cotraining.domain.state_machine import RefusalReason, Refused, Transitioned
from cotraining.domain.week_close import MemberTally
from cotraining.settings import Settings

SETTINGS = Settings()
LIMIT = SETTINGS.reproof_limit
DUE_AT = datetime(2026, 3, 2, 6, 0, tzinfo=UTC)  # synthetic instants
DAY_ENDS_AT = datetime(2026, 3, 2, 23, 0, tzinfo=UTC)
ONE_SECOND = timedelta(seconds=1)


def planned() -> PlannedSessionState:
    return PlannedSessionState(
        session_id="session-demo-1",
        owner_id="user-synthetic-a",
        partner_id="user-synthetic-b",
        status=SessionStatus.PLANNED,
        due_at=DUE_AT,
        day_ends_at=DAY_ENDS_AT,
    )


def test_the_values_are_stable() -> None:
    assert CheckInMode.MANUAL.value == "manual"
    assert [s.value for s in VerdictSource] == ["partner", "auto"]


def test_a_start_at_slot_time_goes_live_with_one_started_event() -> None:
    decision = decide_now(planned(), Start(consent=True, at=DUE_AT), SETTINGS, reproof_limit=LIMIT)
    assert isinstance(decision, Transitioned)
    assert decision.state.status is SessionStatus.LIVE
    assert decision.state.started_at == DUE_AT
    assert decision.events == (
        SessionStarted(session_id="session-demo-1", reproof=False, at=DUE_AT),
    )


def test_a_start_before_the_slot_is_too_early() -> None:
    state = planned()
    decision = decide_now(
        state, Start(consent=True, at=DUE_AT - ONE_SECOND), SETTINGS, reproof_limit=LIMIT
    )
    assert isinstance(decision, Refused)
    assert decision.reason is RefusalReason.TOO_EARLY
    assert decision.state == state


def test_a_start_at_the_day_end_is_window_closed() -> None:
    decision = decide_now(
        planned(), Start(consent=True, at=DAY_ENDS_AT), SETTINGS, reproof_limit=LIMIT
    )
    assert isinstance(decision, Refused)
    assert decision.reason is RefusalReason.WINDOW_CLOSED


def test_mark_missed_at_the_day_end_on_a_planned_session_gives_one_missed_event() -> None:
    decision = decide_now(planned(), MarkMissed(at=DAY_ENDS_AT), SETTINGS, reproof_limit=LIMIT)
    assert isinstance(decision, Transitioned)
    assert decision.state.status is SessionStatus.MISSED
    assert decision.state.missed_reason is SessionMissedReason.DAY_ENDED
    assert decision.events == (
        SessionMissed(
            session_id="session-demo-1", reason=SessionMissedReason.DAY_ENDED, at=DAY_ENDS_AT
        ),
    )


def test_mark_missed_before_the_day_end_is_too_early() -> None:
    decision = decide_now(
        planned(), MarkMissed(at=DAY_ENDS_AT - ONE_SECOND), SETTINGS, reproof_limit=LIMIT
    )
    assert isinstance(decision, Refused)
    assert decision.reason is RefusalReason.TOO_EARLY


def test_mark_missed_on_a_live_session_is_refused() -> None:
    # AC-5.5: a live session at the day end continues.
    live = replace(planned(), status=SessionStatus.LIVE, started_at=DUE_AT)
    decision = decide_now(live, MarkMissed(at=DAY_ENDS_AT), SETTINGS, reproof_limit=LIMIT)
    assert isinstance(decision, Refused)
    assert decision.reason is RefusalReason.LIVE_SESSION


def test_other_commands_go_straight_to_the_machine() -> None:
    # An End on a planned session is not routed through due: the machine refuses it.
    decision = decide_now(planned(), End(at=DUE_AT), SETTINGS, reproof_limit=LIMIT)
    assert isinstance(decision, Refused)
    assert decision.reason is RefusalReason.ILLEGAL_TRANSITION


def test_member_tallies_are_ordered_by_member_and_default_to_zero() -> None:
    tallies = member_tallies({"user-b": 2, "user-a": 3}, {"user-a": 3})
    assert tallies == (
        MemberTally(member_id="user-a", target=3, verified=3, rescued=0),
        MemberTally(member_id="user-b", target=2, verified=0, rescued=0),
    )


def test_all_terminal() -> None:
    assert all_terminal([SessionStatus.VERIFIED, SessionStatus.MISSED])
    assert all_terminal([])
    assert not all_terminal([SessionStatus.VERIFIED, SessionStatus.SUBMITTED])
    assert not all_terminal([SessionStatus.DISPUTED])
    assert not all_terminal([SessionStatus.LIVE])
