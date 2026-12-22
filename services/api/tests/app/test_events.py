"""AC-X2: one command writes exactly one event in its transaction (unit, fake unit of work)."""

from __future__ import annotations

import contextlib
import uuid
from datetime import UTC, datetime
from typing import cast

import pytest

from cotraining.app.events import EventCountError, NewEvent, run_command
from cotraining.app.ports import UnitOfWork, UserRecord
from tests.fakes import FakeUnitOfWork, FixedClock, InMemoryIdentityStore

AT = datetime(2026, 12, 21, 9, 30, tzinfo=UTC)
PACT = uuid.UUID(int=1)
ACTOR = uuid.UUID(int=2)
EVENT = NewEvent(
    type="test_event_recorded",
    pact_id=PACT,
    actor_id=ACTOR,
    payload={"pact_ref": "pact-demo-1", "display": "user-synthetic-a"},
)


class NaiveClock:
    def now(self) -> datetime:
        return datetime(2026, 12, 21, 9, 30)  # naive on purpose


async def test_one_event_is_appended_and_committed() -> None:
    uow = FakeUnitOfWork()

    async def handler(_: UnitOfWork) -> tuple[str, NewEvent]:
        return "done", EVENT

    result, seq = await run_command(lambda: uow, FixedClock(AT), handler)

    assert result == "done"
    assert seq == 1
    assert uow.appended == [(EVENT, AT)]
    assert uow.committed
    assert not uow.rolled_back


async def test_handler_returning_no_event_rolls_back() -> None:
    uow = FakeUnitOfWork()

    async def handler(_: UnitOfWork) -> tuple[str, NewEvent]:
        return "done", cast(NewEvent, None)

    with pytest.raises(EventCountError):
        await run_command(lambda: uow, FixedClock(AT), handler)

    assert uow.appended == []
    assert not uow.committed
    assert uow.rolled_back


async def test_second_append_in_one_command_rolls_back() -> None:
    uow = FakeUnitOfWork()

    async def handler(inner: UnitOfWork) -> tuple[str, NewEvent]:
        await inner.append(EVENT, AT)
        return "done", EVENT

    with pytest.raises(EventCountError):
        await run_command(lambda: uow, FixedClock(AT), handler)

    assert not uow.committed
    assert uow.rolled_back


async def test_handler_swallowing_the_append_refusal_still_fails() -> None:
    uow = FakeUnitOfWork()

    async def handler(inner: UnitOfWork) -> tuple[str, NewEvent]:
        with contextlib.suppress(EventCountError):
            await inner.append(EVENT, AT)
        return "done", EVENT

    with pytest.raises(EventCountError):
        await run_command(lambda: uow, FixedClock(AT), handler)

    assert uow.appended == []
    assert not uow.committed
    assert uow.rolled_back


async def test_handler_may_not_commit_itself() -> None:
    uow = FakeUnitOfWork()

    async def handler(inner: UnitOfWork) -> tuple[str, NewEvent]:
        await inner.commit()
        return "done", EVENT

    with pytest.raises(EventCountError):
        await run_command(lambda: uow, FixedClock(AT), handler)

    assert not uow.committed
    assert uow.rolled_back


async def test_handler_exception_rolls_back_and_propagates() -> None:
    uow = FakeUnitOfWork()

    async def handler(_: UnitOfWork) -> tuple[str, NewEvent]:
        raise LookupError("synthetic failure")

    with pytest.raises(LookupError, match="synthetic failure"):
        await run_command(lambda: uow, FixedClock(AT), handler)

    assert uow.appended == []
    assert not uow.committed
    assert uow.rolled_back


async def test_naive_clock_is_refused() -> None:
    uow = FakeUnitOfWork()

    async def handler(_: UnitOfWork) -> tuple[str, NewEvent]:
        return "done", EVENT

    with pytest.raises(ValueError, match="timezone-aware"):
        await run_command(lambda: uow, NaiveClock(), handler)

    assert uow.appended == []
    assert not uow.entered


async def test_handler_view_forwards_identity_only() -> None:
    uow = FakeUnitOfWork()
    seen: list[object] = []

    async def handler(inner: UnitOfWork) -> tuple[str, NewEvent]:
        seen.append(inner.identity)
        for refused in (inner.commit(), inner.rollback(), inner.append(EVENT, AT)):
            with pytest.raises(EventCountError):
                await refused
        return "done", EVENT

    with pytest.raises(EventCountError):
        await run_command(lambda: uow, FixedClock(AT), handler)

    assert seen == [uow.identity]
    assert not uow.committed


async def test_projection_writes_roll_back_with_the_command() -> None:
    store = InMemoryIdentityStore()
    uow = FakeUnitOfWork(identity=store)
    user = UserRecord(
        id=uuid.UUID(int=7),
        email=None,
        display_name=None,
        timezone="Europe/Copenhagen",
        locale="da",
        created_at=AT,
    )

    async def handler(inner: UnitOfWork) -> tuple[str, NewEvent]:
        await inner.identity.insert_user(user)
        raise LookupError("synthetic failure")

    with pytest.raises(LookupError):
        await run_command(lambda: uow, FixedClock(AT), handler)

    assert await store.get_user(user.id) is None
    assert uow.appended == []


async def test_projection_writes_commit_with_the_event() -> None:
    store = InMemoryIdentityStore()
    uow = FakeUnitOfWork(identity=store)
    user = UserRecord(
        id=uuid.UUID(int=8),
        email=None,
        display_name=None,
        timezone="Europe/Copenhagen",
        locale="en",
        created_at=AT,
    )

    async def handler(inner: UnitOfWork) -> tuple[str, NewEvent]:
        await inner.identity.insert_user(user)
        return "done", EVENT

    await run_command(lambda: uow, FixedClock(AT), handler)

    assert await store.get_user(user.id) == user
    assert uow.appended == [(EVENT, AT)]
