"""Helpers for the rescue tests (W7c, wp5-rescue-api; AC-5.6 to AC-5.8) on ``CheckInWorld``.

Synthetic members only (``user-synthetic-a`` target 3, ``user-synthetic-b`` target 2). The rescue
week plans A on Monday, Thursday and Sunday at 07:00 and B on Tuesday and Friday at 18:00 (local,
Europe/Copenhagen), so a Sunday miss has its rescue window end after the week's end.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import date, datetime, timedelta

from cotraining.app.ports import PlannedSessionRecord
from tests.app.checkin_support import CheckInWorld
from tests.app.planning_support import FIRST, Pair, slots

A_DAYS = (0, 3, 6)
B_DAYS = (1, 4)


async def locked_week_days(
    world: CheckInWorld,
    pair: Pair,
    a_days: Sequence[int] = A_DAYS,
    b_days: Sequence[int] = B_DAYS,
    *,
    hour_a: int = 7,
    hour_b: int = 18,
    week: date = FIRST,
) -> None:
    """Both members plan ``week`` on the given day offsets; one tick beat locks it."""
    await world.planning.put_plan(pair.a, pair.pact_id, week, slots(pair, week, a_days, hour_a))
    await world.planning.put_plan(pair.b, pair.pact_id, week, slots(pair, week, b_days, hour_b))
    world.at(world.lock_instant(pair, week))
    await world.tick.auto_plan_due()
    await world.tick.lock_due()


def partner_of(pair: Pair, user: uuid.UUID) -> uuid.UUID:
    return pair.b if user == pair.a else pair.a


def planned_rows(world: CheckInWorld, user: uuid.UUID) -> list[PlannedSessionRecord]:
    """The member's planned sessions of the first week, never a rescue row, by start."""
    return [s for s in world.sessions_of(user) if s.rescue_of is None]


def rescue_rows(world: CheckInWorld) -> list[PlannedSessionRecord]:
    """Every rescue row, by start."""
    rows = [s for s in world.planning_store.tables.sessions.values() if s.rescue_of is not None]
    return sorted(rows, key=lambda s: (s.slot_start_at, s.id))


def offers(world: CheckInWorld) -> list[tuple[uuid.UUID, str]]:
    """The rescue offers in the outbox: (recipient, dedupe key), sorted."""
    return sorted(
        (r.message.user_id, r.message.dedupe_key)
        for r in world.outbox.tables.rows.values()
        if r.message.kind == "session_missed"
    )


async def beat(world: CheckInWorld) -> int:
    """The tick's five check-in steps in ``cotraining.jobs.tick``'s order; how many ran."""
    tick = world.checkin_tick
    done = await tick.end_overdue()
    done += await tick.expire_disputes()
    done += await tick.mark_missed()
    done += await tick.auto_approve()
    done += await tick.close_weeks()
    return done


async def missed_at_day_end(
    world: CheckInWorld, pair: Pair, session: PlannedSessionRecord
) -> PlannedSessionRecord:
    """The session left unstarted and missed by the tick at its day end."""
    world.at(world.day_end(pair, session))
    await world.checkin_tick.mark_missed_session(session.id)
    row = world.row(session.id)
    assert row.status == "missed", row
    return row


async def finish(
    world: CheckInWorld, owner: uuid.UUID, session_id: uuid.UUID, at: datetime
) -> PlannedSessionRecord:
    """The owner starts the session at ``at`` and ends it after ``session_min_minutes``."""
    world.at(at)
    await world.checkin.start(owner, session_id)
    world.at(at + timedelta(minutes=world.settings.session_min_minutes))
    await world.checkin.end(owner, session_id)
    return world.row(session_id)


async def verify_rescue(
    world: CheckInWorld, pair: Pair, rescue_id: uuid.UUID
) -> PlannedSessionRecord:
    """The rescuer starts the rescue row at its slot, ends it at the minimum, and the missed
    member (its partner) approves it at once."""
    rescue = world.row(rescue_id)
    done = await finish(world, rescue.user_id, rescue.id, rescue.slot_start_at)
    await world.checkin.approve(partner_of(pair, rescue.user_id), done.id)
    return world.row(rescue_id)
