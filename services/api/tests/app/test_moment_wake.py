"""The tick's doorbell for the moment job on fakes (W15b, wp4-moment-job). No network."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import pytest

from cotraining.app.moment.wake import NONE_DUE, RATE_LIMITED, WOKEN, MomentWakeStep
from cotraining.settings import DEFAULTS
from tests.fakes import SettableClock

AT = datetime(2026, 12, 31, 12, 0, tzinfo=UTC)
INTERVAL = timedelta(seconds=DEFAULTS.moment_wake_interval_seconds)
BEAT = timedelta(seconds=DEFAULTS.job_heartbeat_seconds)


@dataclass
class Due:
    answer: bool = True
    windows: list[tuple[datetime, datetime]] = field(default_factory=list)

    async def due_moments(self, start: datetime, end: datetime) -> list[object]:
        raise AssertionError("the wake reads no moment, only whether one is due")

    async def any_due(self, start: datetime, end: datetime) -> bool:
        self.windows.append((start, end))
        return self.answer


@dataclass
class Bell:
    rings: int = 0
    fail: int = 0

    async def wake(self) -> None:
        if self.fail:
            self.fail -= 1
            raise ConnectionError("synthetic put failure")
        self.rings += 1


def _step(store: Due, bell: Bell, clock: SettableClock) -> MomentWakeStep:
    return MomentWakeStep(store=store, wake=bell, clock=clock, settings=DEFAULTS)  # type: ignore[arg-type]


async def test_no_due_moment_rings_nothing() -> None:
    clock = SettableClock(AT)
    store, bell = Due(answer=False), Bell()
    assert await _step(store, bell, clock).beat() == NONE_DUE
    assert bell.rings == 0
    assert store.windows == [
        (
            AT - timedelta(seconds=DEFAULTS.moment_late_catchup_seconds),
            AT + timedelta(seconds=DEFAULTS.moment_horizon_seconds),
        )
    ]


async def test_a_due_moment_rings_once_per_interval() -> None:
    clock = SettableClock(AT)
    bell = Bell()
    step = _step(Due(), bell, clock)

    assert await step.beat() == WOKEN
    outcomes = []
    while clock.now() + BEAT < AT + INTERVAL:
        clock.advance(BEAT)
        outcomes.append(await step.beat())
    assert set(outcomes) == {RATE_LIMITED}
    assert bell.rings == 1

    clock.at = AT + INTERVAL
    assert await step.beat() == WOKEN
    assert bell.rings == 2


async def test_a_failed_ring_is_retried_on_the_next_beat() -> None:
    clock = SettableClock(AT)
    bell = Bell(fail=1)
    step = _step(Due(), bell, clock)
    with pytest.raises(ConnectionError):
        await step.beat()
    clock.advance(BEAT)
    assert await step.beat() == WOKEN
    assert bell.rings == 1
