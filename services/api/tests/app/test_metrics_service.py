"""``MetricsService`` (W12b, wp10-admin-metrics-crash; AC-10.2): the clock's instant and the two
settings windows go to the reader, and the answer is the domain fold of its counts."""

from __future__ import annotations

import asyncio
import dataclasses
from datetime import UTC, datetime

from cotraining.app.metrics import MetricsService
from cotraining.domain.metrics import MetricCounts, fold
from cotraining.settings import DEFAULTS
from tests.fakes import FixedClock

AS_OF = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)

COUNTS = MetricCounts(
    weeks_past_planning=4,
    verified_or_rescued_originals=6,
    weeks_succeeded=3,
    weeks_failed=1,
    pacts_old_enough=2,
    pacts_survived=1,
    invites_issued=3,
    invites_accepted=2,
    verified_with_times=5,
    verified_by_partner=4,
    verified_auto=1,
    missed_originals=2,
    rescued_originals=1,
    completed_pacts_past_window=1,
    renewed_in_window=0,
    median_verify_seconds=3600.0,
)


@dataclasses.dataclass
class RecordingReader:
    """A ``MetricsReader`` fake that records its arguments and answers fixed counts."""

    counts_given: MetricCounts
    calls: list[tuple[datetime, int, int]] = dataclasses.field(default_factory=list)

    async def counts(
        self, *, as_of: datetime, survival_days: int, renewal_window_hours: int
    ) -> MetricCounts:
        self.calls.append((as_of, survival_days, renewal_window_hours))
        return self.counts_given


def test_read_passes_the_clock_instant_and_the_windows_and_folds_the_counts() -> None:
    reader = RecordingReader(COUNTS)
    settings = dataclasses.replace(
        DEFAULTS, metrics_survival_days=21, metrics_renewal_window_hours=72
    )
    service = MetricsService(reader=reader, clock=FixedClock(AS_OF), settings=settings)
    metrics = asyncio.run(service.read())
    assert reader.calls == [(AS_OF, 21, 72)]
    assert metrics == fold(COUNTS, AS_OF)


def test_read_uses_the_default_windows() -> None:
    reader = RecordingReader(COUNTS)
    service = MetricsService(reader=reader, clock=FixedClock(AS_OF), settings=DEFAULTS)
    asyncio.run(service.read())
    assert reader.calls == [
        (AS_OF, DEFAULTS.metrics_survival_days, DEFAULTS.metrics_renewal_window_hours)
    ]
