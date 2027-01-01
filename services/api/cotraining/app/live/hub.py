"""One replica's live hub: its sockets, their topics, and the fan-out of ``ct_live`` (W14e).

``LiveHub`` keeps the authenticated connections of this process by user (at most
``ws_max_connections_per_user``: a newer one evicts the oldest with ``CLOSE_EVICTED``) and the
topics each follows. It starts its ``NotificationSource`` with the first connection and stops it
with the last, and handles every payload in arrival order on one worker task:

- a ``LiveSignal`` goes to every connection that follows one of its topics, once; after a terminal
  ``session.state`` (``verified``, ``missed``, ``rescued``) the session's subscriptions are dropped
  with ``unsubscribed``;
- an ``AccessSignal`` re-checks every subscription of the users it names and of the pacts it names
  (a block, a leave, a pact ending): each that now fails is dropped with ``unsubscribed``, and a
  user whose erasure is requested is closed with ``CLOSE_AUTH``. The re-check fails closed: a
  connection whose access read raises loses every topic and is closed with ``CLOSE_UNAVAILABLE``
  (the client reconnects and re-reads over HTTP), and the signal's other connections are still
  re-checked;
- a listener gap re-checks every connection as an ``AccessSignal`` re-check does (signals sent
  during the gap are lost, a block or an erasure among them), fail-closed the same way, then sends
  ``resync`` to every connection still open (notifications were lost; read over HTTP);
- a malformed payload is dropped and counted in ``dropped`` by cause, never logged with its text.

``subscribe`` and the worker share one lock, so a subscription checked before a block lands is
re-checked by that block's signal rather than slipping past it. ``subscribe`` also asks
``user_open`` first, so an erasure handled between a socket's auth and its ``register`` (when the
signal found no socket to close) closes it with ``CLOSE_AUTH`` at its first subscribe. Counts
are per replica: with two replicas a user holds at most twice the per-user cap (DECISIONS W14e).
"""

from __future__ import annotations

import asyncio
import logging
from collections import Counter
from collections.abc import Iterable, Mapping
from typing import Protocol
from uuid import UUID

from cotraining.app.live.access import LiveAccess
from cotraining.app.live.signals import (
    PACT_TOPIC,
    SESSION_TOPIC,
    TERMINAL_STATUSES,
    AccessSignal,
    LiveSignal,
    decode,
    pact_topic,
    session_topic,
)
from cotraining.app.ports import Clock, NotificationSource
from cotraining.settings import Settings

logger = logging.getLogger(__name__)

# Close codes (RFC 6455 section 7.4; 4000 to 4999 are the application's). DECISIONS W14e.
CLOSE_AUTH = 4401  # auth failed: timeout, malformed auth frame, bad, admin or expired token, erased
CLOSE_IDLE = 4408  # no client frame for ws_idle_seconds
CLOSE_EVICTED = 4409  # a newer connection of the same user took this one's place
CLOSE_POLICY = 1008  # protocol violation: not JSON, unknown frame, binary frame, rate exceeded
CLOSE_TOO_BIG = 1009  # a client frame above ws_max_frame_bytes
CLOSE_UNAVAILABLE = 1013  # no container, no hub, the listener could not start, or a re-check failed

type Frame = Mapping[str, str]

READY: Frame = {"type": "ready"}
PONG: Frame = {"type": "pong"}
RESYNC: Frame = {"type": "resync"}
NOT_FOUND: Frame = {"type": "error", "code": "not_found"}
LIMIT: Frame = {"type": "error", "code": "limit"}


def unsubscribed(topic: str) -> Frame:
    return {"type": "unsubscribed", "topic": topic}


class Subscriber(Protocol):
    """A connection as the hub sees it (``cotraining.app.live.protocol.LiveConnection``)."""

    @property
    def user_id(self) -> UUID: ...

    @property
    def topics(self) -> dict[str, UUID]:
        """Followed topics, each with its pact's id."""
        ...

    def push(self, frame: Frame) -> None: ...

    def close(self, code: int) -> None: ...


class _Gap:
    pass


_GAP = _Gap()


class LiveHub:
    """The registry and fan-out of one process."""

    def __init__(
        self, source: NotificationSource, access: LiveAccess, settings: Settings, clock: Clock
    ) -> None:
        self._source = source
        self._access = access
        self.settings = settings
        self.clock = clock
        self._by_user: dict[UUID, list[Subscriber]] = {}
        self._topics: dict[str, set[Subscriber]] = {}
        self._lifecycle = asyncio.Lock()
        self._serial = asyncio.Lock()
        self._queue: asyncio.Queue[str | _Gap] | None = None
        self._worker: asyncio.Task[None] | None = None
        self.dropped: Counter[str] = Counter()

    # --- registry ------------------------------------------------------------------------------

    @property
    def listening(self) -> bool:
        return self._worker is not None

    def connections(self, user_id: UUID | None = None) -> list[Subscriber]:
        if user_id is not None:
            return list(self._by_user.get(user_id, ()))
        return [c for conns in self._by_user.values() for c in conns]

    def followers(self, topic: str) -> set[Subscriber]:
        return set(self._topics.get(topic, ()))

    async def register(self, conn: Subscriber) -> bool:
        """Add an authenticated connection; ``False`` when the listener cannot start."""
        async with self._lifecycle:
            if self._worker is None:
                queue: asyncio.Queue[str | _Gap] = asyncio.Queue()
                try:
                    await self._source.start(queue.put_nowait, lambda: queue.put_nowait(_GAP))
                except Exception as err:  # the socket is refused with CLOSE_UNAVAILABLE
                    logger.warning("live listener did not start: %s", type(err).__name__)
                    return False
                self._queue = queue
                self._worker = asyncio.create_task(self._work(queue))
            conns = self._by_user.setdefault(conn.user_id, [])
            conns.append(conn)
            while len(conns) > self.settings.ws_max_connections_per_user:
                oldest = conns.pop(0)
                self._forget_topics(oldest)
                oldest.close(CLOSE_EVICTED)
        return True

    async def unregister(self, conn: Subscriber) -> None:
        async with self._lifecycle:
            conns = self._by_user.get(conn.user_id)
            if conns is not None and conn in conns:
                conns.remove(conn)
                if not conns:
                    del self._by_user[conn.user_id]
            self._forget_topics(conn)
            if not self._by_user and self._worker is not None:
                worker, self._worker, self._queue = self._worker, None, None
                worker.cancel()
                # ``wait`` never re-raises the worker's cancellation, and it never swallows one
                # aimed at this task (a server or test shutting the socket down).
                await asyncio.wait({worker})
                await self._source.stop()

    def _forget_topics(self, conn: Subscriber) -> None:
        for topic in list(conn.topics):
            self._remove(conn, topic)

    def _remove(self, conn: Subscriber, topic: str) -> None:
        conn.topics.pop(topic, None)
        followers = self._topics.get(topic)
        if followers is not None:
            followers.discard(conn)
            if not followers:
                del self._topics[topic]

    def _drop(self, conn: Subscriber, topic: str) -> None:
        if topic in conn.topics:
            self._remove(conn, topic)
            conn.push(unsubscribed(topic))

    # --- subscriptions -------------------------------------------------------------------------

    async def _pact_of(self, user_id: UUID, kind: str, target: UUID) -> UUID | None:
        if kind == PACT_TOPIC:
            return target if await self._access.can_follow_pact(user_id, target) else None
        return await self._access.session_pact(user_id, target)

    async def subscribe(self, conn: Subscriber, kind: str, target: UUID) -> Frame | None:
        """Follow ``pact:<target>`` or ``session:<target>``: ``None`` when followed, else the
        ``LIMIT`` or the one ``NOT_FOUND`` frame (the same for every cause)."""
        topic = pact_topic(target) if kind == PACT_TOPIC else session_topic(target)
        async with self._serial:
            if topic in conn.topics:
                return None
            if len(conn.topics) >= self.settings.ws_max_subscriptions:
                return LIMIT
            if not await self._access.user_open(conn.user_id):
                # an erasure handled between auth and register found no socket to close
                self._forget_topics(conn)
                conn.close(CLOSE_AUTH)
                return NOT_FOUND
            pact_id = await self._pact_of(conn.user_id, kind, target)
            if pact_id is None:
                return NOT_FOUND
            if conn not in self._by_user.get(conn.user_id, ()):
                return NOT_FOUND  # closed meanwhile (evicted, erased)
            conn.topics[topic] = pact_id
            self._topics.setdefault(topic, set()).add(conn)
        return None

    def unsubscribe(self, conn: Subscriber, topic: str) -> None:
        self._remove(conn, topic)

    # --- fan-out -------------------------------------------------------------------------------

    async def _work(self, queue: asyncio.Queue[str | _Gap]) -> None:
        while True:
            item = await queue.get()
            try:
                async with self._serial:
                    await self._handle(item)
            except Exception as err:  # one bad payload never stops the hub
                self.dropped[type(err).__name__] += 1
                logger.warning("live payload not handled: %s", type(err).__name__)

    async def _handle(self, item: str | _Gap) -> None:
        if isinstance(item, _Gap):
            # fail closed (F-M4): a block or an erasure lost in the gap still drops and closes
            await self._recheck_all(self.connections())
            for conn in self.connections():
                conn.push(RESYNC)  # a no-op on a socket the re-check closed
            return
        signal = decode(item)
        if signal is None:
            self.dropped["malformed"] += 1
        elif isinstance(signal, LiveSignal):
            self._fan_out(signal)
        else:
            await self._recheck(signal)

    def _fan_out(self, signal: LiveSignal) -> None:
        targets: dict[Subscriber, None] = {}
        for topic in signal.topics:
            for conn in self._topics.get(topic, ()):
                targets.setdefault(conn, None)
        frame = signal.frame
        ended = None
        if frame.get("status") in TERMINAL_STATUSES:
            ended = session_topic(UUID(frame["session_id"]))
        for conn in targets:
            conn.push(frame)
            if ended is not None:
                self._drop(conn, ended)

    async def _recheck(self, signal: AccessSignal) -> None:
        conns: dict[Subscriber, None] = {}
        for user_id in sorted(signal.user_ids):
            for conn in self._by_user.get(user_id, ()):
                conns.setdefault(conn, None)
        for conn in self.connections():
            if any(pact in signal.pact_ids for pact in conn.topics.values()):
                conns.setdefault(conn, None)
        await self._recheck_all(conns)

    async def _recheck_all(self, conns: Iterable[Subscriber]) -> None:
        for conn in list(conns):
            try:
                await self._recheck_one(conn)
            except Exception as err:  # fail closed: an unanswered re-check never keeps a follow
                self.dropped[f"recheck:{type(err).__name__}"] += 1
                logger.warning("live re-check failed, connection closed: %s", type(err).__name__)
                self._forget_topics(conn)
                conn.close(CLOSE_UNAVAILABLE)

    async def _recheck_one(self, conn: Subscriber) -> None:
        if not await self._access.user_open(conn.user_id):
            self._forget_topics(conn)
            conn.close(CLOSE_AUTH)
            return
        for topic in list(conn.topics):
            kind, _, raw = topic.partition(":")
            if kind not in (PACT_TOPIC, SESSION_TOPIC):
                self._drop(conn, topic)
            elif await self._pact_of(conn.user_id, kind, UUID(raw)) is None:
                self._drop(conn, topic)
