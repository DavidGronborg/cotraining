"""The planned-session machine with ``live`` (SPEC 6A State machines, AC-2.6, AC-4.12, AC-4.15,
AC-5.1, AC-5.3, AC-5.5): written before ``cotraining.domain.planned_session``."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from cotraining.domain.planned_session import (
    RULES,
    TERMINAL,
    Approve,
    AutoApprove,
    BecomeDue,
    Dispute,
    End,
    EndForPact,
    ExpireDispute,
    MarkMissed,
    PlannedSessionState,
    Rescue,
    SessionBecameDue,
    SessionCommand,
    SessionCommandKind,
    SessionDisputed,
    SessionMissed,
    SessionMissedReason,
    SessionRescued,
    SessionStarted,
    SessionStatus,
    SessionSubmitted,
    SessionVerified,
    Start,
    decide,
)
from cotraining.domain.state_machine import Deny, RefusalReason, Refused, Transitioned
from cotraining.settings import Settings

SETTINGS = Settings()
LIMIT = 1  # AC-4.15: one re-proof
OWNER = "user-synthetic-a"
PARTNER = "user-synthetic-b"
STRANGER = "user-synthetic-z"
DUE_AT = datetime(2026, 3, 2, 6, 0, tzinfo=UTC)  # synthetic instants
DAY_ENDS_AT = datetime(2026, 3, 2, 23, 0, tzinfo=UTC)
STARTED_AT = DUE_AT + timedelta(hours=1)
MIN_LENGTH = timedelta(minutes=SETTINGS.session_min_minutes)
ENDED_AT = STARTED_AT + MIN_LENGTH
ONE_SECOND = timedelta(seconds=1)


def planned() -> PlannedSessionState:
    return PlannedSessionState(
        session_id="session-demo-1",
        owner_id=OWNER,
        partner_id=PARTNER,
        status=SessionStatus.PLANNED,
        due_at=DUE_AT,
        day_ends_at=DAY_ENDS_AT,
    )


def due() -> PlannedSessionState:
    return replace(planned(), status=SessionStatus.DUE)


def live() -> PlannedSessionState:
    return replace(due(), status=SessionStatus.LIVE, started_at=STARTED_AT)


def submitted() -> PlannedSessionState:
    return replace(live(), status=SessionStatus.SUBMITTED, ended_at=ENDED_AT)


def disputed() -> PlannedSessionState:
    return replace(submitted(), status=SessionStatus.DISPUTED)


def missed() -> PlannedSessionState:
    return replace(
        due(),
        status=SessionStatus.MISSED,
        missed_at=DAY_ENDS_AT,
        missed_reason=SessionMissedReason.DAY_ENDED,
    )


def run(
    state: PlannedSessionState, command: SessionCommand, settings: Settings = SETTINGS
) -> Transitioned[PlannedSessionState, object] | Refused[PlannedSessionState]:
    return decide(state, command, settings, reproof_limit=LIMIT)


def ok(
    state: PlannedSessionState, command: SessionCommand, settings: Settings = SETTINGS
) -> Transitioned[PlannedSessionState, object]:
    result = run(state, command, settings)
    assert isinstance(result, Transitioned), result
    assert len(result.events) == 1
    return result


def no(state: PlannedSessionState, command: SessionCommand, reason: RefusalReason) -> None:
    result = run(state, command)
    assert isinstance(result, Refused)
    assert result.reason is reason
    assert result.state is state


# --- legal transitions ---------------------------------------------------------------------------


def test_planned_becomes_due_at_due_at() -> None:
    result = ok(planned(), BecomeDue(at=DUE_AT))
    assert result.state.status is SessionStatus.DUE
    assert result.events == (SessionBecameDue(session_id="session-demo-1", at=DUE_AT),)


def test_start_with_consent_goes_live() -> None:
    result = ok(due(), Start(consent=True, at=STARTED_AT))
    assert result.state.status is SessionStatus.LIVE
    assert result.state.started_at == STARTED_AT
    assert result.events == (
        SessionStarted(session_id="session-demo-1", reproof=False, at=STARTED_AT),
    )


def test_end_at_the_minimum_submits() -> None:
    result = ok(live(), End(at=ENDED_AT))
    assert result.state.status is SessionStatus.SUBMITTED
    assert result.state.ended_at == ENDED_AT
    assert result.events == (SessionSubmitted(session_id="session-demo-1", at=ENDED_AT),)


def test_end_below_the_minimum_is_missed() -> None:
    at = ENDED_AT - ONE_SECOND
    result = ok(live(), End(at=at))
    assert result.state.status is SessionStatus.MISSED
    assert result.state.missed_reason is SessionMissedReason.BELOW_MINIMUM
    assert result.state.missed_at == at
    assert result.events == (
        SessionMissed(session_id="session-demo-1", reason=SessionMissedReason.BELOW_MINIMUM, at=at),
    )


def test_minimum_follows_the_setting() -> None:
    short = Settings(session_min_minutes=5)
    result = ok(live(), End(at=STARTED_AT + timedelta(minutes=5)), short)
    assert result.state.status is SessionStatus.SUBMITTED


def test_partner_approves() -> None:
    result = ok(submitted(), Approve(actor_id=PARTNER, at=ENDED_AT))
    assert result.state.status is SessionStatus.VERIFIED
    assert result.events == (SessionVerified(session_id="session-demo-1", by=PARTNER, at=ENDED_AT),)


def test_auto_approve_after_verify_timeout() -> None:
    at = ENDED_AT + timedelta(hours=SETTINGS.verify_timeout_hours)
    result = ok(submitted(), AutoApprove(at=at))
    assert result.state.status is SessionStatus.VERIFIED
    assert result.events == (SessionVerified(session_id="session-demo-1", by=None, at=at),)


def test_auto_approve_follows_the_setting() -> None:
    quick = Settings(verify_timeout_hours=1)
    result = ok(submitted(), AutoApprove(at=ENDED_AT + timedelta(hours=1)), quick)
    assert result.state.status is SessionStatus.VERIFIED


def test_first_dispute_opens_a_reproof() -> None:
    result = ok(submitted(), Dispute(actor_id=PARTNER, reason="no snaps", at=ENDED_AT))
    assert result.state.status is SessionStatus.DISPUTED
    assert result.events == (
        SessionDisputed(
            session_id="session-demo-1", actor_id=PARTNER, reason="no snaps", at=ENDED_AT
        ),
    )


def test_reproof_start_goes_live_again_and_counts() -> None:
    at = ENDED_AT + timedelta(hours=1)
    result = ok(disputed(), Start(consent=True, at=at))
    assert result.state.status is SessionStatus.LIVE
    assert result.state.reproof_count == 1
    assert result.state.started_at == at
    assert result.state.ended_at is None
    assert result.events == (SessionStarted(session_id="session-demo-1", reproof=True, at=at),)


def test_second_dispute_is_missed() -> None:
    state = replace(submitted(), reproof_count=LIMIT)
    result = ok(state, Dispute(actor_id=PARTNER, reason="again", at=ENDED_AT))
    assert result.state.status is SessionStatus.MISSED
    assert result.state.missed_reason is SessionMissedReason.DISPUTED_AGAIN
    assert result.events == (
        SessionMissed(
            session_id="session-demo-1",
            reason=SessionMissedReason.DISPUTED_AGAIN,
            dispute_reason="again",
            at=ENDED_AT,
        ),
    )


def test_dispute_open_at_the_day_end_is_missed() -> None:
    result = ok(disputed(), ExpireDispute(at=DAY_ENDS_AT))
    assert result.state.status is SessionStatus.MISSED
    assert result.state.missed_reason is SessionMissedReason.DISPUTE_EXPIRED


def test_due_session_is_missed_at_the_day_end() -> None:
    result = ok(due(), MarkMissed(at=DAY_ENDS_AT))
    assert result.state.status is SessionStatus.MISSED
    assert result.state.missed_reason is SessionMissedReason.DAY_ENDED
    assert result.state.missed_at == DAY_ENDS_AT


def test_rescue_inside_the_window() -> None:
    at = DAY_ENDS_AT + timedelta(hours=SETTINGS.rescue_window_hours) - ONE_SECOND
    result = ok(missed(), Rescue(rescue_available=True, at=at))
    assert result.state.status is SessionStatus.RESCUED
    assert result.events == (SessionRescued(session_id="session-demo-1", at=at),)


# --- guard refusals ------------------------------------------------------------------------------


def test_become_due_early_is_refused() -> None:
    no(planned(), BecomeDue(at=DUE_AT - ONE_SECOND), RefusalReason.TOO_EARLY)


def test_start_without_consent_is_refused() -> None:
    no(due(), Start(consent=False, at=STARTED_AT), RefusalReason.CONSENT_REQUIRED)


def test_end_before_the_start_is_refused() -> None:
    no(live(), End(at=STARTED_AT - ONE_SECOND), RefusalReason.TOO_EARLY)


def test_owner_cannot_approve() -> None:
    no(submitted(), Approve(actor_id=OWNER, at=ENDED_AT), RefusalReason.OWNER_CANNOT_VERIFY)


def test_stranger_cannot_approve() -> None:
    no(submitted(), Approve(actor_id=STRANGER, at=ENDED_AT), RefusalReason.NOT_A_MEMBER)


def test_auto_approve_early_is_refused() -> None:
    at = ENDED_AT + timedelta(hours=SETTINGS.verify_timeout_hours) - ONE_SECOND
    no(submitted(), AutoApprove(at=at), RefusalReason.TOO_EARLY)


def test_owner_cannot_dispute() -> None:
    no(
        submitted(),
        Dispute(actor_id=OWNER, reason="x", at=ENDED_AT),
        RefusalReason.OWNER_CANNOT_VERIFY,
    )


def test_stranger_cannot_dispute() -> None:
    no(
        submitted(),
        Dispute(actor_id=STRANGER, reason="x", at=ENDED_AT),
        RefusalReason.NOT_A_MEMBER,
    )


@pytest.mark.parametrize("reason", ["", "   "])
def test_dispute_needs_a_reason(reason: str) -> None:
    no(
        submitted(),
        Dispute(actor_id=PARTNER, reason=reason, at=ENDED_AT),
        RefusalReason.REASON_REQUIRED,
    )


def test_reproof_without_consent_is_refused() -> None:
    no(disputed(), Start(consent=False, at=ENDED_AT), RefusalReason.CONSENT_REQUIRED)


def test_reproof_beyond_the_limit_is_refused() -> None:
    no(
        replace(disputed(), reproof_count=LIMIT),
        Start(consent=True, at=ENDED_AT),
        RefusalReason.REPROOF_LIMIT_REACHED,
    )


def test_expire_dispute_before_the_day_end_is_refused() -> None:
    no(disputed(), ExpireDispute(at=DAY_ENDS_AT - ONE_SECOND), RefusalReason.TOO_EARLY)


def test_mark_missed_before_the_day_end_is_refused() -> None:
    no(due(), MarkMissed(at=DAY_ENDS_AT - ONE_SECOND), RefusalReason.TOO_EARLY)


def test_a_live_session_at_the_day_end_continues() -> None:
    no(live(), MarkMissed(at=DAY_ENDS_AT), RefusalReason.LIVE_SESSION)


def test_rescue_without_one_available_is_refused() -> None:
    no(missed(), Rescue(rescue_available=False, at=DAY_ENDS_AT), RefusalReason.NO_RESCUE_AVAILABLE)


def test_rescue_after_the_window_is_refused() -> None:
    at = DAY_ENDS_AT + timedelta(hours=SETTINGS.rescue_window_hours)
    no(missed(), Rescue(rescue_available=True, at=at), RefusalReason.WINDOW_CLOSED)


def test_start_at_the_day_end_is_refused() -> None:
    no(due(), Start(consent=True, at=DAY_ENDS_AT), RefusalReason.WINDOW_CLOSED)  # AC-5.5


def test_start_just_before_the_day_end_goes_live() -> None:
    result = ok(due(), Start(consent=True, at=DAY_ENDS_AT - ONE_SECOND))
    assert result.state.status is SessionStatus.LIVE


def test_reproof_at_the_day_end_is_refused() -> None:
    no(disputed(), Start(consent=True, at=DAY_ENDS_AT), RefusalReason.WINDOW_CLOSED)  # AC-4.15


def test_reproof_just_before_the_day_end_goes_live() -> None:
    result = ok(disputed(), Start(consent=True, at=DAY_ENDS_AT - ONE_SECOND))
    assert result.state.status is SessionStatus.LIVE


def test_a_late_start_cannot_beat_mark_missed() -> None:
    late = DAY_ENDS_AT + ONE_SECOND
    assert isinstance(run(due(), Start(consent=True, at=late)), Refused)
    result = ok(due(), MarkMissed(at=late))
    assert result.state.missed_reason is SessionMissedReason.DAY_ENDED


@pytest.mark.parametrize("reason", list(SessionMissedReason))
def test_rescue_accepts_every_missed_reason(reason: SessionMissedReason) -> None:
    state = replace(missed(), missed_reason=reason)
    result = ok(state, Rescue(rescue_available=True, at=DAY_ENDS_AT))
    assert result.state.status is SessionStatus.RESCUED


# --- the verify deadline (AC-5.3, review F-M4) ---------------------------------------------------

VERIFY_DEADLINE = ENDED_AT + timedelta(hours=SETTINGS.verify_timeout_hours)


def test_approve_one_second_before_the_verify_deadline_verifies() -> None:
    at = VERIFY_DEADLINE - ONE_SECOND
    result = ok(submitted(), Approve(actor_id=PARTNER, at=at))
    assert result.state.status is SessionStatus.VERIFIED
    assert result.events == (SessionVerified(session_id="session-demo-1", by=PARTNER, at=at),)


def test_approve_at_the_verify_deadline_is_refused() -> None:
    no(submitted(), Approve(actor_id=PARTNER, at=VERIFY_DEADLINE), RefusalReason.WINDOW_CLOSED)


def test_dispute_one_second_before_the_verify_deadline_disputes() -> None:
    result = ok(
        submitted(), Dispute(actor_id=PARTNER, reason="no snaps", at=VERIFY_DEADLINE - ONE_SECOND)
    )
    assert result.state.status is SessionStatus.DISPUTED


def test_dispute_at_the_verify_deadline_is_refused() -> None:
    state = submitted()
    result = run(state, Dispute(actor_id=PARTNER, reason="late", at=VERIFY_DEADLINE))
    assert isinstance(result, Refused)
    assert result.reason is RefusalReason.WINDOW_CLOSED
    assert result.state is state


def test_auto_approve_boundary_is_the_complement() -> None:
    no(submitted(), AutoApprove(at=VERIFY_DEADLINE - ONE_SECOND), RefusalReason.TOO_EARLY)
    result = ok(submitted(), AutoApprove(at=VERIFY_DEADLINE))
    assert result.events == (
        SessionVerified(session_id="session-demo-1", by=None, at=VERIFY_DEADLINE),
    )


def test_late_dispute_then_auto_approve_verifies() -> None:
    state = submitted()
    late = run(state, Dispute(actor_id=PARTNER, reason="late", at=VERIFY_DEADLINE))
    assert isinstance(late, Refused)
    assert late.reason is RefusalReason.WINDOW_CLOSED
    result = ok(late.state, AutoApprove(at=VERIFY_DEADLINE))
    assert result.state.status is SessionStatus.VERIFIED
    assert result.events == (
        SessionVerified(session_id="session-demo-1", by=None, at=VERIFY_DEADLINE),
    )


def test_auto_approve_then_late_dispute_verifies() -> None:
    first = ok(submitted(), AutoApprove(at=VERIFY_DEADLINE))
    no(
        first.state,
        Dispute(actor_id=PARTNER, reason="late", at=VERIFY_DEADLINE),
        RefusalReason.TERMINAL_STATE,
    )
    assert first.state.status is SessionStatus.VERIFIED
    assert first.events == (
        SessionVerified(session_id="session-demo-1", by=None, at=VERIFY_DEADLINE),
    )


def test_both_orders_at_the_verify_deadline_agree() -> None:
    dispute = Dispute(actor_id=PARTNER, reason="late", at=VERIFY_DEADLINE)
    auto = AutoApprove(at=VERIFY_DEADLINE)
    one = run(run(submitted(), dispute).state, auto)
    two = run(run(submitted(), auto).state, dispute)
    assert one.state == two.state
    assert one.state.status is SessionStatus.VERIFIED


def test_a_late_dispute_by_the_owner_keeps_its_own_reason() -> None:
    no(
        submitted(),
        Dispute(actor_id=OWNER, reason="late", at=VERIFY_DEADLINE),
        RefusalReason.OWNER_CANNOT_VERIFY,
    )


# --- a block ends a live session (AC-9.1, W10 wp9-report-block-admin) -----------------------------


def test_end_for_pact_ends_a_live_session_as_pact_ended() -> None:
    at = STARTED_AT + ONE_SECOND
    result = ok(live(), EndForPact(at=at))
    assert result.state.status is SessionStatus.MISSED
    assert result.state.missed_reason is SessionMissedReason.PACT_ENDED
    assert result.state.missed_at == at
    assert result.events == (
        SessionMissed(session_id=live().session_id, reason=SessionMissedReason.PACT_ENDED, at=at),
    )


def test_end_for_pact_refuses_every_status_but_live() -> None:
    no(submitted(), EndForPact(at=ENDED_AT), RefusalReason.ILLEGAL_TRANSITION)
    no(planned(), EndForPact(at=DUE_AT), RefusalReason.ILLEGAL_TRANSITION)
    no(missed(), EndForPact(at=DAY_ENDS_AT), RefusalReason.TERMINAL_STATE)


# --- declared refusals ---------------------------------------------------------------------------


def _command(kind: SessionCommandKind) -> SessionCommand:
    commands: dict[SessionCommandKind, SessionCommand] = {
        SessionCommandKind.BECOME_DUE: BecomeDue(at=DAY_ENDS_AT),
        SessionCommandKind.START: Start(consent=True, at=DAY_ENDS_AT - ONE_SECOND),
        SessionCommandKind.END: End(at=DAY_ENDS_AT),
        SessionCommandKind.APPROVE: Approve(actor_id=PARTNER, at=DAY_ENDS_AT),
        SessionCommandKind.AUTO_APPROVE: AutoApprove(at=DAY_ENDS_AT),
        SessionCommandKind.DISPUTE: Dispute(actor_id=PARTNER, reason="x", at=DAY_ENDS_AT),
        SessionCommandKind.EXPIRE_DISPUTE: ExpireDispute(at=DAY_ENDS_AT),
        SessionCommandKind.MARK_MISSED: MarkMissed(at=DAY_ENDS_AT),
        SessionCommandKind.RESCUE: Rescue(rescue_available=True, at=DAY_ENDS_AT),
        SessionCommandKind.END_FOR_PACT: EndForPact(at=DAY_ENDS_AT),
    }
    return commands[kind]


DENIED = [(pair, rule.reason) for pair, rule in RULES.items() if isinstance(rule, Deny)]


@pytest.mark.parametrize(
    ("pair", "reason"), DENIED, ids=[f"{s.value}-{k.value}" for (s, k), _ in DENIED]
)
def test_declared_refusal(
    pair: tuple[SessionStatus, SessionCommandKind], reason: RefusalReason
) -> None:
    status, kind = pair
    no(replace(submitted(), status=status), _command(kind), reason)


def test_declared_refusal_reasons() -> None:
    reasons = dict(DENIED)
    assert reasons[(SessionStatus.LIVE, SessionCommandKind.MARK_MISSED)] is (
        RefusalReason.LIVE_SESSION
    )
    assert reasons[(SessionStatus.PLANNED, SessionCommandKind.MARK_MISSED)] is (
        RefusalReason.ILLEGAL_TRANSITION
    )
    for status in TERMINAL:
        for kind in SessionCommandKind:
            if (status, kind) != (SessionStatus.MISSED, SessionCommandKind.RESCUE):
                assert reasons[(status, kind)] is RefusalReason.TERMINAL_STATE
    assert len(DENIED) == 80 - 11  # 80 pairs, 11 declared transitions
