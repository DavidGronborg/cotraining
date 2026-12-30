"""Nudges and call-outs in SQL: ``cotraining.app.ports.NudgeStore`` over one connection (W12a).

Every statement runs on the unit of work's connection, so a nudge record commits or rolls back with
its command's one event and its outbox row (AC-X2). Plain ``text()`` statements with bound
parameters; no ORM. Runs as ``ct_api`` (``cotraining.adapters.db.grants``, revision 0013), which
reads and inserts ``partner_nudges`` and nothing more. A second call-out of a session is answered
by ``ON CONFLICT DO NOTHING`` on ``ux_partner_nudges_call_out``, never by a unique violation, which
would abort the transaction.
"""

from __future__ import annotations

from datetime import date
from uuid import UUID

from sqlalchemy import Date, DateTime, Uuid, bindparam, text
from sqlalchemy.ext.asyncio import AsyncConnection

from cotraining.app.ports import NudgeRecord

_INSERT = text(
    "INSERT INTO partner_nudges "
    "(id, pact_id, sender_id, recipient_id, kind, session_id, local_day, created_at) "
    "VALUES (:id, :pact_id, :sender_id, :recipient_id, :kind, :session_id, :local_day, "
    ":created_at) ON CONFLICT (session_id) WHERE kind = 'call_out' DO NOTHING RETURNING id"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("pact_id", type_=Uuid()),
    bindparam("sender_id", type_=Uuid()),
    bindparam("recipient_id", type_=Uuid()),
    bindparam("session_id", type_=Uuid()),
    bindparam("local_day", type_=Date()),
    bindparam("created_at", type_=DateTime(timezone=True)),
)
_COUNT_SENT = text(
    "SELECT count(*) FROM partner_nudges WHERE kind = 'nudge' AND sender_id = :sender_id "
    "AND recipient_id = :recipient_id AND local_day = :local_day"
).bindparams(
    bindparam("sender_id", type_=Uuid()),
    bindparam("recipient_id", type_=Uuid()),
    bindparam("local_day", type_=Date()),
)
_CALLED_OUT = text(
    "SELECT EXISTS (SELECT 1 FROM partner_nudges WHERE kind = 'call_out' "
    "AND session_id = :session_id)"
).bindparams(bindparam("session_id", type_=Uuid()))


class SqlNudgeStore:
    """Implements ``cotraining.app.ports.NudgeStore`` on the unit of work's connection."""

    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def insert(self, record: NudgeRecord) -> bool:
        result = await self._connection.execute(
            _INSERT,
            {
                "id": record.id,
                "pact_id": record.pact_id,
                "sender_id": record.sender_id,
                "recipient_id": record.recipient_id,
                "kind": record.kind,
                "session_id": record.session_id,
                "local_day": record.local_day,
                "created_at": record.created_at,
            },
        )
        return result.scalar_one_or_none() is not None

    async def count_sent(self, sender_id: UUID, recipient_id: UUID, local_day: date) -> int:
        result = await self._connection.execute(
            _COUNT_SENT,
            {"sender_id": sender_id, "recipient_id": recipient_id, "local_day": local_day},
        )
        return int(result.scalar_one())

    async def called_out(self, session_id: UUID) -> bool:
        result = await self._connection.execute(_CALLED_OUT, {"session_id": session_id})
        return bool(result.scalar_one())
