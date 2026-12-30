"""Revision 0013 adds ``partner_nudges`` and reverses (W12a, wp7-triggers-nudges; AC-7.4).

The table is owned by ``ct_owner``; its CHECKs keep the kind a code and give only a call-out a
session; one call-out per session; ``ct_api`` reads and inserts and nothing more, ``ct_jobs`` and
``ct_erasure`` get nothing. The downgrade refuses while a row exists (the recovery path is the
revision's docstring) and runs back to 0012 and up again on an empty table. The head is
``HEAD_REVISION``, never a literal.
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import date

import pytest
from sqlalchemy.exc import DBAPIError, IntegrityError

from cotraining.adapters.db.roles import API, ERASURE, JOBS, OWNER, READONLY
from tests.db.support import HEAD_REVISION, TestDb, downgrade, upgrade
from tests.db.test_planning_migration import (
    AT,
    PACT,
    SESSION,
    USER,
    Statement,
    _exec,
    _refused,
    _scalar,
    _seeded,
)

OTHER = uuid.UUID(int=80)
NUDGE = uuid.UUID(int=81)
CALL_OUT = uuid.UUID(int=82)
DAY = date(2026, 12, 26)


def _other_user() -> Statement:
    return (
        "INSERT INTO users (id, email, display_name, timezone, locale, created_at) "
        "VALUES (:id, NULL, 'user-synthetic-b', 'Europe/Copenhagen', 'da', :at)",
        {"id": OTHER, "at": AT},
    )


def _nudge(
    nudge_id: uuid.UUID = NUDGE,
    *,
    kind: str = "nudge",
    session: uuid.UUID | None = None,
    sender: uuid.UUID = USER,
    recipient: uuid.UUID = OTHER,
) -> Statement:
    return (
        "INSERT INTO partner_nudges (id, pact_id, sender_id, recipient_id, kind, session_id, "
        "local_day, created_at) VALUES (:id, :p, :s, :r, :k, :sess, :d, :at)",
        {"id": nudge_id, "p": PACT, "s": sender, "r": recipient, "k": kind, "sess": session,
         "d": DAY, "at": AT},
    )  # fmt: skip


async def _with_users(db: TestDb) -> None:
    await _seeded(db)
    await _exec(db, _other_user())


async def test_upgrade_adds_the_table_owned_by_ct_owner(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
    owner = await _scalar(
        fresh_db, "SELECT tableowner FROM pg_tables WHERE tablename = 'partner_nudges'"
    )
    assert owner == OWNER


async def test_the_checks_keep_kind_a_code_and_a_session_only_on_a_call_out(
    fresh_db: TestDb,
) -> None:
    await _with_users(fresh_db)
    with pytest.raises(IntegrityError, match="ck_partner_nudges_kind"):
        await _exec(fresh_db, _nudge(kind="shout"))
    with pytest.raises(IntegrityError, match="ck_partner_nudges_session"):
        await _exec(fresh_db, _nudge(kind="nudge", session=SESSION))
    with pytest.raises(IntegrityError, match="ck_partner_nudges_session"):
        await _exec(fresh_db, _nudge(kind="call_out", session=None))
    with pytest.raises(IntegrityError, match="ck_partner_nudges_not_self"):
        await _exec(fresh_db, _nudge(recipient=USER))


async def test_one_call_out_per_session(fresh_db: TestDb) -> None:
    await _with_users(fresh_db)
    await _exec(fresh_db, _nudge(CALL_OUT, kind="call_out", session=SESSION))
    with pytest.raises(IntegrityError, match="ux_partner_nudges_call_out"):
        await _exec(fresh_db, _nudge(uuid.UUID(int=83), kind="call_out", session=SESSION))
    # Nudges are not limited by the index: the limit is the command's, per local day.
    await _exec(fresh_db, _nudge(uuid.UUID(int=84)), _nudge(uuid.UUID(int=85)))


async def test_ct_api_reads_and_inserts_and_nothing_more(fresh_db: TestDb) -> None:
    await _with_users(fresh_db)
    await _exec(fresh_db, _nudge(), user=API)
    assert await _scalar(fresh_db, "SELECT count(*) FROM partner_nudges", user=API) == 1
    await _refused(fresh_db, API, "UPDATE partner_nudges SET local_day = local_day")
    await _refused(fresh_db, API, "DELETE FROM partner_nudges")
    assert await _scalar(fresh_db, "SELECT count(*) FROM partner_nudges", user=READONLY) == 1


@pytest.mark.parametrize("role", [JOBS, ERASURE])
async def test_the_tick_and_the_erasure_logins_get_nothing(fresh_db: TestDb, role: str) -> None:
    await _with_users(fresh_db)
    await _refused(fresh_db, role, "SELECT id FROM partner_nudges")
    await _refused(fresh_db, role, "DELETE FROM partner_nudges")


async def test_the_downgrade_refuses_while_a_row_exists(fresh_db: TestDb) -> None:
    await _with_users(fresh_db)
    await _exec(fresh_db, _nudge())
    with pytest.raises(DBAPIError, match="partner nudges exist"):
        await asyncio.to_thread(downgrade, fresh_db.name, "0012")
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION


async def test_the_downgrade_to_0012_and_back_on_an_empty_table(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    await asyncio.to_thread(downgrade, fresh_db.name, "0012")
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == "0012"
    assert await _scalar(fresh_db, "SELECT to_regclass('public.partner_nudges')::text") is None
    # 0013 alone went: revision 0012's column grant to the tick on pacts survives the downgrade
    sql = "SELECT has_column_privilege('ct_jobs', 'pacts', 'status', 'UPDATE')"
    assert await _scalar(fresh_db, sql) is True
    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
