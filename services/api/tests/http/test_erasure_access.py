"""Once erasure is requested, the user's still-valid access token opens no route (W10 rework
round 2, F-M1, F-m6).

``DELETE /v1/me`` cuts sign-in and refresh; the access token itself lives on for
``access_token_minutes``. ``cotraining.http.deps.current_user`` refuses it, with the same 401 body
as a bad token, on every route that needs a bearer token, so no profile edit, device, pact,
export or second request can land on an account that is about to be anonymised. The routes are
enumerated from the OpenAPI schema (as ``test_openapi_auth.py`` does), so a new route is a new
case; a structural check asks each non-public route to depend on ``current_user``. The hidden
admin surface (``/v1/admin/``, W10 wp9-report-block-admin) is the one exception: it depends on
``require_admin`` instead and answers a member token 404 with the shared body, so the member's old
token opens none of it either (round 4 of wp9-erasure-export-retention). The last test is the
in-suite negative control: a route that verifies the token by itself is reported.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi import Depends, FastAPI, Request
from fastapi.testclient import TestClient

from cotraining.http.deps import NOT_FOUND, current_user, get_container, require_admin
from tests.app.erasure_support import ErasureWorld
from tests.http.conftest import app_for, bearer, sign_up
from tests.http.test_pact_membership import _api_routes, _calls
from tests.test_openapi_auth import HIDDEN_PREFIX, PUBLIC, _concrete, operations

UNAUTHORIZED_BODY = {"detail": "not authenticated"}
HIDDEN_BODY = {"detail": NOT_FOUND}  # the admin surface answers a member token 404 (W10)
NAME = "user-synthetic-erasure"
PUSH = "push-synthetic-" + "after"  # synthetic, split as the other push fixtures are


def _protected(app: FastAPI) -> list[tuple[str, str]]:
    return sorted((m, p) for m, p, _ in operations(app) if (m, p) not in PUBLIC)


def _requested(client: TestClient, world: ErasureWorld) -> dict[str, str]:
    """A signed-up user with a display name whose erasure is requested; their old headers."""
    headers = bearer(sign_up(client, world, "sub-synthetic-erasure"))
    named = client.patch("/v1/me", headers=headers, json={"display_name": NAME})
    assert named.status_code == 200, named.text
    assert client.delete("/v1/me", headers=headers).status_code == 202
    return headers


def answered(app: FastAPI, world: ErasureWorld) -> list[tuple[str, str, int]]:
    """Protected operations that answer the requested user's token anything but the 401 body."""
    found: list[tuple[str, str, int]] = []
    with TestClient(app) as client:
        headers = _requested(client, world)
        for method, path in _protected(app):
            response = client.request(method, _concrete(path), headers=headers, json={})
            hidden = path.startswith(HIDDEN_PREFIX)
            status, body = (404, HIDDEN_BODY) if hidden else (401, UNAUTHORIZED_BODY)
            if response.status_code != status or response.json() != body:
                found.append((method, path, response.status_code))
    return found


def without_current_user(app: FastAPI) -> list[tuple[str, str]]:
    """Protected operations whose route does not depend on ``current_user`` (``require_admin``
    for the hidden admin surface)."""
    routes = {
        (method, route.path): route
        for route in _api_routes(app.routes)
        for method in route.methods or set()
    }
    return [
        (m, p)
        for m, p in _protected(app)
        if (require_admin if p.startswith(HIDDEN_PREFIX) else current_user)
        not in _calls(routes[(m, p)].dependant)
    ]


@pytest.fixture
def erasure_world() -> ErasureWorld:
    return ErasureWorld()


@pytest.fixture
def erasure_client(erasure_world: ErasureWorld) -> Iterator[TestClient]:
    with TestClient(app_for(erasure_world)) as test_client:
        yield test_client


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("GET", "/v1/me", None),
        ("PATCH", "/v1/me", {"display_name": "user-synthetic-after"}),
        ("POST", "/v1/me/devices", {"expo_push_token": PUSH}),
        ("POST", "/v1/pacts", {}),
        ("POST", "/v1/me/export", None),
        ("DELETE", "/v1/me", None),
    ],
)
def test_the_old_token_gets_401_after_the_request(
    erasure_client: TestClient,
    erasure_world: ErasureWorld,
    method: str,
    path: str,
    body: dict[str, Any] | None,
) -> None:
    headers = _requested(erasure_client, erasure_world)
    before = len(erasure_world.events)
    response = erasure_client.request(method, path, headers=headers, json=body)
    assert response.status_code == 401, response.text
    assert response.json() == UNAUTHORIZED_BODY
    assert erasure_world.events[before:] == []  # nothing written


def test_a_profile_patch_after_the_request_writes_nothing(
    erasure_client: TestClient, erasure_world: ErasureWorld
) -> None:
    headers = _requested(erasure_client, erasure_world)
    user_id = next(iter(erasure_world.store.tables.users))
    before = len(erasure_world.events)
    response = erasure_client.patch(
        "/v1/me", headers=headers, json={"display_name": "user-synthetic-after"}
    )
    assert response.status_code == 401
    assert erasure_world.store.tables.users[user_id].display_name == NAME
    assert erasure_world.events[before:] == []


def test_every_protected_route_refuses_the_requested_user() -> None:
    world = ErasureWorld()
    app = app_for(world)
    assert _protected(app), "no protected route found: the enumeration would test nothing"
    assert answered(app, world) == []


def test_every_protected_route_depends_on_current_user() -> None:
    assert without_current_user(app_for(ErasureWorld())) == []


def test_a_user_without_a_request_is_not_refused(
    erasure_client: TestClient, erasure_world: ErasureWorld
) -> None:
    headers = bearer(sign_up(erasure_client, erasure_world, "sub-synthetic-live"))
    assert erasure_client.get("/v1/me", headers=headers).status_code == 200


def test_enumeration_flags_a_route_that_checks_the_token_by_itself() -> None:
    # Negative control: a route that verifies the JWT without ``current_user`` is reported by
    # both checks.
    world = ErasureWorld()
    probe_app = app_for(world)

    def token_only(request: Request) -> str:
        header = request.headers.get("authorization", "")
        get_container(request).access_tokens.verify(header.removeprefix("Bearer "))
        return "ok"

    @probe_app.get(
        "/v1/me/probe",
        dependencies=[Depends(token_only)],
        openapi_extra={"security": [{"bearerAuth": []}]},
    )
    def probe() -> dict[str, str]:
        return {"probe": "answered"}

    assert ("GET", "/v1/me/probe") in without_current_user(probe_app)
    assert ("GET", "/v1/me/probe", 200) in answered(probe_app, world)
