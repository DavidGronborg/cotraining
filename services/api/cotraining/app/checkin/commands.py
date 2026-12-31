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
``<trigger>:<session_id>:<recipient_id>``), never sent here (D6): ``session_started`` to the
partner at the Start (W12a, also for the manual mode; a re-proof's Start shares the first one's
key, so it adds none), ``session_finished`` to the partner at submit, ``proof_approved`` and
``proof_disputed`` to the owner at the partner's verdict. Each takes its quiet policy from
``cotraining.domain.notify.POLICY`` (W12a).

The rescue (W7c, wp5-rescue-api, AC-5.6; rules in ``cotraining.app.checkin.rescue``): every
command that makes a planned session ``missed`` offers the owner's partner a rescue
(``session_missed``, while the week has one left); the partner's ``rescue`` claim inserts a rescue
row (``rescue_claimed``), which is started, ended, approved and disputed like any session; the
approval that verifies it also flips the original ``missed -> rescued`` in the same command, with
``rescued_session_id`` in the one ``session_verified`` event.

The draw at Start (W12a, wp4-session-start-draw; SPEC AC-4.5, AC-4.6; cotraining-D10): a Start
that carries ``planned_minutes`` draws the session's snap moments with the landed pure
``cotraining.domain.moment_draw.draw_moments`` over the injected ``RandomSource`` (production: the
CSPRNG, ``cotraining.adapters.system_random``), marks the session ``camera`` and inserts the
moments through the write-only ``uow.snap_moments``, in the Start's one transaction, before the
session row is written: a refusal writes nothing. Nothing is scheduled, pushed or captured (D6),
no event, response or log line carries a moment's time or the number drawn, and ``snap_count``
stays 0 (it counts captures). A Start without ``planned_minutes``, and every re-proof, is the
manual Start above, unchanged (cotraining-D8).

The consent at Start (W15a, wp4-mobile-start-live; SPEC AC-4.5, AC-9.5; THREAT-MODEL T8): a camera
Start carries the per-session consent sheet's text version and locale. Without a version the
planned-session machine gets ``Start(consent=False)`` and refuses ``consent_required`` before the
draw, so nothing is drawn, written or pushed. With one, the ``session_started`` payload stores
``consent_version`` and ``consent_locale`` beside ``started_at``. The manual Start and every
re-proof have no camera, so no consent to withhold, and their payload carries no consent key.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, timedelta
from uuid import UUID

from cotraining.app.analytics import (
    NO_PROPERTIES,
    AnalyticsEvent,
    AnalyticsRecorder,
    EventProperties,
)
from cotraining.app.checkin.rescue import (
    RESCUE_CLAIMED,
    claim_refusal,
    offer_recipient,
    rescue_left,
    rescue_record,
    rescued_state,
)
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
    NewSnapMoment,
    PactWeekRecord,
    PlannedSessionRecord,
    PlanningMember,
    PlanningPact,
    PlanningStore,
    RandomSource,
    UnitOfWork,
)
from cotraining.domain.checkin import CheckInMode, VerdictSource, decide_now
from cotraining.domain.moment_draw import SessionTooShort, draw_moments
from cotraining.domain.notify import POLICY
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
from cotraining.domain.snap_moment import SecretInstant
from cotraining.domain.state_machine import Refused
from cotraining.settings import Settings

# The product event of each domain event a manual-loop command writes (W12b, AC-10.2 part).
_ANALYTICS_EVENT: dict[str, AnalyticsEvent] = {
    SessionEventKind.SESSION_SUBMITTED.value: AnalyticsEvent.SESSION_SUBMITTED,
    SessionEventKind.SESSION_MISSED.value: AnalyticsEvent.SESSION_MISSED,
    SessionEventKind.SESSION_DISPUTED.value: AnalyticsEvent.SESSION_DISPUTED,
}
MANUAL = EventProperties(mode=CheckInMode.MANUAL)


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
    rotate: bool = False,
) -> None:
    """Enqueue ``trigger`` for ``recipient`` about ``about``'s session, keyed by the session, with
    the trigger's quiet policy (``notify.POLICY``, W12a). ``rotate`` picks the copy variant by the
    recipient's earlier rows of the trigger (W12a producers); the W7 producers keep variant 0."""
    if recipient is None:
        return
    lang = recipient_lang(recipient)
    variant = await uow.outbox.count_kind(recipient.id, trigger.value) if rotate else 0
    await enqueue_push(
        uow,
        message_id=ids.new_id(),
        trigger=trigger,
        entity_id=session.id,
        recipient=recipient,
        lang=lang,
        variant_index=variant,
        partner_first_name=partner_name(about, lang),
        due_at=now,
        policy=POLICY[trigger].quiet,
        now=now,
        settings=settings,
    )


async def offer_rescue(
    uow: UnitOfWork,
    ids: IdSource,
    settings: Settings,
    now: datetime,
    *,
    pact: PlanningPact,
    session: PlannedSessionRecord,
) -> None:
    """Offer the rescue of ``session``'s miss to its owner's partner (AC-5.6, outbox only, D6):
    never for a rescue row, and not once the week's rescues are used."""
    if session.rescue_of is not None:
        return
    left = await rescue_left(uow.planning, session.pact_week_id, settings)
    await push(
        uow,
        ids,
        settings,
        now,
        trigger=Trigger.session_missed,
        session=session,
        recipient=offer_recipient(pact, session, left=left),
        about=pact.member(session.user_id),
    )


async def apply_rescue(
    store: PlanningStore, settings: Settings, pact: PlanningPact, verified: PlannedSessionRecord
) -> PlannedSessionRecord | None:
    """When the verified row is a rescue row, flip its original ``missed -> rescued``, judged at
    the claim's instant (``created_at``), and return the original; otherwise ``None``."""
    if verified.rescue_of is None:
        return None
    original = await store.session(verified.rescue_of)
    if original is None:  # pragma: no cover - the foreign key keeps it
        raise PlanningNotFound
    state = rescued_state(
        session_state(original, pact),
        verified.created_at,
        settings,
        settings.reproof_limit,
    )
    flipped = apply_state(original, state)
    await store.update_session_progress(flipped)
    return flipped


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
        analytics: AnalyticsRecorder | None = None,
        random: RandomSource,
    ) -> None:
        self._uow_factory = uow_factory
        self._clock = clock
        self._ids = ids
        self._settings = settings
        self._planning = planning
        self._analytics = analytics
        self._random = random  # the moment draw's source at Start (W12a); never seeded (T7)

    async def _record(
        self, event: AnalyticsEvent, user_id: UUID, properties: EventProperties = MANUAL
    ) -> None:
        """One product event for the actor, after the command committed (W12b, AC-10.2 part).
        Never an id of the session, pact or partner, and never the dispute text."""
        if self._analytics is not None:
            await self._analytics.record(event, user_id, properties)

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

    def _draw(self, now: datetime, planned_minutes: int) -> tuple[NewSnapMoment, ...]:
        """The session's moments for a Start at ``now`` (AC-4.6), or a ``PlanningConflict``.

        ``planned_minutes`` must lie in ``[session_min_minutes, session_max_hours]`` (a domain
        refusal, not an HTTP bound); a length that cannot fit ``snaps_per_session_min`` moments is
        ``session_too_short``, whose message is never echoed. Nothing here logs."""
        settings = self._settings
        longest = timedelta(hours=settings.session_max_hours) // timedelta(minutes=1)
        if not settings.session_min_minutes <= planned_minutes <= longest:
            raise PlanningConflict(PlanningCode.PLANNED_MINUTES_OUT_OF_RANGE.value)
        try:
            instants = draw_moments(self._random, now, planned_minutes, settings)
        except SessionTooShort:
            raise PlanningConflict(PlanningCode.SESSION_TOO_SHORT.value) from None
        return tuple(
            NewSnapMoment(
                id=self._ids.new_id(), seq=index + 1, fire_at=SecretInstant(at), created_at=now
            )
            for index, at in enumerate(instants)
        )

    async def start(
        self,
        user_id: UUID,
        session_id: UUID,
        planned_minutes: int | None = None,
        *,
        consent_version: str | None = None,
        consent_locale: str | None = None,
    ) -> SessionView:
        """Start the caller's session (or re-proof a disputed one): ``live``, from its slot start
        until its day ends (AC-5.5, AC-4.15).

        Without ``planned_minutes``, and on every re-proof, it is the manual Start: marked
        ``manual`` with no snap and no moment (cotraining-D8). With it, the session's snap moments
        are drawn and stored server-side, and it is marked ``camera`` (W12a, AC-4.6); the response
        and the event are the manual Start's, so nothing tells the client when or how many.
        The product event carries the mode the Start wrote (W12a round 1, union review RT2):
        ``camera`` for a drawn Start, and never a moment, its time or its count.

        A camera Start needs ``consent_version`` (W15a, AC-4.5, AC-9.5): without one it is
        ``consent_required`` before the draw; with one the event stores the version and
        ``consent_locale`` with ``started_at``. The version is recorded, not judged."""

        async def handler(uow: UnitOfWork) -> tuple[tuple[bool, CheckInMode], NewEvent]:
            store = uow.planning
            now = self._clock.now()
            session, pact = await self._member_session(store, user_id, session_id)
            if session.user_id != user_id:
                raise PlanningConflict(PlanningCode.NOT_SESSION_OWNER.value)
            reproof = session.status == SessionStatus.DISPUTED.value
            camera = planned_minutes is not None and not reproof
            # No camera in the manual mode (cotraining-D8): there is no consent to withhold. The
            # camera Start's consent is the sheet's text version (W15a decision 2).
            consent = (consent_version is not None) if camera else True
            decision = decide_now(
                session_state(session, pact),
                Start(consent=consent, at=now),
                self._settings,
                reproof_limit=self._settings.reproof_limit,
            )
            self._refuse_if(decision)
            if planned_minutes is None or not camera:
                mode = CheckInMode.MANUAL
                updated = replace(
                    apply_state(session, decision.state, check_in_mode=mode.value),
                    snap_count=0,
                )
            else:
                moments = self._draw(now, planned_minutes)
                mode = CheckInMode.CAMERA
                updated = replace(
                    apply_state(session, decision.state, check_in_mode=mode.value),
                    snap_count=0,
                    planned_minutes=planned_minutes,
                )
                await uow.snap_moments.insert_moments(session.id, moments)
            recorded: dict[str, JsonValue] = (
                {"consent_version": consent_version, "consent_locale": consent_locale}
                if camera
                else {}
            )
            await store.update_session_progress(updated)
            await push(
                uow,
                self._ids,
                self._settings,
                now,
                trigger=Trigger.session_started,
                session=updated,
                recipient=other_member(pact, user_id),
                about=pact.member(user_id),
                rotate=True,
            )
            event = checkin_event(
                SessionEventKind.SESSION_STARTED,
                pact.id,
                user_id,
                updated,
                reproof=reproof,
                started_at=now.isoformat(),
                **recorded,
            )
            return (reproof, mode), event

        (reproof, mode), _ = await run_command(self._uow_factory, self._clock, handler)
        await self._record(
            AnalyticsEvent.SESSION_STARTED,
            user_id,
            EventProperties(mode=mode, reproof=reproof),
        )
        return await self._planning.session(user_id, session_id)

    async def end(self, user_id: UUID, session_id: UUID) -> SessionView:
        """End the caller's live session: ``submitted`` from ``session_min_minutes`` on, else
        ``missed`` (``below_minimum``). Submitting asks the partner to verify (outbox)."""

        async def handler(uow: UnitOfWork) -> tuple[SessionEventKind, NewEvent]:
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
                return SessionEventKind.SESSION_SUBMITTED, checkin_event(
                    SessionEventKind.SESSION_SUBMITTED,
                    pact.id,
                    user_id,
                    updated,
                    ended_at=at.isoformat(),
                    auto_ended=False,
                )
            await offer_rescue(uow, self._ids, self._settings, now, pact=pact, session=updated)
            return SessionEventKind.SESSION_MISSED, checkin_event(
                SessionEventKind.SESSION_MISSED,
                pact.id,
                user_id,
                updated,
                reason=SessionMissedReason.BELOW_MINIMUM.value,
            )

        kind, _ = await run_command(self._uow_factory, self._clock, handler)
        await self._record(_ANALYTICS_EVENT[kind.value], user_id)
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
            original = await apply_rescue(store, self._settings, pact, updated)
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
                **({} if original is None else {"rescued_session_id": str(original.id)}),
            )
            return None, event

        await run_command(self._uow_factory, self._clock, handler)
        await self._record(AnalyticsEvent.SESSION_VERIFIED, user_id)
        return await self._planning.session(user_id, session_id)

    async def dispute(self, user_id: UUID, session_id: UUID, reason: str) -> SessionView:
        """The partner disputes a submitted session with a reason: ``disputed`` (one re-proof
        left), or ``missed`` (``disputed_again``) on the second dispute (AC-5.1, AC-4.15)."""

        async def handler(uow: UnitOfWork) -> tuple[SessionEventKind, NewEvent]:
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
                await offer_rescue(uow, self._ids, self._settings, now, pact=pact, session=updated)
                return SessionEventKind.SESSION_MISSED, checkin_event(
                    SessionEventKind.SESSION_MISSED,
                    pact.id,
                    user_id,
                    updated,
                    reason=SessionMissedReason.DISPUTED_AGAIN.value,
                )
            disputed = SessionEventKind.SESSION_DISPUTED
            return disputed, checkin_event(disputed, pact.id, user_id, updated)

        kind, _ = await run_command(self._uow_factory, self._clock, handler)
        await self._record(_ANALYTICS_EVENT[kind.value], user_id)
        return await self._planning.session(user_id, session_id)

    # --- rescue (AC-5.6, W7c) ------------------------------------------------------------------

    async def rescue(self, user_id: UUID, session_id: UUID) -> SessionView:
        """The partner claims the rescue of a missed session: a new rescue row, the caller's,
        ``due`` now, which they start and end like any session. The claim consumes the week's
        allowance (``rescues_per_week``) and must come within ``rescue_window_hours`` of the miss;
        the answer is the rescue row."""

        async def handler(uow: UnitOfWork) -> tuple[UUID, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            session, pact = await self._member_session(store, user_id, session_id)
            rescues = await store.rescue_sessions(session.pact_week_id)
            code = claim_refusal(
                session,
                user_id,
                session_state(session, pact),
                rescued=any(r.rescue_of == session.id for r in rescues),
                used=len(rescues),
                now=now,
                settings=self._settings,
                reproof_limit=self._settings.reproof_limit,
            )
            if code is not None:
                raise PlanningConflict(code)
            record = rescue_record(self._ids, session, user_id, now, zone(pact))
            await store.insert_session(record)
            event = planning_event(
                RESCUE_CLAIMED,
                pact.id,
                user_id,
                session_id=str(record.id),
                rescue_of=str(session.id),
                owner_id=str(user_id),
                missed_owner_id=str(session.user_id),
                claimed_at=now.isoformat(),
            )
            return record.id, event

        rescue_id, _ = await run_command(self._uow_factory, self._clock, handler)
        await self._record(AnalyticsEvent.RESCUE_CLAIMED, user_id, NO_PROPERTIES)
        return await self._planning.session(user_id, rescue_id)


class PlanningLiveSessions:
    """The pact service's ``LiveSessionProbe`` over the sessions: a pact is live while one of its
    sessions is ``live`` (AC-2.4), which the manual check-in makes possible since W7."""

    def __init__(self, uow_factory: Callable[[], UnitOfWork]) -> None:
        self._uow_factory = uow_factory

    async def is_live(self, pact_id: UUID) -> bool:
        async with self._uow_factory() as uow:
            return await uow.planning.has_live_session(pact_id)
