"""The pact and invite routes on the fakes (AC-2.1 to AC-2.5): statuses, bodies and the schema."""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from cotraining.http import create_app
from cotraining.settings import DEFAULTS
from tests.app.pact_support import PactWorld
from tests.http.conftest import bearer, container_for, sign_up

FORFEIT = "forfeit-synthetic: buy the coffee"
PAUSE_PATHS = ("/v1/pacts/{pact_id}/pause", "/v1/pacts/{pact_id}/pause/respond")
REASON_WORDS = ("reason", "note", "message", "comment")
# The partner receive-consent text the signer read (W15a, AC-2.3, T8): the app's version token.
SIGN_CONSENT = {"consent_version": "w5-1", "consent_locale": "da"}

type Headers = dict[str, str]


@pytest.fixture
def pworld() -> PactWorld:
    return PactWorld()


@pytest.fixture
def api(pworld: PactWorld) -> Iterator[TestClient]:
    container = container_for(pworld)
    with TestClient(create_app(lambda: container)) as test_client:
        yield test_client


def _user(api: TestClient, world: PactWorld, name: str) -> Headers:
    headers = bearer(sign_up(api, world, f"sub-synthetic-{name}"))
    response = api.patch("/v1/me", headers=headers, json={"display_name": f"user-synthetic-{name}"})
    assert response.status_code == 200, response.text
    return headers


def _later(world: PactWorld, delta: timedelta, *users: Headers) -> list[Headers]:
    """Move the clock by ``delta``; return a fresh access token for each of ``users``."""
    ids = [world.access.verify(h["Authorization"].removeprefix("Bearer ")) for h in users]
    world.clock.advance(delta)
    return [{"Authorization": f"Bearer {world.access.issue(i)}"} for i in ids]


def _ok(response: Any, code: int = 200) -> Any:
    assert response.status_code == code, response.text
    return response.json()


def _create(api: TestClient, headers: Headers, **body: object) -> Any:
    return _ok(api.post("/v1/pacts", headers=headers, json=body), 201)


def _invite(api: TestClient, headers: Headers, pact_id: str) -> str:
    return str(_ok(api.post(f"/v1/pacts/{pact_id}/invites", headers=headers), 201)["code"])


def _joined(api: TestClient, a: Headers, b: Headers, **body: object) -> str:
    pact_id = str(_create(api, a, **body)["id"])
    _ok(api.post(f"/v1/invites/{_invite(api, a, pact_id)}/accept", headers=b))
    return pact_id


def _active(api: TestClient, a: Headers, b: Headers, **body: object) -> str:
    pact_id = _joined(api, a, b, **body)
    _ok(api.post(f"/v1/pacts/{pact_id}/sign", headers=a, json={**SIGN_CONSENT, "weekly_target": 3}))
    _ok(api.post(f"/v1/pacts/{pact_id}/sign", headers=b, json={**SIGN_CONSENT, "weekly_target": 2}))
    return pact_id


def _conflict(response: Any, code: str) -> None:
    assert response.status_code == 409, response.text
    assert response.json() == {"detail": code}


def test_ac_2_1_create_invite_accept_sign_and_read(api: TestClient, pworld: PactWorld) -> None:
    a, b = _user(api, pworld, "a"), _user(api, pworld, "b")
    created = _create(api, a, length_weeks=6, forfeit_text=FORFEIT)
    assert created["status"] == "pending" and created["length_weeks"] == 6
    pact_id = created["id"]
    code = _invite(api, a, pact_id)

    preview = _ok(api.get(f"/v1/invites/{code}"))
    assert preview == {
        "inviter_display_name": "user-synthetic-a",
        "reliability": DEFAULTS.reliability_scale,
        "terms": {"length_weeks": 6, "forfeit_text": FORFEIT},
    }
    joined = _ok(api.post(f"/v1/invites/{code}/accept", headers=b))
    assert joined["id"] == pact_id and len(joined["members"]) == 2

    _conflict(api.post(f"/v1/pacts/{pact_id}/pause", headers=a), "illegal_transition")
    half = _ok(
        api.post(f"/v1/pacts/{pact_id}/sign", headers=a, json={**SIGN_CONSENT, "weekly_target": 3})
    )
    assert half["status"] == "pending"
    full = _ok(
        api.post(f"/v1/pacts/{pact_id}/sign", headers=b, json={**SIGN_CONSENT, "weekly_target": 5})
    )
    assert full["status"] == "active"
    assert full["starts_on"] is not None and full["ends_at"] is not None

    for headers in (a, b):
        seen = _ok(api.get(f"/v1/pacts/{pact_id}", headers=headers))
        assert seen["status"] == "active"
        assert sorted(m["weekly_target"] for m in seen["members"]) == [3, 5]
        listed = _ok(api.get("/v1/pacts", headers=headers))
        assert [p["id"] for p in listed] == [pact_id]


def test_the_creator_alone_cannot_sign(api: TestClient, pworld: PactWorld) -> None:
    a = _user(api, pworld, "a")
    pact_id = _create(api, a)["id"]
    sign = api.post(
        f"/v1/pacts/{pact_id}/sign", headers=a, json={**SIGN_CONSENT, "weekly_target": 3}
    )
    _conflict(sign, "awaiting_partner")


def test_preview_schema_has_exactly_three_fields(api: TestClient) -> None:
    schema = api.app.openapi()  # type: ignore[attr-defined]
    props = schema["components"]["schemas"]["InvitePreviewResponse"]["properties"]
    assert set(props) == {"inviter_display_name", "reliability", "terms"}
    op = schema["paths"]["/v1/invites/{code}"]["get"]
    assert "security" not in op


def test_a_third_person_cannot_accept_after_the_partner(api: TestClient, pworld: PactWorld) -> None:
    a, b, c = _user(api, pworld, "a"), _user(api, pworld, "b"), _user(api, pworld, "c")
    pact_id = _create(api, a)["id"]
    code = _invite(api, a, pact_id)
    _ok(api.post(f"/v1/invites/{code}/accept", headers=b))
    refused = api.post(f"/v1/invites/{code}/accept", headers=c)
    assert (refused.status_code, refused.json()) == (404, {"detail": "not found"})
    assert api.get(f"/v1/invites/{code}").status_code == 404
    assert api.get(f"/v1/pacts/{pact_id}", headers=c).status_code == 404
    _conflict(api.post(f"/v1/pacts/{pact_id}/invites", headers=a), "pact_full")


def test_own_unknown_and_expired_invites_answer_the_same_404(
    api: TestClient, pworld: PactWorld
) -> None:
    a, b = _user(api, pworld, "a"), _user(api, pworld, "b")
    pact_id = _create(api, a)["id"]
    code = _invite(api, a, pact_id)
    own = api.post(f"/v1/invites/{code}/accept", headers=a)
    unknown = api.post("/v1/invites/code-synthetic-unknown/accept", headers=b)
    (b,) = _later(pworld, timedelta(days=DEFAULTS.invite_days), b)
    expired = api.post(f"/v1/invites/{code}/accept", headers=b)
    for response in (own, unknown, expired):
        assert (response.status_code, response.json()) == (404, {"detail": "not found"})
    assert api.get(f"/v1/invites/{code}").status_code == 404


def test_accept_needs_a_token_and_preview_does_not(api: TestClient, pworld: PactWorld) -> None:
    a = _user(api, pworld, "a")
    code = _invite(api, a, _create(api, a)["id"])
    assert api.post(f"/v1/invites/{code}/accept").status_code == 401
    assert api.get(f"/v1/invites/{code}").status_code == 200


def test_preview_is_rate_limited_per_client(api: TestClient, pworld: PactWorld) -> None:
    a = _user(api, pworld, "a")
    code = _invite(api, a, _create(api, a)["id"])
    for _ in range(DEFAULTS.invite_requests_per_client):
        assert api.get(f"/v1/invites/{code}").status_code == 200
    assert api.get(f"/v1/invites/{code}").status_code == 429


def test_create_defaults_and_bounds(api: TestClient, pworld: PactWorld) -> None:
    a = _user(api, pworld, "a")
    assert _create(api, a)["length_weeks"] == DEFAULTS.pact_length_weeks_default
    too_long = "x" * (DEFAULTS.forfeit_text_max_chars + 1)
    for body in (
        {"length_weeks": DEFAULTS.pact_length_weeks_range.min - 1},
        {"length_weeks": DEFAULTS.pact_length_weeks_range.max + 1},
        {"forfeit_text": too_long},
        {"forfeit_text": ""},
        {"reason": "anything"},
    ):
        assert api.post("/v1/pacts", headers=a, json=body).status_code == 422, body


def test_sign_targets_are_bounded_and_may_differ(api: TestClient, pworld: PactWorld) -> None:
    a, b = _user(api, pworld, "a"), _user(api, pworld, "b")
    pact_id = _joined(api, a, b)
    low, high = DEFAULTS.weekly_target_range.min - 1, DEFAULTS.weekly_target_range.max + 1
    for target in (low, high):
        response = api.post(
            f"/v1/pacts/{pact_id}/sign", headers=a, json={**SIGN_CONSENT, "weekly_target": target}
        )
        assert response.status_code == 422, target
    _ok(api.post(f"/v1/pacts/{pact_id}/sign", headers=a, json={**SIGN_CONSENT, "weekly_target": 1}))
    final = _ok(
        api.post(f"/v1/pacts/{pact_id}/sign", headers=b, json={**SIGN_CONSENT, "weekly_target": 6})
    )
    assert sorted(m["weekly_target"] for m in final["members"]) == [1, 6]
    resign = api.post(
        f"/v1/pacts/{pact_id}/sign", headers=a, json={**SIGN_CONSENT, "weekly_target": 2}
    )
    _conflict(resign, "already_signed")


def test_pause_needs_the_partners_consent(api: TestClient, pworld: PactWorld) -> None:
    a, b = _user(api, pworld, "a"), _user(api, pworld, "b")
    pact_id = _active(api, a, b)
    _conflict(api.post(f"/v1/pacts/{pact_id}/pause/respond", headers=b), "no_pause_request")
    _ok(api.post(f"/v1/pacts/{pact_id}/pause", headers=a))
    _conflict(api.post(f"/v1/pacts/{pact_id}/pause/respond", headers=a), "own_pause_request")
    paused = _ok(api.post(f"/v1/pacts/{pact_id}/pause/respond", headers=b))
    assert paused["status"] == "paused" and paused["paused_until"] is not None
    resumed = _ok(api.post(f"/v1/pacts/{pact_id}/pause/resume", headers=b))
    assert resumed["status"] == "active"


def test_no_pause_route_carries_a_reason_field(api: TestClient) -> None:
    schema = api.app.openapi()  # type: ignore[attr-defined]
    found: list[str] = []

    def walk(node: object, seen: frozenset[str]) -> None:
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str):
                name = ref.rsplit("/", 1)[-1]
                if name not in seen:
                    walk(schema["components"]["schemas"][name], seen | {name})
            for key, value in node.get("properties", {}).items():
                if any(word in key.lower() for word in REASON_WORDS):
                    found.append(key)
                walk(value, seen)
            for key, value in node.items():
                if key != "properties":
                    walk(value, seen)
        elif isinstance(node, list):
            for item in node:
                walk(item, seen)

    paths = [p for p in schema["paths"] if p.startswith(PAUSE_PATHS)]
    assert len(paths) == 3  # request, respond, resume
    for path in paths:
        walk(schema["paths"][path], frozenset())
    assert found == []


def test_leave_ends_at_once_and_the_leaver_loses_access(api: TestClient, pworld: PactWorld) -> None:
    a, b = _user(api, pworld, "a"), _user(api, pworld, "b")
    pact_id = _active(api, a, b)
    left = api.post(f"/v1/pacts/{pact_id}/leave", headers=a)
    assert left.status_code == 204 and left.content == b""
    assert api.get(f"/v1/pacts/{pact_id}", headers=a).status_code == 404
    assert _ok(api.get("/v1/pacts", headers=a)) == []
    assert _ok(api.get(f"/v1/pacts/{pact_id}", headers=b))["status"] == "ended"
    _conflict(api.post(f"/v1/pacts/{pact_id}/renew", headers=b), "partner_left")


def test_renew_a_completed_pact_makes_a_new_pending_one(api: TestClient, pworld: PactWorld) -> None:
    a, b = _user(api, pworld, "a"), _user(api, pworld, "b")
    pact_id = _active(api, a, b, length_weeks=1, forfeit_text=FORFEIT)
    _conflict(api.post(f"/v1/pacts/{pact_id}/renew", headers=a), "illegal_transition")
    assert _ok(api.get(f"/v1/pacts/{pact_id}", headers=a))["ends_at"] is not None
    a, b = _later(pworld, timedelta(weeks=3), a, b)
    assert asyncio.run(pworld.pacts.complete_due()) == 1
    renewed = _ok(api.post(f"/v1/pacts/{pact_id}/renew", headers=b), 201)
    assert renewed["status"] == "pending" and renewed["renewed_from"] == pact_id
    assert (renewed["length_weeks"], renewed["forfeit_text"]) == (1, FORFEIT)
    assert len(renewed["members"]) == 2
    _conflict(api.post(f"/v1/pacts/{pact_id}/renew", headers=a), "already_renewed")
    listed = _ok(api.get("/v1/pacts", headers=a))
    assert [p["id"] for p in listed] == [pact_id, renewed["id"]]


def test_block_ends_the_pact_and_the_blocker_loses_access(
    api: TestClient, pworld: PactWorld
) -> None:
    # W10, wp9-report-block-admin (AC-9.1).
    a, b = _user(api, pworld, "a"), _user(api, pworld, "b")
    pact_id = _active(api, a, b)
    blocked = api.post(f"/v1/pacts/{pact_id}/block", headers=a)
    assert blocked.status_code == 204 and blocked.content == b""
    assert api.get(f"/v1/pacts/{pact_id}", headers=a).status_code == 404
    assert _ok(api.get(f"/v1/pacts/{pact_id}", headers=b))["status"] == "ended"
    assert pworld.event_types()[-1] == "user_blocked"
    # A pending pact with no partner has nobody to block.
    alone = str(_create(api, a)["id"])
    _conflict(api.post(f"/v1/pacts/{alone}/block", headers=a), "no_partner")


def test_a_block_ends_every_shared_pact_and_renew_answers_partner_left(
    api: TestClient, pworld: PactWorld
) -> None:
    # W10 decisions 17 and 18 (rework round 2, review F-M3 and F-M4).
    a, b = _user(api, pworld, "a"), _user(api, pworld, "b")
    done = _active(api, a, b, length_weeks=1)
    a, b = _later(pworld, timedelta(weeks=3), a, b)
    assert asyncio.run(pworld.pacts.complete_due()) == 1
    route, other = _active(api, a, b), _active(api, a, b)
    blocked = api.post(f"/v1/pacts/{route}/block", headers=a)
    assert blocked.status_code == 204, blocked.text
    assert _ok(api.get(f"/v1/pacts/{other}", headers=b))["status"] == "ended"
    assert api.get(f"/v1/pacts/{other}", headers=a).status_code == 404
    assert _ok(api.get(f"/v1/pacts/{done}", headers=b))["status"] == "completed"
    _conflict(api.post(f"/v1/pacts/{done}/renew", headers=b), "partner_left")
    _conflict(api.post(f"/v1/pacts/{done}/renew", headers=a), "partner_left")


@pytest.mark.parametrize(
    "consent",
    [
        {},
        {"consent_version": "w5-1"},
        {"consent_locale": "da"},
        {"consent_version": "W5 1", "consent_locale": "da"},
        {"consent_version": "w5-1", "consent_locale": "sv"},
    ],
    ids=["none", "version-only", "locale-only", "bad-token", "unknown-locale"],
)
def test_a_signature_without_its_receive_consent_version_is_422(
    api: TestClient, pworld: PactWorld, consent: dict[str, str]
) -> None:
    # W15a decision 4 (T8): the signature records the text version, so the route requires it.
    a, b = _user(api, pworld, "a"), _user(api, pworld, "b")
    pact_id = _joined(api, a, b)
    events = len(pworld.events)
    response = api.post(
        f"/v1/pacts/{pact_id}/sign", headers=a, json={"weekly_target": 3, **consent}
    )
    assert response.status_code == 422
    assert len(pworld.events) == events


def test_the_signature_route_records_the_receive_consent_version(
    api: TestClient, pworld: PactWorld
) -> None:
    a, b = _user(api, pworld, "a"), _user(api, pworld, "b")
    pact_id = _joined(api, a, b)
    _ok(api.post(f"/v1/pacts/{pact_id}/sign", headers=a, json={**SIGN_CONSENT, "weekly_target": 3}))
    payload = dict(pworld.events[-1].payload)
    assert pworld.events[-1].type == "pact_signed"
    assert (payload["consent_version"], payload["consent_locale"]) == ("w5-1", "da")
