"""The pair chat over plain HTTP (W12a, wp4b-pair-chat-api; E4-11, AC-4.14; SPEC API table).

``GET /v1/pacts/{pact_id}/timeline`` is the thread, oldest first, with an opaque cursor
(``before`` pages back, ``after`` is the polling form; there is no realtime channel before the WP4
gate, D6, cotraining-D10). ``POST /v1/pacts/{pact_id}/timeline/messages`` sends a text message;
``POST /v1/timeline/{item_id}/reactions`` reacts to a message with a closed code (201 for a new
reaction, 200 for the same one again, which writes nothing).

Every route needs a bearer token (router dependency ``current_user``, AC-X8). The pact routes
depend on ``require_member`` and the item route on ``require_timeline_member``; both answer 404
with the one body to a missing pact or item and to a non-member, and the service answers the same
404 to a pair with a block between them (AC-X7, THREAT-MODEL T5). A write the pact refuses (it has
ended, or the partner left) answers 409 ``chat_closed``. Text is at most
``chat_message_max_chars`` after stripping and never empty; an extra field, a NUL character or a
cursor this API did not issue answers 422. Snaps, nudges and system items are later kinds.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field

from cotraining.app.chat.model import ChatConflict, ChatItem, ChatNotFound
from cotraining.domain.chat import InvalidCursor, InvalidMessage, ReactionCode
from cotraining.http.deps import (
    NOT_FOUND,
    ContainerDep,
    CurrentUser,
    current_user,
    require_member,
    require_timeline_member,
)
from cotraining.settings import DEFAULTS

router = APIRouter(
    prefix="/v1",
    tags=["chat"],
    dependencies=[Depends(current_user)],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "not authenticated"},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "service not configured"},
    },
)

_READ_RESPONSES: dict[int | str, dict[str, str]] = {
    status.HTTP_404_NOT_FOUND: {"description": "no such pact for this caller"},
}
_WRITE_RESPONSES: dict[int | str, dict[str, str]] = {
    status.HTTP_404_NOT_FOUND: {"description": "no such pact or message for this caller"},
    status.HTTP_409_CONFLICT: {"description": "the chat is closed; detail is the code"},
}

# A message's text (SPEC:358): stripped by the service, which also refuses a blank one.
MessageText = Annotated[str, Field(min_length=1, max_length=DEFAULTS.chat_message_max_chars)]


class MessageCreate(BaseModel):
    """A text message: the text only."""

    model_config = ConfigDict(extra="forbid")

    text: MessageText


class ReactionCreate(BaseModel):
    """A reaction: one closed code, never text."""

    model_config = ConfigDict(extra="forbid")

    reaction: ReactionCode


class TimelineItemResponse(BaseModel):
    """One item of the thread. ``body`` is a message's text, ``None`` for a reaction and for a
    message whose author's account was deleted; ``ref_id`` and ``reaction`` are a reaction's."""

    id: UUID
    kind: str
    actor_id: UUID
    created_at: datetime
    body: str | None
    ref_id: UUID | None
    reaction: str | None


class TimelinePageResponse(BaseModel):
    """One page of the thread, oldest first: ``older`` pages back (``before``), ``newer`` polls
    for later items (``after``)."""

    items: list[TimelineItemResponse]
    older: str | None
    newer: str | None


def _item(view: ChatItem) -> TimelineItemResponse:
    return TimelineItemResponse(
        id=view.id,
        kind=view.kind,
        actor_id=view.actor_id,
        created_at=view.created_at,
        body=view.body,
        ref_id=view.ref_id,
        reaction=view.reaction,
    )


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND)


def _conflict(err: ChatConflict) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=err.code)


def _invalid(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)


@router.get(
    "/pacts/{pact_id}/timeline",
    response_model=TimelinePageResponse,
    operation_id="getTimeline",
    dependencies=[Depends(require_member)],
    responses={
        **_READ_RESPONSES,
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "a malformed cursor"},
    },
)
async def get_timeline(
    pact_id: UUID,
    user_id: CurrentUser,
    container: ContainerDep,
    before: Annotated[str | None, Query()] = None,
    after: Annotated[str | None, Query()] = None,
    limit: Annotated[int | None, Query()] = None,
) -> TimelinePageResponse:
    """The pact's thread, oldest first: the newest page, the page ``before`` a cursor, or the
    items ``after`` one."""
    try:
        page = await container.chat.page(user_id, pact_id, before=before, after=after, limit=limit)
    except ChatNotFound:
        raise _not_found() from None
    except InvalidCursor:
        raise _invalid("invalid_cursor") from None
    return TimelinePageResponse(
        items=[_item(v) for v in page.items], older=page.older, newer=page.newer
    )


@router.post(
    "/pacts/{pact_id}/timeline/messages",
    response_model=TimelineItemResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="sendMessage",
    dependencies=[Depends(require_member)],
    responses=_WRITE_RESPONSES,
)
async def send_message(
    pact_id: UUID, body: MessageCreate, user_id: CurrentUser, container: ContainerDep
) -> TimelineItemResponse:
    """Send a text message to the pact's thread."""
    try:
        return _item(await container.chat.send(user_id, pact_id, body.text))
    except ChatNotFound:
        raise _not_found() from None
    except ChatConflict as err:
        raise _conflict(err) from None
    except InvalidMessage:
        raise _invalid("invalid_message") from None


@router.post(
    "/timeline/{item_id}/reactions",
    response_model=TimelineItemResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="addReaction",
    dependencies=[Depends(require_timeline_member)],
    responses={
        status.HTTP_200_OK: {
            "description": "the same reaction again: nothing written",
            "model": TimelineItemResponse,
        },
        **_WRITE_RESPONSES,
    },
)
async def add_reaction(
    item_id: UUID,
    body: ReactionCreate,
    response: Response,
    user_id: CurrentUser,
    container: ContainerDep,
) -> TimelineItemResponse:
    """React to a message with a closed code."""
    try:
        view, created = await container.chat.react(user_id, item_id, body.reaction)
    except ChatNotFound:
        raise _not_found() from None
    except ChatConflict as err:
        raise _conflict(err) from None
    if not created:
        response.status_code = status.HTTP_200_OK
    return _item(view)
