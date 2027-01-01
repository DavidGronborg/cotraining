"""The moment job's warm processor (integration round 3 of W14a, RT2): single flight, never raises,
logs a class name only (T7); rework F-M1: ``process`` never waits for the run and ``settle`` ends
or abandons it by a deadline; rework F-M2: a run that leaves a snap behind re-wakes the media job.
A fake processor and wake-up; no database, storage or network."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from cotraining.app.snaps.processor import MediaReport
from cotraining.app.snaps.warm import WarmMedia
from cotraining.settings import DEFAULTS
from tests.fakes import RecordingMediaWakeup, SettableClock

MOMENT = UUID("00000000-0000-7000-8000-0000000000a1")
OTHER = UUID("00000000-0000-7000-8000-0000000000b2")
LEAKY_TEXT = "blob uploads/user-synthetic-a/snap.jpg sig=synthetic-not-a-signature"
T0 = datetime(2027, 1, 4, 9, 0, tzinfo=UTC)


class FakeRun:
    """Counts ``run_once`` calls; optionally holds each run open, raises or returns a report."""

    def __init__(
        self,
        *,
        fail: bool = False,
        hold: asyncio.Event | None = None,
        report: MediaReport | None = None,
    ) -> None:
        self.calls = 0
        self.cancelled = False
        self._fail = fail
        self._hold = hold
        self._report = report if report is not None else MediaReport()
        self.started = asyncio.Event()

    async def run_once(self) -> MediaReport:
        self.calls += 1
        self.started.set()
        if self._hold is not None:
            try:
                await self._hold.wait()
            except asyncio.CancelledError:
                self.cancelled = True
                raise
        if self._fail:
            raise ConnectionError(LEAKY_TEXT)
        return self._report


@dataclass
class Rig:
    clock: SettableClock
    wakeup: RecordingMediaWakeup
    lines: list[str]

    def warm(self, run: FakeRun, *, wakeup: bool = True) -> WarmMedia:
        async def sleep(seconds: float) -> None:  # virtual: moves the clock, yields briefly
            self.clock.at += timedelta(seconds=seconds)
            await asyncio.sleep(0.001)

        return WarmMedia(
            run,
            wakeup=self.wakeup if wakeup else None,
            clock=self.clock,
            settings=DEFAULTS,
            sleep=sleep,
            log=self.lines.append,
        )


def _rig() -> Rig:
    return Rig(SettableClock(T0), RecordingMediaWakeup(), [])


async def _finish(warm: WarmMedia) -> None:
    await warm.settle(T0 + timedelta(hours=1))


async def test_process_runs_the_processor_once() -> None:
    rig = _rig()
    run = FakeRun()
    warm = rig.warm(run)
    await warm.process(MOMENT)
    await _finish(warm)
    assert run.calls == 1
    assert rig.wakeup.delays == []  # a clean run posts no re-wake


async def test_a_failed_run_is_swallowed_and_logged_by_class_only() -> None:
    rig = _rig()
    run = FakeRun(fail=True)
    warm = rig.warm(run)
    await warm.process(MOMENT)  # does not raise
    await _finish(warm)
    assert run.calls == 1
    assert rig.lines == ["media: warm run failed ConnectionError"]
    assert all(LEAKY_TEXT not in line for line in rig.lines)
    assert rig.wakeup.delays == []  # a failed claim posts none, as in the media job


async def test_concurrent_calls_share_one_run() -> None:
    rig = _rig()
    hold = asyncio.Event()
    run = FakeRun(hold=hold)
    warm = rig.warm(run)
    await warm.process(MOMENT)
    await run.started.wait()
    await asyncio.gather(warm.process(MOMENT), warm.process(OTHER))  # return at once
    assert run.calls == 1
    hold.set()
    await _finish(warm)
    assert run.calls == 1


async def test_the_next_call_runs_again_after_a_run_ends() -> None:
    rig = _rig()
    run = FakeRun()
    warm = rig.warm(run)
    await warm.process(MOMENT)
    await _finish(warm)
    await warm.process(OTHER)
    await _finish(warm)
    assert run.calls == 2  # noqa: PLR2004 - two sequential calls
    failing = FakeRun(fail=True)
    warm_failing = rig.warm(failing)
    await warm_failing.process(MOMENT)
    await _finish(warm_failing)
    await warm_failing.process(MOMENT)  # a raise releases the guard too
    await _finish(warm_failing)
    assert failing.calls == 2  # noqa: PLR2004 - two sequential calls


async def test_process_returns_while_the_run_is_held() -> None:
    # F-M1: the moment's await path never waits for a run.
    rig = _rig()
    hold = asyncio.Event()
    run = FakeRun(hold=hold)
    warm = rig.warm(run)
    await asyncio.wait_for(warm.process(MOMENT), timeout=1)
    await run.started.wait()
    assert warm.in_flight
    hold.set()
    await _finish(warm)
    assert not warm.in_flight


async def test_settle_abandons_a_held_run_at_the_deadline_and_re_wakes_after_the_lease() -> None:
    # F-M1 and F-M2: a run still held at the deadline is cancelled; its claims stay processing
    # until the lease, so the media job is woken once the lease has passed.
    rig = _rig()
    run = FakeRun(hold=asyncio.Event())  # never released
    warm = rig.warm(run)
    await warm.process(MOMENT)
    await run.started.wait()
    deadline = T0 + timedelta(seconds=5)
    await asyncio.wait_for(warm.settle(deadline), timeout=1)
    assert rig.clock.now() == deadline
    assert run.cancelled
    assert not warm.in_flight
    assert rig.wakeup.delays == [DEFAULTS.media_claim_lease_seconds]


async def test_settle_past_the_deadline_abandons_at_once() -> None:
    rig = _rig()
    run = FakeRun(hold=asyncio.Event())
    warm = rig.warm(run)
    await warm.process(MOMENT)
    await run.started.wait()
    await asyncio.wait_for(warm.settle(T0 - timedelta(seconds=1)), timeout=1)
    assert rig.clock.now() == T0  # no wait step
    assert run.cancelled


async def test_settle_with_nothing_in_flight_does_nothing() -> None:
    rig = _rig()
    warm = rig.warm(FakeRun())
    await warm.settle(T0 + timedelta(seconds=5))
    assert rig.clock.now() == T0
    assert rig.wakeup.delays == []


async def test_a_run_that_released_a_snap_re_wakes_after_the_backoff() -> None:
    # F-M2: the upload's own wake-up may have found nothing (this run had claimed the snap).
    rig = _rig()
    warm = rig.warm(FakeRun(report=MediaReport(claimed=2, ready=1, retried=1)))
    await warm.process(MOMENT)
    await _finish(warm)
    assert rig.wakeup.delays == [DEFAULTS.media_retry_backoff_seconds]
    assert rig.wakeup.threads  # the blocking post ran off the loop's thread (to_thread)


async def test_a_run_that_left_a_snap_processing_re_wakes_after_the_lease() -> None:
    rig = _rig()
    report = MediaReport(claimed=2, retried=1, errors=("OSError",))
    warm = rig.warm(FakeRun(report=report))
    await warm.process(MOMENT)
    await _finish(warm)
    assert rig.wakeup.delays == [DEFAULTS.media_claim_lease_seconds]  # one wake-up, the later


async def test_a_failed_re_wake_is_logged_by_class_only() -> None:
    rig = _rig()
    rig.wakeup.fail_next = True
    warm = rig.warm(FakeRun(report=MediaReport(claimed=1, retried=1)))
    await warm.process(MOMENT)
    await _finish(warm)
    assert rig.lines == ["media: warm re-wake failed OSError"]
    assert rig.wakeup.delays == []


async def test_without_a_wake_up_nothing_is_posted() -> None:
    rig = _rig()
    warm = rig.warm(FakeRun(report=MediaReport(claimed=1, retried=1)), wakeup=False)
    await warm.process(MOMENT)
    await _finish(warm)
    assert rig.lines == []
