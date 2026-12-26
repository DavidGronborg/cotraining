"""Quiet hours: when a push due inside the recipient's quiet window may go out (AC-7.3, A11, T22).

A message due inside the recipient's quiet hours, read in the recipient's own time zone, is held
until the window ends; a message due outside it goes at its due instant. The window is given in
minutes after local midnight (``Settings.quiet_hours_start_minute`` and ``_end_minute``,
22:00 to 07:00 by default, W5 decision 8), start inclusive and end exclusive; a start later than
the end spans midnight, and a start equal to the end means no quiet hours at all.

The zone arrives as a ``tzinfo`` argument and the instant as an argument: no clock, no random, no
tz database lookup. Wall times are built with ``cotraining.domain.zone_time.local_to_utc``, so a
release on a day with a DST change lands on the local wall time the window names (fold 0).

The per-trigger policy table (snap-now is never held, a live snap is delivered silently) is W16's
(``wp7-triggers-nudges``); this module only takes the policy a caller passes.
"""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta, tzinfo
from enum import StrEnum

from cotraining.domain.zone_time import local_to_utc, require_aware

__all__ = ["MINUTES_PER_DAY", "QuietPolicy", "release_at"]

_DAY = timedelta(days=1)
_MINUTE = timedelta(minutes=1)
MINUTES_PER_DAY = _DAY // _MINUTE


class QuietPolicy(StrEnum):
    """Whether quiet hours apply to a message."""

    hold = "hold"  # held until the quiet window ends
    exempt = "exempt"  # goes at its due instant, quiet hours or not


def _minute_of_day(local: datetime) -> int:
    """Minutes after local midnight of a local wall time, seconds dropped."""
    return (timedelta(hours=local.hour) + timedelta(minutes=local.minute)) // _MINUTE


def _wall_time(minute: int) -> time:
    return (datetime.min + timedelta(minutes=minute)).time()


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
    window, under ``exempt``, or with an empty window, the answer is ``due`` itself (as UTC).
    """
    require_aware(due, "due")
    for name, value in (("start_minute", start_minute), ("end_minute", end_minute)):
        if not 0 <= value < MINUTES_PER_DAY:
            raise ValueError(f"{name} must lie in [0, {MINUTES_PER_DAY})")
    due_utc = due.astimezone(UTC)
    if policy is QuietPolicy.exempt or start_minute == end_minute:
        return due_utc
    local = due_utc.astimezone(tz)
    minute = _minute_of_day(local)
    spans_midnight = start_minute > end_minute
    if spans_midnight:
        inside = minute >= start_minute or minute < end_minute
    else:
        inside = start_minute <= minute < end_minute
    if not inside:
        return due_utc
    release_day = local.date()
    if spans_midnight and minute >= start_minute:
        release_day = release_day + _DAY
    return local_to_utc(release_day, _wall_time(end_minute), tz)
