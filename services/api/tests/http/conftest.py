"""An app on the fakes: the identity service of ``tests.app.identity_support``, no database."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from cotraining.composition import Container
from cotraining.http import create_app
from tests.app.identity_support import World


def container_for(world: World, *, google: bool = True) -> Container:
    configured = {"apple", "google"} if google else {"apple"}
    return Container(
        identity=world.service,
        access_tokens=world.access,
        provider_configured=lambda provider: provider in configured,
    )


def app_for(world: World, *, google: bool = True) -> FastAPI:
    container = container_for(world, google=google)
    return create_app(lambda: container)


@pytest.fixture
def world() -> World:
    return World()


@pytest.fixture
def client(world: World) -> Iterator[TestClient]:
    with TestClient(app_for(world)) as test_client:
        yield test_client


def sign_up(client: TestClient, world: World, subject: str = "sub-synthetic-a") -> dict[str, Any]:
    """Sign a synthetic user up with Apple; return the token-pair body."""
    credential = world.provider_credential("apple", subject)
    response = client.post(
        "/v1/auth/apple",
        json={"id_token": credential, "nonce": "n", "age_confirmed_16_plus": True},
    )
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def bearer(pair: dict[str, Any]) -> dict[str, str]:
    return {"Authorization": f"Bearer {pair['access_token']}"}
