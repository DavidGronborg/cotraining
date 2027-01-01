"""Test-only fakes for the application ports. Never imported by ``cotraining``."""

from __future__ import annotations

import asyncio
import copy
import random
import threading
import uuid
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, timedelta
from types import TracebackType
from typing import TYPE_CHECKING, Self

from cotraining.app.analytics import AnalyticsEvent
from cotraining.app.ports import (
    HOLD_USER,
    BlobInfo,
    BlobMissing,
    BlobTooLarge,
    BlockRecord,
    ChatItemRecord,
    DeviceRecord,
    ErasureRequestRecord,
    ErasureRequestTaken,
    ErasureResult,
    ExportData,
    ExportRecord,
    ForfeitEntryRecord,
    ForfeitRecord,
    IdentityTaken,
    InvalidProviderToken,
    InviteRecord,
    LegalHold,
    LegalHoldRecord,
    MagicLinkRecord,
    NewSnapMoment,
    NudgeRecord,
    OutboxMessage,
    OutboxRecord,
    PactMemberRecord,
    PactMemberTaken,
    PactRecord,
    PactWeekRecord,
    PlannedSessionRecord,
    PlanningMember,
    PlanningPact,
    PushMessage,
    PushOutcome,
    RefreshTokenRecord,
    ReportRecord,
    RescheduleRecord,
    RetentionCandidate,
    SignedUrl,
    SnapRecord,
    UserRecord,
    VerifiedIdentity,
    WeekPlanRecord,
)
from cotraining.app.retention.tick import asset_expired
from cotraining.app.stats.mapper import StoredEvent
from cotraining.domain.badges import BadgeAward, BadgeOwner
from cotraining.domain.game_facts import GameFact, SessionMissedFact, SessionVerifiedFact
from cotraining.domain.media_asset import MediaAssetState, MediaStatus
from cotraining.domain.snaps import SnapStatus, counts_toward_cap
from cotraining.domain.xp import XpEntry
from cotraining.settings import DEFAULTS, Settings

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


@dataclass
class PactTables:
    """The in-memory pact rows."""

    pacts: dict[uuid.UUID, PactRecord] = field(default_factory=dict)
    members: dict[tuple[uuid.UUID, uuid.UUID], PactMemberRecord] = field(default_factory=dict)
    invites: dict[uuid.UUID, InviteRecord] = field(default_factory=dict)


class InMemoryPactStore:
    """``PactStore`` over dicts, with the tables' uniqueness rules. Tests only.

    ``calls`` records each ``lock_pact`` as ``("lock_pact", pact_id)``; a test that needs the
    order of locks across stores gives the planning store the same list (W10 decision 17)."""

    def __init__(self) -> None:
        self.tables = PactTables()
        self.calls: list[tuple[str, uuid.UUID]] = []

    def snapshot(self) -> PactTables:
        return copy.deepcopy(self.tables)

    def restore(self, saved: PactTables) -> None:
        self.tables = saved

    async def insert_pact(self, pact: PactRecord) -> None:
        if pact.id in self.tables.pacts:
            raise ConstraintViolation("pacts.id")
        if pact.renewed_from is not None and any(
            p.renewed_from == pact.renewed_from for p in self.tables.pacts.values()
        ):
            raise ConstraintViolation("pacts.renewed_from")
        self.tables.pacts[pact.id] = pact

    async def get_pact(self, pact_id: uuid.UUID) -> PactRecord | None:
        return self.tables.pacts.get(pact_id)

    async def lock_pact(self, pact_id: uuid.UUID) -> PactRecord | None:
        self.calls.append(("lock_pact", pact_id))
        return self.tables.pacts.get(pact_id)

    async def update_pact(self, pact: PactRecord) -> None:
        if pact.id not in self.tables.pacts:
            raise ConstraintViolation("pacts.id")
        self.tables.pacts[pact.id] = pact

    async def insert_member(self, member: PactMemberRecord) -> None:
        key = (member.pact_id, member.user_id)
        if key in self.tables.members:
            raise PactMemberTaken("pact_members (pact_id, user_id)")
        if member.pact_id not in self.tables.pacts:
            raise ConstraintViolation("pact_members.pact_id")
        self.tables.members[key] = member

    async def members(self, pact_id: uuid.UUID) -> Sequence[PactMemberRecord]:
        rows = [m for m in self.tables.members.values() if m.pact_id == pact_id]
        return sorted(rows, key=lambda m: (m.joined_at, m.user_id))

    async def find_membership(
        self, pact_id: uuid.UUID, user_id: uuid.UUID
    ) -> PactMemberRecord | None:
        row = self.tables.members.get((pact_id, user_id))
        return None if row is None or row.left_at is not None else row

    async def update_member(self, member: PactMemberRecord) -> None:
        key = (member.pact_id, member.user_id)
        if key not in self.tables.members:
            raise ConstraintViolation("pact_members (pact_id, user_id)")
        self.tables.members[key] = member

    async def list_pacts_for(self, user_id: uuid.UUID) -> Sequence[PactRecord]:
        ids = {
            m.pact_id
            for m in self.tables.members.values()
            if m.user_id == user_id and m.left_at is None
        }
        return sorted((self.tables.pacts[i] for i in ids), key=lambda p: (p.created_at, p.id))

    async def due_pacts(self, at: datetime) -> Sequence[PactRecord]:
        due = [
            p
            for p in self.tables.pacts.values()
            if (p.status == "paused" and p.paused_until is not None and p.paused_until <= at)
            or (p.status == "active" and p.ends_at is not None and p.ends_at <= at)
        ]
        return sorted(due, key=lambda p: (p.created_at, p.id))

    async def insert_invite(self, invite: InviteRecord) -> None:
        if any(i.code_hash == invite.code_hash for i in self.tables.invites.values()):
            raise ConstraintViolation("invites.code_hash")
        self.tables.invites[invite.id] = invite

    async def find_invite(self, code_hash: bytes) -> InviteRecord | None:
        return next((i for i in self.tables.invites.values() if i.code_hash == code_hash), None)

    async def mark_invite_accepted(
        self, invite_id: uuid.UUID, user_id: uuid.UUID, at: datetime
    ) -> bool:
        row = self.tables.invites[invite_id]
        if row.accepted_by is not None:
            return False
        self.tables.invites[invite_id] = replace(row, accepted_by=user_id, accepted_at=at)
        return True


@dataclass
class PlanningTables:
    """The in-memory planning rows (revisions 0005 and 0006)."""

    weeks: dict[uuid.UUID, PactWeekRecord] = field(default_factory=dict)
    plans: dict[tuple[uuid.UUID, uuid.UUID], WeekPlanRecord] = field(default_factory=dict)
    sessions: dict[uuid.UUID, PlannedSessionRecord] = field(default_factory=dict)
    reschedules: dict[uuid.UUID, RescheduleRecord] = field(default_factory=dict)
    # Keyed by (pact_week_id, user_id): uq_forfeit_entries_week_member (W7).
    forfeits: dict[tuple[uuid.UUID, uuid.UUID], ForfeitEntryRecord] = field(default_factory=dict)


class InMemoryPlanningStore:
    """``PlanningStore`` over dicts, with the tables' keys and unique rules. Tests only.

    Pacts, members and users are read from the pact and identity stores it is given, so a test
    sets up a pact through ``PactService`` and plans on it.
    """

    def __init__(self, pacts: InMemoryPactStore, identity: InMemoryIdentityStore) -> None:
        self.tables = PlanningTables()
        self._pacts = pacts
        self._identity = identity
        # ``lock_open_weeks`` and ``live_sessions_of`` calls, in the pact store's list, so a test
        # reads one ordered log of the block's locks and reads (W10 decision 17).
        self.calls = pacts.calls

    def snapshot(self) -> PlanningTables:
        return copy.deepcopy(self.tables)

    def restore(self, saved: PlanningTables) -> None:
        self.tables = saved

    def _planning_pact(self, pact: PactRecord) -> PlanningPact:
        members = []
        for m in self._pacts.tables.members.values():
            if m.pact_id != pact.id or m.left_at is not None:
                continue
            user = self._identity.tables.users[m.user_id]
            members.append(
                PlanningMember(
                    id=m.user_id,
                    weekly_target=m.weekly_target,
                    display_name=user.display_name,
                    timezone=user.timezone,
                    locale=user.locale,
                )
            )
        return PlanningPact(
            id=pact.id,
            status=pact.status,
            timezone=pact.timezone,
            starts_on=pact.starts_on,
            ends_at=pact.ends_at,
            members=tuple(sorted(members, key=lambda m: m.id)),
            forfeit_text=pact.forfeit_text,
        )

    async def pact(self, pact_id: uuid.UUID) -> PlanningPact | None:
        found = self._pacts.tables.pacts.get(pact_id)
        return None if found is None else self._planning_pact(found)

    async def active_pacts(self) -> Sequence[PlanningPact]:
        active = [p for p in self._pacts.tables.pacts.values() if p.status == "active"]
        return [self._planning_pact(p) for p in sorted(active, key=lambda p: p.id)]

    async def pacts_with_week_closed_since(self, since: datetime) -> Sequence[PlanningPact]:
        closed = {
            w.pact_id
            for w in self.tables.weeks.values()
            if w.closed_at is not None and w.closed_at >= since
        }
        found = [
            p
            for p in self._pacts.tables.pacts.values()
            if p.status in ("active", "completed") and p.id in closed
        ]
        return [self._planning_pact(p) for p in sorted(found, key=lambda p: p.id)]

    async def ensure_week(self, week: PactWeekRecord) -> PactWeekRecord:
        found = await self.week(week.pact_id, week.week_start)
        if found is not None:
            return found
        if week.id in self.tables.weeks:
            raise ConstraintViolation("pact_weeks.id")
        if week.week_start.weekday() != 0:
            raise ConstraintViolation("ck_pact_weeks_monday")
        self.tables.weeks[week.id] = week
        return week

    async def lock_week(self, week_id: uuid.UUID) -> PactWeekRecord | None:
        return self.tables.weeks.get(week_id)

    async def lock_open_weeks(self, pact_id: uuid.UUID) -> Sequence[PactWeekRecord]:
        self.calls.append(("lock_open_weeks", pact_id))
        rows = [w for w in self.tables.weeks.values() if w.pact_id == pact_id]
        return sorted((w for w in rows if w.status == "locked"), key=lambda w: w.id)

    async def week(self, pact_id: uuid.UUID, week_start: date) -> PactWeekRecord | None:
        return next(
            (
                w
                for w in self.tables.weeks.values()
                if w.pact_id == pact_id and w.week_start == week_start
            ),
            None,
        )

    async def get_week(self, week_id: uuid.UUID) -> PactWeekRecord | None:
        return self.tables.weeks.get(week_id)

    async def set_week_status(self, week_id: uuid.UUID, status: str, locked_at: datetime) -> None:
        self.tables.weeks[week_id] = replace(
            self.tables.weeks[week_id], status=status, locked_at=locked_at
        )

    async def week_plans(self, week_id: uuid.UUID) -> Sequence[WeekPlanRecord]:
        rows = [p for p in self.tables.plans.values() if p.pact_week_id == week_id]
        return sorted(rows, key=lambda p: p.user_id)

    async def insert_week_plan(self, plan: WeekPlanRecord) -> None:
        key = (plan.pact_week_id, plan.user_id)
        if key in self.tables.plans:
            raise ConstraintViolation("week_plans_pkey")
        if not 0 <= plan.placed <= plan.target:
            raise ConstraintViolation("ck_week_plans_placed")
        self.tables.plans[key] = plan

    async def update_week_plan(self, plan: WeekPlanRecord) -> None:
        key = (plan.pact_week_id, plan.user_id)
        if key not in self.tables.plans:
            raise ConstraintViolation("week_plans_pkey")
        self.tables.plans[key] = plan

    async def sessions(
        self, week_id: uuid.UUID, user_id: uuid.UUID | None = None
    ) -> Sequence[PlannedSessionRecord]:
        rows = [
            s
            for s in self.tables.sessions.values()
            if s.pact_week_id == week_id
            and s.rescue_of is None
            and (user_id is None or s.user_id == user_id)
        ]
        return sorted(rows, key=lambda s: (s.slot_start_at, s.id))

    async def rescue_sessions(self, week_id: uuid.UUID) -> Sequence[PlannedSessionRecord]:
        rows = [
            s
            for s in self.tables.sessions.values()
            if s.pact_week_id == week_id and s.rescue_of is not None
        ]
        return sorted(rows, key=lambda s: (s.slot_start_at, s.id))

    async def insert_session(self, session: PlannedSessionRecord) -> None:
        if session.id in self.tables.sessions:
            raise ConstraintViolation("planned_sessions.id")
        if session.rescue_of is not None and any(
            s.rescue_of == session.rescue_of for s in self.tables.sessions.values()
        ):
            raise ConstraintViolation("uq_planned_sessions_rescue")
        # uq_planned_sessions_day is a partial unique index over planned sessions (0007).
        if session.rescue_of is None and any(
            s.rescue_of is None
            and s.pact_week_id == session.pact_week_id
            and s.user_id == session.user_id
            and s.scheduled_day == session.scheduled_day
            for s in self.tables.sessions.values()
        ):
            raise ConstraintViolation("uq_planned_sessions_day")
        self.tables.sessions[session.id] = session

    async def delete_sessions(self, week_id: uuid.UUID, user_id: uuid.UUID) -> int:
        doomed = [
            s.id
            for s in self.tables.sessions.values()
            if s.pact_week_id == week_id and s.user_id == user_id
        ]
        if any(r.planned_session_id in doomed for r in self.tables.reschedules.values()):
            raise ConstraintViolation("reschedule_requests.planned_session_id")
        for session_id in doomed:
            del self.tables.sessions[session_id]
        return len(doomed)

    async def session(self, session_id: uuid.UUID) -> PlannedSessionRecord | None:
        return self.tables.sessions.get(session_id)

    async def move_session(
        self,
        session_id: uuid.UUID,
        slot_start_at: datetime,
        scheduled_day: date,
        rescheduled_from: datetime,
    ) -> None:
        row = self.tables.sessions[session_id]
        if row.rescue_of is None and any(
            s.id != session_id
            and s.rescue_of is None
            and s.pact_week_id == row.pact_week_id
            and s.user_id == row.user_id
            and s.scheduled_day == scheduled_day
            for s in self.tables.sessions.values()
        ):
            raise ConstraintViolation("uq_planned_sessions_day")
        self.tables.sessions[session_id] = replace(
            row,
            slot_start_at=slot_start_at,
            scheduled_day=scheduled_day,
            rescheduled_from=rescheduled_from,
        )

    async def reschedules(self, session_ids: Sequence[uuid.UUID]) -> Sequence[RescheduleRecord]:
        wanted = set(session_ids)
        rows = [r for r in self.tables.reschedules.values() if r.planned_session_id in wanted]
        return sorted(rows, key=lambda r: (r.requested_at, r.id))

    async def insert_reschedule(self, request: RescheduleRecord) -> None:
        if request.id in self.tables.reschedules:
            raise ConstraintViolation("reschedule_requests.id")
        self.tables.reschedules[request.id] = request

    async def answer_reschedule(
        self,
        request_id: uuid.UUID,
        status: str,
        responded_by: uuid.UUID,
        responded_at: datetime,
    ) -> None:
        row = self.tables.reschedules[request_id]
        self.tables.reschedules[request_id] = replace(
            row, status=status, responded_by=responded_by, responded_at=responded_at
        )

    # --- check-in (W7, revision 0006) ----------------------------------------------------------

    async def update_session_progress(self, session: PlannedSessionRecord) -> None:
        row = self.tables.sessions[session.id]
        self.tables.sessions[session.id] = replace(
            row,
            status=session.status,
            started_at=session.started_at,
            ended_at=session.ended_at,
            missed_at=session.missed_at,
            missed_reason=session.missed_reason,
            reproof_count=session.reproof_count,
            check_in_mode=session.check_in_mode,
            snap_count=session.snap_count,
            verdict_source=session.verdict_source,
            verified_by=session.verified_by,
            verified_at=session.verified_at,
            dispute_reason=session.dispute_reason,
            disputed_at=session.disputed_at,
            planned_minutes=session.planned_minutes,
        )

    def _active_pact(self, pact_id: uuid.UUID) -> bool:
        pact = self._pacts.tables.pacts.get(pact_id)
        return pact is not None and pact.status == "active"

    async def locked_weeks(self) -> Sequence[PactWeekRecord]:
        rows = [
            w
            for w in self.tables.weeks.values()
            if w.status == "locked" and self._active_pact(w.pact_id)
        ]
        return sorted(rows, key=lambda w: (w.week_start, w.id))

    async def open_sessions(self, statuses: Sequence[str]) -> Sequence[PlannedSessionRecord]:
        weeks = {w.id for w in await self.locked_weeks()}
        wanted = set(statuses)
        rows = [
            s
            for s in self.tables.sessions.values()
            if s.pact_week_id in weeks and s.status in wanted
        ]
        return sorted(rows, key=lambda s: (s.slot_start_at, s.id))

    async def pact_weeks(self, pact_id: uuid.UUID) -> Sequence[PactWeekRecord]:
        rows = [w for w in self.tables.weeks.values() if w.pact_id == pact_id]
        return sorted(rows, key=lambda w: w.week_start)

    async def close_week(
        self, week_id: uuid.UUID, status: str, closed_at: datetime, streak_after: int
    ) -> None:
        if streak_after < 0:
            raise ConstraintViolation("ck_pact_weeks_closed")
        self.tables.weeks[week_id] = replace(
            self.tables.weeks[week_id],
            status=status,
            closed_at=closed_at,
            streak_after=streak_after,
        )

    async def insert_forfeit(self, entry: ForfeitEntryRecord) -> None:
        key = (entry.pact_week_id, entry.user_id)
        if key in self.tables.forfeits:
            raise ConstraintViolation("uq_forfeit_entries_week_member")
        self.tables.forfeits[key] = entry

    async def forfeits(self, week_id: uuid.UUID) -> Sequence[ForfeitEntryRecord]:
        rows = [f for f in self.tables.forfeits.values() if f.pact_week_id == week_id]
        return sorted(rows, key=lambda f: f.user_id)

    async def has_live_session(self, pact_id: uuid.UUID) -> bool:
        weeks = {w.id for w in self.tables.weeks.values() if w.pact_id == pact_id}
        return any(
            s.pact_week_id in weeks and s.status == "live" for s in self.tables.sessions.values()
        )

    async def live_sessions_of(self, pact_id: uuid.UUID) -> Sequence[PlannedSessionRecord]:
        self.calls.append(("live_sessions_of", pact_id))
        weeks = {w.id for w in self.tables.weeks.values() if w.pact_id == pact_id}
        rows = [
            s
            for s in self.tables.sessions.values()
            if s.pact_week_id in weeks and s.status == "live"
        ]
        return sorted(rows, key=lambda s: s.id)


@dataclass
class TrustTables:
    """The in-memory trust rows (revision 0009, W10)."""

    reports: dict[uuid.UUID, ReportRecord] = field(default_factory=dict)
    blocks: dict[tuple[uuid.UUID, uuid.UUID], BlockRecord] = field(default_factory=dict)
    holds: dict[uuid.UUID, LegalHoldRecord] = field(default_factory=dict)


class InMemoryTrustStore:
    """``TrustStore`` over dicts, with the tables' keys and partial unique rules. Tests only."""

    def __init__(self) -> None:
        self.tables = TrustTables()

    def snapshot(self) -> TrustTables:
        return copy.deepcopy(self.tables)

    def restore(self, saved: TrustTables) -> None:
        self.tables = saved

    async def insert_report(self, report: ReportRecord) -> bool:
        if report.id in self.tables.reports:
            raise ConstraintViolation("reports.id")
        if report.status == "open" and await self.find_open_report(
            report.reporter_id, report.target_kind, report.target_id, report.reason
        ):
            return False  # ux_reports_open_target: ON CONFLICT DO NOTHING
        self.tables.reports[report.id] = report
        return True

    async def find_open_report(
        self, reporter_id: uuid.UUID, target_kind: str, target_id: uuid.UUID, reason: str
    ) -> ReportRecord | None:
        return next(
            (
                r
                for r in self.tables.reports.values()
                if (r.reporter_id, r.target_kind, r.target_id, r.reason, r.status)
                == (reporter_id, target_kind, target_id, reason, "open")
            ),
            None,
        )

    async def report(self, report_id: uuid.UUID) -> ReportRecord | None:
        return self.tables.reports.get(report_id)

    async def lock_report(self, report_id: uuid.UUID) -> ReportRecord | None:
        return self.tables.reports.get(report_id)

    async def queue(self) -> Sequence[ReportRecord]:
        rows = list(self.tables.reports.values())
        opened = sorted((r for r in rows if r.status == "open"), key=lambda r: (r.due_at, r.id))
        closed = sorted(
            (r for r in rows if r.status != "open"),
            key=lambda r: (-(r.closed_at or r.created_at).timestamp(), r.id),
        )
        return [*opened, *closed]

    async def close_report(self, report: ReportRecord) -> None:
        if report.id not in self.tables.reports:
            raise ConstraintViolation("reports.id")
        closed = report.closed_at is not None
        if (report.status == "closed") != closed or (report.outcome is not None) != closed:
            raise ConstraintViolation("ck_reports_closed")
        self.tables.reports[report.id] = report

    async def insert_block(self, block: BlockRecord) -> bool:
        if block.blocker_id == block.blocked_id:
            raise ConstraintViolation("ck_blocks_not_self")
        key = (block.blocker_id, block.blocked_id)
        if key in self.tables.blocks:
            return False
        self.tables.blocks[key] = block
        return True

    async def blocked_between(self, a: uuid.UUID, b: uuid.UUID) -> bool:
        return (a, b) in self.tables.blocks or (b, a) in self.tables.blocks

    async def find_block(self, blocker_id: uuid.UUID, blocked_id: uuid.UUID) -> BlockRecord | None:
        return self.tables.blocks.get((blocker_id, blocked_id))

    async def insert_hold(self, hold: LegalHoldRecord) -> bool:
        if hold.id in self.tables.holds:
            raise ConstraintViolation("legal_holds.id")
        if hold.report_id not in self.tables.reports:
            raise ConstraintViolation("legal_holds.report_id")
        if await self.active_hold(hold.subject_kind, hold.subject_id) is not None:
            return False
        self.tables.holds[hold.id] = hold
        return True

    async def active_hold(self, subject_kind: str, subject_id: uuid.UUID) -> LegalHoldRecord | None:
        return next(
            (
                h
                for h in self.tables.holds.values()
                if (h.subject_kind, h.subject_id) == (subject_kind, subject_id)
                and h.released_at is None
            ),
            None,
        )

    async def active_holds(self) -> Sequence[LegalHoldRecord]:
        rows = [h for h in self.tables.holds.values() if h.released_at is None]
        return sorted(rows, key=lambda h: h.id)

    async def release_hold(self, hold: LegalHoldRecord) -> None:
        if hold.id not in self.tables.holds:
            raise ConstraintViolation("legal_holds.id")
        self.tables.holds[hold.id] = hold


@dataclass
class ChatTables:
    """The in-memory timeline items (revision 0014, W12a) and the next ``seq``."""

    items: dict[uuid.UUID, ChatItemRecord] = field(default_factory=dict)
    next_seq: int = 1


class InMemoryChatStore:
    """``ChatStore`` over a dict, with the table's keys, the one-reaction-per-code rule and the
    same-pact rule of the composite foreign key. ``seq`` counts up like the identity column, and
    a rolled-back unit gives its numbers back (the database does not; no test relies on gaps).
    Tests only."""

    def __init__(self) -> None:
        self.tables = ChatTables()

    def snapshot(self) -> ChatTables:
        return copy.deepcopy(self.tables)

    def restore(self, saved: ChatTables) -> None:
        self.tables = saved

    def _next_seq(self) -> int:
        seq = self.tables.next_seq
        self.tables.next_seq = seq + 1
        return seq

    async def insert_message(
        self, item_id: uuid.UUID, pact_id: uuid.UUID, actor_id: uuid.UUID, body: str, at: datetime
    ) -> ChatItemRecord:
        if item_id in self.tables.items:
            raise ConstraintViolation("timeline_items.id")
        item = ChatItemRecord(
            id=item_id,
            seq=self._next_seq(),
            pact_id=pact_id,
            actor_id=actor_id,
            kind="message",
            ref_id=None,
            body=body,
            reaction=None,
            created_at=at,
        )
        self.tables.items[item_id] = item
        return item

    async def insert_reaction(
        self,
        item_id: uuid.UUID,
        pact_id: uuid.UUID,
        actor_id: uuid.UUID,
        ref_id: uuid.UUID,
        code: str,
        at: datetime,
    ) -> ChatItemRecord | None:
        if item_id in self.tables.items:
            raise ConstraintViolation("timeline_items.id")
        target = self.tables.items.get(ref_id)
        if target is None or target.pact_id != pact_id:
            raise ConstraintViolation("fk_timeline_items_ref")
        if await self.find_reaction(ref_id, actor_id, code) is not None:
            return None  # ux_timeline_items_reaction: ON CONFLICT DO NOTHING
        item = ChatItemRecord(
            id=item_id,
            seq=self._next_seq(),
            pact_id=pact_id,
            actor_id=actor_id,
            kind="reaction",
            ref_id=ref_id,
            body=None,
            reaction=code,
            created_at=at,
        )
        self.tables.items[item_id] = item
        return item

    async def find_reaction(
        self, ref_id: uuid.UUID, actor_id: uuid.UUID, code: str
    ) -> ChatItemRecord | None:
        wanted = ("reaction", ref_id, actor_id, code)
        return next(
            (
                i
                for i in self.tables.items.values()
                if (i.kind, i.ref_id, i.actor_id, i.reaction) == wanted
            ),
            None,
        )

    async def get(self, item_id: uuid.UUID) -> ChatItemRecord | None:
        return self.tables.items.get(item_id)

    async def page(
        self,
        pact_id: uuid.UUID,
        *,
        before_seq: int | None,
        after_seq: int | None,
        limit: int,
    ) -> Sequence[ChatItemRecord]:
        mine = sorted(
            (i for i in self.tables.items.values() if i.pact_id == pact_id), key=lambda i: i.seq
        )
        if after_seq is not None:
            return [i for i in mine if i.seq > after_seq][:limit]
        below = [i for i in mine if before_seq is None or i.seq < before_seq]
        return below[-limit:] if limit > 0 else []

    def erase_bodies(self, user_id: uuid.UUID) -> None:
        """Clear the user's message bodies, as the erasure statement does (W12a)."""
        for item_id, item in list(self.tables.items.items()):
            if item.actor_id == user_id and item.kind == "message":
                self.tables.items[item_id] = replace(item, body=None)


@dataclass
class StatsTables:
    """The in-memory game projection rows (revision 0007) and the ledger's settle columns."""

    facts: dict[int, GameFact] = field(default_factory=dict)
    xp: dict[str, tuple[XpEntry, ...]] = field(default_factory=dict)
    badges: dict[tuple[str, str], tuple[BadgeAward, ...]] = field(default_factory=dict)
    # forfeit_entries.settled_at and settled_by, by entry id; the rows are the planning store's.
    settled: dict[uuid.UUID, tuple[datetime, uuid.UUID]] = field(default_factory=dict)


class InMemoryStatsStore:
    """``StatsStore`` over dicts. Tests only.

    ``insert_fact`` is idempotent by ``seq`` as ``ON CONFLICT (seq) DO NOTHING``; the locks are
    recorded no-ops (one event loop, no interleaving inside a unit). The forfeit ledger reads the
    planning store's ``forfeit_entries`` rows it is given and keeps the settle columns itself."""

    def __init__(
        self, planning: InMemoryPlanningStore | None = None, settings: Settings = DEFAULTS
    ) -> None:
        self.tables = StatsTables()
        self._planning = planning
        self._settings = settings
        self.locks: list[str] = []

    @property
    def settings(self) -> Settings:
        return self._settings

    def snapshot(self) -> StatsTables:
        return copy.deepcopy(self.tables)

    def restore(self, saved: StatsTables) -> None:
        self.tables = saved

    def rows(self) -> tuple[object, object, object]:
        """The three projection tables as sorted rows, for a replay-equals-live comparison."""
        facts = sorted(self.tables.facts.items())
        xp = sorted(
            (
                (p, e.kind.value, e.subject_id, e.xp, e.earned_by or "")
                for p, es in self.tables.xp.items()
                for e in es
            )
        )
        badges = sorted(
            (a.badge.value, a.owner_kind.value, a.owner_id, a.at, a.seq)
            for awards in self.tables.badges.values()
            for a in awards
        )
        return [f for _, f in facts], xp, badges

    async def lock_replay(self) -> None:
        self.locks.append("replay")

    async def lock_projection(self) -> None:
        self.locks.append("projection")

    async def lock_pact(self, pact_id: str) -> None:
        self.locks.append(f"pact:{pact_id}")

    async def lock_user(self, user_id: str) -> None:
        self.locks.append(f"user:{user_id}")

    async def insert_fact(self, fact: GameFact) -> bool:
        if fact.seq in self.tables.facts:
            return False
        self.tables.facts[fact.seq] = fact
        return True

    async def facts_for_pact(self, pact_id: str) -> Sequence[GameFact]:
        return [f for _, f in sorted(self.tables.facts.items()) if f.pact_id == pact_id]

    async def facts_for_user(self, user_id: str) -> Sequence[GameFact]:
        def touches(f: GameFact) -> bool:
            if isinstance(f, SessionVerifiedFact):
                return user_id in (f.owner_id, f.verifier_id)
            return isinstance(f, SessionMissedFact) and f.owner_id == user_id

        return [f for _, f in sorted(self.tables.facts.items()) if touches(f)]

    async def replace_xp(self, pact_id: str, entries: Sequence[XpEntry]) -> None:
        keys = [(e.kind, e.subject_id) for e in entries]
        if len(keys) != len(set(keys)):
            raise ConstraintViolation("pk_xp_entries")
        if entries:
            self.tables.xp[pact_id] = tuple(entries)
        else:
            self.tables.xp.pop(pact_id, None)

    def _replace_badges(
        self, owner_kind: BadgeOwner, owner_id: str, awards: Sequence[BadgeAward]
    ) -> None:
        key = (owner_kind.value, owner_id)
        if awards:
            self.tables.badges[key] = tuple(awards)
        else:
            self.tables.badges.pop(key, None)

    async def replace_pact_badges(self, pact_id: str, awards: Sequence[BadgeAward]) -> None:
        self._replace_badges(BadgeOwner.PACT, pact_id, awards)

    async def replace_user_badges(self, user_id: str, awards: Sequence[BadgeAward]) -> None:
        self._replace_badges(BadgeOwner.USER, user_id, awards)

    async def xp_entries(self, pact_id: str) -> Sequence[XpEntry]:
        return sorted(self.tables.xp.get(pact_id, ()), key=lambda e: (e.kind, e.subject_id))

    async def badges(self, owner_kind: str, owner_ids: Sequence[str]) -> Sequence[BadgeAward]:
        found = [
            a
            for (kind, owner), awards in self.tables.badges.items()
            if kind == owner_kind and owner in owner_ids
            for a in awards
        ]
        return sorted(found, key=lambda a: (a.owner_id, a.badge.value))

    def _record(self, entry: ForfeitEntryRecord) -> ForfeitRecord:
        settled = self.tables.settled.get(entry.id)
        return ForfeitRecord(
            id=entry.id,
            pact_id=entry.pact_id,
            pact_week_id=entry.pact_week_id,
            user_id=entry.user_id,
            creditor_id=entry.creditor_id,
            forfeit_text=entry.forfeit_text,
            created_at=entry.created_at,
            settled_at=None if settled is None else settled[0],
            settled_by=None if settled is None else settled[1],
        )

    def _entries(self) -> list[ForfeitEntryRecord]:
        return [] if self._planning is None else list(self._planning.tables.forfeits.values())

    async def forfeits(self, pact_id: uuid.UUID) -> Sequence[ForfeitRecord]:
        rows = [self._record(e) for e in self._entries() if e.pact_id == pact_id]
        return sorted(rows, key=lambda r: (r.created_at, r.user_id))

    async def forfeit(self, entry_id: uuid.UUID) -> ForfeitRecord | None:
        found = [e for e in self._entries() if e.id == entry_id]
        return self._record(found[0]) if found else None

    async def settle_forfeit(self, entry_id: uuid.UUID, by: uuid.UUID, at: datetime) -> bool:
        if entry_id in self.tables.settled or not any(e.id == entry_id for e in self._entries()):
            return False
        self.tables.settled[entry_id] = (at, by)
        return True

    async def clear(self) -> None:
        self.tables.facts.clear()
        self.tables.xp.clear()
        self.tables.badges.clear()


class InMemoryEventLog:
    """``domain_events`` for the fakes: one ``seq`` source shared by every unit of work given it,
    and the committed rows as the replay reads them. ``seq`` has gaps on rollback, as a
    PostgreSQL identity does."""

    def __init__(self) -> None:
        self._next = 1
        self.rows: list[StoredEvent] = []

    def next_seq(self) -> int:
        seq = self._next
        self._next += 1
        return seq


@dataclass(frozen=True, slots=True)
class OutboxRow:
    """An in-memory ``notification_outbox`` row: the enqueued message and its delivery state."""

    message: OutboxMessage
    send_after: datetime
    attempts: int = 0
    sent_at: datetime | None = None
    last_error: str | None = None
    given_up_at: datetime | None = None

    def record(self) -> OutboxRecord:
        m = self.message
        return OutboxRecord(
            id=m.id,
            user_id=m.user_id,
            kind=m.kind,
            payload=dict(m.payload),
            send_after=self.send_after,
            attempts=self.attempts,
            sent_at=self.sent_at,
            last_error=self.last_error,
            given_up_at=self.given_up_at,
        )


@dataclass
class OutboxTables:
    """The in-memory outbox rows and their unique dedupe-key index."""

    rows: dict[uuid.UUID, OutboxRow] = field(default_factory=dict)
    by_key: dict[str, uuid.UUID] = field(default_factory=dict)


class InMemoryOutboxStore:
    """``OutboxStore`` over dicts, with the table's unique dedupe key. Tests only.

    ``devices`` maps a user to the push tokens the drain reads; ``claimed`` holds the rows an open
    ``InMemoryOutboxDrainUnit`` has locked, so two open units claim disjoint rows.
    """

    def __init__(self) -> None:
        self.tables = OutboxTables()
        self.devices: dict[uuid.UUID, list[str]] = {}
        self.claimed: set[uuid.UUID] = set()

    def snapshot(self) -> OutboxTables:
        return copy.deepcopy(self.tables)

    def restore(self, saved: OutboxTables) -> None:
        self.tables = saved

    @property
    def rows(self) -> list[OutboxRow]:
        return sorted(self.tables.rows.values(), key=lambda r: (r.send_after, r.message.id))

    async def insert(self, message: OutboxMessage) -> bool:
        if message.id in self.tables.rows:
            raise ConstraintViolation("notification_outbox.id")
        if message.dedupe_key in self.tables.by_key:
            return False
        self.tables.rows[message.id] = OutboxRow(message=message, send_after=message.send_after)
        self.tables.by_key[message.dedupe_key] = message.id
        return True

    async def count_kind(self, user_id: uuid.UUID, kind: str) -> int:
        return sum(
            1
            for r in self.tables.rows.values()
            if r.message.user_id == user_id and r.message.kind == kind
        )


@dataclass
class NudgeTables:
    """The in-memory ``partner_nudges`` rows (W12a)."""

    rows: dict[uuid.UUID, NudgeRecord] = field(default_factory=dict)


class InMemoryNudgeStore:
    """``NudgeStore`` over a dict, with revision 0013's one-call-out-per-session index."""

    def __init__(self) -> None:
        self.tables = NudgeTables()

    def snapshot(self) -> NudgeTables:
        return copy.deepcopy(self.tables)

    def restore(self, saved: NudgeTables) -> None:
        self.tables = saved

    @property
    def rows(self) -> list[NudgeRecord]:
        return sorted(self.tables.rows.values(), key=lambda r: (r.created_at, r.id))

    async def insert(self, record: NudgeRecord) -> bool:
        if record.id in self.tables.rows:
            raise ConstraintViolation("partner_nudges.id")
        if record.kind == "call_out" and any(
            r.kind == "call_out" and r.session_id == record.session_id
            for r in self.tables.rows.values()
        ):
            return False
        self.tables.rows[record.id] = record
        return True

    async def count_sent(
        self, sender_id: uuid.UUID, recipient_id: uuid.UUID, local_day: date
    ) -> int:
        return sum(
            1
            for r in self.tables.rows.values()
            if r.kind == "nudge"
            and r.sender_id == sender_id
            and r.recipient_id == recipient_id
            and r.local_day == local_day
        )

    async def called_out(self, session_id: uuid.UUID) -> bool:
        return any(
            r.kind == "call_out" and r.session_id == session_id for r in self.tables.rows.values()
        )


class InMemoryOutboxDrainUnit:
    """``OutboxDrainUnit`` over an ``InMemoryOutboxStore``: marks apply on ``commit`` only."""

    def __init__(self, store: InMemoryOutboxStore) -> None:
        self._store = store
        self._claimed: set[uuid.UUID] = set()
        self._pending: dict[uuid.UUID, OutboxRow] = {}
        self.committed = False

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._pending.clear()
        self._store.claimed -= self._claimed
        self._claimed.clear()

    async def claim_next(self, at: datetime) -> OutboxRecord | None:
        due = [
            r
            for r in self._store.rows
            if r.sent_at is None
            and r.given_up_at is None
            and r.send_after <= at
            and r.message.id not in self._store.claimed
        ]
        if not due:
            return None
        row = due[0]
        self._store.claimed.add(row.message.id)
        self._claimed.add(row.message.id)
        return row.record()

    async def claim(self, record_id: uuid.UUID) -> OutboxRecord | None:
        row = self._store.tables.rows.get(record_id)
        if (
            row is None
            or row.sent_at is not None
            or row.given_up_at is not None
            or record_id in self._store.claimed
        ):
            return None
        self._store.claimed.add(record_id)
        self._claimed.add(record_id)
        return row.record()

    async def push_tokens(self, user_id: uuid.UUID) -> Sequence[str]:
        return sorted(self._store.devices.get(user_id, []))

    def _current(self, record_id: uuid.UUID) -> OutboxRow:
        if record_id not in self._claimed:
            raise ConstraintViolation("notification_outbox: row not claimed by this unit")
        return self._pending.get(record_id, self._store.tables.rows[record_id])

    async def mark_sent(self, record_id: uuid.UUID, at: datetime, attempts: int) -> None:
        row = self._current(record_id)
        self._pending[record_id] = replace(row, sent_at=at, attempts=attempts)

    async def mark_held(self, record_id: uuid.UUID, send_after: datetime) -> None:
        row = self._current(record_id)
        self._pending[record_id] = replace(row, send_after=send_after)

    async def mark_retry(
        self, record_id: uuid.UUID, attempts: int, send_after: datetime, error: str
    ) -> None:
        row = self._current(record_id)
        self._pending[record_id] = replace(
            row, attempts=attempts, send_after=send_after, last_error=error
        )

    async def mark_given_up(
        self, record_id: uuid.UUID, at: datetime, attempts: int, error: str
    ) -> None:
        row = self._current(record_id)
        self._pending[record_id] = replace(row, given_up_at=at, attempts=attempts, last_error=error)

    async def commit(self) -> None:
        self._store.tables.rows.update(self._pending)
        self._pending.clear()
        self.committed = True


class RecordingPushSender:
    """A ``PushSender`` that records every message; no network. Tests only.

    ``script`` is consumed one entry per message: an outcome is that message's, an exception
    fails the whole ``send_many`` call once the call's entries are consumed (W14c). Once it is
    empty every message is ``delivered``. ``calls`` records each call's batch size.
    """

    def __init__(self, script: Sequence[PushOutcome | Exception] = ()) -> None:
        self.sent: list[PushMessage] = []
        self.calls: list[int] = []
        self.script: list[PushOutcome | Exception] = list(script)

    async def send_many(self, messages: Sequence[PushMessage]) -> Sequence[PushOutcome]:
        self.sent.extend(messages)
        self.calls.append(len(messages))
        steps = [self.script.pop(0) if self.script else PushOutcome.delivered for _ in messages]
        for step in steps:
            if isinstance(step, Exception):
                raise step
        return [step for step in steps if isinstance(step, PushOutcome)]


class FakeLiveSessions:
    """A ``LiveSessionProbe`` a test sets per pact."""

    def __init__(self) -> None:
        self.live: set[uuid.UUID] = set()

    async def is_live(self, pact_id: uuid.UUID) -> bool:
        return pact_id in self.live


class InMemorySnapMomentStore:
    """``SnapMomentStore`` over a dict keyed by ``(session_id, seq)``, the table's unique key.
    Tests only.

    The port is write-only (W12a); ``drawn`` is the test's own window on the stored instants,
    which no ``cotraining`` code has. ``snapshot`` copies the dict shallowly: a ``SecretInstant``
    refuses ``deepcopy``, and the stored moments are frozen.
    """

    def __init__(self) -> None:
        self.rows: dict[tuple[uuid.UUID, int], NewSnapMoment] = {}

    def snapshot(self) -> dict[tuple[uuid.UUID, int], NewSnapMoment]:
        return dict(self.rows)

    def restore(self, saved: dict[tuple[uuid.UUID, int], NewSnapMoment]) -> None:
        self.rows = saved

    async def insert_moments(self, session_id: uuid.UUID, moments: Sequence[NewSnapMoment]) -> None:
        ids = {row.id for row in self.rows.values()}
        for moment in moments:
            if (session_id, moment.seq) in self.rows:
                raise ConstraintViolation("snap_moments.uq_snap_moments_session_seq")
            if moment.seq < 1:
                raise ConstraintViolation("snap_moments.ck_snap_moments_seq")
            if moment.id in ids:
                raise ConstraintViolation("snap_moments.id")
            self.rows[(session_id, moment.seq)] = moment
            ids.add(moment.id)

    def of(self, session_id: uuid.UUID) -> list[NewSnapMoment]:
        """The session's stored moments, by ``seq``."""
        return [self.rows[k] for k in sorted(k for k in self.rows if k[0] == session_id)]

    def drawn(self, session_id: uuid.UUID) -> list[datetime]:
        """The session's stored instants, revealed, by ``seq`` (test assertions only)."""
        return [m.fire_at.reveal() for m in self.of(session_id)]


class FakeUnitOfWork:
    """Records what ``run_command`` does with a unit of work; no database.

    ``identity``, ``pacts``, ``outbox``, ``planning``, ``stats``, ``trust``, ``nudges``,
    ``chat`` and ``snap_moments`` (W12a) and ``snaps`` (W14a) are
    in-memory stores (shared when passed in) whose writes are undone unless the unit of work
    commits.
    ``log``, when given, collects every committed event, so a test can count events across the
    units of work of several commands;
    ``event_log``, when given, numbers every unit's ``seq`` from one source and keeps the
    committed rows with their ``seq`` and instant, as the replay reads ``domain_events``.
    """

    def __init__(
        self,
        identity: InMemoryIdentityStore | None = None,
        log: list[NewEvent] | None = None,
        pacts: InMemoryPactStore | None = None,
        outbox: InMemoryOutboxStore | None = None,
        planning: InMemoryPlanningStore | None = None,
        stats: InMemoryStatsStore | None = None,
        event_log: InMemoryEventLog | None = None,
        trust: InMemoryTrustStore | None = None,
        exports: InMemoryExportStore | None = None,
        erasure: InMemoryErasureStore | None = None,
        nudges: InMemoryNudgeStore | None = None,
        chat: InMemoryChatStore | None = None,
        snap_moments: InMemorySnapMomentStore | None = None,
        live: FakeLiveBus | None = None,
        snaps: InMemorySnapStore | None = None,
    ) -> None:
        self.appended: list[tuple[NewEvent, datetime]] = []
        self._seqs: list[int] = []
        self.committed = False
        self.rolled_back = False
        self.entered = False
        self.exited = False
        self._event_log = event_log if event_log is not None else InMemoryEventLog()
        self._identity = identity if identity is not None else InMemoryIdentityStore()
        self._pacts = pacts if pacts is not None else InMemoryPactStore()
        self._outbox = outbox if outbox is not None else InMemoryOutboxStore()
        self._planning = (
            planning if planning is not None else InMemoryPlanningStore(self._pacts, self._identity)
        )
        self._stats = stats if stats is not None else InMemoryStatsStore(self._planning)
        self._trust = trust if trust is not None else InMemoryTrustStore()
        self._exports = exports if exports is not None else InMemoryExportStore(self._identity)
        self._chat = chat if chat is not None else InMemoryChatStore()
        self._erasure = (
            erasure
            if erasure is not None
            else InMemoryErasureStore(
                self._identity, self._outbox, self._exports, self._pacts, chat=self._chat
            )
        )
        self._nudges = nudges if nudges is not None else InMemoryNudgeStore()
        self._snap_moments = snap_moments if snap_moments is not None else InMemorySnapMomentStore()
        self._snaps = snaps if snaps is not None else InMemorySnapStore()
        self._log = log
        self._saved: IdentityTables | None = None
        self._saved_pacts: PactTables | None = None
        self._saved_outbox: OutboxTables | None = None
        self._saved_planning: PlanningTables | None = None
        self._saved_stats: StatsTables | None = None
        self._saved_trust: TrustTables | None = None
        self._saved_exports: ExportTables | None = None
        self._saved_erasure: ErasureTables | None = None
        self._saved_nudges: NudgeTables | None = None
        self._saved_chat: ChatTables | None = None
        self._saved_moments: dict[tuple[uuid.UUID, int], NewSnapMoment] | None = None
        # The live channel (W14e): notifications wait here and reach ``live`` on commit only.
        self._live = live
        self.notified: list[tuple[str, str]] = []
        self._saved_snaps: dict[uuid.UUID, SnapRecord] | None = None

    @property
    def identity(self) -> InMemoryIdentityStore:
        return self._identity

    @property
    def pacts(self) -> InMemoryPactStore:
        return self._pacts

    @property
    def outbox(self) -> InMemoryOutboxStore:
        return self._outbox

    @property
    def planning(self) -> InMemoryPlanningStore:
        return self._planning

    @property
    def stats(self) -> InMemoryStatsStore:
        return self._stats

    @property
    def trust(self) -> InMemoryTrustStore:
        return self._trust

    @property
    def exports(self) -> InMemoryExportStore:
        return self._exports

    @property
    def erasure(self) -> InMemoryErasureStore:
        return self._erasure

    @property
    def nudges(self) -> InMemoryNudgeStore:
        return self._nudges

    @property
    def chat(self) -> InMemoryChatStore:
        return self._chat

    @property
    def snap_moments(self) -> InMemorySnapMomentStore:
        return self._snap_moments

    @property
    def snaps(self) -> InMemorySnapStore:
        return self._snaps

    async def __aenter__(self) -> Self:
        self.entered = True
        self._saved = self._identity.snapshot()
        self._saved_pacts = self._pacts.snapshot()
        self._saved_outbox = self._outbox.snapshot()
        self._saved_planning = self._planning.snapshot()
        self._saved_stats = self._stats.snapshot()
        self._saved_trust = self._trust.snapshot()
        self._saved_exports = self._exports.snapshot()
        self._saved_erasure = self._erasure.snapshot()
        self._saved_nudges = self._nudges.snapshot()
        self._saved_chat = self._chat.snapshot()
        self._saved_moments = self._snap_moments.snapshot()
        self._saved_snaps = self._snaps.snapshot()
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
        seq = self._event_log.next_seq()
        self._seqs.append(seq)
        return seq

    async def notify(self, channel: str, payload: str) -> None:
        self.notified.append((channel, payload))

    async def commit(self) -> None:
        self.committed = True
        self._saved = None
        self._saved_pacts = None
        self._saved_outbox = None
        self._saved_planning = None
        self._saved_stats = None
        self._saved_trust = None
        self._saved_exports = None
        self._saved_erasure = None
        self._saved_nudges = None
        self._saved_chat = None
        self._saved_moments = None
        self._saved_snaps = None
        if self._log is not None:
            self._log.extend(event for event, _ in self.appended)
        for (event, occurred_at), seq in zip(self.appended, self._seqs, strict=True):
            self._event_log.rows.append(
                StoredEvent(
                    seq=seq,
                    type=event.type,
                    pact_id=event.pact_id,
                    payload=dict(event.payload),
                    occurred_at=occurred_at,
                )
            )
        pending, self.notified = self.notified, []
        if self._live is not None:
            for channel, payload in pending:
                self._live.publish(channel, payload)

    async def rollback(self) -> None:
        self.rolled_back = True
        self.notified = []
        if self._saved is not None:
            self._identity.restore(self._saved)
            self._saved = None
        if self._saved_pacts is not None:
            self._pacts.restore(self._saved_pacts)
            self._saved_pacts = None
        if self._saved_outbox is not None:
            self._outbox.restore(self._saved_outbox)
            self._saved_outbox = None
        if self._saved_planning is not None:
            self._planning.restore(self._saved_planning)
            self._saved_planning = None
        if self._saved_stats is not None:
            self._stats.restore(self._saved_stats)
            self._saved_stats = None
        if self._saved_trust is not None:
            self._trust.restore(self._saved_trust)
            self._saved_trust = None
        if self._saved_exports is not None:
            self._exports.restore(self._saved_exports)
            self._saved_exports = None
        if self._saved_erasure is not None:
            self._erasure.restore(self._saved_erasure)
            self._saved_erasure = None
        if self._saved_nudges is not None:
            self._nudges.restore(self._saved_nudges)
            self._saved_nudges = None
        if self._saved_chat is not None:
            self._chat.restore(self._saved_chat)
            self._saved_chat = None
        if self._saved_moments is not None:
            self._snap_moments.restore(self._saved_moments)
            self._saved_moments = None
        if self._saved_snaps is not None:
            self._snaps.restore(self._saved_snaps)
            self._saved_snaps = None


class FakeLiveBus:
    """The live channel's Postgres ``NOTIFY`` on the fakes (W14e): ``FakeUnitOfWork`` publishes a
    unit's notifications here on commit only. ``published`` keeps every ``(channel, payload)``;
    each ``FakeNotificationSource`` started on the bus receives the payloads of its channel."""

    def __init__(self) -> None:
        self.published: list[tuple[str, str]] = []
        self._sources: list[FakeNotificationSource] = []

    def publish(self, channel: str, payload: str) -> None:
        self.published.append((channel, payload))
        for source in list(self._sources):
            if source.channel == channel:
                source.deliver(payload)

    def attach(self, source: FakeNotificationSource) -> None:
        self._sources.append(source)

    def detach(self, source: FakeNotificationSource) -> None:
        if source in self._sources:
            self._sources.remove(source)


class FakeNotificationSource:
    """``NotificationSource`` over a ``FakeLiveBus``. Payloads reach ``on_payload`` on the loop
    that called ``start`` (thread-safe, as asyncpg calls a listener on its connection's loop), so
    a command committed from a test thread reaches a hub served by ``TestClient``'s loop.
    ``drop()`` simulates a lost and restored ``LISTEN`` connection: it calls ``on_gap``.
    ``starts`` and ``stops`` count the calls."""

    def __init__(self, bus: FakeLiveBus, channel: str = "ct_live") -> None:
        self.bus = bus
        self.channel = channel
        self.starts = 0
        self.stops = 0
        self._loop: asyncio.AbstractEventLoop | None = None
        self._on_payload: Callable[[str], None] | None = None
        self._on_gap: Callable[[], None] | None = None

    @property
    def running(self) -> bool:
        return self._loop is not None

    async def start(self, on_payload: Callable[[str], None], on_gap: Callable[[], None]) -> None:
        self.starts += 1
        self._loop = asyncio.get_running_loop()
        self._on_payload = on_payload
        self._on_gap = on_gap
        self.bus.attach(self)

    async def stop(self) -> None:
        self.stops += 1
        self.bus.detach(self)
        self._loop = None
        self._on_payload = None
        self._on_gap = None

    def deliver(self, payload: str) -> None:
        loop, callback = self._loop, self._on_payload
        if loop is not None and callback is not None and not loop.is_closed():
            loop.call_soon_threadsafe(callback, payload)

    def drop(self) -> None:
        loop, callback = self._loop, self._on_gap
        if loop is not None and callback is not None and not loop.is_closed():
            loop.call_soon_threadsafe(callback)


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


# --- Erasure, export and retention (W10, wp9-erasure-export-retention) -------------------------


@dataclass
class ExportTables:
    """The in-memory ``data_exports`` rows."""

    rows: dict[uuid.UUID, ExportRecord] = field(default_factory=dict)


class InMemoryExportStore:
    """``ExportStore`` over dicts. ``export_data`` gives the user's profile plus whatever a test
    put in ``extra`` (group -> rows) and ``others`` (partner ids). Tests only."""

    def __init__(self, identity: InMemoryIdentityStore) -> None:
        self._identity = identity
        self.tables = ExportTables()
        self.extra: dict[str, list[Mapping[str, object]]] = {}
        self.others: frozenset[str] = frozenset()
        self.locked: list[uuid.UUID] = []

    def snapshot(self) -> ExportTables:
        return copy.deepcopy(self.tables)

    def restore(self, saved: ExportTables) -> None:
        self.tables = saved

    async def export_data(self, user_id: uuid.UUID) -> ExportData | None:
        user = self._identity.tables.users.get(user_id)
        if user is None:
            return None
        profile: dict[str, object] = {
            "record": "profile",
            "id": str(user.id),
            "email": user.email,
            "display_name": user.display_name,
            "timezone": user.timezone,
            "locale": user.locale,
            "created_at": user.created_at.isoformat(),
        }
        groups: dict[str, list[Mapping[str, object]]] = {"profile": [profile]}
        for group, rows in self.extra.items():
            groups.setdefault(group, []).extend(rows)
        return ExportData(user_id=user_id, groups=groups, others=self.others)

    async def insert_export(self, record: ExportRecord) -> None:
        if record.id in self.tables.rows:
            raise ConstraintViolation("data_exports.id")
        self.tables.rows[record.id] = record

    async def get_export(self, export_id: uuid.UUID) -> ExportRecord | None:
        return self.tables.rows.get(export_id)

    async def lock_user(self, user_id: uuid.UUID) -> None:
        self.locked.append(user_id)  # one event loop: nothing runs between the awaits

    async def ready_export(
        self, user_id: uuid.UUID, since: datetime, now: datetime
    ) -> ExportRecord | None:
        ready = [
            r
            for r in self.tables.rows.values()
            if r.user_id == user_id
            and r.status == "ready"
            and r.created_at >= since
            and r.expires_at > now
        ]
        return max(ready, key=lambda r: (r.created_at, r.id), default=None)


@dataclass
class ErasureTables:
    """The in-memory erasure rows: requests, erased users and the completion calls."""

    requests: dict[uuid.UUID, ErasureRequestRecord] = field(default_factory=dict)
    erased: dict[uuid.UUID, datetime] = field(default_factory=dict)
    tombstones: list[tuple[uuid.UUID, uuid.UUID]] = field(default_factory=list)


class InMemoryErasureStore:
    """``ErasureStore`` over the in-memory identity, outbox and export stores. The completion
    deletes the user's identities, tokens, devices, links, outbox rows and exports and clears the
    names and the user's chat message bodies (W12a); the event anonymisation itself is proven on
    the database (``tests/db``). Tests only."""

    def __init__(
        self,
        identity: InMemoryIdentityStore,
        outbox: InMemoryOutboxStore,
        exports: InMemoryExportStore,
        pacts: InMemoryPactStore | None = None,
        *,
        chat: InMemoryChatStore | None = None,
    ) -> None:
        self._identity = identity
        self._outbox = outbox
        self._exports = exports
        self._pacts = pacts if pacts is not None else InMemoryPactStore()
        # The pair chat whose message bodies the completion clears (W12a); a world that keeps
        # its own chat store sets it after construction.
        self.chat = chat
        self.tables = ErasureTables()

    def snapshot(self) -> ErasureTables:
        return copy.deepcopy(self.tables)

    def restore(self, saved: ErasureTables) -> None:
        self.tables = saved

    async def open_request(self, user_id: uuid.UUID) -> ErasureRequestRecord | None:
        return next(
            (
                r
                for r in self.tables.requests.values()
                if r.user_id == user_id and r.status != "done"
            ),
            None,
        )

    async def insert_request(self, request: ErasureRequestRecord) -> None:
        if await self.open_request(request.user_id) is not None:
            raise ErasureRequestTaken("ux_erasure_requests_open")
        self.tables.requests[request.id] = request

    async def mark_requested(self, user_id: uuid.UUID, at: datetime) -> None:
        users = self._identity.tables.users
        user = users.get(user_id)
        if user is not None and user.erasure_requested_at is None:
            users[user_id] = replace(user, erasure_requested_at=at)

    async def revoke_all_refresh(self, user_id: uuid.UUID, at: datetime) -> int:
        refresh = self._identity.tables.refresh
        live = [t for t in refresh.values() if t.user_id == user_id and t.revoked_at is None]
        for token in live:
            refresh[token.id] = replace(token, revoked_at=at)
        return len(live)

    async def delete_devices(self, user_id: uuid.UUID) -> int:
        devices = self._identity.tables.devices
        mine = [d.id for d in devices.values() if d.user_id == user_id]
        for device_id in mine:
            del devices[device_id]
        return len(mine)

    async def pending_requests(
        self, limit: int, settled_before: datetime
    ) -> Sequence[ErasureRequestRecord]:
        pending = [
            r
            for r in self.tables.requests.values()
            if r.status in ("open", "held") and r.requested_at <= settled_before
        ]
        # As the SQL: checked_at NULLS FIRST, then open before held, then the oldest (F-m7).
        never = datetime.min.replace(tzinfo=UTC)
        return sorted(
            pending,
            key=lambda r: (
                r.checked_at is not None,
                r.checked_at or never,
                r.status == "held",
                r.requested_at,
                r.id,
            ),
        )[:limit]

    async def mark_checked(self, request_id: uuid.UUID, at: datetime) -> None:
        found = self.tables.requests[request_id]
        self.tables.requests[request_id] = replace(found, checked_at=at)

    async def open_pacts(self, user_id: uuid.UUID) -> Sequence[uuid.UUID]:
        tables = self._pacts.tables
        return sorted(
            m.pact_id
            for m in tables.members.values()
            if m.user_id == user_id
            and m.left_at is None
            and tables.pacts[m.pact_id].status not in ("pending", "completed", "ended")
        )

    async def export_keys(self, user_id: uuid.UUID) -> Sequence[str]:
        mine = [r for r in self._exports.tables.rows.values() if r.user_id == user_id]
        return [r.sink_key for r in sorted(mine, key=lambda r: (r.created_at, r.id))]

    async def claim(self, request_id: uuid.UUID) -> ErasureRequestRecord | None:
        found = self.tables.requests.get(request_id)
        return None if found is None or found.status == "done" else found

    async def mark_held(self, request_id: uuid.UUID) -> None:
        found = self.tables.requests[request_id]
        if found.status == "open":
            self.tables.requests[request_id] = replace(found, status="held")

    async def erase_user(
        self,
        user_id: uuid.UUID,
        tombstone_id: uuid.UUID,
        at: datetime,
        exports_deleted: Sequence[str],
    ) -> ErasureResult:
        tables = self._identity.tables
        user = tables.users[user_id]
        for key in [k for k, v in tables.identities.items() if v == user_id]:
            del tables.identities[key]
        tables.refresh = {k: v for k, v in tables.refresh.items() if v.user_id != user_id}
        tables.devices = {k: v for k, v in tables.devices.items() if v.user_id != user_id}
        if user.email is not None:
            address = user.email.lower()
            tables.links = {k: v for k, v in tables.links.items() if v.email.lower() != address}
        rows = self._outbox.tables.rows
        for row_id in [k for k, v in rows.items() if v.message.user_id == user_id]:
            del self._outbox.tables.by_key[rows[row_id].message.dedupe_key]
            del rows[row_id]
        exports = self._exports.tables.rows
        gone = set(exports_deleted)
        self._exports.tables.rows = {
            k: v for k, v in exports.items() if not (v.user_id == user_id and v.sink_key in gone)
        }
        kept = sum(1 for v in self._exports.tables.rows.values() if v.user_id == user_id)
        tables.users[user_id] = replace(user, email=None, display_name=None)
        if self.chat is not None:
            self.chat.erase_bodies(user_id)
        self.tables.erased[user_id] = at
        self.tables.tombstones.append((user_id, tombstone_id))
        return ErasureResult(exports_kept=kept, pacts=())

    async def complete(self, request_id: uuid.UUID, at: datetime) -> None:
        found = self.tables.requests[request_id]
        self.tables.requests[request_id] = replace(found, status="done", completed_at=at)


class InMemoryExportSink:
    """``ExportSink`` over a dict. Tests only."""

    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.deleted: list[str] = []

    async def put(self, key: str, data: bytes) -> None:
        self.files[key] = data

    async def get(self, key: str) -> bytes | None:
        return self.files.get(key)

    async def delete(self, key: str) -> None:
        self.deleted.append(key)
        self.files.pop(key, None)


class RecordingBlobEraser:
    """``BlobEraser`` that records each call; no blob exists. ``journal`` (optional) gets
    ``"erase"`` on each call, so a test can order it against commits; the ``fail_on_call``-th
    call (1-based) raises after recording. Tests only."""

    def __init__(self, journal: list[str] | None = None, fail_on_call: int | None = None) -> None:
        self.calls: list[uuid.UUID] = []
        self.journal = journal
        self.fail_on_call = fail_on_call

    async def erase_user_blobs(self, user_id: uuid.UUID) -> int:
        self.calls.append(user_id)
        if self.journal is not None:
            self.journal.append("erase")
        if self.fail_on_call == len(self.calls):
            raise RuntimeError("synthetic erase failure")
        return 0


class StubLegalHold:
    """``LegalHold`` holding the users in ``users`` and the subjects in ``subjects``."""

    def __init__(self) -> None:
        self.users: set[uuid.UUID] = set()
        self.subjects: dict[str, set[uuid.UUID]] = {}
        self.asked: list[tuple[str, tuple[uuid.UUID, ...]]] = []

    async def user_held(self, user_id: uuid.UUID) -> bool:
        self.asked.append(("user", (user_id,)))
        return user_id in self.users

    async def held_subjects(self, kind: str, ids: Sequence[uuid.UUID]) -> frozenset[uuid.UUID]:
        self.asked.append((kind, tuple(ids)))
        named = self.users if kind == "user" else self.subjects.get(kind, set())
        return frozenset(i for i in ids if i in named)


class TrustLegalHold:
    """``LegalHold`` over the in-memory trust and planning rows, with ``SqlLegalHold``'s rule
    (round 4): a user is held while an active ``report_target`` hold names the user or a planned
    session the user owns; no other kind is held. It reads the stores' current tables on every
    call, since a rolled-back unit swaps them for its snapshot. Tests only."""

    def __init__(
        self, trust: InMemoryTrustStore, planning: InMemoryPlanningStore | None = None
    ) -> None:
        self.trust = trust
        self.planning = planning

    def _held(self) -> frozenset[uuid.UUID]:
        subjects = {
            h.subject_id
            for h in self.trust.tables.holds.values()
            if h.released_at is None and h.subject_kind == "report_target"
        }
        sessions = self.planning.tables.sessions.values() if self.planning is not None else ()
        owners = {s.user_id for s in sessions if s.id in subjects}
        return frozenset(subjects | owners)

    async def user_held(self, user_id: uuid.UUID) -> bool:
        return user_id in self._held()

    async def held_subjects(self, kind: str, ids: Sequence[uuid.UUID]) -> frozenset[uuid.UUID]:
        if kind != HOLD_USER:
            return frozenset()
        held = self._held()
        return frozenset(i for i in ids if i in held)


class FakeAssetRetention:
    """``AssetRetention`` over in-memory media states, with the pure day-91 rule. Tests only."""

    def __init__(self, settings: Settings = DEFAULTS) -> None:
        self.settings = settings
        self.assets: dict[uuid.UUID, MediaAssetState] = {}

    async def expire_due(self, now: datetime, held: LegalHold) -> int:
        due = [
            asset_id
            for asset_id, state in sorted(self.assets.items())
            if state.status != MediaStatus.EXPIRED and asset_expired(state, now, self.settings)
        ]
        kept = await held.held_subjects("media_asset", due) if due else frozenset()
        expired = 0
        for asset_id in due:
            if asset_id in kept:
                continue
            self.assets[asset_id] = replace(self.assets[asset_id], status=MediaStatus.EXPIRED)
            expired += 1
        return expired


@dataclass
class RetentionRow:
    """One row a retention step may prune: its candidate and the instant its retention runs out
    from (``family_expires_at``, ``expires_at``, or the outbox row's sent or given-up instant;
    ``None`` for an outbox row still due), and when its file delete last failed (an export's
    ``delete_attempted_at``, rework round 3)."""

    candidate: RetentionCandidate
    at: datetime | None
    attempted_at: datetime | None = None


class InMemoryRetentionUnit:
    """``RetentionStore`` over ``rows`` (kind -> rows), shared between units. Tests only."""

    def __init__(self, rows: dict[str, list[RetentionRow]]) -> None:
        self.rows = rows
        self._pending: list[tuple[str, set[uuid.UUID]]] = []
        self._marks: list[tuple[set[uuid.UUID], datetime]] = []
        self.committed = False

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._pending = []
        self._marks = []

    async def due(
        self, kind: str, before: datetime, limit: int, offset: int = 0
    ) -> Sequence[RetentionCandidate]:
        due = [r for r in self.rows.get(kind, []) if r.at is not None and r.at < before]
        # As the SQL: untried rows first, then failed ones by their last attempt (F-m9).
        never = datetime.min.replace(tzinfo=UTC)
        due.sort(
            key=lambda r: (
                r.attempted_at is not None,
                r.attempted_at or never,
                r.at or never,
                r.candidate.id,
            )
        )
        return [r.candidate for r in due[offset : offset + limit]]

    async def remove(self, kind: str, ids: Sequence[uuid.UUID]) -> int:
        self._pending.append((kind, set(ids)))
        return len(set(ids) & {r.candidate.id for r in self.rows.get(kind, [])})

    async def mark_delete_failed(self, ids: Sequence[uuid.UUID], at: datetime) -> None:
        self._marks.append((set(ids), at))

    async def commit(self) -> None:
        for ids, at in self._marks:
            for kind, rows in self.rows.items():
                self.rows[kind] = [
                    replace(r, attempted_at=at) if r.candidate.id in ids else r for r in rows
                ]
        for kind, ids in self._pending:
            self.rows[kind] = [r for r in self.rows.get(kind, []) if r.candidate.id not in ids]
        self._pending = []
        self._marks = []
        self.committed = True


class RecordingAnalytics:
    """An ``Analytics`` sink that records every capture and the thread it ran on (W12b).

    With ``fail=True`` every capture raises, to prove analytics never fails a command."""

    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.calls: list[tuple[AnalyticsEvent, str, dict[str, str | bool], datetime, int]] = []

    def capture(
        self,
        event: AnalyticsEvent,
        distinct_id: str,
        properties: Mapping[str, str | bool],
        at: datetime,
    ) -> None:
        if self.fail:
            raise RuntimeError("synthetic analytics failure")
        self.calls.append((event, distinct_id, dict(properties), at, threading.get_ident()))


class GrantedConsent:
    """A ``ConsentSource`` that says yes: for everyone, or only for the ids in ``granted``."""

    def __init__(self, granted: set[uuid.UUID] | None = None) -> None:
        self.granted = granted

    async def has_analytics_consent(self, user_id: uuid.UUID) -> bool:
        return self.granted is None or user_id in self.granted


# --- Media (W14a, wp4-media-pipeline) -------------------------------------------------------


class InMemorySnapStore:
    """``SnapStore`` over a dict of ``SnapRecord`` by id, with the table's conditional updates.
    ``FakeMediaClaims`` shares it as the media job's view of the same rows. Tests only."""

    def __init__(self) -> None:
        self.rows: dict[uuid.UUID, SnapRecord] = {}
        self.claimed_at: dict[uuid.UUID, datetime] = {}

    def snapshot(self) -> dict[uuid.UUID, SnapRecord]:
        return dict(self.rows)

    def restore(self, saved: dict[uuid.UUID, SnapRecord]) -> None:
        self.rows = saved

    async def insert(self, snap: SnapRecord) -> None:
        if snap.id in self.rows:
            raise ConstraintViolation("snaps.id")
        self.rows[snap.id] = snap

    async def get(self, snap_id: uuid.UUID) -> SnapRecord | None:
        return self.rows.get(snap_id)

    async def lock(self, snap_id: uuid.UUID) -> SnapRecord | None:
        return self.rows.get(snap_id)

    async def count_open(self, session_id: uuid.UUID, side: str, now: datetime) -> int:
        return sum(
            1
            for s in self.rows.values()
            if s.planned_session_id == session_id
            and s.side == side
            and counts_toward_cap(SnapStatus(s.status), s.upload_expires_at, now)
        )

    async def mark_uploaded(self, snap_id: uuid.UUID, byte_size: int, at: datetime) -> bool:
        snap = self.rows.get(snap_id)
        if snap is None or snap.status != "pending_upload":
            return False
        # The SQL twin's ``upload_expires_at > :at``: an expired URL is never completed (F-M3).
        if at >= snap.upload_expires_at:
            return False
        self.rows[snap_id] = replace(snap, status="uploaded", byte_size=byte_size, uploaded_at=at)
        return True

    async def mark_rejected(self, snap_id: uuid.UUID, code: str) -> bool:
        snap = self.rows.get(snap_id)
        if snap is None or snap.status != "pending_upload":
            return False
        self.rows[snap_id] = replace(snap, status="rejected", failure_code=code, upload_blob=None)
        return True


class FakeMediaClaims:
    """``MediaClaims`` over an ``InMemorySnapStore``'s rows, with the SQL adapter's rules: a
    claim takes ``uploaded`` rows whose last claim is at least the backoff old and ``processing``
    rows past the lease, oldest upload first, and counts the attempt; ``finish_ready`` refuses an
    owner whose deletion is requested in ``identity``'s user rows. ``fail_claim``
    makes the next claim raise; ``before_finish`` runs just before ``finish_ready`` decides (a
    race in a test). Tests only."""

    def __init__(
        self, store: InMemorySnapStore, identity: InMemoryIdentityStore | None = None
    ) -> None:
        self.store = store
        self.identity = InMemoryIdentityStore() if identity is None else identity
        self.fail_claim: Exception | None = None
        self.before_finish: Callable[[uuid.UUID], Awaitable[None]] | None = None

    async def claim(
        self, now: datetime, lease_seconds: int, limit: int, backoff_seconds: int = 0
    ) -> Sequence[SnapRecord]:
        if self.fail_claim is not None:
            err, self.fail_claim = self.fail_claim, None
            raise err
        stale = now - timedelta(seconds=lease_seconds)
        retry_at = now - timedelta(seconds=backoff_seconds)
        rows = self.store.rows
        claimed_at = self.store.claimed_at
        due = [
            s
            for s in rows.values()
            if (s.status == "uploaded" and claimed_at.get(s.id, retry_at) <= retry_at)
            or (s.status == "processing" and claimed_at.get(s.id, now) < stale)
        ]
        due.sort(key=lambda s: (s.uploaded_at or s.created_at, s.id))
        taken: list[SnapRecord] = []
        for snap in due[:limit]:
            claimed = replace(snap, status="processing", attempts=snap.attempts + 1)
            rows[snap.id] = claimed
            self.store.claimed_at[snap.id] = now
            taken.append(claimed)
        return taken

    def _processing(self, snap_id: uuid.UUID) -> SnapRecord | None:
        snap = self.store.rows.get(snap_id)
        return snap if snap is not None and snap.status == "processing" else None

    async def erasure_requested(self, user_id: uuid.UUID) -> bool:
        user = self.identity.tables.users.get(user_id)
        return user is not None and user.erasure_requested_at is not None

    async def finish_ready(
        self, snap_id: uuid.UUID, display: str, thumb: str, at: datetime
    ) -> bool:
        if self.before_finish is not None:
            await self.before_finish(snap_id)
        snap = self._processing(snap_id)
        if snap is None or await self.erasure_requested(snap.user_id):
            return False
        self.store.rows[snap_id] = replace(
            snap,
            status="ready",
            display_blob=display,
            thumb_blob=thumb,
            upload_blob=None,
            failure_code=None,
            ready_at=at,
        )
        return True

    async def release_retry(self, snap_id: uuid.UUID, code: str) -> bool:
        snap = self._processing(snap_id)
        if snap is None:
            return False
        self.store.rows[snap_id] = replace(snap, status="uploaded", failure_code=code)
        return True

    async def mark_failed(self, snap_id: uuid.UUID, code: str) -> bool:
        snap = self._processing(snap_id)
        if snap is None:
            return False
        self.store.rows[snap_id] = replace(
            snap, status="failed", failure_code=code, upload_blob=None
        )
        return True


@dataclass
class StoredBlob:
    data: bytes
    content_type: str | None


class FakeBlobStore:
    """``BlobStore`` in memory, per container. Signed URLs are ``fake://<container>/<name>?...``
    and every call is recorded with the thread it ran on, so a test can prove the application
    called it off the event loop. ``fail`` maps a method name to the exception its next call
    raises. ``simulate_upload`` is the client's PUT with the issued URL. Tests only."""

    def __init__(self) -> None:
        self.containers: dict[str, dict[str, StoredBlob]] = {}
        self.calls: list[tuple[str, str, str]] = []
        self.threads: list[int] = []
        self.fail: dict[str, Exception] = {}

    def _record(self, method: str, container: str, name: str) -> None:
        self.calls.append((method, container, name))
        self.threads.append(threading.get_ident())
        err = self.fail.pop(method, None)
        if err is not None:
            raise err

    def _box(self, container: str) -> dict[str, StoredBlob]:
        return self.containers.setdefault(container, {})

    def simulate_upload(
        self, container: str, name: str, data: bytes, content_type: str | None
    ) -> None:
        self._box(container)[name] = StoredBlob(data, content_type)

    def blob(self, container: str, name: str) -> StoredBlob | None:
        return self.containers.get(container, {}).get(name)

    def names(self, container: str) -> list[str]:
        return sorted(self.containers.get(container, {}))

    def upload_url(
        self, container: str, name: str, content_type: str, expires_at: datetime
    ) -> SignedUrl:
        self._record("upload_url", container, name)
        return SignedUrl(
            url=f"fake://{container}/{name}?sp=cw&se={expires_at.isoformat()}",
            expires_at=expires_at,
        )

    def read_url(self, container: str, name: str, expires_at: datetime) -> SignedUrl:
        self._record("read_url", container, name)
        return SignedUrl(
            url=f"fake://{container}/{name}?sp=r&se={expires_at.isoformat()}",
            expires_at=expires_at,
        )

    def stat(self, container: str, name: str) -> BlobInfo | None:
        self._record("stat", container, name)
        found = self.blob(container, name)
        return None if found is None else BlobInfo(len(found.data), found.content_type)

    def download(self, container: str, name: str, max_bytes: int) -> bytes:
        self._record("download", container, name)
        found = self.blob(container, name)
        if found is None:
            raise BlobMissing
        if len(found.data) > max_bytes:
            raise BlobTooLarge
        return found.data

    def put(self, container: str, name: str, data: bytes, content_type: str) -> None:
        self._record("put", container, name)
        self._box(container)[name] = StoredBlob(data, content_type)

    def delete(self, container: str, name: str) -> None:
        self._record("delete", container, name)
        self._box(container).pop(name, None)

    def delete_prefix(self, container: str, prefix: str) -> int:
        self._record("delete_prefix", container, prefix)
        box = self._box(container)
        gone = [n for n in box if n.startswith(prefix)]
        for name in gone:
            del box[name]
        return len(gone)


class RecordingMediaWakeup:
    """``MediaWakeup`` that counts wake-ups as waiting messages; ``fail_next`` makes the next
    ``wake`` raise. Records the thread of each call. Tests only."""

    def __init__(self) -> None:
        self.waiting = 0
        self.woken = 0
        self.drained = 0
        self.fail_next = False
        self.threads: list[int] = []
        self.delays: list[int] = []  # the delay of every wake-up posted, in order

    def wake(self, delay_seconds: int = 0) -> None:
        self.threads.append(threading.get_ident())
        if self.fail_next:
            self.fail_next = False
            raise OSError("synthetic queue failure")
        self.delays.append(delay_seconds)
        self.woken += 1
        self.waiting += 1

    def drain(self) -> int:
        self.threads.append(threading.get_ident())
        taken, self.waiting = self.waiting, 0
        self.drained += taken
        return taken
