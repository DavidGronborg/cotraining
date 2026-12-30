"""Pair chat values, results and refusals (W12a, wp4b-pair-chat-api)."""

from __future__ import annotations

import enum
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

CHAT_MESSAGE_SENT = "chat_message_sent"
CHAT_REACTION_ADDED = "chat_reaction_added"

# The list's page bounds: how many items one read returns when none is asked, and at most.
PAGE_DEFAULT = 50
PAGE_MAX = 100


class ChatCode(enum.StrEnum):
    """Stable 409 codes of the chat commands."""

    CHAT_CLOSED = "chat_closed"  # the pact has ended, or the partner is no longer in it


class ChatNotFound(Exception):
    """No such pact or item for this caller: absent, not a current member, a block between the
    two members, or a reaction's target that is not a message. One 404 for every case (AC-X7)."""


class ChatConflict(Exception):
    """A write the pact's state refuses; ``code`` is a ``ChatCode`` value."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True)
class ChatItem:
    """A timeline item as a member reads it. ``body`` is ``None`` for a reaction and for a
    message whose author was erased; ``ref_id`` and ``reaction`` are a reaction's."""

    id: UUID
    kind: str
    actor_id: UUID
    created_at: datetime
    body: str | None
    ref_id: UUID | None
    reaction: str | None


@dataclass(frozen=True, slots=True)
class ChatPage:
    """One page of the thread, oldest first. ``older`` is the cursor for the page before, or
    ``None`` when there is none; ``newer`` is the cursor to poll with for later items."""

    items: Sequence[ChatItem]
    older: str | None
    newer: str | None
