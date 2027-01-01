"""The tick's retention steps (W10, AC-9.3; RETENTION.md, W10 decision 2).

Each beat, one transaction per step as ``ct_jobs``, each bounded by ``retention_batch``:

1. refresh tokens whose family can no longer be used (past ``family_expires_at``);
2. magic links ``retention_magic_link_grace_hours`` past their expiry;
3. invites never accepted, ``retention_invite_grace_days`` past their expiry;
4. outbox rows sent or given up ``retention_outbox_days`` ago (a row still due is never touched,
   so the drain never loses one);
5. export zips past ``expires_at``: the file goes from the ``ExportSink`` first, then the row is
   marked ``expired`` (it keeps the metadata). Without a sink the step is skipped, since the files
   could not be deleted. A file whose delete raises keeps its row ``ready`` for the next beat and
   is counted by its exception class; the other rows and media expiry still run (review of
   round 2, F-M2). The failed row's ``delete_attempted_at`` is set, so it sorts behind every
   untried row and failed rows rotate: files whose delete keeps failing cannot fill the batch
   for good (rework round 3, F-m9).

Before deleting, each step asks the ``LegalHold`` port about the rows and the users they belong
to, and keeps every row a hold names (W10 decision 4). A step pages past held rows, up to
``retention_max_pages`` pages of ``retention_batch``, until it has a batch of free rows, so held
rows at the front can no longer stop the rows behind them (rework round 2, F-m4). Then media
expiry runs through the ``AssetRetention`` port, which must skip held assets; the rule itself is
the pure ``cotraining.domain.media_asset`` machine (``asset_expired``): day 90 after capture
stays, day 91 goes, and viewing never deletes. Since W14a (``wp4-media-pipeline``) production
wires ``cotraining.adapters.db.snaps.SqlAssetRetention`` when a storage account is configured: it
expires ready snaps past ``media_retention_days`` after deleting their renditions, and keeps a snap
whose owner a hold names.

Pruning is bookkeeping, as the outbox drain's delivery columns are: it writes no domain event
(W10 decision 6). A second run finds nothing left to prune (AC-X3).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from cotraining.app.ports import (
    HOLD_USER,
    AssetRetention,
    Clock,
    ExportSink,
    LegalHold,
    RetentionCandidate,
    RetentionStore,
)
from cotraining.domain.media_asset import Expire, MediaAssetState, decide
from cotraining.domain.state_machine import Transitioned
from cotraining.settings import Settings

REFRESH = "refresh_token"
MAGIC_LINK = "magic_link"
INVITE = "invite"
OUTBOX = "outbox"
DATA_EXPORT = "data_export"
USER = HOLD_USER  # the port's kind (cotraining.app.ports), kept under its old name here

KINDS: tuple[str, ...] = (REFRESH, MAGIC_LINK, INVITE, OUTBOX, DATA_EXPORT)


def asset_expired(state: MediaAssetState, now: datetime, settings: Settings) -> bool:
    """Whether the pure media machine lets ``state`` expire at ``now`` (day 91 on, AC-9.3)."""
    decision = decide(state, Expire(at=now), settings, retry_limit=0)
    return isinstance(decision, Transitioned)


@dataclass(frozen=True, slots=True)
class RetentionCounts:
    """Rows one beat pruned per kind, rows a hold kept, media assets expired, and the exception
    class of each export file whose delete failed (never its message; review of round 2, F-M2)."""

    pruned: dict[str, int]
    held: int
    assets: int
    export_errors: tuple[str, ...] = ()


class RetentionTick:
    """The retention steps over a ``RetentionStore`` unit whose login is ``ct_jobs``."""

    def __init__(
        self,
        *,
        unit_factory: Callable[[], RetentionStore],
        clock: Clock,
        settings: Settings,
        legal_hold: LegalHold,
        exports: ExportSink | None = None,
        assets: AssetRetention | None = None,
    ) -> None:
        self._unit_factory = unit_factory
        self._clock = clock
        self._settings = settings
        self._hold = legal_hold
        self._exports = exports
        self._assets = assets

    def _cutoff(self, kind: str, now: datetime) -> datetime:
        s = self._settings
        if kind == MAGIC_LINK:
            return now - timedelta(hours=s.retention_magic_link_grace_hours)
        if kind == INVITE:
            return now - timedelta(days=s.retention_invite_grace_days)
        if kind == OUTBOX:
            return now - timedelta(days=s.retention_outbox_days)
        return now  # refresh tokens and exports: their own expiry instant

    async def _held(self, kind: str, rows: Sequence[RetentionCandidate]) -> frozenset[UUID]:
        """The ids among ``rows`` a hold names, by the row itself or by its user."""
        if not rows:
            return frozenset()
        by_row = await self._hold.held_subjects(kind, [r.id for r in rows])
        users = sorted({r.user_id for r in rows if r.user_id is not None})
        by_user = await self._hold.held_subjects(USER, users) if users else frozenset()
        return frozenset(r.id for r in rows if r.id in by_row or r.user_id in by_user)

    async def _delete_files(
        self, rows: Sequence[RetentionCandidate], errors: list[str]
    ) -> list[RetentionCandidate]:
        """Delete each export row's file; return the rows whose file went (or that had none). A
        failed key keeps its row ``ready`` for the next beat, is recorded by its exception's class
        only, and does not stop the rest (review of round 2, F-M2). The step marks the failed
        rows' ``delete_attempted_at``, so they move behind fresh rows (F-m9)."""
        if self._exports is None:
            return []
        gone: list[RetentionCandidate] = []
        for row in rows:  # the file first: a row left ready would then read as gone
            if row.sink_key is not None:
                try:
                    await self._exports.delete(row.sink_key)
                except Exception as exc:  # one failed file keeps its row; the others go on
                    errors.append(type(exc).__name__)
                    continue
            gone.append(row)
        return gone

    async def _step(self, kind: str, now: datetime, errors: list[str]) -> tuple[int, int]:
        batch = self._settings.retention_batch
        cutoff = self._cutoff(kind, now)
        async with self._unit_factory() as unit:
            free: list[RetentionCandidate] = []
            held_count = offset = 0
            for _ in range(self._settings.retention_max_pages):
                rows = await unit.due(kind, cutoff, batch, offset)
                held = await self._held(kind, rows)
                held_count += len(held)
                free.extend(r for r in rows if r.id not in held)
                offset += len(rows)
                if len(rows) < batch or len(free) >= batch:
                    break
            free = free[:batch]
            if kind == DATA_EXPORT and self._exports is not None:
                gone = await self._delete_files(free, errors)
                went = {r.id for r in gone}
                failed = [r.id for r in free if r.id not in went]
                if failed:
                    await unit.mark_delete_failed(failed, now)
                free = gone
            elif kind == DATA_EXPORT:
                free = []  # no sink: no delete was attempted, nothing is marked
            removed = await unit.remove(kind, [r.id for r in free]) if free else 0
            await unit.commit()
        return removed, held_count

    async def run_once(self) -> RetentionCounts:
        """Every step, then media expiry; return the counts."""
        now = self._clock.now()
        pruned: dict[str, int] = {}
        held = 0
        errors: list[str] = []
        for kind in KINDS:
            if kind == DATA_EXPORT and self._exports is None:
                continue  # no sink to delete the files from: a tick with one prunes them later
            removed, kept = await self._step(kind, now, errors)
            pruned[kind] = removed
            held += kept
        assets = 0 if self._assets is None else await self._assets.expire_due(now, self._hold)
        return RetentionCounts(pruned=pruned, held=held, assets=assets, export_errors=tuple(errors))
