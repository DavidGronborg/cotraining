"""The media routes (W14a, wp4-media-pipeline; SPEC API table: AC-4.1, AC-4.2, AC-4.4).

``POST /v1/media/upload-url`` gives the owner of a live camera session a short-lived URL to PUT
one snap image straight to storage (the bytes never pass through the API, AC-4.1), with the
headers the PUT needs. ``POST /v1/media/{snap_id}/complete`` says the PUT is done: the API looks
at the stored blob, rejects a bad one (422 with the code) and otherwise queues it for processing.
``GET /v1/media/{snap_id}/url?rendition=display|thumb`` signs a read URL of a ready snap's
rendition for a member of the session's pact (AC-4.4), with the snap's ``side`` so a client may
treat the back image apart (THREAT-MODEL T1, DECISIONS W14a item 2).

Every route needs a bearer token (router dependency ``current_user``, AC-X8); the two
``{snap_id}`` routes also depend on ``require_snap_member``: 404 with the one body for a missing
snap and for a caller who may not see it (AC-X7). Upload and complete are the owner's alone (the
same 404 otherwise). Without a storage account the routes answer 503. Responses are not cached
(``Cache-Control: no-store``): they hold signed URLs.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field

from cotraining.app.snaps.commands import SnapService
from cotraining.app.snaps.model import SnapConflict, SnapNotFound, SnapRefused
from cotraining.domain.snaps import Rendition, SnapSide, max_snap_bytes
from cotraining.http.deps import (
    NOT_FOUND,
    ContainerDep,
    CurrentUser,
    current_user,
    require_snap_member,
)
from cotraining.http.fields import ShortText
from cotraining.settings import DEFAULTS

router = APIRouter(
    prefix="/v1/media",
    tags=["media"],
    dependencies=[Depends(current_user)],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "not authenticated"},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "storage not configured"},
    },
)

_NO_STORE = "no-store"


class UploadUrlRequest(BaseModel):
    """One snap to upload: the live session, which camera, and what the client will PUT."""

    model_config = ConfigDict(extra="forbid")

    session_id: UUID
    side: SnapSide
    content_type: ShortText
    byte_size: Annotated[int, Field(ge=1, le=max_snap_bytes(DEFAULTS))]


class UploadUrlResponse(BaseModel):
    """Where to PUT the image, until when, and the headers to send with it."""

    snap_id: UUID
    url: str
    expires_at: datetime
    blob_headers: dict[str, str]


class SnapStatusResponse(BaseModel):
    """A snap's status after ``complete``: ``uploaded`` (queued for processing) or later."""

    snap_id: UUID
    status: str


class SnapUrlResponse(BaseModel):
    """A short-lived read URL of one rendition, and the snap's side (``front`` or ``back``)."""

    url: str
    expires_at: datetime
    side: str


def _service(container: ContainerDep) -> SnapService:
    if container.snaps is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="service unavailable"
        )
    return container.snaps


Snaps = Annotated[SnapService, Depends(_service)]


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND)


def _no_store(response: Response) -> None:
    response.headers["Cache-Control"] = _NO_STORE


def _headers(headers: Mapping[str, str]) -> dict[str, str]:
    return dict(headers)


@router.post(
    "/upload-url",
    response_model=UploadUrlResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="createUploadUrl",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "no such session of the caller"},
        status.HTTP_409_CONFLICT: {"description": "the session takes no snap now; the code"},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "type or size refused; the code"},
    },
)
async def create_upload_url(
    body: UploadUrlRequest, response: Response, user_id: CurrentUser, snaps: Snaps
) -> UploadUrlResponse:
    """An upload URL for one new snap of the caller's live camera session."""
    _no_store(response)
    try:
        intent = await snaps.request_upload(
            user_id, body.session_id, body.side, body.content_type, body.byte_size
        )
    except SnapNotFound:
        raise _not_found() from None
    except SnapConflict as err:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=err.code) from None
    except SnapRefused as err:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=err.code
        ) from None
    return UploadUrlResponse(
        snap_id=intent.snap_id,
        url=intent.url,
        expires_at=intent.expires_at,
        blob_headers=_headers(intent.headers),
    )


@router.post(
    "/{snap_id}/complete",
    response_model=SnapStatusResponse,
    operation_id="completeUpload",
    dependencies=[Depends(require_snap_member)],
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "no such snap of the caller"},
        status.HTTP_409_CONFLICT: {
            "description": "nothing uploaded yet, or the upload URL expired; the code"
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "the upload was refused; the code"},
    },
)
async def complete_upload(
    snap_id: UUID, response: Response, user_id: CurrentUser, snaps: Snaps
) -> SnapStatusResponse:
    """The PUT is done: check the stored image and queue it for processing."""
    _no_store(response)
    try:
        state = await snaps.complete(user_id, snap_id)
    except SnapNotFound:
        raise _not_found() from None
    except SnapConflict as err:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=err.code) from None
    except SnapRefused as err:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=err.code
        ) from None
    return SnapStatusResponse(snap_id=state.snap_id, status=state.status)


@router.get(
    "/{snap_id}/url",
    response_model=SnapUrlResponse,
    operation_id="getSnapUrl",
    dependencies=[Depends(require_snap_member)],
    responses={status.HTTP_404_NOT_FOUND: {"description": "no ready snap for this caller"}},
)
async def get_snap_url(
    snap_id: UUID,
    response: Response,
    user_id: CurrentUser,
    snaps: Snaps,
    rendition: Annotated[Rendition, Query()] = Rendition.DISPLAY,
) -> SnapUrlResponse:
    """A read URL of a ready snap's rendition, for a member of its pact."""
    _no_store(response)
    try:
        url = await snaps.read_url(user_id, snap_id, rendition)
    except SnapNotFound:
        raise _not_found() from None
    return SnapUrlResponse(url=url.url, expires_at=url.expires_at, side=url.side)
