"""``/v1/invites/{code}``: the public preview and the signed-in accept (W4, wp2-pact-api; AC-2.2).

The preview is on the public list of ``tests/test_openapi_auth.py``: the high-entropy code is its
credential (THREAT-MODEL T10). It answers exactly the inviter's display name, reliability and the
proposed terms, and is rate limited per client address. Accepting needs a bearer token. An
unknown, expired, used or own code, or one whose pact is full or no longer pending, answers the
same 404, so nothing is learned about a code the caller does not hold.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request, status
from pydantic import BaseModel

from cotraining.app.pact.model import InviteNotFound, InviteRateLimited, PactNotFound
from cotraining.http.deps import NOT_FOUND, ContainerDep, CurrentUser, current_user
from cotraining.http.pacts import PactResponse, pact_response
from cotraining.settings import DEFAULTS

router = APIRouter(
    prefix="/v1/invites",
    tags=["invites"],
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "no open invite with this code"},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "service not configured"},
    },
)

InviteCode = Annotated[str, Path(min_length=1, max_length=DEFAULTS.device_field_max_chars)]


class ProposedTermsResponse(BaseModel):
    length_weeks: int
    forfeit_text: str | None


class InvitePreviewResponse(BaseModel):
    """Exactly the three things the invite page shows (AC-2.2)."""

    inviter_display_name: str | None
    reliability: int
    terms: ProposedTermsResponse


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND)


@router.get(
    "/{code}",
    response_model=InvitePreviewResponse,
    operation_id="previewInvite",
    responses={status.HTTP_429_TOO_MANY_REQUESTS: {"description": "too many previews"}},
)
async def preview_invite(
    code: InviteCode, request: Request, container: ContainerDep
) -> InvitePreviewResponse:
    """Who invites, their reliability and the proposed terms. No token: the code is the key."""
    # The caller's address as uvicorn reports it, as for the magic link (W3 decision 8).
    client_key = request.client.host if request.client is not None else "unknown"
    try:
        preview = await container.pacts.preview_invite(code, client_key)
    except InviteNotFound:
        raise _not_found() from None
    except InviteRateLimited:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="too many requests"
        ) from None
    return InvitePreviewResponse(
        inviter_display_name=preview.inviter_display_name,
        reliability=preview.reliability,
        terms=ProposedTermsResponse(
            length_weeks=preview.terms.length_weeks, forfeit_text=preview.terms.forfeit_text
        ),
    )


@router.post(
    "/{code}/accept",
    response_model=PactResponse,
    operation_id="acceptInvite",
    dependencies=[Depends(current_user)],
    responses={status.HTTP_401_UNAUTHORIZED: {"description": "not authenticated"}},
)
async def accept_invite(
    code: InviteCode, user_id: CurrentUser, container: ContainerDep
) -> PactResponse:
    """Join the pact as its second member; the code is used up. Signing is the next step."""
    try:
        return pact_response(await container.pacts.accept_invite(user_id, code))
    except (InviteNotFound, PactNotFound):
        raise _not_found() from None
