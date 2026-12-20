"""The idle workers' heartbeat and its freshness check (W0: no queue is consumed)."""

from __future__ import annotations

from pathlib import Path

from cotraining.jobs.heartbeat import is_fresh, main, run_idle, write_heartbeat
from cotraining.settings import Settings

T0 = 1_800_000_000.0  # a synthetic epoch second


def test_run_idle_beats_until_stopped(tmp_path: Path) -> None:
    path = tmp_path / "hb"
    sleeps: list[float] = []
    walls = iter([T0, T0 + 5, T0 + 10, T0 + 15])
    logs: list[str] = []

    def sleep(seconds: float) -> None:
        sleeps.append(seconds)

    beats = run_idle(
        "tick",
        Settings(job_heartbeat_seconds=7),
        path,
        sleep=sleep,
        stop=lambda: len(sleeps) >= 3,
        wall=lambda: next(walls),
        log=logs.append,
    )
    assert beats == 3
    assert sleeps == [7, 7, 7]
    assert float(path.read_text(encoding="utf-8")) == T0 + 10
    assert logs == ["tick idle: no queue consumed in W0"]


def test_is_fresh(tmp_path: Path) -> None:
    path = tmp_path / "hb"
    assert not is_fresh(path, max_age_seconds=30, now=T0)  # missing
    write_heartbeat(path, T0)
    assert is_fresh(path, max_age_seconds=30, now=T0 + 29)
    assert not is_fresh(path, max_age_seconds=30, now=T0 + 31)
    path.write_text("not a number", encoding="utf-8")
    assert not is_fresh(path, max_age_seconds=30, now=T0)


def test_check_cli(tmp_path: Path) -> None:
    path = tmp_path / "hb"
    assert main(["--check", "--path", str(path), "--max-age", "30"]) == 1
    write_heartbeat(path, 0.0)  # epoch zero: long stale
    assert main(["--check", "--path", str(path), "--max-age", "30"]) == 1


def test_check_cli_fresh(tmp_path: Path) -> None:
    import time

    path = tmp_path / "hb"
    write_heartbeat(path, time.time())
    assert main(["--check", "--path", str(path), "--max-age", "30"]) == 0
