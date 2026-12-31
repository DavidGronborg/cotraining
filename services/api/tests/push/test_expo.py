"""The Expo ``PushSender``: batching, the outcome mapping, receipts and no leaks (HTTP faked)."""

from __future__ import annotations

import dataclasses
import json
import logging
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from cotraining.adapters.push.expo import (
    RECEIPTS_URL,
    SEND_URL,
    ExpoPushSender,
    PushSenderError,
)
from cotraining.adapters.push.transport import TransportResponse
from cotraining.app.ports import PushMessage, PushOutcome, PushReceiptReport
from cotraining.settings import DEFAULTS, Settings
from tests.fakes import SettableClock

AT = datetime(2026, 12, 31, 10, 0, tzinfo=UTC)
# A synthetic stand-in for the optional Expo access token; never a real credential.
SAMPLE_BEARER = "synthetic-expo-bearer-1"
MIN_AGE = timedelta(seconds=DEFAULTS.push_receipt_min_age_seconds)
MAX_AGE = timedelta(seconds=DEFAULTS.push_receipt_max_age_seconds)
OK = 200


def _device(n: int) -> str:
    return f"ExponentPushToken[synthetic-device-{n}]"


def _message(n: int, *, silent: bool = False) -> PushMessage:
    return PushMessage(
        token=_device(n), kind="proof_approved", body=f"synthetic body {n}", silent=silent
    )


def _to(device: str) -> PushMessage:
    """A message to a device address given whole (a malformed one, or the other Expo prefix)."""
    return PushMessage(token=device, kind="proof_approved", body="synthetic body")


def _tickets(*entries: Mapping[str, Any]) -> TransportResponse:
    return TransportResponse(status=OK, body=json.dumps({"data": list(entries)}).encode())


def _ok(n: int) -> dict[str, Any]:
    return {"status": "ok", "id": f"ticket-synthetic-{n}"}


def _error(code: str | None) -> dict[str, Any]:
    entry: dict[str, Any] = {"status": "error", "message": "synthetic provider text"}
    if code is not None:
        entry["details"] = {"error": code}
    return entry


@dataclasses.dataclass
class Request:
    url: str
    payload: Any
    headers: dict[str, str]
    timeout: float


class FakeTransport:
    """Records each request and answers from a script; answers ``ok`` tickets once it is empty."""

    def __init__(self, *answers: TransportResponse) -> None:
        self.answers = list(answers)
        self.requests: list[Request] = []

    async def __call__(
        self, url: str, body: bytes, headers: Mapping[str, str], timeout: float
    ) -> TransportResponse:
        payload = json.loads(body)
        self.requests.append(Request(url, payload, dict(headers), timeout))
        if self.answers:
            return self.answers.pop(0)
        if url == SEND_URL:
            return _tickets(*[_ok(i) for i in range(len(payload))])
        return TransportResponse(status=OK, body=b'{"data": {}}')


def _sender(
    transport: FakeTransport,
    *,
    clock: SettableClock | None = None,
    settings: Settings = DEFAULTS,
    access_token: str | None = None,
) -> ExpoPushSender:
    return ExpoPushSender(
        transport=transport,
        clock=clock or SettableClock(AT),
        settings=settings,
        access_token=access_token,
    )


async def test_one_request_carries_every_device_of_a_row() -> None:
    transport = FakeTransport(_tickets(_ok(1), _ok(2)))
    outcomes = await _sender(transport).send_many([_message(1), _message(2)])
    assert list(outcomes) == [PushOutcome.delivered, PushOutcome.delivered]
    assert len(transport.requests) == 1
    request = transport.requests[0]
    assert request.url == SEND_URL
    assert [m["to"] for m in request.payload] == [_device(1), _device(2)]
    assert request.timeout == DEFAULTS.push_request_timeout_seconds


async def test_more_devices_than_a_batch_go_in_several_requests() -> None:
    batch = DEFAULTS.push_batch_max
    transport = FakeTransport()
    messages = [_message(n) for n in range(batch + 1)]
    outcomes = await _sender(transport).send_many(messages)
    assert [len(r.payload) for r in transport.requests] == [batch, 1]
    assert list(outcomes) == [PushOutcome.delivered] * (batch + 1)


@pytest.mark.parametrize(
    ("code", "outcome"),
    [
        ("DeviceNotRegistered", PushOutcome.unregistered),
        ("MessageRateExceeded", PushOutcome.retryable),
        ("MessageTooBig", PushOutcome.rejected),
        ("InvalidCredentials", PushOutcome.rejected),
        ("SomethingSynthetic", PushOutcome.rejected),
        (None, PushOutcome.rejected),
    ],
)
async def test_each_ticket_error_maps_to_one_outcome(
    code: str | None, outcome: PushOutcome
) -> None:
    transport = FakeTransport(_tickets(_error(code)))
    assert list(await _sender(transport).send_many([_message(1)])) == [outcome]


async def test_outcomes_keep_the_message_order() -> None:
    transport = FakeTransport(
        _tickets(_error("DeviceNotRegistered"), _ok(2), _error("MessageTooBig"))
    )
    outcomes = await _sender(transport).send_many([_message(1), _message(2), _message(3)])
    assert list(outcomes) == [PushOutcome.unregistered, PushOutcome.delivered, PushOutcome.rejected]


@pytest.mark.parametrize("status", [429, 500, 503])
async def test_rate_limit_and_server_errors_are_retryable(status: int) -> None:
    transport = FakeTransport(TransportResponse(status=status, body=b"synthetic"))
    outcomes = await _sender(transport).send_many([_message(1), _message(2)])
    assert list(outcomes) == [PushOutcome.retryable, PushOutcome.retryable]


@pytest.mark.parametrize("status", [400, 401, 413])
async def test_another_refusal_raises_a_fixed_error(status: int) -> None:
    transport = FakeTransport(TransportResponse(status=status, body=b"synthetic provider text"))
    with pytest.raises(PushSenderError) as caught:
        await _sender(transport).send_many([_message(1)])
    assert str(caught.value) == "expo send refused"


@pytest.mark.parametrize(
    "body",
    [b"not json", b'{"data": []}', b'{"data": {}}', b"[]", b'{"data": [1]}'],
)
async def test_an_unreadable_answer_raises(body: bytes) -> None:
    transport = FakeTransport(TransportResponse(status=OK, body=body))
    with pytest.raises(PushSenderError, match="expo send unreadable"):
        await _sender(transport).send_many([_message(1)])


async def test_a_malformed_token_is_unregistered_without_a_request() -> None:
    transport = FakeTransport()
    assert list(await _sender(transport).send_many([_to("push-synthetic-1")])) == [
        PushOutcome.unregistered
    ]
    assert transport.requests == []


async def test_a_malformed_token_beside_good_ones_is_left_out_of_the_request() -> None:
    transport = FakeTransport(_tickets(_ok(2)))
    outcomes = await _sender(transport).send_many([_to("ExponentPushToken[]"), _message(2)])
    assert list(outcomes) == [PushOutcome.unregistered, PushOutcome.delivered]
    assert [m["to"] for m in transport.requests[0].payload] == [_device(2)]


async def test_the_expo_token_shape_is_accepted() -> None:
    transport = FakeTransport(_tickets(_ok(1)))
    message = _to("ExpoPushToken[synthetic-device-x]")
    assert list(await _sender(transport).send_many([message])) == [PushOutcome.delivered]


async def test_a_message_carries_body_kind_and_sound_unless_silent() -> None:
    transport = FakeTransport(_tickets(_ok(1), _ok(2)))
    await _sender(transport).send_many([_message(1), _message(2, silent=True)])
    loud, quiet = transport.requests[0].payload
    assert loud == {
        "to": _device(1),
        "body": "synthetic body 1",
        "data": {"kind": "proof_approved"},
        "priority": "high",
        "sound": "default",
    }
    assert "sound" not in quiet
    assert quiet["body"] == "synthetic body 2"


async def test_the_access_token_goes_only_in_the_authorization_header() -> None:
    with_token = FakeTransport(_tickets(_ok(1)))
    await _sender(with_token, access_token=SAMPLE_BEARER).send_many([_message(1)])
    headers = with_token.requests[0].headers
    assert headers["Authorization"] == "Bearer " + SAMPLE_BEARER
    assert headers["Content-Type"] == "application/json"
    assert SAMPLE_BEARER not in json.dumps(with_token.requests[0].payload)

    without = FakeTransport(_tickets(_ok(1)))
    await _sender(without).send_many([_message(1)])
    assert "Authorization" not in without.requests[0].headers


async def test_neither_the_access_token_nor_a_body_leaks(
    caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]
) -> None:
    caplog.set_level(logging.DEBUG)
    transport = FakeTransport(
        _tickets(_ok(1)),
        TransportResponse(status=401, body=SAMPLE_BEARER.encode()),
        TransportResponse(status=OK, body=b"not json"),
    )
    sender = _sender(transport, access_token=SAMPLE_BEARER)
    await sender.send_many([_message(1)])
    texts = [repr(sender)]
    for _ in range(2):
        with pytest.raises(PushSenderError) as caught:
            await sender.send_many([_message(1)])
        texts += [str(caught.value), repr(caught.value)]
    texts += [caplog.text, *capsys.readouterr()]
    for text in texts:
        assert SAMPLE_BEARER not in text
        assert "synthetic body" not in text
        assert "synthetic-device" not in text


async def test_receipts_are_not_asked_for_before_their_minimum_age() -> None:
    clock = SettableClock(AT)
    transport = FakeTransport(_tickets(_ok(1)))
    sender = _sender(transport, clock=clock)
    await sender.send_many([_message(1)])
    clock.advance(MIN_AGE - timedelta(seconds=1))
    assert await sender.check_receipts() == PushReceiptReport(pending=1)
    assert len(transport.requests) == 1


async def test_receipts_are_counted_and_answered_ids_forgotten() -> None:
    clock = SettableClock(AT)
    transport = FakeTransport(_tickets(_ok(1), _ok(2), _ok(3), _ok(4)))
    sender = _sender(transport, clock=clock)
    await sender.send_many([_message(n) for n in range(1, 5)])
    clock.advance(MIN_AGE)
    receipts = {
        "data": {
            "ticket-synthetic-1": {"status": "ok"},
            "ticket-synthetic-2": _error("DeviceNotRegistered"),
            "ticket-synthetic-3": _error("MessageTooBig"),
        }
    }
    transport.answers.append(TransportResponse(status=OK, body=json.dumps(receipts).encode()))
    report = await sender.check_receipts()
    assert report == PushReceiptReport(ok=1, unregistered=1, failed=1, pending=1)
    request = transport.requests[-1]
    assert request.url == RECEIPTS_URL
    assert sorted(request.payload["ids"]) == [f"ticket-synthetic-{n}" for n in range(1, 5)]


async def test_an_unanswered_id_stays_until_its_maximum_age() -> None:
    clock = SettableClock(AT)
    transport = FakeTransport(_tickets(_ok(1)))
    sender = _sender(transport, clock=clock)
    await sender.send_many([_message(1)])
    clock.advance(MIN_AGE)
    assert await sender.check_receipts() == PushReceiptReport(pending=1)
    clock.advance(MAX_AGE)
    asked = len(transport.requests)
    assert await sender.check_receipts() == PushReceiptReport(pending=0)
    assert len(transport.requests) == asked


async def test_a_transient_receipt_failure_keeps_the_ids() -> None:
    clock = SettableClock(AT)
    transport = FakeTransport(_tickets(_ok(1)), TransportResponse(status=429, body=b""))
    sender = _sender(transport, clock=clock)
    await sender.send_many([_message(1)])
    clock.advance(MIN_AGE)
    assert await sender.check_receipts() == PushReceiptReport(pending=1)
    receipts = {"data": {"ticket-synthetic-1": {"status": "ok"}}}
    transport.answers.append(TransportResponse(status=OK, body=json.dumps(receipts).encode()))
    assert await sender.check_receipts() == PushReceiptReport(ok=1, pending=0)


async def test_a_refused_receipt_request_raises_a_fixed_error() -> None:
    clock = SettableClock(AT)
    transport = FakeTransport(_tickets(_ok(1)), TransportResponse(status=400, body=b"synthetic"))
    sender = _sender(transport, clock=clock)
    await sender.send_many([_message(1)])
    clock.advance(MIN_AGE)
    with pytest.raises(PushSenderError, match="expo receipts refused"):
        await sender.check_receipts()


async def test_receipt_ids_go_in_requests_of_at_most_the_limit() -> None:
    clock = SettableClock(AT)
    settings = dataclasses.replace(DEFAULTS, push_receipt_ids_max=2)
    transport = FakeTransport()
    sender = _sender(transport, clock=clock, settings=settings)
    await sender.send_many([_message(n) for n in range(3)])
    clock.advance(MIN_AGE)
    await sender.check_receipts()
    receipt_requests = [r for r in transport.requests if r.url == RECEIPTS_URL]
    assert [len(r.payload["ids"]) for r in receipt_requests] == [2, 1]
