"""Revision 0003 creates the pact tables with their constraints and reverses to 0002 cleanly."""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

from cotraining.adapters.db.roles import OWNER, READONLY
from tests.db.support import (
    HEAD_REVISION,
    INSUFFICIENT_PRIVILEGE,
    TestDb,
    downgrade,
    sqlstate,
    upgrade,
)

PACT_TABLES = ("pacts", "pact_members", "invites")
IDENTITY_TABLES = ("users", "auth_identities", "refresh_tokens", "magic_links", "devices")
AT = datetime(2026, 12, 22, 9, 30, tzinfo=UTC)

type Statement = tuple[str, dict[str, object]]


def _u(n: int) -> uuid.UUID:
    return uuid.UUID(int=n)


async def _scalar(db: TestDb, sql: str, user: str | None = None) -> object:
    engine = db.engine() if user is None else db.engine(user)
    try:
        async with engine.connect() as conn:
            return (await conn.execute(text(sql))).scalar()
    finally:
        await engine.dispose()


async def _exists(db: TestDb, table: str) -> bool:
    found = await _scalar(db, f"SELECT to_regclass('public.{table}') IS NOT NULL")
    return found is True


async def _exec(db: TestDb, *statements: Statement) -> None:
    engine = db.engine()
    try:
        async with engine.begin() as conn:
            for sql, params in statements:
                await conn.execute(text(sql), params)
    finally:
        await engine.dispose()


class _Rollback(Exception):
    pass


async def _exec_rolled_back(db: TestDb, *statements: Statement) -> None:
    """Run the statements in one transaction and roll it back: they must all succeed."""
    with pytest.raises(_Rollback):
        engine = db.engine()
        try:
            async with engine.begin() as conn:
                for sql, params in statements:
                    await conn.execute(text(sql), params)
                raise _Rollback
        finally:
            await engine.dispose()


def _user(n: int) -> Statement:
    return (
        "INSERT INTO users (id, email, display_name, timezone, locale, created_at) "
        "VALUES (:id, NULL, NULL, 'Europe/Copenhagen', 'da', :at)",
        {"id": _u(n), "at": AT},
    )


def _pact(
    n: int, user: int, *, status: str = "pending", weeks: int = 4, renewed_from: int = 0
) -> Statement:
    params: dict[str, object] = {
        "id": _u(n),
        "status": status,
        "by": _u(user),
        "at": AT,
        "weeks": weeks,
        "from": _u(renewed_from) if renewed_from else None,
    }
    return (
        "INSERT INTO pacts (id, status, created_by, created_at, timezone, length_weeks, "
        "forfeit_text, renewed_from) VALUES (:id, :status, :by, :at, 'Europe/Copenhagen', "
        ":weeks, NULL, :from)",
        params,
    )


def _member(pact: int, user: int, *, signed: bool = False, target: int | None = None) -> Statement:
    return (
        "INSERT INTO pact_members (pact_id, user_id, joined_at, signed_at, weekly_target) "
        "VALUES (:p, :u, :at, :signed, :target)",
        {
            "p": _u(pact),
            "u": _u(user),
            "at": AT,
            "signed": AT if signed else None,
            "target": target,
        },
    )


def _invite(n: int, pact: int, user: int, digest: bytes = b"\x01" * 32) -> Statement:
    return (
        "INSERT INTO invites (id, pact_id, code_hash, issued_by, issued_at, expires_at) "
        "VALUES (:id, :p, :h, :u, :at, :at)",
        {"id": _u(n), "p": _u(pact), "h": digest, "u": _u(user), "at": AT},
    )


async def test_upgrade_creates_the_pact_tables_owned_by_ct_owner(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    for table in PACT_TABLES:
        assert await _exists(fresh_db, table), table
        owner = await _scalar(
            fresh_db,
            f"SELECT tableowner FROM pg_tables WHERE tablename = '{table}'",  # noqa: S608 - constant names
        )
        assert owner == OWNER
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION


async def test_downgrade_to_0002_keeps_identity_and_events(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    await asyncio.to_thread(downgrade, fresh_db.name, "0002")
    for table in PACT_TABLES:
        assert not await _exists(fresh_db, table), table
    for table in (*IDENTITY_TABLES, "domain_events"):
        assert await _exists(fresh_db, table), table
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == "0002"
    await asyncio.to_thread(upgrade, fresh_db.name)
    for table in PACT_TABLES:
        assert await _exists(fresh_db, table), table


@pytest.mark.parametrize(
    "statements",
    [
        pytest.param([_user(1), _pact(11, 1, status="open")], id="pacts.status"),
        pytest.param([_user(1), _pact(11, 1, weeks=0)], id="pacts.length_weeks positive"),
        pytest.param([_pact(11, 9)], id="pacts.created_by references users"),
        pytest.param(
            [_user(1), _pact(11, 1), _pact(12, 1, renewed_from=11), _pact(13, 1, renewed_from=11)],
            id="pacts.renewed_from unique",
        ),
        pytest.param(
            [_user(1), _pact(11, 1), _member(11, 1), _member(11, 1)],
            id="pact_members (pact_id, user_id) unique",
        ),
        pytest.param([_user(1), _member(11, 1)], id="pact_members.pact_id references pacts"),
        pytest.param(
            [_user(1), _pact(11, 1), _member(11, 1, signed=True)],
            id="pact_members signature has its target",
        ),
        pytest.param(
            [_user(1), _pact(11, 1), _invite(21, 11, 1), _invite(22, 11, 1)],
            id="invites.code_hash unique",
        ),
        pytest.param([_user(1), _invite(21, 11, 1)], id="invites.pact_id references pacts"),
    ],
)
async def test_constraints_refuse(migrated_db: TestDb, statements: list[Statement]) -> None:
    # Positive control: everything before the refused statement succeeds alone.
    await _exec_rolled_back(migrated_db, *statements[:-1])
    with pytest.raises(IntegrityError):
        await _exec(migrated_db, *statements)


async def test_valid_rows_are_accepted(migrated_db: TestDb) -> None:
    await _exec_rolled_back(
        migrated_db,
        _user(1),
        _user(2),
        _pact(11, 1),
        _pact(12, 1, status="active", renewed_from=11),
        _member(11, 1),
        _member(11, 2, signed=True, target=3),
        _invite(21, 11, 1),
    )


@pytest.mark.parametrize(("table", "column"), [("pacts", "forfeit_text"), ("invites", "code_hash")])
async def test_readonly_cannot_read_free_text_or_code_hashes(
    migrated_db: TestDb, table: str, column: str
) -> None:
    with pytest.raises(DBAPIError) as caught:
        await _scalar(migrated_db, f"SELECT {column} FROM {table}", READONLY)  # noqa: S608 - constant names
    assert sqlstate(caught.value) == INSUFFICIENT_PRIVILEGE
    await _scalar(migrated_db, f"SELECT id FROM {table}", READONLY)  # noqa: S608 - constant names
