"""The pair chat routes on the fakes (W12a, wp4b-pair-chat-api; AC-4.14, AC-X7): 200, 201, 404,
409, 422."""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Iterator
from dataclasses import replace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from cotraining.http import create_app
from tests.app.chat_support import ChatPair, ChatWorld
from tests.http.conftest import container_for

NOT_FOUND_BODY = {"detail": "not found"}


@pytest.fixture
def cworld() -> ChatWorld:
    return ChatWorld()


@pytest.fixture
def api(cworld: ChatWorld) -> Iterator[TestClient]:
    container = container_for(cworld)
    with TestClient(create_app(lambda: container)) as test_client:
        yield test_client


def _pair(world: ChatWorld) -> ChatPair:
    return asyncio.run(world.pair())


def _as(world: ChatWorld, user: uuid.UUID) -> dict[str, str]:
    return {"Authorization": f"Bearer {world.access.issue(user)}"}


def _send(api: TestClient, world: ChatWorld, user: uuid.UUID, pact_id: uuid.UUID, text: str) -> Any:
    return api.post(
        f"/v1/pacts/{pact_id}/timeline/messages", headers=_as(world, user), json={"text": text}
    )


def test_a_message_answers_201_and_is_listed(api: TestClient, cworld: ChatWorld) -> None:
    pair = _pair(cworld)
    sent = _send(api, cworld, pair.a, pair.pact_id, " hello-synthetic ")
    assert sent.status_code == 201, sent.text
    body = sent.json()
    assert body["kind"] == "message" and body["body"] == "hello-synthetic"
    assert body["actor_id"] == str(pair.a)
    assert body["ref_id"] is None and body["reaction"] is None
    listed = api.get(f"/v1/pacts/{pair.pact_id}/timeline", headers=_as(cworld, pair.b))
    assert listed.status_code == 200
    page = listed.json()
    assert [i["id"] for i in page["items"]] == [body["id"]]
    assert page["older"] is None and isinstance(page["newer"], str)


@pytest.mark.parametrize(
    "payload",
    [
        {"text": ""},
        {"text": "   "},
        {"text": "x" * 501},
        {"text": "nul\x00inside"},
        {"text": "ok", "extra": "field"},
        {},
    ],
)
def test_a_bad_message_answers_422(
    api: TestClient, cworld: ChatWorld, payload: dict[str, str]
) -> None:
    pair = _pair(cworld)
    events = len(cworld.events)
    response = api.post(
        f"/v1/pacts/{pair.pact_id}/timeline/messages", headers=_as(cworld, pair.a), json=payload
    )
    assert response.status_code == 422
    assert len(cworld.events) == events


def test_the_list_pages_with_cursors(api: TestClient, cworld: ChatWorld) -> None:
    pair = _pair(cworld)
    ids = [_send(api, cworld, pair.a, pair.pact_id, f"m{i}").json()["id"] for i in range(5)]
    url = f"/v1/pacts/{pair.pact_id}/timeline"
    headers = _as(cworld, pair.a)
    newest = api.get(url, headers=headers, params={"limit": 2}).json()
    assert [i["id"] for i in newest["items"]] == ids[3:]
    back = api.get(url, headers=headers, params={"limit": 2, "before": newest["older"]}).json()
    assert [i["id"] for i in back["items"]] == ids[1:3]
    later = _send(api, cworld, pair.b, pair.pact_id, "later").json()
    polled = api.get(url, headers=headers, params={"after": newest["newer"]}).json()
    assert [i["id"] for i in polled["items"]] == [later["id"]]


@pytest.mark.parametrize(
    "params", [{"before": "garbage"}, {"after": "djE6LTE"}, {"before": "djE6MQ", "after": "djE6MQ"}]
)
def test_a_bad_cursor_answers_422(
    api: TestClient, cworld: ChatWorld, params: dict[str, str]
) -> None:
    pair = _pair(cworld)
    response = api.get(
        f"/v1/pacts/{pair.pact_id}/timeline", headers=_as(cworld, pair.a), params=params
    )
    assert response.status_code == 422
    assert response.json() == {"detail": "invalid_cursor"}


def test_an_ended_pact_answers_409_chat_closed(api: TestClient, cworld: ChatWorld) -> None:
    pair = _pair(cworld)
    message = _send(api, cworld, pair.a, pair.pact_id, "history").json()["id"]
    row = cworld.pact_store.tables.pacts[pair.pact_id]
    cworld.pact_store.tables.pacts[pair.pact_id] = replace(row, status="ended")
    sent = _send(api, cworld, pair.a, pair.pact_id, "late")
    assert sent.status_code == 409 and sent.json() == {"detail": "chat_closed"}
    reacted = api.post(
        f"/v1/timeline/{message}/reactions", headers=_as(cworld, pair.b), json={"reaction": "clap"}
    )
    assert reacted.status_code == 409 and reacted.json() == {"detail": "chat_closed"}
    listed = api.get(f"/v1/pacts/{pair.pact_id}/timeline", headers=_as(cworld, pair.b))
    assert listed.status_code == 200


@pytest.mark.parametrize("blocker", ["a", "b"])
def test_a_block_answers_404_on_every_chat_route(
    api: TestClient, cworld: ChatWorld, blocker: str
) -> None:
    pair = _pair(cworld)
    message = _send(api, cworld, pair.a, pair.pact_id, "before").json()["id"]
    by, other = (pair.a, pair.b) if blocker == "a" else (pair.b, pair.a)
    asyncio.run(cworld.pacts.block(by, pair.pact_id))
    for user in (by, other):
        headers = _as(cworld, user)
        for response in (
            api.get(f"/v1/pacts/{pair.pact_id}/timeline", headers=headers),
            api.post(
                f"/v1/pacts/{pair.pact_id}/timeline/messages",
                headers=headers,
                json={"text": "after"},
            ),
            api.post(
                f"/v1/timeline/{message}/reactions", headers=headers, json={"reaction": "heart"}
            ),
        ):
            assert response.status_code == 404, response.text
            assert response.json() == NOT_FOUND_BODY


def test_a_reaction_answers_201_then_200_with_one_event(api: TestClient, cworld: ChatWorld) -> None:
    pair = _pair(cworld)
    message = _send(api, cworld, pair.a, pair.pact_id, "nice run").json()["id"]
    url = f"/v1/timeline/{message}/reactions"
    events = len(cworld.events)
    first = api.post(url, headers=_as(cworld, pair.b), json={"reaction": "strong"})
    assert first.status_code == 201, first.text
    assert first.json()["ref_id"] == message and first.json()["reaction"] == "strong"
    again = api.post(url, headers=_as(cworld, pair.b), json={"reaction": "strong"})
    assert again.status_code == 200
    assert again.json()["id"] == first.json()["id"]
    assert len(cworld.events) == events + 1


@pytest.mark.parametrize("payload", [{"reaction": "fire"}, {"reaction": "heart", "text": "x"}, {}])
def test_a_bad_reaction_answers_422(
    api: TestClient, cworld: ChatWorld, payload: dict[str, str]
) -> None:
    pair = _pair(cworld)
    message = _send(api, cworld, pair.a, pair.pact_id, "nice run").json()["id"]
    response = api.post(
        f"/v1/timeline/{message}/reactions", headers=_as(cworld, pair.b), json=payload
    )
    assert response.status_code == 422


def test_reacting_to_a_reaction_or_an_unknown_item_answers_404(
    api: TestClient, cworld: ChatWorld
) -> None:
    pair = _pair(cworld)
    message = _send(api, cworld, pair.a, pair.pact_id, "nice run").json()["id"]
    reaction = api.post(
        f"/v1/timeline/{message}/reactions", headers=_as(cworld, pair.b), json={"reaction": "clap"}
    ).json()["id"]
    for target in (reaction, str(uuid.uuid4())):
        response = api.post(
            f"/v1/timeline/{target}/reactions",
            headers=_as(cworld, pair.a),
            json={"reaction": "clap"},
        )
        assert response.status_code == 404 and response.json() == NOT_FOUND_BODY


def test_the_routes_need_a_token(api: TestClient, cworld: ChatWorld) -> None:
    pair = _pair(cworld)
    assert api.get(f"/v1/pacts/{pair.pact_id}/timeline").status_code == 401
    assert (
        api.post(f"/v1/timeline/{uuid.uuid4()}/reactions", json={"reaction": "clap"}).status_code
        == 401
    )
