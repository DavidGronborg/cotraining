"""The beta metrics of AC-10.2 (W12b, wp10-admin-metrics-crash; BRIEF Metrics, SPEC AC-10.2).

``MetricCounts`` holds the raw counts an adapter reads from the projection tables; ``fold`` turns
them into ``BetaMetrics``: one ``Metric`` per row of the Brief's table, each with the counts its
rate came from and a fixed ``basis`` string saying how it is computed. A rate is ``None`` when its
denominator is zero, never ``0``. Nudge conversion and snap-set completion need push and snaps,
which stay locked until the WP4 gate (D6): they are ``available = False`` with a fixed ``reason``.

Counts and rates only: no field holds an id, a name, a label or any free text, and every string a
metric carries is one of the module constants in ``BASES`` or ``REASONS`` (DECISIONS W12b item 7).

Pure: no I/O, no clock, no random; ``as_of`` is passed in.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

BASIS_VERIFIED_PER_WEEK = (
    "verified or rescued planned sessions (rescue rows not counted) per pact-week past planning"
)
BASIS_WEEK_SUCCESS = "succeeded weeks over closed weeks"
BASIS_SURVIVAL = (
    "approximate: pacts active at least the survival window; an ended pact survived when its "
    "last member left_at stands in for the pact end at or after the window"
)
BASIS_INVITES = "accepted invites over issued invites; issued counts as sent"
BASIS_RESCUE = (
    "rescued original sessions over missed plus rescued original sessions; "
    "a miss a block ended (pact_ended) is not counted"
)
BASIS_RENEWAL = (
    "completed pacts renewed within the renewal window of their end, over completed pacts "
    "whose window has passed"
)
BASIS_NUDGES = "sessions started after a nudge over nudges sent"
BASIS_SNAP_SETS = "sessions with every snap of their set over sessions with snaps"

REASON_NEEDS_PUSH = "needs push"
REASON_NEEDS_SNAPS = "needs snaps (WP4)"

BASES = frozenset(
    {
        BASIS_VERIFIED_PER_WEEK,
        BASIS_WEEK_SUCCESS,
        BASIS_SURVIVAL,
        BASIS_INVITES,
        BASIS_RESCUE,
        BASIS_RENEWAL,
        BASIS_NUDGES,
        BASIS_SNAP_SETS,
    }
)
REASONS = frozenset({REASON_NEEDS_PUSH, REASON_NEEDS_SNAPS})


@dataclass(frozen=True, slots=True, kw_only=True)
class MetricCounts:
    """The raw counts, all-time, as of one instant; the median is ``None`` with no sample."""

    weeks_past_planning: int
    verified_or_rescued_originals: int
    weeks_succeeded: int
    weeks_failed: int
    pacts_old_enough: int
    pacts_survived: int
    invites_issued: int
    invites_accepted: int
    verified_with_times: int
    verified_by_partner: int
    verified_auto: int
    missed_originals: int
    rescued_originals: int
    completed_pacts_past_window: int
    renewed_in_window: int
    median_verify_seconds: float | None


@dataclass(frozen=True, slots=True, kw_only=True)
class Metric:
    """One metric: a rate and the counts it came from, or ``available = False`` and why."""

    available: bool
    rate: float | None
    numerator: int | None
    denominator: int | None
    basis: str
    reason: str | None


@dataclass(frozen=True, slots=True, kw_only=True)
class BetaMetrics:
    """Every AC-10.2 metric as of ``as_of``."""

    as_of: datetime
    verified_sessions_per_pact_week: Metric
    pact_week_success_rate: Metric
    week4_pact_survival: Metric
    invite_conversion: Metric
    rescue_rate: Metric
    renewal_rate: Metric
    nudge_conversion: Metric
    snap_set_completion: Metric
    median_time_to_verify_seconds: float | None
    verify_sample_count: int
    verify_partner_count: int
    verify_auto_count: int


def ratio(numerator: int, denominator: int) -> float | None:
    """``numerator / denominator``, or ``None`` when the denominator is zero."""
    if denominator == 0:
        return None
    return numerator / denominator


def _rate(numerator: int, denominator: int, basis: str) -> Metric:
    return Metric(
        available=True,
        rate=ratio(numerator, denominator),
        numerator=numerator,
        denominator=denominator,
        basis=basis,
        reason=None,
    )


def _unavailable(basis: str, reason: str) -> Metric:
    return Metric(
        available=False, rate=None, numerator=None, denominator=None, basis=basis, reason=reason
    )


def fold(counts: MetricCounts, as_of: datetime) -> BetaMetrics:
    """The metrics from ``counts``; nudges and snap sets are not available before WP4 (D6)."""
    return BetaMetrics(
        as_of=as_of,
        verified_sessions_per_pact_week=_rate(
            counts.verified_or_rescued_originals,
            counts.weeks_past_planning,
            BASIS_VERIFIED_PER_WEEK,
        ),
        pact_week_success_rate=_rate(
            counts.weeks_succeeded,
            counts.weeks_succeeded + counts.weeks_failed,
            BASIS_WEEK_SUCCESS,
        ),
        week4_pact_survival=_rate(counts.pacts_survived, counts.pacts_old_enough, BASIS_SURVIVAL),
        invite_conversion=_rate(counts.invites_accepted, counts.invites_issued, BASIS_INVITES),
        rescue_rate=_rate(
            counts.rescued_originals,
            counts.missed_originals + counts.rescued_originals,
            BASIS_RESCUE,
        ),
        renewal_rate=_rate(
            counts.renewed_in_window, counts.completed_pacts_past_window, BASIS_RENEWAL
        ),
        nudge_conversion=_unavailable(BASIS_NUDGES, REASON_NEEDS_PUSH),
        snap_set_completion=_unavailable(BASIS_SNAP_SETS, REASON_NEEDS_SNAPS),
        median_time_to_verify_seconds=counts.median_verify_seconds,
        verify_sample_count=counts.verified_with_times,
        verify_partner_count=counts.verified_by_partner,
        verify_auto_count=counts.verified_auto,
    )
