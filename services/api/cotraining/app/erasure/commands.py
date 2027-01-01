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

Once the request is recorded the user's blobs are erased a second time (W14a wp4-media-pipeline,
rework round 2, F-C1): a media job run that wrote a rendition after the first erase and made its
snap ``ready`` before ``erasure_requested_at`` committed leaves nothing behind; from that commit on
the media job refuses the owner and deletes what it wrote itself. That second erase is
best-effort (rework round 1 on the W14c base, F-m8): when it raises, the class is logged and the
committed request's id is answered, because a 500 would send the caller's retry into the open
request. No later step erases them: the completion step only marks the user's snap rows
``erased`` and clears their blob names (W14a item 12), so a rendition that raced the first erase
outlives a raising second erase until the 90-day ``proofs`` lifecycle rule; an accepted
residual, W14a item 20.
"""

from __future__ import annotations

import logging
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

_log = logging.getLogger(__name__)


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
        """Leave the pacts, erase the blobs, record the request and cut the user's access, then
        erase the blobs again; return the request's id. A concurrent second call answers the
        open request's id (F-m8). The second erase is best-effort: one that raises is logged by
        its class and the request id is still answered, since the request is committed and a retry
        would only reach the open request; the residual is W14a item 20's (F-m8, F-m1)."""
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
        try:  # after the commit: the media job race (F-C1)
            await self._blobs.erase_user_blobs(user_id)
        except Exception as exc:  # best-effort: committed; no later erase (W14a item 20)
            _log.warning("erasure: second blob erase failed: %s", type(exc).__name__)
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
