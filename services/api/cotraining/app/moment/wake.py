"""The tick's doorbell for the moment job (W15b, wp4-moment-job; W15b decisions 1 and 11).

Each tick beat asks the ``ct_jobs`` read whether any moment is due in
``[now - moment_late_catchup_seconds, now + moment_horizon_seconds)``; when one is, it rings the
``MomentWake`` once: one message with no moment id and no time, which starts a moment-job
execution that reads its moments itself. The hosted tick beats every ``job_heartbeat_seconds``
for its whole execution, so a ring is rate-limited to one per ``moment_wake_interval_seconds``
per tick process: one execution per tick, not one per beat. A ring made while an execution runs
starts nothing (S-2's raw file), so coverage while one runs is that execution's rolling read,
and the handoff at its end is its relay ring (``cotraining.app.moment.service.MomentPass``,
W15f). The horizon is the tick period plus ``moment_start_budget_seconds``; a ring answered
inside the start budget still catches the moment that caused it, because
``moment_late_catchup_seconds`` is at least that budget (asserted in ``tests/test_settings.py``).
A failed ring is not remembered, so the next beat rings again.
It reads no instant back and logs nothing itself; the tick logs the outcome.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from cotraining.app.ports import Clock, MomentJobStore, MomentWake
from cotraining.settings import Settings

WOKEN = "woken"
RATE_LIMITED = "rate_limited"
NONE_DUE = "none_due"


class MomentWakeStep:
    """Rings the moment job when a moment is due within the horizon, at most once per interval."""

    def __init__(
        self, *, store: MomentJobStore, wake: MomentWake, clock: Clock, settings: Settings
    ) -> None:
        self._store = store
        self._wake = wake
        self._clock = clock
        self._settings = settings
        self._last: datetime | None = None

    async def beat(self) -> str:
        now = self._clock.now()
        s = self._settings
        if self._last is not None and now - self._last < timedelta(
            seconds=s.moment_wake_interval_seconds
        ):
            return RATE_LIMITED
        due = await self._store.any_due(
            now - timedelta(seconds=s.moment_late_catchup_seconds),
            now + timedelta(seconds=s.moment_horizon_seconds),
        )
        if not due:
            return NONE_DUE
        await self._wake.wake()
        self._last = now
        return WOKEN
