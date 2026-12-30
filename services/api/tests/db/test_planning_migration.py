"""Revision 0005 creates the planning tables with their constraints and grants, and reverses."""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, date, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

from cotraining.adapters.db.roles import API, JOBS, OWNER, READONLY
from tests.db.support import (
    HEAD_REVISION,
    INSUFFICIENT_PRIVILEGE,
    TestDb,
    downgrade,
    sqlstate,
    upgrade,
)

PLANNING_TABLES = ("pact_weeks", "week_plans", "planned_sessions", "reschedule_requests")
AT = datetime(2026, 12, 26, 9, 30, tzinfo=UTC)
MONDAY = date(2026, 12, 28)
USER = uuid.UUID(int=1)
PACT = uuid.UUID(int=2)
WEEK = uuid.UUID(int=3)
SESSION = uuid.UUID(int=4)

type Statement = tuple[str, dict[str, object]]


async def _scalar(db: TestDb, sql: str, user: str | None = None) -> object:
    engine = db.engine() if user is None else db.engine(user)
    try:
        async with engine.connect() as conn:
            return (await conn.execute(text(sql))).scalar()
    finally:
        await engine.dispose()


async def _exec(db: TestDb, *statements: Statement, user: str | None = None) -> None:
    engine = db.engine() if user is None else db.engine(user)
    try:
        async with engine.begin() as conn:
            for sql, params in statements:
                await conn.execute(text(sql), params)
    finally:
        await engine.dispose()


async def _refused(db: TestDb, user: str, sql: str) -> None:
    with pytest.raises(DBAPIError) as caught:
        await _exec(db, (sql, {}), user=user)
    assert sqlstate(caught.value) == INSUFFICIENT_PRIVILEGE, sql


def _week(week_id: uuid.UUID = WEEK, day: date = MONDAY, status: str = "planning") -> Statement:
    locked = None if status == "planning" else AT
    return (
        "INSERT INTO pact_weeks (id, pact_id, week_start, status, locks_at, locked_at, created_at) "
        "VALUES (:id, :p, :d, :s, :at, :locked, :at)",
        {"id": week_id, "p": PACT, "d": day, "s": status, "at": AT, "locked": locked},
    )


def _session(session_id: uuid.UUID = SESSION, day: date = MONDAY) -> Statement:
    return (
        "INSERT INTO planned_sessions (id, pact_week_id, user_id, scheduled_day, slot_start_at, "
        "label, tags, status, created_at) VALUES (:id, :w, :u, :d, :at, 'label-synthetic', "
        "ARRAY['tag-synthetic'], 'planned', :at)",
        {"id": session_id, "w": WEEK, "u": USER, "d": day, "at": AT},
    )


async def _seeded(db: TestDb) -> None:
    await asyncio.to_thread(upgrade, db.name)
    await _exec(
        db,
        (
            "INSERT INTO users (id, email, display_name, timezone, locale, created_at) "
            "VALUES (:id, NULL, 'user-synthetic-a', 'Europe/Copenhagen', 'da', :at)",
            {"id": USER, "at": AT},
        ),
        (
            "INSERT INTO pacts (id, status, created_by, created_at, timezone, length_weeks) "
            "VALUES (:id, 'active', :u, :at, 'Europe/Copenhagen', 4)",
            {"id": PACT, "u": USER, "at": AT},
        ),
        _week(),
        _session(),
    )


async def test_upgrade_creates_the_planning_tables_owned_by_ct_owner(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    for table in PLANNING_TABLES:
        owner = await _scalar(
            fresh_db,
            f"SELECT tableowner FROM pg_tables WHERE tablename = '{table}'",  # noqa: S608 - constant names
        )
        assert owner == OWNER, table
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION


async def test_a_week_starts_on_a_monday_and_is_unique_per_pact(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    with pytest.raises(IntegrityError, match="ck_pact_weeks_monday"):
        await _exec(fresh_db, _week(uuid.UUID(int=30), date(2026, 12, 29)))
    with pytest.raises(IntegrityError, match="uq_pact_weeks_pact_week"):
        await _exec(fresh_db, _week(uuid.UUID(int=31)))
    with pytest.raises(IntegrityError, match="ck_pact_weeks_locked"):
        await _exec(
            fresh_db, ("UPDATE pact_weeks SET status = 'locked' WHERE id = :id", {"id": WEEK})
        )
    with pytest.raises(IntegrityError, match="ck_pact_weeks_status"):
        await _exec(
            fresh_db,
            (
                "UPDATE pact_weeks SET status = 'closed', locked_at = :at WHERE id = :id",
                {"id": WEEK, "at": AT},
            ),
        )


async def test_one_session_per_member_per_day_and_known_statuses(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    with pytest.raises(IntegrityError, match="uq_planned_sessions_day"):
        await _exec(fresh_db, _session(uuid.UUID(int=40)))
    with pytest.raises(IntegrityError, match="ck_planned_sessions_status"):
        await _exec(
            fresh_db,
            ("UPDATE planned_sessions SET status = 'cancelled' WHERE id = :id", {"id": SESSION}),
        )


async def test_a_week_plan_never_places_more_than_its_target(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    plan = (
        "INSERT INTO week_plans (pact_week_id, user_id, source, target, placed, planned_at) "
        "VALUES (:w, :u, :s, 2, :n, :at)"
    )
    with pytest.raises(IntegrityError, match="ck_week_plans_placed"):
        await _exec(fresh_db, (plan, {"w": WEEK, "u": USER, "s": "member", "n": 3, "at": AT}))
    with pytest.raises(IntegrityError, match="ck_week_plans_source"):
        await _exec(fresh_db, (plan, {"w": WEEK, "u": USER, "s": "other", "n": 1, "at": AT}))
    await _exec(fresh_db, (plan, {"w": WEEK, "u": USER, "s": "auto", "n": 0, "at": AT}))
    with pytest.raises(IntegrityError, match="week_plans_pkey"):
        await _exec(fresh_db, (plan, {"w": WEEK, "u": USER, "s": "member", "n": 2, "at": AT}))


async def test_an_answered_reschedule_names_who_and_when(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    request = (
        "INSERT INTO reschedule_requests (id, planned_session_id, requested_by, new_start_at, "
        "status, requested_at, responded_by, responded_at) "
        "VALUES (:id, :s, :u, :at, :status, :at, :by, :when)"
    )
    with pytest.raises(IntegrityError, match="ck_reschedule_requests_answered"):
        await _exec(
            fresh_db,
            (
                request,
                {
                    "id": uuid.UUID(int=50),
                    "s": SESSION,
                    "u": USER,
                    "at": AT,
                    "status": "approved",
                    "by": None,
                    "when": None,
                },
            ),
        )


async def test_ct_api_replaces_a_plan_but_ct_jobs_never_deletes(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _refused(fresh_db, JOBS, "DELETE FROM planned_sessions")
    await _refused(fresh_db, JOBS, "UPDATE planned_sessions SET label = 'x'")
    await _refused(fresh_db, API, "DELETE FROM pact_weeks")
    await _refused(fresh_db, API, "UPDATE planned_sessions SET label = 'x'")
    await _exec(fresh_db, ("DELETE FROM planned_sessions", {}), user=API)
    assert await _scalar(fresh_db, "SELECT count(*) FROM planned_sessions") == 0


async def test_ct_jobs_reads_only_what_the_tick_needs(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    assert await _scalar(fresh_db, "SELECT count(timezone) FROM pacts", user=JOBS) == 1
    assert await _scalar(fresh_db, "SELECT count(locale) FROM users", user=JOBS) == 1
    # Since revision 0006 ct_jobs reads pacts.forfeit_text: week close copies it into a forfeit
    # entry (AC-5.8, W7). Since revision 0012 it reads every pacts and pact_members column: the
    # completion step loads the pact and its members (W12a decision 4); that 0012 alone grants
    # pacts.created_by and pact_members.joined_at is tests/db/test_pact_completion_migration.py's.
    assert await _scalar(fresh_db, "SELECT count(created_by) FROM pacts", user=JOBS) == 1
    await _refused(fresh_db, JOBS, "SELECT email FROM users")
    await _refused(fresh_db, JOBS, "SELECT created_at FROM notification_outbox")
    assert (
        await _scalar(fresh_db, "SELECT count(dedupe_key) FROM notification_outbox", user=JOBS) == 0
    )


async def test_ct_readonly_never_reads_a_sessions_free_text(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _refused(fresh_db, READONLY, "SELECT label FROM planned_sessions")
    await _refused(fresh_db, READONLY, "SELECT tags FROM planned_sessions")
    counted = await _scalar(fresh_db, "SELECT count(slot_start_at) FROM planned_sessions", READONLY)
    assert counted == 1


async def test_downgrade_to_0004_drops_the_planning_tables_and_the_jobs_grants(
    fresh_db: TestDb,
) -> None:
    await _seeded(fresh_db)
    await asyncio.to_thread(downgrade, fresh_db.name, "0004")
    for table in PLANNING_TABLES:
        exists = await _scalar(fresh_db, f"SELECT to_regclass('public.{table}') IS NOT NULL")
        assert exists is False, table
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == "0004"
    await _refused(fresh_db, JOBS, "SELECT timezone FROM pacts")
    await _refused(fresh_db, JOBS, "SELECT weekly_target FROM pact_members")
    await _refused(fresh_db, JOBS, "SELECT locale FROM users")
    await _refused(fresh_db, JOBS, "SELECT dedupe_key FROM notification_outbox")
    # The rows of 0001 to 0004 are untouched by the downgrade.
    assert await _scalar(fresh_db, "SELECT count(*) FROM pacts") == 1

    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
