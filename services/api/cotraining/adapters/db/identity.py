"""The identity projection in SQL: ``cotraining.app.ports.IdentityStore`` over one connection.

Every statement runs on the unit of work's connection, so the rows a command writes commit or
roll back with its one event (AC-X2, W3 decision 1). Plain ``text()`` statements with bound
parameters; no ORM. Runs as ``ct_api`` (``cotraining.adapters.db.grants``).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, LargeBinary, RowMapping, Uuid, bindparam, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

from cotraining.app.ports import (
    DeviceRecord,
    IdentityTaken,
    MagicLinkRecord,
    RefreshTokenRecord,
    UserRecord,
)

_TS = DateTime(timezone=True)
_UNIQUE_VIOLATION = "23505"
_PROFILE_COLUMNS = frozenset({"email", "display_name", "timezone", "locale"})

_USER_COLUMNS = (
    "u.id, u.email, u.display_name, u.timezone, u.locale, u.created_at, u.erasure_requested_at"
)
_REFRESH_COLUMNS = (
    "id, family_id, user_id, token_hash, issued_at, expires_at, family_expires_at, used_at, "
    "revoked_at"
)
_LINK_COLUMNS = "id, email, token_hash, issued_at, expires_at, consumed_at"
_DEVICE_COLUMNS = (
    "id, user_id, expo_push_token, platform, dual_capture, os_version, app_version, last_seen_at"
)

_FIND_USER_BY_IDENTITY = text(
    f"SELECT {_USER_COLUMNS} FROM users u JOIN auth_identities i ON i.user_id = u.id "  # noqa: S608 - constant column list
    "WHERE i.provider = :provider AND i.subject = :subject"
)
_GET_USER = text(f"SELECT {_USER_COLUMNS} FROM users u WHERE u.id = :id").bindparams(  # noqa: S608 - constant column list
    bindparam("id", type_=Uuid())
)
_INSERT_USER = text(
    "INSERT INTO users (id, email, display_name, timezone, locale, created_at) "
    "VALUES (:id, :email, :display_name, :timezone, :locale, :created_at)"
).bindparams(bindparam("id", type_=Uuid()), bindparam("created_at", type_=_TS))
_INSERT_IDENTITY = text(
    "INSERT INTO auth_identities (id, user_id, provider, subject, created_at) "
    "VALUES (:id, :user_id, :provider, :subject, :created_at)"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("user_id", type_=Uuid()),
    bindparam("created_at", type_=_TS),
)
_INSERT_REFRESH = text(
    f"INSERT INTO refresh_tokens ({_REFRESH_COLUMNS}) VALUES (:id, :family_id, :user_id, "  # noqa: S608 - constant column list
    ":token_hash, :issued_at, :expires_at, :family_expires_at, :used_at, :revoked_at)"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("family_id", type_=Uuid()),
    bindparam("user_id", type_=Uuid()),
    bindparam("token_hash", type_=LargeBinary()),
    bindparam("issued_at", type_=_TS),
    bindparam("expires_at", type_=_TS),
    bindparam("family_expires_at", type_=_TS),
    bindparam("used_at", type_=_TS),
    bindparam("revoked_at", type_=_TS),
)
_FIND_REFRESH = text(
    f"SELECT {_REFRESH_COLUMNS} FROM refresh_tokens WHERE token_hash = :token_hash"  # noqa: S608 - constant column list
).bindparams(bindparam("token_hash", type_=LargeBinary()))
_FAMILY_LIVE = text(
    "SELECT EXISTS (SELECT 1 FROM refresh_tokens WHERE family_id = :family_id "
    "AND revoked_at IS NULL)"
).bindparams(bindparam("family_id", type_=Uuid()))
_MARK_USED = text(
    "UPDATE refresh_tokens SET used_at = :at "
    "WHERE id = :id AND used_at IS NULL AND revoked_at IS NULL RETURNING id"
).bindparams(bindparam("id", type_=Uuid()), bindparam("at", type_=_TS))
_REVOKE_FAMILY = text(
    "UPDATE refresh_tokens SET revoked_at = :at "
    "WHERE family_id = :family_id AND revoked_at IS NULL RETURNING id"
).bindparams(bindparam("family_id", type_=Uuid()), bindparam("at", type_=_TS))
_INSERT_LINK = text(
    f"INSERT INTO magic_links ({_LINK_COLUMNS}) "  # noqa: S608 - constant column list
    "VALUES (:id, :email, :token_hash, :issued_at, :expires_at, :consumed_at)"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("token_hash", type_=LargeBinary()),
    bindparam("issued_at", type_=_TS),
    bindparam("expires_at", type_=_TS),
    bindparam("consumed_at", type_=_TS),
)
_FIND_LINK = text(
    f"SELECT {_LINK_COLUMNS} FROM magic_links WHERE token_hash = :token_hash"  # noqa: S608 - constant column list
).bindparams(bindparam("token_hash", type_=LargeBinary()))
_CONSUME_LINK = text(
    "UPDATE magic_links SET consumed_at = :at WHERE id = :id AND consumed_at IS NULL RETURNING id"
).bindparams(bindparam("id", type_=Uuid()), bindparam("at", type_=_TS))
# A push token belongs to one user: registering it again moves it (THREAT-MODEL T10).
_UPSERT_DEVICE = text(
    f"INSERT INTO devices ({_DEVICE_COLUMNS}) VALUES (:id, :user_id, :expo_push_token, "  # noqa: S608 - constant column list
    ":platform, :dual_capture, :os_version, :app_version, :last_seen_at) "
    "ON CONFLICT (expo_push_token) DO UPDATE SET user_id = EXCLUDED.user_id, "
    "platform = EXCLUDED.platform, dual_capture = EXCLUDED.dual_capture, "
    "os_version = EXCLUDED.os_version, app_version = EXCLUDED.app_version, "
    f"last_seen_at = EXCLUDED.last_seen_at RETURNING {_DEVICE_COLUMNS}"
).bindparams(
    bindparam("id", type_=Uuid()),
    bindparam("user_id", type_=Uuid()),
    bindparam("last_seen_at", type_=_TS),
)
_DELETE_DEVICE = text(
    "DELETE FROM devices WHERE id = :id AND user_id = :user_id RETURNING id"
).bindparams(bindparam("id", type_=Uuid()), bindparam("user_id", type_=Uuid()))
_LIST_DEVICES = text(
    f"SELECT {_DEVICE_COLUMNS} FROM devices WHERE user_id = :user_id ORDER BY id"  # noqa: S608 - constant column list
).bindparams(bindparam("user_id", type_=Uuid()))


def _user(row: RowMapping) -> UserRecord:
    return UserRecord(
        id=row["id"],
        email=row["email"],
        display_name=row["display_name"],
        timezone=row["timezone"],
        locale=row["locale"],
        created_at=row["created_at"],
        erasure_requested_at=row["erasure_requested_at"],
    )


def _refresh(row: RowMapping) -> RefreshTokenRecord:
    return RefreshTokenRecord(
        id=row["id"],
        family_id=row["family_id"],
        user_id=row["user_id"],
        token_hash=bytes(row["token_hash"]),
        issued_at=row["issued_at"],
        expires_at=row["expires_at"],
        family_expires_at=row["family_expires_at"],
        used_at=row["used_at"],
        revoked_at=row["revoked_at"],
    )


def _link(row: RowMapping) -> MagicLinkRecord:
    return MagicLinkRecord(
        id=row["id"],
        email=row["email"],
        token_hash=bytes(row["token_hash"]),
        issued_at=row["issued_at"],
        expires_at=row["expires_at"],
        consumed_at=row["consumed_at"],
    )


def _device(row: RowMapping) -> DeviceRecord:
    return DeviceRecord(
        id=row["id"],
        user_id=row["user_id"],
        expo_push_token=row["expo_push_token"],
        platform=row["platform"],
        dual_capture=row["dual_capture"],
        os_version=row["os_version"],
        app_version=row["app_version"],
        last_seen_at=row["last_seen_at"],
    )


def _is_unique_violation(err: IntegrityError) -> bool:
    """Whether the wrapped asyncpg error is SQLSTATE 23505, whichever attribute carries it."""
    for candidate in (err.orig, getattr(err.orig, "__cause__", None)):
        for attr in ("sqlstate", "pgcode"):
            if getattr(candidate, attr, None) == _UNIQUE_VIOLATION:
                return True
    return False


class SqlIdentityStore:
    """Implements ``cotraining.app.ports.IdentityStore`` on an open connection."""

    def __init__(self, connection: AsyncConnection) -> None:
        self._conn = connection

    async def find_user_by_identity(self, provider: str, subject: str) -> UserRecord | None:
        result = await self._conn.execute(
            _FIND_USER_BY_IDENTITY, {"provider": provider, "subject": subject}
        )
        row = result.mappings().one_or_none()
        return None if row is None else _user(row)

    async def get_user(self, user_id: UUID) -> UserRecord | None:
        row = (await self._conn.execute(_GET_USER, {"id": user_id})).mappings().one_or_none()
        return None if row is None else _user(row)

    async def insert_user(self, user: UserRecord) -> None:
        try:
            await self._conn.execute(
                _INSERT_USER,
                {
                    "id": user.id,
                    "email": user.email,
                    "display_name": user.display_name,
                    "timezone": user.timezone,
                    "locale": user.locale,
                    "created_at": user.created_at,
                },
            )
        except IntegrityError as err:
            # ux_users_email_lower: a concurrent sign-up took the address first (review F-m3).
            if _is_unique_violation(err):
                raise IdentityTaken("the address is already a user's") from None
            raise

    async def insert_identity(
        self, identity_id: UUID, user_id: UUID, provider: str, subject: str, created_at: datetime
    ) -> None:
        try:
            await self._conn.execute(
                _INSERT_IDENTITY,
                {
                    "id": identity_id,
                    "user_id": user_id,
                    "provider": provider,
                    "subject": subject,
                    "created_at": created_at,
                },
            )
        except IntegrityError as err:
            # uq_auth_identities_provider_subject: a concurrent first sign-in won (review F-m3).
            if _is_unique_violation(err):
                raise IdentityTaken("the identity is already a user's") from None
            raise

    async def update_profile(self, user_id: UUID, fields: Mapping[str, str]) -> None:
        unknown = set(fields) - _PROFILE_COLUMNS
        if unknown:
            raise ValueError(f"not a profile column: {sorted(unknown)}")
        if not fields:
            return
        names = sorted(fields)
        assignments = ", ".join(f"{name} = :{name}" for name in names)
        statement = text(f"UPDATE users SET {assignments} WHERE id = :id").bindparams(  # noqa: S608 - names checked against _PROFILE_COLUMNS
            bindparam("id", type_=Uuid())
        )
        await self._conn.execute(statement, {"id": user_id, **{n: fields[n] for n in names}})

    async def insert_refresh_token(self, record: RefreshTokenRecord) -> None:
        await self._conn.execute(
            _INSERT_REFRESH,
            {
                "id": record.id,
                "family_id": record.family_id,
                "user_id": record.user_id,
                "token_hash": record.token_hash,
                "issued_at": record.issued_at,
                "expires_at": record.expires_at,
                "family_expires_at": record.family_expires_at,
                "used_at": record.used_at,
                "revoked_at": record.revoked_at,
            },
        )

    async def find_refresh_token(self, token_hash: bytes) -> RefreshTokenRecord | None:
        result = await self._conn.execute(_FIND_REFRESH, {"token_hash": token_hash})
        row = result.mappings().one_or_none()
        return None if row is None else _refresh(row)

    async def family_has_live_token(self, family_id: UUID) -> bool:
        result = await self._conn.execute(_FAMILY_LIVE, {"family_id": family_id})
        return bool(result.scalar_one())

    async def mark_refresh_used(self, token_id: UUID, at: datetime) -> bool:
        result = await self._conn.execute(_MARK_USED, {"id": token_id, "at": at})
        return result.one_or_none() is not None

    async def revoke_family(self, family_id: UUID, at: datetime) -> int:
        result = await self._conn.execute(_REVOKE_FAMILY, {"family_id": family_id, "at": at})
        return len(result.all())

    async def insert_magic_link(self, record: MagicLinkRecord) -> None:
        await self._conn.execute(
            _INSERT_LINK,
            {
                "id": record.id,
                "email": record.email,
                "token_hash": record.token_hash,
                "issued_at": record.issued_at,
                "expires_at": record.expires_at,
                "consumed_at": record.consumed_at,
            },
        )

    async def find_magic_link(self, token_hash: bytes) -> MagicLinkRecord | None:
        result = await self._conn.execute(_FIND_LINK, {"token_hash": token_hash})
        row = result.mappings().one_or_none()
        return None if row is None else _link(row)

    async def consume_magic_link(self, link_id: UUID, at: datetime) -> bool:
        result = await self._conn.execute(_CONSUME_LINK, {"id": link_id, "at": at})
        return result.one_or_none() is not None

    async def upsert_device(self, record: DeviceRecord) -> DeviceRecord:
        result = await self._conn.execute(
            _UPSERT_DEVICE,
            {
                "id": record.id,
                "user_id": record.user_id,
                "expo_push_token": record.expo_push_token,
                "platform": record.platform,
                "dual_capture": record.dual_capture,
                "os_version": record.os_version,
                "app_version": record.app_version,
                "last_seen_at": record.last_seen_at,
            },
        )
        return _device(result.mappings().one())

    async def delete_device(self, user_id: UUID, device_id: UUID) -> bool:
        result = await self._conn.execute(_DELETE_DEVICE, {"id": device_id, "user_id": user_id})
        return result.one_or_none() is not None

    async def list_devices(self, user_id: UUID) -> Sequence[DeviceRecord]:
        result = await self._conn.execute(_LIST_DEVICES, {"user_id": user_id})
        return [_device(row) for row in result.mappings().all()]
