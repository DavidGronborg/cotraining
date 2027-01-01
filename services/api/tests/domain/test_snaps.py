"""The snap rules (W14a, wp4-media-pipeline; AC-4.1 to AC-4.4): written before
``cotraining.domain.snaps``."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from cotraining.domain.snaps import (
    CAPTURED_STATUSES,
    TRANSITIONS,
    MediaFailure,
    Rendition,
    SnapEventKind,
    SnapRefusal,
    SnapSide,
    SnapStatus,
    can_transition,
    capture_span,
    check_upload,
    counts_toward_cap,
    fits_pixel_cap,
    max_snap_bytes,
    read_expiry,
    rendition_blob_name,
    rendition_px,
    retention_cutoff,
    retry_allowed,
    upload_blob_name,
    upload_expiry,
    user_prefix,
)
from cotraining.settings import Settings

SETTINGS = Settings()
NOW = datetime(2026, 3, 2, 7, 0, tzinfo=UTC)
USER = UUID("00000000-0000-7000-8000-00000000000a")  # user-synthetic-a
SNAP = UUID("00000000-0000-7000-8000-0000000000f1")
S = SnapStatus

ALLOWED: set[tuple[SnapStatus, SnapStatus]] = {
    (S.PENDING_UPLOAD, S.UPLOADED),
    (S.PENDING_UPLOAD, S.REJECTED),
    (S.UPLOADED, S.PROCESSING),
    (S.PROCESSING, S.READY),
    (S.PROCESSING, S.UPLOADED),
    (S.PROCESSING, S.FAILED),
    (S.READY, S.EXPIRED),
} | {(src, S.ERASED) for src in SnapStatus if src is not S.ERASED}


@pytest.mark.parametrize("src", list(SnapStatus))
@pytest.mark.parametrize("dst", list(SnapStatus))
def test_every_transition_is_allowed_or_refused_by_the_table(
    src: SnapStatus, dst: SnapStatus
) -> None:
    assert can_transition(src, dst) is ((src, dst) in ALLOWED)


def test_the_table_names_every_status() -> None:
    assert set(TRANSITIONS) == set(SnapStatus)


def test_erased_is_final() -> None:
    assert TRANSITIONS[S.ERASED] == frozenset()


def test_status_codes_are_the_database_codes() -> None:
    assert [s.value for s in SnapStatus] == [
        "pending_upload",
        "uploaded",
        "processing",
        "ready",
        "failed",
        "rejected",
        "expired",
        "erased",
    ]
    assert [s.value for s in SnapSide] == ["front", "back"]
    assert [r.value for r in Rendition] == ["display", "thumb"]
    assert [k.value for k in SnapEventKind] == [
        "snap_upload_issued",
        "snap_uploaded",
        "snap_rejected",
    ]
    assert [f.value for f in MediaFailure] == [
        "not_an_image",
        "too_many_pixels",
        "storage_error",
        "missing_upload",
    ]


def test_the_size_cap_is_snap_max_mb() -> None:
    assert max_snap_bytes(SETTINGS) == SETTINGS.snap_max_mb * 1024 * 1024


def test_a_jpeg_at_the_cap_is_accepted() -> None:
    assert check_upload("image/jpeg", max_snap_bytes(SETTINGS), SETTINGS) is None


def test_one_byte_over_the_cap_is_too_large() -> None:
    assert check_upload("image/jpeg", max_snap_bytes(SETTINGS) + 1, SETTINGS) is (
        SnapRefusal.TOO_LARGE
    )


@pytest.mark.parametrize("size", [0, -1])
def test_an_empty_upload_is_refused(size: int) -> None:
    assert check_upload("image/jpeg", size, SETTINGS) is SnapRefusal.EMPTY


@pytest.mark.parametrize(
    "content_type", ["image/png", "image/heic", "text/plain", "", "IMAGE/JPEG"]
)
def test_another_type_is_unsupported(content_type: str) -> None:
    assert check_upload(content_type, 1, SETTINGS) is SnapRefusal.UNSUPPORTED_TYPE


def test_the_type_is_checked_before_the_size() -> None:
    assert check_upload("image/png", max_snap_bytes(SETTINGS) + 1, SETTINGS) is (
        SnapRefusal.UNSUPPORTED_TYPE
    )


def test_blob_names_hold_only_ids() -> None:
    assert upload_blob_name(USER, SNAP) == f"{USER}/{SNAP}.jpg"
    assert rendition_blob_name(USER, SNAP, Rendition.DISPLAY) == f"{USER}/{SNAP}/display.jpg"
    assert rendition_blob_name(USER, SNAP, Rendition.THUMB) == f"{USER}/{SNAP}/thumb.jpg"


def test_every_blob_of_a_user_is_under_the_user_prefix() -> None:
    prefix = user_prefix(USER)
    assert prefix == f"{USER}/"
    assert upload_blob_name(USER, SNAP).startswith(prefix)
    for rendition in Rendition:
        assert rendition_blob_name(USER, SNAP, rendition).startswith(prefix)


def test_the_upload_url_expires_after_upload_sas_minutes() -> None:
    assert upload_expiry(NOW, SETTINGS) == NOW + timedelta(minutes=SETTINGS.upload_sas_minutes)


def test_the_read_url_expires_after_read_sas_minutes() -> None:
    assert read_expiry(NOW, SETTINGS) == NOW + timedelta(minutes=SETTINGS.read_sas_minutes)


def test_the_pixel_cap_is_inclusive() -> None:
    cap = SETTINGS.snap_max_pixels
    assert fits_pixel_cap(cap, 1, SETTINGS)
    assert not fits_pixel_cap(cap + 1, 1, SETTINGS)
    assert not fits_pixel_cap(0, 1, SETTINGS)


def test_rendition_sizes_come_from_settings() -> None:
    assert rendition_px(Rendition.DISPLAY, SETTINGS) == SETTINGS.snap_display_px
    assert rendition_px(Rendition.THUMB, SETTINGS) == SETTINGS.snap_thumb_px


def test_a_retry_is_allowed_below_the_attempt_limit_only() -> None:
    limit = SETTINGS.media_max_attempts
    assert retry_allowed(limit - 1, SETTINGS)
    assert not retry_allowed(limit, SETTINGS)


def test_retention_keeps_day_90_and_expires_day_91() -> None:
    cutoff = retention_cutoff(NOW, SETTINGS)
    day_90 = NOW - timedelta(days=SETTINGS.media_retention_days) + timedelta(seconds=1)
    day_91 = NOW - timedelta(days=SETTINGS.media_retention_days + 1)
    assert day_90 > cutoff
    assert day_91 <= cutoff


def test_a_rejected_snap_and_an_expired_unused_url_free_their_place_under_the_cap() -> None:
    later = NOW + timedelta(minutes=SETTINGS.upload_sas_minutes)
    assert not counts_toward_cap(S.REJECTED, later, NOW)
    assert counts_toward_cap(S.PENDING_UPLOAD, later, NOW)
    assert not counts_toward_cap(S.PENDING_UPLOAD, NOW, NOW)
    for status in (S.UPLOADED, S.PROCESSING, S.READY, S.FAILED, S.EXPIRED, S.ERASED):
        assert counts_toward_cap(status, NOW - timedelta(days=1), NOW)


# --- The moment job's capture span (integration round 3, RT2) ---------------------------------


def test_the_capture_span_is_catchup_ack_window_and_grace() -> None:
    # 90 + 5 + 120 + 60 with the defaults.
    assert capture_span(SETTINGS) == timedelta(seconds=275)


def test_two_moments_of_one_session_never_share_a_snap() -> None:
    # The probe's time rule is exact only while the span is shorter than the moments' gap.
    assert capture_span(SETTINGS) < timedelta(minutes=SETTINGS.snap_min_gap_minutes)


def test_a_snap_that_reached_storage_counts_as_captured() -> None:
    assert frozenset({S.UPLOADED, S.PROCESSING, S.READY, S.FAILED}) == CAPTURED_STATUSES
    for status in (S.PENDING_UPLOAD, S.REJECTED, S.EXPIRED, S.ERASED):
        assert status not in CAPTURED_STATUSES
