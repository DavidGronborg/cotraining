"""Request dependencies: the container and the bearer-token check (AC-X8).

``current_user`` answers 401 to a missing or malformed ``Authorization`` header before the
container is built, so an unconfigured service still answers 401, never 503, to an
unauthenticated request. Every non-public router depends on it. It also answers 401, with the
same body, to a valid token of a user whose erasure is requested: the request cuts every route,
reads included, in this one place (W10 rework round 2, F-M1; ``tests/http/test_erasure_access.py``
enumerates the routes).

``require_member`` is the one membership check of every ``/v1/pacts/{pact_id}`` route (AC-X7,
E2-6): it runs after ``current_user`` and before the body is validated, and answers 404 with one
body whether the pact is missing or the caller is not (or no longer) a member, so a pact's
existence is never revealed. ``tests/http/test_pact_membership.py`` enumerates the routes.

``require_session_member`` is the same check for every ``/v1/sessions/{session_id}`` route (W6):
404 with the same body whether the session is missing, the caller is not a member of its pact,
or it is the partner's session of a week that has not locked yet (D-11).
``tests/http/test_session_membership.py`` enumerates those routes.

``require_timeline_member`` is the same check for every ``/v1/timeline/{item_id}`` route (W12a,
the pair chat): 404 with the same body whether the item is missing, the caller is not a current
member of its pact, or a block stands between the pact's two members.
``tests/http/test_timeline_membership.py`` enumerates those routes.

``require_snap_member`` is the same check for every ``/v1/media/{snap_id}`` route (W14a, the
media pipeline): 404 with the same body whether the snap is missing, the caller is not a current
member of its session's pact, or a block stands between the two members; 503 without a storage
account. ``tests/http/test_media_membership.py`` enumerates those routes.

``require_admin`` guards every ``/v1/admin`` route (W10): 404 with the same body unless the
bearer token carries the admin claim (ARCHITECTURE 6). ``tests/http/test_admin_routes.py``
enumerates those routes.
"""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Request, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from cotraining.adapters.auth.jwt_tokens import InvalidAccessToken
from cotraining.composition import Container, ServiceUnavailable

BEARER_SCHEME = "bearerAuth"
bearer = HTTPBearer(auto_error=False, scheme_name=BEARER_SCHEME)

_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="not authenticated",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_container(request: Request) -> Container:
    provider = request.app.state.container_provider
    try:
        container: Container = provider()
    except ServiceUnavailable:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="service unavailable"
        ) from None
    return container


async def current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)],
) -> UUID:
    """The signed-in user's id from a valid access token of a user whose erasure is not
    requested; 401 otherwise."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _UNAUTHORIZED
    container = get_container(request)
    try:
        user_id = container.access_tokens.verify(credentials.credentials)
    except InvalidAccessToken:
        raise _UNAUTHORIZED from None
    if not await container.identity.access_open(user_id):
        raise _UNAUTHORIZED
    return user_id


ContainerDep = Annotated[Container, Depends(get_container)]
CurrentUser = Annotated[UUID, Depends(current_user)]

NOT_FOUND = "not found"


async def require_member(pact_id: UUID, user_id: CurrentUser, container: ContainerDep) -> UUID:
    """The ``{pact_id}`` of a pact the caller is a current member of; 404 otherwise (AC-X7)."""
    if not await container.pacts.is_member(user_id, pact_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND)
    return pact_id


PactMember = Annotated[UUID, Depends(require_member)]


async def require_session_member(
    session_id: UUID, user_id: CurrentUser, container: ContainerDep
) -> UUID:
    """The ``{session_id}`` of a session the caller may see; 404 otherwise (AC-X7)."""
    if not await container.planning.can_see_session(user_id, session_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND)
    return session_id


SessionMember = Annotated[UUID, Depends(require_session_member)]


async def require_timeline_member(
    item_id: UUID, user_id: CurrentUser, container: ContainerDep
) -> UUID:
    """The ``{item_id}`` of a chat item the caller may see; 404 otherwise (AC-X7, W12a)."""
    if not await container.chat.can_see_item(user_id, item_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND)
    return item_id


TimelineMember = Annotated[UUID, Depends(require_timeline_member)]


async def require_snap_member(snap_id: UUID, user_id: CurrentUser, container: ContainerDep) -> UUID:
    """The ``{snap_id}`` of a snap the caller may see; 404 otherwise (AC-X7, W14a)."""
    if container.snaps is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="service unavailable"
        )
    if not await container.snaps.can_see_snap(user_id, snap_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND)
    return snap_id


SnapMember = Annotated[UUID, Depends(require_snap_member)]


def require_admin(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)],
) -> UUID:
    """The admin's user id from a valid admin token; 404 with the shared body otherwise.

    Every ``/v1/admin`` route depends on it (ARCHITECTURE 6, W10 wp9-report-block-admin): a
    missing, member, expired or invalid token answers 404, never 401 or 403, so the admin surface
    is not revealed. A missing header answers before the container is built, as ``current_user``
    does. ``tests/http/test_admin_routes.py`` enumerates the routes."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND)
    container = get_container(request)
    try:
        return container.access_tokens.verify_admin(credentials.credentials)
    except InvalidAccessToken:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_FOUND) from None


AdminUser = Annotated[UUID, Depends(require_admin)]
