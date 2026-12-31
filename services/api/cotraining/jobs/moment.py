"""The moment job: fires each drawn moment (ADR-01 as amended by W15b, wp4-moment-job).

W0: an idle heartbeat loop; no queue is consumed and no media is touched (D6).
W15b: hosted, an execution is started by the tick's doorbell message on ``moment-fires``
(``cotraining.app.moment.wake``); it runs one ``composition.build_moment_pass()`` pass: it reads
the moments due inside the horizon as ``ct_jobs``, fires each at its ``fire_at`` with the snap-now
push through the outbox, waits the ack and the window, records a missed window, and ends.
W15f: the pass re-reads the due window every ``moment_reread_seconds`` until its deadline
(``replicaTimeout`` less ``moment_pass_margin_seconds``) and takes on each new moment, rings the
doorbell once at its end when a moment it did not take is still due (the relay), and with
nothing to run ends after ``moment_wake_ttl_seconds`` (the linger). Without
``COTRAINING_DATABASE_URL`` (compose) it stays the W0 idle heartbeat, which compose's healthcheck
reads. It logs only counts, a lateness in milliseconds and an exception's class name, never a
name, a token, a body, an id or ``fire_at`` (THREAT-MODEL T7).
Run: ``python -m cotraining.jobs.moment``.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable

from cotraining.app.moment.service import MomentPass
from cotraining.composition import build_moment_pass
from cotraining.jobs.heartbeat import heartbeat_path, run_job, write_heartbeat
from cotraining.settings import DEFAULTS, Settings

MOMENT_OFF = "moment: off: no database configured"


def _log(message: str) -> None:
    print(message, flush=True)


def run_moment(
    settings: Settings,
    moment_pass: MomentPass | None,
    *,
    log: Callable[[str], None] = _log,
    idle: Callable[[str, Settings], int] = run_job,
    wall: Callable[[], float] = time.time,
) -> int:
    """One pass when the job has a database, then the execution ends; else the idle heartbeat."""
    if moment_pass is None:
        log(MOMENT_OFF)
        return idle("moment", settings)
    write_heartbeat(heartbeat_path(), wall())
    try:
        report = asyncio.run(moment_pass.run_once())
    except Exception as exc:  # last-resort guard: run_once catches read failures itself
        log(f"moment: pass failed: {type(exc).__name__}")
        return 1
    log(report.line())
    return 0


def main() -> int:
    return run_moment(DEFAULTS, build_moment_pass(DEFAULTS))


if __name__ == "__main__":
    raise SystemExit(main())
