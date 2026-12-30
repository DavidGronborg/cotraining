"""AC-X7: every ``{item_id}`` chat route answers 404 to a caller who may not see the item (W12a).

The routes are enumerated from the OpenAPI schema at collection, as ``test_pact_membership.py``
does for ``{pact_id}`` and ``test_session_membership.py`` for ``{session_id}``. Each case checks
that the route depends on the one item dependency ``cotraining.http.deps.require_timeline_member``,
and that a signed-in non-member, and the blocked partner, get the same 404 body for a real item
as for an id that does not exist, with an empty JSON body, so neither the body's validation nor
the handler answers first. The last test is the in-suite negative control.
"""

from __future__ import annotations

import asyncio
import uuid

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from cotraining.http import app as module_app
from cotraining.http import create_app
from cotraining.http.deps import current_user, require_timeline_member
from tests.app.chat_support import ChatWorld
from tests.http.conftest import container_for
from tests.http.test_pact_membership import NOT_FOUND_BODY, _calls, _route
from tests.test_openapi_auth import operations

ITEM_PARAM = "{item_id}"
TIMELINE_PREFIX = "/v1/timeline/"
TIMELINE_ROUTES = {
    ("POST", "/v1/timeline/{item_id}/reactions"),
}


def timeline_scoped(app: FastAPI) -> list[tuple[str, str]]:
    """Every operation in the schema whose path names a timeline item."""
    return sorted(
        (m, p) for m, p, _ in operations(app) if p.startswith(TIMELINE_PREFIX) and ITEM_PARAM in p
    )


def without_item_check(app: FastAPI) -> list[tuple[str, str]]:
    return [
        (method, path)
        for method, path in timeline_scoped(app)
        if require_timeline_member not in _calls(_route(app, method, path).dependant)
    ]


def leaks(app: FastAPI, world: ChatWorld) -> list[tuple[str, str, int]]:
    """Item-scoped operations that answer a stranger, or the partner the item's author blocked,
    anything but the 404 body."""

    async def build() -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
        pair = await world.pair()
        item = await world.chat.send(pair.a, pair.pact_id, "item-synthetic")
        await world.pacts.block(pair.a, pair.pact_id)
        return item.id, pair.a, pair.b

    real, author, blocked = asyncio.run(build())
    outsider = asyncio.run(world.stranger("out-" + uuid.uuid4().hex[:8]))
    found: list[tuple[str, str, int]] = []
    with TestClient(app) as client:
        for user in (outsider, author, blocked):
            headers = {"Authorization": f"Bearer {world.access.issue(user)}"}
            for method, path in timeline_scoped(app):
                for item_id in (str(real), str(uuid.uuid4())):
                    target = path.replace(ITEM_PARAM, item_id)
                    response = client.request(method, target, headers=headers, json={})
                    if response.status_code != 404 or response.json() != NOT_FOUND_BODY:
                        found.append((method, path, response.status_code))
    return found


def _app(world: ChatWorld) -> FastAPI:
    container = container_for(world)
    return create_app(lambda: container)


SCOPED = timeline_scoped(module_app)


@pytest.mark.parametrize(("method", "path"), SCOPED, ids=[f"{m} {p}" for m, p in SCOPED])
def test_route_answers_404_to_a_non_member(method: str, path: str) -> None:
    world = ChatWorld()
    app = _app(world)
    assert (method, path) not in without_item_check(app)
    assert [(m, p) for m, p, _ in leaks(app, world) if (m, p) == (method, path)] == []


def test_the_enumeration_covers_every_timeline_route() -> None:
    assert SCOPED, "no timeline-scoped route found: the enumerator would test nothing"
    assert set(SCOPED) == TIMELINE_ROUTES


def test_a_member_is_not_refused() -> None:
    world = ChatWorld()

    async def build() -> tuple[uuid.UUID, uuid.UUID]:
        pair = await world.pair()
        item = await world.chat.send(pair.a, pair.pact_id, "item-synthetic")
        return item.id, pair.b

    item_id, partner = asyncio.run(build())
    with TestClient(_app(world)) as client:
        response = client.post(
            f"/v1/timeline/{item_id}/reactions",
            headers={"Authorization": f"Bearer {world.access.issue(partner)}"},
            json={"reaction": "clap"},
        )
        assert response.status_code == 201, response.text


def test_enumeration_flags_a_route_without_the_item_check() -> None:
    # Negative control: an item route guarded by the token alone is reported by both checks.
    world = ChatWorld()
    probe_app = _app(world)

    @probe_app.get("/v1/timeline/{item_id}/probe", dependencies=[Depends(current_user)])
    def probe(item_id: uuid.UUID) -> dict[str, str]:
        return {"item_id": str(item_id)}

    probe_route = ("GET", "/v1/timeline/{item_id}/probe")
    assert without_item_check(probe_app) == [probe_route]
    # Three callers (stranger, author, blocked partner), two ids each.
    assert [(m, p) for m, p, _ in leaks(probe_app, world)] == [probe_route] * 6
