"""Who may follow a pact or a session on the live channel (W14e, wp4-live-channel; AC-X7, T5).

The same rule as the HTTP routes, with the block test the pair chat adds: a person may follow a
pact while they are a current member of it and no block stands between them and the other member
(``cotraining.app.chat.commands._access``: the blocker has left, the blocked person is still a
member and is refused through ``TrustStore.blocked_between``), and a session while
``PlanningService.can_see_session`` answers yes (``require_session_member``: their own session,
or the partner's once the week has locked) and the same block test holds on its pact. Every
refusal is ``False`` or ``None``, never a cause: the socket answers one ``not_found`` frame for a
missing id, a non-member, an unlocked partner session and a blocked pair alike.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol
from uuid import UUID

from cotraining.app.ports import UnitOfWork


class SessionVisibility(Protocol):
    """``PlanningService.can_see_session``: the session-membership question (AC-X7)."""

    async def can_see_session(self, user_id: UUID, session_id: UUID) -> bool: ...


class AccessGate(Protocol):
    """``IdentityService.access_open``: false once the user's erasure is requested."""

    async def access_open(self, user_id: UUID) -> bool: ...


class LiveAccess:
    """The live channel's access questions over read-only units of work."""

    def __init__(
        self,
        uow_factory: Callable[[], UnitOfWork],
        planning: SessionVisibility,
        identity: AccessGate,
    ) -> None:
        self._uow_factory = uow_factory
        self._planning = planning
        self._identity = identity

    async def user_open(self, user_id: UUID) -> bool:
        """Whether the user may still hold a socket (an erasure request closes it)."""
        return await self._identity.access_open(user_id)

    @staticmethod
    async def _follows(uow: UnitOfWork, user_id: UUID, pact_id: UUID) -> bool:
        pacts = uow.pacts
        if await pacts.get_pact(pact_id) is None:
            return False
        if await pacts.find_membership(pact_id, user_id) is None:
            return False
        partners = [m.user_id for m in await pacts.members(pact_id) if m.user_id != user_id]
        for partner in partners:
            if await uow.trust.blocked_between(user_id, partner):
                return False
        return True

    async def can_follow_pact(self, user_id: UUID, pact_id: UUID) -> bool:
        """A current member with no block between them and the other member."""
        async with self._uow_factory() as uow:
            return await self._follows(uow, user_id, pact_id)

    async def session_pact(self, user_id: UUID, session_id: UUID) -> UUID | None:
        """The pact of a session the user may follow; ``None`` when they may not."""
        if not await self._planning.can_see_session(user_id, session_id):
            return None
        async with self._uow_factory() as uow:
            session = await uow.planning.session(session_id)
            week = None if session is None else await uow.planning.get_week(session.pact_week_id)
            if week is None or not await self._follows(uow, user_id, week.pact_id):
                return None
            return week.pact_id
