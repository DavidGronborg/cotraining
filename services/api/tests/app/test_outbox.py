"""E7-1, AC-7.1: an outbox message is written with its cause, once per cause and recipient (fakes).

The database twins are in ``tests/db/test_outbox_store.py``.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from cotraining.app.events import NewEvent, run_command
from cotraining.app.outbox import OutboxDrainer, dedupe_key, enqueue_push
from cotraining.app.ports import UnitOfWork, UserRecord
from cotraining.domain import push_copy
from cotraining.domain.push_copy import Trigger
from cotraining.domain.quiet_hours import QuietPolicy
from cotraining.settings import DEFAULTS
from tests.fakes import (
    FakeUnitOfWork,
    FixedClock,
    InMemoryOutboxDrainUnit,
    InMemoryOutboxStore,
    RecordingPushSender,
    SequentialIds,
)

CPH = ZoneInfo("Europe/Copenhagen")
AT = datetime(2026, 12, 26, 10, 0, tzinfo=UTC)  # 11:00 in Copenhagen: outside quiet hours
CAUSE = uuid.UUID(int=77)


def _user(n: int, tz: str = "Europe/Copenhagen") -> UserRecord:
    return UserRecord(
        id=uuid.UUID(int=n),
        email=f"user-synthetic-{n}@example.test",
        display_name=f"user-synthetic-{n}",
        timezone=tz,
        locale="da",
        created_at=AT,
    )


A = _user(1)
B = _user(2)


class Rig:
    """Commands that enqueue pushes over shared in-memory stores, with a committed-event log."""

    def __init__(self) -> None:
        self.outbox = InMemoryOutboxStore()
        self.log: list[NewEvent] = []
        self.ids = SequentialIds()
        self.clock = FixedClock(AT)

    def uow(self) -> FakeUnitOfWork:
        return FakeUnitOfWork(log=self.log, outbox=self.outbox)

    async def command(
        self,
        trigger: Trigger,
        recipients: tuple[UserRecord, ...],
        *,
        due_at: datetime = AT,
        policy: QuietPolicy = QuietPolicy.hold,
        fail: bool = False,
    ) -> list[bool]:
        async def handler(uow: UnitOfWork) -> tuple[list[bool], NewEvent]:
            written = [
                await enqueue_push(
                    uow,
                    message_id=self.ids.new_id(),
                    trigger=trigger,
                    entity_id=CAUSE,
                    recipient=recipient,
                    lang="da",
                    variant_index=0,
                    partner_first_name="Synthia",
                    due_at=due_at,
                    policy=policy,
                    now=self.clock.now(),
                    settings=DEFAULTS,
                )
                for recipient in recipients
            ]
            if fail:
                raise RuntimeError("the handler fails after enqueueing")
            event = NewEvent(type="test_cause_recorded", pact_id=None, actor_id=A.id, payload={})
            return written, event

        result, _ = await run_command(self.uow, self.clock, handler)
        return result

    async def drain(self, sender: RecordingPushSender) -> None:
        drainer = OutboxDrainer(
            lambda: InMemoryOutboxDrainUnit(self.outbox), sender, self.clock, DEFAULTS
        )
        await drainer.drain_once()


def test_dedupe_key_names_trigger_entity_and_recipient() -> None:
    key = dedupe_key(Trigger.proof_approved, CAUSE, A.id)
    assert key == f"proof_approved:{CAUSE}:{A.id}"
    assert dedupe_key(Trigger.proof_approved, CAUSE, B.id) != key
    assert dedupe_key(Trigger.proof_disputed, CAUSE, A.id) != key


async def test_one_cause_yields_one_message() -> None:
    rig = Rig()
    rig.outbox.devices[A.id] = ["push-synthetic-1"]

    first = await rig.command(Trigger.proof_approved, (A,))
    second = await rig.command(Trigger.proof_approved, (A,))
    sender = RecordingPushSender()
    await rig.drain(sender)

    assert len(rig.log) == 2  # both commands committed their one event
    assert (first, second) == ([True], [False])
    assert len(rig.outbox.rows) == 1
    assert len(sender.sent) == 1


async def test_both_partners_get_their_own_message() -> None:
    rig = Rig()
    assert await rig.command(Trigger.session_missed, (A, B)) == [True, True]
    assert {row.message.user_id for row in rig.outbox.rows} == {A.id, B.id}
    assert len({row.message.dedupe_key for row in rig.outbox.rows}) == 2


async def test_committed_command_writes_one_event_and_one_row() -> None:
    rig = Rig()
    await rig.command(Trigger.proof_approved, (A,))
    assert len(rig.log) == 1
    assert len(rig.outbox.rows) == 1


async def test_rolled_back_command_leaves_no_row_and_no_event() -> None:
    rig = Rig()
    with pytest.raises(RuntimeError, match="after enqueueing"):
        await rig.command(Trigger.proof_approved, (A,), fail=True)
    assert rig.log == []
    assert rig.outbox.rows == []
    # The key was not taken either: the cause can still enqueue once it commits.
    assert await rig.command(Trigger.proof_approved, (A,)) == [True]


async def test_body_comes_from_the_push_copy_catalogue() -> None:
    rig = Rig()
    await rig.command(Trigger.proof_approved, (A,))
    (row,) = rig.outbox.rows
    expected = push_copy.render(Trigger.proof_approved, "da", 0, "Synthia")
    assert dict(row.message.payload) == {
        "body": expected,
        "tz": "Europe/Copenhagen",
        "quiet": "hold",
    }
    assert row.message.kind == "proof_approved"
    assert row.message.created_at == AT
    assert row.attempts == 0
    assert row.sent_at is None


async def test_quiet_hours_set_send_after() -> None:
    rig = Rig()
    late = datetime(2026, 12, 26, 23, 0, tzinfo=CPH)
    await rig.command(Trigger.proof_approved, (A,), due_at=late)
    (row,) = rig.outbox.rows
    assert row.send_after == datetime(2026, 12, 27, 7, 0, tzinfo=CPH)

    exempt = Rig()
    await exempt.command(Trigger.proof_approved, (A,), due_at=late, policy=QuietPolicy.exempt)
    (kept,) = exempt.outbox.rows
    assert kept.send_after == late


async def test_quiet_hours_follow_the_recipients_zone() -> None:
    rig = Rig()
    far = _user(3, tz="America/New_York")
    late_in_copenhagen = datetime(2026, 12, 26, 23, 0, tzinfo=CPH)  # 17:00 in New York
    await rig.command(Trigger.proof_approved, (far,), due_at=late_in_copenhagen)
    (row,) = rig.outbox.rows
    assert row.send_after == late_in_copenhagen


# --- W12a (wp7-triggers-nudges): characterisation before the occasion and silent edits ---------


def test_characterise_the_dedupe_key_of_an_existing_producer() -> None:
    # plan_locked's key as the planning tick writes it on main (ea24027): no occasion suffix.
    week, recipient = uuid.UUID(int=901), uuid.UUID(int=902)
    assert dedupe_key(Trigger.plan_locked, week, recipient) == f"plan_locked:{week}:{recipient}"


async def test_characterise_the_payload_of_a_hold_enqueue() -> None:
    rig = Rig()
    await rig.command(Trigger.plan_locked, (A,))
    (row,) = rig.outbox.rows
    assert set(row.message.payload) == {"body", "tz", "quiet"}
    assert row.message.payload["quiet"] == "hold"
    assert row.message.dedupe_key == f"plan_locked:{CAUSE}:{A.id}"


# --- W12a: occasions and the silent policy ------------------------------------------------------


def test_an_occasion_suffixes_the_key_and_keeps_two_reminders_apart() -> None:
    plain = dedupe_key(Trigger.verification_pending, CAUSE, A.id)
    first = dedupe_key(Trigger.verification_pending, CAUSE, A.id, "1")
    second = dedupe_key(Trigger.verification_pending, CAUSE, A.id, "2")
    assert first == f"{plain}:1"
    assert len({plain, first, second}) == 3


async def test_two_occasions_of_one_cause_are_two_messages_and_a_repeat_is_none() -> None:
    rig = Rig()

    async def remind(occasion: str) -> bool:
        async def handler(uow: UnitOfWork) -> tuple[bool, NewEvent]:
            written = await enqueue_push(
                uow,
                message_id=rig.ids.new_id(),
                trigger=Trigger.plan_not_set,
                entity_id=CAUSE,
                recipient=A,
                lang="da",
                variant_index=0,
                partner_first_name="Synthia",
                due_at=AT,
                policy=QuietPolicy.hold,
                now=AT,
                settings=DEFAULTS,
                occasion=occasion,
            )
            return written, NewEvent(
                type="reminder_queued", pact_id=None, actor_id=None, payload={}
            )

        result, _ = await run_command(rig.uow, rig.clock, handler)
        return result

    assert [await remind("1"), await remind("2"), await remind("1")] == [True, True, False]
    assert len(rig.outbox.rows) == 2


async def test_a_silent_enqueue_is_not_held_and_records_its_policy() -> None:
    rig = Rig()
    late = datetime(2026, 12, 26, 23, 0, tzinfo=CPH)
    await rig.command(Trigger.partner_live_snap, (A,), due_at=late, policy=QuietPolicy.silent)
    (row,) = rig.outbox.rows
    assert row.send_after == late
    assert row.message.payload["quiet"] == "silent"


async def test_count_kind_counts_a_recipients_rows_of_one_kind() -> None:
    rig = Rig()
    await rig.command(Trigger.proof_approved, (A, B))
    await rig.command(Trigger.proof_disputed, (A,))
    assert await rig.outbox.count_kind(A.id, "proof_approved") == 1
    assert await rig.outbox.count_kind(A.id, "proof_disputed") == 1
    assert await rig.outbox.count_kind(B.id, "proof_disputed") == 0
