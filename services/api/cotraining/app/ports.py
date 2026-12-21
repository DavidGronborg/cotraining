"""Ports the application layer depends on. Adapters implement them; tests use fakes.

The domain never imports these: it receives ``now`` and draws as plain arguments. The
production object graph (``cotraining.composition``, later) wires the system clock and a CSPRNG,
and a test will fail if it wires a seeded source (T7).
"""

from __future__ import annotations

from datetime import datetime
from types import TracebackType
from typing import TYPE_CHECKING, Protocol, Self

if TYPE_CHECKING:
    from cotraining.app.events import NewEvent


class Clock(Protocol):
    """The one source of the current time."""

    def now(self) -> datetime:
        """The current instant, timezone-aware, in UTC."""
        ...


class RandomSource(Protocol):
    """The one source of randomness."""

    def randbelow(self, n: int) -> int:
        """A uniformly drawn integer in ``[0, n)``."""
        ...


class UnitOfWork(Protocol):
    """One database transaction. ``cotraining.app.events.run_command`` owns its boundary.

    Leaving the ``async with`` block without ``commit`` rolls the transaction back. It reaches
    ``domain_events`` only: there is no accessor for projection writes yet. The first slice that
    writes a projection (``wp1-identity-api``, W3) adds one, as a port beside this one, over the
    same transaction (W2 decision 11).
    """

    async def __aenter__(self) -> Self: ...

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...

    async def append(self, event: NewEvent, occurred_at: datetime) -> int:
        """Write one ``domain_events`` row in this transaction; return its ``seq``."""
        ...

    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...
