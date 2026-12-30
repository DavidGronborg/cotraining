"""``POST /v1/reports`` on the fakes (AC-9.1; W10 wp9-report-block-admin): 202, 404, 422."""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from cotraining.http import create_app
from tests.app.checkin_support import first_session, locked_week, submitted
from tests.app.planning_support import Pair
from tests.app.trust_support import TrustWorld
from tests.http.conftest import container_for

NOT_FOUND_BODY = {"detail": "not found"}


@pytest.fixture
def tworld() -> TrustWorld:
    return TrustWorld()


@pytest.fixture
def api(tworld: TrustWorld) -> Iterator[TestClient]:
    container = container_for(tworld)
    with TestClient(create_app(lambda: container)) as test_client:
        yield test_client


def _pair(world: TrustWorld) -> Pair:
    async def build() -> Pair:
        pair = await world.pair()
        await locked_week(world, pair)
        return pair

    return asyncio.run(build())


def _as(world: TrustWorld, user: uuid.UUID) -> dict[str, str]:
    return {"Authorization": f"Bearer {world.access.issue(user)}"}


def test_a_profile_report_answers_202_and_lands_in_the_queue(
    api: TestClient, tworld: TrustWorld
) -> None:
    pair = _pair(tworld)
    response = api.post(
        "/v1/reports",
        headers=_as(tworld, pair.a),
        json={"target_kind": "profile", "target_id": str(pair.b), "reason": "harassment"},
    )
    assert response.status_code == 202, response.text
    body = response.json()
    assert set(body) == {"id"}
    queue = asyncio.run(tworld.admin.queue())
    assert [str(v.id) for v in queue] == [body["id"]]


def test_block_then_report_round_trip(api: TestClient, tworld: TrustWorld) -> None:
    # Review F-M2: the block answers 204, and the blocker's report on the blocked partner still
    # answers 202 and lands in the queue under the pact the block ended.
    pair = _pair(tworld)
    blocked = api.post(f"/v1/pacts/{pair.pact_id}/block", headers=_as(tworld, pair.a))
    assert blocked.status_code == 204, blocked.text
    response = api.post(
        "/v1/reports",
        headers=_as(tworld, pair.a),
        json={"target_kind": "profile", "target_id": str(pair.b), "reason": "unsafe"},
    )
    assert response.status_code == 202, response.text
    (view,) = asyncio.run(tworld.admin.queue())
    assert (str(view.id), view.pact_id) == (response.json()["id"], pair.pact_id)


def test_the_blocked_person_reports_the_blocker_round_trip(
    api: TestClient, tworld: TrustWorld
) -> None:
    # W11b decision 1 (review RT1, RT2): after pair.a blocks, pair.b's report on pair.a's profile
    # answers 202 and lands in the queue under the pact the block ended.
    pair = _pair(tworld)
    blocked = api.post(f"/v1/pacts/{pair.pact_id}/block", headers=_as(tworld, pair.a))
    assert blocked.status_code == 204, blocked.text
    response = api.post(
        "/v1/reports",
        headers=_as(tworld, pair.b),
        json={"target_kind": "profile", "target_id": str(pair.a), "reason": "unsafe"},
    )
    assert response.status_code == 202, response.text
    assert set(response.json()) == {"id"}
    (view,) = asyncio.run(tworld.admin.queue())
    assert (str(view.id), view.pact_id) == (response.json()["id"], pair.pact_id)


def test_after_a_block_an_unrelated_target_answers_the_shared_404(
    api: TestClient, tworld: TrustWorld
) -> None:
    pair = _pair(tworld)
    stranger = asyncio.run(tworld.user("z"))
    blocked = api.post(f"/v1/pacts/{pair.pact_id}/block", headers=_as(tworld, pair.a))
    assert blocked.status_code == 204, blocked.text
    for reporter, target in ((pair.b, stranger), (pair.b, uuid.uuid4()), (stranger, pair.a)):
        response = api.post(
            "/v1/reports",
            headers=_as(tworld, reporter),
            json={"target_kind": "profile", "target_id": str(target), "reason": "other"},
        )
        assert response.status_code == 404, response.text
        assert response.json() == NOT_FOUND_BODY
    assert tworld.trust_store.tables.reports == {}


def test_block_then_report_a_session_round_trip(api: TestClient, tworld: TrustWorld) -> None:
    # W10 decision 19 (review F-m19): the blocker reports the blocked partner's checked-in
    # session from the pact the block ended; 202, under that pact.
    pair = _pair(tworld)
    session = asyncio.run(submitted(tworld, pair.b, first_session(tworld, pair.b)))
    blocked = api.post(f"/v1/pacts/{pair.pact_id}/block", headers=_as(tworld, pair.a))
    assert blocked.status_code == 204, blocked.text
    response = api.post(
        "/v1/reports",
        headers=_as(tworld, pair.a),
        json={"target_kind": "session", "target_id": str(session.id), "reason": "unsafe"},
    )
    assert response.status_code == 202, response.text
    (view,) = asyncio.run(tworld.admin.queue())
    assert (str(view.id), view.target_id, view.pact_id) == (
        response.json()["id"],
        session.id,
        pair.pact_id,
    )


def test_a_session_report_on_the_partners_check_in(api: TestClient, tworld: TrustWorld) -> None:
    pair = _pair(tworld)
    session = asyncio.run(submitted(tworld, pair.b, first_session(tworld, pair.b)))
    response = api.post(
        "/v1/reports",
        headers=_as(tworld, pair.a),
        json={"target_kind": "session", "target_id": str(session.id), "reason": "unsafe"},
    )
    assert response.status_code == 202, response.text


def test_an_unreachable_target_answers_the_shared_404(api: TestClient, tworld: TrustWorld) -> None:
    pair = _pair(tworld)
    for kind, target in (("profile", pair.a), ("profile", uuid.uuid4()), ("session", uuid.uuid4())):
        response = api.post(
            "/v1/reports",
            headers=_as(tworld, pair.a),
            json={"target_kind": kind, "target_id": str(target), "reason": "other"},
        )
        assert response.status_code == 404, (kind, response.text)
        assert response.json() == NOT_FOUND_BODY
    assert tworld.trust_store.tables.reports == {}


@pytest.mark.parametrize(
    "body",
    [
        {"target_kind": "snap", "reason": "other"},  # no snap target before the WP4 gate (D6)
        {"target_kind": "chat_message", "reason": "other"},
        {"target_kind": "profile", "reason": "rude"},  # not a reason code
        {"target_kind": "profile", "reason": "other", "text": "free text is never stored"},
    ],
)
def test_unknown_codes_and_free_text_answer_422(
    api: TestClient, tworld: TrustWorld, body: dict[str, str]
) -> None:
    pair = _pair(tworld)
    response = api.post(
        "/v1/reports", headers=_as(tworld, pair.a), json={**body, "target_id": str(pair.b)}
    )
    assert response.status_code == 422, response.text
    assert tworld.trust_store.tables.reports == {}


def test_the_request_schema_has_no_free_text_field(api: TestClient) -> None:
    schema = api.app.openapi()  # type: ignore[attr-defined]
    fields = schema["components"]["schemas"]["ReportCreate"]["properties"]
    assert set(fields) == {"target_kind", "target_id", "reason"}
