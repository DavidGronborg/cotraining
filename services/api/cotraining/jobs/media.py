"""The media job: processes chat snaps and backstops live snaps (ADR-03).

W0: an idle heartbeat loop; no queue is consumed and no media is touched (D6).
Run: ``python -m cotraining.jobs.media``.
"""

from __future__ import annotations

from cotraining.jobs.heartbeat import run_job
from cotraining.settings import DEFAULTS


def main() -> int:
    return run_job("media", DEFAULTS)


if __name__ == "__main__":
    raise SystemExit(main())
