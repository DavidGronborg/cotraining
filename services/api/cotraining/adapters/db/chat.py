"""The pair chat in SQL: ``cotraining.app.ports.ChatStore`` over one connection (W12a).

Every statement runs on the unit of work's connection, so an item a command writes commits or
rolls back with its one event (AC-X2). Plain ``text()`` statements with bound parameters; no ORM.
Runs as ``ct_api`` (``cotraining.adapters.db.grants``, revision 0014): it reads and inserts
``timeline_items`` and never updates or deletes it. ``seq`` is the database's identity value, so
the order is the server's (AC-4.14). A repeated reaction is answered by ``ON CONFLICT DO
NOTHING``, never by a unique violation, which would abort the transaction.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import BigInteger, DateTime, Integer, RowMapping, Uuid, bindparam, text
from sqlalchemy.ext.asyncio import AsyncConnection

from cotraining.app.ports import ChatItemRecord

_TS = DateTime(timezone=True)

_COLUMNS = "id, seq, pact_id, actor_id, kind, ref_id, body, reaction, created_at"

_INSERT_MESSAGE = text(
    "INSERT INTO timeline_items (id, pact_id, actor_id, kind, body, created_at) "  # noqa: S608 - constant column list
    "VALUES (:id, :pact_id, :actor_id, 'message', :body, :created_at) "
    f"RETURNING {_COLUMNS}"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("pact_id", type_=Uuid()),
    bindparam("actor_id", type_=Uuid()),
    bindparam("created_at", type_=_TS),
)
_INSERT_REACTION = text(
    "INSERT INTO timeline_items (id, pact_id, actor_id, kind, ref_id, reaction, created_at) "  # noqa: S608 - constant column list
    "VALUES (:id, :pact_id, :actor_id, 'reaction', :ref_id, :reaction, :created_at) "
    "ON CONFLICT (ref_id, actor_id, reaction) WHERE kind = 'reaction' DO NOTHING "
    f"RETURNING {_COLUMNS}"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("pact_id", type_=Uuid()),
    bindparam("actor_id", type_=Uuid()),
    bindparam("ref_id", type_=Uuid()),
    bindparam("created_at", type_=_TS),
)
_FIND_REACTION = text(
    f"SELECT {_COLUMNS} FROM timeline_items WHERE kind = 'reaction' AND ref_id = :ref_id "  # noqa: S608 - constant column list
    "AND actor_id = :actor_id AND reaction = :reaction"
).bindparams(bindparam("ref_id", type_=Uuid()), bindparam("actor_id", type_=Uuid()))
_GET = text(f"SELECT {_COLUMNS} FROM timeline_items WHERE id = :id").bindparams(  # noqa: S608 - constant column list
    bindparam("id", type_=Uuid())
)
# The newest ``limit`` below the bound (no bound: of all), read newest first and turned around.
_PAGE_BEFORE = text(
    f"SELECT {_COLUMNS} FROM timeline_items WHERE pact_id = :pact_id "  # noqa: S608 - constant column list
    "AND (CAST(:before AS bigint) IS NULL OR seq < :before) ORDER BY seq DESC LIMIT :limit"
).bindparams(
    bindparam("pact_id", type_=Uuid()),
    bindparam("before", type_=BigInteger()),
    bindparam("limit", type_=Integer()),
)
# The polling form: the first ``limit`` after the bound, oldest first.
_PAGE_AFTER = text(
    f"SELECT {_COLUMNS} FROM timeline_items WHERE pact_id = :pact_id "  # noqa: S608 - constant column list
    "AND seq > :after ORDER BY seq ASC LIMIT :limit"
).bindparams(
    bindparam("pact_id", type_=Uuid()),
    bindparam("after", type_=BigInteger()),
    bindparam("limit", type_=Integer()),
)


def _item(row: RowMapping) -> ChatItemRecord:
    return ChatItemRecord(
        id=row["id"],
        seq=int(row["seq"]),
        pact_id=row["pact_id"],
        actor_id=row["actor_id"],
        kind=row["kind"],
        ref_id=row["ref_id"],
        body=row["body"],
        reaction=row["reaction"],
        created_at=row["created_at"],
    )


class SqlChatStore:
    """Implements ``cotraining.app.ports.ChatStore`` on the unit of work's connection."""

    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def insert_message(
        self, item_id: UUID, pact_id: UUID, actor_id: UUID, body: str, at: datetime
    ) -> ChatItemRecord:
        params = {
            "id": item_id,
            "pact_id": pact_id,
            "actor_id": actor_id,
            "body": body,
            "created_at": at,
        }
        row = (await self._connection.execute(_INSERT_MESSAGE, params)).mappings().one()
        return _item(row)

    async def insert_reaction(
        self, item_id: UUID, pact_id: UUID, actor_id: UUID, ref_id: UUID, code: str, at: datetime
    ) -> ChatItemRecord | None:
        params = {
            "id": item_id,
            "pact_id": pact_id,
            "actor_id": actor_id,
            "ref_id": ref_id,
            "reaction": code,
            "created_at": at,
        }
        row = (await self._connection.execute(_INSERT_REACTION, params)).mappings().first()
        return None if row is None else _item(row)

    async def find_reaction(self, ref_id: UUID, actor_id: UUID, code: str) -> ChatItemRecord | None:
        params = {"ref_id": ref_id, "actor_id": actor_id, "reaction": code}
        row = (await self._connection.execute(_FIND_REACTION, params)).mappings().first()
        return None if row is None else _item(row)

    async def get(self, item_id: UUID) -> ChatItemRecord | None:
        row = (await self._connection.execute(_GET, {"id": item_id})).mappings().first()
        return None if row is None else _item(row)

    async def page(
        self, pact_id: UUID, *, before_seq: int | None, after_seq: int | None, limit: int
    ) -> Sequence[ChatItemRecord]:
        if after_seq is not None:
            params: dict[str, object] = {"pact_id": pact_id, "after": after_seq, "limit": limit}
            rows = (await self._connection.execute(_PAGE_AFTER, params)).mappings().all()
            return [_item(row) for row in rows]
        params = {"pact_id": pact_id, "before": before_seq, "limit": limit}
        rows = (await self._connection.execute(_PAGE_BEFORE, params)).mappings().all()
        return [_item(row) for row in reversed(rows)]
