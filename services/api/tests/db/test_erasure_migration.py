"""Revision 0010 (W10, wp9-erasure-export-retention): the erasure and export tables, the one-actor
export function, and a reversible downgrade that refuses once an account is erased.

0010 revises 0009 (reports, blocks, legal holds; round 4). A downgrade to ``"0008"`` passes down
through 0010 and then 0009; the round-4 test downgrades to ``"0009"`` alone, where the hold
grants must be gone while ``legal_holds`` still exists (review of round 4, F-M1).
"""

from __future__ import annotations

import asyncio
import json
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from cotraining.adapters.db.roles import API, JOBS, OWNER, READONLY
from tests.db.support import HEAD_REVISION, SUPERUSER, TestDb, downgrade, upgrade
from tests.db.test_planning_migration import AT, USER, _exec, _refused, _scalar

OTHER = uuid.UUID(int=11)
NEW_TABLES = ("erasure_requests", "data_exports")


def _user(user_id: uuid.UUID, name: str) -> tuple[str, dict[str, object]]:
    return (
        "INSERT INTO users (id, email, display_name, timezone, locale, created_at) "
        "VALUES (:id, NULL, :n, 'Europe/Copenhagen', 'da', :at)",
        {"id": user_id, "n": name, "at": AT},
    )


def _event(actor: uuid.UUID, kind: str) -> tuple[str, dict[str, object]]:
    return (
        "INSERT INTO domain_events (pact_id, actor_id, type, payload, occurred_at) "
        "VALUES (NULL, :a, :t, CAST(:p AS jsonb), :at)",
        {"a": actor, "t": kind, "p": json.dumps({"user_id": str(actor)}), "at": AT},
    )


async def _rows(
    db: TestDb, sql: str, params: dict[str, object], user: str
) -> list[tuple[object, ...]]:
    engine = db.engine(user)
    try:
        async with engine.connect() as conn:
            return [tuple(r) for r in (await conn.execute(text(sql), params)).all()]
    finally:
        await engine.dispose()


async def test_upgrade_adds_the_tables_and_function_owned_by_ct_owner(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
    for table in NEW_TABLES:
        owner = await _scalar(
            fresh_db,
            f"SELECT tableowner FROM pg_tables WHERE tablename = '{table}'",  # noqa: S608 - constant names
        )
        assert owner == OWNER, table
    function_owner = await _scalar(
        fresh_db,
        "SELECT pg_get_userbyid(proowner) FROM pg_proc WHERE proname = 'ct_export_events'",
    )
    assert function_owner == OWNER
    for role, allowed in ((API, True), (JOBS, False), (READONLY, False), ("ct_erasure", False)):
        may = await _scalar(
            fresh_db,
            f"SELECT has_function_privilege('{role}', 'ct_export_events(uuid)', 'EXECUTE')",  # noqa: S608 - constant names
        )
        assert may is allowed, role


async def test_ct_api_reads_only_the_given_actors_events_through_the_function(
    fresh_db: TestDb,
) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    await _exec(
        fresh_db,
        _user(USER, "user-synthetic-a"),
        _user(OTHER, "user-synthetic-b"),
        _event(USER, "profile_updated"),
        _event(OTHER, "profile_updated"),
        _event(USER, "device_registered"),
    )
    mine = await _rows(fresh_db, "SELECT type, payload FROM ct_export_events(:u)", {"u": USER}, API)
    assert [r[0] for r in mine] == ["profile_updated", "device_registered"]
    assert all(r[1] == {"user_id": str(USER)} for r in mine)
    # The function is the only way: ct_api still reads no event content directly.
    await _refused(fresh_db, API, "SELECT payload FROM domain_events")
    await _refused(fresh_db, JOBS, "SELECT * FROM ct_export_events(gen_random_uuid())")


async def test_at_most_one_open_request_per_user(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    insert = (
        "INSERT INTO erasure_requests (id, user_id, requested_at, due_at, status) "
        "VALUES (gen_random_uuid(), :u, :at, :at, 'open')"
    )
    await _exec(
        fresh_db, _user(USER, "user-synthetic-a"), (insert, {"u": USER, "at": AT}), user=None
    )
    with pytest.raises(DBAPIError):
        await _exec(fresh_db, (insert, {"u": USER, "at": AT}), user=API)


async def test_downgrade_through_0010_and_0009_restores_0008_and_upgrades_again(
    fresh_db: TestDb,
) -> None:
    # Down two steps: 0010 (erasure and export), then 0009 (reports, blocks, legal holds).
    await asyncio.to_thread(upgrade, fresh_db.name)
    await _exec(fresh_db, _user(USER, "user-synthetic-a"))
    await asyncio.to_thread(downgrade, fresh_db.name, "0008")
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == "0008"
    for table in NEW_TABLES:
        assert await _scalar(fresh_db, f"SELECT to_regclass('public.{table}') IS NULL"), table  # noqa: S608 - constant names
    assert (
        await _scalar(fresh_db, "SELECT count(*) FROM pg_proc WHERE proname = 'ct_export_events'")
        == 0
    )
    columns = await _scalar(
        fresh_db,
        "SELECT count(*) FROM information_schema.columns WHERE table_name = 'users' "
        "AND column_name IN ('erasure_requested_at', 'erased_at')",
    )
    assert columns == 0
    await _refused(fresh_db, JOBS, "DELETE FROM refresh_tokens")
    await _refused(fresh_db, "ct_erasure", "DELETE FROM devices")
    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION


@pytest.mark.parametrize(
    "state",
    [
        "UPDATE users SET erased_at = :at, erasure_requested_at = :at WHERE id = :u",
        "INSERT INTO erasure_requests (id, user_id, requested_at, due_at, status) "
        "VALUES (gen_random_uuid(), :u, :at, :at, 'held')",
    ],
    ids=["erased-user", "held-request"],
)
async def test_the_downgrade_refuses_after_an_erasure_or_with_an_open_request(
    fresh_db: TestDb, state: str
) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    await _exec(fresh_db, _user(USER, "user-synthetic-a"), (state, {"u": USER, "at": AT}))
    with pytest.raises(DBAPIError, match="erased users or open erasure requests exist"):
        await asyncio.to_thread(downgrade, fresh_db.name, "0008")
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION


# --- Rework round 2: checked_at and the completion guard's reads -------------------------------

_PRIVILEGES = (
    ("pacts", "status", "SELECT", True),
    ("pact_members", "left_at", "SELECT", True),
    ("erasure_requests", "checked_at", "UPDATE", True),
    ("pacts", "status", "UPDATE", False),  # the guard only reads: leaving stays ct_api's
    ("pact_members", "left_at", "UPDATE", False),
)


async def test_checked_at_and_the_guard_reads_go_on_the_downgrade_through_0009_to_0008(
    fresh_db: TestDb,
) -> None:
    # The downgrade passes through 0010 and 0009; 0010 is the one that adds and removes these.
    await asyncio.to_thread(upgrade, fresh_db.name)
    column = (
        "SELECT count(*) FROM information_schema.columns "
        "WHERE table_name = 'erasure_requests' AND column_name = 'checked_at'"
    )
    assert await _scalar(fresh_db, column) == 1
    for table, col, privilege, allowed in _PRIVILEGES:
        may = await _scalar(
            fresh_db,
            f"SELECT has_column_privilege('ct_erasure', '{table}', '{col}', '{privilege}')",  # noqa: S608 - constant names
        )
        assert may is allowed, (table, col, privilege)
    await _refused(fresh_db, "ct_erasure", "UPDATE pacts SET status = 'ended'")

    await asyncio.to_thread(downgrade, fresh_db.name, "0008")
    for table, col in (("pacts", "status"), ("pact_members", "left_at")):
        may = await _scalar(
            fresh_db,
            f"SELECT has_column_privilege('ct_erasure', '{table}', '{col}', 'SELECT')",  # noqa: S608 - constant names
        )
        assert may is False, (table, col)
    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, column) == 1


# --- Review of round 4 (F-M1): the downgrade to 0009 removes the legal-hold grants -------------

_HOLD_ROLES = ("ct_erasure", JOBS)
_COLUMN_PRIVILEGES = ("SELECT", "INSERT", "UPDATE", "REFERENCES")


async def _hold_privileges(db: TestDb) -> list[tuple[str, str, str]]:
    """Every (role, column, privilege) ``ct_erasure`` and ``ct_jobs`` hold on ``legal_holds``."""
    columns = await _rows(
        db,
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema = 'public' AND table_name = 'legal_holds' ORDER BY column_name",
        {},
        SUPERUSER,
    )
    assert columns, "legal_holds must exist at this revision"
    held: list[tuple[str, str, str]] = []
    for role in _HOLD_ROLES:
        for (column,) in columns:
            for privilege in _COLUMN_PRIVILEGES:
                may = await _scalar(
                    db,
                    f"SELECT has_column_privilege('{role}', 'legal_holds', '{column}', "  # noqa: S608 - constant names
                    f"'{privilege}')",
                )
                if may:
                    held.append((role, str(column), privilege))
    return held


async def test_the_downgrade_to_0009_revokes_the_legal_hold_grants(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    expected = sorted(
        (role, column, "SELECT")
        for role in _HOLD_ROLES
        for column in ("released_at", "subject_id", "subject_kind")
    )
    assert sorted(await _hold_privileges(fresh_db)) == expected

    await asyncio.to_thread(downgrade, fresh_db.name, "0009")
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == "0009"
    assert await _hold_privileges(fresh_db) == []
    for role in _HOLD_ROLES:
        await _refused(fresh_db, role, "SELECT subject_id FROM legal_holds")

    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
    assert sorted(await _hold_privileges(fresh_db)) == expected
