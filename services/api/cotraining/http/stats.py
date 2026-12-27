"""The game projection reads and the forfeit ledger (W7, wp6-projections-stats-api; SPEC WP6).

``GET /v1/pacts/{pact_id}/stats`` is the ``pact_stats`` read model (AC-6.7): XP, level, the shared
streak and its ``streak_state``, the badges and each member's reliability, the same for both
members. ``GET /v1/pacts/{pact_id}/weeks/{week_start}/recap`` is one week's recap without a snap
(none exist before the WP4 gate, D6). ``GET /v1/pacts/{pact_id}/forfeits`` is the ledger (AC-6.4)
and ``POST .../forfeits/{entry_id}/settle`` the creditor's settle, which moves no money; no answer
carries an amount or a currency (E6-4). Every route needs a bearer token (router dependency
``current_user``, AC-X8) and depends on ``require_member``: 404 with one body for a missing pact
or a non-member (AC-X7). A refused settle answers 409 with its code as ``detail``.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from cotraining.app.stats.model import (
    BadgeView,
    ForfeitView,
    PactStatsView,
    StatsConflict,
    StatsNotFound,
    WeekRecapView,
)
from cotraining.http.deps import NOT_FOUND, ContainerDep, CurrentUser, current_user, require_member

router = APIRouter(
    prefix="/v1",
    tags=["stats"],
    dependencies=[Depends(current_user)],
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "not authenticated"},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "service not configured"},
    },
)

_NOT_FOUND_RESPONSES: dict[int | str, dict[str, str]] = {
    status.HTTP_404_NOT_FOUND: {"description": "no such pact or week for this caller"},
}
_SETTLE_RESPONSES: dict[int | str, dict[str, str]] = {
    status.HTTP_404_NOT_FOUND: {"description": "no such pact or forfeit entry for this caller"},
    status.HTTP_409_CONFLICT: {"description": "the ledger refuses it; detail is the code"},
}


class BadgeResponse(BaseModel):
    badge: str
    awarded_at: datetime


class MemberStatsResponse(BaseModel):
    user_id: UUID
    reliability: int
    badges: list[BadgeResponse]


class PactStatsResponse(BaseModel):
    """The pact's stats: computed from the projection rows when read (AC-6.6, AC-6.7)."""

    pact_id: UUID
    xp: int
    level: int
    streak: int
    streak_state: str
    milestone: int | None
    badges: list[BadgeResponse]
    members: list[MemberStatsResponse]


class ForfeitResponse(BaseModel):
    """A ledger entry: the pact's forfeit text owed to the creditor; never an amount (E6-4)."""

    id: UUID
    pact_week_id: UUID
    week_start: date | None
    user_id: UUID
    creditor_id: UUID | None
    forfeit_text: str | None
    created_at: datetime
    settled_at: datetime | None
    settled_by: UUID | None


class MemberRecapResponse(BaseModel):
    user_id: UUID
    target: int | None
    verified: int
    missed: int
    reliability: int
    # Own planned sessions saved by a verified rescue (W7 round 2). No literal default, so the
    # schema has none and the generated client types it optional (DECISIONS wp5-rescue-api 14).
    rescued: int = Field(default_factory=int)


class WeekRecapResponse(BaseModel):
    """One week's recap (AC-6.5 without the snap)."""

    pact_id: UUID
    week_start: date
    status: str
    closed_at: datetime | None
    streak: int | None
    xp: int
    members: list[MemberRecapResponse]
    forfeits: list[ForfeitResponse]


def _badges(views: Sequence[BadgeView]) -> list[BadgeResponse]:
    return [BadgeResponse(badge=b.badge, awarded_at=b.awarded_at) for b in views]


def _forfeit(view: ForfeitView) -> ForfeitResponse:
    return ForfeitResponse(
        id=view.id,
        pact_week_id=view.pact_week_id,
        week_start=view.week_start,
        user_id=view.user_id,
        creditor_id=view.creditor_id,
        forfeit_text=view.forfeit_text,
        created_at=view.created_at,
        settled_at=view.settled_at,
        settled_by=view.settled_by,
    )


def _stats(view: PactStatsView) -> PactStatsResponse:
    return PactStatsResponse(
        pact_id=view.pact_id,
        xp=view.xp,
        level=view.level,
        streak=view.streak,
        streak_state=view.streak_state,
        milestone=view.milestone,
        badges=_badges(view.badges),
        members=[
            MemberStatsResponse(
                user_id=m.user_id, reliability=m.reliability, badges=_badges(m.badges)
            )
            for m in view.members
        ],
    )


def _recap(view: WeekRecapView) -> WeekRecapResponse:
    return WeekRecapResponse(
        pact_id=view.pact_id,
        week_start=view.week_start,
        status=view.status,
        closed_at=view.closed_at,
        streak=view.streak,
        xp=view.xp,
        members=[
            MemberRecapResponse(
                user_id=m.user_id,
                target=m.target,
                verified=m.verified,
                missed=m.missed,
                reliability=m.reliability,
                rescued=m.rescued,
            )
            for m in view.members
        ],
        forfeits=[_forfeit(f) for f in view.forfeits],
    )


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND)


@router.get(
    "/pacts/{pact_id}/stats",
    response_model=PactStatsResponse,
    operation_id="getPactStats",
    dependencies=[Depends(require_member)],
    responses=_NOT_FOUND_RESPONSES,
)
async def get_pact_stats(
    pact_id: UUID, user_id: CurrentUser, container: ContainerDep
) -> PactStatsResponse:
    """The pact's XP, level, shared streak and ``streak_state``, badges and members'
    reliability; both members see the same answer (AC-6.7)."""
    try:
        return _stats(await container.stats.pact_stats(user_id, pact_id))
    except StatsNotFound:
        raise _not_found() from None


@router.get(
    "/pacts/{pact_id}/weeks/{week_start}/recap",
    response_model=WeekRecapResponse,
    operation_id="getWeekRecap",
    dependencies=[Depends(require_member)],
    responses=_NOT_FOUND_RESPONSES,
)
async def get_week_recap(
    pact_id: UUID, week_start: date, user_id: CurrentUser, container: ContainerDep
) -> WeekRecapResponse:
    """One week (its local Monday): each member's target, verified, missed and rescued sessions
    and reliability, the week's outcome and streak, the XP it earned (its rescues' included) and
    its forfeit entries."""
    try:
        return _recap(await container.stats.week_recap(user_id, pact_id, week_start))
    except StatsNotFound:
        raise _not_found() from None


@router.get(
    "/pacts/{pact_id}/forfeits",
    response_model=list[ForfeitResponse],
    operation_id="listForfeits",
    dependencies=[Depends(require_member)],
    responses=_NOT_FOUND_RESPONSES,
)
async def list_forfeits(
    pact_id: UUID, user_id: CurrentUser, container: ContainerDep
) -> list[ForfeitResponse]:
    """The pact's forfeit ledger, oldest first (AC-6.4)."""
    try:
        return [_forfeit(f) for f in await container.stats.forfeits(user_id, pact_id)]
    except StatsNotFound:
        raise _not_found() from None


@router.post(
    "/pacts/{pact_id}/forfeits/{entry_id}/settle",
    response_model=ForfeitResponse,
    operation_id="settleForfeit",
    dependencies=[Depends(require_member)],
    responses=_SETTLE_RESPONSES,
)
async def settle_forfeit(
    pact_id: UUID, entry_id: UUID, user_id: CurrentUser, container: ContainerDep
) -> ForfeitResponse:
    """The creditor marks the entry settled, once (AC-6.4); it moves no money."""
    try:
        return _forfeit(await container.stats.settle(user_id, pact_id, entry_id))
    except StatsNotFound:
        raise _not_found() from None
    except StatsConflict as err:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=err.code) from None
