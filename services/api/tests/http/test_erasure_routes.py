"""``DELETE /v1/me`` on the fakes (W10, AC-9.2): 401 without a token, 202 with the request id,
refresh refused afterwards, the old access token refused on a repeat (rework round 2), 503 when
the service is not wired."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from tests.app.erasure_support import ErasureWorld
from tests.app.identity_support import World
from tests.http.conftest import app_for, bearer, sign_up


@pytest.fixture
def erasure_world() -> ErasureWorld:
    return ErasureWorld()


@pytest.fixture
def erasure_client(erasure_world: ErasureWorld) -> Iterator[TestClient]:
    with TestClient(app_for(erasure_world)) as test_client:
        yield test_client


def test_delete_me_needs_a_token(erasure_client: TestClient) -> None:
    assert erasure_client.delete("/v1/me").status_code == 401


def test_delete_me_accepts_and_cuts_refresh(
    erasure_client: TestClient, erasure_world: ErasureWorld
) -> None:
    pair = sign_up(erasure_client, erasure_world)
    response = erasure_client.delete("/v1/me", headers=bearer(pair))
    assert response.status_code == 202, response.text
    request_id = response.json()["erasure_request_id"]
    assert "user_erasure_requested" in erasure_world.event_types()

    refreshed = erasure_client.post(
        "/v1/auth/refresh", json={"refresh_token": pair["refresh_token"]}
    )
    assert refreshed.status_code == 401

    # The old access token opens no route any more, a second request included (rework round 2,
    # F-M1, F-m6); the service still answers a repeat with the open request's id.
    again = erasure_client.delete("/v1/me", headers=bearer(pair))
    assert again.status_code == 401
    requests = erasure_world.erasure_store.tables.requests
    assert [str(r) for r in requests] == [request_id]


def test_delete_me_is_unavailable_when_not_wired(client: TestClient, world: World) -> None:
    pair = sign_up(client, world)
    assert client.delete("/v1/me", headers=bearer(pair)).status_code == 503
