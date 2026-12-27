"""The tick job: cron every 5 minutes in the hosted environment (ARCHITECTURE 2.3).

W0: an idle heartbeat loop; no queue is consumed and no media is touched (D6).
W5 (``wp7-outbox-pushsender``): the outbox drain step, through
``cotraining.app.outbox.OutboxDrainer`` (retries with backoff, gives up at the limit). It runs
only when a ``PushSender`` is injected; none exists before the WP4 gate (D6, W5 decision 7).
W6 (``wp3-planning-api``): the planning steps, through
``cotraining.app.planning.tick.PlanningTick``: each beat auto-plans the members who did not plan
a due week, then locks the due weeks, and enqueues ``plan_locked`` in the lock's transaction.
They run only when the tick has a database (``COTRAINING_DATABASE_URL``, as ``ct_jobs``):
``composition.build_planning_tick``.
W7 (``wp5-manual-checkin-api``): the check-in steps, through
``cotraining.app.checkin.tick.CheckInTick``: each beat auto-ends overdue live sessions, expires
disputes and misses unstarted sessions at their day end, auto-approves submitted sessions whose
verify window has closed and closes the ended weeks with the streak and forfeit entries. They run
only with a database too: ``composition.build_checkin_tick``.

Each beat runs auto-plan, lock, the check-in steps and drain (each when present), then writes the
heartbeat. With no drainer, planner or check-in the tick is the W0 idle heartbeat and needs no
database secret.
It logs only counts and an exception's class name, never a name, a token or a body.
Run: ``python -m cotraining.jobs.tick``.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from pathlib import Path

from cotraining.app.checkin.tick import CheckInTick
from cotraining.app.outbox import OutboxDrainer
from cotraining.app.planning.tick import PlanningTick
from cotraining.composition import build_checkin_tick, build_outbox_drainer, build_planning_tick
from cotraining.jobs.heartbeat import StopOnSignal, heartbeat_path, run_job, write_heartbeat
from cotraining.settings import DEFAULTS, Settings

DRAIN_OFF = "tick: outbox drain off: no push sender before the WP4 gate (D6)"
PLANNING_OFF = "tick: planning steps off: no database configured"


def _log(message: str) -> None:
    print(message, flush=True)


async def _plan(planner: PlanningTick, log: Callable[[str], None]) -> None:
    """Auto-plan, then lock; a failed step is logged by class name and the other still runs."""
    counts: dict[str, int] = {}
    failed = False
    for name, step in (("auto_planned", planner.auto_plan_due), ("locked", planner.lock_due)):
        try:
            counts[name] = await step()
        except Exception as exc:  # the tick outlives a failed step; the next beat retries it
            log(f"tick: planning failed: {type(exc).__name__}")
            failed = True
    if not failed:
        log(f"tick: planning auto_planned={counts['auto_planned']} locked={counts['locked']}")


async def _check_in(checkin: CheckInTick, log: Callable[[str], None]) -> None:
    """The five check-in steps in order; a failed step is logged by class name, the rest run."""
    counts: dict[str, int] = {}
    failed = False
    steps = (
        ("ended", checkin.end_overdue),
        ("expired", checkin.expire_disputes),
        ("missed", checkin.mark_missed),
        ("approved", checkin.auto_approve),
        ("closed", checkin.close_weeks),
    )
    for name, step in steps:
        try:
            counts[name] = await step()
        except Exception as exc:  # the tick outlives a failed step; the next beat retries it
            log(f"tick: check-in failed: {type(exc).__name__}")
            failed = True
    if not failed:
        log("tick: check-in " + " ".join(f"{name}={counts[name]}" for name, _ in steps))


async def _drain(drainer: OutboxDrainer, log: Callable[[str], None]) -> None:
    try:
        report = await drainer.drain_once()
    except Exception as exc:  # the tick outlives a failed drain; the rows stay due
        log(f"tick: outbox drain failed: {type(exc).__name__}")
    else:
        log(
            f"tick: outbox sent={report.sent} retried={report.retried} "
            f"given_up={report.given_up} held={report.held}"
        )


async def beat_loop(
    settings: Settings,
    path: Path,
    *,
    drainer: OutboxDrainer | None = None,
    planner: PlanningTick | None = None,
    checkin: CheckInTick | None = None,
    stop: Callable[[], bool],
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    wall: Callable[[], float] = time.time,
    log: Callable[[str], None] = _log,
) -> int:
    """Plan, drain, heartbeat, sleep ``job_heartbeat_seconds``, until ``stop()``; return beats.

    A failed step is logged by its exception's class name and the loop goes on: a week not
    locked and a row not sent stay due, and the next beat retries them.
    """
    beats = 0
    while not stop():
        if planner is not None:
            await _plan(planner, log)
        if checkin is not None:
            await _check_in(checkin, log)
        if drainer is not None:
            await _drain(drainer, log)
        write_heartbeat(path, wall())
        beats += 1
        await sleep(settings.job_heartbeat_seconds)
    return beats


def run_tick(
    settings: Settings,
    drainer: OutboxDrainer | None,
    planner: PlanningTick | None,
    *,
    checkin: CheckInTick | None = None,
    log: Callable[[str], None] = _log,
) -> int:
    """The tick body: the beat loop when there is a drainer, a planner or a check-in, else the
    W0 idle heartbeat."""
    if drainer is None:
        log(DRAIN_OFF)
    if planner is None:
        log(PLANNING_OFF)
    if drainer is None and planner is None and checkin is None:
        return run_job("tick", settings)
    stop = StopOnSignal()
    asyncio.run(
        beat_loop(
            settings,
            heartbeat_path(),
            drainer=drainer,
            planner=planner,
            checkin=checkin,
            stop=stop,
            log=log,
        )
    )
    log("tick stopped")
    return 0


def main() -> int:
    return run_tick(
        DEFAULTS,
        build_outbox_drainer(None),
        build_planning_tick(DEFAULTS),
        checkin=build_checkin_tick(DEFAULTS),
    )


if __name__ == "__main__":
    raise SystemExit(main())
