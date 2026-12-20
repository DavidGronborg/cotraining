"""The tick job: cron every 5 minutes in the hosted environment (ARCHITECTURE 2.3).

W0: an idle heartbeat loop; no queue is consumed and no media is touched (D6).
Run: ``python -m cotraining.jobs.tick``.
"""

from __future__ import annotations

from cotraining.jobs.heartbeat import run_job
from cotraining.settings import DEFAULTS


def main() -> int:
    return run_job("tick", DEFAULTS)


if __name__ == "__main__":
    raise SystemExit(main())
