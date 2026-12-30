"""``MetricsService``: the AC-10.2 beta metrics as of the injected clock (W12b).

It asks the ``MetricsReader`` port for the raw counts with the two windows from ``Settings``
(``metrics_survival_days``, ``metrics_renewal_window_hours``) and folds them into rates with the
pure ``cotraining.domain.metrics.fold``. No database import: composition wires the SQL reader.
"""

from __future__ import annotations

from cotraining.app.ports import Clock, MetricsReader
from cotraining.domain.metrics import BetaMetrics, fold
from cotraining.settings import Settings


class MetricsService:
    """The admin's metrics read: counts and rates only, never personal data."""

    def __init__(self, *, reader: MetricsReader, clock: Clock, settings: Settings) -> None:
        self._reader = reader
        self._clock = clock
        self._settings = settings

    async def read(self) -> BetaMetrics:
        as_of = self._clock.now()
        counts = await self._reader.counts(
            as_of=as_of,
            survival_days=self._settings.metrics_survival_days,
            renewal_window_hours=self._settings.metrics_renewal_window_hours,
        )
        return fold(counts, as_of)
