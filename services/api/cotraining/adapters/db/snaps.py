"""The stored snaps in SQL (W14a, wp4-media-pipeline; revision 0016).

- ``SqlSnapStore`` implements ``cotraining.app.ports.SnapStore`` on the unit of work's connection,
  as ``ct_api``: the upload intent inserts a ``pending_upload`` row, ``complete`` marks it
  ``uploaded`` or ``rejected``, each conditional on ``pending_upload``.
- ``SqlMediaClaims`` implements ``MediaClaims`` for the media job, as ``ct_jobs``, one short
  transaction per call: the claim is one ``UPDATE ... WHERE id IN (SELECT ... FOR UPDATE SKIP
  LOCKED) RETURNING``, so two executions never take the same row (TECH-SPEC ADR-03), and a
  ``processing`` row whose claim is older than the lease is taken again. An ``uploaded`` row that
  a run released for a retry keeps its ``claimed_at`` and waits ``media_retry_backoff_seconds``
  before it is claimed again (rework round 2, F-M1). ``finish_ready`` refuses a snap whose
  owner's account deletion is requested (``users.erasure_requested_at``, which revision 0016
  lets ``ct_jobs`` read), so no rendition of such a user turns ``ready`` (F-C1).
- ``SqlAssetRetention`` implements ``AssetRetention`` for the tick, as ``ct_jobs``: ``ready`` snaps
  whose ``ready_at`` is at or before ``retention_cutoff`` are expired after their renditions are
  deleted from ``proofs`` (AC-9.3); a snap a legal hold names, by the snap or by its owner, is
  kept. Expiry is bookkeeping and writes no event (W10 decision 6).

Plain ``text()`` statements; no statement returns a URL, and no log line names a blob.
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import ARRAY, DateTime, Integer, RowMapping, TextClause, Uuid, bindparam, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from cotraining.app.ports import (
    HOLD_SNAP,
    HOLD_USER,
    PROOFS,
    BlobStore,
    LegalHold,
    SnapRecord,
)
from cotraining.domain.snaps import retention_cutoff
from cotraining.settings import DEFAULTS, Settings

_TS = DateTime(timezone=True)
_COLUMNS = (
    "id, user_id, planned_session_id, side, status, content_type, created_at, upload_expires_at, "
    "byte_size, upload_blob, display_blob, thumb_blob, attempts, failure_code, uploaded_at, "
    "ready_at, expired_at"
)

_INSERT = text(
    "INSERT INTO snaps (id, user_id, planned_session_id, side, status, content_type, "
    "upload_blob, created_at, upload_expires_at) VALUES (:id, :user_id, :planned_session_id, "
    ":side, :status, :content_type, :upload_blob, :created_at, :upload_expires_at)"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("user_id", type_=Uuid()),
    bindparam("planned_session_id", type_=Uuid()),
    bindparam("created_at", type_=_TS),
    bindparam("upload_expires_at", type_=_TS),
)
_GET = text(f"SELECT {_COLUMNS} FROM snaps WHERE id = :id").bindparams(  # noqa: S608 - constant
    bindparam("id", type_=Uuid())
)
_LOCK = text(f"SELECT {_COLUMNS} FROM snaps WHERE id = :id FOR UPDATE").bindparams(  # noqa: S608
    bindparam("id", type_=Uuid())
)
# The SQL form of ``cotraining.domain.snaps.counts_toward_cap``.
_COUNT_OPEN = text(
    "SELECT count(*) FROM snaps WHERE planned_session_id = :session_id AND side = :side "
    "AND status <> 'rejected' AND NOT (status = 'pending_upload' AND upload_expires_at <= :now)"
).bindparams(bindparam("session_id", type_=Uuid()), bindparam("now", type_=_TS))
_MARK_UPLOADED = text(
    "UPDATE snaps SET status = 'uploaded', byte_size = :byte_size, uploaded_at = :at "
    "WHERE id = :id AND status = 'pending_upload' AND upload_expires_at > :at RETURNING id"
).bindparams(
    bindparam("id", type_=Uuid()), bindparam("byte_size", type_=Integer()), bindparam("at", _TS)
)
_MARK_REJECTED = text(
    "UPDATE snaps SET status = 'rejected', failure_code = :code, upload_blob = NULL "
    "WHERE id = :id AND status = 'pending_upload' RETURNING id"
).bindparams(bindparam("id", type_=Uuid()))

_CLAIM = text(
    "UPDATE snaps SET status = 'processing', attempts = attempts + 1, claimed_at = :now "  # noqa: S608 - constant column list
    "WHERE id IN (SELECT id FROM snaps WHERE (status = 'uploaded' "
    "AND (claimed_at IS NULL OR claimed_at <= :retry_at)) "
    "OR (status = 'processing' AND claimed_at < :stale) "
    "ORDER BY uploaded_at, id LIMIT :limit FOR UPDATE SKIP LOCKED) "
    f"RETURNING {_COLUMNS}"
).bindparams(
    bindparam("now", type_=_TS),
    bindparam("retry_at", type_=_TS),
    bindparam("stale", type_=_TS),
    bindparam("limit", Integer()),
)
_ERASURE_REQUESTED = text(
    "SELECT erasure_requested_at IS NOT NULL FROM users WHERE id = :id"
).bindparams(bindparam("id", type_=Uuid()))
_FINISH_READY = text(
    "UPDATE snaps SET status = 'ready', display_blob = :display, thumb_blob = :thumb, "
    "upload_blob = NULL, failure_code = NULL, ready_at = :at "
    "WHERE id = :id AND status = 'processing' AND NOT EXISTS (SELECT 1 FROM users u "
    "WHERE u.id = snaps.user_id AND u.erasure_requested_at IS NOT NULL) RETURNING id"
).bindparams(bindparam("id", type_=Uuid()), bindparam("at", type_=_TS))
_RELEASE_RETRY = text(
    "UPDATE snaps SET status = 'uploaded', failure_code = :code "
    "WHERE id = :id AND status = 'processing' RETURNING id"
).bindparams(bindparam("id", type_=Uuid()))
_MARK_FAILED = text(
    "UPDATE snaps SET status = 'failed', failure_code = :code, upload_blob = NULL "
    "WHERE id = :id AND status = 'processing' RETURNING id"
).bindparams(bindparam("id", type_=Uuid()))

_DUE = text(
    "SELECT id, user_id, display_blob, thumb_blob FROM snaps "
    "WHERE status = 'ready' AND ready_at <= :cutoff ORDER BY ready_at, id "
    "LIMIT :limit OFFSET :offset"
).bindparams(
    bindparam("cutoff", type_=_TS), bindparam("limit", Integer()), bindparam("offset", Integer())
)
_EXPIRE = text(
    "UPDATE snaps SET status = 'expired', expired_at = :now, display_blob = NULL, "
    "thumb_blob = NULL WHERE id = ANY(:ids) AND status = 'ready'"
).bindparams(bindparam("ids", type_=ARRAY(Uuid())), bindparam("now", type_=_TS))


def _record(row: RowMapping) -> SnapRecord:
    return SnapRecord(
        id=row["id"],
        user_id=row["user_id"],
        planned_session_id=row["planned_session_id"],
        side=row["side"],
        status=row["status"],
        content_type=row["content_type"],
        created_at=row["created_at"],
        upload_expires_at=row["upload_expires_at"],
        byte_size=row["byte_size"],
        upload_blob=row["upload_blob"],
        display_blob=row["display_blob"],
        thumb_blob=row["thumb_blob"],
        attempts=row["attempts"],
        failure_code=row["failure_code"],
        uploaded_at=row["uploaded_at"],
        ready_at=row["ready_at"],
        expired_at=row["expired_at"],
    )


class SqlSnapStore:
    """Implements ``cotraining.app.ports.SnapStore`` on one connection, as ``ct_api``."""

    def __init__(self, connection: AsyncConnection) -> None:
        self._conn = connection

    async def insert(self, snap: SnapRecord) -> None:
        await self._conn.execute(
            _INSERT,
            {
                "id": snap.id,
                "user_id": snap.user_id,
                "planned_session_id": snap.planned_session_id,
                "side": snap.side,
                "status": snap.status,
                "content_type": snap.content_type,
                "upload_blob": snap.upload_blob,
                "created_at": snap.created_at,
                "upload_expires_at": snap.upload_expires_at,
            },
        )

    async def get(self, snap_id: UUID) -> SnapRecord | None:
        row = (await self._conn.execute(_GET, {"id": snap_id})).mappings().first()
        return None if row is None else _record(row)

    async def lock(self, snap_id: UUID) -> SnapRecord | None:
        row = (await self._conn.execute(_LOCK, {"id": snap_id})).mappings().first()
        return None if row is None else _record(row)

    async def count_open(self, session_id: UUID, side: str, now: datetime) -> int:
        result = await self._conn.execute(
            _COUNT_OPEN, {"session_id": session_id, "side": side, "now": now}
        )
        return int(result.scalar_one())

    async def mark_uploaded(self, snap_id: UUID, byte_size: int, at: datetime) -> bool:
        result = await self._conn.execute(
            _MARK_UPLOADED, {"id": snap_id, "byte_size": byte_size, "at": at}
        )
        return result.first() is not None

    async def mark_rejected(self, snap_id: UUID, code: str) -> bool:
        result = await self._conn.execute(_MARK_REJECTED, {"id": snap_id, "code": code})
        return result.first() is not None


class SqlMediaClaims:
    """Implements ``cotraining.app.ports.MediaClaims`` over an engine whose login is
    ``ct_jobs``; every call is its own short transaction."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def claim(
        self, now: datetime, lease_seconds: int, limit: int, backoff_seconds: int = 0
    ) -> Sequence[SnapRecord]:
        stale = now - timedelta(seconds=lease_seconds)
        retry_at = now - timedelta(seconds=backoff_seconds)
        params = {"now": now, "retry_at": retry_at, "stale": stale, "limit": limit}
        async with self._engine.begin() as conn:
            rows = (await conn.execute(_CLAIM, params)).mappings()
            claimed = [_record(row) for row in rows]
        return sorted(claimed, key=lambda s: (s.uploaded_at or s.created_at, s.id))

    async def _one(self, statement: TextClause, params: dict[str, object]) -> bool:
        async with self._engine.begin() as conn:
            result = await conn.execute(statement, params)
            return result.first() is not None

    async def erasure_requested(self, user_id: UUID) -> bool:
        async with self._engine.connect() as conn:
            found = (await conn.execute(_ERASURE_REQUESTED, {"id": user_id})).scalar_one_or_none()
        return bool(found)

    async def finish_ready(self, snap_id: UUID, display: str, thumb: str, at: datetime) -> bool:
        return await self._one(
            _FINISH_READY, {"id": snap_id, "display": display, "thumb": thumb, "at": at}
        )

    async def release_retry(self, snap_id: UUID, code: str) -> bool:
        return await self._one(_RELEASE_RETRY, {"id": snap_id, "code": code})

    async def mark_failed(self, snap_id: UUID, code: str) -> bool:
        return await self._one(_MARK_FAILED, {"id": snap_id, "code": code})


class SqlAssetRetention:
    """Implements ``cotraining.app.ports.AssetRetention`` for ``snaps`` (AC-9.3), as ``ct_jobs``.

    Pages past held snaps as the other retention steps do (``retention_batch`` rows a page, at
    most ``retention_max_pages`` pages). A rendition whose delete raises keeps its snap ``ready``
    for the next beat; ``errors`` names the exception classes of the last run."""

    def __init__(
        self, engine: AsyncEngine, blobs: BlobStore, settings: Settings = DEFAULTS
    ) -> None:
        self._engine = engine
        self._blobs = blobs
        self._settings = settings
        self.errors: list[str] = []

    async def _due(self, cutoff: datetime, held: LegalHold) -> list[RowMapping]:
        batch = self._settings.retention_batch
        free: list[RowMapping] = []
        for page in range(self._settings.retention_max_pages):
            async with self._engine.connect() as conn:
                rows = list(
                    (
                        await conn.execute(
                            _DUE, {"cutoff": cutoff, "limit": batch, "offset": page * batch}
                        )
                    ).mappings()
                )
            if not rows:
                break
            ids = [row["id"] for row in rows]
            owners = sorted({row["user_id"] for row in rows})
            by_snap = await held.held_subjects(HOLD_SNAP, ids)
            by_owner = await held.held_subjects(HOLD_USER, owners)
            free.extend(r for r in rows if r["id"] not in by_snap and r["user_id"] not in by_owner)
            if len(free) >= batch or len(rows) < batch:
                break
        return free[:batch]

    def _delete_renditions(self, names: Sequence[str]) -> None:
        for name in names:
            self._blobs.delete(PROOFS, name)

    async def expire_due(self, now: datetime, held: LegalHold) -> int:
        self.errors = []
        gone: list[UUID] = []
        for row in await self._due(retention_cutoff(now, self._settings), held):
            names = [n for n in (row["display_blob"], row["thumb_blob"]) if n is not None]
            try:
                await asyncio.to_thread(self._delete_renditions, names)
            except Exception as exc:  # the snap stays ready; the next beat tries again
                self.errors.append(type(exc).__name__)
                continue
            gone.append(row["id"])
        if not gone:
            return 0
        async with self._engine.begin() as conn:
            result = await conn.execute(_EXPIRE, {"ids": gone, "now": now})
        return int(result.rowcount)
