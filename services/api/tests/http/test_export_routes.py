"""The export routes on the fakes (W10, AC-9.2): request, status, file; another user's id and an
expired export are 404; no sink answers 503; every route needs a token."""

from __future__ import annotations

import io
import zipfile
from collections.abc import Iterator
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from cotraining.app.export.service import ExportService
from tests.app.erasure_support import ErasureWorld
from tests.http.conftest import app_for, bearer, sign_up


@pytest.fixture
def erasure_world() -> ErasureWorld:
    return ErasureWorld()


@pytest.fixture
def erasure_client(erasure_world: ErasureWorld) -> Iterator[TestClient]:
    with TestClient(app_for(erasure_world)) as test_client:
        yield test_client


def _request(client: TestClient, pair: dict[str, object]) -> dict[str, object]:
    response = client.post("/v1/me/export", headers=bearer(pair))
    assert response.status_code == 202, response.text
    body: dict[str, object] = response.json()
    return body


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", "/v1/me/export"),
        ("get", "/v1/me/exports/00000000-0000-0000-0000-000000000001"),
        ("get", "/v1/me/exports/00000000-0000-0000-0000-000000000001/file"),
    ],
)
def test_every_export_route_needs_a_token(
    erasure_client: TestClient, method: str, path: str
) -> None:
    assert erasure_client.request(method, path).status_code == 401


def test_request_then_read_status_and_file(
    erasure_client: TestClient, erasure_world: ErasureWorld
) -> None:
    pair = sign_up(erasure_client, erasure_world)
    body = _request(erasure_client, pair)
    assert body["status"] == "ready"
    export_id = body["export_id"]

    status = erasure_client.get(f"/v1/me/exports/{export_id}", headers=bearer(pair))
    assert status.status_code == 200
    assert status.json()["export_id"] == export_id

    file = erasure_client.get(f"/v1/me/exports/{export_id}/file", headers=bearer(pair))
    assert file.status_code == 200
    assert file.headers["content-type"] == "application/zip"
    assert file.headers["content-disposition"].startswith("attachment;")
    assert file.headers["cache-control"] == "no-store"
    with zipfile.ZipFile(io.BytesIO(file.content)) as archive:
        assert "profile.json" in archive.namelist()


def test_another_user_reads_neither_the_status_nor_the_file(
    erasure_client: TestClient, erasure_world: ErasureWorld
) -> None:
    a = sign_up(erasure_client, erasure_world, "sub-synthetic-a")
    b = sign_up(erasure_client, erasure_world, "sub-synthetic-b")
    export_id = _request(erasure_client, a)["export_id"]
    for path in (f"/v1/me/exports/{export_id}", f"/v1/me/exports/{export_id}/file"):
        assert erasure_client.get(path, headers=bearer(b)).status_code == 404


def test_an_expired_export_has_no_file(
    erasure_client: TestClient, erasure_world: ErasureWorld
) -> None:
    pair = sign_up(erasure_client, erasure_world)
    export_id = _request(erasure_client, pair)["export_id"]
    erasure_world.clock.advance(timedelta(hours=erasure_world.settings.export_ttl_hours))
    pair = sign_up(erasure_client, erasure_world)  # a fresh access token at the new instant
    status = erasure_client.get(f"/v1/me/exports/{export_id}", headers=bearer(pair))
    assert status.json()["status"] == "expired"
    file = erasure_client.get(f"/v1/me/exports/{export_id}/file", headers=bearer(pair))
    assert file.status_code == 404


def test_without_a_sink_the_export_answers_503(erasure_world: ErasureWorld) -> None:
    erasure_world.exports = ExportService(
        uow_factory=erasure_world.uow,
        clock=erasure_world.clock,
        ids=erasure_world.ids,
        settings=erasure_world.settings,
        sink=None,
    )
    with TestClient(app_for(erasure_world)) as client:
        pair = sign_up(client, erasure_world)
        assert client.post("/v1/me/export", headers=bearer(pair)).status_code == 503


def test_a_second_request_in_the_window_answers_the_same_export(
    erasure_client: TestClient, erasure_world: ErasureWorld
) -> None:
    pair = sign_up(erasure_client, erasure_world)
    first = _request(erasure_client, pair)["export_id"]
    assert _request(erasure_client, pair)["export_id"] == first  # F-M4, rework round 2
    assert len(erasure_world.sink.files) == 1


def test_an_export_after_the_erasure_request_answers_401(
    erasure_client: TestClient, erasure_world: ErasureWorld
) -> None:
    pair = sign_up(erasure_client, erasure_world)
    assert erasure_client.delete("/v1/me", headers=bearer(pair)).status_code == 202
    response = erasure_client.post("/v1/me/export", headers=bearer(pair))
    assert response.status_code == 401  # F-m6, rework round 2
    assert erasure_world.export_store.tables.rows == {}
