"""The moment job's read of the drawn moments (W15b, wp4-moment-job): ``ct_jobs`` only.

``SqlMomentJobStore`` implements ``cotraining.app.ports.MomentJobStore`` over the jobs engine, one
short connection per call. ``ct_jobs`` holds SELECT on ``snap_moments`` (revision 0015), on
``planned_sessions`` and ``pact_weeks`` (revision 0005) and on ``notification_outbox.dedupe_key``
(``cotraining.adapters.db.grants``), so the read needs no grant and no migration. ``ct_api``
cannot run it: it has no SELECT on ``snap_moments`` (``fire_at`` is the one column no API role
reads), and this module is wired only by ``composition.build_moment_pass`` and
``build_moment_wake``, never into the API's unit of work.

A moment is due when it is ``scheduled``, its ``fire_at`` lies in the window and its ``snap_now``
outbox row does not exist: that row is the trigger's first-writer-wins marker (W15b decision 4),
so a moment fired by an earlier execution is not read again. The key is built from
``cotraining.app.outbox.dedupe_key``'s shape, ``<trigger>:<moment>:<owner>``. ``fire_at`` is
wrapped in a ``SecretInstant`` at the read site. ``any_due`` returns a boolean only and, unlike
``due_moments``, ignores a moment whose session has ended (RT36): the pass skips such a moment, so
the tick has no reason to ring for it.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import DateTime, bindparam, text
from sqlalchemy.ext.asyncio import AsyncEngine

from cotraining.app.ports import DueMoment
from cotraining.domain.push_copy import Trigger
from cotraining.domain.snap_moment import SecretInstant

_TS = DateTime(timezone=True)

_KEY_PREFIX = f"{Trigger.snap_now.value}:"

_FROM_DUE = (
    "FROM snap_moments m "
    "JOIN planned_sessions s ON s.id = m.planned_session_id "
    "JOIN pact_weeks w ON w.id = s.pact_week_id "
    "WHERE m.status = 'scheduled' AND m.fire_at >= :start AND m.fire_at < :end "
    "AND NOT EXISTS (SELECT 1 FROM notification_outbox o "
    "WHERE o.dedupe_key = :prefix || m.id::text || ':' || s.user_id::text)"
)

_DUE = text(
    "SELECT m.id, m.planned_session_id, m.fire_at, s.user_id, s.ended_at, w.pact_id "
    f"{_FROM_DUE} ORDER BY m.fire_at, m.id"
).bindparams(bindparam("start", type_=_TS), bindparam("end", type_=_TS))

_ANY = text(  # noqa: S608 - constant text
    f"SELECT EXISTS (SELECT 1 {_FROM_DUE} AND s.ended_at IS NULL)"
).bindparams(bindparam("start", type_=_TS), bindparam("end", type_=_TS))


class SqlMomentJobStore:
    """Implements ``cotraining.app.ports.MomentJobStore`` as ``ct_jobs``."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    def __repr__(self) -> str:
        return "SqlMomentJobStore()"

    async def due_moments(self, start: datetime, end: datetime) -> Sequence[DueMoment]:
        async with self._engine.connect() as conn:
            rows = (
                (await conn.execute(_DUE, {"start": start, "end": end, "prefix": _KEY_PREFIX}))
                .mappings()
                .all()
            )
        return [
            DueMoment(
                moment_id=row["id"],
                session_id=row["planned_session_id"],
                pact_id=row["pact_id"],
                owner_id=row["user_id"],
                session_ended_at=row["ended_at"],
                fire_at=SecretInstant(row["fire_at"]),
            )
            for row in rows
        ]

    async def any_due(self, start: datetime, end: datetime) -> bool:
        async with self._engine.connect() as conn:
            found = await conn.execute(_ANY, {"start": start, "end": end, "prefix": _KEY_PREFIX})
            return bool(found.scalar())
