"""``/v1/live`` through the app (W14e, wp4-live-channel; E4-6, ARCHITECTURE 4, T6, T11).

Starlette's ``TestClient`` drives the route on a ``LiveWorld``: the container lookup, the 1013
close before the accept, first-frame auth, the limits at the route, and a frame for a session
started through ``POST /v1/sessions/{session_id}/start``. The protocol's full case list is in
``tests/app/test_live_hub.py``; the frame IDOR matrix in ``test_live_idor.py``.
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from starlette import status
from starlette.testclient import WebSocketTestSession
from starlette.websockets import WebSocketDisconnect

from cotraining.app.live.hub import (
    CLOSE_AUTH,
    CLOSE_EVICTED,
    CLOSE_POLICY,
    CLOSE_TOO_BIG,
    CLOSE_UNAVAILABLE,
)
from cotraining.composition import ServiceUnavailable
from cotraining.http import create_app
from cotraining.http.live import PATH
from tests.app.checkin_support import first_session
from tests.app.identity_support import World
from tests.app.live_support import FAST, Cast, LiveWorld, cast_of
from tests.http.conftest import app_for, container_for


@pytest.fixture
def lworld() -> LiveWorld:
    return LiveWorld()


@pytest.fixture
def cast(lworld: LiveWorld) -> Cast:
    return asyncio.run(cast_of(lworld))


@pytest.fixture
def api(lworld: LiveWorld) -> Iterator[TestClient]:
    container = container_for(lworld)
    with TestClient(create_app(lambda: container)) as test_client:
        yield test_client


def _headers(world: LiveWorld, user: object) -> dict[str, str]:
    return {"Authorization": f"Bearer {world.access.issue(user)}"}  # type: ignore[arg-type]


def _ready(ws: WebSocketTestSession, token: str) -> None:
    ws.send_json({"type": "auth", "token": token})
    assert ws.receive_json() == {"type": "ready"}


def _subscribe(ws: WebSocketTestSession, **target: str) -> Any:
    """The refusal frame, or ``None`` when the subscription holds (FIFO ping)."""
    ws.send_json({"type": "subscribe", **target})
    ws.send_json({"type": "ping"})
    first = ws.receive_json()
    if first == {"type": "pong"}:
        return None
    assert ws.receive_json() == {"type": "pong"}
    return first


def _quiet(ws: WebSocketTestSession) -> None:
    ws.send_json({"type": "ping"})
    assert ws.receive_json() == {"type": "pong"}


def _closed(ws: WebSocketTestSession) -> int:
    with pytest.raises(WebSocketDisconnect) as closed:
        ws.receive_json()
    return closed.value.code


def test_an_unconfigured_service_closes_1013_before_the_accept() -> None:
    def unavailable() -> Any:
        raise ServiceUnavailable("RuntimeError")

    with TestClient(create_app(unavailable)) as client:
        with pytest.raises(WebSocketDisconnect) as refused:
            with client.websocket_connect(PATH):
                pass
    assert refused.value.code == CLOSE_UNAVAILABLE == status.WS_1013_TRY_AGAIN_LATER


def test_a_container_without_a_hub_closes_1013() -> None:
    with TestClient(app_for(World())) as client:
        with pytest.raises(WebSocketDisconnect) as refused:
            with client.websocket_connect(PATH):
                pass
    assert refused.value.code == CLOSE_UNAVAILABLE


def test_the_route_is_not_in_the_schema(api: TestClient) -> None:
    paths = api.app.openapi()["paths"]  # type: ignore[attr-defined]
    assert PATH not in paths
    assert all(not p.startswith("/v1/live") for p in paths)


def test_auth_ready_ping_pong(api: TestClient, lworld: LiveWorld, cast: Cast) -> None:
    with api.websocket_connect(PATH) as ws:
        _ready(ws, lworld.token(cast.pair.a))
        _quiet(ws)


@pytest.mark.parametrize("case", ["bad", "admin", "header-only"])
def test_a_refused_token_closes_auth(
    api: TestClient, lworld: LiveWorld, cast: Cast, case: str
) -> None:
    good = lworld.token(cast.pair.a)
    headers = {"Authorization": f"Bearer {good}"}
    with api.websocket_connect(PATH, headers=headers) as ws:
        if case == "bad":
            ws.send_json({"type": "auth", "token": good[:-4] + "AAAA"})
        elif case == "admin":
            ws.send_json({"type": "auth", "token": lworld.access.issue_admin(cast.pair.a)})
        else:
            ws.send_json({"type": "ping"})  # a header is not the first frame (T6)
        assert _closed(ws) == CLOSE_AUTH


def test_an_erased_user_closes_auth(api: TestClient, lworld: LiveWorld, cast: Cast) -> None:
    token = lworld.token(cast.pair.a)
    asyncio.run(lworld.erasure.request_erasure(cast.pair.a))
    with api.websocket_connect(PATH) as ws:
        ws.send_json({"type": "auth", "token": token})
        assert _closed(ws) == CLOSE_AUTH


def test_binary_and_oversize_frames_close(api: TestClient, lworld: LiveWorld, cast: Cast) -> None:
    with api.websocket_connect(PATH) as ws:
        _ready(ws, lworld.token(cast.pair.a))
        ws.send_bytes(b"\x00synthetic")
        assert _closed(ws) == CLOSE_POLICY
    with api.websocket_connect(PATH) as ws:
        _ready(ws, lworld.token(cast.pair.a))
        ws.send_text("x" * (FAST.ws_max_frame_bytes + 1))
        assert _closed(ws) == CLOSE_TOO_BIG


def test_a_session_started_over_http_reaches_both_members(
    api: TestClient, lworld: LiveWorld, cast: Cast
) -> None:
    pair = cast.pair
    session = first_session(lworld, pair.a)
    with api.websocket_connect(PATH) as a, api.websocket_connect(PATH) as b:
        _ready(a, lworld.token(pair.a))
        _ready(b, lworld.token(pair.b))
        assert _subscribe(a, session_id=str(session.id)) is None
        assert _subscribe(b, pact_id=str(pair.pact_id)) is None
        lworld.at(session.slot_start_at)
        response = api.post(f"/v1/sessions/{session.id}/start", headers=_headers(lworld, pair.a))
        assert response.status_code == 200, response.text
        expected = {
            "type": "session.state",
            "session_id": str(session.id),
            "pact_id": str(pair.pact_id),
            "status": "live",
        }
        assert a.receive_json() == expected
        assert b.receive_json() == expected
        _quiet(a)
        _quiet(b)


def test_a_refused_command_sends_nothing(api: TestClient, lworld: LiveWorld, cast: Cast) -> None:
    pair = cast.pair
    session = first_session(lworld, pair.a)
    with api.websocket_connect(PATH) as ws:
        _ready(ws, lworld.token(pair.a))
        assert _subscribe(ws, pact_id=str(pair.pact_id)) is None
        response = api.post(f"/v1/sessions/{session.id}/end", headers=_headers(lworld, pair.a))
        assert response.status_code == 409, response.text
        _quiet(ws)


def test_a_fourth_socket_evicts_the_first(api: TestClient, lworld: LiveWorld, cast: Cast) -> None:
    cap = FAST.ws_max_connections_per_user
    token = lworld.token(cast.pair.a)
    first = api.websocket_connect(PATH).__enter__()
    try:
        _ready(first, token)
        others = [api.websocket_connect(PATH).__enter__() for _ in range(cap)]
        try:
            for ws in others:
                _ready(ws, token)
            assert _closed(first) == CLOSE_EVICTED
            for ws in others:
                _quiet(ws)
        finally:
            for ws in others:
                ws.__exit__(None, None, None)
    finally:
        first.__exit__(None, None, None)
