"""``SqlMetricsReader`` on the compose Postgres, as the API's login ``ct_api`` (W12b,
wp10-admin-metrics-crash; AC-10.2).

Rows are seeded as the superuser and read through an engine logged in as ``ct_api``, so a column
the API cannot read would fail here (no grant and no migration in this slice). One case per
metric: weeks and sessions (a rescue row never counts as an original, so a rescued miss counts
once, and a miss a block ended is not a missed original; the median runs over partner and auto
verdicts), week-4 survival (the last ``left_at``
stands in for an ended pact's end; a young pact is not in the denominator), renewal (inside and
outside the window), each window's exact boundary (inclusive), invites, and an empty database.
Synthetic rows only.
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, date, datetime, timedelta

from cotraining.adapters.db.metrics import SqlMetricsReader
from cotraining.adapters.db.roles import API
from cotraining.domain.metrics import MetricCounts
from cotraining.settings import DEFAULTS
from tests.db.support import TestDb, upgrade
from tests.db.test_planning_migration import Statement, _exec

AS_OF = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
CREATED = datetime(2026, 9, 1, 9, 0, tzinfo=UTC)
USER = uuid.UUID(int=1)
OTHER = uuid.UUID(int=2)
PACT = uuid.UUID(int=10)
SURVIVAL = timedelta(days=DEFAULTS.metrics_survival_days)
RENEWAL = timedelta(hours=DEFAULTS.metrics_renewal_window_hours)


def _user(user_id: uuid.UUID, name: str) -> Statement:
    return (
        "INSERT INTO users (id, email, display_name, timezone, locale, created_at) "
        "VALUES (:id, NULL, :name, 'Europe/Copenhagen', 'da', :at)",
        {"id": user_id, "name": name, "at": CREATED},
    )


def _pact(
    pact_id: uuid.UUID,
    status: str = "active",
    *,
    activated_at: datetime | None = None,
    ends_at: datetime | None = None,
    renewed_at: datetime | None = None,
) -> Statement:
    return (
        "INSERT INTO pacts (id, status, created_by, created_at, timezone, length_weeks, "
        "activated_at, ends_at, renewed_at) "
        "VALUES (:id, :s, :u, :at, 'Europe/Copenhagen', 4, :act, :ends, :renewed)",
        {
            "id": pact_id,
            "s": status,
            "u": USER,
            "at": CREATED,
            "act": activated_at,
            "ends": ends_at,
            "renewed": renewed_at,
        },
    )


def _member(pact_id: uuid.UUID, user_id: uuid.UUID, left_at: datetime | None) -> Statement:
    return (
        "INSERT INTO pact_members (pact_id, user_id, joined_at, left_at) "
        "VALUES (:p, :u, :at, :left)",
        {"p": pact_id, "u": user_id, "at": CREATED, "left": left_at},
    )


def _week(week_id: uuid.UUID, monday: date, status: str) -> Statement:
    closed = status in ("succeeded", "failed")
    return (
        "INSERT INTO pact_weeks (id, pact_id, week_start, status, locks_at, locked_at, "
        "created_at, closed_at, streak_after) "
        "VALUES (:id, :p, :d, :s, :at, :locked, :at, :closed, :streak)",
        {
            "id": week_id,
            "p": PACT,
            "d": monday,
            "s": status,
            "at": CREATED,
            "locked": None if status == "planning" else CREATED,
            "closed": CREATED if closed else None,
            "streak": 0 if closed else None,
        },
    )


def _session(
    session_id: uuid.UUID,
    week_id: uuid.UUID,
    day: date,
    status: str,
    *,
    user_id: uuid.UUID = USER,
    verdict: str | None = None,
    verify_after: timedelta | None = None,
    missed: bool = False,
    missed_reason: str = "day_ended",
    rescue_of: uuid.UUID | None = None,
) -> Statement:
    ended = CREATED if verify_after is not None else None
    return (
        "INSERT INTO planned_sessions (id, pact_week_id, user_id, scheduled_day, slot_start_at, "
        "label, tags, status, created_at, ended_at, verdict_source, verified_at, verified_by, "
        "missed_at, missed_reason, rescue_of) "
        "VALUES (:id, :w, :u, :d, :at, 'label-synthetic', ARRAY['tag-synthetic'], :s, :at, "
        ":ended, :verdict, :verified_at, :verified_by, :missed_at, :missed_reason, :rescue_of)",
        {
            "id": session_id,
            "w": week_id,
            "u": user_id,
            "d": day,
            "at": CREATED,
            "s": status,
            "ended": ended,
            "verdict": verdict,
            "verified_at": None if verify_after is None else CREATED + verify_after,
            "verified_by": OTHER if verdict == "partner" else None,
            "missed_at": CREATED if missed else None,
            "missed_reason": missed_reason if missed else None,
            "rescue_of": rescue_of,
        },
    )


def _invite(invite_id: uuid.UUID, *, accepted: bool) -> Statement:
    return (
        "INSERT INTO invites (id, pact_id, code_hash, issued_by, issued_at, expires_at, "
        "accepted_by, accepted_at) VALUES (:id, :p, :hash, :u, :at, :exp, :by, :acc)",
        {
            "id": invite_id,
            "p": PACT,
            "hash": invite_id.bytes,
            "u": USER,
            "at": CREATED,
            "exp": CREATED + timedelta(days=DEFAULTS.invite_days),
            "by": OTHER if accepted else None,
            "acc": CREATED + timedelta(hours=1) if accepted else None,
        },
    )


async def _base(db: TestDb, *statements: Statement) -> None:
    """Migrate to head and seed two synthetic users, one pact and ``statements``."""
    await asyncio.to_thread(upgrade, db.name)
    await _exec(
        db,
        _user(USER, "user-synthetic-a"),
        _user(OTHER, "user-synthetic-b"),
        _pact(PACT, "pending"),
        *statements,
    )


async def _counts(db: TestDb) -> MetricCounts:
    engine = db.engine(API)
    try:
        return await SqlMetricsReader(engine).counts(
            as_of=AS_OF,
            survival_days=DEFAULTS.metrics_survival_days,
            renewal_window_hours=DEFAULTS.metrics_renewal_window_hours,
        )
    finally:
        await engine.dispose()


async def test_an_empty_database_gives_zero_counts_and_no_median(fresh_db: TestDb) -> None:
    await asyncio.to_thread(upgrade, fresh_db.name)
    counts = await _counts(fresh_db)
    assert counts == MetricCounts(
        weeks_past_planning=0,
        verified_or_rescued_originals=0,
        weeks_succeeded=0,
        weeks_failed=0,
        pacts_old_enough=0,
        pacts_survived=0,
        invites_issued=0,
        invites_accepted=0,
        verified_with_times=0,
        verified_by_partner=0,
        verified_auto=0,
        missed_originals=0,
        rescued_originals=0,
        completed_pacts_past_window=0,
        renewed_in_window=0,
        median_verify_seconds=None,
    )


async def test_weeks_and_sessions_count_a_rescued_miss_once(fresh_db: TestDb) -> None:
    locked, succeeded, failed, planning = (uuid.UUID(int=n) for n in (20, 21, 22, 23))
    ids = (uuid.UUID(int=n) for n in range(30, 36))
    verified, rescued, rescue_row, missed, planned, ended = ids
    monday = date(2026, 12, 7)
    await _base(
        fresh_db,
        _week(locked, monday, "locked"),
        _week(succeeded, monday + timedelta(weeks=1), "succeeded"),
        _week(failed, monday + timedelta(weeks=2), "failed"),
        _week(planning, monday + timedelta(weeks=3), "planning"),
        _session(
            verified, locked, monday, "verified", verdict="partner", verify_after=timedelta(hours=1)
        ),
        _session(rescued, locked, monday + timedelta(days=1), "rescued", missed=True),
        # The partner's rescue of that miss: its own row, verified at the auto timeout.
        _session(
            rescue_row,
            locked,
            monday + timedelta(days=1),
            "verified",
            user_id=OTHER,
            verdict="auto",
            verify_after=timedelta(hours=3),
            rescue_of=rescued,
        ),
        _session(missed, locked, monday + timedelta(days=2), "missed", missed=True),
        _session(planned, locked, monday + timedelta(days=3), "planned"),
        # A block ended the pact during this live session (W10): never rescuable, nobody's miss.
        _session(
            ended,
            locked,
            monday + timedelta(days=4),
            "missed",
            missed=True,
            missed_reason="pact_ended",
        ),
    )
    counts = await _counts(fresh_db)
    assert counts.weeks_past_planning == 3
    assert (counts.weeks_succeeded, counts.weeks_failed) == (1, 1)
    assert counts.verified_or_rescued_originals == 2  # the rescue row is not counted again
    # The pact_ended miss is not a missed original (review F-M1).
    assert (counts.missed_originals, counts.rescued_originals) == (1, 1)
    assert counts.verified_with_times == 2
    assert (counts.verified_by_partner, counts.verified_auto) == (1, 1)
    assert counts.median_verify_seconds == timedelta(hours=2).total_seconds()


async def test_week4_survival_uses_the_last_left_at_of_an_ended_pact(fresh_db: TestDb) -> None:
    old = AS_OF - SURVIVAL - timedelta(days=12)
    alive, ended_early, ended_late, young, completed = (uuid.UUID(int=n) for n in range(40, 45))
    await _base(
        fresh_db,
        _pact(alive, activated_at=old),
        _pact(ended_early, "ended", activated_at=old),
        _member(ended_early, USER, old + timedelta(days=3)),
        _member(ended_early, OTHER, None),
        _pact(ended_late, "ended", activated_at=old),
        _member(ended_late, USER, old + timedelta(days=5)),
        _member(ended_late, OTHER, old + SURVIVAL + timedelta(days=2)),
        _pact(young, activated_at=AS_OF - SURVIVAL + timedelta(days=1)),
        _pact(completed, "completed", activated_at=old - timedelta(days=30)),
    )
    counts = await _counts(fresh_db)
    # The young pact and the pending base pact are not in the denominator.
    assert counts.pacts_old_enough == 4
    # Survivors: the active one, the one whose last member left after day 28, the completed one.
    assert counts.pacts_survived == 3


async def test_survival_bounds_are_inclusive(fresh_db: TestDb) -> None:
    """A pact activated exactly the window ago is old enough; a last left_at exactly at day 28
    survived (review F-m1)."""
    on_edge, left_on_edge, left_before = (uuid.UUID(int=n) for n in range(45, 48))
    edge = AS_OF - SURVIVAL
    old = edge - timedelta(days=5)
    await _base(
        fresh_db,
        _pact(on_edge, activated_at=edge),
        _pact(left_on_edge, "ended", activated_at=old),
        _member(left_on_edge, USER, old + SURVIVAL),
        _pact(left_before, "ended", activated_at=old),
        _member(left_before, USER, old + SURVIVAL - timedelta(seconds=1)),
    )
    counts = await _counts(fresh_db)
    assert counts.pacts_old_enough == 3
    assert counts.pacts_survived == 2  # the edge pact and the one left exactly at day 28


async def test_renewal_bounds_are_inclusive(fresh_db: TestDb) -> None:
    """A window that closes exactly at as_of has passed; a renewal exactly at the window's end is
    inside it (review F-m1)."""
    on_edge, renewed_on_edge, renewed_after, not_yet = (uuid.UUID(int=n) for n in range(55, 59))
    edge = AS_OF - RENEWAL
    ended = edge - timedelta(days=2)
    await _base(
        fresh_db,
        _pact(on_edge, "completed", ends_at=edge),
        _pact(renewed_on_edge, "completed", ends_at=ended, renewed_at=ended + RENEWAL),
        _pact(
            renewed_after,
            "completed",
            ends_at=ended,
            renewed_at=ended + RENEWAL + timedelta(seconds=1),
        ),
        _pact(not_yet, "completed", ends_at=edge + timedelta(seconds=1)),
    )
    counts = await _counts(fresh_db)
    assert counts.completed_pacts_past_window == 3
    assert counts.renewed_in_window == 1


async def test_renewal_counts_only_inside_the_window_once_it_has_passed(fresh_db: TestDb) -> None:
    ended = AS_OF - RENEWAL - timedelta(days=13)
    renewed, late, never, recent, active = (uuid.UUID(int=n) for n in range(50, 55))
    await _base(
        fresh_db,
        _pact(renewed, "completed", ends_at=ended, renewed_at=ended + timedelta(days=2)),
        _pact(late, "completed", ends_at=ended, renewed_at=ended + RENEWAL + timedelta(hours=1)),
        _pact(never, "completed", ends_at=ended),
        _pact(recent, "completed", ends_at=AS_OF - timedelta(days=3)),
        _pact(active, "active", ends_at=ended),
    )
    counts = await _counts(fresh_db)
    assert counts.completed_pacts_past_window == 3
    assert counts.renewed_in_window == 1


async def test_invites_count_issued_and_accepted(fresh_db: TestDb) -> None:
    await _base(
        fresh_db,
        _invite(uuid.UUID(int=60), accepted=True),
        _invite(uuid.UUID(int=61), accepted=True),
        _invite(uuid.UUID(int=62), accepted=False),
    )
    counts = await _counts(fresh_db)
    assert (counts.invites_issued, counts.invites_accepted) == (3, 2)
