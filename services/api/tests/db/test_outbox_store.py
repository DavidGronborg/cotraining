"""E7-1, AC-7.1 on the real database: the outbox row commits with its cause, once per cause.

Commands run as ``ct_api`` through ``run_command`` and ``SqlUnitOfWork``; the drain runs as
``ct_jobs`` through ``SqlOutboxDrainUnit``. The fake-level twins are ``tests/app/test_outbox.py``
and ``tests/app/test_outbox_drain.py``.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from cotraining.adapters.db.outbox import SqlOutboxDrainUnit
from cotraining.adapters.db.roles import API, JOBS
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.events import NewEvent, run_command
from cotraining.app.outbox import RETRYABLE, DrainReport, OutboxDrainer, enqueue_push, retry_delay
from cotraining.app.ports import PushOutcome, UnitOfWork, UserRecord
from cotraining.domain.push_copy import Trigger
from cotraining.domain.quiet_hours import QuietPolicy
from cotraining.settings import DEFAULTS
from tests.db.support import TestDb, upgrade
from tests.fakes import RecordingPushSender, SettableClock

AT = datetime(2026, 12, 26, 10, 0, tzinfo=UTC)  # 11:00 in Copenhagen: outside quiet hours


@dataclass
class Rig:
    db: TestDb
    api: AsyncEngine
    jobs: AsyncEngine
    clock: SettableClock = field(default_factory=lambda: SettableClock(AT))

    async def superuser(self, sql: str, params: dict[str, object]) -> object:
        engine = self.db.engine()
        try:
            async with engine.begin() as conn:
                result = await conn.execute(text(sql), params)
                return result.scalar() if result.returns_rows else None
        finally:
            await engine.dispose()

    async def recipient(self, devices: int = 1) -> UserRecord:
        """A synthetic user with ``devices`` registered push tokens, written by the superuser."""
        user = UserRecord(
            id=uuid.uuid4(),
            email=None,
            display_name="user-synthetic-a",
            timezone="Europe/Copenhagen",
            locale="da",
            created_at=AT,
        )
        await self.superuser(
            "INSERT INTO users (id, email, display_name, timezone, locale, created_at) "
            "VALUES (:id, NULL, :name, :tz, 'da', :at)",
            {"id": user.id, "name": user.display_name, "tz": user.timezone, "at": AT},
        )
        for _ in range(devices):
            await self.superuser(
                "INSERT INTO devices "
                "(id, user_id, expo_push_token, platform, dual_capture, last_seen_at) "
                "VALUES (:id, :u, :push, 'ios', 'none', :at)",
                {
                    "id": uuid.uuid4(),
                    "u": user.id,
                    "push": f"push-synthetic-{uuid.uuid4()}",
                    "at": AT,
                },
            )
        return user

    async def command(self, recipient: UserRecord, cause: uuid.UUID, *, fail: bool = False) -> bool:
        async def handler(uow: UnitOfWork) -> tuple[bool, NewEvent]:
            written = await enqueue_push(
                uow,
                message_id=uuid.uuid4(),
                trigger=Trigger.proof_approved,
                entity_id=cause,
                recipient=recipient,
                lang="da",
                variant_index=0,
                partner_first_name="Synthia",
                due_at=self.clock.now(),
                policy=QuietPolicy.hold,
                now=self.clock.now(),
                settings=DEFAULTS,
            )
            if fail:
                raise RuntimeError("the handler fails after enqueueing")
            event = NewEvent(
                type="test_cause_recorded", pact_id=None, actor_id=recipient.id, payload={}
            )
            return written, event

        result, _ = await run_command(lambda: SqlUnitOfWork(self.api), self.clock, handler)
        return result

    def drainer(self, sender: RecordingPushSender) -> OutboxDrainer:
        return OutboxDrainer(lambda: SqlOutboxDrainUnit(self.jobs), sender, self.clock, DEFAULTS)

    async def count(self, table: str, user: UserRecord) -> int:
        column = "actor_id" if table == "domain_events" else "user_id"
        value = await self.superuser(
            f"SELECT count(*) FROM {table} WHERE {column} = :u",  # noqa: S608 - constant names
            {"u": user.id},
        )
        return int(str(value))

    async def row(self, user: UserRecord) -> dict[str, object]:
        engine = self.db.engine()
        try:
            async with engine.connect() as conn:
                result = await conn.execute(
                    text(
                        "SELECT sent_at, attempts, send_after, last_error, given_up_at "
                        "FROM notification_outbox WHERE user_id = :u"
                    ),
                    {"u": user.id},
                )
                return dict(result.mappings().one())
        finally:
            await engine.dispose()


@pytest.fixture
async def rig(fresh_db: TestDb) -> AsyncIterator[Rig]:
    # A database per test: a drain claims every due row, so tests must not share rows.
    await asyncio.to_thread(upgrade, fresh_db.name)
    api, jobs = fresh_db.engine(API), fresh_db.engine(JOBS)
    yield Rig(db=fresh_db, api=api, jobs=jobs)
    await api.dispose()
    await jobs.dispose()


async def test_one_cause_yields_one_message(rig: Rig) -> None:
    user = await rig.recipient()
    cause = uuid.uuid4()

    assert await rig.command(user, cause) is True
    assert await rig.command(user, cause) is False

    assert await rig.count("domain_events", user) == 2
    assert await rig.count("notification_outbox", user) == 1
    sender = RecordingPushSender()
    assert await rig.drainer(sender).drain_once() == DrainReport(sent=1)
    assert len(sender.sent) == 1


async def test_rolled_back_command_leaves_no_outbox_row(rig: Rig) -> None:
    user = await rig.recipient()
    with pytest.raises(RuntimeError, match="after enqueueing"):
        await rig.command(user, uuid.uuid4(), fail=True)
    assert await rig.count("notification_outbox", user) == 0
    assert await rig.count("domain_events", user) == 0


async def test_committed_command_writes_event_and_row_together(rig: Rig) -> None:
    user = await rig.recipient()
    await rig.command(user, uuid.uuid4())
    assert await rig.count("domain_events", user) == 1
    assert await rig.count("notification_outbox", user) == 1


async def test_drain_marks_sent_and_retries_with_backoff(rig: Rig) -> None:
    user = await rig.recipient(devices=2)
    await rig.command(user, uuid.uuid4())
    sender = RecordingPushSender([PushOutcome.retryable, PushOutcome.retryable])

    assert await rig.drainer(sender).drain_once() == DrainReport(retried=1)
    row = await rig.row(user)
    assert row["attempts"] == 1
    assert row["last_error"] == RETRYABLE
    assert row["send_after"] == AT + retry_delay(0, DEFAULTS)
    assert row["sent_at"] is None

    assert await rig.drainer(sender).drain_once() == DrainReport()  # not due yet
    rig.clock.advance(retry_delay(0, DEFAULTS))
    assert await rig.drainer(sender).drain_once() == DrainReport(sent=1)
    row = await rig.row(user)
    assert row["sent_at"] == rig.clock.now()
    assert row["attempts"] == 2
    assert len(sender.sent) == 4  # two devices, two passes


async def test_two_drain_units_claim_disjoint_rows(rig: Rig) -> None:
    first, second = await rig.recipient(), await rig.recipient()
    await rig.command(first, uuid.uuid4())
    await rig.command(second, uuid.uuid4())
    async with SqlOutboxDrainUnit(rig.jobs) as one, SqlOutboxDrainUnit(rig.jobs) as two:
        a = await one.claim_next(AT)
        b = await two.claim_next(AT)
        async with SqlOutboxDrainUnit(rig.jobs) as three:
            c = await three.claim_next(AT)
    assert a is not None and b is not None
    assert a.id != b.id
    assert c is None  # both due rows are held: a third drain skips them


async def test_a_row_claimed_inside_quiet_hours_is_held_as_ct_jobs(rig: Rig) -> None:
    user = await rig.recipient()
    await rig.command(user, uuid.uuid4())  # due 11:00 in Copenhagen
    rig.clock.advance(timedelta(hours=12))  # 23:00 in Copenhagen: the drain was down
    sender = RecordingPushSender()

    assert await rig.drainer(sender).drain_once() == DrainReport(held=1)
    assert sender.sent == []
    row = await rig.row(user)
    assert row["send_after"] == datetime(2026, 12, 27, 6, 0, tzinfo=UTC)  # 07:00 local
    assert row["attempts"] == 0
    assert row["last_error"] is None

    rig.clock.advance(timedelta(hours=8))  # 07:00 the next morning
    assert await rig.drainer(sender).drain_once() == DrainReport(sent=1)


async def test_claim_by_id_locks_one_open_row(rig: Rig) -> None:
    user = await rig.recipient()
    await rig.command(user, uuid.uuid4())
    async with SqlOutboxDrainUnit(rig.jobs) as one:
        first = await one.claim_next(AT)
        assert first is not None
        async with SqlOutboxDrainUnit(rig.jobs) as two:
            assert await two.claim(first.id) is None  # held by the open unit
        await one.mark_sent(first.id, AT, 1)
        await one.commit()
    async with SqlOutboxDrainUnit(rig.jobs) as three:
        assert await three.claim(first.id) is None  # settled


# --- W12a (wp7-triggers-nudges): the copy rotation index as both logins -----------------------


async def test_count_kind_as_ct_api_and_ct_jobs(rig: Rig) -> None:
    user = await rig.recipient()
    other = await rig.recipient()
    assert await rig.command(user, uuid.uuid4())
    assert await rig.command(user, uuid.uuid4())
    assert await rig.command(other, uuid.uuid4())
    for engine in (rig.api, rig.jobs):
        async with SqlUnitOfWork(engine) as uow:
            assert await uow.outbox.count_kind(user.id, Trigger.proof_approved.value) == 2
            assert await uow.outbox.count_kind(other.id, Trigger.proof_approved.value) == 1
            assert await uow.outbox.count_kind(user.id, Trigger.nudge.value) == 0


async def test_a_silent_row_inside_quiet_hours_is_sent_silently_as_ct_jobs(rig: Rig) -> None:
    user = await rig.recipient()
    rig.clock.at = datetime(2026, 12, 26, 22, 0, tzinfo=UTC)  # 23:00 in Copenhagen

    async def handler(uow: UnitOfWork) -> tuple[bool, NewEvent]:
        written = await enqueue_push(
            uow,
            message_id=uuid.uuid4(),
            trigger=Trigger.partner_live_snap,
            entity_id=uuid.uuid4(),
            recipient=user,
            lang="da",
            variant_index=0,
            partner_first_name="Synthia",
            due_at=rig.clock.now(),
            policy=QuietPolicy.silent,
            now=rig.clock.now(),
            settings=DEFAULTS,
        )
        return written, NewEvent(
            type="test_cause_recorded", pact_id=None, actor_id=None, payload={}
        )

    await run_command(lambda: SqlUnitOfWork(rig.api), rig.clock, handler)
    sender = RecordingPushSender()
    assert await rig.drainer(sender).drain_once() == DrainReport(sent=1)
    assert [m.silent for m in sender.sent] == [True]
