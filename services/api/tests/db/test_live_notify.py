"""The live channel's ``pg_notify`` and ``LISTEN`` on the real database (W14e, wp4-live-channel).

A command's notification reaches a listener only after its transaction commits, never after a
rollback, as ``ct_api`` (the API) and as ``ct_jobs`` (the tick), with no grant beyond the head's
(``tests/db/test_grants.py`` is unchanged); a large access signal is split below Postgres's payload
cap; ``PgListener`` reconnects after its session is terminated and reports the gap. Synthetic ids.
"""

from __future__ import annotations

import asyncio
import dataclasses
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from cotraining.adapters.db.listen import PgListener
from cotraining.adapters.db.roles import API, JOBS
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.events import NewEvent, run_command
from cotraining.app.live.signals import (
    LIVE_CHANNEL,
    AccessSignal,
    LiveSignal,
    decode,
    session_state,
)
from cotraining.app.ports import UnitOfWork
from cotraining.domain.planned_session import SessionEventKind
from cotraining.settings import DEFAULTS
from tests.db.support import TestDb
from tests.fakes import FixedClock

AT = datetime(2026, 12, 28, 6, 0, tzinfo=UTC)
WAIT_SECONDS = 5.0
QUIET_SECONDS = 0.5
FAST = dataclasses.replace(DEFAULTS, ws_listen_retry_seconds=1)


def _started(pact_id: uuid.UUID, session_id: uuid.UUID) -> NewEvent:
    return NewEvent(
        type=SessionEventKind.SESSION_STARTED.value,
        pact_id=pact_id,
        actor_id=uuid.uuid4(),
        payload={
            "pact_id": str(pact_id),
            "session_id": str(session_id),
            "fire_at": "2026-12-28T06:07:00+00:00",
        },
    )


class Inbox:
    """The payloads and gaps a listener reported, with a waiter."""

    def __init__(self) -> None:
        self.payloads: asyncio.Queue[str] = asyncio.Queue()
        self.gaps = 0

    def on_payload(self, payload: str) -> None:
        self.payloads.put_nowait(payload)

    def on_gap(self) -> None:
        self.gaps += 1

    async def next(self) -> str:
        return await asyncio.wait_for(self.payloads.get(), WAIT_SECONDS)

    async def nothing(self) -> None:
        with pytest.raises(TimeoutError):
            await asyncio.wait_for(self.payloads.get(), QUIET_SECONDS)


@pytest.fixture
async def engines(migrated_db: TestDb) -> AsyncIterator[dict[str, AsyncEngine]]:
    found = {API: migrated_db.engine(API), JOBS: migrated_db.engine(JOBS)}
    yield found
    for engine in found.values():
        await engine.dispose()


@pytest.fixture
async def listening(engines: dict[str, AsyncEngine]) -> AsyncIterator[tuple[PgListener, Inbox]]:
    inbox = Inbox()
    listener = PgListener(engines[API], FAST)
    await listener.start(inbox.on_payload, inbox.on_gap)
    try:
        yield listener, inbox
    finally:
        await listener.stop()


async def test_probe_the_raw_asyncpg_connection_listens(engines: dict[str, AsyncEngine]) -> None:
    """The adapter's premise (plan step 2.4): SQLAlchemy's raw connection is asyncpg's and its
    ``add_listener`` fires for a ``NOTIFY`` committed on another connection."""
    got: asyncio.Queue[str] = asyncio.Queue()
    async with engines[API].connect() as conn:
        raw = await conn.get_raw_connection()
        driver = raw.driver_connection
        assert driver is not None
        assert callable(getattr(driver, "add_listener", None))

        def callback(*args: object) -> None:
            got.put_nowait(str(args[-1]))

        await driver.add_listener(LIVE_CHANNEL, callback)
        async with engines[JOBS].begin() as other:
            await other.execute(
                text("SELECT pg_notify(:c, :p)"), {"c": LIVE_CHANNEL, "p": "probe-synthetic"}
            )
        assert await asyncio.wait_for(got.get(), WAIT_SECONDS) == "probe-synthetic"
        await driver.remove_listener(LIVE_CHANNEL, callback)


@pytest.mark.parametrize("role", [API, JOBS])
async def test_a_committed_command_notifies_the_listener(
    engines: dict[str, AsyncEngine], listening: tuple[PgListener, Inbox], role: str
) -> None:
    _, inbox = listening
    pact_id, session_id = uuid.uuid4(), uuid.uuid4()

    async def handler(_: UnitOfWork) -> tuple[None, NewEvent]:
        return None, _started(pact_id, session_id)

    await run_command(lambda: SqlUnitOfWork(engines[role]), FixedClock(AT), handler)

    payload = await inbox.next()
    assert "fire_at" not in payload
    assert decode(payload) == session_state(session_id, pact_id, "live")


@pytest.mark.parametrize("role", [API, JOBS])
async def test_a_rolled_back_command_notifies_nobody(
    engines: dict[str, AsyncEngine], listening: tuple[PgListener, Inbox], role: str
) -> None:
    _, inbox = listening

    class _FailAfterNotify(SqlUnitOfWork):
        async def commit(self) -> None:
            raise ConnectionError("synthetic failure after pg_notify, before commit")

    async def handler(_: UnitOfWork) -> tuple[None, NewEvent]:
        return None, _started(uuid.uuid4(), uuid.uuid4())

    with pytest.raises(ConnectionError):
        await run_command(lambda: _FailAfterNotify(engines[role]), FixedClock(AT), handler)

    # A marker committed afterwards is the next payload: Postgres delivers in commit order, so a
    # rolled-back notification, had it been sent, would arrive before it.
    async with SqlUnitOfWork(engines[role]) as uow:
        await uow.notify(LIVE_CHANNEL, "marker-synthetic")
        await uow.commit()
    assert await inbox.next() == "marker-synthetic"


async def test_a_notification_waits_for_the_commit(
    engines: dict[str, AsyncEngine], listening: tuple[PgListener, Inbox]
) -> None:
    _, inbox = listening
    async with SqlUnitOfWork(engines[API]) as uow:
        await uow.notify(LIVE_CHANNEL, "commit-synthetic")
        await inbox.nothing()
        await uow.commit()
    assert await inbox.next() == "commit-synthetic"


async def test_a_large_access_signal_arrives_split_below_the_cap(
    engines: dict[str, AsyncEngine], listening: tuple[PgListener, Inbox]
) -> None:
    _, inbox = listening
    actor, blocked = uuid.uuid4(), uuid.uuid4()
    pacts = [uuid.UUID(int=n) for n in range(1, 400)]

    async def handler(_: UnitOfWork) -> tuple[None, NewEvent]:
        return None, NewEvent(
            type="user_blocked",
            pact_id=pacts[0],
            actor_id=actor,
            payload={
                "blocked_id": str(blocked),
                "pact_ids": [str(p) for p in pacts],
                "ended_session_ids": [],
            },
        )

    await run_command(lambda: SqlUnitOfWork(engines[API]), FixedClock(AT), handler)

    seen: set[uuid.UUID] = set()
    while len(seen) < len(pacts):
        signal = decode(await inbox.next())
        assert isinstance(signal, AccessSignal)
        assert signal.user_ids == {actor, blocked}
        seen |= signal.pact_ids
    assert seen == set(pacts)


async def test_the_listener_reconnects_and_reports_the_gap(
    engines: dict[str, AsyncEngine], listening: tuple[PgListener, Inbox], migrated_db: TestDb
) -> None:
    listener, inbox = listening
    # The listener's own backend, by pid: pg_stat_activity.query shows only the last statement,
    # and the supervisor's probe replaces the LISTEN there every ws_listen_retry_seconds.
    pid = listener._driver.get_server_pid()
    admin = migrated_db.engine()
    try:
        async with admin.begin() as conn:
            killed = await conn.scalar(text("SELECT pg_terminate_backend(:pid)"), {"pid": pid})
    finally:
        await admin.dispose()
    assert killed is True
    async with asyncio.timeout(WAIT_SECONDS * 2):
        while inbox.gaps == 0:
            await asyncio.sleep(0.05)
    assert listener.listening
    pact_id, session_id = uuid.uuid4(), uuid.uuid4()

    async def handler(_: UnitOfWork) -> tuple[None, NewEvent]:
        return None, _started(pact_id, session_id)

    await run_command(lambda: SqlUnitOfWork(engines[API]), FixedClock(AT), handler)
    signal = decode(await inbox.next())
    assert isinstance(signal, LiveSignal)
    assert signal.frame["session_id"] == str(session_id)
