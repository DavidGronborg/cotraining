"""The moment job's doorbell over a recording transport (W15b, wp4-moment-job; T7). No network.

Synthetic values only: the account, client id, identity header and token below are placeholders
made up for the test, not credentials.
"""

from __future__ import annotations

import urllib.parse
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime

import pytest

from cotraining.adapters.azure.queue import (
    MESSAGE_BODY,
    AzureQueueWake,
    QueueWakeError,
    UrllibQueueTransport,
    allowed_url,
)
from cotraining.adapters.push.transport import TransportResponse
from cotraining.settings import DEFAULTS
from tests.fakes import FixedClock

AT = datetime(2026, 12, 31, 12, 0, tzinfo=UTC)
BEARER = "bearer-synthetic-not-a-credential"
HEADER = "identity-header-synthetic"
ENDPOINT = "http://localhost:42356/msi/token"


@dataclass
class Call:
    method: str
    url: str
    body: bytes | None
    headers: dict[str, str]
    timeout: float


@dataclass
class Recording:
    responses: list[TransportResponse] = field(
        default_factory=lambda: [
            TransportResponse(status=200, body=b'{"access_token":"' + BEARER.encode() + b'"}'),
            TransportResponse(status=201, body=b""),
        ]
    )
    calls: list[Call] = field(default_factory=list)

    async def __call__(
        self, method: str, url: str, body: bytes | None, headers: Mapping[str, str], timeout: float
    ) -> TransportResponse:
        self.calls.append(Call(method, url, body, dict(headers), timeout))
        return self.responses.pop(0)


def _wake(transport: Recording, endpoint: str = ENDPOINT) -> AzureQueueWake:
    return AzureQueueWake(
        account="stsynthetic",
        client_id="client-id-synthetic",
        identity_endpoint=endpoint,
        identity_header=HEADER,
        transport=transport,
        clock=FixedClock(AT),
        settings=DEFAULTS,
    )


async def test_the_wake_asks_the_identity_then_puts_one_immediate_message() -> None:
    transport = Recording()
    await _wake(transport).wake()

    token, put = transport.calls
    assert token.method == "GET"
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(token.url).query)
    assert query == {
        "resource": ["https://storage.azure.com/"],
        "api-version": ["2019-08-01"],
        "client_id": ["client-id-synthetic"],
    }
    assert token.headers == {"X-IDENTITY-HEADER": HEADER}

    assert put.method == "POST"
    parts = urllib.parse.urlsplit(put.url)
    assert (parts.scheme, parts.hostname, parts.path) == (
        "https",
        "stsynthetic.queue.core.windows.net",
        f"/{DEFAULTS.moment_queue_name}/messages",
    )
    assert urllib.parse.parse_qs(parts.query) == {
        "messagettl": [str(DEFAULTS.moment_wake_ttl_seconds)]
    }
    assert "visibilitytimeout" not in put.url
    assert put.headers["Authorization"] == f"Bearer {BEARER}"
    assert put.headers["x-ms-date"] == "Thu, 31 Dec 2026 12:00:00 GMT"
    assert put.headers["x-ms-version"] == "2021-08-06"
    assert {c.timeout for c in transport.calls} == {DEFAULTS.push_request_timeout_seconds}


async def test_the_message_names_no_moment_and_no_time() -> None:
    transport = Recording()
    await _wake(transport).wake()
    body = transport.calls[1].body
    assert body == MESSAGE_BODY.encode()
    assert body == b'<QueueMessage><MessageText>{"v":1}</MessageText></QueueMessage>'


@pytest.mark.parametrize(
    ("responses", "stage", "status"),
    [
        ([TransportResponse(status=403, body=b"denied " + BEARER.encode())], "token", 403),
        ([TransportResponse(status=200, body=b"not json")], "token", 200),
        (
            [
                TransportResponse(status=200, body=b'{"access_token":"' + BEARER.encode() + b'"}'),
                TransportResponse(status=403, body=b"AuthorizationFailure " + BEARER.encode()),
            ],
            "put",
            403,
        ),
    ],
)
async def test_a_failure_names_its_stage_and_status_and_no_token(
    responses: list[TransportResponse], stage: str, status: int
) -> None:
    wake = _wake(Recording(responses=responses))
    with pytest.raises(QueueWakeError) as caught:
        await wake.wake()
    assert (caught.value.stage, caught.value.status) == (stage, status)
    assert BEARER not in str(caught.value) and HEADER not in str(caught.value)


def test_the_repr_names_no_token_no_header_and_no_account() -> None:
    text = repr(_wake(Recording()))
    assert BEARER not in text and HEADER not in text and "stsynthetic" not in text
    assert repr(UrllibQueueTransport()) == "UrllibQueueTransport()"


def test_plain_http_is_allowed_to_loopback_only() -> None:
    assert allowed_url("https://stsynthetic.queue.core.windows.net/q/messages")
    assert allowed_url("http://localhost:42356/msi/token")
    assert allowed_url("http://127.0.0.1:42356/msi/token")
    assert not allowed_url("http://stsynthetic.queue.core.windows.net/q/messages")
    assert not allowed_url("http://localhost.example.test/msi/token")
    assert not allowed_url("ftp://localhost/msi/token")
    with pytest.raises(ValueError, match="identity endpoint"):
        _wake(Recording(), endpoint="http://identity.example.test/msi/token")


async def test_the_transport_refuses_a_plain_http_remote_url_before_any_request() -> None:
    opened: list[object] = []

    def opener(request: object, timeout: float) -> object:
        opened.append(request)
        raise AssertionError("no request may be opened")

    with pytest.raises(ValueError, match="https"):
        await UrllibQueueTransport(opener)("POST", "http://example.test/q", b"", {}, 1.0)
    assert opened == []
