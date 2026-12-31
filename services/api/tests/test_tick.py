"""The tick job (W5, W6, W7): the outbox drain step, off without a push sender, and the planning
steps (auto-plan, then plan-lock) and the check-in steps (auto-end, expire-dispute, mark-missed,
auto-approve, week close), off without a database; the retention steps, off without a database,
and the erasure step, off without the erasure login (W10); the completion step after the
check-in steps, off without a database (W12a); the idle heartbeat with none of them.
"""

from __future__ import annotations

import dataclasses
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest

from cotraining import composition
from cotraining.adapters.push.expo import ExpoPushSender
from cotraining.app.checkin.tick import CheckInTick
from cotraining.app.erasure.model import ErasureCounts
from cotraining.app.erasure.tick import ErasureTick
from cotraining.app.moment.wake import NONE_DUE, WOKEN, MomentWakeStep
from cotraining.app.notify.tick import NotifyTick
from cotraining.app.outbox import DrainReport, OutboxDrainer
from cotraining.app.pact.commands import PactService
from cotraining.app.pact.model import DueReport
from cotraining.app.planning.tick import PlanningTick
from cotraining.app.ports import OutboxMessage, PushReceiptCheck, PushReceiptReport
from cotraining.app.retention.tick import RetentionCounts, RetentionTick
from cotraining.jobs import tick
from cotraining.settings import DEFAULTS, Settings
from tests.fakes import (
    FakeUnitOfWork,
    FixedClock,
    InMemoryOutboxDrainUnit,
    InMemoryOutboxStore,
    RecordingPushSender,
    SequentialIds,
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
    assert tick.run_tick(DEFAULTS, None, None, log=lines.append) == 0
    assert calls == [("tick", DEFAULTS)]
    assert lines == [
        tick.DRAIN_OFF,
        tick.PLANNING_OFF,
        tick.RETENTION_OFF,
        tick.ERASURE_OFF,
        tick.WAKE_OFF,
    ]


def test_main_wires_no_drainer_and_no_planner_without_a_database(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("COTRAINING_DATABASE_URL", raising=False)
    monkeypatch.delenv("COTRAINING_DATABASE_URL_ERASURE", raising=False)
    monkeypatch.delenv("COTRAINING_PUSH_SENDER", raising=False)
    seen: list[object] = []

    def fake_run_tick(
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
    ) -> int:
        seen.append((drainer, planner, checkin, pacts, notify, retention, erasure, receipts, wake))
        return 0

    monkeypatch.setattr(tick, "run_tick", fake_run_tick)
    assert tick.main() == 0
    assert seen == [(None, None, None, None, None, None, None, None, None)]


class _RecordingReceipts:
    """A ``PushReceiptCheck`` that counts checks; one of them raises when told to."""

    def __init__(self, fail_on: int = 0) -> None:
        self.checks = 0
        self.fail_on = fail_on

    async def check_receipts(self) -> PushReceiptReport:
        self.checks += 1
        if self.checks == self.fail_on:
            raise RuntimeError("synthetic receipt failure: ExponentPushToken[synthetic-device-1]")
        return PushReceiptReport(ok=1, pending=2)


async def test_each_beat_checks_receipts_after_the_drain(tmp_path: Path) -> None:
    drainer = _FlakyDrainer()
    receipts = _RecordingReceipts()
    lines: list[str] = []
    await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        drainer=drainer,  # type: ignore[arg-type]
        receipts=receipts,
        stop=_Stop(after=1),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert receipts.checks == 1
    assert lines == [
        "tick: outbox sent=1 retried=0 given_up=0 held=0",
        "tick: push receipts ok=1 unregistered=0 failed=0 pending=2",
    ]


async def test_a_failed_receipt_check_is_logged_by_class_only(tmp_path: Path) -> None:
    receipts = _RecordingReceipts(fail_on=1)
    lines: list[str] = []
    beats = await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        drainer=_FlakyDrainer(),  # type: ignore[arg-type]
        receipts=receipts,
        stop=_Stop(after=2),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert beats == 2
    assert receipts.checks == 2
    assert "tick: push receipt check failed: RuntimeError" in lines
    assert all("synthetic-device" not in line for line in lines)


def _capture_main(monkeypatch: pytest.MonkeyPatch) -> list[tuple[object, object]]:
    """Run ``tick.main`` with ``run_tick`` stubbed; the (drainer, receipts) it was given."""
    seen: list[tuple[object, object]] = []

    def fake_run_tick(
        settings: Settings,
        drainer: OutboxDrainer | None,
        planner: PlanningTick | None,
        **steps: object,
    ) -> int:
        seen.append((drainer, steps.get("receipts")))
        return 0

    monkeypatch.setattr(tick, "run_tick", fake_run_tick)
    assert tick.main() == 0
    return seen


def test_main_wires_no_sender_without_the_switch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("COTRAINING_DATABASE_URL", raising=False)
    monkeypatch.delenv("COTRAINING_DATABASE_URL_ERASURE", raising=False)
    monkeypatch.delenv("COTRAINING_PUSH_SENDER", raising=False)
    given: list[object] = []
    real = composition.build_outbox_drainer

    def spy(sender: object, settings: Settings = DEFAULTS) -> OutboxDrainer | None:
        given.append(sender)
        return real(None, settings)

    monkeypatch.setattr(tick, "build_outbox_drainer", spy)
    assert _capture_main(monkeypatch) == [(None, None)]
    assert given == [None]


def test_main_wires_the_expo_sender_with_the_switch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("COTRAINING_DATABASE_URL", raising=False)
    monkeypatch.delenv("COTRAINING_DATABASE_URL_ERASURE", raising=False)
    monkeypatch.setenv("COTRAINING_PUSH_SENDER", "expo")
    monkeypatch.setattr(composition, "create_engine_from_env", lambda: object())
    seen = _capture_main(monkeypatch)
    assert len(seen) == 1
    drainer, receipts = seen[0]
    assert isinstance(drainer, OutboxDrainer)
    assert isinstance(receipts, ExpoPushSender)
    assert drainer._sender is receipts  # the one sender serves the drain and the receipts


async def test_the_loop_drains_and_beats_and_outlives_a_failed_drain(tmp_path: Path) -> None:
    drainer = _FlakyDrainer()
    lines: list[str] = []
    path = tmp_path / "heartbeat"
    beats = await tick.beat_loop(
        DEFAULTS,
        path,
        drainer=drainer,  # type: ignore[arg-type]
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
    await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        drainer=drainer,
        stop=_Stop(after=2),
        sleep=_no_sleep,
        log=lines.append,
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

    assert tick.run_tick(settings, drainer, None, log=lines.append) == 0  # type: ignore[arg-type]

    assert drainer.drains == 2
    assert path.exists()
    assert lines == [
        tick.PLANNING_OFF,
        tick.RETENTION_OFF,
        tick.ERASURE_OFF,
        tick.WAKE_OFF,
        "tick: outbox sent=1 retried=0 given_up=0 held=0",
        "tick: outbox drain failed: RuntimeError",
        "tick stopped",
    ]


class _Planner:
    """Records the order of its steps; ``fail`` names a step that raises."""

    def __init__(self, fail: str = "") -> None:
        self.calls: list[str] = []
        self.fail = fail

    async def auto_plan_due(self) -> int:
        self.calls.append("auto_plan")
        if self.fail == "auto_plan":
            raise RuntimeError("synthetic failure: user-synthetic-a")
        return 1

    async def lock_due(self) -> int:
        self.calls.append("lock")
        if self.fail == "lock":
            raise RuntimeError("synthetic failure: user-synthetic-a")
        return 2


async def test_with_only_a_planner_each_beat_auto_plans_then_locks(tmp_path: Path) -> None:
    planner = _Planner()
    lines: list[str] = []
    path = tmp_path / "heartbeat"
    beats = await tick.beat_loop(
        DEFAULTS,
        path,
        planner=planner,  # type: ignore[arg-type]
        stop=_Stop(after=2),
        sleep=_no_sleep,
        wall=lambda: 99.0,
        log=lines.append,
    )
    assert beats == 2
    assert planner.calls == ["auto_plan", "lock", "auto_plan", "lock"]
    assert lines == ["tick: planning auto_planned=1 locked=2"] * 2
    assert path.read_text(encoding="utf-8") == "99.0"


@pytest.mark.parametrize("step", ["auto_plan", "lock"])
async def test_a_failed_planning_step_is_logged_by_class_and_the_loop_goes_on(
    tmp_path: Path, step: str
) -> None:
    planner = _Planner(fail=step)
    drainer = _FlakyDrainer()
    lines: list[str] = []
    beats = await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        drainer=drainer,  # type: ignore[arg-type]
        planner=planner,  # type: ignore[arg-type]
        stop=_Stop(after=1),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert beats == 1
    assert planner.calls == ["auto_plan", "lock"]  # the other step still ran
    assert drainer.drains == 1  # and so did the drain
    assert lines[0] == "tick: planning failed: RuntimeError"
    assert all("user-synthetic" not in line for line in lines)


def test_with_a_planner_run_tick_runs_the_beat_loop(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def refuse(name: str, settings: Settings) -> int:
        raise AssertionError("the idle heartbeat must not run when there is a planner")

    monkeypatch.setattr(tick, "run_job", refuse)
    monkeypatch.setattr(tick, "heartbeat_path", lambda: tmp_path / "heartbeat")
    monkeypatch.setattr(tick, "StopOnSignal", lambda: _Stop(after=1))
    planner = _Planner()
    lines: list[str] = []
    settings = dataclasses.replace(DEFAULTS, job_heartbeat_seconds=0)
    assert tick.run_tick(settings, None, planner, log=lines.append) == 0  # type: ignore[arg-type]
    assert lines == [
        tick.DRAIN_OFF,
        tick.RETENTION_OFF,
        tick.ERASURE_OFF,
        tick.WAKE_OFF,
        "tick: planning auto_planned=1 locked=2",
        "tick stopped",
    ]


def test_no_database_builds_no_planner_and_creates_no_engine(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("COTRAINING_DATABASE_URL", raising=False)

    def refuse() -> object:
        raise AssertionError("no engine may be created without a database URL")

    monkeypatch.setattr(composition, "create_engine_from_env", refuse)
    assert composition.build_planning_tick(DEFAULTS) is None


def test_a_database_url_builds_a_planner_on_its_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("COTRAINING_DATABASE_URL", "postgresql+asyncpg://synthetic@127.0.0.1/x")
    made: list[object] = []

    def fake_engine() -> object:
        made.append(object())
        return made[-1]

    monkeypatch.setattr(composition, "create_engine_from_env", fake_engine)
    planner = composition.build_planning_tick(DEFAULTS)
    assert isinstance(planner, PlanningTick)
    assert len(made) == 1


class _CheckIn:
    """Records its five steps into a shared call list; ``fail`` names a step that raises."""

    STEPS = ("end", "expire", "missed", "approve", "close")

    def __init__(self, calls: list[str], fail: str = "", failures: tuple[str, ...] = ()) -> None:
        self.calls = calls
        self.fail = fail
        self.failures = list(failures)

    def take_failures(self) -> list[str]:
        failures, self.failures = self.failures, []
        return failures

    async def _step(self, name: str, count: int) -> int:
        self.calls.append(name)
        if self.fail == name:
            raise RuntimeError("synthetic failure: user-synthetic-a")
        return count

    async def end_overdue(self) -> int:
        return await self._step("end", 1)

    async def expire_disputes(self) -> int:
        return await self._step("expire", 2)

    async def mark_missed(self) -> int:
        return await self._step("missed", 3)

    async def auto_approve(self) -> int:
        return await self._step("approve", 4)

    async def close_weeks(self) -> int:
        return await self._step("close", 5)


class _OrderedPlanner(_Planner):
    def __init__(self, calls: list[str]) -> None:
        super().__init__()
        self.calls = calls


class _OrderedDrainer(_FlakyDrainer):
    def __init__(self, calls: list[str]) -> None:
        super().__init__()
        self.calls = calls

    async def drain_once(self) -> DrainReport:
        self.calls.append("drain")
        return DrainReport()


CHECKIN_LINE = "tick: check-in ended=1 expired=2 missed=3 approved=4 closed=5"


async def test_each_beat_runs_the_check_in_steps_after_planning_and_before_the_drain(
    tmp_path: Path,
) -> None:
    calls: list[str] = []
    lines: list[str] = []
    beats = await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        drainer=_OrderedDrainer(calls),  # type: ignore[arg-type]
        planner=_OrderedPlanner(calls),  # type: ignore[arg-type]
        checkin=_CheckIn(calls),  # type: ignore[arg-type]
        stop=_Stop(after=1),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert beats == 1
    assert calls == ["auto_plan", "lock", *_CheckIn.STEPS, "drain"]
    assert CHECKIN_LINE in lines


@pytest.mark.parametrize("step", _CheckIn.STEPS)
async def test_a_failed_check_in_step_is_logged_by_class_and_the_others_run(
    tmp_path: Path, step: str
) -> None:
    calls: list[str] = []
    lines: list[str] = []
    await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        checkin=_CheckIn(calls, fail=step),  # type: ignore[arg-type]
        stop=_Stop(after=1),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert calls == list(_CheckIn.STEPS)  # every other step still ran
    assert lines == ["tick: check-in failed: RuntimeError"]
    assert all("user-synthetic" not in line for line in lines)


def test_with_only_a_check_in_run_tick_runs_the_beat_loop(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def refuse(name: str, settings: Settings) -> int:
        raise AssertionError("the idle heartbeat must not run when there is a check-in")

    monkeypatch.setattr(tick, "run_job", refuse)
    monkeypatch.setattr(tick, "heartbeat_path", lambda: tmp_path / "heartbeat")
    monkeypatch.setattr(tick, "StopOnSignal", lambda: _Stop(after=1))
    lines: list[str] = []
    settings = dataclasses.replace(DEFAULTS, job_heartbeat_seconds=0)
    checkin = _CheckIn([])
    assert tick.run_tick(settings, None, None, checkin=checkin, log=lines.append) == 0  # type: ignore[arg-type]
    assert lines == [
        tick.DRAIN_OFF,
        tick.PLANNING_OFF,
        tick.RETENTION_OFF,
        tick.ERASURE_OFF,
        tick.WAKE_OFF,
        CHECKIN_LINE,
        "tick stopped",
    ]


def test_no_database_builds_no_check_in_and_creates_no_engine(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("COTRAINING_DATABASE_URL", raising=False)

    def refuse() -> object:
        raise AssertionError("no engine may be created without a database URL")

    monkeypatch.setattr(composition, "create_engine_from_env", refuse)
    assert composition.build_checkin_tick(DEFAULTS) is None


def test_a_database_url_builds_a_check_in_on_its_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("COTRAINING_DATABASE_URL", "postgresql+asyncpg://synthetic@127.0.0.1/x")
    made: list[object] = []

    def fake_engine() -> object:
        made.append(object())
        return made[-1]

    monkeypatch.setattr(composition, "create_engine_from_env", fake_engine)
    assert isinstance(composition.build_checkin_tick(DEFAULTS), CheckInTick)
    assert len(made) == 1


# --- W12a (wp5-miss-rescue-weekclose): the completion step ------------------------------------


class _Pacts:
    """Records ``complete_ended`` into a shared call list; raises with ``fail``."""

    def __init__(
        self, calls: list[str], *, fail: bool = False, report: DueReport | None = None
    ) -> None:
        self.calls = calls
        self.fail = fail
        self.report = report or DueReport(done=2, failures=())

    async def complete_ended(self) -> DueReport:
        self.calls.append("complete")
        if self.fail:
            raise RuntimeError("synthetic failure: user-synthetic-a")
        return self.report


class _OrderedRetention:
    def __init__(self, calls: list[str]) -> None:
        self.calls = calls

    async def run_once(self) -> RetentionCounts:
        self.calls.append("retention")
        return RetentionCounts(pruned={}, held=0, assets=0, export_errors=())


async def test_each_beat_runs_completion_after_check_in_and_before_retention(
    tmp_path: Path,
) -> None:
    calls: list[str] = []
    lines: list[str] = []
    await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        checkin=_CheckIn(calls),  # type: ignore[arg-type]
        pacts=_Pacts(calls),  # type: ignore[arg-type]
        retention=_OrderedRetention(calls),  # type: ignore[arg-type]
        stop=_Stop(after=1),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert calls == [*_CheckIn.STEPS, "complete", "retention"]
    assert lines[:2] == [CHECKIN_LINE, "tick: pacts completed=2"]


async def test_a_failed_completion_or_failing_candidates_are_logged_by_class_only(
    tmp_path: Path,
) -> None:
    lines: list[str] = []
    for pacts in (
        _Pacts([], fail=True),
        _Pacts([], report=DueReport(done=1, failures=("ValueError",))),
    ):
        await tick.beat_loop(
            DEFAULTS,
            tmp_path / "hb",
            pacts=pacts,  # type: ignore[arg-type]
            stop=_Stop(after=1),
            sleep=_no_sleep,
            log=lines.append,
        )
    checkin = _CheckIn([], failures=("RuntimeError",))
    await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        checkin=checkin,  # type: ignore[arg-type]
        stop=_Stop(after=1),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert lines == [
        "tick: pacts failed: RuntimeError",
        "tick: pacts completed=1 failures=ValueError",
        CHECKIN_LINE + " failures=RuntimeError",
    ]
    assert checkin.take_failures() == []  # drained by the beat
    assert all("synthetic" not in line for line in lines)


async def test_a_failed_check_in_step_still_drains_the_candidate_failures(tmp_path: Path) -> None:
    lines: list[str] = []
    checkin = _CheckIn([], fail="close", failures=("RuntimeError",))
    await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        checkin=checkin,  # type: ignore[arg-type]
        stop=_Stop(after=1),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert lines == ["tick: check-in failed: RuntimeError"]
    assert checkin.take_failures() == []


def test_with_only_completion_run_tick_runs_the_beat_loop(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def refuse(name: str, settings: Settings) -> int:
        raise AssertionError("the idle heartbeat must not run when there is a completion step")

    monkeypatch.setattr(tick, "run_job", refuse)
    monkeypatch.setattr(tick, "heartbeat_path", lambda: tmp_path / "heartbeat")
    monkeypatch.setattr(tick, "StopOnSignal", lambda: _Stop(after=1))
    lines: list[str] = []
    settings = dataclasses.replace(DEFAULTS, job_heartbeat_seconds=0)
    pacts = _Pacts([])
    assert tick.run_tick(settings, None, None, pacts=pacts, log=lines.append) == 0  # type: ignore[arg-type]
    assert lines == [
        tick.DRAIN_OFF,
        tick.PLANNING_OFF,
        tick.RETENTION_OFF,
        tick.ERASURE_OFF,
        tick.WAKE_OFF,
        "tick: pacts completed=2",
        "tick stopped",
    ]


def test_no_database_builds_no_pact_tick_and_creates_no_engine(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("COTRAINING_DATABASE_URL", raising=False)

    def refuse() -> object:
        raise AssertionError("no engine may be created without a database URL")

    monkeypatch.setattr(composition, "create_engine_from_env", refuse)
    assert composition.build_pact_tick(DEFAULTS) is None


def test_a_database_url_builds_a_pact_tick_on_its_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("COTRAINING_DATABASE_URL", "postgresql+asyncpg://synthetic@127.0.0.1/x")
    made: list[object] = []

    def fake_engine() -> object:
        made.append(object())
        return made[-1]

    monkeypatch.setattr(composition, "create_engine_from_env", fake_engine)
    assert isinstance(composition.build_pact_tick(DEFAULTS), PactService)
    assert len(made) == 1


# --- W10 (wp9-erasure-export-retention): retention and erasure ---------------------------------


class _Retention:
    def __init__(
        self, calls: list[str], *, fail: bool = False, errors: tuple[str, ...] = ()
    ) -> None:
        self.calls = calls
        self.fail = fail
        self.errors = errors

    async def run_once(self) -> RetentionCounts:
        self.calls.append("retention")
        if self.fail:
            raise RuntimeError("synthetic failure: user-synthetic-a")
        return RetentionCounts(
            pruned={"refresh_token": 2, "outbox": 1}, held=1, assets=0, export_errors=self.errors
        )


class _Erasure:
    def __init__(
        self,
        calls: list[str],
        *,
        fail: bool = False,
        errors: tuple[str, ...] = (),
        overdue: int = 0,
        failures: tuple[str, ...] = (),
    ) -> None:
        self.calls = calls
        self.fail = fail
        self.errors = errors
        self.overdue = overdue
        self.failures = failures

    async def complete_due(self) -> ErasureCounts:
        self.calls.append("erasure")
        if self.fail:
            raise RuntimeError("synthetic failure: user-synthetic-a")
        return ErasureCounts(
            done=1,
            held=2,
            blocked=3,
            exports_kept=4,
            export_errors=self.errors,
            overdue=self.overdue,
            failures=self.failures,
        )


RETENTION_LINE = "tick: retention refresh_token=2 outbox=1 held=1 assets=0"
ERASURE_LINE = "tick: erasure done=1 held=2 blocked=3 exports_kept=4"


async def test_each_beat_runs_retention_and_erasure_after_check_in_and_before_the_drain(
    tmp_path: Path,
) -> None:
    calls: list[str] = []
    lines: list[str] = []
    await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        drainer=_OrderedDrainer(calls),  # type: ignore[arg-type]
        planner=_OrderedPlanner(calls),  # type: ignore[arg-type]
        checkin=_CheckIn(calls),  # type: ignore[arg-type]
        retention=_Retention(calls),  # type: ignore[arg-type]
        erasure=_Erasure(calls),  # type: ignore[arg-type]
        stop=_Stop(after=1),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert calls == ["auto_plan", "lock", *_CheckIn.STEPS, "retention", "erasure", "drain"]
    assert RETENTION_LINE in lines
    assert ERASURE_LINE in lines


async def test_a_failed_retention_or_erasure_is_logged_by_class_and_the_beat_goes_on(
    tmp_path: Path,
) -> None:
    calls: list[str] = []
    lines: list[str] = []
    path = tmp_path / "hb"
    beats = await tick.beat_loop(
        DEFAULTS,
        path,
        retention=_Retention(calls, fail=True),  # type: ignore[arg-type]
        erasure=_Erasure(calls, fail=True),  # type: ignore[arg-type]
        stop=_Stop(after=2),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert beats == 2
    assert path.exists()
    assert calls == ["retention", "erasure", "retention", "erasure"]
    assert (
        lines
        == [
            "tick: retention failed: RuntimeError",
            "tick: erasure failed: RuntimeError",
        ]
        * 2
    )
    assert all("user-synthetic" not in line for line in lines)


async def test_a_failed_export_delete_is_logged_by_class_only(tmp_path: Path) -> None:
    lines: list[str] = []
    await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        erasure=_Erasure([], errors=("OSError", "OSError")),  # type: ignore[arg-type]
        stop=_Stop(after=1),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert ERASURE_LINE + " export_errors=OSError,OSError" in lines


async def test_failed_requests_overdue_and_failed_export_files_are_logged_by_class_only(
    tmp_path: Path,
) -> None:
    # Review of round 2: F-M1 failures, F-m2 overdue, F-M2 retention export errors.
    lines: list[str] = []
    await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        retention=_Retention([], errors=("OSError",)),  # type: ignore[arg-type]
        erasure=_Erasure([], overdue=1, failures=("RuntimeError",)),  # type: ignore[arg-type]
        stop=_Stop(after=1),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert RETENTION_LINE + " export_errors=OSError" in lines
    assert ERASURE_LINE + " overdue=1 failures=RuntimeError" in lines
    assert all("user-synthetic" not in line for line in lines)


def test_with_only_retention_and_erasure_run_tick_runs_the_beat_loop(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def refuse(name: str, settings: Settings) -> int:
        raise AssertionError("the idle heartbeat must not run when there is a step")

    monkeypatch.setattr(tick, "run_job", refuse)
    monkeypatch.setattr(tick, "heartbeat_path", lambda: tmp_path / "heartbeat")
    monkeypatch.setattr(tick, "StopOnSignal", lambda: _Stop(after=1))
    lines: list[str] = []
    settings = dataclasses.replace(DEFAULTS, job_heartbeat_seconds=0)
    assert (
        tick.run_tick(
            settings,
            None,
            None,
            retention=_Retention([]),  # type: ignore[arg-type]
            erasure=_Erasure([]),  # type: ignore[arg-type]
            log=lines.append,
        )
        == 0
    )
    assert lines == [
        tick.DRAIN_OFF,
        tick.PLANNING_OFF,
        tick.WAKE_OFF,
        RETENTION_LINE,
        ERASURE_LINE,
        "tick stopped",
    ]


def test_no_database_builds_no_retention_and_creates_no_engine(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("COTRAINING_DATABASE_URL", raising=False)

    def refuse() -> object:
        raise AssertionError("no engine may be created without a database URL")

    monkeypatch.setattr(composition, "create_engine_from_env", refuse)
    assert composition.build_retention_tick(DEFAULTS) is None


def test_a_database_url_builds_retention_on_its_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("COTRAINING_DATABASE_URL", "postgresql+asyncpg://synthetic@127.0.0.1/x")
    monkeypatch.delenv("COTRAINING_EXPORT_DIR", raising=False)
    made: list[object] = []

    def fake_engine() -> object:
        made.append(object())
        return made[-1]

    monkeypatch.setattr(composition, "create_engine_from_env", fake_engine)
    assert isinstance(composition.build_retention_tick(DEFAULTS), RetentionTick)
    assert len(made) == 1


def test_no_erasure_login_builds_no_erasure_step_and_creates_no_engine(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The tick's ct_jobs URL is not enough: only the erasure login may run the step (ADR-05).
    monkeypatch.setenv("COTRAINING_DATABASE_URL", "postgresql+asyncpg://synthetic@127.0.0.1/x")
    monkeypatch.delenv("COTRAINING_DATABASE_URL_ERASURE", raising=False)

    def refuse(*_: object) -> object:
        raise AssertionError("no engine may be created without the erasure login")

    monkeypatch.setattr(composition, "create_engine", refuse)
    monkeypatch.setattr(composition, "create_engine_from_env", refuse)
    assert composition.build_erasure_tick(DEFAULTS) is None


def test_an_erasure_url_builds_the_erasure_step_on_that_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = "postgresql+asyncpg://synthetic-erasure@127.0.0.1/x"
    monkeypatch.setenv("COTRAINING_DATABASE_URL_ERASURE", url)
    seen: list[object] = []

    def fake_engine(value: object) -> object:
        seen.append(value)
        return object()

    monkeypatch.setattr(composition, "create_engine", fake_engine)
    assert isinstance(composition.build_erasure_tick(DEFAULTS), ErasureTick)
    assert seen == [url]


# --- W12a (wp7-triggers-nudges): the reminder step --------------------------------------------


class _Notify:
    """Records its reminder steps into a shared call list; ``fail`` names a step that raises and
    ``failures`` the class names of candidates that raised (round 2, F-M1)."""

    STEPS = (
        "plan_not_set",
        "slot_starting",
        "partner_due",
        "slot_overdue",
        "day_ending",
        "verification_pending",
        "rescue_expiring",
        "week_closed",
    )

    def __init__(self, calls: list[str], fail: str = "", failures: tuple[str, ...] = ()) -> None:
        self.calls = calls
        self.fail = fail
        self.failures = list(failures)

    def take_failures(self) -> list[str]:
        failures, self.failures = self.failures, []
        return failures

    def steps(self) -> tuple[tuple[str, object], ...]:
        def make(name: str, count: int) -> object:
            async def step() -> int:
                self.calls.append(name)
                if self.fail == name:
                    raise RuntimeError("synthetic failure: user-synthetic-a")
                return count

            return step

        return tuple((name, make(name, n)) for n, name in enumerate(self.STEPS))


NOTIFY_LINE = "tick: reminders " + " ".join(f"{name}={n}" for n, name in enumerate(_Notify.STEPS))


async def test_each_beat_runs_the_reminders_after_check_in_and_before_retention_and_drain(
    tmp_path: Path,
) -> None:
    calls: list[str] = []
    lines: list[str] = []
    beats = await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        drainer=_OrderedDrainer(calls),  # type: ignore[arg-type]
        planner=_OrderedPlanner(calls),  # type: ignore[arg-type]
        checkin=_CheckIn(calls),  # type: ignore[arg-type]
        notify=_Notify(calls),  # type: ignore[arg-type]
        stop=_Stop(after=1),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert beats == 1
    assert calls == ["auto_plan", "lock", *_CheckIn.STEPS, *_Notify.STEPS, "drain"]
    assert NOTIFY_LINE in lines


async def test_each_beat_runs_completion_before_the_reminders(tmp_path: Path) -> None:
    # W12a round 1: completion (wp5) runs first, so a pact completed this beat still gets its
    # final week's week_closed from the reminder step that follows (RT1).
    calls: list[str] = []
    lines: list[str] = []
    await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        checkin=_CheckIn(calls),  # type: ignore[arg-type]
        pacts=_Pacts(calls),  # type: ignore[arg-type]
        notify=_Notify(calls),  # type: ignore[arg-type]
        retention=_OrderedRetention(calls),  # type: ignore[arg-type]
        stop=_Stop(after=1),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert calls == [*_CheckIn.STEPS, "complete", *_Notify.STEPS, "retention"]
    assert lines[:3] == [CHECKIN_LINE, "tick: pacts completed=2", NOTIFY_LINE]


@pytest.mark.parametrize("step", _Notify.STEPS)
async def test_a_failed_reminder_step_is_logged_by_class_and_the_others_run(
    tmp_path: Path, step: str
) -> None:
    calls: list[str] = []
    lines: list[str] = []
    await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        notify=_Notify(calls, fail=step),  # type: ignore[arg-type]
        stop=_Stop(after=1),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert calls == list(_Notify.STEPS)
    # Round 2, F-m1: the failed step is named, and the counts of the steps that ran still log.
    counts = " ".join(f"{name}={n}" for n, name in enumerate(_Notify.STEPS) if name != step)
    assert lines == [f"tick: reminders {step} failed: RuntimeError", f"tick: reminders {counts}"]
    assert all("user-synthetic" not in line for line in lines)


async def test_reminder_candidates_that_raised_are_named_by_class_and_drained(
    tmp_path: Path,
) -> None:
    # Round 2, F-M1: NotifyTick skips a candidate whose command raised; the beat names its class.
    lines: list[str] = []
    notify = _Notify([], failures=("RuntimeError", "ValueError"))
    await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        notify=notify,  # type: ignore[arg-type]
        stop=_Stop(after=1),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert lines == [NOTIFY_LINE + " failures=RuntimeError,ValueError"]
    assert notify.take_failures() == []  # drained by the beat


async def test_a_failed_reminder_step_still_drains_the_candidate_failures(tmp_path: Path) -> None:
    lines: list[str] = []
    notify = _Notify([], fail="week_closed", failures=("RuntimeError",))
    await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        notify=notify,  # type: ignore[arg-type]
        stop=_Stop(after=1),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert lines[0] == "tick: reminders week_closed failed: RuntimeError"
    assert lines[1].endswith(" failures=RuntimeError")
    assert notify.take_failures() == []


def test_with_only_reminders_run_tick_runs_the_beat_loop(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def refuse(name: str, settings: Settings) -> int:
        raise AssertionError("the idle heartbeat must not run when there are reminders")

    monkeypatch.setattr(tick, "run_job", refuse)
    monkeypatch.setattr(tick, "heartbeat_path", lambda: tmp_path / "heartbeat")
    monkeypatch.setattr(tick, "StopOnSignal", lambda: _Stop(after=1))
    lines: list[str] = []
    settings = dataclasses.replace(DEFAULTS, job_heartbeat_seconds=0)
    notify = _Notify([])
    assert tick.run_tick(settings, None, None, notify=notify, log=lines.append) == 0  # type: ignore[arg-type]
    assert NOTIFY_LINE in lines


def test_no_database_builds_no_reminder_step_and_creates_no_engine(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("COTRAINING_DATABASE_URL", raising=False)

    def refuse() -> object:
        raise AssertionError("no engine may be created without a database URL")

    monkeypatch.setattr(composition, "create_engine_from_env", refuse)
    assert composition.build_notify_tick(DEFAULTS) is None


def test_a_database_url_builds_the_reminder_step_on_its_engine(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("COTRAINING_DATABASE_URL", "postgresql+asyncpg://synthetic@127.0.0.1/x")
    made: list[object] = []

    def fake_engine() -> object:
        made.append(object())
        return made[-1]

    monkeypatch.setattr(composition, "create_engine_from_env", fake_engine)
    assert isinstance(composition.build_notify_tick(DEFAULTS), NotifyTick)
    assert len(made) == 1


def test_the_real_reminder_step_names_the_same_steps() -> None:
    real = NotifyTick(
        uow_factory=FakeUnitOfWork, clock=FixedClock(AT), ids=SequentialIds(), settings=DEFAULTS
    )
    assert tuple(name for name, _ in real.steps()) == _Notify.STEPS


class _Wake:
    """A ``MomentWakeStep`` stand-in: records its beats, rings or raises when told to."""

    def __init__(self, order: list[str], outcomes: list[str | Exception]) -> None:
        self.order = order
        self.outcomes = outcomes

    async def beat(self) -> str:
        self.order.append("wake")
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


async def test_the_moment_wake_runs_first_in_each_beat(tmp_path: Path) -> None:
    order: list[str] = []
    lines: list[str] = []
    await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        planner=_OrderedPlanner(order),  # type: ignore[arg-type]
        drainer=_OrderedDrainer(order),  # type: ignore[arg-type]
        wake=_Wake(order, [WOKEN, NONE_DUE]),  # type: ignore[arg-type]
        stop=_Stop(after=2),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert order[0] == "wake"
    assert order.count("wake") == 2
    assert order.index("wake", 1) > order.index("drain")  # the second beat starts with it again
    assert lines.count("tick: moment wake woken") == 1
    assert not any("none_due" in line for line in lines)


async def test_a_failed_moment_wake_does_not_stop_the_beat(tmp_path: Path) -> None:
    order: list[str] = []
    lines: list[str] = []
    failure = ConnectionError("synthetic put failure: token-synthetic")
    beats = await tick.beat_loop(
        DEFAULTS,
        tmp_path / "hb",
        drainer=_OrderedDrainer(order),  # type: ignore[arg-type]
        wake=_Wake(order, [failure, WOKEN]),  # type: ignore[arg-type]
        stop=_Stop(after=2),
        sleep=_no_sleep,
        log=lines.append,
    )
    assert beats == 2
    assert order.count("drain") == 2
    assert "tick: moment wake failed: ConnectionError" in lines
    assert all("token-synthetic" not in line for line in lines)


def test_without_a_wake_the_tick_says_so(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tick, "run_job", lambda name, settings: 0)
    lines: list[str] = []
    assert tick.run_tick(DEFAULTS, None, None, log=lines.append) == 0
    assert tick.WAKE_OFF in lines
