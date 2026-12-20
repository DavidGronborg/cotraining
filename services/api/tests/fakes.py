"""Test-only fakes for the application ports. Never imported by ``cotraining``."""

from __future__ import annotations

import random
from datetime import UTC, datetime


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
