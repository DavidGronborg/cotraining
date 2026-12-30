"""Which analytics recorder ``build_analytics`` gives (W12b, wp10-metrics-analytics).

Without a transport, which is every build today, it is the no-op with ``NoConsentYet`` and reads
no environment variable. With a transport it stays the no-op until both secrets are set and the
pseudonym key is long enough, and even then consent denies, so nothing is sent. Values are built
at test time; the transport is a recording fake.
"""

from __future__ import annotations

import os
import secrets
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime

import pytest

from cotraining.adapters.analytics.config import (
    ANALYTICS_PSEUDONYM_KEY_ENV,
    POSTHOG_PROJECT_KEY_ENV,
    build_analytics,
)
from cotraining.adapters.analytics.noop import NoopAnalytics
from cotraining.adapters.analytics.posthog import PostHogEuAnalytics
from cotraining.app.analytics import AnalyticsEvent, NoConsentYet
from cotraining.settings import DEFAULTS
from tests.fakes import FixedClock

CLOCK = FixedClock(datetime(2026, 12, 28, 6, 0, tzinfo=UTC))
USER = uuid.uuid5(uuid.NAMESPACE_URL, "user-synthetic-a")


class _RecordingTransport:
    def __init__(self) -> None:
        self.posts: list[tuple[str, bytes]] = []

    def __call__(self, url: str, body: bytes) -> None:
        self.posts.append((url, body))


@pytest.fixture(autouse=True)
def _clean(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.delenv(POSTHOG_PROJECT_KEY_ENV, raising=False)
    monkeypatch.delenv(ANALYTICS_PSEUDONYM_KEY_ENV, raising=False)
    yield


def _configure(monkeypatch: pytest.MonkeyPatch, pseudonym_bytes: int) -> None:
    monkeypatch.setenv(POSTHOG_PROJECT_KEY_ENV, secrets.token_urlsafe(16))
    # token_hex gives two characters per byte: the value is exactly ``pseudonym_bytes`` long.
    material = secrets.token_hex(DEFAULTS.signing_key_min_bytes)[:pseudonym_bytes]
    monkeypatch.setenv(ANALYTICS_PSEUDONYM_KEY_ENV, material)


def test_without_a_transport_the_recorder_is_the_noop_and_reads_no_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _configure(monkeypatch, DEFAULTS.signing_key_min_bytes)
    reads: list[str] = []
    real_get = os.environ.get

    def get(key: str, default: str | None = None) -> str | None:
        reads.append(key)
        return real_get(key, default)

    monkeypatch.setattr(os.environ, "get", get)
    recorder = build_analytics(CLOCK, DEFAULTS)
    assert isinstance(recorder.sink, NoopAnalytics)
    assert isinstance(recorder.consent, NoConsentYet)
    assert [k for k in reads if k.startswith("COTRAINING_")] == []


def test_with_a_transport_but_no_keys_it_stays_noop() -> None:
    recorder = build_analytics(CLOCK, DEFAULTS, _RecordingTransport())
    assert isinstance(recorder.sink, NoopAnalytics)


def test_with_only_the_project_key_it_stays_noop(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(POSTHOG_PROJECT_KEY_ENV, secrets.token_urlsafe(16))
    recorder = build_analytics(CLOCK, DEFAULTS, _RecordingTransport())
    assert isinstance(recorder.sink, NoopAnalytics)


def test_a_short_pseudonym_key_stays_noop(monkeypatch: pytest.MonkeyPatch) -> None:
    _configure(monkeypatch, DEFAULTS.signing_key_min_bytes - 1)
    recorder = build_analytics(CLOCK, DEFAULTS, _RecordingTransport())
    assert isinstance(recorder.sink, NoopAnalytics)


async def test_fully_configured_is_posthog_but_consent_still_denies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _configure(monkeypatch, DEFAULTS.signing_key_min_bytes)
    transport = _RecordingTransport()
    recorder = build_analytics(CLOCK, DEFAULTS, transport)
    assert isinstance(recorder.sink, PostHogEuAnalytics)
    assert isinstance(recorder.consent, NoConsentYet)
    await recorder.record(AnalyticsEvent.SESSION_STARTED, USER)
    assert transport.posts == []
