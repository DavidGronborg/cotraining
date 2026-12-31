"""``/v1/pacts``: create, read, invite, sign, pause, resume, leave and renew (W4, wp2-pact-api),
and block (W10, wp9-report-block-admin; AC-9.1).

Every route needs a bearer token (router dependency ``current_user``, AC-X8), and every
``/{pact_id}`` route also depends on ``require_member``, which answers 404 to a caller who is not
a current member before the body is read (AC-X7). A refused transition answers 409 with the
refusal's stable code as ``detail`` (W4 decision 6). No pause model has a reason field (AC-2.4).
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, Field

from cotraining.app.pact.model import IssuedInvite, PactConflict, PactNotFound, PactView
from cotraining.http.deps import NOT_FOUND, ContainerDep, CurrentUser, current_user, require_member
from cotraining.http.fields import ConsentVersion, LocaleCode
from cotraining.settings import DEFAULTS

router = APIRouter(
    prefix="/v1/pacts",
    tags=["pacts"],
    dependencies=[Depends(current_user)],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "not authenticated"},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "service not configured"},
    },
)

_MEMBER_RESPONSES: dict[int | str, dict[str, str]] = {
    status.HTTP_404_NOT_FOUND: {"description": "no such pact for this caller"},
}
_TRANSITION_RESPONSES: dict[int | str, dict[str, str]] = {
    **_MEMBER_RESPONSES,
    status.HTTP_409_CONFLICT: {"description": "the pact's state refuses it; detail is the code"},
}

_LENGTH = DEFAULTS.pact_length_weeks_range
_TARGET = DEFAULTS.weekly_target_range
LengthWeeks = Annotated[int, Field(ge=_LENGTH.min, le=_LENGTH.max)]
WeeklyTarget = Annotated[int, Field(ge=_TARGET.min, le=_TARGET.max)]
ForfeitText = Annotated[str, Field(min_length=1, max_length=DEFAULTS.forfeit_text_max_chars)]


class PactCreate(BaseModel):
    """The proposed terms. Each member sets their own weekly target when signing."""

    model_config = ConfigDict(extra="forbid")

    length_weeks: LengthWeeks = DEFAULTS.pact_length_weeks_default
    forfeit_text: ForfeitText | None = None


class PactSign(BaseModel):
    """Accept the terms with this member's weekly target (AC-2.3), and the version and locale of
    the partner receive-consent text the signer read (AC-2.3, THREAT-MODEL T8; W15a decision 4)."""

    model_config = ConfigDict(extra="forbid")

    weekly_target: WeeklyTarget
    consent_version: ConsentVersion
    consent_locale: LocaleCode


class MemberResponse(BaseModel):
    user_id: UUID
    display_name: str | None
    joined_at: datetime
    signed_at: datetime | None
    weekly_target: int | None
    left_at: datetime | None


class PactResponse(BaseModel):
    id: UUID
    status: str
    created_by: UUID
    created_at: datetime
    timezone: str
    length_weeks: int
    forfeit_text: str | None
    starts_on: date | None
    ends_at: datetime | None
    activated_at: datetime | None
    pause_requested_by: UUID | None
    paused_until: datetime | None
    renewed_at: datetime | None
    renewed_from: UUID | None
    members: list[MemberResponse]


class InviteResponse(BaseModel):
    """The code, shown once; the invite page is ``/i/{code}`` (W5)."""

    code: str
    expires_at: datetime


def pact_response(view: PactView) -> PactResponse:
    return PactResponse(
        id=view.id,
        status=view.status,
        created_by=view.created_by,
        created_at=view.created_at,
        timezone=view.timezone,
        length_weeks=view.length_weeks,
        forfeit_text=view.forfeit_text,
        starts_on=view.starts_on,
        ends_at=view.ends_at,
        activated_at=view.activated_at,
        pause_requested_by=view.pause_requested_by,
        paused_until=view.paused_until,
        renewed_at=view.renewed_at,
        renewed_from=view.renewed_from,
        members=[
            MemberResponse(
                user_id=m.user_id,
                display_name=m.display_name,
                joined_at=m.joined_at,
                signed_at=m.signed_at,
                weekly_target=m.weekly_target,
                left_at=m.left_at,
            )
            for m in view.members
        ],
    )


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND)


def _conflict(err: PactConflict) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=err.code)


@router.post(
    "",
    response_model=PactResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="createPact",
    responses={status.HTTP_409_CONFLICT: {"description": "terms refused"}},
)
async def create_pact(
    body: PactCreate, user_id: CurrentUser, container: ContainerDep
) -> PactResponse:
    """Propose a pact; the caller is its first member and invites the partner next."""
    try:
        view = await container.pacts.create(user_id, body.length_weeks, body.forfeit_text)
    except PactNotFound:
        raise _not_found() from None
    except PactConflict as err:
        raise _conflict(err) from None
    return pact_response(view)


@router.get("", response_model=list[PactResponse], operation_id="listPacts")
async def list_pacts(user_id: CurrentUser, container: ContainerDep) -> list[PactResponse]:
    """The pacts the caller is a current member of."""
    return [pact_response(v) for v in await container.pacts.list_for(user_id)]


@router.get(
    "/{pact_id}",
    response_model=PactResponse,
    operation_id="getPact",
    dependencies=[Depends(require_member)],
    responses=_MEMBER_RESPONSES,
)
async def get_pact(pact_id: UUID, user_id: CurrentUser, container: ContainerDep) -> PactResponse:
    """One pact and its members."""
    try:
        return pact_response(await container.pacts.get(user_id, pact_id))
    except PactNotFound:
        raise _not_found() from None


@router.post(
    "/{pact_id}/invites",
    response_model=InviteResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="issueInvite",
    dependencies=[Depends(require_member)],
    responses=_TRANSITION_RESPONSES,
)
async def issue_invite(
    pact_id: UUID, user_id: CurrentUser, container: ContainerDep
) -> InviteResponse:
    """A single-use invite code for the partner, valid ``invite_days``."""
    try:
        issued: IssuedInvite = await container.pacts.issue_invite(user_id, pact_id)
    except PactNotFound:
        raise _not_found() from None
    except PactConflict as err:
        raise _conflict(err) from None
    return InviteResponse(code=issued.code, expires_at=issued.expires_at)


@router.post(
    "/{pact_id}/sign",
    response_model=PactResponse,
    operation_id="signPact",
    dependencies=[Depends(require_member)],
    responses=_TRANSITION_RESPONSES,
)
async def sign_pact(
    pact_id: UUID, body: PactSign, user_id: CurrentUser, container: ContainerDep
) -> PactResponse:
    """Accept the terms; the pact becomes active when both members have signed (AC-2.3). The
    sign event records the receive-consent text version and locale (T8)."""
    try:
        signed = await container.pacts.sign(
            user_id,
            pact_id,
            body.weekly_target,
            consent_version=body.consent_version,
            consent_locale=body.consent_locale,
        )
        return pact_response(signed)
    except PactNotFound:
        raise _not_found() from None
    except PactConflict as err:
        raise _conflict(err) from None


@router.post(
    "/{pact_id}/pause",
    response_model=PactResponse,
    operation_id="requestPause",
    dependencies=[Depends(require_member)],
    responses=_TRANSITION_RESPONSES,
)
async def request_pause(
    pact_id: UUID, user_id: CurrentUser, container: ContainerDep
) -> PactResponse:
    """Ask the partner for a pause of up to ``pause_max_days``. No reason is asked (AC-2.4)."""
    try:
        return pact_response(await container.pacts.request_pause(user_id, pact_id))
    except PactNotFound:
        raise _not_found() from None
    except PactConflict as err:
        raise _conflict(err) from None


@router.post(
    "/{pact_id}/pause/respond",
    response_model=PactResponse,
    operation_id="consentPause",
    dependencies=[Depends(require_member)],
    responses=_TRANSITION_RESPONSES,
)
async def consent_pause(
    pact_id: UUID, user_id: CurrentUser, container: ContainerDep
) -> PactResponse:
    """The partner consents to the requested pause (AC-2.4)."""
    try:
        return pact_response(await container.pacts.consent_pause(user_id, pact_id))
    except PactNotFound:
        raise _not_found() from None
    except PactConflict as err:
        raise _conflict(err) from None


@router.post(
    "/{pact_id}/pause/resume",
    response_model=PactResponse,
    operation_id="resumePact",
    dependencies=[Depends(require_member)],
    responses=_TRANSITION_RESPONSES,
)
async def resume_pact(pact_id: UUID, user_id: CurrentUser, container: ContainerDep) -> PactResponse:
    """End a pause early."""
    try:
        return pact_response(await container.pacts.resume(user_id, pact_id))
    except PactNotFound:
        raise _not_found() from None
    except PactConflict as err:
        raise _conflict(err) from None


@router.post(
    "/{pact_id}/leave",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    operation_id="leavePact",
    dependencies=[Depends(require_member)],
    responses=_TRANSITION_RESPONSES,
)
async def leave_pact(pact_id: UUID, user_id: CurrentUser, container: ContainerDep) -> Response:
    """Leave at once: no consent and no reason (THREAT-MODEL T3). The pact ends."""
    try:
        await container.pacts.leave(user_id, pact_id)
    except PactNotFound:
        raise _not_found() from None
    except PactConflict as err:
        raise _conflict(err) from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{pact_id}/block",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    operation_id="blockPartner",
    dependencies=[Depends(require_member)],
    responses=_TRANSITION_RESPONSES,
)
async def block_partner(pact_id: UUID, user_id: CurrentUser, container: ContainerDep) -> Response:
    """Block the partner: the pact ends silently and a live session ends (AC-9.1). The partner
    is not told why and gets no push."""
    try:
        await container.pacts.block(user_id, pact_id)
    except PactNotFound:
        raise _not_found() from None
    except PactConflict as err:
        raise _conflict(err) from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{pact_id}/renew",
    response_model=PactResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="renewPact",
    dependencies=[Depends(require_member)],
    responses=_TRANSITION_RESPONSES,
)
async def renew_pact(pact_id: UUID, user_id: CurrentUser, container: ContainerDep) -> PactResponse:
    """Renew a completed pact: a new pending pact with the same members and terms (AC-2.5)."""
    try:
        return pact_response(await container.pacts.renew(user_id, pact_id))
    except PactNotFound:
        raise _not_found() from None
    except PactConflict as err:
        raise _conflict(err) from None
