"""A wired ``ChatService`` on the fakes (W12a, wp4b-pair-chat-api), on top of ``PactWorld``.

Two synthetic members, ``user-synthetic-a`` and ``user-synthetic-b``, in a pact of a chosen
status; the chat, pact and trust stores are shared by every unit of work, so a block placed
through ``PactService.block`` is what the chat reads.
"""

from __future__ import annotations

import copy
import uuid
from dataclasses import dataclass, field, replace

from cotraining.app.chat.commands import ChatService
from tests.app.pact_support import PactWorld
from tests.fakes import FakeUnitOfWork, InMemoryChatStore


@dataclass(frozen=True, slots=True)
class ChatPair:
    a: uuid.UUID
    b: uuid.UUID
    pact_id: uuid.UUID


@dataclass
class ChatWorld(PactWorld):
    """``PactWorld`` plus the shared chat store and the chat service."""

    chat_store: InMemoryChatStore = field(default_factory=InMemoryChatStore)

    def __post_init__(self) -> None:
        super().__post_init__()
        self.chat = ChatService(
            uow_factory=self.uow, clock=self.clock, ids=self.ids, settings=self.settings
        )

    def uow(self) -> FakeUnitOfWork:
        return FakeUnitOfWork(
            identity=self.store,
            log=self.events,
            pacts=self.pact_store,
            trust=self.trust_store,
            chat=self.chat_store,
        )

    async def pair(self, *, status: str = "active") -> ChatPair:
        """Two members in a pact: ``pending`` (joined, unsigned), ``active``, or any other status
        written straight onto the active pact's row (``paused``, ``completed``, ``ended``)."""
        a = await self.user("a")
        b = await self.user("b")
        if status == "pending":
            pact = await self.joined(a, b)
        else:
            pact = await self.active(a, b)
            if status != "active":
                row = self.pact_store.tables.pacts[pact.id]
                self.pact_store.tables.pacts[pact.id] = replace(row, status=status)
        return ChatPair(a=a, b=b, pact_id=pact.id)

    async def stranger(self, name: str = "c") -> uuid.UUID:
        return await self.user(name)

    def everything(self) -> tuple[object, ...]:
        """Every table the chat could touch and the event count, to prove a refusal wrote
        nothing."""
        return (
            copy.deepcopy(self.chat_store.tables.items),
            copy.deepcopy(self.pact_store.tables),
            copy.deepcopy(self.trust_store.tables),
            len(self.events),
        )
