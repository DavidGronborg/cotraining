"""The moment job's fire, ack wait, push, window and missed record (W15b, wp4-moment-job; E4-5).

Timing (W15b decision 1, ADR-01 as amended by the S-2 result of 2026-12-29). A delayed queue
message cannot time a moment: the KEDA rule starts an execution about 2 s after the put, whatever
the message's visibility. So the queue is only a doorbell (``cotraining.app.moment.wake``) and the
execution times each moment itself: ``MomentPass`` reads the due moments as ``ct_jobs`` and runs
each as its own asyncio task, which sleeps in bounded steps of ``moment_wait_step_seconds``,
re-reading the injected ``Clock`` at every step, until ``fire_at``. A suspended or slow sleep is
corrected at the next step; a late start triggers at once, and the window runs from the actual
trigger (ADR-01 Consequences). ``fire_at`` leaves its ``SecretInstant`` only in that wait, in the
pass's admission check and in the domain's ``Trigger`` check, and the log line carries the
lateness, never the instant.

Coverage while an execution runs (W15f, wp4-moment-job-r1; review F-C1). A ring made while an
execution runs starts nothing (S-2's raw file), so the running execution is the coverage: it
re-reads the due window every ``moment_reread_seconds`` and admits each new moment whose
``fire_at`` is at or before its admission limit (its deadline less ``foreground_ack_seconds``).
Its deadline is ``moment_replica_timeout_seconds - moment_pass_margin_seconds`` after its start;
a moment whose window or grace would outlive it is cut there (``CUT``: fired and pushed, no
probe and no ``moment_missed``). At its end the execution rings the doorbell once when a moment
it did not take is still due (the relay), so the next execution starts as it stops. An execution
that has nothing to run lingers ``moment_wake_ttl_seconds`` before it ends, so the message that
woke it has expired and cannot start an empty execution again.

The trigger command (one ``run_command``, AC-X2) re-reads the session under its week's row lock
(``locked_session``, the lock End takes), refuses a session that is no longer live
(``may_send_snap_now``, AC-7.6), applies ``snap_moment.decide(Trigger)``, enqueues the
``snap_now`` push through ``enqueue_push`` with the ``exempt`` policy ``notify.POLICY`` gives it,
due ``foreground_ack_seconds`` after the trigger and expiring at the window's end (the drain
refuses it after that, whoever owns it; W15f, F-M1), and returns ``moment_triggered`` (ids and
``window_ends_at``; never ``fire_at``, a count or the seq). The outbox row's UNIQUE
``dedupe_key`` ``snap_now:<moment>:<owner>`` is the first-writer-wins (W15b decision 4): a second
execution, concurrent or later, finds the key taken, raises ``MomentConflict`` and rolls back with
no event and no row, so the moment fires once under at-least-once execution (AC-X3, AC-7.6).

Then the owner of the moment waits the foreground ack (``AckWaiter``; ``NeverAcks`` until the live
channel publishes ``moment.ack``, W15b decision 6): on an ack it gives its own row up
(``foreground_acked``), else it drains the outbox itself (the tick drains only once per beat). It
waits out the window, calling the ``WarmProcessor`` each step (ADR-03; it never waits for the run
it starts, and the pass settles it by its deadline, W14a round 3), gives the row up at the
window's close if it is still unsent (``window_closed``), and after ``snap_upload_grace_seconds``
writes ``moment_missed`` (``window_expired``, AC-4.10) unless the ``CaptureProbe`` finds a capture.
State lives in the outbox row and the event log only: no migration (W15b decision 4).
"""

from __future__ import annotations

import asyncio
from collections import Counter
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from uuid import UUID

from cotraining.app.checkin.commands import locked_session, other_member
from cotraining.app.events import NewEvent, run_command
from cotraining.app.outbox import FOREGROUND_ACKED, WINDOW_CLOSED, OutboxDrainer, enqueue_push
from cotraining.app.planning.tick import partner_name, recipient_lang
from cotraining.app.ports import (
    AckWaiter,
    CaptureProbe,
    Clock,
    DueMoment,
    IdSource,
    MomentJobStore,
    MomentWake,
    PlannedSessionRecord,
    UnitOfWork,
    WarmProcessor,
)
from cotraining.domain import notify, snap_moment
from cotraining.domain.planned_session import SessionStatus
from cotraining.domain.push_copy import Trigger as PushTrigger
from cotraining.domain.state_machine import Transitioned
from cotraining.settings import Settings

type Sleep = Callable[[float], Awaitable[None]]

MOMENT_TRIGGERED = snap_moment.MomentEventKind.MOMENT_TRIGGERED.value
MOMENT_MISSED = snap_moment.MomentEventKind.MOMENT_MISSED.value


def _log(message: str) -> None:
    print(message, flush=True)


class MomentConflict(Exception):
    """Another execution owns the moment (its ``snap_now`` key is taken), or the domain refused
    the trigger: the command rolls back and writes nothing."""


class _SessionEnded(Exception):
    """The session is no longer live: the command rolls back and writes nothing (AC-7.6)."""


class MomentOutcome(StrEnum):
    TRIGGERED = "triggered"  # fired; a capture (or no probe answer yet) closed the window
    TRIGGERED_MISSED = "missed"  # fired, and the window closed with no capture: moment_missed
    LOST = "lost"  # another execution fired it
    SKIPPED_ENDED = "skipped_ended"  # its session ended first: nothing written
    CUT = "cut"  # fired; the pass's deadline came before its window and grace ended (W15f)


async def sleep_until(clock: Clock, sleep: Sleep, until: datetime, step: float) -> None:
    """Sleep in steps of at most ``step`` seconds, re-reading ``clock`` each step, until
    ``clock.now() >= until``. Returns at once when ``until`` has passed."""
    while True:
        remaining = (until - clock.now()).total_seconds()
        if remaining <= 0:
            return
        await sleep(min(step, remaining))


class NeverAcks:
    """The production ``AckWaiter`` until the live channel publishes ``moment.ack`` (W15b decision
    6): it waits until ``until`` and answers no ack, so the snap-now push always goes."""

    def __init__(self, clock: Clock, settings: Settings, sleep: Sleep = asyncio.sleep) -> None:
        self._clock = clock
        self._settings = settings
        self._sleep = sleep

    async def wait(self, moment_id: UUID, until: datetime) -> bool:
        await sleep_until(self._clock, self._sleep, until, self._settings.moment_wait_step_seconds)
        return False


class NoCaptureYet:
    """A ``CaptureProbe`` that finds no capture, so every window is missed: the test double.
    Production wires ``cotraining.adapters.db.captures.SqlCaptureProbe`` over ``snaps`` since
    integration round 3 of ``wp4-media-pipeline`` (W15b decision 7; DECISIONS W14a item 22)."""

    async def captured(self, moment_id: UUID) -> bool:
        return False


class NoWarmProcessing:
    """A ``WarmProcessor`` that does nothing: the fallback when ``build_moment_pass`` has no
    storage account, and the test double. With one, production wires
    ``cotraining.app.snaps.warm.WarmMedia`` (ADR-03; W15b decision 8; DECISIONS W14a item 22);
    the media job stays the backstop."""

    async def process(self, moment_id: UUID) -> None:
        return None

    async def settle(self, until: datetime) -> None:
        return None


def _ended_at(session: PlannedSessionRecord, now: datetime) -> datetime | None:
    """When the session stopped being live, for ``may_send_snap_now``; ``None`` while live."""
    if session.ended_at is not None:
        return session.ended_at
    if session.status != SessionStatus.LIVE.value:
        return session.missed_at if session.missed_at is not None else now
    return None


@dataclass(frozen=True, slots=True)
class _Fired:
    message_id: UUID
    at: datetime
    window_ends_at: datetime


class MomentService:
    """Fires one moment and sees it through its window. ``probe`` and ``acks`` have no default: a
    missed record after a capture would be wrong, so the caller must say how it learns of one."""

    def __init__(
        self,
        *,
        uow_factory: Callable[[], UnitOfWork],
        drainer: OutboxDrainer | None,
        clock: Clock,
        ids: IdSource,
        settings: Settings,
        acks: AckWaiter,
        probe: CaptureProbe,
        warm: WarmProcessor,
        sleep: Sleep = asyncio.sleep,
        log: Callable[[str], None] = _log,
    ) -> None:
        self._uow_factory = uow_factory
        self._drainer = drainer
        self._clock = clock
        self._ids = ids
        self._settings = settings
        self._acks = acks
        self._probe = probe
        self._warm = warm
        self._sleep = sleep
        self._log = log

    async def run(self, moment: DueMoment, *, deadline: datetime | None = None) -> MomentOutcome:
        """Wait to ``fire_at``, trigger, wait the ack, drain, keep the window, record a miss.

        With a ``deadline`` (the pass's end, W15f) the run ends by it: the row is given up at the
        window's close or the deadline, whichever comes first, and a grace that would end after
        the deadline is cut there (``CUT``), with no probe and no missed record."""
        if moment.session_ended_at is not None:
            return MomentOutcome.SKIPPED_ENDED
        step = self._settings.moment_wait_step_seconds
        await sleep_until(self._clock, self._sleep, moment.fire_at.reveal(), step)
        try:
            fired = await self._trigger(moment)
        except MomentConflict:
            return MomentOutcome.LOST
        except _SessionEnded:
            return MomentOutcome.SKIPPED_ENDED
        lateness = (fired.at - moment.fire_at.reveal()) // timedelta(milliseconds=1)
        self._log(f"moment: triggered lateness_ms={lateness}")

        ack_until = fired.at + timedelta(seconds=self._settings.foreground_ack_seconds)
        acked = await self._acks.wait(moment.moment_id, ack_until)
        if self._drainer is not None:
            if acked:
                await self._bookkeep(self._drainer.give_up(fired.message_id, FOREGROUND_ACKED))
            else:
                await self._bookkeep(self._drainer.drain_once())

        closes = fired.window_ends_at if deadline is None else min(fired.window_ends_at, deadline)
        await self._keep_warm(moment.moment_id, closes)
        if self._drainer is not None:  # a retry must not invite a capture after the window
            await self._bookkeep(self._drainer.give_up(fired.message_id, WINDOW_CLOSED))
        grace = timedelta(seconds=self._settings.snap_upload_grace_seconds)
        if deadline is not None and deadline < fired.window_ends_at + grace:
            await self._keep_warm(moment.moment_id, deadline)
            return MomentOutcome.CUT
        await self._keep_warm(moment.moment_id, fired.window_ends_at + grace)
        if await self._probe.captured(moment.moment_id):
            return MomentOutcome.TRIGGERED
        await self._missed(moment, fired)
        return MomentOutcome.TRIGGERED_MISSED

    async def _bookkeep(self, call: Awaitable[object]) -> None:
        """Run one outbox call after the trigger committed. A failure is logged by class name
        only (T7) and the run goes on to its window and missed record (W15f r2, F-m2): the
        tick's drain and the payload's ``expires_at`` cover the row."""
        try:
            await call
        except Exception as error:
            self._log(f"moment: outbox call failed {type(error).__name__}")

    async def settle(self, until: datetime) -> None:
        """End or abandon the warm processor's work by ``until`` (the pass's deadline), after
        every moment's task has ended. A failure is logged by class name only (T7)."""
        try:
            await self._warm.settle(until)
        except Exception as error:
            self._log(f"moment: warm settle failed {type(error).__name__}")

    async def _keep_warm(self, moment_id: UUID, until: datetime) -> None:
        step = self._settings.moment_wait_step_seconds
        while True:
            remaining = (until - self._clock.now()).total_seconds()
            if remaining <= 0:
                return
            await self._warm.process(moment_id)
            await self._sleep(min(step, remaining))

    def _state(self, moment: DueMoment) -> snap_moment.SnapMomentState:
        return snap_moment.SnapMomentState(
            moment_id=str(moment.moment_id),
            session_id=str(moment.session_id),
            status=snap_moment.MomentStatus.SCHEDULED,
            fire_at=moment.fire_at,
        )

    async def _trigger(self, moment: DueMoment) -> _Fired:
        message_id = self._ids.new_id()

        async def handler(uow: UnitOfWork) -> tuple[_Fired, NewEvent]:
            now = self._clock.now()
            session, _week, pact = await locked_session(uow.planning, moment.session_id)
            if not notify.may_send_snap_now(
                session_ended_at=_ended_at(session, now), already_sent_for_moment=False
            ):
                raise _SessionEnded
            owner = pact.member(moment.owner_id)
            if owner is None or session.user_id != moment.owner_id:
                raise _SessionEnded
            decision = snap_moment.decide(
                self._state(moment), snap_moment.Trigger(at=now), self._settings
            )
            event = decision.events[0] if isinstance(decision, Transitioned) else None
            if not isinstance(event, snap_moment.MomentTriggered):
                raise MomentConflict
            lang = recipient_lang(owner)
            queued = await enqueue_push(
                uow,
                message_id=message_id,
                trigger=PushTrigger.snap_now,
                entity_id=moment.moment_id,
                recipient=owner,
                lang=lang,
                variant_index=await uow.outbox.count_kind(owner.id, PushTrigger.snap_now.value),
                partner_first_name=partner_name(other_member(pact, owner.id), lang),
                due_at=now + timedelta(seconds=self._settings.foreground_ack_seconds),
                policy=notify.POLICY[PushTrigger.snap_now].quiet,
                now=now,
                settings=self._settings,
                expires_at=event.window_ends_at,
            )
            if not queued:  # the key is taken: another execution fired this moment
                raise MomentConflict
            fired = _Fired(message_id=message_id, at=now, window_ends_at=event.window_ends_at)
            return fired, NewEvent(
                MOMENT_TRIGGERED,
                pact.id,
                None,
                {
                    "moment_id": str(moment.moment_id),
                    "session_id": str(moment.session_id),
                    "window_ends_at": event.window_ends_at.isoformat(),
                },
            )

        fired, _seq = await run_command(self._uow_factory, self._clock, handler)
        return fired

    async def _missed(self, moment: DueMoment, fired: _Fired) -> None:
        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            triggered = snap_moment.SnapMomentState(
                moment_id=str(moment.moment_id),
                session_id=str(moment.session_id),
                status=snap_moment.MomentStatus.TRIGGERED,
                fire_at=moment.fire_at,
                window_ends_at=fired.window_ends_at,
            )
            decision = snap_moment.decide(
                triggered, snap_moment.ExpireWindow(at=self._clock.now()), self._settings
            )
            event = decision.events[0] if isinstance(decision, Transitioned) else None
            if not isinstance(event, snap_moment.MomentMissed):  # pragma: no cover - waited out
                raise MomentConflict
            return None, NewEvent(
                MOMENT_MISSED,
                moment.pact_id,
                None,
                {
                    "moment_id": str(moment.moment_id),
                    "session_id": str(moment.session_id),
                    "reason": event.reason.value,
                },
            )

        await run_command(self._uow_factory, self._clock, handler)


@dataclass(frozen=True, slots=True)
class PassReport:
    """What one execution did: counts by outcome, the relay ring, and failures by exception class
    name."""

    due: int = 0
    triggered: int = 0
    missed: int = 0
    lost: int = 0
    skipped_ended: int = 0
    cut: int = 0
    relayed: int = 0
    failures: tuple[str, ...] = ()

    def line(self) -> str:
        text = (
            f"moment: pass due={self.due} triggered={self.triggered} missed={self.missed} "
            f"lost={self.lost} skipped_ended={self.skipped_ended} cut={self.cut} "
            f"relayed={self.relayed}"
        )
        return text + (" failures=" + ",".join(self.failures) if self.failures else "")


class MomentPass:
    """One execution of the moment job, a rolling pass (W15f): re-read the moments due inside the
    horizon every ``moment_reread_seconds`` and run each new one as its own task, so moments of
    two sessions close together both fire on time and a moment drawn while the execution runs is
    taken on. It admits a moment whose ``fire_at`` is at or before its admission limit, ends by
    its deadline, rings ``wake`` once at its end when a moment it did not take is still due (the
    relay), and with nothing to run ends after ``moment_wake_ttl_seconds`` (the linger)."""

    def __init__(
        self,
        *,
        store: MomentJobStore,
        service: MomentService,
        clock: Clock,
        settings: Settings,
        sleep: Sleep = asyncio.sleep,
        wake: MomentWake | None = None,
    ) -> None:
        self._store = store
        self._service = service
        self._clock = clock
        self._settings = settings
        self._sleep = sleep
        self._wake = wake

    @property
    def wake(self) -> MomentWake | None:
        """The doorbell the relay rings; ``None`` when the queue is not configured."""
        return self._wake

    def _window(self, now: datetime) -> tuple[datetime, datetime]:
        s = self._settings
        return (
            now - timedelta(seconds=s.moment_late_catchup_seconds),
            now + timedelta(seconds=s.moment_horizon_seconds),
        )

    async def run_once(self) -> PassReport:
        s = self._settings
        started = self._clock.now()
        deadline = started + timedelta(
            seconds=s.moment_replica_timeout_seconds - s.moment_pass_margin_seconds
        )
        admit_until = deadline - timedelta(seconds=s.foreground_ack_seconds)
        linger = timedelta(seconds=s.moment_wake_ttl_seconds)
        taken: set[UUID] = set()
        tasks: list[tuple[UUID, asyncio.Task[MomentOutcome]]] = []
        failures: list[str] = []
        idle_since: datetime | None = None
        while True:
            now = self._clock.now()
            if now > admit_until:
                break
            try:
                moments: Sequence[DueMoment] = await self._store.due_moments(*self._window(now))
            except Exception as error:  # a failed re-read never drops the tasks in flight (r2)
                failures.append(type(error).__name__)  # named by class only (T7)
                moments = ()
            for moment in moments:
                if moment.moment_id in taken or moment.fire_at.reveal() > admit_until:
                    continue
                taken.add(moment.moment_id)
                task = asyncio.ensure_future(self._service.run(moment, deadline=deadline))
                tasks.append((moment.moment_id, task))
            if any(not task.done() for _, task in tasks):
                idle_since = None
            elif idle_since is None:
                idle_since = now
            if idle_since is not None and now - idle_since >= linger:
                break
            await self._sleep(min(s.moment_reread_seconds, (deadline - now).total_seconds()))
        results = await asyncio.gather(*(task for _, task in tasks), return_exceptions=True)
        await self._service.settle(deadline)  # no warm run outlives the pass (W14a r3, F-M1)
        outcomes: Counter[MomentOutcome] = Counter()
        handled: set[UUID] = set()
        for (moment_id, _), result in zip(tasks, results, strict=True):
            if isinstance(result, MomentOutcome):
                outcomes[result] += 1
                handled.add(moment_id)
            else:  # named by class only: never a message, an id or an instant (T7)
                failures.append(type(result).__name__)
        # A moment whose task raised is not handled: if it is still due (it failed before its
        # trigger committed), the relay rings for it (r2, F-m1).
        relayed = await self._relay(handled, failures)
        fired = (
            outcomes[MomentOutcome.TRIGGERED]
            + outcomes[MomentOutcome.TRIGGERED_MISSED]
            + outcomes[MomentOutcome.CUT]
        )
        return PassReport(
            due=len(taken),
            triggered=fired,
            missed=outcomes[MomentOutcome.TRIGGERED_MISSED],
            lost=outcomes[MomentOutcome.LOST],
            skipped_ended=outcomes[MomentOutcome.SKIPPED_ENDED],
            cut=outcomes[MomentOutcome.CUT],
            relayed=relayed,
            failures=tuple(sorted(failures)),
        )

    async def _relay(self, handled: set[UUID], failures: list[str]) -> int:
        """Ring once when a moment this pass did not handle is still due; 1 when it rang. A
        moment it handled (fired, cut, lost or skipped as ended) never rings, so an ended
        session's moment that stays ``scheduled`` cannot chain executions; a moment whose task
        raised before its trigger committed is still due and rings."""
        if self._wake is None:
            return 0
        try:
            due = await self._store.due_moments(*self._window(self._clock.now()))
            if not any(moment.moment_id not in handled for moment in due):
                return 0
            await self._wake.wake()
        except Exception as error:  # named by class only: never its text (T7)
            failures.append(type(error).__name__)
            return 0
        return 1
