"""The snap moments in SQL: ``cotraining.app.ports.SnapMomentStore`` over one connection.

The moments drawn at Start (W12a, wp4-session-start-draw; SPEC AC-4.6, revision 0015) are
inserted in the Start command's transaction, so a session is never ``live`` without them and a
refused Start writes none. ``ct_api`` holds INSERT on ``snap_moments`` and nothing else there
(ARCHITECTURE 3: ``fire_at`` INSERT-only for ``ct_api``, SELECT for ``ct_jobs`` only;
``cotraining.adapters.db.grants``): the statement is a plain INSERT, with no ``RETURNING`` and no
``ON CONFLICT``, which would need SELECT. ``fire_at`` leaves its ``SecretInstant`` only at the
bind site below; no statement here reads a moment back.
"""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import DateTime, Integer, Uuid, bindparam, text
from sqlalchemy.ext.asyncio import AsyncConnection

from cotraining.app.ports import NewSnapMoment

_TS = DateTime(timezone=True)

_INSERT_MOMENT = text(
    "INSERT INTO snap_moments (id, planned_session_id, seq, fire_at, status, created_at) "
    "VALUES (:id, :planned_session_id, :seq, :fire_at, 'scheduled', :created_at)"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("planned_session_id", type_=Uuid()),
    bindparam("seq", type_=Integer()),
    bindparam("fire_at", type_=_TS),
    bindparam("created_at", type_=_TS),
)


class SqlSnapMomentStore:
    """Implements ``cotraining.app.ports.SnapMomentStore``: insert only."""

    def __init__(self, connection: AsyncConnection) -> None:
        self._connection = connection

    async def insert_moments(self, session_id: UUID, moments: Sequence[NewSnapMoment]) -> None:
        if not moments:
            return
        await self._connection.execute(
            _INSERT_MOMENT,
            [
                {
                    "id": moment.id,
                    "planned_session_id": session_id,
                    "seq": moment.seq,
                    "fire_at": moment.fire_at.reveal(),
                    "created_at": moment.created_at,
                }
                for moment in moments
            ],
        )
