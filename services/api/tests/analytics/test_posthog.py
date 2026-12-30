"""The PostHog EU adapter's request (W12b, wp10-metrics-analytics; cotraining-D10).

Only the request shape is tested, on a recording transport: the EU host only, the five body keys,
no property beyond the allow-listed ones, and no person profile. No socket is opened. The project
key is built at test time.
"""

from __future__ import annotations

import itertools
import json
import secrets
import socket
from datetime import UTC, datetime

import pytest

from cotraining.adapters.analytics.posthog import (
    POSTHOG_DISTINCT_ID_MAX_CHARS,
    POSTHOG_EU_CAPTURE_URL,
    PostHogEuAnalytics,
)
from cotraining.app.analytics import AnalyticsEvent, EventProperties
from cotraining.domain.checkin import CheckInMode

AT = datetime(2026, 12, 28, 6, 0, tzinfo=UTC)
DISTINCT = "d" * 64
ALLOWED_PROPERTIES = {"mode", "reproof", "$process_person_profile"}


class _RecordingTransport:
    def __init__(self) -> None:
        self.posts: list[tuple[str, bytes]] = []

    def __call__(self, url: str, body: bytes) -> None:
        self.posts.append((url, body))


def _adapter() -> tuple[PostHogEuAnalytics, _RecordingTransport, str]:
    transport = _RecordingTransport()
    project = secrets.token_urlsafe(16)
    return PostHogEuAnalytics(project_key=project, transport=transport), transport, project


def test_posts_to_the_eu_capture_url_only() -> None:
    adapter, transport, _ = _adapter()
    adapter.capture(AnalyticsEvent.SESSION_STARTED, DISTINCT, {}, AT)
    assert [url for url, _ in transport.posts] == [POSTHOG_EU_CAPTURE_URL]
    assert POSTHOG_EU_CAPTURE_URL.startswith("https://eu.i.posthog.com/")


def test_body_shape() -> None:
    adapter, transport, project = _adapter()
    adapter.capture(AnalyticsEvent.SESSION_VERIFIED, DISTINCT, {"mode": "manual"}, AT)
    body = json.loads(transport.posts[0][1])
    assert set(body) == {"api_key", "event", "distinct_id", "properties", "timestamp"}
    assert body["api_key"] == project
    assert body["event"] == "session_verified"
    assert body["distinct_id"] == DISTINCT
    assert body["timestamp"] == AT.isoformat()
    assert datetime.fromisoformat(body["timestamp"]) == AT
    assert body["properties"] == {"mode": "manual", "$process_person_profile": False}


def test_properties_carry_no_personal_data() -> None:
    combos = [
        EventProperties(mode=mode, reproof=reproof)
        for mode, reproof in itertools.product([None, *CheckInMode], [None, True, False])
    ]
    for event in AnalyticsEvent:
        for props in combos:
            adapter, transport, _ = _adapter()
            adapter.capture(event, DISTINCT, props.as_mapping(), AT)
            properties = json.loads(transport.posts[0][1])["properties"]
            assert set(properties) <= ALLOWED_PROPERTIES
            assert properties["$process_person_profile"] is False


def test_distinct_id_over_the_limit_is_refused() -> None:
    adapter, transport, _ = _adapter()
    adapter.capture(AnalyticsEvent.RESCUE_CLAIMED, "d" * POSTHOG_DISTINCT_ID_MAX_CHARS, {}, AT)
    with pytest.raises(ValueError):
        adapter.capture(
            AnalyticsEvent.RESCUE_CLAIMED, "d" * (POSTHOG_DISTINCT_ID_MAX_CHARS + 1), {}, AT
        )
    assert len(transport.posts) == 1


def test_no_socket_is_opened(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("a socket was opened")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    adapter, transport, _ = _adapter()
    adapter.capture(AnalyticsEvent.SESSION_SUBMITTED, DISTINCT, {"mode": "manual"}, AT)
    assert len(transport.posts) == 1
