"""Quiet hours: when a push due inside the recipient's quiet window may go out (AC-7.3, A11, T22).

A message due inside the recipient's quiet hours, read in the recipient's own time zone, is held
until the window ends; a message due outside it goes at its due instant. The window is given in
minutes after local midnight (``Settings.quiet_hours_start_minute`` and ``_end_minute``,
22:00 to 07:00 by default, W5 decision 8), start inclusive and end exclusive; a start later than
the end spans midnight, and a start equal to the end means no quiet hours at all.

The zone arrives as a ``tzinfo`` argument and the instant as an argument: no clock, no random, no
tz database lookup. Wall times are built with ``cotraining.domain.zone_time.local_to_utc``, so a
release on a day with a DST change lands on the local wall time the window names (fold 0).

The per-trigger policy table is ``cotraining.domain.notify.POLICY`` (W12a, ``wp7-triggers-nudges``):
snap-now is ``exempt`` (never held), a partner's live snap is ``silent`` (never held, delivered
without sound inside the window, AC-7.3), every other trigger ``hold``. This module only takes the
policy a caller passes; ``in_quiet_window`` tells the drain whether a ``silent`` row goes silently.
"""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta, tzinfo
from enum import StrEnum

from cotraining.domain.zone_time import local_to_utc, require_aware

__all__ = ["MINUTES_PER_DAY", "QuietPolicy", "in_quiet_window", "release_at"]

_DAY = timedelta(days=1)
_MINUTE = timedelta(minutes=1)
MINUTES_PER_DAY = _DAY // _MINUTE


class QuietPolicy(StrEnum):
    """Whether quiet hours apply to a message."""

    hold = "hold"  # held until the quiet window ends
    exempt = "exempt"  # goes at its due instant, quiet hours or not
    silent = "silent"  # goes at its due instant, without sound inside the window (AC-7.3)


def _minute_of_day(local: datetime) -> int:
    """Minutes after local midnight of a local wall time, seconds dropped."""
    return (timedelta(hours=local.hour) + timedelta(minutes=local.minute)) // _MINUTE


def _wall_time(minute: int) -> time:
    return (datetime.min + timedelta(minutes=minute)).time()


def _check_minutes(start_minute: int, end_minute: int) -> None:
    for name, value in (("start_minute", start_minute), ("end_minute", end_minute)):
        if not 0 <= value < MINUTES_PER_DAY:
            raise ValueError(f"{name} must lie in [0, {MINUTES_PER_DAY})")


def _inside(minute: int, start_minute: int, end_minute: int) -> bool:
    if start_minute > end_minute:  # spans midnight
        return minute >= start_minute or minute < end_minute
    return start_minute <= minute < end_minute


def in_quiet_window(at: datetime, tz: tzinfo, *, start_minute: int, end_minute: int) -> bool:
    """Whether ``at`` falls inside the recipient's quiet window, read in ``tz``.

    ``at`` must be timezone-aware; an empty window (start equal to end) holds no instant.
    """
    require_aware(at, "at")
    _check_minutes(start_minute, end_minute)
    if start_minute == end_minute:
        return False
    return _inside(_minute_of_day(at.astimezone(UTC).astimezone(tz)), start_minute, end_minute)


def release_at(
    due: datetime,
    tz: tzinfo,
    *,
    start_minute: int,
    end_minute: int,
    policy: QuietPolicy,
) -> datetime:
    """The UTC instant a message due at ``due`` may be sent to a recipient living in ``tz``.

    ``due`` must be timezone-aware; each minute must lie in ``[0, MINUTES_PER_DAY)``. Outside the
    window, under ``exempt`` or ``silent``, or with an empty window, the answer is ``due`` itself
    (as UTC).
    """
    require_aware(due, "due")
    _check_minutes(start_minute, end_minute)
    due_utc = due.astimezone(UTC)
    if policy is not QuietPolicy.hold or start_minute == end_minute:
        return due_utc
    local = due_utc.astimezone(tz)
    minute = _minute_of_day(local)
    if not _inside(minute, start_minute, end_minute):
        return due_utc
    release_day = local.date()
    if start_minute > end_minute and minute >= start_minute:
        release_day = release_day + _DAY
    return local_to_utc(release_day, _wall_time(end_minute), tz)
