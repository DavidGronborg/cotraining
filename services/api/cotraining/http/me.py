"""``/v1/me``: the signed-in user's profile and devices. Every route needs a bearer token."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from cotraining.app.identity.commands import Profile
from cotraining.app.identity.model import DualCapture, NotFound
from cotraining.app.ports import DeviceRecord
from cotraining.http.deps import ContainerDep, CurrentUser, current_user
from cotraining.http.fields import LocaleCode, ShortText, Timezone
from cotraining.settings import DEFAULTS

router = APIRouter(
    prefix="/v1/me",
    tags=["me"],
    dependencies=[Depends(current_user)],
    # Reachable on every route: no or a bad token, and an unconfigured service (review F-m2).
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "not authenticated"},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "service not configured"},
    },
)


def _display_name(value: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError("display_name must not be blank")
    if len(stripped) > DEFAULTS.display_name_max_chars:
        raise ValueError(f"display_name is longer than {DEFAULTS.display_name_max_chars}")
    return stripped


class MePatch(BaseModel):
    """The profile fields a user may change. Absent or null leaves a field as it is."""

    model_config = ConfigDict(extra="forbid")

    timezone: Timezone | None = None
    locale: LocaleCode | None = None
    display_name: Annotated[str, AfterValidator(_display_name)] | None = None


class DeviceRegistration(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expo_push_token: ShortText
    platform: Literal["ios", "android"]
    dual_capture: Literal["simultaneous", "sequential", "none"]
    os_version: Annotated[str, Field(max_length=DEFAULTS.device_field_max_chars)] | None = None
    app_version: Annotated[str, Field(max_length=DEFAULTS.device_field_max_chars)] | None = None


class DeviceResponse(BaseModel):
    id: UUID
    platform: str
    dual_capture: str
    supports_simultaneous_capture: bool
    os_version: str | None
    app_version: str | None
    last_seen_at: datetime


class MeResponse(BaseModel):
    id: UUID
    email: str | None
    display_name: str | None
    timezone: str
    locale: str
    devices: list[DeviceResponse]


def _device(d: DeviceRecord) -> DeviceResponse:
    return DeviceResponse(
        id=d.id,
        platform=d.platform,
        dual_capture=d.dual_capture,
        supports_simultaneous_capture=d.dual_capture == DualCapture.SIMULTANEOUS.value,
        os_version=d.os_version,
        app_version=d.app_version,
        last_seen_at=d.last_seen_at,
    )


def _me(profile: Profile) -> MeResponse:
    u = profile.user
    return MeResponse(
        id=u.id,
        email=u.email,
        display_name=u.display_name,
        timezone=u.timezone,
        locale=u.locale,
        devices=[_device(d) for d in profile.devices],
    )


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="not found")


@router.get("", response_model=MeResponse, operation_id="getMe")
async def get_me(user_id: CurrentUser, container: ContainerDep) -> MeResponse:
    """The signed-in user's profile and devices."""
    try:
        return _me(await container.identity.get_profile(user_id))
    except NotFound:
        raise _not_found() from None


@router.patch("", response_model=MeResponse, operation_id="updateMe")
async def update_me(body: MePatch, user_id: CurrentUser, container: ContainerDep) -> MeResponse:
    """Change the timezone (IANA), the locale (da or en) or the display name."""
    try:
        profile = await container.identity.update_profile(
            user_id,
            timezone=body.timezone,
            locale=body.locale,
            display_name=body.display_name,
        )
    except NotFound:
        raise _not_found() from None
    return _me(profile)


@router.post(
    "/devices",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    operation_id="registerDevice",
)
async def register_device(
    body: DeviceRegistration, user_id: CurrentUser, container: ContainerDep
) -> DeviceResponse:
    """Store this device's push token; a token another user held moves to this user."""
    device = await container.identity.register_device(
        user_id,
        expo_push_token=body.expo_push_token,
        platform=body.platform,
        dual_capture=body.dual_capture,
        os_version=body.os_version,
        app_version=body.app_version,
    )
    return _device(device)


@router.delete(
    "/devices/{device_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    operation_id="removeDevice",
    responses={status.HTTP_404_NOT_FOUND: {"description": "not this user's device"}},
)
async def remove_device(device_id: UUID, user_id: CurrentUser, container: ContainerDep) -> Response:
    """Remove one of the signed-in user's devices."""
    try:
        await container.identity.remove_device(user_id, device_id)
    except NotFound:
        raise _not_found() from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)
