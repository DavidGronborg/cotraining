"""Authentication configuration read from the environment, like ``adapters.db.config``.

Signing keys, the dev sign-in passphrase and the ACS Email connection string are secrets: hosted,
Container Apps maps them from Key Vault (``secretRef``); locally a shell variable. Never a file,
never a literal (W3 decision 13, W14d).
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from typing import Literal
from urllib.parse import urlsplit

from cotraining.settings import Settings

JWT_SIGNING_KEY_ENV = "COTRAINING_JWT_SIGNING_KEY"
JWT_SIGNING_KEY_PREVIOUS_ENV = "COTRAINING_JWT_SIGNING_KEY_PREVIOUS"
JWT_ISSUER_ENV = "COTRAINING_JWT_ISSUER"
APPLE_AUDIENCES_ENV = "COTRAINING_APPLE_AUDIENCES"
GOOGLE_AUDIENCES_ENV = "COTRAINING_GOOGLE_AUDIENCES"
MAGIC_LINK_BASE_URL_ENV = "COTRAINING_MAGIC_LINK_BASE_URL"
MAGIC_LINK_PATH = "/auth/magic-link"
ENVIRONMENT_ENV = "COTRAINING_ENVIRONMENT"
DEV_SIGNIN_ENV = "COTRAINING_DEV_SIGNIN"
DEV_SIGNIN_PASSPHRASE_ENV = "COTRAINING_DEV_SIGNIN_PASSPHRASE"  # noqa: S105 - a variable name
DEV_SIGNIN_EMAILS_ENV = "COTRAINING_DEV_SIGNIN_EMAILS"
DEV_SIGNIN_ALLOW_HOSTED_ENV = "COTRAINING_DEV_SIGNIN_ALLOW_HOSTED"
ADMIN_SUBJECTS_ENV = "COTRAINING_ADMIN_SUBJECTS"
EMAIL_SENDER_ENV = "COTRAINING_EMAIL_SENDER"
EMAIL_SENDER_ADDRESS_ENV = "COTRAINING_EMAIL_SENDER_ADDRESS"
ACS_EMAIL_CONNECTION_ENV = "COTRAINING_ACS_EMAIL_CONNECTION"  # noqa: S105 - a variable name
EMAIL_SENDER_LOG = "log"
EMAIL_SENDER_ACS = "acs"
ADMIN_PROVIDERS = ("apple", "google")

DEFAULT_ISSUER = "cotraining-api"
DEFAULT_APPLE_AUDIENCE = "dk.dsgit.cotraining"  # the iOS bundle id, DECISIONS O1
DEFAULT_MAGIC_LINK_BASE_URL = "cotraining://auth/magic-link"
LOCAL = "local"
HOSTED = "hosted"


_log = logging.getLogger(__name__)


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


@dataclass(frozen=True, slots=True)
class EmailSenderConfig:
    """Which magic-link sender runs (W14d): ``log`` (the default, sends nothing) or ``acs``."""

    kind: Literal["log", "acs"]
    sender_address: str | None
    connection: str | None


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


def admin_subjects() -> frozenset[tuple[str, str]]:
    """The admin allow-list (ARCHITECTURE 6, W10): ``provider:subject`` pairs, comma-separated,
    from ``COTRAINING_ADMIN_SUBJECTS``. Unset or blank is empty, and admin sign-in answers 404.

    Only Apple and Google subjects count; a malformed entry is skipped and logged by count only,
    never by value. The value is David's and lives in Key Vault, never in a file."""
    pairs: set[tuple[str, str]] = set()
    skipped = 0
    for entry in _list(ADMIN_SUBJECTS_ENV):
        provider, sep, subject = entry.partition(":")
        provider, subject = provider.strip().lower(), subject.strip()
        if not sep or provider not in ADMIN_PROVIDERS or not subject:
            skipped += 1
            continue
        pairs.add((provider, subject))
    if skipped:
        _log.warning("admin allow-list: %d malformed entries skipped", skipped)
    return frozenset(pairs)


def _is_mailed_link_base(base: str) -> bool:
    """True only for ``https://<host>/auth/magic-link``: no other path, query or fragment."""
    if any(ch.isspace() for ch in base):
        return False
    parts = urlsplit(base)
    return (
        parts.scheme == "https"
        and bool(parts.netloc)
        and parts.path == MAGIC_LINK_PATH
        and not parts.query
        and not parts.fragment
    )


def email_sender_config() -> EmailSenderConfig:
    """The magic-link sender from ``COTRAINING_EMAIL_SENDER`` (W14d), off by default.

    Unset, empty or ``log`` is the logging sender. Exactly ``acs`` needs the sender address and
    the connection string (Key Vault, by name), and a ``COTRAINING_MAGIC_LINK_BASE_URL`` of
    exactly ``https://<host>/auth/magic-link``, because most mail clients do not make the
    ``cotraining://`` default tappable (review F-m3) and the app and the association open only
    that path (review F-m7); a missing one, or any other value, raises ``AuthNotConfigured``
    naming the variable, never a value, so a bad hosted setting answers 503 rather than silently
    sending nothing (W14d decision 7).
    """
    kind = os.environ.get(EMAIL_SENDER_ENV, "").strip()
    if kind in ("", EMAIL_SENDER_LOG):
        return EmailSenderConfig(kind="log", sender_address=None, connection=None)
    if kind != EMAIL_SENDER_ACS:
        raise AuthNotConfigured(f"{EMAIL_SENDER_ENV} must be log or acs")
    address = os.environ.get(EMAIL_SENDER_ADDRESS_ENV, "").strip()
    if not address:
        raise AuthNotConfigured(f"{EMAIL_SENDER_ADDRESS_ENV} is not set")
    connection = os.environ.get(ACS_EMAIL_CONNECTION_ENV, "").strip()
    if not connection:
        raise AuthNotConfigured(f"{ACS_EMAIL_CONNECTION_ENV} is not set")
    if not _is_mailed_link_base(magic_link_base_url()):
        raise AuthNotConfigured(
            f"{MAGIC_LINK_BASE_URL_ENV} must be https://<host>/auth/magic-link"
            f" with {EMAIL_SENDER_ENV}=acs"
        )
    return EmailSenderConfig(kind="acs", sender_address=address, connection=connection)
