"""AC-X7: every ``{session_id}`` route answers 404 to a caller who may not see the session.

The routes are enumerated from the OpenAPI schema at collection, as ``test_pact_membership.py``
does for ``{pact_id}``. Each case checks that the route depends on the one session dependency
``cotraining.http.deps.require_session_member``, and that a signed-in non-member gets the same
404 body for a real session as for an id that does not exist, with an empty JSON body, so
neither the body's validation nor the handler answers first. The last test is the in-suite
negative control.
"""

from __future__ import annotations

import asyncio
import uuid

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from cotraining.http import app as module_app
from cotraining.http import create_app
from cotraining.http.deps import current_user, require_session_member
from tests.app.planning_support import FIRST, PlanningWorld, planned
from tests.http.conftest import bearer, container_for, sign_up
from tests.http.test_pact_membership import NOT_FOUND_BODY, _calls, _route
from tests.test_openapi_auth import operations

SESSION_PARAM = "{session_id}"
SESSION_ROUTES = {
    ("GET", "/v1/sessions/{session_id}"),
    ("POST", "/v1/sessions/{session_id}/reschedule"),
    ("POST", "/v1/sessions/{session_id}/reschedule/respond"),
    # The manual check-in (W7, wp5-manual-checkin-api).
    ("POST", "/v1/sessions/{session_id}/start"),
    ("POST", "/v1/sessions/{session_id}/end"),
    ("POST", "/v1/sessions/{session_id}/approve"),
    ("POST", "/v1/sessions/{session_id}/dispute"),
    # The rescue claim (W7c, wp5-rescue-api).
    ("POST", "/v1/sessions/{session_id}/rescue"),
    # The call-out (W12a, wp7-triggers-nudges).
    ("POST", "/v1/sessions/{session_id}/call-out"),
}


def session_scoped(app: FastAPI) -> list[tuple[str, str]]:
    """Every operation in the schema whose path names a session."""
    return sorted((m, p) for m, p, _ in operations(app) if SESSION_PARAM in p)


def without_session_check(app: FastAPI) -> list[tuple[str, str]]:
    return [
        (method, path)
        for method, path in session_scoped(app)
        if require_session_member not in _calls(_route(app, method, path).dependant)
    ]


def leaks(app: FastAPI, world: PlanningWorld) -> list[tuple[str, str, int]]:
    """Session-scoped operations that answer a signed-in non-member anything but the 404 body."""
    pair = asyncio.run(world.pair())
    asyncio.run(planned(world, pair))
    real = str(next(iter(world.planning_store.tables.sessions)))
    found: list[tuple[str, str, int]] = []
    with TestClient(app) as client:
        outsider = bearer(sign_up(client, world, "sub-synthetic-out-" + uuid.uuid4().hex[:8]))
        for method, path in session_scoped(app):
            for session_id in (real, str(uuid.uuid4())):
                target = path.replace(SESSION_PARAM, session_id)
                response = client.request(method, target, headers=outsider, json={})
                if response.status_code != 404 or response.json() != NOT_FOUND_BODY:
                    found.append((method, path, response.status_code))
    return found


def _app(world: PlanningWorld) -> FastAPI:
    container = container_for(world)
    return create_app(lambda: container)


SCOPED = session_scoped(module_app)


@pytest.mark.parametrize(("method", "path"), SCOPED, ids=[f"{m} {p}" for m, p in SCOPED])
def test_route_answers_404_to_a_non_member(method: str, path: str) -> None:
    world = PlanningWorld()
    app = _app(world)
    assert (method, path) not in without_session_check(app)
    assert [(m, p) for m, p, _ in leaks(app, world) if (m, p) == (method, path)] == []


def test_the_enumeration_covers_every_session_route() -> None:
    assert SCOPED, "no session-scoped route found: the enumerator would test nothing"
    assert set(SCOPED) == SESSION_ROUTES


def test_the_partner_does_not_see_a_session_before_the_lock() -> None:
    world = PlanningWorld()
    pair = asyncio.run(world.pair())
    asyncio.run(planned(world, pair))
    own = next(s for s in world.planning_store.tables.sessions.values() if s.user_id == pair.a)
    with TestClient(_app(world)) as client:
        a = {"Authorization": f"Bearer {world.access.issue(pair.a)}"}
        b = {"Authorization": f"Bearer {world.access.issue(pair.b)}"}
        assert client.get(f"/v1/sessions/{own.id}", headers=a).status_code == 200
        hidden = client.get(f"/v1/sessions/{own.id}", headers=b)
        assert hidden.status_code == 404 and hidden.json() == NOT_FOUND_BODY
        assert own.scheduled_day == FIRST


def test_enumeration_flags_a_route_without_the_session_check() -> None:
    # Negative control: a session route guarded by the token alone is reported by both checks.
    world = PlanningWorld()
    probe_app = _app(world)

    @probe_app.get("/v1/sessions/{session_id}/probe", dependencies=[Depends(current_user)])
    def probe(session_id: uuid.UUID) -> dict[str, str]:
        return {"session_id": str(session_id)}

    probe_route = ("GET", "/v1/sessions/{session_id}/probe")
    assert without_session_check(probe_app) == [probe_route]
    assert [(m, p) for m, p, _ in leaks(probe_app, world)] == [probe_route, probe_route]
