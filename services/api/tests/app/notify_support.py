"""A wired ``NotifyTick`` and ``NudgeService`` on the fakes, on top of ``CheckInWorld`` (W12a).

The pact of ``planning_support``: ``user-synthetic-a`` (target 3) plans Monday, Wednesday and
Friday at 07:00 and ``user-synthetic-b`` (target 2) Tuesday and Thursday at 18:00, local in
Europe/Copenhagen; the first week starts on Monday 2026-12-28 and locks on Sunday 2026-12-27 at
20:00 local. Synthetic names and fixed instants only.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from cotraining.app.notify.service import NudgeService
from cotraining.app.notify.tick import NotifyTick
from tests.app.checkin_support import CheckInWorld
from tests.fakes import FakeUnitOfWork, InMemoryNudgeStore, OutboxRow


@dataclass
class NotifyWorld(CheckInWorld):
    """``CheckInWorld`` plus the nudge store, the reminder tick and the nudge service."""

    def __post_init__(self) -> None:
        self.nudge_store = InMemoryNudgeStore()
        super().__post_init__()
        self.notify = NotifyTick(
            uow_factory=self.uow, clock=self.clock, ids=self.ids, settings=self.settings
        )
        self.nudges = NudgeService(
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
            nudges=self.nudge_store,
        )

    def pushes(self, kind: str) -> list[OutboxRow]:
        """The outbox rows of one trigger, oldest first."""
        return [r for r in self.outbox.rows if r.message.kind == kind]

    def recipients(self, kind: str) -> list[uuid.UUID]:
        return [r.message.user_id for r in self.pushes(kind)]
