"""The export service on the fakes (W10, AC-9.2): one event, the user's own export only; a
ready export of the window is answered again, and the zip is built off the event loop (rework
round 2, F-M4)."""

from __future__ import annotations

import dataclasses
import io
import threading
import zipfile
from datetime import datetime, timedelta

import pytest

from cotraining.app.export import service as service_module
from cotraining.app.export.builder import build_export
from cotraining.app.export.service import ExportService, ExportUnavailable
from cotraining.app.identity.model import NotFound
from cotraining.app.ports import ExportData
from cotraining.settings import DEFAULTS
from tests.app.erasure_support import ErasureWorld


async def test_a_request_stores_the_zip_records_it_and_writes_one_event() -> None:
    world = ErasureWorld()
    a = await world.user("a")
    before = len(world.events)

    record = await world.exports.request_export(a)

    assert world.event_types()[before:] == ["data_export_requested"]
    assert world.events[-1].payload == {"user_id": str(a), "export_id": str(record.id)}
    assert record.status == "ready"
    assert record.expires_at - record.created_at == timedelta(hours=world.settings.export_ttl_hours)
    data = await world.exports.read_export_file(a, record.id)
    assert len(data) == record.size_bytes
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert b"user-synthetic-a" in archive.read("profile.json")


async def test_another_user_gets_not_found_for_the_status_and_the_file() -> None:
    world = ErasureWorld()
    a, b = await world.user("a"), await world.user("b")
    record = await world.exports.request_export(a)
    with pytest.raises(NotFound):
        await world.exports.get_export(b, record.id)
    with pytest.raises(NotFound):
        await world.exports.read_export_file(b, record.id)


async def test_an_expired_export_reads_expired_and_its_file_is_gone() -> None:
    world = ErasureWorld()
    a = await world.user("a")
    record = await world.exports.request_export(a)
    world.clock.advance(timedelta(hours=world.settings.export_ttl_hours))
    assert (await world.exports.get_export(a, record.id)).status == "expired"
    with pytest.raises(NotFound):
        await world.exports.read_export_file(a, record.id)


async def test_a_failed_sink_write_records_nothing() -> None:
    world = ErasureWorld()
    a = await world.user("a")

    async def broken(key: str, data: bytes) -> None:
        raise OSError("synthetic sink failure")

    world.sink.put = broken  # type: ignore[method-assign]
    before = len(world.events)
    with pytest.raises(OSError, match="synthetic"):
        await world.exports.request_export(a)
    assert world.events[before:] == []
    assert world.export_store.tables.rows == {}


async def test_without_a_sink_the_service_is_unavailable() -> None:
    world = ErasureWorld()
    a = await world.user("a")
    service = ExportService(
        uow_factory=world.uow, clock=world.clock, ids=world.ids, settings=world.settings, sink=None
    )
    with pytest.raises(ExportUnavailable):
        await service.request_export(a)
    assert world.export_store.tables.rows == {}


# --- Rework round 2 (F-M4): reuse within the window, the zip built off the event loop ----------


async def test_a_second_request_in_the_window_answers_the_same_export() -> None:
    world = ErasureWorld()
    a = await world.user("a")
    first = await world.exports.request_export(a)
    puts = dict(world.sink.files)
    before = len(world.events)
    world.clock.advance(timedelta(minutes=world.settings.export_reuse_minutes - 1))

    again = await world.exports.request_export(a)

    assert again.id == first.id
    assert world.sink.files == puts  # no second file
    assert world.events[before:] == []  # no second event
    assert list(world.export_store.tables.rows) == [first.id]
    assert world.export_store.locked == [a, a]  # each request took the user's lock


async def test_after_the_window_a_new_export_is_built() -> None:
    world = ErasureWorld()
    a = await world.user("a")
    first = await world.exports.request_export(a)
    world.clock.advance(timedelta(minutes=world.settings.export_reuse_minutes + 1))
    later = await world.exports.request_export(a)
    assert later.id != first.id
    assert len(world.sink.files) == 2


async def test_an_expired_export_is_not_reused() -> None:
    settings = dataclasses.replace(DEFAULTS, export_ttl_hours=1, export_reuse_minutes=24 * 60)
    world = ErasureWorld(settings=settings)
    a = await world.user("a")
    first = await world.exports.request_export(a)
    world.clock.advance(timedelta(hours=settings.export_ttl_hours))
    later = await world.exports.request_export(a)
    assert later.id != first.id


async def test_with_a_zero_window_each_request_builds() -> None:
    world = ErasureWorld(settings=dataclasses.replace(DEFAULTS, export_reuse_minutes=0))
    a = await world.user("a")
    first = await world.exports.request_export(a)
    second = await world.exports.request_export(a)
    assert first.id != second.id


async def test_the_zip_is_built_off_the_event_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    world = ErasureWorld()
    a = await world.user("a")
    seen: list[int] = []
    real = build_export

    def recording(data: ExportData, now: datetime) -> bytes:
        seen.append(threading.get_ident())
        return real(data, now)

    monkeypatch.setattr(service_module, "build_export", recording)
    await world.exports.request_export(a)
    assert len(seen) == 1
    assert seen[0] != threading.get_ident()  # the loop runs on this thread


# --- Review of round 2 (F-m1): a failure after the sink write deletes the file again ----------


async def test_a_failure_after_the_sink_write_deletes_the_file() -> None:
    world = ErasureWorld()
    a = await world.user("a")

    async def broken(record: object) -> None:
        raise RuntimeError("synthetic insert failure")

    world.export_store.insert_export = broken  # type: ignore[method-assign]
    before = len(world.events)
    with pytest.raises(RuntimeError, match="synthetic"):
        await world.exports.request_export(a)
    assert world.events[before:] == []
    assert world.export_store.tables.rows == {}
    assert world.sink.files == {}  # the zip went with the rolled-back row


async def test_a_failed_cleanup_delete_still_raises_the_original_error() -> None:
    world = ErasureWorld()
    a = await world.user("a")

    async def broken(record: object) -> None:
        raise RuntimeError("synthetic insert failure")

    world.export_store.insert_export = broken  # type: ignore[method-assign]
    original = world.sink.delete

    async def delete(key: str) -> None:
        raise OSError("synthetic delete failure")

    world.sink.delete = delete  # type: ignore[method-assign]
    with pytest.raises(RuntimeError, match="synthetic insert"):
        await world.exports.request_export(a)
    world.sink.delete = original  # type: ignore[method-assign]
    assert len(world.sink.files) == 1  # the one case a file outlives its row (follow-up sweep)
