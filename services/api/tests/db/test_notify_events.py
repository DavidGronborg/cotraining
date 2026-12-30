"""AC-X2 and AC-X3 for the triggers and nudges on the real database (W12a, wp7-triggers-nudges).

The reminder step runs as ``ct_jobs`` and the nudge, call-out and Start commands as ``ct_api``,
the logins production uses, so the grants of revisions 0004, 0005 and 0013 are exercised by the
roles that need them. Each enqueuing command adds exactly one ``domain_events`` row and one outbox
row in its transaction; a second beat, a replayed candidate and every refusal add none. These are
the database twins of ``tests/app/test_notify_tick.py``, ``tests/app/test_nudges.py`` and the
``session_started`` test of ``tests/app/test_checkin_commands.py``, plus concurrent nudges against
the daily limit. Payloads carry ids only.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import text

from cotraining.adapters.auth.ids import Uuid7Ids
from cotraining.adapters.db.roles import API, JOBS
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.notify.service import NudgeService
from cotraining.app.notify.tick import NotifyTick
from cotraining.app.planning.model import PlanningConflict, SessionView
from cotraining.domain.planning import week_bounds
from cotraining.domain.planning_rules import day_close_at, plan_lock_at
from cotraining.domain.push_copy import Trigger
from cotraining.domain.zone_time import local_to_utc
from cotraining.settings import DEFAULTS
from tests.db.support import TestDb, upgrade
from tests.db.test_checkin_events import MINIMUM, CheckInRig, _locked_pair
from tests.db.test_planning_events import _slots

ONE_SECOND = timedelta(seconds=1)


@dataclass
class NotifyRig(CheckInRig):
    def __post_init__(self) -> None:
        super().__post_init__()
        assert self.jobs is not None
        jobs = self.jobs
        self.notify = NotifyTick(
            uow_factory=lambda: SqlUnitOfWork(jobs),
            clock=self.clock,
            ids=Uuid7Ids(self.clock),
            settings=DEFAULTS,
        )
        self.nudges = NudgeService(
            uow_factory=lambda: SqlUnitOfWork(self.engine),
            clock=self.clock,
            ids=Uuid7Ids(self.clock),
            settings=DEFAULTS,
        )

    async def query(
        self, sql: str, params: dict[str, object] | None = None
    ) -> list[tuple[object, ...]]:
        superuser = self.db.engine()
        try:
            async with superuser.begin() as conn:
                result = await conn.execute(text(sql), params or {})
                return [tuple(r) for r in result.all()] if result.returns_rows else []
        finally:
            await superuser.dispose()

    async def tally(self) -> tuple[int, int, int]:
        """Events, outbox rows and nudge rows."""
        (row,) = await self.query(
            "SELECT (SELECT count(*) FROM domain_events), (SELECT count(*) FROM "
            "notification_outbox), (SELECT count(*) FROM partner_nudges)"
        )
        return int(str(row[0])), int(str(row[1])), int(str(row[2]))

    async def kinds(self, kind: str) -> list[tuple[object, ...]]:
        return await self.query(
            "SELECT user_id, dedupe_key FROM notification_outbox WHERE kind = :k "
            "ORDER BY created_at, id",
            {"k": kind},
        )

    async def last_payload(self) -> tuple[str, dict[str, object]]:
        (row,) = await self.query(
            "SELECT type, payload FROM domain_events ORDER BY seq DESC LIMIT 1"
        )
        return str(row[0]), dict(row[1])  # type: ignore[call-overload]


@pytest.fixture
async def rig(fresh_db: TestDb) -> AsyncIterator[NotifyRig]:
    await asyncio.to_thread(upgrade, fresh_db.name)
    api = fresh_db.engine(API)
    jobs = fresh_db.engine(JOBS)
    yield NotifyRig(engine=api, db=fresh_db, jobs=jobs)
    await api.dispose()
    await jobs.dispose()


async def _once(rig: NotifyRig, step: Callable[[], Awaitable[int]], expected: int = 1) -> None:
    """``step`` enqueues ``expected`` reminders with one event each; a second run adds none."""
    events, rows, _ = await rig.tally()
    assert await step() == expected
    after_events, after_rows, _ = await rig.tally()
    assert (after_events - events, after_rows - rows) == (expected, expected)
    kind, payload = await rig.last_payload()
    assert kind == "reminder_queued"
    assert set(payload) == {"pact_id", "trigger", "entity_id", "recipient_id", "occasion"}
    assert await step() == 0
    assert await rig.tally() == (after_events, after_rows, 0)


async def test_the_session_reminders_as_ct_jobs_once_each(rig: NotifyRig) -> None:
    a, b, _pact_id, _mine, theirs = await _locked_pair(rig)
    session = theirs[0]  # B, Tuesday 18:00 local
    start = session.slot_start_at
    schedule = DEFAULTS.notify_schedule

    rig.clock.at = start - timedelta(minutes=schedule.slot_lead_minutes)
    await _once(rig, rig.notify.slot_starting)
    rig.clock.at = start
    await _once(rig, rig.notify.partner_due)
    rig.clock.at = start + timedelta(minutes=DEFAULTS.callout_after_minutes)
    await _once(rig, rig.notify.slot_overdue)
    assert await rig.notify.remind_session(Trigger.slot_overdue, session.id, None) is False

    assert [u for u, _ in await rig.kinds("slot_starting")] == [b]
    assert [u for u, _ in await rig.kinds("partner_due")] == [a]
    assert [u for u, _ in await rig.kinds("slot_overdue")] == [a]


async def test_a_reminder_held_past_its_bound_is_never_enqueued_as_ct_jobs(rig: NotifyRig) -> None:
    """The twin of the fake test: a 06:00 slot's 05:30 ``slot_starting`` and 06:00 ``partner_due``
    would be held to 07:00, past their bounds, so neither is written (W12a decision 5, F-M1)."""
    a, b, pact_id, tz = await rig.two_week_pair()
    pact = await rig.pacts.get(a, pact_id)
    assert pact.starts_on is not None
    week = pact.starts_on
    await rig.planning.put_plan(a, pact_id, week, _slots(tz, week, (0, 2, 4), 6))
    await rig.planning.put_plan(b, pact_id, week, _slots(tz, week, (1, 3), 18))
    rig.clock.at = plan_lock_at(week, tz, DEFAULTS)
    assert await rig.tick.lock_due() == 1
    view = await rig.planning.week(a, pact_id, week)
    session = next(p for p in view.plans if p.user_id == a).sessions[0]  # Monday 06:00 local
    start = session.slot_start_at

    before = await rig.tally()
    rig.clock.at = start - timedelta(minutes=DEFAULTS.notify_schedule.slot_lead_minutes)
    assert await rig.notify.slot_starting() == 0
    assert await rig.notify.remind_session(Trigger.slot_starting, session.id, None) is False
    rig.clock.at = start
    assert await rig.notify.partner_due() == 0
    assert await rig.tally() == before

    rig.clock.at = start + timedelta(minutes=DEFAULTS.callout_after_minutes)  # 07:00 local
    await _once(rig, rig.notify.slot_overdue)
    ((send_after,),) = await rig.query(
        "SELECT send_after FROM notification_outbox WHERE kind = 'slot_overdue'"
    )
    assert send_after == rig.clock.at
    assert await rig.kinds("slot_starting") == await rig.kinds("partner_due") == []
    assert [u for u, _ in await rig.kinds("slot_overdue")] == [b]


async def test_day_ending_and_verification_pending_as_ct_jobs(rig: NotifyRig) -> None:
    a, b, pact_id, _mine, theirs = await _locked_pair(rig)
    pact = await rig.pacts.get(a, pact_id)
    tz = ZoneInfo(pact.timezone)
    session = theirs[0]
    rig.clock.at = local_to_utc(session.scheduled_day, time(20, 0), tz)
    await _once(rig, rig.notify.day_ending)
    assert [u for u, _ in await rig.kinds("day_ending")] == [b]

    other = theirs[1]
    rig.clock.at = other.slot_start_at
    await rig.checkin.start(b, other.id)
    rig.clock.at = other.slot_start_at + MINIMUM
    ended = await rig.checkin.end(b, other.id)
    assert ended.ended_at is not None
    rig.clock.at = ended.ended_at + timedelta(
        hours=DEFAULTS.notify_schedule.verify_reminder_hours[0]
    )
    await _once(rig, rig.notify.verification_pending)
    assert [u for u, _ in await rig.kinds("verification_pending")] == [a]


async def test_rescue_expiring_as_ct_jobs(rig: NotifyRig) -> None:
    a, b, pact_id, _mine, theirs = await _locked_pair(rig)
    pact = await rig.pacts.get(a, pact_id)
    session = theirs[0]
    rig.clock.at = day_close_at(session.scheduled_day, ZoneInfo(pact.timezone))
    assert await rig.checkin_tick.mark_missed() >= 1
    deadline = rig.clock.at + timedelta(hours=DEFAULTS.rescue_window_hours)
    rig.clock.at = deadline - timedelta(hours=DEFAULTS.notify_schedule.rescue_expiring_lead_hours)
    assert await rig.notify.remind_rescue(session.id) is True
    assert await rig.notify.remind_rescue(session.id) is False
    keys = [k for _, k in await rig.kinds("rescue_expiring")]
    assert f"rescue_expiring:{session.id}:{a}" in keys


async def test_plan_not_set_opens_the_week_as_ct_jobs(rig: NotifyRig) -> None:
    a, b, pact_id, tz = await rig.two_week_pair()
    pact = await rig.pacts.get(a, pact_id)
    assert pact.starts_on is not None
    week = pact.starts_on
    noon = DEFAULTS.notify_schedule.plan_reminder_minutes[0]
    lock_day = plan_lock_at(week, tz, DEFAULTS).astimezone(tz).date()
    rig.clock.at = local_to_utc(lock_day, (datetime.min + timedelta(minutes=noon)).time(), tz)
    await _once(rig, rig.notify.plan_not_set, expected=2)
    assert sorted(str(u) for u, _ in await rig.kinds("plan_not_set")) == sorted([str(a), str(b)])
    (count,) = await rig.query("SELECT count(*) FROM pact_weeks")
    assert int(str(count[0])) == 1  # the reminder's command opened the week it is keyed by


async def test_week_closed_as_ct_jobs(rig: NotifyRig) -> None:
    a, b, pact_id, _mine, _theirs = await _locked_pair(rig)
    pact = await rig.pacts.get(a, pact_id)
    tz = ZoneInfo(pact.timezone)
    assert pact.starts_on is not None
    end = week_bounds(pact.starts_on, tz)[1]
    await rig.query(
        "UPDATE pact_weeks SET status = 'failed', closed_at = :at, streak_after = 0 "
        "WHERE pact_id = :p AND week_start = :w",
        {"at": end, "p": pact_id, "w": pact.starts_on},
    )
    minute = DEFAULTS.notify_schedule.week_closed_minute
    monday = pact.starts_on + timedelta(weeks=1)
    rig.clock.at = local_to_utc(monday, (datetime.min + timedelta(minutes=minute)).time(), tz)
    await _once(rig, rig.notify.week_closed, expected=2)


# --- the member commands as ct_api ---------------------------------------------------------------


async def test_a_start_enqueues_session_started_for_the_partner_as_ct_api(rig: NotifyRig) -> None:
    a, b, _pact_id, mine, _theirs = await _locked_pair(rig)
    first = mine[0]
    rig.clock.at = first.slot_start_at
    await rig.checkin.start(a, first.id)
    assert await rig.kinds("session_started") == [(b, f"session_started:{first.id}:{b}")]


async def test_a_nudge_writes_one_event_one_row_and_one_push_as_ct_api(rig: NotifyRig) -> None:
    a, b, pact_id, _tz = await rig.two_week_pair()
    for _ in range(DEFAULTS.nudges_per_day):
        before = await rig.tally()
        view = await rig.nudges.nudge(a, pact_id)
        after = await rig.tally()
        assert tuple(x - y for x, y in zip(after, before, strict=True)) == (1, 1, 1)
        kind, payload = await rig.last_payload()
        assert kind == "nudge_sent"
        assert payload["nudge_id"] == str(view.id)
    before = await rig.tally()
    with pytest.raises(PlanningConflict) as caught:
        await rig.nudges.nudge(a, pact_id)
    assert caught.value.code == "nudge_limit_reached"
    assert await rig.tally() == before
    assert [u for u, _ in await rig.kinds("nudge")] == [b] * DEFAULTS.nudges_per_day


async def test_concurrent_nudges_never_pass_the_daily_limit_as_ct_api(rig: NotifyRig) -> None:
    """One more nudge than the limit, all at once: the pact row lock serialises them, so exactly
    ``nudges_per_day`` are written and the last is refused with nothing written (review F-m4)."""
    a, b, pact_id, _tz = await rig.two_week_pair()
    before = await rig.tally()
    attempts = DEFAULTS.nudges_per_day + 1
    results = await asyncio.gather(
        *(rig.nudges.nudge(a, pact_id) for _ in range(attempts)), return_exceptions=True
    )
    refused = [r for r in results if isinstance(r, BaseException)]
    assert len(refused) == 1
    assert isinstance(refused[0], PlanningConflict)
    assert refused[0].code == "nudge_limit_reached"
    after = await rig.tally()
    sent = DEFAULTS.nudges_per_day
    assert tuple(x - y for x, y in zip(after, before, strict=True)) == (sent, sent, sent)
    assert [u for u, _ in await rig.kinds("nudge")] == [b] * sent


async def test_a_call_out_once_per_session_as_ct_api(rig: NotifyRig) -> None:
    a, b, _pact_id, _mine, theirs = await _locked_pair(rig)
    session: SessionView = theirs[0]
    unlock = session.slot_start_at + timedelta(minutes=DEFAULTS.callout_after_minutes)
    rig.clock.at = unlock - ONE_SECOND
    before = await rig.tally()
    with pytest.raises(PlanningConflict) as early:
        await rig.nudges.call_out(a, session.id)
    assert early.value.code == "call_out_not_unlocked"
    assert await rig.tally() == before

    rig.clock.at = unlock
    await rig.nudges.call_out(a, session.id)
    after = await rig.tally()
    assert tuple(x - y for x, y in zip(after, before, strict=True)) == (1, 1, 1)
    kind, payload = await rig.last_payload()
    assert kind == "call_out_sent"
    assert payload["session_id"] == str(session.id)
    with pytest.raises(PlanningConflict) as again:
        await rig.nudges.call_out(a, session.id)
    assert again.value.code == "call_out_already_sent"
    assert await rig.tally() == after
    assert await rig.kinds("call_out") == [(b, f"call_out:{session.id}:{b}")]


async def test_reminder_payloads_carry_ids_only(rig: NotifyRig) -> None:
    _a, _b, _pact_id, _mine, theirs = await _locked_pair(rig)
    rig.clock.at = theirs[0].slot_start_at
    assert await rig.notify.partner_due() == 1
    _, payload = await rig.last_payload()
    values = [v for v in payload.values() if v is not None]
    assert all(isinstance(v, str) for v in values)
    for value in values:
        if value != "partner_due":
            uuid.UUID(str(value))  # every other value is an id
