"""Revision 0008 adds the game projections and the amount-ready ledger columns, and reverses.

No table it adds holds a counter for streak, XP total, level, reliability or badges (AC-6.6):
those are computed from the rows when read.
"""

from __future__ import annotations

import asyncio

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

from cotraining.adapters.db.roles import API, JOBS, OWNER, READONLY
from tests.db.support import HEAD_REVISION, TestDb, downgrade, upgrade
from tests.db.test_checkin_migration import _forfeit
from tests.db.test_planning_migration import AT, PACT, USER, _exec, _refused, _scalar, _week

NEW_TABLES = ("game_facts", "xp_entries", "badge_awards")
LEDGER_COLUMNS = ("currency", "amount_minor", "settled_at", "settled_by")
# A mutable counter column for any of AC-6.6's values; ``*_total`` too.
COUNTERS = {"streak", "streak_count", "xp_total", "total_xp", "level", "reliability", "badges"}


async def _seed_0007(db: TestDb) -> None:
    await asyncio.to_thread(upgrade, db.name, "0007")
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
        _forfeit(),
    )


async def test_upgrade_adds_the_tables_owned_by_ct_owner(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
    for table in NEW_TABLES:
        owner = await _scalar(
            fresh_db,
            f"SELECT tableowner FROM pg_tables WHERE tablename = '{table}'",  # noqa: S608 - constant names
        )
        assert owner == OWNER, table


async def test_a_0007_forfeit_reads_no_amount_and_unsettled(fresh_db: TestDb) -> None:
    await _seed_0007(fresh_db)
    await asyncio.to_thread(upgrade, fresh_db.name)
    row = await _scalar(
        fresh_db,
        "SELECT ROW(currency IS NULL, amount_minor IS NULL, settled_at IS NULL, "
        "settled_by IS NULL)::text FROM forfeit_entries",
    )
    assert row == "(t,t,t,t)"


async def test_no_counter_column_exists(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    names = ", ".join(f"'{t}'" for t in NEW_TABLES)
    engine = fresh_db.engine()
    try:
        async with engine.connect() as conn:
            rows = await conn.execute(
                text(
                    "SELECT table_name, column_name FROM information_schema.columns "  # noqa: S608 - constant names
                    f"WHERE table_schema = 'public' AND table_name IN ({names})"
                )
            )
            columns = [(str(t), str(c)) for t, c in rows.all()]
    finally:
        await engine.dispose()
    assert {t for t, _ in columns} == set(NEW_TABLES)
    counters = [(t, c) for t, c in columns if c in COUNTERS or c.endswith("_total")]
    assert counters == []


async def test_the_constraints_hold(fresh_db: TestDb) -> None:
    await _seed_0007(fresh_db)
    await asyncio.to_thread(upgrade, fresh_db.name)
    fact = (
        "INSERT INTO game_facts (seq, kind, pact_id, at) VALUES (1, :k, :p, :at)",
        {"p": PACT, "at": AT},
    )
    for kind, constraint in (
        ("session_snapped", "ck_game_facts_kind"),
        ("session_verified", "ck_game_facts_session_verified"),
        ("session_missed", "ck_game_facts_session_missed"),
        ("week_closed", "ck_game_facts_week_closed"),
        ("pact_completed", "ck_game_facts_pact_completed"),
    ):
        with pytest.raises(IntegrityError, match=constraint):
            await _exec(fresh_db, (fact[0], {**fact[1], "k": kind}))
    with pytest.raises(IntegrityError, match="ck_forfeit_entries_settled"):
        await _exec(fresh_db, ("UPDATE forfeit_entries SET settled_at = :at", {"at": AT}))
    with pytest.raises(IntegrityError, match="ck_badge_awards_owner_kind"):
        await _exec(
            fresh_db,
            (
                "INSERT INTO badge_awards (badge, owner_kind, owner_id, at, seq) "
                "VALUES ('first_rescue', 'team', 'x', :at, 1)",
                {"at": AT},
            ),
        )


async def test_ct_api_settles_but_never_reads_or_writes_the_amount(fresh_db: TestDb) -> None:
    await _seed_0007(fresh_db)
    await asyncio.to_thread(upgrade, fresh_db.name)
    await _exec(
        fresh_db,
        ("UPDATE forfeit_entries SET settled_at = :at, settled_by = :u", {"at": AT, "u": USER}),
        user=API,
    )
    assert await _scalar(fresh_db, "SELECT count(settled_at) FROM forfeit_entries", user=API) == 1
    await _refused(fresh_db, API, "SELECT currency FROM forfeit_entries")
    await _refused(fresh_db, API, "SELECT amount_minor FROM forfeit_entries")
    await _refused(fresh_db, API, "UPDATE forfeit_entries SET amount_minor = 1")
    await _refused(fresh_db, API, "UPDATE forfeit_entries SET currency = 'DKK'")
    await _refused(fresh_db, API, "DELETE FROM forfeit_entries")
    await _refused(fresh_db, API, "DELETE FROM game_facts")
    await _refused(fresh_db, JOBS, "DELETE FROM game_facts")
    await _refused(fresh_db, JOBS, "UPDATE forfeit_entries SET settled_at = now()")
    # ct_jobs, the week close, keeps 0006's columns only and reaches none of 0008's (E6-4).
    readable = "SELECT count(forfeit_text) FROM forfeit_entries"
    assert await _scalar(fresh_db, readable, user=JOBS) == 1
    for column in LEDGER_COLUMNS:
        await _refused(fresh_db, JOBS, f"SELECT {column} FROM forfeit_entries")  # noqa: S608 - constant names
    for table in NEW_TABLES:
        assert await _scalar(fresh_db, f"SELECT count(*) FROM {table}", user=READONLY) == 0  # noqa: S608 - constant names
    await _refused(fresh_db, READONLY, "SELECT forfeit_text FROM forfeit_entries")


async def test_downgrade_to_0007_drops_them_and_keeps_the_rows(fresh_db: TestDb) -> None:
    await _seed_0007(fresh_db)
    await asyncio.to_thread(upgrade, fresh_db.name)
    await asyncio.to_thread(downgrade, fresh_db.name, "0007")
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == "0007"
    for table in NEW_TABLES:
        gone = await _scalar(fresh_db, f"SELECT to_regclass('public.{table}') IS NULL")
        assert gone is True, table
    names = ", ".join(f"'{c}'" for c in LEDGER_COLUMNS)
    columns = await _scalar(
        fresh_db,
        "SELECT count(*) FROM information_schema.columns WHERE table_schema = 'public' AND "  # noqa: S608 - constant names
        f"table_name = 'forfeit_entries' AND column_name IN ({names})",
    )
    assert columns == 0
    assert await _scalar(fresh_db, "SELECT count(*) FROM forfeit_entries") == 1
    # And up again.
    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION


async def test_the_downgrade_refuses_while_an_entry_is_settled(fresh_db: TestDb) -> None:
    await _seed_0007(fresh_db)
    await asyncio.to_thread(upgrade, fresh_db.name)
    await _exec(
        fresh_db,
        ("UPDATE forfeit_entries SET settled_at = :at, settled_by = :u", {"at": AT, "u": USER}),
        user=API,
    )
    with pytest.raises(DBAPIError, match="settled forfeit entries exist"):
        await asyncio.to_thread(downgrade, fresh_db.name, "0007")
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
    assert await _scalar(fresh_db, "SELECT count(settled_at) FROM forfeit_entries") == 1
