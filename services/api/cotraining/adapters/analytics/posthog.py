"""The PostHog EU ``Analytics`` adapter, switched off (W12b; cotraining-D10).

A request builder over an injected transport. The EU capture endpoint is the only host: there is
no host variable. Every event carries ``"$process_person_profile": false``, so PostHog builds no
person profile. The API has no HTTP client, and any HTTP client is gated I/O (D6), so no transport
exists in this repository: a later slice adds one after the consent decision and David's approval
of the first outbound sender. Until then the production graph cannot build this adapter.

The adapter does not swallow transport errors; ``AnalyticsRecorder`` does.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from datetime import datetime

from cotraining.app.analytics import AnalyticsEvent

POSTHOG_EU_CAPTURE_URL = "https://eu.i.posthog.com/i/v0/e/"
# The capture API's limit on a distinct id (PostHog's capture API reference, read 2026-12-30).
POSTHOG_DISTINCT_ID_MAX_CHARS = 200

Transport = Callable[[str, bytes], None]
"""``transport(url, body)``: POST ``body`` (JSON) to ``url``; raise on failure."""


class PostHogEuAnalytics:
    """``Analytics`` that builds one PostHog EU capture request per event."""

    def __init__(self, *, project_key: str, transport: Transport) -> None:
        self._project_key = project_key
        self._transport = transport

    def capture(
        self,
        event: AnalyticsEvent,
        distinct_id: str,
        properties: Mapping[str, str | bool],
        at: datetime,
    ) -> None:
        if len(distinct_id) > POSTHOG_DISTINCT_ID_MAX_CHARS:
            raise ValueError("the distinct id is longer than PostHog accepts")
        body = {
            "api_key": self._project_key,
            "event": event.value,
            "distinct_id": distinct_id,
            "properties": {**properties, "$process_person_profile": False},
            "timestamp": at.isoformat(),
        }
        self._transport(POSTHOG_EU_CAPTURE_URL, json.dumps(body, separators=(",", ":")).encode())
