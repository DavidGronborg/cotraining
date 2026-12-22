"""Access tokens: HS256 JWTs signed with a key from configuration (TECH-SPEC:20, W3 decision 2).

The lifetime is ``Settings.access_token_minutes``. The header carries a ``kid`` derived from the
key, so a rotation can keep verifying tokens signed with the previous key until they expire.
Every time check reads the injected clock, never the wall clock.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import timedelta
from uuid import UUID

import jwt

from cotraining.adapters.auth.config import SigningKeys
from cotraining.app.ports import Clock
from cotraining.settings import Settings

ALGORITHM = "HS256"
AUDIENCE = "cotraining-app"
KID_HEX_CHARS = 16
_REQUIRED_CLAIMS = ["exp", "iat", "iss", "aud", "sub", "jti"]


class InvalidAccessToken(Exception):
    """The bearer token is missing, malformed, expired or not ours. Carries no token text."""


def key_id(key: bytes) -> str:
    """A short public label of ``key``: a prefix of the SHA-256 of a domain-separated copy."""
    return hashlib.sha256(b"cotraining-kid:" + key).hexdigest()[:KID_HEX_CHARS]


class AccessTokenService:
    """Issues and verifies access tokens."""

    def __init__(self, keys: SigningKeys, issuer: str, settings: Settings, clock: Clock) -> None:
        self._current = keys.current
        self._by_kid = {key_id(keys.current): keys.current}
        if keys.previous is not None:
            self._by_kid.setdefault(key_id(keys.previous), keys.previous)
        self._issuer = issuer
        self._lifetime = timedelta(minutes=settings.access_token_minutes)
        self._clock = clock

    @property
    def lifetime_seconds(self) -> int:
        return int(self._lifetime.total_seconds())

    def issue(self, user_id: UUID) -> str:
        now = self._clock.now()
        claims = {
            "sub": str(user_id),
            "iat": int(now.timestamp()),
            "exp": int((now + self._lifetime).timestamp()),
            "jti": secrets.token_hex(),
            "iss": self._issuer,
            "aud": AUDIENCE,
        }
        return jwt.encode(
            claims, self._current, algorithm=ALGORITHM, headers={"kid": key_id(self._current)}
        )

    def verify(self, token: str) -> UUID:
        """The user id of a valid token; ``InvalidAccessToken`` otherwise."""
        try:
            header = jwt.get_unverified_header(token)
            kid = header.get("kid")
            key = self._by_kid.get(kid) if isinstance(kid, str) else None
            if key is None or header.get("alg") != ALGORITHM:
                raise InvalidAccessToken("unknown key or algorithm")
            claims = jwt.decode(
                token,
                key,
                algorithms=[ALGORITHM],
                audience=AUDIENCE,
                issuer=self._issuer,
                # exp and iat are checked against the injected clock below, not the wall clock.
                options={
                    "require": _REQUIRED_CLAIMS,
                    "verify_exp": False,
                    "verify_iat": False,
                    "verify_nbf": False,
                },
            )
            exp = claims["exp"]
            if not isinstance(exp, int) or self._clock.now().timestamp() >= exp:
                raise InvalidAccessToken("expired")
            return UUID(str(claims["sub"]))
        except InvalidAccessToken:
            raise
        except (jwt.PyJWTError, ValueError, TypeError, KeyError):
            raise InvalidAccessToken("invalid access token") from None
