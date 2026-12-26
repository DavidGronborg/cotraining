"""``SqlPactStore`` against the real tables, as ``ct_api`` (the grants of revision 0003)."""

from __future__ import annotations

import asyncio
import hashlib
import secrets
import uuid
from collections.abc import AsyncIterator
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine

from cotraining.adapters.db.roles import API
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.ports import (
    InviteRecord,
    PactMemberRecord,
    PactMemberTaken,
    PactRecord,
    UserRecord,
)
from tests.db.support import TestDb

AT = datetime(2026, 12, 22, 9, 30, tzinfo=UTC)


@pytest.fixture
async def engine(migrated_db: TestDb) -> AsyncIterator[AsyncEngine]:
    engine = migrated_db.engine(API)
    yield engine
    await engine.dispose()


async def _user(engine: AsyncEngine) -> uuid.UUID:
    user_id = uuid.uuid4()
    async with SqlUnitOfWork(engine) as uow:
        await uow.identity.insert_user(
            UserRecord(
                id=user_id,
                email=None,
                display_name=None,
                timezone="Europe/Copenhagen",
                locale="da",
                created_at=AT,
            )
        )
        await uow.commit()
    return user_id


async def _pact(engine: AsyncEngine, owner: uuid.UUID, **fields: object) -> PactRecord:
    pact = PactRecord(
        id=uuid.uuid4(),
        status="pending",
        created_by=owner,
        created_at=AT,
        timezone="Europe/Copenhagen",
        length_weeks=4,
        forfeit_text="forfeit-synthetic",
        **fields,  # type: ignore[arg-type]
    )
    async with SqlUnitOfWork(engine) as uow:
        await uow.pacts.insert_pact(pact)
        await uow.pacts.insert_member(
            PactMemberRecord(pact_id=pact.id, user_id=owner, joined_at=AT)
        )
        await uow.commit()
    return pact


def _digest() -> bytes:
    return hashlib.sha256(secrets.token_bytes(16)).digest()


async def test_pact_members_and_invites_round_trip(engine: AsyncEngine) -> None:
    a, b = await _user(engine), await _user(engine)
    pact = await _pact(engine, a)
    later = AT + timedelta(hours=1)
    invite = InviteRecord(
        id=uuid.uuid4(),
        pact_id=pact.id,
        code_hash=_digest(),
        issued_by=a,
        issued_at=AT,
        expires_at=AT + timedelta(days=14),
    )
    updated = PactRecord(
        id=pact.id,
        status="active",
        created_by=a,
        created_at=AT,
        timezone=pact.timezone,
        length_weeks=pact.length_weeks,
        forfeit_text=pact.forfeit_text,
        starts_on=date(2026, 12, 28),
        ends_at=AT + timedelta(weeks=5),
        activated_at=later,
        pause_requested_by=b,
    )
    async with SqlUnitOfWork(engine) as uow:
        store = uow.pacts
        assert await store.get_pact(pact.id) == pact
        await store.insert_invite(invite)
        assert await store.find_invite(invite.code_hash) == invite
        await store.insert_member(PactMemberRecord(pact_id=pact.id, user_id=b, joined_at=later))
        signed = PactMemberRecord(
            pact_id=pact.id, user_id=b, joined_at=later, signed_at=later, weekly_target=3
        )
        await store.update_member(signed)
        assert await store.lock_pact(pact.id) == pact
        await store.update_pact(updated)
        await uow.commit()
    async with SqlUnitOfWork(engine) as uow:
        store = uow.pacts
        assert await store.get_pact(pact.id) == updated
        members = await store.members(pact.id)
        assert [m.user_id for m in members] == [a, b]
        assert members[1] == signed
        assert await store.find_membership(pact.id, b) == signed
        assert [p.id for p in await store.list_pacts_for(b)] == [pact.id]
        await store.update_member(replace(signed, left_at=later))
        assert await store.find_membership(pact.id, b) is None
        assert await store.list_pacts_for(b) == []
        assert [p.id for p in await store.due_pacts(AT + timedelta(weeks=6))] == [pact.id]
        assert await store.due_pacts(AT) == []


async def test_a_duplicate_member_is_refused(engine: AsyncEngine) -> None:
    a = await _user(engine)
    pact = await _pact(engine, a)
    async with SqlUnitOfWork(engine) as uow:
        with pytest.raises(PactMemberTaken):
            await uow.pacts.insert_member(
                PactMemberRecord(pact_id=pact.id, user_id=a, joined_at=AT)
            )


async def test_an_invite_is_accepted_once_under_concurrency(engine: AsyncEngine) -> None:
    a, b, c = await _user(engine), await _user(engine), await _user(engine)
    pact = await _pact(engine, a)
    invite = InviteRecord(
        id=uuid.uuid4(),
        pact_id=pact.id,
        code_hash=_digest(),
        issued_by=a,
        issued_at=AT,
        expires_at=AT + timedelta(days=14),
    )
    async with SqlUnitOfWork(engine) as uow:
        await uow.pacts.insert_invite(invite)
        await uow.commit()

    async def accept(user_id: uuid.UUID) -> bool:
        async with SqlUnitOfWork(engine) as uow:
            accepted = await uow.pacts.mark_invite_accepted(invite.id, user_id, AT)
            await asyncio.sleep(0.05)  # hold the row lock while the other tries
            await uow.commit()
        return accepted

    results = await asyncio.gather(accept(b), accept(c))
    assert sorted(results) == [False, True]
    async with SqlUnitOfWork(engine) as uow:
        stored = await uow.pacts.find_invite(invite.code_hash)
    assert stored is not None and stored.accepted_by in {b, c}
