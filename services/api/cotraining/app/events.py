"""One command, exactly one event, in the command's own transaction (AC-X2, ARCHITECTURE 2.2).

Every state change runs through ``run_command``: the handler does its work while the unit of
work is open and returns its result and the one ``NewEvent``. Projection writes go through the
view's projection ports (``identity``, W3 decision 1; ``pacts``, W4; ``outbox``, W5 decision 1;
``planning``, W6; ``erasure`` and ``exports``, W10; ``nudges``, W12a),
which the view forwards from the unit of work, so they share the command's transaction (AC-X2,
W2 decision 11). An outbox message is such a projection write, never a second event. The helper
stamps the event with the injected clock, appends it and commits. A handler that returns no
event, appends one itself, or commits or rolls back itself raises ``EventCountError``, and the
transaction rolls back; so does any exception, projection writes included. After the append and
before the commit, ``cotraining.app.stats.projector.project`` feeds the game projections from the
event in the same transaction (W7, wp6-projections-stats-api); a handler never touches them.
Then ``cotraining.app.live.signals.publish`` queues the live channel's ``pg_notify`` from the same
event (W14e, wp4-live-channel), delivered on commit only; a handler's ``notify`` is refused.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from types import TracebackType
from typing import Self
from uuid import UUID

from cotraining.app.live.signals import publish
from cotraining.app.ports import (
    ChatStore,
    Clock,
    ErasureStore,
    ExportStore,
    IdentityStore,
    NudgeStore,
    OutboxStore,
    PactStore,
    PlanningStore,
    SnapMomentStore,
    SnapStore,
    StatsStore,
    TrustStore,
    UnitOfWork,
)
from cotraining.app.stats.projector import project

type JsonValue = str | int | float | bool | None | list[JsonValue] | dict[str, JsonValue]


@dataclass(frozen=True, slots=True)
class NewEvent:
    """An event before it is written. The payload carries ids, never names or free text."""

    type: str
    pact_id: UUID | None
    actor_id: UUID | None
    payload: Mapping[str, JsonValue]


class EventCountError(RuntimeError):
    """A command tried to write other than exactly one event, or to end its own transaction."""


class _HandlerView:
    """The unit of work as a handler sees it: appends are counted, the boundary is the helper's.

    It forwards the projection ports only; ``append``, ``commit``, ``rollback`` and ``notify``
    (W14e) are refused.
    """

    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow
        self.appended = 0
        self.ended = False

    @property
    def identity(self) -> IdentityStore:
        return self._uow.identity

    @property
    def pacts(self) -> PactStore:
        return self._uow.pacts

    @property
    def outbox(self) -> OutboxStore:
        return self._uow.outbox

    @property
    def planning(self) -> PlanningStore:
        return self._uow.planning

    @property
    def stats(self) -> StatsStore:
        return self._uow.stats  # the forfeit ledger's settle (W7); facts are run_command's

    @property
    def trust(self) -> TrustStore:
        return self._uow.trust  # reports, blocks and legal holds (W10)

    @property
    def erasure(self) -> ErasureStore:
        return self._uow.erasure

    @property
    def exports(self) -> ExportStore:
        return self._uow.exports

    @property
    def nudges(self) -> NudgeStore:
        return self._uow.nudges  # nudges and call-outs (W12a)

    @property
    def chat(self) -> ChatStore:
        return self._uow.chat  # the pair chat's timeline items (W12a)

    @property
    def snap_moments(self) -> SnapMomentStore:
        return self._uow.snap_moments  # the draw at Start (W12a), write-only

    @property
    def snaps(self) -> SnapStore:
        return self._uow.snaps  # the stored snaps' intent and completion (W14a)

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        return None

    async def append(self, event: NewEvent, occurred_at: datetime) -> int:
        self.appended += 1
        raise EventCountError("a handler returns its event; run_command appends it")

    async def commit(self) -> None:
        self.ended = True
        raise EventCountError("run_command commits; a handler never ends its transaction")

    async def rollback(self) -> None:
        self.ended = True
        raise EventCountError("run_command rolls back; a handler never ends its transaction")

    async def notify(self, channel: str, payload: str) -> None:
        self.ended = True
        raise EventCountError("run_command publishes the live channel; a handler never notifies")


async def run_command[T](
    uow_factory: Callable[[], UnitOfWork],
    clock: Clock,
    handler: Callable[[UnitOfWork], Awaitable[tuple[T, NewEvent]]],
) -> tuple[T, int]:
    """Run ``handler`` in one transaction that writes exactly its one event; return result, seq."""
    occurred_at = clock.now()
    if occurred_at.tzinfo is None or occurred_at.utcoffset() is None:
        raise ValueError("the clock must return a timezone-aware datetime")
    async with uow_factory() as uow:
        view = _HandlerView(uow)
        try:
            result, event = await handler(view)
            if view.appended or view.ended:
                raise EventCountError("the handler wrote an event or ended the transaction itself")
            if not isinstance(event, NewEvent):
                raise EventCountError(
                    "a command writes exactly one event; the handler returned none"
                )
            seq = await uow.append(event, occurred_at)
            await project(uow, event, seq, occurred_at)
            await publish(uow, event)
            await uow.commit()
        except BaseException:
            await uow.rollback()
            raise
    return result, seq
