"""The media job's step (W14a, wp4-media-pipeline; AC-4.2, AC-4.3; TECH-SPEC ADR-03).

``MediaProcessor.run_once`` claims up to ``media_batch_max`` snaps (``uploaded``, or
``processing`` past the ``media_claim_lease_seconds`` lease, as ``ct_jobs``) and, per snap:
downloads the raw upload (never more than ``snap_max_mb``), re-encodes it with
``cotraining.app.snaps.images.render`` (no EXIF, ICC or other metadata; pixel cap first), writes the
``display`` and ``thumb`` renditions to ``proofs``, marks the snap ``ready`` and deletes the raw
upload. A permanent failure (not a JPEG, too many pixels, too large, the upload gone) marks it
``failed`` with its code at once and deletes the raw upload; a storage error sends it back to
``uploaded`` while ``retry_allowed`` holds and marks it ``failed`` after ``media_max_attempts``
(AC-4.3: retried, then visible). A snap claimed more often than that (a run that died mid-snap)
is failed on its claim. One snap's failure never stops the others: its class is counted. A snap
released for a retry is claimed again only after ``media_retry_backoff_seconds`` (rework round 2,
F-M1).

Account deletion (rework round 2, F-C1): a snap whose owner's deletion is requested is never made
``ready``. The processor asks before it downloads, and ``finish_ready`` refuses such an owner in
the same statement; either way it deletes the snap's renditions and raw upload (their names are
derived from the snap, so a write of an earlier, killed run goes too) and marks it ``failed``
(``missing_upload``: the request's eraser deleted the upload), which the completion step then
marks ``erased``. A delete that raises leaves the snap ``processing`` for its lease to retake. A
``finish_ready`` refused for another reason (another run retook the snap after the lease) leaves
the blobs to that run. Both count as ``dropped``, never as ``failed``. A snap that fails for good
also loses any rendition a partial write left.

Processing is bookkeeping, as the outbox drain's delivery columns are: it writes no domain event
(DECISIONS W14a item 9). Blob calls and Pillow run off the event loop. Nothing is logged but counts
and exception class names.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass

from cotraining.app.ports import (
    PROOFS,
    UPLOADS,
    BlobMissing,
    BlobStore,
    BlobTooLarge,
    Clock,
    MediaClaims,
    SnapRecord,
)
from cotraining.app.snaps.images import RENDITION_CONTENT_TYPE, ImageRefused, render
from cotraining.domain.snaps import (
    MediaFailure,
    Rendition,
    SnapRefusal,
    max_snap_bytes,
    rendition_blob_name,
    retry_allowed,
)
from cotraining.settings import Settings


@dataclass(frozen=True, slots=True)
class MediaReport:
    """One ``run_once``: snaps claimed, made ready, sent back for a retry, failed, dropped (the
    owner's deletion is requested, or another run retook it), and the class of each unexpected
    exception (the snap is left for its lease to run out)."""

    claimed: int = 0
    ready: int = 0
    retried: int = 0
    failed: int = 0
    dropped: int = 0
    errors: tuple[str, ...] = ()


class _Transient(Exception):
    """A storage call failed: the snap may be retried."""


class MediaProcessor:
    """Claims and processes uploaded snaps (the media job's step)."""

    def __init__(
        self, *, claims: MediaClaims, blobs: BlobStore, clock: Clock, settings: Settings
    ) -> None:
        self._claims = claims
        self._blobs = blobs
        self._clock = clock
        self._settings = settings

    async def run_once(self) -> MediaReport:
        s = self._settings
        batch = await self._claims.claim(
            self._clock.now(),
            s.media_claim_lease_seconds,
            s.media_batch_max,
            s.media_retry_backoff_seconds,
        )
        counts = {"ready": 0, "retried": 0, "failed": 0, "dropped": 0}
        errors: list[str] = []
        for snap in batch:
            try:
                outcome = await self._process(snap)
            except Exception as exc:  # one bad snap never stops the rest; its lease retakes it
                errors.append(type(exc).__name__)
                continue
            counts[outcome] += 1
        return MediaReport(claimed=len(batch), errors=tuple(errors), **counts)

    def _names(self, snap: SnapRecord) -> list[tuple[str, str]]:
        """Every blob the snap may have: its raw upload and its renditions, written or not."""
        names = [(PROOFS, rendition_blob_name(snap.user_id, snap.id, r)) for r in Rendition]
        if snap.upload_blob is not None:
            names.append((UPLOADS, snap.upload_blob))
        return names

    def _delete_all(self, names: list[tuple[str, str]]) -> None:
        for container, name in names:
            self._blobs.delete(container, name)

    async def _fail(self, snap: SnapRecord, code: str) -> str:
        if not await self._claims.mark_failed(snap.id, code):
            return "dropped"  # another run retook it after the lease: its blobs are that run's
        try:
            await asyncio.to_thread(self._delete_all, self._names(snap))
        except Exception:  # noqa: S110 - the lifecycle rules delete them (uploads 1 day, proofs 90)
            pass
        return "failed"

    async def _drop_erased(self, snap: SnapRecord) -> str:
        """The owner's deletion is requested: delete every blob of the snap first (a raise leaves
        it ``processing`` for the lease), then mark it ``failed``; completion marks it erased."""
        await asyncio.to_thread(self._delete_all, self._names(snap))
        await self._claims.mark_failed(snap.id, MediaFailure.MISSING_UPLOAD.value)
        return "dropped"

    async def _retry_or_fail(self, snap: SnapRecord) -> str:
        code = MediaFailure.STORAGE_ERROR.value
        if retry_allowed(snap.attempts, self._settings):
            await self._claims.release_retry(snap.id, code)
            return "retried"
        return await self._fail(snap, code)

    async def _process(self, snap: SnapRecord) -> str:
        if await self._claims.erasure_requested(snap.user_id):
            return await self._drop_erased(snap)
        if snap.upload_blob is None:
            return await self._fail(snap, MediaFailure.MISSING_UPLOAD.value)
        if snap.attempts > self._settings.media_max_attempts:
            return await self._fail(snap, snap.failure_code or MediaFailure.STORAGE_ERROR.value)
        try:
            data = await asyncio.to_thread(
                self._blobs.download, UPLOADS, snap.upload_blob, max_snap_bytes(self._settings)
            )
        except BlobMissing:
            return await self._fail(snap, MediaFailure.MISSING_UPLOAD.value)
        except BlobTooLarge:
            return await self._fail(snap, SnapRefusal.TOO_LARGE.value)
        except Exception:
            return await self._retry_or_fail(snap)
        try:
            renditions = await asyncio.to_thread(render, data, self._settings)
        except ImageRefused as refused:
            return await self._fail(snap, refused.code.value)
        try:
            names = await self._write(snap, renditions)
        except _Transient:
            return await self._retry_or_fail(snap)
        if not await self._claims.finish_ready(
            snap.id, names[Rendition.DISPLAY], names[Rendition.THUMB], self._clock.now()
        ):
            if await self._claims.erasure_requested(snap.user_id):
                return await self._drop_erased(snap)  # deletion requested while processing
            return "dropped"  # another run retook it after the lease and finishes it
        try:
            await asyncio.to_thread(self._blobs.delete, UPLOADS, snap.upload_blob)
        except Exception:  # noqa: S110 - the uploads lifecycle rule deletes it within a day
            pass
        return "ready"

    async def _write(
        self, snap: SnapRecord, renditions: Mapping[Rendition, bytes]
    ) -> dict[Rendition, str]:
        names: dict[Rendition, str] = {}
        for rendition, data in renditions.items():
            name = rendition_blob_name(snap.user_id, snap.id, rendition)
            try:
                await asyncio.to_thread(self._blobs.put, PROOFS, name, data, RENDITION_CONTENT_TYPE)
            except Exception as exc:
                raise _Transient from exc
            names[rendition] = name
        return names
