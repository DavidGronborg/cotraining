"""The legal-hold check over revision 0009's ``legal_holds`` (W10, round 4 of
wp9-erasure-export-retention; union review F-C1, F-M1).

``SqlLegalHold`` implements ``cotraining.app.ports.LegalHold``. Slice wp9-report-block-admin owns
the hold: an admin places one from a report, with ``subject_kind = 'report_target'`` and
``subject_id`` the report's target (``cotraining.app.trust.commands``). A profile report's target
is the user; a session report's target is a planned session, which holds the member who owns it.
So a user is held while an active hold (``released_at IS NULL``) names the user or a planned
session the user owns (DECISIONS, wp9-erasure-export-retention item 17, V4). No other subject
exists yet: ``reports.target_kind`` allows ``profile`` and ``session`` only, so a ``media_asset``
or any other kind is never held until the WP4 slice widens it (D6).

Read-only, one short connection per call, plain ``text()``. The erasure tick runs it as
``ct_erasure`` and the retention tick as ``ct_jobs`` (``cotraining.composition.legal_hold``);
revision 0010 grants both SELECT on ``legal_holds (released_at, subject_id, subject_kind)`` and
nothing on ``reports`` or ``blocks``. The check runs before the erasure's own transaction, so a
hold placed between the two within one beat does not stop that completion (a named follow-up,
item 17). ``tests/test_legal_hold_seam.py`` fails if composition wires anything else.
"""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import ARRAY, Uuid, bindparam, text
from sqlalchemy.ext.asyncio import AsyncEngine

from cotraining.app.ports import HOLD_USER

# The user, or a planned session the user owns, is the target of an active report hold.
_USER_HELD = text(
    "SELECT EXISTS ("
    "SELECT 1 FROM legal_holds h WHERE h.released_at IS NULL "
    "AND h.subject_kind = 'report_target' "
    "AND (h.subject_id = :user_id "
    "OR h.subject_id IN (SELECT s.id FROM planned_sessions s WHERE s.user_id = :user_id)))"
).bindparams(bindparam("user_id", type_=Uuid()))

_HELD_USERS = text(
    "SELECT h.subject_id FROM legal_holds h "
    "WHERE h.released_at IS NULL AND h.subject_kind = 'report_target' "
    "AND h.subject_id = ANY(:ids) "
    "UNION "
    "SELECT s.user_id FROM legal_holds h JOIN planned_sessions s ON s.id = h.subject_id "
    "WHERE h.released_at IS NULL AND h.subject_kind = 'report_target' "
    "AND s.user_id = ANY(:ids)"
).bindparams(bindparam("ids", type_=ARRAY(Uuid())))


class SqlLegalHold:
    """``LegalHold`` over ``legal_holds``: which users an active report hold names."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def user_held(self, user_id: UUID) -> bool:
        async with self._engine.connect() as conn:
            held = (await conn.execute(_USER_HELD, {"user_id": user_id})).scalar_one()
        return bool(held)

    async def held_subjects(self, kind: str, ids: Sequence[UUID]) -> frozenset[UUID]:
        if kind != HOLD_USER or not ids:
            return frozenset()  # no hold names any other kind until WP4 (D6)
        async with self._engine.connect() as conn:
            rows = (await conn.execute(_HELD_USERS, {"ids": list(ids)})).scalars().all()
        return frozenset(UUID(str(row)) for row in rows)
