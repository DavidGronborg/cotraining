"""The stored snaps on the real database (W14a, wp4-media-pipeline; AC-4.1, AC-4.3, AC-9.2, AC-9.3).

``SqlSnapStore`` as ``ct_api`` and the database twin of ``tests/app/test_snap_commands.py``: the
upload intent and ``complete`` each add exactly one ``domain_events`` row, a refusal none.
``SqlMediaClaims`` as ``ct_jobs``: two concurrent claims never take the same row, a stale claim is
taken again, a conditional write on the wrong status changes nothing, a released snap waits out
the backoff, and ``finish_ready`` refuses an owner whose deletion is requested (rework round 2,
F-M1, F-C1). ``SqlAssetRetention`` as
``ct_jobs``: day 91 expires, day 90 and a held owner's snap stay. The export as ``ct_api`` reads no
blob name; erasure as ``ct_erasure`` clears the user's rows and leaves the partner's. Synthetic
rows only; blobs are a fake.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator
from dataclasses import replace
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy import text

from cotraining.adapters.db.roles import API, ERASURE, JOBS
from cotraining.adapters.db.snaps import SqlAssetRetention, SqlMediaClaims
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.ports import PROOFS, UPLOADS, SnapRecord
from cotraining.app.snaps.commands import SnapService
from cotraining.app.snaps.model import SnapConflict, SnapRefused
from cotraining.domain.snaps import SnapSide
from cotraining.settings import DEFAULTS
from tests.db.support import TestDb
from tests.db.test_planning_migration import AT, SESSION, USER, _exec, _seeded
from tests.fakes import (
    FakeBlobStore,
    RecordingMediaWakeup,
    SequentialIds,
    SettableClock,
    StubLegalHold,
)

OTHER = uuid.UUID(int=81)  # user-synthetic-b, with a session of their own
OTHER_SESSION = uuid.UUID(int=82)
JPEG = "image/jpeg"


async def _sql(db: TestDb, sql: str, **params: object) -> list[tuple[Any, ...]]:
    engine = db.engine()
    try:
        async with engine.begin() as conn:
            result = await conn.execute(text(sql), params)
            return [tuple(r) for r in result.all()] if result.returns_rows else []
    finally:
        await engine.dispose()


async def _live_camera(db: TestDb) -> None:
    """``_seeded``'s user and session, plus a second user with a session; both live, camera."""
    await _seeded(db)
    await _exec(
        db,
        (
            "INSERT INTO users (id, email, display_name, timezone, locale, created_at) "
            "VALUES (:id, NULL, 'user-synthetic-b', 'Europe/Copenhagen', 'da', :at)",
            {"id": OTHER, "at": AT},
        ),
        (
            "INSERT INTO planned_sessions (id, pact_week_id, user_id, scheduled_day, "
            "slot_start_at, label, tags, status, created_at) SELECT :id, pact_week_id, :u, "
            "scheduled_day, slot_start_at, 'label-synthetic', ARRAY['tag-synthetic'], 'planned', "
            "created_at FROM planned_sessions WHERE id = :s",
            {"id": OTHER_SESSION, "u": OTHER, "s": SESSION},
        ),
        (
            "UPDATE planned_sessions SET status = 'live', started_at = :at, "
            "check_in_mode = 'camera', planned_minutes = 60",
            {"at": AT},
        ),
    )


def _snap(snap_id: uuid.UUID, user: uuid.UUID, session: uuid.UUID, **over: Any) -> SnapRecord:
    record = SnapRecord(
        id=snap_id,
        user_id=user,
        planned_session_id=session,
        side="front",
        status="pending_upload",
        content_type=JPEG,
        created_at=AT,
        upload_expires_at=AT + timedelta(minutes=DEFAULTS.upload_sas_minutes),
        upload_blob=f"{user}/{snap_id}.jpg",
    )
    return replace(record, **over)


async def _insert(db: TestDb, *snaps: SnapRecord) -> None:
    engine = db.engine(API)
    try:
        async with SqlUnitOfWork(engine) as uow:
            for snap in snaps:
                await uow.snaps.insert(snap)
            await uow.commit()
    finally:
        await engine.dispose()


async def _set(db: TestDb, snap_id: uuid.UUID, assignments: str, **params: object) -> None:
    await _sql(db, f"UPDATE snaps SET {assignments} WHERE id = :id", id=snap_id, **params)  # noqa: S608


@pytest.fixture
async def live(fresh_db: TestDb) -> AsyncIterator[TestDb]:
    await _live_camera(fresh_db)
    yield fresh_db


# --- the store and the commands as ct_api ----------------------------------------------------


async def test_the_store_inserts_counts_and_marks_conditionally(live: TestDb) -> None:
    first, second = uuid.UUID(int=90), uuid.UUID(int=91)
    await _insert(live, _snap(first, USER, SESSION), _snap(second, USER, SESSION))
    engine = live.engine(API)
    try:
        async with SqlUnitOfWork(engine) as uow:
            assert await uow.snaps.count_open(SESSION, "front", AT) == 2
            assert await uow.snaps.count_open(SESSION, "back", AT) == 0
            later = AT + timedelta(minutes=DEFAULTS.upload_sas_minutes)
            assert await uow.snaps.count_open(SESSION, "front", later) == 0  # expired unused
            assert await uow.snaps.mark_uploaded(first, 1234, AT)
            assert not await uow.snaps.mark_uploaded(first, 1, AT)  # no longer pending
            assert await uow.snaps.mark_rejected(second, "too_large")
            assert not await uow.snaps.mark_rejected(second, "too_large")
            await uow.commit()
        async with SqlUnitOfWork(engine) as uow:
            got = await uow.snaps.get(first)
            locked = await uow.snaps.lock(second)
            assert got is not None and (got.status, got.byte_size) == ("uploaded", 1234)
            assert locked is not None and (locked.status, locked.upload_blob) == ("rejected", None)
            assert await uow.snaps.count_open(SESSION, "front", AT) == 1
            assert await uow.snaps.get(uuid.UUID(int=999)) is None
    finally:
        await engine.dispose()


async def test_mark_uploaded_refuses_at_and_after_upload_expiry(live: TestDb) -> None:
    # Rework round 1, F-M3: the exact complement of ``_COUNT_OPEN``'s expiry, so an expired URL
    # that no longer counts toward the side's cap can never become ``uploaded``.
    early, late = uuid.UUID(int=95), uuid.UUID(int=96)
    await _insert(live, _snap(early, USER, SESSION), _snap(late, USER, SESSION))
    expires = AT + timedelta(minutes=DEFAULTS.upload_sas_minutes)
    engine = live.engine(API)
    try:
        async with SqlUnitOfWork(engine) as uow:
            assert await uow.snaps.mark_uploaded(early, 10, expires - timedelta(microseconds=1))
            assert not await uow.snaps.mark_uploaded(late, 10, expires)
            assert not await uow.snaps.mark_uploaded(late, 10, expires + timedelta(seconds=1))
            await uow.commit()
    finally:
        await engine.dispose()
    rows = {
        uuid.UUID(str(i)): (s, b, u)
        for i, s, b, u in await _sql(live, "SELECT id, status, byte_size, uploaded_at FROM snaps")
    }
    assert rows[early][:2] == ("uploaded", 10)
    assert rows[late] == ("pending_upload", None, None)


async def test_each_snap_command_writes_one_event_and_a_refusal_none(live: TestDb) -> None:
    engine = live.engine(API)
    clock = SettableClock(AT)
    blobs = FakeBlobStore()
    wakeup = RecordingMediaWakeup()
    service = SnapService(
        uow_factory=lambda: SqlUnitOfWork(engine),
        clock=clock,
        ids=SequentialIds(),
        settings=DEFAULTS,
        blobs=blobs,
        wakeup=wakeup,
    )

    async def events() -> list[str]:
        return [str(r[0]) for r in await _sql(live, "SELECT type FROM domain_events ORDER BY seq")]

    try:
        intent = await service.request_upload(USER, SESSION, SnapSide.FRONT, JPEG, 10)
        assert await events() == ["snap_upload_issued"]
        with pytest.raises(SnapRefused):
            await service.request_upload(USER, SESSION, SnapSide.FRONT, "image/png", 10)
        with pytest.raises(SnapConflict):
            await service.complete(USER, intent.snap_id)  # nothing uploaded
        assert await events() == ["snap_upload_issued"]
        name = f"{USER}/{intent.snap_id}.jpg"
        blobs.simulate_upload(UPLOADS, name, b"jpeg-synthetic", JPEG)
        state = await service.complete(USER, intent.snap_id)
        assert state.status == "uploaded"
        assert await events() == ["snap_upload_issued", "snap_uploaded"]
        payload = (await _sql(live, "SELECT payload FROM domain_events ORDER BY seq DESC"))[0][0]
        assert set(payload) == {"user_id", "session_id", "snap_id", "side"}
        assert wakeup.woken == 1
    finally:
        await engine.dispose()


# --- the media job's claims as ct_jobs -------------------------------------------------------


async def test_two_concurrent_claims_never_take_the_same_row(live: TestDb) -> None:
    ids = [uuid.UUID(int=100 + i) for i in range(6)]
    await _insert(live, *[_snap(i, USER, SESSION) for i in ids])
    await _sql(live, "UPDATE snaps SET status = 'uploaded', uploaded_at = :at", at=AT)
    engines = [live.engine(JOBS), live.engine(JOBS)]
    try:
        claims = [SqlMediaClaims(e) for e in engines]
        first, second = await asyncio.gather(
            claims[0].claim(AT, DEFAULTS.media_claim_lease_seconds, 4),
            claims[1].claim(AT, DEFAULTS.media_claim_lease_seconds, 4),
        )
    finally:
        for e in engines:
            await e.dispose()
    taken = [s.id for s in first] + [s.id for s in second]
    assert len(taken) == len(set(taken)) == len(ids)
    rows = await _sql(live, "SELECT DISTINCT status, attempts FROM snaps")
    assert rows == [("processing", 1)]


async def test_a_stale_claim_is_taken_again_and_writes_are_conditional(live: TestDb) -> None:
    snap_id = uuid.UUID(int=110)
    await _insert(live, _snap(snap_id, USER, SESSION))
    await _set(live, snap_id, "status = 'uploaded', uploaded_at = :at", at=AT)
    engine = live.engine(JOBS)
    lease = DEFAULTS.media_claim_lease_seconds
    try:
        claims = SqlMediaClaims(engine)
        assert [s.id for s in await claims.claim(AT, lease, 5)] == [snap_id]
        assert await claims.claim(AT + timedelta(seconds=lease - 1), lease, 5) == []
        again = await claims.claim(AT + timedelta(seconds=lease + 1), lease, 5)
        assert [(s.id, s.attempts) for s in again] == [(snap_id, 2)]
        assert await claims.release_retry(snap_id, "storage_error")
        assert not await claims.finish_ready(snap_id, "d", "t", AT)  # uploaded, not processing
        assert not await claims.mark_failed(snap_id, "storage_error")
        (claimed,) = await claims.claim(AT + timedelta(hours=1), lease, 5)
        assert claimed.failure_code == "storage_error"
        assert await claims.finish_ready(snap_id, "d.jpg", "t.jpg", AT)
    finally:
        await engine.dispose()
    rows = await _sql(live, "SELECT status, upload_blob, display_blob, failure_code FROM snaps")
    assert rows == [("ready", None, "d.jpg", None)]


async def test_a_released_snap_waits_out_the_backoff(live: TestDb) -> None:
    # Rework round 2, F-M1: claimed_at stays on release, so the next claim waits the backoff.
    snap_id = uuid.UUID(int=111)
    await _insert(live, _snap(snap_id, USER, SESSION))
    await _set(live, snap_id, "status = 'uploaded', uploaded_at = :at", at=AT)
    engine = live.engine(JOBS)
    lease = DEFAULTS.media_claim_lease_seconds
    backoff = DEFAULTS.media_retry_backoff_seconds
    try:
        claims = SqlMediaClaims(engine)
        assert [s.id for s in await claims.claim(AT, lease, 5, backoff)] == [snap_id]
        assert await claims.release_retry(snap_id, "storage_error")
        early = AT + timedelta(seconds=backoff - 1)
        assert await claims.claim(early, lease, 5, backoff) == []
        (again,) = await claims.claim(AT + timedelta(seconds=backoff), lease, 5, backoff)
        assert (again.id, again.attempts) == (snap_id, 2)
    finally:
        await engine.dispose()


async def test_finish_ready_refuses_an_owner_whose_deletion_is_requested(live: TestDb) -> None:
    # Rework round 2, F-C1: ct_jobs reads users.erasure_requested_at and nothing else new.
    mine, theirs = uuid.UUID(int=112), uuid.UUID(int=113)
    await _insert(live, _snap(mine, USER, SESSION), _snap(theirs, OTHER, OTHER_SESSION))
    await _sql(live, "UPDATE snaps SET status = 'uploaded', uploaded_at = :at", at=AT)
    engine = live.engine(JOBS)
    try:
        claims = SqlMediaClaims(engine)
        assert len(await claims.claim(AT, DEFAULTS.media_claim_lease_seconds, 5)) == 2
        assert not await claims.erasure_requested(USER)
        await _sql(live, "UPDATE users SET erasure_requested_at = :at WHERE id = :u", at=AT, u=USER)
        assert await claims.erasure_requested(USER)
        assert not await claims.erasure_requested(OTHER)
        assert not await claims.finish_ready(mine, "d.jpg", "t.jpg", AT)
        assert await claims.finish_ready(theirs, "d2.jpg", "t2.jpg", AT)
        assert await claims.mark_failed(mine, "missing_upload")
    finally:
        await engine.dispose()
    rows = await _sql(live, "SELECT id, status, display_blob FROM snaps ORDER BY id")
    assert rows == [(mine, "failed", None), (theirs, "ready", "d2.jpg")]


# --- retention as ct_jobs ----------------------------------------------------------------------


async def test_retention_expires_day_91_and_keeps_day_90_and_a_held_owner(live: TestDb) -> None:
    days = DEFAULTS.media_retention_days
    now = AT + timedelta(days=days + 1)
    old, young, held = uuid.UUID(int=120), uuid.UUID(int=121), uuid.UUID(int=122)
    cases = (
        (old, USER, SESSION, now - timedelta(days=days + 1)),
        (young, USER, SESSION, now - timedelta(days=days) + timedelta(seconds=1)),
        (held, OTHER, OTHER_SESSION, now - timedelta(days=days + 1)),
    )
    blobs = FakeBlobStore()
    await _insert(live, *[_snap(snap_id, user, session) for snap_id, user, session, _ in cases])
    for snap_id, user, _, ready in cases:
        display, thumb = f"{user}/{snap_id}/display.jpg", f"{user}/{snap_id}/thumb.jpg"
        blobs.put(PROOFS, display, b"d", JPEG)
        blobs.put(PROOFS, thumb, b"t", JPEG)
        await _set(
            live,
            snap_id,
            "status = 'ready', upload_blob = NULL, display_blob = :d, thumb_blob = :t, "
            "ready_at = :r",
            d=display,
            t=thumb,
            r=ready,
        )
    hold = StubLegalHold()
    hold.users.add(OTHER)
    engine = live.engine(JOBS)
    try:
        retention = SqlAssetRetention(engine, blobs, DEFAULTS)
        assert await retention.expire_due(now, hold) == 1
        assert await retention.expire_due(now, hold) == 0  # AC-X3: nothing left
    finally:
        await engine.dispose()
    status = dict(
        (uuid.UUID(str(i)), (s, d))
        for i, s, d in await _sql(live, "SELECT id, status, display_blob FROM snaps")
    )
    assert status[old] == ("expired", None)
    assert status[young][0] == "ready"
    assert status[held][0] == "ready"
    assert blobs.names(PROOFS) == sorted(
        [
            f"{u}/{i}/{r}.jpg"
            for u, i in ((USER, young), (OTHER, held))
            for r in ("display", "thumb")
        ]
    )


class _FailingRenditionDelete(FakeBlobStore):
    """A fake whose rendition delete raises for one snap while ``failing`` holds."""

    def __init__(self, marker: str) -> None:
        super().__init__()
        self.marker = marker
        self.failing = True

    def delete(self, container: str, name: str) -> None:
        if self.failing and self.marker in name:
            raise OSError("synthetic delete failure")
        super().delete(container, name)


async def test_retention_keeps_a_snap_whose_rendition_delete_raises(live: TestDb) -> None:
    # Rework round 1, F-m9: the delete runs before the update, so a failed delete keeps the snap
    # ``ready`` with its names for the next beat, and the healthy snap still expires.
    days = DEFAULTS.media_retention_days
    now = AT + timedelta(days=days + 1)
    healthy, stuck = uuid.UUID(int=125), uuid.UUID(int=126)
    blobs = _FailingRenditionDelete(str(stuck))
    await _insert(live, _snap(healthy, USER, SESSION), _snap(stuck, USER, SESSION))
    for snap_id in (healthy, stuck):
        display, thumb = f"{USER}/{snap_id}/display.jpg", f"{USER}/{snap_id}/thumb.jpg"
        blobs.put(PROOFS, display, b"d", JPEG)
        blobs.put(PROOFS, thumb, b"t", JPEG)
        await _set(
            live,
            snap_id,
            "status = 'ready', upload_blob = NULL, display_blob = :d, thumb_blob = :t, "
            "ready_at = :r",
            d=display,
            t=thumb,
            r=now - timedelta(days=days + 1),
        )

    async def rows() -> dict[uuid.UUID, tuple[Any, ...]]:
        found = await _sql(live, "SELECT id, status, display_blob, thumb_blob FROM snaps")
        return {uuid.UUID(str(i)): (s, d, t) for i, s, d, t in found}

    engine = live.engine(JOBS)
    try:
        retention = SqlAssetRetention(engine, blobs, DEFAULTS)
        assert await retention.expire_due(now, StubLegalHold()) == 1
        assert retention.errors == ["OSError"]
        first = await rows()
        assert first[healthy] == ("expired", None, None)
        assert first[stuck] == (
            "ready",
            f"{USER}/{stuck}/display.jpg",
            f"{USER}/{stuck}/thumb.jpg",
        )
        assert blobs.names(PROOFS) == sorted(
            [f"{USER}/{stuck}/display.jpg", f"{USER}/{stuck}/thumb.jpg"]
        )
        blobs.failing = False
        assert await retention.expire_due(now, StubLegalHold()) == 1
        assert retention.errors == []
    finally:
        await engine.dispose()
    assert (await rows())[stuck] == ("expired", None, None)
    assert blobs.names(PROOFS) == []


# --- export as ct_api and erasure as ct_erasure ----------------------------------------------


async def test_the_export_reads_the_users_snaps_without_a_blob_name(live: TestDb) -> None:
    mine, theirs = uuid.UUID(int=130), uuid.UUID(int=131)
    await _insert(live, _snap(mine, USER, SESSION), _snap(theirs, OTHER, OTHER_SESSION))
    engine = live.engine(API)
    try:
        async with SqlUnitOfWork(engine) as uow:
            data = await uow.exports.export_data(USER)
    finally:
        await engine.dispose()
    assert data is not None
    rows = list(data.groups["snaps"])
    assert [r["id"] for r in rows] == [str(mine)]
    assert not any("blob" in key for key in rows[0])
    assert str(mine) + ".jpg" not in repr(data.groups)


async def test_erasure_clears_the_users_snaps_and_leaves_the_partners(live: TestDb) -> None:
    mine, theirs = uuid.UUID(int=140), uuid.UUID(int=141)
    await _insert(live, _snap(mine, USER, SESSION), _snap(theirs, OTHER, OTHER_SESSION))
    engine = live.engine(ERASURE)
    try:
        async with SqlUnitOfWork(engine) as uow:
            await uow.erasure.erase_user(USER, uuid.UUID(int=142), AT, [])
            await uow.commit()
    finally:
        await engine.dispose()
    rows = {
        uuid.UUID(str(i)): (s, b)
        for i, s, b in await _sql(live, "SELECT id, status, upload_blob FROM snaps")
    }
    assert rows[mine] == ("erased", None)
    assert rows[theirs] == ("pending_upload", f"{OTHER}/{theirs}.jpg")
