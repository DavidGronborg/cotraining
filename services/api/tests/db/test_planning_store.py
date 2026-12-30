"""``SqlPlanningStore`` on the real tables, as ``ct_api`` and as ``ct_jobs`` (revision 0005)."""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine

from cotraining.adapters.db.roles import API, JOBS
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.ports import (
    PactMemberRecord,
    PactRecord,
    PactWeekRecord,
    PlannedSessionRecord,
    RescheduleRecord,
    UserRecord,
    WeekPlanRecord,
)
from tests.db.support import INSUFFICIENT_PRIVILEGE, TestDb, delete_rescue_rows, sqlstate

AT = datetime(2026, 12, 22, 9, 30, tzinfo=UTC)
MONDAY = date(2026, 12, 28)
TZ = "Europe/Copenhagen"


@pytest.fixture
async def api(migrated_db: TestDb) -> AsyncIterator[AsyncEngine]:
    engine = migrated_db.engine(API)
    yield engine
    await engine.dispose()


@pytest.fixture
async def jobs(migrated_db: TestDb) -> AsyncIterator[AsyncEngine]:
    engine = migrated_db.engine(JOBS)
    yield engine
    await engine.dispose()


async def _user(engine: AsyncEngine, name: str) -> uuid.UUID:
    user_id = uuid.uuid4()
    async with SqlUnitOfWork(engine) as uow:
        await uow.identity.insert_user(
            UserRecord(
                id=user_id,
                email=None,
                display_name=f"user-synthetic-{name}",
                timezone=TZ,
                locale="en",
                created_at=AT,
            )
        )
        await uow.commit()
    return user_id


async def _pact(engine: AsyncEngine, status: str = "active") -> tuple[uuid.UUID, list[uuid.UUID]]:
    a, b = await _user(engine, "a"), await _user(engine, "b")
    pact_id = uuid.uuid4()
    async with SqlUnitOfWork(engine) as uow:
        await uow.pacts.insert_pact(
            PactRecord(
                id=pact_id,
                status=status,
                created_by=a,
                created_at=AT,
                timezone=TZ,
                length_weeks=4,
                forfeit_text=None,
                starts_on=MONDAY,
                ends_at=datetime(2027, 1, 24, 23, 0, tzinfo=UTC),
            )
        )
        for user_id, target in ((a, 3), (b, 2)):
            await uow.pacts.insert_member(
                PactMemberRecord(
                    pact_id=pact_id,
                    user_id=user_id,
                    joined_at=AT,
                    signed_at=AT,
                    weekly_target=target,
                )
            )
        await uow.commit()
    return pact_id, [a, b]


def _week(pact_id: uuid.UUID, day: date = MONDAY) -> PactWeekRecord:
    return PactWeekRecord(
        id=uuid.uuid4(),
        pact_id=pact_id,
        week_start=day,
        status="planning",
        locks_at=datetime(2026, 12, 27, 19, 0, tzinfo=UTC),
        created_at=AT,
    )


def _session(week_id: uuid.UUID, user_id: uuid.UUID, day: int) -> PlannedSessionRecord:
    start = datetime(2026, 12, 28, 6, 0, tzinfo=UTC) + timedelta(days=day)
    return PlannedSessionRecord(
        id=uuid.uuid4(),
        pact_week_id=week_id,
        user_id=user_id,
        scheduled_day=start.date(),
        slot_start_at=start,
        label="label-synthetic",
        tags=("tag-synthetic-1", "tag-synthetic-2"),
        status="planned",
        created_at=AT,
    )


async def test_ensure_week_twice_keeps_one_row(api: AsyncEngine) -> None:
    pact_id, _ = await _pact(api)
    first = _week(pact_id)
    async with SqlUnitOfWork(api) as uow:
        stored = await uow.planning.ensure_week(first)
        again = await uow.planning.ensure_week(_week(pact_id))
        await uow.commit()
    assert stored == first
    assert again == first
    async with SqlUnitOfWork(api) as uow:
        assert await uow.planning.week(pact_id, MONDAY) == first
        assert await uow.planning.lock_week(first.id) == first
        assert await uow.planning.get_week(first.id) == first


async def test_lock_open_weeks_returns_only_locked_weeks_in_id_order(api: AsyncEngine) -> None:
    # W10 decision 17: a block row-locks the pact's locked weeks before it reads live sessions.
    # As ct_api, which holds UPDATE (locked_at, status) on pact_weeks, so FOR UPDATE is allowed.
    pact_id, _ = await _pact(api)
    other_pact, _ = await _pact(api)
    planning = _week(pact_id)
    locked = [_week(pact_id, MONDAY + timedelta(weeks=n)) for n in (1, 2)]
    elsewhere = _week(other_pact, MONDAY + timedelta(weeks=1))
    async with SqlUnitOfWork(api) as uow:
        for week in (planning, *locked, elsewhere):
            await uow.planning.ensure_week(week)
        for week in (*locked, elsewhere):
            await uow.planning.set_week_status(week.id, "locked", AT)
        await uow.commit()
    async with SqlUnitOfWork(api) as uow:
        found = await uow.planning.lock_open_weeks(pact_id)
        assert [w.id for w in found] == sorted(w.id for w in locked)
        assert {w.status for w in found} == {"locked"}
        assert await uow.planning.lock_open_weeks(uuid.uuid4()) == []


async def test_a_pact_reads_its_current_members_with_what_a_push_needs(
    api: AsyncEngine, jobs: AsyncEngine
) -> None:
    pact_id, (a, b) = await _pact(api)
    for engine in (api, jobs):
        async with SqlUnitOfWork(engine) as uow:
            pact = await uow.planning.pact(pact_id)
        assert pact is not None
        assert pact.status == "active" and pact.timezone == TZ and pact.starts_on == MONDAY
        assert {m.id: m.weekly_target for m in pact.members} == {a: 3, b: 2}
        assert {m.display_name for m in pact.members} == {
            "user-synthetic-a",
            "user-synthetic-b",
        }
        assert all(m.locale == "en" and m.timezone == TZ for m in pact.members)


async def test_active_pacts_lists_only_active_ones(api: AsyncEngine, jobs: AsyncEngine) -> None:
    active, _ = await _pact(api)
    paused, _ = await _pact(api, status="paused")
    async with SqlUnitOfWork(jobs) as uow:
        ids = {p.id for p in await uow.planning.active_pacts()}
    assert active in ids
    assert paused not in ids


async def test_pacts_with_week_closed_since_lists_active_and_completed_recent_closes(
    api: AsyncEngine, jobs: AsyncEngine
) -> None:
    # W12a round 1 (RT1): the week_closed step's candidates, read as ct_jobs. Synthetic rows.
    since = datetime(2027, 1, 4, 0, 0, tzinfo=UTC)
    recent, old = since + timedelta(hours=1), since - timedelta(days=1)
    closes = {
        "active": ("active", recent),
        "completed": ("completed", recent),
        "completed_old": ("completed", old),
        "ended": ("ended", recent),
        "open": ("active", None),
    }
    pacts: dict[str, uuid.UUID] = {}
    weeks: dict[str, uuid.UUID] = {}
    for name, (status, _) in closes.items():
        pacts[name], _members = await _pact(api, status=status)
        week = _week(pacts[name])
        async with SqlUnitOfWork(api) as uow:
            await uow.planning.ensure_week(week)
            await uow.commit()
        weeks[name] = week.id
    async with SqlUnitOfWork(jobs) as uow:
        for name, (_, closed_at) in closes.items():
            if closed_at is not None:  # a week closes only once it has locked
                await uow.planning.set_week_status(weeks[name], "locked", AT)
                await uow.planning.close_week(weeks[name], "failed", closed_at, 0)
        await uow.commit()
    async with SqlUnitOfWork(jobs) as uow:
        found = await uow.planning.pacts_with_week_closed_since(since)
    ids = [p.id for p in found]
    assert ids == sorted(ids)
    mine = {name for name, pact_id in pacts.items() if pact_id in ids}
    assert mine == {"active", "completed"}
    (completed,) = [p for p in found if p.id == pacts["completed"]]
    assert completed.status == "completed"
    assert {m.display_name for m in completed.members} == {"user-synthetic-a", "user-synthetic-b"}


async def test_ct_api_replaces_a_members_sessions(api: AsyncEngine) -> None:
    pact_id, (a, b) = await _pact(api)
    week = _week(pact_id)
    async with SqlUnitOfWork(api) as uow:
        await uow.planning.ensure_week(week)
        for day in (0, 2, 4):
            await uow.planning.insert_session(_session(week.id, a, day))
        await uow.planning.insert_session(_session(week.id, b, 1))
        await uow.planning.insert_week_plan(
            WeekPlanRecord(
                pact_week_id=week.id, user_id=a, source="member", target=3, placed=3, planned_at=AT
            )
        )
        await uow.commit()
    async with SqlUnitOfWork(api) as uow:
        assert [s.tags for s in await uow.planning.sessions(week.id, b)] == [
            ("tag-synthetic-1", "tag-synthetic-2")
        ]
        assert len(await uow.planning.sessions(week.id)) == 4
        assert await uow.planning.delete_sessions(week.id, a) == 3
        replacement = _session(week.id, a, 5)
        await uow.planning.insert_session(replacement)
        await uow.planning.update_week_plan(
            WeekPlanRecord(
                pact_week_id=week.id, user_id=a, source="member", target=3, placed=1, planned_at=AT
            )
        )
        await uow.commit()
    async with SqlUnitOfWork(api) as uow:
        assert [s.id for s in await uow.planning.sessions(week.id, a)] == [replacement.id]
        (plan,) = await uow.planning.week_plans(week.id)
        assert plan.placed == 1


async def test_ct_jobs_cannot_delete_a_session(api: AsyncEngine, jobs: AsyncEngine) -> None:
    pact_id, (a, _) = await _pact(api)
    week = _week(pact_id)
    async with SqlUnitOfWork(jobs) as uow:
        await uow.planning.ensure_week(week)
        await uow.planning.insert_session(_session(week.id, a, 0))
        await uow.planning.set_week_status(week.id, "locked", AT)
        await uow.commit()
    with pytest.raises(DBAPIError) as caught:
        async with SqlUnitOfWork(jobs) as uow:
            await uow.planning.delete_sessions(week.id, a)
    assert sqlstate(caught.value) == INSUFFICIENT_PRIVILEGE
    async with SqlUnitOfWork(api) as uow:
        stored = await uow.planning.get_week(week.id)
    assert stored is not None and stored.status == "locked" and stored.locked_at == AT


async def test_a_reschedule_moves_a_session_when_answered(api: AsyncEngine) -> None:
    pact_id, (a, b) = await _pact(api)
    week = _week(pact_id)
    session = _session(week.id, a, 0)
    request = RescheduleRecord(
        id=uuid.uuid4(),
        planned_session_id=session.id,
        requested_by=a,
        new_start_at=session.slot_start_at + timedelta(days=1),
        status="pending",
        requested_at=AT,
    )
    async with SqlUnitOfWork(api) as uow:
        await uow.planning.ensure_week(week)
        await uow.planning.insert_session(session)
        await uow.planning.insert_reschedule(request)
        await uow.commit()
    async with SqlUnitOfWork(api) as uow:
        await uow.planning.answer_reschedule(request.id, "approved", b, AT)
        await uow.planning.move_session(
            session.id,
            request.new_start_at,
            request.new_start_at.date(),
            session.slot_start_at,
        )
        await uow.commit()
    async with SqlUnitOfWork(api) as uow:
        (stored,) = await uow.planning.reschedules([session.id])
        moved = await uow.planning.session(session.id)
    assert stored.status == "approved" and stored.responded_by == b and stored.responded_at == AT
    assert moved is not None
    assert moved.slot_start_at == request.new_start_at
    assert moved.rescheduled_from == session.slot_start_at
    assert moved.scheduled_day == request.new_start_at.date()


async def test_a_rescue_row_round_trips_and_planning_never_sees_it(
    api: AsyncEngine, jobs: AsyncEngine
) -> None:
    # Revision 0007 (W7c): sessions() skips a rescue row, rescue_sessions() and open_sessions()
    # return it, and it may share the rescuer's day with their planned session.
    pact_id, (a, b) = await _pact(api)
    week = _week(pact_id)
    missed = replace(
        _session(week.id, a, 0), status="missed", missed_at=AT, missed_reason="day_ended"
    )
    planned = _session(week.id, b, 1)
    rescue = replace(_session(week.id, b, 1), label="", tags=(), status="due", rescue_of=missed.id)
    async with SqlUnitOfWork(api) as uow:
        await uow.planning.ensure_week(week)
        await uow.planning.set_week_status(week.id, "locked", AT)
        for row in (missed, planned, rescue):
            await uow.planning.insert_session(row)
        await uow.commit()
    try:
        for engine in (api, jobs):
            async with SqlUnitOfWork(engine) as uow:
                store = uow.planning
                assert [s.id for s in await store.sessions(week.id)] == [missed.id, planned.id]
                assert await store.rescue_sessions(week.id) == [rescue]
                assert await store.session(rescue.id) == rescue
                original = await store.session(missed.id)
                assert original is not None and original.rescue_of is None
                found = [s for s in await store.open_sessions(["due"]) if s.id == rescue.id]
                assert [s.rescue_of for s in found] == [missed.id]
    finally:
        await delete_rescue_rows(api)
