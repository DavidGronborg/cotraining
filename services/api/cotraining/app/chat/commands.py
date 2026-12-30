"""The pair chat's commands and reads (W12a, wp4b-pair-chat-api; E4-11, AC-4.14).

``ChatService.send`` adds a member's text message to the pact's thread, ``react`` a member's
closed reaction code to a message, ``page`` reads the thread oldest first with an opaque cursor,
and ``can_see_item`` is the ``/v1/timeline/{item_id}`` dependency's question.

Who may read: a current member of the pact who is not in a block with the other member, also
after the pact has completed or ended (its history). Who may write: the same, while the pact is
pending, active or paused and the partner is still a current member; otherwise 409
``chat_closed``. A block ends the chat for both at once (THREAT-MODEL T5, W10 decisions 17 and
19): the blocker has left the pact (``left_at``), and the blocked person, who is still a current
member, is refused through ``TrustStore.blocked_between``; either answers the one 404 (AC-X7).

Each write is one ``run_command`` with one event whose payload holds ids and codes, never the
text (ARCHITECTURE 7): ``chat_message_sent`` and ``chat_reaction_added``. A write locks the pact
row before it reads membership and block state, so a send racing a block either commits first or
sees the ended pact (the block locks pacts first and never holds an item). A repeated reaction
writes nothing and answers the first one. No outbox row: push for a chat message is a follow-up
(``wp7-triggers-nudges``, D6).
"""

from __future__ import annotations

from collections.abc import Callable
from uuid import UUID

from cotraining.app.chat.model import (
    CHAT_MESSAGE_SENT,
    CHAT_REACTION_ADDED,
    PAGE_DEFAULT,
    PAGE_MAX,
    ChatCode,
    ChatConflict,
    ChatItem,
    ChatNotFound,
    ChatPage,
)
from cotraining.app.events import JsonValue, NewEvent, run_command
from cotraining.app.ports import (
    ChatItemRecord,
    Clock,
    IdSource,
    PactMemberRecord,
    PactRecord,
    UnitOfWork,
)
from cotraining.domain.chat import (
    InvalidCursor,
    ReactionCode,
    TimelineKind,
    can_write,
    clamp_limit,
    decode_cursor,
    encode_cursor,
    normalise_text,
)
from cotraining.settings import Settings


class _Duplicate(Exception):
    """Raised inside the handler when the member already gave the message this reaction."""


def _view(item: ChatItemRecord) -> ChatItem:
    return ChatItem(
        id=item.id,
        kind=item.kind,
        actor_id=item.actor_id,
        created_at=item.created_at,
        body=item.body,
        ref_id=item.ref_id,
        reaction=item.reaction,
    )


def _event(kind: str, item: ChatItemRecord, **payload: JsonValue) -> NewEvent:
    body: dict[str, JsonValue] = {
        "pact_id": str(item.pact_id),
        "user_id": str(item.actor_id),
        "item_id": str(item.id),
    }
    body.update(payload)
    return NewEvent(type=kind, pact_id=item.pact_id, actor_id=item.actor_id, payload=body)


async def _access(
    uow: UnitOfWork, user_id: UUID, pact_id: UUID, *, lock: bool
) -> tuple[PactRecord, PactMemberRecord | None]:
    """The pact and the partner's member row (``None`` before anyone joined) for a caller who
    may read the chat; ``ChatNotFound`` otherwise. With ``lock`` the pact row is locked first."""
    pacts = uow.pacts
    pact = await (pacts.lock_pact(pact_id) if lock else pacts.get_pact(pact_id))
    if pact is None or await pacts.find_membership(pact_id, user_id) is None:
        raise ChatNotFound
    partner = next((m for m in await pacts.members(pact_id) if m.user_id != user_id), None)
    if partner is not None and await uow.trust.blocked_between(user_id, partner.user_id):
        raise ChatNotFound
    return pact, partner


def _require_writable(pact: PactRecord, partner: PactMemberRecord | None) -> None:
    if not can_write(pact.status) or partner is None or partner.left_at is not None:
        raise ChatConflict(ChatCode.CHAT_CLOSED.value)


class ChatService:
    """The pair chat over plain HTTP: send, react, read (AC-4.14)."""

    def __init__(
        self,
        *,
        uow_factory: Callable[[], UnitOfWork],
        clock: Clock,
        ids: IdSource,
        settings: Settings,
    ) -> None:
        self._uow_factory = uow_factory
        self._clock = clock
        self._ids = ids
        self._settings = settings

    async def send(self, user_id: UUID, pact_id: UUID, text: str) -> ChatItem:
        """Add a text message: one ``timeline_items`` row and one ``chat_message_sent`` event."""
        item_id = self._ids.new_id()

        async def handler(uow: UnitOfWork) -> tuple[ChatItem, NewEvent]:
            pact, partner = await _access(uow, user_id, pact_id, lock=True)
            _require_writable(pact, partner)
            body = normalise_text(text, self._settings.chat_message_max_chars)
            item = await uow.chat.insert_message(item_id, pact_id, user_id, body, self._clock.now())
            return _view(item), _event(CHAT_MESSAGE_SENT, item)

        view, _ = await run_command(self._uow_factory, self._clock, handler)
        return view

    async def react(
        self, user_id: UUID, item_id: UUID, code: ReactionCode
    ) -> tuple[ChatItem, bool]:
        """React to a message with ``code``; the reaction and whether this call created it.

        A new reaction writes one row and one ``chat_reaction_added`` event. The same member's
        same code on the same message again writes nothing and answers the first reaction, also
        when this call lost the insert race to it. A target that is not a message answers 404."""
        reaction_id = self._ids.new_id()

        async def handler(uow: UnitOfWork) -> tuple[ChatItem, NewEvent]:
            target = await uow.chat.get(item_id)
            if target is None or target.kind != TimelineKind.MESSAGE.value:
                raise ChatNotFound
            pact, partner = await _access(uow, user_id, target.pact_id, lock=True)
            _require_writable(pact, partner)
            if await uow.chat.find_reaction(item_id, user_id, code.value) is not None:
                raise _Duplicate
            item = await uow.chat.insert_reaction(
                reaction_id, target.pact_id, user_id, item_id, code.value, self._clock.now()
            )
            if item is None:
                raise _Duplicate  # lost a race with the same member's concurrent reaction
            event = _event(CHAT_REACTION_ADDED, item, ref_id=str(item_id), reaction=code.value)
            return _view(item), event

        try:
            view, _ = await run_command(self._uow_factory, self._clock, handler)
        except _Duplicate:
            async with self._uow_factory() as uow:
                found = await uow.chat.find_reaction(item_id, user_id, code.value)
            if found is None:  # never: a reaction is not deleted
                raise ChatNotFound from None
            return _view(found), False
        return view, True

    async def page(
        self,
        user_id: UUID,
        pact_id: UUID,
        *,
        before: str | None = None,
        after: str | None = None,
        limit: int | None = None,
    ) -> ChatPage:
        """One page of the thread, oldest first; no event.

        No cursor: the newest items. ``before``: the items older than that cursor. ``after``: the
        items newer than it, oldest first (the polling form; there is no realtime channel yet).
        ``before`` and ``after`` together, or a cursor this API did not issue, raise
        ``InvalidCursor``. ``older`` is the cursor of the page before (newest and ``before``
        forms only), ``newer`` the cursor to poll with."""
        if before is not None and after is not None:
            raise InvalidCursor("before and after are exclusive")
        before_seq = None if before is None else decode_cursor(before)
        after_seq = None if after is None else decode_cursor(after)
        size = clamp_limit(limit, default=PAGE_DEFAULT, maximum=PAGE_MAX)
        async with self._uow_factory() as uow:
            await _access(uow, user_id, pact_id, lock=False)
            rows = list(
                await uow.chat.page(
                    pact_id, before_seq=before_seq, after_seq=after_seq, limit=size + 1
                )
            )
        older: str | None = None
        if after_seq is not None:
            rows = rows[:size]
        elif len(rows) > size:
            rows = rows[1:]
            older = encode_cursor(rows[0].seq)
        if rows:
            newer: str | None = encode_cursor(rows[-1].seq)
        else:
            newer = after
        return ChatPage(items=[_view(r) for r in rows], older=older, newer=newer)

    async def can_see_item(self, user_id: UUID, item_id: UUID) -> bool:
        """The ``/v1/timeline/{item_id}`` dependency's question (AC-X7): the item exists and the
        caller may read its pact's chat."""
        async with self._uow_factory() as uow:
            item = await uow.chat.get(item_id)
            if item is None:
                return False
            try:
                await _access(uow, user_id, item.pact_id, lock=False)
            except ChatNotFound:
                return False
        return True
