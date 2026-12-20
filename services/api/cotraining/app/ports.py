"""Ports the application layer depends on. Adapters implement them; tests use fakes.

The domain never imports these: it receives ``now`` and draws as plain arguments. The
production object graph (``cotraining.composition``, later) wires the system clock and a CSPRNG,
and a test will fail if it wires a seeded source (T7).
"""

from __future__ import annotations

from datetime import datetime
from typing import Protocol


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
