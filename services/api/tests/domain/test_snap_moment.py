"""The snap-moment machine (SPEC 6A State machines; AC-2.6, AC-4.8, AC-4.10): written before
``cotraining.domain.snap_moment``."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from cotraining.domain.snap_moment import (
    RULES,
    TERMINAL,
    Capture,
    CaptureFailed,
    ExpireWindow,
    MarkNotReached,
    MomentCaptured,
    MomentCommand,
    MomentCommandKind,
    MomentMissed,
    MomentMissedReason,
    MomentStatus,
    MomentTriggered,
    SnapMomentState,
    Trigger,
    decide,
)
from cotraining.domain.state_machine import Deny, RefusalReason, Refused, Transitioned
from cotraining.settings import Settings

SETTINGS = Settings()
FIRE_AT = datetime(2026, 3, 2, 7, 17, 43, tzinfo=UTC)  # synthetic secret instant
WINDOW = timedelta(seconds=SETTINGS.snap_window_seconds)
ONE_SECOND = timedelta(seconds=1)


def scheduled() -> SnapMomentState:
    return SnapMomentState(
        moment_id="moment-demo-1",
        session_id="session-demo-1",
        status=MomentStatus.SCHEDULED,
        fire_at=FIRE_AT,
    )


def triggered() -> SnapMomentState:
    return replace(scheduled(), status=MomentStatus.TRIGGERED, window_ends_at=FIRE_AT + WINDOW)


def ok(
    state: SnapMomentState, command: MomentCommand, settings: Settings = SETTINGS
) -> Transitioned[SnapMomentState, object]:
    result = decide(state, command, settings)
    assert isinstance(result, Transitioned), result
    assert len(result.events) == 1
    return result


def no(state: SnapMomentState, command: MomentCommand, reason: RefusalReason) -> None:
    result = decide(state, command, SETTINGS)
    assert isinstance(result, Refused)
    assert result.reason is reason
    assert result.state is state


def test_trigger_opens_the_window() -> None:
    result = ok(scheduled(), Trigger(at=FIRE_AT))
    assert result.state.status is MomentStatus.TRIGGERED
    assert result.state.window_ends_at == FIRE_AT + WINDOW
    assert result.events == (
        MomentTriggered(moment_id="moment-demo-1", window_ends_at=FIRE_AT + WINDOW, at=FIRE_AT),
    )


def test_window_follows_the_setting() -> None:
    result = ok(scheduled(), Trigger(at=FIRE_AT), Settings(snap_window_seconds=30))
    assert result.state.window_ends_at == FIRE_AT + timedelta(seconds=30)


def test_capture_inside_the_window() -> None:
    at = FIRE_AT + WINDOW - ONE_SECOND
    result = ok(triggered(), Capture(at=at))
    assert result.state.status is MomentStatus.CAPTURED
    assert result.events == (MomentCaptured(moment_id="moment-demo-1", at=at),)


def test_window_expiry_is_missed() -> None:
    at = FIRE_AT + WINDOW
    result = ok(triggered(), ExpireWindow(at=at))
    assert result.state.status is MomentStatus.MISSED
    assert result.state.missed_reason is MomentMissedReason.WINDOW_EXPIRED
    assert result.events == (
        MomentMissed(moment_id="moment-demo-1", reason=MomentMissedReason.WINDOW_EXPIRED, at=at),
    )


def test_capture_failure_is_missed() -> None:
    result = ok(triggered(), CaptureFailed(at=FIRE_AT))
    assert result.state.missed_reason is MomentMissedReason.CAPTURE_FAILED


def test_untriggered_moment_at_session_end_is_not_reached() -> None:
    result = ok(scheduled(), MarkNotReached(at=FIRE_AT - ONE_SECOND))
    assert result.state.status is MomentStatus.MISSED
    assert result.state.missed_reason is MomentMissedReason.NOT_REACHED


def test_trigger_before_fire_at_is_refused() -> None:
    no(scheduled(), Trigger(at=FIRE_AT - ONE_SECOND), RefusalReason.TOO_EARLY)


def test_capture_at_the_window_end_is_refused() -> None:
    no(triggered(), Capture(at=FIRE_AT + WINDOW), RefusalReason.WINDOW_CLOSED)


def test_expire_inside_the_window_is_refused() -> None:
    no(triggered(), ExpireWindow(at=FIRE_AT + WINDOW - ONE_SECOND), RefusalReason.TOO_EARLY)


def test_fire_at_stays_out_of_repr() -> None:
    assert FIRE_AT.isoformat() not in repr(scheduled())
    assert str(FIRE_AT) not in repr(scheduled())
    assert "fire_at" not in repr(scheduled())


def _command(kind: MomentCommandKind) -> MomentCommand:
    commands: dict[MomentCommandKind, MomentCommand] = {
        MomentCommandKind.TRIGGER: Trigger(at=FIRE_AT),
        MomentCommandKind.CAPTURE: Capture(at=FIRE_AT),
        MomentCommandKind.CAPTURE_FAILED: CaptureFailed(at=FIRE_AT),
        MomentCommandKind.EXPIRE_WINDOW: ExpireWindow(at=FIRE_AT + WINDOW),
        MomentCommandKind.MARK_NOT_REACHED: MarkNotReached(at=FIRE_AT),
    }
    return commands[kind]


DENIED = [(pair, rule.reason) for pair, rule in RULES.items() if isinstance(rule, Deny)]


@pytest.mark.parametrize(
    ("pair", "reason"), DENIED, ids=[f"{s.value}-{k.value}" for (s, k), _ in DENIED]
)
def test_declared_refusal(
    pair: tuple[MomentStatus, MomentCommandKind], reason: RefusalReason
) -> None:
    status, kind = pair
    no(replace(triggered(), status=status), _command(kind), reason)


def test_declared_refusal_reasons() -> None:
    reasons = dict(DENIED)
    for status in TERMINAL:
        for kind in MomentCommandKind:
            assert reasons[(status, kind)] is RefusalReason.TERMINAL_STATE
    assert reasons[(MomentStatus.TRIGGERED, MomentCommandKind.MARK_NOT_REACHED)] is (
        RefusalReason.ILLEGAL_TRANSITION
    )
    assert len(DENIED) == 20 - 5
