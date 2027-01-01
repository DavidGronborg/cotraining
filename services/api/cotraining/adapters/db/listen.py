"""The live channel's ``LISTEN`` connection: one per API replica (W14e, wp4-live-channel; ADR-02).

``PgListener`` implements ``cotraining.app.ports.NotificationSource``. ``start`` takes one
connection from the engine's pool and, on its asyncpg driver connection, ``LISTEN``s on the live
channel (``add_listener``); asyncpg calls the callback on this event loop for every notification
committed by any replica's command or by a job. A supervisor task probes the connection every
``ws_listen_retry_seconds``; when it is lost, it reconnects after the same interval and then calls
``on_gap``, because a notification sent while no connection listened is lost (the hub answers with
a ``resync`` frame, and the client reads the state over HTTP). ``stop`` removes the listener and
returns the connection. Payload text is never logged; a failure logs its exception class only.

PATTERNS section 8 budgets the pool as "5 + 1 listener per replica"; the hub starts the listener on
its first socket and stops it on its last, so a replica with no socket holds no extra connection.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import Callable
from typing import Any

from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from cotraining.app.live.signals import LIVE_CHANNEL
from cotraining.settings import DEFAULTS, Settings

logger = logging.getLogger(__name__)

_PROBE = "SELECT 1"


class PgListener:
    """``LISTEN`` on ``channel`` over one connection of ``engine``, with probe and retry."""

    def __init__(
        self, engine: AsyncEngine, settings: Settings = DEFAULTS, channel: str = LIVE_CHANNEL
    ) -> None:
        self._engine = engine
        self._interval = settings.ws_listen_retry_seconds
        self._channel = channel
        self._connection: AsyncConnection | None = None
        self._driver: Any = None
        self._supervisor: asyncio.Task[None] | None = None
        self._on_payload: Callable[[str], None] | None = None
        self._on_gap: Callable[[], None] | None = None

    @property
    def listening(self) -> bool:
        return self._driver is not None

    def _callback(self, _conn: object, _pid: int, _channel: str, payload: str) -> None:
        on_payload = self._on_payload
        if on_payload is not None:
            on_payload(payload)

    async def _open(self) -> None:
        connection = await self._engine.connect()
        try:
            raw = await connection.get_raw_connection()
            driver = raw.driver_connection
            if driver is None:
                raise RuntimeError("the engine's connection has no driver connection")
            await driver.add_listener(self._channel, self._callback)
        except BaseException:
            await connection.close()
            raise
        self._connection, self._driver = connection, driver

    async def _close(self) -> None:
        connection, driver = self._connection, self._driver
        self._connection, self._driver = None, None
        # Each step is bounded: on a lost session a call may never answer.
        if driver is not None:
            with contextlib.suppress(Exception):
                async with asyncio.timeout(self._interval):
                    await driver.remove_listener(self._channel, self._callback)
        if connection is not None:
            with contextlib.suppress(Exception):
                async with asyncio.timeout(self._interval):
                    await connection.invalidate()  # a LISTEN session never returns to the pool
            with contextlib.suppress(Exception):
                async with asyncio.timeout(self._interval):
                    await connection.close()

    async def _alive(self) -> bool:
        driver = self._driver
        if driver is None or driver.is_closed():
            return False
        try:
            async with asyncio.timeout(self._interval):
                await driver.fetchval(_PROBE)
        except Exception as err:  # any failure means the session is gone
            logger.warning("live listener probe failed: %s", type(err).__name__)
            return False
        return True

    async def _supervise(self) -> None:
        while True:
            await asyncio.sleep(self._interval)
            if await self._alive():
                continue
            await self._close()
            while self._driver is None:
                try:
                    await self._open()
                except Exception as err:  # retried after the interval
                    logger.warning("live listener reconnect failed: %s", type(err).__name__)
                    await asyncio.sleep(self._interval)
            on_gap = self._on_gap
            if on_gap is not None:
                on_gap()

    async def start(self, on_payload: Callable[[str], None], on_gap: Callable[[], None]) -> None:
        """``LISTEN`` now; raises when the first connection fails (the hub refuses the socket)."""
        if self._supervisor is not None:
            return
        self._on_payload, self._on_gap = on_payload, on_gap
        await self._open()
        self._supervisor = asyncio.create_task(self._supervise())

    async def stop(self) -> None:
        supervisor, self._supervisor = self._supervisor, None
        if supervisor is not None:
            supervisor.cancel()
            await asyncio.wait({supervisor})  # never swallows a cancellation aimed at the caller
        await self._close()
        self._on_payload, self._on_gap = None, None
