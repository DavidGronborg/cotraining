"""The push adapter's HTTPS transport over a fake opener: no test opens a socket."""

from __future__ import annotations

import io
import urllib.error
import urllib.request
from email.message import Message
from typing import Any

import pytest

from cotraining.adapters.push.transport import TransportResponse, UrllibTransport

URL = "https://push.example.invalid/send"


class FakeResponse:
    def __init__(self, status: int, body: bytes) -> None:
        self.status = status
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *exc: object) -> None:
        return None


class FakeOpener:
    """Records each request; answers from a script; fails a call it was not scripted for."""

    def __init__(self, *answers: FakeResponse | Exception) -> None:
        self.answers = list(answers)
        self.calls: list[tuple[urllib.request.Request, Any]] = []

    def __call__(self, request: urllib.request.Request, *, timeout: Any) -> FakeResponse:
        self.calls.append((request, timeout))
        if not self.answers:
            raise AssertionError("an unexpected request")
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


async def test_a_non_https_url_is_refused_before_any_request() -> None:
    opener = FakeOpener()
    with pytest.raises(ValueError, match="https"):
        await UrllibTransport(opener)("http://push.example.invalid/send", b"{}", {}, 1.0)
    assert opener.calls == []


async def test_a_post_returns_its_status_and_body() -> None:
    opener = FakeOpener(FakeResponse(200, b'{"data": []}'))
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    response = await UrllibTransport(opener)(URL, b'{"synthetic": 1}', headers, 7.0)
    assert response == TransportResponse(status=200, body=b'{"data": []}')
    request, timeout = opener.calls[0]
    assert request.get_method() == "POST"
    assert request.full_url == URL
    assert request.data == b'{"synthetic": 1}'
    assert request.get_header("Content-type") == "application/json"
    assert request.get_header("Accept") == "application/json"
    assert timeout == 7.0


async def test_an_http_error_status_is_returned_not_raised() -> None:
    error = urllib.error.HTTPError(URL, 503, "synthetic", Message(), io.BytesIO(b"busy"))
    opener = FakeOpener(error)
    response = await UrllibTransport(opener)(URL, b"{}", {}, 1.0)
    assert response == TransportResponse(status=503, body=b"busy")


async def test_a_network_failure_propagates() -> None:
    opener = FakeOpener(urllib.error.URLError("synthetic"))
    with pytest.raises(urllib.error.URLError):
        await UrllibTransport(opener)(URL, b"{}", {}, 1.0)


def test_a_response_repr_names_the_status_only() -> None:
    assert repr(TransportResponse(status=200, body=b"synthetic body")) == (
        "TransportResponse(status=200)"
    )
