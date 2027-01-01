"""The media routes on the fakes (W14a, wp4-media-pipeline; AC-4.1, AC-4.2, AC-4.4, AC-X8).

401 without a token; 503 without a storage account; the upload intent, complete and the signed
read for a member; the codes of the refusals; no media bytes in any request body; no caching.
"""

from __future__ import annotations

import asyncio
import typing
import uuid
from collections.abc import Callable
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from cotraining.app.ports import UPLOADS
from cotraining.domain.snaps import max_snap_bytes
from cotraining.http import snaps as snap_routes
from tests.app.checkin_support import CheckInWorld
from tests.app.snaps_support import SnapWorld, camera_live, ready_pair, synthetic_jpeg
from tests.http.conftest import app_for

JPEG = "image/jpeg"


def _headers(world: SnapWorld, user: uuid.UUID) -> dict[str, str]:
    return {"Authorization": f"Bearer {world.access.issue(user)}"}


def _live(world: SnapWorld) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
    async def build() -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
        pair = await ready_pair(world)
        session = await camera_live(world, pair.a)
        return pair.a, pair.b, session.id

    return asyncio.run(build())


def _intent(owner: uuid.UUID, session_id: uuid.UUID, **body: object) -> dict[str, object]:
    return {
        "session_id": str(session_id),
        "side": "front",
        "content_type": JPEG,
        "byte_size": 1000,
        **body,
    }


def test_every_media_route_needs_a_token() -> None:
    world = SnapWorld()
    with TestClient(app_for(world)) as client:
        snap = uuid.uuid4()
        for method, path in (
            ("POST", "/v1/media/upload-url"),
            ("POST", f"/v1/media/{snap}/complete"),
            ("GET", f"/v1/media/{snap}/url"),
        ):
            assert client.request(method, path, json={}).status_code == 401


def test_without_storage_the_media_routes_answer_503() -> None:
    world = CheckInWorld()
    user = asyncio.run(world.user("user-synthetic-a"))
    headers = {"Authorization": f"Bearer {world.access.issue(user)}"}
    with TestClient(app_for(world)) as client:
        body = _intent(user, uuid.uuid4())
        assert client.post("/v1/media/upload-url", json=body, headers=headers).status_code == 503
        snap = uuid.uuid4()
        assert client.post(f"/v1/media/{snap}/complete", headers=headers).status_code == 503
        assert client.get(f"/v1/media/{snap}/url", headers=headers).status_code == 503


def test_upload_complete_process_and_read_end_to_end_on_the_fakes() -> None:
    world = SnapWorld()
    owner, partner, session_id = _live(world)
    with TestClient(app_for(world)) as client:
        created = client.post(
            "/v1/media/upload-url", json=_intent(owner, session_id), headers=_headers(world, owner)
        )
        assert created.status_code == 201, created.text
        assert created.headers["cache-control"] == "no-store"
        body = created.json()
        assert set(body) == {"snap_id", "url", "expires_at", "blob_headers"}
        assert body["blob_headers"] == {
            "x-ms-blob-type": "BlockBlob",
            "x-ms-blob-content-type": JPEG,
        }
        snap_id = body["snap_id"]
        name = world.snaps_store.rows[uuid.UUID(snap_id)].upload_blob
        assert name is not None
        world.blobs.simulate_upload(UPLOADS, name, synthetic_jpeg(64, 48), JPEG)

        done = client.post(f"/v1/media/{snap_id}/complete", headers=_headers(world, owner))
        assert done.status_code == 200, done.text
        assert done.json() == {"snap_id": snap_id, "status": "uploaded"}
        # Not ready yet: the one 404 for a member.
        early = client.get(f"/v1/media/{snap_id}/url", headers=_headers(world, partner))
        assert early.status_code == 404

        assert asyncio.run(world.processor.run_once()).ready == 1
        read = client.get(
            f"/v1/media/{snap_id}/url?rendition=thumb", headers=_headers(world, partner)
        )
        assert read.status_code == 200, read.text
        assert read.headers["cache-control"] == "no-store"
        assert read.json()["side"] == "front"
        assert read.json()["url"].startswith("fake://proofs/")


def test_refusals_answer_their_codes() -> None:
    world = SnapWorld()
    owner, partner, session_id = _live(world)
    with TestClient(app_for(world)) as client:
        post = client.post
        assert post(
            "/v1/media/upload-url",
            json=_intent(owner, session_id, content_type="image/png"),
            headers=_headers(world, owner),
        ).json() == {"detail": "unsupported_type"}
        too_big = max_snap_bytes(world.settings) + 1
        refused = post(
            "/v1/media/upload-url",
            json=_intent(owner, session_id, byte_size=too_big),
            headers=_headers(world, owner),
        )
        assert refused.status_code == 422  # the request model's cap answers first
        partner_try = post(
            "/v1/media/upload-url",
            json=_intent(partner, session_id),
            headers=_headers(world, partner),
        )
        assert partner_try.status_code == 404
        extra = post(
            "/v1/media/upload-url",
            json=_intent(owner, session_id, data="AAAA"),
            headers=_headers(world, owner),
        )
        assert extra.status_code == 422  # no bytes field exists: extra fields are refused
        created = post(
            "/v1/media/upload-url", json=_intent(owner, session_id), headers=_headers(world, owner)
        ).json()
        early = post(f"/v1/media/{created['snap_id']}/complete", headers=_headers(world, owner))
        assert (early.status_code, early.json()) == (409, {"detail": "not_uploaded"})
        name = world.snaps_store.rows[uuid.UUID(created["snap_id"])].upload_blob
        assert name is not None
        world.blobs.simulate_upload(UPLOADS, name, b"x", "image/gif")
        bad = post(f"/v1/media/{created['snap_id']}/complete", headers=_headers(world, owner))
        assert (bad.status_code, bad.json()) == (422, {"detail": "unsupported_type"})
        world.clock.advance(timedelta(hours=world.settings.session_max_hours + 1))
        asyncio.run(world.checkin_tick.end_overdue())
        ended = post(
            "/v1/media/upload-url", json=_intent(owner, session_id), headers=_headers(world, owner)
        )
        assert (ended.status_code, ended.json()) == (409, {"detail": "session_not_live"})


def test_complete_after_the_upload_url_expired_answers_409() -> None:
    # Rework round 1, F-M3: an expired URL no longer counts toward the cap; it is never completed.
    world = SnapWorld()
    owner, _, session_id = _live(world)
    with TestClient(app_for(world)) as client:
        created = client.post(
            "/v1/media/upload-url", json=_intent(owner, session_id), headers=_headers(world, owner)
        ).json()
        snap_id = uuid.UUID(created["snap_id"])
        row = world.snaps_store.rows[snap_id]
        assert row.upload_blob is not None
        world.blobs.simulate_upload(UPLOADS, row.upload_blob, synthetic_jpeg(), JPEG)
        world.at(row.upload_expires_at)
        late = client.post(f"/v1/media/{snap_id}/complete", headers=_headers(world, owner))
        assert (late.status_code, late.json()) == (409, {"detail": "upload_expired"})
        assert world.snaps_store.rows[snap_id].status == "pending_upload"


@pytest.mark.parametrize(
    "handler",
    [snap_routes.create_upload_url, snap_routes.complete_upload, snap_routes.get_snap_url],
)
def test_no_media_route_takes_media_bytes(handler: Callable[..., object]) -> None:
    # AC-4.1: the bytes go straight to storage; no route has a file, form, bytes or raw-request
    # parameter, and the one request model has no field that could carry them.
    hints = typing.get_type_hints(handler, include_extras=True)
    for name, hint in hints.items():
        if name == "return":
            continue
        text = repr(hint)
        for marker in ("UploadFile", "File", "Form", "bytes", "starlette.requests.Request"):
            assert marker not in text, (name, text)
    fields = snap_routes.UploadUrlRequest.model_fields
    assert set(fields) == {"session_id", "side", "content_type", "byte_size"}
