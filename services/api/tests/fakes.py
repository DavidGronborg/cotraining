"""Test-only fakes for the application ports. Never imported by ``cotraining``."""

from __future__ import annotations

import random
from datetime import UTC, datetime
from types import TracebackType
from typing import TYPE_CHECKING, Self

if TYPE_CHECKING:
    from cotraining.app.events import NewEvent


class FixedClock:
    """A clock that always returns the instant it was given."""

    def __init__(self, at: datetime) -> None:
        if at.tzinfo is None:
            raise ValueError("FixedClock needs a timezone-aware datetime")
        self._at = at.astimezone(UTC)

    def now(self) -> datetime:
        return self._at


class SeededRandom:
    """A reproducible random source for tests; composition must never wire it (T7)."""

    def __init__(self, seed: int) -> None:
        self._rng = random.Random(seed)  # noqa: S311 - test-only, reproducibility is the point

    def randbelow(self, n: int) -> int:
        return self._rng.randrange(n)


class FakeUnitOfWork:
    """Records what ``run_command`` does with a unit of work; no database."""

    def __init__(self) -> None:
        self.appended: list[tuple[NewEvent, datetime]] = []
        self.committed = False
        self.rolled_back = False
        self.entered = False
        self.exited = False
        self._next_seq = 1

    async def __aenter__(self) -> Self:
        self.entered = True
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.exited = True
        if not self.committed:
            self.rolled_back = True

    async def append(self, event: NewEvent, occurred_at: datetime) -> int:
        self.appended.append((event, occurred_at))
        seq = self._next_seq
        self._next_seq += 1
        return seq

    async def commit(self) -> None:
        self.committed = True

    async def rollback(self) -> None:
        self.rolled_back = True
