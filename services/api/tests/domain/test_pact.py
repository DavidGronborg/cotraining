"""The pact machine (SPEC AC-2.3 to AC-2.6): written before ``cotraining.domain.pact``."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from cotraining.domain.pact import (
    RULES,
    TERMINAL,
    Complete,
    ConsentPause,
    Leave,
    PactActivated,
    PactCommand,
    PactCommandKind,
    PactCompleted,
    PactEnded,
    PactPaused,
    PactRenewed,
    PactResumed,
    PactSigned,
    PactState,
    PactStatus,
    PauseRequested,
    Renew,
    RequestPause,
    Resume,
    Sign,
    decide,
)
from cotraining.domain.state_machine import Deny, RefusalReason, Refused, Transitioned
from cotraining.settings import IntRange, Settings

SETTINGS = Settings()
AT = datetime(2026, 3, 2, 9, 0, tzinfo=UTC)  # synthetic instant
ACTIVATED_AT = datetime(2026, 2, 23, 9, 0, tzinfo=UTC)  # synthetic: the last signature
A = "user-synthetic-a"
B = "user-synthetic-b"
STRANGER = "user-synthetic-z"
TARGET = SETTINGS.weekly_target_range.min


def pending(signed: frozenset[str] = frozenset()) -> PactState:
    return PactState(
        pact_id="pact-demo-1",
        status=PactStatus.PENDING,
        member_ids=(A, B),
        signed_by=signed,
        ends_at=AT + timedelta(weeks=4),
    )


def active(requested_by: str | None = None) -> PactState:
    return replace(
        pending(frozenset({A, B})),
        status=PactStatus.ACTIVE,
        weekly_targets=((A, TARGET), (B, TARGET)),
        pause_requested_by=requested_by,
        activated_at=ACTIVATED_AT,
    )


def paused() -> PactState:
    return replace(
        active(),
        status=PactStatus.PAUSED,
        paused_until=AT + timedelta(days=SETTINGS.pause_max_days),
    )


def transitioned(result: object) -> Transitioned[PactState, object]:
    assert isinstance(result, Transitioned)
    assert len(result.events) == 1
    return result


def refused(result: object, reason: RefusalReason, state: PactState) -> None:
    assert isinstance(result, Refused)
    assert result.reason is reason
    assert result.state is state


# --- legal transitions ---------------------------------------------------------------------------


def test_first_sign_keeps_the_pact_pending() -> None:
    result = transitioned(
        decide(pending(), Sign(member_id=A, weekly_target=TARGET, at=AT), SETTINGS)
    )
    assert result.state.status is PactStatus.PENDING
    assert result.state.signed_by == frozenset({A})
    assert result.state.weekly_targets == ((A, TARGET),)
    assert result.events == (
        PactSigned(pact_id="pact-demo-1", member_id=A, weekly_target=TARGET, at=AT),
    )


def test_second_sign_activates_the_pact_and_targets_may_differ() -> None:
    other = SETTINGS.weekly_target_range.max
    state = replace(pending(frozenset({A})), weekly_targets=((A, TARGET),))
    result = transitioned(decide(state, Sign(member_id=B, weekly_target=other, at=AT), SETTINGS))
    assert result.state.status is PactStatus.ACTIVE
    assert result.state.weekly_targets == ((A, TARGET), (B, other))
    assert isinstance(result.events[0], PactActivated)


def test_the_last_signature_records_activated_at_and_the_signer() -> None:
    state = replace(pending(frozenset({A})), weekly_targets=((A, TARGET),))
    assert state.activated_at is None
    result = transitioned(decide(state, Sign(member_id=B, weekly_target=TARGET, at=AT), SETTINGS))
    assert result.state.activated_at == AT
    assert result.events == (
        PactActivated(pact_id="pact-demo-1", member_id=B, weekly_target=TARGET, at=AT),
    )


@pytest.mark.parametrize("make", [pending, active, paused], ids=["pending", "active", "paused"])
def test_leave_ends_the_pact(make: Callable[[], PactState]) -> None:
    state = make()
    result = transitioned(decide(state, Leave(member_id=A, at=AT), SETTINGS))
    assert result.state.status is PactStatus.ENDED
    assert result.events == (PactEnded(pact_id="pact-demo-1", member_id=A, at=AT),)


def test_request_pause_records_the_requester() -> None:
    result = transitioned(decide(active(), RequestPause(member_id=A, at=AT), SETTINGS))
    assert result.state.status is PactStatus.ACTIVE
    assert result.state.pause_requested_by == A
    assert result.events == (PauseRequested(pact_id="pact-demo-1", member_id=A, at=AT),)


def test_partner_consent_pauses_for_pause_max_days() -> None:
    result = transitioned(
        decide(active(A), ConsentPause(member_id=B, live_session=False, at=AT), SETTINGS)
    )
    until = AT + timedelta(days=SETTINGS.pause_max_days)
    assert result.state.status is PactStatus.PAUSED
    assert result.state.paused_until == until
    assert result.state.pause_requested_by is None
    assert result.events == (
        PactPaused(pact_id="pact-demo-1", member_id=B, paused_until=until, at=AT),
    )


def test_pause_length_follows_the_setting() -> None:
    short = Settings(pause_max_days=3)
    result = transitioned(
        decide(active(A), ConsentPause(member_id=B, live_session=False, at=AT), short)
    )
    assert result.state.paused_until == AT + timedelta(days=3)


def test_member_resumes_early() -> None:
    result = transitioned(decide(paused(), Resume(member_id=A, at=AT), SETTINGS))
    assert result.state.status is PactStatus.ACTIVE
    assert result.state.paused_until is None
    assert result.events == (PactResumed(pact_id="pact-demo-1", member_id=A, at=AT),)


def test_pause_ends_by_itself_at_paused_until() -> None:
    state = paused()
    assert state.paused_until is not None
    result = transitioned(decide(state, Resume(member_id=None, at=state.paused_until), SETTINGS))
    assert result.state.status is PactStatus.ACTIVE


def test_complete_at_the_end_date() -> None:
    state = active()
    assert state.ends_at is not None
    result = transitioned(decide(state, Complete(at=state.ends_at), SETTINGS))
    assert result.state.status is PactStatus.COMPLETED
    assert result.events == (PactCompleted(pact_id="pact-demo-1", at=state.ends_at),)


@pytest.mark.parametrize("status", [PactStatus.COMPLETED, PactStatus.ENDED])
def test_renew_emits_an_event_and_leaves_the_pact_terminal(status: PactStatus) -> None:
    state = replace(active(), status=status)
    result = transitioned(decide(state, Renew(member_id=A, at=AT), SETTINGS))
    assert result.state.status is status
    assert result.state.renewed_at == AT
    assert result.events == (PactRenewed(pact_id="pact-demo-1", member_id=A, at=AT),)


@pytest.mark.parametrize("status", [PactStatus.COMPLETED, PactStatus.ENDED])
def test_a_second_renew_is_refused(status: PactStatus) -> None:
    first = transitioned(
        decide(replace(active(), status=status), Renew(member_id=A, at=AT), SETTINGS)
    )
    state = first.state
    refused(
        decide(state, Renew(member_id=B, at=AT + timedelta(minutes=1)), SETTINGS),
        RefusalReason.ALREADY_RENEWED,
        state,
    )


def test_a_pact_that_never_activated_cannot_renew() -> None:
    signed = transitioned(
        decide(pending(), Sign(member_id=A, weekly_target=TARGET, at=AT), SETTINGS)
    )
    left = transitioned(decide(signed.state, Leave(member_id=B, at=AT), SETTINGS))
    state = left.state
    assert state.status is PactStatus.ENDED
    assert state.activated_at is None
    refused(
        decide(state, Renew(member_id=A, at=AT + timedelta(minutes=1)), SETTINGS),
        RefusalReason.NEVER_ACTIVATED,
        state,
    )


def test_an_activated_pact_that_ended_renews() -> None:
    left = transitioned(decide(active(), Leave(member_id=B, at=AT), SETTINGS))
    assert left.state.activated_at == ACTIVATED_AT
    result = transitioned(decide(left.state, Renew(member_id=A, at=AT), SETTINGS))
    assert result.state.renewed_at == AT


def test_renew_by_a_stranger_is_refused() -> None:
    state = replace(active(), status=PactStatus.COMPLETED)
    refused(
        decide(state, Renew(member_id=STRANGER, at=AT), SETTINGS),
        RefusalReason.NOT_A_MEMBER,
        state,
    )


# --- guard refusals ------------------------------------------------------------------------------


def test_sign_by_a_stranger_is_refused() -> None:
    state = pending()
    result = decide(state, Sign(member_id=STRANGER, weekly_target=TARGET, at=AT), SETTINGS)
    refused(result, RefusalReason.NOT_A_MEMBER, state)


def test_signing_twice_is_refused() -> None:
    state = pending(frozenset({A}))
    result = decide(state, Sign(member_id=A, weekly_target=TARGET, at=AT), SETTINGS)
    refused(result, RefusalReason.ALREADY_SIGNED, state)


@pytest.mark.parametrize("delta", [-1, 1])
def test_target_outside_the_range_is_refused(delta: int) -> None:
    bounds = SETTINGS.weekly_target_range
    target = bounds.min - 1 if delta < 0 else bounds.max + 1
    state = pending()
    result = decide(state, Sign(member_id=A, weekly_target=target, at=AT), SETTINGS)
    refused(result, RefusalReason.TARGET_OUT_OF_RANGE, state)


def test_target_range_follows_the_setting() -> None:
    narrow = Settings(weekly_target_range=IntRange(min=2, max=3))
    state = pending()
    refused(
        decide(state, Sign(member_id=A, weekly_target=1, at=AT), narrow),
        RefusalReason.TARGET_OUT_OF_RANGE,
        state,
    )


def test_request_pause_by_a_stranger_is_refused() -> None:
    state = active()
    refused(
        decide(state, RequestPause(member_id=STRANGER, at=AT), SETTINGS),
        RefusalReason.NOT_A_MEMBER,
        state,
    )


def test_consent_without_a_request_is_refused() -> None:
    state = active()
    refused(
        decide(state, ConsentPause(member_id=B, live_session=False, at=AT), SETTINGS),
        RefusalReason.NO_PAUSE_REQUEST,
        state,
    )


def test_requester_cannot_consent_to_their_own_pause() -> None:
    state = active(A)
    refused(
        decide(state, ConsentPause(member_id=A, live_session=False, at=AT), SETTINGS),
        RefusalReason.OWN_PAUSE_REQUEST,
        state,
    )


def test_consent_by_a_stranger_is_refused() -> None:
    state = active(A)
    refused(
        decide(state, ConsentPause(member_id=STRANGER, live_session=False, at=AT), SETTINGS),
        RefusalReason.NOT_A_MEMBER,
        state,
    )


def test_a_live_session_cannot_be_paused() -> None:
    state = active(A)
    refused(
        decide(state, ConsentPause(member_id=B, live_session=True, at=AT), SETTINGS),
        RefusalReason.LIVE_SESSION,
        state,
    )


def test_automatic_resume_before_paused_until_is_refused() -> None:
    state = paused()
    refused(decide(state, Resume(member_id=None, at=AT), SETTINGS), RefusalReason.TOO_EARLY, state)


def test_automatic_resume_without_paused_until_is_refused() -> None:
    state = replace(paused(), paused_until=None)
    refused(decide(state, Resume(member_id=None, at=AT), SETTINGS), RefusalReason.TOO_EARLY, state)


def test_resume_by_a_stranger_is_refused() -> None:
    state = paused()
    refused(
        decide(state, Resume(member_id=STRANGER, at=AT), SETTINGS),
        RefusalReason.NOT_A_MEMBER,
        state,
    )


def test_complete_before_the_end_date_is_refused() -> None:
    state = active()
    refused(decide(state, Complete(at=AT), SETTINGS), RefusalReason.TOO_EARLY, state)


def test_complete_without_an_end_date_is_refused() -> None:
    state = replace(active(), ends_at=None)
    refused(decide(state, Complete(at=AT), SETTINGS), RefusalReason.TOO_EARLY, state)


def test_leave_by_a_stranger_is_refused() -> None:
    state = active()
    refused(
        decide(state, Leave(member_id=STRANGER, at=AT), SETTINGS),
        RefusalReason.NOT_A_MEMBER,
        state,
    )


# --- declared refusals ---------------------------------------------------------------------------


def _command(kind: PactCommandKind) -> PactCommand:
    commands: dict[PactCommandKind, PactCommand] = {
        PactCommandKind.SIGN: Sign(member_id=A, weekly_target=TARGET, at=AT),
        PactCommandKind.REQUEST_PAUSE: RequestPause(member_id=A, at=AT),
        PactCommandKind.CONSENT_PAUSE: ConsentPause(member_id=B, live_session=False, at=AT),
        PactCommandKind.RESUME: Resume(member_id=A, at=AT),
        PactCommandKind.COMPLETE: Complete(at=AT),
        PactCommandKind.LEAVE: Leave(member_id=A, at=AT),
        PactCommandKind.RENEW: Renew(member_id=A, at=AT),
    }
    return commands[kind]


DENIED = [(pair, rule.reason) for pair, rule in RULES.items() if isinstance(rule, Deny)]


@pytest.mark.parametrize(
    ("pair", "reason"), DENIED, ids=[f"{s.value}-{k.value}" for (s, k), _ in DENIED]
)
def test_declared_refusal(pair: tuple[PactStatus, PactCommandKind], reason: RefusalReason) -> None:
    status, kind = pair
    state = replace(active(A), status=status)
    refused(decide(state, _command(kind), SETTINGS), reason, state)


def test_declared_refusal_reasons() -> None:
    reasons = dict(DENIED)
    assert reasons[(PactStatus.ACTIVE, PactCommandKind.SIGN)] is RefusalReason.ALREADY_SIGNED
    assert reasons[(PactStatus.PAUSED, PactCommandKind.COMPLETE)] is (
        RefusalReason.ILLEGAL_TRANSITION
    )
    for status in TERMINAL:
        for kind in PactCommandKind:
            if kind is not PactCommandKind.RENEW:
                assert reasons[(status, kind)] is RefusalReason.TERMINAL_STATE
    assert len(DENIED) == 35 - 10  # 35 pairs, 10 declared transitions
