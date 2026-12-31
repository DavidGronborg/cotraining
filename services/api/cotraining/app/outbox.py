"""The transactional outbox (E7-1, AC-7.1): enqueue a push with its cause, drain it with retries.

Enqueue. A command handler calls ``enqueue_push`` inside ``run_command``: the message goes
through ``uow.outbox`` on the command's own transaction, so it commits or rolls back with the
command's one event and is never a second event (W5 decision 1). Its ``dedupe_key`` names the
trigger, the entity that caused it and the recipient; the store writes a key once, so one cause
yields one message per recipient however often the cause is handled (W5 decision 2). The body is
rendered from the push copy catalogue (``cotraining.domain.push_copy``), and quiet hours are
resolved here, at enqueue, in the recipient's time zone: ``send_after`` is the instant the
message may go (W5 decision 3). The payload also keeps that zone and the quiet policy, so the
drain applies quiet hours again to a row it claims late and to every retry (W5 decision 12).

Drain. ``OutboxDrainer.drain_once`` claims due rows one at a time, each in its own
``OutboxDrainUnit`` transaction, sends one ``PushMessage`` per device token through the
``PushSender`` port, all of a row's devices in one ``send_many`` call (W14c), and records the
outcome: held, with no send, when the row is claimed inside
the recipient's quiet hours; sent; retried after ``retry_delay`` (exponential, capped, then moved
out of the quiet window); or given up, at ``outbox_max_attempts``, when nothing can be delivered,
or when the payload cannot be read (W5 decisions 4 and 12). A pass that raises after its claim is
rolled back and then counted as a failed attempt of that row in a fresh unit, so the row moves
back and stops blocking the rows behind it (W5 decision 13). Delivery is at least once: a crash
between a send and its commit sends that message again. ``last_error`` holds one of the fixed
codes below, never an exception's text, a token or a body.

The first trigger that enqueues is ``plan_locked``, from the tick's plan-lock step (W6,
``wp3-planning-api``: ``cotraining.app.planning.tick``); the manual check-in (W7,
``wp5-manual-checkin-api``: ``cotraining.app.checkin``) enqueues ``session_started``,
``session_finished``, ``proof_approved``, ``proof_disputed`` and ``session_missed``; the tick's
``cotraining.app.notify.tick.NotifyTick`` the scheduled reminders, and
``cotraining.app.notify.service.NudgeService`` the nudges and call-outs (W12a,
``wp7-triggers-nudges``). Each trigger's recipient, timing and quiet policy is a row of
``cotraining.domain.notify.POLICY``. A trigger with two reminders for one cause (``plan_not_set``,
``verification_pending``) adds an ``occasion`` to its key. A ``silent`` row is never held: claimed
inside the recipient's quiet hours it is sent with ``PushMessage.silent`` (AC-7.3). The tick job
runs the drain only when it is given a ``PushSender``: the Expo adapter
(``cotraining.adapters.push.expo``) is wired only when ``COTRAINING_PUSH_SENDER`` is ``expo``
(cotraining-D12 amends D6; W14c), so otherwise a queued message is never sent.

Give up. ``OutboxDrainer.give_up`` settles one unsent row as given up with a fixed code, through
the same claim the drain uses, so a row another unit is sending is left alone. The moment job
(W15b, ``wp4-moment-job``: ``cotraining.app.moment.service``) uses it to cancel its own
``snap_now`` row on a foreground ack (``foreground_acked``) and when the capture window closes
(``window_closed``), so a retry never invites a capture after the window. The dedupe key stays,
so the moment is still pushed at most once. It is drain bookkeeping and writes no event (W5
decision 5). A row may also carry an expiry instant in its payload (``expires_at``; the moment
job's ``snap_now`` gives its window's end, W15f): the drain itself gives up a row claimed at or
past it (``window_closed``) with no send, so a row whose owner died or could not cancel it never
goes out after the window. An expiry that cannot be read fails closed (``malformed``). The
moment job also runs ``drain_once`` itself after the ack wait, because the tick's drain runs only
once per beat.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from cotraining.app.ports import (
    Clock,
    OutboxDrainUnit,
    OutboxMessage,
    OutboxRecord,
    PushMessage,
    PushOutcome,
    PushRecipient,
    PushSender,
    UnitOfWork,
)
from cotraining.domain import push_copy
from cotraining.domain.push_copy import Lang, Trigger
from cotraining.domain.quiet_hours import QuietPolicy, in_quiet_window, release_at
from cotraining.domain.zone_time import require_aware
from cotraining.settings import Settings

# The fixed ``last_error`` codes (W5 decisions 4, 12 and 13).
NO_DEVICE = "no_device"
UNREGISTERED = "unregistered"
RETRYABLE = "retryable"
SENDER_ERROR = "sender_error"
RETRY_LIMIT = "retry_limit"
MALFORMED = "malformed"
DRAIN_ERROR = "drain_error"
# The moment job's cancels (W15b): a foreground ack, and the capture window's close.
FOREGROUND_ACKED = "foreground_acked"
WINDOW_CLOSED = "window_closed"
ERROR_CODES = frozenset(
    {
        NO_DEVICE,
        UNREGISTERED,
        RETRYABLE,
        SENDER_ERROR,
        RETRY_LIMIT,
        MALFORMED,
        DRAIN_ERROR,
        FOREGROUND_ACKED,
        WINDOW_CLOSED,
    }
)

# The payload keys (W5 decision 12): the rendered text, the recipient's zone, the quiet policy.
BODY = "body"
ZONE = "tz"
QUIET = "quiet"
# W15f: an optional instant after which the row must not be sent (ISO 8601, aware).
EXPIRES = "expires_at"

_SENT = "sent"
_RETRIED = "retried"
_GIVEN_UP = "given_up"
_HELD = "held"
_SKIPPED = "skipped"


def dedupe_key(
    trigger: Trigger, entity_id: UUID, recipient_id: UUID, occasion: str | None = None
) -> str:
    """The one-cause-one-message key: ``<trigger>:<entity_id>:<recipient_id>``, with
    ``:<occasion>`` when one cause has several reminders (W12a); unchanged without one."""
    key = f"{trigger.value}:{entity_id}:{recipient_id}"
    return key if occasion is None else f"{key}:{occasion}"


def retry_delay(attempts: int, settings: Settings) -> timedelta:
    """The wait after a failure, given the attempts made before it: the base doubled, capped."""
    if attempts < 0:
        raise ValueError("attempts must not be negative")
    seconds = min(
        settings.outbox_backoff_base_seconds * (1 << attempts),
        settings.outbox_backoff_cap_seconds,
    )
    return timedelta(seconds=seconds)


async def enqueue_push(
    uow: UnitOfWork,
    *,
    message_id: UUID,
    trigger: Trigger,
    entity_id: UUID,
    recipient: PushRecipient,
    lang: Lang,
    variant_index: int,
    partner_first_name: str,
    due_at: datetime,
    policy: QuietPolicy,
    now: datetime,
    settings: Settings,
    occasion: str | None = None,
    expires_at: datetime | None = None,
) -> bool:
    """Write one push for ``recipient`` in the command's transaction; false when deduplicated.

    With ``expires_at`` the drain gives the row up, unsent, once it is claimed at or after it."""
    require_aware(now, "now")
    body = push_copy.render(trigger, lang, variant_index, partner_first_name)
    send_after = release_at(
        due_at,
        ZoneInfo(recipient.timezone),
        start_minute=settings.quiet_hours_start_minute,
        end_minute=settings.quiet_hours_end_minute,
        policy=policy,
    )
    payload = {BODY: body, ZONE: recipient.timezone, QUIET: policy.value}
    if expires_at is not None:
        require_aware(expires_at, "expires_at")
        payload[EXPIRES] = expires_at.isoformat()
    message = OutboxMessage(
        id=message_id,
        user_id=recipient.id,
        kind=trigger.value,
        payload=payload,
        send_after=send_after,
        dedupe_key=dedupe_key(trigger, entity_id, recipient.id, occasion),
        created_at=now,
    )
    return await uow.outbox.insert(message)


@dataclass(frozen=True, slots=True)
class DrainReport:
    """What one drain pass did: messages sent, put back for a retry, given up, and held."""

    sent: int = 0
    retried: int = 0
    given_up: int = 0
    held: int = 0


@dataclass(frozen=True, slots=True)
class _Quiet:
    """The quiet-hours inputs a row carries: the recipient's zone and the policy."""

    zone: ZoneInfo
    policy: QuietPolicy


def _read_payload(payload: Mapping[str, str]) -> tuple[str, _Quiet, datetime | None] | None:
    """The body, the quiet-hours inputs and the expiry (``None`` without one) of a row's payload;
    ``None`` when it cannot be read, including an expiry that is not an aware instant."""
    body = payload.get(BODY)
    zone = payload.get(ZONE)
    quiet = payload.get(QUIET)
    if not body or not zone or not quiet:
        return None
    expires: datetime | None = None
    try:
        read = _Quiet(zone=ZoneInfo(zone), policy=QuietPolicy(quiet))
        if EXPIRES in payload:
            expires = datetime.fromisoformat(payload[EXPIRES])
    except (ZoneInfoNotFoundError, ValueError, TypeError):
        return None
    if expires is not None and expires.utcoffset() is None:
        return None  # a naive expiry cannot be compared: fail closed
    return body, read, expires


class OutboxDrainer:
    """Sends due outbox messages through a ``PushSender``, one row per transaction."""

    def __init__(
        self,
        unit_factory: Callable[[], OutboxDrainUnit],
        sender: PushSender,
        clock: Clock,
        settings: Settings,
    ) -> None:
        self._unit_factory = unit_factory
        self._sender = sender
        self._clock = clock
        self._settings = settings

    async def drain_once(self) -> DrainReport:
        """Handle at most ``outbox_drain_batch`` due messages; stop early when none is due."""
        counts = {_SENT: 0, _RETRIED: 0, _GIVEN_UP: 0, _HELD: 0}
        for _ in range(self._settings.outbox_drain_batch):
            failed: UUID | None = None
            outcome = _SKIPPED
            async with self._unit_factory() as unit:
                now = self._clock.now()
                record = await unit.claim_next(now)
                if record is None:
                    break
                try:
                    outcome = await self._deliver(unit, record, now)
                    await unit.commit()
                except Exception:  # rolled back on exit; counted against the row below
                    failed = record.id
            if failed is not None:
                outcome = await self._record_failure(failed)
            if outcome in counts:
                counts[outcome] += 1
        return DrainReport(
            sent=counts[_SENT],
            retried=counts[_RETRIED],
            given_up=counts[_GIVEN_UP],
            held=counts[_HELD],
        )

    async def give_up(self, record_id: UUID, code: str) -> bool:
        """Settle the unsent row ``record_id`` as given up with ``code`` (W15b); false when it is
        already sent or given up, or another unit holds it. ``code`` is one of ``ERROR_CODES``."""
        if code not in ERROR_CODES:
            raise ValueError("code is not a fixed outbox error code")
        async with self._unit_factory() as unit:
            record = await unit.claim(record_id)
            if record is None:
                return False
            await unit.mark_given_up(record.id, self._clock.now(), record.attempts, code)
            await unit.commit()
        return True

    def _release(self, at: datetime, quiet: _Quiet) -> datetime:
        """``at``, or the end of the recipient's quiet window when ``at`` falls inside it."""
        return release_at(
            at,
            quiet.zone,
            start_minute=self._settings.quiet_hours_start_minute,
            end_minute=self._settings.quiet_hours_end_minute,
            policy=quiet.policy,
        )

    async def _send_all(self, messages: Sequence[PushMessage]) -> list[PushOutcome | None]:
        """One outcome per message from one ``send_many`` call; all ``None`` when the sender
        raised or answered with the wrong count (its text is dropped)."""
        try:
            outcomes = list(await self._sender.send_many(messages))
        except Exception:  # any sender failure is a retry, never a crash of the drain
            return [None] * len(messages)
        if len(outcomes) != len(messages):
            return [None] * len(messages)
        return list(outcomes)

    async def _record_failure(self, record_id: UUID) -> str:
        """Count a pass that raised as a failed attempt of its row, in a fresh unit (decision 13).

        The row is retried after the backoff, out of the quiet window when its payload can be
        read, or given up at the limit, with ``drain_error``; a row another unit now holds, or
        one already settled, is left alone. An error here propagates: the database is failing.
        """
        async with self._unit_factory() as unit:
            record = await unit.claim(record_id)
            if record is None:
                return _SKIPPED
            now = self._clock.now()
            attempts = record.attempts + 1
            if attempts >= self._settings.outbox_max_attempts:
                await unit.mark_given_up(record.id, now, attempts, DRAIN_ERROR)
                outcome = _GIVEN_UP
            else:
                send_after = now + retry_delay(record.attempts, self._settings)
                read = _read_payload(record.payload)
                if read is not None:
                    send_after = self._release(send_after, read[1])
                await unit.mark_retry(record.id, attempts, send_after, DRAIN_ERROR)
                outcome = _RETRIED
            await unit.commit()
        return outcome

    async def _deliver(self, unit: OutboxDrainUnit, record: OutboxRecord, now: datetime) -> str:
        read = _read_payload(record.payload)
        if read is None:
            await unit.mark_given_up(record.id, now, record.attempts, MALFORMED)
            return _GIVEN_UP
        body, quiet, expires = read
        # Past its expiry the row is given up unsent, whoever owns it (W15f): a snap-now push
        # must never invite a capture after the window (F-M1).
        if expires is not None and now >= expires:
            await unit.mark_given_up(record.id, now, record.attempts, WINDOW_CLOSED)
            return _GIVEN_UP
        # Quiet hours again at the claim: a row claimed late (the drain was down, or it was
        # enqueued before a window began) must not go out inside the window (AC-7.3).
        hold_until = self._release(now, quiet)
        if hold_until > now:
            await unit.mark_held(record.id, hold_until)
            return _HELD
        tokens = await unit.push_tokens(record.user_id)
        if not tokens:
            await unit.mark_given_up(record.id, now, record.attempts, NO_DEVICE)
            return _GIVEN_UP
        # A silent row is never held (AC-7.3): inside the window it goes without sound.
        silent = quiet.policy is QuietPolicy.silent and in_quiet_window(
            now,
            quiet.zone,
            start_minute=self._settings.quiet_hours_start_minute,
            end_minute=self._settings.quiet_hours_end_minute,
        )
        outcomes = await self._send_all(
            [
                PushMessage(token=token, kind=record.kind, body=body, silent=silent)
                for token in tokens
            ]
        )
        attempts = record.attempts + 1
        if PushOutcome.delivered in outcomes:
            await unit.mark_sent(record.id, now, attempts)
            return _SENT
        if all(outcome is PushOutcome.unregistered for outcome in outcomes):
            await unit.mark_given_up(record.id, now, attempts, UNREGISTERED)
            return _GIVEN_UP
        if attempts >= self._settings.outbox_max_attempts:
            await unit.mark_given_up(record.id, now, attempts, RETRY_LIMIT)
            return _GIVEN_UP
        # A sender that raised (``None``) or a message the provider refused (``rejected``) is a
        # sender error; otherwise every failure was transient (W14c).
        error = SENDER_ERROR if None in outcomes or PushOutcome.rejected in outcomes else RETRYABLE
        # The retry moves out of the quiet window too: a backoff ending inside it waits for its
        # end, so a retry never goes out inside the window (AC-7.3, W5 decision 12).
        send_after = self._release(now + retry_delay(record.attempts, self._settings), quiet)
        await unit.mark_retry(record.id, attempts, send_after, error)
        return _RETRIED
