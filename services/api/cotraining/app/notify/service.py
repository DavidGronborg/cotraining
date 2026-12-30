"""Nudges and call-outs (W12a, wp7-triggers-nudges; E7-4, AC-7.4): one ``run_command`` each.

``nudge`` is a member's preset push to their partner (BRIEF:56-57): at most ``nudges_per_day`` per
sender and partner per local day of the partner, counted from ``partner_nudges`` under the pact's
row lock, so two nudges sent at once cannot both pass the limit. ``call_out`` is the louder push to
the partner whose session is overdue (BRIEF:58): only from ``callout_after_minutes`` after its slot
start while it has not started, once per session (``ux_partner_nudges_call_out``), under the
session week's row lock, the lock the check-in commands take. Both limits are enforced here, on the
server (AC-7.4, BRIEF:372).

Each writes one ``partner_nudges`` row, enqueues its push (``nudge`` keyed by the record,
``call_out`` by the session) with the trigger's quiet policy (``hold``: a partner-sent push waits
for the end of quiet hours, AC-7.3) and returns one event (``nudge_sent``, ``call_out_sent``) whose
payload carries ids and the day, never text. There is no custom text: presets only (DECISIONS
W12a). A refusal raises ``PlanningConflict`` (409, the code as ``detail``) or ``PlanningNotFound``
(404) inside the handler, so nothing is written. Nothing is sent (D6).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from cotraining.app.checkin.commands import locked_session, other_member, require_open
from cotraining.app.events import NewEvent, run_command
from cotraining.app.notify.model import CALL_OUT, CALL_OUT_SENT, NUDGE, NUDGE_SENT, NotifyCode
from cotraining.app.outbox import enqueue_push
from cotraining.app.planning.commands import planning_event
from cotraining.app.planning.model import PlanningCode, PlanningConflict, PlanningNotFound
from cotraining.app.planning.tick import partner_name, recipient_lang
from cotraining.app.ports import (
    Clock,
    IdSource,
    NudgeRecord,
    PlanningMember,
    UnitOfWork,
)
from cotraining.domain import notify
from cotraining.domain.pact import PactStatus
from cotraining.domain.pact_week import WeekStatus
from cotraining.domain.planned_session import SessionStatus
from cotraining.domain.push_copy import Trigger
from cotraining.domain.zone_time import local_date
from cotraining.settings import Settings

_NOT_STARTED = frozenset({SessionStatus.PLANNED.value, SessionStatus.DUE.value})


@dataclass(frozen=True, slots=True)
class NudgeView:
    """A sent nudge or call-out as its sender sees it."""

    id: UUID
    kind: str
    recipient_id: UUID
    session_id: UUID | None
    sent_at: datetime


def _view(record: NudgeRecord) -> NudgeView:
    return NudgeView(
        id=record.id,
        kind=record.kind,
        recipient_id=record.recipient_id,
        session_id=record.session_id,
        sent_at=record.created_at,
    )


class NudgeService:
    """A member's nudge and call-out (AC-7.4)."""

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

    async def _push(
        self,
        uow: UnitOfWork,
        now: datetime,
        *,
        trigger: Trigger,
        entity_id: UUID,
        recipient: PlanningMember,
        sender: PlanningMember | None,
    ) -> None:
        lang = recipient_lang(recipient)
        await enqueue_push(
            uow,
            message_id=self._ids.new_id(),
            trigger=trigger,
            entity_id=entity_id,
            recipient=recipient,
            lang=lang,
            variant_index=await uow.outbox.count_kind(recipient.id, trigger.value),
            partner_first_name=partner_name(sender, lang),
            due_at=now,
            policy=notify.POLICY[trigger].quiet,
            now=now,
            settings=self._settings,
        )

    async def nudge(self, sender_id: UUID, pact_id: UUID) -> NudgeView:
        """Nudge the partner of an active pact; ``nudge_limit_reached`` at the daily limit."""

        async def handler(uow: UnitOfWork) -> tuple[NudgeRecord, NewEvent]:
            now = self._clock.now()
            # The pact's row lock serialises two nudges of one pair, so the count stays exact.
            if await uow.pacts.lock_pact(pact_id) is None:
                raise PlanningNotFound
            pact = await uow.planning.pact(pact_id)
            sender = None if pact is None else pact.member(sender_id)
            if pact is None or sender is None:
                raise PlanningNotFound
            if pact.status != PactStatus.ACTIVE.value:
                raise PlanningConflict(PlanningCode.PACT_NOT_ACTIVE.value)
            recipient = other_member(pact, sender_id)
            if recipient is None:
                raise PlanningConflict(NotifyCode.NOT_A_PARTNER.value)
            day = local_date(now, ZoneInfo(recipient.timezone))
            sent = await uow.nudges.count_sent(sender_id, recipient.id, day)
            if not notify.nudge_allowed(sent, self._settings):
                raise PlanningConflict(NotifyCode.NUDGE_LIMIT_REACHED.value)
            record = NudgeRecord(
                id=self._ids.new_id(),
                pact_id=pact.id,
                sender_id=sender_id,
                recipient_id=recipient.id,
                kind=NUDGE,
                session_id=None,
                local_day=day,
                created_at=now,
            )
            await uow.nudges.insert(record)
            await self._push(
                uow,
                now,
                trigger=Trigger.nudge,
                entity_id=record.id,
                recipient=recipient,
                sender=sender,
            )
            event = planning_event(
                NUDGE_SENT,
                pact.id,
                sender_id,
                nudge_id=str(record.id),
                recipient_id=str(recipient.id),
                local_day=day.isoformat(),
            )
            return record, event

        record, _ = await run_command(self._uow_factory, self._clock, handler)
        return _view(record)

    async def call_out(self, sender_id: UUID, session_id: UUID) -> NudgeView:
        """Call out the partner's overdue session: from ``callout_after_minutes`` after its slot
        start while it has not started, once per session."""

        async def handler(uow: UnitOfWork) -> tuple[NudgeRecord, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            session, week, pact = await locked_session(store, session_id)
            sender = pact.member(sender_id)
            if sender is None:
                raise PlanningNotFound
            if session.user_id != sender_id and week.status == WeekStatus.PLANNING.value:
                raise PlanningNotFound  # the partner's plan is not visible before its lock
            if session.user_id == sender_id:
                raise PlanningConflict(NotifyCode.NOT_A_PARTNER.value)
            require_open(pact, week)
            recipient = pact.member(session.user_id)
            if recipient is None:
                raise PlanningConflict(NotifyCode.NOT_A_PARTNER.value)
            refusal = notify.call_out_refusal(
                session.slot_start_at,
                now,
                # A rescue row has no slot to be overdue on: it is due when claimed.
                started=session.status not in _NOT_STARTED or session.rescue_of is not None,
                already_called=await uow.nudges.called_out(session.id),
                settings=self._settings,
            )
            if refusal is not None:
                raise PlanningConflict(refusal.value)
            record = NudgeRecord(
                id=self._ids.new_id(),
                pact_id=pact.id,
                sender_id=sender_id,
                recipient_id=recipient.id,
                kind=CALL_OUT,
                session_id=session.id,
                local_day=local_date(now, ZoneInfo(recipient.timezone)),
                created_at=now,
            )
            if not await uow.nudges.insert(record):
                raise PlanningConflict(NotifyCode.CALL_OUT_ALREADY_SENT.value)
            await self._push(
                uow,
                now,
                trigger=Trigger.call_out,
                entity_id=session.id,
                recipient=recipient,
                sender=sender,
            )
            event = planning_event(
                CALL_OUT_SENT,
                pact.id,
                sender_id,
                nudge_id=str(record.id),
                session_id=str(session.id),
                owner_id=str(session.user_id),
            )
            return record, event

        record, _ = await run_command(self._uow_factory, self._clock, handler)
        return _view(record)
