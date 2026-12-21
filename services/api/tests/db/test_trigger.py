"""AC-X2 and ADR-05: domain_events is append-only; only ct_erasure may clear identifying data.

The superuser and owner cases are the negative control "an UPDATE on domain_events is refused
by the trigger": both hold the UPDATE privilege, so only the trigger can refuse them. Grant
refusals and trigger refusals share SQLSTATE 42501, so every refusal also asserts its message.
"""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator, Mapping

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from cotraining.adapters.db.roles import API, ERASURE, JOBS, OWNER, READONLY
from tests.db.support import INSUFFICIENT_PRIVILEGE, SUPERUSER, TestDb, sqlstate

PACT = uuid.UUID(int=11)
ACTOR = uuid.UUID(int=12)
ERASED_ACTOR = uuid.UUID(int=13)
PAYLOAD = {"pact_ref": "pact-demo-1", "display": "user-synthetic-a"}

NON_ERASURE = [OWNER, API, JOBS, READONLY, SUPERUSER]
EVERY = [OWNER, API, JOBS, ERASURE, READONLY, SUPERUSER]

Row = Mapping[str, object]


async def _execute(db: TestDb, user: str, sql: str, **params: object) -> int:
    engine = db.engine(user)
    try:
        async with engine.begin() as conn:
            return (await conn.execute(text(sql), params)).rowcount
    finally:
        await engine.dispose()


async def _row(db: TestDb, seq: int) -> Row:
    engine = db.engine()
    try:
        async with engine.connect() as conn:
            row = (
                await conn.execute(text("SELECT * FROM domain_events WHERE seq = :s"), {"s": seq})
            ).mappings()
            return dict(row.one())
    finally:
        await engine.dispose()


async def _count(db: TestDb) -> int:
    engine = db.engine()
    try:
        async with engine.connect() as conn:
            value = (await conn.execute(text("SELECT count(*) FROM domain_events"))).scalar_one()
            return int(value)
    finally:
        await engine.dispose()


@pytest.fixture
async def seq(migrated_db: TestDb) -> AsyncIterator[int]:
    """One synthetic event inserted as ct_api, the role that writes events."""
    engine = migrated_db.engine(API)
    try:
        async with engine.begin() as conn:
            result = await conn.execute(
                text(
                    "INSERT INTO domain_events (pact_id, actor_id, type, payload, occurred_at) "
                    "VALUES (:p, :a, 'test_event_recorded', CAST(:payload AS jsonb), "
                    "'2026-12-21T09:30:00Z') RETURNING seq"
                ),
                {"p": PACT, "a": ACTOR, "payload": json.dumps(PAYLOAD)},
            )
            value = int(result.scalar_one())
    finally:
        await engine.dispose()
    yield value


# A missing grant and the trigger both raise SQLSTATE 42501; the message says which refused.
BY_GRANT = "permission denied"
BY_TRIGGER = "append-only"
BY_TRIGGER_COLUMNS = "may change only actor_id and payload"
BY_TRIGGER_PAYLOAD = "may only remove payload keys"


def _refusal(user: str) -> str:
    """Who refuses ``user``: the owner and the superuser hold every privilege, so the trigger."""
    return BY_TRIGGER if user in (OWNER, SUPERUSER) else BY_GRANT


async def _refused(db: TestDb, user: str, sql: str, *, by: str, **params: object) -> None:
    with pytest.raises(DBAPIError) as caught:
        await _execute(db, user, sql, **params)
    assert sqlstate(caught.value) == INSUFFICIENT_PRIVILEGE, caught.value
    assert by in str(caught.value), caught.value


@pytest.mark.parametrize("user", NON_ERASURE)
async def test_update_refused_for_every_non_erasure_role(
    migrated_db: TestDb, seq: int, user: str
) -> None:
    before = await _row(migrated_db, seq)
    await _refused(
        migrated_db,
        user,
        "UPDATE domain_events SET type = 'x' WHERE seq = :s",
        by=_refusal(user),
        s=seq,
    )
    assert await _row(migrated_db, seq) == before


@pytest.mark.parametrize("user", EVERY)
async def test_delete_refused_for_every_role_including_erasure(
    migrated_db: TestDb, seq: int, user: str
) -> None:
    before = await _count(migrated_db)
    await _refused(
        migrated_db,
        user,
        "DELETE FROM domain_events WHERE seq = :s",
        by=_refusal(user),
        s=seq,
    )
    assert await _count(migrated_db) == before


@pytest.mark.parametrize("user", [OWNER, SUPERUSER])
async def test_truncate_refused(migrated_db: TestDb, seq: int, user: str) -> None:
    before = await _count(migrated_db)
    assert before >= 1
    await _refused(migrated_db, user, "TRUNCATE domain_events", by=BY_TRIGGER)
    assert await _count(migrated_db) == before


async def test_erasure_may_rewrite_actor_and_null_payload_values(
    migrated_db: TestDb, seq: int
) -> None:
    changed = await _execute(
        migrated_db,
        ERASURE,
        "UPDATE domain_events SET actor_id = :new, "
        "payload = jsonb_set(payload, '{display}', 'null'::jsonb) WHERE seq = :s",
        new=ERASED_ACTOR,
        s=seq,
    )
    assert changed == 1
    row = await _row(migrated_db, seq)
    assert row["actor_id"] == ERASED_ACTOR
    assert row["payload"] == {"pact_ref": "pact-demo-1", "display": None}

    removed = await _execute(
        migrated_db,
        ERASURE,
        "UPDATE domain_events SET payload = payload - 'display' WHERE seq = :s",
        s=seq,
    )
    assert removed == 1
    assert (await _row(migrated_db, seq))["payload"] == {"pact_ref": "pact-demo-1"}


@pytest.mark.parametrize(
    "assignment",
    [
        "type = 'rewritten'",
        "pact_id = '00000000-0000-0000-0000-000000000099'",
        "occurred_at = '2020-01-01T00:00:00Z'",
    ],
)
async def test_erasure_column_grants_refuse_other_columns(
    migrated_db: TestDb, seq: int, assignment: str
) -> None:
    # The first line of defence: ct_erasure holds UPDATE on actor_id and payload only.
    before = await _row(migrated_db, seq)
    await _refused(
        migrated_db,
        ERASURE,
        f"UPDATE domain_events SET {assignment} WHERE seq = :s",  # noqa: S608 - parametrized constants
        by=BY_GRANT,
        s=seq,
    )
    assert await _row(migrated_db, seq) == before


@pytest.mark.parametrize(
    ("column", "assignment"),
    [
        ("seq", "seq = DEFAULT"),
        ("type", "type = 'rewritten'"),
        ("pact_id", "pact_id = '00000000-0000-0000-0000-000000000099'"),
        ("occurred_at", "occurred_at = '2020-01-01T00:00:00Z'"),
    ],
)
async def test_trigger_refuses_erasure_changing_other_columns(
    migrated_db: TestDb, seq: int, column: str, assignment: str
) -> None:
    # The second line: were ct_erasure ever granted another column, the trigger still refuses.
    # The grant and the SET ROLE live in one superuser transaction that the refusal rolls back.
    before = await _row(migrated_db, seq)
    engine = migrated_db.engine()
    try:
        with pytest.raises(DBAPIError) as caught:
            async with engine.begin() as conn:
                await conn.execute(text(f"GRANT UPDATE ({column}) ON domain_events TO {ERASURE}"))
                await conn.execute(text(f"SET LOCAL ROLE {ERASURE}"))
                await conn.execute(
                    text(f"UPDATE domain_events SET {assignment} WHERE seq = :s"),  # noqa: S608 - parametrized constants
                    {"s": seq},
                )
    finally:
        await engine.dispose()
    assert sqlstate(caught.value) == INSUFFICIENT_PRIVILEGE, caught.value
    assert BY_TRIGGER_COLUMNS in str(caught.value), caught.value
    assert await _row(migrated_db, seq) == before
    held = await _erasure_update_columns(migrated_db)
    assert held == {"actor_id", "payload"}


async def _erasure_update_columns(db: TestDb) -> set[str]:
    engine = db.engine()
    try:
        async with engine.connect() as conn:
            rows = await conn.execute(
                text(
                    "SELECT att.attname FROM pg_attribute att "
                    "CROSS JOIN LATERAL aclexplode(att.attacl) a "
                    "WHERE att.attrelid = 'public.domain_events'::regclass "
                    "AND a.grantee = CAST(:role AS regrole) AND a.privilege_type = 'UPDATE'"
                ),
                {"role": ERASURE},
            )
            return {str(r[0]) for r in rows.all()}
    finally:
        await engine.dispose()


@pytest.mark.parametrize(
    "expression",
    [
        'payload || \'{"added": "user-synthetic-b"}\'::jsonb',
        "jsonb_set(payload, '{pact_ref}', '\"pact-demo-2\"'::jsonb)",
    ],
)
async def test_erasure_may_not_add_or_rewrite_payload_values(
    migrated_db: TestDb, seq: int, expression: str
) -> None:
    before = await _row(migrated_db, seq)
    await _refused(
        migrated_db,
        ERASURE,
        f"UPDATE domain_events SET payload = {expression} WHERE seq = :s",  # noqa: S608 - parametrized constants
        by=BY_TRIGGER_PAYLOAD,
        s=seq,
    )
    assert await _row(migrated_db, seq) == before
