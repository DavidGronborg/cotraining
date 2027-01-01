"""``/v1/live`` over a real uvicorn upgrade (W14e, wp4-live-channel; the pattern of
``test_spike_s2_uvicorn.py``).

uvicorn runs in-process on ``127.0.0.1`` with port 0 and ``ws_max_size`` from the settings, as
``cotraining.entrypoints`` passes it, and the ``websockets`` client connects: auth, subscribe, a
frame for a session started on the fakes, the library-level 1009 for a frame above
``ws_max_frame_bytes`` (refused before the app reads it), and the S-2 echo answering as before in
the same server. The 1009 is told apart from the app's own size check by its close reason: the
``websockets`` protocol under uvicorn closes with ``frame exceeds limit of <n> bytes``, while
``LiveConnection`` closes with no reason. A control server left at the library's 16 MiB default
shows the app's own 1009 with the empty reason, so the assertion fails without ``ws_max_size``.
Loopback only; synthetic users and frames.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import pytest
import uvicorn
import websockets.asyncio.client
import websockets.exceptions

from cotraining.adapters.spike import SPIKE_S2_ENV
from cotraining.http.live import PATH
from tests.app.checkin_support import first_session
from tests.app.live_support import FAST, Cast, LiveWorld, cast_of, start_first
from tests.http.conftest import app_for

WAIT_SECONDS = 10
CLIENT_SECONDS = 5
LIBRARY_DEFAULT_MAX_SIZE = 16 * 1024 * 1024  # uvicorn's ws_max_size when none is passed


@asynccontextmanager
async def _serve(ws_max_size: int) -> AsyncIterator[tuple[LiveWorld, Cast, int]]:
    world = LiveWorld()
    cast = await cast_of(world)
    config = uvicorn.Config(
        app_for(world),
        host="127.0.0.1",
        port=0,
        log_level="warning",
        lifespan="off",
        ws_max_size=ws_max_size,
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
        yield world, cast, port
    finally:
        server.should_exit = True
        async with asyncio.timeout(WAIT_SECONDS):
            await task


@pytest.fixture
async def served() -> AsyncIterator[tuple[LiveWorld, Cast, int]]:
    async with _serve(FAST.ws_max_frame_bytes) as running:
        yield running


async def _recv(ws: websockets.asyncio.client.ClientConnection) -> object:
    return json.loads(await asyncio.wait_for(ws.recv(), CLIENT_SECONDS))


async def test_auth_subscribe_and_a_committed_frame_over_uvicorn(
    served: tuple[LiveWorld, Cast, int],
) -> None:
    world, cast, port = served
    pair = cast.pair
    session = first_session(world, pair.a)
    async with websockets.asyncio.client.connect(
        f"ws://127.0.0.1:{port}{PATH}", open_timeout=CLIENT_SECONDS
    ) as ws:
        await ws.send(json.dumps({"type": "auth", "token": world.token(pair.b)}))
        assert await _recv(ws) == {"type": "ready"}
        await ws.send(json.dumps({"type": "subscribe", "session_id": str(session.id)}))
        await ws.send(json.dumps({"type": "ping"}))
        assert await _recv(ws) == {"type": "pong"}
        await start_first(world, pair.a)
        assert await _recv(ws) == {
            "type": "session.state",
            "session_id": str(session.id),
            "pact_id": str(pair.pact_id),
            "status": "live",
        }


async def _oversize_close(served: tuple[LiveWorld, Cast, int]) -> tuple[int, str]:
    """Authenticate, send one frame above ``ws_max_frame_bytes``; the close code and reason."""
    world, cast, port = served
    async with websockets.asyncio.client.connect(
        f"ws://127.0.0.1:{port}{PATH}", open_timeout=CLIENT_SECONDS
    ) as ws:
        await ws.send(json.dumps({"type": "auth", "token": world.token(cast.pair.a)}))
        assert await _recv(ws) == {"type": "ready"}
        await ws.send("x" * (FAST.ws_max_frame_bytes + 1))
        with pytest.raises(websockets.exceptions.ConnectionClosed) as closed:
            await asyncio.wait_for(ws.recv(), CLIENT_SECONDS)
    assert closed.value.rcvd is not None
    return closed.value.rcvd.code, closed.value.rcvd.reason


async def test_a_frame_above_the_cap_closes_1009_at_the_library(
    served: tuple[LiveWorld, Cast, int],
) -> None:
    code, reason = await _oversize_close(served)
    assert code == 1009
    # Only the library writes a reason; LiveConnection's own 1009 carries none.
    assert reason == f"frame exceeds limit of {FAST.ws_max_frame_bytes} bytes"


async def test_without_ws_max_size_the_app_closes_1009_itself() -> None:
    """The control: at the library default the frame reaches the app, which closes it with no
    reason. The library assertion above fails on such a server."""
    async with _serve(LIBRARY_DEFAULT_MAX_SIZE) as running:
        assert await _oversize_close(running) == (1009, "")


async def test_the_s2_echo_still_answers_in_the_same_server(
    served: tuple[LiveWorld, Cast, int], monkeypatch: pytest.MonkeyPatch
) -> None:
    _, _, port = served
    monkeypatch.setenv(SPIKE_S2_ENV, "on")
    async with websockets.asyncio.client.connect(
        f"ws://127.0.0.1:{port}/spike/s2/ws", open_timeout=CLIENT_SECONDS
    ) as ws:
        await ws.send("synthetic-s2:ping")
        assert await asyncio.wait_for(ws.recv(), CLIENT_SECONDS) == "synthetic-s2:ping"
