"""The notification outbox in SQL (revision 0004, W5): the enqueue store and the drain unit.

``SqlOutboxStore`` runs on the unit of work's connection, as ``ct_api``: its ``INSERT ... ON
CONFLICT (dedupe_key) DO NOTHING`` commits or rolls back with the command's one event (W5
decisions 1 and 2), and a second message with the same key writes nothing; ``count_kind`` is the
copy rotation index (W12a), allowed to ``ct_api`` and ``ct_jobs``.

``SqlOutboxDrainUnit`` runs as ``ct_jobs`` on its own connection and transaction, one row per
unit: ``claim_next`` locks the oldest due row with ``FOR UPDATE SKIP LOCKED``, so two drains never
claim the same row (``claim`` locks one named row the same way, to record a failed pass), and the
marks update only the delivery columns. Those writes are delivery
bookkeeping, not domain state, so they write no ``domain_events`` row (W5 decision 5). Plain
``text()`` statements with bound parameters; no ORM.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from types import TracebackType
from typing import Self
from uuid import UUID

from sqlalchemy import DateTime, RowMapping, Uuid, bindparam, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, AsyncTransaction

from cotraining.app.ports import OutboxMessage, OutboxRecord

_TS = DateTime(timezone=True)

_INSERT = text(
    "INSERT INTO notification_outbox "
    "(id, user_id, kind, payload, send_after, created_at, dedupe_key) "
    "VALUES (:id, :user_id, :kind, :payload, :send_after, :created_at, :dedupe_key) "
    "ON CONFLICT (dedupe_key) DO NOTHING RETURNING id"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("user_id", type_=Uuid()),
    bindparam("payload", type_=JSONB()),
    bindparam("send_after", type_=_TS),
    bindparam("created_at", type_=_TS),
)

# The copy rotation index (W12a): ct_api and ct_jobs both read user_id and kind.
_COUNT_KIND = text(
    "SELECT count(*) FROM notification_outbox WHERE user_id = :user_id AND kind = :kind"
).bindparams(bindparam("user_id", type_=Uuid()))

# The columns ct_jobs may read (cotraining.adapters.db.grants): not dedupe_key, not created_at.
_DRAIN_COLUMNS = (
    "id, user_id, kind, payload, send_after, sent_at, attempts, last_error, given_up_at"
)
_CLAIM = text(
    f"SELECT {_DRAIN_COLUMNS} FROM notification_outbox "  # noqa: S608 - constant column list
    "WHERE sent_at IS NULL AND given_up_at IS NULL AND send_after <= :at "
    "ORDER BY send_after, id LIMIT 1 FOR UPDATE SKIP LOCKED"
).bindparams(bindparam("at", type_=_TS))
_CLAIM_ID = text(
    f"SELECT {_DRAIN_COLUMNS} FROM notification_outbox "  # noqa: S608 - constant column list
    "WHERE id = :id AND sent_at IS NULL AND given_up_at IS NULL FOR UPDATE SKIP LOCKED"
).bindparams(bindparam("id", type_=Uuid()))
_TOKENS = text(
    "SELECT expo_push_token FROM devices WHERE user_id = :user_id ORDER BY expo_push_token"
).bindparams(bindparam("user_id", type_=Uuid()))
_MARK_SENT = text(
    "UPDATE notification_outbox SET sent_at = :at, attempts = :attempts WHERE id = :id"
).bindparams(bindparam("id", type_=Uuid()), bindparam("at", type_=_TS))
_MARK_HELD = text(
    "UPDATE notification_outbox SET send_after = :send_after WHERE id = :id"
).bindparams(bindparam("id", type_=Uuid()), bindparam("send_after", type_=_TS))
_MARK_RETRY = text(
    "UPDATE notification_outbox SET attempts = :attempts, send_after = :send_after, "
    "last_error = :error WHERE id = :id"
).bindparams(bindparam("id", type_=Uuid()), bindparam("send_after", type_=_TS))
_MARK_GIVEN_UP = text(
    "UPDATE notification_outbox SET given_up_at = :at, attempts = :attempts, "
    "last_error = :error WHERE id = :id"
).bindparams(bindparam("id", type_=Uuid()), bindparam("at", type_=_TS))


def _record(row: RowMapping) -> OutboxRecord:
    payload: Mapping[str, str] = {str(k): str(v) for k, v in dict(row["payload"]).items()}
    return OutboxRecord(
        id=row["id"],
        user_id=row["user_id"],
        kind=row["kind"],
        payload=payload,
        send_after=row["send_after"],
        attempts=int(row["attempts"]),
        sent_at=row["sent_at"],
        last_error=row["last_error"],
        given_up_at=row["given_up_at"],
    )


class SqlOutboxStore:
    """Implements ``cotraining.app.ports.OutboxStore`` on the unit of work's connection."""

    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def insert(self, message: OutboxMessage) -> bool:
        result = await self._connection.execute(
            _INSERT,
            {
                "id": message.id,
                "user_id": message.user_id,
                "kind": message.kind,
                "payload": dict(message.payload),
                "send_after": message.send_after,
                "created_at": message.created_at,
                "dedupe_key": message.dedupe_key,
            },
        )
        return result.scalar_one_or_none() is not None

    async def count_kind(self, user_id: UUID, kind: str) -> int:
        result = await self._connection.execute(_COUNT_KIND, {"user_id": user_id, "kind": kind})
        return int(result.scalar_one())


class SqlOutboxDrainUnit:
    """Implements ``cotraining.app.ports.OutboxDrainUnit``: one connection, one transaction."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine
        self._connection: AsyncConnection | None = None
        self._transaction: AsyncTransaction | None = None

    @property
    def _conn(self) -> AsyncConnection:
        if self._connection is None:
            raise RuntimeError("the drain unit is not open")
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

    async def claim_next(self, at: datetime) -> OutboxRecord | None:
        row = (await self._conn.execute(_CLAIM, {"at": at})).mappings().first()
        return None if row is None else _record(row)

    async def claim(self, record_id: UUID) -> OutboxRecord | None:
        row = (await self._conn.execute(_CLAIM_ID, {"id": record_id})).mappings().first()
        return None if row is None else _record(row)

    async def push_tokens(self, user_id: UUID) -> Sequence[str]:
        rows = await self._conn.execute(_TOKENS, {"user_id": user_id})
        return [str(value) for value in rows.scalars()]

    async def mark_held(self, record_id: UUID, send_after: datetime) -> None:
        await self._conn.execute(_MARK_HELD, {"id": record_id, "send_after": send_after})

    async def mark_sent(self, record_id: UUID, at: datetime, attempts: int) -> None:
        await self._conn.execute(_MARK_SENT, {"id": record_id, "at": at, "attempts": attempts})

    async def mark_retry(
        self, record_id: UUID, attempts: int, send_after: datetime, error: str
    ) -> None:
        await self._conn.execute(
            _MARK_RETRY,
            {"id": record_id, "attempts": attempts, "send_after": send_after, "error": error},
        )

    async def mark_given_up(self, record_id: UUID, at: datetime, attempts: int, error: str) -> None:
        await self._conn.execute(
            _MARK_GIVEN_UP, {"id": record_id, "at": at, "attempts": attempts, "error": error}
        )

    async def commit(self) -> None:
        if self._transaction is None:
            raise RuntimeError("the drain unit is not open")
        transaction, self._transaction = self._transaction, None
        await transaction.commit()
