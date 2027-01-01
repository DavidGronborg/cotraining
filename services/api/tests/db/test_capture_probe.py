"""The moment job's capture probe on the real database (integration round 3 of W14a, RT2; T7).

The moments are drawn by a camera Start through ``CheckInService`` as ``ct_api``; the snaps are
seeded as the superuser with a chosen ``uploaded_at``; ``SqlCaptureProbe`` reads as ``ct_jobs``,
the login production uses, and ``ct_api`` cannot run the read. A moment is captured when its
session has a front and a back snap that reached storage with ``uploaded_at`` in
``[fire_at, fire_at + capture_span)``. Synthetic users only; no blob exists.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from cotraining.adapters.db.captures import _CAPTURED, SqlCaptureProbe
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.domain.snaps import SnapSide, SnapStatus, capture_span
from cotraining.settings import DEFAULTS
from tests.db.support import INSUFFICIENT_PRIVILEGE, sqlstate
from tests.db.test_checkin_events import CheckInRig, _locked_pair, rig

PLANNED = DEFAULTS.session_max_hours * int(timedelta(hours=1) / timedelta(minutes=1))
SPAN = capture_span(DEFAULTS)
SECOND = timedelta(seconds=1)

__all__ = ["rig"]  # the check-in rig: ct_api for the commands, ct_jobs for the probe


async def _sql(rig: CheckInRig, sql: str, **params: object) -> list[Any]:
    superuser = rig.db.engine()
    try:
        async with superuser.begin() as conn:
            result = await conn.execute(text(sql), params)
            return list(result.all()) if result.returns_rows else []
    finally:
        await superuser.dispose()


async def _started(rig: CheckInRig) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID, uuid.UUID]:
    """A camera Start of a's first session; a, b, a's session and b's first session."""
    a, b, _pact_id, mine, theirs = await _locked_pair(rig)
    session = mine[0]
    rig.clock.at = session.slot_start_at
    await rig.checkin.start(a, session.id, PLANNED, consent_version="s1-1", consent_locale="da")
    return a, b, session.id, theirs[0].id


async def _moments(rig: CheckInRig, session_id: uuid.UUID) -> list[tuple[uuid.UUID, datetime]]:
    rows = await _sql(
        rig,
        "SELECT id, fire_at FROM snap_moments WHERE planned_session_id = :s ORDER BY fire_at",
        s=session_id,
    )
    return [(row[0], row[1]) for row in rows]


async def _snap(
    rig: CheckInRig,
    user: uuid.UUID,
    session: uuid.UUID,
    side: SnapSide,
    uploaded_at: datetime,
    status: SnapStatus = SnapStatus.UPLOADED,
) -> None:
    snap_id = uuid.uuid4()
    await _sql(
        rig,
        "INSERT INTO snaps (id, user_id, planned_session_id, side, status, content_type, "
        "created_at, upload_expires_at, uploaded_at) VALUES (:id, :user, :session, :side, "
        ":status, 'image/jpeg', :created, :expires, :uploaded)",
        id=snap_id,
        user=user,
        session=session,
        side=side.value,
        status=status.value,
        created=uploaded_at - SECOND,
        expires=uploaded_at + timedelta(minutes=DEFAULTS.upload_sas_minutes),
        uploaded=uploaded_at,
    )


def _probe(rig: CheckInRig) -> SqlCaptureProbe:
    assert rig.jobs is not None
    return SqlCaptureProbe(rig.jobs, DEFAULTS)


async def _pair(
    rig: CheckInRig,
    user: uuid.UUID,
    session: uuid.UUID,
    at: datetime,
    status: SnapStatus = SnapStatus.UPLOADED,
) -> None:
    await _snap(rig, user, session, SnapSide.FRONT, at, status)
    await _snap(rig, user, session, SnapSide.BACK, at + SECOND, status)


async def test_a_pair_uploaded_inside_the_span_is_captured(rig: CheckInRig) -> None:
    a, _b, session, _theirs = await _started(rig)
    (moment, fire_at), *_rest = await _moments(rig, session)
    await _pair(rig, a, session, fire_at + timedelta(seconds=DEFAULTS.snap_window_seconds))
    assert await _probe(rig).captured(moment) is True
    assert repr(_probe(rig)) == "SqlCaptureProbe()"


async def test_one_side_only_is_not_captured(rig: CheckInRig) -> None:
    a, _b, session, _theirs = await _started(rig)
    (moment, fire_at), *_rest = await _moments(rig, session)
    await _snap(rig, a, session, SnapSide.FRONT, fire_at + SECOND)
    await _snap(rig, a, session, SnapSide.FRONT, fire_at + 2 * SECOND)
    assert await _probe(rig).captured(moment) is False


async def test_a_back_at_the_span_end_is_not_captured(rig: CheckInRig) -> None:
    a, _b, session, _theirs = await _started(rig)
    (moment, fire_at), *_rest = await _moments(rig, session)
    await _snap(rig, a, session, SnapSide.FRONT, fire_at + SECOND)  # inside: only the end moves
    await _snap(rig, a, session, SnapSide.BACK, fire_at + SPAN)
    assert await _probe(rig).captured(moment) is False


async def test_a_front_before_fire_at_is_not_captured(rig: CheckInRig) -> None:
    a, _b, session, _theirs = await _started(rig)
    (moment, fire_at), *_rest = await _moments(rig, session)
    await _snap(rig, a, session, SnapSide.FRONT, fire_at - SECOND)
    await _snap(rig, a, session, SnapSide.BACK, fire_at + SECOND)  # inside: only the start moves
    assert await _probe(rig).captured(moment) is False


async def test_a_pair_at_fire_at_and_just_before_the_span_end_is_captured(rig: CheckInRig) -> None:
    a, _b, session, _theirs = await _started(rig)
    (moment, fire_at), *_rest = await _moments(rig, session)
    await _snap(rig, a, session, SnapSide.FRONT, fire_at)  # the span is half-open: fire_at counts
    await _snap(rig, a, session, SnapSide.BACK, fire_at + SPAN - SECOND)
    assert await _probe(rig).captured(moment) is True


async def test_a_pair_of_another_session_is_not_captured(rig: CheckInRig) -> None:
    _a, b, session, theirs = await _started(rig)
    (moment, fire_at), *_rest = await _moments(rig, session)
    await _pair(rig, b, theirs, fire_at + SECOND)
    assert await _probe(rig).captured(moment) is False


@pytest.mark.parametrize(
    ("status", "captured"),
    [
        (SnapStatus.UPLOADED, True),
        (SnapStatus.PROCESSING, True),
        (SnapStatus.READY, True),
        (SnapStatus.FAILED, True),  # the user captured; processing failed
        (SnapStatus.PENDING_UPLOAD, False),
        (SnapStatus.REJECTED, False),
        (SnapStatus.EXPIRED, False),  # aged out: as the domain's captured-status set says
        (SnapStatus.ERASED, False),
    ],
)
async def test_only_a_snap_that_reached_storage_counts(
    rig: CheckInRig, status: SnapStatus, captured: bool
) -> None:
    a, _b, session, _theirs = await _started(rig)
    (moment, fire_at), *_rest = await _moments(rig, session)
    await _snap(rig, a, session, SnapSide.FRONT, fire_at + SECOND)
    await _snap(rig, a, session, SnapSide.BACK, fire_at + 2 * SECOND, status)
    assert await _probe(rig).captured(moment) is captured


async def test_the_next_moments_pair_does_not_count_for_this_one(rig: CheckInRig) -> None:
    a, _b, session, _theirs = await _started(rig)
    (first, first_at), (second, second_at), *_rest = await _moments(rig, session)
    assert second_at - first_at >= timedelta(minutes=DEFAULTS.snap_min_gap_minutes)
    await _pair(rig, a, session, second_at + SECOND)
    assert await _probe(rig).captured(first) is False
    assert await _probe(rig).captured(second) is True


async def test_an_earlier_moments_pair_does_not_count_for_the_next_one(rig: CheckInRig) -> None:
    a, _b, session, _theirs = await _started(rig)
    (first, first_at), (second, second_at), *_rest = await _moments(rig, session)
    assert second_at - first_at > SPAN  # so the pair is before the second span, not inside it
    await _pair(rig, a, session, first_at + SECOND)
    assert await _probe(rig).captured(second) is False  # only uploaded_at >= fire_at rejects it
    assert await _probe(rig).captured(first) is True


async def test_ct_api_cannot_run_the_capture_read(rig: CheckInRig) -> None:
    _a, _b, session, _theirs = await _started(rig)
    (moment, _fire_at), *_rest = await _moments(rig, session)
    async with SqlUnitOfWork(rig.engine) as uow:
        with pytest.raises(DBAPIError) as caught:
            await uow.connection.execute(
                _CAPTURED, {"moment_id": moment, "span_seconds": SPAN.total_seconds()}
            )
    assert sqlstate(caught.value) == INSUFFICIENT_PRIVILEGE
