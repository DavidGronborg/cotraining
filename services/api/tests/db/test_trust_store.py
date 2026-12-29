"""``SqlTrustStore`` and ``SqlPlanningStore.live_sessions_of`` on the real database, as ``ct_api``
(W10, wp9-report-block-admin): the twins of the in-memory fakes in ``tests/fakes.py``."""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from dataclasses import replace
from datetime import timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine

from cotraining.adapters.db.roles import API
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.ports import BlockRecord, LegalHoldRecord, ReportRecord
from tests.db.support import TestDb
from tests.db.test_planning_migration import AT, PACT, SESSION, USER, WEEK, _exec
from tests.db.test_reports_migration import OTHER, _with_users


@pytest.fixture
async def api(fresh_db: TestDb) -> AsyncIterator[AsyncEngine]:
    await _with_users(fresh_db)
    engine = fresh_db.engine(API)
    yield engine
    await engine.dispose()


def _report(report_id: int, *, target: uuid.UUID = OTHER, hours: int = 0) -> ReportRecord:
    created = AT + timedelta(hours=hours)
    return ReportRecord(
        id=uuid.UUID(int=report_id),
        reporter_id=USER,
        target_kind="profile",
        target_id=target,
        pact_id=PACT,
        reason="other",
        status="open",
        created_at=created,
        due_at=created + timedelta(hours=24),
    )


async def test_reports_insert_dedupe_queue_and_close(api: AsyncEngine) -> None:
    first, second = _report(80), _report(81, target=USER, hours=1)
    async with SqlUnitOfWork(api) as uow:
        assert await uow.trust.insert_report(first) is True
        assert await uow.trust.insert_report(replace(first, id=uuid.UUID(int=82))) is False
        assert await uow.trust.insert_report(second) is True
        assert await uow.trust.find_open_report(USER, "profile", OTHER, "other") == first
        assert await uow.trust.find_open_report(USER, "profile", OTHER, "unsafe") is None
        assert await uow.trust.report(first.id) == first
        assert await uow.trust.lock_report(second.id) == second
        assert [r.id for r in await uow.trust.queue()] == [first.id, second.id]
        closed = replace(
            second, status="closed", closed_at=AT, closed_by=USER, outcome="action_taken"
        )
        await uow.trust.close_report(closed)
        await uow.commit()
    async with SqlUnitOfWork(api) as uow:
        assert [r.id for r in await uow.trust.queue()] == [first.id, second.id]
        assert await uow.trust.report(second.id) == closed
        assert await uow.trust.find_open_report(USER, "profile", USER, "other") is None
        # A closed report frees its target for a new one.
        assert await uow.trust.insert_report(_report(83, target=USER, hours=2)) is True
        await uow.commit()


async def test_two_open_reports_with_different_reasons_coexist_and_the_same_reason_conflicts(
    api: AsyncEngine,
) -> None:
    # W10 decision 3 (rework round 2, review F-m21): the open-report key includes the reason.
    first = _report(84)
    unsafe = replace(_report(85), reason="unsafe")
    async with SqlUnitOfWork(api) as uow:
        assert await uow.trust.insert_report(first) is True
        assert await uow.trust.insert_report(unsafe) is True
        assert await uow.trust.insert_report(replace(first, id=uuid.UUID(int=86))) is False
        assert await uow.trust.find_open_report(USER, "profile", OTHER, "other") == first
        assert await uow.trust.find_open_report(USER, "profile", OTHER, "unsafe") == unsafe
        assert {r.id for r in await uow.trust.queue()} == {first.id, unsafe.id}
        await uow.commit()


async def test_blocks_either_direction_and_once(api: AsyncEngine) -> None:
    block = BlockRecord(blocker_id=USER, blocked_id=OTHER, pact_id=PACT, created_at=AT)
    async with SqlUnitOfWork(api) as uow:
        assert await uow.trust.blocked_between(USER, OTHER) is False
        assert await uow.trust.insert_block(block) is True
        assert await uow.trust.insert_block(block) is False
        assert await uow.trust.blocked_between(USER, OTHER) is True
        assert await uow.trust.blocked_between(OTHER, USER) is True
        # find_block reads one direction only: the blocker's row on the blocked (review F-M2).
        assert await uow.trust.find_block(USER, OTHER) == block
        assert await uow.trust.find_block(OTHER, USER) is None
        await uow.commit()


async def test_holds_one_active_per_subject_and_a_release_keeps_the_row(api: AsyncEngine) -> None:
    report = _report(84)
    hold = LegalHoldRecord(
        id=uuid.UUID(int=85),
        report_id=report.id,
        subject_kind="report_target",
        subject_id=OTHER,
        placed_by=USER,
        placed_at=AT,
    )
    async with SqlUnitOfWork(api) as uow:
        await uow.trust.insert_report(report)
        assert await uow.trust.insert_hold(hold) is True
        assert await uow.trust.insert_hold(replace(hold, id=uuid.UUID(int=86))) is False
        assert await uow.trust.active_hold("report_target", OTHER) == hold
        assert await uow.trust.active_holds() == [hold]
        released = replace(hold, released_at=AT, released_by=USER)
        await uow.trust.release_hold(released)
        assert await uow.trust.active_hold("report_target", OTHER) is None
        assert await uow.trust.active_holds() == []
        assert await uow.trust.insert_hold(replace(hold, id=uuid.UUID(int=86))) is True
        await uow.commit()


async def test_live_sessions_of_reads_only_live_rows_of_the_pact(
    api: AsyncEngine, fresh_db: TestDb
) -> None:
    async with SqlUnitOfWork(api) as uow:
        assert await uow.planning.live_sessions_of(PACT) == []
    await _exec(
        fresh_db,
        (
            "UPDATE pact_weeks SET status = 'locked', locked_at = :at WHERE id = :w",
            {"at": AT, "w": WEEK},
        ),
        (
            "UPDATE planned_sessions SET status = 'live', started_at = :at, "
            "check_in_mode = 'manual' WHERE id = :id",
            {"at": AT, "id": SESSION},
        ),
    )
    async with SqlUnitOfWork(api) as uow:
        (live,) = await uow.planning.live_sessions_of(PACT)
        assert (live.id, live.status) == (SESSION, "live")
        assert await uow.planning.live_sessions_of(uuid.uuid4()) == []
