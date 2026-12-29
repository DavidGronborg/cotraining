"""The erasure and export services on the fakes (W10), sharing ``PactWorld``'s users and pacts.

Rework round 2 adds: ``settle`` (advance past ``erasure_settle_seconds``, so the tick takes a
request), ``FailingSink`` (a sink whose ``delete`` raises on chosen keys and records how many of
the user's export rows existed at each call, to prove files go before rows) and
``fail_leave_once`` (a pact leave that raises a non-conflict error once).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import timedelta

from cotraining.app.erasure.commands import ErasureService
from cotraining.app.erasure.tick import ErasureTick
from cotraining.app.export.service import ExportService
from tests.app.pact_support import PactWorld
from tests.fakes import (
    FakeUnitOfWork,
    InMemoryErasureStore,
    InMemoryExportSink,
    InMemoryExportStore,
    InMemoryOutboxStore,
    RecordingBlobEraser,
    StubLegalHold,
)


class FailingSink(InMemoryExportSink):
    """``InMemoryExportSink`` whose ``delete`` raises ``OSError`` on the keys in ``fail``; it
    records, at each call, how many export rows the store still holds."""

    def __init__(self) -> None:
        super().__init__()
        self.fail: set[str] = set()
        self.rows_at_delete: list[int] = []
        self.store: InMemoryExportStore | None = None

    async def delete(self, key: str) -> None:
        if self.store is not None:
            self.rows_at_delete.append(len(self.store.tables.rows))
        if key in self.fail:
            raise OSError("synthetic delete failure")
        await super().delete(key)


@dataclass
class ErasureWorld(PactWorld):
    """``PactWorld`` plus shared outbox, export and erasure stores and the W10 services."""

    outbox: InMemoryOutboxStore = field(default_factory=InMemoryOutboxStore)
    sink: FailingSink = field(default_factory=FailingSink)
    blobs: RecordingBlobEraser = field(default_factory=RecordingBlobEraser)
    hold: StubLegalHold = field(default_factory=StubLegalHold)

    def __post_init__(self) -> None:
        self.export_store = InMemoryExportStore(self.store)
        self.erasure_store = InMemoryErasureStore(
            self.store, self.outbox, self.export_store, self.pact_store
        )
        self.sink.store = self.export_store
        super().__post_init__()
        self.erasure = ErasureService(
            uow_factory=self.uow,
            clock=self.clock,
            ids=self.ids,
            settings=self.settings,
            pacts=self.pacts,
            blobs=self.blobs,
        )
        self.exports = ExportService(
            uow_factory=self.uow,
            clock=self.clock,
            ids=self.ids,
            settings=self.settings,
            sink=self.sink,
        )
        self.erasure_tick = ErasureTick(
            uow_factory=self.uow,
            clock=self.clock,
            ids=self.ids,
            settings=self.settings,
            legal_hold=self.hold,
            exports=self.sink,
        )

    def uow(self) -> FakeUnitOfWork:
        return FakeUnitOfWork(
            identity=self.store,
            log=self.events,
            pacts=self.pact_store,
            outbox=self.outbox,
            exports=self.export_store,
            erasure=self.erasure_store,
            trust=self.trust_store,  # the pact renewal reads blocks (round 4)
        )

    def settle(self) -> None:
        """Advance past the settle delay, so the next beat takes the requests made so far."""
        self.clock.advance(timedelta(seconds=self.settings.erasure_settle_seconds))

    def fail_leave_once(self) -> list[uuid.UUID]:
        """Make the next pact leave raise ``RuntimeError`` (not a pact refusal); return the list
        of users whose leave was attempted."""
        original = self.pacts.leave
        attempts: list[uuid.UUID] = []

        async def leave(user_id: uuid.UUID, pact_id: uuid.UUID) -> None:
            attempts.append(user_id)
            if len(attempts) == 1:
                raise RuntimeError("synthetic leave failure")
            await original(user_id, pact_id)

        self.pacts.leave = leave  # type: ignore[method-assign]
        return attempts
