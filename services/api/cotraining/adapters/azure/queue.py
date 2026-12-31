"""The moment job's doorbell: one Azure Storage Queue Put Message (W15b, wp4-moment-job).

``AzureQueueWake`` implements ``cotraining.app.ports.MomentWake``. It asks the Container Apps
managed-identity endpoint for a token for ``https://storage.azure.com/`` as the shared
user-assigned identity (``AZURE_CLIENT_ID``; the identity holds Storage Queue Data Contributor,
``infra/main.bicep``), then puts one message on the moment queue with no visibility delay and a
time to live of ``moment_wake_ttl_seconds``. The message text is ``{"v":1}``: no moment id and no
time, so nothing on the queue names a moment or its instant (THREAT-MODEL T7; W15b decision 12).
The KEDA rule starts an execution about 2 s after the put (S-2, 2026-12-29); the execution reads
its work from the database.

Over the standard library through an injected transport (as ``cotraining.adapters.push``), so no
test opens a socket and no dependency is added. HTTPS only, except the identity endpoint, which
Container Apps serves on ``http://localhost``. The token, the identity header and any response
body are never logged, never in a ``repr`` and never in an error's text: a failure raises
``QueueWakeError`` with the stage and the HTTP status only.

VERIFY on the first hosted run (docs/spikes/S-2.md): the queue data plane accepts the bearer token
with ``x-ms-version`` 2021-08-06 (Put Message REST, learn.microsoft.com, fetched 2026-12-31).
"""

from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Awaitable, Callable, Mapping
from email.utils import format_datetime
from http import HTTPStatus

from cotraining.adapters.push.transport import Opener, TransportResponse
from cotraining.app.ports import Clock
from cotraining.settings import Settings

STORAGE_RESOURCE = "https://storage.azure.com/"
IDENTITY_API_VERSION = "2019-08-01"
QUEUE_API_VERSION = "2021-08-06"
MESSAGE_TEXT = '{"v":1}'
MESSAGE_BODY = f"<QueueMessage><MessageText>{MESSAGE_TEXT}</MessageText></QueueMessage>"
LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1"})

QueueTransport = Callable[
    [str, str, bytes | None, Mapping[str, str], float], Awaitable[TransportResponse]
]
"""``transport(method, url, body, headers, timeout)``: one request; the status and the body."""


class QueueWakeError(RuntimeError):
    """The wake failed at ``stage`` (``token`` or ``put``) with an HTTP ``status``; no body."""

    def __init__(self, stage: str, status: int) -> None:
        super().__init__(f"queue wake failed at {stage}: status {status}")
        self.stage = stage
        self.status = status


def allowed_url(url: str) -> bool:
    """HTTPS, or plain HTTP to a loopback host (the managed-identity endpoint)."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme == "https":
        return True
    return parts.scheme == "http" and parts.hostname in LOOPBACK_HOSTS


class UrllibQueueTransport:
    """A ``QueueTransport`` over ``urllib.request`` in a worker thread; ``allowed_url`` only."""

    def __init__(self, opener: Opener | None = None) -> None:
        self._opener: Opener = opener if opener is not None else urllib.request.urlopen

    def __repr__(self) -> str:
        return "UrllibQueueTransport()"

    async def __call__(
        self, method: str, url: str, body: bytes | None, headers: Mapping[str, str], timeout: float
    ) -> TransportResponse:
        if not allowed_url(url):
            raise ValueError("the queue transport sends over https, or http to loopback only")
        # the scheme and host are checked above
        request = urllib.request.Request(url, data=body, headers=dict(headers), method=method)  # noqa: S310
        return await asyncio.to_thread(self._send, request, timeout)

    def _send(self, request: urllib.request.Request, timeout: float) -> TransportResponse:
        try:
            with self._opener(request, timeout=timeout) as response:
                return TransportResponse(status=int(response.status), body=response.read())
        except urllib.error.HTTPError as error:
            return TransportResponse(status=error.code, body=b"")


class AzureQueueWake:
    """Puts the doorbell message on the moment queue as the shared managed identity."""

    def __init__(
        self,
        *,
        account: str,
        client_id: str,
        identity_endpoint: str,
        identity_header: str,
        transport: QueueTransport,
        clock: Clock,
        settings: Settings,
    ) -> None:
        if not allowed_url(identity_endpoint):
            raise ValueError("the identity endpoint must be https, or http to loopback")
        self._account = account
        self._client_id = client_id
        self._identity_endpoint = identity_endpoint
        self._identity_header = identity_header
        self._transport = transport
        self._clock = clock
        self._settings = settings

    def __repr__(self) -> str:
        return f"AzureQueueWake(queue={self._settings.moment_queue_name!r})"

    def queue_url(self) -> str:
        query = urllib.parse.urlencode({"messagettl": self._settings.moment_wake_ttl_seconds})
        account = urllib.parse.quote(self._account, safe="")
        queue = urllib.parse.quote(self._settings.moment_queue_name, safe="")
        return f"https://{account}.queue.core.windows.net/{queue}/messages?{query}"

    def token_url(self) -> str:
        query = urllib.parse.urlencode(
            {
                "resource": STORAGE_RESOURCE,
                "api-version": IDENTITY_API_VERSION,
                "client_id": self._client_id,
            }
        )
        separator = "&" if "?" in self._identity_endpoint else "?"
        return f"{self._identity_endpoint}{separator}{query}"

    async def _token(self) -> str:
        response = await self._transport(
            "GET",
            self.token_url(),
            None,
            {"X-IDENTITY-HEADER": self._identity_header},
            self._settings.push_request_timeout_seconds,
        )
        if response.status != HTTPStatus.OK:
            raise QueueWakeError("token", response.status)
        try:
            token = json.loads(response.body)["access_token"]
        except (ValueError, KeyError, TypeError):
            raise QueueWakeError("token", response.status) from None
        if not isinstance(token, str) or not token:
            raise QueueWakeError("token", response.status)
        return token

    async def wake(self) -> None:
        token = await self._token()
        headers = {
            "Authorization": f"Bearer {token}",
            "x-ms-version": QUEUE_API_VERSION,
            "x-ms-date": format_datetime(self._clock.now(), usegmt=True),
            "Content-Type": "application/xml",
        }
        response = await self._transport(
            "POST",
            self.queue_url(),
            MESSAGE_BODY.encode("utf-8"),
            headers,
            self._settings.push_request_timeout_seconds,
        )
        if response.status != HTTPStatus.CREATED:
            raise QueueWakeError("put", response.status)
