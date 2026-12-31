"""Revision 0006 adds the check-in columns, the week close and forfeit entries, and reverses."""

from __future__ import annotations

import asyncio
import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from cotraining.adapters.db.roles import JOBS, OWNER, READONLY
from tests.db.support import HEAD_REVISION, TestDb, downgrade, upgrade
from tests.db.test_planning_migration import (
    AT,
    PACT,
    SESSION,
    USER,
    WEEK,
    _exec,
    _refused,
    _scalar,
    _seeded,
    _session,
    _week,
)

ENTRY = uuid.UUID(int=50)


def _forfeit(entry_id: uuid.UUID = ENTRY) -> tuple[str, dict[str, object]]:
    return (
        "INSERT INTO forfeit_entries (id, pact_id, pact_week_id, user_id, creditor_id, "
        "forfeit_text, created_at) VALUES (:id, :p, :w, :u, NULL, 'forfeit-synthetic', :at)",
        {"id": entry_id, "p": PACT, "w": WEEK, "u": USER, "at": AT},
    )


async def test_upgrade_creates_forfeit_entries_owned_by_ct_owner(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    owner = await _scalar(
        fresh_db, "SELECT tableowner FROM pg_tables WHERE tablename = 'forfeit_entries'"
    )
    assert owner == OWNER
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION


async def test_a_0005_row_gets_the_defaults(fresh_db: TestDb) -> None:
    # Expand only: a session written before 0006 reads as never started, with no snap.
    await asyncio.to_thread(upgrade, fresh_db.name, "0005")
    await _exec(
        fresh_db,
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
    await asyncio.to_thread(upgrade, fresh_db.name)
    row = await _scalar(
        fresh_db,
        "SELECT ROW(snap_count, reproof_count, check_in_mode IS NULL, "
        "verdict_source IS NULL)::text FROM planned_sessions",
    )
    assert row == "(0,0,t,t)"
    week = await _scalar(
        fresh_db, "SELECT ROW(closed_at IS NULL, streak_after IS NULL)::text FROM pact_weeks"
    )
    assert week == "(t,t)"


async def test_the_constraints_hold(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _exec(fresh_db, _forfeit())
    with pytest.raises(IntegrityError, match="uq_forfeit_entries_week_member"):
        await _exec(fresh_db, _forfeit(uuid.UUID(int=51)))
    with pytest.raises(IntegrityError, match="ck_pact_weeks_closed"):
        await _exec(
            fresh_db,
            (
                "UPDATE pact_weeks SET status = 'succeeded', locked_at = :at WHERE id = :id",
                {"id": WEEK, "at": AT},
            ),
        )
    update = "UPDATE planned_sessions SET {} WHERE id = :id"
    for assignment, constraint in (
        # 'camera' is allowed since revision 0015 (W12a); any other value is still refused.
        ("check_in_mode = 'video'", "ck_planned_sessions_mode"),
        ("snap_count = -1", "ck_planned_sessions_counts"),
        ("missed_reason = 'day_ended'", "ck_planned_sessions_missed"),
        ("verdict_source = 'auto'", "ck_planned_sessions_verdict"),
        (
            "verdict_source = 'auto', verified_at = now(), verified_by = '" + str(USER) + "'",
            "ck_planned_sessions_verdict",
        ),
    ):
        with pytest.raises(IntegrityError, match=constraint):
            await _exec(fresh_db, (update.format(assignment), {"id": SESSION}))
    # A closed week with its instant and streak, and a manual verified session, are accepted.
    await _exec(
        fresh_db,
        (
            "UPDATE pact_weeks SET status = 'failed', locked_at = :at, closed_at = :at, "
            "streak_after = 0 WHERE id = :id",
            {"id": WEEK, "at": AT},
        ),
        (
            "UPDATE planned_sessions SET status = 'verified', check_in_mode = 'manual', "
            "verdict_source = 'partner', verified_by = :u, verified_at = :at WHERE id = :id",
            {"id": SESSION, "u": USER, "at": AT},
        ),
    )


async def test_ct_readonly_never_reads_the_free_text(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _exec(fresh_db, _forfeit())
    assert (
        await _scalar(fresh_db, "SELECT count(check_in_mode) FROM planned_sessions", user=READONLY)
        == 0
    )
    assert await _scalar(fresh_db, "SELECT count(user_id) FROM forfeit_entries", user=READONLY) == 1
    await _refused(fresh_db, READONLY, "SELECT dispute_reason FROM planned_sessions")
    await _refused(fresh_db, READONLY, "SELECT forfeit_text FROM forfeit_entries")


async def test_ct_jobs_writes_forfeits_but_never_changes_them(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _exec(fresh_db, _forfeit(), user=JOBS)
    assert await _scalar(fresh_db, "SELECT count(*) FROM forfeit_entries", user=JOBS) == 1
    await _refused(fresh_db, JOBS, "UPDATE forfeit_entries SET forfeit_text = 'x'")
    await _refused(fresh_db, JOBS, "DELETE FROM forfeit_entries")
    await _refused(fresh_db, JOBS, "UPDATE planned_sessions SET label = 'x'")


async def test_downgrade_to_0005_drops_the_check_in_and_keeps_the_rows(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _exec(fresh_db, _forfeit())
    await asyncio.to_thread(downgrade, fresh_db.name, "0005")
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == "0005"
    assert await _scalar(fresh_db, "SELECT to_regclass('public.forfeit_entries') IS NULL") is True
    columns = await _scalar(
        fresh_db,
        "SELECT count(*) FROM information_schema.columns WHERE table_schema = 'public' AND "
        "column_name IN ('check_in_mode', 'snap_count', 'started_at', 'closed_at', "
        "'streak_after')",
    )
    assert columns == 0
    await _refused(fresh_db, JOBS, "SELECT forfeit_text FROM pacts")
    # 0005's rows are untouched.
    assert await _scalar(fresh_db, "SELECT count(*) FROM planned_sessions") == 1
    assert await _scalar(fresh_db, "SELECT count(*) FROM pact_weeks") == 1

    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
