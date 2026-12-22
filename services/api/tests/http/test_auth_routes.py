"""``/v1/auth/*`` status codes on the fakes (AC-1.1 to AC-1.5, D8)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from cotraining.app.ports import ProviderUnavailable, VerifiedIdentity
from cotraining.http import app as module_app
from cotraining.settings import DEFAULTS
from tests.app.identity_support import DEV_ADDRESS, World
from tests.http.conftest import app_for, sign_up

ADDRESS = "user-synthetic-a@example.test"


def test_apple_sign_up_then_sign_in_is_the_same_user(client: TestClient, world: World) -> None:
    first = sign_up(client, world)
    assert first["token_type"] == "bearer"  # noqa: S105 - the OAuth token type
    assert first["expires_in"] == world.settings.access_token_minutes * 60
    again = world.provider_credential("apple", "sub-synthetic-a")
    second = client.post("/v1/auth/apple", json={"id_token": again, "nonce": "n"})
    assert second.status_code == 200
    assert world.access.verify(second.json()["access_token"]) == world.access.verify(
        first["access_token"]
    )


@pytest.mark.parametrize("path", ["/v1/auth/apple", "/v1/auth/google"])
def test_invalid_provider_token_is_401(client: TestClient, path: str) -> None:
    response = client.post(path, json={"id_token": "unknown", "nonce": "n"})
    assert response.status_code == 401


def test_new_user_without_16_plus_is_422_and_creates_nothing(
    client: TestClient, world: World
) -> None:
    credential = world.provider_credential("google", "sub-synthetic-g")
    response = client.post("/v1/auth/google", json={"id_token": credential, "nonce": "n"})
    assert response.status_code == 422
    assert response.json()["detail"] == "age_confirmation_required"
    assert world.store.tables.users == {}
    assert world.events == []


def test_google_unconfigured_is_503(world: World) -> None:
    with TestClient(app_for(world, google=False)) as client:
        credential = world.provider_credential("google", "sub-synthetic-g")
        response = client.post(
            "/v1/auth/google",
            json={"id_token": credential, "nonce": "n", "age_confirmed_16_plus": True},
        )
    assert response.status_code == 503


def test_bad_sign_up_fields_are_422(client: TestClient, world: World) -> None:
    credential = world.provider_credential("apple", "sub-synthetic-z")
    for extra in ({"timezone": "Mars/Olympus"}, {"locale": "de"}, {"unknown": 1}):
        response = client.post(
            "/v1/auth/apple",
            json={"id_token": credential, "nonce": "n", "age_confirmed_16_plus": True, **extra},
        )
        assert response.status_code == 422, extra
    assert world.events == []


@pytest.mark.parametrize("key", ["America", "Etc"])
def test_a_directory_timezone_in_a_sign_up_body_is_422(
    client: TestClient, world: World, key: str
) -> None:
    assert client.post("/v1/auth/magic-link", json={"email": ADDRESS}).status_code == 202
    count = len(world.events)
    body = {"token": world.last_link_secret(), "age_confirmed_16_plus": True, "timezone": key}
    assert client.post("/v1/auth/magic-link/verify", json=body).status_code == 422
    assert len(world.events) == count


def test_magic_link_is_202_for_any_address_and_works_once(client: TestClient, world: World) -> None:
    for address in (ADDRESS, "nobody-synthetic@example.test"):
        response = client.post("/v1/auth/magic-link", json={"email": address})
        assert response.status_code == 202
        assert response.content == b""
    assert client.post("/v1/auth/magic-link", json={"email": "not-an-address"}).status_code == 422

    world.mail.sent = [s for s in world.mail.sent if s.to == ADDRESS]
    secret = world.last_link_secret()
    body = {"token": secret, "age_confirmed_16_plus": True, "locale": "en"}
    first = client.post("/v1/auth/magic-link/verify", json=body)
    assert first.status_code == 200
    assert client.post("/v1/auth/magic-link/verify", json=body).status_code == 401


def test_refresh_rotates_and_reuse_is_401_with_the_family_revoked(
    client: TestClient, world: World
) -> None:
    pair = sign_up(client, world)
    rotated = client.post("/v1/auth/refresh", json={"refresh_token": pair["refresh_token"]})
    assert rotated.status_code == 200

    reused = client.post("/v1/auth/refresh", json={"refresh_token": pair["refresh_token"]})
    assert reused.status_code == 401
    assert world.event_types()[-1] == "refresh_family_revoked"
    assert all(r.revoked_at is not None for r in world.store.tables.refresh.values())
    successor = rotated.json()["refresh_token"]
    assert client.post("/v1/auth/refresh", json={"refresh_token": successor}).status_code == 401


def test_logout_is_204_and_idempotent(client: TestClient, world: World) -> None:
    pair = sign_up(client, world)
    body = {"refresh_token": pair["refresh_token"]}
    assert client.post("/v1/auth/logout", json=body).status_code == 204
    assert client.post("/v1/auth/logout", json=body).status_code == 204
    assert client.post("/v1/auth/refresh", json=body).status_code == 401


def _dev_body(world: World, phrase: str | None = None) -> dict[str, object]:
    return {
        "email": DEV_ADDRESS,
        "passphrase": phrase if phrase is not None else world.dev_phrase,
        "age_confirmed_16_plus": True,
    }


def test_dev_sign_in_is_404_by_default(client: TestClient, world: World) -> None:
    assert client.post("/v1/auth/dev", json=_dev_body(world)).status_code == 404
    assert world.events == []


def test_dev_sign_in_with_every_guard() -> None:
    world = World(dev_enabled=True)
    with TestClient(app_for(world)) as client:
        assert client.post("/v1/auth/dev", json=_dev_body(world, "wrong")).status_code == 401
        other = {**_dev_body(world), "email": "user-synthetic-x@example.test"}
        assert client.post("/v1/auth/dev", json=other).status_code == 401
        response = client.post("/v1/auth/dev", json=_dev_body(world))
    assert response.status_code == 200
    assert world.event_types() == ["user_signed_up"]


def test_module_app_needs_no_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("COTRAINING_DATABASE_URL", "COTRAINING_JWT_SIGNING_KEY"):
        monkeypatch.delenv(name, raising=False)
    client = TestClient(module_app)
    assert client.get("/health").status_code == 200
    response = client.post("/v1/auth/refresh", json={"refresh_token": "x"})
    assert response.status_code == 503
    assert client.get("/v1/me").status_code == 401


# --- rework round 2 (review F-M2, F-m1, F-m2, F-m4, F-m6) -------------------------------------


def test_token_responses_are_not_stored(client: TestClient, world: World) -> None:
    credential = world.provider_credential("apple", "sub-synthetic-ns")
    signed = client.post(
        "/v1/auth/apple",
        json={"id_token": credential, "nonce": "n", "age_confirmed_16_plus": True},
    )
    rotated = client.post(
        "/v1/auth/refresh", json={"refresh_token": signed.json()["refresh_token"]}
    )
    for response in (signed, rotated):
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        assert response.headers["pragma"] == "no-cache"


def test_a_provider_outage_is_503_not_401(client: TestClient, world: World) -> None:
    def unavailable(provider: str, id_token: str, nonce: str | None) -> VerifiedIdentity:
        raise ProviderUnavailable("synthetic outage")

    credential = world.provider_credential("apple", "sub-synthetic-outage")
    world.verifier.verify = unavailable  # type: ignore[method-assign]
    response = client.post(
        "/v1/auth/apple",
        json={"id_token": credential, "nonce": "n", "age_confirmed_16_plus": True},
    )
    assert response.status_code == 503
    assert response.json()["detail"] == "provider unavailable"
    assert world.events == []


def test_the_schema_documents_every_reachable_status() -> None:
    paths = module_app.openapi()["paths"]
    for path in ("/v1/auth/apple", "/v1/auth/google"):
        assert {"401", "422", "503"} <= set(paths[path]["post"]["responses"]), path
    for method, path in (
        ("get", "/v1/me"),
        ("patch", "/v1/me"),
        ("post", "/v1/me/devices"),
        ("delete", "/v1/me/devices/{device_id}"),
    ):
        assert {"401", "503"} <= set(paths[path][method]["responses"]), (method, path)


def _link_requests(world: World, forwarded: list[str], trusted: str) -> int:
    """Request one link per entry, each from the forwarded client named; return links sent."""
    app = ProxyHeadersMiddleware(app_for(world), trusted_hosts=trusted)  # type: ignore[arg-type]
    with TestClient(app) as client:  # type: ignore[arg-type]
        for n, address in enumerate(forwarded):
            response = client.post(
                "/v1/auth/magic-link",
                json={"email": f"user-synthetic-{n}@example.test"},
                headers={"X-Forwarded-For": address},
            )
            assert response.status_code == 202
    return len(world.mail.sent)


def test_the_client_limit_keys_on_the_forwarded_caller_behind_a_trusted_hop() -> None:
    world = World()
    over = world.settings.magic_link_requests_per_client + 1
    callers = [f"192.0.2.{n + 1}" for n in range(over)]
    # TestClient's peer is "testclient": trusting it stands for trusting the ingress hop.
    assert _link_requests(world, callers, trusted="testclient") == over


def test_one_forwarded_caller_is_still_limited() -> None:
    world = World()
    over = world.settings.magic_link_requests_per_client + 1
    assert _link_requests(world, ["192.0.2.9"] * over, trusted="testclient") == (
        world.settings.magic_link_requests_per_client
    )


def test_an_untrusted_hop_cannot_choose_its_client_key() -> None:
    world = World()
    over = world.settings.magic_link_requests_per_client + 1
    callers = [f"192.0.2.{n + 1}" for n in range(over)]
    assert _link_requests(world, callers, trusted="127.0.0.1") == (
        world.settings.magic_link_requests_per_client
    )


def test_two_forwarded_clients_have_separate_budgets() -> None:
    # Task major 2: client A spends its whole budget and one more; client B, behind the same
    # trusted hop, is still served. A key on the hop (or on nothing) would refuse B.
    world = World()
    limit = world.settings.magic_link_requests_per_client
    callers = ["192.0.2.1"] * (limit + 1) + ["192.0.2.2"]
    assert _link_requests(world, callers, trusted="testclient") == limit + 1
    assert world.mail.sent[-1].to == f"user-synthetic-{limit + 1}@example.test"


_CAPPED = [
    ("/v1/auth/apple", "id_token", {"nonce": "n", "age_confirmed_16_plus": True}),
    ("/v1/auth/google", "id_token", {"nonce": "n", "age_confirmed_16_plus": True}),
    ("/v1/auth/magic-link/verify", "token", {"age_confirmed_16_plus": True}),
    ("/v1/auth/refresh", "refresh_token", {}),
    ("/v1/auth/logout", "refresh_token", {}),
    ("/v1/auth/dev", "passphrase", {"email": DEV_ADDRESS, "age_confirmed_16_plus": True}),
]


@pytest.mark.parametrize(("path", "name", "rest"), _CAPPED, ids=[c[0] for c in _CAPPED])
def test_an_over_cap_credential_field_is_422(path: str, name: str, rest: dict[str, object]) -> None:
    # Review F-m19: every request string is capped; a credential is refused before any command.
    world = World(dev_enabled=True)
    oversized = "x" * (DEFAULTS.credential_field_max_chars + 1)
    with TestClient(app_for(world)) as client:
        assert client.post(path, json={name: oversized, **rest}).status_code == 422
    assert world.events == []


def test_a_credential_at_the_cap_reaches_the_command() -> None:
    world = World()
    at_cap = "x" * DEFAULTS.credential_field_max_chars
    with TestClient(app_for(world)) as client:
        response = client.post("/v1/auth/refresh", json={"refresh_token": at_cap})
    assert response.status_code == 401
