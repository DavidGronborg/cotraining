"""``/v1/auth/*``: the public sign-in routes (AC-1.1 to AC-1.5). No bearer token needed here.

Apple and Google ID tokens, the magic link, refresh, logout, the guarded dev sign-in (D8,
404 unless every guard holds), and the admin sign-in (W10, ARCHITECTURE 6: an allow-listed
Apple or Google subject gets a 15-minute admin token with no refresh; any miss answers 404).
A request for an unknown identity without the 16+ confirmation answers 422
``age_confirmation_required`` and creates nothing.
"""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict

from cotraining.app.identity.model import (
    AgeConfirmationRequired,
    InvalidCredentials,
    NotFound,
    Provider,
    RefreshOutcome,
    TokenPair,
)
from cotraining.app.ports import ProviderNotConfigured, ProviderUnavailable
from cotraining.app.trust.model import AdminNotFound
from cotraining.http.deps import ContainerDep
from cotraining.http.fields import (
    DEFAULT_LOCALE,
    DEFAULT_TIMEZONE,
    Credential,
    EmailAddress,
    LocaleCode,
    ShortText,
    Timezone,
)

router = APIRouter(
    prefix="/v1/auth",
    tags=["auth"],
    # Every route needs the container; a sign-in also needs its provider (review F-m1, F-m2).
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "description": "service not configured, or the provider not configured or unreachable"
        }
    },
)

AGE_CONFIRMATION_REQUIRED = "age_confirmation_required"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProviderSignIn(_Strict):
    """An Apple or Google ID token, the raw nonce the app generated, and sign-up fields."""

    id_token: Credential
    nonce: ShortText
    age_confirmed_16_plus: bool = False
    timezone: Timezone | None = None
    locale: LocaleCode | None = None


class MagicLinkRequest(_Strict):
    email: EmailAddress


class MagicLinkVerify(_Strict):
    token: Credential
    age_confirmed_16_plus: bool = False
    timezone: Timezone | None = None
    locale: LocaleCode | None = None


class RefreshRequest(_Strict):
    refresh_token: Credential


class LogoutRequest(_Strict):
    refresh_token: Credential
    device_id: UUID | None = None


class DevSignIn(_Strict):
    email: EmailAddress
    passphrase: Credential
    age_confirmed_16_plus: bool = False
    timezone: Timezone | None = None
    locale: LocaleCode | None = None


class AdminSignIn(_Strict):
    """An Apple or Google ID token of an allow-listed admin, and its raw nonce."""

    provider: Literal["apple", "google"]
    id_token: Credential
    nonce: ShortText


class AdminTokenResponse(BaseModel):
    """The admin access token: no refresh token (ARCHITECTURE 6)."""

    access_token: str
    token_type: str = "bearer"  # noqa: S105 - the OAuth token type, not a secret
    expires_in: int


class TokenPairResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"  # noqa: S105 - the OAuth token type, not a secret
    expires_in: int


# Token responses are never cached by a client or a proxy (RFC 6749 5.1, review F-m6).
NO_STORE_HEADERS = {"Cache-Control": "no-store", "Pragma": "no-cache"}


def _pair(pair: TokenPair, response: Response) -> TokenPairResponse:
    response.headers.update(NO_STORE_HEADERS)
    return TokenPairResponse(
        access_token=pair.access, refresh_token=pair.refresh, expires_in=pair.expires_in_seconds
    )


def _unauthorized() -> HTTPException:
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid credentials")


def _age_required() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=AGE_CONFIRMATION_REQUIRED
    )


_SIGN_IN_RESPONSES: dict[int | str, dict[str, str]] = {
    status.HTTP_401_UNAUTHORIZED: {"description": "invalid credentials"},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {
        "description": "invalid request, or age_confirmation_required for a new user"
    },
}


async def _provider(container: ContainerDep, provider: Provider, body: ProviderSignIn) -> TokenPair:
    if not container.provider_configured(provider.value):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="provider not configured"
        )
    try:
        return await container.identity.sign_in_with_provider(
            provider,
            body.id_token,
            body.nonce,
            age_confirmed_16_plus=body.age_confirmed_16_plus,
            timezone=body.timezone or DEFAULT_TIMEZONE,
            locale=body.locale or DEFAULT_LOCALE,
        )
    except InvalidCredentials:
        raise _unauthorized() from None
    except AgeConfirmationRequired:
        raise _age_required() from None
    except ProviderNotConfigured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="provider not configured"
        ) from None
    except ProviderUnavailable:
        # The key set could not be fetched: an outage, not a bad token (review F-m4).
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="provider unavailable"
        ) from None


@router.post(
    "/apple",
    response_model=TokenPairResponse,
    operation_id="signInApple",
    responses=_SIGN_IN_RESPONSES,
)
async def sign_in_apple(
    body: ProviderSignIn, container: ContainerDep, response: Response
) -> TokenPairResponse:
    """Sign in or up with an Apple ID token."""
    return _pair(await _provider(container, Provider.APPLE, body), response)


@router.post(
    "/google",
    response_model=TokenPairResponse,
    operation_id="signInGoogle",
    responses=_SIGN_IN_RESPONSES,
)
async def sign_in_google(
    body: ProviderSignIn, container: ContainerDep, response: Response
) -> TokenPairResponse:
    """Sign in or up with a Google ID token."""
    return _pair(await _provider(container, Provider.GOOGLE, body), response)


@router.post(
    "/magic-link",
    status_code=status.HTTP_202_ACCEPTED,
    response_class=Response,
    operation_id="requestMagicLink",
)
async def request_magic_link(
    body: MagicLinkRequest, request: Request, container: ContainerDep
) -> Response:
    """Send a sign-in link. Always 202, whether or not the address is known or rate limited."""
    # The caller's address: behind a trusted proxy hop, uvicorn has already put the forwarded
    # client here (``COTRAINING_FORWARDED_ALLOW_IPS``, W3 decision 8, review F-M2).
    client_key = request.client.host if request.client is not None else "unknown"
    await container.identity.request_magic_link(body.email, client_key)
    return Response(status_code=status.HTTP_202_ACCEPTED)


@router.post(
    "/magic-link/verify",
    response_model=TokenPairResponse,
    operation_id="verifyMagicLink",
    responses=_SIGN_IN_RESPONSES,
)
async def verify_magic_link(
    body: MagicLinkVerify, container: ContainerDep, response: Response
) -> TokenPairResponse:
    """Exchange a magic link's token, once, before it expires."""
    try:
        pair = await container.identity.verify_magic_link(
            body.token,
            age_confirmed_16_plus=body.age_confirmed_16_plus,
            timezone=body.timezone or DEFAULT_TIMEZONE,
            locale=body.locale or DEFAULT_LOCALE,
        )
    except InvalidCredentials:
        raise _unauthorized() from None
    except AgeConfirmationRequired:
        raise _age_required() from None
    return _pair(pair, response)


@router.post(
    "/refresh",
    response_model=TokenPairResponse,
    operation_id="refreshTokens",
    responses={status.HTTP_401_UNAUTHORIZED: {"description": "invalid, expired or reused"}},
)
async def refresh_tokens(
    body: RefreshRequest, container: ContainerDep, response: Response
) -> TokenPairResponse:
    """Rotate the refresh token. A reused token revokes its whole family and answers 401."""
    try:
        outcome, pair = await container.identity.refresh(body.refresh_token)
    except InvalidCredentials:
        raise _unauthorized() from None
    if outcome is RefreshOutcome.REUSED or pair is None:
        raise _unauthorized()
    return _pair(pair, response)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    operation_id="signOut",
)
async def sign_out(body: LogoutRequest, container: ContainerDep) -> Response:
    """Revoke the refresh token's family and remove the named device. Idempotent."""
    await container.identity.logout(body.refresh_token, body.device_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/dev",
    response_model=TokenPairResponse,
    operation_id="signInDev",
    responses={
        **_SIGN_IN_RESPONSES,
        status.HTTP_404_NOT_FOUND: {"description": "dev sign-in is not enabled"},
    },
)
async def sign_in_dev(
    body: DevSignIn, container: ContainerDep, response: Response
) -> TokenPairResponse:
    """D8: a guarded sign-in for synthetic test accounts; 404 unless every guard holds."""
    try:
        pair = await container.identity.dev_sign_in(
            body.email,
            body.passphrase,
            age_confirmed_16_plus=body.age_confirmed_16_plus,
            timezone=body.timezone or DEFAULT_TIMEZONE,
            locale=body.locale or DEFAULT_LOCALE,
        )
    except NotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not found") from None
    except InvalidCredentials:
        raise _unauthorized() from None
    except AgeConfirmationRequired:
        raise _age_required() from None
    return _pair(pair, response)


@router.post(
    "/admin/sign-in",
    response_model=AdminTokenResponse,
    operation_id="signInAdmin",
    responses={status.HTTP_404_NOT_FOUND: {"description": "not found"}},
)
async def sign_in_admin(
    body: AdminSignIn, container: ContainerDep, response: Response
) -> AdminTokenResponse:
    """ARCHITECTURE 6: an admin token for an allow-listed subject; 404 for every miss."""
    provider = Provider(body.provider)
    not_found = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not found")
    if not container.provider_configured(provider.value):
        raise not_found
    try:
        token = await container.identity.admin_sign_in(provider, body.id_token, body.nonce)
    except (AdminNotFound, ProviderNotConfigured, ProviderUnavailable):
        raise not_found from None
    response.headers.update(NO_STORE_HEADERS)
    return AdminTokenResponse(access_token=token.access, expires_in=token.expires_in_seconds)
