"""The push adapter's HTTPS transport: one POST, over the standard library (W14c decision 1).

``UrllibTransport`` runs ``urllib.request`` in a worker thread (``asyncio.to_thread``) so the
tick's event loop is never blocked. It refuses any URL that is not ``https://``. An HTTP error
status is returned, not raised, so the adapter maps it; a network failure propagates. The opener
is a constructor argument: tests pass a fake one, so no test opens a socket.
"""

from __future__ import annotations

import asyncio
import urllib.error
import urllib.request
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from typing import Any

HTTPS = "https://"


@dataclass(frozen=True, slots=True, repr=False)
class TransportResponse:
    """An HTTP status and the raw body. Its ``repr`` names the status only."""

    status: int
    body: bytes

    def __repr__(self) -> str:
        return f"TransportResponse(status={self.status!r})"


Transport = Callable[[str, bytes, Mapping[str, str], float], Awaitable[TransportResponse]]
"""``transport(url, body, headers, timeout)``: POST ``body`` to ``url``; the status and body."""


Opener = Callable[..., Any]
"""``opener(request, timeout=...)``, as ``urllib.request.urlopen``."""


class UrllibTransport:
    """A ``Transport`` over ``urllib.request``: HTTPS only, a timeout on every request."""

    def __init__(self, opener: Opener | None = None) -> None:
        self._opener: Opener = opener if opener is not None else urllib.request.urlopen

    def __repr__(self) -> str:
        return "UrllibTransport()"

    async def __call__(
        self, url: str, body: bytes, headers: Mapping[str, str], timeout: float
    ) -> TransportResponse:
        if not url.startswith(HTTPS):
            raise ValueError("the push transport sends over https only")
        # https only, checked above
        request = urllib.request.Request(url, data=body, headers=dict(headers), method="POST")  # noqa: S310
        return await asyncio.to_thread(self._post, request, timeout)

    def _post(self, request: urllib.request.Request, timeout: float) -> TransportResponse:
        try:
            with self._opener(request, timeout=timeout) as response:
                return TransportResponse(status=int(response.status), body=response.read())
        except urllib.error.HTTPError as error:
            status = error.code
            body = error.read() if error.fp is not None else b""
            return TransportResponse(status=status, body=body)
