"""A live hub on the fakes (W14e, wp4-live-channel), on top of ``CheckInWorld``.

``LiveWorld`` is ``CheckInWorld`` whose units publish to one ``FakeLiveBus`` on commit; its hub
(``live_hub``) listens through a ``FakeNotificationSource`` on that bus, with ``FAST`` limits (a
``SHORT`` world makes the timeout tests take a second, not a minute). ``FakeSocket`` is a
``LiveSocket`` driven by a test on its own loop. ``cast_of`` signs up the synthetic people of the
frame IDOR matrix: the victims ``user-synthetic-a`` and ``-b`` in an active pact with a locked
first week, ``-c`` and ``-d`` in another active pact, and ``-e`` in none.
"""

from __future__ import annotations

import asyncio
import dataclasses
import json
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from cotraining.adapters.auth.jwt_tokens import InvalidAccessToken
from cotraining.app.erasure.commands import ErasureService
from cotraining.app.live.access import LiveAccess
from cotraining.app.live.hub import LiveHub
from cotraining.app.live.protocol import Authenticate, BinaryFrame, LiveConnection
from cotraining.settings import DEFAULTS, Settings
from tests.app.checkin_support import CheckInWorld, first_session, locked_week
from tests.app.planning_support import Pair
from tests.fakes import FakeLiveBus, FakeNotificationSource, FakeUnitOfWork, RecordingBlobEraser

FAST: Settings = dataclasses.replace(
    DEFAULTS, ws_heartbeat_seconds=1, ws_rate_window_seconds=60
)  # the rate window is long, so a slow machine never refills it inside the rate test
SHORT: Settings = dataclasses.replace(FAST, ws_auth_timeout_seconds=1, ws_idle_seconds=1)
"""For the auth-timeout and idle tests only: every other test keeps the 5 s and 75 s defaults."""
WAIT_SECONDS = 5.0

type Frame = Mapping[str, object]


@dataclass
class LiveWorld(CheckInWorld):
    """``CheckInWorld`` plus the bus, the fake listener, the hub and the erasure service."""

    live_settings: Settings = FAST

    def __post_init__(self) -> None:
        self.bus = FakeLiveBus()
        super().__post_init__()
        self.source = FakeNotificationSource(self.bus)
        self.access_rules = LiveAccess(self.uow, self.planning, self.service)
        self.live_hub = LiveHub(self.source, self.access_rules, self.live_settings, self.clock)
        self.erasure = ErasureService(
            uow_factory=self.uow,
            clock=self.clock,
            ids=self.ids,
            settings=self.settings,
            pacts=self.pacts,
            blobs=RecordingBlobEraser(),
        )

    def uow(self) -> FakeUnitOfWork:
        return FakeUnitOfWork(
            identity=self.store,
            log=self.events,
            pacts=self.pact_store,
            outbox=self.outbox,
            planning=self.planning_store,
            trust=self.trust_store,
            snap_moments=self.snap_store,
            live=self.bus,
        )

    def token(self, user: uuid.UUID) -> str:
        return self.access.issue(user)

    def authenticate(self) -> Authenticate:
        """What ``cotraining.http.live`` builds from the container, on this world's services."""

        async def check(token: str) -> tuple[uuid.UUID, datetime] | None:
            try:
                user_id, expires_at = self.access.verify_with_expiry(token)
            except InvalidAccessToken:
                return None
            if not await self.service.access_open(user_id):
                return None
            return user_id, expires_at

        return check


@dataclass
class Cast:
    """The people of the IDOR matrix and the victims' pact."""

    pair: Pair
    other: Pair
    loner: uuid.UUID


async def cast_of(world: LiveWorld) -> Cast:
    pair = await world.pair()
    c = await world.user("c")
    d = await world.user("d")
    other = await world.active(c, d)
    loner = await world.user("e")
    await locked_week(world, pair)
    return Cast(pair=pair, other=Pair(pact_id=other.id, a=c, b=d, tz=pair.tz), loner=loner)


async def start_first(world: LiveWorld, owner: uuid.UUID) -> uuid.UUID:
    """The owner starts their first session at its slot; its id."""
    session = first_session(world, owner)
    world.at(session.slot_start_at)
    await world.checkin.start(owner, session.id)
    return session.id


class FakeSocket:
    """A ``LiveSocket`` a test drives: ``send`` a frame, ``recv`` one, ``closed`` for the code."""

    def __init__(self) -> None:
        self.inbound: asyncio.Queue[str | bytes | None] = asyncio.Queue()
        self.sent: asyncio.Queue[dict[str, object]] = asyncio.Queue()
        self.code: asyncio.Future[int] = asyncio.get_running_loop().create_future()

    async def receive_text(self) -> str | None:
        item = await self.inbound.get()
        if isinstance(item, bytes):
            raise BinaryFrame
        return item

    async def send_json(self, frame: Mapping[str, str]) -> None:
        if self.code.done():
            raise RuntimeError("closed")
        self.sent.put_nowait(dict(frame))

    async def close(self, code: int) -> None:
        if not self.code.done():
            self.code.set_result(code)

    def send(self, frame: Frame | str | bytes) -> None:
        self.inbound.put_nowait(frame if isinstance(frame, str | bytes) else json.dumps(frame))

    def leave(self) -> None:
        self.inbound.put_nowait(None)

    async def recv(self) -> dict[str, object]:
        return await asyncio.wait_for(self.sent.get(), WAIT_SECONDS)

    async def closed(self) -> int:
        return await asyncio.wait_for(asyncio.shield(self.code), WAIT_SECONDS)

    async def quiet(self) -> None:
        """FIFO proof that nothing is queued: ``ping`` is answered by ``pong`` with no frame
        before it (every outgoing frame passes one queue in order)."""
        self.send({"type": "ping"})
        assert await self.recv() == {"type": "pong"}


@dataclass
class Client:
    """A served ``LiveConnection`` over a ``FakeSocket``."""

    socket: FakeSocket
    connection: LiveConnection
    task: asyncio.Task[None]

    async def finished(self) -> None:
        await asyncio.wait_for(asyncio.shield(self.task), WAIT_SECONDS)


async def connect(
    world: LiveWorld, user: uuid.UUID | None = None, *, token: str | None = None
) -> Client:
    """A socket authenticated as ``user`` (or with ``token``), past its ``ready`` frame."""
    socket = FakeSocket()
    connection = LiveConnection(socket, world.live_hub, world.authenticate())
    task = asyncio.create_task(connection.serve())
    client = Client(socket=socket, connection=connection, task=task)
    if user is None and token is None:
        return client
    socket.send({"type": "auth", "token": token if token is not None else world.token(user)})  # type: ignore[arg-type]
    assert await socket.recv() == {"type": "ready"}
    return client


async def subscribe(client: Client, **target: str) -> dict[str, object] | None:
    """Subscribe; the refusal frame, or ``None`` when the subscription holds (FIFO ping)."""
    client.socket.send({"type": "subscribe", **target})
    client.socket.send({"type": "ping"})
    first = await client.socket.recv()
    if first == {"type": "pong"}:
        return None
    assert await client.socket.recv() == {"type": "pong"}
    return first
