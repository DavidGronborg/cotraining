"""Revision 0009 adds reports, blocks and legal holds and widens the missed reason, and reverses
(W10, wp9-report-block-admin; AC-9.1). The downgrade refuses while a row would lose meaning.
Revision 0010 (wp9-erasure-export-retention) follows it: the head is ``HEAD_REVISION``, and 0010
grants ``ct_erasure`` and ``ct_jobs`` the legal-hold check's three columns (round 4, F-M1)."""

from __future__ import annotations

import asyncio
import uuid
from datetime import timedelta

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

TRUST_TABLES = ("reports", "blocks", "legal_holds")
OTHER = uuid.UUID(int=70)
REPORT = uuid.UUID(int=71)
HOLD = uuid.UUID(int=72)
DUE = AT + timedelta(hours=24)


def _other_user() -> Statement:
    return (
        "INSERT INTO users (id, email, display_name, timezone, locale, created_at) "
        "VALUES (:id, NULL, 'user-synthetic-b', 'Europe/Copenhagen', 'da', :at)",
        {"id": OTHER, "at": AT},
    )


def _report(
    report_id: uuid.UUID = REPORT, *, kind: str = "profile", reason: str = "harassment"
) -> Statement:
    return (
        "INSERT INTO reports (id, reporter_id, target_kind, target_id, pact_id, reason, "
        "created_at, due_at) VALUES (:id, :u, :k, :t, :p, :r, :at, :due)",
        {"id": report_id, "u": USER, "k": kind, "t": OTHER, "p": PACT, "r": reason, "at": AT,
         "due": DUE},
    )  # fmt: skip


def _hold(hold_id: uuid.UUID = HOLD) -> Statement:
    return (
        "INSERT INTO legal_holds (id, report_id, subject_kind, subject_id, placed_by, placed_at) "
        "VALUES (:id, :r, 'report_target', :s, :u, :at)",
        {"id": hold_id, "r": REPORT, "s": OTHER, "u": USER, "at": AT},
    )


def _block() -> Statement:
    return (
        "INSERT INTO blocks (blocker_id, blocked_id, pact_id, created_at) VALUES (:a, :b, :p, :at)",
        {"a": USER, "b": OTHER, "p": PACT, "at": AT},
    )


async def _with_users(db: TestDb) -> None:
    await _seeded(db)
    await _exec(db, _other_user())


async def test_upgrade_adds_the_tables_owned_by_ct_owner(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
    for table in TRUST_TABLES:
        owner = await _scalar(
            fresh_db,
            f"SELECT tableowner FROM pg_tables WHERE tablename = '{table}'",  # noqa: S608 - constant names
        )
        assert owner == OWNER, table


async def test_no_free_text_column_exists(fresh_db: TestDb) -> None:
    # THREAT-MODEL T13: every text column of reports is a CHECK-constrained code.
    await asyncio.to_thread(upgrade, fresh_db.name)
    columns = await _scalar(
        fresh_db,
        "SELECT string_agg(column_name, ',' ORDER BY column_name) FROM information_schema.columns "
        "WHERE table_name = 'reports' AND data_type = 'text'",
    )
    assert columns == "outcome,reason,status,target_kind"


async def test_the_constraints_hold(fresh_db: TestDb) -> None:
    await _with_users(fresh_db)
    with pytest.raises(IntegrityError, match="ck_reports_target_kind"):
        await _exec(fresh_db, _report(kind="snap"))  # snaps after the WP4 gate (D6)
    with pytest.raises(IntegrityError, match="ck_reports_reason"):
        await _exec(fresh_db, _report(reason="rude"))
    await _exec(fresh_db, _report())
    with pytest.raises(IntegrityError, match="ux_reports_open_target"):
        await _exec(fresh_db, _report(uuid.UUID(int=73)))
    # Another reason on the same open target is its own report (W10 decision 3, rework round 2).
    await _exec(fresh_db, _report(uuid.UUID(int=74), reason="other"))
    definition = await _scalar(
        fresh_db, "SELECT indexdef FROM pg_indexes WHERE indexname = 'ux_reports_open_target'"
    )
    assert "(reporter_id, target_kind, target_id, reason)" in str(definition)
    with pytest.raises(IntegrityError, match="ck_reports_closed"):
        await _exec(fresh_db, ("UPDATE reports SET status = 'closed'", {}))
    await _exec(
        fresh_db,
        (
            "UPDATE reports SET status = 'closed', closed_at = :at, closed_by = :u, "
            "outcome = 'no_action'",
            {"at": AT, "u": USER},
        ),
    )
    # A closed report frees the target for a new open one.
    await _exec(fresh_db, _report(uuid.UUID(int=73)))
    await _exec(fresh_db, _hold())
    with pytest.raises(IntegrityError, match="ux_legal_holds_active"):
        await _exec(fresh_db, _hold(uuid.UUID(int=74)))
    with pytest.raises(IntegrityError, match="ck_blocks_not_self"):
        await _exec(
            fresh_db,
            (
                "INSERT INTO blocks (blocker_id, blocked_id, pact_id, created_at) "
                "VALUES (:a, :a, :p, :at)",
                {"a": USER, "p": PACT, "at": AT},
            ),
        )
    # pact_ended is a missed reason from 0009 on (EndForPact).
    await _exec(
        fresh_db,
        (
            "UPDATE planned_sessions SET status = 'missed', missed_at = :at, "
            "missed_reason = 'pact_ended' WHERE id = :id",
            {"at": AT, "id": SESSION},
        ),
    )


async def test_the_grants_are_least_privilege(fresh_db: TestDb) -> None:
    await _with_users(fresh_db)
    await _exec(fresh_db, _report(), _block(), _hold(), user=API)
    for table in TRUST_TABLES:
        await _refused(fresh_db, API, f"DELETE FROM {table}")  # noqa: S608 - constant names
        assert await _scalar(fresh_db, f"SELECT count(*) FROM {table}", READONLY) == 1  # noqa: S608 - constant names
    # ct_jobs and ct_erasure: nothing on reports and blocks; on legal_holds exactly the three
    # columns the legal-hold check reads (revision 0010, round 4 of wp9-erasure-export-retention).
    for user in (JOBS, ERASURE):
        for table in ("reports", "blocks"):
            await _refused(fresh_db, user, f"SELECT count(*) FROM {table}")  # noqa: S608 - constant names
        assert (
            await _scalar(
                fresh_db,
                "SELECT count(*) FROM (SELECT subject_id, subject_kind, released_at "
                "FROM legal_holds) h",
                user,
            )
            == 1
        )
        await _refused(fresh_db, user, "SELECT placed_by FROM legal_holds")
        await _refused(fresh_db, user, "UPDATE legal_holds SET released_at = now()")
        await _refused(fresh_db, user, "DELETE FROM legal_holds")
    await _refused(fresh_db, API, "UPDATE reports SET reason = 'other'")
    await _refused(fresh_db, API, "UPDATE legal_holds SET subject_id = report_id")
    await _refused(fresh_db, API, "UPDATE blocks SET created_at = now()")


async def test_downgrade_to_0008_and_up_again(fresh_db: TestDb) -> None:
    await _with_users(fresh_db)
    await asyncio.to_thread(downgrade, fresh_db.name, "0008")
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == "0008"
    for table in TRUST_TABLES:
        assert await _scalar(fresh_db, f"SELECT to_regclass('public.{table}') IS NULL") is True
    # 0006's CHECK is back: pact_ended is refused again.
    with pytest.raises(IntegrityError, match="ck_planned_sessions_missed_reason"):
        await _exec(
            fresh_db,
            (
                "UPDATE planned_sessions SET status = 'missed', missed_at = :at, "
                "missed_reason = 'pact_ended'",
                {"at": AT},
            ),
        )
    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
    assert await _scalar(fresh_db, "SELECT count(*) FROM planned_sessions") == 1


@pytest.mark.parametrize("seed", ["report", "block", "pact_ended"])
async def test_the_downgrade_refuses_while_a_row_would_lose_meaning(
    fresh_db: TestDb, seed: str
) -> None:
    await _with_users(fresh_db)
    statements: dict[str, Statement] = {
        "report": _report(),
        "block": _block(),
        "pact_ended": (
            "UPDATE planned_sessions SET status = 'missed', missed_at = :at, "
            "missed_reason = 'pact_ended'",
            {"at": AT},
        ),
    }
    await _exec(fresh_db, statements[seed])
    with pytest.raises(DBAPIError, match="before downgrading 0009"):
        await asyncio.to_thread(downgrade, fresh_db.name, "0008")
    # One transaction wraps every revision: the refusal in 0009 rolls back 0010's downgrade too.
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
