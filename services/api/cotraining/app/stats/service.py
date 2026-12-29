"""Member reads of the game projections and the creditor's settle (W7, wp6-projections-stats-api).

``pact_stats`` is the ``pact_stats`` read model of AC-6.7, computed from the projection rows when
read, never stored (AC-6.6): XP total and level from the pact's ``xp_entries`` (``level_for``),
the streak count from the closed-week facts (``fold_streak``), ``streak_state`` from
``StreakInputs`` at the injected clock's ``now``, each current member's reliability over the facts
they own (AC-6.2) and the badges. Nothing in it depends on who asks, so both partners see the same
answer.

``StreakInputs`` (round 1 decision 4, with rescue since round 2): ``last_close`` is the outcome of
the latest closed week; ``verified_since_close`` is whether a session was verified after that
close. A live week is a locked week whose close may not run yet by the close's own rule
(``domain.planning_rules.week_close_at``): its local end has not passed, or one of its rescue
windows is still open, whether the miss is unclaimed (``app.checkin.rescue.week_rescue_counts``)
or its rescue row is claimed (round 3, F-M4). Two are live at once from the next week's lock to
this week's end and through a rescue window that runs past it, and both are read.
``owed_deadlines`` hold, per live week, the week end once for each current member's planned
session still ``planned``, ``due``, ``live`` or ``disputed``, the later of the week end and its
window for each such rescue row, plus each open rescue deadline (a miss with no rescue row while
the week has a rescue left), AC-6.7's "the rescue window ends". ``rescue_used_this_week`` is
whether a planned session of a live week is ``rescued`` (a verified rescue).

``week_recap`` is one week's sessions (``rescued`` counts a member's planned sessions saved by a
verified rescue; a rescue row counts for nobody's ``verified``), outcome, streak and XP (the
rescue rows' XP included), and its forfeit entries; no snap
field (D6: none exist before the gate). ``forfeits`` is the pact's ledger (AC-6.4): never an
amount or a currency (E6-4). ``settle`` is the creditor's mark on an entry, one ``run_command``
and one ``forfeit_settled`` event; it moves no money.

The router checks membership first (``require_member``); every method checks it again and
refuses a non-member, a missing week or another pact's entry with ``StatsNotFound`` (AC-X7).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from cotraining.app.checkin.rescue import week_rescue_counts
from cotraining.app.events import NewEvent, run_command
from cotraining.app.planning.commands import planning_event, zone
from cotraining.app.ports import (
    Clock,
    ForfeitRecord,
    PactWeekRecord,
    PlanningPact,
    PlanningStore,
    UnitOfWork,
)
from cotraining.app.stats.model import (
    BadgeView,
    ForfeitView,
    MemberRecapView,
    MemberStatsView,
    PactStatsView,
    StatsCode,
    StatsConflict,
    StatsNotFound,
    WeekRecapView,
)
from cotraining.domain.badges import BadgeAward, BadgeOwner
from cotraining.domain.game_facts import GameFact, SessionVerifiedFact, WeekClosedFact, resolved
from cotraining.domain.pact_week import WeekOutcome, WeekStatus
from cotraining.domain.planned_session import SessionMissedReason, SessionStatus
from cotraining.domain.planning import week_bounds
from cotraining.domain.planning_rules import is_past, rescue_deadline, week_close_at
from cotraining.domain.reliability import reliability
from cotraining.domain.streak import StreakInputs, fold_streak, streak_state
from cotraining.domain.xp import level_for
from cotraining.settings import Settings

FORFEIT_SETTLED = "forfeit_settled"

# A session in one of these states is still owed in the current week (research decision 4).
_OWED: frozenset[str] = frozenset(
    {
        SessionStatus.PLANNED.value,
        SessionStatus.DUE.value,
        SessionStatus.LIVE.value,
        SessionStatus.DISPUTED.value,
    }
)


_RESCUED = SessionStatus.RESCUED.value


@dataclass(frozen=True, slots=True)
class _CurrentWeek:
    """What ``streak_state`` reads of the current week: the owed deadlines and the rescue."""

    owed: tuple[datetime, ...] = ()
    rescue_used: bool = False


def closed_weeks(facts: Sequence[GameFact]) -> list[WeekClosedFact]:
    """The pact's closed weeks, one fact per week (``resolved``), in ``week_start`` order."""
    weeks = [f for f in resolved(facts) if isinstance(f, WeekClosedFact)]
    return sorted(weeks, key=lambda w: w.week_start)


def _outcome(week: WeekClosedFact) -> WeekOutcome:
    return WeekOutcome.SUCCEEDED if week.succeeded else WeekOutcome.FAILED


def _badges(awards: Sequence[BadgeAward]) -> list[BadgeView]:
    ordered = sorted(awards, key=lambda a: (a.at, a.badge.value))
    return [BadgeView(badge=a.badge.value, awarded_at=a.at) for a in ordered]


def _forfeit_view(entry: ForfeitRecord, weeks: Mapping[UUID, date]) -> ForfeitView:
    return ForfeitView(
        id=entry.id,
        pact_week_id=entry.pact_week_id,
        week_start=weeks.get(entry.pact_week_id),
        user_id=entry.user_id,
        creditor_id=entry.creditor_id,
        forfeit_text=entry.forfeit_text,
        created_at=entry.created_at,
        settled_at=entry.settled_at,
        settled_by=entry.settled_by,
    )


async def _member_pact(store: PlanningStore, user_id: UUID, pact_id: UUID) -> PlanningPact:
    pact = await store.pact(pact_id)
    if pact is None or pact.member(user_id) is None:
        raise StatsNotFound
    return pact


class StatsService:
    """Stats, weekly recap and forfeit ledger reads, and the creditor's settle (WP6)."""

    def __init__(
        self,
        *,
        uow_factory: Callable[[], UnitOfWork],
        clock: Clock,
        settings: Settings,
    ) -> None:
        self._uow_factory = uow_factory
        self._clock = clock
        self._settings = settings

    async def _owed(
        self,
        store: PlanningStore,
        pact: PlanningPact,
        weeks: Sequence[PactWeekRecord],
        now: datetime,
    ) -> _CurrentWeek:
        """The live weeks' owed deadlines and whether a rescue saved one of their sessions.

        A locked week is live until the instant its close may run, the close's own rule
        (``week_close_at``): its local end or, later, the last of its open rescue deadlines (a
        miss with no rescue row) and its rescue rows' windows (round 3, F-M4: a Sunday miss's
        rescue claimed after the week end keeps the week live until that window ends, or until
        the close, whichever comes first, since a closed week is no longer ``locked``). Two
        weeks are live at once from the next week's lock (Sunday 20:00) to this week's end, and
        while a Sunday miss's rescue runs past it, so every live week is read, oldest first, and
        their owed deadlines merged (round 2 rework, F-M1). A planned session still owed owes
        until the week end; a rescue row still owed, until the later of the week end and its
        window."""
        tz = zone(pact)
        members = {m.id for m in pact.members}
        locked = [w for w in weeks if w.status == WeekStatus.LOCKED.value]
        owed: list[datetime] = []
        rescue_used = False
        for week in sorted(locked, key=lambda w: w.week_start):
            week_end = week_bounds(week.week_start, tz)[1]
            sessions = await store.sessions(week.id)
            rescues = await store.rescue_sessions(week.id)
            _, deadlines = week_rescue_counts(sessions, rescues, self._settings)
            by_id = {s.id: s for s in sessions}
            windows: dict[UUID, datetime] = {}
            for r in rescues:
                original = None if r.rescue_of is None else by_id.get(r.rescue_of)
                missed_at = None if original is None else original.missed_at
                window = (
                    week_end if missed_at is None else rescue_deadline(missed_at, self._settings)
                )
                windows[r.id] = max(week_end, window)
            if is_past(now, week_close_at(week_end, (*deadlines, *windows.values()))):
                continue
            owed.extend(week_end for s in sessions if s.user_id in members and s.status in _OWED)
            owed.extend(
                windows[r.id] for r in rescues if r.user_id in members and r.status in _OWED
            )
            owed.extend(d for d in deadlines if not is_past(now, d))
            rescue_used = rescue_used or any(s.status == _RESCUED for s in sessions)
        return _CurrentWeek(owed=tuple(owed), rescue_used=rescue_used)

    async def pact_stats(self, user_id: UUID, pact_id: UUID) -> PactStatsView:
        """The pact's XP, level, streak, ``streak_state``, badges and members' reliability."""
        now = self._clock.now()
        async with self._uow_factory() as uow:
            pact = await _member_pact(uow.planning, user_id, pact_id)
            stats = uow.stats
            facts = await stats.facts_for_pact(str(pact_id))
            entries = await stats.xp_entries(str(pact_id))
            pact_badges = await stats.badges(BadgeOwner.PACT.value, [str(pact_id)])
            member_ids = [str(m.id) for m in pact.members]
            user_badges = await stats.badges(BadgeOwner.USER.value, member_ids)
            member_facts = {m: await stats.facts_for_user(m) for m in member_ids}
            weeks = await uow.planning.pact_weeks(pact_id)
            current = await self._owed(uow.planning, pact, weeks, now)
        xp = sum(e.xp for e in entries)
        closed = closed_weeks(facts)
        count = fold_streak(_outcome(w) for w in closed)
        last = closed[-1] if closed else None
        verified_since = any(
            isinstance(f, SessionVerifiedFact) and (last is None or f.verified_at > last.closed_at)
            for f in resolved(facts)
        )
        state = streak_state(
            StreakInputs(
                count=count,
                last_close=None if last is None else _outcome(last),
                verified_since_close=verified_since,
                rescue_used_this_week=current.rescue_used,
                owed_deadlines=current.owed,
            ),
            now=now,
            settings=self._settings,
        )
        members = [
            MemberStatsView(
                user_id=UUID(m),
                reliability=reliability(member_facts[m], m, now, self._settings),
                badges=_badges([a for a in user_badges if a.owner_id == m]),
            )
            for m in member_ids
        ]
        return PactStatsView(
            pact_id=pact_id,
            xp=xp,
            level=level_for(xp, self._settings),
            streak=count,
            streak_state=state.value,
            milestone=count if count in self._settings.streak_milestones else None,
            badges=_badges(pact_badges),
            members=members,
        )

    async def week_recap(self, user_id: UUID, pact_id: UUID, week_start: date) -> WeekRecapView:
        """One week of the pact (its local Monday): members, outcome, streak, XP, forfeits."""
        async with self._uow_factory() as uow:
            store = uow.planning
            pact = await _member_pact(store, user_id, pact_id)
            week = await store.week(pact_id, week_start)
            if week is None:
                raise StatsNotFound
            sessions = await store.sessions(week.id)
            rescues = await store.rescue_sessions(week.id)
            plans = {p.user_id: p.target for p in await store.week_plans(week.id)}
            entries = await uow.stats.xp_entries(str(pact_id))
            forfeits = [f for f in await uow.stats.forfeits(pact_id) if f.pact_week_id == week.id]
            member_facts = {m.id: await uow.stats.facts_for_user(str(m.id)) for m in pact.members}
        week_end = week_bounds(week.week_start, zone(pact))[1]
        subjects = (
            {str(s.id) for s in sessions}
            | {str(r.id) for r in rescues}
            | {f"{pact_id}:{week.week_start.isoformat()}"}
        )
        members = [
            MemberRecapView(
                user_id=m.id,
                target=plans.get(m.id),
                verified=sum(
                    1
                    for s in sessions
                    if s.user_id == m.id and s.status == SessionStatus.VERIFIED.value
                ),
                # A session a block ended (``pact_ended``, W10) was not the member's miss: the
                # recap of the ended pact's week does not count it (review F-m1).
                missed=sum(
                    1
                    for s in sessions
                    if s.user_id == m.id
                    and s.status == SessionStatus.MISSED.value
                    and s.missed_reason != SessionMissedReason.PACT_ENDED.value
                ),
                rescued=sum(1 for s in sessions if s.user_id == m.id and s.status == _RESCUED),
                reliability=reliability(member_facts[m.id], str(m.id), week_end, self._settings),
            )
            for m in pact.members
        ]
        return WeekRecapView(
            pact_id=pact_id,
            week_start=week.week_start,
            status=week.status,
            closed_at=week.closed_at,
            streak=week.streak_after,
            xp=sum(e.xp for e in entries if e.subject_id in subjects),
            members=members,
            forfeits=[_forfeit_view(f, {week.id: week.week_start}) for f in forfeits],
        )

    async def forfeits(self, user_id: UUID, pact_id: UUID) -> list[ForfeitView]:
        """The pact's forfeit ledger, oldest first (AC-6.4); no amount, no currency."""
        async with self._uow_factory() as uow:
            await _member_pact(uow.planning, user_id, pact_id)
            entries = await uow.stats.forfeits(pact_id)
            weeks = {w.id: w.week_start for w in await uow.planning.pact_weeks(pact_id)}
        return [_forfeit_view(e, weeks) for e in entries]

    async def settle(self, user_id: UUID, pact_id: UUID, entry_id: UUID) -> ForfeitView:
        """The creditor marks the entry settled, once (AC-6.4): ``not_creditor`` for anyone else,
        ``already_settled`` the second time; another pact's or an unknown entry is not found."""

        async def handler(uow: UnitOfWork) -> tuple[None, NewEvent]:
            now = self._clock.now()
            await _member_pact(uow.planning, user_id, pact_id)
            entry = await uow.stats.forfeit(entry_id)
            if entry is None or entry.pact_id != pact_id:
                raise StatsNotFound
            if entry.creditor_id != user_id:
                raise StatsConflict(StatsCode.NOT_CREDITOR.value)
            if entry.settled_at is not None:
                raise StatsConflict(StatsCode.ALREADY_SETTLED.value)
            if not await uow.stats.settle_forfeit(entry_id, user_id, now):
                raise StatsConflict(StatsCode.ALREADY_SETTLED.value)
            event = planning_event(
                FORFEIT_SETTLED,
                pact_id,
                user_id,
                entry_id=str(entry_id),
                week_id=str(entry.pact_week_id),
            )
            return None, event

        await run_command(self._uow_factory, self._clock, handler)
        for view in await self.forfeits(user_id, pact_id):
            if view.id == entry_id:
                return view
        raise StatsNotFound  # pragma: no cover - the entry was just read
