"""The planning routes (W6, wp3-planning-api): plan, view and reschedule a pact week's sessions.

Every route needs a bearer token (router dependency ``current_user``, AC-X8). The three
``/v1/pacts/{pact_id}/weeks/...`` routes also depend on ``require_member`` and the three
``/v1/sessions/{session_id}...`` routes on ``require_session_member``; both answer 404 with one
body before the request body is read (AC-X7). A refused command answers 409 with its stable code
as ``detail``. A planned session is addressable by id (``GET /v1/sessions/{session_id}``) for
cotraining-D8's manual check-in, whose start, end, approve and dispute routes are
``cotraining.http.checkin`` (W7); the session and week responses here carry its fields.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from cotraining.app.planning.model import (
    MemberPlanView,
    PlanningConflict,
    PlanningNotFound,
    RescheduleView,
    SessionView,
    WeekView,
)
from cotraining.domain.planning import SlotInput
from cotraining.http.deps import (
    NOT_FOUND,
    ContainerDep,
    CurrentUser,
    current_user,
    require_member,
    require_session_member,
)
from cotraining.http.fields import SlotLabel, SlotTag
from cotraining.settings import DEFAULTS

router = APIRouter(
    prefix="/v1",
    tags=["planning"],
    dependencies=[Depends(current_user)],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "not authenticated"},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "service not configured"},
    },
)

_NOT_FOUND_RESPONSES: dict[int | str, dict[str, str]] = {
    status.HTTP_404_NOT_FOUND: {"description": "no such pact, week or session for this caller"},
}
_COMMAND_RESPONSES: dict[int | str, dict[str, str]] = {
    **_NOT_FOUND_RESPONSES,
    status.HTTP_409_CONFLICT: {"description": "the planning state refuses it; detail is the code"},
}


class SlotRequest(BaseModel):
    """One planned session: an aware start instant, a label and up to ``plan_tags_max`` tags."""

    model_config = ConfigDict(extra="forbid")

    start_at: AwareDatetime
    label: SlotLabel
    tags: Annotated[list[SlotTag], Field(max_length=DEFAULTS.plan_tags_max)] = []


class PlanRequest(BaseModel):
    """The whole plan of the week: exactly the caller's weekly target of slots (AC-3.1)."""

    model_config = ConfigDict(extra="forbid")

    slots: Annotated[list[SlotRequest], Field(max_length=DEFAULTS.weekly_target_range.max)]


class RescheduleBody(BaseModel):
    """Move one of the caller's sessions to a new start in the same pact week (AC-3.4)."""

    model_config = ConfigDict(extra="forbid")

    new_start_at: AwareDatetime


class RescheduleAnswer(BaseModel):
    """The partner's answer to the open request on the session."""

    model_config = ConfigDict(extra="forbid")

    approve: bool


class RescheduleResponse(BaseModel):
    id: UUID
    requested_by: UUID
    new_start_at: datetime
    status: str
    requested_at: datetime
    responded_by: UUID | None
    responded_at: datetime | None


class SessionResponse(BaseModel):
    id: UUID
    pact_id: UUID
    pact_week_id: UUID
    week_start: date
    user_id: UUID
    scheduled_day: date
    slot_start_at: datetime
    status: str
    label: str
    tags: list[str]
    rescheduled_from: datetime | None
    reschedule: RescheduleResponse | None
    # The check-in (cotraining-D8, W7): ``check_in_mode`` is ``manual`` once started by hand.
    started_at: datetime | None
    ended_at: datetime | None
    check_in_mode: str | None
    snap_count: int
    verdict_source: str | None
    verified_at: datetime | None
    missed_reason: str | None
    dispute_reason: str | None
    reproof_count: int
    # The rescue (W7c): the missed session this rescue session rescues; absent or null for a
    # planned session. Optional, so a client built before W7c reads a session unchanged.
    rescue_of: UUID | None = None


class MemberPlanResponse(BaseModel):
    """One member's plan as the caller may see it: the partner's only after the lock."""

    user_id: UUID
    weekly_target: int | None
    planned: bool
    source: str | None
    placed: int | None
    sessions_visible: bool
    sessions: list[SessionResponse]


class WeekResponse(BaseModel):
    pact_id: UUID
    week_id: UUID | None
    week_start: date
    status: str
    locks_at: datetime
    locked_at: datetime | None
    plans: list[MemberPlanResponse]
    closed_at: datetime | None
    streak: int | None
    # The week's rescue sessions (W7c), visible to both members once the week is locked: the
    # missed member approves or disputes a rescue by its id. Optional, so a client built before
    # W7c reads a week unchanged. No schema default on purpose (default_factory, not = []): a
    # literal default makes the generated client type it always present (decision 14).
    rescues: list[SessionResponse] = Field(default_factory=list)


def _reschedule(view: RescheduleView | None) -> RescheduleResponse | None:
    if view is None:
        return None
    return RescheduleResponse(
        id=view.id,
        requested_by=view.requested_by,
        new_start_at=view.new_start_at,
        status=view.status,
        requested_at=view.requested_at,
        responded_by=view.responded_by,
        responded_at=view.responded_at,
    )


def session_response(view: SessionView) -> SessionResponse:
    return SessionResponse(
        id=view.id,
        pact_id=view.pact_id,
        pact_week_id=view.pact_week_id,
        week_start=view.week_start,
        user_id=view.user_id,
        scheduled_day=view.scheduled_day,
        slot_start_at=view.slot_start_at,
        status=view.status,
        label=view.label,
        tags=list(view.tags),
        rescheduled_from=view.rescheduled_from,
        reschedule=_reschedule(view.reschedule),
        started_at=view.started_at,
        ended_at=view.ended_at,
        check_in_mode=view.check_in_mode,
        snap_count=view.snap_count,
        verdict_source=view.verdict_source,
        verified_at=view.verified_at,
        missed_reason=view.missed_reason,
        dispute_reason=view.dispute_reason,
        reproof_count=view.reproof_count,
        rescue_of=view.rescue_of,
    )


def _plan(view: MemberPlanView) -> MemberPlanResponse:
    return MemberPlanResponse(
        user_id=view.user_id,
        weekly_target=view.weekly_target,
        planned=view.planned,
        source=view.source,
        placed=view.placed,
        sessions_visible=view.sessions_visible,
        sessions=[session_response(s) for s in view.sessions],
    )


def week_response(view: WeekView) -> WeekResponse:
    return WeekResponse(
        pact_id=view.pact_id,
        week_id=view.week_id,
        week_start=view.week_start,
        status=view.status,
        locks_at=view.locks_at,
        locked_at=view.locked_at,
        plans=[_plan(p) for p in view.plans],
        closed_at=view.closed_at,
        streak=view.streak,
        rescues=[session_response(r) for r in view.rescues],
    )


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND)


def _conflict(err: PlanningConflict) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=err.code)


# ``/weeks/current`` is declared before ``/weeks/{week_start}``, so ``current`` is never read as
# a date.
@router.get(
    "/pacts/{pact_id}/weeks/current",
    response_model=WeekResponse,
    operation_id="getCurrentWeek",
    dependencies=[Depends(require_member)],
    responses=_COMMAND_RESPONSES,
)
async def get_current_week(
    pact_id: UUID, user_id: CurrentUser, container: ContainerDep
) -> WeekResponse:
    """The pact's current week: its first week until it starts, then the week holding now."""
    try:
        return week_response(await container.planning.current_week(user_id, pact_id))
    except PlanningNotFound:
        raise _not_found() from None
    except PlanningConflict as err:
        raise _conflict(err) from None


@router.get(
    "/pacts/{pact_id}/weeks/{week_start}",
    response_model=WeekResponse,
    operation_id="getWeek",
    dependencies=[Depends(require_member)],
    responses=_NOT_FOUND_RESPONSES,
)
async def get_week(
    pact_id: UUID, week_start: date, user_id: CurrentUser, container: ContainerDep
) -> WeekResponse:
    """One week of the pact (its local Monday). Before the lock the partner's plan shows only
    whether it is set; from the lock both plans are visible to both (AC-3.1)."""
    try:
        return week_response(await container.planning.week(user_id, pact_id, week_start))
    except PlanningNotFound:
        raise _not_found() from None


@router.put(
    "/pacts/{pact_id}/weeks/{week_start}/plan",
    response_model=WeekResponse,
    operation_id="putWeekPlan",
    dependencies=[Depends(require_member)],
    responses=_COMMAND_RESPONSES,
)
async def put_week_plan(
    pact_id: UUID,
    week_start: date,
    body: PlanRequest,
    user_id: CurrentUser,
    container: ContainerDep,
) -> WeekResponse:
    """Set or replace the caller's plan of the week before it locks: exactly the weekly target
    of sessions, in the future, inside the local week, one per day (E3-1, AC-3.1)."""
    slots = [SlotInput(start_at=s.start_at, label=s.label, tags=tuple(s.tags)) for s in body.slots]
    try:
        view = await container.planning.put_plan(user_id, pact_id, week_start, slots)
    except PlanningNotFound:
        raise _not_found() from None
    except PlanningConflict as err:
        raise _conflict(err) from None
    return week_response(view)


@router.get(
    "/sessions/{session_id}",
    response_model=SessionResponse,
    operation_id="getSession",
    dependencies=[Depends(require_session_member)],
    responses=_NOT_FOUND_RESPONSES,
)
async def get_session(
    session_id: UUID, user_id: CurrentUser, container: ContainerDep
) -> SessionResponse:
    """One planned session by id (cotraining-D8: the manual check-in addresses it so)."""
    try:
        return session_response(await container.planning.session(user_id, session_id))
    except PlanningNotFound:
        raise _not_found() from None


@router.post(
    "/sessions/{session_id}/reschedule",
    response_model=SessionResponse,
    operation_id="requestReschedule",
    dependencies=[Depends(require_session_member)],
    responses=_COMMAND_RESPONSES,
)
async def request_reschedule(
    session_id: UUID, body: RescheduleBody, user_id: CurrentUser, container: ContainerDep
) -> SessionResponse:
    """Ask the partner to move one of the caller's sessions of a locked week: before it starts,
    at most ``reschedules_per_user_per_week``, to a future start in the same week (AC-3.4)."""
    try:
        view = await container.planning.request_reschedule(user_id, session_id, body.new_start_at)
    except PlanningNotFound:
        raise _not_found() from None
    except PlanningConflict as err:
        raise _conflict(err) from None
    return session_response(view)


@router.post(
    "/sessions/{session_id}/reschedule/respond",
    response_model=SessionResponse,
    operation_id="respondReschedule",
    dependencies=[Depends(require_session_member)],
    responses=_COMMAND_RESPONSES,
)
async def respond_reschedule(
    session_id: UUID, body: RescheduleAnswer, user_id: CurrentUser, container: ContainerDep
) -> SessionResponse:
    """The partner approves or declines the open request; without an approval in time the
    original start stands (AC-3.4)."""
    try:
        view = await container.planning.respond_reschedule(
            user_id, session_id, approve=body.approve
        )
    except PlanningNotFound:
        raise _not_found() from None
    except PlanningConflict as err:
        raise _conflict(err) from None
    return session_response(view)
