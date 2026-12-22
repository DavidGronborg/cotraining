"""Apple and Google ID-token verification on a synthetic key set: no network (AC-1.1, AC-1.2)."""

from __future__ import annotations

import hashlib
import secrets
import socket
import threading
import time
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pytest

from cotraining.adapters.auth import providers
from cotraining.adapters.auth.providers import (
    APPLE,
    GOOGLE,
    JwksProviderVerifier,
    https_jwks,
)
from cotraining.app.ports import (
    InvalidProviderToken,
    ProviderNotConfigured,
    ProviderUnavailable,
)
from tests.auth.keys import SigningPair, key_set, new_pair, sign_id
from tests.fakes import FixedClock

NOW = datetime(2026, 12, 21, 9, 30, tzinfo=UTC)
APPLE_AUD = "dk.dsgit.cotraining"
GOOGLE_AUD = "synthetic-client.apps.example.test"
ISS = {APPLE: "https://appleid.apple.com", GOOGLE: "https://accounts.google.com"}
AUD = {APPLE: APPLE_AUD, GOOGLE: GOOGLE_AUD}


@pytest.fixture(scope="module")
def pair() -> SigningPair:
    return new_pair()


def _verifier(pair: SigningPair, now: datetime = NOW) -> JwksProviderVerifier:
    keys = key_set(pair)
    return JwksProviderVerifier(
        lambda _provider: keys, {APPLE: (APPLE_AUD,), GOOGLE: (GOOGLE_AUD,)}, FixedClock(now)
    )


def _nonce_claim(provider: str, raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest() if provider == APPLE else raw


def _signed(pair: SigningPair, provider: str, raw_nonce: str, **overrides: Any) -> str:
    args: dict[str, Any] = {
        "issuer": ISS[provider],
        "audience": AUD[provider],
        "subject": "sub-synthetic-a",
        "now": NOW,
        "nonce_claim": _nonce_claim(provider, raw_nonce),
        "extra": {"email": "user-synthetic-a@example.test", "email_verified": "true"},
    }
    args.update(overrides)
    return sign_id(pair, **args)


@pytest.mark.parametrize("provider", [APPLE, GOOGLE])
def test_valid_token_verifies(pair: SigningPair, provider: str) -> None:
    raw = secrets.token_urlsafe()
    identity = _verifier(pair).verify(provider, _signed(pair, provider, raw), raw)
    assert identity.subject == "sub-synthetic-a"
    assert identity.email == "user-synthetic-a@example.test"
    assert identity.email_verified is True


def test_google_short_issuer_is_accepted(pair: SigningPair) -> None:
    raw = secrets.token_urlsafe()
    credential = _signed(pair, GOOGLE, raw, issuer="accounts.google.com")
    assert _verifier(pair).verify(GOOGLE, credential, raw).subject == "sub-synthetic-a"


@pytest.mark.parametrize("provider", [APPLE, GOOGLE])
@pytest.mark.parametrize(
    "case",
    ["wrong issuer", "wrong audience", "expired", "wrong nonce", "unknown key", "no nonce sent"],
)
def test_bad_tokens_are_refused(pair: SigningPair, provider: str, case: str) -> None:
    raw = secrets.token_urlsafe()
    sent_nonce: str | None = raw
    if case == "wrong issuer":
        credential = _signed(pair, provider, raw, issuer="https://issuer.example.test")
    elif case == "wrong audience":
        credential = _signed(pair, provider, raw, audience="other.example.test")
    elif case == "expired":
        credential = _signed(pair, provider, raw, now=NOW - timedelta(hours=1))
    elif case == "wrong nonce":
        credential = _signed(pair, provider, secrets.token_urlsafe())
    elif case == "unknown key":
        credential = _signed(new_pair(), provider, raw)
    else:
        credential = _signed(pair, provider, raw)
        sent_nonce = None
    with pytest.raises(InvalidProviderToken) as caught:
        _verifier(pair).verify(provider, credential, sent_nonce)
    assert credential not in str(caught.value)


def test_expiry_uses_the_injected_clock(pair: SigningPair) -> None:
    raw = secrets.token_urlsafe()
    credential = _signed(pair, APPLE, raw, lifetime=timedelta(minutes=10))
    assert _verifier(pair, NOW + timedelta(minutes=9)).verify(APPLE, credential, raw)
    with pytest.raises(InvalidProviderToken):
        _verifier(pair, NOW + timedelta(minutes=10)).verify(APPLE, credential, raw)


def test_hs256_and_garbage_are_refused(pair: SigningPair) -> None:
    raw = secrets.token_urlsafe()
    hmac_signed = jwt.encode(
        {
            "iss": ISS[APPLE],
            "aud": APPLE_AUD,
            "sub": "sub-synthetic-a",
            "iat": int(NOW.timestamp()),
            "exp": int((NOW + timedelta(minutes=5)).timestamp()),
            "nonce": _nonce_claim(APPLE, raw),
        },
        secrets.token_bytes(32),
        algorithm="HS256",
        headers={"kid": pair.kid},
    )
    for credential in (hmac_signed, "not-a-jwt", ""):
        with pytest.raises(InvalidProviderToken):
            _verifier(pair).verify(APPLE, credential, raw)


def test_unconfigured_provider_raises_not_configured(pair: SigningPair) -> None:
    keys = key_set(pair)
    verifier = JwksProviderVerifier(lambda _p: keys, {APPLE: (APPLE_AUD,)}, FixedClock(NOW))
    assert not verifier.configured(GOOGLE)
    with pytest.raises(ProviderNotConfigured):
        verifier.verify(GOOGLE, _signed(pair, GOOGLE, "n"), "n")


def test_production_fetch_opens_no_socket_when_built(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("a socket was opened")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    fetch = https_jwks()
    JwksProviderVerifier(fetch, {APPLE: (APPLE_AUD,)}, FixedClock(NOW))


# --- rework round 2: key rotation and outages (review F-m4) -------------------------------------


def test_an_unknown_kid_is_looked_up_once_in_a_refreshed_set(pair: SigningPair) -> None:
    rotated = new_pair()
    refreshes: list[str] = []
    stale = key_set(pair)
    fresh = key_set(pair, rotated)

    def refresh(provider: str) -> jwt.PyJWKSet:
        refreshes.append(provider)
        return fresh

    verifier = JwksProviderVerifier(
        lambda _p: stale, {APPLE: (APPLE_AUD,)}, FixedClock(NOW), refresh_jwks=refresh
    )
    assert verifier.verify(APPLE, _signed(pair, APPLE, "n"), "n").subject == "sub-synthetic-a"
    assert refreshes == []
    assert verifier.verify(APPLE, _signed(rotated, APPLE, "n"), "n").subject == "sub-synthetic-a"
    assert refreshes == [APPLE]


def test_a_kid_missing_after_the_refresh_is_invalid(pair: SigningPair) -> None:
    keys = key_set(pair)
    verifier = JwksProviderVerifier(
        lambda _p: keys, {APPLE: (APPLE_AUD,)}, FixedClock(NOW), refresh_jwks=lambda _p: keys
    )
    with pytest.raises(InvalidProviderToken):
        verifier.verify(APPLE, _signed(new_pair(), APPLE, "n"), "n")


@pytest.mark.parametrize(
    "error",
    [jwt.PyJWKClientConnectionError("synthetic outage"), OSError("synthetic outage")],
    ids=["client-error", "os-error"],
)
def test_a_failed_key_set_fetch_is_unavailable_not_invalid(
    pair: SigningPair, error: Exception
) -> None:
    def failing(_provider: str) -> jwt.PyJWKSet:
        raise error

    verifier = JwksProviderVerifier(failing, {APPLE: (APPLE_AUD,)}, FixedClock(NOW))
    with pytest.raises(ProviderUnavailable):
        verifier.verify(APPLE, _signed(pair, APPLE, "n"), "n")


def test_a_failed_refresh_is_unavailable(pair: SigningPair) -> None:
    keys = key_set(pair)

    def failing(_provider: str) -> jwt.PyJWKSet:
        raise jwt.PyJWKClientConnectionError("synthetic outage")

    verifier = JwksProviderVerifier(
        lambda _p: keys, {APPLE: (APPLE_AUD,)}, FixedClock(NOW), refresh_jwks=failing
    )
    with pytest.raises(ProviderUnavailable):
        verifier.verify(APPLE, _signed(new_pair(), APPLE, "n"), "n")


class _RecordingJwkClient:
    """Stands in for ``jwt.PyJWKClient``: records each construction and fetch, opens nothing."""

    built: list[str] = []
    fetches: list[tuple[str, bool]] = []

    def __init__(self, uri: str) -> None:
        self.uri = uri
        _RecordingJwkClient.built.append(uri)

    def get_jwk_set(self, refresh: bool = False) -> str:
        _RecordingJwkClient.fetches.append((self.uri, refresh))
        return f"set-for-{self.uri}"


@pytest.fixture
def recording_client(monkeypatch: pytest.MonkeyPatch) -> type[_RecordingJwkClient]:
    _RecordingJwkClient.built = []
    _RecordingJwkClient.fetches = []
    monkeypatch.setattr(jwt, "PyJWKClient", _RecordingJwkClient)
    return _RecordingJwkClient


def test_the_production_fetch_caches_one_client_per_provider(
    recording_client: type[_RecordingJwkClient],
) -> None:
    # Review F-m23: HttpsJwks itself, with PyJWKClient replaced, so no socket is opened.
    fetch = providers.HttpsJwks()
    fetch(APPLE)
    fetch(APPLE)
    assert recording_client.built == [providers.JWKS_URLS[APPLE]]
    assert recording_client.fetches == [(providers.JWKS_URLS[APPLE], False)] * 2
    fetch(GOOGLE)
    assert recording_client.built == [providers.JWKS_URLS[APPLE], providers.JWKS_URLS[GOOGLE]]


def test_the_production_refresh_refetches_through_the_cached_client(
    recording_client: type[_RecordingJwkClient],
) -> None:
    fetch = providers.HttpsJwks()
    fetch(APPLE)
    fetch.refresh(APPLE)
    assert recording_client.built == [providers.JWKS_URLS[APPLE]]
    assert recording_client.fetches[-1] == (providers.JWKS_URLS[APPLE], True)


def test_concurrent_first_fetches_build_one_client(monkeypatch: pytest.MonkeyPatch) -> None:
    # Round-2 review RT9: verification runs in worker threads (asyncio.to_thread), so two
    # first sign-ins may fill the client cache at once.
    built: list[str] = []
    entered = threading.Event()
    release = threading.Event()

    class _SlowClient(_RecordingJwkClient):
        def __init__(self, uri: str) -> None:
            built.append(uri)
            entered.set()
            release.wait(timeout=5)
            self.uri = uri

    monkeypatch.setattr(jwt, "PyJWKClient", _SlowClient)
    fetch = providers.HttpsJwks()
    barrier = threading.Barrier(2)
    threads = [
        threading.Thread(target=lambda: (barrier.wait(timeout=5), fetch(APPLE))) for _ in range(2)
    ]
    for thread in threads:
        thread.start()
    assert entered.wait(timeout=5)
    time.sleep(0.05)  # give the second thread time to reach the cache, were it unguarded
    release.set()
    for thread in threads:
        thread.join(timeout=5)
    assert built == [providers.JWKS_URLS[APPLE]]
