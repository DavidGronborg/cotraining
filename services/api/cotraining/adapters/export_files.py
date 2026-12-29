"""``LocalFileExportSink``: export zips as files in one local directory (W10, D6).

The directory comes from ``COTRAINING_EXPORT_DIR`` (``cotraining.adapters.db.config``). A key is
an export's id (a UUID, ``ExportService``): anything else, a path separator or ``..`` included,
is refused before the file system is touched, so a key can never leave the directory. The blob
adapter (the media job's 5-minute link, ARCHITECTURE 7) is the WP4 follow-up.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from uuid import UUID


class InvalidExportKey(ValueError):
    """The key is not an export id."""


class LocalFileExportSink:
    """``ExportSink`` over a directory; files are named ``<export id>.zip``."""

    def __init__(self, root: Path) -> None:
        self._root = root

    def _path(self, key: str) -> Path:
        try:
            parsed = UUID(key)
        except ValueError:
            raise InvalidExportKey("not an export id") from None
        if str(parsed) != key:
            raise InvalidExportKey("not an export id in canonical form")
        return self._root / f"{key}.zip"

    async def put(self, key: str, data: bytes) -> None:
        path = self._path(key)

        def write() -> None:
            self._root.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

        await asyncio.to_thread(write)

    async def get(self, key: str) -> bytes | None:
        path = self._path(key)

        def read() -> bytes | None:
            return path.read_bytes() if path.is_file() else None

        return await asyncio.to_thread(read)

    async def delete(self, key: str) -> None:
        path = self._path(key)
        await asyncio.to_thread(path.unlink, missing_ok=True)
