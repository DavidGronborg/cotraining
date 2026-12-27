"""The game projections on the real database (W7, wp6-projections-stats-api; AC-6.4, AC-6.6, X2).

The member commands run as ``ct_api`` and the tick's steps as ``ct_jobs``, so the projection hook
runs as both logins and their grants of revision 0008 are exercised. Each mapped command adds one
``domain_events`` row and its ``game_facts`` row in its transaction; the creditor's settle adds
one event; the replay, as the owner (here the superuser), rebuilds the three tables to the rows
the live hook left; and two commands rebuilding one pact at once serialise on the advisory lock
(the negative control: without ``lock_pact`` the second fails on ``pk_xp_entries``). A rescue
(round 2) is claimed and approved as ``ct_api`` and its week closed as ``ct_jobs``: the close's
rescued count reaches ``game_facts`` and the replay leaves ``forfeit_entries`` alone. A live
mapped command run between the replay's read and its clear (round 3, F-m3) waits on the replay's
advisory lock and keeps its fact.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Awaitable
from datetime import date, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import text

from cotraining.adapters.db.roles import API
from cotraining.adapters.db.stats import read_events_for_replay
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.stats.mapper import StoredEvent
from cotraining.app.stats.model import StatsConflict
from cotraining.app.stats.projector import apply_event
from cotraining.app.stats.replay import replay_projections
from cotraining.app.stats.service import StatsService
from cotraining.domain.planning import week_bounds
from cotraining.domain.planning_rules import day_close_at
from cotraining.settings import DEFAULTS
from tests.db.support import TestDb
from tests.db.test_checkin_events import MINIMUM, REASON, CheckInRig, _locked_pair, rig
from tests.db.test_planning_migration import _refused

__all__ = ["rig"]

ROWS = {
    "game_facts": (
        "SELECT seq, kind, pact_id, session_id, owner_id, verifier_id, week_start, is_rescue, "
        "due_at, started_at, submitted_at, at, snap_count, succeeded, rescue_count, length_weeks "
        "FROM game_facts ORDER BY seq"
    ),
    "xp_entries": (
        "SELECT pact_id, kind, subject_id, xp, earned_by FROM xp_entries "
        "ORDER BY pact_id, kind, subject_id"
    ),
    "badge_awards": (
        "SELECT badge, owner_kind, owner_id, at, seq FROM badge_awards "
        "ORDER BY badge, owner_kind, owner_id"
    ),
}


async def _rows(db: TestDb) -> dict[str, list[tuple[object, ...]]]:
    engine = db.engine()
    try:
        async with engine.connect() as conn:
            return {
                table: [tuple(r) for r in (await conn.execute(text(sql))).all()]
                for table, sql in ROWS.items()
            }
    finally:
        await engine.dispose()


async def _count(db: TestDb, table: str) -> int:
    engine = db.engine()
    try:
        async with engine.connect() as conn:
            value = (await conn.execute(text(f"SELECT count(*) FROM {table}"))).scalar()  # noqa: S608 - constant names
            return int(value or 0)
    finally:
        await engine.dispose()


async def _last_seq(db: TestDb) -> int:
    engine = db.engine()
    try:
        async with engine.connect() as conn:
            value = (await conn.execute(text("SELECT max(seq) FROM domain_events"))).scalar()
            return int(value or 0)
    finally:
        await engine.dispose()


async def _week(rig: CheckInRig) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
    """A's first session approved by B, B's first disputed twice, A's second auto-approved,
        the rest missed at the week end, and the week closed failed once their rescue window ended:
    every mapped path, through the
        hook as ``ct_api`` and as ``ct_jobs``. Returns A, B and the pact."""
    a, b, pact_id, mine, theirs = await _locked_pair(rig)

    async def one(command: Awaitable[object], kind: str) -> None:
        events, facts = await _count(rig.db, "domain_events"), await _count(rig.db, "game_facts")
        await command
        assert await _count(rig.db, "domain_events") == events + 1
        assert await rig.last_event_type() == kind
        if kind in {"session_verified", "session_missed", "week_closed"}:
            assert await _count(rig.db, "game_facts") == facts + 1
            seq = await _last_seq(rig.db)
            engine = rig.db.engine()
            try:
                async with engine.connect() as conn:
                    stored = await conn.execute(
                        text("SELECT count(*) FROM game_facts WHERE seq = :s"), {"s": seq}
                    )
                    assert stored.scalar() == 1
            finally:
                await engine.dispose()
        else:
            assert await _count(rig.db, "game_facts") == facts

    first = mine[0]
    rig.clock.at = first.slot_start_at
    await one(rig.checkin.start(a, first.id), "session_started")
    rig.clock.at = first.slot_start_at + MINIMUM
    await one(rig.checkin.end(a, first.id), "session_submitted")
    await one(rig.checkin.approve(b, first.id), "session_verified")

    tuesday = theirs[0]
    rig.clock.at = tuesday.slot_start_at
    await rig.checkin.start(b, tuesday.id)
    rig.clock.at = tuesday.slot_start_at + MINIMUM
    await rig.checkin.end(b, tuesday.id)
    await rig.checkin.dispute(a, tuesday.id, REASON)
    rig.clock.at = tuesday.slot_start_at + 2 * MINIMUM
    await rig.checkin.start(b, tuesday.id)
    rig.clock.at = tuesday.slot_start_at + 3 * MINIMUM
    await rig.checkin.end(b, tuesday.id)
    await one(rig.checkin.dispute(a, tuesday.id, REASON), "session_missed")

    second = mine[1]
    rig.clock.at = second.slot_start_at
    await rig.checkin.start(a, second.id)
    rig.clock.at = second.slot_start_at + MINIMUM
    await rig.checkin.end(a, second.id)
    rig.clock.at = second.slot_start_at + MINIMUM + timedelta(hours=DEFAULTS.verify_timeout_hours)
    await one(rig.checkin_tick.auto_approve_session(second.id), "session_verified")

    pact = await rig.pacts.get(a, pact_id)
    assert pact.starts_on is not None
    week_end = week_bounds(pact.starts_on, ZoneInfo(pact.timezone))[1]
    rig.clock.at = week_end
    assert await rig.checkin_tick.mark_missed() == 2
    view = await rig.planning.week(a, pact_id, pact.starts_on)
    assert view.week_id is not None
    # The close waits out the misses' rescue window (W7c, wp5-rescue-api item 8).
    rig.clock.at = week_end + timedelta(hours=DEFAULTS.rescue_window_hours)
    await one(rig.checkin_tick.close_week(view.week_id), "week_closed")
    return a, b, pact_id


async def test_each_mapped_command_writes_one_event_and_its_fact(rig: CheckInRig) -> None:
    await _week(rig)
    rows = await _rows(rig.db)
    kinds = sorted(str(r[1]) for r in rows["game_facts"])
    assert kinds == [
        "session_missed",
        "session_missed",
        "session_missed",
        "session_verified",
        "session_verified",
        "week_closed",
    ]
    assert rows["xp_entries"]
    assert [r[0] for r in rows["badge_awards"]] == ["first_verified_session"]


async def test_replay_as_the_owner_equals_live(rig: CheckInRig) -> None:
    await _week(rig)
    live = await _rows(rig.db)
    owner = rig.db.engine()
    try:
        async with SqlUnitOfWork(owner) as uow:
            counts = await replay_projections(uow, lambda: read_events_for_replay(uow.connection))
            await uow.commit()
    finally:
        await owner.dispose()
    assert counts.facts == len(live["game_facts"])
    assert await _rows(rig.db) == live


async def test_app_roles_cannot_replay(rig: CheckInRig) -> None:
    await _week(rig)
    await _refused(rig.db, API, "DELETE FROM game_facts")
    await _refused(rig.db, API, "SELECT payload FROM domain_events")


async def test_the_creditor_settles_as_ct_api(rig: CheckInRig) -> None:
    a, b, pact_id = await _week(rig)
    service = StatsService(
        uow_factory=lambda: SqlUnitOfWork(rig.engine), clock=rig.clock, settings=DEFAULTS
    )
    ledger = await service.forfeits(a, pact_id)
    assert len(ledger) == 2
    owed_by_a = next(f for f in ledger if f.user_id == a)
    events = await _count(rig.db, "domain_events")
    with pytest.raises(StatsConflict, match="not_creditor"):
        await service.settle(a, pact_id, owed_by_a.id)
    assert await _count(rig.db, "domain_events") == events
    settled = await service.settle(b, pact_id, owed_by_a.id)
    assert settled.settled_by == b
    assert await _count(rig.db, "domain_events") == events + 1
    assert await rig.last_event_type() == "forfeit_settled"
    with pytest.raises(StatsConflict, match="already_settled"):
        await service.settle(b, pact_id, owed_by_a.id)
    assert await _count(rig.db, "domain_events") == events + 1
    stats = await service.pact_stats(b, pact_id)
    assert (stats.streak, stats.streak_state) == (0, "lost")
    assert stats == await service.pact_stats(a, pact_id)
    recap = await service.week_recap(a, pact_id, ledger[0].week_start or date.min)
    assert (recap.status, len(recap.forfeits)) == ("failed", 2)
    await _refused(rig.db, API, "UPDATE forfeit_entries SET amount_minor = 1")


def _closed(seq: int, pact_id: uuid.UUID, week: date) -> StoredEvent:
    return StoredEvent(
        seq=seq,
        type="week_closed",
        pact_id=pact_id,
        payload={
            "pact_id": str(pact_id),
            "week_id": str(uuid.UUID(int=seq)),  # no such week: no session, no rescue
            "week_start": week.isoformat(),
            "outcome": "succeeded",
        },
        occurred_at=week_bounds(week, ZoneInfo("Europe/Copenhagen"))[1],
    )


async def test_two_rebuilds_of_one_pact_serialise(rig: CheckInRig) -> None:
    _a, _b, pact_id, _mine, _theirs = await _locked_pair(rig)
    monday = date(2027, 1, 4)
    # A committed fact first, so the second rebuild has rows of its own to replace.
    async with SqlUnitOfWork(rig.engine) as uow:
        assert await apply_event(uow, _closed(10_001, pact_id, monday))
        await uow.commit()

    first = SqlUnitOfWork(rig.engine)
    second = SqlUnitOfWork(rig.engine)
    async with first:
        assert await apply_event(first, _closed(10_002, pact_id, monday + timedelta(weeks=1)))

        async def other() -> None:
            async with second:
                await apply_event(second, _closed(10_003, pact_id, monday + timedelta(weeks=2)))
                await second.commit()

        waiting = asyncio.create_task(other())
        await asyncio.sleep(1.0)  # the second unit is now blocked behind the first
        assert not waiting.done()
        await first.commit()
    await waiting

    rows = await _rows(rig.db)
    perfect = [r for r in rows["xp_entries"] if r[1] == "perfect_week"]
    assert len(perfect) == 3
    assert len(rows["game_facts"]) == 3


# --- the replay against a live writer (round 3, F-m3) -------------------------------------------

_WAITING = text(
    "SELECT count(*) FROM pg_locks WHERE locktype = 'advisory' AND NOT granted AND database = "
    "(SELECT oid FROM pg_database WHERE datname = current_database())"
)


async def _committed_or_blocked(db: TestDb, task: asyncio.Task[None]) -> str:
    """Wait, bounded, until ``task`` has finished or a connection waits on an advisory lock."""
    engine = db.engine()
    try:
        async with engine.connect() as conn:
            for _ in range(200):
                if task.done():
                    return "committed"
                if (await conn.execute(_WAITING)).scalar():
                    return "blocked"
                await conn.rollback()  # a fresh look at pg_locks each round
                await asyncio.sleep(0.05)
    finally:
        await engine.dispose()
    return "neither"


async def test_a_live_write_during_the_replay_is_kept(rig: CheckInRig) -> None:
    a, b, _pact_id, mine, _theirs = await _locked_pair(rig)
    first = mine[0]
    rig.clock.at = first.slot_start_at
    await rig.checkin.start(a, first.id)
    rig.clock.at = first.slot_start_at + MINIMUM
    await rig.checkin.end(a, first.id)
    facts = await _count(rig.db, "game_facts")

    async def approve() -> None:
        await rig.checkin.approve(b, first.id)  # mapped: session_verified, as ct_api

    seen: list[str] = []
    live: list[asyncio.Task[None]] = []
    owner = rig.db.engine()
    try:
        async with SqlUnitOfWork(owner) as uow:

            async def read_events() -> list[StoredEvent]:
                events = await read_events_for_replay(uow.connection)
                # The live command runs between the read and the clear: it commits here unless
                # the replay's lock holds it off until the replay ends.
                live.append(asyncio.create_task(approve()))
                seen.append(await _committed_or_blocked(rig.db, live[0]))
                return events

            await replay_projections(uow, read_events)
            await uow.commit()
        await asyncio.gather(*live)
    finally:
        await owner.dispose()

    assert await rig.last_event_type() == "session_verified"
    seq = await _last_seq(rig.db)
    rows = await _rows(rig.db)
    # The live command's fact survived the replay.
    assert seq in {r[0] for r in rows["game_facts"]}
    assert len(rows["game_facts"]) == facts + 1
    assert seen == ["blocked"]
    # And the rows are what a replay of the whole log builds now.
    again = rig.db.engine()
    try:
        async with SqlUnitOfWork(again) as uow:
            await replay_projections(uow, lambda: read_events_for_replay(uow.connection))
            await uow.commit()
    finally:
        await again.dispose()
    assert await _rows(rig.db) == rows


async def _rescued_week(rig: CheckInRig) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID, uuid.UUID]:
    """Everything verified but A's Friday, missed at its day end; B claims the rescue an hour
    later, starts and ends it, A approves it (``ct_api``); the week closes at its end as
    ``ct_jobs``, succeeded. Returns A, B, the pact and the rescue row."""
    a, b, pact_id, mine, theirs = await _locked_pair(rig)
    pact = await rig.pacts.get(a, pact_id)
    assert pact.starts_on is not None
    tz = ZoneInfo(pact.timezone)
    friday = mine[2]
    for session, owner, partner in ((mine[0], a, b), (mine[1], a, b), *((s, b, a) for s in theirs)):
        rig.clock.at = session.slot_start_at
        await rig.checkin.start(owner, session.id)
        rig.clock.at = session.slot_start_at + MINIMUM
        await rig.checkin.end(owner, session.id)
        await rig.checkin.approve(partner, session.id)
    rig.clock.at = day_close_at(friday.scheduled_day, tz)
    assert await rig.checkin_tick.mark_missed() == 1
    rig.clock.at += timedelta(hours=1)
    rescue = await rig.checkin.rescue(b, friday.id)
    await rig.checkin.start(b, rescue.id)
    rig.clock.at += MINIMUM
    await rig.checkin.end(b, rescue.id)
    await rig.checkin.approve(a, rescue.id)
    assert (await rig.planning.session(a, friday.id)).status == "rescued"
    rig.clock.at = week_bounds(pact.starts_on, tz)[1]
    assert await rig.checkin_tick.close_weeks() == 1
    return a, b, pact_id, rescue.id


async def test_a_rescued_week_projects_its_rescue_and_replays(rig: CheckInRig) -> None:
    a, b, pact_id, rescue_id = await _rescued_week(rig)
    live = await _rows(rig.db)
    facts = live["game_facts"]
    week = [r for r in facts if r[1] == "week_closed"]
    assert [(r[13], r[14]) for r in week] == [(True, 1)]  # succeeded, rescue_count
    rescue = [r for r in facts if r[1] == "session_verified" and r[3] == rescue_id]
    assert [(r[4], r[5], r[7]) for r in rescue] == [(b, a, True)]  # owner, verifier, is_rescue
    assert ("first_rescue", "pact", str(pact_id)) in {
        (r[0], r[1], r[2]) for r in live["badge_awards"]
    }
    assert "perfect_week" not in {r[1] for r in live["xp_entries"]}
    forfeits = await _count(rig.db, "forfeit_entries")
    assert forfeits == 0  # a week saved by a rescue owes nothing (AC-5.8)

    owner = rig.db.engine()
    try:
        async with SqlUnitOfWork(owner) as uow:
            counts = await replay_projections(uow, lambda: read_events_for_replay(uow.connection))
            await uow.commit()
    finally:
        await owner.dispose()
    assert counts.facts == len(facts)
    assert await _rows(rig.db) == live
    assert await _count(rig.db, "forfeit_entries") == forfeits

    service = StatsService(
        uow_factory=lambda: SqlUnitOfWork(rig.engine), clock=rig.clock, settings=DEFAULTS
    )
    pact = await rig.pacts.get(a, pact_id)
    assert pact.starts_on is not None
    recap = await service.week_recap(b, pact_id, pact.starts_on)
    rescued = {m.user_id: (m.verified, m.missed, m.rescued) for m in recap.members}
    assert rescued == {a: (2, 0, 1), b: (2, 0, 0)}
