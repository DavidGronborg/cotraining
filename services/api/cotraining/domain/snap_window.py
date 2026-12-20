"""The window in which a triggered snap moment may be captured.

W0 exemplar: W2 ``dom-moment-draw`` absorbs or replaces it.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from cotraining.settings import Settings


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
