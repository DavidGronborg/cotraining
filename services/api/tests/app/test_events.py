"""AC-X2: one command writes exactly one event in its transaction (unit, fake unit of work)."""

from __future__ import annotations

import contextlib
import uuid
from datetime import UTC, datetime
from typing import cast

import pytest

from cotraining.app.events import EventCountError, NewEvent, run_command
from cotraining.app.live.signals import LIVE_CHANNEL, encode, signals_for
from cotraining.app.ports import UnitOfWork, UserRecord
from tests.fakes import FakeLiveBus, FakeUnitOfWork, FixedClock, InMemoryIdentityStore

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


# --- The live channel's publish hook (W14e, wp4-live-channel) ----------------------------------

ERASURE = NewEvent(
    type="user_erasure_requested",
    pact_id=None,
    actor_id=ACTOR,
    payload={"user_id": str(ACTOR)},
)


class _OrderedUnit(FakeUnitOfWork):
    """A fake unit that records the order of ``append``, ``notify`` and ``commit``."""

    def __init__(self, bus: FakeLiveBus) -> None:
        super().__init__(live=bus)
        self.calls: list[str] = []

    async def append(self, event: NewEvent, occurred_at: datetime) -> int:
        self.calls.append("append")
        return await super().append(event, occurred_at)

    async def notify(self, channel: str, payload: str) -> None:
        self.calls.append("notify")
        await super().notify(channel, payload)

    async def commit(self) -> None:
        self.calls.append("commit")
        await super().commit()


async def test_a_committed_command_publishes_its_signal_after_the_projection() -> None:
    bus = FakeLiveBus()
    uow = _OrderedUnit(bus)

    async def handler(_: UnitOfWork) -> tuple[str, NewEvent]:
        return "done", ERASURE

    await run_command(lambda: uow, FixedClock(AT), handler)

    assert uow.calls == ["append", "notify", "commit"]
    assert bus.published == [(LIVE_CHANNEL, encode(*signals_for(ERASURE)))]


async def test_an_event_the_table_does_not_name_publishes_nothing() -> None:
    bus = FakeLiveBus()
    uow = FakeUnitOfWork(live=bus)

    async def handler(_: UnitOfWork) -> tuple[str, NewEvent]:
        return "done", EVENT

    await run_command(lambda: uow, FixedClock(AT), handler)

    assert uow.committed
    assert bus.published == []


async def test_a_rolled_back_command_publishes_nothing() -> None:
    bus = FakeLiveBus()
    uow = FakeUnitOfWork(live=bus)

    async def handler(_: UnitOfWork) -> tuple[str, NewEvent]:
        raise LookupError("synthetic failure after building the event")

    with pytest.raises(LookupError):
        await run_command(lambda: uow, FixedClock(AT), handler)

    assert uow.rolled_back
    assert bus.published == []


async def test_a_commit_that_fails_publishes_nothing() -> None:
    bus = FakeLiveBus()

    class _FailingCommit(FakeUnitOfWork):
        async def commit(self) -> None:
            raise ConnectionError("synthetic commit failure")

    uow = _FailingCommit(live=bus)

    async def handler(_: UnitOfWork) -> tuple[str, NewEvent]:
        return "done", ERASURE

    with pytest.raises(ConnectionError):
        await run_command(lambda: uow, FixedClock(AT), handler)

    assert uow.rolled_back
    assert bus.published == []


async def test_a_rollback_clears_the_pending_notifications() -> None:
    """The fake's rollback, on its own: run_command notifies, the commit fails before it
    publishes, run_command rolls back, and a later commit of the same unit publishes nothing.
    Without the clear in ``FakeUnitOfWork.rollback`` the later commit would publish ERASURE."""
    bus = FakeLiveBus()

    class _FailOnce(FakeUnitOfWork):
        failed = False

        async def commit(self) -> None:
            if not self.failed:
                self.failed = True
                raise ConnectionError("synthetic commit failure")
            await super().commit()

    uow = _FailOnce(live=bus)

    async def handler(_: UnitOfWork) -> tuple[str, NewEvent]:
        return "done", ERASURE

    with pytest.raises(ConnectionError):
        await run_command(lambda: uow, FixedClock(AT), handler)

    assert uow.rolled_back
    assert uow.notified == []
    await uow.commit()
    assert bus.published == []


async def test_a_handler_may_not_notify() -> None:
    bus = FakeLiveBus()
    uow = FakeUnitOfWork(live=bus)

    async def handler(inner: UnitOfWork) -> tuple[str, NewEvent]:
        with contextlib.suppress(EventCountError):
            await inner.notify(LIVE_CHANNEL, "{}")
        return "done", ERASURE

    with pytest.raises(EventCountError):
        await run_command(lambda: uow, FixedClock(AT), handler)

    assert not uow.committed
    assert bus.published == []
