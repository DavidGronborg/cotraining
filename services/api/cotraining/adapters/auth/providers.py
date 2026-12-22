"""Apple and Google ID-token verification against the provider's published keys (THREAT-MODEL T10).

Checks the RS256 signature with the key the token's ``kid`` names, the issuer, the audience (the
configured client ids), the expiry against the injected clock, and the nonce. The key-set fetch
is injected (``jwks_for``), so tests pass a key set built in memory and no test opens a socket.
The production fetch (``https_jwks``) wraps PyJWT's ``PyJWKClient`` and is built lazily: nothing
is fetched until the first sign-in. A ``kid`` missing from the cached set is looked up once more in
a refreshed set (the provider rotated its keys); a fetch that fails raises ``ProviderUnavailable``
(503), never ``InvalidProviderToken`` (401), so an outage does not read as a bad token (review
F-m4). The fetch blocks: the identity service runs ``verify`` off the event loop (review F-M3).
"""

from __future__ import annotations

import hashlib
import threading
from collections.abc import Callable, Mapping
from typing import Any

import jwt

from cotraining.app.ports import (
    Clock,
    InvalidProviderToken,
    ProviderNotConfigured,
    ProviderUnavailable,
    VerifiedIdentity,
)

APPLE = "apple"
GOOGLE = "google"
ALGORITHM = "RS256"

ISSUERS: Mapping[str, tuple[str, ...]] = {
    APPLE: ("https://appleid.apple.com",),
    GOOGLE: ("https://accounts.google.com", "accounts.google.com"),
}
JWKS_URLS: Mapping[str, str] = {
    APPLE: "https://appleid.apple.com/auth/keys",
    GOOGLE: "https://www.googleapis.com/oauth2/v3/certs",
}

type JwksFetch = Callable[[str], jwt.PyJWKSet]


class HttpsJwks:
    """The production fetch: one cached ``PyJWKClient`` per provider, created on first use.

    Calling it returns the cached key set; ``refresh`` fetches the set again.
    """

    def __init__(self) -> None:
        self._clients: dict[str, jwt.PyJWKClient] = {}
        # Verification runs in worker threads (W3 decision 17): fill the cache once per provider.
        self._lock = threading.Lock()

    def _client(self, provider: str) -> jwt.PyJWKClient:
        client = self._clients.get(provider)
        if client is None:
            with self._lock:
                client = self._clients.get(provider)
                if client is None:
                    client = jwt.PyJWKClient(JWKS_URLS[provider])
                    self._clients[provider] = client
        return client

    def __call__(self, provider: str) -> jwt.PyJWKSet:
        return self._client(provider).get_jwk_set()

    def refresh(self, provider: str) -> jwt.PyJWKSet:
        return self._client(provider).get_jwk_set(refresh=True)


def https_jwks() -> HttpsJwks:
    """The production fetch, built without any I/O."""
    return HttpsJwks()


def _key_in(fetch: JwksFetch, provider: str, kid: str) -> jwt.PyJWK | None:
    """The key ``kid`` names in the fetched set, or None.

    ``ProviderUnavailable`` when the fetch itself fails.
    """
    try:
        keys = fetch(provider)
    except (jwt.PyJWTError, OSError, ValueError):
        raise ProviderUnavailable(f"{provider} key set unavailable") from None
    try:
        return keys[kid]
    except KeyError:
        return None


def _expected_nonce(provider: str, nonce: str) -> str:
    # Apple returns the SHA-256 hex of the raw nonce the app sent; Google returns it as sent.
    if provider == APPLE:
        return hashlib.sha256(nonce.encode("utf-8")).hexdigest()
    return nonce


def _email_verified(claims: Mapping[str, Any]) -> bool:
    value = claims.get("email_verified")
    return value is True or value == "true"


class JwksProviderVerifier:
    """Implements ``cotraining.app.ports.ProviderTokenVerifier``."""

    def __init__(
        self,
        jwks_for: JwksFetch,
        audiences: Mapping[str, tuple[str, ...]],
        clock: Clock,
        *,
        refresh_jwks: JwksFetch | None = None,
    ) -> None:
        self._jwks_for = jwks_for
        self._refresh_jwks = refresh_jwks
        self._audiences = audiences
        self._clock = clock

    def _signing_key(self, provider: str, kid: str) -> jwt.PyJWK:
        key = _key_in(self._jwks_for, provider, kid)
        if key is None and self._refresh_jwks is not None:
            key = _key_in(self._refresh_jwks, provider, kid)
        if key is None:
            raise InvalidProviderToken("unknown key id")
        return key

    def configured(self, provider: str) -> bool:
        return bool(self._audiences.get(provider))

    def verify(self, provider: str, id_token: str, nonce: str | None) -> VerifiedIdentity:
        if provider not in ISSUERS:
            raise InvalidProviderToken("unknown provider")
        audiences = self._audiences.get(provider, ())
        if not audiences:
            raise ProviderNotConfigured(f"{provider} sign-in is not configured")
        if not nonce:
            raise InvalidProviderToken("a nonce is required")
        try:
            header = jwt.get_unverified_header(id_token)
        except (jwt.PyJWTError, ValueError, TypeError):
            raise InvalidProviderToken("provider token failed verification") from None
        if header.get("alg") != ALGORITHM:
            raise InvalidProviderToken("unexpected algorithm")
        kid = header.get("kid")
        if not isinstance(kid, str):
            raise InvalidProviderToken("no key id")
        key = self._signing_key(provider, kid)
        try:
            claims = jwt.decode(
                id_token,
                key,
                algorithms=[ALGORITHM],
                audience=list(audiences),
                issuer=list(ISSUERS[provider]),
                options={
                    "require": ["exp", "iat", "iss", "aud", "sub"],
                    "verify_exp": False,
                    "verify_iat": False,
                    "verify_nbf": False,
                },
            )
        except (jwt.PyJWTError, ValueError, TypeError):
            raise InvalidProviderToken("provider token failed verification") from None
        exp = claims.get("exp")
        if not isinstance(exp, int) or self._clock.now().timestamp() >= exp:
            raise InvalidProviderToken("provider token expired")
        if claims.get("nonce") != _expected_nonce(provider, nonce):
            raise InvalidProviderToken("nonce mismatch")
        subject = claims.get("sub")
        if not isinstance(subject, str) or not subject:
            raise InvalidProviderToken("no subject")
        email = claims.get("email")
        return VerifiedIdentity(
            subject=subject,
            email=email if isinstance(email, str) else None,
            email_verified=_email_verified(claims),
        )
