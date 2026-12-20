"""The moment job: fires each drawn moment (ADR-01).

W0: an idle heartbeat loop; no queue is consumed and no media is touched (D6).
Run: ``python -m cotraining.jobs.moment``.
"""

from __future__ import annotations

from cotraining.jobs.heartbeat import run_job
from cotraining.settings import DEFAULTS


def main() -> int:
    return run_job("moment", DEFAULTS)


if __name__ == "__main__":
    raise SystemExit(main())
