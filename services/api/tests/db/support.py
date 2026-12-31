"""Helpers for the database tests: URLs, engines, throwaway databases, Alembic, SQLSTATE.

The only credential is the local placeholder ``dev-only-not-a-secret`` (W0 decision 8).
Alembic runs only from sync code or ``asyncio.to_thread``: its ``env.py`` calls
``asyncio.run``, which cannot run inside the test's event loop. Every Alembic call and every
statement that creates, alters, grants or drops a cluster-wide role runs under ``role_lock()`` (or
its async twin ``arole_lock()``), one advisory lock taken in ``ADMIN_DB``, so checkouts that share
the compose Postgres do not race on the roles (W12j).
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import uuid
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass
from pathlib import Path

from alembic.config import Config
from sqlalchemy import URL, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool

from alembic import command
from cotraining.adapters.db.roles import ALL_ROLES, password_env

API_DIR = Path(__file__).resolve().parents[2]
ALEMBIC_INI = API_DIR / "alembic.ini"

PLACEHOLDER = "dev-only-not-a-secret"
SUPERUSER = "cotraining"
HOST = "127.0.0.1"
PORT = int(os.environ.get("COTRAINING_TEST_DB_PORT", "4711"))
ADMIN_DB = "cotraining"
PROBE_TIMEOUT_S = 2.0
UNREACHABLE = (
    f"compose Postgres on {HOST}:{PORT} unreachable "
    "(start it: docker compose -f infra/compose.yaml up -d --wait postgres)"
)
INSUFFICIENT_PRIVILEGE = "42501"

# The head revision every migration test expects: the next revision edits this one line.
HEAD_REVISION = "0015"

# The one advisory-lock key every test process takes in ADMIN_DB before it writes a cluster-wide
# role; advisory locks are per database, so it is never taken in a ct_test_ database (W12j).
ROLE_LOCK_KEY: int = 7_340_321_001
# How long a process waits for the role lock before it fails: a stuck holder errors, not hangs.
ROLE_LOCK_TIMEOUT = "600s"

# The ct_* roles another database or a session still depends on: the downgrade keeps those.
ROLES_USED_ELSEWHERE_SQL = (
    "SELECT r.rolname FROM pg_roles r WHERE r.rolname LIKE 'ct\\_%' AND ("
    "EXISTS (SELECT 1 FROM pg_shdepend d WHERE d.refobjid = r.oid "
    "AND d.refclassid = 'pg_authid'::regclass AND d.dbid <> "
    "(SELECT oid FROM pg_database WHERE datname = current_database())) "
    "OR EXISTS (SELECT 1 FROM pg_stat_activity a WHERE a.usename = r.rolname))"
)

# The role passwords the migration reads: the local placeholder unless the environment sets one.
for _role in ALL_ROLES:
    os.environ.setdefault(password_env(_role), PLACEHOLDER)


def url_for(database: str, user: str = SUPERUSER) -> URL:
    """An asyncpg URL for ``database`` as ``user``; role passwords come from their variables."""
    if user == SUPERUSER:
        credential = os.environ.get("COTRAINING_TEST_DB_PASSWORD", PLACEHOLDER)
    else:
        credential = os.environ[password_env(user)]
    return URL.create(
        "postgresql+asyncpg",
        username=user,
        password=credential,
        host=HOST,
        port=PORT,
        database=database,
    )


def engine_for(database: str, user: str = SUPERUSER) -> AsyncEngine:
    """A pool-free engine: every connection closes when released, so roles can be dropped."""
    return create_async_engine(url_for(database, user), poolclass=NullPool)


def sqlstate(err: DBAPIError) -> str | None:
    """The SQLSTATE of a wrapped asyncpg error, whichever attribute the wrapper exposes."""
    for candidate in (err.orig, getattr(err.orig, "__cause__", None)):
        for attr in ("sqlstate", "pgcode"):
            value = getattr(candidate, attr, None)
            if isinstance(value, str):
                return value
    return None


def alembic_config(database: str) -> Config:
    cfg = Config(str(ALEMBIC_INI))
    cfg.attributes["url"] = url_for(database)
    cfg.attributes["configure_logger"] = False
    return cfg


def upgrade(database: str, rev: str = "head") -> None:
    upgrade_with(alembic_config(database), rev)


def downgrade(database: str, rev: str = "base") -> None:
    downgrade_with(alembic_config(database), rev)


async def _admin(sql: str) -> None:
    engine = create_async_engine(
        url_for(ADMIN_DB), poolclass=NullPool, isolation_level="AUTOCOMMIT"
    )
    try:
        async with engine.connect() as conn:
            await conn.execute(text(sql))
    finally:
        await engine.dispose()


async def _lock_session() -> tuple[AsyncEngine, AsyncConnection]:
    """A session in ADMIN_DB that holds the role lock; release it with ``_unlock_session``."""
    engine = create_async_engine(
        url_for(ADMIN_DB), poolclass=NullPool, isolation_level="AUTOCOMMIT"
    )
    try:
        conn = await engine.connect()
    except BaseException:
        await engine.dispose()
        raise
    try:
        await conn.execute(
            text("SELECT set_config('lock_timeout', :value, false)"),
            {"value": ROLE_LOCK_TIMEOUT},
        )
        await conn.execute(text("SELECT pg_advisory_lock(:key)"), {"key": ROLE_LOCK_KEY})
    except BaseException:
        try:
            await conn.close()
        finally:
            await engine.dispose()
        raise
    return engine, conn


async def _unlock_session(engine: AsyncEngine, conn: AsyncConnection) -> None:
    """Release the role lock; the session closes even when the unlock fails, which also frees it."""
    try:
        await conn.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": ROLE_LOCK_KEY})
    finally:
        try:
            await conn.close()
        finally:
            await engine.dispose()


@contextlib.contextmanager
def role_lock() -> Iterator[None]:
    """Hold the server-wide role lock; call from sync code or a worker thread, never inside a
    running loop; never nest it."""
    loop = asyncio.new_event_loop()
    try:
        engine, conn = loop.run_until_complete(_lock_session())
        try:
            yield
        finally:
            loop.run_until_complete(_unlock_session(engine, conn))
    finally:
        loop.close()


@contextlib.asynccontextmanager
async def arole_lock() -> AsyncIterator[None]:
    """The async twin of ``role_lock()`` for test bodies already on the event loop. Never wrap an
    ``upgrade``/``downgrade`` call in it: that call takes the lock itself and would wait on this
    session until ``lock_timeout``."""
    engine, conn = await _lock_session()
    try:
        yield
    finally:
        await _unlock_session(engine, conn)


def upgrade_with(cfg: Config, rev: str = "head") -> None:
    """``alembic upgrade`` with a ready config, under the role lock."""
    with role_lock():
        command.upgrade(cfg, rev)


def downgrade_with(cfg: Config, rev: str = "base") -> None:
    """``alembic downgrade`` with a ready config, under the role lock."""
    with role_lock():
        command.downgrade(cfg, rev)


async def roles_used_elsewhere(database: str) -> set[str]:
    """The ct_* roles another database or a session still depends on: the downgrade keeps those."""
    engine = engine_for(database)
    try:
        async with engine.connect() as conn:
            rows = (await conn.execute(text(ROLES_USED_ELSEWHERE_SQL))).all()
    finally:
        await engine.dispose()
    return {str(r[0]) for r in rows} & set(ALL_ROLES)


def downgrade_reporting_kept(
    database: str, rev: str = "base", cfg: Config | None = None
) -> set[str]:
    """Read the roles the downgrade must keep and downgrade, under one role-lock acquisition, so
    no other checkout migrates between the read and the downgrade. Returns the kept set."""
    with role_lock():
        kept = asyncio.run(roles_used_elsewhere(database))
        command.downgrade(cfg or alembic_config(database), rev)
    return kept


def create_database() -> str:
    name = f"ct_test_{uuid.uuid4().hex}"
    asyncio.run(_admin(f'CREATE DATABASE "{name}"'))
    return name


def drop_database(name: str) -> None:
    asyncio.run(_admin(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))


async def _probe() -> None:
    engine = engine_for(ADMIN_DB)
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    finally:
        await engine.dispose()


def probe() -> None:
    """Raise when the compose Postgres cannot be reached within the probe timeout."""
    asyncio.run(asyncio.wait_for(_probe(), PROBE_TIMEOUT_S))


@dataclass(frozen=True)
class TestDb:
    """A throwaway database on the compose server."""

    __test__ = False

    name: str

    def engine(self, user: str = SUPERUSER) -> AsyncEngine:
        return engine_for(self.name, user)


async def delete_rescue_rows(engine: AsyncEngine) -> None:
    """Delete every rescue row (revision 0007's recovery path, here on a throwaway database), so
    the module database's downgrade at teardown is not refused (W7c)."""
    async with engine.begin() as conn:
        await conn.execute(text("DELETE FROM planned_sessions WHERE rescue_of IS NOT NULL"))
