"""The pact projection in SQL: ``cotraining.app.ports.PactStore`` over one connection.

Every statement runs on the unit of work's connection, so the rows a command writes commit or
roll back with its one event (AC-X2, W4 decision 2). Plain ``text()`` statements with bound
parameters; no ORM. Runs as ``ct_api`` (``cotraining.adapters.db.grants``): it inserts and
updates the mutable columns and deletes nothing.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import Date, DateTime, LargeBinary, RowMapping, TextClause, Uuid, bindparam, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

from cotraining.adapters.db.identity import _is_unique_violation
from cotraining.app.ports import InviteRecord, PactMemberRecord, PactMemberTaken, PactRecord

_TS = DateTime(timezone=True)

_PACT_COLUMNS = (
    "id, status, created_by, created_at, timezone, length_weeks, forfeit_text, starts_on, "
    "ends_at, activated_at, pause_requested_by, paused_until, renewed_at, renewed_from"
)
_MEMBER_COLUMNS = "pact_id, user_id, joined_at, signed_at, weekly_target, left_at"
_INVITE_COLUMNS = (
    "id, pact_id, code_hash, issued_by, issued_at, expires_at, accepted_by, accepted_at"
)

_PACT_BINDS = (
    bindparam("id", type_=Uuid()),
    bindparam("created_by", type_=Uuid()),
    bindparam("created_at", type_=_TS),
    bindparam("starts_on", type_=Date()),
    bindparam("ends_at", type_=_TS),
    bindparam("activated_at", type_=_TS),
    bindparam("pause_requested_by", type_=Uuid()),
    bindparam("paused_until", type_=_TS),
    bindparam("renewed_at", type_=_TS),
    bindparam("renewed_from", type_=Uuid()),
)
_INSERT_PACT = text(
    f"INSERT INTO pacts ({_PACT_COLUMNS}) VALUES (:id, :status, :created_by, :created_at, "  # noqa: S608 - constant column list
    ":timezone, :length_weeks, :forfeit_text, :starts_on, :ends_at, :activated_at, "
    ":pause_requested_by, :paused_until, :renewed_at, :renewed_from)"
).bindparams(*_PACT_BINDS)
_GET_PACT = text(f"SELECT {_PACT_COLUMNS} FROM pacts WHERE id = :id").bindparams(  # noqa: S608 - constant column list
    bindparam("id", type_=Uuid())
)
_LOCK_PACT = text(f"SELECT {_PACT_COLUMNS} FROM pacts WHERE id = :id FOR UPDATE").bindparams(  # noqa: S608 - constant column list
    bindparam("id", type_=Uuid())
)
_UPDATE_PACT = text(
    "UPDATE pacts SET status = :status, starts_on = :starts_on, ends_at = :ends_at, "
    "activated_at = :activated_at, pause_requested_by = :pause_requested_by, "
    "paused_until = :paused_until, renewed_at = :renewed_at WHERE id = :id"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("starts_on", type_=Date()),
    bindparam("ends_at", type_=_TS),
    bindparam("activated_at", type_=_TS),
    bindparam("pause_requested_by", type_=Uuid()),
    bindparam("paused_until", type_=_TS),
    bindparam("renewed_at", type_=_TS),
)
_MEMBER_BINDS = (
    bindparam("pact_id", type_=Uuid()),
    bindparam("user_id", type_=Uuid()),
    bindparam("joined_at", type_=_TS),
    bindparam("signed_at", type_=_TS),
    bindparam("left_at", type_=_TS),
)
_INSERT_MEMBER = text(
    f"INSERT INTO pact_members ({_MEMBER_COLUMNS}) "  # noqa: S608 - constant column list
    "VALUES (:pact_id, :user_id, :joined_at, :signed_at, :weekly_target, :left_at)"
).bindparams(*_MEMBER_BINDS)
_MEMBERS = text(
    f"SELECT {_MEMBER_COLUMNS} FROM pact_members WHERE pact_id = :pact_id "  # noqa: S608 - constant column list
    "ORDER BY joined_at, user_id"
).bindparams(bindparam("pact_id", type_=Uuid()))
_MEMBERSHIP = text(
    f"SELECT {_MEMBER_COLUMNS} FROM pact_members "  # noqa: S608 - constant column list
    "WHERE pact_id = :pact_id AND user_id = :user_id AND left_at IS NULL"
).bindparams(bindparam("pact_id", type_=Uuid()), bindparam("user_id", type_=Uuid()))
_UPDATE_MEMBER = text(
    "UPDATE pact_members SET signed_at = :signed_at, weekly_target = :weekly_target, "
    "left_at = :left_at WHERE pact_id = :pact_id AND user_id = :user_id"
).bindparams(
    bindparam("pact_id", type_=Uuid()),
    bindparam("user_id", type_=Uuid()),
    bindparam("signed_at", type_=_TS),
    bindparam("left_at", type_=_TS),
)
_PACTS_FOR = text(
    f"SELECT {', '.join('p.' + c for c in _PACT_COLUMNS.split(', '))} FROM pacts p "  # noqa: S608 - constant column list
    "JOIN pact_members m ON m.pact_id = p.id "
    "WHERE m.user_id = :user_id AND m.left_at IS NULL ORDER BY p.created_at, p.id"
).bindparams(bindparam("user_id", type_=Uuid()))
_DUE = text(
    f"SELECT {_PACT_COLUMNS} FROM pacts WHERE "  # noqa: S608 - constant column list
    "(status = 'paused' AND paused_until <= :at) OR (status = 'active' AND ends_at <= :at) "
    "ORDER BY created_at, id"
).bindparams(bindparam("at", type_=_TS))
_INSERT_INVITE = text(
    f"INSERT INTO invites ({_INVITE_COLUMNS}) VALUES (:id, :pact_id, :code_hash, :issued_by, "  # noqa: S608 - constant column list
    ":issued_at, :expires_at, :accepted_by, :accepted_at)"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("pact_id", type_=Uuid()),
    bindparam("code_hash", type_=LargeBinary()),
    bindparam("issued_by", type_=Uuid()),
    bindparam("issued_at", type_=_TS),
    bindparam("expires_at", type_=_TS),
    bindparam("accepted_by", type_=Uuid()),
    bindparam("accepted_at", type_=_TS),
)
_FIND_INVITE = text(
    f"SELECT {_INVITE_COLUMNS} FROM invites WHERE code_hash = :code_hash"  # noqa: S608 - constant column list
).bindparams(bindparam("code_hash", type_=LargeBinary()))
# Single use, race-safe: only the first accept finds accepted_by still NULL.
_ACCEPT_INVITE = text(
    "UPDATE invites SET accepted_by = :user_id, accepted_at = :at "
    "WHERE id = :id AND accepted_by IS NULL RETURNING id"
).bindparams(
    bindparam("id", type_=Uuid()), bindparam("user_id", type_=Uuid()), bindparam("at", type_=_TS)
)


def _pact(row: RowMapping) -> PactRecord:
    return PactRecord(
        id=row["id"],
        status=row["status"],
        created_by=row["created_by"],
        created_at=row["created_at"],
        timezone=row["timezone"],
        length_weeks=row["length_weeks"],
        forfeit_text=row["forfeit_text"],
        starts_on=row["starts_on"],
        ends_at=row["ends_at"],
        activated_at=row["activated_at"],
        pause_requested_by=row["pause_requested_by"],
        paused_until=row["paused_until"],
        renewed_at=row["renewed_at"],
        renewed_from=row["renewed_from"],
    )


def _member(row: RowMapping) -> PactMemberRecord:
    return PactMemberRecord(
        pact_id=row["pact_id"],
        user_id=row["user_id"],
        joined_at=row["joined_at"],
        signed_at=row["signed_at"],
        weekly_target=row["weekly_target"],
        left_at=row["left_at"],
    )


def _invite(row: RowMapping) -> InviteRecord:
    return InviteRecord(
        id=row["id"],
        pact_id=row["pact_id"],
        code_hash=bytes(row["code_hash"]),
        issued_by=row["issued_by"],
        issued_at=row["issued_at"],
        expires_at=row["expires_at"],
        accepted_by=row["accepted_by"],
        accepted_at=row["accepted_at"],
    )


class SqlPactStore:
    """Implements ``cotraining.app.ports.PactStore`` on an open connection."""

    def __init__(self, connection: AsyncConnection) -> None:
        self._conn = connection

    async def _one_pact(self, statement: TextClause, pact_id: UUID) -> PactRecord | None:
        result = await self._conn.execute(statement, {"id": pact_id})
        row = result.mappings().one_or_none()
        return None if row is None else _pact(row)

    async def insert_pact(self, pact: PactRecord) -> None:
        await self._conn.execute(
            _INSERT_PACT,
            {
                "id": pact.id,
                "status": pact.status,
                "created_by": pact.created_by,
                "created_at": pact.created_at,
                "timezone": pact.timezone,
                "length_weeks": pact.length_weeks,
                "forfeit_text": pact.forfeit_text,
                "starts_on": pact.starts_on,
                "ends_at": pact.ends_at,
                "activated_at": pact.activated_at,
                "pause_requested_by": pact.pause_requested_by,
                "paused_until": pact.paused_until,
                "renewed_at": pact.renewed_at,
                "renewed_from": pact.renewed_from,
            },
        )

    async def get_pact(self, pact_id: UUID) -> PactRecord | None:
        return await self._one_pact(_GET_PACT, pact_id)

    async def lock_pact(self, pact_id: UUID) -> PactRecord | None:
        return await self._one_pact(_LOCK_PACT, pact_id)

    async def update_pact(self, pact: PactRecord) -> None:
        await self._conn.execute(
            _UPDATE_PACT,
            {
                "id": pact.id,
                "status": pact.status,
                "starts_on": pact.starts_on,
                "ends_at": pact.ends_at,
                "activated_at": pact.activated_at,
                "pause_requested_by": pact.pause_requested_by,
                "paused_until": pact.paused_until,
                "renewed_at": pact.renewed_at,
            },
        )

    async def insert_member(self, member: PactMemberRecord) -> None:
        try:
            await self._conn.execute(_INSERT_MEMBER, _member_params(member))
        except IntegrityError as err:
            if _is_unique_violation(err):
                raise PactMemberTaken("the user is already a member of the pact") from None
            raise

    async def members(self, pact_id: UUID) -> Sequence[PactMemberRecord]:
        result = await self._conn.execute(_MEMBERS, {"pact_id": pact_id})
        return [_member(row) for row in result.mappings().all()]

    async def find_membership(self, pact_id: UUID, user_id: UUID) -> PactMemberRecord | None:
        result = await self._conn.execute(_MEMBERSHIP, {"pact_id": pact_id, "user_id": user_id})
        row = result.mappings().one_or_none()
        return None if row is None else _member(row)

    async def update_member(self, member: PactMemberRecord) -> None:
        await self._conn.execute(_UPDATE_MEMBER, _member_params(member))

    async def list_pacts_for(self, user_id: UUID) -> Sequence[PactRecord]:
        result = await self._conn.execute(_PACTS_FOR, {"user_id": user_id})
        return [_pact(row) for row in result.mappings().all()]

    async def due_pacts(self, at: datetime) -> Sequence[PactRecord]:
        result = await self._conn.execute(_DUE, {"at": at})
        return [_pact(row) for row in result.mappings().all()]

    async def insert_invite(self, invite: InviteRecord) -> None:
        await self._conn.execute(
            _INSERT_INVITE,
            {
                "id": invite.id,
                "pact_id": invite.pact_id,
                "code_hash": invite.code_hash,
                "issued_by": invite.issued_by,
                "issued_at": invite.issued_at,
                "expires_at": invite.expires_at,
                "accepted_by": invite.accepted_by,
                "accepted_at": invite.accepted_at,
            },
        )

    async def find_invite(self, code_hash: bytes) -> InviteRecord | None:
        result = await self._conn.execute(_FIND_INVITE, {"code_hash": code_hash})
        row = result.mappings().one_or_none()
        return None if row is None else _invite(row)

    async def mark_invite_accepted(self, invite_id: UUID, user_id: UUID, at: datetime) -> bool:
        result = await self._conn.execute(
            _ACCEPT_INVITE, {"id": invite_id, "user_id": user_id, "at": at}
        )
        return result.one_or_none() is not None


def _member_params(member: PactMemberRecord) -> dict[str, object]:
    return {
        "pact_id": member.pact_id,
        "user_id": member.user_id,
        "joined_at": member.joined_at,
        "signed_at": member.signed_at,
        "weekly_target": member.weekly_target,
        "left_at": member.left_at,
    }
