"""Revision 0012 grants ``ct_jobs`` the pact completion's columns, and reverses (W12a)."""

from __future__ import annotations

import asyncio

from cotraining.adapters.db.roles import JOBS
from tests.db.support import HEAD_REVISION, TestDb, downgrade, upgrade
from tests.db.test_planning_migration import _scalar

# The privileges revision 0012 adds; 0005 and 0006 already grant the rest of ct_jobs' pact reads.
PACT_SELECT = (
    "activated_at",
    "created_at",
    "created_by",
    "length_weeks",
    "pause_requested_by",
    "paused_until",
    "renewed_at",
    "renewed_from",
)
PACT_UPDATE = (
    "activated_at",
    "ends_at",
    "pause_requested_by",
    "paused_until",
    "renewed_at",
    "starts_on",
    "status",
)
MEMBER_SELECT = ("joined_at", "signed_at")
# 0012's parent, the landed head before it (0011 is unused); a downgrade lands here.
BEFORE = "0010"


def _privileges() -> list[tuple[str, str, str]]:
    return (
        [("pacts", c, "SELECT") for c in PACT_SELECT]
        + [("pacts", c, "UPDATE") for c in PACT_UPDATE]
        + [("pact_members", c, "SELECT") for c in MEMBER_SELECT]
    )


async def _has(db: TestDb, table: str, column: str, privilege: str) -> object:
    return await _scalar(
        db, f"SELECT has_column_privilege('{JOBS}', '{table}', '{column}', '{privilege}')"
    )


async def test_head_is_the_completion_grants(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION


async def test_jobs_holds_the_completion_privileges_at_head(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    for table, column, privilege in _privileges():
        assert await _has(fresh_db, table, column, privilege) is True, (table, column, privilege)


async def test_downgrade_revokes_them_and_keeps_the_planning_grants(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    await asyncio.to_thread(downgrade, fresh_db.name, BEFORE)
    for table, column, privilege in _privileges():
        assert await _has(fresh_db, table, column, privilege) is False, (table, column, privilege)
    # 0005's and 0006's grants survive the downgrade.
    for table, column in (
        ("pacts", "status"),
        ("pacts", "ends_at"),
        ("pacts", "forfeit_text"),
        ("pact_members", "weekly_target"),
    ):
        assert await _has(fresh_db, table, column, "SELECT") is True, (table, column)

    await asyncio.to_thread(upgrade, fresh_db.name)
    for table, column, privilege in _privileges():
        assert await _has(fresh_db, table, column, privilege) is True, (table, column, privilege)
