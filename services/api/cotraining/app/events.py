"""One command, exactly one event, in the command's own transaction (AC-X2, ARCHITECTURE 2.2).

Every state change runs through ``run_command``: the handler does its work while the unit of
work is open and returns its result and the one ``NewEvent``. Projection writes in the same
transaction (AC-X2) have no path yet: the handler's view exposes no connection. The first slice
that writes a projection (``wp1-identity-api``, W3) adds a projection port beside ``UnitOfWork``
(W2 decision 11). The helper stamps the event with the injected clock, appends it and commits. A
handler that returns no event, appends one itself, or commits or rolls back itself raises
``EventCountError``, and the transaction rolls back; so does any exception.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from types import TracebackType
from typing import Self
from uuid import UUID

from cotraining.app.ports import Clock, UnitOfWork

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
    """The unit of work as a handler sees it: appends are counted, the boundary is the helper's."""

    def __init__(self) -> None:
        self.appended = 0
        self.ended = False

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
        view = _HandlerView()
        try:
            result, event = await handler(view)
            if view.appended or view.ended:
                raise EventCountError("the handler wrote an event or ended the transaction itself")
            if not isinstance(event, NewEvent):
                raise EventCountError(
                    "a command writes exactly one event; the handler returned none"
                )
            seq = await uow.append(event, occurred_at)
            await uow.commit()
        except BaseException:
            await uow.rollback()
            raise
    return result, seq
