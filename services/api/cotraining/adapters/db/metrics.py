"""The beta metrics' raw counts over the projections (W12b, wp10-admin-metrics-crash; AC-10.2).

``SqlMetricsReader`` implements ``cotraining.app.ports.MetricsReader``. It runs as the API's login,
``ct_api``, which reads ``pacts``, ``pact_members``, ``invites``, ``pact_weeks`` and
``planned_sessions`` already (``cotraining.adapters.db.grants``), so it needs no grant and no
migration. It cannot read ``domain_events`` (the API writes events and reads only ``seq``), so the
metrics come from the projections, not the event log as BRIEF:392 says (DECISIONS W12b item 2).

Read-only, one short connection per call, plain ``text()`` aggregates: every column it returns is
a ``count`` or the median of a duration, never an id, a name, a label or any text. A rescue row
(``rescue_of`` set) is never counted as an original session, so a rescued miss counts once, and a
miss a block ended (``missed_reason = 'pact_ended'``) is not a missed original.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, bindparam, text
from sqlalchemy.ext.asyncio import AsyncEngine

from cotraining.domain.metrics import MetricCounts

_TS = DateTime(timezone=True)

_WEEKS = text(
    "SELECT "
    "count(*) FILTER (WHERE status IN ('locked', 'succeeded', 'failed')) AS past_planning, "
    "count(*) FILTER (WHERE status = 'succeeded') AS succeeded, "
    "count(*) FILTER (WHERE status = 'failed') AS failed "
    "FROM pact_weeks"
)

_SESSIONS = text(
    "SELECT "
    "count(*) FILTER (WHERE rescue_of IS NULL AND status IN ('verified', 'rescued')) "
    "AS verified_or_rescued, "
    # A block-ended miss (``pact_ended``, W10) can never be rescued and counts against nobody, as
    # in the stats recap (``cotraining.app.stats.service``): it is not in the rescue denominator.
    "count(*) FILTER (WHERE rescue_of IS NULL AND status = 'missed' "
    "AND missed_reason IS DISTINCT FROM 'pact_ended') AS missed, "
    "count(*) FILTER (WHERE rescue_of IS NULL AND status = 'rescued') AS rescued, "
    "count(*) FILTER (WHERE verified_at IS NOT NULL AND ended_at IS NOT NULL) AS timed, "
    "count(*) FILTER (WHERE verdict_source = 'partner') AS by_partner, "
    "count(*) FILTER (WHERE verdict_source = 'auto') AS by_auto, "
    "percentile_cont(0.5) WITHIN GROUP "
    "(ORDER BY CAST(extract(epoch FROM verified_at - ended_at) AS double precision)) "
    "FILTER (WHERE verified_at IS NOT NULL AND ended_at IS NOT NULL) AS median_seconds "
    "FROM planned_sessions"
)

# Week-4 survival (approximate): pacts has no ended_at; Leave is the only way a pact ends and it
# sets the leaver's left_at, so the last left_at stands in for the end (DECISIONS W12b item 4).
_SURVIVAL = text(
    "SELECT count(*) AS old_enough, "
    "count(*) FILTER (WHERE p.status <> 'ended' "
    "OR m.last_left >= p.activated_at + make_interval(days => :survival_days)) AS survived "
    "FROM pacts p LEFT JOIN "
    "(SELECT pact_id, max(left_at) AS last_left FROM pact_members GROUP BY pact_id) m "
    "ON m.pact_id = p.id "
    "WHERE p.activated_at IS NOT NULL "
    "AND p.activated_at <= CAST(:as_of AS timestamptz) - make_interval(days => :survival_days)"
).bindparams(bindparam("as_of", type_=_TS), bindparam("survival_days", type_=Integer()))

_RENEWAL = text(
    "SELECT count(*) AS past_window, "
    "count(*) FILTER (WHERE renewed_at IS NOT NULL "
    "AND renewed_at <= ends_at + make_interval(hours => :renewal_hours)) AS renewed "
    "FROM pacts "
    "WHERE status = 'completed' AND ends_at IS NOT NULL "
    "AND ends_at + make_interval(hours => :renewal_hours) <= CAST(:as_of AS timestamptz)"
).bindparams(bindparam("as_of", type_=_TS), bindparam("renewal_hours", type_=Integer()))

_INVITES = text(
    "SELECT count(*) AS issued, count(*) FILTER (WHERE accepted_at IS NOT NULL) AS accepted "
    "FROM invites"
)


class SqlMetricsReader:
    """``MetricsReader`` over the projection tables, as ``ct_api``."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def counts(
        self, *, as_of: datetime, survival_days: int, renewal_window_hours: int
    ) -> MetricCounts:
        async with self._engine.connect() as conn:
            weeks = (await conn.execute(_WEEKS)).mappings().one()
            sessions = (await conn.execute(_SESSIONS)).mappings().one()
            survival = (
                (await conn.execute(_SURVIVAL, {"as_of": as_of, "survival_days": survival_days}))
                .mappings()
                .one()
            )
            renewal = (
                (
                    await conn.execute(
                        _RENEWAL, {"as_of": as_of, "renewal_hours": renewal_window_hours}
                    )
                )
                .mappings()
                .one()
            )
            invites = (await conn.execute(_INVITES)).mappings().one()
        median = sessions["median_seconds"]
        return MetricCounts(
            weeks_past_planning=int(weeks["past_planning"]),
            verified_or_rescued_originals=int(sessions["verified_or_rescued"]),
            weeks_succeeded=int(weeks["succeeded"]),
            weeks_failed=int(weeks["failed"]),
            pacts_old_enough=int(survival["old_enough"]),
            pacts_survived=int(survival["survived"]),
            invites_issued=int(invites["issued"]),
            invites_accepted=int(invites["accepted"]),
            verified_with_times=int(sessions["timed"]),
            verified_by_partner=int(sessions["by_partner"]),
            verified_auto=int(sessions["by_auto"]),
            missed_originals=int(sessions["missed"]),
            rescued_originals=int(sessions["rescued"]),
            completed_pacts_past_window=int(renewal["past_window"]),
            renewed_in_window=int(renewal["renewed"]),
            median_verify_seconds=None if median is None else float(median),
        )
