"""The ``Analytics`` port and its deny-by-default recorder (W12b, wp10-metrics-analytics).

ARCHITECTURE 2.2 names PostHog EU for product analytics behind a port; PATTERNS:112 asks for
pseudonymous ids; AC-10.2 says "product events carry a pseudonymised user id and no media".

- ``AnalyticsEvent`` is the closed set of product events the manual loop emits; a new name is a
  code change, reviewed.
- ``EventProperties`` is the only property shape: an enum mode and a re-proof flag. It holds no
  id and no free text, so a new property is a personal-data decision under AC-X12, never a
  keyword argument.
- ``AnalyticsRecorder`` sends nothing unless a pseudonym key is configured and the consent source
  says yes. ``NoConsentYet``, the only consent source before counsel answers Q15/Q-P8 (DATA-MAP:36,
  DPIA M21), always says no, so this build sends nothing.
- The distinct id is ``HMAC-SHA256(pseudonym key, str(user_id))`` in hex, never the user id.
- Analytics never fails or slows a command: ``record`` runs after the command's commit, calls the
  sink off the event loop and swallows any error, logging only its type name.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import logging
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol
from uuid import UUID

from cotraining.app.ports import Clock
from cotraining.domain.checkin import CheckInMode

_log = logging.getLogger(__name__)


class AnalyticsEvent(StrEnum):
    """The product events of the manual loop (AC-10.2 part); snap, push and live ones follow."""

    SESSION_STARTED = "session_started"
    SESSION_SUBMITTED = "session_submitted"
    SESSION_VERIFIED = "session_verified"
    SESSION_DISPUTED = "session_disputed"
    SESSION_MISSED = "session_missed"
    RESCUE_CLAIMED = "rescue_claimed"


@dataclass(frozen=True, slots=True)
class EventProperties:
    """An event's properties: no id, no free text, no media (AC-10.2)."""

    mode: CheckInMode | None = None
    reproof: bool | None = None

    def as_mapping(self) -> dict[str, str | bool]:
        """The set fields only; ``mode`` as its value."""
        out: dict[str, str | bool] = {}
        if self.mode is not None:
            out["mode"] = self.mode.value
        if self.reproof is not None:
            out["reproof"] = self.reproof
        return out


NO_PROPERTIES = EventProperties()


class Analytics(Protocol):
    """Where product events go. An adapter may block on the network; the recorder calls it off
    the event loop."""

    def capture(
        self,
        event: AnalyticsEvent,
        distinct_id: str,
        properties: Mapping[str, str | bool],
        at: datetime,
    ) -> None: ...


class ConsentSource(Protocol):
    """Whether a user has consented to product analytics."""

    async def has_analytics_consent(self, user_id: UUID) -> bool: ...


class NoConsentYet:
    """``ConsentSource`` before the consent decision: nobody has consented.

    Consent is open (Q15/Q-P8, DATA-MAP:36 "consent likely, ePrivacy", DPIA M21 "consent screen
    before PostHog events"). The real source, over a consent store and screen, is the named
    follow-up; until it lands nothing is sent, however the sink is configured.
    """

    async def has_analytics_consent(self, user_id: UUID) -> bool:
        return False


def pseudonymise(key: bytes, user_id: UUID) -> str:
    """The analytics distinct id: ``HMAC-SHA256(key, str(user_id))`` in hex (PATTERNS:112).

    Still personal data (DATA-MAP:36): a pseudonym, not an anonymous id. Rotating the key breaks
    funnel history."""
    return hmac.new(key, str(user_id).encode("utf-8"), hashlib.sha256).hexdigest()


class AnalyticsRecorder:
    """Records one product event for a user: pseudonymised, with consent, never failing."""

    def __init__(
        self,
        *,
        sink: Analytics,
        consent: ConsentSource,
        pseudonym_key: bytes | None,
        clock: Clock,
    ) -> None:
        self._sink = sink
        self._consent = consent
        self._key = pseudonym_key
        self._clock = clock

    @property
    def sink(self) -> Analytics:
        return self._sink

    @property
    def consent(self) -> ConsentSource:
        return self._consent

    async def record(
        self,
        event: AnalyticsEvent,
        user_id: UUID,
        properties: EventProperties = NO_PROPERTIES,
    ) -> None:
        """Send ``event`` for ``user_id`` when a key is configured and the user consented."""
        # Analytics never fails a command: any error is dropped and only its type name is logged,
        # never the user id, the distinct id or the properties.
        try:
            if self._key is None:
                return
            if await self._consent.has_analytics_consent(user_id) is not True:
                return
            distinct_id = pseudonymise(self._key, user_id)
            at = self._clock.now()
            await asyncio.to_thread(
                self._sink.capture, event, distinct_id, properties.as_mapping(), at
            )
        except Exception as exc:  # analytics never fails a command
            _log.warning("analytics dropped: %s", type(exc).__name__)
