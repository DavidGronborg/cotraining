"""The production random source: the operating system's CSPRNG through ``secrets`` (TECH-SPEC
ADR-01, "pure function, CSPRNG"; T7).

``cotraining.composition`` wires it into ``CheckInService``, whose Start draws the session's snap
moments with ``cotraining.domain.moment_draw.draw_moments`` (W12a, wp4-session-start-draw). It is
the only place the graph gets randomness for the draw; tests inject ``tests.fakes.SeededRandom``,
which composition never wires. It lives under ``cotraining.adapters``, outside the scan's domain
roots: the domain itself imports no random module (AC-X4, ``tools/scan.py`` CR001).
"""

from __future__ import annotations

import secrets


class SystemRandom:
    """Implements ``cotraining.app.ports.RandomSource`` over ``secrets.randbelow``."""

    def randbelow(self, n: int) -> int:
        """A uniformly drawn integer in ``[0, n)`` from the CSPRNG."""
        return secrets.randbelow(n)
