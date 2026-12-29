"""``SqlLegalHold`` over revision 0009's ``legal_holds``, as the two logins that run it (W10, round
4 of wp9-erasure-export-retention; union review F-C1, F-M1).

The erasure tick asks it as ``ct_erasure``, retention as ``ct_jobs``; revision 0010 grants both
the three columns it reads. A hold on a profile report holds the target user; a hold on a session
report holds the member who owns the session (DECISIONS item 17, V4); the reporter is not held
(V3); a released hold holds nothing; no kind but ``user`` is ever held. Synthetic rows only.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from datetime import timedelta

import pytest

from cotraining.adapters.db.roles import API, ERASURE, JOBS
from cotraining.adapters.legal_hold import SqlLegalHold
from tests.db.support import TestDb
from tests.db.test_planning_migration import AT, PACT, SESSION, USER, Statement, _exec
from tests.db.test_reports_migration import DUE, OTHER, _with_users

PROFILE_REPORT = uuid.UUID(int=81)
SESSION_REPORT = uuid.UUID(int=82)
PROFILE_HOLD = uuid.UUID(int=83)
SESSION_HOLD = uuid.UUID(int=84)
NOBODY = uuid.UUID(int=89)


def _report(report_id: uuid.UUID, reporter: uuid.UUID, kind: str, target: uuid.UUID) -> Statement:
    return (
        "INSERT INTO reports (id, reporter_id, target_kind, target_id, pact_id, reason, "
        "created_at, due_at) VALUES (:id, :u, :k, :t, :p, 'harassment', :at, :due)",
        {"id": report_id, "u": reporter, "k": kind, "t": target, "p": PACT, "at": AT, "due": DUE},
    )


def _hold(hold_id: uuid.UUID, report_id: uuid.UUID, subject: uuid.UUID) -> Statement:
    return (
        "INSERT INTO legal_holds (id, report_id, subject_kind, subject_id, placed_by, placed_at) "
        "VALUES (:id, :r, 'report_target', :s, :by, :at)",
        {"id": hold_id, "r": report_id, "s": subject, "by": USER, "at": AT},
    )


def _release(hold_id: uuid.UUID) -> Statement:
    return (
        "UPDATE legal_holds SET released_at = :at, released_by = :by WHERE id = :id",
        {"at": AT + timedelta(hours=1), "by": USER, "id": hold_id},
    )


@pytest.fixture(params=[ERASURE, JOBS])
async def hold(request: pytest.FixtureRequest, fresh_db: TestDb) -> AsyncIterator[SqlLegalHold]:
    """The adapter as ``ct_erasure`` or ``ct_jobs``, on a database with USER (who owns SESSION)
    and OTHER, and no hold yet."""
    await _with_users(fresh_db)
    engine = fresh_db.engine(request.param)
    try:
        yield SqlLegalHold(engine)
    finally:
        await engine.dispose()


async def test_nothing_is_held_without_a_hold(hold: SqlLegalHold) -> None:
    assert await hold.user_held(USER) is False
    assert await hold.user_held(OTHER) is False
    assert await hold.held_subjects("user", [USER, OTHER]) == frozenset()


async def test_a_profile_hold_holds_the_target_not_the_reporter(
    hold: SqlLegalHold, fresh_db: TestDb
) -> None:
    await _exec(
        fresh_db,
        _report(PROFILE_REPORT, USER, "profile", OTHER),
        _hold(PROFILE_HOLD, PROFILE_REPORT, OTHER),
        user=API,
    )
    assert await hold.user_held(OTHER) is True
    assert await hold.user_held(USER) is False  # the reporter (V3)
    assert await hold.held_subjects("user", [USER, OTHER, NOBODY]) == frozenset({OTHER})
    assert await hold.held_subjects("refresh_token", [OTHER]) == frozenset()
    assert await hold.held_subjects("media_asset", [OTHER]) == frozenset()
    assert await hold.held_subjects("user", []) == frozenset()


async def test_a_session_hold_holds_the_member_who_owns_the_session(
    hold: SqlLegalHold, fresh_db: TestDb
) -> None:
    await _exec(
        fresh_db,
        _report(SESSION_REPORT, OTHER, "session", SESSION),
        _hold(SESSION_HOLD, SESSION_REPORT, SESSION),
        user=API,
    )
    assert await hold.user_held(USER) is True  # V4
    assert await hold.user_held(OTHER) is False
    assert await hold.held_subjects("user", [USER, OTHER]) == frozenset({USER})


async def test_a_released_hold_holds_nothing(hold: SqlLegalHold, fresh_db: TestDb) -> None:
    await _exec(
        fresh_db,
        _report(PROFILE_REPORT, USER, "profile", OTHER),
        _hold(PROFILE_HOLD, PROFILE_REPORT, OTHER),
        _report(SESSION_REPORT, OTHER, "session", SESSION),
        _hold(SESSION_HOLD, SESSION_REPORT, SESSION),
        user=API,
    )
    assert await hold.held_subjects("user", [USER, OTHER]) == frozenset({USER, OTHER})
    await _exec(fresh_db, _release(PROFILE_HOLD), _release(SESSION_HOLD), user=API)
    assert await hold.user_held(OTHER) is False
    assert await hold.user_held(USER) is False
    assert await hold.held_subjects("user", [USER, OTHER]) == frozenset()
