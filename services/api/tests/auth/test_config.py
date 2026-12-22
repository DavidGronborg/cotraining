"""Authentication configuration from the environment: defaults, required values, short keys."""

from __future__ import annotations

import secrets

import pytest

from cotraining.adapters.auth import config
from cotraining.settings import DEFAULTS

ALL_ENV = (
    config.JWT_SIGNING_KEY_ENV,
    config.JWT_SIGNING_KEY_PREVIOUS_ENV,
    config.JWT_ISSUER_ENV,
    config.APPLE_AUDIENCES_ENV,
    config.GOOGLE_AUDIENCES_ENV,
    config.MAGIC_LINK_BASE_URL_ENV,
    config.ENVIRONMENT_ENV,
    config.DEV_SIGNIN_ENV,
    config.DEV_SIGNIN_PASSPHRASE_ENV,
    config.DEV_SIGNIN_EMAILS_ENV,
    config.DEV_SIGNIN_ALLOW_HOSTED_ENV,
)


@pytest.fixture(autouse=True)
def _clean(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ALL_ENV:
        monkeypatch.delenv(name, raising=False)


def test_defaults_when_unset() -> None:
    assert config.jwt_issuer() == config.DEFAULT_ISSUER
    assert config.apple_audiences() == ("dk.dsgit.cotraining",)
    assert config.google_audiences() == ()
    assert config.magic_link_base_url() == "cotraining://auth/magic-link"
    assert config.environment() == config.HOSTED
    dev = config.dev_signin()
    assert (dev.enabled_flag, dev.passphrase, dev.allowed_emails, dev.allow_hosted) == (
        None,
        None,
        (),
        None,
    )


def test_signing_key_is_required() -> None:
    with pytest.raises(config.AuthNotConfigured, match=config.JWT_SIGNING_KEY_ENV):
        config.jwt_signing_keys(DEFAULTS)


def test_short_signing_key_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(config.JWT_SIGNING_KEY_ENV, secrets.token_hex(4))
    with pytest.raises(config.AuthNotConfigured, match="shorter"):
        config.jwt_signing_keys(DEFAULTS)


def test_short_previous_key_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        config.JWT_SIGNING_KEY_ENV, secrets.token_urlsafe(DEFAULTS.signing_key_min_bytes)
    )
    monkeypatch.setenv(config.JWT_SIGNING_KEY_PREVIOUS_ENV, secrets.token_hex(4))
    with pytest.raises(config.AuthNotConfigured, match=config.JWT_SIGNING_KEY_PREVIOUS_ENV):
        config.jwt_signing_keys(DEFAULTS)


def test_keys_are_read(monkeypatch: pytest.MonkeyPatch) -> None:
    current = secrets.token_urlsafe(DEFAULTS.signing_key_min_bytes)
    previous = secrets.token_urlsafe(DEFAULTS.signing_key_min_bytes)
    monkeypatch.setenv(config.JWT_SIGNING_KEY_ENV, current)
    monkeypatch.setenv(config.JWT_SIGNING_KEY_PREVIOUS_ENV, previous)
    keys = config.jwt_signing_keys(DEFAULTS)
    assert keys.current == current.encode()
    assert keys.previous == previous.encode()


def test_lists_and_environment_are_read(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(config.APPLE_AUDIENCES_ENV, "a.example.test, b.example.test")
    monkeypatch.setenv(config.GOOGLE_AUDIENCES_ENV, "g.example.test")
    monkeypatch.setenv(config.ENVIRONMENT_ENV, "local")
    monkeypatch.setenv(config.DEV_SIGNIN_EMAILS_ENV, "User-Synthetic-A@example.test,")
    assert config.apple_audiences() == ("a.example.test", "b.example.test")
    assert config.google_audiences() == ("g.example.test",)
    assert config.environment() == config.LOCAL
    assert config.dev_signin().allowed_emails == ("user-synthetic-a@example.test",)


@pytest.mark.parametrize("value", ["production", "LOCAL", "", "hosted"])
def test_anything_but_local_is_hosted(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv(config.ENVIRONMENT_ENV, value)
    assert config.environment() == config.HOSTED
