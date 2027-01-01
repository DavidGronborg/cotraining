"""The media job's step on the fakes (W14a, wp4-media-pipeline; AC-4.2, AC-4.3, T11).

Images are generated here (solid colours with a synthetic EXIF block holding GPS and maker
fields, and an ICC placeholder); no image file is committed. A rendition carries no metadata and
respects the size caps; the raw upload is gone after success and after a permanent failure; a
storage error retries after the backoff and ends ``failed`` after ``media_max_attempts``; an image
over the pixel cap fails without being decoded. Rework round 2: a snap whose owner's deletion is
requested, before or while it is processed, never turns ``ready`` and loses every blob (F-C1); a
refused ``finish_ready`` counts as dropped, not failed (F-m5); the download cap, the attempt limit
of a run that died mid-snap and an MPO JPEG are pinned (F-m2, F-m3).
"""

from __future__ import annotations

import dataclasses
import io
import threading
import uuid
from datetime import timedelta
from unittest import mock

import pytest
from PIL import Image, ImageFile

from cotraining.app.ports import PROOFS, UPLOADS
from cotraining.domain.snaps import SnapSide, max_snap_bytes
from tests.app.planning_support import Pair
from tests.app.snaps_support import (
    GPS_IFD,
    MAKE,
    SnapWorld,
    camera_live,
    ready_pair,
    synthetic_jpeg,
    synthetic_png,
)

JPEG = "image/jpeg"


@pytest.fixture
def world() -> SnapWorld:
    return SnapWorld()


@pytest.fixture
async def pair(world: SnapWorld) -> Pair:
    return await ready_pair(world)


async def _uploaded(world: SnapWorld, pair: Pair, data: bytes) -> tuple[uuid.UUID, str]:
    session = await camera_live(world, pair.a)
    intent = await world.snaps.request_upload(pair.a, session.id, SnapSide.FRONT, JPEG, 10)
    name = world.snaps_store.rows[intent.snap_id].upload_blob
    assert name is not None
    world.blobs.simulate_upload(UPLOADS, name, data, JPEG)
    await world.snaps.complete(pair.a, intent.snap_id)
    return intent.snap_id, name


def _metadata_free(data: bytes) -> Image.Image:
    image = Image.open(io.BytesIO(data))
    assert image.format == "JPEG"
    assert dict(image.getexif()) == {}
    assert image.getexif().get_ifd(GPS_IFD) == {}
    assert "exif" not in image.info
    assert "icc_profile" not in image.info
    assert not any(str(key).lower().startswith("xmp") for key in image.info)
    return image


def test_the_synthetic_fixture_does_carry_the_metadata_a_rendition_must_lose() -> None:
    original = Image.open(io.BytesIO(synthetic_jpeg()))
    assert original.getexif()[MAKE] == "maker-synthetic"
    assert original.getexif().get_ifd(GPS_IFD) != {}
    assert "icc_profile" in original.info


async def test_a_snap_becomes_ready_with_two_metadata_free_renditions(
    world: SnapWorld, pair: Pair
) -> None:
    snap_id, raw = await _uploaded(world, pair, synthetic_jpeg(2000, 1500))
    events = len(world.events)
    world.blobs.threads.clear()
    report = await world.processor.run_once()
    assert (report.claimed, report.ready, report.failed, report.retried) == (1, 1, 0, 0)
    row = world.snaps_store.rows[snap_id]
    assert row.status == "ready"
    assert row.upload_blob is None
    assert row.display_blob == f"{pair.a}/{snap_id}/display.jpg"
    assert row.thumb_blob == f"{pair.a}/{snap_id}/thumb.jpg"
    assert world.blobs.blob(UPLOADS, raw) is None  # the raw upload is gone
    display = world.blobs.blob(PROOFS, row.display_blob)
    thumb = world.blobs.blob(PROOFS, row.thumb_blob)
    assert display is not None and thumb is not None
    assert display.content_type == JPEG
    assert max(_metadata_free(display.data).size) == world.settings.snap_display_px
    assert max(_metadata_free(thumb.data).size) == world.settings.snap_thumb_px
    assert len(world.events) == events  # processing is bookkeeping: no event
    loop = threading.get_ident()
    assert world.blobs.threads and all(t != loop for t in world.blobs.threads)


async def test_a_small_image_is_never_upscaled(world: SnapWorld, pair: Pair) -> None:
    snap_id, _ = await _uploaded(world, pair, synthetic_jpeg(200, 100))
    await world.processor.run_once()
    row = world.snaps_store.rows[snap_id]
    assert row.display_blob is not None
    display = world.blobs.blob(PROOFS, row.display_blob)
    assert display is not None
    assert _metadata_free(display.data).size == (200, 100)


@pytest.mark.parametrize(
    ("data", "code"),
    [(synthetic_png(), "not_an_image"), (b"not an image at all", "not_an_image")],
)
async def test_a_file_that_is_not_a_jpeg_fails_at_once_and_its_upload_goes(
    world: SnapWorld, pair: Pair, data: bytes, code: str
) -> None:
    snap_id, raw = await _uploaded(world, pair, data)
    report = await world.processor.run_once()
    assert report.failed == 1
    row = world.snaps_store.rows[snap_id]
    assert (row.status, row.failure_code, row.attempts) == ("failed", code, 1)
    assert world.blobs.blob(UPLOADS, raw) is None
    assert world.blobs.names(PROOFS) == []


async def test_an_image_over_the_pixel_cap_fails_without_being_decoded(
    world: SnapWorld, pair: Pair
) -> None:
    side = int(world.settings.snap_max_pixels**0.5) + 1
    snap_id, raw = await _uploaded(world, pair, synthetic_jpeg(side, side))
    with (
        mock.patch("PIL.ImageOps.exif_transpose") as transpose,
        mock.patch.object(ImageFile.ImageFile, "load", autospec=True) as load,
    ):
        await world.processor.run_once()
    transpose.assert_not_called()
    load.assert_not_called()  # no pixel was decoded (F-m4: neither a load nor a convert ran)
    row = world.snaps_store.rows[snap_id]
    assert (row.status, row.failure_code) == ("failed", "too_many_pixels")
    assert world.blobs.blob(UPLOADS, raw) is None


async def test_a_storage_error_retries_and_ends_failed_after_the_attempt_limit(
    world: SnapWorld, pair: Pair
) -> None:
    snap_id, raw = await _uploaded(world, pair, synthetic_jpeg(64, 48))
    limit = world.settings.media_max_attempts
    backoff = timedelta(seconds=world.settings.media_retry_backoff_seconds)
    for attempt in range(1, limit + 1):
        world.blobs.fail["download"] = OSError("synthetic storage outage")
        report = await world.processor.run_once()
        world.clock.advance(backoff)
        row = world.snaps_store.rows[snap_id]
        assert row.attempts == attempt
        if attempt < limit:
            assert report.retried == 1
            assert (row.status, row.failure_code) == ("uploaded", "storage_error")
        else:
            assert report.failed == 1
            assert (row.status, row.failure_code) == ("failed", "storage_error")
    assert world.blobs.blob(UPLOADS, raw) is None


async def test_a_failed_rendition_write_is_retried_and_then_succeeds(
    world: SnapWorld, pair: Pair
) -> None:
    snap_id, _ = await _uploaded(world, pair, synthetic_jpeg(64, 48))
    world.blobs.fail["put"] = OSError("synthetic storage outage")
    assert (await world.processor.run_once()).retried == 1
    world.clock.advance(timedelta(seconds=world.settings.media_retry_backoff_seconds))
    assert (await world.processor.run_once()).ready == 1
    assert world.snaps_store.rows[snap_id].status == "ready"


async def test_a_missing_upload_fails_as_missing(world: SnapWorld, pair: Pair) -> None:
    snap_id, raw = await _uploaded(world, pair, synthetic_jpeg(64, 48))
    world.blobs.delete(UPLOADS, raw)
    await world.processor.run_once()
    row = world.snaps_store.rows[snap_id]
    assert (row.status, row.failure_code) == ("failed", "missing_upload")


async def test_a_stale_claim_is_taken_again_and_a_fresh_one_is_not(
    world: SnapWorld, pair: Pair
) -> None:
    snap_id, _ = await _uploaded(world, pair, synthetic_jpeg(64, 48))
    claims = await world.claims.claim(
        world.clock.now(), world.settings.media_claim_lease_seconds, 5
    )
    assert [c.id for c in claims] == [snap_id]
    assert (await world.processor.run_once()).claimed == 0  # held by the first claim
    world.clock.advance(timedelta(seconds=world.settings.media_claim_lease_seconds + 1))
    report = await world.processor.run_once()
    assert (report.claimed, report.ready) == (1, 1)
    assert world.snaps_store.rows[snap_id].attempts == 2


async def test_one_bad_snap_never_stops_the_others(world: SnapWorld, pair: Pair) -> None:
    first, _ = await _uploaded(world, pair, b"garbage")
    session = world.row(world.snaps_store.rows[first].planned_session_id)
    intent = await world.snaps.request_upload(pair.a, session.id, SnapSide.BACK, JPEG, 10)
    name = world.snaps_store.rows[intent.snap_id].upload_blob
    assert name is not None
    world.blobs.simulate_upload(UPLOADS, name, synthetic_jpeg(64, 48), JPEG)
    await world.snaps.complete(pair.a, intent.snap_id)
    report = await world.processor.run_once()
    assert (report.claimed, report.ready, report.failed) == (2, 1, 1)


async def test_a_released_snap_waits_out_the_backoff(world: SnapWorld, pair: Pair) -> None:
    # Rework round 2, F-M1: a retry is not claimed again at once.
    snap_id, _ = await _uploaded(world, pair, synthetic_jpeg(64, 48))
    world.blobs.fail["download"] = OSError("synthetic storage outage")
    assert (await world.processor.run_once()).retried == 1
    assert (await world.processor.run_once()).claimed == 0
    world.clock.advance(timedelta(seconds=world.settings.media_retry_backoff_seconds - 1))
    assert (await world.processor.run_once()).claimed == 0
    world.clock.advance(timedelta(seconds=1))
    assert (await world.processor.run_once()).ready == 1
    assert world.snaps_store.rows[snap_id].attempts == 2


async def test_an_upload_grown_past_the_cap_fails_too_large(world: SnapWorld, pair: Pair) -> None:
    # F-m3: complete saw a small blob; the client wrote it again larger inside the URL's minutes.
    snap_id, raw = await _uploaded(world, pair, synthetic_jpeg(64, 48))
    world.blobs.simulate_upload(UPLOADS, raw, b"x" * (max_snap_bytes(world.settings) + 1), JPEG)
    report = await world.processor.run_once()
    assert (report.failed, report.ready) == (1, 0)
    row = world.snaps_store.rows[snap_id]
    assert (row.status, row.failure_code) == ("failed", "too_large")
    assert world.blobs.blob(UPLOADS, raw) is None


async def test_a_snap_claimed_past_the_attempt_limit_fails_and_loses_a_partial_write(
    world: SnapWorld, pair: Pair
) -> None:
    # F-m3: runs that died mid-snap used up the attempts; the last of them wrote one rendition.
    snap_id, raw = await _uploaded(world, pair, synthetic_jpeg(64, 48))
    lease = timedelta(seconds=world.settings.media_claim_lease_seconds + 1)
    for _ in range(world.settings.media_max_attempts):
        await world.claims.claim(world.clock.now(), world.settings.media_claim_lease_seconds, 5)
        world.clock.advance(lease)
    world.blobs.put(PROOFS, f"{pair.a}/{snap_id}/display.jpg", b"partial", JPEG)
    report = await world.processor.run_once()
    assert (report.claimed, report.failed) == (1, 1)
    row = world.snaps_store.rows[snap_id]
    assert (row.status, row.failure_code) == ("failed", "storage_error")
    assert row.attempts == world.settings.media_max_attempts + 1
    assert world.blobs.names(PROOFS) == []
    assert world.blobs.blob(UPLOADS, raw) is None


async def test_a_jpeg_with_an_mpf_secondary_image_is_a_jpeg(world: SnapWorld, pair: Pair) -> None:
    # F-m2: a phone JPEG with an MPF image opens as MPO; its first frame becomes the renditions.
    out = io.BytesIO()
    first = Image.new("RGB", (64, 48), (200, 40, 40))
    first.save(out, format="MPO", save_all=True, append_images=[Image.new("RGB", (32, 24))])
    assert Image.open(io.BytesIO(out.getvalue())).format == "MPO"
    snap_id, _ = await _uploaded(world, pair, out.getvalue())
    assert (await world.processor.run_once()).ready == 1
    row = world.snaps_store.rows[snap_id]
    assert row.display_blob is not None
    display = world.blobs.blob(PROOFS, row.display_blob)
    assert display is not None
    assert _metadata_free(display.data).size == (64, 48)


def _request_erasure(world: SnapWorld, user_id: uuid.UUID) -> None:
    users = world.store.tables.users
    users[user_id] = dataclasses.replace(users[user_id], erasure_requested_at=world.clock.now())


async def test_an_erasing_owners_snap_is_never_processed(world: SnapWorld, pair: Pair) -> None:
    # Rework round 2, F-C1: the deletion was requested before the claim.
    snap_id, raw = await _uploaded(world, pair, synthetic_jpeg(64, 48))
    _request_erasure(world, pair.a)
    report = await world.processor.run_once()
    assert (report.claimed, report.dropped, report.failed, report.ready) == (1, 1, 0, 0)
    assert not [c for c in world.blobs.calls if c[0] in {"download", "put"}]
    row = world.snaps_store.rows[snap_id]
    assert (row.status, row.failure_code) == ("failed", "missing_upload")
    assert world.blobs.blob(UPLOADS, raw) is None
    assert world.blobs.names(PROOFS) == []


async def test_a_deletion_requested_while_processing_leaves_no_rendition(
    world: SnapWorld, pair: Pair
) -> None:
    # F-C1: the request lands after the renditions are written, before the snap turns ready.
    snap_id, raw = await _uploaded(world, pair, synthetic_jpeg(64, 48))

    async def erase_now(_: uuid.UUID) -> None:
        assert len(world.blobs.names(PROOFS)) == 2  # written
        _request_erasure(world, pair.a)

    world.claims.before_finish = erase_now
    report = await world.processor.run_once()
    assert (report.dropped, report.failed, report.ready) == (1, 0, 0)
    row = world.snaps_store.rows[snap_id]
    assert row.status == "failed"
    assert (row.display_blob, row.thumb_blob, row.upload_blob) == (None, None, None)
    assert world.blobs.names(PROOFS) == []
    assert world.blobs.blob(UPLOADS, raw) is None


async def test_a_failed_cleanup_leaves_the_snap_for_its_lease(world: SnapWorld, pair: Pair) -> None:
    # F-C1: a delete that raises leaves the snap processing; a claim after the lease cleans up.
    snap_id, _ = await _uploaded(world, pair, synthetic_jpeg(64, 48))

    async def erase_now(_: uuid.UUID) -> None:
        _request_erasure(world, pair.a)

    world.claims.before_finish = erase_now
    world.blobs.fail["delete"] = OSError("synthetic storage outage")
    report = await world.processor.run_once()
    assert report.errors == ("OSError",)
    assert world.snaps_store.rows[snap_id].status == "processing"
    assert len(world.blobs.names(PROOFS)) == 2
    world.claims.before_finish = None
    world.clock.advance(timedelta(seconds=world.settings.media_claim_lease_seconds + 1))
    assert (await world.processor.run_once()).dropped == 1
    assert world.blobs.names(PROOFS) == []
    assert world.snaps_store.rows[snap_id].status == "failed"


async def test_a_snap_retaken_by_another_run_is_dropped_not_failed(
    world: SnapWorld, pair: Pair
) -> None:
    # F-m5: finish_ready refused because another run finished the snap after the lease; this run
    # counts it dropped and leaves that run's renditions alone.
    snap_id, _ = await _uploaded(world, pair, synthetic_jpeg(64, 48))

    async def other_run_finished(sid: uuid.UUID) -> None:
        rows = world.snaps_store.rows
        rows[sid] = dataclasses.replace(rows[sid], status="ready")

    world.claims.before_finish = other_run_finished
    report = await world.processor.run_once()
    assert (report.claimed, report.dropped, report.failed, report.ready) == (1, 1, 0, 0)
    assert world.snaps_store.rows[snap_id].status == "ready"
    assert len(world.blobs.names(PROOFS)) == 2
