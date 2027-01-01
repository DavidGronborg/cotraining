"""The moment job's warm processor (integration round 3 of W14a, RT2; ADR-03).

``WarmMedia`` implements ``cotraining.app.ports.WarmProcessor`` over the media job's own
``MediaProcessor.run_once``, so a pair uploaded inside a moment's window is processed while the
moment job waits instead of after the media job's cold start. ``MomentService._keep_warm`` calls
``process`` every wait step of every moment with no guard, so this adapter carries the guard:

- off the moment's path (round 3 rework, F-M1): ``process`` starts the run as a background task
  this adapter owns and returns at once. No moment awaits a run, so a slow or faulting storage
  call cannot hold a moment's window give-up, its probe or its missed record, nor the pass's
  gather. The thread offload inside the run frees the event loop; the task frees the moment.
- single flight: while one run is in flight a call returns at once, so concurrent moments share
  one run and no runs stack up;
- never raises: any exception is logged by its class name only (T7) and swallowed;
- bounded by the pass (F-M1): ``MomentPass`` calls ``settle(deadline)`` after its moments end.
  It waits for the run in flight, in wait steps on the injected clock, until the run ends or
  ``deadline``, then abandons it (cancels the task). The claim lease
  (``media_claim_lease_seconds``) lets the media job retake an abandoned run's snaps. A blocking
  storage call already in a worker thread cannot be stopped from Python, so the process can
  outlive the pass by that one call; the replica timeout still bounds it;
- re-wakes the media job (F-M2): a run that released a snap for a retry posts one wake-up delayed
  by ``media_retry_backoff_seconds``, and a run that left a snap ``processing`` (an unexpected
  per-snap exception, or an abandoned run) posts one delayed by ``media_claim_lease_seconds``,
  through the ``MediaWakeup`` (``media-jobs``). The upload's own wake-up may already have found
  nothing to claim, because this run had claimed it, so without this re-wake the snap would wait
  for an unrelated upload. As in the media job, a failed claim posts none (a database outage would
  start an execution every poll) and a failed post is logged by class only.

The claim is ``FOR UPDATE SKIP LOCKED`` (``SqlMediaClaims``), so a warm run and the media job
never process one snap twice; the media job stays the backstop for whatever is left. It imports
no ``azure``: composition wires it only with a storage account.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Protocol
from uuid import UUID

from cotraining.app.ports import Clock, MediaWakeup
from cotraining.app.snaps.processor import MediaReport
from cotraining.settings import Settings

type Sleep = Callable[[float], Awaitable[None]]


class MediaRun(Protocol):
    """One claim-and-process pass: ``MediaProcessor.run_once``."""

    async def run_once(self) -> MediaReport: ...


def _log(message: str) -> None:
    print(message, flush=True)


class WarmMedia:
    """A single-flight ``WarmProcessor`` over one media processor, off the moment's path."""

    def __init__(  # noqa: PLR0913 - the ports the run, its bound and its re-wake need
        self,
        processor: MediaRun,
        *,
        wakeup: MediaWakeup | None,
        clock: Clock,
        settings: Settings,
        sleep: Sleep = asyncio.sleep,
        log: Callable[[str], None] = _log,
    ) -> None:
        self._processor = processor
        self._wakeup = wakeup
        self._clock = clock
        self._settings = settings
        self._sleep = sleep
        self._log = log
        self._task: asyncio.Task[None] | None = None

    def __repr__(self) -> str:
        return "WarmMedia()"

    @property
    def in_flight(self) -> bool:
        """Whether a run is in flight."""
        return self._task is not None and not self._task.done()

    async def process(self, moment_id: UUID) -> None:
        """Start one run in the background unless one is in flight; never waits for it."""
        if self.in_flight:
            return
        self._task = asyncio.ensure_future(self._run())

    async def settle(self, until: datetime) -> None:
        """Wait for the run in flight until it ends or ``until``, then abandon it. Never raises."""
        step = self._settings.moment_wait_step_seconds
        try:
            while self.in_flight:
                remaining = (until - self._clock.now()).total_seconds()
                if remaining <= 0:
                    await self._abandon()
                    return
                await self._sleep(min(step, remaining))
        except Exception as error:
            self._log(f"media: warm settle failed {type(error).__name__}")

    async def _abandon(self) -> None:
        task = self._task
        if task is None or task.done():
            return
        task.cancel()
        await asyncio.wait({task})  # lets the cancellation land; raises nothing itself
        # Its claimed snaps stay processing until the lease lets the media job retake them.
        await self._rewake(self._settings.media_claim_lease_seconds)

    async def _run(self) -> None:
        try:
            report = await self._processor.run_once()
        except Exception as error:  # a failed claim posts no re-wake, as in the media job
            self._log(f"media: warm run failed {type(error).__name__}")
            return
        if report.errors:  # a snap left processing: claimable after the lease
            await self._rewake(self._settings.media_claim_lease_seconds)
        elif report.retried:  # a snap released: claimable after the backoff
            await self._rewake(self._settings.media_retry_backoff_seconds)

    async def _rewake(self, delay_seconds: int) -> None:
        if self._wakeup is None:
            return
        try:
            await asyncio.to_thread(self._wakeup.wake, delay_seconds)
        except Exception as error:  # the rows stay the work list; the next upload wakes the job
            self._log(f"media: warm re-wake failed {type(error).__name__}")
