"""``/v1/live``: the live channel's WebSocket (W14e, wp4-live-channel; E4-6, ARCHITECTURE 4).

A hint channel for a live session; REST is the truth. After any reconnect the client reads the
current state over HTTP (``GET /v1/sessions/{session_id}``,
``GET /v1/pacts/{pact_id}/weeks/current``, ``GET /v1/pacts/{pact_id}/timeline``); no replay.

The route takes the container like ``deps.get_container`` and closes with 1013 before the accept
when the graph is unconfigured or has no hub (``Container.live``). After the accept the first frame
must authenticate (``cotraining.app.live.protocol``): the token is checked with
``AccessTokenService.verify_with_expiry`` and ``IdentityService.access_open``, as ``current_user``
checks a bearer header, and a refusal of either is the one auth close. The protocol, the limits,
the membership check per subscription and the close codes live in ``cotraining.app.live``;
``services/api/AGENTS.md`` ("Live channel") documents them. A WebSocket route is not in the OpenAPI
schema; ``tests/http/test_websocket_routes.py`` allows only this route and the S-2 echo. Nothing
here logs a frame or a token (``CrashReportMiddleware`` passes WebSocket scopes through).
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, WebSocket

from cotraining.adapters.auth.jwt_tokens import InvalidAccessToken
from cotraining.app.live.hub import CLOSE_UNAVAILABLE, Frame
from cotraining.app.live.protocol import Authenticate, BinaryFrame, LiveConnection
from cotraining.composition import Container, ServiceUnavailable

PATH = "/v1/live"

router = APIRouter()


class StarletteSocket:
    """``cotraining.app.live.protocol.LiveSocket`` over an accepted Starlette ``WebSocket``."""

    def __init__(self, websocket: WebSocket) -> None:
        self._websocket = websocket

    async def receive_text(self) -> str | None:
        message = await self._websocket.receive()
        if message["type"] == "websocket.disconnect":
            return None
        text = message.get("text")
        if text is None:
            raise BinaryFrame
        return str(text)

    async def send_json(self, frame: Frame) -> None:
        await self._websocket.send_json(dict(frame))

    async def close(self, code: int) -> None:
        await self._websocket.close(code=code)


def _authenticator(container: Container) -> Authenticate:
    async def authenticate(token: str) -> tuple[UUID, datetime] | None:
        try:
            user_id, expires_at = container.access_tokens.verify_with_expiry(token)
        except InvalidAccessToken:
            return None
        if not await container.identity.access_open(user_id):
            return None
        return user_id, expires_at

    return authenticate


@router.websocket(PATH)
async def live(websocket: WebSocket) -> None:
    """The live channel: first-frame auth, per-subscription membership, ids and states only."""
    provider = websocket.app.state.container_provider
    try:
        container: Container = provider()
    except ServiceUnavailable:
        await websocket.close(code=CLOSE_UNAVAILABLE)
        return
    hub = container.live
    if hub is None:
        await websocket.close(code=CLOSE_UNAVAILABLE)
        return
    await websocket.accept()
    connection = LiveConnection(StarletteSocket(websocket), hub, _authenticator(container))
    await connection.serve()
