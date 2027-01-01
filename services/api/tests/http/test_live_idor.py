"""The frame IDOR matrix of ``/v1/live`` (W14e, wp4-live-channel; AC-X7 for frames, T5).

For every caller who may not see a pact or a session, ``subscribe`` answers a frame byte-identical
to the one for a random id, and after the victims' session command commits the caller receives no
frame while the victims do. The callers: a member of another pact, a signed-in user in no pact,
the victims' own member asking for another pact, the partner asking for a session of a week that
has not locked, and both people after a block and after a leave. In the outsider rows the
victims' start runs over HTTP. In the others the frame such a command publishes is put on the bus
directly: after a block or a leave the pact's sessions can no longer start, and a session of an
unlocked week cannot start either, so this is the frame a replica that had not yet seen the change
would send. Either way a ``resync`` marker behind it proves the fan-out pass ran before "nothing
arrived" is read, and the victim's socket, where the row has one, receives the frame.
Synthetic users only.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from starlette.testclient import WebSocketTestSession

from cotraining.app.live.signals import LIVE_CHANNEL, encode, session_state
from cotraining.http import create_app
from cotraining.http.live import PATH
from tests.app.checkin_support import first_session
from tests.app.live_support import Cast, LiveWorld, cast_of
from tests.app.planning_support import SECOND, planned
from tests.http.conftest import container_for

NOT_FOUND_TEXT = '{"type":"error","code":"not_found"}'


@pytest.fixture
def lworld() -> LiveWorld:
    return LiveWorld()


@pytest.fixture
def cast(lworld: LiveWorld) -> Cast:
    return asyncio.run(cast_of(lworld))


@pytest.fixture
def api(lworld: LiveWorld) -> Iterator[TestClient]:
    container = container_for(lworld)
    with TestClient(create_app(lambda: container)) as test_client:
        yield test_client


def _open(api: TestClient, world: LiveWorld, user: uuid.UUID) -> WebSocketTestSession:
    ws = api.websocket_connect(PATH).__enter__()
    ws.send_json({"type": "auth", "token": world.token(user)})
    assert ws.receive_json() == {"type": "ready"}
    return ws


def _refusal(ws: WebSocketTestSession, key: str, value: str) -> str | None:
    """The raw text answering a subscribe, or ``None`` when it holds (FIFO ping)."""
    ws.send_json({"type": "subscribe", key: value})
    ws.send_json({"type": "ping"})
    first = ws.receive_text()
    if first == '{"type":"pong"}':
        return None
    assert ws.receive_text() == '{"type":"pong"}'
    return first


def _assert_refused_like_a_random_id(ws: WebSocketTestSession, key: str, value: str) -> None:
    random_answer = _refusal(ws, key, str(uuid.uuid4()))
    assert random_answer == NOT_FOUND_TEXT
    assert _refusal(ws, key, value) == random_answer  # byte for byte


def _quiet(ws: WebSocketTestSession) -> None:
    ws.send_json({"type": "ping"})
    assert ws.receive_text() == '{"type":"pong"}'


def _receives_nothing(
    world: LiveWorld, session_id: uuid.UUID, pact_id: uuid.UUID, *sockets: WebSocketTestSession
) -> None:
    """The session's frame is published, then a gap marker: each socket sees only ``resync``."""
    world.bus.publish(LIVE_CHANNEL, encode(session_state(session_id, pact_id, "live")))
    world.source.drop()  # a marker behind the frame: the worker has handled it
    for ws in sockets:
        assert ws.receive_json() == {"type": "resync"}
        _quiet(ws)


def _close(*sockets: WebSocketTestSession) -> None:
    for ws in sockets:
        ws.__exit__(None, None, None)


def _victim(api: TestClient, world: LiveWorld, cast: Cast) -> tuple[WebSocketTestSession, Any]:
    pair = cast.pair
    session = first_session(world, pair.a)
    ws = _open(api, world, pair.b)
    assert _refusal(ws, "pact_id", str(pair.pact_id)) is None
    assert _refusal(ws, "session_id", str(session.id)) is None
    return ws, session


def _start(api: TestClient, world: LiveWorld, cast: Cast, session: Any) -> None:
    world.at(session.slot_start_at)
    token = world.token(cast.pair.a)
    response = api.post(
        f"/v1/sessions/{session.id}/start", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200, response.text


@pytest.mark.parametrize("caller", ["other-pact-member", "no-pact"])
def test_an_outsider_is_refused_and_receives_nothing(
    api: TestClient, lworld: LiveWorld, cast: Cast, caller: str
) -> None:
    pair = cast.pair
    user = cast.other.a if caller == "other-pact-member" else cast.loner
    victim, session = _victim(api, lworld, cast)
    attacker = _open(api, lworld, user)
    try:
        _assert_refused_like_a_random_id(attacker, "pact_id", str(pair.pact_id))
        _assert_refused_like_a_random_id(attacker, "session_id", str(session.id))
        if caller == "other-pact-member":  # following their own pact does not open the victims'
            assert _refusal(attacker, "pact_id", str(cast.other.pact_id)) is None
        _start(api, lworld, cast, session)
        frame = victim.receive_json()  # the victim got it: the fan-out pass has run
        assert frame["session_id"] == str(session.id)
        _quiet(attacker)
    finally:
        _close(attacker, victim)


def test_a_member_is_refused_another_pact(api: TestClient, lworld: LiveWorld, cast: Cast) -> None:
    other = cast.other
    ws = _open(api, lworld, cast.pair.a)
    victim = _open(api, lworld, other.a)
    try:
        _assert_refused_like_a_random_id(ws, "pact_id", str(other.pact_id))
        assert _refusal(victim, "pact_id", str(other.pact_id)) is None
        _receives_nothing_but_the_victim_does(lworld, other.pact_id, victim, ws)
    finally:
        _close(ws, victim)


def _receives_nothing_but_the_victim_does(
    world: LiveWorld, pact_id: uuid.UUID, victim: WebSocketTestSession, ws: WebSocketTestSession
) -> None:
    """A frame of ``pact_id`` reaches the victim and, behind the gap marker, nothing else."""
    session_id = uuid.uuid4()
    world.bus.publish(LIVE_CHANNEL, encode(session_state(session_id, pact_id, "live")))
    world.source.drop()
    assert victim.receive_json()["session_id"] == str(session_id)
    assert victim.receive_json() == {"type": "resync"}
    assert ws.receive_json() == {"type": "resync"}
    _quiet(ws)


def test_the_partner_is_refused_a_session_of_an_unlocked_week(
    api: TestClient, lworld: LiveWorld, cast: Cast
) -> None:
    pair = cast.pair
    asyncio.run(planned(lworld, pair, SECOND))
    unlocked = lworld.sessions_of(pair.a, SECOND)[0]
    owner = _open(api, lworld, pair.a)
    partner = _open(api, lworld, pair.b)
    try:
        assert _refusal(owner, "session_id", str(unlocked.id)) is None  # their own: always
        _assert_refused_like_a_random_id(partner, "session_id", str(unlocked.id))
        # The owner's frame for that session reaches the owner only.
        lworld.bus.publish(LIVE_CHANNEL, encode(session_state(unlocked.id, pair.pact_id, "live")))
        lworld.source.drop()
        assert owner.receive_json()["session_id"] == str(unlocked.id)
        assert owner.receive_json() == {"type": "resync"}
        assert partner.receive_json() == {"type": "resync"}
        _quiet(partner)
    finally:
        _close(owner, partner)


@pytest.mark.parametrize("who", ["blocker", "blocked"])
def test_after_a_block_neither_person_may_follow(
    api: TestClient, lworld: LiveWorld, cast: Cast, who: str
) -> None:
    pair = cast.pair
    session = first_session(lworld, pair.a)
    asyncio.run(lworld.pacts.block(pair.a, pair.pact_id))
    ws = _open(api, lworld, pair.a if who == "blocker" else pair.b)
    try:
        _assert_refused_like_a_random_id(ws, "pact_id", str(pair.pact_id))
        _assert_refused_like_a_random_id(ws, "session_id", str(session.id))
        _receives_nothing(lworld, session.id, pair.pact_id, ws)
    finally:
        _close(ws)


def test_after_a_leave_the_leaver_may_not_follow(
    api: TestClient, lworld: LiveWorld, cast: Cast
) -> None:
    pair = cast.pair
    session = first_session(lworld, pair.a)
    asyncio.run(lworld.pacts.leave(pair.b, pair.pact_id))
    ws = _open(api, lworld, pair.b)
    try:
        _assert_refused_like_a_random_id(ws, "pact_id", str(pair.pact_id))
        _assert_refused_like_a_random_id(ws, "session_id", str(session.id))
        _receives_nothing(lworld, session.id, pair.pact_id, ws)
    finally:
        _close(ws)


def test_a_follow_dropped_by_a_block_receives_no_later_frame(
    api: TestClient, lworld: LiveWorld, cast: Cast
) -> None:
    """The blocked person's socket stays open; its follows end, so no frame of the pact follows."""
    pair = cast.pair
    session = first_session(lworld, pair.a)
    blocked = _open(api, lworld, pair.b)
    try:
        assert _refusal(blocked, "pact_id", str(pair.pact_id)) is None
        assert _refusal(blocked, "session_id", str(session.id)) is None
        asyncio.run(lworld.pacts.block(pair.a, pair.pact_id))
        dropped = {blocked.receive_json()["topic"], blocked.receive_json()["topic"]}
        assert dropped == {f"pact:{pair.pact_id}", f"session:{session.id}"}
        # A frame published for that pact now (a replica that had not yet seen the block would
        # still send one) reaches nobody on this socket.
        lworld.bus.publish(LIVE_CHANNEL, encode(session_state(session.id, pair.pact_id, "live")))
        lworld.source.drop()  # a marker behind the frame
        assert blocked.receive_json() == {"type": "resync"}
        _quiet(blocked)
    finally:
        _close(blocked)
