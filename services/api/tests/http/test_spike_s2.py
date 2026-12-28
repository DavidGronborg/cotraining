"""Spike S-2's synthetic WebSocket echo (W8, wp4-spike-s2-hosted; docs/spikes/S-2.md).

Refused unless ``COTRAINING_SPIKE_S2`` is exactly ``on``; echoes prefixed synthetic text only; caps
on frame size, open connections and duration; never in the OpenAPI schema. Frames are synthetic
(``synthetic-s2:...``): no user, pact or token in any of them.
"""

from __future__ import annotations

import asyncio
import dataclasses
from collections.abc import Iterator
from typing import cast

import pytest
from fastapi import FastAPI, WebSocket
from fastapi.testclient import TestClient
from starlette import status
from starlette.websockets import WebSocketDisconnect

from cotraining.adapters.spike import SPIKE_S2_ENV, spike_s2_enabled
from cotraining.http import spike_s2
from cotraining.settings import Settings
from tests.app.identity_support import World
from tests.http.conftest import app_for

PATH = "/spike/s2/ws"
NOT_ON = ["", "On", "ON", "true", "1", " on", "on ", "yes"]


@pytest.fixture
def app() -> FastAPI:
    return app_for(World())


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def flag_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(SPIKE_S2_ENV, "on")


def _caps(monkeypatch: pytest.MonkeyPatch, settings: Settings) -> None:
    monkeypatch.setattr(spike_s2, "SETTINGS_PROVIDER", lambda: settings)


def test_flag_unset_refuses_the_handshake(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(SPIKE_S2_ENV, raising=False)
    with pytest.raises(WebSocketDisconnect) as refused:
        with client.websocket_connect(PATH):
            pass
    assert refused.value.code == status.WS_1008_POLICY_VIOLATION
    assert spike_s2.open_connections() == 0


@pytest.mark.parametrize("value", NOT_ON)
def test_only_the_exact_value_on_opens_it(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv(SPIKE_S2_ENV, value)
    with pytest.raises(WebSocketDisconnect) as refused:
        with client.websocket_connect(PATH):
            pass
    assert refused.value.code == status.WS_1008_POLICY_VIOLATION


@pytest.mark.parametrize("value", NOT_ON)
def test_spike_s2_enabled_reads_only_on(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv(SPIKE_S2_ENV, value)
    assert spike_s2_enabled() is False
    monkeypatch.delenv(SPIKE_S2_ENV)
    assert spike_s2_enabled() is False
    monkeypatch.setenv(SPIKE_S2_ENV, "on")
    assert spike_s2_enabled() is True


@pytest.mark.usefixtures("flag_on")
def test_flag_on_echoes_a_synthetic_frame(client: TestClient) -> None:
    with client.websocket_connect(PATH) as ws:
        ws.send_text("synthetic-s2:1:client")
        assert ws.receive_text() == "synthetic-s2:1:client"
        ws.send_text("synthetic-s2:hb:2")
        assert ws.receive_text() == "synthetic-s2:hb:2"
    assert spike_s2.open_connections() == 0


@pytest.mark.usefixtures("flag_on")
def test_a_frame_without_the_prefix_closes_1008(client: TestClient) -> None:
    with client.websocket_connect(PATH) as ws:
        ws.send_text("user-synthetic-a")
        closed = ws.receive()
    assert closed["type"] == "websocket.close"
    assert closed["code"] == status.WS_1008_POLICY_VIOLATION


@pytest.mark.usefixtures("flag_on")
def test_an_oversize_frame_closes_1009(client: TestClient) -> None:
    cap = Settings().spike_s2_frame_max_bytes
    at_cap = spike_s2.SYNTHETIC_PREFIX + "x" * (cap - len(spike_s2.SYNTHETIC_PREFIX))
    with client.websocket_connect(PATH) as ws:
        ws.send_text(at_cap)
        assert ws.receive_text() == at_cap
        ws.send_text(at_cap + "x")
        closed = ws.receive()
    assert closed["type"] == "websocket.close"
    assert closed["code"] == status.WS_1009_MESSAGE_TOO_BIG


@pytest.mark.usefixtures("flag_on")
def test_a_binary_frame_closes_1003(client: TestClient) -> None:
    with client.websocket_connect(PATH) as ws:
        ws.send_bytes(b"synthetic-s2:binary")
        closed = ws.receive()
    assert closed["type"] == "websocket.close"
    assert closed["code"] == status.WS_1003_UNSUPPORTED_DATA


@pytest.mark.usefixtures("flag_on")
def test_the_connection_cap_refuses_one_more(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _caps(monkeypatch, dataclasses.replace(Settings(), spike_s2_connections_max=1))
    with client.websocket_connect(PATH) as first:
        first.send_text("synthetic-s2:first")
        assert first.receive_text() == "synthetic-s2:first"
        with pytest.raises(WebSocketDisconnect) as refused:
            with client.websocket_connect(PATH):
                pass
        assert refused.value.code == status.WS_1013_TRY_AGAIN_LATER
    # The first socket's close released its place.
    with client.websocket_connect(PATH) as again:
        again.send_text("synthetic-s2:again")
        assert again.receive_text() == "synthetic-s2:again"


class _SlowHandshake:
    """A fake WebSocket whose ``accept()`` waits on ``gate``, so two handshakes overlap."""

    def __init__(self, gate: asyncio.Event) -> None:
        self.gate = gate
        self.accepted = False
        self.closed: int | None = None

    async def accept(self) -> None:
        await self.gate.wait()
        self.accepted = True

    async def close(self, code: int = 1000, reason: str | None = None) -> None:
        self.closed = code

    async def receive(self) -> dict[str, object]:
        return {"type": "websocket.disconnect"}


@pytest.mark.usefixtures("flag_on")
async def test_concurrent_handshakes_cannot_exceed_the_cap(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _caps(monkeypatch, dataclasses.replace(Settings(), spike_s2_connections_max=1))
    gate = asyncio.Event()
    first, second = _SlowHandshake(gate), _SlowHandshake(gate)
    task = asyncio.create_task(spike_s2.spike_s2_echo(cast(WebSocket, first)))
    await asyncio.sleep(0)
    # The first handshake is still inside accept(): its place is already taken.
    await asyncio.wait_for(spike_s2.spike_s2_echo(cast(WebSocket, second)), timeout=2)
    assert second.closed == status.WS_1013_TRY_AGAIN_LATER
    assert not second.accepted
    gate.set()
    await asyncio.wait_for(task, timeout=2)
    assert first.accepted
    assert spike_s2.open_connections() == 0


@pytest.mark.usefixtures("flag_on")
def test_the_duration_cap_closes_the_socket(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _caps(monkeypatch, dataclasses.replace(Settings(), spike_s2_connection_max_seconds=1))
    with client.websocket_connect(PATH) as ws:
        closed = ws.receive()
    assert closed["type"] == "websocket.close"
    assert closed["code"] == status.WS_1000_NORMAL_CLOSURE
    assert closed["reason"] == spike_s2.DURATION_CAP_REASON


def test_the_route_is_not_in_the_schema(app: FastAPI, flag_on: None) -> None:
    paths = app.openapi()["paths"]
    assert PATH not in paths
    assert not [p for p in paths if p.startswith("/spike")]
