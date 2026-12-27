"""The planning routes on the fakes (AC-3.1, AC-3.4): statuses, bodies, caps and the schema."""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from datetime import time, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from cotraining.domain.zone_time import local_to_utc
from cotraining.http import create_app
from cotraining.settings import DEFAULTS
from tests.app.planning_support import FIRST, Pair, PlanningWorld, locked, slots
from tests.http.conftest import container_for

type Headers = dict[str, str]


@pytest.fixture
def pworld() -> PlanningWorld:
    return PlanningWorld()


@pytest.fixture
def api(pworld: PlanningWorld) -> Iterator[TestClient]:
    container = container_for(pworld)
    with TestClient(create_app(lambda: container)) as test_client:
        yield test_client


@pytest.fixture
def pair(pworld: PlanningWorld) -> Pair:
    return asyncio.run(pworld.pair())


def _headers(world: PlanningWorld, user: object) -> Headers:
    return {"Authorization": f"Bearer {world.access.issue(user)}"}  # type: ignore[arg-type]


def _ok(response: Any, code: int = 200) -> Any:
    assert response.status_code == code, response.text
    return response.json()


def _body(
    pair: Pair, days: tuple[int, ...], hour: int = 7, extra: dict[str, object] | None = None
) -> dict[str, Any]:
    return {
        "slots": [
            {
                "start_at": s.start_at.isoformat(),
                "label": s.label,
                "tags": list(s.tags),
                **(extra or {}),
            }
            for s in slots(pair, FIRST, days, hour)
        ]
    }


def _plan_path(pair: Pair) -> str:
    return f"/v1/pacts/{pair.pact_id}/weeks/{FIRST.isoformat()}/plan"


def test_plan_view_and_session_by_id(pworld: PlanningWorld, api: TestClient, pair: Pair) -> None:
    a = _headers(pworld, pair.a)
    week = _ok(api.put(_plan_path(pair), headers=a, json=_body(pair, (0, 2, 4))))
    assert week["week_start"] == FIRST.isoformat()
    assert week["status"] == "planning"
    mine = next(p for p in week["plans"] if p["user_id"] == str(pair.a))
    assert [s["label"] for s in mine["sessions"]] == ["label-synthetic"] * 3
    assert mine["source"] == "member" and mine["placed"] == 3
    partner = next(p for p in week["plans"] if p["user_id"] == str(pair.b))
    assert partner == {
        "user_id": str(pair.b),
        "weekly_target": 2,
        "planned": False,
        "source": None,
        "placed": None,
        "sessions_visible": False,
        "sessions": [],
    }

    again = _ok(api.get(f"/v1/pacts/{pair.pact_id}/weeks/{FIRST.isoformat()}", headers=a))
    assert again == week
    current = _ok(api.get(f"/v1/pacts/{pair.pact_id}/weeks/current", headers=a))
    assert current == week

    session_id = mine["sessions"][0]["id"]
    session = _ok(api.get(f"/v1/sessions/{session_id}", headers=a))
    assert session == mine["sessions"][0]
    assert session["pact_id"] == str(pair.pact_id) and session["status"] == "planned"
    assert session["reschedule"] is None


def test_refusals_answer_409_with_the_code(
    pworld: PlanningWorld, api: TestClient, pair: Pair
) -> None:
    a = _headers(pworld, pair.a)
    response = api.put(_plan_path(pair), headers=a, json=_body(pair, (0, 2)))
    assert response.status_code == 409 and response.json() == {"detail": "count_mismatch"}
    response = api.put(_plan_path(pair), headers=a, json=_body(pair, (0, 0, 4)))
    assert response.json() == {"detail": "two_on_one_day"}
    before = f"/v1/pacts/{pair.pact_id}/weeks/{(FIRST - timedelta(weeks=1)).isoformat()}/plan"
    response = api.put(before, headers=a, json=_body(pair, (0, 2, 4)))
    assert response.json() == {"detail": "week_outside_pact"}
    outside = f"/v1/pacts/{pair.pact_id}/weeks/{(FIRST - timedelta(weeks=1)).isoformat()}"
    assert api.get(outside, headers=a).status_code == 404


@pytest.mark.parametrize(
    "extra",
    [
        {"label": "x" * (DEFAULTS.plan_label_max_chars + 1)},
        {"label": ""},
        {"tags": ["t"] * (DEFAULTS.plan_tags_max + 1)},
        {"tags": ["x" * (DEFAULTS.plan_tag_max_chars + 1)]},
        {"start_at": "2026-12-28T07:00:00"},
        {"unknown": "field"},
    ],
)
def test_request_caps_answer_422(
    pworld: PlanningWorld, api: TestClient, pair: Pair, extra: dict[str, object]
) -> None:
    a = _headers(pworld, pair.a)
    response = api.put(_plan_path(pair), headers=a, json=_body(pair, (0, 2, 4), extra=extra))
    assert response.status_code == 422, response.text


def test_more_slots_than_any_target_answer_422(
    pworld: PlanningWorld, api: TestClient, pair: Pair
) -> None:
    a = _headers(pworld, pair.a)
    body = _body(pair, tuple(range(DEFAULTS.weekly_target_range.max + 1)))
    assert api.put(_plan_path(pair), headers=a, json=body).status_code == 422


def test_reschedule_request_and_answer(pworld: PlanningWorld, api: TestClient, pair: Pair) -> None:
    asyncio.run(locked(pworld, pair))
    a, b = _headers(pworld, pair.a), _headers(pworld, pair.b)
    week = _ok(api.get(f"/v1/pacts/{pair.pact_id}/weeks/{FIRST.isoformat()}", headers=b))
    assert week["status"] == "locked"
    mine = next(p for p in week["plans"] if p["user_id"] == str(pair.a))
    session_id = mine["sessions"][0]["id"]
    new_start = local_to_utc(FIRST + timedelta(days=1), time(7, 0), pair.tz).isoformat()

    path = f"/v1/sessions/{session_id}/reschedule"
    refused = api.post(path, headers=b, json={"new_start_at": new_start})
    assert refused.status_code == 409 and refused.json() == {"detail": "not_session_owner"}
    asked = _ok(api.post(path, headers=a, json={"new_start_at": new_start}))
    assert asked["reschedule"]["status"] == "pending"
    answered = _ok(api.post(f"{path}/respond", headers=b, json={"approve": True}))
    assert answered["reschedule"]["status"] == "approved"
    assert answered["rescheduled_from"] == mine["sessions"][0]["slot_start_at"]
    again = api.post(f"{path}/respond", headers=b, json={"approve": True})
    assert again.status_code == 409 and again.json() == {"detail": "already_answered"}


def test_the_check_in_routes_are_the_check_in_router_s() -> None:
    # cotraining-D8: the manual check-in (start, end, approve, dispute) landed in W7's slice
    # wp5-manual-checkin-api, in its own router; the planning router has none of them.
    from cotraining.http import app

    paths = app.openapi()["paths"]
    actions = ("/start", "/end", "/approve", "/dispute")
    found = sorted(p for p in paths if p.endswith(actions))
    assert found == sorted(f"/v1/sessions/{{session_id}}{a}" for a in actions)
    assert all(paths[p]["post"]["tags"] == ["checkin"] for p in found)
