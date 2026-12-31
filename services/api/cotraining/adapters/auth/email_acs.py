"""The real magic-link ``EmailSender`` (W14d): Azure Communication Services Email over REST.

Selected only by ``COTRAINING_EMAIL_SENDER=acs``; the logging sender stays the default. The request
is signed with the access key from the connection string (HMAC-SHA256, Microsoft Learn "Sign an
HTTP request"), using the standard library only, so no SDK and no new dependency. The network sits
behind an injected ``EmailTransport``: ``urllib_transport`` is the only code here that opens a
socket, and no test calls it.

The connection string reaches the process from Key Vault by name (``secretRef``), never from a
file. Logs carry the link id and the HTTP status only, never the address, the link, the token or
the key (W3 decisions 6 and 8). The endpoint, body shape and api-version are VERIFY items until
David's first real send (docs/DEPLOY.md "Email sender").
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from email.utils import format_datetime
from http import HTTPStatus
from urllib.parse import urlsplit
from uuid import UUID

from cotraining.app.ports import Clock
from cotraining.settings import Settings

LOGGER_NAME = "cotraining.auth.email"
API_VERSION = "2023-03-31"
SEND_PATH = f"/emails:send?api-version={API_VERSION}"
SUBJECT = "CoTraining: dit login-link / your sign-in link"

_log = logging.getLogger(LOGGER_NAME)

# (url, body, headers, timeout seconds) -> HTTP status. Raises ``OSError`` on a network failure.
EmailTransport = Callable[[str, bytes, Mapping[str, str], float], int]


class EmailSendFailed(RuntimeError):
    """The mail provider did not accept the message. Carries a status or a class name only."""


@dataclass(frozen=True, slots=True)
class AcsConnection:
    """The parts of an ACS connection string: the resource endpoint and its access key."""

    endpoint: str
    access_key: str

    def __repr__(self) -> str:  # never print the key
        return f"AcsConnection(endpoint={self.endpoint!r}, access_key=<hidden>)"


def parse_connection_string(text: str) -> AcsConnection:
    """``endpoint=https://...;accesskey=...`` (keys case-insensitive). ``ValueError`` names a
    missing or unusable key, never a value. The access key is decoded here, strictly, so a
    malformed one fails composition (503) rather than every send behind the 202 (review F-m1)."""
    parts: dict[str, str] = {}
    for item in text.split(";"):
        key, sep, value = item.partition("=")
        if sep and key.strip():
            parts[key.strip().lower()] = value.strip()
    endpoint = parts.get("endpoint", "")
    access_key = parts.get("accesskey", "")
    if not endpoint:
        raise ValueError("ACS connection string has no endpoint")
    if not access_key:
        raise ValueError("ACS connection string has no accesskey")
    try:
        decoded = base64.b64decode(access_key, validate=True)
    except ValueError:  # binascii.Error is a ValueError
        raise ValueError("ACS connection string accesskey is not base64") from None
    if not decoded:
        raise ValueError("ACS connection string accesskey is not base64")
    split = urlsplit(endpoint)
    if split.scheme != "https" or not split.netloc:
        raise ValueError("ACS connection string endpoint must be an https URL")
    return AcsConnection(endpoint=f"https://{split.netloc}", access_key=access_key)


def sign_request(
    *, method: str, path_and_query: str, host: str, date: str, body: bytes, access_key: str
) -> dict[str, str]:
    """The three headers an access-key request carries (HMAC-SHA256, Microsoft Learn)."""
    content_hash = base64.b64encode(hashlib.sha256(body).digest()).decode("ascii")
    string_to_sign = f"{method.upper()}\n{path_and_query}\n{date};{host};{content_hash}"
    digest = hmac.new(
        base64.b64decode(access_key), string_to_sign.encode("utf-8"), hashlib.sha256
    ).digest()
    signature = base64.b64encode(digest).decode("ascii")
    return {
        "x-ms-date": date,
        "x-ms-content-sha256": content_hash,
        "Authorization": (
            f"HMAC-SHA256 SignedHeaders=x-ms-date;host;x-ms-content-sha256&Signature={signature}"
        ),
    }


def urllib_transport(url: str, body: bytes, headers: Mapping[str, str], timeout: float) -> int:
    """POST ``body`` to ``url``; the status, an HTTP error's status included. The only socket."""
    # The URL is the https endpoint parse_connection_string checked, never user input.
    request = urllib.request.Request(url, data=body, headers=dict(headers), method="POST")  # noqa: S310
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
            return int(response.status)
    except urllib.error.HTTPError as err:
        return int(err.code)


def message_text(link: str, minutes: int) -> str:
    """The plain-text body: Danish first, then English. The link appears once in each."""
    return (
        "Hej\n\n"
        "Tryk på linket på den iPhone, hvor du har CoTraining, for at logge ind. "
        f"Linket virker én gang og udløber om {minutes} minutter.\n\n"
        f"{link}\n\n"
        "Har du ikke bedt om det, kan du se bort fra denne mail.\n\n"
        "---\n\n"
        "Hi\n\n"
        "Tap the link on the iPhone that has CoTraining to sign in. "
        f"It works once and expires in {minutes} minutes.\n\n"
        f"{link}\n\n"
        "If you did not ask for it, you can ignore this email.\n"
    )


class AcsEmailSender:
    """Implements ``cotraining.app.ports.EmailSender`` with one ACS Email send per link."""

    def __init__(
        self,
        connection: AcsConnection,
        sender_address: str,
        clock: Clock,
        settings: Settings,
        transport: EmailTransport,
    ) -> None:
        self._connection = connection
        self._sender = sender_address
        self._clock = clock
        self._settings = settings
        self._transport = transport

    def send_magic_link(self, *, to: str, link: str, link_id: UUID) -> None:
        body = json.dumps(
            {
                "senderAddress": self._sender,
                "recipients": {"to": [{"address": to}]},
                "content": {
                    "subject": SUBJECT,
                    "plainText": message_text(link, self._settings.magic_link_minutes),
                },
            }
        ).encode("utf-8")
        host = urlsplit(self._connection.endpoint).netloc
        headers = sign_request(
            method="POST",
            path_and_query=SEND_PATH,
            host=host,
            date=format_datetime(self._clock.now(), usegmt=True),
            body=body,
            access_key=self._connection.access_key,
        )
        headers["Content-Type"] = "application/json"
        try:
            status = self._transport(
                f"{self._connection.endpoint}{SEND_PATH}",
                body,
                headers,
                float(self._settings.email_send_timeout_seconds),
            )
        except OSError as err:
            raise EmailSendFailed(type(err).__name__) from None
        if status != HTTPStatus.ACCEPTED:
            raise EmailSendFailed(f"status {status}")
        _log.info("magic link sent link_id=%s", link_id)
