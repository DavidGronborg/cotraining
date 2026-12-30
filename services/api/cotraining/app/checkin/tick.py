"""The tick's check-in steps (W7, wp5-manual-checkin-api; cotraining-D8), each beat, in order:
auto-end, expire-dispute, mark-missed, auto-approve, week close.

Each step lists its candidates in a read unit (sessions, or weeks, of ``locked`` weeks of
``active`` pacts whose instant has come), then runs one ``run_command`` per candidate through its
public per-candidate method. That handler row-locks the week, re-reads the row and decides with the
landed machines; when the machine refuses (the candidate was handled since it was listed, or
nothing is left to do), the handler raises ``PlanningConflict`` and the command rolls back with no
event: a no-op. That refusal check is each handler's idempotency guard, so a second run of any
step, or a stale candidate replayed, changes nothing and writes no event (AC-X3).

- **Auto-end**: a ``live`` session from ``started_at + session_max_hours`` is ended at that
  instant (``submitted``, or ``missed`` below ``session_min_minutes``), so a forgotten session
  cannot hold its week open; submitting asks the partner to verify (``session_finished``).
- **Expire-dispute** (AC-4.15): a ``disputed`` session not re-proven by its day end is ``missed``
  (``dispute_expired``).
- **Mark-missed** (AC-5.5): a ``planned`` or ``due`` session not started by its day end (the
  next local midnight in the pact's zone) is ``missed`` (``day_ended``); a ``live`` one continues.
- **Auto-approve** (AC-5.3): a ``submitted`` session from ``ended_at + verify_timeout_hours`` is
  ``verified`` with ``verdict_source = 'auto'`` and no verifier. No push (W7 decision 8). A rescue
  row verified this way flips its original ``missed -> rescued`` in the same command (W7c).
- **Week close** (AC-5.6, AC-5.7, AC-5.8): a ``locked`` week from its local end, once every
  session and rescue row is terminal, no earlier week of the pact is still locked and no rescue
  window of the week is still open (a missed session with no rescue row, while the week has a
  rescue left: ``rescue_deadline(missed_at)``), closes ``succeeded`` only if every member's own
  verified plus rescued count meets their target (a verified rescue row counts for nobody's
  verified; its original counts as rescued for its owner); ``streak_after`` is the previous closed
  week's streak through ``next_streak`` (+1 or 0), and each member short of target gets one
  forfeit entry with the pact's forfeit text and the other member as creditor. A rescue landing
  after the week's end still counts for its week, because the close waits for it.

A candidate whose command raises anything but that refusal is rolled back with no event, counted
by its exception class in ``take_failures()`` and skipped, so it never stops the candidates behind
it in its step; the next beat retries it (W12a decision 2, the F-M1 rule of W10).

Every step that makes a planned session ``missed`` (auto-end below minimum, expire-dispute,
mark-missed) offers the owner's partner a rescue in the outbox (``session_missed``, W7c), keyed by
session and recipient, so a rerun adds nothing.

Nothing is sent (D6). The steps run only when the tick has a database (``ct_jobs``); see
``cotraining.composition.build_checkin_tick``.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Sequence
from datetime import datetime, timedelta
from uuid import UUID

from cotraining.app.checkin.commands import (
    apply_rescue,
    apply_state,
    checkin_event,
    locked_session,
    offer_rescue,
    other_member,
    push,
    require_open,
    session_state,
)
from cotraining.app.checkin.model import CheckInCode
from cotraining.app.checkin.rescue import week_rescue_counts
from cotraining.app.events import JsonValue, NewEvent, run_command
from cotraining.app.planning.commands import planning_event, zone
from cotraining.app.planning.model import PlanningCode, PlanningConflict, PlanningNotFound
from cotraining.app.ports import (
    Clock,
    ForfeitEntryRecord,
    IdSource,
    PactWeekRecord,
    PlannedSessionRecord,
    PlanningPact,
    PlanningStore,
    UnitOfWork,
)
from cotraining.domain import week_close
from cotraining.domain.checkin import VerdictSource, all_terminal, decide_now
from cotraining.domain.pact import PactStatus
from cotraining.domain.pact_week import PactWeekState, WeekEventKind, WeekStatus
from cotraining.domain.planned_session import (
    End,
    ExpireDispute,
    MarkMissed,
    SessionEventKind,
    SessionMissedReason,
    SessionStatus,
)
from cotraining.domain.planning import week_bounds
from cotraining.domain.planning_rules import day_close_at, is_past, verify_deadline
from cotraining.domain.push_copy import Trigger
from cotraining.domain.rescue import rescue_tallies
from cotraining.domain.state_machine import Refused
from cotraining.domain.streak import next_streak
from cotraining.domain.verdict import auto_verdict
from cotraining.settings import Settings

_VERIFIED = SessionStatus.VERIFIED.value


class CheckInTick:
    """The five check-in steps; each returns how many commands it completed; a candidate that
    raised is counted in ``take_failures()`` by class name."""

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
            return False  # handled since it was listed, or nothing to do: a no-op
        except Exception as exc:
            # The candidate's command rolled back; the step goes on to the next candidate and the
            # next beat retries this one (F-M1 pattern, W12a decision 2).
            self._failures.append(type(exc).__name__)
            return False
        return True

    async def _due_sessions(
        self,
        statuses: Sequence[SessionStatus],
        due: Callable[[PlannedSessionRecord, PlanningPact, datetime], bool],
    ) -> list[UUID]:
        """The ids of the open sessions in ``statuses`` whose instant has come at ``now``."""
        found: list[UUID] = []
        async with self._uow_factory() as uow:
            store = uow.planning
            now = self._clock.now()
            pacts: dict[UUID, PlanningPact | None] = {}
            weeks: dict[UUID, PactWeekRecord | None] = {}
            for session in await store.open_sessions([s.value for s in statuses]):
                if session.pact_week_id not in weeks:
                    weeks[session.pact_week_id] = await store.get_week(session.pact_week_id)
                week = weeks[session.pact_week_id]
                if week is None:  # pragma: no cover - a session's week is never deleted
                    continue
                if week.pact_id not in pacts:
                    pacts[week.pact_id] = await store.pact(week.pact_id)
                pact = pacts[week.pact_id]
                if pact is not None and due(session, pact, now):
                    found.append(session.id)
        return found

    @staticmethod
    async def _open_session(
        store: PlanningStore, session_id: UUID
    ) -> tuple[PlannedSessionRecord, PlanningPact]:
        session, week, pact = await locked_session(store, session_id)
        require_open(pact, week)
        return session, pact

    def _day_end(self, session: PlannedSessionRecord, pact: PlanningPact) -> datetime:
        return day_close_at(session.scheduled_day, zone(pact))

    def _auto_end_at(self, session: PlannedSessionRecord) -> datetime | None:
        if session.started_at is None:
            return None
        return session.started_at + timedelta(hours=self._settings.session_max_hours)

    # --- auto-end ------------------------------------------------------------------------------

    async def end_overdue(self) -> int:
        """End every live session that has run ``session_max_hours``."""

        def due(session: PlannedSessionRecord, _pact: PlanningPact, now: datetime) -> bool:
            at = self._auto_end_at(session)
            return at is not None and is_past(now, at)

        done = 0
        for session_id in await self._due_sessions([SessionStatus.LIVE], due):
            done += await self.end_session(session_id)
        return done

    async def end_session(self, session_id: UUID) -> bool:
        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            session, pact = await self._open_session(store, session_id)
            at = self._auto_end_at(session)
            if at is None or not is_past(now, at):
                raise PlanningConflict(CheckInCode.NOT_DUE.value)
            decision = decide_now(
                session_state(session, pact),
                End(at=at),
                self._settings,
                reproof_limit=self._settings.reproof_limit,
            )
            if isinstance(decision, Refused):
                raise PlanningConflict(decision.reason.value)
            updated = apply_state(session, decision.state)
            await store.update_session_progress(updated)
            if updated.status == SessionStatus.MISSED.value:
                await offer_rescue(uow, self._ids, self._settings, now, pact=pact, session=updated)
                return None, checkin_event(
                    SessionEventKind.SESSION_MISSED,
                    pact.id,
                    None,
                    updated,
                    reason=SessionMissedReason.BELOW_MINIMUM.value,
                )
            await push(
                uow,
                self._ids,
                self._settings,
                now,
                trigger=Trigger.session_finished,
                session=updated,
                recipient=other_member(pact, session.user_id),
                about=pact.member(session.user_id),
            )
            return None, checkin_event(
                SessionEventKind.SESSION_SUBMITTED,
                pact.id,
                None,
                updated,
                ended_at=at.isoformat(),
                auto_ended=True,
            )

        return await self._attempt(handler)

    # --- expire-dispute (AC-4.15) --------------------------------------------------------------

    async def expire_disputes(self) -> int:
        """Miss every disputed session whose day has ended without a re-proof."""

        def due(session: PlannedSessionRecord, pact: PlanningPact, now: datetime) -> bool:
            return is_past(now, self._day_end(session, pact))

        done = 0
        for session_id in await self._due_sessions([SessionStatus.DISPUTED], due):
            done += await self.expire_dispute(session_id)
        return done

    async def expire_dispute(self, session_id: UUID) -> bool:
        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            session, pact = await self._open_session(store, session_id)
            decision = decide_now(
                session_state(session, pact),
                ExpireDispute(at=now),
                self._settings,
                reproof_limit=self._settings.reproof_limit,
            )
            if isinstance(decision, Refused):
                raise PlanningConflict(decision.reason.value)
            updated = apply_state(session, decision.state)
            await store.update_session_progress(updated)
            await offer_rescue(uow, self._ids, self._settings, now, pact=pact, session=updated)
            return None, checkin_event(
                SessionEventKind.SESSION_MISSED,
                pact.id,
                None,
                updated,
                reason=SessionMissedReason.DISPUTE_EXPIRED.value,
            )

        return await self._attempt(handler)

    # --- mark-missed (AC-5.5) ------------------------------------------------------------------

    async def mark_missed(self) -> int:
        """Miss every planned or due session not started by its day end."""

        def due(session: PlannedSessionRecord, pact: PlanningPact, now: datetime) -> bool:
            return is_past(now, self._day_end(session, pact))

        done = 0
        statuses = [SessionStatus.PLANNED, SessionStatus.DUE]
        for session_id in await self._due_sessions(statuses, due):
            done += await self.mark_missed_session(session_id)
        return done

    async def mark_missed_session(self, session_id: UUID) -> bool:
        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            session, pact = await self._open_session(store, session_id)
            decision = decide_now(
                session_state(session, pact),
                MarkMissed(at=now),
                self._settings,
                reproof_limit=self._settings.reproof_limit,
            )
            if isinstance(decision, Refused):
                raise PlanningConflict(decision.reason.value)
            updated = apply_state(session, decision.state)
            await store.update_session_progress(updated)
            await offer_rescue(uow, self._ids, self._settings, now, pact=pact, session=updated)
            return None, checkin_event(
                SessionEventKind.SESSION_MISSED,
                pact.id,
                None,
                updated,
                reason=SessionMissedReason.DAY_ENDED.value,
            )

        return await self._attempt(handler)

    # --- auto-approve (AC-5.3) -----------------------------------------------------------------

    async def auto_approve(self) -> int:
        """Approve every submitted session whose verify window has closed."""

        def due(session: PlannedSessionRecord, _pact: PlanningPact, now: datetime) -> bool:
            ended = session.ended_at
            return ended is not None and is_past(now, verify_deadline(ended, self._settings))

        done = 0
        for session_id in await self._due_sessions([SessionStatus.SUBMITTED], due):
            done += await self.auto_approve_session(session_id)
        return done

    async def auto_approve_session(self, session_id: UUID) -> bool:
        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            session, pact = await self._open_session(store, session_id)
            decision = auto_verdict(
                session_state(session, pact),
                now,
                self._settings,
                reproof_limit=self._settings.reproof_limit,
            )
            if isinstance(decision, Refused):
                raise PlanningConflict(decision.reason.value)
            updated = apply_state(
                session,
                decision.state,
                verdict_source=VerdictSource.AUTO.value,
                verified_by=None,
                verified_at=now,
            )
            await store.update_session_progress(updated)
            original = await apply_rescue(store, self._settings, pact, updated)
            return None, checkin_event(
                SessionEventKind.SESSION_VERIFIED,
                pact.id,
                None,
                updated,
                by=None,
                source=VerdictSource.AUTO.value,
                **({} if original is None else {"rescued_session_id": str(original.id)}),
            )

        return await self._attempt(handler)

    # --- week close (AC-5.7, AC-5.8) -----------------------------------------------------------

    async def close_weeks(self) -> int:
        """Close every locked week of an active pact whose local week has ended."""
        candidates: list[UUID] = []
        async with self._uow_factory() as uow:
            store = uow.planning
            now = self._clock.now()
            pacts: dict[UUID, PlanningPact | None] = {}
            for week in await store.locked_weeks():
                if week.pact_id not in pacts:
                    pacts[week.pact_id] = await store.pact(week.pact_id)
                pact = pacts[week.pact_id]
                if pact is not None and is_past(now, week_bounds(week.week_start, zone(pact))[1]):
                    candidates.append(week.id)
        done = 0
        for week_id in candidates:
            done += await self.close_week(week_id)
        return done

    async def close_week(self, week_id: UUID) -> bool:
        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            store = uow.planning
            now = self._clock.now()
            week = await store.lock_week(week_id)
            pact = None if week is None else await store.pact(week.pact_id)
            if week is None or pact is None:
                raise PlanningNotFound
            if pact.status != PactStatus.ACTIVE.value:
                raise PlanningConflict(PlanningCode.PACT_NOT_ACTIVE.value)
            state = PactWeekState(
                pact_id=str(pact.id),
                week_start=week.week_start,
                status=WeekStatus(week.status),
                locks_at=week.locks_at,
            )
            sessions = await store.sessions(week.id)
            rescues = await store.rescue_sessions(week.id)
            earlier = [w for w in await store.pact_weeks(pact.id) if w.week_start < week.week_start]
            if state.status is WeekStatus.LOCKED:
                if not all_terminal(SessionStatus(s.status) for s in (*sessions, *rescues)):
                    raise PlanningConflict(CheckInCode.SESSIONS_OPEN.value)
                if any(w.status == WeekStatus.LOCKED.value for w in earlier):
                    raise PlanningConflict(CheckInCode.EARLIER_WEEK_OPEN.value)
            plans = {p.user_id: p.target for p in await store.week_plans(week.id)}
            if any(m.id not in plans for m in pact.members):  # pragma: no cover - lock needs all
                raise PlanningConflict(PlanningCode.PLAN_INCOMPLETE.value)
            targets = {str(m.id): plans[m.id] for m in pact.members}
            # Own planned sessions only: a verified rescue row counts for nobody's verified.
            verified: dict[str, int] = {}
            for s in sessions:
                if s.status == _VERIFIED:
                    verified[str(s.user_id)] = verified.get(str(s.user_id), 0) + 1
            rescued, deadlines = week_rescue_counts(sessions, rescues, self._settings)
            tallies = rescue_tallies(targets, verified, rescued)
            decision = week_close.close_week(
                state,
                tallies,
                now=now,
                week_end_at=week_bounds(week.week_start, zone(pact))[1],
                rescue_deadlines=deadlines,
                settings=self._settings,
            )
            if isinstance(decision, Refused):
                raise PlanningConflict(decision.reason.value)
            closed = [w for w in earlier if w.streak_after is not None]
            previous = closed[-1].streak_after if closed else None
            outcome = week_close.week_outcome(tallies, self._settings)
            streak = next_streak(previous or 0, outcome)
            await store.close_week(week.id, decision.state.status.value, now, streak)
            short = week_close.members_short(tallies)
            short_ids: list[JsonValue] = list(short)
            for member_id in short:
                user_id = UUID(member_id)
                creditor = other_member(pact, user_id)
                await store.insert_forfeit(
                    ForfeitEntryRecord(
                        id=self._ids.new_id(),
                        pact_id=pact.id,
                        pact_week_id=week.id,
                        user_id=user_id,
                        creditor_id=None if creditor is None else creditor.id,
                        forfeit_text=pact.forfeit_text,
                        created_at=now,
                    )
                )
            event = planning_event(
                WeekEventKind.WEEK_CLOSED.value,
                pact.id,
                None,
                week_id=str(week.id),
                week_start=week.week_start.isoformat(),
                outcome=outcome.value,
                streak=streak,
                short=short_ids,
            )
            return None, event

        return await self._attempt(handler)
