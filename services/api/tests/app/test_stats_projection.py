"""The projection hook and the replay on the fakes (W7; AC-6.6, AC-6.7, AC-X2, AC-X3).

Every mapped event is driven through the real commands and tick steps (approve, auto-approve,
end below minimum, dispute twice, mark missed, close week) and ``pact_completed`` through the
pact command. The replay rebuilds the rows from the event log into an empty store; the
replay-equals-live tests fail when the replay misses one event (the slice's negative control).

Rescue (round 2) is driven through the real claim, approve, auto-approve and week close of
``wp5-rescue-api``: a rescued week projects the close's own rescued count, a rescue row's miss
writes no fact, and ``streak_state`` reads ``rescued`` and an open rescue window.
"""

from __future__ import annotations

import copy
import uuid
from collections.abc import Awaitable, Callable
from datetime import timedelta

import pytest

from cotraining.app.stats.mapper import StoredEvent
from cotraining.app.stats.projector import apply_event
from cotraining.app.stats.replay import replay_projections
from cotraining.app.stats.service import StatsService
from cotraining.domain.badges import Badge, BadgeOwner
from cotraining.domain.game_facts import (
    GameFact,
    PactCompletedFact,
    SessionMissedFact,
    SessionVerifiedFact,
    WeekClosedFact,
)
from cotraining.domain.reliability import reliability
from cotraining.domain.streak import StreakState
from cotraining.domain.xp import XpKind
from tests.app.checkin_support import submitted
from tests.app.planning_support import FIRST, Pair, locked
from tests.app.rescue_support import (
    beat,
    finish,
    locked_week_days,
    missed_at_day_end,
    planned_rows,
    verify_rescue,
)
from tests.app.stats_support import (
    StatsWorld,
    lock_next,
    mixed_week,
    monday_rescued,
    perfect_weeks,
    rescued_week,
    verify_all_but,
)
from tests.fakes import FakeUnitOfWork, InMemoryStatsStore


@pytest.fixture
def world() -> StatsWorld:
    return StatsWorld()


@pytest.fixture
async def pair(world: StatsWorld) -> Pair:
    return await world.pair()


def _unit(world: StatsWorld, stats: InMemoryStatsStore) -> FakeUnitOfWork:
    return FakeUnitOfWork(
        identity=world.store,
        pacts=world.pact_store,
        outbox=world.outbox,
        planning=world.planning_store,
        stats=stats,
    )


def _reading(events: list[StoredEvent]) -> Callable[[], Awaitable[list[StoredEvent]]]:
    """The replay's event reader over a fixed list."""

    async def read() -> list[StoredEvent]:
        return events

    return read


async def _replayed(world: StatsWorld, events: list[StoredEvent]) -> InMemoryStatsStore:
    """The rows a replay of ``events`` builds in a store with nothing in it."""
    fresh = InMemoryStatsStore(world.planning_store, world.settings)
    async with _unit(world, fresh) as uow:
        await replay_projections(uow, _reading(events))
        await uow.commit()
    return fresh


def _service(world: StatsWorld, stats: InMemoryStatsStore) -> StatsService:
    return StatsService(
        uow_factory=lambda: _unit(world, stats), clock=world.clock, settings=world.settings
    )


# --- live projection --------------------------------------------------------------------------


async def test_every_mapped_path_writes_its_fact(world: StatsWorld, pair: Pair) -> None:
    await mixed_week(world, pair)
    facts = list(world.stats_store.tables.facts.values())
    kinds = sorted(type(f).__name__ for f in facts)
    assert kinds == [
        "SessionMissedFact",
        "SessionMissedFact",
        "SessionMissedFact",
        "SessionVerifiedFact",
        "SessionVerifiedFact",
        "WeekClosedFact",
    ]
    # Each fact is keyed by its event's seq, and that event is the mapped one.
    by_seq = {e.seq: e for e in world.event_log.rows}
    for seq, fact in world.stats_store.tables.facts.items():
        assert fact.seq == seq
        assert by_seq[seq].type in {"session_verified", "session_missed", "week_closed"}
    verified = sorted(
        (f for f in facts if isinstance(f, SessionVerifiedFact)), key=lambda f: f.due_at
    )
    assert [f.verifier_id for f in verified] == [str(pair.b), None]  # partner, then auto
    assert all(f.snap_count == 0 and not f.is_rescue for f in verified)
    week = next(f for f in facts if isinstance(f, WeekClosedFact))
    assert (week.week_start, week.succeeded, week.rescue_count) == (FIRST, False, 0)
    missed = [f for f in facts if isinstance(f, SessionMissedFact)]
    assert sorted(f.owner_id for f in missed) == sorted([str(pair.a), str(pair.b), str(pair.b)])


async def test_the_xp_entries_and_badges_follow_the_folds(world: StatsWorld, pair: Pair) -> None:
    await mixed_week(world, pair)
    entries = world.stats_store.tables.xp[str(pair.pact_id)]
    kinds = sorted((e.kind.value, e.earned_by) for e in entries)
    assert kinds == sorted(
        [
            (XpKind.SESSION_VERIFIED.value, str(pair.a)),
            (XpKind.FAST_PROOF.value, str(pair.a)),
            (XpKind.VERIFICATION_GIVEN.value, str(pair.b)),
            (XpKind.SESSION_VERIFIED.value, str(pair.a)),
            (XpKind.FAST_PROOF.value, str(pair.a)),
        ]
    )
    badges = world.stats_store.tables.badges
    assert set(badges) == {(BadgeOwner.USER.value, str(pair.a))}
    assert [a.badge for a in badges[(BadgeOwner.USER.value, str(pair.a))]] == [
        Badge.FIRST_VERIFIED_SESSION
    ]


async def test_a_completed_pact_earns_its_xp_and_badge(world: StatsWorld, pair: Pair) -> None:
    pact = world.pact_store.tables.pacts[pair.pact_id]
    assert pact.ends_at is not None
    world.at(pact.ends_at)
    assert await world.pacts.complete_due() == 1
    facts = list(world.stats_store.tables.facts.values())
    assert len(facts) == 1
    assert isinstance(facts[0], PactCompletedFact)
    assert facts[0].length_weeks == pact.length_weeks
    entries = world.stats_store.tables.xp[str(pair.pact_id)]
    assert [(e.kind, e.xp) for e in entries] == [
        (XpKind.PACT_COMPLETED, world.settings.xp_pact_completed)
    ]
    awards = world.stats_store.tables.badges[(BadgeOwner.PACT.value, str(pair.pact_id))]
    assert [a.badge for a in awards] == [Badge.PACT_COMPLETED_4_WEEKS]


async def test_an_unmapped_command_writes_no_projection_row(world: StatsWorld, pair: Pair) -> None:
    await locked(world, pair)
    session = world.sessions_of(pair.a)[0]
    world.at(session.slot_start_at)
    await world.checkin.start(pair.a, session.id)
    assert world.stats_store.tables.facts == {}
    assert world.stats_store.tables.xp == {}


# --- AC-X3: idempotent --------------------------------------------------------------------------


async def test_applying_an_event_twice_changes_nothing_idempotent(
    world: StatsWorld, pair: Pair
) -> None:
    await mixed_week(world, pair)
    before = copy.deepcopy(world.stats_store.tables)
    count = len(world.events)
    for event in world.event_log.rows:
        async with world.uow() as uow:
            assert await apply_event(uow, event) is False
            await uow.commit()
    assert world.stats_store.tables == before
    assert len(world.events) == count


async def test_a_second_tick_run_changes_no_row_idempotent(world: StatsWorld, pair: Pair) -> None:
    await mixed_week(world, pair)
    before = copy.deepcopy(world.stats_store.tables)
    count = len(world.events)
    tick = world.checkin_tick
    assert await tick.end_overdue() == 0
    assert await tick.expire_disputes() == 0
    assert await tick.mark_missed() == 0
    assert await tick.auto_approve() == 0
    assert await tick.close_weeks() == 0
    assert world.stats_store.tables == before
    assert len(world.events) == count


# --- AC-X2: atomic with the command ------------------------------------------------------------


async def test_a_projection_error_rolls_the_command_back(
    world: StatsWorld, pair: Pair, monkeypatch: pytest.MonkeyPatch
) -> None:
    await locked(world, pair)
    done = await submitted(world, pair.a, world.sessions_of(pair.a)[0])
    count = len(world.events)

    async def broken(_fact: object) -> bool:
        raise RuntimeError("projection failed")

    monkeypatch.setattr(world.stats_store, "insert_fact", broken)
    with pytest.raises(RuntimeError, match="projection failed"):
        await world.checkin.approve(pair.b, done.id)
    assert len(world.events) == count
    assert world.row(done.id).status == "submitted"
    assert world.stats_store.tables.facts == {}


# --- AC-6.6: replay equals live ----------------------------------------------------------------


async def test_replay_equals_live_for_a_mixed_week(world: StatsWorld, pair: Pair) -> None:
    await mixed_week(world, pair)
    journal = list(world.event_log.rows)
    replayed = await _replayed(world, journal)
    assert replayed.rows() == world.stats_store.rows()


async def test_replay_equals_live_over_two_pacts_and_three_weeks(
    world: StatsWorld, pair: Pair
) -> None:
    await perfect_weeks(world, pair, 3)
    pact = world.pact_store.tables.pacts[pair.pact_id]
    assert pact.ends_at is not None
    world.at(pact.ends_at)
    await world.pacts.complete_due()
    journal = list(world.event_log.rows)
    replayed = await _replayed(world, journal)
    assert replayed.rows() == world.stats_store.rows()
    # The replay reads the events in any order and still gives the same rows.
    shuffled = await _replayed(world, list(reversed(journal)))
    assert shuffled.rows() == world.stats_store.rows()


async def test_the_replay_clears_what_was_there(world: StatsWorld, pair: Pair) -> None:
    await mixed_week(world, pair)
    live = world.stats_store.rows()
    async with world.uow() as uow:
        await replay_projections(uow, _reading(list(world.event_log.rows)))
        await uow.commit()
    assert world.stats_store.rows() == live


# --- the replay against live writers (round 3, F-m3) --------------------------------------------


async def test_the_replay_locks_before_it_reads(world: StatsWorld, pair: Pair) -> None:
    await mixed_week(world, pair)
    live = world.stats_store.rows()
    store = world.stats_store
    store.locks.clear()
    read: list[bool] = []

    async def read_events() -> list[StoredEvent]:
        # Under the exclusive replay lock, and before the clear: the facts are still there.
        assert store.locks == ["replay"]
        assert store.tables.facts
        read.append(True)
        return list(world.event_log.rows)

    async with world.uow() as uow:
        await replay_projections(uow, read_events)
        await uow.commit()
    assert read == [True]
    assert store.rows() == live


async def test_the_live_hook_takes_the_projection_lock_before_the_pact(
    world: StatsWorld, pair: Pair
) -> None:
    await locked(world, pair)
    world.stats_store.locks.clear()
    session = world.sessions_of(pair.a)[0]
    done = await submitted(world, pair.a, session)
    assert world.stats_store.locks == []  # start and end map to no fact: no lock either
    await world.checkin.approve(pair.b, done.id)
    locks = world.stats_store.locks
    assert locks[0] == "projection"
    assert locks[1] == f"pact:{pair.pact_id}"
    assert locks.count("projection") == 1


# --- AC-6.7: streak_state, one test per state, replayed, the same for both ---------------------


async def _state(world: StatsWorld, pair: Pair) -> StreakState:
    """The state both members see, live and from a replay of the event log."""
    live_a = await world.stats.pact_stats(pair.a, pair.pact_id)
    live_b = await world.stats.pact_stats(pair.b, pair.pact_id)
    replayed = await _replayed(world, list(world.event_log.rows))
    from_replay = await _service(world, replayed).pact_stats(pair.a, pair.pact_id)
    assert live_a == live_b == from_replay
    return StreakState(live_a.streak_state)


async def test_building_while_the_week_is_on_track(world: StatsWorld, pair: Pair) -> None:
    await locked(world, pair)
    world.at(world.sessions_of(pair.a)[0].slot_start_at)
    assert await _state(world, pair) is StreakState.BUILDING


async def test_at_risk_when_a_session_is_owed_and_the_week_ends_soon(
    world: StatsWorld, pair: Pair
) -> None:
    await locked(world, pair)
    week_end = world.week_end(pair)
    world.at(week_end - timedelta(hours=world.settings.streak_risk_hours) - timedelta(seconds=1))
    assert await _state(world, pair) is StreakState.BUILDING
    world.at(week_end - timedelta(hours=world.settings.streak_risk_hours))
    assert await _state(world, pair) is StreakState.AT_RISK


async def test_lost_after_a_failed_week(world: StatsWorld, pair: Pair) -> None:
    await mixed_week(world, pair)
    stats = await world.stats.pact_stats(pair.a, pair.pact_id)
    assert (stats.streak, stats.milestone) == (0, None)
    assert await _state(world, pair) is StreakState.LOST


async def test_milestone_then_building_at_the_next_verified_session(
    world: StatsWorld, pair: Pair
) -> None:
    assert 2 in world.settings.streak_milestones
    await perfect_weeks(world, pair, 2)
    stats = await world.stats.pact_stats(pair.a, pair.pact_id)
    assert (stats.streak, stats.milestone) == (2, 2)
    assert await _state(world, pair) is StreakState.MILESTONE
    third = FIRST + timedelta(weeks=2)
    await lock_next(world, pair, third)
    session = world.sessions_of(pair.a, third)[0]
    done = await submitted(world, pair.a, session)
    await world.checkin.approve(pair.b, done.id)
    assert await _state(world, pair) is StreakState.BUILDING


async def test_one_succeeded_week_is_building_not_a_milestone(
    world: StatsWorld, pair: Pair
) -> None:
    assert 1 not in world.settings.streak_milestones
    await perfect_weeks(world, pair, 1)
    stats = await world.stats.pact_stats(pair.a, pair.pact_id)
    assert (stats.streak, stats.milestone) == (1, None)
    assert await _state(world, pair) is StreakState.BUILDING


async def test_streak_reads_rescued_after_a_verified_rescue(world: StatsWorld, pair: Pair) -> None:
    await monday_rescued(world, pair)
    # Both members, and a replay of the event log, read the same state (``_state``).
    assert await _state(world, pair) is StreakState.RESCUED


async def test_a_rescue_row_left_unverified_is_not_rescued_yet(
    world: StatsWorld, pair: Pair
) -> None:
    await locked_week_days(world, pair)
    missed = await missed_at_day_end(world, pair, planned_rows(world, pair.a)[0])
    rescue = await world.checkin.rescue(pair.b, missed.id)
    await finish(world, pair.b, rescue.id, world.row(rescue.id).slot_start_at)
    # Submitted, not yet approved: the original is still missed, so no rescue is used yet.
    assert await _state(world, pair) is StreakState.BUILDING


# --- rescue (W7c wp5-rescue-api, round 2): counted as the week close counts it ------------------


def _rescue_fact(world: StatsWorld, rescue_id: object) -> SessionVerifiedFact:
    found = [
        f
        for f in world.stats_store.tables.facts.values()
        if isinstance(f, SessionVerifiedFact) and f.session_id == str(rescue_id)
    ]
    assert len(found) == 1, found
    return found[0]


def _without_rescues(facts: list[GameFact]) -> list[GameFact]:
    return [f for f in facts if not (isinstance(f, SessionVerifiedFact) and f.is_rescue)]


@pytest.mark.parametrize("auto", [False, True], ids=["approved", "auto-approved"])
async def test_rescued_week_projects_like_the_close(
    world: StatsWorld, pair: Pair, auto: bool
) -> None:
    ids = await rescued_week(world, pair, auto=auto)
    facts = list(world.stats_store.tables.facts.values())
    week = next(f for f in facts if isinstance(f, WeekClosedFact))
    # The close's own tally: A's Sunday is rescued, so the week succeeded with one rescue.
    rescued_rows = [
        s for s in world.planning_store.tables.sessions.values() if s.status == "rescued"
    ]
    assert (week.succeeded, week.rescue_count, len(rescued_rows)) == (True, 1, 1)

    rescue = _rescue_fact(world, ids.rescue_id)
    assert (rescue.is_rescue, rescue.owner_id) == (True, str(pair.b))
    assert rescue.verifier_id == (None if auto else str(pair.a))
    # The original's miss keeps its fact, owned by A.
    missed = [f for f in facts if isinstance(f, SessionMissedFact)]
    assert [(f.session_id, f.owner_id) for f in missed] == [(str(ids.missed_id), str(pair.a))]

    entries = world.stats_store.tables.xp[str(pair.pact_id)]
    assert XpKind.PERFECT_WEEK not in {e.kind for e in entries}
    rescue_xp = [e for e in entries if e.kind is XpKind.RESCUE_SESSION]
    assert [(e.subject_id, e.earned_by, e.xp) for e in rescue_xp] == [
        (str(ids.rescue_id), str(pair.b), world.settings.xp_rescue_session)
    ]
    fast = [e for e in entries if e.kind is XpKind.FAST_PROOF]
    assert str(ids.rescue_id) not in {e.subject_id for e in fast}
    awards = world.stats_store.tables.badges[(BadgeOwner.PACT.value, str(pair.pact_id))]
    assert [a.badge for a in awards] == [Badge.FIRST_RESCUE]

    # The rescue counts for nobody's reliability: B's score is the one without the rescue fact.
    now = world.clock.now()
    stats = await world.stats.pact_stats(pair.a, pair.pact_id)
    scores = {m.user_id: m.reliability for m in stats.members}
    b_facts = list(await world.stats_store.facts_for_user(str(pair.b)))
    assert any(isinstance(f, SessionVerifiedFact) and f.is_rescue for f in b_facts)
    assert scores[pair.b] == reliability(
        _without_rescues(b_facts), str(pair.b), now, world.settings
    )
    assert scores[pair.b] == world.settings.reliability_scale
    # A's rescued miss still lowers A's score: 2 verified of 3.
    assert scores[pair.a] == 2 * world.settings.reliability_scale // 3


async def test_a_missed_rescue_row_writes_no_fact(world: StatsWorld, pair: Pair) -> None:
    await locked_week_days(world, pair)
    missed = await missed_at_day_end(world, pair, planned_rows(world, pair.a)[0])
    rescue = await world.checkin.rescue(pair.b, missed.id)
    world.at(world.day_end(pair, world.row(rescue.id)))
    assert await world.checkin_tick.mark_missed_session(rescue.id) is True
    assert world.row(rescue.id).status == "missed"
    assert world.row(missed.id).status == "missed"

    facts = list(world.stats_store.tables.facts.values())
    assert [(type(f).__name__, getattr(f, "session_id", None)) for f in facts] == [
        ("SessionMissedFact", str(missed.id))
    ]
    stats = await world.stats.pact_stats(pair.a, pair.pact_id)
    scores = {m.user_id: m.reliability for m in stats.members}
    assert scores[pair.b] == world.settings.reliability_scale  # no evidence against the rescuer
    assert scores[pair.a] == 0  # the original's miss still counts


async def test_open_rescue_window_is_at_risk(world: StatsWorld, pair: Pair) -> None:
    await locked_week_days(world, pair)
    missed = await missed_at_day_end(world, pair, planned_rows(world, pair.a)[0])
    assert missed.missed_at is not None
    deadline = missed.missed_at + timedelta(hours=world.settings.rescue_window_hours)
    risk = timedelta(hours=world.settings.streak_risk_hours)
    assert deadline < world.week_end(pair) - risk  # the week's end is not what is near
    world.at(deadline - risk - timedelta(seconds=1))
    assert await _state(world, pair) is StreakState.BUILDING
    world.at(deadline - risk)
    assert await _state(world, pair) is StreakState.AT_RISK
    world.at(deadline)  # the window has closed: nothing of it is owed any more
    assert await _state(world, pair) is StreakState.BUILDING


# --- two live weeks: the next week locks (Sunday) before this one ends (rework F-M1, F-M2) ----


async def test_at_risk_in_the_last_hours_after_the_next_week_locked(
    world: StatsWorld, pair: Pair
) -> None:
    await locked_week_days(world, pair)
    sunday = planned_rows(world, pair.a)[-1]
    await verify_all_but(world, pair, sunday.id)
    # Production order: the next week locks at its instant, hours before this week's end.
    await lock_next(world, pair, FIRST + timedelta(weeks=1))
    week_end = world.week_end(pair)
    assert world.clock.now() > week_end - timedelta(hours=world.settings.streak_risk_hours)
    assert world.clock.now() < week_end
    # A's Sunday is still owed this week, so the week's end is near.
    assert await _state(world, pair) is StreakState.AT_RISK


async def test_open_rescue_window_past_the_week_end_is_at_risk_after_the_next_lock(
    world: StatsWorld, pair: Pair
) -> None:
    await locked_week_days(world, pair)
    sunday = planned_rows(world, pair.a)[-1]
    await verify_all_but(world, pair, sunday.id)
    await lock_next(world, pair, FIRST + timedelta(weeks=1))
    week_end = world.week_end(pair)
    world.at(week_end)
    await beat(world)  # Sunday is missed at the week's end; the close waits for its window
    missed = world.row(sunday.id)
    assert missed.status == "missed" and missed.missed_at is not None
    assert world.week_record(pair).status == "locked"
    deadline = missed.missed_at + timedelta(hours=world.settings.rescue_window_hours)
    assert deadline > week_end
    world.at(week_end + timedelta(hours=1))
    assert await _state(world, pair) is StreakState.AT_RISK
    world.at(deadline)  # the window has closed: the next week's far end is all that is owed
    assert await _state(world, pair) is StreakState.BUILDING


async def test_rescued_still_reads_after_the_next_week_locked(
    world: StatsWorld, pair: Pair
) -> None:
    ids = await monday_rescued(world, pair)
    await verify_all_but(world, pair, ids.missed_id)
    await lock_next(world, pair, FIRST + timedelta(weeks=1))
    assert world.clock.now() < world.week_end(pair)
    # Nothing of the first week is owed; its rescue is used, though the next week is locked.
    assert await _state(world, pair) is StreakState.RESCUED


# --- a Sunday rescue claimed after the week end (round 3, F-M4) ---------------------------------


async def _sunday_claimed(world: StatsWorld, pair: Pair) -> tuple[uuid.UUID, uuid.UUID]:
    """A misses Sunday at the week's end (every other session verified, the next week locked);
    nine hours later B claims the rescue. The week is still locked: its close waits for the
    rescue. Returns the missed session's id and the rescue row's id."""
    await locked_week_days(world, pair)
    sunday = planned_rows(world, pair.a)[-1]
    await verify_all_but(world, pair, sunday.id)
    await lock_next(world, pair, FIRST + timedelta(weeks=1))
    week_end = world.week_end(pair)
    world.at(week_end)
    await beat(world)  # Sunday is missed at the week's end; the close waits for its window
    assert world.row(sunday.id).status == "missed"
    world.at(week_end + timedelta(hours=9))
    rescue = await world.checkin.rescue(pair.b, sunday.id)
    assert world.week_record(pair).status == "locked"
    return sunday.id, rescue.id


async def test_a_claimed_rescue_after_the_week_end_reads_at_risk(
    world: StatsWorld, pair: Pair
) -> None:
    missed_id, _ = await _sunday_claimed(world, pair)
    missed_at = world.row(missed_id).missed_at
    assert missed_at is not None
    window = missed_at + timedelta(hours=world.settings.rescue_window_hours)
    assert world.clock.now() > world.week_end(pair)
    assert world.clock.now() >= window - timedelta(hours=world.settings.streak_risk_hours)
    # The rescue is owed until its window ends, and that end is near (AC-6.7).
    assert await _state(world, pair) is StreakState.AT_RISK


async def test_a_verified_rescue_after_the_week_end_reads_rescued_before_the_close(
    world: StatsWorld, pair: Pair
) -> None:
    missed_id, rescue_id = await _sunday_claimed(world, pair)
    await verify_rescue(world, pair, rescue_id)
    assert world.row(missed_id).status == "rescued"
    assert world.week_record(pair).status == "locked"  # the close has not run yet
    assert await _state(world, pair) is StreakState.RESCUED
    replayed = await _replayed(world, list(world.event_log.rows))
    assert replayed.rows() == world.stats_store.rows()


async def test_a_rescued_sunday_week_after_its_window_and_close_is_not_live(
    world: StatsWorld, pair: Pair
) -> None:
    missed_id, rescue_id = await _sunday_claimed(world, pair)
    await verify_rescue(world, pair, rescue_id)
    missed_at = world.row(missed_id).missed_at
    assert missed_at is not None
    world.at(missed_at + timedelta(hours=world.settings.rescue_window_hours))
    # Only the close: the beat's mark_missed would also miss the next week's Monday at this
    # instant, whose own open rescue window is at_risk for reasons of that week.
    assert await world.checkin_tick.close_weeks() == 1
    assert world.week_record(pair).status == "succeeded"
    # A closed week is no longer read: one succeeded week, no milestone, nothing near.
    assert 1 not in world.settings.streak_milestones
    assert await _state(world, pair) is StreakState.BUILDING


async def test_a_mid_week_rescue_row_keeps_the_week_end_deadline(
    world: StatsWorld, pair: Pair
) -> None:
    await locked_week_days(world, pair)
    monday = planned_rows(world, pair.a)[0]
    missed = await missed_at_day_end(world, pair, monday)
    await world.checkin.rescue(pair.b, missed.id)
    await verify_all_but(world, pair, monday.id)
    # Only the rescue row, claimed and not done, is owed; it owes until the week's end, not
    # until its (earlier) window ends.
    week_end = world.week_end(pair)
    world.at(week_end - timedelta(days=3))
    assert await _state(world, pair) is StreakState.BUILDING
    world.at(week_end - timedelta(hours=12))
    assert await _state(world, pair) is StreakState.AT_RISK


async def test_replay_equals_live_with_a_rescue(world: StatsWorld, pair: Pair) -> None:
    await rescued_week(world, pair)
    journal = list(world.event_log.rows)
    replayed = await _replayed(world, journal)
    assert replayed.rows() == world.stats_store.rows()
    shuffled = await _replayed(world, list(reversed(journal)))
    assert shuffled.rows() == world.stats_store.rows()


async def test_a_rescue_applied_twice_changes_nothing_idempotent(
    world: StatsWorld, pair: Pair
) -> None:
    await rescued_week(world, pair)
    before = copy.deepcopy(world.stats_store.tables)
    count = len(world.events)
    for event in world.event_log.rows:
        async with world.uow() as uow:
            assert await apply_event(uow, event) is False
            await uow.commit()
    # A second auto-approve, close and tick beat change nothing either.
    assert await world.checkin_tick.auto_approve() == 0
    assert await world.checkin_tick.close_weeks() == 0
    assert await beat(world) == 0
    assert world.stats_store.tables == before
    assert len(world.events) == count
