"""The tick's retention steps on the fakes (W10, AC-9.3; W10 decision 4).

Due rows go; rows not yet due stay; every row a legal hold names, by itself or by its user,
stays; an export's file goes from the sink with its row; media expire on day 91, never day 90,
and a held asset stays. A second beat prunes nothing (AC-X3). Held rows ahead of a free one no
longer stop it: the step pages past them (rework round 2, F-m4). One export file whose delete
raises keeps only its row, and the other rows and media expiry still run (review of round 2,
F-M2).
"""

from __future__ import annotations

import dataclasses
import uuid
from datetime import UTC, datetime, timedelta

from cotraining.app.ports import RetentionCandidate
from cotraining.app.retention.tick import (
    DATA_EXPORT,
    INVITE,
    MAGIC_LINK,
    OUTBOX,
    REFRESH,
    RetentionTick,
    asset_expired,
)
from cotraining.domain.media_asset import MediaAssetState, MediaStatus
from cotraining.settings import DEFAULTS, Settings
from tests.fakes import (
    FakeAssetRetention,
    FixedClock,
    InMemoryExportSink,
    InMemoryRetentionUnit,
    RetentionRow,
    StubLegalHold,
)

NOW = datetime(2026, 12, 28, 3, 0, tzinfo=UTC)
FREE_USER = uuid.UUID(int=1)
HELD_USER = uuid.UUID(int=2)


def _id(n: int) -> uuid.UUID:
    return uuid.UUID(int=1000 + n)


def _row(
    n: int, user: uuid.UUID | None, at: datetime | None, key: str | None = None
) -> RetentionRow:
    return RetentionRow(RetentionCandidate(id=_id(n), user_id=user, sink_key=key), at)


def _world() -> tuple[dict[str, list[RetentionRow]], InMemoryExportSink, StubLegalHold]:
    s = DEFAULTS
    second = timedelta(seconds=1)
    link_cut = NOW - timedelta(hours=s.retention_magic_link_grace_hours)
    invite_cut = NOW - timedelta(days=s.retention_invite_grace_days)
    outbox_cut = NOW - timedelta(days=s.retention_outbox_days)
    rows = {
        REFRESH: [_row(1, FREE_USER, NOW - second), _row(2, FREE_USER, NOW + second)],
        MAGIC_LINK: [_row(3, None, link_cut - second), _row(4, None, link_cut + second)],
        INVITE: [_row(5, FREE_USER, invite_cut - second), _row(6, HELD_USER, invite_cut - second)],
        OUTBOX: [
            _row(7, FREE_USER, outbox_cut - second),
            _row(8, HELD_USER, outbox_cut - second),
            _row(9, FREE_USER, None),  # still due: the drain owns it
        ],
        DATA_EXPORT: [_row(10, FREE_USER, NOW - second, key="export-a")],
    }
    sink = InMemoryExportSink()
    sink.files["export-a"] = b"zip"
    hold = StubLegalHold()
    hold.users.add(HELD_USER)
    return rows, sink, hold


def _tick(
    rows: dict[str, list[RetentionRow]],
    sink: InMemoryExportSink,
    hold: StubLegalHold,
    assets: FakeAssetRetention | None = None,
) -> RetentionTick:
    return RetentionTick(
        unit_factory=lambda: InMemoryRetentionUnit(rows),
        clock=FixedClock(NOW),
        settings=DEFAULTS,
        legal_hold=hold,
        exports=sink,
        assets=assets,
    )


def _left(rows: dict[str, list[RetentionRow]]) -> dict[str, list[uuid.UUID]]:
    return {kind: [r.candidate.id for r in kept] for kind, kept in rows.items()}


async def test_due_rows_go_and_held_and_undue_rows_stay() -> None:
    rows, sink, hold = _world()
    counts = await _tick(rows, sink, hold).run_once()
    assert counts.pruned == {REFRESH: 1, MAGIC_LINK: 1, INVITE: 1, OUTBOX: 1, DATA_EXPORT: 1}
    assert counts.held == 2
    assert _left(rows) == {
        REFRESH: [_id(2)],
        MAGIC_LINK: [_id(4)],
        INVITE: [_id(6)],
        OUTBOX: [_id(8), _id(9)],
        DATA_EXPORT: [],
    }
    assert "export-a" not in sink.files

    again = await _tick(rows, sink, hold).run_once()
    assert sum(again.pruned.values()) == 0


async def test_a_row_held_by_its_own_id_stays() -> None:
    rows, sink, hold = _world()
    hold.subjects[DATA_EXPORT] = {_id(10)}
    counts = await _tick(rows, sink, hold).run_once()
    assert counts.pruned[DATA_EXPORT] == 0
    assert "export-a" in sink.files


async def test_without_a_sink_the_export_step_is_skipped() -> None:
    rows, _, hold = _world()
    tick = RetentionTick(
        unit_factory=lambda: InMemoryRetentionUnit(rows),
        clock=FixedClock(NOW),
        settings=DEFAULTS,
        legal_hold=hold,
    )
    counts = await tick.run_once()
    assert DATA_EXPORT not in counts.pruned
    assert _left(rows)[DATA_EXPORT] == [_id(10)]


def _asset(days_ago: int) -> MediaAssetState:
    return MediaAssetState(
        asset_id=f"asset-synthetic-{days_ago}",
        status=MediaStatus.READY,
        captured_at=NOW - timedelta(days=days_ago),
    )


def test_day_90_stays_and_day_91_goes() -> None:
    days = DEFAULTS.media_retention_days
    assert not asset_expired(_asset(days - 1), NOW, DEFAULTS)
    assert asset_expired(_asset(days), NOW, DEFAULTS)  # 90 days after capture: day 91


async def test_media_expire_on_day_91_and_a_held_asset_stays() -> None:
    rows, sink, hold = _world()
    assets = FakeAssetRetention()
    days = DEFAULTS.media_retention_days
    young, due, held = uuid.UUID(int=7001), uuid.UUID(int=7002), uuid.UUID(int=7003)
    assets.assets = {young: _asset(days - 1), due: _asset(days), held: _asset(days + 1)}
    hold.subjects["media_asset"] = {held}
    counts = await _tick(rows, sink, hold, assets).run_once()
    assert counts.assets == 1
    statuses = {k: v.status for k, v in assets.assets.items()}
    assert statuses == {
        young: MediaStatus.READY,
        due: MediaStatus.EXPIRED,
        held: MediaStatus.READY,
    }


# --- Rework round 2 (F-m4): a step pages past held rows ----------------------------------------


def _held_ahead(settings: Settings) -> tuple[dict[str, list[RetentionRow]], StubLegalHold]:
    """More held refresh rows than ``retention_batch``, all older than one free row."""
    second = timedelta(seconds=1)
    held_rows = [
        _row(100 + n, HELD_USER, NOW - timedelta(hours=1) + n * second)
        for n in range(settings.retention_batch + 1)
    ]
    rows = {REFRESH: [*held_rows, _row(99, FREE_USER, NOW - second)]}
    hold = StubLegalHold()
    hold.users.add(HELD_USER)
    return rows, hold


def _paging_tick(
    rows: dict[str, list[RetentionRow]], hold: StubLegalHold, settings: Settings
) -> RetentionTick:
    return RetentionTick(
        unit_factory=lambda: InMemoryRetentionUnit(rows),
        clock=FixedClock(NOW),
        settings=settings,
        legal_hold=hold,
    )


async def test_held_rows_beyond_the_batch_do_not_stop_a_free_row() -> None:
    settings = dataclasses.replace(DEFAULTS, retention_batch=3)
    rows, hold = _held_ahead(settings)
    counts = await _paging_tick(rows, hold, settings).run_once()
    assert counts.pruned[REFRESH] == 1
    assert _id(99) not in _left(rows)[REFRESH]
    assert counts.held == settings.retention_batch + 1


async def test_one_page_only_leaves_the_free_row_behind_the_held_ones() -> None:
    # Negative control of the paging: with one page the held rows fill it, as in round 1.
    settings = dataclasses.replace(DEFAULTS, retention_batch=3, retention_max_pages=1)
    rows, hold = _held_ahead(settings)
    counts = await _paging_tick(rows, hold, settings).run_once()
    assert counts.pruned[REFRESH] == 0
    assert _id(99) in _left(rows)[REFRESH]


# --- Review of round 2 (F-M2): one failed export file does not stop the rest --------------------


class _OneKeyFails(InMemoryExportSink):
    """A sink whose ``delete`` raises ``OSError`` on one key."""

    def __init__(self, key: str) -> None:
        super().__init__()
        self.key = key

    async def delete(self, key: str) -> None:
        if key == self.key:
            raise OSError("synthetic delete failure: user-synthetic-a")
        await super().delete(key)


async def test_one_failed_export_delete_keeps_its_row_and_the_rest_still_go() -> None:
    second = timedelta(seconds=1)
    keys = ("export-1", "export-2", "export-3")
    rows = {
        DATA_EXPORT: [
            _row(20 + n, FREE_USER, NOW - (3 - n) * second, key=key) for n, key in enumerate(keys)
        ]
    }
    sink = _OneKeyFails("export-1")  # the oldest: it sorts first every beat
    for key in keys:
        sink.files[key] = b"zip"
    assets = FakeAssetRetention()
    due = uuid.UUID(int=7002)
    assets.assets = {due: _asset(DEFAULTS.media_retention_days)}
    tick = RetentionTick(
        unit_factory=lambda: InMemoryRetentionUnit(rows),
        clock=FixedClock(NOW),
        settings=DEFAULTS,
        legal_hold=StubLegalHold(),
        exports=sink,
        assets=assets,
    )

    counts = await tick.run_once()

    assert counts.pruned[DATA_EXPORT] == 2
    assert counts.export_errors == ("OSError",)  # the class only, never the message
    assert _left(rows)[DATA_EXPORT] == [_id(20)]  # its row stays ready for the next beat
    assert set(sink.files) == {"export-1"}
    assert counts.assets == 1  # media expiry still ran
    assert assets.assets[due].status == MediaStatus.EXPIRED

    sink.key = ""  # the store recovers: the next beat prunes the kept row
    again = await tick.run_once()
    assert (again.pruned[DATA_EXPORT], again.export_errors) == (1, ())
    assert _left(rows)[DATA_EXPORT] == []


# --- Rework round 3 (F-m9): failing export deletes rotate behind fresh ones ---------------------


class _KeysFail(InMemoryExportSink):
    """A sink whose ``delete`` raises ``OSError`` on every key in ``fail``."""

    def __init__(self, fail: set[str]) -> None:
        super().__init__()
        self.fail = fail

    async def delete(self, key: str) -> None:
        if key in self.fail:
            raise OSError("synthetic delete failure")
        await super().delete(key)


async def test_failed_export_deletes_rotate_behind_a_fresh_export() -> None:
    settings = dataclasses.replace(DEFAULTS, retention_batch=2)
    second = timedelta(seconds=1)
    keys = ("export-stuck-1", "export-stuck-2", "export-fresh")
    rows = {
        DATA_EXPORT: [
            _row(30 + n, FREE_USER, NOW - (3 - n) * second, key=key) for n, key in enumerate(keys)
        ]
    }
    sink = _KeysFail({"export-stuck-1", "export-stuck-2"})  # the two oldest: they sort first
    for key in keys:
        sink.files[key] = b"zip"
    tick = RetentionTick(
        unit_factory=lambda: InMemoryRetentionUnit(rows),
        clock=FixedClock(NOW),
        settings=settings,
        legal_hold=StubLegalHold(),
        exports=sink,
    )

    first = await tick.run_once()
    assert (first.pruned[DATA_EXPORT], first.export_errors) == (0, ("OSError", "OSError"))
    assert [r.attempted_at for r in rows[DATA_EXPORT]] == [NOW, NOW, None]

    second_beat = await tick.run_once()
    assert second_beat.pruned[DATA_EXPORT] == 1  # the untried row went first
    assert _left(rows)[DATA_EXPORT] == [_id(30), _id(31)]  # the stuck ones stay ready
    assert set(sink.files) == {"export-stuck-1", "export-stuck-2"}
