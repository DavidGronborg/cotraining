"""The manual check-in routes on the fakes (cotraining-D8; AC-5.1, AC-X7): statuses and bodies."""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from cotraining.http import create_app
from cotraining.settings import DEFAULTS
from tests.app.checkin_support import CheckInWorld, first_session, locked_week
from tests.app.planning_support import Pair
from tests.http.conftest import bearer, container_for, sign_up
from tests.http.test_pact_membership import NOT_FOUND_BODY

type Headers = dict[str, str]
REASON = "reason-synthetic: no proof of the run"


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


def _ok(response: Any, code: int = 200) -> Any:
    assert response.status_code == code, response.text
    return response.json()


def _path(session_id: object, action: str) -> str:
    return f"/v1/sessions/{session_id}/{action}"


def _submitted(cworld: CheckInWorld, api: TestClient, pair: Pair) -> str:
    """A's first session started at its slot and ended at the minimum, through the routes."""
    session = first_session(cworld, pair.a)
    cworld.at(session.slot_start_at)
    started = _ok(api.post(_path(session.id, "start"), headers=_headers(cworld, pair.a)))
    assert (started["status"], started["check_in_mode"], started["snap_count"]) == (
        "live",
        "manual",
        0,
    )
    cworld.at(session.slot_start_at + timedelta(minutes=DEFAULTS.session_min_minutes))
    ended = _ok(api.post(_path(session.id, "end"), headers=_headers(cworld, pair.a)))
    assert (ended["status"], ended["snap_count"], ended["verdict_source"]) == (
        "submitted",
        0,
        None,
    )
    return str(session.id)


def test_a_body_less_start_is_manual_and_records_no_consent(
    cworld: CheckInWorld, api: TestClient, pair: Pair
) -> None:
    # W15a characterisation: the manual Start stays as it is (cotraining-D8).
    session = first_session(cworld, pair.a)
    cworld.at(session.slot_start_at)
    started = _ok(api.post(_path(session.id, "start"), headers=_headers(cworld, pair.a)))
    assert started["check_in_mode"] == "manual"
    payload = dict(cworld.events[-1].payload)
    assert cworld.events[-1].type == "session_started"
    assert "consent_version" not in payload
    assert "consent_locale" not in payload


def test_owner_starts_and_ends_and_the_partner_approves(
    cworld: CheckInWorld, api: TestClient, pair: Pair
) -> None:
    session_id = _submitted(cworld, api, pair)
    a, b = _headers(cworld, pair.a), _headers(cworld, pair.b)

    refused = api.post(_path(session_id, "approve"), headers=a)
    assert refused.status_code == 409
    assert refused.json() == {"detail": "owner_cannot_verify"}

    body = _ok(api.post(_path(session_id, "approve"), headers=b))
    assert (body["status"], body["verdict_source"]) == ("verified", "partner")
    assert body["verified_at"] is not None


def test_the_partner_disputes_with_a_reason_both_members_see(
    cworld: CheckInWorld, api: TestClient, pair: Pair
) -> None:
    session_id = _submitted(cworld, api, pair)
    a, b = _headers(cworld, pair.a), _headers(cworld, pair.b)

    missing = api.post(_path(session_id, "dispute"), headers=b, json={})
    assert missing.status_code == 422
    blank = api.post(_path(session_id, "dispute"), headers=b, json={"reason": ""})
    assert blank.status_code == 409 and blank.json() == {"detail": "reason_required"}
    too_long = "x" * (DEFAULTS.dispute_reason_max_chars + 1)
    assert (
        api.post(_path(session_id, "dispute"), headers=b, json={"reason": too_long}).status_code
        == 422
    )
    extra = {"reason": REASON, "photo": "none"}
    assert api.post(_path(session_id, "dispute"), headers=b, json=extra).status_code == 422
    owner = api.post(_path(session_id, "dispute"), headers=a, json={"reason": REASON})
    assert owner.status_code == 409 and owner.json() == {"detail": "owner_cannot_verify"}

    body = _ok(api.post(_path(session_id, "dispute"), headers=b, json={"reason": REASON}))
    assert (body["status"], body["dispute_reason"]) == ("disputed", REASON)
    seen = _ok(api.get(f"/v1/sessions/{session_id}", headers=a))
    assert seen["dispute_reason"] == REASON


def test_a_start_by_the_partner_is_refused(
    cworld: CheckInWorld, api: TestClient, pair: Pair
) -> None:
    session = first_session(cworld, pair.a)
    cworld.at(session.slot_start_at)
    refused = api.post(_path(session.id, "start"), headers=_headers(cworld, pair.b))
    assert refused.status_code == 409 and refused.json() == {"detail": "not_session_owner"}


def test_an_outsider_gets_the_404_body_on_every_check_in_route(
    cworld: CheckInWorld, api: TestClient, pair: Pair
) -> None:
    session = first_session(cworld, pair.a)
    outsider = bearer(sign_up(api, cworld, "sub-synthetic-outsider"))
    for action in ("start", "end", "approve", "dispute"):
        response = api.post(_path(session.id, action), headers=outsider, json={"reason": REASON})
        assert response.status_code == 404, action
        assert response.json() == NOT_FOUND_BODY


def test_the_week_view_shows_the_close_fields(
    cworld: CheckInWorld, api: TestClient, pair: Pair
) -> None:
    week = _ok(api.get(f"/v1/pacts/{pair.pact_id}/weeks/current", headers=_headers(cworld, pair.a)))
    assert (week["status"], week["closed_at"], week["streak"]) == ("locked", None, None)
    session = week["plans"][0]["sessions"][0]
    assert (session["check_in_mode"], session["snap_count"], session["reproof_count"]) == (
        None,
        0,
        0,
    )
