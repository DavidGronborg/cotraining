"""The moment job's shell (W15b, wp4-moment-job): one pass with a database, else idle (W0)."""

from __future__ import annotations

from pathlib import Path

import pytest

from cotraining.app.moment.service import PassReport
from cotraining.jobs import moment
from cotraining.jobs.heartbeat import HEARTBEAT_ENV
from cotraining.settings import DEFAULTS, Settings


class OnePass:
    def __init__(self, report: PassReport | Exception) -> None:
        self.report = report
        self.runs = 0

    async def run_once(self) -> PassReport:
        self.runs += 1
        if isinstance(self.report, Exception):
            raise self.report
        return self.report


def test_without_a_database_the_job_is_the_idle_heartbeat() -> None:
    logs: list[str] = []
    idle: list[str] = []

    def fake_idle(name: str, settings: Settings) -> int:
        idle.append(name)
        return 0

    assert moment.run_moment(DEFAULTS, None, log=logs.append, idle=fake_idle) == 0
    assert idle == ["moment"]
    assert logs == [moment.MOMENT_OFF]


def test_with_a_pass_the_job_runs_it_once_writes_a_heartbeat_and_ends(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    beat = tmp_path / "heartbeat"
    monkeypatch.setenv(HEARTBEAT_ENV, str(beat))
    logs: list[str] = []
    one = OnePass(PassReport(due=2, triggered=2, missed=1))

    def never_idle(name: str, settings: Settings) -> int:
        raise AssertionError("a configured job never idles")

    code = moment.run_moment(DEFAULTS, one, log=logs.append, idle=never_idle, wall=lambda: 7.0)  # type: ignore[arg-type]

    assert (code, one.runs) == (0, 1)
    assert beat.read_text(encoding="utf-8") == "7.0"
    assert logs == [
        "moment: pass due=2 triggered=2 missed=1 lost=0 skipped_ended=0 cut=0 relayed=0"
    ]


def test_a_failed_pass_is_named_by_class_and_exits_non_zero(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv(HEARTBEAT_ENV, str(tmp_path / "heartbeat"))
    logs: list[str] = []
    one = OnePass(ConnectionError("synthetic database outage at host-synthetic"))
    assert moment.run_moment(DEFAULTS, one, log=logs.append) == 1  # type: ignore[arg-type]
    assert logs == ["moment: pass failed: ConnectionError"]
