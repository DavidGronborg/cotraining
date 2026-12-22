"""Synthetic provider keys and ID tokens, built in memory at test time.

No key, PEM block or JWT-shaped string is written in the repository: every RSA key is generated
when a test runs, and every ID token is signed in the test (``scripts/secret-scan.mjs``).
"""

from __future__ import annotations

import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

RSA_EXPONENT = 65537
RSA_BITS = 2048


@dataclass(frozen=True)
class SigningPair:
    """One synthetic RSA key with its key id."""

    kid: str
    private: rsa.RSAPrivateKey

    def public_jwk(self) -> dict[str, Any]:
        jwk: dict[str, Any] = json.loads(RSAAlgorithm.to_jwk(self.private.public_key()))
        jwk.update({"kid": self.kid, "alg": "RS256", "use": "sig"})
        return jwk


def new_pair() -> SigningPair:
    private = rsa.generate_private_key(public_exponent=RSA_EXPONENT, key_size=RSA_BITS)
    return SigningPair(kid="kid-" + secrets.token_hex(4), private=private)


def key_set(*pairs: SigningPair) -> jwt.PyJWKSet:
    return jwt.PyJWKSet.from_dict({"keys": [p.public_jwk() for p in pairs]})


def sign_id(
    pair: SigningPair,
    *,
    issuer: str,
    audience: str,
    subject: str,
    now: datetime,
    nonce_claim: str | None,
    lifetime: timedelta = timedelta(minutes=10),
    extra: dict[str, Any] | None = None,
    kid: str | None = None,
) -> str:
    claims: dict[str, Any] = {
        "iss": issuer,
        "aud": audience,
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int((now + lifetime).timestamp()),
    }
    if nonce_claim is not None:
        claims["nonce"] = nonce_claim
    claims.update(extra or {})
    return jwt.encode(claims, pair.private, algorithm="RS256", headers={"kid": kid or pair.kid})
