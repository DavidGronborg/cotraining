"""The moment job's capture probe over ``snaps`` (W14a integration round 3, RT2): ``ct_jobs`` only.

``SqlCaptureProbe`` implements ``cotraining.app.ports.CaptureProbe`` over the jobs engine, one
short connection per call. ``ct_jobs`` holds SELECT on ``snap_moments`` (revision 0015) and on
``snaps`` (revision 0016), so the read needs no grant and no migration. ``ct_api`` cannot run it:
it has no SELECT on ``snap_moments`` (``fire_at`` is the one column no API role reads). It is
wired only by ``composition.build_moment_pass``, never into the API's unit of work.

``snaps.moment_id`` is never written yet (revision 0016; DECISIONS W14a item 1), so the probe
binds a snap to its moment by time: the moment is captured when its session has a ``front`` and a
``back`` snap that reached storage (``domain.snaps.CAPTURED_STATUSES``) with ``uploaded_at`` in
``[fire_at, fire_at + capture_span)``. The span is shorter than ``snap_min_gap_minutes``, so two
moments of one session never share a snap. Binding ``moment_id`` replaces the time rule (a
grants revision, named in DECISIONS W14a item 22). ``fire_at`` is never returned or logged: the
query answers one boolean.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import Float, Uuid, bindparam, text
from sqlalchemy.ext.asyncio import AsyncEngine

from cotraining.domain.snaps import CAPTURED_STATUSES, SnapSide, capture_span
from cotraining.settings import Settings

_STATUSES = ", ".join(f"'{status.value}'" for status in sorted(CAPTURED_STATUSES))

_CAPTURED = text(
    "SELECT count(DISTINCT s.side) = 2 "  # noqa: S608 - constant text: enum values, never input
    "FROM snap_moments m JOIN snaps s ON s.planned_session_id = m.planned_session_id "
    f"WHERE m.id = :moment_id AND s.side IN ('{SnapSide.FRONT.value}', '{SnapSide.BACK.value}') "
    f"AND s.status IN ({_STATUSES}) "
    "AND s.uploaded_at >= m.fire_at "
    "AND s.uploaded_at < m.fire_at + make_interval(secs => :span_seconds)"
).bindparams(bindparam("moment_id", type_=Uuid()), bindparam("span_seconds", type_=Float()))


class SqlCaptureProbe:
    """Implements ``cotraining.app.ports.CaptureProbe`` as ``ct_jobs``."""

    def __init__(self, engine: AsyncEngine, settings: Settings) -> None:
        self._engine = engine
        self._span_seconds = capture_span(settings).total_seconds()

    def __repr__(self) -> str:
        return "SqlCaptureProbe()"

    async def captured(self, moment_id: UUID) -> bool:
        async with self._engine.connect() as conn:
            found = await conn.execute(
                _CAPTURED, {"moment_id": moment_id, "span_seconds": self._span_seconds}
            )
            return bool(found.scalar())
