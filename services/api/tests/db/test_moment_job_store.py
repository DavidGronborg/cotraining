"""The moment job on the real database (W15b, wp4-moment-job; SPEC AC-7.6, AC-X2, AC-X3; T7).

The moments are drawn by a camera Start through ``CheckInService`` as ``ct_api``; the job reads
them with ``SqlMomentJobStore`` as ``ct_jobs`` and fires them with ``MomentService`` over
``SqlUnitOfWork`` as ``ct_jobs``, the logins production uses. ``ct_api`` cannot run the read.
Two trigger commands for one moment on two connections at once write one outbox row and one
``moment_triggered`` event. Time is a settable clock that the injected sleep moves forward, so no
test waits for real. Synthetic users and names only.
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from cotraining.adapters.auth.ids import Uuid7Ids
from cotraining.adapters.db.moment_jobs import _DUE, SqlMomentJobStore
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.moment.service import (
    MomentOutcome,
    MomentService,
    NeverAcks,
    NoCaptureYet,
    NoWarmProcessing,
)
from cotraining.app.ports import DueMoment
from cotraining.settings import DEFAULTS
from tests.db.support import INSUFFICIENT_PRIVILEGE, sqlstate
from tests.db.test_checkin_events import CheckInRig, _locked_pair, rig

PLANNED = DEFAULTS.session_max_hours * int(timedelta(hours=1) / timedelta(minutes=1))

__all__ = ["rig"]  # the check-in rig: ct_api for the commands, ct_jobs for the tick


async def _count(rig: CheckInRig, sql: str) -> int:
    superuser = rig.db.engine()
    try:
        async with superuser.connect() as conn:
            return int((await conn.execute(text(sql))).scalar() or 0)
    finally:
        await superuser.dispose()


async def _started(rig: CheckInRig) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
    a, _b, pact_id, mine, _theirs = await _locked_pair(rig)
    session = mine[0]
    rig.clock.at = session.slot_start_at
    await rig.checkin.start(a, session.id, PLANNED, consent_version="s1-1", consent_locale="da")
    return a, pact_id, session.id


def _service(rig: CheckInRig) -> MomentService:
    assert rig.jobs is not None
    jobs = rig.jobs

    async def sleep(seconds: float) -> None:
        rig.clock.at = rig.clock.at + timedelta(seconds=seconds)
        await asyncio.sleep(0)

    return MomentService(
        uow_factory=lambda: SqlUnitOfWork(jobs),
        drainer=None,
        clock=rig.clock,
        ids=Uuid7Ids(rig.clock),
        settings=DEFAULTS,
        acks=NeverAcks(rig.clock, DEFAULTS, sleep),
        probe=NoCaptureYet(),
        warm=NoWarmProcessing(),
        sleep=sleep,
        log=lambda _line: None,
    )


async def test_ct_jobs_reads_the_due_moments_in_time_order(rig: CheckInRig) -> None:
    a, pact_id, session_id = await _started(rig)
    assert rig.jobs is not None
    store = SqlMomentJobStore(rig.jobs)
    start = rig.clock.at
    end = start + timedelta(hours=DEFAULTS.session_max_hours)

    due = await store.due_moments(start, end)

    assert len(due) >= DEFAULTS.snaps_per_session_min
    assert {(m.session_id, m.pact_id, m.owner_id, m.session_ended_at) for m in due} == {
        (session_id, pact_id, a, None)
    }
    fires = [m.fire_at.reveal() for m in due]
    assert fires == sorted(fires)
    assert await store.any_due(start, end) is True
    # The window is half-open: the first moment's own instant as the end excludes it.
    assert [m.moment_id for m in await store.due_moments(start, fires[0])] == []
    assert await store.any_due(start, fires[0]) is False
    assert "fire_at" not in repr(due[0]) and str(fires[0]) not in repr(due[0])


async def test_ct_api_cannot_run_the_moment_read(rig: CheckInRig) -> None:
    await _started(rig)
    start = rig.clock.at
    async with SqlUnitOfWork(rig.engine) as uow:
        with pytest.raises(DBAPIError) as caught:
            await uow.connection.execute(
                _DUE,
                {"start": start, "end": start + timedelta(hours=1), "prefix": "snap_now:"},
            )
    assert sqlstate(caught.value) == INSUFFICIENT_PRIVILEGE


async def test_a_fired_moment_is_not_due_again(rig: CheckInRig) -> None:
    _a, _pact_id, _session_id = await _started(rig)
    assert rig.jobs is not None
    store = SqlMomentJobStore(rig.jobs)
    start = rig.clock.at
    end = start + timedelta(hours=DEFAULTS.session_max_hours)
    first, *rest = await store.due_moments(start, end)

    assert await _service(rig).run(first) is MomentOutcome.TRIGGERED_MISSED

    assert [m.moment_id for m in await store.due_moments(start, end)] == [m.moment_id for m in rest]
    assert (
        await _count(rig, "SELECT count(*) FROM domain_events WHERE type = 'moment_triggered'") == 1
    )
    assert await _count(rig, "SELECT count(*) FROM domain_events WHERE type = 'moment_missed'") == 1
    assert (
        await _count(
            rig,
            "SELECT count(*) FROM notification_outbox WHERE kind = 'snap_now' "
            "AND payload ->> 'quiet' = 'exempt'",
        )
        == 1
    )


async def test_two_executions_at_once_write_one_row_and_one_event(rig: CheckInRig) -> None:
    await _started(rig)
    assert rig.jobs is not None
    start = rig.clock.at
    [first, *_rest] = await SqlMomentJobStore(rig.jobs).due_moments(
        start, start + timedelta(hours=DEFAULTS.session_max_hours)
    )
    rig.clock.at = first.fire_at.reveal()
    one, two = _service(rig), _service(rig)

    # Both trigger commands open their transactions together; the week lock and the unique key
    # leave exactly one writer.
    outcomes = await asyncio.gather(
        one._trigger(first), two._trigger(first), return_exceptions=True
    )  # noqa: SLF001

    fired = [o for o in outcomes if not isinstance(o, BaseException)]
    lost = [o for o in outcomes if isinstance(o, BaseException)]
    assert len(fired) == 1
    assert [type(e).__name__ for e in lost] == ["MomentConflict"]
    assert (
        await _count(rig, "SELECT count(*) FROM domain_events WHERE type = 'moment_triggered'") == 1
    )
    assert (
        await _count(rig, "SELECT count(*) FROM notification_outbox WHERE kind = 'snap_now'") == 1
    )


async def test_an_ended_session_is_skipped_by_the_command(rig: CheckInRig) -> None:
    a, _pact_id, session_id = await _started(rig)
    assert rig.jobs is not None
    start = rig.clock.at
    [first, *_rest] = await SqlMomentJobStore(rig.jobs).due_moments(
        start, start + timedelta(hours=DEFAULTS.session_max_hours)
    )
    rig.clock.at = start + timedelta(minutes=DEFAULTS.session_min_minutes)
    await rig.checkin.end(a, session_id)
    stale: DueMoment = first  # read before the End: the command must re-read the session

    assert await _service(rig).run(stale) is MomentOutcome.SKIPPED_ENDED

    assert (
        await _count(rig, "SELECT count(*) FROM notification_outbox WHERE kind = 'snap_now'") == 0
    )
    assert await _count(rig, "SELECT count(*) FROM domain_events WHERE type LIKE 'moment_%'") == 0


async def test_an_ended_session_moment_does_not_ring_the_tick(rig: CheckInRig) -> None:
    a, _pact_id, session_id = await _started(rig)
    assert rig.jobs is not None
    store = SqlMomentJobStore(rig.jobs)
    start = rig.clock.at
    end = start + timedelta(hours=DEFAULTS.session_max_hours)
    assert await store.any_due(start, end) is True
    rig.clock.at = start + timedelta(minutes=DEFAULTS.session_min_minutes)
    await rig.checkin.end(a, session_id)

    # RT36: the tick's any-due read ignores an ended session; the pass's read still returns the
    # moment, so the command can skip it and say so.
    assert await store.any_due(start, end) is False
    assert len(await store.due_moments(start, end)) > 0
