"""Spike S-2's echo over a real uvicorn upgrade (W9, wp4-s2-ws-dep; docs/spikes/S-2.md).

``test_spike_s2.py`` drives the route through Starlette's ``TestClient``, which needs no WebSocket
library, so it passes whether or not uvicorn can serve an upgrade. These tests start uvicorn
in-process on ``127.0.0.1`` with port 0 (the OS picks a free port), connect with the
``websockets`` client and prove the hosted api's path: uvicorn picks a WebSocket protocol (it
needs ``websockets`` from ``uv.lock``), echoes a synthetic frame with the flag on and answers the
upgrade with HTTP 403 while the flag is not on. Loopback only; every frame is synthetic.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

import pytest
import uvicorn
import websockets.asyncio.client
import websockets.exceptions

from cotraining.adapters.spike import SPIKE_S2_ENV
from cotraining.http import spike_s2
from tests.app.identity_support import World
from tests.http.conftest import app_for

PATH = "/spike/s2/ws"
FRAME = "synthetic-s2:ping"
WAIT_SECONDS = 10
CLIENT_SECONDS = 5
NO_LIBRARY = (
    "uvicorn found no WebSocket library: websockets must be in services/api/uv.lock (wp4-s2-ws-dep)"
)


@pytest.fixture
async def served() -> AsyncIterator[tuple[uvicorn.Config, int]]:
    config = uvicorn.Config(
        app_for(World()), host="127.0.0.1", port=0, log_level="warning", lifespan="off"
    )
    server = uvicorn.Server(config)
    task = asyncio.create_task(server.serve())
    async with asyncio.timeout(WAIT_SECONDS):
        while not server.started:
            if task.done():
                task.result()
                raise RuntimeError("uvicorn stopped before it started")
            await asyncio.sleep(0.01)
    port = server.servers[0].sockets[0].getsockname()[1]
    try:
        yield config, port
    finally:
        server.should_exit = True
        async with asyncio.timeout(WAIT_SECONDS):
            await task


async def _no_open_connections() -> None:
    async with asyncio.timeout(CLIENT_SECONDS):
        while spike_s2.open_connections() != 0:
            await asyncio.sleep(0.01)


async def test_uvicorn_echoes_a_synthetic_frame_over_a_real_upgrade(
    served: tuple[uvicorn.Config, int], monkeypatch: pytest.MonkeyPatch
) -> None:
    config, port = served
    monkeypatch.setenv(SPIKE_S2_ENV, "on")
    assert config.ws_protocol_class is not None, NO_LIBRARY
    async with websockets.asyncio.client.connect(
        f"ws://127.0.0.1:{port}{PATH}", open_timeout=CLIENT_SECONDS
    ) as ws:
        await ws.send(FRAME)
        assert await asyncio.wait_for(ws.recv(), CLIENT_SECONDS) == FRAME
    await _no_open_connections()


@pytest.mark.parametrize("flag", [None, "off"])
async def test_uvicorn_refuses_the_upgrade_while_the_flag_is_not_on(
    served: tuple[uvicorn.Config, int], monkeypatch: pytest.MonkeyPatch, flag: str | None
) -> None:
    _, port = served
    if flag is None:
        monkeypatch.delenv(SPIKE_S2_ENV, raising=False)
    else:
        monkeypatch.setenv(SPIKE_S2_ENV, flag)
    with pytest.raises(websockets.exceptions.InvalidStatus) as refused:
        async with websockets.asyncio.client.connect(
            f"ws://127.0.0.1:{port}{PATH}", open_timeout=CLIENT_SECONDS
        ):
            pass
    assert refused.value.response.status_code == 403
    assert spike_s2.open_connections() == 0
