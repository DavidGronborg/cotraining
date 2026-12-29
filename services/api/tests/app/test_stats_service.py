"""The stats reads and the creditor's settle on the fakes (W7; AC-6.2, AC-6.4, AC-6.7, AC-X7).

The week is ``stats_support.mixed_week``: A verified two of three sessions (one approved by B at
once, one auto-approved), B missed both; it closed failed with one forfeit entry each. The
rescue recaps (round 2) start from a fresh pair and drive ``wp5-rescue-api``'s real claim,
approve and week close (AC-5.7, AC-5.8).
"""

from __future__ import annotations

import dataclasses
import uuid
from datetime import timedelta

import pytest

from cotraining.app.stats.model import ForfeitView, StatsConflict, StatsNotFound
from cotraining.domain.xp import level_for
from tests.app.checkin_support import first_session, locked_week
from tests.app.planning_support import FIRST, Pair, planned
from tests.app.rescue_support import (
    finish,
    locked_week_days,
    missed_at_day_end,
    partner_of,
    planned_rows,
    verify_rescue,
)
from tests.app.stats_support import StatsWorld, mixed_week, rescued_week


@pytest.fixture
def world() -> StatsWorld:
    return StatsWorld()


@pytest.fixture
async def pair(world: StatsWorld) -> Pair:
    pair = await world.pair()
    await mixed_week(world, pair)
    return pair


def _xp(world: StatsWorld) -> int:
    s = world.settings
    # Two verified sessions started at the slot, one approved by the partner at once.
    return 2 * (s.xp_session_verified + s.xp_fast_proof_bonus) + s.xp_verification_given


async def test_the_stats_of_a_failed_week(world: StatsWorld, pair: Pair) -> None:
    stats = await world.stats.pact_stats(pair.a, pair.pact_id)
    scale = world.settings.reliability_scale
    assert (stats.xp, stats.level, stats.streak, stats.streak_state) == (
        _xp(world),
        level_for(_xp(world), world.settings),
        0,
        "lost",
    )
    assert stats.badges == []
    members = {m.user_id: m for m in stats.members}
    assert members[pair.a].reliability == 2 * scale // 3
    assert members[pair.b].reliability == 0
    assert [b.badge for b in members[pair.a].badges] == ["first_verified_session"]
    assert members[pair.b].badges == []
    assert await world.stats.pact_stats(pair.b, pair.pact_id) == stats


async def test_the_recap_of_the_week(world: StatsWorld, pair: Pair) -> None:
    recap = await world.stats.week_recap(pair.b, pair.pact_id, FIRST)
    assert (recap.week_start, recap.status, recap.streak, recap.xp) == (
        FIRST,
        "failed",
        0,
        _xp(world),
    )
    assert recap.closed_at == world.week_end(pair)
    members = {m.user_id: m for m in recap.members}
    assert (members[pair.a].target, members[pair.a].verified, members[pair.a].missed) == (3, 2, 1)
    assert (members[pair.b].target, members[pair.b].verified, members[pair.b].missed) == (2, 0, 2)
    assert (members[pair.a].rescued, members[pair.b].rescued) == (0, 0)
    assert {(f.user_id, f.creditor_id) for f in recap.forfeits} == {
        (pair.a, pair.b),
        (pair.b, pair.a),
    }
    assert "snap" not in str([f.name for f in dataclasses.fields(recap)])


async def test_the_recap_does_not_count_a_session_a_block_ended_as_missed() -> None:
    # Review F-m1: a block ends the partner's live session as missed with reason pact_ended; the
    # remaining partner's recap of that week does not count it as their miss.
    world = StatsWorld()
    pair = await world.pair()
    await locked_week(world, pair)
    session = first_session(world, pair.b)
    world.at(session.slot_start_at)
    await world.checkin.start(pair.b, session.id)
    world.at(session.slot_start_at + timedelta(minutes=5))
    await world.pacts.block(pair.a, pair.pact_id)
    assert (world.row(session.id).status, world.row(session.id).missed_reason) == (
        "missed",
        "pact_ended",
    )
    recap = await world.stats.week_recap(pair.b, pair.pact_id, FIRST)
    members = {m.user_id: m for m in recap.members}
    assert members[pair.b].missed == 0


async def test_the_recap_does_not_count_a_session_ended_in_a_second_blocked_pact_as_missed() -> (
    None
):
    # W10 decision 17 (rework round 2): a block is pair-level, so it also ends B's live session
    # in a second pact the pair shares; that pact's recap does not count it as B's miss either.
    world = StatsWorld()
    pair = await world.pair()
    second = Pair(pact_id=(await world.active(pair.a, pair.b)).id, a=pair.a, b=pair.b, tz=pair.tz)
    await planned(world, pair)
    await planned(world, second)
    world.at(world.lock_instant(pair))
    await world.tick.auto_plan_due()
    await world.tick.lock_due()
    week = world.week_record(second)
    session = next(s for s in world.sessions_of(pair.b) if s.pact_week_id == week.id)
    world.at(session.slot_start_at)
    await world.checkin.start(pair.b, session.id)
    world.at(session.slot_start_at + timedelta(minutes=5))
    await world.pacts.block(pair.a, pair.pact_id)  # the route is the first pact, not this one
    assert (world.row(session.id).status, world.row(session.id).missed_reason) == (
        "missed",
        "pact_ended",
    )
    recap = await world.stats.week_recap(pair.b, second.pact_id, FIRST)
    members = {m.user_id: m for m in recap.members}
    assert members[pair.b].missed == 0


async def test_a_week_with_no_row_is_not_found(world: StatsWorld, pair: Pair) -> None:
    with pytest.raises(StatsNotFound):
        await world.stats.week_recap(pair.a, pair.pact_id, FIRST.replace(year=2027))


async def test_the_ledger_carries_no_amount(world: StatsWorld, pair: Pair) -> None:
    ledger = await world.stats.forfeits(pair.a, pair.pact_id)
    assert len(ledger) == 2
    assert all(f.week_start == FIRST and f.settled_at is None for f in ledger)
    assert all(f.forfeit_text == "forfeit-synthetic: buy the coffee" for f in ledger)
    names = {f.name for f in dataclasses.fields(ForfeitView)}
    assert not names & {"currency", "amount_minor", "amount"}


async def _entry_owed_by(world: StatsWorld, pair: Pair, debtor: uuid.UUID) -> uuid.UUID:
    ledger = await world.stats.forfeits(pair.a, pair.pact_id)
    return next(f.id for f in ledger if f.user_id == debtor)


async def test_only_the_creditor_settles_once(world: StatsWorld, pair: Pair) -> None:
    entry = await _entry_owed_by(world, pair, pair.a)  # A owes B
    count = len(world.events)
    with pytest.raises(StatsConflict) as caught:
        await world.stats.settle(pair.a, pair.pact_id, entry)
    assert caught.value.code == "not_creditor"
    assert len(world.events) == count

    settled = await world.stats.settle(pair.b, pair.pact_id, entry)
    assert (settled.settled_by, settled.settled_at) == (pair.b, world.clock.now())
    assert len(world.events) == count + 1
    event = world.events[-1]
    assert event.type == "forfeit_settled"
    assert dict(event.payload)["entry_id"] == str(entry)
    assert "forfeit-synthetic" not in str(event.payload)

    with pytest.raises(StatsConflict) as again:
        await world.stats.settle(pair.b, pair.pact_id, entry)
    assert again.value.code == "already_settled"
    assert len(world.events) == count + 1


async def test_an_unknown_or_another_pacts_entry_is_not_found(
    world: StatsWorld, pair: Pair
) -> None:
    entry = await _entry_owed_by(world, pair, pair.a)
    with pytest.raises(StatsNotFound):
        await world.stats.settle(pair.b, pair.pact_id, uuid.uuid4())
    c = await world.user("c")
    d = await world.user("d")
    other = await world.active(c, d)
    with pytest.raises(StatsNotFound):
        await world.stats.settle(c, other.id, entry)


async def test_a_non_member_reads_nothing(world: StatsWorld, pair: Pair) -> None:
    outsider = await world.user("outsider")
    with pytest.raises(StatsNotFound):
        await world.stats.pact_stats(outsider, pair.pact_id)
    with pytest.raises(StatsNotFound):
        await world.stats.week_recap(outsider, pair.pact_id, FIRST)
    with pytest.raises(StatsNotFound):
        await world.stats.forfeits(outsider, pair.pact_id)
    with pytest.raises(StatsNotFound):
        await world.stats.settle(outsider, pair.pact_id, uuid.uuid4())


# --- rescue (round 2): the recap counts what the week close counted ---------------------------


async def test_the_recap_of_a_rescued_week(world: StatsWorld) -> None:
    pair = await world.pair()
    ids = await rescued_week(world, pair)
    recap = await world.stats.week_recap(pair.a, pair.pact_id, FIRST)
    assert (recap.status, recap.streak) == ("succeeded", 1)
    members = {m.user_id: m for m in recap.members}
    a, b = members[pair.a], members[pair.b]
    # A: 2 verified plus 1 rescued of 3, nothing missed any more. B: own 2 of 2; B's verified
    # rescue row counts for nobody's verified.
    assert (a.target, a.verified, a.missed, a.rescued) == (3, 2, 0, 1)
    assert (b.target, b.verified, b.missed, b.rescued) == (2, 2, 0, 0)
    s = world.settings
    planned = 4 * (s.xp_session_verified + s.xp_fast_proof_bonus + s.xp_verification_given)
    rescue = s.xp_session_verified + s.xp_rescue_session + s.xp_verification_given
    assert recap.xp == planned + rescue  # the rescue's XP is in its week; no perfect week
    entries = await world.stats_store.xp_entries(str(pair.pact_id))
    assert str(ids.rescue_id) in {e.subject_id for e in entries}
    assert recap.forfeits == []  # a week saved by a rescue writes no forfeit entry (AC-5.8)
    assert await world.stats.forfeits(pair.b, pair.pact_id) == []


async def test_a_week_short_despite_a_rescue_owes_one_forfeit(world: StatsWorld) -> None:
    # A misses Monday and B rescues it; B misses Tuesday. A: 2 verified + 1 rescued = 3 of 3.
    # B: 1 verified of 2 (B's verified rescue row does not count for B): B owes A.
    pair = await world.pair()
    await locked_week_days(world, pair)
    a_rows, b_rows = planned_rows(world, pair.a), planned_rows(world, pair.b)
    missed = await missed_at_day_end(world, pair, a_rows[0])
    rescue = await world.checkin.rescue(pair.b, missed.id)
    await verify_rescue(world, pair, rescue.id)
    for row in (*a_rows[1:], b_rows[1]):
        done = await finish(world, row.user_id, row.id, row.slot_start_at)
        await world.checkin.approve(partner_of(pair, row.user_id), done.id)
    world.at(world.day_end(pair, b_rows[0]))
    await world.checkin_tick.mark_missed_session(b_rows[0].id)
    world.at(world.week_end(pair))
    await world.checkin_tick.mark_missed()
    assert await world.checkin_tick.close_weeks() == 1

    recap = await world.stats.week_recap(pair.b, pair.pact_id, FIRST)
    assert (recap.status, recap.streak) == ("failed", 0)
    members = {m.user_id: m for m in recap.members}
    a, b = members[pair.a], members[pair.b]
    assert (a.verified, a.missed, a.rescued) == (2, 0, 1)
    assert (b.verified, b.missed, b.rescued) == (1, 1, 0)
    assert [(f.user_id, f.creditor_id) for f in recap.forfeits] == [(pair.b, pair.a)]
    entry = recap.forfeits[0].id
    with pytest.raises(StatsConflict):
        await world.stats.settle(pair.b, pair.pact_id, entry)
    settled = await world.stats.settle(pair.a, pair.pact_id, entry)
    assert settled.settled_by == pair.a
