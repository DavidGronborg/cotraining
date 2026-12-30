"""The beta metrics fold (W12b, wp10-admin-metrics-crash; AC-10.2): rates, zero denominators, the
two metrics that are not available before WP4, and no field that could carry free text."""

from __future__ import annotations

import dataclasses
from datetime import UTC, datetime

from cotraining.domain.metrics import (
    BASES,
    REASON_NEEDS_PUSH,
    REASON_NEEDS_SNAPS,
    REASONS,
    BetaMetrics,
    Metric,
    MetricCounts,
    fold,
    ratio,
)

AS_OF = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)

AVAILABLE = (
    "verified_sessions_per_pact_week",
    "pact_week_success_rate",
    "week4_pact_survival",
    "invite_conversion",
    "rescue_rate",
    "renewal_rate",
)
UNAVAILABLE = {
    "nudge_conversion": REASON_NEEDS_PUSH,
    "snap_set_completion": REASON_NEEDS_SNAPS,
}


def _counts(**overrides: int | float | None) -> MetricCounts:
    values: dict[str, int | float | None] = {
        f.name: 0 for f in dataclasses.fields(MetricCounts) if f.name != "median_verify_seconds"
    }
    values["median_verify_seconds"] = None
    values.update(overrides)
    return MetricCounts(**values)  # type: ignore[arg-type]


def _metric(metrics: BetaMetrics, name: str) -> Metric:
    found = getattr(metrics, name)
    assert isinstance(found, Metric)
    return found


def test_ratio_is_none_on_a_zero_denominator() -> None:
    assert ratio(0, 0) is None
    assert ratio(3, 0) is None
    assert ratio(3, 4) == 0.75
    assert ratio(0, 4) == 0.0


def test_all_zero_counts_give_no_rate_and_no_division_error() -> None:
    metrics = fold(_counts(), AS_OF)
    assert metrics.as_of == AS_OF
    for name in AVAILABLE:
        metric = _metric(metrics, name)
        assert metric.available is True, name
        assert metric.rate is None, name
        assert (metric.numerator, metric.denominator) == (0, 0), name
    assert metrics.median_time_to_verify_seconds is None
    assert (metrics.verify_sample_count, metrics.verify_partner_count) == (0, 0)


def test_synthetic_counts_give_exact_rates() -> None:
    metrics = fold(
        _counts(
            weeks_past_planning=4,
            verified_or_rescued_originals=10,
            weeks_succeeded=3,
            weeks_failed=1,
            pacts_old_enough=5,
            pacts_survived=4,
            invites_issued=8,
            invites_accepted=6,
            missed_originals=3,
            rescued_originals=1,
            completed_pacts_past_window=2,
            renewed_in_window=1,
            verified_with_times=9,
            verified_by_partner=7,
            verified_auto=2,
            median_verify_seconds=5400.0,
        ),
        AS_OF,
    )
    assert metrics.verified_sessions_per_pact_week.rate == 2.5
    assert metrics.pact_week_success_rate.rate == 0.75
    assert metrics.pact_week_success_rate.denominator == 4
    assert metrics.week4_pact_survival.rate == 0.8
    assert metrics.invite_conversion.rate == 0.75
    assert metrics.rescue_rate.rate == 0.25
    assert (metrics.rescue_rate.numerator, metrics.rescue_rate.denominator) == (1, 4)
    assert metrics.renewal_rate.rate == 0.5
    assert metrics.median_time_to_verify_seconds == 5400.0
    assert (metrics.verify_sample_count, metrics.verify_partner_count) == (9, 7)
    assert metrics.verify_auto_count == 2


def test_nudges_and_snap_sets_are_not_available() -> None:
    metrics = fold(_counts(weeks_past_planning=4, invites_issued=2), AS_OF)
    for name, reason in UNAVAILABLE.items():
        metric = _metric(metrics, name)
        assert metric.available is False, name
        assert (metric.rate, metric.numerator, metric.denominator) == (None, None, None), name
        assert metric.reason == reason, name


def test_every_field_is_a_number_bool_instant_or_a_module_constant() -> None:
    metrics = fold(_counts(weeks_past_planning=1, median_verify_seconds=1.0), AS_OF)
    names = {f.name for f in dataclasses.fields(BetaMetrics)}
    assert names == {
        "as_of",
        *AVAILABLE,
        *UNAVAILABLE,
        "median_time_to_verify_seconds",
        "verify_sample_count",
        "verify_partner_count",
        "verify_auto_count",
    }
    for name in names:
        value = getattr(metrics, name)
        if isinstance(value, Metric):
            for field in dataclasses.fields(Metric):
                leaf = getattr(value, field.name)
                if field.name == "basis":
                    assert leaf in BASES, (name, leaf)
                elif field.name == "reason":
                    assert leaf is None or leaf in REASONS, (name, leaf)
                else:
                    assert leaf is None or isinstance(leaf, bool | int | float), (name, leaf)
        else:
            assert value is None or isinstance(value, datetime | int | float), (name, value)
