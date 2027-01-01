"""The live hub and protocol on the fakes (W14e, wp4-live-channel; ARCHITECTURE 4, T5, T11, T23).

Every case drives ``LiveConnection`` over a ``FakeSocket`` on the test's loop, against a
``LiveWorld`` whose commands publish to the hub through the fake ``NOTIFY`` bus on commit only.
"Nothing arrives" is proven by FIFO: ``ping`` is answered ``pong`` with no frame before it.
"""

from __future__ import annotations

import asyncio
import dataclasses
import uuid
from collections.abc import Callable
from datetime import timedelta
from typing import Literal

import pytest

from cotraining.app.live.hub import (
    CLOSE_AUTH,
    CLOSE_EVICTED,
    CLOSE_IDLE,
    CLOSE_POLICY,
    CLOSE_TOO_BIG,
    CLOSE_UNAVAILABLE,
)
from cotraining.app.live.signals import LIVE_CHANNEL, pact_topic, session_topic
from cotraining.app.planning.model import PlanningConflict
from tests.app.checkin_support import first_session
from tests.app.live_support import (
    FAST,
    SHORT,
    WAIT_SECONDS,
    Cast,
    LiveWorld,
    cast_of,
    connect,
    start_first,
    subscribe,
)

NOT_FOUND = {"type": "error", "code": "not_found"}


@pytest.fixture
def world() -> LiveWorld:
    return LiveWorld()


@pytest.fixture
async def cast(world: LiveWorld) -> Cast:
    return await cast_of(world)


def _state(session_id: uuid.UUID, pact_id: uuid.UUID, status: str) -> dict[str, object]:
    return {
        "type": "session.state",
        "session_id": str(session_id),
        "pact_id": str(pact_id),
        "status": status,
    }


# --- access ------------------------------------------------------------------------------------


async def test_access_follows_membership_and_blocks(world: LiveWorld, cast: Cast) -> None:
    rules, pair = world.access_rules, cast.pair
    session = first_session(world, pair.a).id
    assert await rules.can_follow_pact(pair.a, pair.pact_id)
    assert await rules.can_follow_pact(pair.b, pair.pact_id)
    assert not await rules.can_follow_pact(cast.other.a, pair.pact_id)
    assert not await rules.can_follow_pact(cast.loner, pair.pact_id)
    assert not await rules.can_follow_pact(pair.a, uuid.uuid4())
    assert await rules.session_pact(pair.a, session) == pair.pact_id
    assert await rules.session_pact(pair.b, session) == pair.pact_id  # the week has locked
    assert await rules.session_pact(cast.other.a, session) is None
    assert await rules.session_pact(pair.a, uuid.uuid4()) is None
    await world.pacts.block(pair.b, pair.pact_id)
    for user in (pair.a, pair.b):
        assert not await rules.can_follow_pact(user, pair.pact_id)
        assert await rules.session_pact(user, session) is None


async def test_access_ends_for_a_member_who_left(world: LiveWorld, cast: Cast) -> None:
    pair = cast.pair
    await world.pacts.leave(pair.a, pair.pact_id)
    assert not await world.access_rules.can_follow_pact(pair.a, pair.pact_id)
    assert await world.access_rules.can_follow_pact(pair.b, pair.pact_id)  # history stays


# --- auth --------------------------------------------------------------------------------------


async def test_a_valid_token_gets_ready_and_starts_the_listener(
    world: LiveWorld, cast: Cast
) -> None:
    client = await connect(world, cast.pair.a)
    assert world.source.starts == 1
    assert world.live_hub.connections(cast.pair.a) == [client.connection]
    client.socket.leave()
    await client.finished()
    assert world.source.stops == 1
    assert not world.live_hub.listening


async def test_the_listener_restarts_for_a_connection_after_the_last_one_left(
    world: LiveWorld, cast: Cast
) -> None:
    """RT5: a replica that went idle starts a fresh listener and worker for the next socket,
    and a signal reaches that socket."""
    pair = cast.pair
    a = await connect(world, pair.a)
    a.socket.leave()
    await a.finished()
    assert (world.source.starts, world.source.stops) == (1, 1)
    assert not world.live_hub.listening
    b = await connect(world, pair.b)
    assert world.source.starts == 2
    assert world.live_hub.listening
    assert await subscribe(b, pact_id=str(pair.pact_id)) is None
    await world.pacts.leave(pair.b, pair.pact_id)
    assert await b.socket.recv() == {"type": "unsubscribed", "topic": pact_topic(pair.pact_id)}
    await b.socket.quiet()


@pytest.mark.parametrize(
    "first",
    [
        "not json",
        "[]",
        '{"type": "auth"}',
        '{"type": "auth", "token": 7}',
        '{"type": "auth", "token": ""}',
        '{"type": "ping"}',
        '{"type": "auth", "token": "x", "extra": "y"}',
        '{"type": "subscribe", "pact_id": "x"}',
        b"\x00binary",
    ],
)
async def test_any_other_first_frame_closes_auth(
    world: LiveWorld, cast: Cast, first: str | bytes
) -> None:
    client = await connect(world)
    client.socket.send(first)
    assert await client.socket.closed() == CLOSE_AUTH
    await client.finished()
    assert world.source.starts == 0


async def test_bad_admin_and_expired_tokens_close_auth(world: LiveWorld, cast: Cast) -> None:
    a = cast.pair.a
    expired = world.token(a)
    world.clock.advance(timedelta(minutes=world.settings.access_token_minutes))
    for token in (world.token(a)[:-3] + "AAA", world.access.issue_admin(a), expired):
        client = await connect(world)
        client.socket.send({"type": "auth", "token": token})
        assert await client.socket.closed() == CLOSE_AUTH
        await client.finished()
    assert world.source.starts == 0


async def test_an_erased_user_cannot_connect(world: LiveWorld, cast: Cast) -> None:
    token = world.token(cast.pair.a)
    await world.erasure.request_erasure(cast.pair.a)
    client = await connect(world)
    client.socket.send({"type": "auth", "token": token})
    assert await client.socket.closed() == CLOSE_AUTH


async def test_no_auth_frame_closes_after_the_auth_timeout() -> None:
    world = LiveWorld(live_settings=SHORT)
    client = await connect(world)
    assert await client.socket.closed() == CLOSE_AUTH


async def test_an_oversize_auth_frame_closes_too_big(world: LiveWorld, cast: Cast) -> None:
    client = await connect(world)
    client.socket.send("x" * (FAST.ws_max_frame_bytes + 1))
    assert await client.socket.closed() == CLOSE_TOO_BIG


async def test_a_peer_that_leaves_before_auth_ends_quietly(world: LiveWorld, cast: Cast) -> None:
    client = await connect(world)
    client.socket.leave()
    await client.finished()
    assert not client.socket.code.done()


async def test_the_socket_closes_when_the_token_expires(world: LiveWorld, cast: Cast) -> None:
    token = world.token(cast.pair.a)
    world.clock.advance(timedelta(minutes=world.settings.access_token_minutes, seconds=-1))
    client = await connect(world, token=token)
    assert await client.socket.closed() == CLOSE_AUTH
    await client.finished()


async def test_a_listener_that_cannot_start_closes_unavailable(
    world: LiveWorld, cast: Cast
) -> None:
    async def broken(on_payload: Callable[[str], None], on_gap: Callable[[], None]) -> None:
        raise ConnectionError("synthetic listener failure")

    world.source.start = broken  # type: ignore[method-assign]
    client = await connect(world)
    client.socket.send({"type": "auth", "token": world.token(cast.pair.a)})
    assert await client.socket.closed() == CLOSE_UNAVAILABLE
    assert world.live_hub.connections() == []


# --- frames ------------------------------------------------------------------------------------


async def test_a_session_start_reaches_pact_and_session_followers_once(
    world: LiveWorld, cast: Cast
) -> None:
    pair = cast.pair
    session = first_session(world, pair.a).id
    a = await connect(world, pair.a)
    b = await connect(world, pair.b)
    assert await subscribe(a, pact_id=str(pair.pact_id)) is None
    assert await subscribe(a, session_id=str(session)) is None  # both topics: one frame
    assert await subscribe(b, session_id=str(session)) is None
    await start_first(world, pair.a)
    expected = _state(session, pair.pact_id, "live")
    assert await a.socket.recv() == expected
    assert await b.socket.recv() == expected
    await a.socket.quiet()
    await b.socket.quiet()


async def test_a_terminal_frame_ends_the_session_subscription(world: LiveWorld, cast: Cast) -> None:
    pair = cast.pair
    session = first_session(world, pair.a)
    b = await connect(world, pair.b)
    assert await subscribe(b, session_id=str(session.id)) is None
    assert await subscribe(b, pact_id=str(pair.pact_id)) is None
    await start_first(world, pair.a)
    world.at(session.slot_start_at + timedelta(minutes=world.settings.session_min_minutes))
    await world.checkin.end(pair.a, session.id)
    await world.checkin.approve(pair.b, session.id)
    assert await b.socket.recv() == _state(session.id, pair.pact_id, "live")
    assert await b.socket.recv() == _state(session.id, pair.pact_id, "submitted")
    assert await b.socket.recv() == _state(session.id, pair.pact_id, "verified")
    assert await b.socket.recv() == {"type": "unsubscribed", "topic": session_topic(session.id)}
    assert set(b.connection.topics) == {pact_topic(pair.pact_id)}
    await b.socket.quiet()


async def test_a_rolled_back_command_sends_nothing(world: LiveWorld, cast: Cast) -> None:
    pair = cast.pair
    session = first_session(world, pair.a)
    a = await connect(world, pair.a)
    assert await subscribe(a, pact_id=str(pair.pact_id)) is None
    published = len(world.bus.published)
    with pytest.raises(PlanningConflict):
        await world.checkin.end(pair.a, session.id)  # not started: refused, rolled back
    assert len(world.bus.published) == published
    await a.socket.quiet()


async def test_a_block_drops_both_members_subscriptions_without_a_new_subscribe(
    world: LiveWorld, cast: Cast
) -> None:
    pair = cast.pair
    session = await start_first(world, pair.a)
    a = await connect(world, pair.a)
    b = await connect(world, pair.b)
    for client in (a, b):
        assert await subscribe(client, pact_id=str(pair.pact_id)) is None
        assert await subscribe(client, session_id=str(session)) is None
    await world.pacts.block(pair.a, pair.pact_id)
    for client in (a, b):
        seen = {
            str(f.get("topic")) for f in [await client.socket.recv(), await client.socket.recv()]
        }
        assert seen == {pact_topic(pair.pact_id), session_topic(session)}
        assert client.connection.topics == {}
        await client.socket.quiet()  # open: the block ends follows, not the person's socket
    assert await subscribe(b, pact_id=str(pair.pact_id)) == NOT_FOUND


async def test_an_erasure_request_closes_the_users_sockets(world: LiveWorld, cast: Cast) -> None:
    pair = cast.pair
    a = await connect(world, pair.a)
    b = await connect(world, pair.b)
    assert await subscribe(a, pact_id=str(pair.pact_id)) is None
    assert await subscribe(b, pact_id=str(pair.pact_id)) is None
    await world.erasure.request_erasure(pair.a)
    assert await a.socket.closed() == CLOSE_AUTH
    await a.finished()
    await b.socket.quiet()
    assert set(b.connection.topics) == {pact_topic(pair.pact_id)}  # the ended pact's history


@pytest.mark.parametrize("failing", ["user_open", "can_follow_pact"])
async def test_a_recheck_whose_read_fails_closes_every_named_connection(
    world: LiveWorld, cast: Cast, monkeypatch: pytest.MonkeyPatch, failing: str
) -> None:
    """Fail closed (RT1, RT23): a block lands while the access read raises. Every connection
    the signal names loses its topics and is closed, not only the first one checked."""
    pair = cast.pair
    a = await connect(world, pair.a)
    a2 = await connect(world, pair.a)
    b = await connect(world, pair.b)
    for client in (a, a2, b):
        assert await subscribe(client, pact_id=str(pair.pact_id)) is None

    async def unreadable(*_: object) -> bool:
        raise ConnectionError("synthetic access read failure")

    monkeypatch.setattr(world.access_rules, failing, unreadable)
    await world.pacts.block(pair.a, pair.pact_id)
    for client in (a, a2, b):
        assert await client.socket.closed() == CLOSE_UNAVAILABLE
        await client.finished()
        assert client.connection.topics == {}
    assert world.live_hub.followers(pact_topic(pair.pact_id)) == set()
    assert world.live_hub.dropped["recheck:ConnectionError"] == 3


async def test_a_recheck_failure_leaves_the_signals_other_users_alone(
    world: LiveWorld, cast: Cast, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Only the connection whose read raised is closed; one outside the signal keeps its follow."""
    pair, other = cast.pair, cast.other
    a = await connect(world, pair.a)
    c = await connect(world, other.a)
    assert await subscribe(a, pact_id=str(pair.pact_id)) is None
    assert await subscribe(c, pact_id=str(other.pact_id)) is None
    real = world.access_rules.user_open

    async def flaky(user_id: uuid.UUID) -> bool:
        if user_id == pair.a:
            raise ConnectionError("synthetic access read failure")
        return await real(user_id)

    monkeypatch.setattr(world.access_rules, "user_open", flaky)
    await world.pacts.block(pair.b, pair.pact_id)
    assert await a.socket.closed() == CLOSE_UNAVAILABLE
    await c.socket.quiet()
    assert set(c.connection.topics) == {pact_topic(other.pact_id)}


async def test_an_erasure_the_hub_missed_closes_the_socket_at_subscribe(
    world: LiveWorld, cast: Cast, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The auth-to-register race (RT24): the erasure signal was handled before this socket
    registered, so nothing closed it; its next subscribe asks ``user_open`` and closes it."""
    pair = cast.pair
    a = await connect(world, pair.a)

    async def erased(_: uuid.UUID) -> bool:
        return False

    monkeypatch.setattr(world.access_rules, "user_open", erased)
    a.socket.send({"type": "subscribe", "pact_id": str(pair.pact_id)})
    assert await a.socket.closed() == CLOSE_AUTH
    await a.finished()
    assert world.live_hub.followers(pact_topic(pair.pact_id)) == set()


class _ContendedLock(asyncio.Lock):
    """An ``asyncio.Lock`` whose ``contended`` event is set by an acquire that finds it held."""

    def __init__(self) -> None:
        super().__init__()
        self.contended = asyncio.Event()

    async def acquire(self) -> Literal[True]:
        if self.locked():
            self.contended.set()
        return await super().acquire()


async def test_a_block_queued_while_a_subscribe_reads_access_drops_that_follow(
    world: LiveWorld, cast: Cast, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The serial lock (RT4): a subscribe paused inside its access read, holding the answer from
    before a block, while the block's signal waits behind it. The signal is handled after the
    follow lands, so its re-check drops it. The worker's wait is seen by the lock's contention
    event (RT17), never by the lock's private state."""
    pair = cast.pair
    topic = pact_topic(pair.pact_id)
    serial = _ContendedLock()
    monkeypatch.setattr(world.live_hub, "_serial", serial)
    a = await connect(world, pair.a)
    real = world.access_rules.can_follow_pact
    entered, release = asyncio.Event(), asyncio.Event()
    calls = 0

    async def paused(user_id: uuid.UUID, pact_id: uuid.UUID) -> bool:
        nonlocal calls
        calls += 1
        answer = await real(user_id, pact_id)
        if calls == 1:  # the subscribe's read: answered before the block, released after it
            entered.set()
            await release.wait()
        return answer

    monkeypatch.setattr(world.access_rules, "can_follow_pact", paused)
    a.socket.send({"type": "subscribe", "pact_id": str(pair.pact_id)})
    await asyncio.wait_for(entered.wait(), WAIT_SECONDS)
    serial.contended.clear()  # the subscribe holds the lock: only a later acquire sets it
    await world.pacts.block(pair.b, pair.pact_id)
    # the worker took the block's signal and waits for the subscribe's lock
    await asyncio.wait_for(serial.contended.wait(), WAIT_SECONDS)
    assert a.connection.topics == {}
    release.set()
    assert await a.socket.recv() == {"type": "unsubscribed", "topic": topic}
    await a.socket.quiet()
    assert a.connection.topics == {}
    assert world.live_hub.followers(topic) == set()
    assert calls >= 2  # the re-check read again, after the follow landed


async def test_a_leave_drops_the_leavers_pact(world: LiveWorld, cast: Cast) -> None:
    pair = cast.pair
    a = await connect(world, pair.a)
    assert await subscribe(a, pact_id=str(pair.pact_id)) is None
    await world.pacts.leave(pair.a, pair.pact_id)
    assert await a.socket.recv() == {"type": "unsubscribed", "topic": pact_topic(pair.pact_id)}
    await a.socket.quiet()


async def test_a_listener_gap_sends_resync(world: LiveWorld, cast: Cast) -> None:
    a = await connect(world, cast.pair.a)
    b = await connect(world, cast.loner)
    world.source.drop()
    assert await a.socket.recv() == {"type": "resync"}
    assert await b.socket.recv() == {"type": "resync"}


async def test_a_block_lost_in_a_listener_gap_drops_the_follows(
    world: LiveWorld, cast: Cast
) -> None:
    """Fail closed on a gap (F-M4, RT29): the block's signal never reached the hub, so the gap's
    re-check is what drops both members' follows, before ``resync``."""
    pair = cast.pair
    topic = pact_topic(pair.pact_id)
    a = await connect(world, pair.a)
    b = await connect(world, pair.b)
    for client in (a, b):
        assert await subscribe(client, pact_id=str(pair.pact_id)) is None
    world.bus.detach(world.source)  # the LISTEN session is down: the block's signal is lost
    await world.pacts.block(pair.a, pair.pact_id)
    for client in (a, b):
        await client.socket.quiet()  # nothing arrived: the signal was lost, not handled
        assert set(client.connection.topics) == {topic}
    world.bus.attach(world.source)
    world.source.drop()
    for client in (a, b):
        assert await client.socket.recv() == {"type": "unsubscribed", "topic": topic}
        assert await client.socket.recv() == {"type": "resync"}
        assert client.connection.topics == {}
        await client.socket.quiet()  # open: the block ends follows, not the person's socket
    assert world.live_hub.followers(topic) == set()


async def test_an_erasure_lost_in_a_listener_gap_closes_the_socket(
    world: LiveWorld, cast: Cast
) -> None:
    pair = cast.pair
    a = await connect(world, pair.a)
    b = await connect(world, pair.b)
    for client in (a, b):
        assert await subscribe(client, pact_id=str(pair.pact_id)) is None
    world.bus.detach(world.source)
    await world.erasure.request_erasure(pair.a)
    await a.socket.quiet()  # the erasure's signal was lost: the socket is still open
    world.bus.attach(world.source)
    world.source.drop()
    assert await a.socket.closed() == CLOSE_AUTH
    await a.finished()
    assert a.socket.sent.empty()  # closed, with no resync first
    assert a.connection.topics == {}
    assert await b.socket.recv() == {"type": "resync"}
    await b.socket.quiet()
    assert set(b.connection.topics) == {pact_topic(pair.pact_id)}  # the ended pact's history


@pytest.mark.parametrize("failing", ["user_open", "can_follow_pact"])
async def test_a_gap_whose_recheck_fails_closes_every_connection(
    world: LiveWorld, cast: Cast, monkeypatch: pytest.MonkeyPatch, failing: str
) -> None:
    """A gap names no one, so every connection is re-checked, an unrelated pact's too; a read
    that raises closes each with ``CLOSE_UNAVAILABLE`` and no ``resync``."""
    pair, other = cast.pair, cast.other
    a = await connect(world, pair.a)
    a2 = await connect(world, pair.a)
    b = await connect(world, pair.b)
    c = await connect(world, other.a)
    for client in (a, a2, b):
        assert await subscribe(client, pact_id=str(pair.pact_id)) is None
    assert await subscribe(c, pact_id=str(other.pact_id)) is None

    async def unreadable(*_: object) -> bool:
        raise ConnectionError("synthetic access read failure")

    monkeypatch.setattr(world.access_rules, failing, unreadable)
    world.source.drop()
    for client in (a, a2, b, c):
        assert await client.socket.closed() == CLOSE_UNAVAILABLE
        await client.finished()
        assert client.socket.sent.empty()  # no resync before the close
        assert client.connection.topics == {}
    assert world.live_hub.followers(pact_topic(pair.pact_id)) == set()
    assert world.live_hub.followers(pact_topic(other.pact_id)) == set()
    assert world.live_hub.dropped["recheck:ConnectionError"] == 4


@pytest.mark.parametrize("payload", ["garbage", '{"v":1,"topics":["pact:x"],"frame":{}}'])
async def test_a_malformed_payload_is_dropped_and_counted(
    world: LiveWorld, cast: Cast, payload: str
) -> None:
    a = await connect(world, cast.pair.a)
    assert await subscribe(a, pact_id=str(cast.pair.pact_id)) is None
    world.bus.publish(LIVE_CHANNEL, payload)
    world.source.drop()  # a marker behind the payload: the worker has handled it
    assert await a.socket.recv() == {"type": "resync"}
    assert world.live_hub.dropped["malformed"] == 1


async def test_unsubscribe_ends_the_follow(world: LiveWorld, cast: Cast) -> None:
    pair = cast.pair
    a = await connect(world, pair.a)
    assert await subscribe(a, pact_id=str(pair.pact_id)) is None
    a.socket.send({"type": "unsubscribe", "pact_id": str(pair.pact_id)})
    assert await a.socket.recv() == {"type": "unsubscribed", "topic": pact_topic(pair.pact_id)}
    await start_first(world, pair.a)
    await a.socket.quiet()


async def test_moment_ack_is_accepted_with_no_effect(world: LiveWorld, cast: Cast) -> None:
    a = await connect(world, cast.pair.a)
    a.socket.send({"type": "moment.ack", "moment_id": str(uuid.uuid4())})
    await a.socket.quiet()


@pytest.mark.parametrize("target", [{"pact_id": "not-a-uuid"}, {"session_id": "nope"}])
async def test_a_malformed_id_gets_the_not_found_frame(
    world: LiveWorld, cast: Cast, target: dict[str, str]
) -> None:
    a = await connect(world, cast.pair.a)
    assert await subscribe(a, **target) == NOT_FOUND


# --- limits ------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "frame",
    [
        "not json",
        "[1]",
        '{"type": "shout"}',
        '{"type": "auth", "token": "x"}',
        '{"type": "ping", "extra": "x"}',
        '{"type": "subscribe"}',
        '{"type": "subscribe", "pact_id": "x", "session_id": "y"}',
        '{"type": "subscribe", "user_id": "x"}',
        '{"type": "subscribe", "pact_id": 7}',
        '{"type": "moment.ack"}',
        b"\x01binary",
    ],
)
async def test_a_protocol_violation_closes_policy(
    world: LiveWorld, cast: Cast, frame: str | bytes
) -> None:
    a = await connect(world, cast.pair.a)
    a.socket.send(frame)
    assert await a.socket.closed() == CLOSE_POLICY
    await a.finished()
    assert world.live_hub.connections() == []


async def test_an_oversize_frame_closes_too_big(world: LiveWorld, cast: Cast) -> None:
    a = await connect(world, cast.pair.a)
    a.socket.send('{"type":"ping","pad":"' + "x" * FAST.ws_max_frame_bytes + '"}')
    assert await a.socket.closed() == CLOSE_TOO_BIG


async def test_the_rate_limit_closes_policy(world: LiveWorld, cast: Cast) -> None:
    a = await connect(world, cast.pair.a)
    for _ in range(FAST.ws_rate_frames):
        a.socket.send({"type": "ping"})
    for _ in range(FAST.ws_rate_frames):
        assert await a.socket.recv() == {"type": "pong"}
    a.socket.send({"type": "ping"})
    assert await a.socket.closed() == CLOSE_POLICY


async def test_no_client_frame_closes_idle() -> None:
    world = LiveWorld(live_settings=SHORT)
    cast = await cast_of(world)
    a = await connect(world, cast.pair.a)
    assert await a.socket.closed() == CLOSE_IDLE


async def test_the_subscription_cap_answers_limit() -> None:
    world = LiveWorld(live_settings=dataclasses.replace(FAST, ws_max_subscriptions=2))
    cast = await cast_of(world)
    pair = cast.pair
    a = await connect(world, pair.a)
    sessions = world.sessions_of(pair.a)
    assert await subscribe(a, pact_id=str(pair.pact_id)) is None
    assert await subscribe(a, session_id=str(sessions[0].id)) is None
    assert await subscribe(a, session_id=str(sessions[1].id)) == {"type": "error", "code": "limit"}
    assert await subscribe(a, pact_id=str(pair.pact_id)) is None  # already held: no new place


async def test_a_fourth_connection_evicts_the_oldest(world: LiveWorld, cast: Cast) -> None:
    clients = [await connect(world, cast.pair.a) for _ in range(FAST.ws_max_connections_per_user)]
    newest = await connect(world, cast.pair.a)
    assert await clients[0].socket.closed() == CLOSE_EVICTED
    await clients[0].finished()
    assert world.live_hub.connections(cast.pair.a) == [c.connection for c in clients[1:]] + [
        newest.connection
    ]
    await newest.socket.quiet()
