"""Account deletion on the real database (W10, AC-9.2, ADR-05): the request as ``ct_api``, the
completion as the ``ct_erasure`` login, on synthetic ``user-synthetic-a`` and ``-b`` in one pact.

After the completion: (a) no text, text[] or jsonb column of any table holds A's address or name;
(b) no event's ``actor_id`` is A; (c) no payload holds A's id at any depth; (d) every event is the
one before with only A's actor replaced (by one tombstone) and only the keys holding A's id
removed; (e) ``game_facts.verifier_id`` is never A; (f) the replay, as the owner, rebuilds the
stored projections exactly (AC-6.6); (g) B's rows and the shared pact history stay. Every
user-keyed table the erasure map deletes holds no row of A. Each phase writes exactly its one
event (one more ``pact_ended`` for the leave, which comes first), and a second completion changes
nothing.

Rework round 2, as ``ct_erasure``: ``pending_requests`` takes open before held, the request
looked at longest ago first, and none younger than the settle cut-off; ``mark_checked`` moves a
request back; ``open_pacts`` names an active membership only (not a left one, not one in an
ended pact); ``erase_user`` deletes only the export rows whose keys it is given.

Rework round 3: ``open_pacts`` names active and paused memberships, never a pending one (F-M3);
a second open request raises ``ErasureRequestTaken`` (F-m8).

Round 4 (beside revision 0009): with ``SqlLegalHold`` as ``ct_erasure``, an active hold from a
report on A defers the completion and a released one does not; after the completion A's report,
the block B placed on A and the hold keep their rows, with A's id as a pseudonym (DECISIONS item
17, V1 to V3).
"""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from cotraining.adapters.auth.ids import Uuid7Ids
from cotraining.adapters.db.roles import ERASURE
from cotraining.adapters.db.stats import read_events_for_replay
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.adapters.legal_hold import SqlLegalHold
from cotraining.app.erasure.commands import ErasureService
from cotraining.app.erasure.model import PERSONAL_DATA_MAP, Handling
from cotraining.app.erasure.tick import ErasureTick
from cotraining.app.export.service import ExportService
from cotraining.app.ports import ErasureRequestRecord, ErasureRequestTaken
from cotraining.app.stats.replay import replay_projections
from cotraining.settings import DEFAULTS
from tests.db.support import TestDb
from tests.db.test_checkin_events import MINIMUM, REASON, CheckInRig, _locked_pair, rig
from tests.db.test_stats_events import _rows
from tests.fakes import InMemoryExportSink, RecordingBlobEraser, StubLegalHold

__all__ = ["rig"]

ADDRESS = "user-synthetic-a@example.test"
NAME_A = "user-synthetic-a"
NAME_B = "user-synthetic-b"
FORFEIT = "forfeit-synthetic: buy the coffee"
PUSH_A = "push-synthetic-" + "a"


async def _sql(db: TestDb, sql: str, params: dict[str, Any] | None = None) -> list[tuple[Any, ...]]:
    engine = db.engine()
    try:
        async with engine.begin() as conn:
            result = await conn.execute(text(sql), params or {})
            return [tuple(r) for r in result.all()] if result.returns_rows else []
    finally:
        await engine.dispose()


@dataclass
class Erasure:
    """The wired services of one scenario."""

    a: uuid.UUID
    b: uuid.UUID
    pact_id: uuid.UUID
    service: ErasureService
    tick: ErasureTick
    exports: ExportService
    sink: InMemoryExportSink
    hold: StubLegalHold


async def scenario(rig: CheckInRig, erasure_engine: AsyncEngine) -> Erasure:
    """A and B in an active pact of a locked week: each verified the other once, A disputed B's
    second session with a reason, A has an address, a name, a device, a magic link, an export, an
    unaccepted invite, an outbox row of its own and one of B's naming A, and created the pact
    with a forfeit text."""
    a, b, pact_id, mine, theirs = await _locked_pair(rig)
    await rig.service.update_profile(a, display_name=NAME_A)
    await rig.service.update_profile(b, display_name=NAME_B)
    for user, owner, verifier in ((a, mine[0], b), (b, theirs[0], a)):
        rig.clock.at = owner.slot_start_at
        await rig.checkin.start(user, owner.id)
        rig.clock.at = owner.slot_start_at + MINIMUM
        await rig.checkin.end(user, owner.id)
        await rig.checkin.approve(verifier, owner.id)
    second = theirs[1]
    rig.clock.at = second.slot_start_at
    await rig.checkin.start(b, second.id)
    rig.clock.at = second.slot_start_at + MINIMUM
    await rig.checkin.end(b, second.id)
    await rig.checkin.dispute(a, second.id, REASON)
    await rig.service.register_device(
        a,
        expo_push_token=PUSH_A,
        platform="ios",
        dual_capture="simultaneous",
        os_version=None,
        app_version=None,
    )
    await _sql(rig.db, "UPDATE users SET email = :e WHERE id = :a", {"e": ADDRESS, "a": a})
    await _sql(
        rig.db, "UPDATE pacts SET forfeit_text = :f WHERE id = :p", {"f": FORFEIT, "p": pact_id}
    )
    await _sql(
        rig.db,
        "INSERT INTO magic_links (id, email, token_hash, issued_at, expires_at) "
        "VALUES (gen_random_uuid(), :e, '\\x01'::bytea, now(), now())",
        {"e": ADDRESS},
    )
    await _sql(
        rig.db,
        "INSERT INTO invites (id, pact_id, code_hash, issued_by, issued_at, expires_at) "
        "VALUES (gen_random_uuid(), :p, '\\x02'::bytea, :a, now(), now())",
        {"p": pact_id, "a": a},
    )
    for user, body, key in (
        (a, "for a: synthetic", "synthetic:a"),
        (b, f"{NAME_A} verified your session", "synthetic:named"),
        (b, "your week is locked", "synthetic:plain"),
    ):
        await _sql(
            rig.db,
            "INSERT INTO notification_outbox (id, user_id, kind, payload, send_after, created_at, "
            "dedupe_key) VALUES (gen_random_uuid(), :u, 'plan_locked', CAST(:p AS jsonb), now(), "
            "now(), :k)",
            {"u": user, "p": json.dumps({"body": body, "tz": "Europe/Copenhagen"}), "k": key},
        )
    sink = InMemoryExportSink()
    exports = ExportService(
        uow_factory=lambda: SqlUnitOfWork(rig.engine),
        clock=rig.clock,
        ids=Uuid7Ids(rig.clock),
        settings=DEFAULTS,
        sink=sink,
    )
    await exports.request_export(a)
    service = ErasureService(
        uow_factory=lambda: SqlUnitOfWork(rig.engine),
        clock=rig.clock,
        ids=Uuid7Ids(rig.clock),
        settings=DEFAULTS,
        pacts=rig.pacts,
        blobs=RecordingBlobEraser(),
    )
    hold = StubLegalHold()
    tick = ErasureTick(
        uow_factory=lambda: SqlUnitOfWork(erasure_engine),
        clock=rig.clock,
        ids=Uuid7Ids(rig.clock),
        settings=DEFAULTS,
        legal_hold=hold,
        exports=sink,
    )
    return Erasure(a, b, pact_id, service, tick, exports, sink, hold)


@pytest.fixture
async def erasure_engine(rig: CheckInRig) -> AsyncIterator[AsyncEngine]:
    """The ``ct_erasure`` login on the rig's database: the tick's erasure step (ADR-05)."""
    engine = rig.db.engine(ERASURE)
    yield engine
    await engine.dispose()


async def _events(db: TestDb) -> list[tuple[int, uuid.UUID | None, str, dict[str, Any]]]:
    rows = await _sql(db, "SELECT seq, actor_id, type, payload FROM domain_events ORDER BY seq")
    return [(int(s), actor, str(t), dict(p)) for s, actor, t, p in rows]


def _holds(value: object, needle: str) -> bool:
    if isinstance(value, str):
        return value == needle
    if isinstance(value, dict):
        return any(_holds(v, needle) for v in value.values())
    if isinstance(value, list):
        return any(_holds(v, needle) for v in value)
    return False


async def _text_hits(db: TestDb, needle: str) -> list[str]:
    """Every ``table.column`` of type text, text[] or jsonb whose value contains ``needle``."""
    columns = await _sql(
        db,
        "SELECT table_name, column_name FROM information_schema.columns "
        "WHERE table_schema = 'public' AND (data_type IN ('text', 'jsonb') "
        "OR (data_type = 'ARRAY' AND udt_name = '_text')) AND table_name <> 'alembic_version'",
    )
    hits = []
    for table, column in columns:
        found = await _sql(
            db,
            f"SELECT count(*) FROM {table} WHERE strpos({column}::text, :n) > 0",  # noqa: S608 - catalog names
            {"n": needle},
        )
        if found[0][0]:
            hits.append(f"{table}.{column}")
    return hits


async def _rows_of(db: TestDb, user: uuid.UUID) -> dict[str, int]:
    """Rows of ``user`` in every user-keyed column the erasure map deletes by."""
    out = {}
    for table, columns in PERSONAL_DATA_MAP.items():
        for column, handling in columns.items():
            if handling is not Handling.DELETE_ROW or column not in {"user_id", "issued_by"}:
                continue
            extra = " AND accepted_by IS NULL" if column == "issued_by" else ""
            count = await _sql(
                db,
                f"SELECT count(*) FROM {table} WHERE {column} = :u{extra}",  # noqa: S608 - map names
                {"u": user},
            )
            out[f"{table}.{column}"] = int(count[0][0])
    return out


async def test_the_completion_leaves_no_personal_data_and_keeps_the_partners(
    rig: CheckInRig, erasure_engine: AsyncEngine
) -> None:
    s = await scenario(rig, erasure_engine)
    a, b = s.a, s.b
    assert await _text_hits(rig.db, NAME_A)  # the scenario really holds A's name
    assert any(v for v in (await _rows_of(rig.db, a)).values())
    verifier_a = await _sql(
        rig.db, "SELECT count(*) FROM game_facts WHERE verifier_id = :a", {"a": a}
    )
    assert verifier_a[0][0] == 1

    events_before = len(await _events(rig.db))
    await s.service.request_erasure(a)
    after_request = await _events(rig.db)
    assert [t for _, _, t, _ in after_request[events_before:]] == [
        "pact_ended",  # the leave first (rework round 2, F-M2)
        "user_erasure_requested",
    ]
    # A device registered with a still-valid access token after the request (the window until the
    # access token expires): the completion must remove it too.
    await _sql(
        rig.db,
        "INSERT INTO devices (id, user_id, expo_push_token, platform, dual_capture, last_seen_at) "
        "VALUES (gen_random_uuid(), :a, 'push-synthetic-late', 'ios', 'none', now())",
        {"a": a},
    )
    before = await _events(rig.db)
    b_rows_before = await _rows_of(rig.db, b)
    b_named = await _sql(
        rig.db,
        "SELECT count(*) FROM notification_outbox WHERE user_id = :b "
        "AND strpos(payload ->> 'body', :n) > 0",
        {"b": b, "n": NAME_A},
    )
    assert b_named[0][0] >= 1  # pushes to B that name A (the scenario's and the commands')

    rig.clock.at += timedelta(seconds=DEFAULTS.erasure_settle_seconds)
    counts = await s.tick.complete_due()

    assert (counts.done, counts.held) == (1, 0)
    after = await _events(rig.db)
    assert len(after) == len(before) + 1
    erased = after[-1]
    assert erased[2] == "user_erased" and erased[3] == {}
    tombstone = erased[1]
    assert tombstone is not None and tombstone not in {a, b}

    # (a) no address or name of A anywhere
    assert await _text_hits(rig.db, ADDRESS) == []
    assert await _text_hits(rig.db, NAME_A) == []
    assert await _text_hits(rig.db, FORFEIT) == []
    # (b), (c) A's id is gone from every actor and payload
    assert not [e for e in after if e[1] == a]
    assert not [e for e in after if _holds(e[3], str(a))]
    # (d) the rest of every event is untouched; A's actor became the one tombstone
    for (seq, actor, kind, payload), (seq2, actor2, kind2, payload2) in zip(
        before, after, strict=False
    ):
        assert (seq, kind) == (seq2, kind2)
        assert actor2 == (tombstone if actor == a else actor)
        assert payload2 == {k: v for k, v in payload.items() if not _holds(v, str(a))}
    # (e) the verifier column
    none_left = await _sql(
        rig.db, "SELECT count(*) FROM game_facts WHERE verifier_id = :a", {"a": a}
    )
    assert none_left[0][0] == 0
    # (g) B keeps everything, the pact's shared history stays
    assert await _rows_of(rig.db, b) == {
        **b_rows_before,
        "notification_outbox.user_id": b_rows_before["notification_outbox.user_id"] - b_named[0][0],
    }
    assert await _text_hits(rig.db, NAME_B)
    members = await _sql(
        rig.db,
        "SELECT user_id FROM pact_members WHERE pact_id = :p ORDER BY user_id",
        {"p": s.pact_id},
    )
    assert {m[0] for m in members} == {a, b}
    assert await _text_hits(rig.db, "your week is locked") == ["notification_outbox.payload"]
    # every deleting table holds no row of A; the user row stays as a pseudonym
    assert set((await _rows_of(rig.db, a)).values()) == {0}
    user = await _sql(
        rig.db, "SELECT email, display_name, erased_at FROM users WHERE id = :a", {"a": a}
    )
    assert user[0][:2] == (None, None) and user[0][2] is not None
    labels = await _sql(
        rig.db, "SELECT DISTINCT label, tags FROM planned_sessions WHERE user_id = :a", {"a": a}
    )
    assert labels == [("", [])]
    assert s.sink.files == {}  # the export file went with the row
    request = await _sql(rig.db, "SELECT status, completed_at FROM erasure_requests")
    assert request[0][0] == "done" and request[0][1] is not None

    # (f) the replay rebuilds exactly what the hook and the erasure left (AC-6.6)
    stored = await _rows(rig.db)
    owner = rig.db.engine()
    try:
        async with SqlUnitOfWork(owner) as uow:
            await replay_projections(uow, lambda: read_events_for_replay(uow.connection))
            await uow.commit()
    finally:
        await owner.dispose()
    assert await _rows(rig.db) == stored

    # A second beat changes nothing (AC-X3).
    again = await s.tick.complete_due()
    assert (again.done, again.held) == (0, 0)
    assert len(await _events(rig.db)) == len(after)


async def test_a_held_user_is_left_untouched(rig: CheckInRig, erasure_engine: AsyncEngine) -> None:
    s = await scenario(rig, erasure_engine)
    await s.service.request_erasure(s.a)
    s.hold.users.add(s.a)
    rig.clock.at += timedelta(seconds=DEFAULTS.erasure_settle_seconds)
    before = await _events(rig.db)
    counts = await s.tick.complete_due()
    assert (counts.done, counts.held) == (0, 1)
    assert await _events(rig.db) == before
    assert await _text_hits(rig.db, NAME_A)
    status = await _sql(rig.db, "SELECT status FROM erasure_requests")
    assert status == [("held",)]
    rig.clock.at += timedelta(minutes=1)
    s.hold.users.clear()
    assert (await s.tick.complete_due()).done == 1
    assert await _text_hits(rig.db, NAME_A) == []


async def test_a_report_hold_defers_and_the_trust_rows_survive_the_completion(
    rig: CheckInRig, erasure_engine: AsyncEngine
) -> None:
    s = await scenario(rig, erasure_engine)
    a, b = s.a, s.b
    ids = {"a": a, "b": b, "p": s.pact_id}
    # A reported B; B reported A and blocked A; an admin (B's id stands in) held A from B's report.
    await _sql(
        rig.db,
        "INSERT INTO reports (id, reporter_id, target_kind, target_id, pact_id, reason, "
        "created_at, due_at) VALUES (gen_random_uuid(), :a, 'profile', :b, :p, 'harassment', "
        "now(), now() + interval '24 hours'), (gen_random_uuid(), :b, 'profile', :a, :p, "
        "'harassment', now(), now() + interval '24 hours')",
        ids,
    )
    await _sql(
        rig.db,
        "INSERT INTO blocks (blocker_id, blocked_id, pact_id, created_at) "
        "VALUES (:b, :a, :p, now())",
        ids,
    )
    await _sql(
        rig.db,
        "INSERT INTO legal_holds (id, report_id, subject_kind, subject_id, placed_by, placed_at) "
        "SELECT gen_random_uuid(), r.id, 'report_target', :a, :b, now() FROM reports r "
        "WHERE r.reporter_id = :b",
        ids,
    )
    trust_before = await _sql(
        rig.db,
        "SELECT 'report', id, reporter_id, target_id FROM reports UNION ALL "
        "SELECT 'block', pact_id, blocker_id, blocked_id FROM blocks UNION ALL "
        "SELECT 'hold', id, subject_id, placed_by FROM legal_holds ORDER BY 1, 2",
    )
    tick = ErasureTick(
        uow_factory=lambda: SqlUnitOfWork(erasure_engine),
        clock=rig.clock,
        ids=Uuid7Ids(rig.clock),
        settings=DEFAULTS,
        legal_hold=SqlLegalHold(erasure_engine),
        exports=s.sink,
    )
    await s.service.request_erasure(a)
    rig.clock.at += timedelta(seconds=DEFAULTS.erasure_settle_seconds)

    held = await tick.complete_due()
    assert (held.done, held.held) == (0, 1)
    assert await _sql(rig.db, "SELECT status FROM erasure_requests") == [("held",)]
    assert await _text_hits(rig.db, NAME_A)

    await _sql(rig.db, "UPDATE legal_holds SET released_at = now(), released_by = :b", ids)
    rig.clock.at += timedelta(minutes=1)
    released = await tick.complete_due()
    assert (released.done, released.held) == (1, 0)
    assert await _text_hits(rig.db, NAME_A) == []
    # The report, block and hold rows are unchanged: A's id is a key to a row with no personal
    # column left (V1 to V3); B's block on A still reads.
    trust_after = await _sql(
        rig.db,
        "SELECT 'report', id, reporter_id, target_id FROM reports UNION ALL "
        "SELECT 'block', pact_id, blocker_id, blocked_id FROM blocks UNION ALL "
        "SELECT 'hold', id, subject_id, placed_by FROM legal_holds ORDER BY 1, 2",
    )
    assert trust_after == trust_before
    assert len(trust_after) == 4
    erased = await _sql(rig.db, "SELECT erased_at IS NOT NULL FROM users WHERE id = :a", ids)
    assert erased == [(True,)]


# --- Rework round 2 ----------------------------------------------------------------------------

T0 = datetime(2026, 12, 28, 3, 0, tzinfo=UTC)


async def _seed_requests(db: TestDb) -> dict[str, uuid.UUID]:
    """Four synthetic users with one request each: held (oldest), open, open and looked at,
    and open but young."""
    rows = {
        "held": (T0, "held", None),
        "open": (T0 + timedelta(seconds=1), "open", None),
        "checked": (T0 + timedelta(seconds=2), "open", T0 + timedelta(seconds=10)),
        "young": (T0 + timedelta(minutes=10), "open", None),
    }
    ids = {}
    for n, (name, (requested, status, checked)) in enumerate(rows.items()):
        user, request = uuid.UUID(int=9100 + n), uuid.UUID(int=9200 + n)
        await _sql(
            db,
            "INSERT INTO users (id, display_name, timezone, locale, created_at) "
            "VALUES (:u, :n, 'Europe/Copenhagen', 'da', :at)",
            {"u": user, "n": f"user-synthetic-{name}", "at": T0},
        )
        await _sql(
            db,
            "INSERT INTO erasure_requests (id, user_id, requested_at, due_at, status, checked_at) "
            "VALUES (:r, :u, :at, :due, :s, :c)",
            {"r": request, "u": user, "at": requested, "due": T0, "s": status, "c": checked},
        )
        ids[name] = request
    return ids


async def test_pending_requests_are_fair_and_settled(
    rig: CheckInRig, erasure_engine: AsyncEngine
) -> None:
    ids = await _seed_requests(rig.db)
    settled = T0 + timedelta(minutes=1)
    async with SqlUnitOfWork(erasure_engine) as uow:
        pending = await uow.erasure.pending_requests(10, settled)
        # Never looked at first (open before held among them), then the oldest look (F-m7).
        assert [r.id for r in pending] == [ids["open"], ids["held"], ids["checked"]]
        assert [r.id for r in await uow.erasure.pending_requests(1, settled)] == [ids["open"]]
        await uow.erasure.mark_checked(ids["open"], T0 + timedelta(seconds=20))
        moved = await uow.erasure.pending_requests(10, settled)
        assert [r.id for r in moved] == [ids["held"], ids["checked"], ids["open"]]
        assert moved[2].checked_at == T0 + timedelta(seconds=20)
        later = await uow.erasure.pending_requests(10, T0 + timedelta(hours=1))
        assert ids["young"] in [r.id for r in later]


async def test_open_pacts_names_only_an_active_membership(
    rig: CheckInRig, erasure_engine: AsyncEngine
) -> None:
    s = await scenario(rig, erasure_engine)
    async with SqlUnitOfWork(erasure_engine) as uow:
        assert list(await uow.erasure.open_pacts(s.a)) == [s.pact_id]
    # Rework round 3 (F-M3): a pending pact does not block, a paused one does, a completed one
    # does not.
    for status, expected in (("pending", []), ("paused", [s.pact_id]), ("completed", [])):
        await _sql(
            rig.db, "UPDATE pacts SET status = :s WHERE id = :p", {"s": status, "p": s.pact_id}
        )
        async with SqlUnitOfWork(erasure_engine) as uow:
            assert list(await uow.erasure.open_pacts(s.a)) == expected, status
    await _sql(rig.db, "UPDATE pacts SET status = 'active' WHERE id = :p", {"p": s.pact_id})
    await s.service.request_erasure(s.a)  # A leaves: A's left_at is set, the pact ends for both
    left = await _sql(
        rig.db,
        "SELECT user_id, left_at IS NOT NULL FROM pact_members WHERE pact_id = :p",
        {"p": s.pact_id},
    )
    assert dict(left) == {s.a: True, s.b: False}  # B is still a member of an ended pact
    async with SqlUnitOfWork(erasure_engine) as uow:
        assert list(await uow.erasure.open_pacts(s.a)) == []  # left
        assert list(await uow.erasure.open_pacts(s.b)) == []  # the pact ended


async def test_a_second_open_request_raises_erasure_request_taken(rig: CheckInRig) -> None:
    # F-m8 (review of round 2): the open-request index maps to the port exception, as ct_api.
    a, _, _, _, _ = await _locked_pair(rig)

    def request() -> ErasureRequestRecord:
        return ErasureRequestRecord(
            id=uuid.uuid4(),
            user_id=a,
            requested_at=T0,
            due_at=T0 + timedelta(days=30),
            status="open",
        )

    async with SqlUnitOfWork(rig.engine) as uow:
        await uow.erasure.insert_request(request())
        await uow.commit()
    async with SqlUnitOfWork(rig.engine) as uow:
        with pytest.raises(ErasureRequestTaken):
            await uow.erasure.insert_request(request())


async def test_erase_user_deletes_only_the_export_rows_whose_files_went(
    rig: CheckInRig, erasure_engine: AsyncEngine
) -> None:
    s = await scenario(rig, erasure_engine)  # one export of A
    await _sql(
        rig.db,
        "INSERT INTO data_exports (id, user_id, status, created_at, expires_at, size_bytes, "
        "sink_key) VALUES (gen_random_uuid(), :a, 'ready', :at, :at, 3, 'export-synthetic-2')",
        {"a": s.a, "at": rig.clock.now() + timedelta(seconds=1)},
    )
    count = text("SELECT sink_key FROM data_exports WHERE user_id = :a ORDER BY sink_key")
    async with SqlUnitOfWork(erasure_engine) as uow:
        keys = list(await uow.erasure.export_keys(s.a))
        assert len(keys) == 2 and "export-synthetic-2" == keys[-1]
        first = keys[0]
    tombstone = uuid.uuid4()
    async with SqlUnitOfWork(erasure_engine) as uow:  # rolled back: nothing is committed
        none = await uow.erasure.erase_user(s.a, tombstone, rig.clock.now(), [])
        assert none.exports_kept == 2
        rows = await uow.connection.execute(count, {"a": s.a})
        assert len(rows.all()) == 2
    async with SqlUnitOfWork(erasure_engine) as uow:
        one = await uow.erasure.erase_user(s.a, tombstone, rig.clock.now(), [first])
        assert one.exports_kept == 1
        rows = await uow.connection.execute(count, {"a": s.a})
        assert [r[0] for r in rows.all()] == ["export-synthetic-2"]
