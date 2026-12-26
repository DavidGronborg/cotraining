"""The tick job's outbox drain step (W5): off without a push sender, a drain loop with one."""

from __future__ import annotations

import dataclasses
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest

from cotraining import composition
from cotraining.app.outbox import DrainReport, OutboxDrainer
from cotraining.app.ports import OutboxMessage
from cotraining.jobs import tick
from cotraining.settings import DEFAULTS, Settings
from tests.fakes import (
    FixedClock,
    InMemoryOutboxDrainUnit,
    InMemoryOutboxStore,
    RecordingPushSender,
)

AT = datetime(2026, 12, 26, 10, 0, tzinfo=UTC)


class _Stop:
    def __init__(self, after: int) -> None:
        self.calls = 0
        self.after = after

    def __call__(self) -> bool:
        self.calls += 1
        return self.calls > self.after


async def _no_sleep(_: float) -> None:
    return None


class _FlakyDrainer:
    """Counts drains; the second one raises."""

    def __init__(self) -> None:
        self.drains = 0

    async def drain_once(self) -> DrainReport:
        self.drains += 1
        if self.drains == 2:
            raise RuntimeError("synthetic drain failure: push-synthetic-1")
        return DrainReport(sent=1)


def test_without_a_drainer_the_tick_is_the_idle_heartbeat(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[tuple[str, Settings]] = []

    def fake_run_job(name: str, settings: Settings) -> int:
        calls.append((name, settings))
        return 0

    monkeypatch.setattr(tick, "run_job", fake_run_job)
    lines: list[str] = []
    assert tick.run_tick(DEFAULTS, None, log=lines.append) == 0
    assert calls == [("tick", DEFAULTS)]
    assert lines == [tick.DRAIN_OFF]


def test_main_wires_no_drainer(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[object] = []

    def fake_run_tick(settings: Settings, drainer: OutboxDrainer | None) -> int:
        seen.append(drainer)
        return 0

    monkeypatch.setattr(tick, "run_tick", fake_run_tick)
    assert tick.main() == 0
    assert seen == [None]


async def test_the_loop_drains_and_beats_and_outlives_a_failed_drain(tmp_path: Path) -> None:
    drainer = _FlakyDrainer()
    lines: list[str] = []
    path = tmp_path / "heartbeat"
    beats = await tick.drain_loop(
        drainer,  # type: ignore[arg-type]
        DEFAULTS,
        path,
        stop=_Stop(after=3),
        sleep=_no_sleep,
        wall=lambda: 1234.5,
        log=lines.append,
    )
    assert beats == 3
    assert drainer.drains == 3
    assert path.read_text(encoding="utf-8") == "1234.5"
    assert lines[1] == "tick: outbox drain failed: RuntimeError"
    assert all("push-synthetic" not in line for line in lines)
    assert lines[0] == "tick: outbox sent=1 retried=0 given_up=0 held=0"


async def test_the_loop_sends_through_a_real_drainer(tmp_path: Path) -> None:
    store = InMemoryOutboxStore()
    user = uuid.UUID(int=1)
    store.devices[user] = ["push-synthetic-1"]
    await store.insert(
        OutboxMessage(
            id=uuid.UUID(int=2),
            user_id=user,
            kind="proof_approved",
            payload={"body": "synthetic body", "tz": "Europe/Copenhagen", "quiet": "hold"},
            send_after=AT,
            dedupe_key=f"proof_approved:{uuid.UUID(int=3)}:{user}",
            created_at=AT,
        )
    )
    sender = RecordingPushSender()
    drainer = OutboxDrainer(
        lambda: InMemoryOutboxDrainUnit(store), sender, FixedClock(AT), DEFAULTS
    )
    lines: list[str] = []
    await tick.drain_loop(
        drainer, DEFAULTS, tmp_path / "hb", stop=_Stop(after=2), sleep=_no_sleep, log=lines.append
    )
    assert len(sender.sent) == 1
    assert lines == [
        "tick: outbox sent=1 retried=0 given_up=0 held=0",
        "tick: outbox sent=0 retried=0 given_up=0 held=0",
    ]


def test_no_sender_builds_no_drainer_and_reads_no_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("COTRAINING_DATABASE_URL", raising=False)

    def refuse() -> object:
        raise AssertionError("no engine may be created without a push sender")

    monkeypatch.setattr(composition, "create_engine_from_env", refuse)
    assert composition.build_outbox_drainer(None) is None


def test_with_a_drainer_run_tick_runs_the_drain_loop(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def refuse(name: str, settings: Settings) -> int:
        raise AssertionError("the idle heartbeat must not run when there is a drainer")

    path = tmp_path / "heartbeat"
    monkeypatch.setattr(tick, "run_job", refuse)
    monkeypatch.setattr(tick, "heartbeat_path", lambda: path)
    monkeypatch.setattr(tick, "StopOnSignal", lambda: _Stop(after=2))
    drainer = _FlakyDrainer()
    lines: list[str] = []
    settings = dataclasses.replace(DEFAULTS, job_heartbeat_seconds=0)

    assert tick.run_tick(settings, drainer, log=lines.append) == 0  # type: ignore[arg-type]

    assert drainer.drains == 2
    assert path.exists()
    assert lines == [
        "tick: outbox sent=1 retried=0 given_up=0 held=0",
        "tick: outbox drain failed: RuntimeError",
        "tick stopped",
    ]
