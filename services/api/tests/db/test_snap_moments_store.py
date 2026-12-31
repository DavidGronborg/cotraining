"""The draw at Start on the real database (W12a, wp4-session-start-draw; SPEC AC-4.6, AC-X2).

``SqlSnapMomentStore`` inserts as ``ct_api``, the login production's API uses, which cannot read
a moment back (revision 0015); the rows are read here as ``ct_jobs``, the moment job's login, and
as the superuser. A drawn Start through ``CheckInService`` writes its moments, ``planned_minutes``
and one event in one transaction; a refused Start and a body-less (manual) Start write no moment.
Synthetic users and names only.
"""

from __future__ import annotations

import uuid
from datetime import timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from cotraining.adapters.db.roles import JOBS
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.planning.model import PlanningConflict
from cotraining.app.ports import NewSnapMoment
from cotraining.domain.moment_draw import draw_moments
from cotraining.domain.snap_moment import SecretInstant
from cotraining.settings import DEFAULTS
from tests.app.checkin_support import CONSENT
from tests.db.support import INSUFFICIENT_PRIVILEGE, TestDb, sqlstate
from tests.db.test_checkin_events import DRAW_SEED, MINIMUM, CheckInRig, _locked_pair, rig
from tests.fakes import SeededRandom

PLANNED = DEFAULTS.session_max_hours * int(timedelta(hours=1) / timedelta(minutes=1))

__all__ = ["rig"]  # the check-in rig: ct_api for the commands, ct_jobs for the tick


async def _moments_as_jobs(db: TestDb, session_id: uuid.UUID) -> list[tuple[int, object, str]]:
    jobs = db.engine(JOBS)
    try:
        async with jobs.connect() as conn:
            rows = await conn.execute(
                text(
                    "SELECT seq, fire_at, status FROM snap_moments "
                    "WHERE planned_session_id = :s ORDER BY seq"
                ),
                {"s": session_id},
            )
            return [(int(r[0]), r[1], str(r[2])) for r in rows.all()]
    finally:
        await jobs.dispose()


async def _count(db: TestDb, sql: str) -> int:
    superuser = db.engine()
    try:
        async with superuser.connect() as conn:
            return int((await conn.execute(text(sql))).scalar() or 0)
    finally:
        await superuser.dispose()


async def test_the_store_inserts_as_ct_api_and_cannot_read_back(rig: CheckInRig) -> None:
    _a, _b, _pact, mine, _theirs = await _locked_pair(rig)
    session = mine[0]
    at = session.slot_start_at
    moments = [
        NewSnapMoment(
            id=uuid.UUID(int=900 + i),
            seq=i,
            fire_at=SecretInstant(at + timedelta(minutes=10 * i)),
            created_at=at,
        )
        for i in (1, 2)
    ]
    async with SqlUnitOfWork(rig.engine) as uow:
        await uow.snap_moments.insert_moments(session.id, moments)
        await uow.commit()

    stored = await _moments_as_jobs(rig.db, session.id)
    assert [(seq, fire, status) for seq, fire, status in stored] == [
        (1, at + timedelta(minutes=10), "scheduled"),
        (2, at + timedelta(minutes=20), "scheduled"),
    ]
    async with SqlUnitOfWork(rig.engine) as uow:
        with pytest.raises(DBAPIError) as caught:
            await uow.connection.execute(text("SELECT fire_at FROM snap_moments"))
    assert sqlstate(caught.value) == INSUFFICIENT_PRIVILEGE


async def test_an_empty_draw_inserts_nothing(rig: CheckInRig) -> None:
    _a, _b, _pact, mine, _theirs = await _locked_pair(rig)
    async with SqlUnitOfWork(rig.engine) as uow:
        await uow.snap_moments.insert_moments(mine[0].id, [])
        await uow.commit()
    assert await _count(rig.db, "SELECT count(*) FROM snap_moments") == 0


async def test_a_drawn_start_writes_its_moments_and_one_event(rig: CheckInRig) -> None:
    a, _b, _pact, mine, _theirs = await _locked_pair(rig)
    session = mine[0]
    rig.clock.at = session.slot_start_at
    before, _ = await rig.snapshot()

    view = await rig.checkin.start(a, session.id, PLANNED, **CONSENT)

    assert (view.status, view.check_in_mode, view.snap_count) == ("live", "camera", 0)
    after, _ = await rig.snapshot()
    assert after["domain_events"] == before["domain_events"] + 1
    assert await rig.last_event_type() == "session_started"
    stored = await _moments_as_jobs(rig.db, session.id)
    expected = draw_moments(SeededRandom(DRAW_SEED), session.slot_start_at, PLANNED, DEFAULTS)
    assert [fire for _seq, fire, _status in stored] == list(expected)
    assert [seq for seq, _fire, _status in stored] == list(range(1, len(expected) + 1))
    assert (
        await _count(
            rig.db,
            f"SELECT count(*) FROM planned_sessions WHERE planned_minutes = {PLANNED} "  # noqa: S608 - an int
            f"AND id = '{session.id}'",
        )
        == 1
    )
    # The tick's write (as ct_jobs) round-trips planned_minutes: end it at the cap.
    rig.clock.at = session.slot_start_at + timedelta(hours=DEFAULTS.session_max_hours)
    assert await rig.checkin_tick.end_overdue() == 1
    assert (
        await _count(
            rig.db,
            f"SELECT count(*) FROM planned_sessions WHERE planned_minutes = {PLANNED} "  # noqa: S608 - an int
            f"AND status = 'submitted' AND id = '{session.id}'",
        )
        == 1
    )


async def test_a_refused_and_a_manual_start_write_no_moment(rig: CheckInRig) -> None:
    a, _b, _pact, mine, _theirs = await _locked_pair(rig)
    first = mine[0]
    rig.clock.at = first.slot_start_at
    before = await rig.snapshot()
    with pytest.raises(PlanningConflict, match="planned_minutes_out_of_range"):
        await rig.checkin.start(a, first.id, DEFAULTS.session_min_minutes - 1, **CONSENT)
    assert await rig.snapshot() == before
    assert await _count(rig.db, "SELECT count(*) FROM snap_moments") == 0

    view = await rig.checkin.start(a, first.id)
    assert (view.status, view.check_in_mode) == ("live", "manual")
    rig.clock.at = first.slot_start_at + MINIMUM
    await rig.checkin.end(a, first.id)
    assert await _count(rig.db, "SELECT count(*) FROM snap_moments") == 0
    assert (
        await _count(rig.db, "SELECT count(*) FROM planned_sessions WHERE planned_minutes IS NULL")
        >= 1
    )
