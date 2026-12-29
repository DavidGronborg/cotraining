"""``/v1/me``: the signed-in user's profile and devices, and (W10, AC-9.2) account deletion and
the data export. Every route needs a bearer token.

``DELETE /v1/me`` records the request and cuts access at once (202 with the request's id); the
tick completes it within ``erasure_completion_days``. ``POST /v1/me/export`` builds the export
(202 with its id, status and expiry); ``GET /v1/me/exports/{export_id}`` reads its status and
``.../file`` the zip, for the export's own user only: 404 for anyone else's id, an unknown id or,
for the file, an expired export. Without a configured export sink the export routes answer 503.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from cotraining.app.erasure.commands import ErasureService
from cotraining.app.export.service import ExportService, ExportUnavailable
from cotraining.app.identity.commands import Profile
from cotraining.app.identity.model import DualCapture, NotFound
from cotraining.app.ports import DeviceRecord, ExportRecord
from cotraining.composition import Container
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


def _unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="service unavailable"
    )


class ErasureResponse(BaseModel):
    erasure_request_id: UUID


class ExportResponse(BaseModel):
    export_id: UUID
    status: Literal["ready", "expired"]
    created_at: datetime
    expires_at: datetime
    size_bytes: int


def _export(record: ExportRecord) -> ExportResponse:
    return ExportResponse(
        export_id=record.id,
        status="ready" if record.status == "ready" else "expired",
        created_at=record.created_at,
        expires_at=record.expires_at,
        size_bytes=record.size_bytes,
    )


def _erasure(container: Container) -> ErasureService:
    if container.erasure is None:
        raise _unavailable()
    return container.erasure


def _exports(container: Container) -> ExportService:
    if container.exports is None:
        raise _unavailable()
    return container.exports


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


@router.delete(
    "",
    response_model=ErasureResponse,
    status_code=status.HTTP_202_ACCEPTED,
    operation_id="deleteMe",
    responses={status.HTTP_404_NOT_FOUND: {"description": "no such user"}},
)
async def delete_me(user_id: CurrentUser, container: ContainerDep) -> ErasureResponse:
    """Delete the account: access ends now and the data is anonymised within 30 days (AC-9.2).

    Every refresh token is revoked and every device removed at once, every open pact is left
    (the partner's pact ends) and the user's blobs are erased. A repeated request answers the
    open request's id."""
    try:
        request_id = await _erasure(container).request_erasure(user_id)
    except NotFound:
        raise _not_found() from None
    return ErasureResponse(erasure_request_id=request_id)


@router.post(
    "/export",
    response_model=ExportResponse,
    status_code=status.HTTP_202_ACCEPTED,
    operation_id="requestExport",
    responses={status.HTTP_404_NOT_FOUND: {"description": "no such user"}},
)
async def request_export(user_id: CurrentUser, container: ContainerDep) -> ExportResponse:
    """Build a zip of the user's data, readable for a limited time (AC-9.2)."""
    try:
        record = await _exports(container).request_export(user_id)
    except ExportUnavailable:
        raise _unavailable() from None
    except NotFound:
        raise _not_found() from None
    return _export(record)


@router.get(
    "/exports/{export_id}",
    response_model=ExportResponse,
    operation_id="getExport",
    responses={status.HTTP_404_NOT_FOUND: {"description": "not this user's export"}},
)
async def get_export(
    export_id: UUID, user_id: CurrentUser, container: ContainerDep
) -> ExportResponse:
    """The status of one of the user's exports."""
    try:
        return _export(await _exports(container).get_export(user_id, export_id))
    except NotFound:
        raise _not_found() from None


@router.get(
    "/exports/{export_id}/file",
    response_class=Response,
    operation_id="getExportFile",
    responses={
        status.HTTP_200_OK: {
            "content": {"application/zip": {"schema": {"type": "string", "format": "binary"}}},
            "description": "the export zip",
        },
        status.HTTP_404_NOT_FOUND: {"description": "not this user's export, or expired"},
    },
)
async def get_export_file(
    export_id: UUID, user_id: CurrentUser, container: ContainerDep
) -> Response:
    """The zip of one of the user's unexpired exports."""
    try:
        data = await _exports(container).read_export_file(user_id, export_id)
    except ExportUnavailable:
        raise _unavailable() from None
    except NotFound:
        raise _not_found() from None
    return Response(
        content=data,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="cotraining-export-{export_id}.zip"',
            "Cache-Control": "no-store",
        },
    )
