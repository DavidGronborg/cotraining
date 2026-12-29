"""The data export's reads and rows in SQL: ``cotraining.app.ports.ExportStore`` (W10, AC-9.2).

Runs as ``ct_api``. Every group reads only the user's own rows; a partner appears only by id,
which the builder replaces (``cotraining.app.export.builder``), and a row says whether the user
created a pact or owes a forfeit instead of naming the other member. The user's events come
through ``ct_export_events(:user_id)`` (revision 0010), so ``ct_api`` keeps no SELECT on
``domain_events``. Values are made JSON-safe here: ids and instants as text.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date, datetime
from uuid import UUID

from sqlalchemy import DateTime, RowMapping, Text, TextClause, Uuid, bindparam, text
from sqlalchemy.ext.asyncio import AsyncConnection

from cotraining.app.ports import ExportData, ExportRecord

_TS = DateTime(timezone=True)
_EXPORT_COLUMNS = "id, user_id, status, created_at, expires_at, size_bytes, sink_key"

_USER = (
    "SELECT id, email, display_name, timezone, locale, created_at, erasure_requested_at "
    "FROM users WHERE id = :user_id"
)
_GROUPS: tuple[tuple[str, str, str], ...] = (
    (
        "sign_in",
        "identity",
        "SELECT provider, created_at FROM auth_identities "
        "WHERE user_id = :user_id ORDER BY created_at, provider",
    ),
    (
        "devices",
        "device",
        "SELECT id, platform, dual_capture, os_version, app_version, "
        "last_seen_at FROM devices WHERE user_id = :user_id ORDER BY id",
    ),
    (
        "pacts",
        "pact",
        "SELECT p.id, p.status, (p.created_by = :user_id) AS created_by_me, "
        "p.created_at, p.timezone, p.length_weeks, p.forfeit_text, p.starts_on, p.ends_at, "
        "p.activated_at, m.joined_at, m.signed_at, m.weekly_target, m.left_at "
        "FROM pact_members m JOIN pacts p ON p.id = m.pact_id "
        "WHERE m.user_id = :user_id ORDER BY p.created_at, p.id",
    ),
    (
        "planning",
        "week_plan",
        "SELECT w.pact_id, w.week_start, p.source, p.target, p.placed, "
        "p.planned_at FROM week_plans p JOIN pact_weeks w ON w.id = p.pact_week_id "
        "WHERE p.user_id = :user_id ORDER BY w.week_start, w.pact_id",
    ),
    (
        "planning",
        "session",
        "SELECT id, pact_week_id, scheduled_day, slot_start_at, label, tags, "
        "status, rescheduled_from, created_at, rescue_of FROM planned_sessions "
        "WHERE user_id = :user_id ORDER BY slot_start_at, id",
    ),
    (
        "planning",
        "reschedule",
        "SELECT id, planned_session_id, new_start_at, status, "
        "requested_at, responded_at FROM reschedule_requests WHERE requested_by = :user_id "
        "ORDER BY requested_at, id",
    ),
    (
        "checkins",
        "check_in",
        "SELECT id AS session_id, started_at, ended_at, missed_at, "
        "missed_reason, reproof_count, check_in_mode, snap_count, verdict_source, verified_at, "
        "dispute_reason, disputed_at FROM planned_sessions WHERE user_id = :user_id "
        "AND (started_at IS NOT NULL OR missed_at IS NOT NULL) ORDER BY slot_start_at, id",
    ),
    (
        "game",
        "xp",
        "SELECT pact_id, kind, subject_id, xp FROM xp_entries "
        "WHERE earned_by = :user_text ORDER BY pact_id, kind, subject_id",
    ),
    (
        "game",
        "badge",
        "SELECT badge, at FROM badge_awards WHERE owner_kind = 'user' "
        "AND owner_id = :user_text ORDER BY badge",
    ),
    (
        "game",
        "forfeit",
        "SELECT id, pact_id, pact_week_id, (user_id = :user_id) AS owed_by_me, "
        "forfeit_text, created_at, settled_at FROM forfeit_entries "
        "WHERE user_id = :user_id OR creditor_id = :user_id ORDER BY created_at, id",
    ),
    (
        "events",
        "event",
        "SELECT seq, pact_id, type, payload, occurred_at "
        "FROM ct_export_events(:user_id) ORDER BY seq",
    ),
)
_PARTNERS = text(
    "SELECT DISTINCT o.user_id FROM pact_members m JOIN pact_members o ON o.pact_id = m.pact_id "
    "WHERE m.user_id = :user_id AND o.user_id <> :user_id"
).bindparams(bindparam("user_id", type_=Uuid()))

_INSERT_EXPORT = text(
    f"INSERT INTO data_exports ({_EXPORT_COLUMNS}) "  # noqa: S608 - constant column list
    "VALUES (:id, :user_id, :status, :created_at, :expires_at, :size_bytes, :sink_key)"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("user_id", type_=Uuid()),
    bindparam("created_at", type_=_TS),
    bindparam("expires_at", type_=_TS),
)
_GET_EXPORT = text(
    f"SELECT {_EXPORT_COLUMNS} FROM data_exports WHERE id = :id"  # noqa: S608 - constant column list
).bindparams(bindparam("id", type_=Uuid()))
# One user's export requests run one at a time (F-M4, rework round 2): ct_api's column UPDATE
# grant on users is the privilege FOR UPDATE needs.
_LOCK_USER = text("SELECT id FROM users WHERE id = :user_id FOR UPDATE").bindparams(
    bindparam("user_id", type_=Uuid())
)
_READY_EXPORT = text(
    f"SELECT {_EXPORT_COLUMNS} FROM data_exports "  # noqa: S608 - constant column list
    "WHERE user_id = :user_id AND status = 'ready' AND created_at >= :since "
    "AND expires_at > :now ORDER BY created_at DESC, id DESC LIMIT 1"
).bindparams(
    bindparam("user_id", type_=Uuid()),
    bindparam("since", type_=_TS),
    bindparam("now", type_=_TS),
)


def _plain(value: object) -> object:
    """A JSON-safe value: ids and instants as text, lists and objects item by item."""
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, list | tuple):
        return [_plain(v) for v in value]
    if isinstance(value, Mapping):
        return {str(k): _plain(v) for k, v in value.items()}
    return value


def _bound(sql: str) -> TextClause:
    """``sql`` with the user's id bound as a uuid and, where used, as text."""
    clause = text(sql)
    if ":user_id" in sql:
        clause = clause.bindparams(bindparam("user_id", type_=Uuid()))
    if ":user_text" in sql:
        clause = clause.bindparams(bindparam("user_text", type_=Text()))
    return clause


def _row(kind: str, row: RowMapping) -> dict[str, object]:
    out = {str(k): _plain(v) for k, v in row.items()}
    out["record"] = kind
    return out


class SqlExportStore:
    """Implements ``cotraining.app.ports.ExportStore`` on the unit of work's connection."""

    def __init__(self, connection: AsyncConnection) -> None:
        self._conn = connection

    async def export_data(self, user_id: UUID) -> ExportData | None:
        params = {"user_id": user_id, "user_text": str(user_id)}
        user = (await self._conn.execute(_bound(_USER), params)).mappings().first()
        if user is None:
            return None
        groups: dict[str, list[Mapping[str, object]]] = {"profile": [_row("profile", user)]}
        for group, kind, sql in _GROUPS:
            rows = await self._conn.execute(_bound(sql), params)
            groups.setdefault(group, []).extend(_row(kind, r) for r in rows.mappings())
        partners = await self._conn.execute(_PARTNERS, {"user_id": user_id})
        others = frozenset(str(v) for v in partners.scalars())
        return ExportData(user_id=user_id, groups=groups, others=others)

    async def insert_export(self, record: ExportRecord) -> None:
        await self._conn.execute(
            _INSERT_EXPORT,
            {
                "id": record.id,
                "user_id": record.user_id,
                "status": record.status,
                "created_at": record.created_at,
                "expires_at": record.expires_at,
                "size_bytes": record.size_bytes,
                "sink_key": record.sink_key,
            },
        )

    async def get_export(self, export_id: UUID) -> ExportRecord | None:
        row = (await self._conn.execute(_GET_EXPORT, {"id": export_id})).mappings().first()
        return None if row is None else _export(row)

    async def lock_user(self, user_id: UUID) -> None:
        await self._conn.execute(_LOCK_USER, {"user_id": user_id})

    async def ready_export(
        self, user_id: UUID, since: datetime, now: datetime
    ) -> ExportRecord | None:
        params = {"user_id": user_id, "since": since, "now": now}
        row = (await self._conn.execute(_READY_EXPORT, params)).mappings().first()
        return None if row is None else _export(row)


def _export(row: RowMapping) -> ExportRecord:
    return ExportRecord(
        id=row["id"],
        user_id=row["user_id"],
        status=row["status"],
        created_at=row["created_at"],
        expires_at=row["expires_at"],
        size_bytes=row["size_bytes"],
        sink_key=row["sink_key"],
    )
