"""The manual check-in routes (W7, wp5-manual-checkin-api; cotraining-D8).

``POST /v1/sessions/{session_id}/start`` and ``/end`` are the owner's: a planned session of a
locked week is started and ended by hand and submitted with no photo (``check_in_mode`` ``manual``,
``snap_count`` 0); a Start on a disputed session is its one re-proof. ``/approve`` and
``/dispute`` (with a reason) are the partner's only: the owner is refused ``owner_cannot_verify``
(AC-5.1). Every route needs a bearer token (router dependency ``current_user``, AC-X8) and depends
on ``require_session_member``, which answers 404 with one body before the request body is read
(AC-X7). A refused command answers 409 with its stable code as ``detail``; each answer is the
session as ``GET /v1/sessions/{session_id}`` shows it.

``POST /v1/sessions/{session_id}/rescue`` (W7c, wp5-rescue-api, AC-5.6) is the partner's claim of
the rescue of their partner's missed session, within ``rescue_window_hours`` of the miss and at
most ``rescues_per_week`` times per pact per week. The answer is the new rescue session, ``due``
at once and owned by the caller, whose ``rescue_of`` is the missed session's id; it is then
started, ended, approved and disputed through the routes above.

The draw at Start (W12a, wp4-session-start-draw; SPEC AC-4.5, AC-4.6): ``/start`` takes an
optional body ``{"planned_minutes": n}``. With it, the API draws the session's snap moments and
stores them server-side, unreadable by this API's login; the answer is the same session view, so
no route, field or log line exposes a moment's time or the number drawn
(``tests/http/test_start_draw_routes.py`` enumerates the response schemas). Without a body the
Start is the manual one above, unchanged. The range of ``planned_minutes`` is the settings' and a
domain refusal (409 ``planned_minutes_out_of_range``, or ``session_too_short``), not a bound here.
"""

from __future__ import annotations

from collections.abc import Awaitable
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict

from cotraining.app.planning.model import PlanningConflict, PlanningNotFound, SessionView
from cotraining.http.deps import (
    NOT_FOUND,
    ContainerDep,
    CurrentUser,
    current_user,
    require_session_member,
)
from cotraining.http.fields import DisputeReason
from cotraining.http.planning import SessionResponse, session_response

router = APIRouter(
    prefix="/v1",
    tags=["checkin"],
    dependencies=[Depends(current_user)],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "not authenticated"},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "service not configured"},
    },
)

_COMMAND_RESPONSES: dict[int | str, dict[str, str]] = {
    status.HTTP_404_NOT_FOUND: {"description": "no such session for this caller"},
    status.HTTP_409_CONFLICT: {"description": "the session state refuses it; detail is the code"},
}


class StartBody(BaseModel):
    """The Start request's planned length in minutes (AC-4.5): the moments are drawn in it."""

    model_config = ConfigDict(extra="forbid")

    planned_minutes: int


class DisputeBody(BaseModel):
    """The partner's reason for disputing the session; a blank reason is refused (409)."""

    model_config = ConfigDict(extra="forbid")

    reason: DisputeReason


async def _answer(call: Awaitable[SessionView]) -> SessionResponse:
    try:
        view = await call
    except PlanningNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND) from None
    except PlanningConflict as err:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=err.code) from None
    return session_response(view)


@router.post(
    "/sessions/{session_id}/start",
    response_model=SessionResponse,
    operation_id="startSession",
    dependencies=[Depends(require_session_member)],
    responses=_COMMAND_RESPONSES,
)
async def start_session(
    session_id: UUID,
    user_id: CurrentUser,
    container: ContainerDep,
    body: StartBody | None = None,
) -> SessionResponse:
    """The owner starts the session, from its slot start until its day ends: ``live``. Without
    a body it is the manual Start, marked ``manual`` with no snap; with ``planned_minutes`` the
    session's snap moments are drawn and kept server-side (AC-4.6). On a disputed session it is
    the one re-proof, always manual (AC-4.15)."""
    planned = None if body is None else body.planned_minutes
    return await _answer(container.checkin.start(user_id, session_id, planned))


@router.post(
    "/sessions/{session_id}/end",
    response_model=SessionResponse,
    operation_id="endSession",
    dependencies=[Depends(require_session_member)],
    responses=_COMMAND_RESPONSES,
)
async def end_session(
    session_id: UUID, user_id: CurrentUser, container: ContainerDep
) -> SessionResponse:
    """The owner ends the live session: ``submitted`` for the partner to verify, or ``missed``
    below ``session_min_minutes``."""
    return await _answer(container.checkin.end(user_id, session_id))


@router.post(
    "/sessions/{session_id}/approve",
    response_model=SessionResponse,
    operation_id="approveSession",
    dependencies=[Depends(require_session_member)],
    responses=_COMMAND_RESPONSES,
)
async def approve_session(
    session_id: UUID, user_id: CurrentUser, container: ContainerDep
) -> SessionResponse:
    """The partner approves the submitted session: ``verified``. Never the owner (AC-5.1)."""
    return await _answer(container.checkin.approve(user_id, session_id))


@router.post(
    "/sessions/{session_id}/dispute",
    response_model=SessionResponse,
    operation_id="disputeSession",
    dependencies=[Depends(require_session_member)],
    responses=_COMMAND_RESPONSES,
)
async def dispute_session(
    session_id: UUID, body: DisputeBody, user_id: CurrentUser, container: ContainerDep
) -> SessionResponse:
    """The partner disputes the submitted session with a reason: ``disputed`` (one re-proof
    left) or, the second time, ``missed``. Never the owner (AC-5.1)."""
    return await _answer(container.checkin.dispute(user_id, session_id, body.reason))


@router.post(
    "/sessions/{session_id}/rescue",
    response_model=SessionResponse,
    operation_id="rescueSession",
    dependencies=[Depends(require_session_member)],
    responses=_COMMAND_RESPONSES,
)
async def rescue_session(
    session_id: UUID, user_id: CurrentUser, container: ContainerDep
) -> SessionResponse:
    """The partner claims the rescue of the missed session: the answer is the new rescue session,
    ``due`` now and the caller's. Never the owner (``owner_cannot_rescue``); refused
    ``no_rescue_available`` once the week's rescues are used and ``window_closed`` after
    ``rescue_window_hours`` (AC-5.6)."""
    return await _answer(container.checkin.rescue(user_id, session_id))
