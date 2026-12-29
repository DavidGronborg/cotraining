"""A wired ``PactService`` on the fakes, sharing ``World``'s clock, ids, events and identities."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from cotraining.app.identity.model import Provider
from cotraining.app.pact.commands import PactService
from cotraining.app.pact.model import PactView
from tests.app.identity_support import World
from tests.fakes import (
    FakeLiveSessions,
    FakeUnitOfWork,
    InMemoryPactStore,
    InMemoryTrustStore,
)

TZ = "Europe/Copenhagen"


@dataclass
class PactWorld(World):
    """``World`` plus the pact store, a live-session probe and the pact service."""

    pact_store: InMemoryPactStore = field(default_factory=InMemoryPactStore)
    live: FakeLiveSessions = field(default_factory=FakeLiveSessions)
    trust_store: InMemoryTrustStore = field(default_factory=InMemoryTrustStore)

    def __post_init__(self) -> None:
        super().__post_init__()
        self.pacts = PactService(
            uow_factory=self.uow,
            clock=self.clock,
            ids=self.ids,
            settings=self.settings,
            live_sessions=self.live,
        )

    def uow(self) -> FakeUnitOfWork:
        return FakeUnitOfWork(
            identity=self.store, log=self.events, pacts=self.pact_store, trust=self.trust_store
        )

    async def user(self, name: str, *, timezone: str = TZ) -> uuid.UUID:
        """Sign a synthetic user up with Apple and give them a display name."""
        credential = self.provider_credential("apple", f"sub-synthetic-{name}")
        pair = await self.service.sign_in_with_provider(
            Provider.APPLE,
            credential,
            "n",
            age_confirmed_16_plus=True,
            timezone=timezone,
            locale="da",
        )
        user_id = self.access.verify(pair.access)
        await self.service.update_profile(user_id, display_name=f"user-synthetic-{name}")
        return user_id

    async def joined(self, a: uuid.UUID, b: uuid.UUID, *, length_weeks: int = 4) -> PactView:
        """A pending pact that ``a`` created and ``b`` joined through an invite."""
        pact = await self.pacts.create(a, length_weeks, "forfeit-synthetic: buy the coffee")
        invite = await self.pacts.issue_invite(a, pact.id)
        return await self.pacts.accept_invite(b, invite.code)

    async def active(self, a: uuid.UUID, b: uuid.UUID, *, length_weeks: int = 4) -> PactView:
        pact = await self.joined(a, b, length_weeks=length_weeks)
        await self.pacts.sign(a, pact.id, 3)
        return await self.pacts.sign(b, pact.id, 2)

    def pact_events(self) -> list[str]:
        return [e.type for e in self.events if e.pact_id is not None]
