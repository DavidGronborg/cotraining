"""Least privilege (ARCHITECTURE 5): each ct_* role holds exactly the declared grant matrix.

``test_role_without_insert_cannot_write`` is the negative control "a role without the grant
cannot write". ``test_grant_matrix_matches_database`` fails when a later migration adds a table
without declaring its grants in ``cotraining.adapters.db.grants``, and when the matrix is edited
without a revision that grants the change: revisions write their grants as literals (W2 decision 8).
"""

from __future__ import annotations

import json
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from cotraining.adapters.db.grants import GRANTS
from cotraining.adapters.db.roles import ALL_ROLES, API, ERASURE, JOBS, OWNER, READONLY
from tests.db.support import INSUFFICIENT_PRIVILEGE, TestDb, sqlstate

INSERT = (
    "INSERT INTO domain_events (pact_id, actor_id, type, payload, occurred_at) "
    "VALUES (:p, NULL, 'test_event_recorded', CAST(:payload AS jsonb), "
    "'2026-12-21T09:30:00Z') RETURNING seq"
)
PARAMS = {"p": uuid.UUID(int=21), "payload": json.dumps({"pact_ref": "pact-demo-1"})}


async def _run(db: TestDb, user: str, sql: str, params: dict[str, object] | None = None) -> object:
    engine = db.engine(user)
    try:
        async with engine.begin() as conn:
            return (await conn.execute(text(sql), params or {})).all()
    finally:
        await engine.dispose()


async def _refused(
    db: TestDb, user: str, sql: str, params: dict[str, object] | None = None
) -> None:
    with pytest.raises(DBAPIError) as caught:
        await _run(db, user, sql, params)
    assert sqlstate(caught.value) == INSUFFICIENT_PRIVILEGE, caught.value


@pytest.mark.parametrize("user", [READONLY])
async def test_role_without_insert_cannot_write(migrated_db: TestDb, user: str) -> None:
    await _refused(migrated_db, user, INSERT, PARAMS)


# ct_erasure inserts since revision 0010: the completion step writes its one event, user_erased.
@pytest.mark.parametrize("user", [API, JOBS, ERASURE])
async def test_api_and_jobs_insert_returning_seq(migrated_db: TestDb, user: str) -> None:
    rows = await _run(migrated_db, user, INSERT, PARAMS)
    assert isinstance(rows, list) and len(rows) == 1
    assert isinstance(rows[0][0], int)


@pytest.mark.parametrize("user", [API, JOBS])
async def test_api_and_jobs_cannot_choose_seq(migrated_db: TestDb, user: str) -> None:
    # INSERT is granted on the five content columns only, so OVERRIDING SYSTEM VALUE is refused.
    await _refused(
        migrated_db,
        user,
        "INSERT INTO domain_events (seq, pact_id, actor_id, type, payload, occurred_at) "
        "OVERRIDING SYSTEM VALUE VALUES (999999, :p, NULL, 'test_event_recorded', "
        "CAST(:payload AS jsonb), '2026-12-21T09:30:00Z') RETURNING seq",
        PARAMS,
    )


@pytest.mark.parametrize("user", [API, JOBS])
@pytest.mark.parametrize("column", ["type", "payload", "actor_id", "pact_id", "occurred_at"])
async def test_api_and_jobs_cannot_read_event_content(
    migrated_db: TestDb, user: str, column: str
) -> None:
    await _refused(migrated_db, user, f"SELECT {column} FROM domain_events")  # noqa: S608 - constant column names
    rows = await _run(migrated_db, user, "SELECT seq FROM domain_events")
    assert isinstance(rows, list)


async def test_readonly_can_read(migrated_db: TestDb) -> None:
    rows = await _run(migrated_db, READONLY, "SELECT * FROM domain_events")
    assert isinstance(rows, list)


@pytest.mark.parametrize("user", [API, JOBS, ERASURE, READONLY])
async def test_app_roles_cannot_create_objects(migrated_db: TestDb, user: str) -> None:
    await _refused(migrated_db, user, "CREATE TABLE public.ct_probe (x int)")


async def _acl(db: TestDb) -> tuple[set[tuple[str, str, str]], set[tuple[str, str, str, str]]]:
    """Table and column privileges held by ct_* roles and PUBLIC, from the catalogs."""
    engine = db.engine()
    try:
        async with engine.connect() as conn:
            tables = await conn.execute(
                text(
                    "SELECT c.relname, CASE WHEN a.grantee = 0 THEN 'PUBLIC' "
                    "ELSE a.grantee::regrole::text END, a.privilege_type "
                    "FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                    "CROSS JOIN LATERAL aclexplode(c.relacl) a "
                    "WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p', 'v', 'm', 'S')"
                )
            )
            columns = await conn.execute(
                text(
                    "SELECT c.relname, CASE WHEN a.grantee = 0 THEN 'PUBLIC' "
                    "ELSE a.grantee::regrole::text END, att.attname, a.privilege_type "
                    "FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                    "JOIN pg_attribute att ON att.attrelid = c.oid "
                    "CROSS JOIN LATERAL aclexplode(att.attacl) a "
                    "WHERE n.nspname = 'public' AND att.attnum > 0 AND NOT att.attisdropped"
                )
            )
            table_set = {(str(t), str(g), str(p)) for t, g, p in tables.all()}
            column_set = {(str(t), str(g), str(col), str(p)) for t, g, col, p in columns.all()}
    finally:
        await engine.dispose()
    watched = set(ALL_ROLES) - {OWNER} | {"PUBLIC"}
    return (
        {row for row in table_set if row[1] in watched},
        {row for row in column_set if row[1] in watched},
    )


async def test_grant_matrix_matches_database(migrated_db: TestDb) -> None:
    engine = migrated_db.engine()
    try:
        async with engine.connect() as conn:
            names = await conn.execute(
                text(
                    "SELECT tablename FROM pg_tables "
                    "WHERE schemaname = 'public' AND tablename <> 'alembic_version'"
                )
            )
            tables = {str(r[0]) for r in names.all()}
    finally:
        await engine.dispose()
    undeclared = tables - set(GRANTS)
    assert not undeclared, f"tables without a grant matrix entry: {sorted(undeclared)}"

    expected_tables = {
        (table, role, privilege)
        for table, roles in GRANTS.items()
        for role, grant in roles.items()
        for privilege in grant.table_privileges
    }
    expected_columns = {
        (table, role, column, privilege)
        for table, roles in GRANTS.items()
        for role, grant in roles.items()
        for privilege, columns in grant.column_privileges.items()
        for column in columns
    }
    actual_tables, actual_columns = await _acl(migrated_db)
    assert actual_tables == expected_tables
    assert actual_columns == expected_columns


# The legal-hold check (revision 0010, round 4 of wp9-erasure-export-retention, union F-M1):
# ct_erasure and ct_jobs read three columns of legal_holds and nothing of reports or blocks.
HOLD_COLUMNS = ("released_at", "subject_id", "subject_kind")


@pytest.mark.parametrize("user", [JOBS, ERASURE])
async def test_erasure_and_jobs_read_only_the_hold_check_columns(
    migrated_db: TestDb, user: str
) -> None:
    rows = await _run(migrated_db, user, f"SELECT {', '.join(HOLD_COLUMNS)} FROM legal_holds")  # noqa: S608 - constant column names
    assert isinstance(rows, list)
    assert GRANTS["legal_holds"][user].column_privileges == {"SELECT": frozenset(HOLD_COLUMNS)}
    assert not GRANTS["legal_holds"][user].table_privileges
    for table in ("reports", "blocks"):
        assert user not in GRANTS[table]
        await _refused(migrated_db, user, f"SELECT count(*) FROM {table}")  # noqa: S608 - constant table names
    await _refused(migrated_db, user, "SELECT placed_by FROM legal_holds")
