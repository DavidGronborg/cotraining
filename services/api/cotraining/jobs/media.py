"""The media job: processes uploaded snaps (ADR-03; W14a, wp4-media-pipeline).

Hosted it is a Container Apps job that KEDA starts from the ``media-jobs`` queue (one execution
per wake-up message, ``infra/main.bicep``). One execution drains the waiting wake-up messages,
then runs ``cotraining.app.snaps.processor.MediaProcessor.run_once`` until a claim finds nothing
or ``media_batch_max`` claims have run, and exits 0. The ``snaps`` rows are the work list: a
message only wakes the job, so a run also takes snaps whose message was lost.

Retries and the run's length (rework round 2, F-M1, F-m6): a snap released for a retry is not
claimable for ``media_retry_backoff_seconds``. When a claim finds nothing while this run released
a snap, the run waits that long and claims again, so a short storage blip costs one attempt per
backoff, not every attempt at once. No claim starts after ``media_run_budget_seconds``, which stays
below the job's ``replicaTimeout`` (300 s, the claim lease) by the time one claim's batch takes, so
a replica is not killed mid-batch; a snap still waiting is taken by the next execution.

The re-wake (rework round 1, F-m7): the run drains its wake-ups before it claims, so a run that
ends with work left (the batch cap or the budget) posts one wake-up of its own at the end, delayed
by ``media_retry_backoff_seconds`` when the work left is a snap it released (an earlier execution
would claim nothing inside the backoff), at once otherwise. A clean run and a failed claim post
none; ``rewoken`` in the run line says whether it was posted.

It needs ``COTRAINING_DATABASE_URL`` (hosted: ``database-url-jobs``, the ``ct_jobs`` login) and
``CT_STORAGE_ACCOUNT`` (``composition.build_media_job``). With either missing, as in compose, it
is the W0 idle heartbeat. It logs counts and exception class names only.
Run: ``python -m cotraining.jobs.media``.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable

from cotraining.composition import MediaJob, build_media_job
from cotraining.jobs.heartbeat import run_job
from cotraining.settings import DEFAULTS, Settings

MEDIA_OFF = "media: processing off: no database or storage account configured"


def _log(message: str) -> None:
    print(message, flush=True)


async def run_media(
    job: MediaJob,
    settings: Settings,
    log: Callable[[str], None] = _log,
    *,
    monotonic: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> int:
    """One execution: drain the wake-ups, then claim and process until nothing is left, waiting
    out the retry backoff while a released snap waits, within the run's budget; a run that leaves
    work posts one wake-up for the next execution."""
    deadline = monotonic() + settings.media_run_budget_seconds
    backoff = settings.media_retry_backoff_seconds
    try:
        drained = await asyncio.to_thread(job.wakeup.drain)
    except Exception as exc:  # the rows are the work list; the run goes on without the drain
        log(f"media: drain failed: {type(exc).__name__}")
        drained = 0
    totals = {"claimed": 0, "ready": 0, "retried": 0, "failed": 0, "dropped": 0}
    errors: list[str] = []
    waiting = 0  # snaps this run released for a retry since its last wait
    claims = 0
    rewake: int | None = None  # the delay of the one wake-up a run that leaves work posts
    while claims < settings.media_batch_max and monotonic() < deadline:
        claims += 1
        try:
            report = await job.processor.run_once()
        except Exception as exc:  # a failed claim ends the run; the next wake-up retries
            log(f"media: claim failed: {type(exc).__name__}")
            break  # no re-wake: a database outage would start an execution every poll
        for key in totals:
            totals[key] += getattr(report, key)
        errors.extend(report.errors)
        waiting += report.retried
        if report.claimed == 0:
            if waiting == 0:
                break  # nothing left: no re-wake
            if monotonic() + backoff >= deadline:
                rewake = backoff  # a released snap is claimable once the backoff has passed
                break
            waiting = 0
            await sleep(backoff)
    else:  # the batch cap or the budget ended a run that was still claiming
        rewake = backoff if waiting else 0
    rewoken = 0
    if rewake is not None:
        try:
            await asyncio.to_thread(job.wakeup.wake, rewake)
            rewoken = 1
        except Exception as exc:  # the rows stay the work list; the next upload wakes the job
            log(f"media: re-wake failed: {type(exc).__name__}")
    line = f"media: woken={drained} " + " ".join(f"{k}={v}" for k, v in totals.items())
    line += f" rewoken={rewoken}"
    if errors:  # exception classes only, never a message
        line += " errors=" + ",".join(errors)
    log(line)
    return 0


def run(
    job: MediaJob | None,
    settings: Settings = DEFAULTS,
    log: Callable[[str], None] = _log,
    *,
    monotonic: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> int:
    """The media job body: one processing run when configured, else the W0 idle heartbeat."""
    if job is None:
        log(MEDIA_OFF)
        return run_job("media", settings)
    return asyncio.run(run_media(job, settings, log, monotonic=monotonic, sleep=sleep))


def main() -> int:
    return run(build_media_job(DEFAULTS), DEFAULTS)


if __name__ == "__main__":
    raise SystemExit(main())
