"""The D8 dev sign-in: each guard alone keeps it unavailable (W3 decision 9)."""

from __future__ import annotations

import logging
import secrets
from dataclasses import replace

import pytest

from cotraining.adapters.auth.config import HOSTED, LOCAL, DevSignInConfig
from cotraining.adapters.auth.dev_signin import DevSignInPolicy
from cotraining.settings import DEFAULTS

LISTED = "user-synthetic-a@example.test"


def _phrase() -> str:
    return secrets.token_urlsafe(DEFAULTS.dev_signin_passphrase_min_chars)


def _good(phrase: str) -> DevSignInConfig:
    return DevSignInConfig(
        enabled_flag="on", passphrase=phrase, allowed_emails=(LISTED,), allow_hosted=None
    )


def _policy(cfg: DevSignInConfig, env: str = LOCAL) -> DevSignInPolicy:
    return DevSignInPolicy(cfg, env, DEFAULTS)


def test_everything_unset_is_unavailable() -> None:
    cfg = DevSignInConfig(enabled_flag=None, passphrase=None, allowed_emails=(), allow_hosted=None)
    assert not _policy(cfg).available()


@pytest.mark.parametrize(
    "change",
    [
        {"enabled_flag": None},
        {"enabled_flag": "yes"},
        {"passphrase": None},
        {"allowed_emails": ()},
        {"allowed_emails": (LISTED, "someone@example.com")},
    ],
    ids=["flag unset", "flag not on", "no passphrase", "empty list", "non-synthetic address"],
)
def test_each_missing_guard_keeps_it_unavailable(change: dict[str, object]) -> None:
    assert not _policy(replace(_good(_phrase()), **change)).available()  # type: ignore[arg-type]


def test_short_passphrase_is_unavailable() -> None:
    short = _phrase()[: DEFAULTS.dev_signin_passphrase_min_chars - 1]
    assert not _policy(_good(short)).available()


def test_hosted_needs_the_allow_flag() -> None:
    cfg = _good(_phrase())
    assert not _policy(cfg, HOSTED).available()
    assert not _policy(replace(cfg, allow_hosted="true"), HOSTED).available()
    assert _policy(replace(cfg, allow_hosted="yes"), HOSTED).available()


def test_local_with_every_guard_is_available() -> None:
    assert _policy(_good(_phrase())).available()


def test_check_needs_the_passphrase_and_a_listed_address() -> None:
    phrase = _phrase()
    policy = _policy(_good(phrase))
    assert policy.check(LISTED, phrase)
    assert policy.check(" User-Synthetic-A@example.test ", phrase)
    assert not policy.check(LISTED, _phrase())
    assert not policy.check("user-synthetic-b@example.test", phrase)


def test_check_is_false_when_unavailable() -> None:
    phrase = _phrase()
    assert not _policy(_good(phrase), HOSTED).check(LISTED, phrase)


def test_hosted_use_logs_one_warning_without_the_address(
    caplog: pytest.LogCaptureFixture,
) -> None:
    phrase = _phrase()
    policy = _policy(replace(_good(phrase), allow_hosted="yes"), HOSTED)
    with caplog.at_level(logging.WARNING, logger="cotraining.auth.dev"):
        assert policy.check(LISTED, phrase)
        assert policy.check(LISTED, phrase)
    assert caplog.text.count("dev sign-in used") == 1
    assert LISTED not in caplog.text
