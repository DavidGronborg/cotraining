"""The full migration runs as the hosted admin: a LOGIN CREATEROLE CREATEDB non-superuser (F-C1).

The Azure Flexible Server admin is not a superuser. On PostgreSQL 16 a role it creates gives it
ADMIN only (no SET, no INHERIT), and ``ALTER ... OWNER TO ct_owner`` needs SET ROLE on
``ct_owner`` and CREATE on schema ``public`` for ``ct_owner``. Revision 0001 grants the first, and
revisions 0001 to 0006, 0008, 0009, 0010, 0015 and 0016 grant the second, when ``current_user`` is
not a
superuser (W4 hosting round 2 decisions 13 and 14; 0004 is W5's outbox, 0005 W6's planning, 0006
W7's check-in; 0007, W7's rescue, changes no ownership and needs no such grant; 0008 is W7's game
projections; 0009 is W10's reports, blocks and legal holds; 0010 is W10's erasure and export
tables; 0015 is W12a's snap moments; 0016 is W14a's snaps). These tests run
every revision, ``upgrade head`` and ``downgrade base``, logged in as such an admin that owns the
database, and show, on stripped copies of the revisions, that each grant is what makes it pass.

The admin's password is the repository placeholder; the admin is dropped again afterwards. On a
server where the ``ct_*`` roles already exist (another test created them) the admin receives what
a PostgreSQL 16 creator holds, ADMIN without SET or INHERIT, so the controls stay meaningful.
"""

from __future__ import annotations

import asyncio
import random
import shutil
import string
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import URL
from sqlalchemy.exc import DBAPIError

from cotraining.adapters.db.roles import ALL_ROLES, OWNER
from tests.db.support import (
    ALEMBIC_INI,
    API_DIR,
    HEAD_REVISION,
    HOST,
    PLACEHOLDER,
    PORT,
    SUPERUSER,
    TestDb,
    arole_lock,
    downgrade_reporting_kept,
    upgrade_with,
)
from tests.db.test_migration import _error_texts, _rows, _superuser

IDENTITY_TABLES = ("users", "auth_identities", "refresh_tokens", "magic_links", "devices")
PACT_TABLES = ("pacts", "pact_members", "invites")
OUTBOX_TABLES = ("notification_outbox",)
PLANNING_TABLES = ("pact_weeks", "week_plans", "planned_sessions", "reschedule_requests")
CHECKIN_TABLES = ("forfeit_entries",)
STATS_TABLES = ("game_facts", "xp_entries", "badge_awards")
TRUST_TABLES = ("reports", "blocks", "legal_holds")
TRIGGERS = {"domain_events_append_only_row", "domain_events_append_only_truncate"}


def _admin_name() -> str:
    # Plain letters, so the name needs no quoting.
    return "probe_admin_" + "".join(random.choices(string.ascii_lowercase, k=10))  # noqa: S311 - a name, not a secret


def _admin_config(database: str, user: str, script_location: Path | None = None) -> Config:
    """Alembic as ``user``, optionally against a copy of the migration scripts."""
    cfg = Config(str(ALEMBIC_INI))
    cfg.attributes["url"] = URL.create(
        "postgresql+asyncpg",
        username=user,
        password=PLACEHOLDER,
        host=HOST,
        port=PORT,
        database=database,
    )
    cfg.attributes["configure_logger"] = False
    if script_location is not None:
        cfg.set_main_option("script_location", str(script_location))
    return cfg


@asynccontextmanager
async def _database_owner_admin(db: TestDb) -> AsyncIterator[str]:
    """A LOGIN CREATEROLE CREATEDB non-superuser that owns ``db``; dropped on exit."""
    admin = _admin_name()
    # The role list is read and the grants written under one role-lock acquisition (W12j); the
    # body's upgrade takes the lock itself, so the yield stays outside every lock block.
    async with arole_lock():
        existing = await _rows(
            db,
            "SELECT rolname FROM pg_roles WHERE rolname IN ("  # noqa: S608 - fixed role names
            + ", ".join(f"'{role}'" for role in ALL_ROLES)
            + ")",
        )
        await _superuser(
            db,
            f"CREATE ROLE {admin} LOGIN CREATEROLE CREATEDB PASSWORD '{PLACEHOLDER}'",
            f'ALTER DATABASE "{db.name}" OWNER TO {admin}',
            # What a PostgreSQL 16 creator holds on a role it created: ADMIN, no SET, no INHERIT.
            *(
                f"GRANT {row[0]} TO {admin} WITH ADMIN TRUE, SET FALSE, INHERIT FALSE"
                for row in existing
            ),
        )
    try:
        yield admin
    finally:
        async with arole_lock():
            await _superuser(db, f'ALTER DATABASE "{db.name}" OWNER TO {SUPERUSER}')
            await _superuser(db, f"DROP OWNED BY {admin}")
            await _superuser(db, f"DROP ROLE IF EXISTS {admin}")


async def _exists(db: TestDb, relation: str) -> bool:
    rows = await _rows(db, f"SELECT to_regclass('public.{relation}') IS NOT NULL")
    return rows[0][0] is True


async def test_full_upgrade_and_downgrade_run_as_a_non_superuser_database_owner(
    fresh_db: TestDb,
) -> None:
    async with _database_owner_admin(fresh_db) as admin:
        cfg = _admin_config(fresh_db.name, admin)
        await asyncio.to_thread(upgrade_with, cfg, "head")

        assert await _rows(fresh_db, "SELECT version_num FROM alembic_version") == [
            (HEAD_REVISION,)
        ]
        superuser = f"SELECT rolsuper FROM pg_roles WHERE rolname = '{admin}'"  # noqa: S608 - generated letters only
        assert await _rows(fresh_db, superuser) == [(False,)]
        owners = await _rows(fresh_db, "SELECT tablename, tableowner FROM pg_tables")
        for table in (
            "domain_events",
            *IDENTITY_TABLES,
            *PACT_TABLES,
            *OUTBOX_TABLES,
            *PLANNING_TABLES,
            *CHECKIN_TABLES,
            *STATS_TABLES,
            *TRUST_TABLES,
        ):
            assert (table, OWNER) in owners, table
        triggers = await _rows(
            fresh_db,
            "SELECT tgname FROM pg_trigger "
            "WHERE tgrelid = 'public.domain_events'::regclass AND NOT tgisinternal",
        )
        assert {r[0] for r in triggers} == TRIGGERS
        # The CREATE grant was temporary: the end-state schema ACL is the superuser path's.
        assert await _rows(
            fresh_db, f"SELECT has_schema_privilege('{OWNER}', 'public', 'CREATE')"
        ) == [(False,)]

        # A rerun at head changes nothing.
        await asyncio.to_thread(upgrade_with, cfg, "head")
        assert await _rows(fresh_db, "SELECT version_num FROM alembic_version") == [
            (HEAD_REVISION,)
        ]

        # The kept set is read under the same role lock as the downgrade (W12j).
        kept = await asyncio.to_thread(downgrade_reporting_kept, fresh_db.name, "base", cfg)
        for table in (
            "domain_events",
            *IDENTITY_TABLES,
            *PACT_TABLES,
            *OUTBOX_TABLES,
            *PLANNING_TABLES,
            *CHECKIN_TABLES,
            *STATS_TABLES,
            *TRUST_TABLES,
        ):
            assert not await _exists(fresh_db, table), table
        remaining = await _rows(
            fresh_db, "SELECT rolname FROM pg_roles WHERE rolname LIKE 'ct\\_%'"
        )
        assert {str(r[0]) for r in remaining} & set(ALL_ROLES) == kept

    left = await _rows(fresh_db, f"SELECT count(*) FROM pg_roles WHERE rolname = '{admin}'")  # noqa: S608 - generated letters only
    assert left == [(0,)]


# Each case removes one grant line from a copy of the revisions; the upgrade must then fail there.
STRIPPED = [
    pytest.param(
        "0001_domain_events.py",
        "    op.execute(_grant_roles_to_admin_sql())\n",
        "must be able to SET ROLE",
        id="0001-without-role-grants",
    ),
    pytest.param(
        "0001_domain_events.py",
        "    op.execute(_SCHEMA_CREATE_GRANT)\n",
        "permission denied for schema public",
        id="0001-without-schema-create",
    ),
    pytest.param(
        "0002_identity.py",
        "    op.execute(_SCHEMA_CREATE_GRANT)\n",
        "permission denied for schema public",
        id="0002-without-schema-create",
    ),
    pytest.param(
        "0003_pacts.py",
        "    op.execute(_SCHEMA_CREATE_GRANT)\n",
        "permission denied for schema public",
        id="0003-without-schema-create",
    ),
    pytest.param(
        "0004_notification_outbox.py",
        "    op.execute(_SCHEMA_CREATE_GRANT)\n",
        "permission denied for schema public",
        id="0004-without-schema-create",
    ),
    pytest.param(
        "0005_planning.py",
        "    op.execute(_SCHEMA_CREATE_GRANT)\n",
        "permission denied for schema public",
        id="0005-without-schema-create",
    ),
    pytest.param(
        "0006_checkin.py",
        "    op.execute(_SCHEMA_CREATE_GRANT)\n",
        "permission denied for schema public",
        id="0006-without-schema-create",
    ),
    pytest.param(
        "0008_game_projections.py",
        "    op.execute(_SCHEMA_CREATE_GRANT)\n",
        "permission denied for schema public",
        id="0008-without-schema-create",
    ),
    pytest.param(
        "0009_reports_blocks.py",
        "    op.execute(_SCHEMA_CREATE_GRANT)\n",
        "permission denied for schema public",
        id="0009-without-schema-create",
    ),
    pytest.param(
        "0010_erasure_export_retention.py",
        "    op.execute(_SCHEMA_CREATE_GRANT)\n",
        "permission denied for schema public",
        id="0010-without-schema-create",
    ),
    pytest.param(
        "0015_snap_moments.py",
        "    op.execute(_SCHEMA_CREATE_GRANT)\n",
        "permission denied for schema public",
        id="0015-without-schema-create",
    ),
    pytest.param(
        "0016_snaps.py",
        "    op.execute(_SCHEMA_CREATE_GRANT)\n",
        "permission denied for schema public",
        id="0016-without-schema-create",
    ),
]


def _strip(scripts: Path, revision: str, line: str) -> None:
    """Remove ``line`` from the copied revision, refusing a strip that would change nothing."""
    path = scripts / "versions" / revision
    before = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    assert before.count(line) == 1, f"{line!r} occurs {before.count(line)} times in {revision}"
    after = before.replace(line, "")
    assert after != before
    path.write_text(after, encoding="utf-8")


def test_a_strip_of_an_absent_line_is_refused(tmp_path: Path) -> None:
    scripts = tmp_path / "alembic"
    shutil.copytree(API_DIR / "alembic", scripts, ignore=shutil.ignore_patterns("__pycache__"))
    with pytest.raises(AssertionError, match="occurs 0 times"):
        _strip(scripts, "0002_identity.py", "    op.execute(_grant_roles_to_admin_sql())\n")


@pytest.mark.parametrize(("revision", "line", "expected"), STRIPPED)
async def test_upgrade_as_the_admin_fails_without_the_fix(
    fresh_db: TestDb, tmp_path: Path, revision: str, line: str, expected: str
) -> None:
    scripts = tmp_path / "alembic"
    shutil.copytree(API_DIR / "alembic", scripts, ignore=shutil.ignore_patterns("__pycache__"))
    _strip(scripts, revision, line)

    async with _database_owner_admin(fresh_db) as admin:
        cfg = _admin_config(fresh_db.name, admin, script_location=scripts)
        with pytest.raises(DBAPIError) as caught:
            await asyncio.to_thread(upgrade_with, cfg, "head")
        assert expected in _error_texts(caught.value)

    # One transaction wraps every revision: nothing of 0001 to 0009 is left behind.
    assert not await _exists(fresh_db, "alembic_version")
    assert not await _exists(fresh_db, "domain_events")
