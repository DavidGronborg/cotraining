"""The shared state-machine core: written before ``cotraining.domain.state_machine``."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from enum import StrEnum

import pytest

from cotraining.domain import zone_time
from cotraining.domain.state_machine import (
    Allow,
    Decision,
    Deny,
    RefusalReason,
    Refused,
    Rule,
    Transitioned,
    UndeclaredPairError,
    decide_by_table,
    expect,
    require_aware,
)

AT = datetime(2026, 3, 29, 7, 30, tzinfo=UTC)  # synthetic instant


class ToyStatus(StrEnum):
    OFF = "off"
    ON = "on"


class ToyKind(StrEnum):
    FLIP = "flip"
    POKE = "poke"


@dataclass(frozen=True, slots=True, kw_only=True)
class ToyState:
    status: ToyStatus
    flips: int = 0


@dataclass(frozen=True, slots=True, kw_only=True)
class Flip:
    at: datetime
    kind: ToyKind = field(default=ToyKind.FLIP, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class Poke:
    at: datetime
    kind: ToyKind = field(default=ToyKind.POKE, init=False)


@dataclass(frozen=True, slots=True, kw_only=True)
class Flipped:
    at: datetime


type ToyCommand = Flip | Poke
type ToyDecision = Decision[ToyState, Flipped]


def _flip_on(state: ToyState, command: ToyCommand, limit: int) -> ToyDecision:
    if state.flips >= limit:
        return Refused(state=state, reason=RefusalReason.TOO_EARLY, detail="limit")
    return Transitioned(
        state=replace(state, status=ToyStatus.ON, flips=state.flips + 1),
        events=(Flipped(at=command.at),),
    )


RULES: Mapping[tuple[ToyStatus, ToyKind], Rule[ToyState, ToyCommand, int, Flipped]] = {
    (ToyStatus.OFF, ToyKind.FLIP): Allow(apply=_flip_on),
    (ToyStatus.OFF, ToyKind.POKE): Deny(reason=RefusalReason.ILLEGAL_TRANSITION),
    (ToyStatus.ON, ToyKind.FLIP): Deny(reason=RefusalReason.TERMINAL_STATE),
    # (ON, POKE) is left undeclared on purpose.
}


def test_allow_rule_returns_its_transition() -> None:
    state = ToyState(status=ToyStatus.OFF)
    result = decide_by_table(RULES, state, Flip(at=AT), 1)
    assert isinstance(result, Transitioned)
    assert result.state == ToyState(status=ToyStatus.ON, flips=1)
    assert result.events == (Flipped(at=AT),)


def test_allow_rule_may_refuse_on_a_guard() -> None:
    state = ToyState(status=ToyStatus.OFF, flips=1)
    result = decide_by_table(RULES, state, Flip(at=AT), 1)
    assert isinstance(result, Refused)
    assert result.reason is RefusalReason.TOO_EARLY
    assert result.state is state


def test_deny_rule_refuses_with_its_reason_and_keeps_the_state() -> None:
    state = ToyState(status=ToyStatus.OFF)
    result = decide_by_table(RULES, state, Poke(at=AT), 1)
    assert isinstance(result, Refused)
    assert result.reason is RefusalReason.ILLEGAL_TRANSITION
    assert result.state is state
    assert "off" in result.detail and "poke" in result.detail


def test_undeclared_pair_raises() -> None:
    state = ToyState(status=ToyStatus.ON)
    with pytest.raises(UndeclaredPairError):
        decide_by_table(RULES, state, Poke(at=AT), 1)


def test_naive_command_instant_is_refused() -> None:
    naive = datetime(2026, 3, 29, 7, 30)  # naive on purpose: the point of the test
    with pytest.raises(ValueError):
        decide_by_table(RULES, ToyState(status=ToyStatus.OFF), Flip(at=naive), 1)


@dataclass(frozen=True, slots=True, kw_only=True)
class TimedToyState:
    status: ToyStatus
    flips: int = 0
    since: datetime | None = None


TIMED_RULES: Mapping[tuple[ToyStatus, ToyKind], Rule[TimedToyState, ToyCommand, int, Flipped]] = {
    (ToyStatus.OFF, ToyKind.POKE): Deny(reason=RefusalReason.ILLEGAL_TRANSITION),
}


def test_naive_state_instant_is_refused() -> None:
    naive = datetime(2026, 3, 29, 7, 30)  # naive on purpose: the point of the test
    state = TimedToyState(status=ToyStatus.OFF, since=naive)
    with pytest.raises(ValueError, match="state.since must be timezone-aware"):
        decide_by_table(TIMED_RULES, state, Poke(at=AT), 1)


def test_aware_or_absent_state_instants_pass() -> None:
    for since in (None, AT):
        state = TimedToyState(status=ToyStatus.OFF, since=since)
        assert isinstance(decide_by_table(TIMED_RULES, state, Poke(at=AT), 1), Refused)


def test_require_aware() -> None:
    assert require_aware is zone_time.require_aware  # one guard, re-exported (W2 decisions)
    require_aware(AT, "at")
    with pytest.raises(ValueError, match="at must be timezone-aware"):
        require_aware(datetime(2026, 3, 29), "at")


def test_expect_narrows_or_raises() -> None:
    command: ToyCommand = Flip(at=AT)
    assert expect(command, Flip) is command
    with pytest.raises(TypeError):
        expect(command, Poke)


def test_refusal_reasons_are_strings() -> None:
    assert RefusalReason.LIVE_SESSION.value == "live_session"
    assert {r.value for r in RefusalReason} >= {
        "illegal_transition",
        "terminal_state",
        "not_a_member",
        "already_signed",
        "target_out_of_range",
        "no_pause_request",
        "own_pause_request",
        "live_session",
        "too_early",
        "window_closed",
        "consent_required",
        "owner_cannot_verify",
        "reason_required",
        "reproof_limit_reached",
        "no_rescue_available",
        "already_renewed",
    }
