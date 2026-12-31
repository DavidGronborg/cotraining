"""A wired ``CheckInService`` and ``CheckInTick`` on the fakes, on top of ``PlanningWorld``.

The pact of ``planning_support``: ``user-synthetic-a`` (target 3) plans Monday, Wednesday and
Friday at 07:00 and ``user-synthetic-b`` (target 2) Tuesday and Thursday at 18:00, local in
Europe/Copenhagen; the first week starts on Monday 2026-12-28 and locks on Sunday 2026-12-27.
"""

from __future__ import annotations

import copy
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import TypedDict

from cotraining.app.checkin.commands import CheckInService
from cotraining.app.checkin.tick import CheckInTick
from cotraining.app.ports import PactWeekRecord, PlannedSessionRecord
from cotraining.domain.planning import week_bounds
from cotraining.domain.planning_rules import day_close_at
from tests.app.planning_support import FIRST, Pair, PlanningWorld, locked
from tests.fakes import FakeUnitOfWork, InMemorySnapMomentStore, SeededRandom

# The seed of the world's draw at Start (W12a): fixed, so a test can replay it.
DRAW_SEED = 4_242


class Consent(TypedDict):
    """The per-session consent sheet's text version and locale a camera Start carries (W15a)."""

    consent_version: str
    consent_locale: str


# A synthetic consent acknowledgement: the app's session sheet version (W15a decision 6).
CONSENT: Consent = {"consent_version": "s1-1", "consent_locale": "en"}
CONSENT_KEYS = {"consent_version", "consent_locale"}


@dataclass
class CheckInWorld(PlanningWorld):
    """``PlanningWorld`` plus the check-in service and tick, and the moments drawn at Start
    (``snap_store``, W12a) over a seeded source (``random``)."""

    def __post_init__(self) -> None:
        super().__post_init__()
        self.snap_store = InMemorySnapMomentStore()
        self.random = SeededRandom(DRAW_SEED)
        self.checkin = CheckInService(
            uow_factory=self.uow,
            clock=self.clock,
            ids=self.ids,
            settings=self.settings,
            planning=self.planning,
            random=self.random,
        )
        self.checkin_tick = CheckInTick(
            uow_factory=self.uow, clock=self.clock, ids=self.ids, settings=self.settings
        )

    def uow(self) -> FakeUnitOfWork:
        return FakeUnitOfWork(
            identity=self.store,
            log=self.events,
            pacts=self.pact_store,
            outbox=self.outbox,
            planning=self.planning_store,
            trust=self.trust_store,
            snap_moments=self.snap_store,
        )

    def week_record(self, pair: Pair, week_start: date = FIRST) -> PactWeekRecord:
        found = [
            w
            for w in self.planning_store.tables.weeks.values()
            if w.pact_id == pair.pact_id and w.week_start == week_start
        ]
        assert len(found) == 1, found
        return found[0]

    def sessions_of(self, user: uuid.UUID, week_start: date = FIRST) -> list[PlannedSessionRecord]:
        weeks = {
            w.id for w in self.planning_store.tables.weeks.values() if w.week_start == week_start
        }
        rows = [
            s
            for s in self.planning_store.tables.sessions.values()
            if s.user_id == user and s.pact_week_id in weeks
        ]
        return sorted(rows, key=lambda s: s.slot_start_at)

    def row(self, session_id: uuid.UUID) -> PlannedSessionRecord:
        return self.planning_store.tables.sessions[session_id]

    def day_end(self, pair: Pair, session: PlannedSessionRecord) -> datetime:
        return day_close_at(session.scheduled_day, pair.tz)

    def week_end(self, pair: Pair, week_start: date = FIRST) -> datetime:
        return week_bounds(week_start, pair.tz)[1]


async def locked_week(world: CheckInWorld, pair: Pair, week_start: date = FIRST) -> None:
    """Both members plan the week and one tick beat locks it (``planning_support.locked``)."""
    await locked(world, pair, week_start)


def first_session(world: CheckInWorld, user: uuid.UUID) -> PlannedSessionRecord:
    """The member's first session of the first week."""
    return world.sessions_of(user)[0]


def state(world: CheckInWorld) -> tuple[object, object, int]:
    """The planning and outbox tables and the event count, for an AC-X3 comparison."""
    return (
        copy.deepcopy(world.planning_store.tables),
        copy.deepcopy(world.outbox.tables),
        len(world.events),
    )


async def submitted(
    world: CheckInWorld, owner: uuid.UUID, session: PlannedSessionRecord
) -> PlannedSessionRecord:
    """The owner starts the session at its slot and ends it after ``session_min_minutes``."""
    world.at(session.slot_start_at)
    await world.checkin.start(owner, session.id)
    world.at(session.slot_start_at + timedelta(minutes=world.settings.session_min_minutes))
    await world.checkin.end(owner, session.id)
    return world.row(session.id)
