"""The analytics recorder (W12b, wp10-metrics-analytics; AC-10.2 part).

Deny by default: nothing reaches a sink without a pseudonym key and a yes from the consent
source, and ``NoConsentYet`` always says no. The distinct id is a keyed pseudonym, never the user
id; the sink runs off the event loop; a failing sink or consent source never raises. Synthetic ids
and test-time keys only; the sink is a recording fake, so nothing is sent.
"""

from __future__ import annotations

import dataclasses
import hashlib
import logging
import secrets
import threading
import uuid
from datetime import UTC, datetime

import pytest

from cotraining.app.analytics import (
    AnalyticsEvent,
    AnalyticsRecorder,
    ConsentSource,
    EventProperties,
    NoConsentYet,
    pseudonymise,
)
from cotraining.domain.checkin import CheckInMode
from cotraining.settings import DEFAULTS
from tests.fakes import FixedClock, GrantedConsent, RecordingAnalytics

AT = datetime(2026, 12, 28, 6, 0, tzinfo=UTC)
USER_A = uuid.uuid5(uuid.NAMESPACE_URL, "user-synthetic-a")
USER_B = uuid.uuid5(uuid.NAMESPACE_URL, "user-synthetic-b")


def _material() -> bytes:
    return secrets.token_bytes(DEFAULTS.signing_key_min_bytes)


def _recorder(
    sink: RecordingAnalytics,
    consent: ConsentSource,
    pseudonym_material: bytes | None,
) -> AnalyticsRecorder:
    return AnalyticsRecorder(
        sink=sink,
        consent=consent,
        pseudonym_key=pseudonym_material,
        clock=FixedClock(AT),
    )


class _FailingConsent:
    async def has_analytics_consent(self, user_id: uuid.UUID) -> bool:
        raise RuntimeError("synthetic consent failure")


async def test_no_consent_yet_sends_nothing() -> None:
    sink = RecordingAnalytics()
    await _recorder(sink, NoConsentYet(), _material()).record(
        AnalyticsEvent.SESSION_STARTED, USER_A
    )
    assert sink.calls == []
    assert await NoConsentYet().has_analytics_consent(USER_A) is False


async def test_no_pseudonym_key_sends_nothing() -> None:
    sink = RecordingAnalytics()
    await _recorder(sink, GrantedConsent(), None).record(AnalyticsEvent.SESSION_STARTED, USER_A)
    assert sink.calls == []


async def test_granted_consent_sends_one_pseudonymous_event() -> None:
    sink = RecordingAnalytics()
    material = _material()
    await _recorder(sink, GrantedConsent(), material).record(
        AnalyticsEvent.SESSION_STARTED,
        USER_A,
        EventProperties(mode=CheckInMode.MANUAL, reproof=False),
    )
    assert len(sink.calls) == 1
    event, distinct_id, properties, at, _thread = sink.calls[0]
    assert event is AnalyticsEvent.SESSION_STARTED
    assert distinct_id == pseudonymise(material, USER_A)
    assert str(USER_A) not in distinct_id
    assert USER_A.hex not in distinct_id
    assert properties == {"mode": "manual", "reproof": False}
    assert at == AT


async def test_consent_is_per_user() -> None:
    sink = RecordingAnalytics()
    recorder = _recorder(sink, GrantedConsent({USER_A}), _material())
    await recorder.record(AnalyticsEvent.SESSION_VERIFIED, USER_B)
    assert sink.calls == []
    await recorder.record(AnalyticsEvent.SESSION_VERIFIED, USER_A)
    assert len(sink.calls) == 1


async def test_capture_runs_off_the_event_loop() -> None:
    sink = RecordingAnalytics()
    await _recorder(sink, GrantedConsent(), _material()).record(
        AnalyticsEvent.SESSION_SUBMITTED, USER_A
    )
    assert sink.calls[0][4] != threading.get_ident()


async def test_a_failing_sink_never_raises(caplog: pytest.LogCaptureFixture) -> None:
    material = _material()
    caplog.set_level(logging.WARNING, logger="cotraining.app.analytics")
    # Returning at all is the assertion: a raise here fails the test.
    await _recorder(RecordingAnalytics(fail=True), GrantedConsent(), material).record(
        AnalyticsEvent.SESSION_DISPUTED, USER_A
    )
    assert "RuntimeError" in caplog.text
    assert str(USER_A) not in caplog.text
    assert pseudonymise(material, USER_A) not in caplog.text
    assert "synthetic analytics failure" not in caplog.text


async def test_a_failing_consent_source_never_raises(caplog: pytest.LogCaptureFixture) -> None:
    sink = RecordingAnalytics()
    caplog.set_level(logging.WARNING, logger="cotraining.app.analytics")
    await _recorder(sink, _FailingConsent(), _material()).record(
        AnalyticsEvent.SESSION_MISSED, USER_A
    )
    assert sink.calls == []
    assert "RuntimeError" in caplog.text
    assert str(USER_A) not in caplog.text


def test_pseudonymise_is_keyed_and_stable() -> None:
    first, second = _material(), _material()
    one = pseudonymise(first, USER_A)
    assert one == pseudonymise(first, USER_A)
    assert one != pseudonymise(second, USER_A)
    assert one != pseudonymise(first, USER_B)
    assert len(one) == hashlib.sha256().digest_size * 2
    assert all(c in "0123456789abcdef" for c in one)
    assert str(USER_A) not in one


def test_event_properties_as_mapping() -> None:
    assert EventProperties(mode=CheckInMode.MANUAL, reproof=True).as_mapping() == {
        "mode": "manual",
        "reproof": True,
    }
    assert EventProperties().as_mapping() == {}


def test_event_properties_hold_no_free_form_field() -> None:
    # A new property is a personal-data decision (AC-X12): it must change this test, in review.
    assert {f.name for f in dataclasses.fields(EventProperties)} == {"mode", "reproof"}


def test_event_names_are_the_closed_manual_loop_set() -> None:
    assert {e.value for e in AnalyticsEvent} == {
        "session_started",
        "session_submitted",
        "session_verified",
        "session_disputed",
        "session_missed",
        "rescue_claimed",
    }
