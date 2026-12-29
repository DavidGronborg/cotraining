"""Revision 0001 creates domain_events, its trigger and the ct_* roles, and reverses cleanly.

The head is revision 0004 (the outbox, ``tests/db/test_outbox_migration.py``; 0003 is the pact
tables, ``tests/db/test_pact_migration.py``; 0002 is the identity tables,
``tests/db/test_identity_migration.py``); the round trip below runs all four.
"""

from __future__ import annotations

import asyncio
import importlib.util
import random
import string
from types import ModuleType

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from cotraining.adapters.db.roles import ALL_ROLES, OWNER, password_env
from tests.db.support import API_DIR, HEAD_REVISION, PLACEHOLDER, TestDb, downgrade, upgrade

REVISION_0001 = API_DIR / "alembic" / "versions" / "0001_domain_events.py"

EXPECTED_COLUMNS = {
    ("seq", "bigint", "NO"),
    ("pact_id", "uuid", "YES"),
    ("actor_id", "uuid", "YES"),
    ("type", "text", "NO"),
    ("payload", "jsonb", "NO"),
    ("occurred_at", "timestamp with time zone", "NO"),
}
IDENTITY_TABLES = ("users", "auth_identities", "refresh_tokens", "magic_links", "devices")
PACT_TABLES = ("pacts", "pact_members", "invites")
TRIGGERS = {"domain_events_append_only_row", "domain_events_append_only_truncate"}


async def _scalar(db: TestDb, sql: str) -> object:
    engine = db.engine()
    try:
        async with engine.connect() as conn:
            return (await conn.execute(text(sql))).scalar()
    finally:
        await engine.dispose()


async def _rows(db: TestDb, sql: str) -> list[tuple[object, ...]]:
    engine = db.engine()
    try:
        async with engine.connect() as conn:
            return [tuple(r) for r in (await conn.execute(text(sql))).all()]
    finally:
        await engine.dispose()


async def _table_exists(db: TestDb) -> bool:
    return await _scalar(db, "SELECT to_regclass('public.domain_events') IS NOT NULL") is True


async def test_upgrade_creates_table_trigger_and_roles(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)

    columns = await _rows(
        fresh_db,
        "SELECT column_name, data_type, is_nullable FROM information_schema.columns "
        "WHERE table_schema = 'public' AND table_name = 'domain_events'",
    )
    assert set(columns) == EXPECTED_COLUMNS
    identity = await _scalar(
        fresh_db,
        "SELECT identity_generation FROM information_schema.columns "
        "WHERE table_name = 'domain_events' AND column_name = 'seq'",
    )
    assert identity == "ALWAYS"
    index = await _scalar(
        fresh_db,
        "SELECT indexdef FROM pg_indexes WHERE indexname = 'ix_domain_events_pact_id_seq'",
    )
    assert isinstance(index, str) and "(pact_id, seq)" in index
    triggers = await _rows(
        fresh_db,
        "SELECT tgname FROM pg_trigger "
        "WHERE tgrelid = 'public.domain_events'::regclass AND NOT tgisinternal",
    )
    assert {r[0] for r in triggers} == TRIGGERS
    owner = await _scalar(
        fresh_db, "SELECT tableowner FROM pg_tables WHERE tablename = 'domain_events'"
    )
    assert owner == OWNER
    roles = await _rows(
        fresh_db, "SELECT rolname, rolcanlogin FROM pg_roles WHERE rolname LIKE 'ct\\_%'"
    )
    assert {name for name, login in roles if login} >= set(ALL_ROLES)
    superusers = await _rows(
        fresh_db,
        "SELECT rolname FROM pg_roles WHERE rolname LIKE 'ct\\_%' "
        "AND (rolsuper OR rolcreaterole OR rolcreatedb OR rolbypassrls)",
    )
    assert superusers == []


async def test_downgrade_then_upgrade_round_trips(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    await asyncio.to_thread(downgrade, fresh_db.name)

    assert not await _table_exists(fresh_db)
    function = await _scalar(
        fresh_db, "SELECT count(*) FROM pg_proc WHERE proname = 'domain_events_append_only'"
    )
    assert function == 0
    version_rows = await _scalar(fresh_db, "SELECT count(*) FROM alembic_version")
    assert version_rows == 0

    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _table_exists(fresh_db)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
    for table in (*IDENTITY_TABLES, *PACT_TABLES):
        exists = await _scalar(fresh_db, f"SELECT to_regclass('public.{table}') IS NOT NULL")
        assert exists is True, table


async def _roles_used_elsewhere(db: TestDb) -> set[str]:
    """The ct_* roles another database or a session still depends on: the downgrade keeps those."""
    rows = await _rows(
        db,
        "SELECT r.rolname FROM pg_roles r WHERE r.rolname LIKE 'ct\\_%' AND ("
        "EXISTS (SELECT 1 FROM pg_shdepend d WHERE d.refobjid = r.oid "
        "AND d.refclassid = 'pg_authid'::regclass AND d.dbid <> "
        "(SELECT oid FROM pg_database WHERE datname = current_database())) "
        "OR EXISTS (SELECT 1 FROM pg_stat_activity a WHERE a.usename = r.rolname))",
    )
    return {str(r[0]) for r in rows} & set(ALL_ROLES)


async def test_downgrade_drops_the_roles_nothing_else_uses(fresh_db: TestDb) -> None:
    # Runs before this module's migrated_db exists (module scope), so on a server no other run
    # uses, nothing depends on the roles and the downgrade must drop all five.
    await asyncio.to_thread(upgrade, fresh_db.name)
    kept = await _roles_used_elsewhere(fresh_db)
    await asyncio.to_thread(downgrade, fresh_db.name)

    remaining = await _rows(fresh_db, "SELECT rolname FROM pg_roles WHERE rolname LIKE 'ct\\_%'")
    assert {str(r[0]) for r in remaining} & set(ALL_ROLES) == kept


async def test_upgrade_is_idempotent_on_existing_roles(
    migrated_db: TestDb, fresh_db: TestDb
) -> None:
    # migrated_db already created every role on this server; a second database still upgrades.
    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _table_exists(fresh_db)
    await asyncio.to_thread(downgrade, fresh_db.name)
    # The roles stay while migrated_db still depends on them (conditional drop).
    remaining = await _rows(fresh_db, "SELECT rolname FROM pg_roles WHERE rolname LIKE 'ct\\_%'")
    assert {r[0] for r in remaining} >= set(ALL_ROLES)


async def test_migration_without_role_password_fails(
    fresh_db: TestDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    missing = password_env("ct_api")
    monkeypatch.delenv(missing)

    with pytest.raises(RuntimeError, match=missing):
        await asyncio.to_thread(upgrade, fresh_db.name)

    assert not await _table_exists(fresh_db)


def _revision_0001() -> ModuleType:
    spec = importlib.util.spec_from_file_location("revision_0001", REVISION_0001)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _probe_role() -> str:
    # Plain letters: the revision accepts only [a-z_] identifiers.
    return "probe_role_" + "".join(random.choices(string.ascii_lowercase, k=10))  # noqa: S311 - a name, not a secret


async def _superuser(db: TestDb, *statements: str) -> None:
    engine = db.engine()
    try:
        async with engine.begin() as conn:
            for statement in statements:
                await conn.execute(text(statement))
    finally:
        await engine.dispose()


async def _attributes(db: TestDb, role: str) -> tuple[object, ...]:
    rows = await _rows(
        db,
        "SELECT rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, rolbypassrls "  # noqa: S608 - generated letters only
        f"FROM pg_roles WHERE rolname = '{role}'",
    )
    assert len(rows) == 1
    return rows[0]


async def _as(db: TestDb, role: str, *statements: str, password: str | None = None) -> None:
    """Run ``statements`` in one transaction as ``role`` (SET LOCAL ROLE from the superuser)."""
    engine = db.engine()
    try:
        async with engine.begin() as conn:
            if password is not None:
                await conn.execute(
                    text("SELECT set_config('cotraining.role_pw', :value, true)"),
                    {"value": password},
                )
            await conn.execute(text(f"SET LOCAL ROLE {role}"))
            for statement in statements:
                await conn.execute(text(statement))
    finally:
        await engine.dispose()


async def _drop_roles(db: TestDb, *roles: str) -> None:
    await _superuser(db, *(f"DROP ROLE IF EXISTS {role}" for role in roles))


async def test_role_setup_runs_as_a_non_superuser_admin(fresh_db: TestDb) -> None:
    # A hosted admin (Azure Flexible Server) has CREATEROLE but is not a superuser.
    revision = _revision_0001()
    admin, target = _probe_role(), _probe_role()
    await _superuser(fresh_db, f"CREATE ROLE {admin} NOLOGIN CREATEROLE")
    try:
        await _as(
            fresh_db,
            admin,
            revision._ensure_role_sql(target),
            revision._set_password_sql(target),
            password=PLACEHOLDER,
        )
        assert await _attributes(fresh_db, target) == (True, False, False, False, False)
    finally:
        await _drop_roles(fresh_db, target, admin)


async def test_role_setup_strips_wider_attributes(fresh_db: TestDb) -> None:
    revision = _revision_0001()
    target = _probe_role()
    await _superuser(fresh_db, f"CREATE ROLE {target} NOLOGIN CREATEDB CREATEROLE BYPASSRLS")
    try:
        await _superuser(fresh_db, revision._ensure_role_sql(target))
        assert await _attributes(fresh_db, target) == (True, False, False, False, False)
    finally:
        await _drop_roles(fresh_db, target)


async def test_role_setup_refuses_a_role_it_cannot_narrow(fresh_db: TestDb) -> None:
    revision = _revision_0001()
    admin, target = _probe_role(), _probe_role()
    await _superuser(
        fresh_db, f"CREATE ROLE {admin} NOLOGIN CREATEROLE", f"CREATE ROLE {target} LOGIN CREATEDB"
    )
    try:
        with pytest.raises(DBAPIError):
            await _as(fresh_db, admin, revision._ensure_role_sql(target))
        assert await _attributes(fresh_db, target) == (True, False, True, False, False)
    finally:
        await _drop_roles(fresh_db, target, admin)


def _error_texts(err: DBAPIError) -> str:
    """Everything a failed statement reports: message, detail, hint, context, as one string."""
    parts = [str(err)]
    for candidate in (err.orig, getattr(err.orig, "__cause__", None)):
        as_dict = getattr(candidate, "as_dict", None)
        if callable(as_dict):
            parts.extend(str(value) for value in as_dict().values())
    return "\n".join(parts)


async def test_failed_password_change_does_not_report_the_value(fresh_db: TestDb) -> None:
    revision = _revision_0001()
    weak, target = _probe_role(), _probe_role()
    synthetic = "synthetic-" + "".join(random.choices(string.ascii_lowercase, k=12))  # noqa: S311 - synthetic test value
    await _superuser(fresh_db, f"CREATE ROLE {weak} NOLOGIN", f"CREATE ROLE {target} NOLOGIN")
    try:
        with pytest.raises(DBAPIError) as caught:
            await _as(fresh_db, weak, revision._set_password_sql(target), password=synthetic)
        reported = _error_texts(caught.value)
        assert target in reported
        assert synthetic not in reported
    finally:
        await _drop_roles(fresh_db, target, weak)
