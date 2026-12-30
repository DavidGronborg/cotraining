"""Which analytics recorder the graph gets (W12b, wp10-metrics-analytics; cotraining-D10).

Without a transport, which is every build today, the recorder is the no-op with ``NoConsentYet``
and no environment variable is read. With a transport (a later slice), the PostHog EU adapter is
built only when both secrets are set and the pseudonym key is long enough; consent still denies
until the consent-store follow-up replaces ``NoConsentYet``.

Both variables are secrets: hosted, Container Apps maps them from Key Vault (``secretRef``);
locally a shell variable. Never a file, never a literal (W3 decision 13).
"""

from __future__ import annotations

import logging
import os

from cotraining.adapters.analytics.noop import NoopAnalytics
from cotraining.adapters.analytics.posthog import PostHogEuAnalytics, Transport
from cotraining.app.analytics import AnalyticsRecorder, NoConsentYet
from cotraining.app.ports import Clock
from cotraining.settings import Settings

POSTHOG_PROJECT_KEY_ENV = "COTRAINING_POSTHOG_PROJECT_KEY"
ANALYTICS_PSEUDONYM_KEY_ENV = "COTRAINING_ANALYTICS_PSEUDONYM_KEY"

_log = logging.getLogger(__name__)


def _noop(clock: Clock) -> AnalyticsRecorder:
    return AnalyticsRecorder(
        sink=NoopAnalytics(), consent=NoConsentYet(), pseudonym_key=None, clock=clock
    )


def build_analytics(
    clock: Clock, settings: Settings, transport: Transport | None = None
) -> AnalyticsRecorder:
    """The analytics recorder: the no-op unless a transport and both secrets are given."""
    if transport is None:
        return _noop(clock)
    project_key = os.environ.get(POSTHOG_PROJECT_KEY_ENV)
    if not project_key:
        _log.info("analytics off: %s is not set", POSTHOG_PROJECT_KEY_ENV)
        return _noop(clock)
    pseudonym = os.environ.get(ANALYTICS_PSEUDONYM_KEY_ENV)
    if not pseudonym:
        _log.info("analytics off: %s is not set", ANALYTICS_PSEUDONYM_KEY_ENV)
        return _noop(clock)
    pseudonym_key = pseudonym.encode("utf-8")
    if len(pseudonym_key) < settings.signing_key_min_bytes:
        _log.info(
            "analytics off: %s is shorter than %d bytes",
            ANALYTICS_PSEUDONYM_KEY_ENV,
            settings.signing_key_min_bytes,
        )
        return _noop(clock)
    return AnalyticsRecorder(
        sink=PostHogEuAnalytics(project_key=project_key, transport=transport),
        consent=NoConsentYet(),
        pseudonym_key=pseudonym_key,
        clock=clock,
    )
