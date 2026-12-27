"""AC-5.7 properties at the integration level (W7c, wp5-rescue-api; AC-5.6, AC-5.8, AC-X3).

Each example is a random sequence of events over one locked week of a fresh ``CheckInWorld``,
run through the real ``CheckInService`` and ``CheckInTick`` on the fakes: an outcome for each
planned session (verified by the partner, auto-approved, missed at the day end, ended below the
minimum, or disputed twice), up to two rescue claims by the missed member's partner, each on the
week's n-th miss at a random offset after it, an outcome for each rescue that is claimed, and a
tick beat every twelve hours (local midnight and noon) until the week has long been closable.
Every beat is run twice and every claim repeated, and the second run must change nothing (AC-X3).
The invariants are read from the fake tables, never from ``week_close.week_outcome``:

1. the week is ``succeeded`` iff every member's own verified plus rescued count meets target;
2. at most ``rescues_per_week`` rescue rows, and every claim is refused exactly as the rules say
   (a second claim in the week ``no_rescue_available``);
3. the week closed, and not before its end, an open rescue window or a rescue row's end;
4. ``streak_after`` is +1 on success and 0 on failure;
5. one forfeit entry per member short of target, with the pact's forfeit text and the other
   member as creditor, and none on success (AC-5.8);
6. every ``rescued`` session has exactly one verified rescue row, owned by its owner's partner.
"""

from __future__ import annotations

import asyncio
import heapq
import itertools
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from hypothesis import event, example, given
from hypothesis import settings as hsettings
from hypothesis import strategies as st

from cotraining.app.planning.model import PlanningConflict, PlanningNotFound
from cotraining.app.ports import PlannedSessionRecord
from cotraining.domain.planning import week_bounds
from cotraining.settings import Settings
from tests.app.checkin_support import CheckInWorld, state
from tests.app.planning_support import FIRST, Pair
from tests.app.rescue_support import (
    beat,
    locked_week_days,
    partner_of,
    planned_rows,
    rescue_rows,
)

PROFILE = hsettings(max_examples=200, deadline=None, derandomize=True)
SETTINGS = Settings()
WINDOW_MINUTES = SETTINGS.rescue_window_hours * 60
SESSIONS = 5  # A plans three sessions, B two (rescue_support.A_DAYS, B_DAYS)
FORFEIT = "forfeit-synthetic: buy the coffee"
REASON = "reason-synthetic: no proof of the run"
ONE_MINUTE = timedelta(minutes=1)
BEAT_EVERY = timedelta(hours=12)  # local midnight and noon: every day end is a beat

# Verified outcomes are listed three times, so a week with every session but one verified, the one
# a rescue can turn into a success, is common.
PLANNED_OUTCOMES = st.sampled_from(
    [
        "partner_verify",
        "partner_verify",
        "partner_verify",
        "auto_verify",
        "auto_verify",
        "auto_verify",
        "miss_day_end",
        "miss_below_min",
        "dispute_twice",
    ]
)
RESCUE_OUTCOMES = st.sampled_from(
    ["partner_verify", "auto_verify", "miss_day_end", "dispute_twice"]
)
# A claim targets the week's n-th miss (in the order the misses happen), at an offset in minutes
# after it of up to twice the rescue window.
MISS_INDEX = st.integers(0, 2)
ATTEMPTS = st.lists(
    st.tuples(MISS_INDEX, st.integers(0, 2 * WINDOW_MINUTES), RESCUE_OUTCOMES),
    max_size=2,
)
OUTCOMES = st.lists(PLANNED_OUTCOMES, min_size=SESSIONS, max_size=SESSIONS)

type Action = Callable[[], Awaitable[None]]


@dataclass
class Run:
    """One example's world and its timeline (a heap of instant, order, action)."""

    world: CheckInWorld
    pair: Pair
    queue: list[tuple[datetime, int, Action]] = field(default_factory=list)
    order: itertools.count[int] = field(default_factory=itertools.count)
    claims: list[tuple[str | None, str | None]] = field(default_factory=list)

    def at(self, instant: datetime, action: Action) -> None:
        heapq.heappush(self.queue, (instant, next(self.order), action))

    async def tolerant(self, call: Awaitable[object]) -> None:
        """A member's command; a refusal (a late start after the day end) is a labelled no-op."""
        try:
            await call
        except (PlanningConflict, PlanningNotFound) as err:
            event(f"command refused: {getattr(err, 'code', 'not_found')}")

    def lifecycle(self, row: PlannedSessionRecord, outcome: str, start: datetime) -> None:
        """Schedule ``outcome`` for the session ``row`` from ``start``."""
        world, owner = self.world, row.user_id
        partner = partner_of(self.pair, owner)
        minimum = timedelta(minutes=world.settings.session_min_minutes)
        checkin = world.checkin

        def do(instant: datetime, make: Callable[[], Awaitable[object]]) -> None:
            async def action() -> None:
                await self.tolerant(make())

            self.at(instant, action)

        if outcome == "miss_day_end":
            return
        do(start, lambda: checkin.start(owner, row.id))
        if outcome == "miss_below_min":
            do(start + minimum - ONE_MINUTE, lambda: checkin.end(owner, row.id))
            return
        do(start + minimum, lambda: checkin.end(owner, row.id))
        if outcome == "partner_verify":
            do(start + minimum + ONE_MINUTE, lambda: checkin.approve(partner, row.id))
        elif outcome == "dispute_twice":
            do(start + minimum + ONE_MINUTE, lambda: checkin.dispute(partner, row.id, REASON))
            again = start + minimum + 2 * ONE_MINUTE
            do(again, lambda: checkin.start(owner, row.id))
            do(again + minimum, lambda: checkin.end(owner, row.id))
            do(again + minimum + ONE_MINUTE, lambda: checkin.dispute(partner, row.id, REASON))
        # auto_verify: the tick's auto-approve verifies it after verify_timeout_hours


def expected_refusal(run: Run, target: PlannedSessionRecord, offset: int) -> str | None:
    """The claim's answer by the rules (AC-5.6), from the tables before the claim."""
    world = run.world
    row = world.row(target.id)
    rescues = rescue_rows(world)
    if world.week_record(run.pair).status != "locked":
        return "week_not_locked"
    if row.status != "missed":
        return "not_rescuable"
    if any(r.rescue_of == row.id for r in rescues):
        return "already_rescued"
    if len(rescues) >= world.settings.rescues_per_week:
        return "no_rescue_available"
    if offset >= WINDOW_MINUTES:
        return "window_closed"
    return None


async def scenario(outcomes: list[str], attempts: list[tuple[int, int, str]]) -> None:
    world = CheckInWorld()
    pair = await world.pair()
    await locked_week_days(world, pair)
    run = Run(world=world, pair=pair)
    rows = sorted(
        planned_rows(world, pair.a) + planned_rows(world, pair.b), key=lambda s: s.slot_start_at
    )
    assert len(rows) == SESSIONS
    for row, outcome in zip(rows, outcomes, strict=True):
        run.lifecycle(row, outcome, row.slot_start_at)

    week_start, week_end = week_bounds(FIRST, pair.tz)
    horizon = week_end + timedelta(
        hours=2 * world.settings.rescue_window_hours + world.settings.verify_timeout_hours + 24
    )

    async def twice() -> None:
        await beat(world)
        first_run = state(world)
        await beat(world)  # AC-X3: every job step run twice changes nothing the second time
        assert state(world) == first_run

    instant = week_start
    while instant <= horizon:
        run.at(instant, twice)
        instant += BEAT_EVERY

    def claim(target: PlannedSessionRecord, offset: int, outcome: str) -> Action:
        async def action() -> None:
            rescuer = partner_of(pair, target.user_id)
            expected = expected_refusal(run, target, offset)
            got: str | None = None
            try:
                view = await world.checkin.rescue(rescuer, target.id)
            except PlanningConflict as err:
                got = err.code
            run.claims.append((expected, got))
            event(f"claim: {got or 'claimed'}")
            assert got == expected, (expected, got)
            if got is None:
                run.lifecycle(world.row(view.id), outcome, view.slot_start_at + ONE_MINUTE)
                before = state(world)
                with_repeat: str | None = None
                try:
                    await world.checkin.rescue(rescuer, target.id)
                except PlanningConflict as err:
                    with_repeat = err.code
                assert with_repeat == "already_rescued"
                assert state(world) == before  # a repeated claim changes nothing

        return action

    misses: list[PlannedSessionRecord] = []  # the planned sessions' misses, in order
    while run.queue:
        when, _, action = heapq.heappop(run.queue)
        world.at(when)
        await action()
        seen = {m.id for m in misses}
        new = [world.row(r.id) for r in rows if r.id not in seen]
        for target in sorted(
            (t for t in new if t.missed_at is not None), key=lambda t: (t.missed_at, t.id)
        ):
            assert target.missed_at is not None
            for index, offset, outcome in attempts:
                if index == len(misses):
                    instant = target.missed_at + timedelta(minutes=offset)
                    run.at(instant, claim(target, offset, outcome))
            misses.append(target)
    event(f"misses: {len(misses)}")

    check_invariants(run, week_end)


def check_invariants(run: Run, week_end: datetime) -> None:
    world, pair = run.world, run.pair
    settings = world.settings
    week = world.week_record(pair)
    sessions = list(world.planning_store.tables.sessions.values())
    planned = [s for s in sessions if s.rescue_of is None]
    rescues = [s for s in sessions if s.rescue_of is not None]
    targets = {p.user_id: p.target for p in world.planning_store.tables.plans.values()}

    # (3) the week closed, and not before it could
    assert week.status in {"succeeded", "failed"}, week
    assert week.closed_at is not None
    assert week.closed_at >= week_end
    if not rescues:
        for s in planned:
            if s.status == "missed" and s.missed_at is not None:
                deadline = s.missed_at + timedelta(hours=settings.rescue_window_hours)
                assert week.closed_at >= deadline, (week.closed_at, deadline)
    for r in rescues:
        ended = r.verified_at if r.status == "verified" else r.missed_at
        assert ended is not None and week.closed_at >= ended, r

    # (1) the week success rule: own verified (never a rescue row) plus own rescued
    short = set()
    for member, target in targets.items():
        verified = sum(1 for s in planned if s.user_id == member and s.status == "verified")
        rescued = sum(1 for s in planned if s.user_id == member and s.status == "rescued")
        if verified + rescued < target:
            short.add(member)
    assert (week.status == "succeeded") == (not short), (week.status, short)
    event(f"week {week.status}, rescue rows {len(rescues)}")

    # (2) at most rescues_per_week rescues per week
    assert len(rescues) <= settings.rescues_per_week

    # (4) the streak: +1 on success, 0 on failure (no earlier week)
    assert week.streak_after == (1 if week.status == "succeeded" else 0)

    # (5) forfeit entries (AC-5.8)
    entries = [f for f in world.planning_store.tables.forfeits.values()]
    assert sorted(e.user_id for e in entries) == sorted(short)
    for e in entries:
        assert e.pact_week_id == week.id
        assert e.forfeit_text == FORFEIT
        assert e.creditor_id == partner_of(pair, e.user_id)

    # (6) every rescued session has exactly one verified rescue row by its owner's partner
    by_original: dict[uuid.UUID, list[PlannedSessionRecord]] = {}
    for r in rescues:
        assert r.rescue_of is not None
        by_original.setdefault(r.rescue_of, []).append(r)
    for s in planned:
        mine = by_original.get(s.id, [])
        assert len(mine) <= 1
        if s.status == "rescued":
            assert [r.status for r in mine] == ["verified"], (s, mine)
        for r in mine:
            assert r.user_id == partner_of(pair, s.user_id)
            if r.status == "verified":
                assert s.status == "rescued"


@PROFILE
@given(outcomes=OUTCOMES, attempts=ATTEMPTS)
@example(  # rescue succeeds after Sunday: A's Sunday session is missed at the week's end
    outcomes=["partner_verify"] * 4 + ["miss_day_end"],
    attempts=[(0, 9 * 60, "partner_verify")],
).via("rescue after Sunday")
@example(  # a second claim in the week is refused
    outcomes=["miss_day_end", "miss_day_end", *["partner_verify"] * 3],
    attempts=[(0, 60, "partner_verify"), (1, 60, "partner_verify")],
).via("second claim refused")
@example(outcomes=["miss_day_end"] * SESSIONS, attempts=[]).via("no rescue")
def test_week_close_over_random_event_sequences(
    outcomes: list[str], attempts: list[tuple[int, int, str]]
) -> None:
    # A sync test: asyncio_mode "auto" does not drive an async @given, so each example runs its
    # own event loop on a fresh world.
    asyncio.run(scenario(outcomes, attempts))
