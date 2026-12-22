"""Authentication configuration read from the environment, like ``adapters.db.config``.

Signing keys and the dev sign-in passphrase are secrets: hosted, Container Apps maps them from Key
Vault (``secretRef``); locally a shell variable. Never a file, never a literal (W3 decision 13).
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from cotraining.settings import Settings

JWT_SIGNING_KEY_ENV = "COTRAINING_JWT_SIGNING_KEY"
JWT_SIGNING_KEY_PREVIOUS_ENV = "COTRAINING_JWT_SIGNING_KEY_PREVIOUS"
JWT_ISSUER_ENV = "COTRAINING_JWT_ISSUER"
APPLE_AUDIENCES_ENV = "COTRAINING_APPLE_AUDIENCES"
GOOGLE_AUDIENCES_ENV = "COTRAINING_GOOGLE_AUDIENCES"
MAGIC_LINK_BASE_URL_ENV = "COTRAINING_MAGIC_LINK_BASE_URL"
ENVIRONMENT_ENV = "COTRAINING_ENVIRONMENT"
DEV_SIGNIN_ENV = "COTRAINING_DEV_SIGNIN"
DEV_SIGNIN_PASSPHRASE_ENV = "COTRAINING_DEV_SIGNIN_PASSPHRASE"  # noqa: S105 - a variable name
DEV_SIGNIN_EMAILS_ENV = "COTRAINING_DEV_SIGNIN_EMAILS"
DEV_SIGNIN_ALLOW_HOSTED_ENV = "COTRAINING_DEV_SIGNIN_ALLOW_HOSTED"

DEFAULT_ISSUER = "cotraining-api"
DEFAULT_APPLE_AUDIENCE = "dk.dsgit.cotraining"  # the iOS bundle id, DECISIONS O1
DEFAULT_MAGIC_LINK_BASE_URL = "cotraining://auth/magic-link"
LOCAL = "local"
HOSTED = "hosted"


class AuthNotConfigured(RuntimeError):
    """A required authentication setting is missing or unusable. The message names the variable."""


@dataclass(frozen=True, slots=True)
class SigningKeys:
    """The current HS256 key and, during a rotation, the previous one (verify only)."""

    current: bytes
    previous: bytes | None


@dataclass(frozen=True, slots=True)
class DevSignInConfig:
    """The raw dev sign-in variables; ``DevSignInPolicy`` decides what they allow."""

    enabled_flag: str | None
    passphrase: str | None
    allowed_emails: tuple[str, ...]
    allow_hosted: str | None


def _key(name: str, settings: Settings) -> bytes | None:
    value = os.environ.get(name)
    if not value:
        return None
    encoded = value.encode("utf-8")
    if len(encoded) < settings.signing_key_min_bytes:
        raise AuthNotConfigured(f"{name} is shorter than {settings.signing_key_min_bytes} bytes")
    return encoded


def jwt_signing_keys(settings: Settings) -> SigningKeys:
    """The signing keys; ``COTRAINING_JWT_SIGNING_KEY`` is required."""
    current = _key(JWT_SIGNING_KEY_ENV, settings)
    if current is None:
        raise AuthNotConfigured(f"{JWT_SIGNING_KEY_ENV} is not set")
    return SigningKeys(current=current, previous=_key(JWT_SIGNING_KEY_PREVIOUS_ENV, settings))


def jwt_issuer() -> str:
    return os.environ.get(JWT_ISSUER_ENV) or DEFAULT_ISSUER


def _list(name: str) -> tuple[str, ...]:
    raw = os.environ.get(name, "")
    return tuple(part.strip() for part in raw.split(",") if part.strip())


def apple_audiences() -> tuple[str, ...]:
    return _list(APPLE_AUDIENCES_ENV) or (DEFAULT_APPLE_AUDIENCE,)


def google_audiences() -> tuple[str, ...]:
    """No default: empty until David creates the Google client id (Google sign-in answers 503)."""
    return _list(GOOGLE_AUDIENCES_ENV)


def magic_link_base_url() -> str:
    return os.environ.get(MAGIC_LINK_BASE_URL_ENV) or DEFAULT_MAGIC_LINK_BASE_URL


def environment() -> str:
    """``local`` only for ``COTRAINING_ENVIRONMENT=local``; anything else, unset too, is hosted."""
    return LOCAL if os.environ.get(ENVIRONMENT_ENV) == LOCAL else HOSTED


def dev_signin() -> DevSignInConfig:
    return DevSignInConfig(
        enabled_flag=os.environ.get(DEV_SIGNIN_ENV),
        passphrase=os.environ.get(DEV_SIGNIN_PASSPHRASE_ENV) or None,
        allowed_emails=tuple(e.lower() for e in _list(DEV_SIGNIN_EMAILS_ENV)),
        allow_hosted=os.environ.get(DEV_SIGNIN_ALLOW_HOSTED_ENV),
    )
