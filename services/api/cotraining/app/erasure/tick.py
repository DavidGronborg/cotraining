"""The completion phase of account deletion: the tick's erasure step (W10, AC-9.2, ADR-05).

Each beat takes up to ``erasure_batch`` requests that are ``open`` or ``held`` and at least
``erasure_settle_seconds`` old (a call that passed the access check just before the request
committed lands first), the one looked at longest ago first and open before held, and asks the
``LegalHold`` port about each user. A held user's request is marked ``held`` and left
untouched; the next beat asks again (W10 decision 4: any hold on the user defers the whole
completion, GDPR Art. 17(3)(e)). Otherwise one ``run_command`` as ``ct_erasure`` re-reads the
request under a row lock (``FOR UPDATE SKIP LOCKED``), anonymises the user (``ErasureStore``:
events get a fresh per-erasure tombstone id as actor and lose every payload value equal to the
user's id; rows are deleted and text cleared per ``model.PERSONAL_DATA_MAP``), marks the request
``done`` and writes one event, ``user_erased``, whose actor is the tombstone and whose payload is
empty. While the user still sits in an active or paused pact (the request's leave runs first; a
renewal of a completed pact refuses a member whose deletion is requested, and a pending pact
cannot block, rework round 3, F-M3) the unit writes nothing and the request counts as
``blocked``; the next beat asks again (rework round 2, F-M2). Where the user verified a session,
the cleared ``game_facts.verifier_id`` changes the XP and badges, so the pacts' and users'
projections are rebuilt in the same transaction through the projector's own rebuild, and they
stay what a replay gives (AC-6.6). The tombstone id is never stored anywhere else.

Before the commit the user's export files are deleted from the ``ExportSink``, one key at a time,
and only the rows of the files that went are deleted; a key whose delete failed, or every key
when this tick has no sink, keeps its row, which retention expires with its file later (rework
round 2, F-M3): the completion leaves no zip that no row names. (A failed export commit after the
sink write is ``ExportService``'s case, which deletes its file best-effort, F-m1.)

A request the beat does not complete (held, or blocked) gets ``checked_at`` = now, so it moves to
the back of the queue and no group of waiting requests starves the rest (F-M5; F-m7, review of
round 2: open and held rotate together). Marking a
request ``held`` or checked is bookkeeping, like the outbox drain's: it writes no event, so the
event store never records that a hold exists (W10 decision 6). A second run finds the request
``done`` and changes nothing (AC-X3).

A request whose hold question or completion raises anything else (a SQL error, a constraint, a
rebuild error) is rolled back, counted in ``failures`` by its exception class only, and also gets
``checked_at``, so it moves to the back and the requests behind it still run this beat (review of
round 2, F-M1); if that bookkeeping write fails too, its class is counted as well and the beat
goes on (rework round 3, F-m10). A blocked request already past ``due_at`` is counted
``overdue``, so the tick line shows the miss (F-m2).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import datetime, timedelta
from uuid import UUID

from cotraining.app.erasure.model import ErasureCounts, ErasureStatus
from cotraining.app.events import NewEvent, run_command
from cotraining.app.ports import (
    Clock,
    ErasureResult,
    ExportSink,
    IdSource,
    LegalHold,
    UnitOfWork,
)
from cotraining.app.stats.projector import rebuild_pact, rebuild_user, users_of
from cotraining.settings import Settings

USER_ERASED = "user_erased"


class _Gone(Exception):
    """The request is done or another unit holds it: roll back, write nothing."""


class _Blocked(Exception):
    """The user still sits in a pact that has not ended: roll back, write nothing (F-M2)."""


class ErasureTick:
    """The tick's erasure step, over a unit of work whose login is ``ct_erasure``."""

    def __init__(
        self,
        *,
        uow_factory: Callable[[], UnitOfWork],
        clock: Clock,
        ids: IdSource,
        settings: Settings,
        legal_hold: LegalHold,
        exports: ExportSink | None,
    ) -> None:
        self._uow_factory = uow_factory
        self._clock = clock
        self._ids = ids
        self._settings = settings
        self._hold = legal_hold
        self._exports = exports

    async def complete_due(self) -> ErasureCounts:
        """Complete every settled request no hold and no open pact defers; return the counts."""
        now = self._clock.now()
        settled_before = now - timedelta(seconds=self._settings.erasure_settle_seconds)
        async with self._uow_factory() as uow:
            pending = await uow.erasure.pending_requests(
                self._settings.erasure_batch, settled_before
            )
        done = held = blocked = overdue = kept = 0
        errors: list[str] = []
        failures: list[str] = []
        for request in pending:
            try:
                if await self._hold.user_held(request.user_id):
                    first = request.status != ErasureStatus.HELD.value
                    await self._mark_waiting(request.id, now, held=first)
                    held += 1
                    continue
                try:
                    result = await self._complete(request.id, errors)
                except _Blocked:
                    await self._mark_waiting(request.id, now, held=False)
                    blocked += 1
                    if request.due_at <= now:
                        overdue += 1  # the user's 30 days have passed while a pact blocks it
                    continue
            except Exception as exc:  # one failing request never stops the ones behind it
                failures.append(type(exc).__name__)
                try:
                    await self._mark_waiting(request.id, now, held=False)
                except Exception as mark_exc:  # the bookkeeping failed too: the beat goes on
                    failures.append(type(mark_exc).__name__)
                continue
            if result is None:
                continue
            done += 1
            kept += result.exports_kept
        return ErasureCounts(
            done=done,
            held=held,
            blocked=blocked,
            exports_kept=kept,
            export_errors=tuple(errors),
            overdue=overdue,
            failures=tuple(failures),
        )

    async def _mark_waiting(self, request_id: UUID, now: datetime, *, held: bool) -> None:
        """Bookkeeping, no event: mark the request ``held`` when asked, and checked at ``now``."""
        async with self._uow_factory() as uow:
            if held:
                await uow.erasure.mark_held(request_id)
            await uow.erasure.mark_checked(request_id, now)
            await uow.commit()

    async def _delete_files(self, keys: Sequence[str], errors: list[str]) -> list[str]:
        """Delete each export file through the sink; return the keys that went. A failed key is
        recorded by its exception's class only and does not stop the rest (F-M3)."""
        if self._exports is None:
            return []  # no sink on this tick: every row stays, retention expires it later
        deleted: list[str] = []
        for key in keys:
            try:
                await self._exports.delete(key)
            except Exception as exc:  # one failed file keeps its row; the others go on
                errors.append(type(exc).__name__)
                continue
            deleted.append(key)
        return deleted

    async def _complete(self, request_id: UUID, errors: list[str]) -> ErasureResult | None:
        """Anonymise one user in one transaction with its one event; ``None`` when gone; raises
        ``_Blocked`` while the user still sits in an active or paused pact."""

        async def handler(uow: UnitOfWork) -> tuple[ErasureResult, NewEvent]:
            now = self._clock.now()
            store = uow.erasure
            request = await store.claim(request_id)
            if request is None or request.status == ErasureStatus.DONE.value:
                raise _Gone
            if await store.open_pacts(request.user_id):
                raise _Blocked
            # The replay lock (shared) before any projection input changes: a replay holding it
            # cannot re-insert a fact naming the erased verifier after the clear (F-m3).
            await uow.stats.lock_projection()
            # The files first, then only their rows (F-M3, F-m9).
            deleted = await self._delete_files(await store.export_keys(request.user_id), errors)
            tombstone = self._ids.new_id()
            result = await store.erase_user(request.user_id, tombstone, now, deleted)
            await _rebuild(uow, result, request.user_id)
            await store.complete(request.id, now)
            return result, NewEvent(type=USER_ERASED, pact_id=None, actor_id=tombstone, payload={})

        try:
            result, _ = await run_command(self._uow_factory, self._clock, handler)
        except _Gone:
            return None
        return result


async def _rebuild(uow: UnitOfWork, result: ErasureResult, user_id: UUID) -> None:
    """Rebuild the projections the cleared verifier changed, as the live hook and the replay do
    (lock order: the replay lock, which the handler took, each pact, then each user in id order),
    so the stored rows stay what a replay of the anonymised events gives (AC-6.6)."""
    if not result.pacts:
        return
    stats = uow.stats  # the handler took ``lock_projection`` before ``erase_user`` (F-m3)
    users = {str(user_id)}
    for pact_id in result.pacts:
        await stats.lock_pact(str(pact_id))
        await rebuild_pact(stats, str(pact_id))
        for fact in await stats.facts_for_pact(str(pact_id)):
            users.update(users_of(fact))
    for user in sorted(users):
        await rebuild_user(stats, user)
