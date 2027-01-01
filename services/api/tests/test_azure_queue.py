"""The media job's queue wake-up over the Queue REST API (W14a, wp4-media-pipeline) with a
patched opener: no network. The request shape follows the documented Put, Get and Delete Message
operations; the token is built at test time."""

from __future__ import annotations

import logging
import secrets
import urllib.request
from typing import Any, cast

import pytest
from azure.core.credentials import AccessToken, TokenCredential

from cotraining.adapters.azure.config import STORAGE_SCOPE
from cotraining.adapters.azure.queue import API_VERSION, QUEUE, AzureQueueWakeup, NotHttps, _open
from cotraining.settings import Settings

SETTINGS = Settings()
ACCOUNT = "stsynthetic01"
BASE = f"https://{ACCOUNT}.queue.core.windows.net"


class _Credential:
    def __init__(self) -> None:
        self.value = secrets.token_urlsafe(24)
        self.scopes: list[tuple[str, ...]] = []

    def get_token(self, *scopes: str, **kwargs: Any) -> AccessToken:
        self.scopes.append(scopes)
        return AccessToken(self.value, 0)


class _Opener:
    def __init__(self, responses: list[bytes] | None = None) -> None:
        self.requests: list[tuple[urllib.request.Request, float]] = []
        self.responses = list(responses or [])

    def __call__(self, request: urllib.request.Request, timeout: float) -> bytes:
        self.requests.append((request, timeout))
        return self.responses.pop(0) if self.responses else b""


def _wakeup(opener: _Opener, base_url: str | None = None) -> tuple[AzureQueueWakeup, _Credential]:
    credential = _Credential()
    wakeup = AzureQueueWakeup(
        ACCOUNT, cast(TokenCredential, credential), SETTINGS, opener=opener, base_url=base_url
    )
    return wakeup, credential


def test_wake_puts_one_empty_message_with_a_bearer_token() -> None:
    opener = _Opener()
    wakeup, credential = _wakeup(opener)
    wakeup.wake()
    ((request, timeout),) = opener.requests
    assert request.get_method() == "POST"
    assert request.full_url == f"{BASE}/{QUEUE}/messages"
    assert request.data == b"<QueueMessage><MessageText></MessageText></QueueMessage>"
    assert request.get_header("Authorization") == f"Bearer {credential.value}"
    assert request.get_header("X-ms-version") == API_VERSION
    assert timeout == SETTINGS.storage_request_timeout_seconds
    assert credential.scopes == [(STORAGE_SCOPE,)]


def test_a_delayed_wake_sets_the_visibility_timeout() -> None:
    # Rework round 1, F-m7: the job's re-wake; the hosted behaviour is DECISIONS item 18's VERIFY.
    opener = _Opener()
    wakeup, credential = _wakeup(opener)
    wakeup.wake(30)
    ((request, _),) = opener.requests
    assert request.get_method() == "POST"
    assert request.full_url == f"{BASE}/{QUEUE}/messages?visibilitytimeout=30"
    assert request.full_url.startswith("https://")
    assert request.data == b"<QueueMessage><MessageText></MessageText></QueueMessage>"
    assert request.get_header("Authorization") == f"Bearer {credential.value}"


def test_drain_gets_messages_and_deletes_each_with_its_pop_receipt() -> None:
    listing = (
        b"<?xml version='1.0' encoding='utf-8'?><QueueMessagesList>"
        b"<QueueMessage><MessageId>m-1</MessageId><PopReceipt>r/1+=</PopReceipt></QueueMessage>"
        b"<QueueMessage><MessageId>m-2</MessageId><PopReceipt>r2</PopReceipt></QueueMessage>"
        b"</QueueMessagesList>"
    )
    opener = _Opener([listing])
    wakeup, _ = _wakeup(opener)
    assert wakeup.drain() == 2
    get, first, second = (r for r, _ in opener.requests)
    assert get.get_method() == "GET"
    assert get.full_url == (
        f"{BASE}/{QUEUE}/messages?numofmessages=32"
        f"&visibilitytimeout={SETTINGS.media_claim_lease_seconds}"
    )
    assert first.get_method() == "DELETE"
    assert first.full_url == f"{BASE}/{QUEUE}/messages/m-1?popreceipt=r%2F1%2B%3D"
    assert second.full_url == f"{BASE}/{QUEUE}/messages/m-2?popreceipt=r2"


def test_drain_of_an_empty_queue_deletes_nothing() -> None:
    opener = _Opener([b"<QueueMessagesList></QueueMessagesList>"])
    wakeup, _ = _wakeup(opener)
    assert wakeup.drain() == 0
    assert len(opener.requests) == 1


def test_a_non_https_url_is_refused_before_a_token_is_fetched() -> None:
    opener = _Opener()
    wakeup, credential = _wakeup(opener, base_url="http://127.0.0.1:4713/devstoreaccount1")
    with pytest.raises(NotHttps):
        wakeup.wake()
    assert opener.requests == []
    assert credential.scopes == []


def test_the_default_opener_refuses_a_non_https_request() -> None:
    with pytest.raises(NotHttps):
        _open(urllib.request.Request("file:///synthetic-path"), 1.0)  # noqa: S310 - refused


def test_no_token_or_url_is_logged(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    opener = _Opener([b""])
    wakeup, credential = _wakeup(opener)
    wakeup.wake()
    wakeup.drain()
    assert credential.value not in caplog.text
    assert ACCOUNT not in caplog.text
