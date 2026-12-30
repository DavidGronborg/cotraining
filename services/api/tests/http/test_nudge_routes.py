"""The nudge and call-out routes on the fakes (W12a, wp7-triggers-nudges; AC-7.4, AC-X7).

201 with the record (no text), 409 with the stable code at each limit, 404 with the shared body
for a non-member before anything is written, and no body field read: a custom text sent along is
ignored and stored nowhere (presets only). Synthetic names only.
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from cotraining.http import create_app
from tests.app.checkin_support import first_session, locked_week
from tests.app.notify_support import NotifyWorld
from tests.app.planning_support import Pair
from tests.http.conftest import container_for
from tests.http.test_pact_membership import NOT_FOUND_BODY

type Headers = dict[str, str]
CUSTOM = "text-synthetic: get moving"


@pytest.fixture
def nworld() -> NotifyWorld:
    return NotifyWorld()


@pytest.fixture
def api(nworld: NotifyWorld) -> Iterator[TestClient]:
    container = container_for(nworld)
    with TestClient(create_app(lambda: container)) as test_client:
        yield test_client


@pytest.fixture
def pair(nworld: NotifyWorld) -> Pair:
    pair = asyncio.run(nworld.pair())
    asyncio.run(locked_week(nworld, pair))
    return pair


def _headers(world: NotifyWorld, user: object) -> Headers:
    return {"Authorization": f"Bearer {world.access.issue(user)}"}  # type: ignore[arg-type]


def _nudge(api: TestClient, world: NotifyWorld, pair: Pair, user: object) -> Any:
    return api.post(
        f"/v1/pacts/{pair.pact_id}/nudges", headers=_headers(world, user), json={"text": CUSTOM}
    )


def test_a_nudge_answers_201_with_the_record_and_no_text(
    api: TestClient, nworld: NotifyWorld, pair: Pair
) -> None:
    response = _nudge(api, nworld, pair, pair.a)
    assert response.status_code == 201, response.text
    body = response.json()
    assert set(body) == {"id", "kind", "recipient_id", "session_id", "sent_at"}
    assert (body["kind"], body["recipient_id"], body["session_id"]) == ("nudge", str(pair.b), None)
    assert CUSTOM not in str(nworld.nudge_store.rows)
    assert all(CUSTOM not in r.message.payload["body"] for r in nworld.outbox.rows)


def test_the_fourth_nudge_of_a_day_is_409_nudge_limit_reached(
    api: TestClient, nworld: NotifyWorld, pair: Pair
) -> None:
    for _ in range(nworld.settings.nudges_per_day):
        assert _nudge(api, nworld, pair, pair.a).status_code == 201
    events = len(nworld.events)
    response = _nudge(api, nworld, pair, pair.a)
    assert response.status_code == 409
    assert response.json() == {"detail": "nudge_limit_reached"}
    assert len(nworld.events) == events


def test_a_non_member_nudge_is_the_shared_404(
    api: TestClient, nworld: NotifyWorld, pair: Pair
) -> None:
    stranger = asyncio.run(nworld.user("c"))
    response = _nudge(api, nworld, pair, stranger)
    assert response.status_code == 404
    assert response.json() == NOT_FOUND_BODY
    assert nworld.nudge_store.rows == []


def test_a_call_out_answers_201_then_409_and_refuses_early(
    api: TestClient, nworld: NotifyWorld, pair: Pair
) -> None:
    session = first_session(nworld, pair.b)
    path = f"/v1/sessions/{session.id}/call-out"
    overdue = timedelta(minutes=nworld.settings.callout_after_minutes)

    nworld.at(session.slot_start_at + overdue - timedelta(seconds=1))
    early = api.post(path, headers=_headers(nworld, pair.a))
    assert (early.status_code, early.json()) == (409, {"detail": "call_out_not_unlocked"})

    nworld.at(session.slot_start_at + overdue)
    sent = api.post(path, headers=_headers(nworld, pair.a), json={"text": CUSTOM})
    assert sent.status_code == 201, sent.text
    assert sent.json()["kind"] == "call_out"
    assert sent.json()["session_id"] == str(session.id)

    again = api.post(path, headers=_headers(nworld, pair.a))
    assert (again.status_code, again.json()) == (409, {"detail": "call_out_already_sent"})

    own = api.post(path, headers=_headers(nworld, pair.b))
    assert (own.status_code, own.json()) == (409, {"detail": "not_a_partner"})


def test_a_member_calling_out_their_own_session_is_409_not_a_partner(
    api: TestClient, nworld: NotifyWorld, pair: Pair
) -> None:
    session = first_session(nworld, pair.b)
    nworld.at(session.slot_start_at + timedelta(hours=2))
    response = api.post(f"/v1/sessions/{session.id}/call-out", headers=_headers(nworld, pair.b))
    assert (response.status_code, response.json()) == (409, {"detail": "not_a_partner"})


def test_a_non_member_call_out_is_the_shared_404(
    api: TestClient, nworld: NotifyWorld, pair: Pair
) -> None:
    session = first_session(nworld, pair.b)
    stranger = asyncio.run(nworld.user("c"))
    nworld.at(session.slot_start_at + timedelta(hours=2))
    response = api.post(f"/v1/sessions/{session.id}/call-out", headers=_headers(nworld, stranger))
    assert (response.status_code, response.json()) == (404, NOT_FOUND_BODY)
    assert nworld.nudge_store.rows == []


def test_the_routes_need_a_token(api: TestClient, pair: Pair) -> None:
    assert api.post(f"/v1/pacts/{pair.pact_id}/nudges").status_code == 401
