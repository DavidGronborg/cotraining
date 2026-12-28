"""Spike S-2's synthetic WebSocket echo (W8, wp4-spike-s2-hosted; docs/spikes/S-2.md).

``/spike/s2/ws`` exists only to measure whether an open WebSocket survives the Container Apps
ingress across idle periods and keeps a min-0 api replica up (S-2, E4-0). It is not the product
socket ``/v1/live`` (WP8) and not WP4 implementation: D6 allows it as a spike (W8 spike-s2
decision 1; ARCH-EVALUATION section 8, which David confirms at the WP4 gate).

- Refused unless ``COTRAINING_SPIKE_S2=on`` (``cotraining.adapters.spike``): the handshake is closed
  before it is accepted, so with the flag off nothing is served. A real client sees that as an HTTP
  403 handshake rejection; only Starlette's in-process ``TestClient`` reports it as close code 1008.
- Echoes text frames that start with ``synthetic-s2:`` and are at most
  ``spike_s2_frame_max_bytes`` UTF-8 bytes, unchanged. A frame without the prefix closes with 1008,
  an oversize one with 1009, a binary one with 1003.
- At most ``spike_s2_connections_max`` open per process (1013 beyond it; a place is taken before the
  awaited ``accept()``, so concurrent handshakes cannot pass the check together) and
  ``spike_s2_connection_max_seconds`` per connection (then 1000).
- No authentication (W8 spike-s2 decision 2: it holds and stores nothing), no logging of frame
  contents, no clock read, no database, no container. A WebSocket route is not in the OpenAPI
  schema, so the contract does not change.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable

from fastapi import APIRouter, WebSocket
from starlette import status

from cotraining.adapters.spike import spike_s2_enabled
from cotraining.settings import Settings

SYNTHETIC_PREFIX = "synthetic-s2:"
DURATION_CAP_REASON = "spike-s2 duration cap"
SETTINGS_PROVIDER: Callable[[], Settings] = Settings
"""Where the route reads its caps; tests replace it."""

router = APIRouter()
_open = 0


def open_connections() -> int:
    """Spike sockets open in this process."""
    return _open


@router.websocket("/spike/s2/ws")
async def spike_s2_echo(websocket: WebSocket) -> None:
    """Echo synthetic text frames while the S-2 flag is on; refuse everything else."""
    global _open
    if not spike_s2_enabled():
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    settings = SETTINGS_PROVIDER()
    if _open >= settings.spike_s2_connections_max:
        await websocket.close(code=status.WS_1013_TRY_AGAIN_LATER)
        return
    _open += 1
    try:
        await websocket.accept()
        async with asyncio.timeout(settings.spike_s2_connection_max_seconds):
            await _echo(websocket, settings)
    except TimeoutError:
        await websocket.close(code=status.WS_1000_NORMAL_CLOSURE, reason=DURATION_CAP_REASON)
    finally:
        _open -= 1


async def _echo(websocket: WebSocket, settings: Settings) -> None:
    while True:
        message = await websocket.receive()
        if message["type"] == "websocket.disconnect":
            return
        text = message.get("text")
        if text is None:
            await websocket.close(code=status.WS_1003_UNSUPPORTED_DATA)
            return
        if not text.startswith(SYNTHETIC_PREFIX):
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
        if len(text.encode("utf-8")) > settings.spike_s2_frame_max_bytes:
            await websocket.close(code=status.WS_1009_MESSAGE_TOO_BIG)
            return
        await websocket.send_text(text)
