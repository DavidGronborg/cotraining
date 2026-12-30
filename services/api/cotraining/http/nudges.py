"""Nudges and call-outs (W12a, wp7-triggers-nudges; E7-4, AC-7.4; BRIEF:279).

``POST /v1/pacts/{pact_id}/nudges`` nudges the caller's partner with a preset push: at most
``nudges_per_day`` per partner per day, then 409 ``nudge_limit_reached``. ``POST
/v1/sessions/{session_id}/call-out`` calls out the partner's session: only once it is
``callout_after_minutes`` overdue and not started (409 ``call_out_not_unlocked``), once per session
(409 ``call_out_already_sent``), never one's own (409 ``not_a_partner``). Both limits are enforced
here, on the server. Neither route takes a body: no custom text in this slice (presets only,
DECISIONS W12a), so any JSON sent is ignored. Every route needs a bearer token (``current_user``,
AC-X8) and its membership dependency (``require_member``, ``require_session_member``), which
answers 404 with one body before anything else (AC-X7). The push goes to the outbox only (D6).
"""

from __future__ import annotations

from collections.abc import Awaitable
from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from cotraining.app.notify.model import CALL_OUT
from cotraining.app.notify.service import NudgeView
from cotraining.app.planning.model import PlanningConflict, PlanningNotFound
from cotraining.http.deps import (
    NOT_FOUND,
    ContainerDep,
    CurrentUser,
    current_user,
    require_member,
    require_session_member,
)

router = APIRouter(
    prefix="/v1",
    tags=["nudges"],
    dependencies=[Depends(current_user)],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "not authenticated"},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "service not configured"},
    },
)


class NudgeResponse(BaseModel):
    """A sent nudge or call-out: its id, kind, recipient and instant; never text."""

    id: UUID
    kind: Literal["nudge", "call_out"]
    recipient_id: UUID
    session_id: UUID | None
    sent_at: datetime


async def _answer(call: Awaitable[NudgeView]) -> NudgeResponse:
    try:
        view = await call
    except PlanningNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND) from None
    except PlanningConflict as err:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=err.code) from None
    return NudgeResponse(
        id=view.id,
        kind="call_out" if view.kind == CALL_OUT else "nudge",
        recipient_id=view.recipient_id,
        session_id=view.session_id,
        sent_at=view.sent_at,
    )


@router.post(
    "/pacts/{pact_id}/nudges",
    response_model=NudgeResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="nudgePartner",
    dependencies=[Depends(require_member)],
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "no such pact for this caller"},
        status.HTTP_409_CONFLICT: {
            "description": "refused; detail is the code (nudge_limit_reached, not_a_partner, "
            "pact_not_active)"
        },
    },
)
async def nudge_partner(
    pact_id: UUID, user_id: CurrentUser, container: ContainerDep
) -> NudgeResponse:
    """Nudge the partner of the pact with a preset push (AC-7.4)."""
    return await _answer(container.nudges.nudge(user_id, pact_id))


@router.post(
    "/sessions/{session_id}/call-out",
    response_model=NudgeResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="callOutSession",
    dependencies=[Depends(require_session_member)],
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "no such session for this caller"},
        status.HTTP_409_CONFLICT: {
            "description": "refused; detail is the code (call_out_not_unlocked, "
            "call_out_already_sent, not_a_partner, pact_not_active, week_not_locked)"
        },
    },
)
async def call_out_session(
    session_id: UUID, user_id: CurrentUser, container: ContainerDep
) -> NudgeResponse:
    """Call out the partner's overdue session, once (AC-7.4)."""
    return await _answer(container.nudges.call_out(user_id, session_id))
