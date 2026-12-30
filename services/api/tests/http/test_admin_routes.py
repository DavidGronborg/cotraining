"""ARCHITECTURE 6: every ``/v1/admin`` route answers 404 without the admin claim (W10).

The routes are enumerated from the OpenAPI schema at collection, so a new admin route is a new
test case. Each case checks that the route depends on ``cotraining.http.deps.require_admin`` and
that no token, a garbage token, a member token and an expired admin token each get the shared 404
body, never 401 or 403. Then an admin token works, an admin token is no member token, and the
admin sign-in answers 404 for every miss. The last test is the in-suite negative control.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Callable, Iterable, Iterator
from datetime import timedelta
from typing import Any

import pytest
from fastapi import Depends, FastAPI
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from cotraining.domain.trust import ReportReason, ReportTargetKind
from cotraining.http import app as module_app
from cotraining.http import create_app
from cotraining.http.deps import current_user, require_admin
from tests.app.checkin_support import locked_week
from tests.app.planning_support import Pair
from tests.app.trust_support import TrustWorld
from tests.http.conftest import container_for
from tests.test_openapi_auth import operations

ADMIN_PREFIX = "/v1/admin/"
NOT_FOUND_BODY = {"detail": "not found"}
ADMIN_SUBJECT = "synthetic-admin-1"
ADMIN_ROUTES = {
    ("GET", "/v1/admin/reports"),
    ("GET", "/v1/admin/reports/{report_id}"),
    ("POST", "/v1/admin/reports/{report_id}/close"),
    ("POST", "/v1/admin/reports/{report_id}/legal-hold"),
    ("POST", "/v1/admin/reports/{report_id}/legal-hold/release"),
    ("GET", "/v1/admin/metrics"),
}


def admin_scoped(app: FastAPI) -> list[tuple[str, str]]:
    return sorted((m, p) for m, p, _ in operations(app) if p.startswith(ADMIN_PREFIX))


def _calls(dependant: Dependant) -> set[Callable[..., Any]]:
    found: set[Callable[..., Any]] = set()
    for sub in dependant.dependencies:
        if sub.call is not None:
            found.add(sub.call)
        found |= _calls(sub)
    return found


def _api_routes(routes: Iterable[object]) -> Iterator[APIRoute]:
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


def without_admin_check(app: FastAPI) -> list[tuple[str, str]]:
    return [
        (m, p)
        for m, p in admin_scoped(app)
        if require_admin not in _calls(_route(app, m, p).dependant)
    ]


def _concrete(path: str) -> str:
    return path.replace("{report_id}", str(uuid.uuid4()))


def _world() -> TrustWorld:
    return TrustWorld(admin_subjects=frozenset({("apple", ADMIN_SUBJECT)}))


def _app(world: TrustWorld) -> FastAPI:
    container = container_for(world)
    return create_app(lambda: container)


def _pair(world: TrustWorld) -> Pair:
    async def build() -> Pair:
        pair = await world.pair()
        await locked_week(world, pair)
        return pair

    return asyncio.run(build())


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def leaks(app: FastAPI, world: TrustWorld) -> list[tuple[str, str, str, int]]:
    """Admin operations that answer anything but the 404 body without a valid admin token."""
    member = asyncio.run(world.user("m"))
    admin = asyncio.run(world.user("x"))
    expired = world.access.issue_admin(admin)
    world.clock.advance(timedelta(minutes=world.settings.admin_token_minutes))
    probes = {
        "no token": {},
        "garbage token": _bearer("not-a-real-credential"),
        "member token": _bearer(world.access.issue(member)),
        "expired admin token": _bearer(expired),
    }
    found: list[tuple[str, str, str, int]] = []
    with TestClient(app) as client:
        for method, path in admin_scoped(app):
            for label, headers in probes.items():
                response = client.request(method, _concrete(path), headers=headers, json={})
                if response.status_code != 404 or response.json() != NOT_FOUND_BODY:
                    found.append((method, path, label, response.status_code))
    return found


SCOPED = admin_scoped(module_app)


@pytest.mark.parametrize(("method", "path"), SCOPED, ids=[f"{m} {p}" for m, p in SCOPED])
def test_admin_route_answers_404_without_the_claim(method: str, path: str) -> None:
    world = _world()
    app = _app(world)
    assert (method, path) not in without_admin_check(app)
    assert [f for f in leaks(app, world) if f[:2] == (method, path)] == []


def test_the_enumeration_covers_every_admin_route() -> None:
    assert len(SCOPED) >= len(ADMIN_ROUTES), "the enumerator would test too little"
    assert set(SCOPED) == ADMIN_ROUTES


def test_an_admin_token_works_and_is_not_a_member_token() -> None:
    world = _world()
    pair = _pair(world)
    report = asyncio.run(
        world.reports.file(pair.a, ReportTargetKind.PROFILE, pair.b, ReportReason.HARASSMENT)
    )
    admin = asyncio.run(world.user("x"))
    token = _bearer(world.access.issue_admin(admin))
    with TestClient(_app(world)) as client:
        listed = client.get("/v1/admin/reports", headers=token)
        assert listed.status_code == 200, listed.text
        (row,) = listed.json()
        assert row["id"] == str(report.id) and row["overdue"] is False
        assert set(row) == {
            "id",
            "target_kind",
            "target_id",
            "pact_id",
            "reason",
            "status",
            "created_at",
            "due_at",
            "overdue",
            "on_hold",
            "closed_at",
            "outcome",
        }
        base = f"/v1/admin/reports/{report.id}"
        assert client.get(base, headers=token).json()["status"] == "open"
        assert client.post(f"{base}/legal-hold", headers=token).json()["on_hold"] is True
        conflict = client.post(f"{base}/legal-hold", headers=token)
        assert (conflict.status_code, conflict.json()) == (409, {"detail": "hold_active"})
        released = client.post(f"{base}/legal-hold/release", headers=token)
        assert released.json()["on_hold"] is False
        closed = client.post(f"{base}/close", headers=token, json={"outcome": "no_action"})
        assert closed.status_code == 200 and closed.json()["outcome"] == "no_action"
        again = client.post(f"{base}/close", headers=token, json={"outcome": "no_action"})
        assert (again.status_code, again.json()) == (409, {"detail": "report_closed"})
        bad = client.post(f"{base}/close", headers=token, json={"outcome": "deleted"})
        assert bad.status_code == 422
        missing = client.get(f"/v1/admin/reports/{uuid.uuid4()}", headers=token)
        assert (missing.status_code, missing.json()) == (404, NOT_FOUND_BODY)
        # An admin token is never a member token (THREAT-MODEL T13).
        assert client.get("/v1/me", headers=token).status_code == 401


def test_admin_sign_in_answers_a_token_or_404() -> None:
    world = _world()
    with TestClient(_app(world)) as client:
        # The allow-listed subject must be an existing user: sign it up first.
        signup = client.post(
            "/v1/auth/apple",
            json={
                "id_token": world.provider_credential("apple", ADMIN_SUBJECT),
                "nonce": "n",
                "age_confirmed_16_plus": True,
            },
        )
        assert signup.status_code == 200, signup.text
        response = client.post(
            "/v1/auth/admin/sign-in",
            json={
                "provider": "apple",
                "id_token": world.provider_credential("apple", ADMIN_SUBJECT),
                "nonce": "n",
            },
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert set(body) == {"access_token", "token_type", "expires_in"}
        assert body["expires_in"] == world.settings.admin_token_minutes * 60
        assert response.headers["cache-control"] == "no-store"
        assert world.access.verify_admin(body["access_token"])
        for provider, subject in (("apple", "sub-synthetic-other"), ("google", ADMIN_SUBJECT)):
            miss = client.post(
                "/v1/auth/admin/sign-in",
                json={
                    "provider": provider,
                    "id_token": world.provider_credential(provider, subject),
                    "nonce": "n",
                },
            )
            assert (miss.status_code, miss.json()) == (404, NOT_FOUND_BODY)


def test_enumeration_flags_an_admin_route_without_the_claim_check() -> None:
    # Negative control: an admin route guarded by the member token alone is reported by both.
    world = _world()
    probe_app = _app(world)

    @probe_app.get("/v1/admin/probe", dependencies=[Depends(current_user)])
    def probe() -> dict[str, str]:
        return {"status": "ok"}

    route = ("GET", "/v1/admin/probe")
    assert without_admin_check(probe_app) == [route]
    found = [f for f in leaks(probe_app, world) if f[:2] == route]
    # No token and a garbage token answer 401; a member token answers 200; an expired admin
    # token is refused as a member token too (401).
    assert [(label, code) for _, _, label, code in found] == [
        ("no token", 401),
        ("garbage token", 401),
        ("member token", 200),
        ("expired admin token", 401),
    ]
