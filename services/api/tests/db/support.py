"""Helpers for the database tests: URLs, engines, throwaway databases, Alembic, SQLSTATE.

The only credential is the local placeholder ``dev-only-not-a-secret`` (W0 decision 8).
Alembic runs only from sync code or ``asyncio.to_thread``: its ``env.py`` calls
``asyncio.run``, which cannot run inside the test's event loop.
"""

from __future__ import annotations

import asyncio
import os
import uuid
from dataclasses import dataclass
from pathlib import Path

from alembic.config import Config
from sqlalchemy import URL, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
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
HEAD_REVISION = "0013"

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
    command.upgrade(alembic_config(database), rev)


def downgrade(database: str, rev: str = "base") -> None:
    command.downgrade(alembic_config(database), rev)


async def _admin(sql: str) -> None:
    engine = create_async_engine(
        url_for(ADMIN_DB), poolclass=NullPool, isolation_level="AUTOCOMMIT"
    )
    try:
        async with engine.connect() as conn:
            await conn.execute(text(sql))
    finally:
        await engine.dispose()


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
