"""AC-X7, AC-4.4: every ``{snap_id}`` media route answers 404 to a caller who may not see the snap
(W14a, wp4-media-pipeline).

The routes are enumerated from the OpenAPI schema at collection, as
``test_timeline_membership.py`` does for chat items. Each case checks that the route depends on the
one snap dependency ``cotraining.http.deps.require_snap_member``, and that a signed-in stranger, the
owner who blocked the partner and the blocked partner get the same 404 body for a real snap as for
an id that does not exist. The last test is the in-suite negative control.
"""

from __future__ import annotations

import asyncio
import uuid

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from cotraining.app.ports import UPLOADS
from cotraining.domain.snaps import SnapSide
from cotraining.http import app as module_app
from cotraining.http import create_app
from cotraining.http.deps import current_user, require_snap_member
from tests.app.snaps_support import SnapWorld, camera_live, ready_pair, synthetic_jpeg
from tests.http.conftest import container_for
from tests.http.test_pact_membership import NOT_FOUND_BODY, _calls, _route
from tests.test_openapi_auth import operations

SNAP_PARAM = "{snap_id}"
MEDIA_PREFIX = "/v1/media/"
MEDIA_ROUTES = {
    ("POST", "/v1/media/{snap_id}/complete"),
    ("GET", "/v1/media/{snap_id}/url"),
}


def media_scoped(app: FastAPI) -> list[tuple[str, str]]:
    """Every operation in the schema whose path names a snap."""
    return sorted(
        (m, p) for m, p, _ in operations(app) if p.startswith(MEDIA_PREFIX) and SNAP_PARAM in p
    )


def without_snap_check(app: FastAPI) -> list[tuple[str, str]]:
    return [
        (method, path)
        for method, path in media_scoped(app)
        if require_snap_member not in _calls(_route(app, method, path).dependant)
    ]


async def _ready_snap(world: SnapWorld) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID, uuid.UUID]:
    pair = await ready_pair(world)
    session = await camera_live(world, pair.a)
    intent = await world.snaps.request_upload(pair.a, session.id, SnapSide.BACK, "image/jpeg", 10)
    name = world.snaps_store.rows[intent.snap_id].upload_blob
    assert name is not None
    world.blobs.simulate_upload(UPLOADS, name, synthetic_jpeg(64, 48), "image/jpeg")
    await world.snaps.complete(pair.a, intent.snap_id)
    await world.processor.run_once()
    return intent.snap_id, pair.pact_id, pair.a, pair.b


def leaks(app: FastAPI, world: SnapWorld) -> list[tuple[str, str, int]]:
    """Snap-scoped operations that answer a stranger, the blocking owner or the blocked partner
    anything but the 404 body."""

    async def build() -> tuple[uuid.UUID, uuid.UUID, uuid.UUID, uuid.UUID]:
        snap_id, pact_id, owner, partner = await _ready_snap(world)
        await world.pacts.block(owner, pact_id)
        stranger = await world.user("out-" + uuid.uuid4().hex[:8])
        return snap_id, owner, partner, stranger

    real, owner, partner, stranger = asyncio.run(build())
    found: list[tuple[str, str, int]] = []
    with TestClient(app) as client:
        for user in (stranger, owner, partner):
            headers = {"Authorization": f"Bearer {world.access.issue(user)}"}
            for method, path in media_scoped(app):
                for snap_id in (str(real), str(uuid.uuid4())):
                    target = path.replace(SNAP_PARAM, snap_id)
                    response = client.request(method, target, headers=headers)
                    if response.status_code != 404 or response.json() != NOT_FOUND_BODY:
                        found.append((method, path, response.status_code))
    return found


def _app(world: SnapWorld) -> FastAPI:
    container = container_for(world)
    return create_app(lambda: container)


SCOPED = media_scoped(module_app)


@pytest.mark.parametrize(("method", "path"), SCOPED, ids=[f"{m} {p}" for m, p in SCOPED])
def test_route_answers_404_to_a_non_member(method: str, path: str) -> None:
    world = SnapWorld()
    app = _app(world)
    assert (method, path) not in without_snap_check(app)
    assert [(m, p) for m, p, _ in leaks(app, world) if (m, p) == (method, path)] == []


def test_the_enumeration_covers_every_media_route() -> None:
    assert SCOPED, "no snap-scoped route found: the enumerator would test nothing"
    assert set(SCOPED) == MEDIA_ROUTES


def test_a_missing_and_a_hidden_snap_answer_byte_identical_bodies() -> None:
    world = SnapWorld()
    snap_id, _, _, _ = asyncio.run(_ready_snap(world))
    stranger = asyncio.run(world.user("user-synthetic-c"))
    headers = {"Authorization": f"Bearer {world.access.issue(stranger)}"}
    with TestClient(_app(world)) as client:
        hidden = client.get(f"/v1/media/{snap_id}/url", headers=headers)
        missing = client.get(f"/v1/media/{uuid.uuid4()}/url", headers=headers)
    assert hidden.status_code == missing.status_code == 404
    assert hidden.content == missing.content


def test_the_partner_is_not_refused() -> None:
    world = SnapWorld()
    snap_id, _, _, partner = asyncio.run(_ready_snap(world))
    with TestClient(_app(world)) as client:
        response = client.get(
            f"/v1/media/{snap_id}/url",
            headers={"Authorization": f"Bearer {world.access.issue(partner)}"},
        )
        assert response.status_code == 200, response.text


def test_enumeration_flags_a_route_without_the_snap_check() -> None:
    # Negative control: a snap route guarded by the token alone is reported by both checks.
    world = SnapWorld()
    probe_app = _app(world)

    @probe_app.get("/v1/media/{snap_id}/probe", dependencies=[Depends(current_user)])
    def probe(snap_id: uuid.UUID) -> dict[str, str]:
        return {"snap_id": str(snap_id)}

    probe_route = ("GET", "/v1/media/{snap_id}/probe")
    assert without_snap_check(probe_app) == [probe_route]
    # Three callers (stranger, owner, blocked partner), two ids each.
    assert [(m, p) for m, p, _ in leaks(probe_app, world)] == [probe_route] * 6
