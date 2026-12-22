"""An in-process sliding-window limiter on the injected clock (W3 decision 8).

Per process: each replica counts its own requests, so with ``n`` replicas a limit is ``n`` times
its setting. The infrastructure already allows two API replicas (``infra/main.bicep``); a shared
store is a handoff item before the limit is relied on (W3 decision 8, review F-m5).
"""

from __future__ import annotations

from collections import deque
from datetime import datetime, timedelta

from cotraining.app.ports import Clock


class SlidingWindowLimiter:
    """At most ``limit`` hits per key in any ``window``."""

    def __init__(self, clock: Clock, limit: int, window: timedelta) -> None:
        self._clock = clock
        self._limit = limit
        self._window = window
        self._hits: dict[str, deque[datetime]] = {}

    def _live(self, key: str) -> deque[datetime]:
        self.prune()
        now = self._clock.now()
        hits = self._hits.setdefault(key, deque())
        while hits and hits[0] <= now - self._window:
            hits.popleft()
        return hits

    def allow(self, key: str) -> bool:
        """Record a hit for ``key``; false (and not counted) once the limit is reached."""
        hits = self._live(key)
        if len(hits) >= self._limit:
            return False
        hits.append(self._clock.now())
        return True

    def exhausted(self, key: str) -> bool:
        """Whether ``key`` has reached the limit inside the window; records nothing."""
        return len(self._live(key)) >= self._limit

    def prune(self) -> None:
        """Forget keys with no hit inside the window, so memory tracks recent traffic only."""
        cutoff = self._clock.now() - self._window
        for key in [k for k, v in self._hits.items() if not v or v[-1] <= cutoff]:
            del self._hits[key]
