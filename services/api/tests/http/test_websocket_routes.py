"""Every WebSocket route of the app is ``/v1/live`` or the S-2 echo (W14e, wp4-live-channel).

The route enumerations of ``test_openapi_auth.py``, ``test_pact_membership.py`` and
``test_erasure_access.py`` iterate ``APIRoute`` only, and a WebSocket route is not in the schema,
so a new socket could skip both the first-frame auth and the membership check unseen. This test
fails on any WebSocket route outside the two known ones: a new one is added here with its reason.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from fastapi import FastAPI, WebSocket
from fastapi.routing import APIWebSocketRoute
from starlette.routing import WebSocketRoute

from tests.app.identity_support import World
from tests.http.conftest import app_for

KNOWN = {
    "/v1/live": "the live channel: first-frame auth, membership per subscription (W14e)",
    "/spike/s2/ws": "the S-2 spike's synthetic echo: flag-gated, holds nothing (W8)",
}


def _websocket_routes(routes: Iterable[object]) -> Iterator[WebSocketRoute | APIWebSocketRoute]:
    """Every WebSocket route under ``routes``, also inside an included router (FastAPI 0.168
    wraps those in an object whose ``original_router`` holds them, as ``test_pact_membership``
    walks them; no router here has a prefix)."""
    for route in routes:
        if isinstance(route, WebSocketRoute | APIWebSocketRoute):
            yield route
        inner = getattr(route, "original_router", None)
        if inner is not None:
            yield from _websocket_routes(inner.routes)


def websocket_paths(app: FastAPI) -> set[str]:
    return {route.path for route in _websocket_routes(app.routes)}


def test_every_websocket_route_is_a_known_one() -> None:
    assert websocket_paths(app_for(World())) == set(KNOWN)


def test_the_enumeration_sees_a_new_websocket_route() -> None:
    app = app_for(World())

    @app.websocket("/v1/unguarded")
    async def unguarded(websocket: WebSocket) -> None:  # the negative control
        await websocket.close()

    assert websocket_paths(app) - set(KNOWN) == {"/v1/unguarded"}
