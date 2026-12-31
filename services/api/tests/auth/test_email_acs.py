"""The ACS Email sender (W14d): signed as Microsoft documents, ids only in logs, no socket.

Every key here is generated in the test from a fixed byte string; it is no credential. The
transport is a fake: no test opens a socket.
"""

from __future__ import annotations

import ast
import base64
import hashlib
import hmac
import json
import logging
import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import pytest

from cotraining.adapters.auth import email_acs
from cotraining.adapters.auth.email_acs import (
    LOGGER_NAME,
    SEND_PATH,
    AcsConnection,
    AcsEmailSender,
    EmailSendFailed,
    parse_connection_string,
    sign_request,
)
from cotraining.settings import DEFAULTS

SYNTHETIC_KEY = base64.b64encode(b"synthetic-test-key-not-a-secret!").decode("ascii")
ENDPOINT = "https://acs.example.test"
ADDRESS = "tester@example.test"
SENDER = "DoNotReply@mail.example.test"
LINK_PART = "synthetic-token-AbC123_-xyz"
LINK = f"https://links.example.test/auth/magic-link?token={LINK_PART}"
NOW = datetime(2026, 12, 31, 12, 0, tzinfo=UTC)


class FixedClock:
    def now(self) -> datetime:
        return NOW


@dataclass
class FakeTransport:
    status: int = 202
    error: OSError | None = None
    calls: list[tuple[str, bytes, dict[str, str], float]] = field(default_factory=list)

    def __call__(self, url: str, body: bytes, headers: Mapping[str, str], timeout: float) -> int:
        self.calls.append((url, body, dict(headers), timeout))
        if self.error is not None:
            raise self.error
        return self.status


def _sender(transport: FakeTransport) -> AcsEmailSender:
    return AcsEmailSender(
        AcsConnection(endpoint=ENDPOINT, access_key=SYNTHETIC_KEY),
        SENDER,
        FixedClock(),
        DEFAULTS,
        transport,
    )


def test_signature_matches_the_documented_string_to_sign() -> None:
    body = b'{"synthetic": true}'
    date = "Thu, 31 Dec 2026 12:00:00 GMT"
    headers = sign_request(
        method="post",
        path_and_query=SEND_PATH,
        host="acs.example.test",
        date=date,
        body=body,
        access_key=SYNTHETIC_KEY,
    )
    expected_hash = base64.b64encode(hashlib.sha256(body).digest()).decode()
    to_sign = f"POST\n{SEND_PATH}\n{date};acs.example.test;{expected_hash}"
    expected_sig = base64.b64encode(
        hmac.new(base64.b64decode(SYNTHETIC_KEY), to_sign.encode(), hashlib.sha256).digest()
    ).decode()
    assert headers["x-ms-date"] == date
    assert headers["x-ms-content-sha256"] == expected_hash
    assert headers["Authorization"] == (
        f"HMAC-SHA256 SignedHeaders=x-ms-date;host;x-ms-content-sha256&Signature={expected_sig}"
    )


def test_the_request_the_transport_receives() -> None:
    transport = FakeTransport()
    _sender(transport).send_magic_link(to=ADDRESS, link=LINK, link_id=uuid.UUID(int=7))

    [(url, body, headers, timeout)] = transport.calls
    assert url == f"{ENDPOINT}/emails:send?api-version=2023-03-31"
    assert timeout == DEFAULTS.email_send_timeout_seconds
    assert headers["x-ms-date"] == "Thu, 31 Dec 2026 12:00:00 GMT"
    assert headers["Content-Type"] == "application/json"
    assert headers["Authorization"].startswith("HMAC-SHA256 SignedHeaders=")
    payload = json.loads(body)
    assert payload["senderAddress"] == SENDER
    assert payload["recipients"]["to"] == [{"address": ADDRESS}]
    assert payload["content"]["subject"]
    assert payload["content"]["plainText"].count(LINK) == 2
    assert f"{DEFAULTS.magic_link_minutes} min" in payload["content"]["plainText"]
    # The signature covers exactly the body sent.
    resigned = sign_request(
        method="POST",
        path_and_query=SEND_PATH,
        host="acs.example.test",
        date=headers["x-ms-date"],
        body=body,
        access_key=SYNTHETIC_KEY,
    )
    assert resigned["Authorization"] == headers["Authorization"]


@pytest.mark.parametrize("status", [200, 400, 401, 429, 500])
def test_anything_but_202_raises(status: int) -> None:
    with pytest.raises(EmailSendFailed) as caught:
        _sender(FakeTransport(status=status)).send_magic_link(
            to=ADDRESS, link=LINK, link_id=uuid.UUID(int=8)
        )
    assert str(caught.value) == f"status {status}"


def test_a_transport_error_raises_email_send_failed() -> None:
    with pytest.raises(EmailSendFailed) as caught:
        _sender(FakeTransport(error=TimeoutError("synthetic"))).send_magic_link(
            to=ADDRESS, link=LINK, link_id=uuid.UUID(int=9)
        )
    assert str(caught.value) == "TimeoutError"


def test_logs_carry_the_link_id_only(caplog: pytest.LogCaptureFixture) -> None:
    link_id = uuid.UUID(int=10)
    with caplog.at_level(logging.DEBUG, logger=LOGGER_NAME):
        _sender(FakeTransport()).send_magic_link(to=ADDRESS, link=LINK, link_id=link_id)
    assert str(link_id) in caplog.text
    for forbidden in (ADDRESS, LINK, LINK_PART, SYNTHETIC_KEY, "example.test"):
        assert forbidden not in caplog.text


def test_parse_connection_string() -> None:
    parsed = parse_connection_string(f"Endpoint={ENDPOINT}/;AccessKey={SYNTHETIC_KEY}")
    assert parsed.endpoint == ENDPOINT
    assert parsed.access_key == SYNTHETIC_KEY
    assert SYNTHETIC_KEY not in repr(parsed)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (f"endpoint={ENDPOINT}/", "ACS connection string has no accesskey"),
        (f"accesskey={SYNTHETIC_KEY}", "ACS connection string has no endpoint"),
        (
            f"endpoint=http://acs.example.test/;accesskey={SYNTHETIC_KEY}",
            "ACS connection string endpoint must be an https URL",
        ),
        # Review F-m1: a key that is not strict base64 (bad padding, a foreign character, a
        # space inside, padding only) is refused when the sender is built, never at send time.
        (f"endpoint={ENDPOINT}/;accesskey=abc", "ACS connection string accesskey is not base64"),
        (
            f"endpoint={ENDPOINT}/;accesskey=not*base64!",
            "ACS connection string accesskey is not base64",
        ),
        (
            f"endpoint={ENDPOINT}/;accesskey=c3ludG hldGlj",
            "ACS connection string accesskey is not base64",
        ),
        (f"endpoint={ENDPOINT}/;accesskey====", "ACS connection string accesskey is not base64"),
    ],
)
def test_parse_connection_string_refuses(text: str, message: str) -> None:
    with pytest.raises(ValueError) as caught:
        parse_connection_string(text)
    assert str(caught.value) == message
    assert SYNTHETIC_KEY not in str(caught.value)


def test_module_imports_no_third_party_package() -> None:
    tree = ast.parse(Path(email_acs.__file__).read_text(encoding="utf-8"))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            roots.add(node.module.split(".")[0])
    stdlib = {
        "__future__",
        "base64",
        "collections",
        "dataclasses",
        "email",
        "hashlib",
        "hmac",
        "http",
        "json",
        "logging",
        "urllib",
        "uuid",
    }
    assert roots - stdlib == {"cotraining"}
