"""The moment job's fire, ack wait, push, window and missed record on the fakes (W15b,
wp4-moment-job; SPEC AC-4.7, AC-4.10, AC-7.6, AC-X2, AC-X3; THREAT-MODEL T7).

A camera Start of ``checkin_support`` draws the moments; the job's read is played by the test,
which builds each ``DueMoment`` from the stored rows. Time is virtual: the injected ``sleep``
parks the caller until a driver moves the shared clock to the earliest sleeper's instant, so two
moments in one pass each wake at their own instant and no test sleeps for real. Synthetic users
and device tokens only.
"""

from __future__ import annotations

import asyncio
import heapq
import json
import uuid
from collections.abc import Coroutine, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from typing import Any

import pytest

from cotraining.app.events import NewEvent
from cotraining.app.moment.service import (
    MOMENT_MISSED,
    MOMENT_TRIGGERED,
    MomentOutcome,
    MomentPass,
    MomentService,
    NeverAcks,
    NoCaptureYet,
    NoWarmProcessing,
    PassReport,
)
from cotraining.app.outbox import (
    FOREGROUND_ACKED,
    NO_DEVICE,
    WINDOW_CLOSED,
    DrainReport,
    OutboxDrainer,
)
from cotraining.app.ports import AckWaiter, CaptureProbe, DueMoment, OutboxMessage, WarmProcessor
from cotraining.app.snaps.processor import MediaReport
from cotraining.app.snaps.warm import WarmMedia
from cotraining.domain.snap_moment import SecretInstant
from cotraining.settings import Settings
from tests.app.checkin_support import CheckInWorld, first_session, locked_week
from tests.app.planning_support import Pair
from tests.fakes import (
    InMemoryOutboxDrainUnit,
    OutboxRow,
    RecordingPushSender,
    SettableClock,
)

DEVICE = "push-synthetic-moment-1"


class VirtualTime:
    """Sleep for the fakes: a sleeper waits until ``run`` moves the clock to its instant."""

    def __init__(self, clock: SettableClock) -> None:
        self.clock = clock
        self._sleepers: list[tuple[datetime, int, asyncio.Future[None]]] = []
        self._order = 0
        self.slept = 0

    async def sleep(self, seconds: float) -> None:
        future: asyncio.Future[None] = asyncio.get_running_loop().create_future()
        self._order += 1
        self.slept += 1
        at = self.clock.now() + timedelta(seconds=seconds)
        heapq.heappush(self._sleepers, (at, self._order, future))
        await future

    async def run(self, *coros: Coroutine[Any, Any, Any]) -> list[Any]:
        tasks = [asyncio.ensure_future(c) for c in coros]
        while True:
            for _ in range(20):  # let every runnable task reach its next sleep
                await asyncio.sleep(0)
            if all(t.done() for t in tasks):
                return [t.result() for t in tasks]
            if not self._sleepers:
                raise AssertionError("a task waits on something other than the virtual clock")
            at, _, future = heapq.heappop(self._sleepers)
            self.clock.at = max(self.clock.at, at)
            future.set_result(None)


class AlwaysAcks:
    """A foreground phone that acks at once."""

    async def wait(self, moment_id: uuid.UUID, until: datetime) -> bool:
        return True


@dataclass
class Probe:
    answer: bool = False
    asked: list[uuid.UUID] = field(default_factory=list)

    async def captured(self, moment_id: uuid.UUID) -> bool:
        self.asked.append(moment_id)
        return self.answer


@dataclass
class RecordingWarm:
    calls: list[uuid.UUID] = field(default_factory=list)

    async def process(self, moment_id: uuid.UUID) -> None:
        self.calls.append(moment_id)

    async def settle(self, until: datetime) -> None:
        return None


class CountingDrainer(OutboxDrainer):
    drains = 0

    async def drain_once(self) -> DrainReport:
        self.drains += 1
        return await super().drain_once()


@dataclass
class Rig:
    world: CheckInWorld
    pair: Pair
    session_id: uuid.UUID
    moments: list[DueMoment]
    time: VirtualTime
    sender: RecordingPushSender = field(default_factory=RecordingPushSender)
    logs: list[str] = field(default_factory=list)
    warm: RecordingWarm = field(default_factory=RecordingWarm)
    drainer: CountingDrainer | None = None

    def service(
        self,
        *,
        acks: AckWaiter | None = None,
        probe: CaptureProbe | None = None,
        warm: WarmProcessor | None = None,
        drain: bool = True,
        settings: Settings | None = None,
    ) -> MomentService:
        s = settings if settings is not None else self.world.settings
        self.drainer = (
            CountingDrainer(
                lambda: InMemoryOutboxDrainUnit(self.world.outbox),
                self.sender,
                self.world.clock,
                s,
            )
            if drain
            else None
        )
        return MomentService(
            uow_factory=self.world.uow,
            drainer=self.drainer,
            clock=self.world.clock,
            ids=self.world.ids,
            settings=s,
            acks=acks if acks is not None else NeverAcks(self.world.clock, s, self.time.sleep),
            probe=probe if probe is not None else NoCaptureYet(),
            warm=warm if warm is not None else self.warm,
            sleep=self.time.sleep,
            log=self.logs.append,
        )

    def new_events(self, since: int) -> list[NewEvent]:
        return self.world.events[since:]

    def snap_sent(self) -> list[str]:
        """The device tokens the snap-now pushes went to (other rows of the world are not ours)."""
        return [m.token for m in self.sender.sent if m.kind == "snap_now"]

    def snap_rows(self) -> list[OutboxRow]:
        return [r for r in self.world.outbox.rows if r.message.kind == "snap_now"]


@pytest.fixture
async def rig() -> Rig:
    world = CheckInWorld()
    pair = await world.pair()
    await locked_week(world, pair)
    session = first_session(world, pair.a)
    world.at(session.slot_start_at)
    planned = world.settings.session_max_hours * int(timedelta(hours=1) / timedelta(minutes=1))
    await world.checkin.start(
        pair.a, session.id, planned, consent_version="s1-1", consent_locale="da"
    )
    # Settle the world's earlier rows (plan_locked, session_started) before a device exists.
    await OutboxDrainer(
        lambda: InMemoryOutboxDrainUnit(world.outbox),
        RecordingPushSender(),
        world.clock,
        world.settings,
    ).drain_once()
    world.outbox.devices[pair.a] = [DEVICE]
    moments = [
        DueMoment(
            moment_id=m.id,
            session_id=session.id,
            pact_id=pair.pact_id,
            owner_id=pair.a,
            session_ended_at=None,
            fire_at=m.fire_at,
        )
        for m in world.snap_store.of(session.id)
    ]
    assert len(moments) >= 2
    return Rig(world, pair, session.id, moments, VirtualTime(world.clock))


def _fire(moment: DueMoment) -> datetime:
    return moment.fire_at.reveal()


def _triggered_at(event: NewEvent, settings: Settings) -> datetime:
    ends = datetime.fromisoformat(str(event.payload["window_ends_at"]))
    return ends - timedelta(seconds=settings.snap_window_seconds)


async def test_the_trigger_writes_one_event_and_one_exempt_snap_now_push(rig: Rig) -> None:
    moment = rig.moments[0]
    before = len(rig.world.events)
    service = rig.service()

    [outcome] = await rig.time.run(service.run(moment))

    assert outcome is MomentOutcome.TRIGGERED_MISSED
    events = rig.new_events(before)
    assert [e.type for e in events] == [MOMENT_TRIGGERED, MOMENT_MISSED]
    triggered, missed = events
    assert set(triggered.payload) == {"moment_id", "session_id", "window_ends_at"}
    assert triggered.payload["moment_id"] == str(moment.moment_id)
    assert triggered.payload["session_id"] == str(rig.session_id)
    assert (triggered.pact_id, triggered.actor_id) == (rig.pair.pact_id, None)
    assert dict(missed.payload) == {
        "moment_id": str(moment.moment_id),
        "session_id": str(rig.session_id),
        "reason": "window_expired",
    }
    [row] = rig.snap_rows()
    at = _triggered_at(triggered, rig.world.settings)
    assert row.message.user_id == rig.pair.a
    assert row.message.dedupe_key == f"snap_now:{moment.moment_id}:{rig.pair.a}"
    assert row.message.send_after == at + timedelta(
        seconds=rig.world.settings.foreground_ack_seconds
    )
    assert row.message.payload["quiet"] == "exempt"
    # W15f (F-M1): the row expires at the window's end, so no drain sends it after the window.
    assert row.message.payload["expires_at"] == triggered.payload["window_ends_at"]
    assert "user-synthetic-b" in row.message.payload["body"]  # the partner's name, as the copy says
    # No ack: the job drained after the wait and the push went to the owner's device.
    assert rig.snap_sent() == [DEVICE]
    assert row.sent_at is not None
    assert rig.drainer is not None and rig.drainer.drains == 1


async def test_it_triggers_at_fire_at_and_not_one_step_before(rig: Rig) -> None:
    moment = rig.moments[0]
    before = len(rig.world.events)

    await rig.time.run(rig.service().run(moment))

    at = _triggered_at(rig.new_events(before)[0], rig.world.settings)
    step = timedelta(seconds=rig.world.settings.moment_wait_step_seconds)
    assert _fire(moment) <= at < _fire(moment) + step
    lateness = (at - _fire(moment)) // timedelta(milliseconds=1)
    assert rig.logs[0] == f"moment: triggered lateness_ms={lateness}"


async def test_fire_at_reaches_no_event_and_no_log_line(rig: Rig) -> None:
    before = len(rig.world.events)
    await rig.time.run(*(rig.service().run(m) for m in rig.moments))
    secrets = {_fire(m).isoformat() for m in rig.moments}
    texts = rig.logs + [json.dumps(dict(e.payload)) for e in rig.new_events(before)]
    assert texts
    for text in texts:
        assert not any(secret in text for secret in secrets), text
        assert "fire_at" not in text


async def test_the_push_is_exempt_from_quiet_hours(rig: Rig) -> None:
    # Quiet hours stretched over the whole day: a hold row would wait, the snap-now does not.
    quiet = replace(rig.world.settings, quiet_hours_start_minute=1, quiet_hours_end_minute=1439)
    moment = rig.moments[0]
    before = len(rig.world.events)
    await rig.time.run(rig.service(settings=quiet).run(moment))
    at = _triggered_at(rig.new_events(before)[0], quiet)
    [row] = rig.snap_rows()
    assert row.message.send_after == at + timedelta(seconds=quiet.foreground_ack_seconds)
    assert rig.snap_sent() == [DEVICE]


async def test_a_second_run_of_the_same_moment_writes_nothing(rig: Rig) -> None:
    moment = rig.moments[0]
    await rig.time.run(rig.service().run(moment))
    before = len(rig.world.events)
    rows = len(rig.world.outbox.rows)

    [outcome] = await rig.time.run(rig.service().run(moment))

    assert outcome is MomentOutcome.LOST
    assert rig.new_events(before) == []
    assert len(rig.world.outbox.rows) == rows


async def test_two_executions_at_once_fire_the_moment_once(rig: Rig) -> None:
    moment = rig.moments[0]
    before = len(rig.world.events)

    outcomes = await rig.time.run(rig.service().run(moment), rig.service().run(moment))

    assert sorted(outcomes) == sorted([MomentOutcome.TRIGGERED_MISSED, MomentOutcome.LOST])
    assert [e.type for e in rig.new_events(before)] == [MOMENT_TRIGGERED, MOMENT_MISSED]
    assert len(rig.snap_rows()) == 1
    assert rig.snap_sent() == [DEVICE]


async def test_an_ended_session_gets_no_push_and_no_event(rig: Rig) -> None:
    # AC-7.6: the owner ends the session before the moment; the command re-reads it and refuses.
    moment = rig.moments[0]
    rig.world.at(rig.world.clock.now() + timedelta(minutes=rig.world.settings.session_min_minutes))
    await rig.world.checkin.end(rig.pair.a, rig.session_id)
    before = len(rig.world.events)

    [outcome] = await rig.time.run(rig.service().run(moment))
    [early] = await rig.time.run(
        rig.service().run(replace(moment, session_ended_at=rig.world.clock.now()))
    )

    assert outcome is early is MomentOutcome.SKIPPED_ENDED
    assert rig.new_events(before) == []
    assert rig.snap_rows() == []


async def test_a_foreground_ack_gives_the_push_up_and_drains_nothing(rig: Rig) -> None:
    await rig.time.run(rig.service(acks=AlwaysAcks()).run(rig.moments[0]))
    [row] = rig.snap_rows()
    assert (row.last_error, row.sent_at) == (FOREGROUND_ACKED, None)
    assert row.given_up_at is not None
    assert rig.drainer is not None and rig.drainer.drains == 0
    assert rig.snap_sent() == []


async def test_an_unsent_push_is_given_up_when_the_window_closes(rig: Rig) -> None:
    # A failing sender: the drain retries the row, and the job gives it up at the window's close,
    # so it never invites a capture after the window.
    rig.sender = RecordingPushSender(script=[RuntimeError("synthetic transient failure")] * 9)
    await rig.time.run(rig.service().run(rig.moments[0]))
    [row] = rig.snap_rows()
    assert (row.last_error, row.sent_at) == (WINDOW_CLOSED, None)


async def test_a_capture_writes_no_missed_record(rig: Rig) -> None:
    probe = Probe(answer=True)
    before = len(rig.world.events)
    [outcome] = await rig.time.run(rig.service(probe=probe).run(rig.moments[0]))
    assert outcome is MomentOutcome.TRIGGERED
    assert [e.type for e in rig.new_events(before)] == [MOMENT_TRIGGERED]
    assert probe.asked == [rig.moments[0].moment_id]


async def test_the_missed_record_waits_for_the_window_and_the_grace(rig: Rig) -> None:
    settings = rig.world.settings
    asked_at: list[datetime] = []

    class Late(Probe):
        async def captured(self, moment_id: uuid.UUID) -> bool:
            asked_at.append(rig.world.clock.now())
            return False

    before = len(rig.world.events)
    await rig.time.run(rig.service(probe=Late()).run(rig.moments[0]))
    at = _triggered_at(rig.new_events(before)[0], settings)
    window = timedelta(seconds=settings.snap_window_seconds + settings.snap_upload_grace_seconds)
    assert asked_at == [at + window]


async def test_the_warm_processor_runs_through_the_window(rig: Rig) -> None:
    moment = rig.moments[0]
    await rig.time.run(rig.service().run(moment))
    settings = rig.world.settings
    kept = (
        settings.snap_window_seconds
        + settings.snap_upload_grace_seconds
        - settings.foreground_ack_seconds
    )
    steps = kept // settings.moment_wait_step_seconds
    assert set(rig.warm.calls) == {moment.moment_id}
    assert len(rig.warm.calls) == steps


async def test_with_the_push_switch_off_the_row_is_enqueued_and_nothing_sent(rig: Rig) -> None:
    before = len(rig.world.events)
    [outcome] = await rig.time.run(rig.service(drain=False).run(rig.moments[0]))
    assert outcome is MomentOutcome.TRIGGERED_MISSED
    assert [e.type for e in rig.new_events(before)] == [MOMENT_TRIGGERED, MOMENT_MISSED]
    [row] = rig.snap_rows()
    assert (row.sent_at, row.given_up_at, row.last_error) == (None, None, None)
    assert rig.snap_sent() == []


async def test_a_late_start_triggers_at_once_and_the_window_runs_from_the_trigger(
    rig: Rig,
) -> None:
    moment = rig.moments[0]
    rig.world.at(_fire(moment) + timedelta(seconds=20))
    start = rig.world.clock.now()
    before = len(rig.world.events)
    await rig.time.run(rig.service().run(moment))
    assert _triggered_at(rig.new_events(before)[0], rig.world.settings) == start
    assert rig.logs[0] == "moment: triggered lateness_ms=20000"


@dataclass
class ListedMoments:
    moments: Sequence[DueMoment]
    windows: list[tuple[datetime, datetime]] = field(default_factory=list)

    async def due_moments(self, start: datetime, end: datetime) -> Sequence[DueMoment]:
        self.windows.append((start, end))
        return [m for m in self.moments if start <= _fire(m) < end]

    async def any_due(self, start: datetime, end: datetime) -> bool:
        return bool(await self.due_moments(start, end))


async def test_a_pass_fires_two_close_moments_each_at_its_own_instant(rig: Rig) -> None:
    settings = rig.world.settings
    first = rig.moments[0]
    second = replace(
        first,
        moment_id=uuid.UUID(int=0xA11CE),
        fire_at=SecretInstant(_fire(first) + timedelta(seconds=10)),
    )
    rig.world.at(_fire(first) - timedelta(minutes=2))
    start = rig.world.clock.now()
    store = ListedMoments([first, second])
    before = len(rig.world.events)
    moment_pass = MomentPass(
        store=store,
        service=rig.service(),
        clock=rig.world.clock,
        settings=settings,
        sleep=rig.time.sleep,
    )

    [report] = await rig.time.run(moment_pass.run_once())

    assert report == PassReport(due=2, triggered=2, missed=2)
    # W15f: the first read is round 0's window; the pass then re-reads every reread step.
    assert store.windows[0] == (
        start - timedelta(seconds=settings.moment_late_catchup_seconds),
        start + timedelta(seconds=settings.moment_horizon_seconds),
    )
    reread = timedelta(seconds=settings.moment_reread_seconds)
    assert len(store.windows) > 1
    assert all(
        b[0] - a[0] == reread for a, b in zip(store.windows, store.windows[1:], strict=False)
    )
    triggered = [e for e in rig.new_events(before) if e.type == MOMENT_TRIGGERED]
    at = {str(e.payload["moment_id"]): _triggered_at(e, settings) for e in triggered}
    assert at == {str(first.moment_id): _fire(first), str(second.moment_id): _fire(second)}
    assert report.line() == (
        "moment: pass due=2 triggered=2 missed=2 lost=0 skipped_ended=0 cut=0 relayed=0"
    )


async def test_a_pass_names_a_failed_moment_by_class_only(rig: Rig) -> None:
    class Broken(NoWarmProcessing):
        async def process(self, moment_id: uuid.UUID) -> None:
            raise LookupError(f"synthetic failure {moment_id}")

    rig.world.at(_fire(rig.moments[0]) - timedelta(minutes=1))
    moment_pass = MomentPass(
        store=ListedMoments(rig.moments[:1]),
        service=rig.service(warm=Broken()),
        clock=rig.world.clock,
        settings=rig.world.settings,
        sleep=rig.time.sleep,
    )
    [report] = await rig.time.run(moment_pass.run_once())
    assert (report.due, report.failures) == (1, ("LookupError",))
    assert report.line().endswith(" failures=LookupError")
    assert str(rig.moments[0].moment_id) not in report.line()


# --- W15f (wp4-moment-job-r1): coverage while an execution runs (F-C1, F-m7) -------------------


@dataclass
class UnfiredMoments:
    """The due read as ``SqlMomentJobStore`` answers it: a moment whose ``snap_now`` row exists
    is not read again. A test appends a moment mid-run, as a session started meanwhile would."""

    world: CheckInWorld
    moments: list[DueMoment] = field(default_factory=list)
    windows: list[tuple[datetime, datetime]] = field(default_factory=list)

    def _fired(self, moment: DueMoment) -> bool:
        key = f"snap_now:{moment.moment_id}:{moment.owner_id}"
        return key in self.world.outbox.tables.by_key

    async def due_moments(self, start: datetime, end: datetime) -> Sequence[DueMoment]:
        self.windows.append((start, end))
        return [m for m in self.moments if start <= _fire(m) < end and not self._fired(m)]

    async def any_due(self, start: datetime, end: datetime) -> bool:
        return bool(await self.due_moments(start, end))


SCALER_POLL_SECONDS = 5  # infra/main.bicep momentJob pollingInterval
SCALER_MAX_EXECUTIONS = 8  # infra/main.bicep momentJob maxExecutions


@dataclass
class Execution:
    started: datetime
    ended: datetime | None = None
    report: PassReport | None = None


class FakeScaler:
    """The KEDA azure-queue rule as S-2's raw file shows it (queueLength 1, no consumer): every
    poll drops expired messages and starts ``live messages - running executions`` new ones, so a
    ring made while an execution runs starts nothing. It is also the executions' ``MomentWake``.
    """

    def __init__(self, rig: Rig, store: UnfiredMoments, start_delay: float = 0) -> None:
        self._rig = rig
        self._store = store
        self._settings = rig.world.settings
        self._start_delay = start_delay  # an execution's start latency (W15f r2, F-M2)
        self.messages: list[datetime] = []  # each message's expiry
        self.rings: list[datetime] = []
        self.executions: list[Execution] = []
        self._tasks: list[asyncio.Task[None]] = []

    async def wake(self) -> None:
        now = self._rig.world.clock.now()
        self.rings.append(now)
        self.messages.append(now + timedelta(seconds=self._settings.moment_wake_ttl_seconds))

    async def _execute(self, execution: Execution) -> None:
        if self._start_delay:
            await self._rig.time.sleep(self._start_delay)
        moment_pass = MomentPass(
            store=self._store,
            service=self._rig.service(),
            clock=self._rig.world.clock,
            settings=self._settings,
            sleep=self._rig.time.sleep,
            wake=self,
        )
        execution.report = await moment_pass.run_once()
        execution.ended = self._rig.world.clock.now()

    def running(self) -> int:
        return sum(1 for task in self._tasks if not task.done())

    async def run(self, until: datetime) -> None:
        clock = self._rig.world.clock
        while clock.now() < until:
            now = clock.now()
            self.messages = [expiry for expiry in self.messages if expiry > now]
            running = self.running()
            assert running <= 1, "the coverage must not need a second concurrent execution"
            for _ in range(max(0, min(SCALER_MAX_EXECUTIONS, len(self.messages) - running))):
                execution = Execution(started=now)
                self.executions.append(execution)
                self._tasks.append(asyncio.ensure_future(self._execute(execution)))
            await self._rig.time.sleep(SCALER_POLL_SECONDS)
        await asyncio.gather(*self._tasks)


def _at(base: DueMoment, n: int, fire_at: datetime) -> DueMoment:
    return replace(base, moment_id=uuid.UUID(int=0xF15F0000 + n), fire_at=SecretInstant(fire_at))


async def _after(rig: Rig, seconds: float, action: Coroutine[Any, Any, None] | None = None) -> None:
    await rig.time.sleep(seconds)
    if action is not None:
        await action


async def _append(store: UnfiredMoments, moment: DueMoment) -> None:
    store.moments.append(moment)


def _types_of(rig: Rig, before: int, moment: DueMoment) -> list[str]:
    """The event types written for one moment, in order."""
    mine = str(moment.moment_id)
    return [e.type for e in rig.new_events(before) if e.payload.get("moment_id") == mine]


def _triggers(rig: Rig, before: int) -> dict[str, list[datetime]]:
    found: dict[str, list[datetime]] = {}
    for event in rig.new_events(before):
        if event.type == MOMENT_TRIGGERED:
            at = _triggered_at(event, rig.world.settings)
            found.setdefault(str(event.payload["moment_id"]), []).append(at)
    return found


@pytest.mark.parametrize("start_delay", [0, Settings().moment_start_budget_seconds])
async def test_no_moment_is_lost_while_an_execution_runs(rig: Rig, start_delay: int) -> None:
    # Two overlapping rings and a moment due mid-run (F-C1, RT1). Ring 1 starts execution 1; the
    # tick's ring 2 comes while it runs and starts nothing. B is drawn mid-run, due outside
    # execution 1's first read and past the catch-up of any later tick ring; C is due after
    # execution 1's admission limit, so its relay hands C to execution 2. Run with no start
    # latency and with the whole start budget (W15f r2, F-M2): execution 2 must still read C
    # inside its catch-up.
    s = rig.world.settings
    base = rig.moments[0]
    rung = rig.world.clock.now()  # ring 1
    t0 = rung + timedelta(seconds=start_delay)  # execution 1's pass starts
    deadline = t0 + timedelta(
        seconds=s.moment_replica_timeout_seconds - s.moment_pass_margin_seconds
    )
    admit_until = deadline - timedelta(seconds=s.foreground_ack_seconds)
    a = _at(base, 1, t0 + timedelta(seconds=200))
    b = _at(base, 2, t0 + timedelta(seconds=500))
    c = _at(base, 3, admit_until + timedelta(seconds=2))
    assert admit_until < _fire(c) < deadline
    assert _fire(b) >= t0 + timedelta(seconds=s.moment_horizon_seconds)  # not in the first read
    store = UnfiredMoments(rig.world, [a, c])
    scaler = FakeScaler(rig, store, start_delay=start_delay)
    before = len(rig.world.events)

    await scaler.wake()  # ring 1
    await rig.time.run(
        scaler.run(until=rung + timedelta(seconds=960)),
        _after(rig, start_delay + 250, _append(store, b)),
        _after(rig, start_delay + 300, scaler.wake()),  # ring 2: the tick, while 1 runs
    )

    triggers = _triggers(rig, before)  # first: a lost moment names itself here
    assert set(triggers) == {str(a.moment_id), str(b.moment_id), str(c.moment_id)}
    assert all(len(at) == 1 for at in triggers.values())  # every moment fires exactly once

    assert len(scaler.rings) == 3  # ring 1, the tick's ring 2, execution 1's relay
    first, second = scaler.executions  # exactly two executions
    assert first.started == rung
    assert first.ended is not None and first.ended <= deadline
    assert second.started >= first.ended
    assert second.started > scaler.rings[1]  # ring 2 started nothing
    assert first.report == PassReport(due=2, triggered=2, missed=1, cut=1, relayed=1)
    assert second.report == PassReport(due=1, triggered=1, missed=1)
    tolerance = timedelta(seconds=s.snap_trigger_tolerance_seconds)
    for moment in (a, b):
        [at] = triggers[str(moment.moment_id)]
        assert _fire(moment) <= at < _fire(moment) + tolerance
    lateness = [int(line.rsplit("=", 1)[1]) for line in rig.logs if "lateness_ms=" in line]
    assert len(lateness) == 3
    # C, from execution 2: an expected AC-4.7 outlier, late by the relay's handoff (DECISIONS
    # W15b item 2), and inside the catch-up whatever the start latency.
    assert start_delay * 1000 <= lateness[2] < s.moment_late_catchup_seconds * 1000

    # B's tail was cut at execution 1's deadline; its row expires at the window's end, and a
    # drain after it sends nothing more.
    [b_row] = [r for r in rig.snap_rows() if str(b.moment_id) in r.message.dedupe_key]
    [b_at] = triggers[str(b.moment_id)]
    window_end = b_at + timedelta(seconds=s.snap_window_seconds)
    assert b_row.message.payload["expires_at"] == window_end.isoformat()
    sent = len(rig.snap_sent())
    rig.world.clock.at = window_end + timedelta(seconds=1)
    await _tick_drainer(rig).drain_once()
    assert len(rig.snap_sent()) == sent == 3


async def test_a_ring_with_nothing_due_starts_one_execution_that_lingers(rig: Rig) -> None:
    # F-m7 (RT19): the execution outlives the message that woke it, so it cannot chain.
    s = rig.world.settings
    t0 = rig.world.clock.now()
    scaler = FakeScaler(rig, UnfiredMoments(rig.world))

    await scaler.wake()
    await rig.time.run(scaler.run(until=t0 + timedelta(seconds=120)))

    [execution] = scaler.executions
    assert execution.ended == t0 + timedelta(seconds=s.moment_wake_ttl_seconds)
    assert execution.report == PassReport()
    assert scaler.rings == [t0]


async def test_a_pass_admits_a_moment_drawn_mid_run(rig: Rig) -> None:
    s = rig.world.settings
    t0 = rig.world.clock.now()
    first = _at(rig.moments[0], 11, t0 + timedelta(seconds=60))
    late = _at(rig.moments[0], 12, t0 + timedelta(seconds=90))
    store = UnfiredMoments(rig.world, [first])
    moment_pass = MomentPass(
        store=store, service=rig.service(), clock=rig.world.clock, settings=s, sleep=rig.time.sleep
    )
    before = len(rig.world.events)

    [report, _] = await rig.time.run(moment_pass.run_once(), _after(rig, 30, _append(store, late)))

    assert (report.due, report.triggered) == (2, 2)
    triggers = _triggers(rig, before)
    assert triggers == {str(first.moment_id): [_fire(first)], str(late.moment_id): [_fire(late)]}


async def test_a_pass_with_no_wake_relays_nothing_and_ends_by_its_deadline(rig: Rig) -> None:
    s = rig.world.settings
    t0 = rig.world.clock.now()
    deadline = t0 + timedelta(
        seconds=s.moment_replica_timeout_seconds - s.moment_pass_margin_seconds
    )
    early = _at(rig.moments[0], 20, t0 + timedelta(seconds=100))  # keeps the pass running
    tail = _at(rig.moments[0], 21, deadline - timedelta(seconds=60))
    store = UnfiredMoments(rig.world, [early, tail])
    moment_pass = MomentPass(
        store=store, service=rig.service(), clock=rig.world.clock, settings=s, sleep=rig.time.sleep
    )

    [report] = await rig.time.run(moment_pass.run_once())

    assert report == PassReport(due=2, triggered=2, missed=1, cut=1)
    assert rig.world.clock.now() == deadline
    assert _types_of(rig, 0, tail) == [MOMENT_TRIGGERED]  # cut: no moment_missed (r2, F-m4)


async def test_a_failed_relay_is_named_by_class_only(rig: Rig) -> None:
    class BrokenWake:
        async def wake(self) -> None:
            raise ConnectionError("synthetic queue failure")

    s = rig.world.settings
    t0 = rig.world.clock.now()
    deadline = t0 + timedelta(
        seconds=s.moment_replica_timeout_seconds - s.moment_pass_margin_seconds
    )
    early = _at(rig.moments[0], 30, t0 + timedelta(seconds=100))  # keeps the pass running
    tail = _at(rig.moments[0], 31, deadline - timedelta(seconds=60))  # ... up to its deadline
    after = _at(rig.moments[0], 32, deadline)  # never admissible: the relay must ring for it
    moment_pass = MomentPass(
        store=UnfiredMoments(rig.world, [early, tail, after]),
        service=rig.service(),
        clock=rig.world.clock,
        settings=s,
        sleep=rig.time.sleep,
        wake=BrokenWake(),
    )

    [report] = await rig.time.run(moment_pass.run_once())

    assert report == PassReport(due=2, triggered=2, missed=1, cut=1, failures=("ConnectionError",))
    assert "synthetic" not in report.line()


# --- W15f: a dead owner's push (F-M1, RT2) ------------------------------------------------------


class DiesAfterTheTrigger:
    """An ``AckWaiter`` that raises: the execution dies after its trigger committed."""

    async def wait(self, moment_id: uuid.UUID, until: datetime) -> bool:
        raise RuntimeError("synthetic execution death")


async def _die_after_the_trigger(rig: Rig) -> datetime:
    moment = rig.moments[0]
    before = len(rig.world.events)
    with pytest.raises(RuntimeError, match="synthetic execution death"):
        await rig.time.run(rig.service(acks=DiesAfterTheTrigger()).run(moment))
    [triggered] = rig.new_events(before)
    assert triggered.type == MOMENT_TRIGGERED
    [row] = rig.snap_rows()
    assert (row.sent_at, row.given_up_at) == (None, None)  # live: nobody cancelled it
    return _triggered_at(triggered, rig.world.settings)


def _tick_drainer(rig: Rig) -> OutboxDrainer:
    return OutboxDrainer(
        lambda: InMemoryOutboxDrainUnit(rig.world.outbox),
        rig.sender,
        rig.world.clock,
        rig.world.settings,
    )


async def test_a_dead_owner_leaves_no_push_after_the_window(rig: Rig) -> None:
    at = await _die_after_the_trigger(rig)
    rig.world.clock.at = at + timedelta(seconds=rig.world.settings.snap_window_seconds)

    report = await _tick_drainer(rig).drain_once()

    assert report.sent == 0
    assert rig.snap_sent() == []
    [row] = rig.snap_rows()
    assert (row.last_error, row.sent_at) == (WINDOW_CLOSED, None)


async def test_a_dead_owner_push_still_goes_inside_the_window(rig: Rig) -> None:
    at = await _die_after_the_trigger(rig)
    rig.world.clock.at = at + timedelta(seconds=10)

    await _tick_drainer(rig).drain_once()

    assert rig.snap_sent() == [DEVICE]
    [row] = rig.snap_rows()
    assert row.sent_at == at + timedelta(seconds=10)


# --- W15f: the minors F-m6 and RT15 -------------------------------------------------------------


async def test_with_no_device_the_drain_gives_the_push_up(rig: Rig) -> None:
    rig.world.outbox.devices[rig.pair.a] = []
    await rig.time.run(rig.service().run(rig.moments[0]))
    [row] = rig.snap_rows()
    assert (row.last_error, row.sent_at) == (NO_DEVICE, None)
    assert rig.snap_sent() == []


async def test_a_pass_reports_a_lost_and_a_skipped_moment(rig: Rig) -> None:
    t0 = rig.world.clock.now()
    taken = _at(rig.moments[0], 41, t0 + timedelta(seconds=30))
    ended = replace(_at(rig.moments[0], 42, t0 + timedelta(seconds=40)), session_ended_at=t0)
    # Another execution already wrote the taken moment's snap_now row (its first-writer marker).
    await rig.world.outbox.insert(
        OutboxMessage(
            id=uuid.UUID(int=0xF15F0099),
            user_id=taken.owner_id,
            kind="snap_now",
            payload={"body": "synthetic body", "tz": "Europe/Copenhagen", "quiet": "exempt"},
            send_after=t0,
            dedupe_key=f"snap_now:{taken.moment_id}:{taken.owner_id}",
            created_at=t0,
        )
    )
    moment_pass = MomentPass(
        store=ListedMoments([taken, ended]),
        service=rig.service(),
        clock=rig.world.clock,
        settings=rig.world.settings,
        sleep=rig.time.sleep,
    )

    [report] = await rig.time.run(moment_pass.run_once())

    assert report.line() == (
        "moment: pass due=2 triggered=0 missed=0 lost=1 skipped_ended=1 cut=0 relayed=0"
    )


# --- W15f round 2 (review r1 F-M1, F-m1, F-m2, F-m3) --------------------------------------------


@dataclass
class FailingReads(UnfiredMoments):
    """The due read failing on the listed read numbers (1-based), as a dropped connection would."""

    fail_on: frozenset[int] = frozenset()

    async def due_moments(self, start: datetime, end: datetime) -> Sequence[DueMoment]:
        if len(self.windows) + 1 in self.fail_on:
            self.windows.append((start, end))
            raise ConnectionError("synthetic read failure")
        return await super().due_moments(start, end)


@dataclass
class RecordingWake:
    clock: SettableClock
    rings: list[datetime] = field(default_factory=list)

    async def wake(self) -> None:
        self.rings.append(self.clock.now())


async def test_a_failed_reread_mid_pass_keeps_the_moments_in_flight(rig: Rig) -> None:
    # F-M1 (RT1, RT12, RT20): reads 2 and 3 fail while moment M waits for its fire_at. M still
    # fires, keeps its window and gets its missed record; the report names the failures by class.
    t0 = rig.world.clock.now()
    moment = _at(rig.moments[0], 50, t0 + timedelta(seconds=60))
    store = FailingReads(rig.world, [moment], fail_on=frozenset({2, 3}))
    moment_pass = MomentPass(
        store=store,
        service=rig.service(),
        clock=rig.world.clock,
        settings=rig.world.settings,
        sleep=rig.time.sleep,
    )
    before = len(rig.world.events)

    [report] = await rig.time.run(moment_pass.run_once())

    assert _types_of(rig, before, moment) == [MOMENT_TRIGGERED, MOMENT_MISSED]
    assert report == PassReport(
        due=1, triggered=1, missed=1, failures=("ConnectionError", "ConnectionError")
    )
    assert "synthetic" not in report.line()
    assert len(store.windows) > 3  # the pass kept reading after the failures


async def test_a_moment_whose_task_failed_before_its_trigger_is_relayed(
    rig: Rig, monkeypatch: pytest.MonkeyPatch
) -> None:
    # F-m1 (RT3): the task raised before its trigger committed, so the moment is still due and
    # the relay rings for it.
    t0 = rig.world.clock.now()
    moment = _at(rig.moments[0], 51, t0 + timedelta(seconds=20))
    service = rig.service()

    async def fails(m: DueMoment, *, deadline: datetime | None = None) -> MomentOutcome:
        raise LookupError("synthetic failure before the trigger")

    monkeypatch.setattr(service, "run", fails)
    wake = RecordingWake(rig.world.clock)
    moment_pass = MomentPass(
        store=UnfiredMoments(rig.world, [moment]),
        service=service,
        clock=rig.world.clock,
        settings=rig.world.settings,
        sleep=rig.time.sleep,
        wake=wake,
    )

    [report] = await rig.time.run(moment_pass.run_once())

    assert report == PassReport(due=1, relayed=1, failures=("LookupError",))
    assert len(wake.rings) == 1


async def test_a_failed_drain_after_the_trigger_still_writes_the_missed_record(
    rig: Rig, monkeypatch: pytest.MonkeyPatch
) -> None:
    # F-m2 (RT4): a transient outbox error after the trigger committed ends nothing; the window
    # and the missed record follow, and the log names the error by class only.
    service = rig.service()
    assert rig.drainer is not None

    async def broken() -> DrainReport:
        raise ConnectionError("synthetic drain failure")

    monkeypatch.setattr(rig.drainer, "drain_once", broken)
    before = len(rig.world.events)

    [outcome] = await rig.time.run(service.run(rig.moments[0]))

    assert outcome is MomentOutcome.TRIGGERED_MISSED
    assert [e.type for e in rig.new_events(before)] == [MOMENT_TRIGGERED, MOMENT_MISSED]
    assert "moment: outbox call failed ConnectionError" in rig.logs
    assert not any("synthetic" in line for line in rig.logs)


@pytest.mark.parametrize(("acked", "failed_calls"), [(True, 2), (False, 1)])
async def test_a_failed_give_up_is_named_by_class_and_the_run_goes_on(
    rig: Rig, monkeypatch: pytest.MonkeyPatch, acked: bool, failed_calls: int
) -> None:
    # RT32 (W15j): a give-up that raises, at the foreground ack and at the window's close, ends
    # nothing; the run keeps its window and writes its missed record, as when the give-up works.
    service = rig.service(acks=AlwaysAcks() if acked else None)
    assert rig.drainer is not None

    async def broken(record_id: uuid.UUID, code: str) -> bool:
        raise ConnectionError("synthetic give-up failure")

    monkeypatch.setattr(rig.drainer, "give_up", broken)
    before = len(rig.world.events)

    [outcome] = await rig.time.run(service.run(rig.moments[0]))

    assert outcome is MomentOutcome.TRIGGERED_MISSED
    assert [e.type for e in rig.new_events(before)] == [MOMENT_TRIGGERED, MOMENT_MISSED]
    assert rig.logs.count("moment: outbox call failed ConnectionError") == failed_calls
    assert not any("synthetic" in line for line in rig.logs)


@dataclass
class BreaksAfter(UnfiredMoments):
    """The due read fails once ``last`` has fired, so the relay's closing read fails too."""

    last: DueMoment | None = None

    async def due_moments(self, start: datetime, end: datetime) -> Sequence[DueMoment]:
        if self.last is not None and self._fired(self.last):
            raise ConnectionError("synthetic relay read failure")
        return await super().due_moments(start, end)


async def test_a_failed_relay_read_is_named_by_class_and_rings_nothing(rig: Rig) -> None:
    # RT31 (W15j): the relay's own due read raises at the pass's end. The pass still reports,
    # does not ring, and names the failure by class only.
    s = rig.world.settings
    t0 = rig.world.clock.now()
    deadline = t0 + timedelta(
        seconds=s.moment_replica_timeout_seconds - s.moment_pass_margin_seconds
    )
    early = _at(rig.moments[0], 33, t0 + timedelta(seconds=100))
    tail = _at(rig.moments[0], 34, deadline - timedelta(seconds=60))
    after = _at(rig.moments[0], 35, deadline)  # would make a working relay ring
    wake = RecordingWake(rig.world.clock)
    moment_pass = MomentPass(
        store=BreaksAfter(rig.world, [early, tail, after], last=tail),
        service=rig.service(),
        clock=rig.world.clock,
        settings=s,
        sleep=rig.time.sleep,
        wake=wake,
    )

    [report] = await rig.time.run(moment_pass.run_once())

    assert (report.due, report.triggered, report.relayed) == (2, 2, 0)
    assert report.failures and set(report.failures) == {"ConnectionError"}
    assert wake.rings == []
    assert "synthetic" not in report.line()


async def test_an_ended_session_moment_starts_exactly_one_execution(rig: Rig) -> None:
    # F-m3 (RT13, deviation 1): the ended session's moment stays scheduled and is read again,
    # but the pass handled it, so the relay does not ring and executions do not chain.
    t0 = rig.world.clock.now()
    ended = replace(_at(rig.moments[0], 52, t0 + timedelta(seconds=10)), session_ended_at=t0)
    scaler = FakeScaler(rig, UnfiredMoments(rig.world, [ended]))

    await scaler.wake()
    await rig.time.run(scaler.run(until=t0 + timedelta(seconds=300)))

    [execution] = scaler.executions
    assert execution.report == PassReport(due=1, skipped_ended=1)
    assert scaler.rings == [t0]


# --- W14a integration round 3 rework (F-M1, F-m2): a held warm run never holds a moment --------


class HeldRun:
    """A media run that never ends on its own: a storage call that hangs."""

    def __init__(self) -> None:
        self.calls = 0
        self.cancelled = False

    async def run_once(self) -> MediaReport:
        self.calls += 1
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            self.cancelled = True
            raise
        raise AssertionError("unreachable")  # pragma: no cover


async def test_a_held_warm_run_neither_delays_the_window_nor_outlives_the_pass(rig: Rig) -> None:
    s = rig.world.settings
    sender_fails = [RuntimeError("synthetic transient failure")] * 9
    rig.sender = RecordingPushSender(script=sender_fails)  # the row is still unsent at the close
    run = HeldRun()
    # No wake-up here: its post is a real thread, which the virtual clock cannot wait on; the
    # re-wake after an abandoned run is pinned in tests/app/test_warm_media.py.
    warm = WarmMedia(run, wakeup=None, clock=rig.world.clock, settings=s, sleep=rig.time.sleep)
    asked_at: list[datetime] = []

    class Late(Probe):
        async def captured(self, moment_id: uuid.UUID) -> bool:
            asked_at.append(rig.world.clock.now())
            return False

    t0 = rig.world.clock.now()
    deadline = t0 + timedelta(
        seconds=s.moment_replica_timeout_seconds - s.moment_pass_margin_seconds
    )
    moment = _at(rig.moments[0], 30, t0 + timedelta(seconds=60))
    before = len(rig.world.events)
    moment_pass = MomentPass(
        store=UnfiredMoments(rig.world, [moment]),
        service=rig.service(probe=Late(), warm=warm),
        clock=rig.world.clock,
        settings=s,
        sleep=rig.time.sleep,
    )

    [report] = await rig.time.run(moment_pass.run_once())

    assert run.calls == 1  # single flight: one held run for the whole window
    # The window's give-up and the probe came on time, as with no warm run at all.
    [row] = rig.snap_rows()
    assert (row.last_error, row.sent_at) == (WINDOW_CLOSED, None)
    at = _triggered_at(rig.new_events(before)[0], s)
    window = timedelta(seconds=s.snap_window_seconds + s.snap_upload_grace_seconds)
    assert asked_at == [at + window]
    assert _types_of(rig, before, moment) == [MOMENT_TRIGGERED, MOMENT_MISSED]
    assert report == PassReport(due=1, triggered=1, missed=1)
    # The pass settled the run by its deadline: it waited for it, then abandoned it there.
    assert rig.world.clock.now() == deadline
    assert run.cancelled
    assert not warm.in_flight
