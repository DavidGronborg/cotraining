"""The tick's planning steps (W6, wp3-planning-api): auto-plan, then plan-lock, each beat.

Both steps list their candidates from the active pacts and the weeks ``due_week_starts`` names
(the current and the next local week, each from its plan lock instant on), then run one
``run_command`` per candidate: per member for the auto-plan, per week for the lock. Each handler
re-reads its rows under the week's row lock and refuses when there is nothing left to do; the
refusal rolls the command back with no event and counts as a no-op, as ``PactService._due`` does.
So a second run of either step, at any time, changes nothing and writes no event (AC-X3).

- **Auto-plan** (AC-3.3): a current member with no ``week_plans`` row for a due ``planning`` week
  gets last week's days and local times (``planning_rules.auto_plan``), truncated to the target,
  no day invented. The ``week_plans`` row (``source = auto``, ``placed``) is written even when
  nothing could be placed, so the shortfall is recorded and the second run finds the member
  handled (W6 decisions 2 and 8).
- **Plan-lock** (AC-3.1, AC-3.2): a due ``planning`` week locks at or after its ``locks_at``
  (``planning_rules.decide_lock``, then the week machine's ``Lock``) only when every current member
  has a plan whose sessions match it; the lock never creates sessions (D-5). In the lock's own
  transaction it enqueues ``plan_locked`` to both members through
  ``cotraining.app.outbox.enqueue_push``, deduplicated by week and recipient. Nothing is sent:
  no ``PushSender`` exists before the WP4 gate (D6).

The steps run only when the tick has a database (``COTRAINING_DATABASE_URL``, as ``ct_jobs``);
see ``cotraining.composition.build_planning_tick``.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from types import MappingProxyType
from uuid import UUID

from cotraining.app.events import NewEvent, run_command
from cotraining.app.outbox import enqueue_push
from cotraining.app.planning.commands import AUTO, MEMBER, open_week, planning_event, zone
from cotraining.app.planning.model import PlanningCode, PlanningConflict, PlanningNotFound
from cotraining.app.ports import (
    Clock,
    IdSource,
    PactWeekRecord,
    PlannedSessionRecord,
    PlanningMember,
    PlanningPact,
    UnitOfWork,
    WeekPlanRecord,
)
from cotraining.domain import pact_week
from cotraining.domain.pact import PactStatus
from cotraining.domain.pact_week import PactWeekState, WeekStatus
from cotraining.domain.planned_session import SessionStatus
from cotraining.domain.planning import due_week_starts, scheduled_day
from cotraining.domain.planning_rules import LockDecision, auto_plan, decide_lock, slot_template
from cotraining.domain.push_copy import Lang, Trigger
from cotraining.domain.quiet_hours import QuietPolicy
from cotraining.domain.state_machine import Refused
from cotraining.settings import Settings

# The partner's name in ``plan_locked`` when they have set no display name (W6 decision 10,
# D-7): ``render`` refuses an empty name, and an e-mail part or an id must never stand in.
PARTNER_FALLBACK: Mapping[Lang, str] = MappingProxyType({"da": "din makker", "en": "your partner"})

_WEEK = timedelta(weeks=1)


@dataclass(frozen=True, slots=True)
class _Candidate:
    """A due pact week as listed before its command runs; re-read under the lock."""

    pact_id: UUID
    week_start: date
    week: PactWeekRecord | None
    planned: frozenset[UUID]
    members: tuple[UUID, ...]


def recipient_lang(member: PlanningMember) -> Lang:
    """The push language of a recipient: English for ``en``, else Danish."""
    return "en" if member.locale == "en" else "da"


def partner_name(partner: PlanningMember | None, lang: Lang) -> str:
    """The partner's display name in a push, or ``PARTNER_FALLBACK`` without one."""
    name = None if partner is None else partner.display_name
    return name if name is not None and name.split() else PARTNER_FALLBACK[lang]


class PlanningTick:
    """The auto-plan and plan-lock steps; each returns how many commands it completed."""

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

    async def _candidates(self) -> list[_Candidate]:
        found: list[_Candidate] = []
        async with self._uow_factory() as uow:
            store = uow.planning
            now = self._clock.now()
            for pact in await store.active_pacts():
                if pact.starts_on is None or pact.ends_at is None:
                    continue
                starts = due_week_starts(
                    now, pact.starts_on, pact.ends_at, zone(pact), self._settings
                )
                for week_start in starts:
                    week = await store.week(pact.id, week_start)
                    plans = [] if week is None else await store.week_plans(week.id)
                    found.append(
                        _Candidate(
                            pact_id=pact.id,
                            week_start=week_start,
                            week=week,
                            planned=frozenset(p.user_id for p in plans),
                            members=tuple(m.id for m in pact.members),
                        )
                    )
        return found

    async def _attempt(
        self, handler: Callable[[UnitOfWork], Awaitable[tuple[None, NewEvent]]]
    ) -> bool:
        try:
            await run_command(self._uow_factory, self._clock, handler)
        except (PlanningConflict, PlanningNotFound):
            return False  # changed since it was listed, or nothing to do: a no-op
        return True

    @staticmethod
    def _active(pact: PlanningPact | None) -> PlanningPact:
        if pact is None:
            raise PlanningNotFound
        if pact.status != PactStatus.ACTIVE.value:
            raise PlanningConflict(PlanningCode.PACT_NOT_ACTIVE.value)
        return pact

    # --- auto-plan -----------------------------------------------------------------------------

    async def auto_plan_due(self) -> int:
        """Auto-plan every current member without a plan for a due ``planning`` week."""
        done = 0
        for candidate in await self._candidates():
            if candidate.week is not None and candidate.week.status != WeekStatus.PLANNING.value:
                continue
            for member_id in candidate.members:
                if member_id in candidate.planned:
                    continue
                done += await self._auto_plan(candidate.pact_id, candidate.week_start, member_id)
        return done

    async def _auto_plan(self, pact_id: UUID, week_start: date, member_id: UUID) -> bool:
        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            pact = self._active(await store.pact(pact_id))
            member = pact.member(member_id)
            if member is None or member.weekly_target is None:
                raise PlanningNotFound
            tz = zone(pact)
            week = await open_week(store, self._ids, pact, week_start, now, self._settings)
            if week.status != WeekStatus.PLANNING.value:
                raise PlanningConflict(PlanningCode.WEEK_NOT_PLANNING.value)
            if any(p.user_id == member_id for p in await store.week_plans(week.id)):
                raise PlanningConflict(PlanningCode.ALREADY_PLANNED.value)
            previous = await store.week(pact_id, week_start - _WEEK)
            history = (
                []
                if previous is None or previous.status == WeekStatus.PLANNING.value
                else await store.sessions(previous.id, member_id)
            )
            plan = auto_plan(
                [slot_template(s.slot_start_at, tz, s.label, s.tags) for s in history],
                week_start,
                member.weekly_target,
                tz,
                self._settings,
            )
            for slot in plan.slots:
                await store.insert_session(
                    PlannedSessionRecord(
                        id=self._ids.new_id(),
                        pact_week_id=week.id,
                        user_id=member_id,
                        scheduled_day=scheduled_day(slot.start_at, tz),
                        slot_start_at=slot.start_at,
                        label=slot.label,
                        tags=slot.tags,
                        status=SessionStatus.PLANNED.value,
                        created_at=now,
                    )
                )
            await store.insert_week_plan(
                WeekPlanRecord(
                    pact_week_id=week.id,
                    user_id=member_id,
                    source=AUTO,
                    target=member.weekly_target,
                    placed=len(plan.slots),
                    planned_at=now,
                )
            )
            event = planning_event(
                "plan_auto_set",
                pact_id,
                member_id,
                week_id=str(week.id),
                week_start=week_start.isoformat(),
                placed=len(plan.slots),
                shortfall=plan.shortfall,
            )
            return None, event

        return await self._attempt(handler)

    # --- plan lock -----------------------------------------------------------------------------

    async def lock_due(self) -> int:
        """Lock every due ``planning`` week whose members all have a matching plan."""
        done = 0
        for candidate in await self._candidates():
            if candidate.week is None or candidate.week.status != WeekStatus.PLANNING.value:
                continue
            done += await self._lock(candidate.pact_id, candidate.week_start)
        return done

    async def _lock(self, pact_id: UUID, week_start: date) -> bool:
        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            pact = self._active(await store.pact(pact_id))
            week = await open_week(store, self._ids, pact, week_start, now, self._settings)
            decision = decide_lock(
                now, week.locks_at, already_locked=week.status != WeekStatus.PLANNING.value
            )
            if decision is not LockDecision.LOCK:
                raise PlanningConflict(decision.value)
            plans = {p.user_id: p for p in await store.week_plans(week.id)}
            for member in pact.members:
                plan = plans.get(member.id)
                if plan is None:
                    raise PlanningConflict(PlanningCode.PLAN_INCOMPLETE.value)
                count = len(await store.sessions(week.id, member.id))
                if (
                    count != plan.placed
                    or plan.target != member.weekly_target
                    or (plan.source == MEMBER and plan.placed != plan.target)
                ):
                    raise PlanningConflict(PlanningCode.PLAN_MISMATCH.value)
            state = PactWeekState(
                pact_id=str(pact.id),
                week_start=week.week_start,
                status=WeekStatus(week.status),
                locks_at=week.locks_at,
            )
            locked = pact_week.decide(state, pact_week.Lock(at=now))
            if isinstance(locked, Refused):
                raise PlanningConflict(locked.reason.value)
            await store.set_week_status(week.id, locked.state.status.value, now)
            for member in pact.members:
                partner = next((m for m in pact.members if m.id != member.id), None)
                lang = recipient_lang(member)
                await enqueue_push(
                    uow,
                    message_id=self._ids.new_id(),
                    trigger=Trigger.plan_locked,
                    entity_id=week.id,
                    recipient=member,
                    lang=lang,
                    variant_index=0,
                    partner_first_name=partner_name(partner, lang),
                    due_at=now,
                    policy=QuietPolicy.hold,
                    now=now,
                    settings=self._settings,
                )
            event = planning_event(
                "week_locked",
                pact_id,
                None,
                week_id=str(week.id),
                week_start=week_start.isoformat(),
            )
            return None, event

        return await self._attempt(handler)
