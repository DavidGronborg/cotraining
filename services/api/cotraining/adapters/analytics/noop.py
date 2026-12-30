"""The default ``Analytics``: drops every event (W12b), as ``NoBlobsYet`` erases nothing."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime

from cotraining.app.analytics import AnalyticsEvent


class NoopAnalytics:
    """``Analytics`` that sends nothing anywhere."""

    def capture(
        self,
        event: AnalyticsEvent,
        distinct_id: str,
        properties: Mapping[str, str | bool],
        at: datetime,
    ) -> None:
        return None
