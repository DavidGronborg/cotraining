"""The pact commands (W4, wp2-pact-api). Each public command makes one ``run_command`` call.

A command loads the pact's rows through ``uow.pacts``, builds the domain's ``PactState``, calls
``cotraining.domain.pact.decide`` where the domain has the command, writes the rows the decision
implies and returns its one event (AC-X2). The domain's event kinds are the event types; the three
commands the domain does not model (create, invite, accept) get handler types (W4 decision 2).
A refusal raises inside the handler, so nothing is written, no event either. Payloads carry ids,
field names and numbers, never the forfeit text, a name or an invite code (W3 decision 6).

``block`` (W10, wp9-report-block-admin; AC-9.1) is a fourth handler-typed command,
``user_blocked``: a block is pair-level, so the domain's ``Leave`` ends every pending, active or
paused pact the pair shares, and the same transaction writes the block row and ends each live
session of those pacts (``EndForPact``, ``pact_ended``). It writes no outbox row, so the partner is
not told (silence). A blocked pair cannot form or keep a pact by either path: ``accept_invite``
answers them as a bad code and ``renew`` as a partner who left (W10 decisions 7, 17 and 18).
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Sequence
from dataclasses import replace
from datetime import datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from cotraining.app.checkin.commands import apply_state, session_state
from cotraining.app.events import JsonValue, NewEvent, run_command
from cotraining.app.identity.rate_limit import SlidingWindowLimiter
from cotraining.app.identity.secrets_util import hash_token, new_opaque_token
from cotraining.app.pact.model import (
    DueReport,
    InviteNotFound,
    InvitePreview,
    InviteRateLimited,
    IssuedInvite,
    MemberView,
    PactConflict,
    PactHandlerCode,
    PactNotFound,
    PactView,
    ProposedTerms,
)
from cotraining.app.ports import (
    BlockRecord,
    Clock,
    IdSource,
    InviteRecord,
    LiveSessionProbe,
    PactMemberRecord,
    PactMemberTaken,
    PactRecord,
    PactStore,
    UnitOfWork,
)
from cotraining.domain.pact import (
    TERMINAL,
    Complete,
    ConsentPause,
    Leave,
    PactActivated,
    PactCommand,
    PactEvent,
    PactState,
    PactStatus,
    Renew,
    RequestPause,
    Resume,
    Sign,
    decide,
)
from cotraining.domain.pact_week import TERMINAL as WEEK_TERMINAL
from cotraining.domain.pact_week import WeekStatus
from cotraining.domain.planned_session import EndForPact
from cotraining.domain.planned_session import decide as decide_session
from cotraining.domain.planning_rules import plan_lock_at
from cotraining.domain.reliability import reliability
from cotraining.domain.state_machine import Refused
from cotraining.domain.zone_time import local_to_utc, week_start_date
from cotraining.settings import Settings


class NoLiveSession:
    """A ``LiveSessionProbe`` for which no pact is ever live: tests only since W7, whose
    production probe is ``cotraining.app.checkin.commands.PlanningLiveSessions``."""

    async def is_live(self, pact_id: UUID) -> bool:
        return False


def _event(kind: str, pact_id: UUID, actor_id: UUID | None, **payload: JsonValue) -> NewEvent:
    body: dict[str, JsonValue] = {"pact_id": str(pact_id)}
    if actor_id is not None:
        body["user_id"] = str(actor_id)
    body.update(payload)
    return NewEvent(type=kind, pact_id=pact_id, actor_id=actor_id, payload=body)


def _uuid(value: str | None) -> UUID | None:
    return None if value is None else UUID(value)


def _state(pact: PactRecord, members: Sequence[PactMemberRecord]) -> PactState:
    """The domain's view of the rows: members in ``joined_at`` order, targets in signing order."""
    signed = sorted(
        (m for m in members if m.signed_at is not None and m.weekly_target is not None),
        key=lambda m: (m.signed_at, m.user_id),
    )
    return PactState(
        pact_id=str(pact.id),
        status=PactStatus(pact.status),
        member_ids=tuple(str(m.user_id) for m in members),
        signed_by=frozenset(str(m.user_id) for m in signed),
        weekly_targets=tuple((str(m.user_id), m.weekly_target) for m in signed if m.weekly_target),
        ends_at=pact.ends_at,
        pause_requested_by=None
        if pact.pause_requested_by is None
        else str(pact.pause_requested_by),
        paused_until=pact.paused_until,
        renewed_at=pact.renewed_at,
        activated_at=pact.activated_at,
    )


async def _weeks_closed(uow: UnitOfWork, pact: PactRecord) -> None:
    """``PactConflict(weeks_open)`` while any week of the pact is not closed (W12a decision 3).

    Week rows exist only inside ``[starts_on, ends_at)``, and the last one closes at ``ends_at``
    or up to ``rescue_window_hours`` later; ``close_week`` refuses a pact that is no longer
    active, so completing earlier would lose the last week's streak and forfeit entries.
    """
    for week in await uow.planning.pact_weeks(pact.id):
        if WeekStatus(week.status) not in WEEK_TERMINAL:
            raise PactConflict(PactHandlerCode.WEEKS_OPEN.value)


def _with_state(pact: PactRecord, state: PactState) -> PactRecord:
    """``pact`` with the columns the domain owns taken from ``state``."""
    return replace(
        pact,
        status=state.status.value,
        pause_requested_by=_uuid(state.pause_requested_by),
        paused_until=state.paused_until,
        renewed_at=state.renewed_at,
        activated_at=state.activated_at,
    )


def _current(members: Sequence[PactMemberRecord]) -> list[PactMemberRecord]:
    return [m for m in members if m.left_at is None]


class PactService:
    """Create, invite, accept, sign, pause, resume, leave, renew and read pacts over the ports."""

    def __init__(
        self,
        *,
        uow_factory: Callable[[], UnitOfWork],
        clock: Clock,
        ids: IdSource,
        settings: Settings,
        live_sessions: LiveSessionProbe,
    ) -> None:
        self._uow_factory = uow_factory
        self._clock = clock
        self._ids = ids
        self._settings = settings
        self._live = live_sessions
        self._previews = SlidingWindowLimiter(
            clock,
            settings.invite_requests_per_client,
            timedelta(minutes=settings.invite_request_window_minutes),
        )

    # --- helpers -------------------------------------------------------------------------------

    async def _member_pact(
        self, store: PactStore, user_id: UUID, pact_id: UUID
    ) -> tuple[PactRecord, list[PactMemberRecord]]:
        """The pact, row-locked, and its member rows; ``PactNotFound`` unless a current member.

        The route's membership dependency answered 404 already; this re-check under the lock
        closes the window of a concurrent leave (plan Risks).
        """
        pact = await store.lock_pact(pact_id)
        if pact is None or await store.find_membership(pact_id, user_id) is None:
            raise PactNotFound
        return pact, list(await store.members(pact_id))

    def _decide(
        self, pact: PactRecord, members: Sequence[PactMemberRecord], command: PactCommand
    ) -> tuple[PactState, PactEvent]:
        decision = decide(_state(pact, members), command, self._settings)
        if isinstance(decision, Refused):
            raise PactConflict(decision.reason.value)
        (event,) = decision.events
        return decision.state, event

    def _open_invite(
        self, invite: InviteRecord | None, pact: PactRecord | None, current: int, now: datetime
    ) -> tuple[InviteRecord, PactRecord]:
        """The invite and its pact while the code can still be used; ``InviteNotFound`` else."""
        if (
            invite is None
            or pact is None
            or invite.accepted_by is not None
            or now >= invite.expires_at
            or pact.status != PactStatus.PENDING.value
            or current >= self._settings.pact_members
        ):
            raise InviteNotFound
        return invite, pact

    # --- create and invite ---------------------------------------------------------------------

    async def create(self, user_id: UUID, length_weeks: int, forfeit_text: str | None) -> PactView:
        """A ``pending`` pact in the creator's timezone, with the creator as its first member."""
        bounds = self._settings.pact_length_weeks_range
        if not bounds.min <= length_weeks <= bounds.max:
            raise PactConflict(PactHandlerCode.LENGTH_OUT_OF_RANGE.value)
        pact_id = self._ids.new_id()

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            now = self._clock.now()
            user = await uow.identity.get_user(user_id)
            if user is None:
                raise PactNotFound
            await uow.pacts.insert_pact(
                PactRecord(
                    id=pact_id,
                    status=PactStatus.PENDING.value,
                    created_by=user_id,
                    created_at=now,
                    timezone=user.timezone,
                    length_weeks=length_weeks,
                    forfeit_text=forfeit_text,
                )
            )
            await uow.pacts.insert_member(
                PactMemberRecord(pact_id=pact_id, user_id=user_id, joined_at=now)
            )
            return None, _event("pact_created", pact_id, user_id, length_weeks=length_weeks)

        await run_command(self._uow_factory, self._clock, handler)
        return await self.get(user_id, pact_id)

    async def issue_invite(self, user_id: UUID, pact_id: UUID) -> IssuedInvite:
        """A single-use code for the partner; the code is returned once and stored hashed."""
        plain = new_opaque_token(self._settings)
        invite_id = self._ids.new_id()

        async def handler(uow: UnitOfWork) -> tuple[IssuedInvite, NewEvent]:
            now = self._clock.now()
            pact, members = await self._member_pact(uow.pacts, user_id, pact_id)
            if PactStatus(pact.status) in TERMINAL:
                raise PactConflict("terminal_state")
            if pact.status != PactStatus.PENDING.value:
                raise PactConflict("illegal_transition")
            if len(_current(members)) >= self._settings.pact_members:
                raise PactConflict(PactHandlerCode.PACT_FULL.value)
            expires_at = now + timedelta(days=self._settings.invite_days)
            await uow.pacts.insert_invite(
                InviteRecord(
                    id=invite_id,
                    pact_id=pact_id,
                    code_hash=hash_token(plain),
                    issued_by=user_id,
                    issued_at=now,
                    expires_at=expires_at,
                )
            )
            issued = IssuedInvite(
                invite_id=invite_id, pact_id=pact_id, code=plain, expires_at=expires_at
            )
            return issued, _event("invite_issued", pact_id, user_id, invite_id=str(invite_id))

        issued, _ = await run_command(self._uow_factory, self._clock, handler)
        return issued

    async def preview_invite(self, code: str, client_key: str) -> InvitePreview:
        """The public preview: inviter display name, reliability, proposed terms (AC-2.2)."""
        if not self._previews.allow(client_key):
            raise InviteRateLimited
        digest = hash_token(code)
        async with self._uow_factory() as uow:
            now = self._clock.now()
            found = await uow.pacts.find_invite(digest)
            pact = None if found is None else await uow.pacts.get_pact(found.pact_id)
            current = 0 if pact is None else len(_current(await uow.pacts.members(pact.id)))
            invite, pact = self._open_invite(found, pact, current, now)
            inviter = await uow.identity.get_user(invite.issued_by)
        # No session facts exist before W6, so the score is the full scale (W4 decision 4).
        score = reliability((), str(invite.issued_by), now, self._settings)
        return InvitePreview(
            inviter_display_name=None if inviter is None else inviter.display_name,
            reliability=score,
            terms=ProposedTerms(length_weeks=pact.length_weeks, forfeit_text=pact.forfeit_text),
        )

    async def accept_invite(self, user_id: UUID, code: str) -> PactView:
        """Join the pact as its second member; the code is used up (AC-2.2)."""
        digest = hash_token(code)

        async def handler(uow: UnitOfWork) -> tuple[UUID, NewEvent]:
            store = uow.pacts
            now = self._clock.now()
            found = await store.find_invite(digest)
            pact = None if found is None else await store.lock_pact(found.pact_id)
            members = [] if pact is None else list(await store.members(pact.id))
            invite, pact = self._open_invite(found, pact, len(_current(members)), now)
            if any(m.user_id == user_id for m in members):
                raise InviteNotFound  # the caller's own pact (or one they already joined)
            for member in _current(members):
                if await uow.trust.blocked_between(user_id, member.user_id):
                    raise InviteNotFound  # a blocked pair: the block is not disclosed (W10)
            if not await store.mark_invite_accepted(invite.id, user_id, now):
                raise InviteNotFound  # lost a race with another accept of the same code
            try:
                await store.insert_member(
                    PactMemberRecord(pact_id=pact.id, user_id=user_id, joined_at=now)
                )
            except PactMemberTaken:
                raise InviteNotFound from None
            event = _event("invite_accepted", pact.id, user_id, invite_id=str(invite.id))
            return pact.id, event

        pact_id, _ = await run_command(self._uow_factory, self._clock, handler)
        return await self.get(user_id, pact_id)

    # --- transitions over the domain -----------------------------------------------------------

    async def sign(
        self,
        user_id: UUID,
        pact_id: UUID,
        weekly_target: int,
        *,
        consent_version: str | None = None,
        consent_locale: str | None = None,
    ) -> PactView:
        """Accept the terms with a weekly target; the last signature activates (AC-2.3).

        The sign event records the partner receive-consent text version and locale the signer
        read (THREAT-MODEL T8; W15a decision 4): the HTTP route requires them; an internal caller
        without them writes no consent key."""
        consent: dict[str, JsonValue] = (
            {}
            if consent_version is None
            else {"consent_version": consent_version, "consent_locale": consent_locale}
        )

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.pacts
            now = self._clock.now()
            pact, members = await self._member_pact(store, user_id, pact_id)
            if (
                pact.status == PactStatus.PENDING.value
                and len(_current(members)) < self._settings.pact_members
            ):
                raise PactConflict(PactHandlerCode.AWAITING_PARTNER.value)
            command = Sign(member_id=str(user_id), weekly_target=weekly_target, at=now)
            state, domain_event = self._decide(pact, members, command)
            member = next(m for m in members if m.user_id == user_id)
            await store.update_member(replace(member, signed_at=now, weekly_target=weekly_target))
            updated = _with_state(pact, state)
            if isinstance(domain_event, PactActivated):
                # The pact starts the first local Monday whose plan lock is still ahead and ends
                # length_weeks later at local midnight (W4 pact-api decisions 8 and 16); planning
                # (W6) reads both columns.
                zone = ZoneInfo(pact.timezone)
                starts_on = week_start_date(now, zone) + timedelta(weeks=1)
                while plan_lock_at(starts_on, zone, self._settings) <= now:
                    starts_on += timedelta(weeks=1)
                ends_at = local_to_utc(
                    starts_on + timedelta(weeks=pact.length_weeks), time.min, zone
                )
                updated = replace(updated, starts_on=starts_on, ends_at=ends_at)
            await store.update_pact(updated)
            event = _event(
                domain_event.kind.value, pact_id, user_id, weekly_target=weekly_target, **consent
            )
            return None, event

        await run_command(self._uow_factory, self._clock, handler)
        return await self.get(user_id, pact_id)

    async def _transition(
        self,
        user_id: UUID,
        pact_id: UUID,
        command: Callable[[datetime], PactCommand],
    ) -> None:
        """Pause request, early resume or leave: decide, store the pact columns, one event."""

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.pacts
            now = self._clock.now()
            pact, members = await self._member_pact(store, user_id, pact_id)
            built = command(now)
            state, domain_event = self._decide(pact, members, built)
            await store.update_pact(_with_state(pact, state))
            if isinstance(built, Leave):
                member = next(m for m in members if m.user_id == user_id)
                await store.update_member(replace(member, left_at=now))
            return None, _event(domain_event.kind.value, pact_id, user_id)

        await run_command(self._uow_factory, self._clock, handler)

    async def request_pause(self, user_id: UUID, pact_id: UUID) -> PactView:
        """Ask the partner for a pause. No reason field exists (AC-2.4)."""
        member = str(user_id)
        await self._transition(user_id, pact_id, lambda at: RequestPause(member_id=member, at=at))
        return await self.get(user_id, pact_id)

    async def consent_pause(self, user_id: UUID, pact_id: UUID) -> PactView:
        """The partner consents; never the requester, never during a live session (AC-2.4)."""
        live = await self._live.is_live(pact_id)

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.pacts
            now = self._clock.now()
            pact, members = await self._member_pact(store, user_id, pact_id)
            command = ConsentPause(member_id=str(user_id), live_session=live, at=now)
            state, _ = self._decide(pact, members, command)
            await store.update_pact(_with_state(pact, state))
            until = "" if state.paused_until is None else state.paused_until.isoformat()
            return None, _event("pact_paused", pact_id, user_id, paused_until=until)

        await run_command(self._uow_factory, self._clock, handler)
        return await self.get(user_id, pact_id)

    async def resume(self, user_id: UUID, pact_id: UUID) -> PactView:
        """End a pause early (AC-2.4)."""
        member = str(user_id)
        await self._transition(user_id, pact_id, lambda at: Resume(member_id=member, at=at))
        return await self.get(user_id, pact_id)

    async def leave(self, user_id: UUID, pact_id: UUID) -> None:
        """Leave at once: no consent, no reason (THREAT-MODEL T3). The leaver loses access."""
        member = str(user_id)
        await self._transition(user_id, pact_id, lambda at: Leave(member_id=member, at=at))

    async def block(self, user_id: UUID, pact_id: UUID) -> None:
        """Block the partner (AC-9.1): every running pact the pair shares ends silently, and each
        of their live sessions ends.

        A block is pair-level (W10 decisions 7 and 17): the route pact and every other pending,
        active or paused pact in which both are current members end by the domain's ``Leave``,
        which sets the blocker's ``left_at`` as ``leave`` does; a completed pact stays as history,
        and ``renew`` refuses it (decision 18). One ``blocks`` row names the route pact. Locks
        are taken pacts first, in id order (two crossed blocks cannot deadlock), then each ended
        pact's locked weeks (``lock_open_weeks``) before its live sessions are read, so a Start
        racing the block either committed its live session, which ends here ``missed`` with
        ``pact_ended``, or re-reads the ended pact and is refused. One ``user_blocked`` event:
        ``pact_id`` is the route pact, ``pact_ids`` every ended pact (route first). No outbox row:
        the partner is never pushed or told why."""
        running = {PactStatus.PENDING.value, PactStatus.ACTIVE.value, PactStatus.PAUSED.value}

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.pacts
            now = self._clock.now()
            candidates = {p.id for p in await store.list_pacts_for(user_id) if p.status in running}
            candidates.add(pact_id)
            locked: dict[UUID, PactRecord] = {}
            for candidate in sorted(candidates):
                found = await store.lock_pact(candidate)
                if found is not None:
                    locked[candidate] = found
            pact = locked.get(pact_id)
            if pact is None or await store.find_membership(pact_id, user_id) is None:
                raise PactNotFound  # re-checked under the lock: a concurrent leave
            members = list(await store.members(pact_id))
            partner = next((m for m in _current(members) if m.user_id != user_id), None)
            if partner is None:
                raise PactConflict(PactHandlerCode.NO_PARTNER.value)
            # The planning view of each pact before the leave, while both are current members.
            planning_pacts = {pact_id: await uow.planning.pact(pact_id)}
            state, _ = self._decide(pact, members, Leave(member_id=str(user_id), at=now))
            await store.update_pact(_with_state(pact, state))
            member = next(m for m in members if m.user_id == user_id)
            await store.update_member(replace(member, left_at=now))
            ended_pacts = [pact_id]
            for other_id in sorted(locked):
                other = locked[other_id]
                if other_id == pact_id or other.status not in running:
                    continue
                mine = await store.find_membership(other_id, user_id)
                if mine is None or await store.find_membership(other_id, partner.user_id) is None:
                    continue  # not shared with this partner (any more)
                planning_pacts[other_id] = await uow.planning.pact(other_id)
                other_members = list(await store.members(other_id))
                leave = Leave(member_id=str(user_id), at=now)
                other_state, _ = self._decide(other, other_members, leave)
                await store.update_pact(_with_state(other, other_state))
                await store.update_member(replace(mine, left_at=now))
                ended_pacts.append(other_id)
            await uow.trust.insert_block(
                BlockRecord(
                    blocker_id=user_id, blocked_id=partner.user_id, pact_id=pact_id, created_at=now
                )
            )
            ended: list[JsonValue] = []
            for ended_id in sorted(ended_pacts):
                await uow.planning.lock_open_weeks(ended_id)
                planning_pact = planning_pacts[ended_id]
                for session in await uow.planning.live_sessions_of(ended_id):
                    if planning_pact is None:
                        break
                    decision = decide_session(
                        session_state(session, planning_pact),
                        EndForPact(at=now),
                        self._settings,
                        reproof_limit=self._settings.reproof_limit,
                    )
                    if isinstance(decision, Refused):
                        raise PactConflict(decision.reason.value)
                    await uow.planning.update_session_progress(apply_state(session, decision.state))
                    ended.append(str(session.id))
            pact_ids: list[JsonValue] = [str(p) for p in ended_pacts]
            event = _event(
                "user_blocked",
                pact_id,
                user_id,
                blocked_id=str(partner.user_id),
                ended_session_ids=ended,
                pact_ids=pact_ids,
            )
            return None, event

        await run_command(self._uow_factory, self._clock, handler)

    async def renew(self, user_id: UUID, pact_id: UUID) -> PactView:
        """Renew a completed pact: a new ``pending`` pact, same members and terms (W4 decision 3).

        One command, one event: ``pact_renewed`` carries ``new_pact_id``, so replay derives the
        next pact from it (AC-X2). Both members sign the new pact again (AC-2.3).

        A member whose deletion is requested or done has left: the renewal is refused with
        ``partner_left``, so no new pending pact holds them (W10 rework round 3, F-M3).
        """
        new_id = self._ids.new_id()

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.pacts
            now = self._clock.now()
            pact, members = await self._member_pact(store, user_id, pact_id)
            if pact.status == PactStatus.ENDED.value:
                raise PactConflict(PactHandlerCode.PARTNER_LEFT.value)
            current = _current(members)
            for member in current:
                user = await uow.identity.get_user(member.user_id)
                if user is None or user.erasure_requested_at is not None:
                    raise PactConflict(PactHandlerCode.PARTNER_LEFT.value)
            for i, first in enumerate(current):
                for second in current[i + 1 :]:
                    if await uow.trust.blocked_between(first.user_id, second.user_id):
                        # A blocked pair never renews: the same answer as a partner who left,
                        # so the block is not disclosed (W10 decision 18).
                        raise PactConflict(PactHandlerCode.PARTNER_LEFT.value)
            state, _ = self._decide(pact, members, Renew(member_id=str(user_id), at=now))
            await store.update_pact(_with_state(pact, state))
            await store.insert_pact(
                PactRecord(
                    id=new_id,
                    status=PactStatus.PENDING.value,
                    created_by=user_id,
                    created_at=now,
                    timezone=pact.timezone,
                    length_weeks=pact.length_weeks,
                    forfeit_text=pact.forfeit_text,
                    renewed_from=pact.id,
                )
            )
            for member in _current(members):
                await store.insert_member(
                    PactMemberRecord(pact_id=new_id, user_id=member.user_id, joined_at=now)
                )
            return None, _event("pact_renewed", pact_id, user_id, new_pact_id=str(new_id))

        await run_command(self._uow_factory, self._clock, handler)
        return await self.get(user_id, new_id)

    # --- due transitions: ``complete_ended`` runs in the tick after week close (W12a);
    # ``expire_pauses`` is not wired (W12a decision 5) ---

    async def _due(
        self,
        pact_id: UUID,
        command: Callable[[datetime], PactCommand],
        *,
        guard: Callable[[UnitOfWork, PactRecord], Awaitable[None]] | None = None,
    ) -> bool:
        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.pacts
            now = self._clock.now()
            pact = await store.lock_pact(pact_id)
            if pact is None:
                raise PactNotFound
            if guard is not None:  # read under the pact's row lock, in the same transaction
                await guard(uow, pact)
            members = list(await store.members(pact_id))
            state, domain_event = self._decide(pact, members, command(now))
            await store.update_pact(_with_state(pact, state))
            return None, _event(domain_event.kind.value, pact_id, None)

        try:
            await run_command(self._uow_factory, self._clock, handler)
        except (PactConflict, PactNotFound):
            return False  # changed since it was listed: nothing to do
        return True

    async def _due_pacts(self, status: PactStatus) -> list[UUID]:
        async with self._uow_factory() as uow:
            due = await uow.pacts.due_pacts(self._clock.now())
        return [p.id for p in due if p.status == status.value]

    async def expire_pauses(self) -> int:
        """Resume every pause that has run out (``pause_max_days``); one command per pact."""
        done = 0
        for pact_id in await self._due_pacts(PactStatus.PAUSED):
            done += await self._due(pact_id, lambda at: Resume(member_id=None, at=at))
        return done

    async def complete_ended(self) -> DueReport:
        """The tick's completion step (W12a): complete every active pact at or past its
        ``ends_at`` whose weeks have all closed; one command per pact.

        A pact with a week still open is refused (``weeks_open``) with no event, so the next beat
        retries it. A pact whose command raises anything else is rolled back, counted by its
        exception class and skipped, so it never stops the pacts behind it (W12a decision 2).
        """
        done = 0
        failures: list[str] = []
        for pact_id in await self._due_pacts(PactStatus.ACTIVE):
            try:
                done += await self._due(pact_id, lambda at: Complete(at=at), guard=_weeks_closed)
            except Exception as exc:  # rolled back; the next beat retries it (F-M1 pattern)
                failures.append(type(exc).__name__)
        return DueReport(done=done, failures=tuple(failures))

    async def complete_due(self) -> int:
        """Complete every active pact at or past its ``ends_at`` whose weeks have all closed;
        one command per pact (``complete_ended``'s count)."""
        return (await self.complete_ended()).done

    # --- reads ---------------------------------------------------------------------------------

    async def is_member(self, user_id: UUID, pact_id: UUID) -> bool:
        """Whether the user is a current member: the membership dependency's question."""
        async with self._uow_factory() as uow:
            return await uow.pacts.find_membership(pact_id, user_id) is not None

    async def _view(self, uow: UnitOfWork, pact: PactRecord) -> PactView:
        views = []
        for m in await uow.pacts.members(pact.id):
            user = await uow.identity.get_user(m.user_id)
            views.append(
                MemberView(
                    user_id=m.user_id,
                    display_name=None if user is None else user.display_name,
                    joined_at=m.joined_at,
                    signed_at=m.signed_at,
                    weekly_target=m.weekly_target,
                    left_at=m.left_at,
                )
            )
        return PactView(
            id=pact.id,
            status=pact.status,
            created_by=pact.created_by,
            created_at=pact.created_at,
            timezone=pact.timezone,
            length_weeks=pact.length_weeks,
            forfeit_text=pact.forfeit_text,
            starts_on=pact.starts_on,
            ends_at=pact.ends_at,
            activated_at=pact.activated_at,
            pause_requested_by=pact.pause_requested_by,
            paused_until=pact.paused_until,
            renewed_at=pact.renewed_at,
            renewed_from=pact.renewed_from,
            members=views,
        )

    async def get(self, user_id: UUID, pact_id: UUID) -> PactView:
        async with self._uow_factory() as uow:
            pact = await uow.pacts.get_pact(pact_id)
            if pact is None or await uow.pacts.find_membership(pact_id, user_id) is None:
                raise PactNotFound
            return await self._view(uow, pact)

    async def list_for(self, user_id: UUID) -> list[PactView]:
        """The pacts the user is a current member of (W4 decision 10)."""
        async with self._uow_factory() as uow:
            return [await self._view(uow, p) for p in await uow.pacts.list_pacts_for(user_id)]
