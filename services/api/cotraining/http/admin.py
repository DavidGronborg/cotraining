"""``/v1/admin``: the admin queue (W10, wp9-report-block-admin; AC-9.1, ARCHITECTURE 6).

Every route depends on ``cotraining.http.deps.require_admin`` (router dependency): without a valid
admin token, a member token and an expired admin token included, every route answers 404 with the
shared body, never 401 or 403, so the surface is not revealed (``tests/http/test_admin_routes.py``
enumerates the routes). The queue shows metadata only: no name, no text, no media. A refused
command answers 409 with its code as ``detail``.

``GET /v1/admin/metrics`` (W12b, wp10-admin-metrics-crash; AC-10.2) answers the beta metrics as
counts and rates only: a closed response whose strings are an instant or a fixed basis or reason
code, never an id, a name or any text. Metrics that need push or snaps answer
``available: false``. Without a wired ``MetricsService`` it answers 503.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict

from cotraining.app.metrics import MetricsService
from cotraining.app.trust.model import AdminReportView, ReportNotFound, TrustConflict
from cotraining.composition import Container
from cotraining.domain.metrics import BetaMetrics, Metric
from cotraining.domain.trust import ReportOutcome
from cotraining.http.deps import NOT_FOUND, AdminUser, ContainerDep, require_admin

router = APIRouter(
    prefix="/v1/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin)],
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "not found, or no admin claim"},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "service not configured"},
    },
)

_CONFLICT: dict[int | str, dict[str, str]] = {
    status.HTTP_409_CONFLICT: {"description": "the report's state refuses it; detail is the code"},
}


class AdminReportResponse(BaseModel):
    id: UUID
    target_kind: str
    target_id: UUID
    pact_id: UUID | None
    reason: str
    status: str
    created_at: datetime
    due_at: datetime
    overdue: bool
    on_hold: bool
    closed_at: datetime | None
    outcome: str | None


class ReportClose(BaseModel):
    model_config = ConfigDict(extra="forbid")

    outcome: ReportOutcome


def _response(view: AdminReportView) -> AdminReportResponse:
    return AdminReportResponse(
        id=view.id,
        target_kind=view.target_kind,
        target_id=view.target_id,
        pact_id=view.pact_id,
        reason=view.reason,
        status=view.status,
        created_at=view.created_at,
        due_at=view.due_at,
        overdue=view.overdue,
        on_hold=view.on_hold,
        closed_at=view.closed_at,
        outcome=view.outcome,
    )


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND)


def _conflict(err: TrustConflict) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=err.code)


@router.get("/reports", response_model=list[AdminReportResponse], operation_id="listAdminReports")
async def list_reports(_admin: AdminUser, container: ContainerDep) -> list[AdminReportResponse]:
    """Open reports first, oldest due first, then closed ones; ``overdue`` past the 24 hours."""
    return [_response(v) for v in await container.admin.queue()]


@router.get(
    "/reports/{report_id}", response_model=AdminReportResponse, operation_id="getAdminReport"
)
async def get_report(
    report_id: UUID, _admin: AdminUser, container: ContainerDep
) -> AdminReportResponse:
    """One report's metadata."""
    try:
        return _response(await container.admin.get(report_id))
    except ReportNotFound:
        raise _not_found() from None


@router.post(
    "/reports/{report_id}/close",
    response_model=AdminReportResponse,
    operation_id="closeAdminReport",
    responses=_CONFLICT,
)
async def close_report(
    report_id: UUID, body: ReportClose, admin_id: AdminUser, container: ContainerDep
) -> AdminReportResponse:
    """Close an open report with an outcome."""
    try:
        return _response(await container.admin.close(admin_id, report_id, body.outcome))
    except ReportNotFound:
        raise _not_found() from None
    except TrustConflict as err:
        raise _conflict(err) from None


@router.post(
    "/reports/{report_id}/legal-hold",
    response_model=AdminReportResponse,
    operation_id="placeLegalHold",
    responses=_CONFLICT,
)
async def place_hold(
    report_id: UUID, admin_id: AdminUser, container: ContainerDep
) -> AdminReportResponse:
    """Freeze the report's target (a legal hold)."""
    try:
        return _response(await container.admin.place_hold(admin_id, report_id))
    except ReportNotFound:
        raise _not_found() from None
    except TrustConflict as err:
        raise _conflict(err) from None


@router.post(
    "/reports/{report_id}/legal-hold/release",
    response_model=AdminReportResponse,
    operation_id="releaseLegalHold",
    responses=_CONFLICT,
)
async def release_hold(
    report_id: UUID, admin_id: AdminUser, container: ContainerDep
) -> AdminReportResponse:
    """Release the legal hold on the report's target."""
    try:
        return _response(await container.admin.release_hold(admin_id, report_id))
    except ReportNotFound:
        raise _not_found() from None
    except TrustConflict as err:
        raise _conflict(err) from None


class MetricResponse(BaseModel):
    """One beta metric: a rate and its counts, or ``available: false`` and the reason."""

    model_config = ConfigDict(extra="forbid")

    available: bool
    rate: float | None
    numerator: int | None
    denominator: int | None
    basis: str
    reason: str | None


class AdminMetricsResponse(BaseModel):
    """The AC-10.2 beta metrics, all-time as of ``as_of``: counts and rates only."""

    model_config = ConfigDict(extra="forbid")

    as_of: datetime
    verified_sessions_per_pact_week: MetricResponse
    pact_week_success_rate: MetricResponse
    week4_pact_survival: MetricResponse
    invite_conversion: MetricResponse
    rescue_rate: MetricResponse
    renewal_rate: MetricResponse
    nudge_conversion: MetricResponse
    snap_set_completion: MetricResponse
    median_time_to_verify_seconds: float | None
    verify_sample_count: int
    verify_partner_count: int
    verify_auto_count: int


def _metric(metric: Metric) -> MetricResponse:
    return MetricResponse(
        available=metric.available,
        rate=metric.rate,
        numerator=metric.numerator,
        denominator=metric.denominator,
        basis=metric.basis,
        reason=metric.reason,
    )


def _metrics_response(metrics: BetaMetrics) -> AdminMetricsResponse:
    return AdminMetricsResponse(
        as_of=metrics.as_of,
        verified_sessions_per_pact_week=_metric(metrics.verified_sessions_per_pact_week),
        pact_week_success_rate=_metric(metrics.pact_week_success_rate),
        week4_pact_survival=_metric(metrics.week4_pact_survival),
        invite_conversion=_metric(metrics.invite_conversion),
        rescue_rate=_metric(metrics.rescue_rate),
        renewal_rate=_metric(metrics.renewal_rate),
        nudge_conversion=_metric(metrics.nudge_conversion),
        snap_set_completion=_metric(metrics.snap_set_completion),
        median_time_to_verify_seconds=metrics.median_time_to_verify_seconds,
        verify_sample_count=metrics.verify_sample_count,
        verify_partner_count=metrics.verify_partner_count,
        verify_auto_count=metrics.verify_auto_count,
    )


def _metrics(container: Container) -> MetricsService:
    if container.metrics is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="service unavailable"
        )
    return container.metrics


@router.get("/metrics", response_model=AdminMetricsResponse, operation_id="getAdminMetrics")
async def get_metrics(_admin: AdminUser, container: ContainerDep) -> AdminMetricsResponse:
    """The beta metrics (AC-10.2): counts and rates only; push and snap metrics not available."""
    return _metrics_response(await _metrics(container).read())
