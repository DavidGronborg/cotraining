"""The pair chat on the fakes (W12a, wp4b-pair-chat-api; AC-4.14, AC-X2, AC-X7).

One event per write and none for a refusal or a repeated reaction; payloads carry ids and codes,
never the text; a block ends the chat for both members; a pact that has ended is history the
remaining member may read and nobody may write to.
"""

from __future__ import annotations

import uuid
from dataclasses import replace

import pytest

from cotraining.app.chat.model import ChatConflict, ChatNotFound
from cotraining.domain.chat import InvalidCursor, InvalidMessage, ReactionCode, encode_cursor
from tests.app.chat_support import ChatPair, ChatWorld

MESSAGE_KEYS = {"pact_id", "user_id", "item_id"}
REACTION_KEYS = {"pact_id", "user_id", "item_id", "ref_id", "reaction"}


@pytest.fixture
def world() -> ChatWorld:
    return ChatWorld()


async def _refused(world: ChatWorld, call: object, error: type[Exception]) -> Exception:
    before = world.everything()
    with pytest.raises(error) as caught:
        await call  # type: ignore[misc]
    assert world.everything() == before
    return caught.value


async def _texts(world: ChatWorld, pair: ChatPair, *texts: str) -> list[uuid.UUID]:
    ids = []
    for i, text in enumerate(texts):
        sender = pair.a if i % 2 == 0 else pair.b
        ids.append((await world.chat.send(sender, pair.pact_id, text)).id)
    return ids


# --- send and read --------------------------------------------------------------------------


async def test_a_message_is_sent_and_read_back_in_order(world: ChatWorld) -> None:
    pair = await world.pair()
    first = await world.chat.send(pair.a, pair.pact_id, "  hello-synthetic  ")
    second = await world.chat.send(pair.b, pair.pact_id, "hi back")
    assert first.body == "hello-synthetic" and first.kind == "message"
    assert first.actor_id == pair.a and first.ref_id is None and first.reaction is None
    for reader in (pair.a, pair.b):
        page = await world.chat.page(reader, pair.pact_id)
        assert [i.id for i in page.items] == [first.id, second.id]
        assert page.older is None
        assert page.newer is not None


async def test_a_send_writes_one_event_with_ids_only(world: ChatWorld) -> None:
    pair = await world.pair()
    events = len(world.events)
    item = await world.chat.send(pair.a, pair.pact_id, "secret-synthetic-text")
    assert len(world.events) == events + 1
    event = world.events[-1]
    assert event.type == "chat_message_sent"
    assert event.pact_id == pair.pact_id and event.actor_id == pair.a
    assert dict(event.payload) == {
        "pact_id": str(pair.pact_id),
        "user_id": str(pair.a),
        "item_id": str(item.id),
    }
    assert set(event.payload) == MESSAGE_KEYS
    assert "secret-synthetic-text" not in repr(event.payload)


async def test_a_read_writes_no_event(world: ChatWorld) -> None:
    pair = await world.pair()
    await _texts(world, pair, "one")
    before = world.everything()
    await world.chat.page(pair.b, pair.pact_id)
    assert world.everything() == before


@pytest.mark.parametrize("status", ["pending", "active", "paused"])
async def test_a_member_writes_while_the_pact_is_open(world: ChatWorld, status: str) -> None:
    pair = await world.pair(status=status)
    item = await world.chat.send(pair.b, pair.pact_id, "ok")
    assert item.body == "ok"


@pytest.mark.parametrize("text", ["", "   ", "x" * 501, "nul\x00inside"])
async def test_an_empty_long_or_nul_message_is_refused(world: ChatWorld, text: str) -> None:
    pair = await world.pair()
    await _refused(world, world.chat.send(pair.a, pair.pact_id, text), InvalidMessage)


async def test_the_limit_is_the_setting(world: ChatWorld) -> None:
    pair = await world.pair()
    longest = "x" * world.settings.chat_message_max_chars
    assert (await world.chat.send(pair.a, pair.pact_id, longest)).body == longest


# --- who may read and write (AC-X7, THREAT-MODEL T5) -----------------------------------------


async def test_a_stranger_and_an_unknown_pact_are_not_found(world: ChatWorld) -> None:
    pair = await world.pair()
    await _texts(world, pair, "one")
    outsider = await world.stranger()
    for user, pact_id in ((outsider, pair.pact_id), (pair.a, uuid.uuid4())):
        await _refused(world, world.chat.send(user, pact_id, "hi"), ChatNotFound)
        await _refused(world, world.chat.page(user, pact_id), ChatNotFound)


@pytest.mark.parametrize("blocker", ["a", "b"])
async def test_a_block_ends_the_chat_for_both(world: ChatWorld, blocker: str) -> None:
    pair = await world.pair()
    (message,) = await _texts(world, pair, "before the block")
    by, other = (pair.a, pair.b) if blocker == "a" else (pair.b, pair.a)
    await world.pacts.block(by, pair.pact_id)
    for user in (by, other):
        await _refused(world, world.chat.send(user, pair.pact_id, "after"), ChatNotFound)
        await _refused(world, world.chat.page(user, pair.pact_id), ChatNotFound)
        await _refused(world, world.chat.react(user, message, ReactionCode.HEART), ChatNotFound)
        assert not await world.chat.can_see_item(user, message)


@pytest.mark.parametrize("status", ["completed", "ended"])
async def test_an_ended_pact_is_read_only(world: ChatWorld, status: str) -> None:
    pair = await world.pair()
    (message,) = await _texts(world, pair, "history")
    row = world.pact_store.tables.pacts[pair.pact_id]
    world.pact_store.tables.pacts[pair.pact_id] = replace(row, status=status)
    error = await _refused(world, world.chat.send(pair.a, pair.pact_id, "late"), ChatConflict)
    assert isinstance(error, ChatConflict) and error.code == "chat_closed"
    error = await _refused(
        world, world.chat.react(pair.b, message, ReactionCode.CLAP), ChatConflict
    )
    assert isinstance(error, ChatConflict) and error.code == "chat_closed"
    assert [i.id for i in (await world.chat.page(pair.b, pair.pact_id)).items] == [message]


async def test_when_the_partner_left_the_remaining_member_reads_but_cannot_write(
    world: ChatWorld,
) -> None:
    pair = await world.pair()
    (message,) = await _texts(world, pair, "history")
    await world.pacts.leave(pair.b, pair.pact_id)
    error = await _refused(world, world.chat.send(pair.a, pair.pact_id, "hello?"), ChatConflict)
    assert isinstance(error, ChatConflict) and error.code == "chat_closed"
    assert [i.id for i in (await world.chat.page(pair.a, pair.pact_id)).items] == [message]
    # The one who left is no longer a member: the one 404.
    await _refused(world, world.chat.page(pair.b, pair.pact_id), ChatNotFound)
    assert not await world.chat.can_see_item(pair.b, message)


# --- reactions ------------------------------------------------------------------------------


async def test_a_reaction_writes_one_event_and_a_repeat_writes_nothing(world: ChatWorld) -> None:
    pair = await world.pair()
    (message,) = await _texts(world, pair, "nice run")
    events = len(world.events)
    reaction, created = await world.chat.react(pair.b, message, ReactionCode.STRONG)
    assert created
    assert reaction.kind == "reaction" and reaction.ref_id == message
    assert reaction.reaction == "strong" and reaction.body is None
    assert len(world.events) == events + 1
    event = world.events[-1]
    assert event.type == "chat_reaction_added"
    assert dict(event.payload) == {
        "pact_id": str(pair.pact_id),
        "user_id": str(pair.b),
        "item_id": str(reaction.id),
        "ref_id": str(message),
        "reaction": "strong",
    }
    assert set(event.payload) == REACTION_KEYS
    before = world.everything()
    again, created = await world.chat.react(pair.b, message, ReactionCode.STRONG)
    assert not created and again.id == reaction.id
    assert world.everything() == before


async def test_another_code_or_member_is_its_own_reaction(world: ChatWorld) -> None:
    pair = await world.pair()
    (message,) = await _texts(world, pair, "nice run")
    one, _ = await world.chat.react(pair.b, message, ReactionCode.STRONG)
    two, created_two = await world.chat.react(pair.b, message, ReactionCode.HEART)
    three, created_three = await world.chat.react(pair.a, message, ReactionCode.STRONG)
    assert created_two and created_three
    assert len({one.id, two.id, three.id}) == 3
    page = await world.chat.page(pair.a, pair.pact_id)
    assert [i.kind for i in page.items] == ["message", "reaction", "reaction", "reaction"]


async def test_a_reaction_on_a_reaction_or_an_unknown_item_is_not_found(world: ChatWorld) -> None:
    pair = await world.pair()
    (message,) = await _texts(world, pair, "nice run")
    reaction, _ = await world.chat.react(pair.b, message, ReactionCode.CLAP)
    for target in (reaction.id, uuid.uuid4()):
        await _refused(world, world.chat.react(pair.a, target, ReactionCode.CLAP), ChatNotFound)


async def test_a_stranger_cannot_react_or_see_an_item(world: ChatWorld) -> None:
    pair = await world.pair()
    (message,) = await _texts(world, pair, "nice run")
    outsider = await world.stranger()
    assert await world.chat.can_see_item(pair.a, message)
    assert not await world.chat.can_see_item(outsider, message)
    assert not await world.chat.can_see_item(pair.a, uuid.uuid4())
    await _refused(world, world.chat.react(outsider, message, ReactionCode.CLAP), ChatNotFound)


# --- paging ---------------------------------------------------------------------------------


async def test_pages_go_back_with_before_and_forward_with_after(world: ChatWorld) -> None:
    pair = await world.pair()
    ids = await _texts(world, pair, *[f"m{i}" for i in range(7)])
    newest = await world.chat.page(pair.a, pair.pact_id, limit=3)
    assert [i.id for i in newest.items] == ids[4:]
    assert newest.older is not None
    middle = await world.chat.page(pair.a, pair.pact_id, before=newest.older, limit=3)
    assert [i.id for i in middle.items] == ids[1:4]
    assert middle.older is not None
    oldest = await world.chat.page(pair.a, pair.pact_id, before=middle.older, limit=3)
    assert [i.id for i in oldest.items] == ids[:1]
    assert oldest.older is None
    # Polling: nothing new, then the next message.
    assert newest.newer is not None
    idle = await world.chat.page(pair.b, pair.pact_id, after=newest.newer)
    assert idle.items == [] and idle.newer == newest.newer
    later = await world.chat.send(pair.b, pair.pact_id, "later")
    polled = await world.chat.page(pair.a, pair.pact_id, after=newest.newer)
    assert [i.id for i in polled.items] == [later.id]
    assert polled.older is None


async def test_after_pages_forward_in_limit_steps(world: ChatWorld) -> None:
    pair = await world.pair()
    ids = await _texts(world, pair, *[f"m{i}" for i in range(5)])
    first = await world.chat.page(pair.a, pair.pact_id, limit=1)
    assert first.older is not None
    start = await world.chat.page(pair.a, pair.pact_id, before=first.older, limit=1)
    assert [i.id for i in start.items] == [ids[3]]
    assert start.newer is not None
    step = await world.chat.page(pair.a, pair.pact_id, after=start.newer, limit=1)
    assert [i.id for i in step.items] == [ids[4]]


async def test_the_page_size_is_clamped(world: ChatWorld) -> None:
    pair = await world.pair()
    await _texts(world, pair, "a", "b")
    assert len((await world.chat.page(pair.a, pair.pact_id, limit=0)).items) == 1
    assert len((await world.chat.page(pair.a, pair.pact_id, limit=1000)).items) == 2


async def test_an_empty_thread_has_no_cursors(world: ChatWorld) -> None:
    pair = await world.pair()
    page = await world.chat.page(pair.a, pair.pact_id)
    assert page.items == [] and page.older is None and page.newer is None


@pytest.mark.parametrize("cursor", ["garbage", "", "djE6LTE"])
async def test_a_malformed_cursor_is_refused(world: ChatWorld, cursor: str) -> None:
    pair = await world.pair()
    with pytest.raises(InvalidCursor):
        await world.chat.page(pair.a, pair.pact_id, before=cursor)


async def test_before_and_after_together_are_refused(world: ChatWorld) -> None:
    pair = await world.pair()
    with pytest.raises(InvalidCursor):
        await world.chat.page(pair.a, pair.pact_id, before=encode_cursor(5), after=encode_cursor(1))


# --- transactions ---------------------------------------------------------------------------


async def test_a_handler_that_raises_rolls_the_chat_back(world: ChatWorld) -> None:
    pair = await world.pair()
    original = world.chat_store.insert_message

    async def insert_then_fail(*args: object, **kwargs: object) -> object:
        await original(*args, **kwargs)  # type: ignore[arg-type]
        raise RuntimeError("synthetic failure after the insert")

    world.chat_store.insert_message = insert_then_fail  # type: ignore[assignment,method-assign]
    before = world.everything()
    with pytest.raises(RuntimeError):
        await world.chat.send(pair.a, pair.pact_id, "lost")
    assert world.everything() == before


async def test_a_send_locks_the_pact_before_reading_the_block(world: ChatWorld) -> None:
    pair = await world.pair()
    world.pact_store.calls.clear()
    await world.chat.send(pair.a, pair.pact_id, "locked")
    assert world.pact_store.calls == [("lock_pact", pair.pact_id)]
