"""The tick job: cron every 5 minutes in the hosted environment (ARCHITECTURE 2.3).

W0: an idle heartbeat loop; no queue is consumed and no media is touched (D6).
W5 (``wp7-outbox-pushsender``): the outbox drain step. Each beat drains the due outbox messages
through ``cotraining.app.outbox.OutboxDrainer`` (retries with backoff, gives up at the limit),
then writes the heartbeat. It runs only when a ``PushSender`` is injected; none exists before the
WP4 gate (D6, W5 decision 7), so in production the tick is still the idle heartbeat and needs no
database secret. It logs only counts and an exception's class name, never a token or a body.
Run: ``python -m cotraining.jobs.tick``.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from pathlib import Path

from cotraining.app.outbox import OutboxDrainer
from cotraining.composition import build_outbox_drainer
from cotraining.jobs.heartbeat import StopOnSignal, heartbeat_path, run_job, write_heartbeat
from cotraining.settings import DEFAULTS, Settings

DRAIN_OFF = "tick: outbox drain off: no push sender before the WP4 gate (D6)"


def _log(message: str) -> None:
    print(message, flush=True)


async def drain_loop(
    drainer: OutboxDrainer,
    settings: Settings,
    path: Path,
    *,
    stop: Callable[[], bool],
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    wall: Callable[[], float] = time.time,
    log: Callable[[str], None] = _log,
) -> int:
    """Drain, heartbeat, sleep ``job_heartbeat_seconds``, until ``stop()``; return the beats.

    A failed drain is logged by its exception's class name and the loop goes on: the rows it did
    not finish stay due and the next beat retries them.
    """
    beats = 0
    while not stop():
        try:
            report = await drainer.drain_once()
        except Exception as exc:  # the tick outlives a failed drain; the rows stay due
            log(f"tick: outbox drain failed: {type(exc).__name__}")
        else:
            log(
                f"tick: outbox sent={report.sent} retried={report.retried} "
                f"given_up={report.given_up} held={report.held}"
            )
        write_heartbeat(path, wall())
        beats += 1
        await sleep(settings.job_heartbeat_seconds)
    return beats


def run_tick(
    settings: Settings,
    drainer: OutboxDrainer | None,
    *,
    log: Callable[[str], None] = _log,
) -> int:
    """The tick body: the drain loop when there is a drainer, else the W0 idle heartbeat."""
    if drainer is None:
        log(DRAIN_OFF)
        return run_job("tick", settings)
    stop = StopOnSignal()
    asyncio.run(drain_loop(drainer, settings, heartbeat_path(), stop=stop, log=log))
    log("tick stopped")
    return 0


def main() -> int:
    return run_tick(DEFAULTS, build_outbox_drainer(None))


if __name__ == "__main__":
    raise SystemExit(main())
