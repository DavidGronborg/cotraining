"""Test-only fakes for the application ports. Never imported by ``cotraining``."""

from __future__ import annotations

import copy
import random
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from types import TracebackType
from typing import TYPE_CHECKING, Self

from cotraining.app.ports import (
    DeviceRecord,
    IdentityTaken,
    InvalidProviderToken,
    MagicLinkRecord,
    RefreshTokenRecord,
    UserRecord,
    VerifiedIdentity,
)

if TYPE_CHECKING:
    from cotraining.app.events import NewEvent


class FixedClock:
    """A clock that always returns the instant it was given."""

    def __init__(self, at: datetime) -> None:
        if at.tzinfo is None:
            raise ValueError("FixedClock needs a timezone-aware datetime")
        self._at = at.astimezone(UTC)

    def now(self) -> datetime:
        return self._at


class SettableClock:
    """A clock a test moves forward by hand."""

    def __init__(self, at: datetime) -> None:
        if at.tzinfo is None:
            raise ValueError("SettableClock needs a timezone-aware datetime")
        self.at = at.astimezone(UTC)

    def now(self) -> datetime:
        return self.at

    def advance(self, delta: timedelta) -> None:
        self.at = self.at + delta


class SeededRandom:
    """A reproducible random source for tests; composition must never wire it (T7)."""

    def __init__(self, seed: int) -> None:
        self._rng = random.Random(seed)  # noqa: S311 - test-only, reproducibility is the point

    def randbelow(self, n: int) -> int:
        return self._rng.randrange(n)


class ConstraintViolation(Exception):
    """The in-memory store refused a write that a table constraint would refuse."""


@dataclass
class IdentityTables:
    """The in-memory identity rows."""

    users: dict[uuid.UUID, UserRecord] = field(default_factory=dict)
    identities: dict[tuple[str, str], uuid.UUID] = field(default_factory=dict)
    refresh: dict[uuid.UUID, RefreshTokenRecord] = field(default_factory=dict)
    links: dict[uuid.UUID, MagicLinkRecord] = field(default_factory=dict)
    devices: dict[uuid.UUID, DeviceRecord] = field(default_factory=dict)


class InMemoryIdentityStore:
    """``IdentityStore`` over dicts, with the tables' uniqueness rules. Tests only."""

    def __init__(self) -> None:
        self.tables = IdentityTables()

    def snapshot(self) -> IdentityTables:
        return copy.deepcopy(self.tables)

    def restore(self, saved: IdentityTables) -> None:
        self.tables = saved

    async def find_user_by_identity(self, provider: str, subject: str) -> UserRecord | None:
        user_id = self.tables.identities.get((provider, subject))
        return None if user_id is None else self.tables.users[user_id]

    async def get_user(self, user_id: uuid.UUID) -> UserRecord | None:
        return self.tables.users.get(user_id)

    async def insert_user(self, user: UserRecord) -> None:
        if user.id in self.tables.users:
            raise ConstraintViolation("users.id")
        if user.email is not None and any(
            u.email is not None and u.email.lower() == user.email.lower()
            for u in self.tables.users.values()
        ):
            raise IdentityTaken("users lower(email)")
        self.tables.users[user.id] = user

    async def insert_identity(
        self,
        identity_id: uuid.UUID,
        user_id: uuid.UUID,
        provider: str,
        subject: str,
        created_at: datetime,
    ) -> None:
        if (provider, subject) in self.tables.identities:
            raise IdentityTaken("auth_identities (provider, subject)")
        if user_id not in self.tables.users:
            raise ConstraintViolation("auth_identities.user_id")
        self.tables.identities[(provider, subject)] = user_id

    async def update_profile(self, user_id: uuid.UUID, fields: Mapping[str, str]) -> None:
        user = self.tables.users[user_id]
        self.tables.users[user_id] = replace(user, **dict(fields))  # type: ignore[arg-type]

    async def insert_refresh_token(self, record: RefreshTokenRecord) -> None:
        if any(r.token_hash == record.token_hash for r in self.tables.refresh.values()):
            raise ConstraintViolation("refresh_tokens.token_hash")
        self.tables.refresh[record.id] = record

    async def find_refresh_token(self, token_hash: bytes) -> RefreshTokenRecord | None:
        return next((r for r in self.tables.refresh.values() if r.token_hash == token_hash), None)

    async def family_has_live_token(self, family_id: uuid.UUID) -> bool:
        return any(
            r.family_id == family_id and r.revoked_at is None for r in self.tables.refresh.values()
        )

    async def mark_refresh_used(self, token_id: uuid.UUID, at: datetime) -> bool:
        row = self.tables.refresh[token_id]
        if row.used_at is not None or row.revoked_at is not None:
            return False
        self.tables.refresh[token_id] = replace(row, used_at=at)
        return True

    async def revoke_family(self, family_id: uuid.UUID, at: datetime) -> int:
        count = 0
        for key, row in list(self.tables.refresh.items()):
            if row.family_id == family_id and row.revoked_at is None:
                self.tables.refresh[key] = replace(row, revoked_at=at)
                count += 1
        return count

    async def insert_magic_link(self, record: MagicLinkRecord) -> None:
        if any(r.token_hash == record.token_hash for r in self.tables.links.values()):
            raise ConstraintViolation("magic_links.token_hash")
        self.tables.links[record.id] = record

    async def find_magic_link(self, token_hash: bytes) -> MagicLinkRecord | None:
        return next((r for r in self.tables.links.values() if r.token_hash == token_hash), None)

    async def consume_magic_link(self, link_id: uuid.UUID, at: datetime) -> bool:
        row = self.tables.links[link_id]
        if row.consumed_at is not None:
            return False
        self.tables.links[link_id] = replace(row, consumed_at=at)
        return True

    async def upsert_device(self, record: DeviceRecord) -> DeviceRecord:
        token = record.expo_push_token
        existing = next(
            (d for d in self.tables.devices.values() if d.expo_push_token == token), None
        )
        stored = record if existing is None else replace(record, id=existing.id)
        self.tables.devices[stored.id] = stored
        return stored

    async def delete_device(self, user_id: uuid.UUID, device_id: uuid.UUID) -> bool:
        device = self.tables.devices.get(device_id)
        if device is None or device.user_id != user_id:
            return False
        del self.tables.devices[device_id]
        return True

    async def list_devices(self, user_id: uuid.UUID) -> Sequence[DeviceRecord]:
        return sorted(
            (d for d in self.tables.devices.values() if d.user_id == user_id), key=lambda d: d.id
        )


class FakeUnitOfWork:
    """Records what ``run_command`` does with a unit of work; no database.

    ``identity`` is an in-memory store (shared when one is passed in) whose writes are undone
    unless the unit of work commits. ``log``, when given, collects every committed event, so a
    test can count events across the units of work of several commands.
    """

    def __init__(
        self,
        identity: InMemoryIdentityStore | None = None,
        log: list[NewEvent] | None = None,
    ) -> None:
        self.appended: list[tuple[NewEvent, datetime]] = []
        self.committed = False
        self.rolled_back = False
        self.entered = False
        self.exited = False
        self._next_seq = 1
        self._identity = identity if identity is not None else InMemoryIdentityStore()
        self._log = log
        self._saved: IdentityTables | None = None

    @property
    def identity(self) -> InMemoryIdentityStore:
        return self._identity

    async def __aenter__(self) -> Self:
        self.entered = True
        self._saved = self._identity.snapshot()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.exited = True
        if not self.committed:
            await self.rollback()

    async def append(self, event: NewEvent, occurred_at: datetime) -> int:
        self.appended.append((event, occurred_at))
        seq = self._next_seq
        self._next_seq += 1
        return seq

    async def commit(self) -> None:
        self.committed = True
        self._saved = None
        if self._log is not None:
            self._log.extend(event for event, _ in self.appended)

    async def rollback(self) -> None:
        self.rolled_back = True
        if self._saved is not None:
            self._identity.restore(self._saved)
            self._saved = None


class SequentialIds:
    """UUIDs from a counter, so tests can name the rows they expect."""

    def __init__(self, start: int = 1000) -> None:
        self._next = start

    def new_id(self) -> uuid.UUID:
        value = uuid.UUID(int=self._next)
        self._next += 1
        return value


class FakeProviderVerifier:
    """Maps synthetic ID-token strings to identities; anything else is invalid."""

    def __init__(self) -> None:
        self.known: dict[tuple[str, str], VerifiedIdentity] = {}

    def add(self, provider: str, credential: str, identity: VerifiedIdentity) -> None:
        self.known[(provider, credential)] = identity

    def verify(self, provider: str, id_token: str, nonce: str | None) -> VerifiedIdentity:
        found = self.known.get((provider, id_token))
        if found is None:
            raise InvalidProviderToken("synthetic credential not recognised")
        return found


@dataclass(frozen=True)
class SentLink:
    """One magic link the recording sender was asked to send."""

    to: str
    link: str
    link_id: uuid.UUID


class RecordingEmailSender:
    """Records each magic link so tests can follow it; sends nothing."""

    def __init__(self) -> None:
        self.sent: list[SentLink] = []

    def send_magic_link(self, *, to: str, link: str, link_id: uuid.UUID) -> None:
        self.sent.append(SentLink(to=to, link=link, link_id=link_id))
