"""Reports, blocks and legal holds in SQL: ``cotraining.app.ports.TrustStore`` over one connection.

Every statement runs on the unit of work's connection, so the rows a command writes commit or
roll back with its one event (AC-X2). Plain ``text()`` statements with bound parameters; no ORM.
Runs as ``ct_api`` (``cotraining.adapters.db.grants``, revision 0009): it inserts, updates a
report's close columns and a hold's release columns, and deletes nothing. A duplicate is answered
by ``ON CONFLICT DO NOTHING``, never by a unique violation, which would abort the transaction.
"""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import DateTime, RowMapping, Uuid, bindparam, text
from sqlalchemy.ext.asyncio import AsyncConnection

from cotraining.app.ports import BlockRecord, LegalHoldRecord, ReportRecord

_TS = DateTime(timezone=True)

_REPORT_COLUMNS = (
    "id, reporter_id, target_kind, target_id, pact_id, reason, status, created_at, due_at, "
    "closed_at, closed_by, outcome"
)
_HOLD_COLUMNS = (
    "id, report_id, subject_kind, subject_id, placed_by, placed_at, released_at, released_by"
)

_INSERT_REPORT = text(
    f"INSERT INTO reports ({_REPORT_COLUMNS}) VALUES (:id, :reporter_id, :target_kind, "  # noqa: S608 - constant column list
    ":target_id, :pact_id, :reason, :status, :created_at, :due_at, :closed_at, :closed_by, "
    ":outcome) ON CONFLICT (reporter_id, target_kind, target_id, reason) WHERE status = 'open' "
    "DO NOTHING RETURNING id"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("reporter_id", type_=Uuid()),
    bindparam("target_id", type_=Uuid()),
    bindparam("pact_id", type_=Uuid()),
    bindparam("created_at", type_=_TS),
    bindparam("due_at", type_=_TS),
    bindparam("closed_at", type_=_TS),
    bindparam("closed_by", type_=Uuid()),
)
_FIND_OPEN_REPORT = text(
    f"SELECT {_REPORT_COLUMNS} FROM reports WHERE reporter_id = :reporter_id "  # noqa: S608 - constant column list
    "AND target_kind = :target_kind AND target_id = :target_id AND reason = :reason "
    "AND status = 'open'"
).bindparams(bindparam("reporter_id", type_=Uuid()), bindparam("target_id", type_=Uuid()))
_REPORT = text(f"SELECT {_REPORT_COLUMNS} FROM reports WHERE id = :id").bindparams(  # noqa: S608 - constant column list
    bindparam("id", type_=Uuid())
)
_LOCK_REPORT = text(f"SELECT {_REPORT_COLUMNS} FROM reports WHERE id = :id FOR UPDATE").bindparams(  # noqa: S608 - constant column list
    bindparam("id", type_=Uuid())
)
_QUEUE = text(
    f"SELECT {_REPORT_COLUMNS} FROM reports ORDER BY (status = 'open') DESC, "  # noqa: S608 - constant column list
    "CASE WHEN status = 'open' THEN due_at END ASC, closed_at DESC, id"
)
_CLOSE_REPORT = text(
    "UPDATE reports SET status = :status, closed_at = :closed_at, closed_by = :closed_by, "
    "outcome = :outcome WHERE id = :id"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("closed_at", type_=_TS),
    bindparam("closed_by", type_=Uuid()),
)

_INSERT_BLOCK = text(
    "INSERT INTO blocks (blocker_id, blocked_id, pact_id, created_at) "
    "VALUES (:blocker_id, :blocked_id, :pact_id, :created_at) "
    "ON CONFLICT (blocker_id, blocked_id) DO NOTHING RETURNING blocker_id"
).bindparams(
    bindparam("blocker_id", type_=Uuid()),
    bindparam("blocked_id", type_=Uuid()),
    bindparam("pact_id", type_=Uuid()),
    bindparam("created_at", type_=_TS),
)
_BLOCKED_BETWEEN = text(
    "SELECT EXISTS (SELECT 1 FROM blocks WHERE (blocker_id = :a AND blocked_id = :b) "
    "OR (blocker_id = :b AND blocked_id = :a))"
).bindparams(bindparam("a", type_=Uuid()), bindparam("b", type_=Uuid()))

_FIND_BLOCK = text(
    "SELECT blocker_id, blocked_id, pact_id, created_at FROM blocks "
    "WHERE blocker_id = :blocker_id AND blocked_id = :blocked_id"
).bindparams(bindparam("blocker_id", type_=Uuid()), bindparam("blocked_id", type_=Uuid()))

_INSERT_HOLD = text(
    f"INSERT INTO legal_holds ({_HOLD_COLUMNS}) VALUES (:id, :report_id, :subject_kind, "  # noqa: S608 - constant column list
    ":subject_id, :placed_by, :placed_at, :released_at, :released_by) "
    "ON CONFLICT (subject_kind, subject_id) WHERE released_at IS NULL DO NOTHING RETURNING id"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("report_id", type_=Uuid()),
    bindparam("subject_id", type_=Uuid()),
    bindparam("placed_by", type_=Uuid()),
    bindparam("placed_at", type_=_TS),
    bindparam("released_at", type_=_TS),
    bindparam("released_by", type_=Uuid()),
)
_ACTIVE_HOLD = text(
    f"SELECT {_HOLD_COLUMNS} FROM legal_holds WHERE subject_kind = :subject_kind "  # noqa: S608 - constant column list
    "AND subject_id = :subject_id AND released_at IS NULL"
).bindparams(bindparam("subject_id", type_=Uuid()))
_ACTIVE_HOLDS = text(
    f"SELECT {_HOLD_COLUMNS} FROM legal_holds WHERE released_at IS NULL ORDER BY id"  # noqa: S608 - constant column list
)
_RELEASE_HOLD = text(
    "UPDATE legal_holds SET released_at = :released_at, released_by = :released_by WHERE id = :id"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("released_at", type_=_TS),
    bindparam("released_by", type_=Uuid()),
)


def _report(row: RowMapping) -> ReportRecord:
    return ReportRecord(
        id=row["id"],
        reporter_id=row["reporter_id"],
        target_kind=row["target_kind"],
        target_id=row["target_id"],
        pact_id=row["pact_id"],
        reason=row["reason"],
        status=row["status"],
        created_at=row["created_at"],
        due_at=row["due_at"],
        closed_at=row["closed_at"],
        closed_by=row["closed_by"],
        outcome=row["outcome"],
    )


def _hold(row: RowMapping) -> LegalHoldRecord:
    return LegalHoldRecord(
        id=row["id"],
        report_id=row["report_id"],
        subject_kind=row["subject_kind"],
        subject_id=row["subject_id"],
        placed_by=row["placed_by"],
        placed_at=row["placed_at"],
        released_at=row["released_at"],
        released_by=row["released_by"],
    )


class SqlTrustStore:
    """Implements ``cotraining.app.ports.TrustStore`` on the unit of work's connection."""

    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def insert_report(self, report: ReportRecord) -> bool:
        result = await self._connection.execute(
            _INSERT_REPORT,
            {
                "id": report.id,
                "reporter_id": report.reporter_id,
                "target_kind": report.target_kind,
                "target_id": report.target_id,
                "pact_id": report.pact_id,
                "reason": report.reason,
                "status": report.status,
                "created_at": report.created_at,
                "due_at": report.due_at,
                "closed_at": report.closed_at,
                "closed_by": report.closed_by,
                "outcome": report.outcome,
            },
        )
        return result.first() is not None

    async def find_open_report(
        self, reporter_id: UUID, target_kind: str, target_id: UUID, reason: str
    ) -> ReportRecord | None:
        params = {
            "reporter_id": reporter_id,
            "target_kind": target_kind,
            "target_id": target_id,
            "reason": reason,
        }
        row = (await self._connection.execute(_FIND_OPEN_REPORT, params)).mappings().first()
        return None if row is None else _report(row)

    async def report(self, report_id: UUID) -> ReportRecord | None:
        row = (await self._connection.execute(_REPORT, {"id": report_id})).mappings().first()
        return None if row is None else _report(row)

    async def lock_report(self, report_id: UUID) -> ReportRecord | None:
        row = (await self._connection.execute(_LOCK_REPORT, {"id": report_id})).mappings().first()
        return None if row is None else _report(row)

    async def queue(self) -> Sequence[ReportRecord]:
        rows = (await self._connection.execute(_QUEUE)).mappings().all()
        return [_report(row) for row in rows]

    async def close_report(self, report: ReportRecord) -> None:
        await self._connection.execute(
            _CLOSE_REPORT,
            {
                "id": report.id,
                "status": report.status,
                "closed_at": report.closed_at,
                "closed_by": report.closed_by,
                "outcome": report.outcome,
            },
        )

    async def insert_block(self, block: BlockRecord) -> bool:
        result = await self._connection.execute(
            _INSERT_BLOCK,
            {
                "blocker_id": block.blocker_id,
                "blocked_id": block.blocked_id,
                "pact_id": block.pact_id,
                "created_at": block.created_at,
            },
        )
        return result.first() is not None

    async def blocked_between(self, a: UUID, b: UUID) -> bool:
        result = await self._connection.execute(_BLOCKED_BETWEEN, {"a": a, "b": b})
        return bool(result.scalar())

    async def find_block(self, blocker_id: UUID, blocked_id: UUID) -> BlockRecord | None:
        result = await self._connection.execute(
            _FIND_BLOCK, {"blocker_id": blocker_id, "blocked_id": blocked_id}
        )
        row = result.mappings().first()
        if row is None:
            return None
        return BlockRecord(
            blocker_id=row["blocker_id"],
            blocked_id=row["blocked_id"],
            pact_id=row["pact_id"],
            created_at=row["created_at"],
        )

    async def insert_hold(self, hold: LegalHoldRecord) -> bool:
        result = await self._connection.execute(
            _INSERT_HOLD,
            {
                "id": hold.id,
                "report_id": hold.report_id,
                "subject_kind": hold.subject_kind,
                "subject_id": hold.subject_id,
                "placed_by": hold.placed_by,
                "placed_at": hold.placed_at,
                "released_at": hold.released_at,
                "released_by": hold.released_by,
            },
        )
        return result.first() is not None

    async def active_hold(self, subject_kind: str, subject_id: UUID) -> LegalHoldRecord | None:
        params = {"subject_kind": subject_kind, "subject_id": subject_id}
        row = (await self._connection.execute(_ACTIVE_HOLD, params)).mappings().first()
        return None if row is None else _hold(row)

    async def active_holds(self) -> Sequence[LegalHoldRecord]:
        rows = (await self._connection.execute(_ACTIVE_HOLDS)).mappings().all()
        return [_hold(row) for row in rows]

    async def release_hold(self, hold: LegalHoldRecord) -> None:
        await self._connection.execute(
            _RELEASE_HOLD,
            {"id": hold.id, "released_at": hold.released_at, "released_by": hold.released_by},
        )
