"""AC-X8: every route outside the public list needs a bearer token, read from the OpenAPI schema.

Two checks run over every operation in the schema: it declares the ``bearerAuth`` security
requirement, and it really answers 401 with no token and with a garbage one. A route that declares
security but forgets the dependency, or the reverse, fails. The public list cannot rot: every
entry must exist in the schema.
The last test is the in-suite negative control: an extra unauthenticated route is reported.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from cotraining.http import app as module_app
from cotraining.http import create_app
from cotraining.http.deps import BEARER_SCHEME
from tests.app.identity_support import World
from tests.http.conftest import app_for

PUBLIC: dict[tuple[str, str], str] = {
    ("GET", "/health"): "liveness, unversioned (W0)",
    ("POST", "/v1/auth/apple"): "sign-in: Apple ID token (AC-1.1)",
    ("POST", "/v1/auth/google"): "sign-in: Google ID token (AC-1.2)",
    ("POST", "/v1/auth/magic-link"): "sign-in: request a magic link (AC-1.3)",
    ("POST", "/v1/auth/magic-link/verify"): "sign-in: exchange a magic link (AC-1.3)",
    ("POST", "/v1/auth/refresh"): "the refresh token is the credential (AC-1.4)",
    ("POST", "/v1/auth/logout"): "the refresh token is the credential (AC-1.4)",
    ("POST", "/v1/auth/dev"): "D8 dev sign-in, 404 unless every guard holds",
    ("GET", "/v1/invites/{code}"): "invite preview: the code is the credential (AC-2.2, AC-X8)",
    ("POST", "/v1/auth/admin/sign-in"): "admin sign-in: allow-listed provider ID token (ARCH 6)",
}
# The admin surface (ARCHITECTURE 6, W10): secured by the admin claim and hidden, so without a
# valid admin token it answers 404, never 401 (``tests/http/test_admin_routes.py``).
HIDDEN_PREFIX = "/v1/admin/"
METHODS = ("get", "put", "post", "delete", "patch", "head", "options", "trace")


def operations(app: FastAPI) -> list[tuple[str, str, dict[str, Any]]]:
    schema = app.openapi()
    return [
        (method.upper(), path, op)
        for path, item in schema["paths"].items()
        for method, op in item.items()
        if method in METHODS
    ]


def undeclared(app: FastAPI) -> list[tuple[str, str]]:
    """Non-public operations without the bearerAuth security requirement."""
    return [
        (method, path)
        for method, path, op in operations(app)
        if (method, path) not in PUBLIC
        and not any(BEARER_SCHEME in req for req in op.get("security", []))
    ]


def _concrete(path: str) -> str:
    out = path
    while "{" in out:
        start, end = out.index("{"), out.index("}")
        out = out[:start] + str(uuid.UUID(int=1)) + out[end + 1 :]
    return out


NO_TOKEN = "no token"  # noqa: S105 - a probe label, not a credential
GARBAGE_TOKEN = "garbage token"  # noqa: S105 - a probe label, not a credential
PROBES: dict[str, dict[str, str]] = {
    NO_TOKEN: {},
    GARBAGE_TOKEN: {"Authorization": "Bearer not-a-real-credential"},
}


def unguarded(app: FastAPI) -> list[tuple[str, str, str, int]]:
    """Non-public operations that answer anything but 401 without a token or with a garbage one
    (404 for a hidden admin operation).

    Each finding names its probe, so a caller can tolerate one status for one probe only.
    """
    found: list[tuple[str, str, str, int]] = []
    with TestClient(app) as client:
        for method, path, _ in operations(app):
            if (method, path) in PUBLIC:
                continue
            for probe, headers in PROBES.items():
                response = client.request(method, _concrete(path), headers=headers, json={})
                expected = 404 if path.startswith(HIDDEN_PREFIX) else 401
                if response.status_code != expected:
                    found.append((method, path, probe, response.status_code))
    return found


@pytest.fixture
def fake_app() -> Iterator[FastAPI]:
    yield app_for(World())


def test_every_operation_is_public_or_secured() -> None:
    assert undeclared(module_app) == []


def test_every_secured_operation_refuses_without_a_token(fake_app: FastAPI) -> None:
    assert unguarded(fake_app) == []


def test_module_app_refuses_without_a_token_even_unconfigured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("COTRAINING_JWT_SIGNING_KEY", raising=False)
    monkeypatch.delenv("COTRAINING_DATABASE_URL", raising=False)
    # No token never reaches a handler: 401, before the graph is needed. A garbage token needs the
    # unconfigured graph to be checked, so it may answer 503 there, and only there (review F-m8).
    found = [
        (m, p, probe, code)
        for m, p, probe, code in unguarded(module_app)
        if not (probe == GARBAGE_TOKEN and code == 503)
    ]
    assert found == []


def test_public_list_does_not_rot() -> None:
    present = {(m, p) for m, p, _ in operations(module_app)}
    for entry in PUBLIC:
        assert entry in present, f"{entry} is public but no longer exists"


def test_module_app_and_test_app_share_the_schema(fake_app: FastAPI) -> None:
    assert module_app.openapi()["paths"] == fake_app.openapi()["paths"]


def test_enumeration_flags_an_unauthenticated_route() -> None:
    # Negative control: the same helpers report a route added without the bearer dependency.
    world = World()
    probe_app = app_for(world)

    @probe_app.get("/v1/probe")
    def probe() -> dict[str, str]:
        return {"status": "ok"}

    assert undeclared(probe_app) == [("GET", "/v1/probe")]
    assert [(m, p, label) for m, p, label, _ in unguarded(probe_app)] == [
        ("GET", "/v1/probe", NO_TOKEN),
        ("GET", "/v1/probe", GARBAGE_TOKEN),
    ]
    assert create_app is not None
