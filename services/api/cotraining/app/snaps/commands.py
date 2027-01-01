"""The snap commands and the signed read (W14a, wp4-media-pipeline; AC-4.1, AC-4.2, AC-4.4).

``SnapService.request_upload`` (``POST /v1/media/upload-url``) gives the owner of a live camera
session an upload URL for one new snap: the content type and size are checked first (AC-4.2), then
the session must be the caller's own, ``live`` and checked in with ``camera`` (cotraining-D8: a
manual check-in takes no snap), and the side must be under ``snaps_per_session_max``. One
``run_command`` inserts the ``pending_upload`` row with the server-derived blob name and writes
``snap_upload_issued``; after it commits the URL is signed (create and write only, one blob,
``upload_sas_minutes``). The intent is bound to the live session, not to a triggered moment, until
the moment job's slice can bind it (DECISIONS W14a item 1, VERIFY against AC-4.7).

``complete`` (``POST /v1/media/{snap_id}/complete``) looks at the blob (never its bytes, AC-4.1):
missing answers 409 ``not_uploaded`` and writes nothing; at or after ``upload_expires_at`` it
answers 409 ``upload_expired``, deletes the blob and writes nothing, also when the URL expires
between the check and the mark (the SQL guard), so an expired URL never bypasses the side's cap
(F-M3); too large, empty or of another type
deletes the blob and marks the snap ``rejected`` (``snap_rejected``, then 422 with the code);
otherwise the snap is ``uploaded`` (``snap_uploaded``) and the media job is woken. A wake-up that
fails is logged by its class only and leaves the snap ``uploaded`` for the next wake-up. A second
``complete`` of a snap that is no longer pending answers its status and writes nothing.

``read_url`` (``GET /v1/media/{snap_id}/url``) signs a read URL of a ``ready`` snap's rendition for
a current member of the session's pact (the owner too), with no block between the two members;
every other case is the one 404 (AC-4.4, AC-X7). ``can_see_snap`` is the route dependency's
question. Every blob call runs off the event loop (``asyncio.to_thread``). Payloads carry ids and
codes; no log line holds a URL or a blob name (THREAT-MODEL T5/T6).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from uuid import UUID

from cotraining.app.events import JsonValue, NewEvent, run_command
from cotraining.app.ports import (
    PROOFS,
    UPLOADS,
    BlobStore,
    Clock,
    IdSource,
    MediaWakeup,
    SnapRecord,
    UnitOfWork,
)
from cotraining.app.snaps.model import (
    SnapCode,
    SnapConflict,
    SnapNotFound,
    SnapReadUrl,
    SnapRefused,
    SnapState,
    UploadIntent,
)
from cotraining.domain.checkin import CheckInMode
from cotraining.domain.pact_week import WeekStatus
from cotraining.domain.planned_session import SessionStatus
from cotraining.domain.snaps import (
    Rendition,
    SnapEventKind,
    SnapSide,
    SnapStatus,
    check_upload,
    read_expiry,
    upload_blob_name,
    upload_expiry,
)
from cotraining.settings import Settings

_log = logging.getLogger(__name__)

# The headers an Azure Put Blob needs besides the URL; the type is the one the intent named.
BLOB_TYPE_HEADER = "x-ms-blob-type"
BLOB_CONTENT_TYPE_HEADER = "x-ms-blob-content-type"


class _NoLongerPending(Exception):
    """Raised in a handler when the snap left ``pending_upload`` before this command."""


def _event(kind: SnapEventKind, pact_id: UUID, snap: SnapRecord, **extra: JsonValue) -> NewEvent:
    payload: dict[str, JsonValue] = {
        "user_id": str(snap.user_id),
        "session_id": str(snap.planned_session_id),
        "snap_id": str(snap.id),
        "side": snap.side,
    }
    payload.update(extra)
    return NewEvent(type=kind.value, pact_id=pact_id, actor_id=snap.user_id, payload=payload)


async def _pact_of(uow: UnitOfWork, session_id: UUID) -> UUID | None:
    session = await uow.planning.session(session_id)
    week = None if session is None else await uow.planning.get_week(session.pact_week_id)
    return None if week is None else week.pact_id


class SnapService:
    """Upload intent, completion and the signed read of stored snaps."""

    def __init__(
        self,
        *,
        uow_factory: Callable[[], UnitOfWork],
        clock: Clock,
        ids: IdSource,
        settings: Settings,
        blobs: BlobStore,
        wakeup: MediaWakeup,
    ) -> None:
        self._uow_factory = uow_factory
        self._clock = clock
        self._ids = ids
        self._settings = settings
        self._blobs = blobs
        self._wakeup = wakeup

    async def request_upload(
        self, user_id: UUID, session_id: UUID, side: SnapSide, content_type: str, byte_size: int
    ) -> UploadIntent:
        """An upload URL for one new snap of the caller's live camera session."""
        refusal = check_upload(content_type, byte_size, self._settings)
        if refusal is not None:
            raise SnapRefused(refusal.value)
        snap_id = self._ids.new_id()
        now = self._clock.now()
        expires = upload_expiry(now, self._settings)
        name = upload_blob_name(user_id, snap_id)

        async def handler(uow: UnitOfWork) -> tuple[SnapRecord, NewEvent]:
            session = await uow.planning.session(session_id)
            week = None if session is None else await uow.planning.get_week(session.pact_week_id)
            if session is None or week is None or session.user_id != user_id:
                raise SnapNotFound
            # The week's row lock serialises intents of one session (and Start, End, the tick).
            await uow.planning.lock_week(week.id)
            session = await uow.planning.session(session_id)
            if session is None or session.status != SessionStatus.LIVE.value:
                raise SnapConflict(SnapCode.SESSION_NOT_LIVE.value)
            if session.check_in_mode != CheckInMode.CAMERA.value:
                raise SnapConflict(SnapCode.NOT_CAMERA_SESSION.value)
            taken = await uow.snaps.count_open(session_id, side.value, now)
            if taken >= self._settings.snaps_per_session_max:
                raise SnapConflict(SnapCode.SNAP_LIMIT_REACHED.value)
            snap = SnapRecord(
                id=snap_id,
                user_id=user_id,
                planned_session_id=session_id,
                side=side.value,
                status=SnapStatus.PENDING_UPLOAD.value,
                content_type=content_type,
                created_at=now,
                upload_expires_at=expires,
                upload_blob=name,
            )
            await uow.snaps.insert(snap)
            return snap, _event(SnapEventKind.SNAP_UPLOAD_ISSUED, week.pact_id, snap)

        await run_command(self._uow_factory, self._clock, handler)
        signed = await asyncio.to_thread(
            self._blobs.upload_url, UPLOADS, name, content_type, expires
        )
        return UploadIntent(
            snap_id=snap_id,
            url=signed.url,
            expires_at=signed.expires_at,
            headers={BLOB_TYPE_HEADER: "BlockBlob", BLOB_CONTENT_TYPE_HEADER: content_type},
        )

    async def _own_snap(self, user_id: UUID, snap_id: UUID) -> SnapRecord:
        async with self._uow_factory() as uow:
            snap = await uow.snaps.get(snap_id)
        if snap is None or snap.user_id != user_id:
            raise SnapNotFound
        return snap

    async def complete(self, user_id: UUID, snap_id: UUID) -> SnapState:
        """The owner says the upload is done: check the blob, then mark the snap."""
        snap = await self._own_snap(user_id, snap_id)
        if snap.status != SnapStatus.PENDING_UPLOAD.value or snap.upload_blob is None:
            return SnapState(snap_id=snap.id, status=snap.status)
        name = snap.upload_blob
        if self._clock.now() >= snap.upload_expires_at:
            # An expired URL no longer counts toward the side's cap (``count_open``), so it is
            # never completed (F-M3); the uploads lifecycle rule takes the blob if this fails.
            try:
                await asyncio.to_thread(self._blobs.delete, UPLOADS, name)
            except Exception as exc:
                _log.warning("snap: expired upload delete failed: %s", type(exc).__name__)
            raise SnapConflict(SnapCode.UPLOAD_EXPIRED.value)
        info = await asyncio.to_thread(self._blobs.stat, UPLOADS, name)
        if info is None:
            raise SnapConflict(SnapCode.NOT_UPLOADED.value)
        refusal = check_upload(info.content_type or "", info.size, self._settings)
        if refusal is not None:
            await asyncio.to_thread(self._blobs.delete, UPLOADS, name)
            state = await self._mark(snap, refusal.value)
            if state is not None:
                raise SnapRefused(refusal.value)
            return await self._current(user_id, snap_id)
        state = await self._mark(snap, None, byte_size=info.size)
        if state is None:
            current = await self._current(user_id, snap_id)
            if current.status == SnapStatus.PENDING_UPLOAD.value:
                # The SQL guard refused: the URL expired between the check and the mark.
                raise SnapConflict(SnapCode.UPLOAD_EXPIRED.value)
            return current
        try:
            await asyncio.to_thread(self._wakeup.wake)
        except Exception as exc:  # the snap stays uploaded; the next wake-up takes it
            _log.warning("media wake-up failed: %s", type(exc).__name__)
        return state

    async def _mark(
        self, snap: SnapRecord, refusal: str | None, *, byte_size: int = 0
    ) -> SnapState | None:
        """``pending_upload -> rejected`` (with ``refusal``) or ``-> uploaded`` in one command;
        ``None`` when the snap had already left ``pending_upload``."""
        now = self._clock.now()

        async def handler(uow: UnitOfWork) -> tuple[SnapState, NewEvent]:
            locked = await uow.snaps.lock(snap.id)
            pact_id = await _pact_of(uow, snap.planned_session_id)
            if locked is None or pact_id is None:
                raise SnapNotFound
            if refusal is not None:
                if not await uow.snaps.mark_rejected(snap.id, refusal):
                    raise _NoLongerPending
                event = _event(SnapEventKind.SNAP_REJECTED, pact_id, locked, code=refusal)
                return SnapState(snap.id, SnapStatus.REJECTED.value), event
            if not await uow.snaps.mark_uploaded(snap.id, byte_size, now):
                raise _NoLongerPending
            event = _event(SnapEventKind.SNAP_UPLOADED, pact_id, locked)
            return SnapState(snap.id, SnapStatus.UPLOADED.value), event

        try:
            state, _ = await run_command(self._uow_factory, self._clock, handler)
        except _NoLongerPending:
            return None
        return state

    async def _current(self, user_id: UUID, snap_id: UUID) -> SnapState:
        snap = await self._own_snap(user_id, snap_id)
        return SnapState(snap_id=snap.id, status=snap.status)

    async def _visible(self, uow: UnitOfWork, user_id: UUID, snap_id: UUID) -> SnapRecord:
        """The snap when the caller may see it: a current member of the session's pact, no block
        between the two members, the partner's session only once its week has locked."""
        snap = await uow.snaps.get(snap_id)
        session = None if snap is None else await uow.planning.session(snap.planned_session_id)
        week = None if session is None else await uow.planning.get_week(session.pact_week_id)
        pact = None if week is None else await uow.planning.pact(week.pact_id)
        if snap is None or session is None or week is None or pact is None:
            raise SnapNotFound
        if pact.member(user_id) is None:
            raise SnapNotFound
        if snap.user_id != user_id:
            if week.status == WeekStatus.PLANNING.value:
                raise SnapNotFound
            if await uow.trust.blocked_between(user_id, snap.user_id):
                raise SnapNotFound
        return snap

    async def can_see_snap(self, user_id: UUID, snap_id: UUID) -> bool:
        """The ``/v1/media/{snap_id}`` dependency's question (AC-X7)."""
        async with self._uow_factory() as uow:
            try:
                await self._visible(uow, user_id, snap_id)
            except SnapNotFound:
                return False
        return True

    async def read_url(self, user_id: UUID, snap_id: UUID, rendition: Rendition) -> SnapReadUrl:
        """A read URL of a ready snap's rendition for a member (AC-4.4); no event."""
        async with self._uow_factory() as uow:
            snap = await self._visible(uow, user_id, snap_id)
        name = snap.display_blob if rendition is Rendition.DISPLAY else snap.thumb_blob
        if snap.status != SnapStatus.READY.value or name is None:
            raise SnapNotFound
        expires = read_expiry(self._clock.now(), self._settings)
        signed = await asyncio.to_thread(self._blobs.read_url, PROOFS, name, expires)
        return SnapReadUrl(url=signed.url, expires_at=signed.expires_at, side=snap.side)
