"""Request and read a data export (W10, AC-9.2).

``request_export`` is one ``run_command`` as ``ct_api`` with one event ``data_export_requested``:
it locks the user row, so one user's requests run one at a time; returns the user's ready export
made within ``export_reuse_minutes`` and not yet expired, with no event and no file, if there is
one (rework round 2, F-M4: at most one file per user per window); otherwise it reads the user's
rows (events through ``ct_export_events``), builds the zip on a worker thread, off the event loop,
writes it to the ``ExportSink`` under the export's id and records a ``data_exports`` row readable
until ``export_ttl_hours`` have passed. If the sink write fails, nothing is recorded; if anything
fails after it (the row, the event or the commit), the file is deleted again, best effort (review
of round 2, F-m1): only when that delete fails too does a file remain that no row names, which the
blob-sink sweep follow-up closes. ``get_export`` and
``read_export_file`` answer only the export's own user, and ``NotFound`` for anyone else's id, an
unknown id or, for the file, an expired export. Without a configured sink the service raises
``ExportUnavailable`` (503): before the WP4 gate the sink is a local directory or nothing (D6).
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Callable
from datetime import timedelta
from enum import StrEnum
from uuid import UUID

from cotraining.app.events import NewEvent, run_command
from cotraining.app.export.builder import build_export
from cotraining.app.identity.model import NotFound
from cotraining.app.ports import Clock, ExportRecord, ExportSink, IdSource, UnitOfWork
from cotraining.settings import Settings

DATA_EXPORT_REQUESTED = "data_export_requested"


class ExportStatus(StrEnum):
    READY = "ready"
    EXPIRED = "expired"


class ExportUnavailable(RuntimeError):
    """No export sink is configured: the route answers 503."""


class _Reused(Exception):
    """A ready export of the window exists: roll back, write nothing, answer it."""

    def __init__(self, record: ExportRecord) -> None:
        super().__init__("a ready export is reused")
        self.record = record


class ExportService:
    """``POST /v1/me/export`` and the read routes over the ports."""

    def __init__(
        self,
        *,
        uow_factory: Callable[[], UnitOfWork],
        clock: Clock,
        ids: IdSource,
        settings: Settings,
        sink: ExportSink | None,
    ) -> None:
        self._uow_factory = uow_factory
        self._clock = clock
        self._ids = ids
        self._settings = settings
        self._sink = sink

    def _require_sink(self) -> ExportSink:
        if self._sink is None:
            raise ExportUnavailable
        return self._sink

    async def request_export(self, user_id: UUID) -> ExportRecord:
        """Build, store and record the user's export, or answer the window's ready one; return
        its row."""
        sink = self._require_sink()
        export_id = self._ids.new_id()
        written: list[str] = []

        async def handler(uow: UnitOfWork) -> tuple[ExportRecord, NewEvent]:
            now = self._clock.now()
            store = uow.exports
            await store.lock_user(user_id)
            window = self._settings.export_reuse_minutes
            if window > 0:
                since = now - timedelta(minutes=window)
                ready = await store.ready_export(user_id, since, now)
                if ready is not None:
                    raise _Reused(ready)
            data = await store.export_data(user_id)
            if data is None:
                raise NotFound
            blob = await asyncio.to_thread(build_export, data, now)
            key = str(export_id)
            await sink.put(key, blob)
            written.append(key)
            record = ExportRecord(
                id=export_id,
                user_id=user_id,
                status=ExportStatus.READY.value,
                created_at=now,
                expires_at=now + timedelta(hours=self._settings.export_ttl_hours),
                size_bytes=len(blob),
                sink_key=key,
            )
            await uow.exports.insert_export(record)
            event = NewEvent(
                type=DATA_EXPORT_REQUESTED,
                pact_id=None,
                actor_id=user_id,
                payload={"user_id": str(user_id), "export_id": key},
            )
            return record, event

        try:
            record, _ = await run_command(self._uow_factory, self._clock, handler)
        except _Reused as reused:
            return reused.record
        except BaseException:
            # Rolled back after the file was written: delete it, so no zip outlives its row
            # (F-m1). Best effort: the original error is the one that matters.
            for key in written:
                with contextlib.suppress(Exception):
                    await sink.delete(key)
            raise
        return record

    async def get_export(self, user_id: UUID, export_id: UUID) -> ExportRecord:
        """The user's own export row; ``NotFound`` for another user's or an unknown id."""
        async with self._uow_factory() as uow:
            record = await uow.exports.get_export(export_id)
        if record is None or record.user_id != user_id:
            raise NotFound
        if record.status == ExportStatus.READY.value and self._clock.now() >= record.expires_at:
            # Past its time but not yet pruned: it reads as expired, as retention will make it.
            return ExportRecord(
                id=record.id,
                user_id=record.user_id,
                status=ExportStatus.EXPIRED.value,
                created_at=record.created_at,
                expires_at=record.expires_at,
                size_bytes=record.size_bytes,
                sink_key=record.sink_key,
            )
        return record

    async def read_export_file(self, user_id: UUID, export_id: UUID) -> bytes:
        """The zip of the user's own unexpired export; ``NotFound`` otherwise."""
        sink = self._require_sink()
        record = await self.get_export(user_id, export_id)
        if record.status != ExportStatus.READY.value:
            raise NotFound
        data = await sink.get(record.sink_key)
        if data is None:
            raise NotFound
        return data
