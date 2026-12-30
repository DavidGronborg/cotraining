"""``GET /v1/admin/metrics`` (W12b, wp10-admin-metrics-crash; AC-10.2).

404 with the shared body without a valid admin token (a member token included), 503 with an admin
token while no ``MetricsService`` is wired, and with one a closed body: exactly the expected keys,
every leaf a number, a bool, null, an ISO instant or a fixed basis or reason code, never an id,
a name or text. Nudge conversion and snap-set completion answer ``available: false``.
"""

from __future__ import annotations

import asyncio
import dataclasses
from datetime import datetime
from typing import Any

from fastapi.testclient import TestClient

from cotraining.app.metrics import MetricsService
from cotraining.domain.metrics import BASES, REASONS
from cotraining.http import create_app
from tests.app.test_metrics_service import COUNTS, RecordingReader
from tests.app.trust_support import TrustWorld
from tests.http.conftest import container_for

PATH = "/v1/admin/metrics"
NOT_FOUND_BODY = {"detail": "not found"}
METRIC_KEYS = {"available", "rate", "numerator", "denominator", "basis", "reason"}
METRICS = {
    "verified_sessions_per_pact_week",
    "pact_week_success_rate",
    "week4_pact_survival",
    "invite_conversion",
    "rescue_rate",
    "renewal_rate",
    "nudge_conversion",
    "snap_set_completion",
}
TOP_KEYS = METRICS | {
    "as_of",
    "median_time_to_verify_seconds",
    "verify_sample_count",
    "verify_partner_count",
    "verify_auto_count",
}
COUNT_KEYS = ("verify_sample_count", "verify_partner_count", "verify_auto_count")


def _client(world: TrustWorld, *, wired: bool) -> TestClient:
    container = container_for(world)
    if wired:
        service = MetricsService(
            reader=RecordingReader(COUNTS), clock=world.clock, settings=world.settings
        )
        container = dataclasses.replace(container, metrics=service)
    return TestClient(create_app(lambda: container))


def _admin_headers(world: TrustWorld) -> dict[str, str]:
    admin = asyncio.run(world.user("x"))
    return {"Authorization": f"Bearer {world.access.issue_admin(admin)}"}


def _is_instant(value: str) -> bool:
    try:
        datetime.fromisoformat(value)
    except ValueError:
        return False
    return True


def _leaves(value: object) -> list[object]:
    if isinstance(value, dict):
        out: list[object] = []
        for item in value.values():
            out.extend(_leaves(item))
        return out
    return [value]


def _open_strings(body: object) -> list[str]:
    """Every string leaf that is not an instant or a fixed basis or reason code."""
    strings = [v for v in _leaves(body) if isinstance(v, str)]
    return [v for v in strings if not (v in BASES or v in REASONS or _is_instant(v))]


def _is_number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def test_without_an_admin_token_it_is_hidden() -> None:
    world = TrustWorld()
    member = asyncio.run(world.user("m"))
    with _client(world, wired=True) as client:
        for headers in ({}, {"Authorization": f"Bearer {world.access.issue(member)}"}):
            response = client.get(PATH, headers=headers)
            assert (response.status_code, response.json()) == (404, NOT_FOUND_BODY)


def test_an_admin_without_a_wired_service_gets_503() -> None:
    world = TrustWorld()
    with _client(world, wired=False) as client:
        response = client.get(PATH, headers=_admin_headers(world))
    assert (response.status_code, response.json()) == (503, {"detail": "service unavailable"})


def test_an_admin_gets_the_closed_body_of_counts_and_rates() -> None:
    world = TrustWorld()
    with _client(world, wired=True) as client:
        response = client.get(PATH, headers=_admin_headers(world))
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    assert set(body) == TOP_KEYS
    assert datetime.fromisoformat(body["as_of"]) == world.clock.now()
    for name in METRICS:
        metric = body[name]
        assert set(metric) == METRIC_KEYS, name
        assert isinstance(metric["available"], bool), name
        assert metric["basis"] in BASES, name
        assert metric["reason"] is None or metric["reason"] in REASONS, name
        for key in ("rate", "numerator", "denominator"):
            assert metric[key] is None or _is_number(metric[key]), (name, key)
    median = body["median_time_to_verify_seconds"]
    assert median is None or _is_number(median)
    assert all(isinstance(body[k], int) and _is_number(body[k]) for k in COUNT_KEYS)
    success = body["pact_week_success_rate"]
    assert (success["available"], success["rate"]) == (True, 0.75)
    assert (success["numerator"], success["denominator"], success["reason"]) == (3, 4, None)
    for name in ("nudge_conversion", "snap_set_completion"):
        assert body[name]["available"] is False, name
        assert body[name]["rate"] is None, name
    assert _open_strings(body) == []


def test_the_closed_body_check_catches_an_id_or_a_name() -> None:
    # Negative control (review F-m2): an id or a name in a string leaf would fail the check.
    leaky_id = "00000000-0000-0000-0000-00000000002a"
    leaky_name = "user-synthetic-a"
    body = {
        "as_of": "2026-12-30T12:00:00+00:00",
        "rescue_rate": {"basis": sorted(BASES)[0], "reason": leaky_id},
        "nudge_conversion": {"basis": leaky_name, "reason": sorted(REASONS)[0]},
    }
    assert _open_strings(body) == [leaky_id, leaky_name]
