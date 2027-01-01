"""The snap commands on the fakes (W14a, wp4-media-pipeline; AC-4.1, AC-4.2, AC-4.4, AC-X2).

Upload intent for the owner's live camera session only, the per-side cap, one event per state
change and none on a refusal, the URL's expiry, ``complete`` that never reads bytes, rejects and
deletes a bad upload, survives a failed wake-up, and the members-only read of a ready snap. Every
blob call runs off the event loop.
"""

from __future__ import annotations

import copy
import threading
import uuid
from datetime import timedelta

import pytest

from cotraining.app.events import NewEvent
from cotraining.app.live.signals import MAPPED_TYPES, signals_for
from cotraining.app.ports import PROOFS, UPLOADS
from cotraining.app.snaps.model import SnapConflict, SnapNotFound, SnapRefused
from cotraining.domain.snaps import (
    Rendition,
    SnapEventKind,
    SnapSide,
    max_snap_bytes,
    upload_blob_name,
)
from tests.app.checkin_support import first_session
from tests.app.planning_support import Pair
from tests.app.snaps_support import SnapWorld, camera_live, ready_pair, synthetic_jpeg

JPEG = "image/jpeg"


@pytest.fixture
def world() -> SnapWorld:
    return SnapWorld()


@pytest.fixture
async def pair(world: SnapWorld) -> Pair:
    return await ready_pair(world)


async def _refused(world: SnapWorld, call: object, kind: type[Exception], code: str | None) -> None:
    events = len(world.events)
    rows = copy.deepcopy(world.snaps_store.rows)
    with pytest.raises(kind) as caught:
        await call  # type: ignore[misc]
    if code is not None:
        assert getattr(caught.value, "code", None) == code
    assert len(world.events) == events
    assert world.snaps_store.rows == rows


async def test_the_owner_of_a_live_camera_session_gets_one_upload_url(
    world: SnapWorld, pair: Pair
) -> None:
    session = await camera_live(world, pair.a)
    before = len(world.events)
    intent = await world.snaps.request_upload(pair.a, session.id, SnapSide.FRONT, JPEG, 1000)
    row = world.snaps_store.rows[intent.snap_id]
    assert row.status == "pending_upload"
    assert row.upload_blob == upload_blob_name(pair.a, intent.snap_id)
    assert intent.expires_at == world.clock.now() + timedelta(
        minutes=world.settings.upload_sas_minutes
    )
    assert intent.url.startswith(f"fake://{UPLOADS}/{row.upload_blob}?")
    assert intent.headers == {"x-ms-blob-type": "BlockBlob", "x-ms-blob-content-type": JPEG}
    assert world.event_types()[before:] == ["snap_upload_issued"]
    payload = world.events[-1].payload
    assert set(payload) == {"user_id", "session_id", "snap_id", "side"}
    assert intent.url not in repr(intent)


async def test_upload_refusals_write_nothing(world: SnapWorld, pair: Pair) -> None:
    session = await camera_live(world, pair.a)
    request = world.snaps.request_upload
    await _refused(
        world,
        request(pair.a, session.id, SnapSide.FRONT, "image/png", 10),
        SnapRefused,
        "unsupported_type",
    )
    too_big = max_snap_bytes(world.settings) + 1
    await _refused(
        world, request(pair.a, session.id, SnapSide.FRONT, JPEG, too_big), SnapRefused, "too_large"
    )
    # The partner's session, even live, is not the caller's: the one 404.
    await _refused(world, request(pair.b, session.id, SnapSide.FRONT, JPEG, 10), SnapNotFound, None)
    await _refused(
        world, request(pair.a, uuid.UUID(int=999), SnapSide.FRONT, JPEG, 10), SnapNotFound, None
    )
    assert world.blobs.calls == []


async def test_a_session_that_is_not_live_or_manual_takes_no_snap(
    world: SnapWorld, pair: Pair
) -> None:
    planned = first_session(world, pair.a)
    await _refused(
        world,
        world.snaps.request_upload(pair.a, planned.id, SnapSide.FRONT, JPEG, 10),
        SnapConflict,
        "session_not_live",
    )
    world.at(planned.slot_start_at)
    await world.checkin.start(pair.a, planned.id)  # the manual Start (cotraining-D8)
    await _refused(
        world,
        world.snaps.request_upload(pair.a, planned.id, SnapSide.FRONT, JPEG, 10),
        SnapConflict,
        "not_camera_session",
    )


async def test_the_cap_is_per_side_and_frees_rejected_and_expired_unused_urls(
    world: SnapWorld, pair: Pair
) -> None:
    session = await camera_live(world, pair.a)
    cap = world.settings.snaps_per_session_max
    for _ in range(cap):
        await world.snaps.request_upload(pair.a, session.id, SnapSide.FRONT, JPEG, 10)
    await _refused(
        world,
        world.snaps.request_upload(pair.a, session.id, SnapSide.FRONT, JPEG, 10),
        SnapConflict,
        "snap_limit_reached",
    )
    await world.snaps.request_upload(pair.a, session.id, SnapSide.BACK, JPEG, 10)  # other side
    # Unused URLs expire: their places free up.
    world.clock.advance(timedelta(minutes=world.settings.upload_sas_minutes))
    await world.snaps.request_upload(pair.a, session.id, SnapSide.FRONT, JPEG, 10)


async def _uploaded_intent(world: SnapWorld, owner: uuid.UUID, session_id: uuid.UUID) -> uuid.UUID:
    intent = await world.snaps.request_upload(owner, session_id, SnapSide.FRONT, JPEG, 10)
    name = world.snaps_store.rows[intent.snap_id].upload_blob
    assert name is not None
    world.blobs.simulate_upload(UPLOADS, name, synthetic_jpeg(), JPEG)
    return intent.snap_id


async def test_complete_after_the_upload_url_expired_is_refused(
    world: SnapWorld, pair: Pair
) -> None:
    session = await camera_live(world, pair.a)
    snap_id = await _uploaded_intent(world, pair.a, session.id)
    row = world.snaps_store.rows[snap_id]
    name = row.upload_blob
    assert name is not None
    world.at(row.upload_expires_at)  # exactly at expiry: count_open no longer counts it
    before = len(world.events)
    with pytest.raises(SnapConflict) as caught:
        await world.snaps.complete(pair.a, snap_id)
    assert caught.value.code == "upload_expired"
    after = world.snaps_store.rows[snap_id]
    assert (after.status, after.byte_size, after.uploaded_at) == ("pending_upload", None, None)
    assert world.blobs.blob(UPLOADS, name) is None  # the raw blob is deleted
    assert len(world.events) == before
    assert world.wakeup.woken == 0


async def test_an_expired_url_cannot_bypass_the_side_cap(world: SnapWorld, pair: Pair) -> None:
    session = await camera_live(world, pair.a)
    cap = world.settings.snaps_per_session_max
    sas = timedelta(minutes=world.settings.upload_sas_minutes)
    late = await _uploaded_intent(world, pair.a, session.id)  # uploaded, never completed in time
    world.clock.advance(sas - timedelta(minutes=1))
    others = [await _uploaded_intent(world, pair.a, session.id) for _ in range(cap - 1)]
    world.clock.advance(timedelta(minutes=1))  # ``late`` expires; the others do not
    replacement = await _uploaded_intent(world, pair.a, session.id)  # its place is free again
    with pytest.raises(SnapConflict) as caught:
        await world.snaps.complete(pair.a, late)
    assert caught.value.code == "upload_expired"
    for snap_id in [*others, replacement]:
        assert (await world.snaps.complete(pair.a, snap_id)).status == "uploaded"
    now = world.clock.now()
    assert await world.snaps_store.count_open(session.id, "front", now) == cap
    world.clock.advance(sas)
    assert await world.snaps_store.count_open(session.id, "front", world.clock.now()) == cap


async def test_complete_refuses_when_the_snap_expires_between_check_and_mark(
    world: SnapWorld, pair: Pair, monkeypatch: pytest.MonkeyPatch
) -> None:
    session = await camera_live(world, pair.a)
    snap_id = await _uploaded_intent(world, pair.a, session.id)

    async def expired_meanwhile(*_: object) -> bool:
        return False  # the SQL guard's answer once ``upload_expires_at <= at``

    monkeypatch.setattr(world.snaps_store, "mark_uploaded", expired_meanwhile)
    before = len(world.events)
    with pytest.raises(SnapConflict) as caught:
        await world.snaps.complete(pair.a, snap_id)
    assert caught.value.code == "upload_expired"
    assert world.snaps_store.rows[snap_id].status == "pending_upload"
    assert len(world.events) == before
    assert world.wakeup.woken == 0


async def test_a_failing_delete_of_an_expired_upload_still_refuses(
    world: SnapWorld, pair: Pair, caplog: pytest.LogCaptureFixture
) -> None:
    session = await camera_live(world, pair.a)
    snap_id = await _uploaded_intent(world, pair.a, session.id)
    world.at(world.snaps_store.rows[snap_id].upload_expires_at + timedelta(seconds=1))
    world.blobs.fail["delete"] = OSError("synthetic delete failure")
    with pytest.raises(SnapConflict) as caught:
        await world.snaps.complete(pair.a, snap_id)
    assert caught.value.code == "upload_expired"
    assert "OSError" in caplog.text
    assert "synthetic delete failure" not in caplog.text


async def test_complete_marks_uploaded_once_and_wakes_the_job_off_the_loop(
    world: SnapWorld, pair: Pair
) -> None:
    session = await camera_live(world, pair.a)
    intent = await world.snaps.request_upload(pair.a, session.id, SnapSide.BACK, JPEG, 2000)
    name = world.snaps_store.rows[intent.snap_id].upload_blob
    assert name is not None
    world.blobs.simulate_upload(UPLOADS, name, synthetic_jpeg(), JPEG)
    before = len(world.events)
    state = await world.snaps.complete(pair.a, intent.snap_id)
    assert state.status == "uploaded"
    assert world.event_types()[before:] == ["snap_uploaded"]
    assert world.wakeup.woken == 1
    row = world.snaps_store.rows[intent.snap_id]
    assert row.byte_size == len(synthetic_jpeg())
    # Never the bytes: complete only looks at the blob.
    assert {c[0] for c in world.blobs.calls} == {"upload_url", "stat"}
    loop = threading.get_ident()
    assert all(t != loop for t in world.blobs.threads + world.wakeup.threads)
    # A second complete answers the status and writes nothing.
    again = await world.snaps.complete(pair.a, intent.snap_id)
    assert again.status == "uploaded"
    assert len(world.events) == before + 1
    assert world.wakeup.woken == 1


async def test_complete_before_the_upload_is_a_conflict_that_writes_nothing(
    world: SnapWorld, pair: Pair
) -> None:
    session = await camera_live(world, pair.a)
    intent = await world.snaps.request_upload(pair.a, session.id, SnapSide.FRONT, JPEG, 10)
    await _refused(
        world, world.snaps.complete(pair.a, intent.snap_id), SnapConflict, "not_uploaded"
    )
    await _refused(world, world.snaps.complete(pair.b, intent.snap_id), SnapNotFound, None)


@pytest.mark.parametrize(
    ("data", "content_type", "code"),
    [
        (b"x" * 16, "image/png", "unsupported_type"),
        (b"", JPEG, "empty"),
    ],
)
async def test_a_bad_upload_is_deleted_and_rejected_with_one_event(
    world: SnapWorld, pair: Pair, data: bytes, content_type: str, code: str
) -> None:
    session = await camera_live(world, pair.a)
    intent = await world.snaps.request_upload(pair.a, session.id, SnapSide.FRONT, JPEG, 10)
    name = world.snaps_store.rows[intent.snap_id].upload_blob
    assert name is not None
    world.blobs.simulate_upload(UPLOADS, name, data, content_type)
    before = len(world.events)
    with pytest.raises(SnapRefused) as caught:
        await world.snaps.complete(pair.a, intent.snap_id)
    assert caught.value.code == code
    assert world.blobs.blob(UPLOADS, name) is None
    row = world.snaps_store.rows[intent.snap_id]
    assert (row.status, row.failure_code, row.upload_blob) == ("rejected", code, None)
    assert world.event_types()[before:] == ["snap_rejected"]
    assert world.wakeup.woken == 0


async def test_an_oversized_upload_is_rejected(world: SnapWorld, pair: Pair) -> None:
    session = await camera_live(world, pair.a)
    intent = await world.snaps.request_upload(pair.a, session.id, SnapSide.FRONT, JPEG, 10)
    name = world.snaps_store.rows[intent.snap_id].upload_blob
    assert name is not None
    world.blobs.simulate_upload(UPLOADS, name, b"0" * (max_snap_bytes(world.settings) + 1), JPEG)
    with pytest.raises(SnapRefused) as caught:
        await world.snaps.complete(pair.a, intent.snap_id)
    assert caught.value.code == "too_large"
    assert world.blobs.names(UPLOADS) == []


async def test_a_failed_wake_up_leaves_the_snap_uploaded(world: SnapWorld, pair: Pair) -> None:
    session = await camera_live(world, pair.a)
    intent = await world.snaps.request_upload(pair.a, session.id, SnapSide.FRONT, JPEG, 10)
    name = world.snaps_store.rows[intent.snap_id].upload_blob
    assert name is not None
    world.blobs.simulate_upload(UPLOADS, name, synthetic_jpeg(), JPEG)
    world.wakeup.fail_next = True
    state = await world.snaps.complete(pair.a, intent.snap_id)
    assert state.status == "uploaded"
    assert world.snaps_store.rows[intent.snap_id].status == "uploaded"


async def _ready_snap(world: SnapWorld, pair: Pair) -> uuid.UUID:
    session = await camera_live(world, pair.a)
    intent = await world.snaps.request_upload(pair.a, session.id, SnapSide.BACK, JPEG, 10)
    name = world.snaps_store.rows[intent.snap_id].upload_blob
    assert name is not None
    world.blobs.simulate_upload(UPLOADS, name, synthetic_jpeg(), JPEG)
    await world.snaps.complete(pair.a, intent.snap_id)
    report = await world.processor.run_once()
    assert report.ready == 1
    return intent.snap_id


async def test_members_read_a_ready_snap_and_nobody_else(world: SnapWorld, pair: Pair) -> None:
    snap_id = await _ready_snap(world, pair)
    before = len(world.events)
    for member in (pair.a, pair.b):
        assert await world.snaps.can_see_snap(member, snap_id)
        url = await world.snaps.read_url(member, snap_id, Rendition.DISPLAY)
        assert url.side == "back"
        assert url.url.startswith(f"fake://{PROOFS}/")
        assert url.expires_at == world.clock.now() + timedelta(
            minutes=world.settings.read_sas_minutes
        )
    thumb = await world.snaps.read_url(pair.b, snap_id, Rendition.THUMB)
    assert "/thumb.jpg" in thumb.url
    assert len(world.events) == before  # reads write no event
    stranger = await world.user("user-synthetic-c")
    assert not await world.snaps.can_see_snap(stranger, snap_id)
    with pytest.raises(SnapNotFound):
        await world.snaps.read_url(stranger, snap_id, Rendition.DISPLAY)
    with pytest.raises(SnapNotFound):
        await world.snaps.read_url(pair.a, uuid.UUID(int=999), Rendition.DISPLAY)


async def test_a_snap_that_is_not_ready_has_no_read_url(world: SnapWorld, pair: Pair) -> None:
    session = await camera_live(world, pair.a)
    intent = await world.snaps.request_upload(pair.a, session.id, SnapSide.FRONT, JPEG, 10)
    assert await world.snaps.can_see_snap(pair.b, intent.snap_id)
    with pytest.raises(SnapNotFound):
        await world.snaps.read_url(pair.b, intent.snap_id, Rendition.DISPLAY)


async def test_a_block_hides_the_snap_from_both(world: SnapWorld, pair: Pair) -> None:
    snap_id = await _ready_snap(world, pair)
    await world.pacts.block(pair.a, pair.pact_id)
    for member in (pair.a, pair.b):
        assert not await world.snaps.can_see_snap(member, snap_id)
        with pytest.raises(SnapNotFound):
            await world.snaps.read_url(member, snap_id, Rendition.DISPLAY)


@pytest.mark.parametrize("kind", list(SnapEventKind))
def test_no_snap_event_reaches_the_live_channel(kind: SnapEventKind) -> None:
    # Integration round 3: the live channel's pg_notify and the media path do not collide; a snap
    # event maps to no live signal, so no snap command publishes on ct_live.
    assert kind.value not in MAPPED_TYPES
    event = NewEvent(
        type=kind.value,
        pact_id=uuid.UUID("00000000-0000-7000-8000-0000000000c1"),
        actor_id=uuid.UUID("00000000-0000-7000-8000-00000000000a"),
        payload={"snap_id": "00000000-0000-7000-8000-0000000000f1"},
    )
    assert signals_for(event) == ()
