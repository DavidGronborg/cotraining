"""Request dependencies: the container and the bearer-token check (AC-X8).

``current_user`` answers 401 to a missing or malformed ``Authorization`` header before the
container is built, so an unconfigured service still answers 401, never 503, to an
unauthenticated request. Every non-public router depends on it.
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


def current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)],
) -> UUID:
    """The signed-in user's id from a valid access token; 401 otherwise."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _UNAUTHORIZED
    container = get_container(request)
    try:
        return container.access_tokens.verify(credentials.credentials)
    except InvalidAccessToken:
        raise _UNAUTHORIZED from None


ContainerDep = Annotated[Container, Depends(get_container)]
CurrentUser = Annotated[UUID, Depends(current_user)]
