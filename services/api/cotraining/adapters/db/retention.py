"""The tick's retention steps in SQL: ``cotraining.app.ports.RetentionStore`` (W10, AC-9.3).

One connection and one transaction per step, as ``ct_jobs``, whose revision-0010 grants are
DELETE on the four pruned tables with SELECT on the columns these statements filter on, and
SELECT plus UPDATE (status, delete_attempted_at) on ``data_exports``. Plain ``text()``
statements; no ORM.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from types import TracebackType
from typing import Self
from uuid import UUID

from sqlalchemy import ARRAY, DateTime, TextClause, Uuid, bindparam, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, AsyncTransaction

from cotraining.app.ports import RetentionCandidate
from cotraining.app.retention.tick import DATA_EXPORT, INVITE, MAGIC_LINK, OUTBOX, REFRESH

_TS = DateTime(timezone=True)


def _due(sql: str) -> TextClause:
    return text(sql).bindparams(bindparam("before", type_=_TS))


def _ids(sql: str) -> TextClause:
    return text(sql).bindparams(bindparam("ids", type_=ARRAY(Uuid())))


_DUE: dict[str, TextClause] = {
    REFRESH: _due(
        "SELECT id, user_id, NULL AS sink_key FROM refresh_tokens "
        "WHERE family_expires_at < :before ORDER BY family_expires_at, id "
        "LIMIT :limit OFFSET :offset"
    ),
    MAGIC_LINK: _due(
        "SELECT id, NULL::uuid AS user_id, NULL AS sink_key FROM magic_links "
        "WHERE expires_at < :before ORDER BY expires_at, id LIMIT :limit OFFSET :offset"
    ),
    INVITE: _due(
        "SELECT id, issued_by AS user_id, NULL AS sink_key FROM invites "
        "WHERE accepted_by IS NULL AND expires_at < :before ORDER BY expires_at, id "
        "LIMIT :limit OFFSET :offset"
    ),
    # A row still due (neither sent nor given up) is never pruned: the drain owns it.
    OUTBOX: _due(
        "SELECT id, user_id, NULL AS sink_key FROM notification_outbox "
        "WHERE COALESCE(sent_at, given_up_at) < :before "
        "ORDER BY COALESCE(sent_at, given_up_at), id LIMIT :limit OFFSET :offset"
    ),
    # A row whose delete failed goes behind every untried one, and failed rows rotate by their
    # last attempt, so stuck files cannot fill the batch for good (review of round 2, F-m9, as
    # the erasure tick's ``checked_at``).
    DATA_EXPORT: _due(
        "SELECT id, user_id, sink_key FROM data_exports "
        "WHERE status = 'ready' AND expires_at < :before "
        "ORDER BY delete_attempted_at NULLS FIRST, expires_at, id "
        "LIMIT :limit OFFSET :offset"
    ),
}

_REMOVE: dict[str, TextClause] = {
    REFRESH: _ids("DELETE FROM refresh_tokens WHERE id = ANY(:ids)"),
    MAGIC_LINK: _ids("DELETE FROM magic_links WHERE id = ANY(:ids)"),
    INVITE: _ids("DELETE FROM invites WHERE id = ANY(:ids) AND accepted_by IS NULL"),
    OUTBOX: _ids(
        "DELETE FROM notification_outbox WHERE id = ANY(:ids) "
        "AND (sent_at IS NOT NULL OR given_up_at IS NOT NULL)"
    ),
    # The row keeps its metadata; only the file is gone (the tick deleted it first).
    DATA_EXPORT: _ids(
        "UPDATE data_exports SET status = 'expired' WHERE id = ANY(:ids) AND status = 'ready'"
    ),
}

_MARK_DELETE_FAILED = text(
    "UPDATE data_exports SET delete_attempted_at = :at WHERE id = ANY(:ids)"
).bindparams(bindparam("ids", type_=ARRAY(Uuid())), bindparam("at", type_=_TS))


class SqlRetentionUnit:
    """Implements ``cotraining.app.ports.RetentionStore``: one connection, one transaction."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine
        self._connection: AsyncConnection | None = None
        self._transaction: AsyncTransaction | None = None

    @property
    def _conn(self) -> AsyncConnection:
        if self._connection is None:
            raise RuntimeError("the retention unit is not open")
        return self._connection

    async def __aenter__(self) -> Self:
        self._connection = await self._engine.connect()
        self._transaction = await self._connection.begin()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        try:
            if self._transaction is not None:
                transaction, self._transaction = self._transaction, None
                await transaction.rollback()
        finally:
            if self._connection is not None:
                await self._connection.close()
            self._connection = None

    async def due(
        self, kind: str, before: datetime, limit: int, offset: int = 0
    ) -> Sequence[RetentionCandidate]:
        params = {"before": before, "limit": limit, "offset": offset}
        rows = await self._conn.execute(_DUE[kind], params)
        return [
            RetentionCandidate(id=r["id"], user_id=r["user_id"], sink_key=r["sink_key"])
            for r in rows.mappings()
        ]

    async def remove(self, kind: str, ids: Sequence[UUID]) -> int:
        result = await self._conn.execute(_REMOVE[kind], {"ids": list(ids)})
        return int(result.rowcount)

    async def mark_delete_failed(self, ids: Sequence[UUID], at: datetime) -> None:
        await self._conn.execute(_MARK_DELETE_FAILED, {"ids": list(ids), "at": at})

    async def commit(self) -> None:
        if self._transaction is None:
            raise RuntimeError("the retention unit is not open")
        await self._transaction.commit()
        self._transaction = None
