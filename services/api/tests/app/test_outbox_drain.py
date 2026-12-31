"""The outbox drain: sends due messages, backs off on failure and gives up at the limit (fakes)."""

from __future__ import annotations

import dataclasses
import uuid
from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta

import pytest

from cotraining.app.outbox import (
    DRAIN_ERROR,
    ERROR_CODES,
    FOREGROUND_ACKED,
    MALFORMED,
    NO_DEVICE,
    RETRY_LIMIT,
    RETRYABLE,
    SENDER_ERROR,
    UNREGISTERED,
    WINDOW_CLOSED,
    DrainReport,
    OutboxDrainer,
    retry_delay,
)
from cotraining.app.ports import OutboxMessage, PushMessage, PushOutcome
from cotraining.settings import DEFAULTS, Settings
from tests.fakes import (
    InMemoryOutboxDrainUnit,
    InMemoryOutboxStore,
    OutboxRow,
    RecordingPushSender,
    SettableClock,
)

AT = datetime(2026, 12, 26, 10, 0, tzinfo=UTC)  # 11:00 in Copenhagen: outside quiet hours
CPH_NAME = "Europe/Copenhagen"
USER = uuid.UUID(int=1)
BASE = timedelta(seconds=DEFAULTS.outbox_backoff_base_seconds)


def _device(n: int) -> str:
    return f"push-synthetic-{n}"


class Rig:
    def __init__(self, settings: Settings = DEFAULTS) -> None:
        self.store = InMemoryOutboxStore()
        self.clock = SettableClock(AT)
        self.settings = settings
        self._next = 100

    async def enqueue(
        self,
        *,
        user: uuid.UUID = USER,
        send_after: datetime = AT,
        quiet: str = "hold",
        payload: dict[str, str] | None = None,
    ) -> uuid.UUID:
        self._next += 1
        message_id = uuid.UUID(int=self._next)
        if payload is None:
            payload = {"body": f"synthetic body {self._next}", "tz": CPH_NAME, "quiet": quiet}
        await self.store.insert(
            OutboxMessage(
                id=message_id,
                user_id=user,
                kind="proof_approved",
                payload=payload,
                send_after=send_after,
                dedupe_key=f"proof_approved:{message_id}:{user}",
                created_at=AT,
            )
        )
        return message_id

    async def drain(
        self,
        sender: RecordingPushSender,
        unit: Callable[[InMemoryOutboxStore], InMemoryOutboxDrainUnit] = InMemoryOutboxDrainUnit,
    ) -> DrainReport:
        drainer = OutboxDrainer(lambda: unit(self.store), sender, self.clock, self.settings)
        return await drainer.drain_once()

    def row(self, message_id: uuid.UUID) -> OutboxRow:
        return self.store.tables.rows[message_id]


async def test_a_due_message_is_sent_to_every_device() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(2), _device(1)]
    message_id = await rig.enqueue()
    sender = RecordingPushSender()

    assert await rig.drain(sender) == DrainReport(sent=1)

    assert [m.token for m in sender.sent] == [_device(1), _device(2)]
    assert {m.body for m in sender.sent} == {"synthetic body 101"}
    row = rig.row(message_id)
    assert row.sent_at == AT
    assert row.attempts == 1
    assert row.last_error is None
    # Sent once: the next drain finds nothing.
    assert await rig.drain(sender) == DrainReport()
    assert len(sender.sent) == 2


async def test_a_message_not_yet_due_is_not_sent() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    await rig.enqueue(send_after=AT + timedelta(minutes=1))
    sender = RecordingPushSender()
    assert await rig.drain(sender) == DrainReport()
    assert sender.sent == []


async def test_a_retryable_failure_backs_off() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    message_id = await rig.enqueue()
    sender = RecordingPushSender([PushOutcome.retryable])

    assert await rig.drain(sender) == DrainReport(retried=1)
    row = rig.row(message_id)
    assert row.attempts == 1
    assert row.send_after == AT + BASE
    assert row.last_error == RETRYABLE
    assert row.sent_at is None

    rig.clock.advance(BASE - timedelta(seconds=1))
    assert await rig.drain(sender) == DrainReport()
    assert len(sender.sent) == 1

    rig.clock.advance(timedelta(seconds=1))
    assert await rig.drain(sender) == DrainReport(sent=1)
    assert rig.row(message_id).attempts == 2


@pytest.mark.parametrize(
    ("attempts", "seconds"),
    [(0, 60), (1, 120), (2, 240), (3, 480), (6, 3600), (40, 3600)],
)
def test_retry_delay_doubles_and_is_capped(attempts: int, seconds: int) -> None:
    assert retry_delay(attempts, DEFAULTS) == timedelta(seconds=seconds)


def test_retry_delay_refuses_negative_attempts() -> None:
    with pytest.raises(ValueError, match="attempts"):
        retry_delay(-1, DEFAULTS)


async def test_successive_failures_follow_the_backoff_then_give_up() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    message_id = await rig.enqueue()
    limit = DEFAULTS.outbox_max_attempts
    sender = RecordingPushSender([PushOutcome.retryable] * (limit + 1))

    waits: list[timedelta] = []
    for _ in range(limit - 1):
        before = rig.clock.now()
        assert await rig.drain(sender) == DrainReport(retried=1)
        wait = rig.row(message_id).send_after - before
        waits.append(wait)
        rig.clock.advance(wait)
    assert waits == [retry_delay(n, DEFAULTS) for n in range(limit - 1)]
    assert waits[:4] == [timedelta(seconds=s) for s in (60, 120, 240, 480)]

    assert await rig.drain(sender) == DrainReport(given_up=1)
    row = rig.row(message_id)
    assert row.attempts == limit
    assert row.last_error == RETRY_LIMIT
    assert row.given_up_at == rig.clock.now()
    assert len(sender.sent) == limit

    rig.clock.advance(timedelta(days=1))
    assert await rig.drain(sender) == DrainReport()
    assert len(sender.sent) == limit


async def test_the_cap_bounds_the_wait() -> None:
    settings = dataclasses.replace(DEFAULTS, outbox_max_attempts=40)
    rig = Rig(settings)
    rig.store.devices[USER] = [_device(1)]
    message_id = await rig.enqueue()
    sender = RecordingPushSender([PushOutcome.retryable] * 10)
    for _ in range(10):
        before = rig.clock.now()
        await rig.drain(sender)
        wait = rig.row(message_id).send_after - before
        assert wait <= timedelta(seconds=DEFAULTS.outbox_backoff_cap_seconds)
        rig.clock.advance(wait)
    assert wait == timedelta(seconds=DEFAULTS.outbox_backoff_cap_seconds)


async def test_no_device_gives_up_without_a_send() -> None:
    rig = Rig()
    message_id = await rig.enqueue()
    sender = RecordingPushSender()
    assert await rig.drain(sender) == DrainReport(given_up=1)
    assert sender.sent == []
    row = rig.row(message_id)
    assert row.last_error == NO_DEVICE
    assert row.attempts == 0
    assert row.given_up_at == AT


async def test_every_device_unregistered_gives_up() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1), _device(2)]
    message_id = await rig.enqueue()
    sender = RecordingPushSender([PushOutcome.unregistered, PushOutcome.unregistered])
    assert await rig.drain(sender) == DrainReport(given_up=1)
    assert rig.row(message_id).last_error == UNREGISTERED


async def test_a_sender_exception_is_a_retry_and_its_text_is_kept_nowhere() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    message_id = await rig.enqueue()
    sender = RecordingPushSender([RuntimeError("provider text synthetic-leak")])

    assert await rig.drain(sender) == DrainReport(retried=1)
    row = rig.row(message_id)
    assert row.last_error == SENDER_ERROR
    assert "synthetic-leak" not in repr(rig.store.tables)


async def test_one_delivered_device_is_enough() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1), _device(2)]
    message_id = await rig.enqueue()
    sender = RecordingPushSender([PushOutcome.retryable, PushOutcome.delivered])
    assert await rig.drain(sender) == DrainReport(sent=1)
    assert rig.row(message_id).sent_at == AT


async def test_one_row_is_one_send_call_for_all_its_devices() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1), _device(2)]
    await rig.enqueue()
    sender = RecordingPushSender()
    assert await rig.drain(sender) == DrainReport(sent=1)
    assert sender.calls == [2]


async def test_a_rejected_device_is_a_sender_error_retry() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    message_id = await rig.enqueue()
    sender = RecordingPushSender([PushOutcome.rejected])
    assert await rig.drain(sender) == DrainReport(retried=1)
    row = rig.row(message_id)
    assert row.last_error == SENDER_ERROR
    assert row.sent_at is None
    assert row.given_up_at is None


async def test_rejected_and_unregistered_is_a_sender_error_not_a_give_up() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1), _device(2)]
    message_id = await rig.enqueue()
    sender = RecordingPushSender([PushOutcome.unregistered, PushOutcome.rejected])
    assert await rig.drain(sender) == DrainReport(retried=1)
    row = rig.row(message_id)
    assert row.last_error == SENDER_ERROR
    assert row.given_up_at is None


async def test_rejected_and_delivered_is_sent() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1), _device(2)]
    message_id = await rig.enqueue()
    sender = RecordingPushSender([PushOutcome.rejected, PushOutcome.delivered])
    assert await rig.drain(sender) == DrainReport(sent=1)
    assert rig.row(message_id).sent_at == AT


async def test_one_drain_sends_at_most_a_batch() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    batch = DEFAULTS.outbox_drain_batch
    for _ in range(batch + 1):
        await rig.enqueue()
    sender = RecordingPushSender()
    assert await rig.drain(sender) == DrainReport(sent=batch)
    assert await rig.drain(sender) == DrainReport(sent=1)


async def test_two_open_units_claim_disjoint_rows() -> None:
    rig = Rig()
    first_id = await rig.enqueue()
    async with InMemoryOutboxDrainUnit(rig.store) as one:
        claimed = await one.claim_next(AT)
        async with InMemoryOutboxDrainUnit(rig.store) as two:
            assert await two.claim_next(AT) is None
    assert claimed is not None
    assert claimed.id == first_id
    async with InMemoryOutboxDrainUnit(rig.store) as one:
        assert await one.claim(first_id) is not None
        async with InMemoryOutboxDrainUnit(rig.store) as two:
            assert await two.claim(first_id) is None  # held by the open unit


def test_error_codes_are_the_fixed_set() -> None:
    assert ERROR_CODES == {
        "no_device",
        "unregistered",
        "retryable",
        "sender_error",
        "retry_limit",
        "malformed",
        "drain_error",
        "foreground_acked",
        "window_closed",
    }


def test_a_push_message_repr_names_neither_token_nor_body() -> None:
    message = PushMessage(token=_device(9), kind="proof_approved", body="synthetic body")
    text = repr(message)
    assert _device(9) not in text
    assert "synthetic body" not in text
    assert "proof_approved" in text


# --- Quiet hours on the drain side (F-M1, W5 decision 12) ---------------------------------------

LATE_EVENING = datetime(2026, 12, 26, 20, 0, tzinfo=UTC)  # 21:00 in Copenhagen
NEXT_MORNING = datetime(2026, 12, 27, 6, 0, tzinfo=UTC)  # 07:00 in Copenhagen


async def test_a_retry_that_would_land_in_quiet_hours_waits_for_their_end() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    almost = datetime(2026, 12, 26, 20, 59, 30, tzinfo=UTC)  # 21:59:30 in Copenhagen
    rig.clock.at = almost
    message_id = await rig.enqueue(send_after=almost)
    sender = RecordingPushSender([PushOutcome.retryable])

    assert await rig.drain(sender) == DrainReport(retried=1)
    row = rig.row(message_id)
    assert row.send_after == NEXT_MORNING  # not 22:00:30, inside the window
    assert row.attempts == 1

    rig.clock.at = NEXT_MORNING - timedelta(seconds=1)
    assert await rig.drain(sender) == DrainReport()
    rig.clock.at = NEXT_MORNING
    assert await rig.drain(sender) == DrainReport(sent=1)
    assert len(sender.sent) == 2


async def test_a_row_claimed_late_inside_quiet_hours_is_held_without_a_send() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    message_id = await rig.enqueue(send_after=LATE_EVENING)
    rig.clock.at = datetime(2026, 12, 26, 22, 0, tzinfo=UTC)  # 23:00: the drain was down
    sender = RecordingPushSender()

    assert await rig.drain(sender) == DrainReport(held=1)
    assert sender.sent == []
    row = rig.row(message_id)
    assert row.send_after == NEXT_MORNING
    assert row.attempts == 0
    assert row.last_error is None

    rig.clock.at = NEXT_MORNING
    assert await rig.drain(sender) == DrainReport(sent=1)
    assert rig.row(message_id).attempts == 1


async def test_an_exempt_row_claimed_late_goes_at_once() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    await rig.enqueue(send_after=LATE_EVENING, quiet="exempt")
    rig.clock.at = datetime(2026, 12, 26, 22, 0, tzinfo=UTC)
    sender = RecordingPushSender()
    assert await rig.drain(sender) == DrainReport(sent=1)


async def test_an_exempt_retry_is_not_moved() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    almost = datetime(2026, 12, 26, 20, 59, 30, tzinfo=UTC)
    rig.clock.at = almost
    message_id = await rig.enqueue(send_after=almost, quiet="exempt")
    assert await rig.drain(RecordingPushSender([PushOutcome.retryable])) == DrainReport(retried=1)
    assert rig.row(message_id).send_after == almost + BASE


# --- Rows that cannot be handled (F-m1, W5 decisions 12 and 13) ---------------------------------


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({"tz": CPH_NAME, "quiet": "hold"}, id="no-body"),
        pytest.param({"body": "synthetic body", "quiet": "hold"}, id="no-zone"),
        pytest.param(
            {"body": "synthetic body", "tz": "Not/A_Zone", "quiet": "hold"}, id="bad-zone"
        ),
        pytest.param({"body": "synthetic body", "tz": CPH_NAME, "quiet": "loud"}, id="bad-policy"),
        pytest.param(
            {
                "body": "synthetic body",
                "tz": CPH_NAME,
                "quiet": "hold",
                "expires_at": "not-an-instant",
            },
            id="bad-expiry",
        ),
        pytest.param(
            {
                "body": "synthetic body",
                "tz": CPH_NAME,
                "quiet": "hold",
                "expires_at": "2026-12-31T12:00:00",
            },
            id="naive-expiry",
        ),
    ],
)
async def test_an_unreadable_row_is_given_up_and_blocks_nothing(payload: dict[str, str]) -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    bad = await rig.enqueue(payload=payload, send_after=AT - timedelta(minutes=1))
    good = await rig.enqueue()
    sender = RecordingPushSender()

    assert await rig.drain(sender) == DrainReport(sent=1, given_up=1)
    assert rig.row(bad).last_error == MALFORMED
    assert rig.row(bad).given_up_at == AT
    assert rig.row(good).sent_at == AT
    assert len(sender.sent) == 1


class _FailingTokensUnit(InMemoryOutboxDrainUnit):
    """A drain unit whose token read raises for one user, as a database error would."""

    def __init__(self, store: InMemoryOutboxStore, failing: uuid.UUID) -> None:
        super().__init__(store)
        self._failing = failing

    async def push_tokens(self, user_id: uuid.UUID) -> Sequence[str]:
        if user_id == self._failing:
            raise RuntimeError("synthetic database error")
        return await super().push_tokens(user_id)


FAILING = uuid.UUID(int=9)


def _failing_unit(store: InMemoryOutboxStore) -> InMemoryOutboxDrainUnit:
    return _FailingTokensUnit(store, FAILING)


async def test_a_pass_that_raises_counts_an_attempt_and_the_rows_behind_it_go() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    rig.store.devices[FAILING] = [_device(2)]
    stuck = await rig.enqueue(user=FAILING, send_after=AT - timedelta(minutes=1))
    behind = await rig.enqueue()
    sender = RecordingPushSender()

    assert await rig.drain(sender, _failing_unit) == DrainReport(sent=1, retried=1)
    row = rig.row(stuck)
    assert row.attempts == 1
    assert row.last_error == DRAIN_ERROR
    assert row.send_after == AT + BASE
    assert row.sent_at is None
    assert rig.row(behind).sent_at == AT
    assert not rig.store.claimed  # every claim was released


async def test_a_pass_that_keeps_raising_is_given_up_at_the_limit() -> None:
    rig = Rig()
    rig.store.devices[FAILING] = [_device(2)]
    stuck = await rig.enqueue(user=FAILING)
    limit = DEFAULTS.outbox_max_attempts
    for _ in range(limit - 1):
        assert await rig.drain(RecordingPushSender(), _failing_unit) == DrainReport(retried=1)
        rig.clock.at = rig.row(stuck).send_after
    assert await rig.drain(RecordingPushSender(), _failing_unit) == DrainReport(given_up=1)
    row = rig.row(stuck)
    assert row.attempts == limit
    assert row.last_error == DRAIN_ERROR
    assert row.given_up_at == rig.clock.now()


# --- W12a (wp7-triggers-nudges): the silent policy (AC-7.3) ------------------------------------


async def test_a_silent_row_inside_quiet_hours_is_sent_silently_not_held() -> None:
    # A partner's live snap inside 22:00 to 07:00 goes into the chat without sound (AC-7.3).
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    rig.clock.at = datetime(2026, 12, 26, 22, 0, tzinfo=UTC)  # 23:00 in Copenhagen
    message_id = await rig.enqueue(send_after=rig.clock.at, quiet="silent")
    sender = RecordingPushSender()

    assert await rig.drain(sender) == DrainReport(sent=1)
    (message,) = sender.sent
    assert message.silent is True
    row = rig.row(message_id)
    assert row.sent_at == rig.clock.at
    assert row.send_after == rig.clock.at  # never moved to the end of the window


async def test_a_silent_row_outside_quiet_hours_goes_with_sound() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    await rig.enqueue(quiet="silent")  # 11:00 in Copenhagen
    sender = RecordingPushSender()
    assert await rig.drain(sender) == DrainReport(sent=1)
    assert [m.silent for m in sender.sent] == [False]


async def test_a_hold_row_is_still_held_and_never_silent() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    rig.clock.at = datetime(2026, 12, 26, 22, 0, tzinfo=UTC)
    await rig.enqueue(send_after=rig.clock.at)
    sender = RecordingPushSender()
    assert await rig.drain(sender) == DrainReport(held=1)
    assert sender.sent == []
    rig.clock.at = NEXT_MORNING
    assert await rig.drain(sender) == DrainReport(sent=1)
    assert [m.silent for m in sender.sent] == [False]


def test_a_silent_push_message_repr_still_names_only_the_kind() -> None:
    message = PushMessage(token=_device(9), kind="partner_live_snap", body="synthetic", silent=True)
    assert repr(message) == "PushMessage(kind='partner_live_snap')"


async def test_give_up_settles_an_unsent_row_with_its_code() -> None:
    # W15b: the moment job cancels its own snap-now row on a foreground ack or at window close.
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    message_id = await rig.enqueue()
    drainer = OutboxDrainer(
        lambda: InMemoryOutboxDrainUnit(rig.store), RecordingPushSender(), rig.clock, rig.settings
    )

    assert await drainer.give_up(message_id, FOREGROUND_ACKED) is True

    row = rig.row(message_id)
    assert (row.given_up_at, row.last_error, row.attempts, row.sent_at) == (
        AT,
        FOREGROUND_ACKED,
        0,
        None,
    )
    # Given up, it is never sent and cannot be given up again.
    assert await rig.drain(RecordingPushSender()) == DrainReport()
    assert await drainer.give_up(message_id, WINDOW_CLOSED) is False


async def test_give_up_leaves_a_sent_row_and_a_row_held_elsewhere() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    sent = await rig.enqueue()
    held = await rig.enqueue(send_after=AT + timedelta(minutes=1))
    assert await rig.drain(RecordingPushSender()) == DrainReport(sent=1)
    drainer = OutboxDrainer(
        lambda: InMemoryOutboxDrainUnit(rig.store), RecordingPushSender(), rig.clock, rig.settings
    )

    assert await drainer.give_up(sent, WINDOW_CLOSED) is False
    assert rig.row(sent).last_error is None
    rig.store.claimed.add(held)  # another open unit (a drain) holds it
    assert await drainer.give_up(held, WINDOW_CLOSED) is False
    assert rig.row(held).given_up_at is None


async def test_give_up_refuses_a_code_outside_the_fixed_set() -> None:
    rig = Rig()
    message_id = await rig.enqueue()
    drainer = OutboxDrainer(
        lambda: InMemoryOutboxDrainUnit(rig.store), RecordingPushSender(), rig.clock, rig.settings
    )
    with pytest.raises(ValueError, match="fixed outbox error code"):
        await drainer.give_up(message_id, "free text")
    assert rig.row(message_id).given_up_at is None


# --- W15f (wp4-moment-job-r1): a row's own expiry (F-M1, F-m1) ----------------------------------


def _expiring(at: datetime) -> dict[str, str]:
    return {
        "body": "synthetic body",
        "tz": CPH_NAME,
        "quiet": "exempt",
        "expires_at": at.isoformat(),
    }


async def test_a_row_past_its_expiry_is_given_up_without_a_send() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    message_id = await rig.enqueue(payload=_expiring(AT - timedelta(seconds=1)))
    sender = RecordingPushSender()

    assert await rig.drain(sender) == DrainReport(given_up=1)
    assert sender.calls == []
    row = rig.row(message_id)
    assert (row.last_error, row.given_up_at, row.sent_at, row.attempts) == (
        WINDOW_CLOSED,
        AT,
        None,
        0,
    )


async def test_a_row_at_its_expiry_instant_is_given_up() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    message_id = await rig.enqueue(payload=_expiring(AT))
    sender = RecordingPushSender()
    assert await rig.drain(sender) == DrainReport(given_up=1)
    assert sender.calls == []
    assert rig.row(message_id).last_error == WINDOW_CLOSED


async def test_a_row_before_its_expiry_is_sent() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    message_id = await rig.enqueue(payload=_expiring(AT + timedelta(seconds=1)))
    sender = RecordingPushSender()
    assert await rig.drain(sender) == DrainReport(sent=1)
    assert rig.row(message_id).sent_at == AT


async def test_a_row_with_no_expiry_drains_as_before() -> None:
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    message_id = await rig.enqueue(send_after=AT - timedelta(days=30))  # however late
    sender = RecordingPushSender()
    assert await rig.drain(sender) == DrainReport(sent=1)
    assert rig.row(message_id).sent_at == AT


async def test_a_retry_claimed_after_its_expiry_is_given_up() -> None:
    # F-m1: a row the owner could not cancel (another unit held it) ends in a retry; the retry's
    # claim after the window refuses it.
    rig = Rig()
    rig.store.devices[USER] = [_device(1)]
    expiry = AT + BASE - timedelta(seconds=1)
    message_id = await rig.enqueue(payload=_expiring(expiry))
    sender = RecordingPushSender([PushOutcome.retryable, PushOutcome.delivered])

    assert await rig.drain(sender) == DrainReport(retried=1)
    rig.clock.at = rig.row(message_id).send_after
    assert rig.clock.at > expiry
    assert await rig.drain(sender) == DrainReport(given_up=1)

    assert sender.calls == [1]  # the first, failed attempt only
    row = rig.row(message_id)
    assert (row.last_error, row.sent_at, row.attempts) == (WINDOW_CLOSED, None, 1)
