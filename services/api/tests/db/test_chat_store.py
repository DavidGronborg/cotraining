"""The pair chat on the real database (W12a, wp4b-pair-chat-api; AC-4.14, AC-X2, AC-9.2).

``SqlChatStore`` as ``ct_api``: insert, the repeated reaction as ``ON CONFLICT DO NOTHING``, and
the page bounds. The database twin of ``tests/app/test_chat_commands.py``: each chat command adds
exactly one ``domain_events`` row with an ids-only payload in its transaction, and a refusal or a
repeated reaction adds none. Erasure as ``ct_erasure``: the erased member's message bodies are
cleared and the rows stay; the partner's messages, the reactions and another pact's rows are
untouched; a held user has nothing cleared.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from cotraining.adapters.auth.ids import Uuid7Ids
from cotraining.adapters.db.roles import API, ERASURE
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.chat.commands import ChatService
from cotraining.app.chat.model import ChatConflict, ChatNotFound
from cotraining.app.erasure.commands import ErasureService
from cotraining.app.erasure.tick import ErasureTick
from cotraining.domain.chat import InvalidMessage, ReactionCode
from cotraining.settings import DEFAULTS
from tests.db.support import TestDb, upgrade
from tests.db.test_pact_events import PactRig
from tests.fakes import InMemoryExportSink, RecordingBlobEraser, StubLegalHold

TEXT_A = "text-synthetic-of-a"
TEXT_B = "text-synthetic-of-b"
TEXT_C = "text-synthetic-of-c"


@dataclass
class ChatRig(PactRig):
    def __post_init__(self) -> None:
        super().__post_init__()
        self.chat = ChatService(
            uow_factory=lambda: SqlUnitOfWork(self.engine),
            clock=self.clock,
            ids=Uuid7Ids(self.clock),
            settings=DEFAULTS,
        )

    async def sql(self, sql: str, **params: object) -> list[tuple[Any, ...]]:
        superuser = self.db.engine()
        try:
            async with superuser.begin() as conn:
                result = await conn.execute(text(sql), params)
                return [tuple(r) for r in result.all()] if result.returns_rows else []
        finally:
            await superuser.dispose()

    async def chat_counts(self) -> tuple[int, int]:
        rows = await self.sql(
            "SELECT (SELECT count(*) FROM domain_events), (SELECT count(*) FROM timeline_items)"
        )
        return int(rows[0][0]), int(rows[0][1])

    async def last_event(self) -> tuple[str, dict[str, Any]]:
        rows = await self.sql("SELECT type, payload FROM domain_events ORDER BY seq DESC LIMIT 1")
        return str(rows[0][0]), dict(rows[0][1])


@pytest.fixture
async def rig(fresh_db: TestDb) -> AsyncIterator[ChatRig]:
    await asyncio.to_thread(upgrade, fresh_db.name)
    api = fresh_db.engine(API)
    yield ChatRig(engine=api, db=fresh_db)
    await api.dispose()


@pytest.fixture
async def erasure_engine(rig: ChatRig) -> AsyncIterator[AsyncEngine]:
    engine = rig.db.engine(ERASURE)
    yield engine
    await engine.dispose()


# --- the store as ct_api --------------------------------------------------------------------


async def test_the_store_inserts_pages_and_answers_a_repeated_reaction(rig: ChatRig) -> None:
    a, b, pact = await rig.active()
    ids = Uuid7Ids(rig.clock)
    async with SqlUnitOfWork(rig.engine) as uow:
        messages = [
            await uow.chat.insert_message(ids.new_id(), pact.id, a, f"m{i}", rig.clock.now())
            for i in range(4)
        ]
        reaction = await uow.chat.insert_reaction(
            ids.new_id(), pact.id, b, messages[0].id, "clap", rig.clock.now()
        )
        again = await uow.chat.insert_reaction(
            ids.new_id(), pact.id, b, messages[0].id, "clap", rig.clock.now()
        )
        await uow.commit()
    assert reaction is not None and again is None
    seqs = [m.seq for m in messages]
    assert seqs == sorted(seqs) and seqs[-1] < reaction.seq
    async with SqlUnitOfWork(rig.engine) as uow:
        found = await uow.chat.find_reaction(messages[0].id, b, "clap")
        assert found is not None and found.id == reaction.id
        got = await uow.chat.get(messages[1].id)
        assert got is not None and got.body == "m1" and got.kind == "message"
        newest = await uow.chat.page(pact.id, before_seq=None, after_seq=None, limit=2)
        assert [i.id for i in newest] == [messages[3].id, reaction.id]
        back = await uow.chat.page(pact.id, before_seq=messages[3].seq, after_seq=None, limit=2)
        assert [i.id for i in back] == [messages[1].id, messages[2].id]
        after = await uow.chat.page(pact.id, before_seq=None, after_seq=messages[0].seq, limit=2)
        assert [i.id for i in after] == [messages[1].id, messages[2].id]
        assert await uow.chat.page(uuid.uuid4(), before_seq=None, after_seq=None, limit=5) == []


# --- one event per command (AC-X2) ----------------------------------------------------------


async def test_each_chat_command_writes_exactly_one_event(rig: ChatRig) -> None:
    a, b, pact = await rig.active()
    before = await rig.chat_counts()
    message = await rig.chat.send(a, pact.id, TEXT_A)
    assert await rig.chat_counts() == (before[0] + 1, before[1] + 1)
    kind, payload = await rig.last_event()
    assert kind == "chat_message_sent"
    assert payload == {"pact_id": str(pact.id), "user_id": str(a), "item_id": str(message.id)}
    assert TEXT_A not in json.dumps(payload)

    before = await rig.chat_counts()
    reaction, created = await rig.chat.react(b, message.id, ReactionCode.HEART)
    assert created
    assert await rig.chat_counts() == (before[0] + 1, before[1] + 1)
    kind, payload = await rig.last_event()
    assert kind == "chat_reaction_added"
    assert set(payload) == {"pact_id", "user_id", "item_id", "ref_id", "reaction"}
    assert payload["ref_id"] == str(message.id) and payload["reaction"] == "heart"

    before = await rig.chat_counts()
    again, created = await rig.chat.react(b, message.id, ReactionCode.HEART)
    assert not created and again.id == reaction.id
    assert await rig.chat_counts() == before

    page = await rig.chat.page(b, pact.id)
    assert [i.id for i in page.items] == [message.id, reaction.id]
    assert await rig.chat_counts() == before


async def test_a_refusal_writes_nothing(rig: ChatRig) -> None:
    a, b, pact = await rig.active()
    message = await rig.chat.send(a, pact.id, TEXT_A)
    outsider = await rig.user()
    before = await rig.chat_counts()
    with pytest.raises(ChatNotFound):
        await rig.chat.send(outsider, pact.id, "hi")
    with pytest.raises(ChatNotFound):
        await rig.chat.react(outsider, message.id, ReactionCode.CLAP)
    with pytest.raises(InvalidMessage):
        await rig.chat.send(a, pact.id, "nul\x00inside")
    assert await rig.chat_counts() == before
    await rig.pacts.block(b, pact.id)
    before = await rig.chat_counts()
    for user in (a, b):
        with pytest.raises(ChatNotFound):
            await rig.chat.send(user, pact.id, "after the block")
        with pytest.raises(ChatNotFound):
            await rig.chat.page(user, pact.id)
    assert await rig.chat_counts() == before


async def test_a_left_partner_closes_the_chat(rig: ChatRig) -> None:
    a, b, pact = await rig.active()
    await rig.chat.send(a, pact.id, TEXT_A)
    await rig.pacts.leave(b, pact.id)
    before = await rig.chat_counts()
    with pytest.raises(ChatConflict) as caught:
        await rig.chat.send(a, pact.id, "hello?")
    assert caught.value.code == "chat_closed"
    assert await rig.chat_counts() == before
    assert len((await rig.chat.page(a, pact.id)).items) == 1


# --- erasure as ct_erasure (AC-9.2) ---------------------------------------------------------


@dataclass
class _Erasure:
    a: uuid.UUID
    b: uuid.UUID
    c: uuid.UUID
    service: ErasureService
    tick: ErasureTick
    hold: StubLegalHold


async def _chatted(rig: ChatRig, erasure_engine: AsyncEngine) -> _Erasure:
    """A and B chat in one pact (B reacts to A), B and C in another."""
    a, b, pact = await rig.active()
    mine = await rig.chat.send(a, pact.id, TEXT_A)
    await rig.chat.send(b, pact.id, TEXT_B)
    await rig.chat.react(b, mine.id, ReactionCode.STRONG)
    c = await rig.user()
    other = await rig.pacts.create(b, 1, None)
    invite = await rig.pacts.issue_invite(b, other.id)
    await rig.pacts.accept_invite(c, invite.code)
    await rig.chat.send(c, other.id, TEXT_C)
    hold = StubLegalHold()
    service = ErasureService(
        uow_factory=lambda: SqlUnitOfWork(rig.engine),
        clock=rig.clock,
        ids=Uuid7Ids(rig.clock),
        settings=DEFAULTS,
        pacts=rig.pacts,
        blobs=RecordingBlobEraser(),
    )
    tick = ErasureTick(
        uow_factory=lambda: SqlUnitOfWork(erasure_engine),
        clock=rig.clock,
        ids=Uuid7Ids(rig.clock),
        settings=DEFAULTS,
        legal_hold=hold,
        exports=InMemoryExportSink(),
    )
    return _Erasure(a, b, c, service, tick, hold)


async def _bodies(rig: ChatRig) -> dict[str, list[str | None]]:
    rows = await rig.sql(
        "SELECT kind, body FROM timeline_items ORDER BY seq",
    )
    out: dict[str, list[str | None]] = {"message": [], "reaction": []}
    for kind, body in rows:
        out[str(kind)].append(body)
    return out


async def test_the_erasure_clears_the_members_message_bodies_only(
    rig: ChatRig, erasure_engine: AsyncEngine
) -> None:
    s = await _chatted(rig, erasure_engine)
    await s.service.request_erasure(s.a)
    rig.clock.at += timedelta(seconds=DEFAULTS.erasure_settle_seconds)

    assert (await s.tick.complete_due()).done == 1

    bodies = await _bodies(rig)
    assert bodies["message"] == [None, TEXT_B, TEXT_C]
    assert bodies["reaction"] == [None]  # a reaction never held text, and it stays
    kept = await rig.sql(
        "SELECT count(*) FROM timeline_items WHERE actor_id = :a", a=s.a
    )  # the row stays, its author a pseudonym of the user row
    assert kept == [(1,)]
    hits = await rig.sql("SELECT count(*) FROM timeline_items WHERE body LIKE '%of-a%'")
    assert hits == [(0,)]


async def test_a_held_user_keeps_their_messages(rig: ChatRig, erasure_engine: AsyncEngine) -> None:
    s = await _chatted(rig, erasure_engine)
    await s.service.request_erasure(s.a)
    s.hold.users.add(s.a)
    rig.clock.at += timedelta(seconds=DEFAULTS.erasure_settle_seconds)

    counts = await s.tick.complete_due()

    assert (counts.done, counts.held) == (0, 1)
    assert (await _bodies(rig))["message"] == [TEXT_A, TEXT_B, TEXT_C]
