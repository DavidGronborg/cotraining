"""``LocalFileExportSink`` (W10): files under one directory; a key never leaves it."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest

from cotraining.adapters.export_files import InvalidExportKey, LocalFileExportSink


async def test_put_get_delete_round_trip(tmp_path: Path) -> None:
    sink = LocalFileExportSink(tmp_path / "exports")
    key = str(uuid.uuid4())
    await sink.put(key, b"zip-synthetic")
    assert await sink.get(key) == b"zip-synthetic"
    assert (tmp_path / "exports" / f"{key}.zip").is_file()
    await sink.delete(key)
    assert await sink.get(key) is None
    await sink.delete(key)  # deleting twice is harmless


@pytest.mark.parametrize(
    "key",
    ["../outside", "..", "a/b", "a\\b", "", "not-an-id", str(uuid.UUID(int=0xABCDEF)).upper()],
)
async def test_a_key_that_is_not_an_export_id_is_refused(tmp_path: Path, key: str) -> None:
    sink = LocalFileExportSink(tmp_path / "exports")
    with pytest.raises(InvalidExportKey):
        await sink.put(key, b"x")
    with pytest.raises(InvalidExportKey):
        await sink.get(key)
    with pytest.raises(InvalidExportKey):
        await sink.delete(key)
    assert list(tmp_path.rglob("*")) == []
