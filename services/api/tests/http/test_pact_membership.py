"""AC-X7: every ``{pact_id}`` route answers 404 to a caller who is not in the pact.

The routes are enumerated from the OpenAPI schema at collection, so a new ``{pact_id}`` route is
a new test case. Each case checks two things: the route depends on the one membership dependency
``cotraining.http.deps.require_member`` (E2-6), and a signed-in non-member gets the same 404 body
for a real pact as for a pact that does not exist, with an empty JSON body, so neither the body's
validation nor the handler can answer first. The structural check is what fails when a route
drops the dependency: the pact service re-checks membership under its row lock, so behaviour
alone would hide the missing guard. The last test is the in-suite negative control.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Iterable, Iterator
from typing import Any

import pytest
from fastapi import Depends, FastAPI
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from cotraining.http import app as module_app
from cotraining.http import create_app
from cotraining.http.deps import current_user, require_member
from tests.app.pact_support import PactWorld
from tests.http.conftest import bearer, container_for, sign_up
from tests.test_openapi_auth import operations

PACT_PARAM = "{pact_id}"
NOT_FOUND_BODY = {"detail": "not found"}
MEMBER_ROUTES = {
    ("GET", "/v1/pacts/{pact_id}"),
    ("POST", "/v1/pacts/{pact_id}/invites"),
    ("POST", "/v1/pacts/{pact_id}/sign"),
    ("POST", "/v1/pacts/{pact_id}/pause"),
    ("POST", "/v1/pacts/{pact_id}/pause/respond"),
    ("POST", "/v1/pacts/{pact_id}/pause/resume"),
    ("POST", "/v1/pacts/{pact_id}/leave"),
    ("POST", "/v1/pacts/{pact_id}/block"),  # W10, wp9-report-block-admin
    ("POST", "/v1/pacts/{pact_id}/renew"),
    # The planning routes (W6, wp3-planning-api).
    ("GET", "/v1/pacts/{pact_id}/weeks/current"),
    ("GET", "/v1/pacts/{pact_id}/weeks/{week_start}"),
    ("PUT", "/v1/pacts/{pact_id}/weeks/{week_start}/plan"),
    # The game projections and the forfeit ledger (W7, wp6-projections-stats-api).
    ("GET", "/v1/pacts/{pact_id}/stats"),
    ("GET", "/v1/pacts/{pact_id}/weeks/{week_start}/recap"),
    ("GET", "/v1/pacts/{pact_id}/forfeits"),
    ("POST", "/v1/pacts/{pact_id}/forfeits/{entry_id}/settle"),
    # Nudges (W12a, wp7-triggers-nudges).
    ("POST", "/v1/pacts/{pact_id}/nudges"),
    # The pair chat (W12a, wp4b-pair-chat-api).
    ("GET", "/v1/pacts/{pact_id}/timeline"),
    ("POST", "/v1/pacts/{pact_id}/timeline/messages"),
}


def pact_scoped(app: FastAPI) -> list[tuple[str, str]]:
    """Every operation in the schema whose path names a pact."""
    return sorted((method, path) for method, path, _ in operations(app) if PACT_PARAM in path)


def _calls(dependant: Dependant) -> set[Callable[..., Any]]:
    found: set[Callable[..., Any]] = set()
    for sub in dependant.dependencies:
        if sub.call is not None:
            found.add(sub.call)
        found |= _calls(sub)
    return found


def _api_routes(routes: Iterable[object]) -> Iterator[APIRoute]:
    """Every ``APIRoute`` under ``routes``, also inside an included router: FastAPI 0.168 wraps
    those in an object whose ``original_router`` holds them."""
    for route in routes:
        if isinstance(route, APIRoute):
            yield route
        inner = getattr(route, "original_router", None)
        if inner is not None:
            yield from _api_routes(inner.routes)


def _route(app: FastAPI, method: str, path: str) -> APIRoute:
    for route in _api_routes(app.routes):
        if route.path == path and method in (route.methods or set()):
            return route
    raise AssertionError(f"{method} {path} is in the schema but not routed")


def without_member_check(app: FastAPI) -> list[tuple[str, str]]:
    """Pact-scoped operations that do not depend on ``require_member``."""
    return [
        (method, path)
        for method, path in pact_scoped(app)
        if require_member not in _calls(_route(app, method, path).dependant)
    ]


def leaks(app: FastAPI, world: PactWorld) -> list[tuple[str, str, int]]:
    """Pact-scoped operations that answer a signed-in non-member anything but the 404 body."""
    found: list[tuple[str, str, int]] = []
    with TestClient(app) as client:
        owner = bearer(sign_up(client, world, "sub-synthetic-owner-" + uuid.uuid4().hex[:8]))
        outsider = bearer(sign_up(client, world, "sub-synthetic-out-" + uuid.uuid4().hex[:8]))
        created = client.post("/v1/pacts", headers=owner, json={})
        assert created.status_code == 201, created.text
        real = created.json()["id"]
        for method, path in pact_scoped(app):
            for pact_id in (real, str(uuid.uuid4())):
                target = path.replace(PACT_PARAM, pact_id)
                response = client.request(method, target, headers=outsider, json={})
                if response.status_code != 404 or response.json() != NOT_FOUND_BODY:
                    found.append((method, path, response.status_code))
    return found


def _app(world: PactWorld) -> FastAPI:
    container = container_for(world)
    return create_app(lambda: container)


SCOPED = pact_scoped(module_app)


@pytest.mark.parametrize(("method", "path"), SCOPED, ids=[f"{m} {p}" for m, p in SCOPED])
def test_route_answers_404_to_a_non_member(method: str, path: str) -> None:
    world = PactWorld()
    app = _app(world)
    assert (method, path) not in without_member_check(app)
    assert [(m, p) for m, p, _ in leaks(app, world) if (m, p) == (method, path)] == []


def test_the_enumeration_covers_every_member_route() -> None:
    assert SCOPED, "no pact-scoped route found: the enumerator would test nothing"
    assert set(SCOPED) == MEMBER_ROUTES


def test_a_member_is_not_refused() -> None:
    world = PactWorld()
    with TestClient(_app(world)) as client:
        owner = bearer(sign_up(client, world, "sub-synthetic-owner"))
        pact_id = client.post("/v1/pacts", headers=owner, json={}).json()["id"]
        assert client.get(f"/v1/pacts/{pact_id}", headers=owner).status_code == 200


def test_enumeration_flags_a_route_without_the_member_check() -> None:
    # Negative control: a pact route guarded by the token alone is reported by both checks.
    world = PactWorld()
    probe_app = _app(world)

    @probe_app.get("/v1/pacts/{pact_id}/probe", dependencies=[Depends(current_user)])
    def probe(pact_id: uuid.UUID) -> dict[str, str]:
        return {"pact_id": str(pact_id)}

    probe_route = ("GET", "/v1/pacts/{pact_id}/probe")
    assert without_member_check(probe_app) == [probe_route]
    assert [(m, p) for m, p, _ in leaks(probe_app, world)] == [probe_route, probe_route]
