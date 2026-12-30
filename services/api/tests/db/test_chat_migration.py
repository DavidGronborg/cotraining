"""Revision 0014 adds the pair chat's ``timeline_items`` and reverses (W12a, wp4b-pair-chat-api;
AC-4.14). The head is ``HEAD_REVISION``; the downgrade refuses while an item exists."""

from __future__ import annotations

import asyncio
import uuid

import pytest
from alembic.script import ScriptDirectory
from sqlalchemy.exc import DBAPIError, IntegrityError

from cotraining.adapters.db.roles import API, ERASURE, JOBS, OWNER, READONLY
from tests.db.support import HEAD_REVISION, TestDb, alembic_config, downgrade, upgrade
from tests.db.test_planning_migration import AT, PACT, USER, Statement, _exec, _refused, _scalar
from tests.db.test_reports_migration import OTHER, _with_users

OTHER_PACT = uuid.UUID(int=80)
MESSAGE = uuid.UUID(int=81)
REACTION = uuid.UUID(int=82)
FOREIGN_MESSAGE = uuid.UUID(int=83)


def _below_chat() -> str:
    """The revision the pair chat's revision sits on, read from its file: 0013 after round 4, and
    whatever the wave's landing order re-points ``down_revision`` to after it lands."""
    scripts = ScriptDirectory.from_config(alembic_config("unused"))
    (chat,) = [s for s in scripts.walk_revisions() if s.path.endswith("_pair_chat.py")]
    below = chat.down_revision
    assert isinstance(below, str)
    return below


BELOW = _below_chat()


def _message(
    item_id: uuid.UUID = MESSAGE, *, pact: uuid.UUID = PACT, body: str = "text-synthetic"
) -> Statement:
    return (
        "INSERT INTO timeline_items (id, pact_id, actor_id, kind, body, created_at) "
        "VALUES (:id, :p, :u, 'message', :b, :at)",
        {"id": item_id, "p": pact, "u": USER, "b": body, "at": AT},
    )


def _reaction(
    item_id: uuid.UUID = REACTION,
    *,
    ref: uuid.UUID = MESSAGE,
    code: str = "heart",
    actor: uuid.UUID = OTHER,
) -> Statement:
    return (
        "INSERT INTO timeline_items (id, pact_id, actor_id, kind, ref_id, reaction, created_at) "
        "VALUES (:id, :p, :u, 'reaction', :r, :c, :at)",
        {"id": item_id, "p": PACT, "u": actor, "r": ref, "c": code, "at": AT},
    )


def _other_pact() -> Statement:
    return (
        "INSERT INTO pacts (id, status, created_by, created_at, timezone, length_weeks) "
        "VALUES (:id, 'active', :u, :at, 'Europe/Copenhagen', 4)",
        {"id": OTHER_PACT, "u": USER, "at": AT},
    )


async def test_upgrade_adds_the_table_owned_by_ct_owner(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
    owner = await _scalar(
        fresh_db, "SELECT tableowner FROM pg_tables WHERE tablename = 'timeline_items'"
    )
    assert owner == OWNER
    columns = await _scalar(
        fresh_db,
        "SELECT string_agg(column_name, ',' ORDER BY column_name) FROM information_schema.columns "
        "WHERE table_name = 'timeline_items' AND data_type = 'text'",
    )
    assert columns == "body,kind,reaction"  # body is the one free-text column


async def test_the_constraints_hold(fresh_db: TestDb) -> None:
    await _with_users(fresh_db)
    await _exec(fresh_db, _message())
    with pytest.raises(IntegrityError, match="ck_timeline_items_kind"):
        await _exec(
            fresh_db,
            (
                "INSERT INTO timeline_items (id, pact_id, actor_id, kind, body, created_at) "
                "VALUES (:id, :p, :u, 'nudge', 'x', :at)",
                {"id": uuid.UUID(int=90), "p": PACT, "u": USER, "at": AT},
            ),
        )  # nudges after the WP4 gate (D6)
    with pytest.raises(IntegrityError, match="ck_timeline_items_reaction_code"):
        await _exec(fresh_db, _reaction(code="fire"))
    with pytest.raises(IntegrityError, match="ck_timeline_items_shape"):
        await _exec(
            fresh_db,
            (
                "INSERT INTO timeline_items (id, pact_id, actor_id, kind, body, reaction, "
                "created_at) VALUES (:id, :p, :u, 'message', 'x', 'heart', :at)",
                {"id": uuid.UUID(int=91), "p": PACT, "u": USER, "at": AT},
            ),
        )  # a message with a reaction code
    with pytest.raises(IntegrityError, match="ck_timeline_items_shape"):
        await _exec(
            fresh_db,
            (
                "INSERT INTO timeline_items (id, pact_id, actor_id, kind, reaction, created_at) "
                "VALUES (:id, :p, :u, 'reaction', 'heart', :at)",
                {"id": uuid.UUID(int=92), "p": PACT, "u": OTHER, "at": AT},
            ),
        )  # a reaction without its message
    await _exec(fresh_db, _reaction())
    with pytest.raises(IntegrityError, match="ux_timeline_items_reaction"):
        await _exec(fresh_db, _reaction(uuid.UUID(int=93)))
    # Another code, or another member, is its own reaction.
    await _exec(fresh_db, _reaction(uuid.UUID(int=94), code="clap"))
    await _exec(fresh_db, _reaction(uuid.UUID(int=95), actor=USER))
    # A reaction cannot point into another pact (the composite key with pact_id).
    await _exec(fresh_db, _other_pact(), _message(FOREIGN_MESSAGE, pact=OTHER_PACT))
    with pytest.raises(IntegrityError, match="fk_timeline_items_ref"):
        await _exec(fresh_db, _reaction(uuid.UUID(int=96), ref=FOREIGN_MESSAGE))
    # seq is the database's: a caller cannot choose it.
    with pytest.raises(DBAPIError):
        await _exec(
            fresh_db,
            (
                "INSERT INTO timeline_items (id, seq, pact_id, actor_id, kind, body, created_at) "
                "VALUES (:id, 1, :p, :u, 'message', 'x', :at)",
                {"id": uuid.UUID(int=97), "p": PACT, "u": USER, "at": AT},
            ),
        )
    first = await _scalar(fresh_db, f"SELECT seq FROM timeline_items WHERE id = '{MESSAGE}'")  # noqa: S608 - constant id
    second = await _scalar(fresh_db, f"SELECT seq FROM timeline_items WHERE id = '{REACTION}'")  # noqa: S608 - constant id
    assert isinstance(first, int) and isinstance(second, int) and first < second


async def test_the_grants_are_least_privilege(fresh_db: TestDb) -> None:
    await _with_users(fresh_db)
    await _exec(fresh_db, _message(), _reaction(), user=API)
    assert await _scalar(fresh_db, "SELECT count(*) FROM timeline_items", API) == 2
    # ct_api never edits or deletes a message.
    await _refused(fresh_db, API, "UPDATE timeline_items SET body = 'edited'")
    await _refused(fresh_db, API, "DELETE FROM timeline_items")
    # ct_readonly reads everything but the text.
    assert await _scalar(fresh_db, "SELECT count(reaction) FROM timeline_items", READONLY) == 1
    await _refused(fresh_db, READONLY, "SELECT body FROM timeline_items")
    # ct_jobs gets nothing.
    await _refused(fresh_db, JOBS, "SELECT count(*) FROM timeline_items")
    # ct_erasure clears the erased user's message bodies, and nothing else.
    await _exec(
        fresh_db,
        (
            "UPDATE timeline_items SET body = NULL WHERE actor_id = :u AND kind = 'message'",
            {"u": USER},
        ),
        user=ERASURE,
    )
    assert await _scalar(fresh_db, "SELECT count(body) FROM timeline_items") == 0
    await _refused(fresh_db, ERASURE, "SELECT body FROM timeline_items")
    await _refused(fresh_db, ERASURE, "UPDATE timeline_items SET reaction = NULL")
    await _refused(fresh_db, ERASURE, "DELETE FROM timeline_items")


async def test_downgrade_below_0014_and_up_again(fresh_db: TestDb) -> None:
    await _with_users(fresh_db)
    await asyncio.to_thread(downgrade, fresh_db.name, BELOW)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == BELOW
    assert await _scalar(fresh_db, "SELECT to_regclass('public.timeline_items') IS NULL") is True
    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
    assert await _scalar(fresh_db, "SELECT count(*) FROM timeline_items") == 0


async def test_the_downgrade_refuses_while_an_item_exists(fresh_db: TestDb) -> None:
    await _with_users(fresh_db)
    await _exec(fresh_db, _message())
    with pytest.raises(DBAPIError, match="before downgrading 0014"):
        await asyncio.to_thread(downgrade, fresh_db.name, BELOW)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
    assert await _scalar(fresh_db, "SELECT count(*) FROM timeline_items") == 1
