"""The retention steps on the real database, as ``ct_jobs`` (W10, AC-9.3): due rows go; rows not
yet due, an unsent push, an accepted invite and every row of a held user stay; an expired export
keeps its row, marked ``expired``, and loses its file. A second beat prunes nothing."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import text

from cotraining.adapters.db.retention import SqlRetentionUnit
from cotraining.adapters.db.roles import JOBS
from cotraining.adapters.legal_hold import SqlLegalHold
from cotraining.app.retention.tick import (
    DATA_EXPORT,
    INVITE,
    MAGIC_LINK,
    OUTBOX,
    REFRESH,
    RetentionTick,
)
from cotraining.settings import DEFAULTS
from tests.db.support import TestDb
from tests.fakes import FixedClock, InMemoryExportSink, StubLegalHold

NOW = datetime(2026, 12, 28, 3, 0, tzinfo=UTC)
FREE = uuid.UUID(int=1)
HELD = uuid.UUID(int=2)
PACT = uuid.UUID(int=3)
LONG_AGO = NOW - timedelta(
    days=DEFAULTS.retention_outbox_days + DEFAULTS.retention_invite_grace_days
)
SOON = NOW + timedelta(days=1)


def _n(n: int) -> uuid.UUID:
    return uuid.UUID(int=100 + n)


async def _sql(db: TestDb, sql: str, params: dict[str, Any] | None = None) -> list[tuple[Any, ...]]:
    engine = db.engine()
    try:
        async with engine.begin() as conn:
            result = await conn.execute(text(sql), params or {})
            return [tuple(r) for r in result.all()] if result.returns_rows else []
    finally:
        await engine.dispose()


async def _seed(db: TestDb) -> None:
    for user, name in ((FREE, "user-synthetic-a"), (HELD, "user-synthetic-b")):
        await _sql(
            db,
            "INSERT INTO users (id, display_name, timezone, locale, created_at) "
            "VALUES (:u, :n, 'Europe/Copenhagen', 'da', :at)",
            {"u": user, "n": name, "at": LONG_AGO},
        )
    await _sql(
        db,
        "INSERT INTO pacts (id, status, created_by, created_at, timezone, length_weeks) "
        "VALUES (:p, 'active', :u, :at, 'Europe/Copenhagen', 4)",
        {"p": PACT, "u": FREE, "at": LONG_AGO},
    )
    tokens = ((1, FREE, LONG_AGO), (2, FREE, SOON), (3, HELD, LONG_AGO))
    for n, user, family_end in tokens:
        await _sql(
            db,
            "INSERT INTO refresh_tokens (id, family_id, user_id, token_hash, issued_at, "
            "expires_at, family_expires_at) VALUES (:id, :id, :u, :h, :at, :end, :end)",
            {"id": _n(n), "u": user, "h": bytes([n]), "at": LONG_AGO, "end": family_end},
        )
    for n, expires in ((4, LONG_AGO), (5, NOW)):
        await _sql(
            db,
            "INSERT INTO magic_links (id, email, token_hash, issued_at, expires_at) "
            "VALUES (:id, 'user-synthetic-a@example.test', :h, :at, :exp)",
            {"id": _n(n), "h": bytes([n]), "at": LONG_AGO, "exp": expires},
        )
    invites = ((6, FREE, None), (7, FREE, HELD), (8, HELD, None))
    for n, issuer, accepted in invites:
        await _sql(
            db,
            "INSERT INTO invites (id, pact_id, code_hash, issued_by, issued_at, expires_at, "
            "accepted_by, accepted_at) VALUES (:id, :p, :h, :u, :at, :at, :acc, :accat)",
            {
                "id": _n(n),
                "p": PACT,
                "h": bytes([n]),
                "u": issuer,
                "at": LONG_AGO,
                "acc": accepted,
                "accat": None if accepted is None else LONG_AGO,
            },
        )
    outbox = (
        (9, FREE, LONG_AGO, None),
        (10, FREE, None, None),
        (11, HELD, LONG_AGO, None),
        (12, FREE, None, LONG_AGO),
        (13, FREE, NOW, None),
    )
    for n, user, sent, given_up in outbox:
        await _sql(
            db,
            "INSERT INTO notification_outbox (id, user_id, kind, payload, send_after, created_at, "
            "dedupe_key, sent_at, given_up_at) VALUES (:id, :u, 'plan_locked', CAST(:p AS jsonb), "
            ":at, :at, :k, :sent, :gone)",
            {
                "id": _n(n),
                "u": user,
                "p": json.dumps({"body": "synthetic"}),
                "at": LONG_AGO,
                "k": f"synthetic:{n}",
                "sent": sent,
                "gone": given_up,
            },
        )
    for n, user, expires in ((14, FREE, LONG_AGO), (15, FREE, SOON), (16, HELD, LONG_AGO)):
        await _sql(
            db,
            "INSERT INTO data_exports (id, user_id, status, created_at, expires_at, size_bytes, "
            "sink_key) VALUES (:id, :u, 'ready', :at, :exp, 3, :k)",
            {"id": _n(n), "u": user, "at": LONG_AGO, "exp": expires, "k": str(_n(n))},
        )


async def _ids(db: TestDb, table: str) -> list[uuid.UUID]:
    rows = await _sql(db, f"SELECT id FROM {table} ORDER BY id")  # noqa: S608 - constant names
    return [r[0] for r in rows]


async def test_retention_as_ct_jobs_prunes_only_due_unheld_rows(migrated_db: TestDb) -> None:
    db = migrated_db
    await _sql(
        db,
        "TRUNCATE users, pacts, refresh_tokens, magic_links, invites, "
        "notification_outbox, data_exports CASCADE",
    )
    await _seed(db)
    sink = InMemoryExportSink()
    for n in (14, 15, 16):
        sink.files[str(_n(n))] = b"zip"
    hold = StubLegalHold()
    hold.users.add(HELD)
    jobs = db.engine(JOBS)
    try:
        tick = RetentionTick(
            unit_factory=lambda: SqlRetentionUnit(jobs),
            clock=FixedClock(NOW),
            settings=DEFAULTS,
            legal_hold=hold,
            exports=sink,
        )
        counts = await tick.run_once()
        assert counts.pruned == {REFRESH: 1, MAGIC_LINK: 1, INVITE: 1, OUTBOX: 2, DATA_EXPORT: 1}
        assert counts.held == 4
        again = await tick.run_once()
        assert sum(again.pruned.values()) == 0
    finally:
        await jobs.dispose()

    assert await _ids(db, "refresh_tokens") == [_n(2), _n(3)]
    assert await _ids(db, "magic_links") == [_n(5)]
    assert await _ids(db, "invites") == [_n(7), _n(8)]
    assert await _ids(db, "notification_outbox") == [_n(10), _n(11), _n(13)]
    exports = await _sql(db, "SELECT id, status FROM data_exports ORDER BY id")
    assert exports == [(_n(14), "expired"), (_n(15), "ready"), (_n(16), "ready")]
    assert sorted(sink.files) == sorted([str(_n(15)), str(_n(16))])


async def test_due_honours_the_offset(migrated_db: TestDb) -> None:
    # Rework round 2 (F-m4): the step pages past held rows with ``offset``.
    db = migrated_db
    await _sql(
        db,
        "TRUNCATE users, pacts, refresh_tokens, magic_links, invites, "
        "notification_outbox, data_exports CASCADE",
    )
    await _seed(db)
    jobs = db.engine(JOBS)
    try:
        async with SqlRetentionUnit(jobs) as unit:
            everything = [r.id for r in await unit.due(REFRESH, NOW, 10)]
            assert everything == [_n(1), _n(3)]
            assert [r.id for r in await unit.due(REFRESH, NOW, 1, 0)] == [_n(1)]
            assert [r.id for r in await unit.due(REFRESH, NOW, 1, 1)] == [_n(3)]
            assert list(await unit.due(REFRESH, NOW, 1, 2)) == []
    finally:
        await jobs.dispose()


async def test_a_failed_export_delete_sorts_behind_untried_rows(migrated_db: TestDb) -> None:
    # Rework round 3 (F-m9): ``mark_delete_failed`` as ct_jobs (the column grant), and the due
    # order puts the marked row behind every untried one.
    db = migrated_db
    await _sql(
        db,
        "TRUNCATE users, pacts, refresh_tokens, magic_links, invites, "
        "notification_outbox, data_exports CASCADE",
    )
    await _sql(
        db,
        "INSERT INTO users (id, display_name, timezone, locale, created_at) "
        "VALUES (:u, 'user-synthetic-a', 'Europe/Copenhagen', 'da', :at)",
        {"u": FREE, "at": LONG_AGO},
    )
    for n in (40, 41, 42):
        await _sql(
            db,
            "INSERT INTO data_exports (id, user_id, status, created_at, expires_at, size_bytes, "
            "sink_key) VALUES (:id, :u, 'ready', :at, :exp, 3, :k)",
            {
                "id": _n(n),
                "u": FREE,
                "at": LONG_AGO,
                "exp": LONG_AGO + timedelta(seconds=n),
                "k": str(_n(n)),
            },
        )
    jobs = db.engine(JOBS)
    try:
        async with SqlRetentionUnit(jobs) as unit:
            assert [r.id for r in await unit.due(DATA_EXPORT, NOW, 10)] == [_n(40), _n(41), _n(42)]
            await unit.mark_delete_failed([_n(40)], NOW)
            await unit.commit()
        async with SqlRetentionUnit(jobs) as unit:
            assert [r.id for r in await unit.due(DATA_EXPORT, NOW, 10)] == [_n(41), _n(42), _n(40)]
            assert [r.id for r in await unit.due(DATA_EXPORT, NOW, 2)] == [_n(41), _n(42)]
    finally:
        await jobs.dispose()
    marked = await _sql(db, "SELECT id, delete_attempted_at, status FROM data_exports ORDER BY id")
    assert marked == [(_n(40), NOW, "ready"), (_n(41), None, "ready"), (_n(42), None, "ready")]


async def test_retention_as_ct_jobs_skips_a_user_held_by_a_legal_holds_row(
    migrated_db: TestDb,
) -> None:
    # Review of round 4 (F-m3): the path composition wires. The hold is a real ``legal_holds`` row
    # read by ``SqlLegalHold`` as ct_jobs, not the stub's set; its release lets the next beat
    # prune the held user's due rows.
    db = migrated_db
    await _sql(
        db,
        "TRUNCATE users, pacts, refresh_tokens, magic_links, invites, "
        "notification_outbox, data_exports, reports, blocks, legal_holds CASCADE",
    )
    await _seed(db)
    report, hold_id = uuid.UUID(int=60), uuid.UUID(int=61)
    await _sql(
        db,
        "INSERT INTO reports (id, reporter_id, target_kind, target_id, pact_id, reason, "
        "created_at, due_at) VALUES (:id, :by, 'profile', :t, :p, 'harassment', :at, :at)",
        {"id": report, "by": FREE, "t": HELD, "p": PACT, "at": LONG_AGO},
    )
    await _sql(
        db,
        "INSERT INTO legal_holds (id, report_id, subject_kind, subject_id, placed_by, placed_at) "
        "VALUES (:id, :r, 'report_target', :s, :by, :at)",
        {"id": hold_id, "r": report, "s": HELD, "by": FREE, "at": LONG_AGO},
    )
    sink = InMemoryExportSink()
    for n in (14, 15, 16):
        sink.files[str(_n(n))] = b"zip"
    jobs = db.engine(JOBS)
    try:
        tick = RetentionTick(
            unit_factory=lambda: SqlRetentionUnit(jobs),
            clock=FixedClock(NOW),
            settings=DEFAULTS,
            legal_hold=SqlLegalHold(jobs),
            exports=sink,
        )
        counts = await tick.run_once()
        assert counts.pruned == {REFRESH: 1, MAGIC_LINK: 1, INVITE: 1, OUTBOX: 2, DATA_EXPORT: 1}
        assert counts.held == 4
        assert await _ids(db, "refresh_tokens") == [_n(2), _n(3)]
        assert await _ids(db, "notification_outbox") == [_n(10), _n(11), _n(13)]

        await _sql(
            db,
            "UPDATE legal_holds SET released_at = :at, released_by = :by WHERE id = :id",
            {"at": NOW, "by": FREE, "id": hold_id},
        )
        released = await tick.run_once()
        assert released.pruned == {
            REFRESH: 1,
            MAGIC_LINK: 0,
            INVITE: 1,
            OUTBOX: 1,
            DATA_EXPORT: 1,
        }
        assert released.held == 0

        assert await _ids(db, "refresh_tokens") == [_n(2)]
        assert await _ids(db, "invites") == [_n(7)]
        assert await _ids(db, "notification_outbox") == [_n(10), _n(13)]
        exports = await _sql(db, "SELECT id, status FROM data_exports ORDER BY id")
        assert exports == [(_n(14), "expired"), (_n(15), "ready"), (_n(16), "expired")]
        assert sorted(sink.files) == [str(_n(15))]
        # The hold and its report are trust rows: retention leaves them alone.
        assert await _ids(db, "legal_holds") == [hold_id]
        assert await _ids(db, "reports") == [report]
    finally:
        await jobs.dispose()
        # 0009's downgrade refuses while trust rows exist, and the module database is downgraded
        # at its end (``migrated_db``), so this test removes its own, pass or fail.
        await _sql(db, "DELETE FROM legal_holds WHERE id = :id", {"id": hold_id})
        await _sql(db, "DELETE FROM reports WHERE id = :id", {"id": report})
