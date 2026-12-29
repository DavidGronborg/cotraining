"""A wired ``PlanningService`` and ``PlanningTick`` on the fakes, on top of ``PactWorld``.

Two synthetic members, ``user-synthetic-a`` (weekly target 3) and ``user-synthetic-b`` (2), in
an active pact. ``World``'s clock starts on Monday 2026-12-21 09:30 UTC, so the pact's first week
starts on Monday 2026-12-28 and that week's plan locks on Sunday 2026-12-27 at 20:00 in the pact's
zone (19:00 UTC in Europe/Copenhagen).
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from cotraining.app.planning.commands import PlanningService
from cotraining.app.planning.tick import PlanningTick
from cotraining.domain.planning import SlotInput
from cotraining.domain.planning_rules import plan_lock_at
from cotraining.domain.zone_time import local_to_utc
from tests.app.pact_support import TZ, PactWorld
from tests.fakes import FakeUnitOfWork, InMemoryOutboxStore, InMemoryPlanningStore

FIRST = date(2026, 12, 28)
SECOND = FIRST + timedelta(weeks=1)
KOLKATA = "Asia/Kolkata"


@dataclass
class Pair:
    """An active pact of two members."""

    pact_id: uuid.UUID
    a: uuid.UUID
    b: uuid.UUID
    tz: ZoneInfo


@dataclass
class PlanningWorld(PactWorld):
    """``PactWorld`` plus the planning store, the outbox and the planning service and tick."""

    def __post_init__(self) -> None:
        super().__post_init__()
        self.planning_store = InMemoryPlanningStore(self.pact_store, self.store)
        self.outbox = InMemoryOutboxStore()
        self.planning = PlanningService(
            uow_factory=self.uow, clock=self.clock, ids=self.ids, settings=self.settings
        )
        self.tick = PlanningTick(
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
        )

    async def pair(self, *, timezone: str = TZ, length_weeks: int = 4) -> Pair:
        a = await self.user("a", timezone=timezone)
        b = await self.user("b", timezone=timezone)
        pact = await self.active(a, b, length_weeks=length_weeks)
        return Pair(pact_id=pact.id, a=a, b=b, tz=ZoneInfo(timezone))

    def at(self, instant: datetime) -> None:
        """Move the clock to ``instant``."""
        self.clock.at = instant

    def lock_instant(self, pair: Pair, week: date = FIRST) -> datetime:
        return plan_lock_at(week, pair.tz, self.settings)

    def event_types(self) -> list[str]:
        return [e.type for e in self.events]


def slots(
    pair: Pair, week: date, days: Sequence[int], hour: int, label: str = "label-synthetic"
) -> list[SlotInput]:
    """One slot at ``hour`` local on each day offset in ``days`` of ``week``."""
    return [
        SlotInput(
            start_at=local_to_utc(week + timedelta(days=d), time(hour, 0), pair.tz),
            label=label,
            tags=("tag-synthetic",),
        )
        for d in days
    ]


async def planned(world: PlanningWorld, pair: Pair, week: date = FIRST) -> None:
    """Both members plan ``week``: A on Monday, Wednesday, Friday at 07:00, B Tuesday, Thursday
    at 18:00 (local)."""
    await world.planning.put_plan(pair.a, pair.pact_id, week, slots(pair, week, (0, 2, 4), 7))
    await world.planning.put_plan(pair.b, pair.pact_id, week, slots(pair, week, (1, 3), 18))


async def locked(world: PlanningWorld, pair: Pair, week: date = FIRST) -> None:
    """Both plan ``week``, the clock moves to its lock and one tick beat locks it."""
    await planned(world, pair, week)
    world.at(world.lock_instant(pair, week))
    await world.tick.auto_plan_due()
    await world.tick.lock_due()
