"""Ports the application layer depends on. Adapters implement them; tests use fakes.

The domain never imports these: it receives ``now`` and draws as plain arguments. The
production object graph (``cotraining.composition``, later) wires the system clock and a CSPRNG,
and a test will fail if it wires a seeded source (T7).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum
from types import TracebackType
from typing import TYPE_CHECKING, Protocol, Self
from uuid import UUID

if TYPE_CHECKING:
    from cotraining.app.events import NewEvent
    from cotraining.domain.badges import BadgeAward
    from cotraining.domain.game_facts import GameFact
    from cotraining.domain.metrics import MetricCounts
    from cotraining.domain.snap_moment import SecretInstant
    from cotraining.domain.xp import XpEntry
    from cotraining.settings import Settings


class Clock(Protocol):
    """The one source of the current time."""

    def now(self) -> datetime:
        """The current instant, timezone-aware, in UTC."""
        ...


class RandomSource(Protocol):
    """The one source of randomness."""

    def randbelow(self, n: int) -> int:
        """A uniformly drawn integer in ``[0, n)``."""
        ...


class UnitOfWork(Protocol):
    """One database transaction. ``cotraining.app.events.run_command`` owns its boundary.

    Leaving the ``async with`` block without ``commit`` rolls the transaction back. Events go
    through ``append``; projection writes go through the projection ports it exposes
    (``identity``, W3 decision 1; ``pacts``, W4; ``outbox``, W5; ``planning``, W6), over the same
    transaction, so a
    command's projection rows and its one event commit or roll back together (AC-X2, W2 decision
    11).
    """

    async def __aenter__(self) -> Self: ...

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...

    async def append(self, event: NewEvent, occurred_at: datetime) -> int:
        """Write one ``domain_events`` row in this transaction; return its ``seq``."""
        ...

    @property
    def identity(self) -> IdentityStore:
        """The identity projection (users, identities, tokens, links, devices) in this unit."""
        ...

    @property
    def pacts(self) -> PactStore:
        """The pact projection (pacts, members, invites) in this unit (W4 decision 2)."""
        ...

    @property
    def outbox(self) -> OutboxStore:
        """The notification outbox in this unit; a message commits with its cause (W5)."""
        ...

    @property
    def planning(self) -> PlanningStore:
        """The planning projection (weeks, plans, sessions, reschedules) in this unit (W6)."""
        ...

    @property
    def stats(self) -> StatsStore:
        """The game projections (facts, XP entries, badges, the forfeit ledger) in this unit;
        ``run_command`` feeds them after the handler (W7, wp6-projections-stats-api)."""
        ...

    @property
    def trust(self) -> TrustStore:
        """Reports, blocks and legal holds in this unit (W10, wp9-report-block-admin)."""
        ...

    @property
    def erasure(self) -> ErasureStore:
        """Account deletion: the request (as ``ct_api``) and the completion step (as
        ``ct_erasure``) in this unit (W10, wp9-erasure-export-retention)."""
        ...

    @property
    def exports(self) -> ExportStore:
        """The data export's reads and its ``data_exports`` rows in this unit (W10)."""
        ...

    @property
    def nudges(self) -> NudgeStore:
        """Nudges and call-outs (``partner_nudges``) in this unit (W12a, wp7-triggers-nudges)."""
        ...

    @property
    def chat(self) -> ChatStore:
        """The pair chat's timeline items in this unit (W12a, wp4b-pair-chat-api)."""
        ...

    @property
    def snap_moments(self) -> SnapMomentStore:
        """The moments drawn at Start, write-only (W12a, wp4-session-start-draw; AC-4.6)."""
        ...

    @property
    def snaps(self) -> SnapStore:
        """The stored snaps: upload intent and completion (W14a, wp4-media-pipeline)."""
        ...

    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...

    async def notify(self, channel: str, payload: str) -> None:
        """Queue one notification on ``channel`` in this transaction (W14e, wp4-live-channel).

        Postgres delivers it to listeners on commit only, never after a rollback; only
        ``run_command`` calls it, through ``cotraining.app.live.signals.publish``."""
        ...


# --- Identity (W3, wp1-identity-api) -----------------------------------------------------------


@dataclass(frozen=True, slots=True)
class UserRecord:
    """A ``users`` row."""

    id: UUID
    email: str | None
    display_name: str | None
    timezone: str
    locale: str
    created_at: datetime
    erasure_requested_at: datetime | None = None  # set by ``DELETE /v1/me`` (W10, AC-9.2)


@dataclass(frozen=True, slots=True)
class RefreshTokenRecord:
    """A ``refresh_tokens`` row. Only the SHA-256 of the token is ever stored."""

    id: UUID
    family_id: UUID
    user_id: UUID
    token_hash: bytes
    issued_at: datetime
    expires_at: datetime
    family_expires_at: datetime
    used_at: datetime | None = None
    revoked_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class MagicLinkRecord:
    """A ``magic_links`` row. Only the SHA-256 of the token is ever stored."""

    id: UUID
    email: str
    token_hash: bytes
    issued_at: datetime
    expires_at: datetime
    consumed_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class DeviceRecord:
    """A ``devices`` row: one push token, owned by one user."""

    id: UUID
    user_id: UUID
    expo_push_token: str
    platform: str
    dual_capture: str
    os_version: str | None
    app_version: str | None
    last_seen_at: datetime


@dataclass(frozen=True, slots=True)
class VerifiedIdentity:
    """What a provider's verified ID token says about its subject."""

    subject: str
    email: str | None
    email_verified: bool


class InvalidProviderToken(Exception):
    """A provider ID token failed verification. The message never carries the token."""


class ProviderNotConfigured(RuntimeError):
    """The provider has no configured audience (Google until David creates its client id)."""


class ProviderUnavailable(RuntimeError):
    """The provider's key set could not be fetched: an outage, not a bad token (503)."""


class IdentityTaken(Exception):
    """A unique identity or address was claimed by a concurrent sign-up first (review F-m3).

    Raised by ``IdentityStore.insert_user`` and ``insert_identity``; the command is rolled back
    and run once more, when the identity is found and the request becomes a sign-in.
    """


class IdentityStore(Protocol):
    """The identity projection, written in the command's own transaction (W3 decision 1)."""

    async def find_user_by_identity(self, provider: str, subject: str) -> UserRecord | None: ...

    async def get_user(self, user_id: UUID) -> UserRecord | None: ...

    async def insert_user(self, user: UserRecord) -> None:
        """Insert; ``IdentityTaken`` when the lower-cased address is already a user's."""
        ...

    async def insert_identity(
        self, identity_id: UUID, user_id: UUID, provider: str, subject: str, created_at: datetime
    ) -> None:
        """Insert; ``IdentityTaken`` when ``(provider, subject)`` is already a user's."""
        ...

    async def update_profile(self, user_id: UUID, fields: Mapping[str, str]) -> None:
        """Set the named profile columns (``email``, ``display_name``, ``timezone``, ``locale``)."""
        ...

    async def insert_refresh_token(self, record: RefreshTokenRecord) -> None: ...

    async def find_refresh_token(self, token_hash: bytes) -> RefreshTokenRecord | None: ...

    async def family_has_live_token(self, family_id: UUID) -> bool:
        """Whether any token of ``family_id`` is still unrevoked."""
        ...

    async def mark_refresh_used(self, token_id: UUID, at: datetime) -> bool:
        """Mark the token used; true only when it was unused and unrevoked (race-safe)."""
        ...

    async def revoke_family(self, family_id: UUID, at: datetime) -> int:
        """Revoke every unrevoked token of ``family_id``; return how many."""
        ...

    async def insert_magic_link(self, record: MagicLinkRecord) -> None: ...

    async def find_magic_link(self, token_hash: bytes) -> MagicLinkRecord | None: ...

    async def consume_magic_link(self, link_id: UUID, at: datetime) -> bool:
        """Consume the link; true only when it was unconsumed (race-safe single use)."""
        ...

    async def upsert_device(self, record: DeviceRecord) -> DeviceRecord:
        """Insert, or move an existing push token to ``record.user_id``; return the stored row."""
        ...

    async def delete_device(self, user_id: UUID, device_id: UUID) -> bool:
        """Delete the user's device; false when it is not that user's."""
        ...

    async def list_devices(self, user_id: UUID) -> Sequence[DeviceRecord]: ...


# --- Pact (W4, wp2-pact-api) ----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class PactRecord:
    """A ``pacts`` row. ``status`` is a ``cotraining.domain.pact.PactStatus`` value."""

    id: UUID
    status: str
    created_by: UUID
    created_at: datetime
    timezone: str
    length_weeks: int
    forfeit_text: str | None
    starts_on: date | None = None
    ends_at: datetime | None = None
    activated_at: datetime | None = None
    pause_requested_by: UUID | None = None
    paused_until: datetime | None = None
    renewed_at: datetime | None = None
    renewed_from: UUID | None = None


@dataclass(frozen=True, slots=True)
class PactMemberRecord:
    """A ``pact_members`` row. A member who left keeps the row with ``left_at`` set."""

    pact_id: UUID
    user_id: UUID
    joined_at: datetime
    signed_at: datetime | None = None
    weekly_target: int | None = None
    left_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class InviteRecord:
    """An ``invites`` row. Only the SHA-256 of the code is ever stored."""

    id: UUID
    pact_id: UUID
    code_hash: bytes
    issued_by: UUID
    issued_at: datetime
    expires_at: datetime
    accepted_by: UUID | None = None
    accepted_at: datetime | None = None


class PactMemberTaken(Exception):
    """The user is already a member of the pact (the ``(pact_id, user_id)`` primary key)."""


class PactStore(Protocol):
    """The pact projection, written in the command's own transaction (W4 decision 2)."""

    async def insert_pact(self, pact: PactRecord) -> None: ...

    async def get_pact(self, pact_id: UUID) -> PactRecord | None: ...

    async def lock_pact(self, pact_id: UUID) -> PactRecord | None:
        """The pact, row-locked until the transaction ends (``SELECT ... FOR UPDATE``)."""
        ...

    async def update_pact(self, pact: PactRecord) -> None:
        """Write the mutable columns of ``pact`` (status, dates, pause, renewal)."""
        ...

    async def insert_member(self, member: PactMemberRecord) -> None:
        """Insert; ``PactMemberTaken`` when the user is already a member of the pact."""
        ...

    async def members(self, pact_id: UUID) -> Sequence[PactMemberRecord]:
        """Every member row of the pact, those who left included, in ``joined_at`` order."""
        ...

    async def find_membership(self, pact_id: UUID, user_id: UUID) -> PactMemberRecord | None:
        """The user's current membership: ``None`` when absent or when the user has left."""
        ...

    async def update_member(self, member: PactMemberRecord) -> None:
        """Write ``signed_at``, ``weekly_target`` and ``left_at`` of the member row."""
        ...

    async def list_pacts_for(self, user_id: UUID) -> Sequence[PactRecord]:
        """The pacts the user is a current member of, oldest first."""
        ...

    async def due_pacts(self, at: datetime) -> Sequence[PactRecord]:
        """Paused pacts whose pause has run out and active pacts past ``ends_at``, at ``at``."""
        ...

    async def insert_invite(self, invite: InviteRecord) -> None: ...

    async def find_invite(self, code_hash: bytes) -> InviteRecord | None: ...

    async def mark_invite_accepted(self, invite_id: UUID, user_id: UUID, at: datetime) -> bool:
        """Mark the invite accepted; true only when it was unaccepted (race-safe single use)."""
        ...


# --- Outbox and push (W5, wp7-outbox-pushsender) ------------------------------------------------


@dataclass(frozen=True, slots=True)
class OutboxMessage:
    """A ``notification_outbox`` row as a command enqueues it (W5 decisions 1 to 3).

    ``kind`` is the ``cotraining.domain.push_copy.Trigger`` value; ``payload`` holds the rendered
    text (key ``body``) and what the drain needs to apply quiet hours again: the recipient's time
    zone (``tz``) and the ``QuietPolicy`` value (``quiet``) (W5 decision 12); ``send_after`` is the
    due instant with quiet hours already applied; ``dedupe_key`` is
    ``<trigger>:<entity_id>:<recipient_id>`` (``cotraining.app.outbox``).
    """

    id: UUID
    user_id: UUID
    kind: str
    payload: Mapping[str, str]
    send_after: datetime
    dedupe_key: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class OutboxRecord:
    """A ``notification_outbox`` row as the drain reads it: the columns ``ct_jobs`` may select.

    ``last_error`` is one of the fixed codes of ``cotraining.app.outbox`` (W5 decision 4), never
    provider text, a token or a body.
    """

    id: UUID
    user_id: UUID
    kind: str
    payload: Mapping[str, str]
    send_after: datetime
    attempts: int
    sent_at: datetime | None = None
    last_error: str | None = None
    given_up_at: datetime | None = None


class OutboxStore(Protocol):
    """The outbox, written in the command's own transaction (W5 decision 1)."""

    async def insert(self, message: OutboxMessage) -> bool:
        """Write the message; false, and nothing written, when its dedupe key already exists."""
        ...

    async def count_kind(self, user_id: UUID, kind: str) -> int:
        """How many rows of ``kind`` the user has: the copy rotation index (W12a). Retention
        prunes delivered rows, so the count only rotates; it is never a limit."""
        ...


class OutboxDrainUnit(Protocol):
    """One delivery attempt's transaction: claim one due row, send it, record the outcome.

    Leaving the ``async with`` block without ``commit`` rolls back and releases the claim. The
    drain's writes are delivery bookkeeping, not domain state: they write no ``domain_events``
    row and do not run through ``run_command`` (W5 decision 5).
    """

    async def __aenter__(self) -> Self: ...

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...

    async def claim_next(self, at: datetime) -> OutboxRecord | None:
        """The oldest row due at ``at``, neither sent nor given up, locked for this unit; rows
        another open unit holds are skipped (``FOR UPDATE SKIP LOCKED``)."""
        ...

    async def claim(self, record_id: UUID) -> OutboxRecord | None:
        """The row ``record_id``, when it is neither sent nor given up and no other open unit
        holds it, locked for this unit; ``None`` otherwise. Used to record a failed pass."""
        ...

    async def push_tokens(self, user_id: UUID) -> Sequence[str]:
        """The push tokens of the user's registered devices, in a stable order."""
        ...

    async def mark_held(self, record_id: UUID, send_after: datetime) -> None:
        """Move a claimed row's ``send_after`` (quiet hours), counting no attempt."""
        ...

    async def mark_sent(self, record_id: UUID, at: datetime, attempts: int) -> None: ...

    async def mark_retry(
        self, record_id: UUID, attempts: int, send_after: datetime, error: str
    ) -> None: ...

    async def mark_given_up(
        self, record_id: UUID, at: datetime, attempts: int, error: str
    ) -> None: ...

    async def commit(self) -> None: ...


@dataclass(frozen=True, slots=True, repr=False)
class PushMessage:
    """One push to one device. Its ``repr`` names neither the token nor the body.

    ``silent`` asks for no sound or vibration: a ``silent`` row claimed inside the recipient's
    quiet hours (a partner's live snap, AC-7.3; W12a)."""

    token: str
    kind: str
    body: str
    silent: bool = False

    def __repr__(self) -> str:
        return f"PushMessage(kind={self.kind!r})"


class PushOutcome(StrEnum):
    """What a ``PushSender`` reports for one message."""

    delivered = "delivered"  # the provider accepted it
    retryable = "retryable"  # a transient failure: try again later
    unregistered = "unregistered"  # the device is no longer registered for pushes
    # the provider refused this message for a reason other than an unregistered device or a
    # transient failure (W14c): the drain counts it a ``sender_error``
    rejected = "rejected"


class PushSender(Protocol):
    """Sends one outbox row's pushes, one ``PushMessage`` per device, in one call (W14c).

    It returns one ``PushOutcome`` per message, in the messages' order; raising fails all of them,
    and the drain keeps no text of the exception. The production adapter is
    ``cotraining.adapters.push.expo.ExpoPushSender``, wired only when ``COTRAINING_PUSH_SENDER`` is
    ``expo`` (cotraining-D12 amends D6); tests use the recording fake in ``tests/fakes.py``."""

    async def send_many(self, messages: Sequence[PushMessage]) -> Sequence[PushOutcome]: ...


@dataclass(frozen=True, slots=True)
class PushReceiptReport:
    """Counts of one receipt check (W14c): receipts ``ok``, ``unregistered`` devices, other
    ``failed`` receipts, and ticket ids still ``pending`` (remembered, not yet answered)."""

    ok: int = 0
    unregistered: int = 0
    failed: int = 0
    pending: int = 0


class PushReceiptCheck(Protocol):
    """Asks the provider what became of pushes it accepted earlier (W14c). The tick runs it after
    the drain; it keeps ids, never a token or a body."""

    async def check_receipts(self) -> PushReceiptReport: ...


class PushRecipient(Protocol):
    """What ``cotraining.app.outbox.enqueue_push`` reads of a recipient: id and time zone.

    A ``UserRecord`` is one; so is a ``PlanningMember``, which the tick reads as ``ct_jobs``
    without the e-mail address (W6)."""

    @property
    def id(self) -> UUID: ...

    @property
    def timezone(self) -> str: ...


# --- Nudges and call-outs (W12a, wp7-triggers-nudges) --------------------------------------------


@dataclass(frozen=True, slots=True)
class NudgeRecord:
    """A ``partner_nudges`` row (revision 0013): one nudge or call-out a member sent.

    ``kind`` is ``nudge`` or ``call_out``; ``session_id`` is the called-out session (``None`` for a
    nudge); ``local_day`` is the recipient's local date at the send, which the daily limit counts
    by (AC-7.4). No free text: nudges are presets (DECISIONS W12a)."""

    id: UUID
    pact_id: UUID
    sender_id: UUID
    recipient_id: UUID
    kind: str
    session_id: UUID | None
    local_day: date
    created_at: datetime


class NudgeStore(Protocol):
    """Nudges and call-outs, written in the command's own transaction (as ``ct_api``)."""

    async def insert(self, record: NudgeRecord) -> bool:
        """Write the record; false, and nothing written, for a second call-out of a session."""
        ...

    async def count_sent(self, sender_id: UUID, recipient_id: UUID, local_day: date) -> int:
        """How many nudges ``sender_id`` sent ``recipient_id`` on the recipient's ``local_day``."""
        ...

    async def called_out(self, session_id: UUID) -> bool:
        """Whether the session has been called out."""
        ...


# --- Planning (W6, wp3-planning-api) ------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class PlanningMember:
    """A current pact member as the planning reads them: target, and what a push needs."""

    id: UUID
    weekly_target: int | None
    display_name: str | None
    timezone: str
    locale: str


@dataclass(frozen=True, slots=True)
class PlanningPact:
    """A pact as the planning reads it: status, zone, the range of its weeks and its current
    members, ordered by user id."""

    id: UUID
    status: str
    timezone: str
    starts_on: date | None
    ends_at: datetime | None
    members: tuple[PlanningMember, ...]
    forfeit_text: str | None = None  # copied into a forfeit entry at week close (W7)

    def member(self, user_id: UUID) -> PlanningMember | None:
        return next((m for m in self.members if m.id == user_id), None)


@dataclass(frozen=True, slots=True)
class PactWeekRecord:
    """A ``pact_weeks`` row. ``status`` is a ``cotraining.domain.pact_week.WeekStatus`` value."""

    id: UUID
    pact_id: UUID
    week_start: date
    status: str
    locks_at: datetime
    created_at: datetime
    locked_at: datetime | None = None
    closed_at: datetime | None = None  # the week close (W7)
    streak_after: int | None = None  # the pact's streak once this week closed (W7)


@dataclass(frozen=True, slots=True)
class WeekPlanRecord:
    """A ``week_plans`` row: the member planned (``member``) or was auto-planned (``auto``)."""

    pact_week_id: UUID
    user_id: UUID
    source: str
    target: int
    placed: int
    planned_at: datetime


@dataclass(frozen=True, slots=True)
class PlannedSessionRecord:
    """A ``planned_sessions`` row. ``status`` is a ``SessionStatus`` value.

    The check-in columns (revision 0006, W7): ``check_in_mode`` is a ``CheckInMode`` value once
    the owner started it (``manual`` for cotraining-D8), ``verdict_source`` a ``VerdictSource``
    value once verified (``verified_by`` is ``None`` for the automatic approval), and
    ``missed_reason`` a ``SessionMissedReason`` value once missed. ``rescue_of`` (revision 0007,
    W7c) is the missed session this row rescues (AC-5.6); ``None`` for a planned session."""

    id: UUID
    pact_week_id: UUID
    user_id: UUID
    scheduled_day: date
    slot_start_at: datetime
    label: str
    tags: tuple[str, ...]
    status: str
    created_at: datetime
    rescheduled_from: datetime | None = None
    started_at: datetime | None = None
    ended_at: datetime | None = None
    missed_at: datetime | None = None
    missed_reason: str | None = None
    reproof_count: int = 0
    check_in_mode: str | None = None
    snap_count: int = 0
    verdict_source: str | None = None
    verified_by: UUID | None = None
    verified_at: datetime | None = None
    dispute_reason: str | None = None
    disputed_at: datetime | None = None
    rescue_of: UUID | None = None
    planned_minutes: int | None = None  # the Start request's length (revision 0015, AC-4.5)


@dataclass(frozen=True, slots=True)
class RescheduleRecord:
    """A ``reschedule_requests`` row: ``pending``, ``approved`` or ``declined``."""

    id: UUID
    planned_session_id: UUID
    requested_by: UUID
    new_start_at: datetime
    status: str
    requested_at: datetime
    responded_by: UUID | None = None
    responded_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class ForfeitEntryRecord:
    """A ``forfeit_entries`` row: one per member who missed target in a closed week (AC-5.8).

    ``creditor_id`` is the other current member; ``forfeit_text`` is the pact's, copied."""

    id: UUID
    pact_id: UUID
    pact_week_id: UUID
    user_id: UUID
    creditor_id: UUID | None
    forfeit_text: str | None
    created_at: datetime


class PlanningStore(Protocol):
    """The planning projection, written in the command's own transaction (W6).

    Runs as ``ct_api`` for the member commands and as ``ct_jobs`` for the tick's steps; only the
    member commands delete (``delete_sessions``, a plan replaced before its lock)."""

    async def pact(self, pact_id: UUID) -> PlanningPact | None:
        """The pact and its current members (left members excluded)."""
        ...

    async def active_pacts(self) -> Sequence[PlanningPact]:
        """Every ``active`` pact, oldest id first: the tick's candidates."""
        ...

    async def pacts_with_week_closed_since(self, since: datetime) -> Sequence[PlanningPact]:
        """Every ``active`` or ``completed`` pact with a week closed at or after ``since``, oldest
        id first: the ``week_closed`` step's candidates (W12a round 1, RT1)."""
        ...

    async def ensure_week(self, week: PactWeekRecord) -> PactWeekRecord:
        """Insert the week unless the pact already has one for that Monday; return the stored."""
        ...

    async def lock_week(self, week_id: UUID) -> PactWeekRecord | None:
        """The week, row-locked until the transaction ends (``SELECT ... FOR UPDATE``)."""
        ...

    async def lock_open_weeks(self, pact_id: UUID) -> Sequence[PactWeekRecord]:
        """Row-lock every ``locked`` week of the pact, in id order, until the transaction ends:
        a block takes them before it reads the pact's live sessions, so a Start that holds a
        week lock has committed its session first (block versus Start, W10 decision 17)."""
        ...

    async def week(self, pact_id: UUID, week_start: date) -> PactWeekRecord | None: ...

    async def get_week(self, week_id: UUID) -> PactWeekRecord | None: ...

    async def set_week_status(self, week_id: UUID, status: str, locked_at: datetime) -> None: ...

    async def week_plans(self, week_id: UUID) -> Sequence[WeekPlanRecord]: ...

    async def insert_week_plan(self, plan: WeekPlanRecord) -> None: ...

    async def update_week_plan(self, plan: WeekPlanRecord) -> None: ...

    async def sessions(
        self, week_id: UUID, user_id: UUID | None = None
    ) -> Sequence[PlannedSessionRecord]:
        """The week's planned sessions (of one member when ``user_id`` is given), by start, then
        id; never a rescue row (``rescue_of`` set), which planning must not count or copy."""
        ...

    async def rescue_sessions(self, week_id: UUID) -> Sequence[PlannedSessionRecord]:
        """The week's rescue rows (AC-5.6, W7c), any status, by start, then id."""
        ...

    async def insert_session(self, session: PlannedSessionRecord) -> None: ...

    async def delete_sessions(self, week_id: UUID, user_id: UUID) -> int:
        """Delete the member's sessions of the week (``ct_api`` only); return how many."""
        ...

    async def session(self, session_id: UUID) -> PlannedSessionRecord | None: ...

    async def move_session(
        self,
        session_id: UUID,
        slot_start_at: datetime,
        scheduled_day: date,
        rescheduled_from: datetime,
    ) -> None: ...

    async def reschedules(self, session_ids: Sequence[UUID]) -> Sequence[RescheduleRecord]:
        """The requests on these sessions, oldest first."""
        ...

    async def insert_reschedule(self, request: RescheduleRecord) -> None: ...

    async def answer_reschedule(
        self, request_id: UUID, status: str, responded_by: UUID, responded_at: datetime
    ) -> None: ...

    # --- check-in (W7, wp5-manual-checkin-api) ---------------------------------------------

    async def update_session_progress(self, session: PlannedSessionRecord) -> None:
        """Write the session's ``status`` and its check-in columns, by id."""
        ...

    async def open_sessions(self, statuses: Sequence[str]) -> Sequence[PlannedSessionRecord]:
        """Sessions in ``statuses`` of ``locked`` weeks of ``active`` pacts, by start, then id."""
        ...

    async def locked_weeks(self) -> Sequence[PactWeekRecord]:
        """The ``locked`` weeks of ``active`` pacts, by week start, then id."""
        ...

    async def pact_weeks(self, pact_id: UUID) -> Sequence[PactWeekRecord]:
        """Every week row of the pact, by week start."""
        ...

    async def close_week(
        self, week_id: UUID, status: str, closed_at: datetime, streak_after: int
    ) -> None: ...

    async def insert_forfeit(self, entry: ForfeitEntryRecord) -> None: ...

    async def forfeits(self, week_id: UUID) -> Sequence[ForfeitEntryRecord]:
        """The week's forfeit entries, by user id."""
        ...

    async def has_live_session(self, pact_id: UUID) -> bool:
        """Whether one of the pact's sessions is ``live`` (AC-2.4)."""
        ...

    async def live_sessions_of(self, pact_id: UUID) -> Sequence[PlannedSessionRecord]:
        """The pact's ``live`` sessions, row-locked until the transaction ends, by id: the ones a
        block ends (AC-9.1, W10)."""
        ...


# --- Snap moments (W12a, wp4-session-start-draw; AC-4.6) --------------------------------------


@dataclass(frozen=True, slots=True)
class NewSnapMoment:
    """A moment drawn at Start, before it is stored. ``fire_at`` stays a ``SecretInstant``."""

    id: UUID
    seq: int
    fire_at: SecretInstant
    created_at: datetime


class SnapMomentStore(Protocol):
    """The ``snap_moments`` rows, write-only for the API (ARCHITECTURE 3, ``fire_at``
    INSERT-only for ``ct_api``): no method returns a moment, its time or a count."""

    async def insert_moments(self, session_id: UUID, moments: Sequence[NewSnapMoment]) -> None:
        """Insert the session's drawn moments, ``scheduled``, in this transaction."""
        ...


# --- Moment job (W15b, wp4-moment-job; ADR-01 as amended) ---------------------------------------


@dataclass(frozen=True, slots=True)
class DueMoment:
    """A drawn moment the moment job may fire, as ``ct_jobs`` reads it (W15b).

    ``fire_at`` stays a ``SecretInstant`` and out of ``repr``: it leaves it only at the job's wait
    and the domain's ``Trigger`` (PATTERNS 47-48). ``session_ended_at`` is the session's end when
    the read saw one; the trigger command reads the session again before it enqueues."""

    moment_id: UUID
    session_id: UUID
    pact_id: UUID
    owner_id: UUID
    session_ended_at: datetime | None
    fire_at: SecretInstant = field(repr=False)


class MomentJobStore(Protocol):
    """The moment job's read of ``snap_moments`` (W15b): ``ct_jobs`` only.

    It is never reachable from ``UnitOfWork``, whose ``snap_moments`` port stays write-only, so no
    API code path can read a moment's time (ARCHITECTURE 3; THREAT-MODEL T7)."""

    async def due_moments(self, start: datetime, end: datetime) -> Sequence[DueMoment]:
        """The ``scheduled`` moments with ``fire_at`` in ``[start, end)`` whose ``snap_now`` row
        does not exist yet, in ``fire_at`` order."""
        ...

    async def any_due(self, start: datetime, end: datetime) -> bool:
        """Whether ``due_moments(start, end)`` would return any moment; reveals no time."""
        ...


class MomentWake(Protocol):
    """Starts a moment-job execution (W15b): one message with no moment id and no time on the
    ``moment-fires`` queue, a doorbell. The database row is the work item."""

    async def wake(self) -> None: ...


class AckWaiter(Protocol):
    """Waits for the foreground ack of a triggered moment (ARCHITECTURE 3.1; W15b decision 6)."""

    async def wait(self, moment_id: UUID, until: datetime) -> bool:
        """True when ``moment.ack`` for ``moment_id`` arrives before ``until``; false at
        ``until``."""
        ...


class CaptureProbe(Protocol):
    """Whether a triggered moment has a captured snap pair (W15b decision 7)."""

    async def captured(self, moment_id: UUID) -> bool: ...


class WarmProcessor(Protocol):
    """Processes a moment's uploaded pair while the job waits out its window (ADR-03; W15b
    decision 8). The media job stays the backstop. ``process`` never waits for the work it
    starts (integration round 3 of W14a, rework F-M1); ``settle`` ends or abandons that work by
    ``until``, the pass's deadline, and never raises."""

    async def process(self, moment_id: UUID) -> None: ...

    async def settle(self, until: datetime) -> None: ...


class LiveSessionProbe(Protocol):
    """Whether a pact has a live session now (AC-2.4): a manual check-in since W7."""

    async def is_live(self, pact_id: UUID) -> bool: ...


class ProviderTokenVerifier(Protocol):
    """Verifies an Apple or Google ID token against the provider's keys."""

    def verify(self, provider: str, id_token: str, nonce: str | None) -> VerifiedIdentity:
        """The verified identity; ``InvalidProviderToken`` on a bad token, ``ProviderUnavailable``
        when the key set cannot be fetched. May block on the network: call it off the loop."""
        ...


class EmailSender(Protocol):
    """Sends a magic link. The link exists in plain text only in this call's argument."""

    def send_magic_link(self, *, to: str, link: str, link_id: UUID) -> None: ...


class IdSource(Protocol):
    """The one source of new row ids (UUIDv7 in production)."""

    def new_id(self) -> UUID: ...


class AccessTokenIssuer(Protocol):
    """Issues the short-lived access token of a signed-in user."""

    @property
    def lifetime_seconds(self) -> int: ...

    def issue(self, user_id: UUID) -> str: ...


class AdminTokenIssuer(Protocol):
    """Issues the admin access token: the admin claim, ``admin_token_minutes``, no refresh
    (ARCHITECTURE 6, W10)."""

    @property
    def admin_lifetime_seconds(self) -> int: ...

    def issue_admin(self, user_id: UUID) -> str: ...


class DevSignInGate(Protocol):
    """The D8 dev sign-in guards (W3 decision 9)."""

    def available(self) -> bool: ...

    def check(self, email: str, passphrase: str) -> bool: ...


# --- Game projections (W7, wp6-projections-stats-api) -----------------------------------------


@dataclass(frozen=True, slots=True)
class ForfeitRecord:
    """A ``forfeit_entries`` row as the ledger reads it (AC-6.4).

    It has no ``currency`` or ``amount_minor``: those columns are amount-ready and no code reads
    them (E6-4). ``settled_at`` and ``settled_by`` are the creditor's settle, set together."""

    id: UUID
    pact_id: UUID
    pact_week_id: UUID
    user_id: UUID
    creditor_id: UUID | None
    forfeit_text: str | None
    created_at: datetime
    settled_at: datetime | None = None
    settled_by: UUID | None = None


class StatsStore(Protocol):
    """The game projections, written in the command's own transaction (W7).

    ``game_facts`` holds one fact per mapped event, keyed by the event's ``seq``; ``xp_entries``
    and ``badge_awards`` are what the pure folds give over those facts, replaced whole per pact
    (and per user for the user-owned badges) under an advisory transaction lock. No row holds a
    counter (AC-6.6). ``settings`` are the numbers the folds read."""

    @property
    def settings(self) -> Settings: ...

    async def lock_replay(self) -> None:
        """Exclusive: the replay, before it reads the events, until the transaction ends.

        Waits for every live projection writer holding ``lock_projection`` and holds each new
        one off, so no fact commits between the replay's read and its clear (round 3, F-m3)."""
        ...

    async def lock_projection(self) -> None:
        """Shared: every live projection writer, before the pact lock, until the transaction
        ends. Live writers never wait for each other on it, only for a replay."""
        ...

    async def lock_pact(self, pact_id: str) -> None:
        """Serialise the pact's rebuilds until the transaction ends (advisory lock)."""
        ...

    async def lock_user(self, user_id: str) -> None:
        """Serialise the user's badge rebuilds until the transaction ends (advisory lock)."""
        ...

    async def insert_fact(self, fact: GameFact) -> bool:
        """Insert the fact; false, and nothing written, when its ``seq`` is already stored."""
        ...

    async def facts_for_pact(self, pact_id: str) -> Sequence[GameFact]:
        """Every fact of the pact, by ``seq``."""
        ...

    async def facts_for_user(self, user_id: str) -> Sequence[GameFact]:
        """Every session fact the user owns or verified, across pacts, by ``seq``."""
        ...

    async def replace_xp(self, pact_id: str, entries: Sequence[XpEntry]) -> None: ...

    async def replace_pact_badges(self, pact_id: str, awards: Sequence[BadgeAward]) -> None: ...

    async def replace_user_badges(self, user_id: str, awards: Sequence[BadgeAward]) -> None: ...

    async def xp_entries(self, pact_id: str) -> Sequence[XpEntry]:
        """The pact's XP entries, by kind, then subject."""
        ...

    async def badges(self, owner_kind: str, owner_ids: Sequence[str]) -> Sequence[BadgeAward]:
        """The badges of these owners of one kind, by owner, then badge."""
        ...

    async def forfeits(self, pact_id: UUID) -> Sequence[ForfeitRecord]:
        """The pact's forfeit entries, oldest first, then by user id."""
        ...

    async def forfeit(self, entry_id: UUID) -> ForfeitRecord | None: ...

    async def settle_forfeit(self, entry_id: UUID, by: UUID, at: datetime) -> bool:
        """Mark the entry settled; true only when it was unsettled (race-safe single use)."""
        ...

    async def clear(self) -> None:
        """Empty the three projection tables: the replay's first step (owner login only)."""
        ...


# --- Trust: reports, blocks, legal holds (W10, wp9-report-block-admin) ---------------------------


@dataclass(frozen=True, slots=True)
class ReportRecord:
    """A ``reports`` row. ``target_kind``, ``reason``, ``status`` and ``outcome`` are the codes of
    ``cotraining.domain.trust``; there is no free text (THREAT-MODEL T13). ``pact_id`` is the
    pact through which the reporter reached the target."""

    id: UUID
    reporter_id: UUID
    target_kind: str
    target_id: UUID
    pact_id: UUID | None
    reason: str
    status: str
    created_at: datetime
    due_at: datetime
    closed_at: datetime | None = None
    closed_by: UUID | None = None
    outcome: str | None = None


@dataclass(frozen=True, slots=True)
class BlockRecord:
    """A ``blocks`` row: ``blocker_id`` blocked ``blocked_id``, ending ``pact_id``."""

    blocker_id: UUID
    blocked_id: UUID
    pact_id: UUID
    created_at: datetime


@dataclass(frozen=True, slots=True)
class LegalHoldRecord:
    """A ``legal_holds`` row: active while ``released_at`` is ``None``."""

    id: UUID
    report_id: UUID
    subject_kind: str
    subject_id: UUID
    placed_by: UUID
    placed_at: datetime
    released_at: datetime | None = None
    released_by: UUID | None = None


class TrustStore(Protocol):
    """Reports, blocks and legal holds, written in the command's own transaction (W10).

    Runs as ``ct_api``: it inserts, updates a report's close columns and a hold's release
    columns, and deletes nothing."""

    async def insert_report(self, report: ReportRecord) -> bool:
        """Insert; false, and nothing written, when the reporter already has an open report on
        the same target with the same reason (``ux_reports_open_target``)."""
        ...

    async def find_open_report(
        self, reporter_id: UUID, target_kind: str, target_id: UUID, reason: str
    ) -> ReportRecord | None:
        """The reporter's open report on the target with this reason (W10 decision 3)."""
        ...

    async def report(self, report_id: UUID) -> ReportRecord | None: ...

    async def lock_report(self, report_id: UUID) -> ReportRecord | None:
        """The report, row-locked until the transaction ends (``SELECT ... FOR UPDATE``)."""
        ...

    async def queue(self) -> Sequence[ReportRecord]:
        """Every report: open ones first, oldest ``due_at`` first, then closed ones, newest
        ``closed_at`` first; ties by id."""
        ...

    async def close_report(self, report: ReportRecord) -> None:
        """Write ``status``, ``closed_at``, ``closed_by`` and ``outcome`` of the report."""
        ...

    async def insert_block(self, block: BlockRecord) -> bool:
        """Insert; false, and nothing written, when the ordered pair is already blocked."""
        ...

    async def blocked_between(self, a: UUID, b: UUID) -> bool:
        """Whether either of the two has blocked the other."""
        ...

    async def find_block(self, blocker_id: UUID, blocked_id: UUID) -> BlockRecord | None:
        """The block ``blocker_id`` placed on ``blocked_id``, if any (one direction only)."""
        ...

    async def insert_hold(self, hold: LegalHoldRecord) -> bool:
        """Insert; false, and nothing written, when the subject already has an active hold."""
        ...

    async def active_hold(self, subject_kind: str, subject_id: UUID) -> LegalHoldRecord | None: ...

    async def active_holds(self) -> Sequence[LegalHoldRecord]:
        """Every active hold, by id."""
        ...

    async def release_hold(self, hold: LegalHoldRecord) -> None:
        """Write ``released_at`` and ``released_by`` of the hold."""
        ...


# --- Pair chat (W12a, wp4b-pair-chat-api; E4-11, AC-4.14) ---------------------------------------


@dataclass(frozen=True, slots=True)
class ChatItemRecord:
    """A ``timeline_items`` row. ``kind`` and ``reaction`` are the codes of
    ``cotraining.domain.chat``; ``body`` is a message's text (``None`` after erasure), ``ref_id``
    the message a reaction is on."""

    id: UUID
    seq: int
    pact_id: UUID
    actor_id: UUID
    kind: str
    ref_id: UUID | None
    body: str | None
    reaction: str | None
    created_at: datetime


class ChatStore(Protocol):
    """The pact's timeline items, written in the command's own transaction (W12a).

    Runs as ``ct_api``: it reads and inserts, and never updates or deletes."""

    async def insert_message(
        self, item_id: UUID, pact_id: UUID, actor_id: UUID, body: str, at: datetime
    ) -> ChatItemRecord:
        """Insert a message; the record carries the ``seq`` the database gave it."""
        ...

    async def insert_reaction(
        self, item_id: UUID, pact_id: UUID, actor_id: UUID, ref_id: UUID, code: str, at: datetime
    ) -> ChatItemRecord | None:
        """Insert a reaction; ``None``, and nothing written, when the member already gave the
        message this code (``ux_timeline_items_reaction``)."""
        ...

    async def find_reaction(self, ref_id: UUID, actor_id: UUID, code: str) -> ChatItemRecord | None:
        """The member's reaction with ``code`` on the message ``ref_id``, if any."""
        ...

    async def get(self, item_id: UUID) -> ChatItemRecord | None: ...

    async def page(
        self, pact_id: UUID, *, before_seq: int | None, after_seq: int | None, limit: int
    ) -> Sequence[ChatItemRecord]:
        """At most ``limit`` items of the pact, oldest first: the first ``limit`` after
        ``after_seq`` when it is given, else the newest ``limit`` below ``before_seq`` (or of all
        items when neither is given)."""
        ...


# --- Erasure, export and retention (W10, wp9-erasure-export-retention; AC-9.2, AC-9.3) ----------


@dataclass(frozen=True, slots=True)
class ErasureRequestRecord:
    """An ``erasure_requests`` row: ``open`` until the completion step runs, ``held`` while a
    legal hold defers it, ``done`` once the account is anonymised. It never stores the
    tombstone id, so nothing links the anonymised events back to the user row."""

    id: UUID
    user_id: UUID
    requested_at: datetime
    due_at: datetime
    status: str
    completed_at: datetime | None = None
    checked_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class ExportRecord:
    """A ``data_exports`` row: one zip in the ``ExportSink`` under ``sink_key``, readable by its
    user until ``expires_at``; ``expired`` once retention removed the file."""

    id: UUID
    user_id: UUID
    status: str
    created_at: datetime
    expires_at: datetime
    size_bytes: int
    sink_key: str


@dataclass(frozen=True, slots=True)
class ExportData:
    """What the export builder packs: per group (``profile``, ``sign_in``, ...), the user's rows
    with JSON-safe values, the user's own events among them. ``others`` are the ids of the
    user's pact partners, which the builder replaces before anything is written."""

    user_id: UUID
    groups: Mapping[str, Sequence[Mapping[str, object]]]
    others: frozenset[str]


@dataclass(frozen=True, slots=True)
class ErasureResult:
    """What one completion did: how many of the user's export rows it kept (their file could
    not be deleted: retention expires them later, rework round 2), and the pacts whose
    ``game_facts`` lost the user as verifier, whose projections are rebuilt."""

    exports_kept: int
    pacts: tuple[UUID, ...]


class ErasureRequestTaken(Exception):
    """The user's open request was inserted by a concurrent call first (the partial unique index
    ``ux_erasure_requests_open``; review of round 2, F-m8); the command is rolled back and the
    open request answered."""


class ErasureStore(Protocol):
    """Account deletion (W10). The request methods run as ``ct_api``; the completion methods
    run as ``ct_erasure``, whose grants (revision 0010) allow exactly what ``erase_user`` does."""

    # --- request phase (``ct_api``) -------------------------------------------------------

    async def open_request(self, user_id: UUID) -> ErasureRequestRecord | None:
        """The user's request that is not ``done``, if any."""
        ...

    async def insert_request(self, request: ErasureRequestRecord) -> None:
        """Insert the request; raise ``ErasureRequestTaken`` when the user already has an open
        one (a concurrent call won the race)."""
        ...

    async def mark_requested(self, user_id: UUID, at: datetime) -> None:
        """Set ``users.erasure_requested_at``: sign-in and refresh are refused from now on."""
        ...

    async def revoke_all_refresh(self, user_id: UUID, at: datetime) -> int:
        """Revoke every unrevoked refresh token of the user; return how many."""
        ...

    async def delete_devices(self, user_id: UUID) -> int:
        """Delete every device (push token) of the user; return how many."""
        ...

    # --- completion phase (``ct_erasure``) ------------------------------------------------

    async def pending_requests(
        self, limit: int, settled_before: datetime
    ) -> Sequence[ErasureRequestRecord]:
        """Requests ``open`` or ``held`` made at or before ``settled_before``, at most ``limit``:
        open before held, then the one looked at longest ago (``checked_at``, never first), then
        the oldest; so no group of waiting requests starves the rest (rework round 2)."""
        ...

    async def mark_checked(self, request_id: UUID, at: datetime) -> None:
        """Record that a beat looked at the request and did not complete it."""
        ...

    async def open_pacts(self, user_id: UUID) -> Sequence[UUID]:
        """The ``active`` or ``paused`` pacts the user still sits in (``left_at`` unset):
        completion waits while there is one. A ``pending`` pact never blocks: nobody can sign it
        for the user after the request (rework round 3, F-M3)."""
        ...

    async def export_keys(self, user_id: UUID) -> Sequence[str]:
        """The ``ExportSink`` keys of every export row of the user."""
        ...

    async def claim(self, request_id: UUID) -> ErasureRequestRecord | None:
        """The request, row-locked for this unit, when it is not ``done`` and no other unit
        holds it (``FOR UPDATE SKIP LOCKED``); ``None`` otherwise."""
        ...

    async def mark_held(self, request_id: UUID) -> None:
        """Mark a request ``held``: a legal hold defers it; the next beat asks again."""
        ...

    async def erase_user(
        self, user_id: UUID, tombstone_id: UUID, at: datetime, exports_deleted: Sequence[str]
    ) -> ErasureResult:
        """Anonymise the user in this unit: events get ``tombstone_id`` as actor and lose every
        payload value equal to the user's id; personal rows are deleted and free text cleared
        per ``cotraining.app.erasure.model.PERSONAL_DATA_MAP``; ``users.erased_at`` is set. Of
        the user's export rows only those whose key is in ``exports_deleted`` (their file is
        gone) are deleted; the rest are kept and counted."""
        ...

    async def complete(self, request_id: UUID, at: datetime) -> None:
        """Mark the request ``done`` at ``at``."""
        ...


class ExportStore(Protocol):
    """The data export's rows, as ``ct_api`` (W10). Events come through the one-actor function
    ``ct_export_events`` (revision 0010), never a SELECT on ``domain_events``."""

    async def export_data(self, user_id: UUID) -> ExportData | None:
        """Everything the export packs for the user; ``None`` when the user does not exist."""
        ...

    async def insert_export(self, record: ExportRecord) -> None: ...

    async def get_export(self, export_id: UUID) -> ExportRecord | None: ...

    async def lock_user(self, user_id: UUID) -> None:
        """Lock the user row for this unit, so one user's export requests run one at a time."""
        ...

    async def ready_export(
        self, user_id: UUID, since: datetime, now: datetime
    ) -> ExportRecord | None:
        """The user's newest ``ready`` export created at or after ``since`` and expiring after
        ``now``; ``None`` when there is none."""
        ...


@dataclass(frozen=True, slots=True)
class RetentionCandidate:
    """One row a retention step may delete: its id, the user it belongs to (``None`` for a
    magic link, which names an address only) and, for an export, its sink key."""

    id: UUID
    user_id: UUID | None
    sink_key: str | None = None


class RetentionStore(Protocol):
    """The tick's retention steps, as ``ct_jobs``: one transaction per step (W10). Deleting an
    expired credential or a delivered push is bookkeeping, not domain state: it writes no
    ``domain_events`` row, as the outbox drain does not (W10 decision 6)."""

    async def __aenter__(self) -> Self: ...

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...

    async def due(
        self, kind: str, before: datetime, limit: int, offset: int = 0
    ) -> Sequence[RetentionCandidate]:
        """Up to ``limit`` rows of ``kind`` whose retention ran out before ``before``, after
        skipping the first ``offset`` in the same order (the step pages past held rows)."""
        ...

    async def remove(self, kind: str, ids: Sequence[UUID]) -> int:
        """Delete these rows of ``kind`` (an export row is marked ``expired`` instead)."""
        ...

    async def mark_delete_failed(self, ids: Sequence[UUID], at: datetime) -> None:
        """Record a failed file delete on these export rows (bookkeeping, no event), so they
        sort behind untried rows (``delete_attempted_at``; review of round 2, F-m9)."""
        ...

    async def commit(self) -> None: ...


# The subject kind ``LegalHold.held_subjects`` holds by user id; every adapter and caller reads it
# from here, beside the port (review of round 4, F-m4).
HOLD_USER = "user"


class LegalHold(Protocol):
    """Whether data is under a legal hold (slice wp9-report-block-admin owns the hold itself).
    Erasure and retention ask it first and leave held data alone (W10 decision 4)."""

    async def user_held(self, user_id: UUID) -> bool:
        """Whether any hold names the user: erasure's completion is deferred while one does."""
        ...

    async def held_subjects(self, kind: str, ids: Sequence[UUID]) -> frozenset[UUID]:
        """The ids among ``ids`` of subject ``kind`` (``user``, ``media_asset``, ...) a hold
        names."""
        ...


class BlobEraser(Protocol):
    """Removes a user's blobs at once on ``DELETE /v1/me`` (AC-9.2), in both containers.
    Production wires ``cotraining.adapters.azure.blobs.AzureBlobEraser`` when a storage account is
    configured (W14a, wp4-media-pipeline) and ``NoBlobsYet`` otherwise; tests a recording fake."""

    async def erase_user_blobs(self, user_id: UUID) -> int: ...


class ExportSink(Protocol):
    """Where an export zip is kept until it expires. A local-file adapter and an in-memory fake
    exist; the blob adapter is a named follow-up of W14a (``wp4-media-pipeline``)."""

    async def put(self, key: str, data: bytes) -> None: ...

    async def get(self, key: str) -> bytes | None: ...

    async def delete(self, key: str) -> None: ...


class AssetRetention(Protocol):
    """Day-91 media expiry (AC-9.3) behind a port: ``cotraining.adapters.db.snaps.
    SqlAssetRetention`` expires ready snaps (revision 0016, W14a) and deletes their renditions; it
    must skip every snap ``held`` names, by the snap or by its owner."""

    async def expire_due(self, now: datetime, held: LegalHold) -> int: ...


# --- Media (W14a, wp4-media-pipeline; AC-4.1 to AC-4.4) ---------------------------------------

# The two private containers of the storage account (``infra/main.bicep``): raw uploads, kept a
# day by the lifecycle rule, and the processed renditions partners read.
UPLOADS = "uploads"
PROOFS = "proofs"
# The legal-hold subject kind of a snap (no hold of this kind can be placed yet, W14a item 8).
HOLD_SNAP = "snap"


@dataclass(frozen=True, slots=True, repr=False)
class SignedUrl:
    """A short-lived signed URL for one blob. ``repr`` hides it: a SAS URL is a bearer
    credential and never goes in a log line (THREAT-MODEL T5/T6)."""

    url: str
    expires_at: datetime

    def __repr__(self) -> str:
        return f"SignedUrl(expires_at={self.expires_at.isoformat()})"


@dataclass(frozen=True, slots=True)
class BlobInfo:
    """What the store says about a blob: its size in bytes and its stored content type."""

    size: int
    content_type: str | None


class BlobMissing(Exception):
    """The blob does not exist."""


class BlobTooLarge(Exception):
    """The blob is larger than the caller allows."""


class BlobStore(Protocol):
    """The blob store (ARCHITECTURE 2.2, the ``BlobStore`` port). Its methods block on the
    network: the application calls them through ``asyncio.to_thread`` (``services/api/AGENTS.md``).

    ``upload_url`` signs one blob for create and write only, ``read_url`` one blob for read only;
    both are user-delegation SAS, never an account key (AC-4.1, AC-4.4)."""

    def upload_url(
        self, container: str, name: str, content_type: str, expires_at: datetime
    ) -> SignedUrl: ...

    def read_url(self, container: str, name: str, expires_at: datetime) -> SignedUrl: ...

    def stat(self, container: str, name: str) -> BlobInfo | None:
        """The blob's size and type, or ``None`` when it does not exist."""
        ...

    def download(self, container: str, name: str, max_bytes: int) -> bytes:
        """The blob's bytes; ``BlobTooLarge`` above ``max_bytes``, ``BlobMissing`` if absent."""
        ...

    def put(self, container: str, name: str, data: bytes, content_type: str) -> None: ...

    def delete(self, container: str, name: str) -> None:
        """Delete the blob; a missing blob is not an error."""
        ...

    def delete_prefix(self, container: str, prefix: str) -> int:
        """Delete every blob whose name starts with ``prefix``; return how many."""
        ...


class MediaWakeup(Protocol):
    """Wakes the media job (the ``media-jobs`` queue, KEDA). A message only wakes it: the
    ``snaps`` rows are the work list, so a lost message loses no snap. Blocking calls."""

    def wake(self, delay_seconds: int = 0) -> None:
        """Post one wake-up message, invisible for ``delay_seconds`` (0: at once); the job's
        re-wake delays it by the retry backoff (rework round 1, F-m7)."""
        ...

    def drain(self) -> int:
        """Delete the waiting wake-up messages; return how many (the job, before it claims)."""
        ...


@dataclass(frozen=True, slots=True)
class SnapRecord:
    """A ``snaps`` row (revision 0016). ``side`` and ``status`` are ``cotraining.domain.snaps``
    codes; the three blob columns are names inside the private containers, never a URL."""

    id: UUID
    user_id: UUID
    planned_session_id: UUID
    side: str
    status: str
    content_type: str
    created_at: datetime
    upload_expires_at: datetime
    byte_size: int | None = None
    upload_blob: str | None = None
    display_blob: str | None = None
    thumb_blob: str | None = None
    attempts: int = 0
    failure_code: str | None = None
    uploaded_at: datetime | None = None
    ready_at: datetime | None = None
    expired_at: datetime | None = None


class SnapStore(Protocol):
    """The ``snaps`` rows in the command's own transaction, as ``ct_api`` (W14a)."""

    async def insert(self, snap: SnapRecord) -> None: ...

    async def get(self, snap_id: UUID) -> SnapRecord | None: ...

    async def lock(self, snap_id: UUID) -> SnapRecord | None:
        """The snap, row-locked until the transaction ends."""
        ...

    async def count_open(self, session_id: UUID, side: str, now: datetime) -> int:
        """The session's snaps of ``side`` that count against the per-side cap at ``now``: not
        ``rejected``, and not an upload URL that expired unused (``counts_toward_cap``)."""
        ...

    async def mark_uploaded(self, snap_id: UUID, byte_size: int, at: datetime) -> bool:
        """``pending_upload -> uploaded``; ``False`` when the snap was not pending."""
        ...

    async def mark_rejected(self, snap_id: UUID, code: str) -> bool:
        """``pending_upload -> rejected`` with ``code``, the upload name cleared."""
        ...


class MediaClaims(Protocol):
    """The media job's claims on ``snaps``, as ``ct_jobs``, each in its own transaction.

    A claim is conditional (TECH-SPEC ADR-03): it takes ``uploaded`` rows whose last claim is
    older than ``backoff_seconds`` (a snap released for a retry waits, rework round 2, F-M1), and
    ``processing`` rows whose claim is older than the lease, with ``FOR UPDATE SKIP LOCKED``, so two
    executions never take the same row; it counts the attempt. Every later write is conditional on
    ``processing`` and returns whether it changed the row."""

    async def claim(
        self, now: datetime, lease_seconds: int, limit: int, backoff_seconds: int = 0
    ) -> Sequence[SnapRecord]: ...

    async def erasure_requested(self, user_id: UUID) -> bool:
        """Whether the snap owner's account deletion is requested (``users.erasure_requested_at``):
        the job then writes no rendition of theirs and deletes what it wrote (F-C1)."""
        ...

    async def finish_ready(self, snap_id: UUID, display: str, thumb: str, at: datetime) -> bool:
        """``processing -> ready`` with the rendition names; the upload name cleared. ``False``
        also when the owner's account deletion is requested (rework round 2, F-C1)."""
        ...

    async def release_retry(self, snap_id: UUID, code: str) -> bool:
        """``processing -> uploaded`` for another try, with the last failure's code."""
        ...

    async def mark_failed(self, snap_id: UUID, code: str) -> bool:
        """``processing -> failed`` with ``code``, the upload name cleared."""
        ...


class MetricsReader(Protocol):
    """The raw counts of the AC-10.2 beta metrics (W12b, wp10-admin-metrics-crash): aggregates
    only, never a row, an id or a text column. ``SqlMetricsReader`` reads the projection tables as
    ``ct_api``; tests use a fake."""

    async def counts(
        self, *, as_of: datetime, survival_days: int, renewal_window_hours: int
    ) -> MetricCounts: ...


@dataclass(frozen=True, slots=True)
class CrashEvent:
    """What one unhandled exception reports (W12b, Q-P8 open): these five fields and no more.

    It never carries the exception's message or arguments, a traceback's text, the request path
    (which holds ids), a query string, a header, a body or any user field, so no provider adapter
    chosen later can leak personal data through it (DECISIONS W12b item 8).
    """

    component: str
    exception_type: str
    route: str | None
    occurred_at: datetime
    release: str


class CrashReporter(Protocol):
    """Where crash events go. ``NoopCrashReporter`` is the only adapter until David decides Q-P8
    (provider, region, consent); a provider adapter is default off and reads its DSN from the
    environment, never from the repository."""

    def report(self, event: CrashEvent) -> None: ...


# --- Live channel (W14e, wp4-live-channel) ----------------------------------------------------


class NotificationSource(Protocol):
    """One replica's subscription to the live channel's notifications (ARCHITECTURE 4, ADR-02).

    ``start`` begins delivering every notification payload to ``on_payload`` on the caller's event
    loop and calls ``on_gap`` after a lost connection is restored, because notifications sent in
    the gap are lost; ``stop`` ends it. The adapter is ``cotraining.adapters.db.listen.PgListener``
    (one ``LISTEN`` connection per replica); tests use ``tests.fakes.FakeNotificationSource``.
    """

    async def start(
        self, on_payload: Callable[[str], None], on_gap: Callable[[], None]
    ) -> None: ...

    async def stop(self) -> None: ...
