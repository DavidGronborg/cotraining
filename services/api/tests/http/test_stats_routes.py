"""The stats, recap and forfeit ledger routes on the fakes (W7; AC-6.4, AC-6.7, AC-X7).

A member gets 200, a signed-in non-member the one 404 body on every route (also enumerated by
``test_pact_membership.py``), and a refused settle 409 with its code.
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from cotraining.http import create_app
from tests.app.planning_support import FIRST, Pair
from tests.app.stats_support import StatsWorld, mixed_week
from tests.http.conftest import container_for
from tests.http.test_pact_membership import NOT_FOUND_BODY

type Headers = dict[str, str]


@pytest.fixture
def sworld() -> StatsWorld:
    return StatsWorld()


@pytest.fixture
def api(sworld: StatsWorld) -> Iterator[TestClient]:
    container = container_for(sworld)
    with TestClient(create_app(lambda: container)) as test_client:
        yield test_client


@pytest.fixture
def pair(sworld: StatsWorld) -> Pair:
    pair = asyncio.run(sworld.pair())
    asyncio.run(mixed_week(sworld, pair))
    return pair


def _headers(world: StatsWorld, user: object) -> Headers:
    return {"Authorization": f"Bearer {world.access.issue(user)}"}  # type: ignore[arg-type]


def _ok(response: Any, code: int = 200) -> Any:
    assert response.status_code == code, response.text
    return response.json()


def test_a_member_reads_the_stats(sworld: StatsWorld, api: TestClient, pair: Pair) -> None:
    a = _ok(api.get(f"/v1/pacts/{pair.pact_id}/stats", headers=_headers(sworld, pair.a)))
    b = _ok(api.get(f"/v1/pacts/{pair.pact_id}/stats", headers=_headers(sworld, pair.b)))
    assert a == b
    assert (a["streak"], a["streak_state"], a["milestone"]) == (0, "lost", None)
    assert {m["user_id"] for m in a["members"]} == {str(pair.a), str(pair.b)}
    assert "snap" not in str(a)


def test_a_non_member_gets_404_on_the_stats(
    sworld: StatsWorld, api: TestClient, pair: Pair
) -> None:
    outsider = asyncio.run(sworld.user("outsider"))
    response = api.get(f"/v1/pacts/{pair.pact_id}/stats", headers=_headers(sworld, outsider))
    assert (response.status_code, response.json()) == (404, NOT_FOUND_BODY)


def test_the_recap_and_its_missing_week(sworld: StatsWorld, api: TestClient, pair: Pair) -> None:
    headers = _headers(sworld, pair.a)
    recap = _ok(
        api.get(f"/v1/pacts/{pair.pact_id}/weeks/{FIRST.isoformat()}/recap", headers=headers)
    )
    assert (recap["status"], recap["streak"], len(recap["forfeits"])) == ("failed", 0, 2)
    assert {m["user_id"]: m["rescued"] for m in recap["members"]} == {
        str(pair.a): 0,
        str(pair.b): 0,
    }
    assert "snap" not in str(recap)
    missing = api.get(f"/v1/pacts/{pair.pact_id}/weeks/2027-12-27/recap", headers=headers)
    assert (missing.status_code, missing.json()) == (404, NOT_FOUND_BODY)


def test_the_ledger_and_the_creditors_settle(
    sworld: StatsWorld, api: TestClient, pair: Pair
) -> None:
    a, b = _headers(sworld, pair.a), _headers(sworld, pair.b)
    ledger = _ok(api.get(f"/v1/pacts/{pair.pact_id}/forfeits", headers=a))
    assert len(ledger) == 2
    assert all("amount_minor" not in e and "currency" not in e for e in ledger)
    owed_by_a = next(e for e in ledger if e["user_id"] == str(pair.a))
    path = f"/v1/pacts/{pair.pact_id}/forfeits/{owed_by_a['id']}/settle"

    refused = api.post(path, headers=a)
    assert (refused.status_code, refused.json()) == (409, {"detail": "not_creditor"})
    settled = _ok(api.post(path, headers=b))
    assert settled["settled_by"] == str(pair.b)
    again = api.post(path, headers=b)
    assert (again.status_code, again.json()) == (409, {"detail": "already_settled"})
    unknown = api.post(
        f"/v1/pacts/{pair.pact_id}/forfeits/00000000-0000-0000-0000-000000000000/settle",
        headers=b,
    )
    assert (unknown.status_code, unknown.json()) == (404, NOT_FOUND_BODY)
