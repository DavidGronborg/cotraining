"""The SQLAlchemy unit of work: one connection, one explicit transaction, ``INSERT ... RETURNING``.

Runs as ``ct_api`` or ``ct_jobs``, which hold ``INSERT`` on the five content columns and
``SELECT (seq)`` on ``domain_events`` and nothing else there (``cotraining.adapters.db.grants``),
and, for the tick's erasure step, as ``ct_erasure`` (W10), which also updates ``actor_id`` and
``payload``. Projection writes go through ``identity``, ``pacts``, ``outbox`` (W5) and
``planning`` (W6) on the same connection,
so they share the transaction; so do the game projections through ``stats`` (W7), built with the
unit's ``Settings`` because the projection hook folds with them, reports, blocks and legal
holds through ``trust`` (W10), ``erasure`` and ``exports`` (W10), nudges and call-outs
through ``nudges`` (W12a), the pair chat's timeline items through ``chat`` (W12a), and
the moments drawn at Start through ``snap_moments`` (W12a), which only inserts, and the stored
snaps' upload intent and completion through ``snaps`` (W14a). ``notify`` queues the live
channel's ``pg_notify`` in the same transaction (W14e, wp4-live-channel).
"""

from __future__ import annotations

from datetime import datetime
from types import TracebackType
from typing import Self

from sqlalchemy import DateTime, Uuid, bindparam, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, AsyncTransaction

from cotraining.adapters.db.chat import SqlChatStore
from cotraining.adapters.db.erasure import SqlErasureStore
from cotraining.adapters.db.export import SqlExportStore
from cotraining.adapters.db.identity import SqlIdentityStore
from cotraining.adapters.db.nudges import SqlNudgeStore
from cotraining.adapters.db.outbox import SqlOutboxStore
from cotraining.adapters.db.pacts import SqlPactStore
from cotraining.adapters.db.planning import SqlPlanningStore
from cotraining.adapters.db.snap_moments import SqlSnapMomentStore
from cotraining.adapters.db.snaps import SqlSnapStore
from cotraining.adapters.db.stats import SqlStatsStore
from cotraining.adapters.db.trust import SqlTrustStore
from cotraining.app.events import NewEvent
from cotraining.settings import DEFAULTS, Settings

_INSERT_EVENT = text(
    "INSERT INTO domain_events (pact_id, actor_id, type, payload, occurred_at) "
    "VALUES (:pact_id, :actor_id, :type, :payload, :occurred_at) RETURNING seq"
).bindparams(
    bindparam("pact_id", type_=Uuid()),
    bindparam("actor_id", type_=Uuid()),
    bindparam("payload", type_=JSONB()),
    bindparam("occurred_at", type_=DateTime(timezone=True)),
)

_NOTIFY = text("SELECT pg_notify(:channel, :payload)")


class SqlUnitOfWork:
    """Implements ``cotraining.app.ports.UnitOfWork`` on an ``AsyncEngine``."""

    def __init__(self, engine: AsyncEngine, settings: Settings = DEFAULTS) -> None:
        self._engine = engine
        self._settings = settings
        self._connection: AsyncConnection | None = None
        self._transaction: AsyncTransaction | None = None

    @property
    def connection(self) -> AsyncConnection:
        """The open connection, for adapters that write projections in the same transaction."""
        if self._connection is None:
            raise RuntimeError("the unit of work is not open")
        return self._connection

    @property
    def identity(self) -> SqlIdentityStore:
        """The identity projection over this transaction's connection (W3 decision 1)."""
        return SqlIdentityStore(self.connection)

    @property
    def pacts(self) -> SqlPactStore:
        """The pact projection over this transaction's connection (W4 decision 2)."""
        return SqlPactStore(self.connection)

    @property
    def outbox(self) -> SqlOutboxStore:
        """The notification outbox over this transaction's connection (W5 decision 1)."""
        return SqlOutboxStore(self.connection)

    @property
    def planning(self) -> SqlPlanningStore:
        """The planning projection over this transaction's connection (W6)."""
        return SqlPlanningStore(self.connection)

    @property
    def stats(self) -> SqlStatsStore:
        """The game projections over this transaction's connection (W7)."""
        return SqlStatsStore(self.connection, self._settings)

    @property
    def trust(self) -> SqlTrustStore:
        """Reports, blocks and legal holds over this transaction's connection (W10)."""
        return SqlTrustStore(self.connection)

    @property
    def erasure(self) -> SqlErasureStore:
        """Account deletion over this transaction's connection (W10): the request as ``ct_api``,
        the completion step when the engine's login is ``ct_erasure``."""
        return SqlErasureStore(self.connection)

    @property
    def exports(self) -> SqlExportStore:
        """The data export's reads and rows over this transaction's connection (W10)."""
        return SqlExportStore(self.connection)

    @property
    def nudges(self) -> SqlNudgeStore:
        """Nudges and call-outs over this transaction's connection (W12a)."""
        return SqlNudgeStore(self.connection)

    @property
    def chat(self) -> SqlChatStore:
        """The pair chat's timeline items over this transaction's connection (W12a)."""
        return SqlChatStore(self.connection)

    @property
    def snap_moments(self) -> SqlSnapMomentStore:
        """The moments drawn at Start over this transaction's connection (W12a), insert only."""
        return SqlSnapMomentStore(self.connection)

    @property
    def snaps(self) -> SqlSnapStore:
        """The stored snaps over this transaction's connection (W14a), as ``ct_api``."""
        return SqlSnapStore(self.connection)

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
            await self.rollback()
        finally:
            if self._connection is not None:
                await self._connection.close()
            self._connection = None

    async def append(self, event: NewEvent, occurred_at: datetime) -> int:
        result = await self.connection.execute(
            _INSERT_EVENT,
            {
                "pact_id": event.pact_id,
                "actor_id": event.actor_id,
                "type": event.type,
                "payload": dict(event.payload),
                "occurred_at": occurred_at,
            },
        )
        return int(result.scalar_one())

    async def notify(self, channel: str, payload: str) -> None:
        """``pg_notify`` on this transaction's connection: delivered on commit only (W14e).

        ``pg_notify`` needs no grant: ``ct_api`` and ``ct_jobs`` both call it, and no revision
        revokes it (``tests/db/test_live_notify.py``)."""
        await self.connection.execute(_NOTIFY, {"channel": channel, "payload": payload})

    async def commit(self) -> None:
        if self._transaction is None:
            raise RuntimeError("the unit of work is not open")
        await self._transaction.commit()
        self._transaction = None

    async def rollback(self) -> None:
        """Roll back an open transaction; a no-op once committed or rolled back."""
        if self._transaction is not None:
            transaction, self._transaction = self._transaction, None
            await transaction.rollback()
