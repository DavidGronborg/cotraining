"""The idle loop of a W0 worker and the freshness check its container healthcheck runs.

``python -m cotraining.jobs.heartbeat --check --path <file> --max-age <seconds>`` exits 0 when
the heartbeat file is fresh and 1 when it is stale, missing or unreadable.
"""

from __future__ import annotations

import argparse
import os
import signal
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from types import FrameType

from cotraining.settings import Settings

HEARTBEAT_ENV = "COTRAINING_HEARTBEAT_FILE"
DEFAULT_HEARTBEAT_FILE = "/tmp/heartbeat"  # noqa: S108 - container-local file, read by its own healthcheck


def heartbeat_path() -> Path:
    return Path(os.environ.get(HEARTBEAT_ENV, DEFAULT_HEARTBEAT_FILE))


def write_heartbeat(path: Path, at: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(repr(at), encoding="utf-8")
    tmp.replace(path)


def is_fresh(path: Path, *, max_age_seconds: float, now: float) -> bool:
    try:
        at = float(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return False
    return now - at <= max_age_seconds


def _log(message: str) -> None:
    print(message, flush=True)


def run_idle(
    name: str,
    settings: Settings,
    path: Path,
    *,
    sleep: Callable[[float], None] = time.sleep,
    stop: Callable[[], bool] = lambda: False,
    wall: Callable[[], float] = time.time,
    log: Callable[[str], None] = _log,
) -> int:
    """Write a heartbeat every ``job_heartbeat_seconds`` until ``stop()``; return the beat count."""
    log(f"{name} idle: no queue consumed in W0")
    beats = 0
    while not stop():
        write_heartbeat(path, wall())
        beats += 1
        sleep(settings.job_heartbeat_seconds)
    return beats


class _StopOnSignal:
    """Set on SIGTERM or SIGINT so the loop ends cleanly."""

    def __init__(self) -> None:
        self.stopped = False
        signal.signal(signal.SIGTERM, self._handle)
        signal.signal(signal.SIGINT, self._handle)

    def _handle(self, signum: int, frame: FrameType | None) -> None:
        self.stopped = True

    def __call__(self) -> bool:
        return self.stopped


def run_job(name: str, settings: Settings) -> int:
    """The body of a W0 job entrypoint."""
    stop = _StopOnSignal()
    run_idle(name, settings, heartbeat_path(), stop=stop)
    _log(f"{name} stopped")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m cotraining.jobs.heartbeat")
    parser.add_argument("--check", action="store_true", required=True)
    parser.add_argument("--path", type=Path, default=None)
    parser.add_argument("--max-age", type=float, required=True)
    args = parser.parse_args(argv)
    path: Path = args.path or heartbeat_path()
    fresh = is_fresh(path, max_age_seconds=args.max_age, now=time.time())
    return 0 if fresh else 1


if __name__ == "__main__":
    sys.exit(main())
