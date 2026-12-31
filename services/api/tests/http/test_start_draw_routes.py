"""The draw at Start through the routes (W12a, wp4-session-start-draw; SPEC AC-4.5, AC-4.6).

``POST /v1/sessions/{session_id}/start`` takes an optional ``{"planned_minutes": n}``: with it the
API draws the session's moments and keeps them server-side. No route, response field or log line
exposes a moment's time or the number drawn (PATTERNS, ADR-01): the answer is the session view
the manual Start answers, the OpenAPI response schemas are enumerated for moment fields, and a
DEBUG log capture over a drawn Start holds no drawn instant.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from cotraining.http import create_app
from tests.app.checkin_support import CONSENT, CheckInWorld, first_session, locked_week
from tests.app.planning_support import Pair
from tests.http.conftest import container_for

type Headers = dict[str, str]

# Names a response schema must never carry: a moment, its time or a count (AC-4.6), the planned
# length, or the consent the request carried (W15a: recorded in the event, never echoed).
MOMENT_FIELDS = frozenset({"fire_at", "moments", "snap_moments", "moment_count", "moments_left"})
ECHO_FIELDS = frozenset({"planned_minutes", "consent_version", "consent_locale"})


@pytest.fixture
def cworld() -> CheckInWorld:
    return CheckInWorld()


@pytest.fixture
def api(cworld: CheckInWorld) -> Iterator[TestClient]:
    container = container_for(cworld)
    with TestClient(create_app(lambda: container)) as test_client:
        yield test_client


@pytest.fixture
def pair(cworld: CheckInWorld) -> Pair:
    pair = asyncio.run(cworld.pair())
    asyncio.run(locked_week(cworld, pair))
    return pair


def _headers(world: CheckInWorld, user: object) -> Headers:
    return {"Authorization": f"Bearer {world.access.issue(user)}"}  # type: ignore[arg-type]


def _start(session_id: object) -> str:
    return f"/v1/sessions/{session_id}/start"


def _planned(world: CheckInWorld) -> int:
    return world.settings.session_max_hours * int(timedelta(hours=1) / timedelta(minutes=1))


def _texts(instant: datetime) -> list[str]:
    """The ways an instant could be written out: ISO in its zone, in UTC, naive, and epoch."""
    utc = instant.astimezone(UTC)
    return [
        instant.isoformat(),
        utc.isoformat(),
        utc.replace(tzinfo=None).isoformat(),
        utc.isoformat().replace("+00:00", "Z"),
        utc.strftime("%Y-%m-%d %H:%M:%S"),
        str(int(utc.timestamp())),
    ]


def test_a_drawn_start_answers_the_manual_session_shape_and_no_instant(
    cworld: CheckInWorld, api: TestClient, pair: Pair
) -> None:
    manual = first_session(cworld, pair.b)
    drawn = first_session(cworld, pair.a)
    cworld.at(manual.slot_start_at)
    manual_body = api.post(_start(manual.id), headers=_headers(cworld, pair.b))
    assert manual_body.status_code == 200, manual_body.text
    cworld.at(drawn.slot_start_at)

    response = api.post(
        _start(drawn.id),
        headers=_headers(cworld, pair.a),
        json={"planned_minutes": _planned(cworld), **CONSENT},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body) == set(manual_body.json())
    assert (body["status"], body["check_in_mode"], body["snap_count"]) == ("live", "camera", 0)
    instants = cworld.snap_store.drawn(drawn.id)
    assert len(instants) >= cworld.settings.snaps_per_session_min
    for instant in instants:
        for written in _texts(instant):
            assert written not in response.text


def test_a_body_less_start_stays_manual(cworld: CheckInWorld, api: TestClient, pair: Pair) -> None:
    session = first_session(cworld, pair.a)
    cworld.at(session.slot_start_at)
    body = api.post(_start(session.id), headers=_headers(cworld, pair.a)).json()
    assert (body["status"], body["check_in_mode"], body["snap_count"]) == ("live", "manual", 0)
    assert cworld.snap_store.rows == {}


def _schema_names(spec: dict[str, Any], node: object, seen: set[str]) -> set[str]:
    """Every property name reachable from ``node``, following ``$ref`` into the components."""
    names: set[str] = set()
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str) and ref.startswith("#/components/schemas/"):
            key = ref.rsplit("/", 1)[-1]
            if key not in seen:
                seen.add(key)
                names |= _schema_names(spec, spec["components"]["schemas"][key], seen)
        properties = node.get("properties")
        if isinstance(properties, dict):
            names |= set(properties)
        for value in node.values():
            names |= _schema_names(spec, value, seen)
    elif isinstance(node, list):
        for value in node:
            names |= _schema_names(spec, value, seen)
    return names


def test_no_response_schema_carries_a_moment_field(api: TestClient) -> None:
    spec = api.app.openapi()  # type: ignore[attr-defined]
    found: set[str] = set()
    for operations in spec["paths"].values():
        for operation in operations.values():
            if not isinstance(operation, dict):
                continue
            for answer in operation.get("responses", {}).values():
                found |= _schema_names(spec, answer, set())
    assert found, "the enumeration found no response schema"
    assert "check_in_mode" in found  # the walk reaches the session view
    assert not found & MOMENT_FIELDS
    assert not found & ECHO_FIELDS


def test_the_start_request_is_the_one_schema_that_names_planned_minutes(api: TestClient) -> None:
    spec = api.app.openapi()  # type: ignore[attr-defined]
    start = spec["paths"]["/v1/sessions/{session_id}/start"]["post"]
    body = start["requestBody"]
    assert body.get("required", False) is False
    assert "planned_minutes" in _schema_names(spec, body, set())


def test_no_route_addresses_a_moment(api: TestClient) -> None:
    # No request can add, change or remove a moment (AC-4.6).
    spec = api.app.openapi()  # type: ignore[attr-defined]
    assert not [path for path in spec["paths"] if "moment" in path]
    assert not [route for route in api.app.routes if "moment" in getattr(route, "path", "")]  # type: ignore[attr-defined]


def test_no_log_record_of_a_drawn_start_holds_an_instant(
    cworld: CheckInWorld, api: TestClient, pair: Pair, caplog: pytest.LogCaptureFixture
) -> None:
    session = first_session(cworld, pair.a)
    cworld.at(session.slot_start_at)
    with caplog.at_level(logging.DEBUG):
        response = api.post(
            _start(session.id),
            headers=_headers(cworld, pair.a),
            json={"planned_minutes": _planned(cworld), **CONSENT},
        )
    assert response.status_code == 200, response.text
    logged = "\n".join(
        f"{record.getMessage()} {record.args!r} {record.__dict__!r}" for record in caplog.records
    )
    assert "fire_at" not in logged
    for instant in cworld.snap_store.drawn(session.id):
        for written in _texts(instant):
            assert written not in logged


def test_an_unknown_field_is_422_and_draws_nothing(
    cworld: CheckInWorld, api: TestClient, pair: Pair
) -> None:
    session = first_session(cworld, pair.a)
    cworld.at(session.slot_start_at)
    response = api.post(
        _start(session.id),
        headers=_headers(cworld, pair.a),
        json={"planned_minutes": _planned(cworld), **CONSENT, "fire_at": "2026-12-28T07:10:00Z"},
    )
    assert response.status_code == 422
    assert cworld.snap_store.rows == {}
    assert cworld.row(session.id).status == "planned"


@pytest.mark.parametrize("planned", [0, -1, 10**12])
def test_an_out_of_range_length_is_409_and_draws_nothing(
    cworld: CheckInWorld, api: TestClient, pair: Pair, planned: int
) -> None:
    session = first_session(cworld, pair.a)
    cworld.at(session.slot_start_at)
    response = api.post(
        _start(session.id),
        headers=_headers(cworld, pair.a),
        json={"planned_minutes": planned, **CONSENT},
    )
    assert response.status_code == 409
    assert response.json() == {"detail": "planned_minutes_out_of_range"}
    assert cworld.snap_store.rows == {}


def test_a_non_integer_length_is_422(cworld: CheckInWorld, api: TestClient, pair: Pair) -> None:
    session = first_session(cworld, pair.a)
    cworld.at(session.slot_start_at)
    response = api.post(
        _start(session.id), headers=_headers(cworld, pair.a), json={"planned_minutes": "sixty"}
    )
    assert response.status_code == 422
    assert cworld.snap_store.rows == {}


# --- the consent at Start (W15a, wp4-mobile-start-live; AC-4.5, AC-9.5, T8) -------------------


def test_a_camera_start_without_a_consent_version_is_409_and_draws_nothing(
    cworld: CheckInWorld, api: TestClient, pair: Pair
) -> None:
    session = first_session(cworld, pair.a)
    cworld.at(session.slot_start_at)
    events = len(cworld.events)
    response = api.post(
        _start(session.id),
        headers=_headers(cworld, pair.a),
        json={"planned_minutes": _planned(cworld)},
    )
    assert response.status_code == 409
    assert response.json() == {"detail": "consent_required"}
    assert cworld.snap_store.rows == {}
    assert len(cworld.events) == events
    assert cworld.row(session.id).status == "planned"


def test_a_camera_start_with_its_consent_records_it_in_session_started(
    cworld: CheckInWorld, api: TestClient, pair: Pair
) -> None:
    session = first_session(cworld, pair.a)
    cworld.at(session.slot_start_at)
    response = api.post(
        _start(session.id),
        headers=_headers(cworld, pair.a),
        json={
            "planned_minutes": _planned(cworld),
            "consent_version": "s1-1",
            "consent_locale": "da",
        },
    )
    assert response.status_code == 200, response.text
    assert "s1-1" not in response.text  # recorded, never echoed
    payload = dict(cworld.events[-1].payload)
    assert (payload["consent_version"], payload["consent_locale"]) == ("s1-1", "da")
    assert payload["started_at"] == session.slot_start_at.isoformat()


@pytest.mark.parametrize(
    "consent",
    [
        {"consent_version": "s1-1"},
        {"consent_locale": "en"},
        {"consent_version": "W5 1", "consent_locale": "en"},
        {"consent_version": "a" * 33, "consent_locale": "en"},
        {"consent_version": "-s1", "consent_locale": "en"},
        {"consent_version": "s1-1", "consent_locale": "de"},
    ],
    ids=["version-only", "locale-only", "space", "too-long", "leading-dash", "unknown-locale"],
)
def test_a_half_or_malformed_consent_is_422_and_draws_nothing(
    cworld: CheckInWorld, api: TestClient, pair: Pair, consent: dict[str, str]
) -> None:
    session = first_session(cworld, pair.a)
    cworld.at(session.slot_start_at)
    response = api.post(
        _start(session.id),
        headers=_headers(cworld, pair.a),
        json={"planned_minutes": _planned(cworld), **consent},
    )
    assert response.status_code == 422
    assert cworld.snap_store.rows == {}
    assert cworld.row(session.id).status == "planned"


def test_a_consent_without_a_planned_length_is_422(
    cworld: CheckInWorld, api: TestClient, pair: Pair
) -> None:
    session = first_session(cworld, pair.a)
    cworld.at(session.slot_start_at)
    response = api.post(_start(session.id), headers=_headers(cworld, pair.a), json=dict(CONSENT))
    assert response.status_code == 422
    assert cworld.row(session.id).status == "planned"
