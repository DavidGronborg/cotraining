"""Account deletion in SQL: ``cotraining.app.ports.ErasureStore`` over one connection (W10).

The request methods run as ``ct_api`` (``DELETE /v1/me``); the completion methods as
``ct_erasure``, the tick's erasure login (ADR-05), whose grants of revision 0010 allow exactly the
statements of ``erase_user`` and nothing else. One class serves both phases: the login decides
what succeeds, and a method of the other phase fails on the database's privilege check.

``erase_user`` follows ``cotraining.app.erasure.model.PERSONAL_DATA_MAP``:

- events: every event the user acted in gets the per-erasure tombstone id as ``actor_id``; every
  top-level payload key whose value is, or contains, the user's id is removed (the trigger allows
  only removing keys or nulling values, ``0001_domain_events.py``), whichever event holds it;
- deleted: identities, refresh tokens, devices, magic links to the user's address, the exports
  whose files the caller already deleted (``exports_deleted``; any other export row is kept, and
  retention expires it with its file, rework round 2), the user's outbox rows, the
  outbox rows of the user's pact partners whose text names the user, unaccepted invites the user
  issued;
- cleared: the user's address and name, the label and tags of the user's sessions, every dispute
  text in the user's pacts, the forfeit text of the pacts the user created and of their forfeit
  entries, ``game_facts.verifier_id`` where the user verified (the replay drops it with the
  payload's ``by``, so stored and replayed facts agree, AC-6.6; the caller rebuilds the XP and
  badges of the pacts returned), the body of every chat message the user sent (revision
  0014, W12a; the row stays), and every snap's blob names, size and failure code (revision 0016,
  W14a; the row stays, ``erased``: its blobs went at request time through the ``BlobEraser``);
- kept as a pseudonym: the user row (with ``erased_at``) and every key to it, so the partner's
  shared history stays (W10 decision 1).
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import ARRAY, DateTime, RowMapping, Text, Uuid, bindparam, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

from cotraining.adapters.db.identity import _is_unique_violation
from cotraining.app.ports import ErasureRequestRecord, ErasureRequestTaken, ErasureResult

_TS = DateTime(timezone=True)
_REQUEST_COLUMNS = "id, user_id, requested_at, due_at, status, completed_at, checked_at"

_OPEN_REQUEST = text(
    f"SELECT {_REQUEST_COLUMNS} FROM erasure_requests "  # noqa: S608 - constant column list
    "WHERE user_id = :user_id AND status <> 'done'"
).bindparams(bindparam("user_id", type_=Uuid()))
_INSERT_REQUEST = text(
    "INSERT INTO erasure_requests (id, user_id, requested_at, due_at, status, completed_at) "
    "VALUES (:id, :user_id, :requested_at, :due_at, :status, :completed_at)"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("user_id", type_=Uuid()),
    bindparam("requested_at", type_=_TS),
    bindparam("due_at", type_=_TS),
    bindparam("completed_at", type_=_TS),
)
_MARK_REQUESTED = text(
    "UPDATE users SET erasure_requested_at = :at "
    "WHERE id = :user_id AND erasure_requested_at IS NULL"
).bindparams(bindparam("user_id", type_=Uuid()), bindparam("at", type_=_TS))
_REVOKE_ALL = text(
    "UPDATE refresh_tokens SET revoked_at = :at WHERE user_id = :user_id AND revoked_at IS NULL"
).bindparams(bindparam("user_id", type_=Uuid()), bindparam("at", type_=_TS))
_DELETE_DEVICES = text("DELETE FROM devices WHERE user_id = :user_id").bindparams(
    bindparam("user_id", type_=Uuid())
)

# The request looked at longest ago first (never looked at first), then open before held, then
# the oldest: a held or blocked request moves to the back of the whole queue, so neither group
# can starve the other (F-M5, rework round 2; F-m7, review of round 2). A request younger than
# the settle delay waits, so a call that passed the access check just before the request
# committed lands before the anonymisation (F-M1).
_PENDING = text(
    f"SELECT {_REQUEST_COLUMNS} FROM erasure_requests "  # noqa: S608 - constant column list
    "WHERE status IN ('open', 'held') AND requested_at <= :settled_before "
    "ORDER BY checked_at NULLS FIRST, (status = 'held'), requested_at, id LIMIT :limit"
).bindparams(bindparam("settled_before", type_=_TS))
_MARK_CHECKED = text("UPDATE erasure_requests SET checked_at = :at WHERE id = :id").bindparams(
    bindparam("id", type_=Uuid()), bindparam("at", type_=_TS)
)
# The pacts the user still sits in that are active or paused: completion waits while one exists
# (F-M2). A pending pact cannot block: after the request nobody can sign it for the user, so it
# can never activate, and the partner can leave it (rework round 3, F-M3).
_OPEN_PACTS = text(
    "SELECT m.pact_id FROM pact_members m JOIN pacts p ON p.id = m.pact_id "
    "WHERE m.user_id = :user_id AND m.left_at IS NULL "
    "AND p.status NOT IN ('pending', 'completed', 'ended') ORDER BY m.pact_id"
).bindparams(bindparam("user_id", type_=Uuid()))
_EXPORT_KEYS = text(
    "SELECT sink_key FROM data_exports WHERE user_id = :user_id ORDER BY created_at, id"
).bindparams(bindparam("user_id", type_=Uuid()))
_CLAIM = text(
    f"SELECT {_REQUEST_COLUMNS} FROM erasure_requests "  # noqa: S608 - constant column list
    "WHERE id = :id AND status <> 'done' FOR UPDATE SKIP LOCKED"
).bindparams(bindparam("id", type_=Uuid()))
_MARK_HELD = text(
    "UPDATE erasure_requests SET status = 'held' WHERE id = :id AND status = 'open'"
).bindparams(bindparam("id", type_=Uuid()))
_COMPLETE = text(
    "UPDATE erasure_requests SET status = 'done', completed_at = :at WHERE id = :id"
).bindparams(bindparam("id", type_=Uuid()), bindparam("at", type_=_TS))

_USER = text("SELECT email, display_name FROM users WHERE id = :user_id").bindparams(
    bindparam("user_id", type_=Uuid())
)

# The user's id anywhere in a JSON value: jsonpath's ``.**`` visits the value itself too, so a
# key is removed whether its value is the id or holds it nested.
_ERASE_EVENTS = text(
    "UPDATE domain_events SET "
    "actor_id = CASE WHEN actor_id = :user_id THEN :tombstone ELSE actor_id END, "
    "payload = payload - ARRAY(SELECT e.key FROM jsonb_each(payload) AS e(key, value) "
    "WHERE jsonb_path_exists(e.value, '$.** ? (@ == $u)', jsonb_build_object('u', :uid))) "
    "WHERE actor_id = :user_id "
    "OR jsonb_path_exists(payload, '$.** ? (@ == $u)', jsonb_build_object('u', :uid))"
).bindparams(
    bindparam("user_id", type_=Uuid()),
    bindparam("tombstone", type_=Uuid()),
    bindparam("uid", type_=Text()),
)

_ERASE_ROWS: tuple[str, ...] = (
    "DELETE FROM auth_identities WHERE user_id = :user_id",
    "DELETE FROM refresh_tokens WHERE user_id = :user_id",
    "DELETE FROM devices WHERE user_id = :user_id",
    "DELETE FROM notification_outbox WHERE user_id = :user_id",
    "DELETE FROM invites WHERE issued_by = :user_id AND accepted_by IS NULL",
    "UPDATE pacts SET forfeit_text = NULL WHERE created_by = :user_id",
    "UPDATE forfeit_entries SET forfeit_text = NULL "
    "WHERE pact_id IN (SELECT id FROM pacts WHERE created_by = :user_id)",
    "UPDATE planned_sessions SET label = '', tags = '{}' WHERE user_id = :user_id",
    "UPDATE planned_sessions SET dispute_reason = NULL WHERE pact_week_id IN "
    "(SELECT id FROM pact_weeks WHERE pact_id IN "
    "(SELECT pact_id FROM pact_members WHERE user_id = :user_id))",
    # The pair chat (revision 0014, W12a): the erased user's message bodies; the rows stay.
    "UPDATE timeline_items SET body = NULL WHERE actor_id = :user_id AND kind = 'message'",
    # The stored snaps (revision 0016, W14a): the blobs went at request time; the rows stay.
    "UPDATE snaps SET status = 'erased', byte_size = NULL, upload_blob = NULL, "
    "display_blob = NULL, thumb_blob = NULL, failure_code = NULL WHERE user_id = :user_id",
)
_CLEAR_VERIFIER = text(
    "UPDATE game_facts SET verifier_id = NULL WHERE verifier_id = :user_id RETURNING pact_id"
).bindparams(bindparam("user_id", type_=Uuid()))
# Only the rows whose file is gone (F-M3): a row without its file deleted stays for retention.
_DELETE_EXPORTS = text(
    "DELETE FROM data_exports WHERE user_id = :user_id AND sink_key = ANY(:keys)"
).bindparams(bindparam("user_id", type_=Uuid()), bindparam("keys", type_=ARRAY(Text())))
_COUNT_EXPORTS = text("SELECT count(*) FROM data_exports WHERE user_id = :user_id").bindparams(
    bindparam("user_id", type_=Uuid())
)
_DELETE_LINKS = text("DELETE FROM magic_links WHERE lower(email) = lower(:email)")
# A partner's push whose text names the erased user (W5: the body carries a first name).
_DELETE_NAMED_PUSHES = text(
    "DELETE FROM notification_outbox WHERE user_id IN "
    "(SELECT user_id FROM pact_members WHERE pact_id IN "
    "(SELECT pact_id FROM pact_members WHERE user_id = :user_id)) "
    "AND strpos(payload ->> 'body', :name) > 0"
).bindparams(bindparam("user_id", type_=Uuid()))
_CLEAR_USER = text(
    "UPDATE users SET email = NULL, display_name = NULL, erased_at = :at WHERE id = :user_id"
).bindparams(bindparam("user_id", type_=Uuid()), bindparam("at", type_=_TS))


def _request(row: RowMapping) -> ErasureRequestRecord:
    return ErasureRequestRecord(
        id=row["id"],
        user_id=row["user_id"],
        requested_at=row["requested_at"],
        due_at=row["due_at"],
        status=row["status"],
        completed_at=row["completed_at"],
        checked_at=row["checked_at"],
    )


class SqlErasureStore:
    """Implements ``cotraining.app.ports.ErasureStore`` on the unit of work's connection."""

    def __init__(self, connection: AsyncConnection) -> None:
        self._conn = connection

    # --- request phase (ct_api) ---------------------------------------------------------------

    async def open_request(self, user_id: UUID) -> ErasureRequestRecord | None:
        row = (await self._conn.execute(_OPEN_REQUEST, {"user_id": user_id})).mappings().first()
        return None if row is None else _request(row)

    async def insert_request(self, request: ErasureRequestRecord) -> None:
        try:
            await self._conn.execute(
                _INSERT_REQUEST,
                {
                    "id": request.id,
                    "user_id": request.user_id,
                    "requested_at": request.requested_at,
                    "due_at": request.due_at,
                    "status": request.status,
                    "completed_at": request.completed_at,
                },
            )
        except IntegrityError as err:
            if _is_unique_violation(err):  # ux_erasure_requests_open: a concurrent call won
                raise ErasureRequestTaken("the user already has an open request") from None
            raise

    async def mark_requested(self, user_id: UUID, at: datetime) -> None:
        await self._conn.execute(_MARK_REQUESTED, {"user_id": user_id, "at": at})

    async def revoke_all_refresh(self, user_id: UUID, at: datetime) -> int:
        result = await self._conn.execute(_REVOKE_ALL, {"user_id": user_id, "at": at})
        return int(result.rowcount)

    async def delete_devices(self, user_id: UUID) -> int:
        result = await self._conn.execute(_DELETE_DEVICES, {"user_id": user_id})
        return int(result.rowcount)

    # --- completion phase (ct_erasure) --------------------------------------------------------

    async def pending_requests(
        self, limit: int, settled_before: datetime
    ) -> Sequence[ErasureRequestRecord]:
        rows = await self._conn.execute(
            _PENDING, {"limit": limit, "settled_before": settled_before}
        )
        return [_request(row) for row in rows.mappings()]

    async def mark_checked(self, request_id: UUID, at: datetime) -> None:
        await self._conn.execute(_MARK_CHECKED, {"id": request_id, "at": at})

    async def open_pacts(self, user_id: UUID) -> Sequence[UUID]:
        rows = await self._conn.execute(_OPEN_PACTS, {"user_id": user_id})
        return [UUID(str(p)) for p in rows.scalars()]

    async def export_keys(self, user_id: UUID) -> Sequence[str]:
        rows = await self._conn.execute(_EXPORT_KEYS, {"user_id": user_id})
        return [str(k) for k in rows.scalars()]

    async def claim(self, request_id: UUID) -> ErasureRequestRecord | None:
        row = (await self._conn.execute(_CLAIM, {"id": request_id})).mappings().first()
        return None if row is None else _request(row)

    async def mark_held(self, request_id: UUID) -> None:
        await self._conn.execute(_MARK_HELD, {"id": request_id})

    async def erase_user(
        self, user_id: UUID, tombstone_id: UUID, at: datetime, exports_deleted: Sequence[str]
    ) -> ErasureResult:
        conn = self._conn
        user = (await conn.execute(_USER, {"user_id": user_id})).mappings().first()
        email = None if user is None else user["email"]
        name = None if user is None else user["display_name"]
        await conn.execute(
            _ERASE_EVENTS, {"user_id": user_id, "tombstone": tombstone_id, "uid": str(user_id)}
        )
        if name:
            await conn.execute(_DELETE_NAMED_PUSHES, {"user_id": user_id, "name": name})
        for statement in _ERASE_ROWS:
            await conn.execute(
                text(statement).bindparams(bindparam("user_id", type_=Uuid())),
                {"user_id": user_id},
            )
        if email:
            await conn.execute(_DELETE_LINKS, {"email": email})
        if exports_deleted:
            await conn.execute(_DELETE_EXPORTS, {"user_id": user_id, "keys": list(exports_deleted)})
        kept = (await conn.execute(_COUNT_EXPORTS, {"user_id": user_id})).scalar_one()
        verified = await conn.execute(_CLEAR_VERIFIER, {"user_id": user_id})
        pacts = tuple(sorted({UUID(str(p)) for p in verified.scalars()}))
        await conn.execute(_CLEAR_USER, {"user_id": user_id, "at": at})
        return ErasureResult(exports_kept=int(kept), pacts=pacts)

    async def complete(self, request_id: UUID, at: datetime) -> None:
        await self._conn.execute(_COMPLETE, {"id": request_id, "at": at})
