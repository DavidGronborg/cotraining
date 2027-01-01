"""The data export's reads and rows in SQL: ``cotraining.app.ports.ExportStore`` (W10, AC-9.2).

Runs as ``ct_api``. Every group reads only the user's own rows; a partner appears only by id,
which the builder replaces (``cotraining.app.export.builder``), and a row says whether the user
created a pact or owes a forfeit instead of naming the other member. The user's events come
through ``ct_export_events(:user_id)`` (revision 0010), so ``ct_api`` keeps no SELECT on
``domain_events``. Values are made JSON-safe here: ids and instants as text.

Since W12n (``wp9-export-chat-messages``) the export also holds the user's own chat messages and
reactions (``timeline_items`` where the user is the actor; never the partner's) and the nudges and
call-outs the user sent or received (``partner_nudges``, with ``sent_by_me`` instead of either id).
Since W14a (``wp4-media-pipeline``) it holds the user's own snaps' metadata (``snaps``: side,
status and instants, never a blob name or URL); the image bytes are a named follow-up.
``EXPORTED`` and ``NOT_EXPORTED`` say, for every table of the personal-data map, which group reads
it or why none does.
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
        "status, rescheduled_from, created_at, rescue_of, planned_minutes FROM planned_sessions "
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
        "chat",
        "chat_message",
        "SELECT id, pact_id, seq, body, created_at FROM timeline_items "
        "WHERE actor_id = :user_id AND kind = 'message' ORDER BY seq",
    ),
    (
        "chat",
        "chat_reaction",
        "SELECT id, pact_id, seq, ref_id, reaction, created_at FROM timeline_items "
        "WHERE actor_id = :user_id AND kind = 'reaction' ORDER BY seq",
    ),
    (
        "nudges",
        "nudge",
        "SELECT id, pact_id, kind, session_id, local_day, (sender_id = :user_id) AS sent_by_me, "
        "created_at FROM partner_nudges WHERE sender_id = :user_id OR recipient_id = :user_id "
        "ORDER BY created_at, id",
    ),
    # The user's own snaps (W14a, wp4-media-pipeline): metadata only, never a blob name or a URL;
    # the images themselves are a named follow-up (DECISIONS W14a item 7).
    (
        "snaps",
        "snap",
        "SELECT id, planned_session_id, side, status, created_at, uploaded_at, ready_at, "
        "expired_at FROM snaps WHERE user_id = :user_id ORDER BY created_at, id",
    ),
    (
        "events",
        "event",
        "SELECT seq, pact_id, type, payload, occurred_at "
        "FROM ct_export_events(:user_id) ORDER BY seq",
    ),
)

# Export coverage (W12n): every table of ``cotraining.app.erasure.model.PERSONAL_DATA_MAP`` has
# an entry in exactly one of ``EXPORTED`` (the group that reads it, and the name its SQL reads it
# by) or ``NOT_EXPORTED`` (why not), or ``tests/test_export_coverage.py`` fails. A slice that adds
# a table to the map adds its entry here in the same slice.
EXPORTED: Mapping[str, tuple[str, str]] = {
    "users": ("profile", "users"),
    "domain_events": ("events", "ct_export_events"),
    "auth_identities": ("sign_in", "auth_identities"),
    "devices": ("devices", "devices"),
    "pacts": ("pacts", "pacts"),
    "pact_members": ("pacts", "pact_members"),
    "pact_weeks": ("planning", "pact_weeks"),
    "week_plans": ("planning", "week_plans"),
    "planned_sessions": ("planning", "planned_sessions"),
    "reschedule_requests": ("planning", "reschedule_requests"),
    "xp_entries": ("game", "xp_entries"),
    "badge_awards": ("game", "badge_awards"),
    "forfeit_entries": ("game", "forfeit_entries"),
    "timeline_items": ("chat", "timeline_items"),
    "partner_nudges": ("nudges", "partner_nudges"),
    "snaps": ("snaps", "snaps"),
}
NOT_EXPORTED: Mapping[str, str] = {
    "refresh_tokens": "a sign-in credential (a token hash), never handed out",
    "magic_links": "a short-lived sign-in credential keyed by the address, which profile.json "
    "already holds",
    "invites": "a one-time code hash; an accepted invite is the membership in pacts.json",
    "notification_outbox": "a delivery queue pruned after sending; its text is derived from rows "
    "the export holds",
    "game_facts": "the projector's input; its results are game.json and checkins.json "
    "(VERIFY David)",
    "erasure_requests": "an open request refuses every authenticated route, so no export can "
    "see one",
    "data_exports": "the export's own bookkeeping, read through GET /v1/me/exports/{export_id}",
    "reports": "a safety record; whether a user's own reports belong in the export is open "
    "(VERIFY David, named follow-up)",
    "blocks": "a safety record; open as reports (VERIFY David, named follow-up)",
    "legal_holds": "an admin's freeze, not the user's data (VERIFY David)",
    "snap_moments": "the session's secret snap moments: the API role may only insert them "
    "(revision 0015), and before the moment job nothing in a row is the user's own beyond the "
    "scheduled codes; exporting an ended session's moments without fire_at is a named follow-up "
    "(VERIFY David, named follow-up)",
}


def _reads() -> dict[str, str]:
    reads: dict[str, list[str]] = {"profile": [_USER]}
    for group, _kind, sql in _GROUPS:
        reads.setdefault(group, []).append(sql)
    return {group: "\n".join(texts) for group, texts in reads.items()}


# Every SQL text the store runs for a group, joined with a newline (the coverage test reads it).
EXPORT_READS: Mapping[str, str] = _reads()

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
