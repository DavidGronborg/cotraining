"""The tick's reminder step (W12a, wp7-triggers-nudges; AC-7.2): the schedule-driven triggers.

Each beat lists the reminders whose window (``cotraining.domain.notify``) is open now: due, and not
yet past its catch-up bound. Then it runs one ``run_command`` per reminder and recipient, which
re-reads its rows under the week's row lock (the same lock the check-in and planning commands
take), checks that the reminder still applies, enqueues it through
``cotraining.app.outbox.enqueue_push`` with the trigger's quiet policy from ``notify.POLICY`` and
returns one ``reminder_queued`` event (ids only). A ``hold`` reminder that falls due inside the
recipient's quiet hours is enqueued only when their end still lies before the window's catch-up
bound (``Window.sendable_at``); a 05:30 ``slot_starting`` for a 06:00 slot is never enqueued, since
07:00 is past its slot (review F-M1). A reminder that no longer applies, or whose
dedupe key is taken (it was queued before), raises ``PlanningConflict`` and rolls the command back
with no event: a no-op, so a second beat at the same instant changes nothing (AC-X3). A command
that raises anything else is rolled back, counted by its exception class in ``take_failures()``
and skipped, so it never stops the reminders behind it; the next beat retries it (W12a decision 2,
round 2 F-M1).

The conditions are judged when the reminder falls due, never at its cause, because the outbox
cannot withdraw a row (a rescheduled or started session must not get a stale reminder):

- ``plan_not_set`` (self): a current member with no plan for the coming week, at each
  ``plan_reminder_minutes`` on the lock's day, until the lock; one key per reminder time;
- ``slot_starting`` (self), ``partner_due`` and ``slot_overdue`` (partner): a planned session not
  started, before, at and ``callout_after_minutes`` after its slot start;
- ``day_ending`` (self): a session without proof (planned, due or disputed) on its day, at 20:00
  or at the slot start when that is later;
- ``verification_pending`` (verifier): a submitted session, each ``verify_reminder_hours`` after
  its end, until the automatic approval; one key per reminder and re-proof;
- ``rescue_expiring`` (partner): a missed session whose rescue is still open, the lead before its
  window ends;
- ``week_closed`` (both): a closed week, on the Monday morning after it, also the final week of a
  pact completed since (W12a round 1, RT1).

Rescue rows (``rescue_of`` set) get no slot or day reminder: they are due at once when claimed.
The copy rotates by the recipient's earlier rows of the trigger (``OutboxStore.count_kind``); the
final week of a completed pact rotates only through the ``week_closed`` variants that do not say
a new week starts (round 2, F-m4).
Nothing is sent (D6). The step runs only when the tick has a database (``ct_jobs``); see
``cotraining.composition.build_notify_tick``.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from cotraining.app.checkin.commands import locked_session, other_member, require_open
from cotraining.app.checkin.rescue import offer_recipient, rescue_left
from cotraining.app.events import NewEvent, run_command
from cotraining.app.notify.model import REMINDER_QUEUED, NotifyCode
from cotraining.app.outbox import enqueue_push
from cotraining.app.planning.commands import open_week, planning_event, zone
from cotraining.app.planning.model import PlanningCode, PlanningConflict, PlanningNotFound
from cotraining.app.planning.tick import partner_name, recipient_lang
from cotraining.app.ports import (
    Clock,
    IdSource,
    PlannedSessionRecord,
    PlanningMember,
    PlanningPact,
    PlanningStore,
    UnitOfWork,
)
from cotraining.domain import notify
from cotraining.domain.notify import Window
from cotraining.domain.pact import PactStatus
from cotraining.domain.pact_week import WeekStatus
from cotraining.domain.planned_session import SessionStatus
from cotraining.domain.planning import week_in_pact
from cotraining.domain.push_copy import Trigger
from cotraining.domain.zone_time import week_start_date
from cotraining.settings import Settings

_WEEK = timedelta(weeks=1)
# week_closed candidates: weeks closed since the catch-up bound plus this margin, one week, which
# covers a week closed before its Monday morning and a DST shift with room to spare; the window
# still decides each reminder (W12a round 1). A week, not a new number: no settings key for it.
_CLOSE_MARGIN = _WEEK
# A pact completed after its last week closed keeps that week's reminder (RT1); ended gets none.
_WEEK_CLOSED_STATUSES = frozenset({PactStatus.ACTIVE.value, PactStatus.COMPLETED.value})
# The week_closed variants for a completed pact's final week: the third says "A new week starts",
# which a completed pact has none of (round 2, F-m4; push_copy.CATALOGUE[Trigger.week_closed]).
_FINAL_WEEK_VARIANTS = (0, 1)
_NOT_STARTED = (SessionStatus.PLANNED, SessionStatus.DUE)
_WITHOUT_PROOF = (SessionStatus.PLANNED, SessionStatus.DUE, SessionStatus.DISPUTED)

# The session reminders: the statuses a candidate is in, and whom it goes to.
_SESSION_STEPS: dict[Trigger, tuple[tuple[SessionStatus, ...], bool]] = {
    # trigger: (statuses, to the partner rather than the owner)
    Trigger.slot_starting: (_NOT_STARTED, False),
    Trigger.partner_due: (_NOT_STARTED, True),
    Trigger.slot_overdue: (_NOT_STARTED, True),
    Trigger.day_ending: (_WITHOUT_PROOF, False),
    Trigger.verification_pending: ((SessionStatus.SUBMITTED,), True),
}


@dataclass(frozen=True, slots=True)
class _Due:
    """One reminder occasion listed before its command runs; re-checked under the lock."""

    entity_id: UUID  # the session; its recipient is resolved in the command
    occasion: str | None


def _not_due() -> PlanningConflict:
    return PlanningConflict(NotifyCode.NOT_DUE.value)


class NotifyTick:
    """The scheduled reminders; each step returns how many it enqueued; a candidate that raised
    is counted in ``take_failures()`` by class name."""

    def __init__(
        self,
        *,
        uow_factory: Callable[[], UnitOfWork],
        clock: Clock,
        ids: IdSource,
        settings: Settings,
    ) -> None:
        self._uow_factory = uow_factory
        self._clock = clock
        self._ids = ids
        self._settings = settings
        self._failures: list[str] = []

    def take_failures(self) -> list[str]:
        """The exception class names of the candidates that raised since the last call, in order;
        the list is cleared. Class names only, never a message (W12a decision 2)."""
        failures, self._failures = self._failures, []
        return failures

    # --- shared --------------------------------------------------------------------------------

    async def _attempt(
        self, handler: Callable[[UnitOfWork], Awaitable[tuple[None, NewEvent]]]
    ) -> bool:
        try:
            await run_command(self._uow_factory, self._clock, handler)
        except (PlanningConflict, PlanningNotFound):
            return False  # queued before, or no longer due: a no-op
        except Exception as exc:
            # The candidate's command rolled back; the step goes on to the next candidate and the
            # next beat retries this one (CheckInTick._attempt, W12a decision 2; round 2 F-M1).
            self._failures.append(type(exc).__name__)
            return False
        return True

    async def _enqueue(
        self,
        uow: UnitOfWork,
        now: datetime,
        *,
        trigger: Trigger,
        pact: PlanningPact,
        entity_id: UUID,
        recipient: PlanningMember | None,
        about: PlanningMember | None,
        occasion: str | None,
        window: Window,
        variants: tuple[int, ...] = (),
    ) -> NewEvent:
        """Enqueue one reminder and return its event; a taken key refuses the command, and so
        does a release that quiet hours would push to or past the window's bound. ``variants``,
        when given, are the copy indices the rotation runs through instead of all of them."""
        if recipient is None:
            raise PlanningNotFound
        policy = notify.POLICY[trigger].quiet
        tz = ZoneInfo(recipient.timezone)
        if not window.sendable_at(now, tz, policy=policy, settings=self._settings):
            raise _not_due()  # it would go out stale (W12a decision 5)
        lang = recipient_lang(recipient)
        index = await uow.outbox.count_kind(recipient.id, trigger.value)
        if variants:
            index = variants[index % len(variants)]
        written = await enqueue_push(
            uow,
            message_id=self._ids.new_id(),
            trigger=trigger,
            entity_id=entity_id,
            recipient=recipient,
            lang=lang,
            variant_index=index,
            partner_first_name=partner_name(about, lang),
            due_at=now,
            policy=policy,
            now=now,
            settings=self._settings,
            occasion=occasion,
        )
        if not written:
            raise PlanningConflict(NotifyCode.ALREADY_QUEUED.value)
        return planning_event(
            REMINDER_QUEUED,
            pact.id,
            None,
            trigger=trigger.value,
            entity_id=str(entity_id),
            recipient_id=str(recipient.id),
            occasion=occasion,
        )

    async def _pacts_by_week(
        self, store: PlanningStore, sessions: Sequence[PlannedSessionRecord]
    ) -> dict[UUID, PlanningPact]:
        """The pact of each session's week, read once per week."""
        found: dict[UUID, PlanningPact] = {}
        for session in sessions:
            if session.pact_week_id in found:
                continue
            week = await store.get_week(session.pact_week_id)
            pact = None if week is None else await store.pact(week.pact_id)
            if pact is not None:
                found[session.pact_week_id] = pact
        return found

    # --- session reminders -----------------------------------------------------------------------

    def _session_windows(
        self, trigger: Trigger, session: PlannedSessionRecord, pact: PlanningPact
    ) -> list[tuple[str | None, Window]]:
        """The windows of ``trigger`` for ``session``, each with its occasion."""
        settings = self._settings
        if trigger is Trigger.verification_pending:
            if session.ended_at is None:
                return []
            windows = notify.verification_windows(session.ended_at, settings)
            hours = settings.notify_schedule.verify_reminder_hours
            return [
                (f"{session.reproof_count}:{h}", w) for h, w in zip(hours, windows, strict=True)
            ]
        if session.rescue_of is not None:
            return []  # a rescue row is due at once when claimed: no slot or day reminder
        start, day, tz = session.slot_start_at, session.scheduled_day, zone(pact)
        match trigger:
            case Trigger.slot_starting:
                return [(None, notify.slot_starting_window(start, settings))]
            case Trigger.partner_due:
                return [(None, notify.partner_due_window(start, settings))]
            case Trigger.slot_overdue:
                return [(None, notify.slot_overdue_window(start, day, tz, settings))]
            case _:
                return [(None, notify.day_ending_window(start, day, tz, settings))]

    async def _session_step(self, trigger: Trigger) -> int:
        statuses, _ = _SESSION_STEPS[trigger]
        found: list[_Due] = []
        async with self._uow_factory() as uow:
            store = uow.planning
            now = self._clock.now()
            sessions = await store.open_sessions([s.value for s in statuses])
            pacts = await self._pacts_by_week(store, sessions)
            for session in sessions:
                pact = pacts.get(session.pact_week_id)
                if pact is None:
                    continue
                for occasion, window in self._session_windows(trigger, session, pact):
                    if window.open_at(now):
                        found.append(_Due(session.id, occasion))
        done = 0
        for due in found:
            done += await self.remind_session(trigger, due.entity_id, due.occasion)
        return done

    async def remind_session(
        self, trigger: Trigger, session_id: UUID, occasion: str | None
    ) -> bool:
        """One session reminder as one command; false when it no longer applies or was queued."""
        statuses, to_partner = _SESSION_STEPS[trigger]

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            now = self._clock.now()
            session, week, pact = await locked_session(uow.planning, session_id)
            require_open(pact, week)
            if session.status not in {s.value for s in statuses}:
                raise _not_due()
            windows = dict(self._session_windows(trigger, session, pact))
            window = windows.get(occasion)
            if window is None or not window.open_at(now):
                raise _not_due()
            owner = pact.member(session.user_id)
            partner = other_member(pact, session.user_id)
            recipient, about = (partner, owner) if to_partner else (owner, partner)
            event = await self._enqueue(
                uow,
                now,
                trigger=trigger,
                pact=pact,
                entity_id=session.id,
                recipient=recipient,
                about=about,
                occasion=occasion,
                window=window,
            )
            return None, event

        return await self._attempt(handler)

    async def slot_starting(self) -> int:
        """``slot_starting``: the owner, ``slot_lead_minutes`` before a session not started."""
        return await self._session_step(Trigger.slot_starting)

    async def partner_due(self) -> int:
        """``partner_due``: the partner, at the slot start of a session not started."""
        return await self._session_step(Trigger.partner_due)

    async def slot_overdue(self) -> int:
        """``slot_overdue``: the partner, ``callout_after_minutes`` after an unstarted slot."""
        return await self._session_step(Trigger.slot_overdue)

    async def day_ending(self) -> int:
        """``day_ending``: the owner, at ``day_ending_minute`` of a day still without proof."""
        return await self._session_step(Trigger.day_ending)

    async def verification_pending(self) -> int:
        """``verification_pending``: the verifier, each ``verify_reminder_hours`` after a proof."""
        return await self._session_step(Trigger.verification_pending)

    # --- rescue expiring -----------------------------------------------------------------------

    async def rescue_expiring(self) -> int:
        """``rescue_expiring``: the partner, ``rescue_expiring_lead_hours`` before an open rescue
        window of a missed session ends."""
        found: list[UUID] = []
        async with self._uow_factory() as uow:
            now = self._clock.now()
            for session in await uow.planning.open_sessions([SessionStatus.MISSED.value]):
                if session.rescue_of is None and session.missed_at is not None:
                    if notify.rescue_expiring_window(session.missed_at, self._settings).open_at(
                        now
                    ):
                        found.append(session.id)
        done = 0
        for session_id in found:
            done += await self.remind_rescue(session_id)
        return done

    async def remind_rescue(self, session_id: UUID) -> bool:
        """One ``rescue_expiring`` reminder as one command."""

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            session, week, pact = await locked_session(store, session_id)
            require_open(pact, week)
            if session.status != SessionStatus.MISSED.value or session.missed_at is None:
                raise _not_due()
            window = notify.rescue_expiring_window(session.missed_at, self._settings)
            if not window.open_at(now):
                raise _not_due()
            rescues = await store.rescue_sessions(session.pact_week_id)
            if any(r.rescue_of == session.id for r in rescues):
                raise _not_due()  # claimed already
            left = await rescue_left(store, session.pact_week_id, self._settings)
            recipient = offer_recipient(pact, session, left=left)
            if recipient is None:
                raise _not_due()  # no rescue left this week
            event = await self._enqueue(
                uow,
                now,
                trigger=Trigger.rescue_expiring,
                pact=pact,
                entity_id=session.id,
                recipient=recipient,
                about=pact.member(session.user_id),
                occasion=None,
                window=window,
            )
            return None, event

        return await self._attempt(handler)

    # --- plan not set ----------------------------------------------------------------------------

    def _plan_windows(self, pact: PlanningPact, week_start: date) -> list[tuple[str, Window]]:
        minutes = self._settings.notify_schedule.plan_reminder_minutes
        windows = notify.plan_reminder_windows(week_start, zone(pact), self._settings)
        return [(str(m), w) for m, w in zip(minutes, windows, strict=True)]

    def _coming_weeks(self, pact: PlanningPact, now: datetime) -> list[date]:
        if pact.starts_on is None or pact.ends_at is None:
            return []
        current = week_start_date(now, zone(pact))
        return [
            week
            for week in (current, current + _WEEK)
            if week_in_pact(week, pact.starts_on, pact.ends_at, zone(pact))
        ]

    async def plan_not_set(self) -> int:
        """``plan_not_set``: each current member with no plan for a coming week, at each reminder
        time on the lock's day, until the lock."""
        found: list[tuple[UUID, date, UUID, str]] = []
        async with self._uow_factory() as uow:
            store = uow.planning
            now = self._clock.now()
            for pact in await store.active_pacts():
                for week_start in self._coming_weeks(pact, now):
                    open_now = [
                        o for o, w in self._plan_windows(pact, week_start) if w.open_at(now)
                    ]
                    if not open_now:
                        continue
                    week = await store.week(pact.id, week_start)
                    if week is not None and week.status != WeekStatus.PLANNING.value:
                        continue
                    plans = [] if week is None else await store.week_plans(week.id)
                    planned = {p.user_id for p in plans}
                    for member in pact.members:
                        if member.id in planned:
                            continue
                        found.extend((pact.id, week_start, member.id, o) for o in open_now)
        done = 0
        for pact_id, week_start, member_id, occasion in found:
            done += await self.remind_plan(pact_id, week_start, member_id, occasion)
        return done

    async def remind_plan(
        self, pact_id: UUID, week_start: date, member_id: UUID, occasion: str
    ) -> bool:
        """One ``plan_not_set`` reminder as one command; it opens the week row it is keyed by."""

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            pact = await store.pact(pact_id)
            if pact is None:
                raise PlanningNotFound
            if pact.status != PactStatus.ACTIVE.value:
                raise PlanningConflict(PlanningCode.PACT_NOT_ACTIVE.value)
            member = pact.member(member_id)
            if member is None or week_start not in self._coming_weeks(pact, now):
                raise _not_due()
            window = dict(self._plan_windows(pact, week_start)).get(occasion)
            if window is None or not window.open_at(now):
                raise _not_due()
            week = await open_week(store, self._ids, pact, week_start, now, self._settings)
            if week.status != WeekStatus.PLANNING.value:
                raise PlanningConflict(PlanningCode.WEEK_NOT_PLANNING.value)
            if any(p.user_id == member_id for p in await store.week_plans(week.id)):
                raise PlanningConflict(PlanningCode.ALREADY_PLANNED.value)
            event = await self._enqueue(
                uow,
                now,
                trigger=Trigger.plan_not_set,
                pact=pact,
                entity_id=week.id,
                recipient=member,
                about=other_member(pact, member_id),
                occasion=occasion,
                window=window,
            )
            return None, event

        return await self._attempt(handler)

    # --- week closed -----------------------------------------------------------------------------

    async def week_closed(self) -> int:
        """``week_closed``: both members, on the Monday morning after a closed week, also when the
        week was the last and the pact has completed since (RT1)."""
        found: list[tuple[UUID, UUID]] = []
        async with self._uow_factory() as uow:
            store = uow.planning
            now = self._clock.now()
            late = timedelta(hours=self._settings.notify_schedule.week_closed_late_hours)
            since = now - late - _CLOSE_MARGIN
            for pact in await store.pacts_with_week_closed_since(since):
                for week in await store.pact_weeks(pact.id):
                    if week.closed_at is None:
                        continue
                    window = notify.week_closed_window(
                        week.week_start, week.closed_at, zone(pact), self._settings
                    )
                    if window.open_at(now):
                        found.extend((week.id, member.id) for member in pact.members)
        done = 0
        for week_id, member_id in found:
            done += await self.remind_week_closed(week_id, member_id)
        return done

    async def remind_week_closed(self, week_id: UUID, member_id: UUID) -> bool:
        """One ``week_closed`` reminder for one member as one command."""

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            week = await store.lock_week(week_id)
            pact = None if week is None else await store.pact(week.pact_id)
            if week is None or pact is None:
                raise PlanningNotFound
            if pact.status not in _WEEK_CLOSED_STATUSES:
                raise PlanningConflict(PlanningCode.PACT_NOT_ACTIVE.value)
            if week.closed_at is None:
                raise _not_due()
            window = notify.week_closed_window(
                week.week_start, week.closed_at, zone(pact), self._settings
            )
            if not window.open_at(now):
                raise _not_due()
            event = await self._enqueue(
                uow,
                now,
                trigger=Trigger.week_closed,
                pact=pact,
                entity_id=week.id,
                recipient=pact.member(member_id),
                about=other_member(pact, member_id),
                occasion=None,
                window=window,
                variants=(
                    _FINAL_WEEK_VARIANTS if pact.status == PactStatus.COMPLETED.value else ()
                ),
            )
            return None, event

        return await self._attempt(handler)

    # --- the beat ------------------------------------------------------------------------------

    def steps(self) -> tuple[tuple[str, Callable[[], Awaitable[int]]], ...]:
        """The reminder steps in the order the beat runs them, each with its log name."""
        return (
            ("plan_not_set", self.plan_not_set),
            ("slot_starting", self.slot_starting),
            ("partner_due", self.partner_due),
            ("slot_overdue", self.slot_overdue),
            ("day_ending", self.day_ending),
            ("verification_pending", self.verification_pending),
            ("rescue_expiring", self.rescue_expiring),
            ("week_closed", self.week_closed),
        )
