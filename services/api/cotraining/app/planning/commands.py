"""The planning commands and reads (W6, wp3-planning-api). Each command makes one ``run_command``.

A command reads the pact and its members through ``uow.planning``, creates the week's row if it
is the first to need it, row-locks the week (``lock_week``), re-checks membership, decides with the
pure rules (``cotraining.domain.planning``, ``cotraining.domain.planning_rules``) and writes the
rows the decision implies, with its one event (AC-X2). A refusal raises inside the handler, so
nothing is written, no event and no week row either. Payloads carry ids, counts and instants,
never a session's label or tags (W3 decision 6). The member commands enqueue no push (W6 decision
4): the only planning push is ``plan_locked``, from the tick's lock step.

Visibility (W6 decision 5, AC-3.1): a member always sees their own sessions; the partner's only
once the week has locked. Before the lock a member learns only whether the partner has planned.
A session's view carries its check-in (cotraining-D8): the start, end, approve and dispute
commands are ``cotraining.app.checkin`` (W7), which addresses the session through ``session``.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from cotraining.app.events import JsonValue, NewEvent, run_command
from cotraining.app.planning.model import (
    MemberPlanView,
    PlanningCode,
    PlanningConflict,
    PlanningNotFound,
    RescheduleView,
    SessionView,
    WeekView,
)
from cotraining.app.ports import (
    Clock,
    IdSource,
    PactWeekRecord,
    PlannedSessionRecord,
    PlanningPact,
    PlanningStore,
    RescheduleRecord,
    UnitOfWork,
    WeekPlanRecord,
)
from cotraining.domain.pact import PactStatus
from cotraining.domain.pact_week import WeekStatus
from cotraining.domain.planned_session import SessionStatus
from cotraining.domain.planning import (
    PlanRefusal,
    SlotInput,
    current_week_start,
    planning_open,
    scheduled_day,
    validate_plan,
    week_in_pact,
)
from cotraining.domain.planning_rules import (
    RescheduleCheck,
    check_reschedule,
    plan_lock_at,
    resolve_reschedule,
)
from cotraining.settings import Settings

MEMBER = "member"
AUTO = "auto"
PENDING = "pending"
APPROVED = "approved"
DECLINED = "declined"


def planning_event(
    kind: str, pact_id: UUID, actor_id: UUID | None, **payload: JsonValue
) -> NewEvent:
    """A planning event: ids, counts and instants only."""
    body: dict[str, JsonValue] = {"pact_id": str(pact_id)}
    if actor_id is not None:
        body["user_id"] = str(actor_id)
    body.update(payload)
    return NewEvent(type=kind, pact_id=pact_id, actor_id=actor_id, payload=body)


def zone(pact: PlanningPact) -> ZoneInfo:
    return ZoneInfo(pact.timezone)


async def open_week(
    store: PlanningStore,
    ids: IdSource,
    pact: PlanningPact,
    week_start: date,
    now: datetime,
    settings: Settings,
) -> PactWeekRecord:
    """The pact's week row for ``week_start``, created if absent, row-locked for this unit.

    The row is created inside the command that first needs it, so it commits with that command's
    event or not at all (W6 decision 3). ``locks_at`` is fixed at creation.
    """
    created = await store.ensure_week(
        PactWeekRecord(
            id=ids.new_id(),
            pact_id=pact.id,
            week_start=week_start,
            status=WeekStatus.PLANNING.value,
            locks_at=plan_lock_at(week_start, zone(pact), settings),
            created_at=now,
        )
    )
    week = await store.lock_week(created.id)
    if week is None:  # pragma: no cover - ensure_week returned the stored row
        raise PlanningNotFound
    return week


def _reschedule_view(r: RescheduleRecord) -> RescheduleView:
    return RescheduleView(
        id=r.id,
        requested_by=r.requested_by,
        new_start_at=r.new_start_at,
        status=r.status,
        requested_at=r.requested_at,
        responded_by=r.responded_by,
        responded_at=r.responded_at,
    )


def _session_view(
    s: PlannedSessionRecord, week: PactWeekRecord, requests: Sequence[RescheduleRecord]
) -> SessionView:
    mine = [r for r in requests if r.planned_session_id == s.id]
    return SessionView(
        id=s.id,
        pact_id=week.pact_id,
        pact_week_id=week.id,
        week_start=week.week_start,
        user_id=s.user_id,
        scheduled_day=s.scheduled_day,
        slot_start_at=s.slot_start_at,
        status=s.status,
        label=s.label,
        tags=list(s.tags),
        rescheduled_from=s.rescheduled_from,
        reschedule=_reschedule_view(mine[-1]) if mine else None,
        started_at=s.started_at,
        ended_at=s.ended_at,
        check_in_mode=s.check_in_mode,
        snap_count=s.snap_count,
        verdict_source=s.verdict_source,
        verified_at=s.verified_at,
        missed_reason=s.missed_reason,
        dispute_reason=s.dispute_reason,
        reproof_count=s.reproof_count,
        rescue_of=s.rescue_of,
    )


class PlanningService:
    """Plan, view and reschedule a member's sessions of a pact week, over the ports."""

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

    # --- helpers -------------------------------------------------------------------------------

    @staticmethod
    async def _member_pact(store: PlanningStore, user_id: UUID, pact_id: UUID) -> PlanningPact:
        pact = await store.pact(pact_id)
        if pact is None or pact.member(user_id) is None:
            raise PlanningNotFound
        return pact

    @staticmethod
    async def _visible_session(
        store: PlanningStore, user_id: UUID, session_id: UUID
    ) -> tuple[PlannedSessionRecord, PactWeekRecord, PlanningPact]:
        """The session, its week and pact when the caller may see it; ``PlanningNotFound`` else.

        A member sees their own session always and the partner's once the week has locked."""
        session = await store.session(session_id)
        week = None if session is None else await store.get_week(session.pact_week_id)
        pact = None if week is None else await store.pact(week.pact_id)
        if session is None or week is None or pact is None or pact.member(user_id) is None:
            raise PlanningNotFound
        if session.user_id != user_id and week.status == WeekStatus.PLANNING.value:
            raise PlanningNotFound
        return session, week, pact

    async def _week_view(
        self, store: PlanningStore, pact: PlanningPact, week_start: date, viewer: UUID
    ) -> WeekView:
        week = await store.week(pact.id, week_start)
        if week is None:
            return WeekView(
                pact_id=pact.id,
                week_id=None,
                week_start=week_start,
                status=WeekStatus.PLANNING.value,
                locks_at=plan_lock_at(week_start, zone(pact), self._settings),
                locked_at=None,
                plans=[
                    MemberPlanView(
                        user_id=m.id,
                        weekly_target=m.weekly_target,
                        planned=False,
                        source=None,
                        placed=None,
                        sessions_visible=m.id == viewer,
                        sessions=[],
                    )
                    for m in pact.members
                ],
                closed_at=None,
                streak=None,
            )
        plans = {p.user_id: p for p in await store.week_plans(week.id)}
        sessions = await store.sessions(week.id)
        locked = week.status != WeekStatus.PLANNING.value
        # A rescue row exists only on a locked week; both members see it (W7c, F-M1).
        rescues = await store.rescue_sessions(week.id) if locked else []
        requests = await store.reschedules([s.id for s in (*sessions, *rescues)])
        views = []
        for m in pact.members:
            visible = locked or m.id == viewer
            plan = plans.get(m.id)
            views.append(
                MemberPlanView(
                    user_id=m.id,
                    weekly_target=m.weekly_target,
                    planned=plan is not None,
                    source=plan.source if plan is not None and visible else None,
                    placed=plan.placed if plan is not None and visible else None,
                    sessions_visible=visible,
                    sessions=[
                        _session_view(s, week, requests) for s in sessions if s.user_id == m.id
                    ]
                    if visible
                    else [],
                )
            )
        return WeekView(
            pact_id=pact.id,
            week_id=week.id,
            week_start=week.week_start,
            status=week.status,
            locks_at=week.locks_at,
            locked_at=week.locked_at,
            plans=views,
            closed_at=week.closed_at,
            streak=week.streak_after,
            rescues=[_session_view(r, week, requests) for r in rescues],
        )

    # --- reads ---------------------------------------------------------------------------------

    async def week(self, user_id: UUID, pact_id: UUID, week_start: date) -> WeekView:
        """One week of the pact; ``PlanningNotFound`` for a Monday outside the pact."""
        async with self._uow_factory() as uow:
            pact = await self._member_pact(uow.planning, user_id, pact_id)
            if (
                pact.starts_on is None
                or pact.ends_at is None
                or not week_in_pact(week_start, pact.starts_on, pact.ends_at, zone(pact))
            ):
                raise PlanningNotFound
            return await self._week_view(uow.planning, pact, week_start, user_id)

    async def current_week(self, user_id: UUID, pact_id: UUID) -> WeekView:
        """The pact's first week until it starts, then the week holding now (local)."""
        async with self._uow_factory() as uow:
            pact = await self._member_pact(uow.planning, user_id, pact_id)
            if pact.starts_on is None or pact.ends_at is None:
                raise PlanningConflict(PlanningCode.PACT_NOT_ACTIVE.value)
            week_start = current_week_start(
                self._clock.now(), pact.starts_on, pact.ends_at, zone(pact)
            )
            if week_start is None:
                raise PlanningNotFound
            return await self._week_view(uow.planning, pact, week_start, user_id)

    async def session(self, user_id: UUID, session_id: UUID) -> SessionView:
        """A planned session by id (cotraining-D8: the manual check-in addresses it by id)."""
        async with self._uow_factory() as uow:
            session, week, _ = await self._visible_session(uow.planning, user_id, session_id)
            requests = await uow.planning.reschedules([session.id])
            return _session_view(session, week, requests)

    async def can_see_session(self, user_id: UUID, session_id: UUID) -> bool:
        """The session-membership dependency's question (AC-X7)."""
        async with self._uow_factory() as uow:
            try:
                await self._visible_session(uow.planning, user_id, session_id)
            except PlanningNotFound:
                return False
        return True

    # --- plan ----------------------------------------------------------------------------------

    async def put_plan(
        self, user_id: UUID, pact_id: UUID, week_start: date, slots: Sequence[SlotInput]
    ) -> WeekView:
        """Set or replace the member's plan of a week before its lock (E3-1, AC-3.1)."""
        ordered = sorted(slots, key=lambda slot: slot.start_at)

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            pact = await self._member_pact(store, user_id, pact_id)
            member = pact.member(user_id)
            if (
                pact.status != PactStatus.ACTIVE.value
                or pact.starts_on is None
                or pact.ends_at is None
                or member is None
                or member.weekly_target is None
            ):
                raise PlanningConflict(PlanningCode.PACT_NOT_ACTIVE.value)
            tz = zone(pact)
            if not week_in_pact(week_start, pact.starts_on, pact.ends_at, tz):
                raise PlanningConflict(PlanningCode.WEEK_OUTSIDE_PACT.value)
            week = await open_week(store, self._ids, pact, week_start, now, self._settings)
            if week.status != WeekStatus.PLANNING.value or not planning_open(
                now, week_start, tz, self._settings
            ):
                raise PlanningConflict(PlanningCode.TOO_LATE.value)
            refusal = validate_plan(
                ordered, now, week_start, member.weekly_target, tz, self._settings
            )
            if refusal is not None:
                raise PlanningConflict(refusal.value)
            existing = {p.user_id for p in await store.week_plans(week.id)}
            await store.delete_sessions(week.id, user_id)
            for slot in ordered:
                await store.insert_session(
                    PlannedSessionRecord(
                        id=self._ids.new_id(),
                        pact_week_id=week.id,
                        user_id=user_id,
                        scheduled_day=scheduled_day(slot.start_at, tz),
                        slot_start_at=slot.start_at,
                        label=slot.label,
                        tags=slot.tags,
                        status=SessionStatus.PLANNED.value,
                        created_at=now,
                    )
                )
            plan = WeekPlanRecord(
                pact_week_id=week.id,
                user_id=user_id,
                source=MEMBER,
                target=member.weekly_target,
                placed=len(ordered),
                planned_at=now,
            )
            if user_id in existing:
                await store.update_week_plan(plan)
            else:
                await store.insert_week_plan(plan)
            event = planning_event(
                "week_planned",
                pact_id,
                user_id,
                week_id=str(week.id),
                week_start=week_start.isoformat(),
                sessions=len(ordered),
            )
            return None, event

        await run_command(self._uow_factory, self._clock, handler)
        return await self.week(user_id, pact_id, week_start)

    # --- reschedule (E3-4, AC-3.4) -------------------------------------------------------------

    async def _locked_session(
        self, store: PlanningStore, user_id: UUID, session_id: UUID
    ) -> tuple[PlannedSessionRecord, PactWeekRecord, PlanningPact]:
        """The visible session re-read under its week's row lock."""
        _, week, pact = await self._visible_session(store, user_id, session_id)
        locked = await store.lock_week(week.id)
        session = await store.session(session_id)
        if locked is None or session is None:  # pragma: no cover - rows are never deleted here
            raise PlanningNotFound
        return session, locked, pact

    @staticmethod
    def _day_taken(
        sessions: Sequence[PlannedSessionRecord], session: PlannedSessionRecord, day: date
    ) -> bool:
        return any(s.id != session.id and s.scheduled_day == day for s in sessions)

    async def request_reschedule(
        self, user_id: UUID, session_id: UUID, new_start_at: datetime
    ) -> SessionView:
        """Ask the partner to move one of the caller's sessions of a locked week (AC-3.4)."""

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            session, week, pact = await self._locked_session(store, user_id, session_id)
            if session.user_id != user_id:
                raise PlanningConflict(PlanningCode.NOT_SESSION_OWNER.value)
            if week.status != WeekStatus.LOCKED.value:
                raise PlanningConflict(PlanningCode.WEEK_NOT_LOCKED.value)
            if session.status != SessionStatus.PLANNED.value:
                raise PlanningConflict(PlanningCode.SESSION_NOT_PLANNED.value)
            own = await store.sessions(week.id, user_id)
            requests = await store.reschedules([s.id for s in own])
            if any(r.planned_session_id == session.id and r.status == PENDING for r in requests):
                raise PlanningConflict(PlanningCode.RESCHEDULE_PENDING.value)
            used = sum(1 for r in requests if r.status in (PENDING, APPROVED))
            tz = zone(pact)
            check = check_reschedule(
                now, session.slot_start_at, new_start_at, used, tz, self._settings
            )
            if check is not RescheduleCheck.ALLOWED:
                raise PlanningConflict(check.value)
            if self._day_taken(own, session, scheduled_day(new_start_at, tz)):
                raise PlanningConflict(PlanRefusal.TWO_ON_ONE_DAY.value)
            request_id = self._ids.new_id()
            await store.insert_reschedule(
                RescheduleRecord(
                    id=request_id,
                    planned_session_id=session.id,
                    requested_by=user_id,
                    new_start_at=new_start_at,
                    status=PENDING,
                    requested_at=now,
                )
            )
            event = planning_event(
                "reschedule_requested",
                pact.id,
                user_id,
                session_id=str(session.id),
                request_id=str(request_id),
                new_start_at=new_start_at.isoformat(),
            )
            return None, event

        await run_command(self._uow_factory, self._clock, handler)
        return await self.session(user_id, session_id)

    async def respond_reschedule(
        self, user_id: UUID, session_id: UUID, *, approve: bool
    ) -> SessionView:
        """The partner approves or declines the open request on a session (AC-3.4).

        An approval moves the start only strictly before both the original and the new start
        (``resolve_reschedule``); later it is refused ``window_closed`` and the original stands.
        """

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            session, week, pact = await self._locked_session(store, user_id, session_id)
            requests = await store.reschedules([session.id])
            pending = [r for r in requests if r.status == PENDING]
            if not pending:
                code = (
                    PlanningCode.ALREADY_ANSWERED if requests else PlanningCode.NO_PENDING_REQUEST
                )
                raise PlanningConflict(code.value)
            request = pending[-1]
            if request.requested_by == user_id or session.user_id == user_id:
                raise PlanningConflict(PlanningCode.NOT_PARTNER.value)
            payload: Mapping[str, JsonValue] = {
                "session_id": str(session.id),
                "request_id": str(request.id),
            }
            if not approve:
                await store.answer_reschedule(request.id, DECLINED, user_id, now)
                return None, planning_event("reschedule_declined", pact.id, user_id, **payload)
            effective = resolve_reschedule(session.slot_start_at, request.new_start_at, now)
            if effective != request.new_start_at:
                raise PlanningConflict(PlanningCode.WINDOW_CLOSED.value)
            if session.status != SessionStatus.PLANNED.value:
                raise PlanningConflict(PlanningCode.SESSION_NOT_PLANNED.value)
            tz = zone(pact)
            day = scheduled_day(effective, tz)
            own = await store.sessions(week.id, session.user_id)
            if self._day_taken(own, session, day):
                raise PlanningConflict(PlanRefusal.TWO_ON_ONE_DAY.value)
            original = session.rescheduled_from or session.slot_start_at
            await store.move_session(session.id, effective, day, original)
            await store.answer_reschedule(request.id, APPROVED, user_id, now)
            event = planning_event(
                "reschedule_approved",
                pact.id,
                user_id,
                slot_start_at=effective.isoformat(),
                **payload,
            )
            return None, event

        await run_command(self._uow_factory, self._clock, handler)
        return await self.session(user_id, session_id)
