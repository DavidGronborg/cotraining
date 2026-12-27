"""The manual check-in commands (W7, wp5-manual-checkin-api; cotraining-D8). One ``run_command``
each, one event each (AC-X2).

A planned session of a locked week of an active pact, addressed by id, is started and ended by
hand by its owner and submitted with no photo: ``check_in_mode = 'manual'``, ``snap_count = 0``,
no moment drawn. Only the partner approves or disputes it, never the owner (AC-5.1): the landed
planned-session machine refuses the owner ``owner_cannot_verify`` and anyone else
``not_a_member``, and a dispute without a reason ``reason_required``. A disputed session gets one
re-proof (``reproof_limit``) through the same Start; a second dispute makes it ``missed``
(AC-4.15). The owner's End is capped at ``started_at + session_max_hours``, the instant the tick's
auto-end would use.

Each command reads the session the caller may see, row-locks its week (``lock_week``: member
commands and the tick's steps of one week serialise there), re-reads the session and decides with
``cotraining.domain.checkin.decide_now``. A refusal raises ``PlanningConflict`` with the
machine's reason inside the handler, so nothing is written. The event's type is the domain
event's kind (``session_started``, ``session_submitted``, ``session_verified``,
``session_disputed``, ``session_missed``); its payload carries ids, the mode and instants, never a
session's label or tags or the dispute text, which is a column both members see.

Pushes go to the outbox in the command's transaction (``enqueue_push``, deduplicated by
``<trigger>:<session_id>:<recipient_id>``), never sent here (D6): ``session_finished`` to the
partner at submit, ``proof_approved`` and ``proof_disputed`` to the owner at the partner's verdict.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, timedelta
from uuid import UUID

from cotraining.app.events import JsonValue, NewEvent, run_command
from cotraining.app.outbox import enqueue_push
from cotraining.app.planning.commands import PlanningService, planning_event, zone
from cotraining.app.planning.model import (
    PlanningCode,
    PlanningConflict,
    PlanningNotFound,
    SessionView,
)
from cotraining.app.planning.tick import partner_name, recipient_lang
from cotraining.app.ports import (
    Clock,
    IdSource,
    PactWeekRecord,
    PlannedSessionRecord,
    PlanningMember,
    PlanningPact,
    PlanningStore,
    UnitOfWork,
)
from cotraining.domain.checkin import CheckInMode, VerdictSource, decide_now
from cotraining.domain.pact import PactStatus
from cotraining.domain.pact_week import WeekStatus
from cotraining.domain.planned_session import (
    Approve,
    Dispute,
    End,
    PlannedSessionState,
    SessionEventKind,
    SessionMissedReason,
    SessionStatus,
    Start,
)
from cotraining.domain.planning_rules import day_close_at
from cotraining.domain.push_copy import Trigger
from cotraining.domain.quiet_hours import QuietPolicy
from cotraining.domain.state_machine import Refused
from cotraining.settings import Settings


def session_state(record: PlannedSessionRecord, pact: PlanningPact) -> PlannedSessionState:
    """The planned-session machine's state of a row: the partner is the other current member
    (``""`` when there is none), due at the slot start, its day ending at the next local
    midnight in the pact's zone (AC-5.5)."""
    partner = other_member(pact, record.user_id)
    return PlannedSessionState(
        session_id=str(record.id),
        owner_id=str(record.user_id),
        partner_id="" if partner is None else str(partner.id),
        status=SessionStatus(record.status),
        due_at=record.slot_start_at,
        day_ends_at=day_close_at(record.scheduled_day, zone(pact)),
        started_at=record.started_at,
        ended_at=record.ended_at,
        missed_at=record.missed_at,
        reproof_count=record.reproof_count,
        missed_reason=None
        if record.missed_reason is None
        else SessionMissedReason(record.missed_reason),
    )


def apply_state(
    record: PlannedSessionRecord,
    state: PlannedSessionState,
    *,
    check_in_mode: str | None = None,
    verdict_source: str | None = None,
    verified_by: UUID | None = None,
    verified_at: datetime | None = None,
    dispute_reason: str | None = None,
    disputed_at: datetime | None = None,
) -> PlannedSessionRecord:
    """The row after ``state``: the machine's fields, and each given check-in column."""
    updated = replace(
        record,
        status=state.status.value,
        started_at=state.started_at,
        ended_at=state.ended_at,
        missed_at=state.missed_at,
        missed_reason=None if state.missed_reason is None else state.missed_reason.value,
        reproof_count=state.reproof_count,
    )
    if check_in_mode is not None:
        updated = replace(updated, check_in_mode=check_in_mode)
    if verdict_source is not None:
        updated = replace(
            updated,
            verdict_source=verdict_source,
            verified_by=verified_by,
            verified_at=verified_at,
        )
    if dispute_reason is not None:
        updated = replace(updated, dispute_reason=dispute_reason, disputed_at=disputed_at)
    return updated


def checkin_event(
    kind: SessionEventKind,
    pact_id: UUID,
    actor_id: UUID | None,
    session: PlannedSessionRecord,
    **payload: JsonValue,
) -> NewEvent:
    """A check-in event: the session and owner ids, the mode and the given ids and instants."""
    return planning_event(
        kind.value,
        pact_id,
        actor_id,
        session_id=str(session.id),
        owner_id=str(session.user_id),
        mode=session.check_in_mode,
        **payload,
    )


def other_member(pact: PlanningPact, user_id: UUID) -> PlanningMember | None:
    return next((m for m in pact.members if m.id != user_id), None)


async def push(
    uow: UnitOfWork,
    ids: IdSource,
    settings: Settings,
    now: datetime,
    *,
    trigger: Trigger,
    session: PlannedSessionRecord,
    recipient: PlanningMember | None,
    about: PlanningMember | None,
) -> None:
    """Enqueue ``trigger`` for ``recipient`` about ``about``'s session, keyed by the session."""
    if recipient is None:
        return
    lang = recipient_lang(recipient)
    await enqueue_push(
        uow,
        message_id=ids.new_id(),
        trigger=trigger,
        entity_id=session.id,
        recipient=recipient,
        lang=lang,
        variant_index=0,
        partner_first_name=partner_name(about, lang),
        due_at=now,
        policy=QuietPolicy.hold,
        now=now,
        settings=settings,
    )


def max_end(record: PlannedSessionRecord, at: datetime, settings: Settings) -> datetime:
    """``at``, capped at ``started_at + session_max_hours`` (the auto-end instant)."""
    if record.started_at is None:
        return at
    return min(at, record.started_at + timedelta(hours=settings.session_max_hours))


def require_open(pact: PlanningPact, week: PactWeekRecord) -> None:
    """A check-in runs only on a locked week of an active pact."""
    if pact.status != PactStatus.ACTIVE.value:
        raise PlanningConflict(PlanningCode.PACT_NOT_ACTIVE.value)
    if week.status != WeekStatus.LOCKED.value:
        raise PlanningConflict(PlanningCode.WEEK_NOT_LOCKED.value)


async def locked_session(
    store: PlanningStore, session_id: UUID
) -> tuple[PlannedSessionRecord, PactWeekRecord, PlanningPact]:
    """The session re-read under its week's row lock, with the week and the pact."""
    found = await store.session(session_id)
    if found is None:
        raise PlanningNotFound
    week = await store.lock_week(found.pact_week_id)
    session = await store.session(session_id)
    pact = None if week is None else await store.pact(week.pact_id)
    if week is None or session is None or pact is None:  # pragma: no cover - never deleted here
        raise PlanningNotFound
    return session, week, pact


class CheckInService:
    """The owner's start and end, the partner's approve and dispute (cotraining-D8)."""

    def __init__(
        self,
        *,
        uow_factory: Callable[[], UnitOfWork],
        clock: Clock,
        ids: IdSource,
        settings: Settings,
        planning: PlanningService,
    ) -> None:
        self._uow_factory = uow_factory
        self._clock = clock
        self._ids = ids
        self._settings = settings
        self._planning = planning

    async def _member_session(
        self, store: PlanningStore, user_id: UUID, session_id: UUID
    ) -> tuple[PlannedSessionRecord, PlanningPact]:
        """The caller's visible session under its week's lock, on a locked week of an active pact.

        A member sees their own session always and the partner's once the week has locked, as
        ``PlanningService.session``; anything else is ``PlanningNotFound`` (AC-X7)."""
        session, week, pact = await locked_session(store, session_id)
        if pact.member(user_id) is None:
            raise PlanningNotFound
        if session.user_id != user_id and week.status == WeekStatus.PLANNING.value:
            raise PlanningNotFound
        require_open(pact, week)
        return session, pact

    def _refuse_if(self, decision: object) -> None:
        if isinstance(decision, Refused):
            raise PlanningConflict(decision.reason.value)

    # --- owner ---------------------------------------------------------------------------------

    async def start(self, user_id: UUID, session_id: UUID) -> SessionView:
        """Start the caller's session by hand (or re-proof a disputed one): ``live``, marked
        ``manual`` with no snap. From its slot start until its day ends (AC-5.5, AC-4.15)."""

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            session, pact = await self._member_session(store, user_id, session_id)
            if session.user_id != user_id:
                raise PlanningConflict(PlanningCode.NOT_SESSION_OWNER.value)
            reproof = session.status == SessionStatus.DISPUTED.value
            # No camera in the manual mode (cotraining-D8): there is no consent to withhold.
            decision = decide_now(
                session_state(session, pact),
                Start(consent=True, at=now),
                self._settings,
                reproof_limit=self._settings.reproof_limit,
            )
            self._refuse_if(decision)
            updated = replace(
                apply_state(session, decision.state, check_in_mode=CheckInMode.MANUAL.value),
                snap_count=0,
            )
            await store.update_session_progress(updated)
            event = checkin_event(
                SessionEventKind.SESSION_STARTED,
                pact.id,
                user_id,
                updated,
                reproof=reproof,
                started_at=now.isoformat(),
            )
            return None, event

        await run_command(self._uow_factory, self._clock, handler)
        return await self._planning.session(user_id, session_id)

    async def end(self, user_id: UUID, session_id: UUID) -> SessionView:
        """End the caller's live session: ``submitted`` from ``session_min_minutes`` on, else
        ``missed`` (``below_minimum``). Submitting asks the partner to verify (outbox)."""

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            session, pact = await self._member_session(store, user_id, session_id)
            if session.user_id != user_id:
                raise PlanningConflict(PlanningCode.NOT_SESSION_OWNER.value)
            at = max_end(session, now, self._settings)
            decision = decide_now(
                session_state(session, pact),
                End(at=at),
                self._settings,
                reproof_limit=self._settings.reproof_limit,
            )
            self._refuse_if(decision)
            updated = apply_state(session, decision.state)
            await store.update_session_progress(updated)
            if decision.state.status is SessionStatus.SUBMITTED:
                await push(
                    uow,
                    self._ids,
                    self._settings,
                    now,
                    trigger=Trigger.session_finished,
                    session=updated,
                    recipient=other_member(pact, user_id),
                    about=pact.member(user_id),
                )
                return None, checkin_event(
                    SessionEventKind.SESSION_SUBMITTED,
                    pact.id,
                    user_id,
                    updated,
                    ended_at=at.isoformat(),
                    auto_ended=False,
                )
            return None, checkin_event(
                SessionEventKind.SESSION_MISSED,
                pact.id,
                user_id,
                updated,
                reason=SessionMissedReason.BELOW_MINIMUM.value,
            )

        await run_command(self._uow_factory, self._clock, handler)
        return await self._planning.session(user_id, session_id)

    # --- partner (AC-5.1) ----------------------------------------------------------------------

    async def approve(self, user_id: UUID, session_id: UUID) -> SessionView:
        """The partner approves a submitted session: ``verified`` by them. The owner is refused
        ``owner_cannot_verify`` by the machine, which the caller's id is passed to (AC-5.1)."""

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            session, pact = await self._member_session(store, user_id, session_id)
            decision = decide_now(
                session_state(session, pact),
                Approve(actor_id=str(user_id), at=now),
                self._settings,
                reproof_limit=self._settings.reproof_limit,
            )
            self._refuse_if(decision)
            updated = apply_state(
                session,
                decision.state,
                verdict_source=VerdictSource.PARTNER.value,
                verified_by=user_id,
                verified_at=now,
            )
            await store.update_session_progress(updated)
            await push(
                uow,
                self._ids,
                self._settings,
                now,
                trigger=Trigger.proof_approved,
                session=updated,
                recipient=pact.member(session.user_id),
                about=pact.member(user_id),
            )
            event = checkin_event(
                SessionEventKind.SESSION_VERIFIED,
                pact.id,
                user_id,
                updated,
                by=str(user_id),
                source=VerdictSource.PARTNER.value,
            )
            return None, event

        await run_command(self._uow_factory, self._clock, handler)
        return await self._planning.session(user_id, session_id)

    async def dispute(self, user_id: UUID, session_id: UUID, reason: str) -> SessionView:
        """The partner disputes a submitted session with a reason: ``disputed`` (one re-proof
        left), or ``missed`` (``disputed_again``) on the second dispute (AC-5.1, AC-4.15)."""

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            session, pact = await self._member_session(store, user_id, session_id)
            decision = decide_now(
                session_state(session, pact),
                Dispute(actor_id=str(user_id), reason=reason, at=now),
                self._settings,
                reproof_limit=self._settings.reproof_limit,
            )
            self._refuse_if(decision)
            updated = apply_state(
                session, decision.state, dispute_reason=reason.strip(), disputed_at=now
            )
            await store.update_session_progress(updated)
            await push(
                uow,
                self._ids,
                self._settings,
                now,
                trigger=Trigger.proof_disputed,
                session=updated,
                recipient=pact.member(session.user_id),
                about=pact.member(user_id),
            )
            if decision.state.status is SessionStatus.MISSED:
                return None, checkin_event(
                    SessionEventKind.SESSION_MISSED,
                    pact.id,
                    user_id,
                    updated,
                    reason=SessionMissedReason.DISPUTED_AGAIN.value,
                )
            return None, checkin_event(SessionEventKind.SESSION_DISPUTED, pact.id, user_id, updated)

        await run_command(self._uow_factory, self._clock, handler)
        return await self._planning.session(user_id, session_id)


class PlanningLiveSessions:
    """The pact service's ``LiveSessionProbe`` over the sessions: a pact is live while one of its
    sessions is ``live`` (AC-2.4), which the manual check-in makes possible since W7."""

    def __init__(self, uow_factory: Callable[[], UnitOfWork]) -> None:
        self._uow_factory = uow_factory

    async def is_live(self, pact_id: UUID) -> bool:
        async with self._uow_factory() as uow:
            return await uow.planning.has_live_session(pact_id)
