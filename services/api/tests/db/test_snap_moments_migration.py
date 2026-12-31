"""Revision 0015 (W12a, wp4-session-start-draw): ``snap_moments``, ``planned_minutes``, the widened
mode CHECK, their grants (``fire_at`` unreadable by ``ct_api`` and ``ct_readonly``, ARCHITECTURE
3), and the downgrade's recovery path. Synthetic rows only.
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import timedelta

import pytest
from alembic.script import ScriptDirectory
from sqlalchemy.exc import IntegrityError

from cotraining.adapters.db.roles import API, ERASURE, JOBS, OWNER, READONLY
from tests.db.support import HEAD_REVISION, TestDb, alembic_config, downgrade, upgrade
from tests.db.test_planning_migration import (
    AT,
    SESSION,
    _exec,
    _refused,
    _scalar,
    _seeded,
)

MOMENT = uuid.UUID(int=60)
FIRE_AT = AT + timedelta(minutes=10)


def _below_moments() -> str:
    """The revision 0015 sits on, read from its file: 0014 after round 3, and whatever a later
    landing re-points ``down_revision`` to (W12a decision 10)."""
    scripts = ScriptDirectory.from_config(alembic_config("unused"))
    (moments,) = [s for s in scripts.walk_revisions() if s.path.endswith("_snap_moments.py")]
    below = moments.down_revision
    assert isinstance(below, str)
    return below


BELOW = _below_moments()


def _moment(
    moment_id: uuid.UUID = MOMENT, seq: int = 1, **columns: str
) -> tuple[str, dict[str, object]]:
    names = ", ".join(["id", "planned_session_id", "seq", "fire_at", "created_at", *columns])
    values = ", ".join([":id", ":s", ":seq", ":fire", ":at", *columns.values()])
    return (
        f"INSERT INTO snap_moments ({names}) VALUES ({values})",  # noqa: S608 - constant columns
        {"id": moment_id, "s": SESSION, "seq": seq, "fire": FIRE_AT, "at": AT},
    )


async def test_upgrade_creates_snap_moments_owned_by_ct_owner(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    owner = await _scalar(
        fresh_db, "SELECT tableowner FROM pg_tables WHERE tablename = 'snap_moments'"
    )
    assert owner == OWNER
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION


async def test_a_session_reads_no_planned_minutes_until_a_drawn_start(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    assert await _scalar(fresh_db, "SELECT planned_minutes IS NULL FROM planned_sessions") is True
    assert await _scalar(fresh_db, "SELECT count(*) FROM snap_moments") == 0


async def test_the_constraints_hold(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _exec(fresh_db, _moment())
    assert await _scalar(fresh_db, "SELECT status FROM snap_moments") == "scheduled"
    with pytest.raises(IntegrityError, match="uq_snap_moments_session_seq"):
        await _exec(fresh_db, _moment(uuid.UUID(int=61)))
    with pytest.raises(IntegrityError, match="ck_snap_moments_seq"):
        await _exec(fresh_db, _moment(uuid.UUID(int=62), seq=0))
    with pytest.raises(IntegrityError, match="ck_snap_moments_status"):
        await _exec(fresh_db, _moment(uuid.UUID(int=63), seq=2, status="'late'"))
    with pytest.raises(IntegrityError, match="ck_snap_moments_delivery"):
        await _exec(fresh_db, _moment(uuid.UUID(int=64), seq=2, delivery="'email'"))
    with pytest.raises(IntegrityError, match="ck_snap_moments_missed_reason"):
        await _exec(fresh_db, _moment(uuid.UUID(int=65), seq=2, missed_reason="'asleep'"))
    with pytest.raises(IntegrityError, match="planned_session_id"):
        await _exec(
            fresh_db,
            (
                "INSERT INTO snap_moments (id, planned_session_id, seq, fire_at, created_at) "
                "VALUES (:id, :s, 1, :at, :at)",
                {"id": uuid.UUID(int=66), "s": uuid.UUID(int=999), "at": AT},
            ),
        )
    # The codes the SPEC names are accepted.
    await _exec(
        fresh_db,
        _moment(
            uuid.UUID(int=67),
            seq=2,
            status="'missed'",
            delivery="'prompt'",
            missed_reason="'not_reached'",
        ),
    )
    update = "UPDATE planned_sessions SET {} WHERE id = :id"
    for assignment, constraint in (
        ("check_in_mode = 'video'", "ck_planned_sessions_mode"),
        ("planned_minutes = 0", "ck_planned_sessions_planned_minutes"),
    ):
        with pytest.raises(IntegrityError, match=constraint):
            await _exec(fresh_db, (update.format(assignment), {"id": SESSION}))
    await _exec(
        fresh_db,
        (update.format("check_in_mode = 'camera', planned_minutes = 60"), {"id": SESSION}),
    )


async def test_ct_api_inserts_moments_but_never_reads_them(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _exec(fresh_db, _moment(), user=API)
    await _exec(
        fresh_db,
        ("UPDATE planned_sessions SET planned_minutes = 60 WHERE id = :id", {"id": SESSION}),
        user=API,
    )
    for sql in (
        "SELECT fire_at FROM snap_moments",
        "SELECT count(*) FROM snap_moments",
        "SELECT seq FROM snap_moments",
        "UPDATE snap_moments SET status = 'missed'",
        "DELETE FROM snap_moments",
    ):
        await _refused(fresh_db, API, sql)
    assert await _scalar(fresh_db, "SELECT count(*) FROM snap_moments") == 1


async def test_ct_readonly_reads_every_column_but_fire_at(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _exec(fresh_db, _moment())
    await _refused(fresh_db, READONLY, "SELECT fire_at FROM snap_moments")
    await _refused(fresh_db, READONLY, "SELECT * FROM snap_moments")
    seen = await _scalar(
        fresh_db,
        "SELECT count(*) FROM (SELECT id, planned_session_id, seq, triggered_at, window_ends_at, "
        "delivery, status, missed_reason, created_at FROM snap_moments) m",
        user=READONLY,
    )
    assert seen == 1
    assert (
        await _scalar(
            fresh_db, "SELECT count(planned_minutes) FROM planned_sessions", user=READONLY
        )
        == 0
    )


async def test_ct_jobs_reads_fire_at_and_ct_erasure_reads_nothing(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _exec(fresh_db, _moment())
    assert await _scalar(fresh_db, "SELECT fire_at FROM snap_moments", user=JOBS) == FIRE_AT
    await _refused(fresh_db, JOBS, "UPDATE snap_moments SET status = 'missed'")
    await _refused(fresh_db, JOBS, "DELETE FROM snap_moments")
    await _refused(fresh_db, ERASURE, "SELECT id FROM snap_moments")


async def test_downgrade_below_0015_relabels_camera_and_drops_the_moments(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _exec(
        fresh_db,
        _moment(),
        (
            "UPDATE planned_sessions SET check_in_mode = 'camera', planned_minutes = 60 "
            "WHERE id = :id",
            {"id": SESSION},
        ),
    )
    await asyncio.to_thread(downgrade, fresh_db.name, BELOW)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == BELOW
    # 0015's parent is 0014 (round 3): its downgrade keeps the pair chat's grants and, below
    # them, 0012's pact-completion grants.
    assert (
        await _scalar(fresh_db, "SELECT has_table_privilege('ct_api', 'timeline_items', 'INSERT')")
        is True
    )
    assert (
        await _scalar(
            fresh_db, "SELECT has_column_privilege('ct_jobs', 'pacts', 'status', 'UPDATE')"
        )
        is True
    )
    assert await _scalar(fresh_db, "SELECT to_regclass('public.snap_moments') IS NULL") is True
    columns = await _scalar(
        fresh_db,
        "SELECT count(*) FROM information_schema.columns WHERE table_schema = 'public' "
        "AND column_name = 'planned_minutes'",
    )
    assert columns == 0
    # The recovery path: the drawn session is manual-labelled; 0006's CHECK is back.
    assert await _scalar(fresh_db, "SELECT check_in_mode FROM planned_sessions") == "manual"
    with pytest.raises(IntegrityError, match="ck_planned_sessions_mode"):
        await _exec(
            fresh_db,
            (
                "UPDATE planned_sessions SET check_in_mode = 'camera' WHERE id = :id",
                {"id": SESSION},
            ),
        )

    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
    assert await _scalar(fresh_db, "SELECT count(*) FROM snap_moments") == 0
