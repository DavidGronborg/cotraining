"""Test-only rule-based time zones. Never imported by ``cotraining``.

The project environment has no tz database
(docs/DECISIONS.md, W2 decisions for slice dom-time-rules, decision 1),
so ``ZoneInfo`` cannot resolve a key there. These zones mirror the
IANA rules of Europe/Copenhagen, Asia/Kolkata and Australia/Adelaide for 2025-2029 and drive the
same ``datetime`` machinery ``ZoneInfo`` does: ``utcoffset`` honouring PEP 495 ``fold`` and an
explicit ``fromutc``. ``test_zones.py`` compares them with ``ZoneInfo`` wherever tz data exists.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta, tzinfo

Transitions = Callable[[int], tuple[datetime, datetime]]
"""A year's daylight start and end as naive UTC instants."""

_ZERO = timedelta(0)


def _last_sunday(year: int, month: int) -> date:
    following = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    last = following - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - 6) % 7)


def _first_sunday(year: int, month: int) -> date:
    first = date(year, month, 1)
    return first + timedelta(days=(6 - first.weekday()) % 7)


def _eu_transitions(year: int) -> tuple[datetime, datetime]:
    """EU rule: last Sunday of March 01:00 UTC to last Sunday of October 01:00 UTC."""
    start = datetime.combine(_last_sunday(year, 3), datetime.min.time()) + timedelta(hours=1)
    end = datetime.combine(_last_sunday(year, 10), datetime.min.time()) + timedelta(hours=1)
    return start, end


def _adelaide_transitions(year: int) -> tuple[datetime, datetime]:
    """South Australia: daylight from the first Sunday of October 02:00 standard (+09:30) to
    the first Sunday of April 03:00 daylight (+10:30); both are 16:30 UTC the day before."""
    start = datetime.combine(_first_sunday(year, 10), datetime.min.time()) - timedelta(
        hours=7, minutes=30
    )
    end = datetime.combine(_first_sunday(year, 4), datetime.min.time()) - timedelta(
        hours=7, minutes=30
    )
    return start, end


class RuleZone(tzinfo):
    """A zone with a standard offset and, optionally, one daylight period a year."""

    def __init__(
        self,
        name: str,
        standard: timedelta,
        daylight: timedelta | None = None,
        transitions: Transitions | None = None,
    ) -> None:
        if (daylight is None) != (transitions is None):
            raise ValueError("daylight and transitions go together")
        self._name = name
        self._standard = standard
        self._daylight = daylight
        self._transitions = transitions

    def __repr__(self) -> str:
        return f"RuleZone({self._name!r})"

    def _in_daylight(self, utc: datetime) -> bool:
        if self._transitions is None:
            return False
        start, end = self._transitions(utc.year)
        if start < end:  # northern hemisphere: daylight inside the year
            return start <= utc < end
        return utc >= start or utc < end  # southern hemisphere: daylight wraps the new year

    def _offset_at_utc(self, utc: datetime) -> timedelta:
        if self._daylight is not None and self._in_daylight(utc):
            return self._daylight
        return self._standard

    def _offset_for_wall(self, wall: datetime, fold: int) -> timedelta:
        if self._daylight is None:
            return self._standard
        candidates = [
            offset
            for offset in (self._daylight, self._standard)
            if self._offset_at_utc(wall - offset) == offset
        ]
        if len(candidates) == 2:  # ambiguous: fold 0 is the earlier occurrence (daylight)
            return candidates[fold]
        if len(candidates) == 1:
            return candidates[0]
        # nonexistent: fold 0 takes the offset before the transition (standard)
        return self._standard if fold == 0 else self._daylight

    def utcoffset(self, dt: datetime | None) -> timedelta:
        if dt is None:
            return self._standard
        return self._offset_for_wall(dt.replace(tzinfo=None), dt.fold)

    def dst(self, dt: datetime | None) -> timedelta:
        offset = self.utcoffset(dt)
        return offset - self._standard if offset != self._standard else _ZERO

    def tzname(self, dt: datetime | None) -> str:
        return self._name

    def fromutc(self, dt: datetime) -> datetime:
        if dt.tzinfo is not self:
            raise ValueError("fromutc: dt.tzinfo is not self")
        utc = dt.replace(tzinfo=None)
        offset = self._offset_at_utc(utc)
        wall = utc + offset
        fold = 0 if self._offset_for_wall(wall, 0) == offset else 1
        return wall.replace(tzinfo=self, fold=fold)


COPENHAGEN = RuleZone("Europe/Copenhagen", timedelta(hours=1), timedelta(hours=2), _eu_transitions)
KOLKATA = RuleZone("Asia/Kolkata", timedelta(hours=5, minutes=30))
ADELAIDE = RuleZone(
    "Australia/Adelaide",
    timedelta(hours=9, minutes=30),
    timedelta(hours=10, minutes=30),
    _adelaide_transitions,
)

ZONES: dict[str, RuleZone] = {
    "Europe/Copenhagen": COPENHAGEN,
    "Asia/Kolkata": KOLKATA,
    "Australia/Adelaide": ADELAIDE,
}
