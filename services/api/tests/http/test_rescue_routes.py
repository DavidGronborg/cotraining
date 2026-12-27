"""The rescue route on the fakes (W7c; AC-5.6, AC-X7, AC-X8): statuses and bodies."""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from cotraining.http import create_app
from tests.app.checkin_support import CheckInWorld
from tests.app.planning_support import FIRST, Pair
from tests.app.rescue_support import finish, locked_week_days, missed_at_day_end, planned_rows
from tests.http.conftest import bearer, container_for, sign_up
from tests.http.test_pact_membership import NOT_FOUND_BODY

type Headers = dict[str, str]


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
    asyncio.run(locked_week_days(cworld, pair))
    return pair


@pytest.fixture
def missed(cworld: CheckInWorld, pair: Pair) -> uuid.UUID:
    row = asyncio.run(missed_at_day_end(cworld, pair, planned_rows(cworld, pair.a)[0]))
    return row.id


def _headers(world: CheckInWorld, user: uuid.UUID) -> Headers:
    return {"Authorization": f"Bearer {world.access.issue(user)}"}


def _rescue(api: TestClient, session_id: object, headers: Headers) -> Any:
    return api.post(f"/v1/sessions/{session_id}/rescue", headers=headers)


def test_the_partner_claims_the_rescue(
    cworld: CheckInWorld, api: TestClient, pair: Pair, missed: uuid.UUID
) -> None:
    response = _rescue(api, missed, _headers(cworld, pair.b))
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["user_id"], body["status"], body["rescue_of"]) == (
        str(pair.b),
        "due",
        str(missed),
    )
    # Both members read the rescue session by id, with rescue_of.
    for user in (pair.a, pair.b):
        read = api.get(f"/v1/sessions/{body['id']}", headers=_headers(cworld, user))
        assert read.status_code == 200 and read.json()["rescue_of"] == str(missed)
    # A planned session reads rescue_of null.
    original = api.get(f"/v1/sessions/{missed}", headers=_headers(cworld, pair.a)).json()
    assert original["rescue_of"] is None


def test_the_owner_is_refused(
    cworld: CheckInWorld, api: TestClient, pair: Pair, missed: uuid.UUID
) -> None:
    refused = _rescue(api, missed, _headers(cworld, pair.a))
    assert refused.status_code == 409 and refused.json() == {"detail": "owner_cannot_rescue"}


def test_a_second_claim_is_refused(
    cworld: CheckInWorld, api: TestClient, pair: Pair, missed: uuid.UUID
) -> None:
    assert _rescue(api, missed, _headers(cworld, pair.b)).status_code == 200
    refused = _rescue(api, missed, _headers(cworld, pair.b))
    assert refused.status_code == 409 and refused.json() == {"detail": "already_rescued"}


def test_an_outsider_and_an_unknown_id_get_the_one_404_body(
    cworld: CheckInWorld, api: TestClient, pair: Pair, missed: uuid.UUID
) -> None:
    outsider = bearer(sign_up(api, cworld, "sub-synthetic-outsider"))
    for session_id in (missed, uuid.uuid4()):
        response = _rescue(api, session_id, outsider)
        assert response.status_code == 404
        assert response.json() == NOT_FOUND_BODY
    unknown = _rescue(api, uuid.uuid4(), _headers(cworld, pair.b))
    assert unknown.status_code == 404 and unknown.json() == NOT_FOUND_BODY


def test_no_token_is_401(api: TestClient, missed: uuid.UUID) -> None:
    assert api.post(f"/v1/sessions/{missed}/rescue").status_code == 401


def test_the_week_lists_the_rescue_and_the_missed_member_approves_it(
    cworld: CheckInWorld, api: TestClient, pair: Pair, missed: uuid.UUID
) -> None:
    # F-M1: the rescue id reaches the missed member through the week read, never only the claim.
    claimed = _rescue(api, missed, _headers(cworld, pair.b)).json()
    for user in (pair.a, pair.b):
        for path in (
            f"/v1/pacts/{pair.pact_id}/weeks/{FIRST}",
            f"/v1/pacts/{pair.pact_id}/weeks/current",
        ):
            week = api.get(path, headers=_headers(cworld, user))
            assert week.status_code == 200, week.text
            body = week.json()
            assert [r["id"] for r in body["rescues"]] == [claimed["id"]]
            assert body["rescues"][0]["rescue_of"] == str(missed)
            # The rescue row is listed once: never among a member's planned sessions.
            planned_ids = {s["id"] for p in body["plans"] for s in p["sessions"]}
            assert claimed["id"] not in planned_ids
    asyncio.run(
        finish(
            cworld,
            pair.b,
            uuid.UUID(claimed["id"]),
            cworld.row(uuid.UUID(claimed["id"])).slot_start_at,
        )
    )
    week = api.get(f"/v1/pacts/{pair.pact_id}/weeks/{FIRST}", headers=_headers(cworld, pair.a))
    rescue_id = week.json()["rescues"][0]["id"]
    approved = api.post(f"/v1/sessions/{rescue_id}/approve", headers=_headers(cworld, pair.a))
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "verified"
    original = api.get(f"/v1/sessions/{missed}", headers=_headers(cworld, pair.a)).json()
    assert original["status"] == "rescued"


def test_a_week_without_a_rescue_lists_none(
    cworld: CheckInWorld, api: TestClient, pair: Pair
) -> None:
    week = api.get(f"/v1/pacts/{pair.pact_id}/weeks/{FIRST}", headers=_headers(cworld, pair.a))
    assert week.status_code == 200 and week.json()["rescues"] == []
