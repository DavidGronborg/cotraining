"""Revision 0016 (W14a, wp4-media-pipeline): ``snaps``, its constraints, its least-privilege grants
and its reversible downgrade. Synthetic rows only.
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from cotraining.adapters.db.roles import API, ERASURE, JOBS, OWNER, READONLY
from tests.db.support import HEAD_REVISION, TestDb, downgrade, upgrade
from tests.db.test_planning_migration import AT, SESSION, USER, _exec, _refused, _scalar, _seeded

SNAP = uuid.UUID(int=70)
UPLOAD = f"{USER}/{SNAP}.jpg"


def _snap(snap_id: uuid.UUID = SNAP, **columns: str) -> tuple[str, dict[str, object]]:
    names = ", ".join(
        [
            "id",
            "user_id",
            "planned_session_id",
            "side",
            "status",
            "content_type",
            "upload_blob",
            "created_at",
            "upload_expires_at",
            *columns,
        ]
    )
    values = ", ".join(
        [":id", ":u", ":s", "'front'", "'pending_upload'", "'image/jpeg'", ":blob", ":at", ":exp"]
        + list(columns.values())
    )
    return (
        f"INSERT INTO snaps ({names}) VALUES ({values})",  # noqa: S608 - constant columns
        {
            "id": snap_id,
            "u": USER,
            "s": SESSION,
            "blob": UPLOAD,
            "at": AT,
            "exp": AT + timedelta(minutes=5),
        },
    )


def _replace(
    statement: tuple[str, dict[str, object]], old: str, new: str
) -> tuple[str, dict[str, object]]:
    sql, params = statement
    return sql.replace(old, new, 1), params


async def test_upgrade_creates_snaps_owned_by_ct_owner(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    owner = await _scalar(fresh_db, "SELECT tableowner FROM pg_tables WHERE tablename = 'snaps'")
    assert owner == OWNER
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == HEAD_REVISION
    assert HEAD_REVISION == "0016"


async def test_the_constraints_hold(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _exec(fresh_db, _snap())
    assert await _scalar(fresh_db, "SELECT attempts FROM snaps") == 0
    with pytest.raises(IntegrityError, match="ck_snaps_side"):
        await _exec(fresh_db, _replace(_snap(uuid.UUID(int=71)), "'front'", "'left'"))
    with pytest.raises(IntegrityError, match="ck_snaps_status"):
        await _exec(fresh_db, _replace(_snap(uuid.UUID(int=72)), "'pending_upload'", "'lost'"))
    with pytest.raises(IntegrityError, match="ck_snaps_byte_size"):
        await _exec(fresh_db, _snap(uuid.UUID(int=73), byte_size="-1"))
    with pytest.raises(IntegrityError, match="ck_snaps_failure_code"):
        await _exec(fresh_db, _snap(uuid.UUID(int=74), failure_code="'a free text'"))
    with pytest.raises(IntegrityError, match="planned_session_id"):
        sql, params = _snap(uuid.UUID(int=75))
        await _exec(fresh_db, (sql, {**params, "s": uuid.UUID(int=999)}))
    with pytest.raises(IntegrityError, match="user_id"):
        sql, params = _snap(uuid.UUID(int=76))
        await _exec(fresh_db, (sql, {**params, "u": uuid.UUID(int=998)}))


async def test_ct_api_inserts_and_completes_but_never_deletes_or_processes(
    fresh_db: TestDb,
) -> None:
    await _seeded(fresh_db)
    await _exec(fresh_db, _snap(), user=API)
    await _exec(
        fresh_db,
        (
            "UPDATE snaps SET status = 'uploaded', byte_size = 10, uploaded_at = :at "
            "WHERE id = :id AND status = 'pending_upload'",
            {"id": SNAP, "at": AT},
        ),
        user=API,
    )
    status = await _scalar(fresh_db, f"SELECT status FROM snaps WHERE id = '{SNAP}'", user=API)  # noqa: S608
    assert status == "uploaded"
    for sql in (
        "SELECT claimed_at FROM snaps",
        "UPDATE snaps SET display_blob = 'x'",
        "UPDATE snaps SET attempts = 1",
        "UPDATE snaps SET ready_at = now()",
        "DELETE FROM snaps",
    ):
        await _refused(fresh_db, API, sql)


async def test_ct_jobs_processes_and_expires_but_never_inserts_or_deletes(
    fresh_db: TestDb,
) -> None:
    await _seeded(fresh_db)
    await _exec(fresh_db, _snap())
    await _exec(
        fresh_db,
        (
            "UPDATE snaps SET status = 'ready', attempts = 1, claimed_at = :at, "
            "display_blob = 'd', thumb_blob = 't', upload_blob = NULL, ready_at = :at, "
            "expired_at = NULL, failure_code = NULL",
            {"at": AT},
        ),
        user=JOBS,
    )
    for sql in (
        "UPDATE snaps SET byte_size = 1",
        "UPDATE snaps SET user_id = NULL",
        "DELETE FROM snaps",
        "INSERT INTO snaps (id) VALUES ('00000000-0000-0000-0000-00000000004d')",
        "SELECT email FROM users",
        "UPDATE users SET erasure_requested_at = NULL",
    ):
        await _refused(fresh_db, JOBS, sql)
    # Rework round 2, F-C1: the media job asks whether the owner's deletion is requested.
    assert await _scalar(fresh_db, "SELECT count(erasure_requested_at) FROM users", user=JOBS) == 0


async def test_ct_erasure_clears_but_reads_only_the_user_key(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _exec(fresh_db, _snap())
    await _exec(
        fresh_db,
        (
            "UPDATE snaps SET status = 'erased', byte_size = NULL, upload_blob = NULL, "
            "display_blob = NULL, thumb_blob = NULL, failure_code = NULL WHERE user_id = :u",
            {"u": USER},
        ),
        user=ERASURE,
    )
    assert await _scalar(fresh_db, "SELECT status FROM snaps") == "erased"
    for sql in ("SELECT upload_blob FROM snaps", "SELECT * FROM snaps", "DELETE FROM snaps"):
        await _refused(fresh_db, ERASURE, sql)


async def test_ct_readonly_reads_every_column_but_the_blob_names(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _exec(fresh_db, _snap())
    for column in ("upload_blob", "display_blob", "thumb_blob"):
        await _refused(fresh_db, READONLY, f"SELECT {column} FROM snaps")  # noqa: S608
    seen = await _scalar(
        fresh_db,
        "SELECT count(*) FROM (SELECT id, user_id, planned_session_id, moment_id, side, status, "
        "content_type, byte_size, attempts, failure_code, claimed_at, created_at, "
        "upload_expires_at, uploaded_at, ready_at, expired_at FROM snaps) s",
        user=READONLY,
    )
    assert seen == 1


async def test_downgrade_to_0015_drops_snaps_and_upgrade_restores_it(fresh_db: TestDb) -> None:
    await _seeded(fresh_db)
    await _exec(fresh_db, _snap())
    await asyncio.to_thread(downgrade, fresh_db.name, "0015")
    assert await _scalar(fresh_db, "SELECT version_num FROM alembic_version") == "0015"
    assert await _scalar(fresh_db, "SELECT to_regclass('public.snaps') IS NULL") is True
    # The one grant 0016 adds on an earlier table goes with it (rework round 2, F-C1).
    assert (
        await _scalar(
            fresh_db,
            "SELECT has_column_privilege('ct_jobs', 'users', 'erasure_requested_at', 'SELECT')",
        )
        is False
    )
    # 0015's own grants are untouched by 0016's downgrade.
    assert (
        await _scalar(fresh_db, "SELECT has_table_privilege('ct_api', 'snap_moments', 'INSERT')")
        is True
    )
    await asyncio.to_thread(upgrade, fresh_db.name)
    assert await _scalar(fresh_db, "SELECT count(*) FROM snaps") == 0
    assert (
        await _scalar(
            fresh_db, "SELECT has_column_privilege('ct_api', 'snaps', 'claimed_at', 'SELECT')"
        )
        is False
    )
