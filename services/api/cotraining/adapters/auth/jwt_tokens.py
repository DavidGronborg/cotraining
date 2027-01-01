"""Access tokens: HS256 JWTs signed with a key from configuration (TECH-SPEC:20, W3 decision 2).

The lifetime is ``Settings.access_token_minutes``. The header carries a ``kid`` derived from the
key, so a rotation can keep verifying tokens signed with the previous key until they expire.
Every time check reads the injected clock, never the wall clock.

The admin token (ARCHITECTURE 6, W10 wp9-report-block-admin) is the same JWT with the claim
``adm: true`` and the lifetime ``Settings.admin_token_minutes``; it has no refresh token. The two
never stand in for each other: ``verify`` refuses a token carrying ``adm`` and ``verify_admin``
refuses one without it, so an admin token works only on ``/v1/admin`` and a member token never
does (THREAT-MODEL T13).
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt

from cotraining.adapters.auth.config import SigningKeys
from cotraining.app.ports import Clock
from cotraining.settings import Settings

ALGORITHM = "HS256"
AUDIENCE = "cotraining-app"
KID_HEX_CHARS = 16
_REQUIRED_CLAIMS = ["exp", "iat", "iss", "aud", "sub", "jti"]
ADMIN_CLAIM = "adm"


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
        self._admin_lifetime = timedelta(minutes=settings.admin_token_minutes)
        self._clock = clock

    @property
    def lifetime_seconds(self) -> int:
        return int(self._lifetime.total_seconds())

    @property
    def admin_lifetime_seconds(self) -> int:
        return int(self._admin_lifetime.total_seconds())

    def _encode(self, user_id: UUID, lifetime: timedelta, extra: dict[str, object]) -> str:
        now = self._clock.now()
        claims: dict[str, object] = {
            "sub": str(user_id),
            "iat": int(now.timestamp()),
            "exp": int((now + lifetime).timestamp()),
            "jti": secrets.token_hex(),
            "iss": self._issuer,
            "aud": AUDIENCE,
            **extra,
        }
        return jwt.encode(
            claims, self._current, algorithm=ALGORITHM, headers={"kid": key_id(self._current)}
        )

    def issue(self, user_id: UUID) -> str:
        return self._encode(user_id, self._lifetime, {})

    def issue_admin(self, user_id: UUID) -> str:
        """An admin token: the admin claim, ``admin_token_minutes``, no refresh pair."""
        return self._encode(user_id, self._admin_lifetime, {ADMIN_CLAIM: True})

    def verify(self, token: str) -> UUID:
        """The user id of a valid member token; ``InvalidAccessToken`` otherwise, also for an
        admin token."""
        user_id, admin, _ = self._verify(token)
        if admin:
            raise InvalidAccessToken("an admin token is not a member token")
        return user_id

    def verify_with_expiry(self, token: str) -> tuple[UUID, datetime]:
        """``verify``'s user id and the token's ``exp`` as an aware UTC instant: the live channel
        closes its socket then (ARCHITECTURE 4, W14e). Refuses exactly what ``verify`` refuses."""
        user_id, admin, exp = self._verify(token)
        if admin:
            raise InvalidAccessToken("an admin token is not a member token")
        return user_id, datetime.fromtimestamp(exp, tz=UTC)

    def verify_admin(self, token: str) -> UUID:
        """The user id of a valid admin token; ``InvalidAccessToken`` otherwise, also for a
        member token."""
        user_id, admin, _ = self._verify(token)
        if not admin:
            raise InvalidAccessToken("not an admin token")
        return user_id

    def _verify(self, token: str) -> tuple[UUID, bool, int]:
        """The user id, whether the token carries the admin claim (exactly ``true``) and its
        ``exp``."""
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
            if ADMIN_CLAIM in claims and claims[ADMIN_CLAIM] is not True:
                raise InvalidAccessToken("malformed admin claim")
            return UUID(str(claims["sub"])), ADMIN_CLAIM in claims, exp
        except InvalidAccessToken:
            raise
        except (jwt.PyJWTError, ValueError, TypeError, KeyError):
            raise InvalidAccessToken("invalid access token") from None
