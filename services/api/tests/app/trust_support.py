"""A wired ``ReportService`` and ``AdminService`` on the fakes, on top of ``CheckInWorld``.

The pact of ``planning_support``: ``user-synthetic-a`` and ``user-synthetic-b`` in an active
pact, their first week locked on Sunday 2026-12-27 (``checkin_support``).
"""

from __future__ import annotations

import copy
from dataclasses import dataclass

from cotraining.app.trust.commands import AdminService, ReportService
from tests.app.checkin_support import CheckInWorld


@dataclass
class TrustWorld(CheckInWorld):
    """``CheckInWorld`` plus the report and admin services over the shared trust store."""

    def __post_init__(self) -> None:
        super().__post_init__()
        self.reports = ReportService(
            uow_factory=self.uow, clock=self.clock, ids=self.ids, settings=self.settings
        )
        self.admin = AdminService(
            uow_factory=self.uow, clock=self.clock, ids=self.ids, settings=self.settings
        )

    def everything(self) -> tuple[object, ...]:
        """Every in-memory table and the event count, to prove a refusal wrote nothing."""
        return (
            copy.deepcopy(self.trust_store.tables),
            copy.deepcopy(self.pact_store.tables),
            copy.deepcopy(self.planning_store.tables),
            copy.deepcopy(self.outbox.tables),
            len(self.events),
        )
