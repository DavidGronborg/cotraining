"""``TrustLegalHold``, the in-memory ``LegalHold``, against the cases ``SqlLegalHold`` passes in
``tests/db/test_legal_hold_store.py`` (review of round 4, F-m2): the same rule on both sides, so a
drift in the fake fails here. Synthetic ids only.
"""

from __future__ import annotations

import dataclasses
import uuid
from datetime import UTC, date, datetime, timedelta

from cotraining.app.ports import HOLD_USER, LegalHoldRecord, PlannedSessionRecord
from tests.fakes import (
    InMemoryIdentityStore,
    InMemoryPactStore,
    InMemoryPlanningStore,
    InMemoryTrustStore,
    TrustLegalHold,
)

AT = datetime(2026, 12, 28, 9, 0, tzinfo=UTC)
USER = uuid.UUID(int=1)  # owns SESSION
OTHER = uuid.UUID(int=2)
NOBODY = uuid.UUID(int=89)
SESSION = uuid.UUID(int=31)
PROFILE_HOLD = uuid.UUID(int=83)
SESSION_HOLD = uuid.UUID(int=84)


def _world() -> tuple[InMemoryTrustStore, InMemoryPlanningStore, TrustLegalHold]:
    trust = InMemoryTrustStore()
    planning = InMemoryPlanningStore(InMemoryPactStore(), InMemoryIdentityStore())
    planning.tables.sessions[SESSION] = PlannedSessionRecord(
        id=SESSION,
        pact_week_id=uuid.UUID(int=21),
        user_id=USER,
        scheduled_day=date(2026, 12, 28),
        slot_start_at=AT,
        label="synthetic session",
        tags=(),
        status="planned",
        created_at=AT,
    )
    return trust, planning, TrustLegalHold(trust, planning)


def _hold(
    trust: InMemoryTrustStore, hold_id: uuid.UUID, subject: uuid.UUID, kind: str = "report_target"
) -> LegalHoldRecord:
    record = LegalHoldRecord(
        id=hold_id,
        report_id=uuid.UUID(int=hold_id.int + 100),
        subject_kind=kind,
        subject_id=subject,
        placed_by=USER,
        placed_at=AT,
    )
    trust.tables.holds[hold_id] = record
    return record


def _release(trust: InMemoryTrustStore, record: LegalHoldRecord) -> None:
    trust.tables.holds[record.id] = dataclasses.replace(
        record, released_at=AT + timedelta(hours=1), released_by=USER
    )


async def test_nothing_is_held_without_a_hold() -> None:
    _, _, hold = _world()
    assert await hold.user_held(USER) is False
    assert await hold.user_held(OTHER) is False
    assert await hold.held_subjects(HOLD_USER, [USER, OTHER]) == frozenset()


async def test_a_profile_hold_holds_the_target_not_the_reporter() -> None:
    trust, _, hold = _world()
    _hold(trust, PROFILE_HOLD, OTHER)
    assert await hold.user_held(OTHER) is True
    assert await hold.user_held(USER) is False  # the reporter (V3)
    assert await hold.held_subjects(HOLD_USER, [USER, OTHER, NOBODY]) == frozenset({OTHER})
    assert await hold.held_subjects("refresh_token", [OTHER]) == frozenset()
    assert await hold.held_subjects("media_asset", [OTHER]) == frozenset()
    assert await hold.held_subjects(HOLD_USER, []) == frozenset()


async def test_a_session_hold_holds_the_member_who_owns_the_session() -> None:
    trust, _, hold = _world()
    _hold(trust, SESSION_HOLD, SESSION)
    assert await hold.user_held(USER) is True  # V4
    assert await hold.user_held(OTHER) is False
    assert await hold.held_subjects(HOLD_USER, [USER, OTHER]) == frozenset({USER})


async def test_a_released_hold_holds_nothing() -> None:
    trust, _, hold = _world()
    profile = _hold(trust, PROFILE_HOLD, OTHER)
    session = _hold(trust, SESSION_HOLD, SESSION)
    assert await hold.held_subjects(HOLD_USER, [USER, OTHER]) == frozenset({USER, OTHER})
    _release(trust, profile)
    _release(trust, session)
    assert await hold.user_held(OTHER) is False
    assert await hold.user_held(USER) is False
    assert await hold.held_subjects(HOLD_USER, [USER, OTHER]) == frozenset()


async def test_a_hold_of_another_kind_holds_nobody() -> None:
    # SqlLegalHold reads ``subject_kind = 'report_target'`` only.
    trust, _, hold = _world()
    _hold(trust, PROFILE_HOLD, OTHER, kind="something_else")
    assert await hold.user_held(OTHER) is False
    assert await hold.held_subjects(HOLD_USER, [OTHER]) == frozenset()


async def test_the_session_owner_is_held_through_the_live_planning_tables() -> None:
    # The fake reads ``planning.tables`` on each call: a restored snapshot must be seen.
    trust, planning, hold = _world()
    _hold(trust, SESSION_HOLD, SESSION)
    assert await hold.user_held(USER) is True
    planning.restore(dataclasses.replace(planning.snapshot(), sessions={}))
    assert await hold.user_held(USER) is False
