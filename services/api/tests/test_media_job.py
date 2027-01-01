"""The media job's shell (W14a, wp4-media-pipeline): unconfigured it stays the W0 heartbeat;
configured (here with fakes) one execution drains the wake-ups, processes every uploaded snap and
exits 0, logging counts only. Rework round 2: a storage blip costs one attempt per backoff, not
every attempt at once (F-M1), and no claim starts after the run's budget (F-m6). Rework round 1
(F-m7): a run that leaves work posts one wake-up, delayed by the backoff for a snap it released;
a clean run and a failed claim post none."""

from __future__ import annotations

import asyncio
from dataclasses import replace
from datetime import timedelta

import pytest

from cotraining.app.ports import UPLOADS
from cotraining.app.snaps.processor import MediaProcessor, MediaReport
from cotraining.composition import MediaJob
from cotraining.domain.snaps import SnapSide
from cotraining.jobs import media
from cotraining.settings import Settings
from tests.app.snaps_support import SnapWorld, camera_live, ready_pair, synthetic_jpeg


def test_unconfigured_the_job_is_the_idle_heartbeat(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    def idle(name: str, settings: object) -> int:
        calls.append(name)
        return 0

    monkeypatch.setattr(media, "run_job", idle)
    lines: list[str] = []
    assert media.run(None, log=lines.append) == 0
    assert calls == ["media"]
    assert lines == [media.MEDIA_OFF]


def test_main_builds_the_job_from_composition(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("COTRAINING_DATABASE_URL", raising=False)
    monkeypatch.delenv("CT_STORAGE_ACCOUNT", raising=False)
    monkeypatch.setattr(media, "run_job", lambda name, settings: 0)
    assert media.main() == 0


async def _uploads(world: SnapWorld, count: int) -> list[str]:
    pair = await ready_pair(world)
    session = await camera_live(world, pair.a)
    names: list[str] = []
    for side in (SnapSide.FRONT, SnapSide.BACK)[:count]:
        intent = await world.snaps.request_upload(pair.a, session.id, side, "image/jpeg", 10)
        name = world.snaps_store.rows[intent.snap_id].upload_blob
        assert name is not None
        world.blobs.simulate_upload(UPLOADS, name, synthetic_jpeg(64, 48), "image/jpeg")
        await world.snaps.complete(pair.a, intent.snap_id)
        names.append(name)
    return names


def test_one_execution_drains_the_wake_ups_and_processes_every_snap() -> None:
    world = SnapWorld()
    asyncio.run(_uploads(world, 2))
    assert world.wakeup.waiting == 2
    lines: list[str] = []
    job = MediaJob(wakeup=world.wakeup, processor=world.processor)
    assert media.run(job, world.settings, log=lines.append) == 0
    assert world.wakeup.waiting == 0
    assert {s.status for s in world.snaps_store.rows.values()} == {"ready"}
    assert world.blobs.names(UPLOADS) == []
    assert lines == ["media: woken=2 claimed=2 ready=2 retried=0 failed=0 dropped=0 rewoken=0"]
    assert world.wakeup.delays == [0, 0]  # the two uploads' own wake-ups; a clean run posts none


def test_a_failed_drain_still_processes() -> None:
    world = SnapWorld()
    asyncio.run(_uploads(world, 1))

    def broken() -> int:
        raise OSError("synthetic queue failure")

    world.wakeup.drain = broken  # type: ignore[method-assign]
    lines: list[str] = []
    job = MediaJob(wakeup=world.wakeup, processor=world.processor)
    assert media.run(job, world.settings, log=lines.append) == 0
    assert lines[0] == "media: drain failed: OSError"
    assert {s.status for s in world.snaps_store.rows.values()} == {"ready"}


def test_a_failed_claim_ends_the_run_cleanly() -> None:
    world = SnapWorld()
    world.claims.fail_claim = ConnectionError("synthetic database outage")
    lines: list[str] = []
    job = MediaJob(wakeup=world.wakeup, processor=world.processor)
    assert media.run(job, world.settings, log=lines.append) == 0
    assert lines == [
        "media: claim failed: ConnectionError",
        "media: woken=0 claimed=0 ready=0 retried=0 failed=0 dropped=0 rewoken=0",
    ]
    assert world.wakeup.delays == []  # a failed claim posts no wake-up (F-m7)


class _Time:
    """The run's monotonic clock and sleep: a sleep moves both it and the world's clock."""

    def __init__(self, world: SnapWorld) -> None:
        self.world = world
        self.at = 0.0
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.at

    async def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.at += seconds
        self.world.clock.advance(timedelta(seconds=seconds))


def test_a_storage_blip_is_retried_after_the_backoff_in_the_same_run() -> None:
    # Rework round 2, F-M1: the first download fails, the retry after the backoff succeeds.
    world = SnapWorld()
    asyncio.run(_uploads(world, 1))
    world.blobs.fail["download"] = OSError("synthetic storage outage")
    time = _Time(world)
    lines: list[str] = []
    job = MediaJob(wakeup=world.wakeup, processor=world.processor)
    assert (
        media.run(job, world.settings, lines.append, monotonic=time.monotonic, sleep=time.sleep)
        == 0
    )
    (snap,) = world.snaps_store.rows.values()
    assert (snap.status, snap.attempts) == ("ready", 2)
    assert time.sleeps == [world.settings.media_retry_backoff_seconds]
    assert lines == ["media: woken=1 claimed=2 ready=1 retried=1 failed=0 dropped=0 rewoken=0"]


def test_a_lasting_outage_spends_one_attempt_per_backoff_then_fails_visibly() -> None:
    # AC-4.3: retried, then visible; never every attempt within milliseconds.
    world = SnapWorld()
    asyncio.run(_uploads(world, 1))
    original = world.blobs.download

    def down(container: str, name: str, max_bytes: int) -> bytes:
        world.blobs.fail["download"] = OSError("synthetic storage outage")
        return original(container, name, max_bytes)

    world.blobs.download = down  # type: ignore[method-assign]
    time = _Time(world)
    job = MediaJob(wakeup=world.wakeup, processor=world.processor)
    lines: list[str] = []
    media.run(job, world.settings, lines.append, monotonic=time.monotonic, sleep=time.sleep)
    (snap,) = world.snaps_store.rows.values()
    limit = world.settings.media_max_attempts
    assert (snap.status, snap.failure_code, snap.attempts) == ("failed", "storage_error", limit)
    assert time.sleeps == [world.settings.media_retry_backoff_seconds] * (limit - 1)
    assert world.wakeup.delays == [0]  # the upload's own; a failed snap leaves nothing to wake


def test_no_claim_starts_after_the_run_budget() -> None:
    # F-m6: a run past its budget stops claiming; the snap waits for the next execution.
    world = SnapWorld()
    asyncio.run(_uploads(world, 1))
    world.blobs.fail["download"] = OSError("synthetic storage outage")
    time = _Time(world)
    budget = world.settings.media_run_budget_seconds
    backoff = world.settings.media_retry_backoff_seconds

    async def slow_sleep(seconds: float) -> None:
        await time.sleep(seconds)
        time.at = budget  # the run's time is up while it waited

    job = MediaJob(wakeup=world.wakeup, processor=world.processor)
    lines: list[str] = []
    media.run(job, world.settings, lines.append, monotonic=time.monotonic, sleep=slow_sleep)
    (snap,) = world.snaps_store.rows.values()
    assert (snap.status, snap.attempts) == ("uploaded", 1)
    assert time.sleeps == [backoff]
    # Rework round 1, F-m7: the run waited out the backoff, so the snap is claimable now and the
    # one re-wake goes out at once; without it the snap waits for an unrelated wake-up.
    assert world.wakeup.delays == [0, 0]
    assert lines[-1].endswith(" rewoken=1")


def test_a_budget_ending_inside_the_backoff_rewakes_after_the_backoff() -> None:
    # Rework round 1, F-m7 (RT21, RT33): the released snap is not claimable for the backoff, so
    # the run's one re-wake is delayed by it; at once, the next execution would claim nothing.
    world = SnapWorld()
    asyncio.run(_uploads(world, 1))
    world.blobs.fail["download"] = OSError("synthetic storage outage")
    time = _Time(world)
    budget = world.settings.media_run_budget_seconds
    backoff = world.settings.media_retry_backoff_seconds
    run_once = world.processor.run_once

    async def slow_claim() -> MediaReport:
        report = await run_once()
        time.at = budget - 1  # the claim took the run's time: no room left for the backoff
        return report

    world.processor.run_once = slow_claim  # type: ignore[method-assign]
    job = MediaJob(wakeup=world.wakeup, processor=world.processor)
    lines: list[str] = []
    assert (
        media.run(job, world.settings, lines.append, monotonic=time.monotonic, sleep=time.sleep)
        == 0
    )
    (snap,) = world.snaps_store.rows.values()
    assert (snap.status, snap.attempts) == ("uploaded", 1)
    assert time.sleeps == []
    assert world.wakeup.delays == [0, backoff]  # the upload's own, then the run's re-wake
    assert world.wakeup.waiting == 1
    assert lines == ["media: woken=1 claimed=1 ready=0 retried=1 failed=0 dropped=0 rewoken=1"]


def _capped(world: SnapWorld) -> tuple[MediaJob, Settings]:
    settings = replace(world.settings, media_batch_max=1)
    processor = MediaProcessor(
        claims=world.claims, blobs=world.blobs, clock=world.clock, settings=settings
    )
    return MediaJob(wakeup=world.wakeup, processor=processor), settings


def test_a_run_capped_by_the_batch_rewakes_at_once() -> None:
    world = SnapWorld()
    asyncio.run(_uploads(world, 2))
    job, settings = _capped(world)
    lines: list[str] = []
    assert media.run(job, settings, log=lines.append) == 0
    assert sorted(s.status for s in world.snaps_store.rows.values()) == ["ready", "uploaded"]
    assert world.wakeup.delays == [0, 0, 0]  # two uploads, then the run's re-wake
    assert world.wakeup.waiting == 1
    assert lines == ["media: woken=2 claimed=1 ready=1 retried=0 failed=0 dropped=0 rewoken=1"]


def test_a_run_capped_with_a_released_snap_rewakes_after_the_backoff() -> None:
    # Round 2, F-m2 (RT42): the cap ends the run with a snap it released for a retry, so the
    # loop's else arm (jobs/media.py:87-88) delays the one re-wake by the backoff.
    world = SnapWorld()
    asyncio.run(_uploads(world, 1))
    world.blobs.fail["download"] = OSError("synthetic storage outage")
    job, settings = _capped(world)
    backoff = settings.media_retry_backoff_seconds
    lines: list[str] = []
    assert media.run(job, settings, log=lines.append) == 0
    (snap,) = world.snaps_store.rows.values()
    assert (snap.status, snap.attempts) == ("uploaded", 1)
    assert world.wakeup.delays == [0, backoff]  # the upload's own, then the run's re-wake
    assert world.wakeup.waiting == 1
    assert lines == ["media: woken=1 claimed=1 ready=0 retried=1 failed=0 dropped=0 rewoken=1"]


def test_a_failing_rewake_is_logged_by_class_and_the_run_exits_0() -> None:
    world = SnapWorld()
    asyncio.run(_uploads(world, 2))
    job, settings = _capped(world)
    world.wakeup.fail_next = True
    lines: list[str] = []
    assert media.run(job, settings, log=lines.append) == 0
    assert lines == [
        "media: re-wake failed: OSError",
        "media: woken=2 claimed=1 ready=1 retried=0 failed=0 dropped=0 rewoken=0",
    ]
    assert "synthetic" not in " ".join(lines)


def test_the_budget_leaves_room_for_one_batch_inside_the_replica_timeout() -> None:
    # F-m6: the budget, plus one wait, stays below the lease (= the job's replicaTimeout, 300 s).
    settings = SnapWorld().settings
    assert settings.media_run_budget_seconds + settings.media_retry_backoff_seconds < (
        settings.media_claim_lease_seconds
    )
