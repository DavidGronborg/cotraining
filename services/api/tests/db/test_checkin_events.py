"""AC-X2 and AC-X3 for the manual check-in on the real database (W7, wp5-manual-checkin-api).

The member commands (start, end, approve, dispute) run as ``ct_api`` and the tick's check-in
steps as ``ct_jobs``, the logins production uses, so the grants of revision 0006 are exercised by
the roles that need them. Each command adds exactly one ``domain_events`` row with its projection
change in its transaction, and a refusal adds none; each tick step run twice, and its candidate
replayed, leaves the same rows and the same event count (the database twins of
``tests/app/test_checkin_commands.py`` and ``tests/app/test_checkin_tick.py``). The tick's
completion step (W12a) runs as ``ct_jobs`` too, exercising revision 0012's grants.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from datetime import timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import text

from cotraining.adapters.auth.ids import Uuid7Ids
from cotraining.adapters.db.roles import API, JOBS
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.checkin.commands import CheckInService, PlanningLiveSessions
from cotraining.app.checkin.tick import CheckInTick
from cotraining.app.pact.commands import PactService
from cotraining.app.pact.model import DueReport
from cotraining.app.planning.model import PlanningConflict, SessionView
from cotraining.domain.planning import week_bounds
from cotraining.domain.planning_rules import day_close_at, plan_lock_at
from cotraining.settings import DEFAULTS
from tests.db.support import TestDb, upgrade
from tests.db.test_planning_events import PlanningRig, _slots
from tests.fakes import SeededRandom

TABLES = (
    "domain_events",
    "pact_weeks",
    "planned_sessions",
    "notification_outbox",
    "forfeit_entries",
)
REASON = "reason-synthetic: no proof of the run"
MINIMUM = timedelta(minutes=DEFAULTS.session_min_minutes)
DRAW_SEED = 1_515  # the draw at Start (W12a); a body-less Start here never draws


@dataclass
class CheckInRig(PlanningRig):
    def __post_init__(self) -> None:
        super().__post_init__()
        assert self.jobs is not None
        jobs = self.jobs
        self.checkin = CheckInService(
            uow_factory=lambda: SqlUnitOfWork(self.engine),
            clock=self.clock,
            ids=Uuid7Ids(self.clock),
            settings=DEFAULTS,
            planning=self.planning,
            random=SeededRandom(DRAW_SEED),
        )
        self.checkin_tick = CheckInTick(
            uow_factory=lambda: SqlUnitOfWork(jobs),
            clock=self.clock,
            ids=Uuid7Ids(self.clock),
            settings=DEFAULTS,
        )
        self.pact_tick = PactService(
            uow_factory=lambda: SqlUnitOfWork(jobs),
            clock=self.clock,
            ids=Uuid7Ids(self.clock),
            settings=DEFAULTS,
            live_sessions=PlanningLiveSessions(lambda: SqlUnitOfWork(jobs)),
        )

    async def snapshot(self) -> tuple[dict[str, int], list[tuple[object, ...]]]:
        """Row counts of the check-in tables and every session's and week's progress."""
        superuser = self.db.engine()
        try:
            async with superuser.connect() as conn:
                counts = {}
                for table in TABLES:
                    value = (await conn.execute(text(f"SELECT count(*) FROM {table}"))).scalar()  # noqa: S608 - constant names
                    counts[table] = int(value or 0)
                rows = (
                    await conn.execute(
                        text(
                            "SELECT id::text, status, ended_at, missed_reason, verdict_source, "
                            "verified_at, disputed_at FROM planned_sessions UNION ALL "
                            "SELECT id::text, status, closed_at, NULL, NULL, NULL, NULL "
                            "FROM pact_weeks ORDER BY 1"
                        )
                    )
                ).all()
                return counts, [tuple(r) for r in rows]
        finally:
            await superuser.dispose()


@pytest.fixture
async def rig(fresh_db: TestDb) -> AsyncIterator[CheckInRig]:
    await asyncio.to_thread(upgrade, fresh_db.name)
    api = fresh_db.engine(API)
    jobs = fresh_db.engine(JOBS)
    yield CheckInRig(engine=api, db=fresh_db, jobs=jobs)
    await api.dispose()
    await jobs.dispose()


async def _locked_pair(
    rig: CheckInRig,
) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID, list[SessionView], list[SessionView]]:
    """An active two-week pact whose first week both planned and the tick locked (as ct_jobs)."""
    a, b, pact_id, tz = await rig.two_week_pair()
    pact = await rig.pacts.get(a, pact_id)
    assert pact.starts_on is not None
    week = pact.starts_on
    await rig.planning.put_plan(a, pact_id, week, _slots(tz, week, (0, 2, 4), 7))
    await rig.planning.put_plan(b, pact_id, week, _slots(tz, week, (1, 3), 18))
    rig.clock.at = plan_lock_at(week, tz, DEFAULTS)
    assert await rig.tick.lock_due() == 1
    view = await rig.planning.week(a, pact_id, week)
    mine = next(p for p in view.plans if p.user_id == a).sessions
    theirs = next(p for p in view.plans if p.user_id == b).sessions
    return a, b, pact_id, list(mine), list(theirs)


async def test_each_member_command_writes_exactly_one_event(rig: CheckInRig) -> None:
    a, b, pact_id, mine, theirs = await _locked_pair(rig)

    async def one(command: Callable[[], Awaitable[SessionView]], kind: str) -> SessionView:
        before, _ = await rig.snapshot()
        view = await command()
        after, _ = await rig.snapshot()
        assert after["domain_events"] == before["domain_events"] + 1
        assert await rig.last_event_type() == kind
        return view

    first, second = mine[0], theirs[0]
    rig.clock.at = first.slot_start_at
    started = await one(lambda: rig.checkin.start(a, first.id), "session_started")
    assert (started.status, started.check_in_mode, started.snap_count) == ("live", "manual", 0)
    probe = PlanningLiveSessions(lambda: SqlUnitOfWork(rig.engine))
    assert await probe.is_live(pact_id) is True
    rig.clock.at = first.slot_start_at + MINIMUM
    await one(lambda: rig.checkin.end(a, first.id), "session_submitted")
    assert await probe.is_live(pact_id) is False

    # AC-5.1: the owner's verdict is refused and writes nothing at all.
    before = await rig.snapshot()
    with pytest.raises(PlanningConflict, match="owner_cannot_verify"):
        await rig.checkin.approve(a, first.id)
    with pytest.raises(PlanningConflict, match="owner_cannot_verify"):
        await rig.checkin.dispute(a, first.id, REASON)
    assert await rig.snapshot() == before

    verified = await one(lambda: rig.checkin.approve(b, first.id), "session_verified")
    assert (verified.status, verified.verdict_source) == ("verified", "partner")

    rig.clock.at = second.slot_start_at
    await one(lambda: rig.checkin.start(b, second.id), "session_started")
    rig.clock.at = second.slot_start_at + MINIMUM
    await one(lambda: rig.checkin.end(b, second.id), "session_submitted")
    disputed = await one(lambda: rig.checkin.dispute(a, second.id, REASON), "session_disputed")
    assert (disputed.status, disputed.dispute_reason) == ("disputed", REASON)
    counts, _ = await rig.snapshot()
    # session_finished twice (one per submit), proof_approved and proof_disputed once each, and
    # session_started twice (one per Start, W12a).
    assert counts["notification_outbox"] == 2 + 4 + 2


async def _last_payload(db: TestDb) -> dict[str, object]:
    """The newest ``domain_events`` row's payload, read as the superuser."""
    superuser = db.engine()
    try:
        async with superuser.connect() as conn:
            value = (
                await conn.execute(
                    text("SELECT payload::text FROM domain_events ORDER BY seq DESC")
                )
            ).scalar()
            loaded = json.loads(str(value))
            assert isinstance(loaded, dict)
            return loaded
    finally:
        await superuser.dispose()


async def test_a_camera_start_stores_its_consent_version_in_session_started(
    rig: CheckInRig,
) -> None:
    # W15a (AC-9.5, T8): the stored event, not only the built one, carries version, locale, time.
    a, _b, _pact, mine, _theirs = await _locked_pair(rig)
    session = mine[0]
    rig.clock.at = session.slot_start_at
    planned = DEFAULTS.session_max_hours * int(timedelta(hours=1) / timedelta(minutes=1))

    await rig.checkin.start(a, session.id, planned, consent_version="s1-1", consent_locale="da")

    assert await rig.last_event_type() == "session_started"
    payload = await _last_payload(rig.db)
    assert payload["consent_version"] == "s1-1"
    assert payload["consent_locale"] == "da"
    assert payload["mode"] == "camera"
    assert payload["started_at"] == session.slot_start_at.isoformat()

    # The manual Start stores no consent key (cotraining-D8 characterisation).
    other = mine[1]
    rig.clock.at = session.slot_start_at + MINIMUM
    await rig.checkin.end(a, session.id)
    rig.clock.at = other.slot_start_at
    await rig.checkin.start(a, other.id)
    manual = await _last_payload(rig.db)
    assert manual["mode"] == "manual"
    assert "consent_version" not in manual


async def test_tick_steps_as_ct_jobs_are_idempotent(rig: CheckInRig) -> None:
    # AC-X3 on the database: each step's second run and a replay of its candidate change nothing.
    a, b, pact_id, mine, theirs = await _locked_pair(rig)
    pact = await rig.pacts.get(a, pact_id)
    assert pact.starts_on is not None
    tz = ZoneInfo(pact.timezone)

    async def twice(
        step: Callable[[], Awaitable[int]],
        replay: Callable[[], Awaitable[bool]],
        expected: int,
        kind: str,
    ) -> None:
        assert await step() == expected
        assert await rig.last_event_type() == kind
        first_run = await rig.snapshot()
        assert await step() == 0
        assert await replay() is False
        assert await rig.snapshot() == first_run

    # Auto-end: A's Monday session runs session_max_hours; the partner is asked once (dedupe).
    monday = mine[0]
    rig.clock.at = monday.slot_start_at
    await rig.checkin.start(a, monday.id)
    rig.clock.at = monday.slot_start_at + timedelta(hours=DEFAULTS.session_max_hours)
    outbox = (await rig.snapshot())[0]["notification_outbox"]
    await twice(
        rig.checkin_tick.end_overdue,
        lambda: rig.checkin_tick.end_session(monday.id),
        1,
        "session_submitted",
    )
    assert (await rig.snapshot())[0]["notification_outbox"] == outbox + 1

    # Auto-approve: the verify window closes with no verdict (AC-5.3).
    ended = (await rig.planning.session(a, monday.id)).ended_at
    assert ended is not None
    rig.clock.at = ended + timedelta(hours=DEFAULTS.verify_timeout_hours)
    await twice(
        rig.checkin_tick.auto_approve,
        lambda: rig.checkin_tick.auto_approve_session(monday.id),
        1,
        "session_verified",
    )
    approved = await rig.planning.session(a, monday.id)
    assert (approved.status, approved.verdict_source) == ("verified", "auto")

    # Expire-dispute: B's Tuesday session is disputed and never re-proven (AC-4.15).
    tuesday = theirs[0]
    rig.clock.at = tuesday.slot_start_at
    await rig.checkin.start(b, tuesday.id)
    rig.clock.at = tuesday.slot_start_at + MINIMUM
    await rig.checkin.end(b, tuesday.id)
    await rig.checkin.dispute(a, tuesday.id, REASON)
    rig.clock.at = day_close_at(tuesday.scheduled_day, tz)
    await twice(
        rig.checkin_tick.expire_disputes,
        lambda: rig.checkin_tick.expire_dispute(tuesday.id),
        1,
        "session_missed",
    )

    # Mark-missed: at the week end the three sessions never started are missed (AC-5.5).
    week_end = week_bounds(pact.starts_on, tz)[1]
    rig.clock.at = week_end
    await twice(
        rig.checkin_tick.mark_missed,
        lambda: rig.checkin_tick.mark_missed_session(mine[1].id),
        3,
        "session_missed",
    )

    # Week close: A verified 1 of 3, B 0 of 2: failed, streak 0, two forfeit entries (AC-5.8).
    # The misses at the week end keep it open until their rescue window ends (AC-5.6, W7c).
    view = await rig.planning.week(a, pact_id, pact.starts_on)
    assert view.week_id is not None
    week_id = view.week_id
    assert await rig.checkin_tick.close_weeks() == 0
    rig.clock.at = week_end + timedelta(hours=DEFAULTS.rescue_window_hours)
    await twice(
        rig.checkin_tick.close_weeks,
        lambda: rig.checkin_tick.close_week(week_id),
        1,
        "week_closed",
    )
    counts, _ = await rig.snapshot()
    assert counts["forfeit_entries"] == 2
    closed = await rig.planning.week(a, pact_id, pact.starts_on)
    assert (closed.status, closed.streak) == ("failed", 0)


async def test_the_rescue_as_ct_api_and_ct_jobs_writes_one_event_each(rig: CheckInRig) -> None:
    # W7c (AC-5.6): the claim and the rescued verification run as ct_api, the auto-approval of a
    # rescue row and the waiting, then closing, week close as ct_jobs; one event each.
    a, b, pact_id, mine, theirs = await _locked_pair(rig)
    pact = await rig.pacts.get(a, pact_id)
    assert pact.starts_on is not None
    tz = ZoneInfo(pact.timezone)

    async def one(command: Callable[[], Awaitable[object]], kind: str) -> None:
        before, _ = await rig.snapshot()
        await command()
        after, _ = await rig.snapshot()
        assert after["domain_events"] == before["domain_events"] + 1
        assert await rig.last_event_type() == kind

    # A's Monday session is missed at its day end; B is offered the rescue and claims it.
    monday = mine[0]
    rig.clock.at = day_close_at(monday.scheduled_day, tz)
    outbox = (await rig.snapshot())[0]["notification_outbox"]
    assert await rig.checkin_tick.mark_missed() == 1
    assert (await rig.snapshot())[0]["notification_outbox"] == outbox + 1  # the offer
    rig.clock.at += timedelta(hours=1)
    claimed: list[SessionView] = []

    async def claim() -> None:
        claimed.append(await rig.checkin.rescue(b, monday.id))

    await one(claim, "rescue_claimed")
    rescue = claimed[0]
    assert (rescue.user_id, rescue.rescue_of, rescue.status) == (b, monday.id, "due")
    before = await rig.snapshot()
    with pytest.raises(PlanningConflict, match="already_rescued"):
        await rig.checkin.rescue(b, monday.id)
    with pytest.raises(PlanningConflict, match="owner_cannot_rescue"):
        await rig.checkin.rescue(a, monday.id)
    assert await rig.snapshot() == before

    # The rescue row runs the landed path: B starts and ends it, A approves it (ct_api).
    await rig.checkin.start(b, rescue.id)
    rig.clock.at += MINIMUM
    await rig.checkin.end(b, rescue.id)
    await one(lambda: rig.checkin.approve(a, rescue.id), "session_verified")
    assert (await rig.planning.session(a, monday.id)).status == "rescued"

    # B's Tuesday session is missed; no offer (the week's rescue is used), no rescue window.
    tuesday = theirs[0]
    rig.clock.at = day_close_at(tuesday.scheduled_day, tz)
    outbox = (await rig.snapshot())[0]["notification_outbox"]
    assert await rig.checkin_tick.mark_missed() == 1
    assert (await rig.snapshot())[0]["notification_outbox"] == outbox

    # The rest is verified, so the week closes at its end as ct_jobs: A 2 + 1 rescued of 3,
    # B 1 of 2: failed, one forfeit entry, for B.
    for session, owner, partner in ((mine[1], a, b), (mine[2], a, b), (theirs[1], b, a)):
        rig.clock.at = session.slot_start_at
        await rig.checkin.start(owner, session.id)
        rig.clock.at = session.slot_start_at + MINIMUM
        await rig.checkin.end(owner, session.id)
        await rig.checkin.approve(partner, session.id)
    rig.clock.at = week_bounds(pact.starts_on, tz)[1]
    await one(rig.checkin_tick.close_weeks, "week_closed")
    counts, _ = await rig.snapshot()
    assert counts["forfeit_entries"] == 1
    closed = await rig.planning.week(a, pact_id, pact.starts_on)
    assert (closed.status, closed.streak) == ("failed", 0)


async def test_an_auto_approved_rescue_as_ct_jobs_and_a_waiting_week_close(
    rig: CheckInRig,
) -> None:
    a, b, pact_id, mine, theirs = await _locked_pair(rig)
    pact = await rig.pacts.get(a, pact_id)
    assert pact.starts_on is not None
    tz = ZoneInfo(pact.timezone)
    week_end = week_bounds(pact.starts_on, tz)[1]
    # Everything verified but A's Friday session, which is missed at its day end.
    friday = mine[2]
    for session, owner, partner in ((mine[0], a, b), (mine[1], a, b), *((s, b, a) for s in theirs)):
        rig.clock.at = session.slot_start_at
        await rig.checkin.start(owner, session.id)
        rig.clock.at = session.slot_start_at + MINIMUM
        await rig.checkin.end(owner, session.id)
        await rig.checkin.approve(partner, session.id)
    rig.clock.at = day_close_at(friday.scheduled_day, tz)
    assert await rig.checkin_tick.mark_missed() == 1
    missed_at = rig.clock.at

    # B claims on Sunday, 23 hours after the miss, and never hears back: auto-approved (ct_jobs).
    rig.clock.at = missed_at + timedelta(hours=DEFAULTS.rescue_window_hours - 1)
    rescue = await rig.checkin.rescue(b, friday.id)
    await rig.checkin.start(b, rescue.id)
    rig.clock.at += MINIMUM
    await rig.checkin.end(b, rescue.id)
    # The week's end comes: the rescue row is not terminal yet, so the close waits.
    rig.clock.at = week_end
    before = await rig.snapshot()
    assert await rig.checkin_tick.close_weeks() == 0
    assert await rig.snapshot() == before
    rig.clock.at += timedelta(hours=DEFAULTS.verify_timeout_hours)
    assert await rig.checkin_tick.auto_approve() == 1
    assert await rig.last_event_type() == "session_verified"
    assert (await rig.planning.session(a, friday.id)).status == "rescued"
    assert await rig.checkin_tick.close_weeks() == 1
    closed = await rig.planning.week(a, pact_id, pact.starts_on)
    assert (closed.status, closed.streak) == ("succeeded", 1)


# --- the completion step as ct_jobs (W12a, revision 0012) -------------------------------------


async def _count(rig: CheckInRig, sql: str, **params: object) -> int:
    superuser = rig.db.engine()
    try:
        async with superuser.connect() as conn:
            return int((await conn.execute(text(sql), params)).scalar() or 0)
    finally:
        await superuser.dispose()


async def test_completion_as_ct_jobs_writes_one_event_and_its_fact(rig: CheckInRig) -> None:
    a, _, pact_id, _ = await rig.two_week_pair()  # signed, never planned: no week rows
    pact = await rig.pacts.get(a, pact_id)
    assert pact.ends_at is not None
    rig.clock.at = pact.ends_at
    before, _ = await rig.snapshot()

    assert await rig.pact_tick.complete_ended() == DueReport(done=1, failures=())
    after, _ = await rig.snapshot()
    assert after["domain_events"] == before["domain_events"] + 1
    assert await rig.last_event_type() == "pact_completed"
    assert (await rig.pacts.get(a, pact_id)).status == "completed"
    facts = await _count(
        rig,
        "SELECT count(*) FROM game_facts WHERE kind = 'pact_completed' AND pact_id = :p "
        "AND length_weeks = :n",
        p=pact_id,
        n=pact.length_weeks,
    )
    assert facts == 1

    assert await rig.pact_tick.complete_ended() == DueReport(done=0, failures=())  # AC-X3
    again, _ = await rig.snapshot()
    assert again == after


async def test_completion_as_ct_jobs_waits_for_a_locked_week(rig: CheckInRig) -> None:
    a, _, pact_id, _, _ = await _locked_pair(rig)
    pact = await rig.pacts.get(a, pact_id)
    assert pact.ends_at is not None
    rig.clock.at = pact.ends_at
    before = await rig.snapshot()

    assert await rig.pact_tick.complete_ended() == DueReport(done=0, failures=())
    assert await rig.snapshot() == before
    assert (await rig.pacts.get(a, pact_id)).status == "active"
