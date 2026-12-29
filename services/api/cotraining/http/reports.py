"""``/v1/reports``: a member files a report (W10, wp9-report-block-admin; AC-9.1).

Bearer token (router dependency ``current_user``, AC-X8). The body is a target kind, the target's
id and a reason code; there is no free-text field, and an extra field answers 422 (THREAT-MODEL
T13). A target the caller cannot reach answers 404 with the shared body (AC-X7). The report lands
in the admin queue; the answer is 202 with its id.
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict

from cotraining.app.trust.model import ReportTargetNotFound
from cotraining.domain.trust import ReportReason, ReportTargetKind
from cotraining.http.deps import NOT_FOUND, ContainerDep, CurrentUser, current_user

router = APIRouter(
    prefix="/v1/reports",
    tags=["reports"],
    dependencies=[Depends(current_user)],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "not authenticated"},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "service not configured"},
    },
)


class ReportCreate(BaseModel):
    """What is reported and why: codes and an id, never text."""

    model_config = ConfigDict(extra="forbid")

    target_kind: ReportTargetKind
    target_id: UUID
    reason: ReportReason


class ReportReceiptResponse(BaseModel):
    id: UUID


@router.post(
    "",
    response_model=ReportReceiptResponse,
    status_code=status.HTTP_202_ACCEPTED,
    operation_id="fileReport",
    responses={status.HTTP_404_NOT_FOUND: {"description": "no such target for this caller"}},
)
async def file_report(
    body: ReportCreate, user_id: CurrentUser, container: ContainerDep
) -> ReportReceiptResponse:
    """Report the pact partner (``profile``) or a partner's checked-in session (``session``)."""
    try:
        receipt = await container.reports.file(
            user_id, body.target_kind, body.target_id, body.reason
        )
    except ReportTargetNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND) from None
    return ReportReceiptResponse(id=receipt.id)
