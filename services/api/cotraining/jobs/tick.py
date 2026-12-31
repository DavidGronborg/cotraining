"""The tick job: cron every 5 minutes in the hosted environment (ARCHITECTURE 2.3).

W0: an idle heartbeat loop; no queue is consumed and no media is touched (D6).
W5 (``wp7-outbox-pushsender``): the outbox drain step, through
``cotraining.app.outbox.OutboxDrainer`` (retries with backoff, gives up at the limit). It runs
only when a ``PushSender`` is injected: since W14c (``wp7-expo-push-sender``, cotraining-D12)
``main`` injects ``composition.build_push_sender()``, the Expo sender, which is ``None`` unless
``COTRAINING_PUSH_SENDER`` is ``expo``; with it each beat ends with the receipt check.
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
W10 (``wp9-erasure-export-retention``): the retention steps, through
``cotraining.app.retention.tick.RetentionTick`` (expired refresh families, magic links, stale
invites, delivered outbox rows, expired export files; held rows are kept), with a database
(``composition.build_retention_tick``, as ``ct_jobs``); and the erasure step, through
``cotraining.app.erasure.tick.ErasureTick``, which completes requested account deletions as
``ct_erasure`` and runs only with ``COTRAINING_DATABASE_URL_ERASURE``
(``composition.build_erasure_tick``; hosted, none is wired yet).

W12a (``wp5-miss-rescue-weekclose``): the completion step, through
``cotraining.app.pact.commands.PactService.complete_ended``: each beat, after week close, it
completes every active pact at or past its ``ends_at`` whose weeks have all closed, so the last
week keeps its streak and forfeit entries. It runs with a database as ``ct_jobs``
(``composition.build_pact_tick``) and needs revision 0012's grants. A check-in candidate or a pact
whose command raised is skipped and named by class in ``failures=``.
W12a (``wp7-triggers-nudges``): the reminder step, through
``cotraining.app.notify.tick.NotifyTick``: each beat, after completion, enqueues the scheduled
reminders whose due instant has come (plan not set, slot starting, partner due, slot overdue, day
ending, verification pending, rescue expiring, week closed) into the outbox, with a database
(``composition.build_notify_tick``, as ``ct_jobs``); the drain sends them when it has a sender.
A reminder candidate
whose command raised is skipped and named by class in ``failures=``; a failed reminder step is
logged by its name and class.

W15b (``wp4-moment-job``): the moment wake, through ``cotraining.app.moment.wake.MomentWakeStep``,
first in each beat: when a drawn moment is due within ``moment_horizon_seconds`` it puts one
doorbell message (no moment id, no time) on ``moment-fires``, at most once per
``moment_wake_interval_seconds``, and the execution that starts times the moments itself
(ADR-01 as amended). It runs with a database and the queue variables
(``composition.build_moment_wake``); a failed put is logged by class and retried next beat.

Each beat runs the moment wake, auto-plan, lock, the check-in steps, completion, the reminders,
retention, erasure, drain and the push receipt check (each when present), then writes the
heartbeat. With none of
them the tick is the W0 idle heartbeat and needs no database secret.
It logs only counts and an exception's class name, never a name, a token or a body.
Run: ``python -m cotraining.jobs.tick``.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from pathlib import Path

from cotraining.app.checkin.tick import CheckInTick
from cotraining.app.erasure.tick import ErasureTick
from cotraining.app.moment.wake import WOKEN, MomentWakeStep
from cotraining.app.notify.tick import NotifyTick
from cotraining.app.outbox import OutboxDrainer
from cotraining.app.pact.commands import PactService
from cotraining.app.planning.tick import PlanningTick
from cotraining.app.ports import PushReceiptCheck
from cotraining.app.retention.tick import RetentionTick
from cotraining.composition import (
    build_checkin_tick,
    build_erasure_tick,
    build_moment_wake,
    build_notify_tick,
    build_outbox_drainer,
    build_pact_tick,
    build_planning_tick,
    build_push_sender,
    build_retention_tick,
)
from cotraining.jobs.heartbeat import StopOnSignal, heartbeat_path, run_job, write_heartbeat
from cotraining.settings import DEFAULTS, Settings

DRAIN_OFF = "tick: outbox drain off: no push sender (COTRAINING_PUSH_SENDER is not expo)"
PLANNING_OFF = "tick: planning steps off: no database configured"
RETENTION_OFF = "tick: retention steps off: no database configured"
ERASURE_OFF = "tick: erasure step off: no erasure database login configured"
WAKE_OFF = "tick: moment wake off: no database or queue identity configured"


def _log(message: str) -> None:
    print(message, flush=True)


async def _wake(wake: MomentWakeStep, log: Callable[[str], None]) -> None:
    """Ring the moment job when a moment is due (W15b); logged only when it rang or failed."""
    try:
        outcome = await wake.beat()
    except Exception as exc:  # the tick outlives a failed put; the next beat rings again
        log(f"tick: moment wake failed: {type(exc).__name__}")
    else:
        if outcome == WOKEN:
            log("tick: moment wake woken")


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
    failures = checkin.take_failures()  # drained on every path: nothing carries into the next beat
    if not failed:
        line = "tick: check-in " + " ".join(f"{name}={counts[name]}" for name, _ in steps)
        if failures:  # candidates whose command raised, skipped (class names only, W12a)
            line += " failures=" + ",".join(failures)
        log(line)


async def _complete(pacts: PactService, log: Callable[[str], None]) -> None:
    """Complete the ended pacts whose weeks have all closed (W12a); runs after week close."""
    try:
        report = await pacts.complete_ended()
    except Exception as exc:  # the tick outlives a failed step; the pacts stay due
        log(f"tick: pacts failed: {type(exc).__name__}")
    else:
        line = f"tick: pacts completed={report.done}"
        if report.failures:  # pacts whose command raised, skipped (class names only)
            line += " failures=" + ",".join(report.failures)
        log(line)


async def _notify(notify: NotifyTick, log: Callable[[str], None]) -> None:
    """The reminder steps in order; a failed step is logged by its name and class, the rest run,
    and the counts line still names every step that ran (round 2, F-m1)."""
    counts: dict[str, int] = {}
    for name, step in notify.steps():
        try:
            counts[name] = await step()
        except Exception as exc:  # the tick outlives a failed step; the next beat retries it
            log(f"tick: reminders {name} failed: {type(exc).__name__}")
    failures = notify.take_failures()  # drained on every path: nothing carries into the next beat
    parts = [f"{name}={n}" for name, n in counts.items()]
    if failures:  # candidates whose command raised, skipped (class names only, W12a)
        parts.append("failures=" + ",".join(failures))
    if parts:
        log("tick: reminders " + " ".join(parts))


async def _retain(retention: RetentionTick, log: Callable[[str], None]) -> None:
    try:
        counts = await retention.run_once()
    except Exception as exc:  # the tick outlives a failed step; the rows stay due
        log(f"tick: retention failed: {type(exc).__name__}")
    else:
        pruned = " ".join(f"{kind}={n}" for kind, n in counts.pruned.items())
        line = f"tick: retention {pruned} held={counts.held} assets={counts.assets}"
        if counts.export_errors:  # exception classes only, never a message
            line += " export_errors=" + ",".join(counts.export_errors)
        log(line)


async def _erase(erasure: ErasureTick, log: Callable[[str], None]) -> None:
    try:
        counts = await erasure.complete_due()
    except Exception as exc:  # the tick outlives a failed step; the request stays pending
        log(f"tick: erasure failed: {type(exc).__name__}")
    else:
        line = (
            f"tick: erasure done={counts.done} held={counts.held} blocked={counts.blocked} "
            f"exports_kept={counts.exports_kept}"
        )
        if counts.overdue:  # blocked past due_at: the 30 days are missed (F-m2)
            line += f" overdue={counts.overdue}"
        if counts.export_errors:  # exception classes only, never a message
            line += " export_errors=" + ",".join(counts.export_errors)
        if counts.failures:  # requests whose completion failed, moved to the back (F-M1)
            line += " failures=" + ",".join(counts.failures)
        log(line)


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


async def _check_receipts(receipts: PushReceiptCheck, log: Callable[[str], None]) -> None:
    try:
        report = await receipts.check_receipts()
    except Exception as exc:  # the tick outlives a failed check; the ids stay for the next one
        log(f"tick: push receipt check failed: {type(exc).__name__}")
    else:
        log(
            f"tick: push receipts ok={report.ok} unregistered={report.unregistered} "
            f"failed={report.failed} pending={report.pending}"
        )


async def beat_loop(
    settings: Settings,
    path: Path,
    *,
    drainer: OutboxDrainer | None = None,
    planner: PlanningTick | None = None,
    checkin: CheckInTick | None = None,
    pacts: PactService | None = None,
    notify: NotifyTick | None = None,
    retention: RetentionTick | None = None,
    erasure: ErasureTick | None = None,
    receipts: PushReceiptCheck | None = None,
    wake: MomentWakeStep | None = None,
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
        if wake is not None:
            await _wake(wake, log)
        if planner is not None:
            await _plan(planner, log)
        if checkin is not None:
            await _check_in(checkin, log)
        if pacts is not None:
            await _complete(pacts, log)
        if notify is not None:
            await _notify(notify, log)
        if retention is not None:
            await _retain(retention, log)
        if erasure is not None:
            await _erase(erasure, log)
        if drainer is not None:
            await _drain(drainer, log)
        if receipts is not None:
            await _check_receipts(receipts, log)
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
    pacts: PactService | None = None,
    notify: NotifyTick | None = None,
    retention: RetentionTick | None = None,
    erasure: ErasureTick | None = None,
    receipts: PushReceiptCheck | None = None,
    wake: MomentWakeStep | None = None,
    log: Callable[[str], None] = _log,
) -> int:
    """The tick body: the beat loop when any step is present, else the W0 idle heartbeat.

    ``receipts`` is not a step on its own: with no drainer there is nothing to check."""
    if drainer is None:
        log(DRAIN_OFF)
    if planner is None:
        log(PLANNING_OFF)
    if retention is None:
        log(RETENTION_OFF)
    if erasure is None:
        log(ERASURE_OFF)
    if wake is None:
        log(WAKE_OFF)
    steps = (drainer, planner, checkin, pacts, notify, retention, erasure, wake)
    if all(step is None for step in steps):
        return run_job("tick", settings)
    stop = StopOnSignal()
    asyncio.run(
        beat_loop(
            settings,
            heartbeat_path(),
            drainer=drainer,
            planner=planner,
            checkin=checkin,
            pacts=pacts,
            notify=notify,
            retention=retention,
            erasure=erasure,
            receipts=receipts,
            wake=wake,
            stop=stop,
            log=log,
        )
    )
    log("tick stopped")
    return 0


def main() -> int:
    sender = build_push_sender(DEFAULTS)  # None unless COTRAINING_PUSH_SENDER is expo (W14c)
    return run_tick(
        DEFAULTS,
        build_outbox_drainer(sender),
        build_planning_tick(DEFAULTS),
        checkin=build_checkin_tick(DEFAULTS),
        pacts=build_pact_tick(DEFAULTS),
        notify=build_notify_tick(DEFAULTS),
        retention=build_retention_tick(DEFAULTS),
        erasure=build_erasure_tick(DEFAULTS),
        receipts=sender,
        wake=build_moment_wake(DEFAULTS),
    )


if __name__ == "__main__":
    raise SystemExit(main())
