"""The Expo push service ``PushSender`` and its receipt check (W14c; cotraining-D12).

Send. ``send_many`` posts one outbox row's messages to Expo's send endpoint, at most
``push_batch_max`` per request (Expo's limit), and maps Expo's answer onto ``PushOutcome``, one
per message in order (W14c decision 4):

- a token not shaped ``ExponentPushToken[...]`` or ``ExpoPushToken[...]`` is ``unregistered``
  with no request (decision 5);
- HTTP 429 or 5xx: every message of that request is ``retryable``;
- any other non-200 status, or a body that is not one ticket per message: ``PushSenderError``,
  which the drain counts a ``sender_error`` for the whole row;
- ticket ``ok``: ``delivered``, and its id is remembered for the receipt check;
- ticket ``error`` with ``DeviceNotRegistered``: ``unregistered``; with ``MessageRateExceeded``:
  ``retryable``; any other error: ``rejected`` (the drain's ``sender_error``).

Receipts. ``check_receipts`` asks Expo, in requests of at most ``push_receipt_ids_max`` ids,
about the tickets at least ``push_receipt_min_age_seconds`` old, and forgets ids older than
``push_receipt_max_age_seconds`` (Expo clears receipts after a day). The ids live in this process
only (decision 9): the hosted tick ends long before a receipt is due, so hosted the check is
mostly inert; a durable store and retiring a dead device's row are the follow-up.

Nothing here logs. No repr and no error names the access token, a device token or a body, and an
error's text is a fixed phrase, never Expo's.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from http import HTTPStatus
from typing import Any

from cotraining.adapters.push.transport import Transport, TransportResponse
from cotraining.app.ports import Clock, PushMessage, PushOutcome, PushReceiptReport
from cotraining.settings import Settings

SEND_URL = "https://exp.host/--/api/v2/push/send"
RECEIPTS_URL = "https://exp.host/--/api/v2/push/getReceipts"

# Expo's error codes the mapping names; any other error code is ``rejected``.
DEVICE_NOT_REGISTERED = "DeviceNotRegistered"
MESSAGE_RATE_EXCEEDED = "MessageRateExceeded"

_TOKEN_SHAPE = re.compile(r"^Expo(nent)?PushToken\[[^\]]+\]$")
_OK = "ok"
_ERROR = "error"


class PushSenderError(Exception):
    """Expo refused a request or answered unreadably. The message is a fixed phrase."""


@dataclass(frozen=True, slots=True)
class _Ticket:
    """A ticket id Expo returned and when it was sent; no token, no body."""

    id: str
    sent_at: datetime


def is_expo_token(token: str) -> bool:
    """True when ``token`` has the shape of an Expo push token."""
    return _TOKEN_SHAPE.fullmatch(token) is not None


def _transient(status: int) -> bool:
    return status == HTTPStatus.TOO_MANY_REQUESTS or status >= HTTPStatus.INTERNAL_SERVER_ERROR


def _error_code(entry: Mapping[str, Any]) -> str | None:
    details = entry.get("details")
    if isinstance(details, Mapping):
        code = details.get("error")
        if isinstance(code, str):
            return code
    return None


def _ticket_outcome(ticket: object) -> PushOutcome:
    if not isinstance(ticket, Mapping):
        raise PushSenderError("expo send unreadable")
    status = ticket.get("status")
    if status == _OK:
        return PushOutcome.delivered
    if status != _ERROR:
        return PushOutcome.rejected
    code = _error_code(ticket)
    if code == DEVICE_NOT_REGISTERED:
        return PushOutcome.unregistered
    if code == MESSAGE_RATE_EXCEEDED:
        return PushOutcome.retryable
    return PushOutcome.rejected


def _read_json(response: TransportResponse, phrase: str) -> Any:
    try:
        return json.loads(response.body)
    except (ValueError, UnicodeDecodeError):
        raise PushSenderError(phrase) from None


class ExpoPushSender:
    """A ``PushSender`` and ``PushReceiptCheck`` over the Expo push service."""

    def __init__(
        self,
        *,
        transport: Transport,
        clock: Clock,
        settings: Settings,
        access_token: str | None = None,
    ) -> None:
        self._transport = transport
        self._clock = clock
        self._settings = settings
        self._access_token = access_token
        self._tickets: list[_Ticket] = []

    def __repr__(self) -> str:
        return f"ExpoPushSender(pending={len(self._tickets)})"

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self._access_token:
            headers["Authorization"] = f"Bearer {self._access_token}"
        return headers

    async def _post(self, url: str, payload: object) -> TransportResponse:
        body = json.dumps(payload, separators=(",", ":")).encode()
        return await self._transport(
            url, body, self._headers(), float(self._settings.push_request_timeout_seconds)
        )

    @staticmethod
    def _content(message: PushMessage) -> dict[str, object]:
        content: dict[str, object] = {
            "to": message.token,
            "body": message.body,
            "data": {"kind": message.kind},
            "priority": "high",
        }
        if not message.silent:
            content["sound"] = "default"
        return content

    async def send_many(self, messages: Sequence[PushMessage]) -> Sequence[PushOutcome]:
        outcomes: list[PushOutcome | None] = [None] * len(messages)
        sendable: list[int] = []
        for index, message in enumerate(messages):
            if is_expo_token(message.token):
                sendable.append(index)
            else:
                outcomes[index] = PushOutcome.unregistered
        step = self._settings.push_batch_max
        for start in range(0, len(sendable), step):
            chunk = sendable[start : start + step]
            for index, outcome in zip(chunk, await self._send_chunk(messages, chunk), strict=True):
                outcomes[index] = outcome
        return [outcome if outcome is not None else PushOutcome.rejected for outcome in outcomes]

    async def _send_chunk(
        self, messages: Sequence[PushMessage], chunk: Sequence[int]
    ) -> list[PushOutcome]:
        sent_at = self._clock.now()
        response = await self._post(SEND_URL, [self._content(messages[i]) for i in chunk])
        if _transient(response.status):
            return [PushOutcome.retryable] * len(chunk)
        if response.status != HTTPStatus.OK:
            raise PushSenderError("expo send refused")
        answer = _read_json(response, "expo send unreadable")
        tickets = answer.get("data") if isinstance(answer, Mapping) else None
        if not isinstance(tickets, list) or len(tickets) != len(chunk):
            raise PushSenderError("expo send unreadable")
        outcomes = [_ticket_outcome(ticket) for ticket in tickets]
        for ticket, outcome in zip(tickets, outcomes, strict=True):
            ticket_id = ticket.get("id")
            if outcome is PushOutcome.delivered and isinstance(ticket_id, str) and ticket_id:
                self._tickets.append(_Ticket(id=ticket_id, sent_at=sent_at))
        return outcomes

    async def check_receipts(self) -> PushReceiptReport:
        now = self._clock.now()
        oldest = now - timedelta(seconds=self._settings.push_receipt_max_age_seconds)
        due_before = now - timedelta(seconds=self._settings.push_receipt_min_age_seconds)
        self._tickets = [t for t in self._tickets if t.sent_at >= oldest]
        due = [t.id for t in self._tickets if t.sent_at <= due_before]
        ok = unregistered = failed = 0
        step = self._settings.push_receipt_ids_max
        for start in range(0, len(due), step):
            receipts = await self._fetch_receipts(due[start : start + step])
            if receipts is None:
                break
            answered: set[str] = set()
            for ticket_id, receipt in receipts.items():
                if not isinstance(receipt, Mapping):
                    continue
                answered.add(ticket_id)
                if receipt.get("status") == _OK:
                    ok += 1
                elif _error_code(receipt) == DEVICE_NOT_REGISTERED:
                    unregistered += 1
                else:
                    failed += 1
            self._tickets = [t for t in self._tickets if t.id not in answered]
        return PushReceiptReport(
            ok=ok, unregistered=unregistered, failed=failed, pending=len(self._tickets)
        )

    async def _fetch_receipts(self, ids: Sequence[str]) -> Mapping[str, object] | None:
        """Expo's receipts by ticket id; ``None`` on a transient status (the ids are kept)."""
        response = await self._post(RECEIPTS_URL, {"ids": list(ids)})
        if _transient(response.status):
            return None
        if response.status != HTTPStatus.OK:
            raise PushSenderError("expo receipts refused")
        answer = _read_json(response, "expo receipts unreadable")
        receipts = answer.get("data") if isinstance(answer, Mapping) else None
        if not isinstance(receipts, Mapping):
            raise PushSenderError("expo receipts unreadable")
        return receipts
