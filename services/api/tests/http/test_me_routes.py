"""``/v1/me`` and devices on the fakes: validation, dual capture, ownership."""

from __future__ import annotations

import uuid
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from cotraining.settings import DEFAULTS
from tests.app.identity_support import World
from tests.http.conftest import bearer, sign_up

PUSH = "push-synthetic-1"


def test_get_me(client: TestClient, world: World) -> None:
    pair = sign_up(client, world)
    response = client.get("/v1/me", headers=bearer(pair))
    assert response.status_code == 200
    body = response.json()
    assert body["timezone"] == "Europe/Copenhagen"
    assert body["locale"] == "da"
    assert body["devices"] == []
    assert body["id"] == str(world.access.verify(pair["access_token"]))


def test_patch_me_valid(client: TestClient, world: World) -> None:
    headers = bearer(sign_up(client, world))
    response = client.patch(
        "/v1/me",
        headers=headers,
        json={"timezone": "America/New_York", "locale": "en", "display_name": "  user-a  "},
    )
    assert response.status_code == 200
    body = response.json()
    assert (body["timezone"], body["locale"], body["display_name"]) == (
        "America/New_York",
        "en",
        "user-a",
    )
    assert world.event_types()[-1] == "profile_updated"


@pytest.mark.parametrize(
    "body",
    [
        {"timezone": "Mars/Olympus"},
        {"timezone": "America"},
        {"timezone": "Etc"},
        {"timezone": ""},
        {"timezone": " Europe/Copenhagen"},
        {"locale": "de"},
        {"display_name": "   "},
        {"display_name": "x" * (DEFAULTS.display_name_max_chars + 1)},
        {"email": "user-synthetic-b@example.test"},
    ],
)
def test_patch_me_refuses(client: TestClient, world: World, body: dict[str, object]) -> None:
    headers = bearer(sign_up(client, world))
    count = len(world.events)
    assert client.patch("/v1/me", headers=headers, json=body).status_code == 422
    assert len(world.events) == count


def test_devices_register_list_and_remove(client: TestClient, world: World) -> None:
    headers = bearer(sign_up(client, world))
    created = client.post(
        "/v1/me/devices",
        headers=headers,
        json={"expo_push_token": PUSH, "platform": "ios", "dual_capture": "simultaneous"},
    )
    assert created.status_code == 201
    device = created.json()
    assert device["supports_simultaneous_capture"] is True
    assert PUSH not in created.text

    listed = client.get("/v1/me", headers=headers).json()["devices"]
    assert [d["id"] for d in listed] == [device["id"]]

    assert client.delete(f"/v1/me/devices/{device['id']}", headers=headers).status_code == 204
    assert client.delete(f"/v1/me/devices/{device['id']}", headers=headers).status_code == 404


@pytest.mark.parametrize("mode", ["sequential", "none"])
def test_non_simultaneous_devices(client: TestClient, world: World, mode: str) -> None:
    headers = bearer(sign_up(client, world))
    created = client.post(
        "/v1/me/devices",
        headers=headers,
        json={"expo_push_token": PUSH, "platform": "android", "dual_capture": mode},
    )
    assert created.status_code == 201
    assert created.json()["supports_simultaneous_capture"] is False


def test_bad_device_fields_are_422(client: TestClient, world: World) -> None:
    headers = bearer(sign_up(client, world))
    for body in (
        {"expo_push_token": PUSH, "platform": "web", "dual_capture": "none"},
        {"expo_push_token": PUSH, "platform": "ios", "dual_capture": "maybe"},
        {"expo_push_token": "", "platform": "ios", "dual_capture": "none"},
    ):
        assert client.post("/v1/me/devices", headers=headers, json=body).status_code == 422


def test_another_users_device_is_404(client: TestClient, world: World) -> None:
    first = bearer(sign_up(client, world, "sub-synthetic-a"))
    second = bearer(sign_up(client, world, "sub-synthetic-b"))
    device = client.post(
        "/v1/me/devices",
        headers=first,
        json={"expo_push_token": PUSH, "platform": "ios", "dual_capture": "none"},
    ).json()
    assert client.delete(f"/v1/me/devices/{device['id']}", headers=second).status_code == 404
    assert client.delete(f"/v1/me/devices/{uuid.uuid4()}", headers=second).status_code == 404


def test_me_needs_a_valid_token(client: TestClient, world: World) -> None:
    assert client.get("/v1/me").status_code == 401
    assert client.get("/v1/me", headers={"Authorization": "Bearer nonsense"}).status_code == 401
    assert client.get("/v1/me", headers={"Authorization": "Basic abc"}).status_code == 401
    pair = sign_up(client, world)
    world.clock.advance(timedelta(minutes=world.settings.access_token_minutes))
    assert client.get("/v1/me", headers=bearer(pair)).status_code == 401
