"""The snap rules (W14a, wp4-media-pipeline; SPEC AC-4.1 to AC-4.4, PATTERNS 54 and 67-69, 83).

A snap is one stored image: one row of ``snaps`` (revision 0016) and one blob path. Its status
moves ``pending_upload -> uploaded -> processing -> ready -> expired``; an upload ``complete``
finds too large or of another type is ``rejected``; a processing that fails goes back to
``uploaded`` for a retry while ``retry_allowed`` holds, else to ``failed`` (AC-4.3, visible);
account deletion moves any status to ``erased``, which is final.

Blob names hold ids only (THREAT-MODEL T5/T6): the raw upload is ``<user_id>/<snap_id>.jpg`` in
the ``uploads`` container, the renditions ``<user_id>/<snap_id>/<rendition>.jpg`` in ``proofs``, so
``user_prefix`` finds every blob of a user in both containers for erasure (ARCHITECTURE 7).

Pure: no I/O, no clock, no random; numbers come from ``Settings``.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta
from enum import StrEnum
from uuid import UUID

from cotraining.settings import Settings

_BYTES_PER_MB = 1024 * 1024


class SnapSide(StrEnum):
    """Which camera took the image: the front (the user) or the back (the scene)."""

    FRONT = "front"
    BACK = "back"


class SnapStatus(StrEnum):
    PENDING_UPLOAD = "pending_upload"
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"
    REJECTED = "rejected"
    EXPIRED = "expired"
    ERASED = "erased"


class Rendition(StrEnum):
    """The processed images a partner reads (AC-4.3)."""

    DISPLAY = "display"
    THUMB = "thumb"


class SnapRefusal(StrEnum):
    """Why an upload request or a completed upload is refused (AC-4.2)."""

    UNSUPPORTED_TYPE = "unsupported_type"
    TOO_LARGE = "too_large"
    EMPTY = "empty"


class MediaFailure(StrEnum):
    """Why the media job could not process an upload (AC-4.3); the ``failure_code`` column."""

    NOT_AN_IMAGE = "not_an_image"  # not a decodable JPEG
    TOO_MANY_PIXELS = "too_many_pixels"  # above ``snap_max_pixels`` (T11)
    STORAGE_ERROR = "storage_error"  # a blob call failed; retried while ``retry_allowed``
    MISSING_UPLOAD = "missing_upload"  # the raw upload is gone (the lifecycle rule took it)


class SnapEventKind(StrEnum):
    """The snap commands that write a domain event; processing is bookkeeping (W14a)."""

    SNAP_UPLOAD_ISSUED = "snap_upload_issued"
    SNAP_UPLOADED = "snap_uploaded"
    SNAP_REJECTED = "snap_rejected"


_S = SnapStatus
_ERASABLE = frozenset({_S.ERASED})

TRANSITIONS: Mapping[SnapStatus, frozenset[SnapStatus]] = {
    _S.PENDING_UPLOAD: frozenset({_S.UPLOADED, _S.REJECTED}) | _ERASABLE,
    _S.UPLOADED: frozenset({_S.PROCESSING}) | _ERASABLE,
    _S.PROCESSING: frozenset({_S.READY, _S.UPLOADED, _S.FAILED}) | _ERASABLE,
    _S.READY: frozenset({_S.EXPIRED}) | _ERASABLE,
    _S.FAILED: _ERASABLE,
    _S.REJECTED: _ERASABLE,
    _S.EXPIRED: _ERASABLE,
    _S.ERASED: frozenset(),
}


def counts_toward_cap(status: SnapStatus, upload_expires_at: datetime, now: datetime) -> bool:
    """Whether a snap counts against ``snaps_per_session_max``: a rejected snap and an upload URL
    that expired unused do not, so a failed attempt can be taken again."""
    if status is SnapStatus.REJECTED:
        return False
    return not (status is SnapStatus.PENDING_UPLOAD and upload_expires_at <= now)


def can_transition(src: SnapStatus, dst: SnapStatus) -> bool:
    """Whether a snap in ``src`` may move to ``dst``."""
    return dst in TRANSITIONS[src]


def max_snap_bytes(settings: Settings) -> int:
    """The largest accepted upload in bytes (``snap_max_mb``, SPEC:353)."""
    return settings.snap_max_mb * _BYTES_PER_MB


def check_upload(content_type: str, byte_size: int, settings: Settings) -> SnapRefusal | None:
    """The refusal for an upload of ``content_type`` and ``byte_size``, or ``None`` (AC-4.2).

    The type is checked first and exactly (the client sends ``image/jpeg``, PATTERNS:83)."""
    if content_type not in settings.snap_content_types:
        return SnapRefusal.UNSUPPORTED_TYPE
    if byte_size <= 0:
        return SnapRefusal.EMPTY
    if byte_size > max_snap_bytes(settings):
        return SnapRefusal.TOO_LARGE
    return None


def user_prefix(user_id: UUID) -> str:
    """The name prefix of every blob of ``user_id``, in either container."""
    return f"{user_id}/"


def upload_blob_name(user_id: UUID, snap_id: UUID) -> str:
    """The raw upload's name in ``uploads``: derived by the server, one path per snap."""
    return f"{user_prefix(user_id)}{snap_id}.jpg"


def rendition_blob_name(user_id: UUID, snap_id: UUID, rendition: Rendition) -> str:
    """A processed rendition's name in ``proofs``."""
    return f"{user_prefix(user_id)}{snap_id}/{rendition.value}.jpg"


def upload_expiry(now: datetime, settings: Settings) -> datetime:
    """When an upload URL issued at ``now`` stops working (AC-4.1)."""
    return now + timedelta(minutes=settings.upload_sas_minutes)


def read_expiry(now: datetime, settings: Settings) -> datetime:
    """When a read URL issued at ``now`` stops working (AC-4.4)."""
    return now + timedelta(minutes=settings.read_sas_minutes)


def fits_pixel_cap(width: int, height: int, settings: Settings) -> bool:
    """Whether an image of ``width`` x ``height`` may be decoded (``snap_max_pixels``, T11)."""
    pixels = width * height
    return 0 < pixels <= settings.snap_max_pixels


def rendition_px(rendition: Rendition, settings: Settings) -> int:
    """The longest side of ``rendition`` in pixels (TECH-SPEC:127)."""
    if rendition is Rendition.DISPLAY:
        return settings.snap_display_px
    return settings.snap_thumb_px


def retry_allowed(attempts: int, settings: Settings) -> bool:
    """Whether a snap whose processing failed after ``attempts`` tries goes back for another."""
    return attempts < settings.media_max_attempts


def retention_cutoff(now: datetime, settings: Settings) -> datetime:
    """A ready snap whose ``ready_at`` is at or before this instant expires (AC-9.3)."""
    return now - timedelta(days=settings.media_retention_days)


# The statuses of a snap its owner did take inside a moment's span (integration round 3, RT2): it
# reached storage. A processing fault (``failed``) is not a missed capture; an upload never made
# (``pending_upload``), refused (``rejected``), aged out (``expired``) or erased is not a capture.
CAPTURED_STATUSES: frozenset[SnapStatus] = frozenset(
    {_S.UPLOADED, _S.PROCESSING, _S.READY, _S.FAILED}
)


def capture_span(settings: Settings) -> timedelta:
    """How long after a moment's ``fire_at`` its pair may be uploaded (integration round 3, RT2).

    A trigger is never earlier than ``fire_at`` nor later than the catch-up
    (``moment_late_catchup_seconds``), the push waits out the foreground ack, and the capture
    window and the upload grace follow it. ``snaps.moment_id`` is never written yet, so the
    moment job's capture probe counts a front and a back snap of the session uploaded in
    ``[fire_at, fire_at + capture_span)``; the span stays below ``snap_min_gap_minutes``
    (``tests/domain/test_snaps.py``), so two moments of one session never share a snap.
    """
    return timedelta(
        seconds=settings.moment_late_catchup_seconds
        + settings.foreground_ack_seconds
        + settings.snap_window_seconds
        + settings.snap_upload_grace_seconds
    )
