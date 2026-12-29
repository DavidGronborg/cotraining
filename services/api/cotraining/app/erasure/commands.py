"""The request phase of account deletion: ``DELETE /v1/me`` (W10, AC-9.2).

First, each as its own command with its own event, the user leaves every pact that has not
ended, through the pact's own ``leave`` rule (the partner's pact ends, THREAT-MODEL T3); and the
user's blobs are erased at once through the ``BlobEraser`` port. Only then one ``run_command``,
one event ``user_erasure_requested``: the request row (completion due within
``erasure_completion_days``), ``users.erasure_requested_at`` (sign-in, refresh and every
authenticated route refuse the user from then on, ``http.deps.current_user``), every refresh
token revoked and every device deleted. A leave that fails for any reason but the pact's own
refusal propagates before the request exists: the user keeps access and asks again, so nothing is
left half done that no one can retry (rework round 2, F-M2). Both follow-ups are idempotent; a
second request answers the open request's id, and so does a concurrent second call that loses
the insert race (``ErasureRequestTaken``, review of round 2, F-m8). Runs as ``ct_api``; the
anonymisation is the tick's ``ErasureTick`` as ``ct_erasure`` (ADR-05), which also waits while an
active or paused pact still holds the user (a pending one never blocks, rework round 3).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import timedelta
from uuid import UUID

from cotraining.app.erasure.model import ErasureStatus
from cotraining.app.events import NewEvent, run_command
from cotraining.app.identity.model import NotFound
from cotraining.app.pact.commands import PactService
from cotraining.app.pact.model import PactConflict, PactNotFound
from cotraining.app.ports import (
    BlobEraser,
    Clock,
    ErasureRequestRecord,
    ErasureRequestTaken,
    IdSource,
    UnitOfWork,
)
from cotraining.domain.pact import TERMINAL
from cotraining.settings import Settings

USER_ERASURE_REQUESTED = "user_erasure_requested"

_TERMINAL = frozenset(status.value for status in TERMINAL)


class _AlreadyRequested(Exception):
    """Raised inside the handler when the user has an open request: roll back, no event."""

    def __init__(self, request_id: UUID) -> None:
        super().__init__("an erasure request is already open")
        self.request_id = request_id


class ErasureService:
    """``DELETE /v1/me`` over the ports."""

    def __init__(
        self,
        *,
        uow_factory: Callable[[], UnitOfWork],
        clock: Clock,
        ids: IdSource,
        settings: Settings,
        pacts: PactService,
        blobs: BlobEraser,
    ) -> None:
        self._uow_factory = uow_factory
        self._clock = clock
        self._ids = ids
        self._settings = settings
        self._pacts = pacts
        self._blobs = blobs

    async def request_erasure(self, user_id: UUID) -> UUID:
        """Leave the pacts, erase the blobs, then record the request and cut the user's access;
        return the request's id. A concurrent second call answers the open request's id (F-m8)."""
        async with self._uow_factory() as uow:
            if await uow.identity.get_user(user_id) is None:
                raise NotFound
        await self._leave_pacts(user_id)
        await self._blobs.erase_user_blobs(user_id)
        request_id = self._ids.new_id()

        async def handler(uow: UnitOfWork) -> tuple[UUID, NewEvent]:
            now = self._clock.now()
            if await uow.identity.get_user(user_id) is None:
                raise NotFound
            store = uow.erasure
            existing = await store.open_request(user_id)
            if existing is not None:
                raise _AlreadyRequested(existing.id)
            await store.insert_request(
                ErasureRequestRecord(
                    id=request_id,
                    user_id=user_id,
                    requested_at=now,
                    due_at=now + timedelta(days=self._settings.erasure_completion_days),
                    status=ErasureStatus.OPEN.value,
                )
            )
            await store.mark_requested(user_id, now)
            await store.revoke_all_refresh(user_id, now)
            await store.delete_devices(user_id)
            # Never the request id: it would tie the tombstoned events to the user row.
            event = NewEvent(
                type=USER_ERASURE_REQUESTED,
                pact_id=None,
                actor_id=user_id,
                payload={"user_id": str(user_id)},
            )
            return request_id, event

        try:
            answered, _ = await run_command(self._uow_factory, self._clock, handler)
        except _AlreadyRequested as already:
            answered = already.request_id
        except ErasureRequestTaken:
            # A concurrent call inserted first; this command rolled back. Answer its request.
            async with self._uow_factory() as uow:
                found = await uow.erasure.open_request(user_id)
            if found is None:
                raise
            answered = found.id
        return answered

    async def _leave_pacts(self, user_id: UUID) -> None:
        """Leave every pact that has not ended, one command each; a refusal skips that pact."""
        async with self._uow_factory() as uow:
            pacts = await uow.pacts.list_pacts_for(user_id)
        for pact in pacts:
            if pact.status in _TERMINAL:
                continue
            try:
                await self._pacts.leave(user_id, pact.id)
            except (PactConflict, PactNotFound):
                continue  # the pact's rule refused (or it went away): nothing to leave
