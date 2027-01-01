"""Access tokens: 15 minutes from settings, HS256 only, key rotation by kid (AC-1.4)."""

from __future__ import annotations

import base64
import json
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest

from cotraining.adapters.auth.config import SigningKeys
from cotraining.adapters.auth.jwt_tokens import (
    AUDIENCE,
    AccessTokenService,
    InvalidAccessToken,
    key_id,
)
from cotraining.settings import DEFAULTS
from tests.fakes import SettableClock

NOW = datetime(2026, 12, 21, 9, 30, tzinfo=UTC)
USER = uuid.UUID(int=77)
ISSUER = "cotraining-api"


def _key() -> bytes:
    return secrets.token_bytes(DEFAULTS.signing_key_min_bytes)


def _service(keys: SigningKeys, clock: SettableClock) -> AccessTokenService:
    return AccessTokenService(keys, ISSUER, DEFAULTS, clock)


def test_issued_token_verifies_until_the_settings_lifetime() -> None:
    clock = SettableClock(NOW)
    service = _service(SigningKeys(_key(), None), clock)
    issued = service.issue(USER)
    assert service.verify(issued) == USER
    assert service.lifetime_seconds == DEFAULTS.access_token_minutes * 60

    clock.advance(timedelta(minutes=DEFAULTS.access_token_minutes) - timedelta(seconds=1))
    assert service.verify(issued) == USER
    clock.advance(timedelta(seconds=1))
    with pytest.raises(InvalidAccessToken):
        service.verify(issued)


def _claims(now: datetime) -> dict[str, object]:
    return {
        "sub": str(USER),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=5)).timestamp()),
        "jti": secrets.token_hex(),
        "iss": ISSUER,
        "aud": AUDIENCE,
    }


def _b64(data: dict[str, object]) -> str:
    raw = json.dumps(data).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


@pytest.mark.parametrize(
    "case", ["wrong key", "wrong aud", "wrong iss", "alg none", "HS512", "garbage", "no sub"]
)
def test_bad_tokens_are_refused(case: str) -> None:
    key = _key()
    service = _service(SigningKeys(key, None), SettableClock(NOW))
    claims = _claims(NOW)
    headers = {"kid": key_id(key)}
    if case == "wrong key":
        credential = jwt.encode(claims, _key(), algorithm="HS256", headers=headers)
    elif case == "wrong aud":
        credential = jwt.encode({**claims, "aud": "other"}, key, algorithm="HS256", headers=headers)
    elif case == "wrong iss":
        credential = jwt.encode({**claims, "iss": "other"}, key, algorithm="HS256", headers=headers)
    elif case == "alg none":
        credential = _b64({"alg": "none", "typ": "JWT", **headers}) + "." + _b64(claims) + "."
    elif case == "HS512":
        credential = jwt.encode(claims, key * 2, algorithm="HS512", headers=headers)
    elif case == "no sub":
        claims.pop("sub")
        credential = jwt.encode(claims, key, algorithm="HS256", headers=headers)
    else:
        credential = "not-a-jwt"
    with pytest.raises(InvalidAccessToken) as caught:
        service.verify(credential)
    assert credential not in str(caught.value)


def test_previous_key_verifies_during_a_rotation_only() -> None:
    old, new = _key(), _key()
    clock = SettableClock(NOW)
    signed_with_old = _service(SigningKeys(old, None), clock).issue(USER)

    rotating = _service(SigningKeys(new, old), clock)
    assert rotating.verify(signed_with_old) == USER
    assert rotating.verify(rotating.issue(USER)) == USER

    dropped = _service(SigningKeys(new, None), clock)
    with pytest.raises(InvalidAccessToken):
        dropped.verify(signed_with_old)


def test_header_names_the_key_and_algorithm() -> None:
    key = _key()
    issued = _service(SigningKeys(key, None), SettableClock(NOW)).issue(USER)
    header = jwt.get_unverified_header(issued)
    assert header["alg"] == "HS256"
    assert header["kid"] == key_id(key)
    assert key.hex() not in issued


# --- the admin claim (ARCHITECTURE 6, W10 wp9-report-block-admin) --------------------------------


def test_an_admin_token_verifies_only_as_admin_for_its_lifetime() -> None:
    clock = SettableClock(NOW)
    service = _service(SigningKeys(_key(), None), clock)
    admin = service.issue_admin(USER)
    assert service.verify_admin(admin) == USER
    assert service.admin_lifetime_seconds == DEFAULTS.admin_token_minutes * 60
    with pytest.raises(InvalidAccessToken):
        service.verify(admin)  # never a member token
    clock.advance(timedelta(minutes=DEFAULTS.admin_token_minutes) - timedelta(seconds=1))
    assert service.verify_admin(admin) == USER
    clock.advance(timedelta(seconds=1))
    with pytest.raises(InvalidAccessToken):
        service.verify_admin(admin)


def test_a_member_token_is_not_an_admin_token() -> None:
    service = _service(SigningKeys(_key(), None), SettableClock(NOW))
    with pytest.raises(InvalidAccessToken):
        service.verify_admin(service.issue(USER))


def test_a_tampered_or_forged_admin_claim_is_refused() -> None:
    key = _key()
    service = _service(SigningKeys(key, None), SettableClock(NOW))
    member = service.issue(USER)
    header, payload, signature = member.split(".")
    body = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    body["adm"] = True
    forged_payload = base64.urlsafe_b64encode(json.dumps(body).encode()).rstrip(b"=").decode()
    with pytest.raises(InvalidAccessToken):
        service.verify_admin(f"{header}.{forged_payload}.{signature}")
    # Signed with our key but with a non-true claim: neither kind.
    odd = jwt.encode(
        {**_claims(NOW), "adm": "yes"}, key, algorithm="HS256", headers={"kid": key_id(key)}
    )
    with pytest.raises(InvalidAccessToken):
        service.verify_admin(odd)
    with pytest.raises(InvalidAccessToken):
        service.verify(odd)


# --- The live channel's accessor (W14e, wp4-live-channel) --------------------------------------


def test_verify_with_expiry_returns_the_user_and_the_exp_instant() -> None:
    clock = SettableClock(NOW)
    service = _service(SigningKeys(_key(), None), clock)
    issued = service.issue(USER)
    user, expires_at = service.verify_with_expiry(issued)
    assert user == USER
    assert expires_at == NOW + timedelta(minutes=DEFAULTS.access_token_minutes)
    assert expires_at.tzinfo is UTC
    clock.advance(timedelta(minutes=DEFAULTS.access_token_minutes))
    with pytest.raises(InvalidAccessToken):
        service.verify_with_expiry(issued)


def test_verify_with_expiry_refuses_an_admin_and_a_tampered_token() -> None:
    service = _service(SigningKeys(_key(), None), SettableClock(NOW))
    with pytest.raises(InvalidAccessToken):
        service.verify_with_expiry(service.issue_admin(USER))
    issued = service.issue(USER)
    with pytest.raises(InvalidAccessToken):
        service.verify_with_expiry(issued[:-2] + ("A" if issued[-2] != "A" else "B") + issued[-1])
    with pytest.raises(InvalidAccessToken):
        service.verify_with_expiry("not-a-token")
