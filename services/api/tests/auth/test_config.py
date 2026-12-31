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
    config.ADMIN_SUBJECTS_ENV,
    config.EMAIL_SENDER_ENV,
    config.EMAIL_SENDER_ADDRESS_ENV,
    config.ACS_EMAIL_CONNECTION_ENV,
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


# --- the admin allow-list (W10, wp9-report-block-admin) -----------------------------------------


def test_admin_subjects_unset_or_blank_is_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    assert config.admin_subjects() == frozenset()
    monkeypatch.setenv(config.ADMIN_SUBJECTS_ENV, " , ")
    assert config.admin_subjects() == frozenset()


def test_admin_subjects_reads_provider_subject_pairs(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        config.ADMIN_SUBJECTS_ENV, "apple:synthetic-admin-1, Google:synthetic-admin-2"
    )
    assert config.admin_subjects() == frozenset(
        {("apple", "synthetic-admin-1"), ("google", "synthetic-admin-2")}
    )


def test_admin_subjects_skips_malformed_and_unknown_entries(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv(
        config.ADMIN_SUBJECTS_ENV,
        "synthetic-no-provider,email:synthetic-admin-3,apple:,apple:synthetic-admin-1",
    )
    assert config.admin_subjects() == frozenset({("apple", "synthetic-admin-1")})
    # Logged by count only, never by value.
    assert "3 malformed" in caplog.text
    assert "synthetic-no-provider" not in caplog.text
    assert "synthetic-admin-3" not in caplog.text


# --- the magic-link sender switch (W14d) -------------------------------------------------------

SYNTHETIC_CONNECTION = "endpoint=https://acs.example.test/;accesskey=c3ludGhldGljLW5vdC1hLWtleQ=="
LINK_BASE = "https://links.example.test/auth/magic-link"


@pytest.mark.parametrize("value", [None, "", "log", "  log  "])
def test_email_sender_defaults_to_log(monkeypatch: pytest.MonkeyPatch, value: str | None) -> None:
    if value is not None:
        monkeypatch.setenv(config.EMAIL_SENDER_ENV, value)
    cfg = config.email_sender_config()
    assert (cfg.kind, cfg.sender_address, cfg.connection) == ("log", None, None)


def test_email_sender_acs_reads_its_companions(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(config.EMAIL_SENDER_ENV, "acs")
    monkeypatch.setenv(config.EMAIL_SENDER_ADDRESS_ENV, "DoNotReply@mail.example.test")
    monkeypatch.setenv(config.ACS_EMAIL_CONNECTION_ENV, SYNTHETIC_CONNECTION)
    monkeypatch.setenv(config.MAGIC_LINK_BASE_URL_ENV, LINK_BASE)
    cfg = config.email_sender_config()
    assert cfg.kind == "acs"
    assert cfg.sender_address == "DoNotReply@mail.example.test"
    assert cfg.connection == SYNTHETIC_CONNECTION


@pytest.mark.parametrize(
    ("missing", "named"),
    [
        ("address", config.EMAIL_SENDER_ADDRESS_ENV),
        ("connection", config.ACS_EMAIL_CONNECTION_ENV),
        ("base", config.MAGIC_LINK_BASE_URL_ENV),
    ],
)
def test_email_sender_acs_without_a_companion_is_refused(
    monkeypatch: pytest.MonkeyPatch, missing: str, named: str
) -> None:
    monkeypatch.setenv(config.EMAIL_SENDER_ENV, "acs")
    if missing != "address":
        monkeypatch.setenv(config.EMAIL_SENDER_ADDRESS_ENV, "DoNotReply@mail.example.test")
    if missing != "connection":
        monkeypatch.setenv(config.ACS_EMAIL_CONNECTION_ENV, SYNTHETIC_CONNECTION)
    if missing != "base":
        monkeypatch.setenv(config.MAGIC_LINK_BASE_URL_ENV, LINK_BASE)
    with pytest.raises(config.AuthNotConfigured) as caught:
        config.email_sender_config()
    assert named in str(caught.value)
    assert "c3ludGhl" not in str(caught.value)
    assert "example.test" not in str(caught.value)


# Review F-m3, F-m7: the default custom-scheme base, any non-https one, and any base other than
# https://<host>/auth/magic-link (the only path the app and the association open) are refused.
@pytest.mark.parametrize(
    "base",
    [
        "cotraining://auth/magic-link",
        "http://links.example.test/auth/magic-link",
        "https://links.example.test/",
        "https://links.example.test",
        "https://links.example.test/i/x",
        "https://links.example.test/auth/magic-link/",
        "https://links.example.test/auth/magic-link?x=1",
    ],
)
def test_email_sender_acs_needs_an_https_link_base(
    monkeypatch: pytest.MonkeyPatch, base: str
) -> None:
    monkeypatch.setenv(config.EMAIL_SENDER_ENV, "acs")
    monkeypatch.setenv(config.EMAIL_SENDER_ADDRESS_ENV, "DoNotReply@mail.example.test")
    monkeypatch.setenv(config.ACS_EMAIL_CONNECTION_ENV, SYNTHETIC_CONNECTION)
    monkeypatch.setenv(config.MAGIC_LINK_BASE_URL_ENV, base)
    with pytest.raises(config.AuthNotConfigured) as caught:
        config.email_sender_config()
    assert str(caught.value) == (
        f"{config.MAGIC_LINK_BASE_URL_ENV} must be https://<host>/auth/magic-link"
        f" with {config.EMAIL_SENDER_ENV}=acs"
    )


@pytest.mark.parametrize("value", ["ACS", "smtp", "on"])
def test_email_sender_unknown_value_is_refused(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv(config.EMAIL_SENDER_ENV, value)
    with pytest.raises(config.AuthNotConfigured) as caught:
        config.email_sender_config()
    assert str(caught.value) == f"{config.EMAIL_SENDER_ENV} must be log or acs"
