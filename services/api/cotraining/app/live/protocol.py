"""One live socket's protocol, transport-free (W14e, wp4-live-channel; ARCHITECTURE 4, T6, T11).

``LiveConnection.serve`` runs one accepted socket behind the small ``LiveSocket`` protocol
(``cotraining.http.live`` adapts Starlette's ``WebSocket``):

1. **Auth by the first frame** within ``ws_auth_timeout_seconds``: exactly
   ``{"type": "auth", "token": "<access token>"}``, never a URL or query (T6). A timeout, any other
   frame, a bad, admin or expired token and a user whose erasure is requested close with
   ``CLOSE_AUTH``. Then ``ready``; the socket closes with ``CLOSE_AUTH`` when the token expires.
2. **Client frames**, each a JSON object of exactly these keys: ``ping`` (answered ``pong``),
   ``subscribe`` and ``unsubscribe`` with one ``pact_id`` or ``session_id``, and ``moment.ack``
   with a ``moment_id`` (accepted, no effect until the moment job exists). A refused subscribe is
   the one ``not_found`` error frame whatever the cause, and the socket stays open; past
   ``ws_max_subscriptions`` it is ``error {code: "limit"}``.
3. **Limits (T11)**: a frame above ``ws_max_frame_bytes`` closes ``CLOSE_TOO_BIG`` (uvicorn's
   ``ws_max_size`` refuses it first, before the app reads it); more than ``ws_rate_frames`` frames
   in ``ws_rate_window_seconds``, a binary frame, non-JSON or an unknown frame close
   ``CLOSE_POLICY``; ``ws_idle_seconds`` without a client frame (the heartbeat is the client's
   ``ping`` every ``ws_heartbeat_seconds``) closes ``CLOSE_IDLE``.

Every outgoing frame goes through one queue and one writer task, in order, so a frame the hub
pushes before a ``pong`` is sent before it. The token and frame text are never logged.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
from collections import deque
from collections.abc import Awaitable, Callable, Mapping
from datetime import datetime
from typing import Protocol
from uuid import UUID

from cotraining.app.live.hub import (
    CLOSE_AUTH,
    CLOSE_IDLE,
    CLOSE_POLICY,
    CLOSE_TOO_BIG,
    CLOSE_UNAVAILABLE,
    NOT_FOUND,
    PONG,
    READY,
    Frame,
    LiveHub,
    unsubscribed,
)
from cotraining.app.live.signals import PACT_TOPIC, SESSION_TOPIC, pact_topic, session_topic

AUTH = "auth"
PING = "ping"
SUBSCRIBE = "subscribe"
UNSUBSCRIBE = "unsubscribe"
MOMENT_ACK = "moment.ack"
_TARGET_KEYS = {"pact_id": PACT_TOPIC, "session_id": SESSION_TOPIC}

type Authenticate = Callable[[str], Awaitable[tuple[UUID, datetime] | None]]
"""A token to its user id and expiry, or ``None`` for any refusal (bad, admin, expired, erased)."""


class BinaryFrame(Exception):
    """The peer sent a binary frame; the channel is text only."""


class LiveSocket(Protocol):
    """An accepted socket."""

    async def receive_text(self) -> str | None:
        """The next text frame; ``None`` once the peer has gone; ``BinaryFrame`` for bytes."""
        ...

    async def send_json(self, frame: Frame) -> None: ...

    async def close(self, code: int) -> None: ...


class _Close:
    pass


_CLOSE = _Close()


def _object(text: str) -> Mapping[str, object] | None:
    try:
        value = json.loads(text)
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def _target(frame: Mapping[str, object]) -> tuple[str, str] | None:
    """The ``(kind, raw id)`` of a subscribe or unsubscribe frame of exactly two keys."""
    keys = set(frame) - {"type"}
    if len(keys) != 1:
        return None
    (key,) = keys
    kind, raw = _TARGET_KEYS.get(key), frame[key]
    if kind is None or not isinstance(raw, str):
        return None
    return kind, raw


def _uuid(raw: str) -> UUID | None:
    try:
        return UUID(raw)
    except ValueError:
        return None


class LiveConnection:
    """One authenticated socket on the hub."""

    def __init__(self, socket: LiveSocket, hub: LiveHub, authenticate: Authenticate) -> None:
        self._socket = socket
        self._hub = hub
        self._authenticate = authenticate
        self._settings = hub.settings
        self._user_id: UUID | None = None
        self._topics: dict[str, UUID] = {}
        self._outbox: asyncio.Queue[Frame | _Close] = asyncio.Queue()
        self._close_code: int | None = None
        self._peer_gone = False
        self._sent: deque[float] = deque()

    # --- the hub's view ------------------------------------------------------------------------

    @property
    def user_id(self) -> UUID:
        if self._user_id is None:
            raise RuntimeError("not authenticated")
        return self._user_id

    @property
    def topics(self) -> dict[str, UUID]:
        return self._topics

    def push(self, frame: Frame) -> None:
        if self._close_code is None:
            self._outbox.put_nowait(frame)

    def close(self, code: int) -> None:
        if self._close_code is None:
            self._close_code = code
            self._outbox.put_nowait(_CLOSE)

    # --- serving -------------------------------------------------------------------------------

    def _too_big(self, text: str) -> bool:
        return len(text.encode("utf-8")) > self._settings.ws_max_frame_bytes

    async def _first_frame(self) -> tuple[UUID, datetime] | int | None:
        """The authenticated user and expiry, a close code, or ``None`` when the peer left."""
        try:
            async with asyncio.timeout(self._settings.ws_auth_timeout_seconds):
                text = await self._socket.receive_text()
        except TimeoutError:
            return CLOSE_AUTH
        except BinaryFrame:
            return CLOSE_AUTH
        if text is None:
            return None
        if self._too_big(text):
            return CLOSE_TOO_BIG
        frame = _object(text)
        if frame is None or set(frame) != {"type", "token"} or frame["type"] != AUTH:
            return CLOSE_AUTH
        token = frame["token"]
        if not isinstance(token, str) or not token:
            return CLOSE_AUTH
        found = await self._authenticate(token)
        return CLOSE_AUTH if found is None else found

    async def _end(self, code: int) -> None:
        with contextlib.suppress(Exception):
            await self._socket.close(code)

    async def serve(self) -> None:
        """Authenticate, register, serve until a close, then unregister."""
        first = await self._first_frame()
        if first is None:
            return
        if isinstance(first, int):
            await self._end(first)
            return
        self._user_id, expires_at = first
        if not await self._hub.register(self):
            await self._end(CLOSE_UNAVAILABLE)
            return
        try:
            self.push(READY)
            await self._run(expires_at)
        finally:
            # Shielded: a cancelled serve (a shutdown) still leaves the registry consistent.
            await asyncio.shield(self._hub.unregister(self))

    async def _run(self, expires_at: datetime) -> None:
        remaining = (expires_at - self._hub.clock.now()).total_seconds()
        reader = asyncio.create_task(self._read())
        writer = asyncio.create_task(self._write())
        expiry = asyncio.create_task(asyncio.sleep(max(remaining, 0)))
        try:
            done, _ = await asyncio.wait(
                {reader, writer, expiry}, return_when=asyncio.FIRST_COMPLETED
            )
            if expiry in done:
                self.close(CLOSE_AUTH)
            if not self._peer_gone and not writer.done():
                # Flush what was queued before the close, bounded by one heartbeat. A reader
                # that failed unexpectedly chose no code: the socket closes as unavailable.
                self.close(CLOSE_UNAVAILABLE)
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(
                        asyncio.shield(writer), self._settings.ws_heartbeat_seconds
                    )
        finally:
            for task in (reader, writer, expiry):
                task.cancel()
            await asyncio.gather(reader, writer, expiry, return_exceptions=True)
        if not self._peer_gone and self._close_code is not None:
            await self._end(self._close_code)

    async def _write(self) -> None:
        while True:
            item = await self._outbox.get()
            if isinstance(item, _Close):
                return
            try:
                await self._socket.send_json(item)
            except Exception:  # the peer has gone
                self._peer_gone = True
                return

    def _rate_exceeded(self) -> bool:
        now = asyncio.get_running_loop().time()
        window = self._settings.ws_rate_window_seconds
        while self._sent and now - self._sent[0] >= window:
            self._sent.popleft()
        self._sent.append(now)
        return len(self._sent) > self._settings.ws_rate_frames

    async def _read(self) -> None:
        while self._close_code is None:
            try:
                async with asyncio.timeout(self._settings.ws_idle_seconds):
                    text = await self._socket.receive_text()
            except TimeoutError:
                self.close(CLOSE_IDLE)
                return
            except BinaryFrame:
                self.close(CLOSE_POLICY)
                return
            if text is None:
                self._peer_gone = True
                return
            if self._too_big(text):
                self.close(CLOSE_TOO_BIG)
                return
            if self._rate_exceeded():
                self.close(CLOSE_POLICY)
                return
            frame = _object(text)
            if frame is None or not await self._dispatch(frame):
                self.close(CLOSE_POLICY)
                return

    async def _dispatch(self, frame: Mapping[str, object]) -> bool:
        """Handle one client frame; ``False`` for a protocol violation."""
        kind = frame.get("type")
        if kind == PING and set(frame) == {"type"}:
            self.push(PONG)
            return True
        if kind == MOMENT_ACK and set(frame) == {"type", "moment_id"}:
            return isinstance(frame["moment_id"], str)
        if kind not in (SUBSCRIBE, UNSUBSCRIBE):
            return False
        target = _target(frame)
        if target is None:
            return False
        topic_kind, raw = target
        parsed = _uuid(raw)
        if parsed is None:
            self.push(NOT_FOUND)
            return True
        if kind == SUBSCRIBE:
            refused = await self._hub.subscribe(self, topic_kind, parsed)
            if refused is not None:
                self.push(refused)
            return True
        topic = pact_topic(parsed) if topic_kind == PACT_TOPIC else session_topic(parsed)
        self._hub.unsubscribe(self, topic)
        self.push(unsubscribed(topic))
        return True
