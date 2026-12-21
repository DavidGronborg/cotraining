"""Snap-moment timing: the AC-4.6 draw at Start and the AC-4.7 capture window.

``draw_moments`` draws a session's snap moments as ``fire_at`` instants (TECH-SPEC ADR-01) from an
injected random source: a count from ``snaps_per_session_min`` to ``snaps_per_session_max``, every
moment at least ``snap_edge_margin_minutes`` inside both ends of the planned session and at least
``snap_min_gap_minutes`` apart. A session too short for the drawn count gets as many as fit; one
that cannot fit ``snaps_per_session_min`` is refused with ``SessionTooShort``.

This module absorbed W0's ``snap_window`` exemplar (W0 decision 10): ``window_end`` and
``in_window`` moved here unchanged.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Protocol

from cotraining.settings import Settings


class RandomBelow(Protocol):
    """The one call the draw needs from a random source (``app.ports.RandomSource`` fits it)."""

    def randbelow(self, n: int) -> int: ...


class SessionTooShort(Exception):
    """The planned session cannot fit ``snaps_per_session_min`` moments; Start is refused.

    The message carries counts only, never an instant: a moment's time stays secret (AC-4.6).
    """

    def __init__(self, fits: int, minimum: int) -> None:
        self.fits = fits
        self.minimum = minimum
        super().__init__(f"session fits {fits} moments, needs at least {minimum}")


def _require_aware(value: datetime, name: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be timezone-aware")


def window_end(trigger_at: datetime, settings: Settings) -> datetime:
    """The instant the capture window closes: the trigger plus ``snap_window_seconds``."""
    _require_aware(trigger_at, "trigger_at")
    return trigger_at + timedelta(seconds=settings.snap_window_seconds)


def in_window(now: datetime, trigger_at: datetime, settings: Settings) -> bool:
    """Whether ``now`` lies in ``[trigger_at, window_end)``."""
    _require_aware(now, "now")
    _require_aware(trigger_at, "trigger_at")
    return trigger_at <= now < window_end(trigger_at, settings)


def draw_moments(
    source: RandomBelow, started_at: datetime, planned_minutes: int, settings: Settings
) -> tuple[datetime, ...]:
    """Draw the session's snap moments, in order, at one-second granularity, as UTC instants.

    ``started_at`` is normalised to UTC first, so margins and gap hold in absolute time even
    when its zone changes offset during the session. The count is drawn uniformly from
    ``[min, max]`` and clamped to what fits. Placement is uniform over valid placements: a
    ``count``-subset of ``range(slack + count)`` is drawn without replacement (Floyd's
    algorithm, ``count`` random calls), sorted, and element ``i`` moves ``i`` seconds back and
    ``i`` gaps forward. That maps the subsets one to one onto the valid placements, so every
    pair keeps the gap and the last moment keeps the end margin without a rejection loop.
    """
    _require_aware(started_at, "started_at")
    start = started_at.astimezone(UTC)
    if planned_minutes <= 0:
        raise ValueError("planned_minutes must be positive")
    low = settings.snaps_per_session_min
    high = settings.snaps_per_session_max
    if low < 1 or low > high:
        raise ValueError("snaps_per_session_min must be at least 1 and at most the maximum")
    if settings.snap_min_gap_minutes <= 0:
        raise ValueError("snap_min_gap_minutes must be positive")
    if settings.snap_edge_margin_minutes < 0:
        raise ValueError("snap_edge_margin_minutes must not be negative")

    second = timedelta(seconds=1)
    margin = timedelta(minutes=settings.snap_edge_margin_minutes)
    gap_s = timedelta(minutes=settings.snap_min_gap_minutes) // second
    span_s = (timedelta(minutes=planned_minutes) - margin - margin) // second

    fit = span_s // gap_s + 1 if span_s >= 0 else 0
    if fit < low:
        raise SessionTooShort(fit, low)

    wanted = low + source.randbelow(high - low + 1)
    count = min(wanted, fit)
    slack = span_s - (count - 1) * gap_s
    chosen: set[int] = set()
    for top in range(slack, slack + count):
        pick = source.randbelow(top + 1)
        chosen.add(top if pick in chosen else pick)
    return tuple(
        start + margin + (c - i + i * gap_s) * second for i, c in enumerate(sorted(chosen))
    )
