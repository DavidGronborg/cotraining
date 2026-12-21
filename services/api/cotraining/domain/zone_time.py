"""Wall-clock arithmetic in a pact's own time zone (AC-X5).

The zone arrives as a ``tzinfo`` argument (in production a ``zoneinfo.ZoneInfo``); this module
never resolves a zone key, so it reads no tz database and stays pure. Every public function that
returns an instant returns an aware UTC ``datetime``.

Rules:

- A local wall time is built from a date and a time, then converted: add to the *date*, never to
  a local aware ``datetime`` (Python adds to aware datetimes in one zone as wall time and ignores
  the offset change).
- Gap and overlap follow PEP 495 ``fold=0``: a wall time that does not exist (spring forward)
  maps with the offset in force before the transition, so 02:30 in a one-hour gap lands at 03:30;
  a wall time that occurs twice (fall back) maps to its first occurrence.
- A week is half-open, local Monday 00:00 inclusive to the next local Monday 00:00 exclusive, so
  a week with a DST change is 167 or 169 hours long.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta, tzinfo

from cotraining.settings import Weekday

_WEEKDAYS: tuple[Weekday, ...] = tuple(Weekday)  # Monday first, as ``date.weekday()``


def require_aware(value: datetime, name: str) -> None:
    """Raise ``ValueError`` unless ``value`` is timezone-aware."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be timezone-aware")


def as_utc(value: datetime, name: str = "value") -> datetime:
    """``value`` as an aware UTC instant; refuses a naive ``datetime``."""
    require_aware(value, name)
    return value.astimezone(UTC)


def local_to_utc(day: date, at: time, tz: tzinfo) -> datetime:
    """The UTC instant of the wall time ``day at`` in ``tz`` (fold 0: see the module doc)."""
    wall = datetime.combine(day, at.replace(tzinfo=None, fold=0), tzinfo=tz)
    return wall.astimezone(UTC)


def local_date(instant: datetime, tz: tzinfo) -> date:
    """The calendar date in ``tz`` at ``instant``."""
    return as_utc(instant, "instant").astimezone(tz).date()


def weekday_of(day: date) -> Weekday:
    """The named weekday of ``day``."""
    return _WEEKDAYS[day.weekday()]


def date_in_week(week_start_day: date, weekday: Weekday) -> date:
    """The date of ``weekday`` in the week that starts on Monday ``week_start_day``."""
    return week_start_day + timedelta(days=_WEEKDAYS.index(weekday))


def week_start_date(instant: datetime, tz: tzinfo) -> date:
    """The local Monday of the week holding ``instant`` in ``tz``."""
    local = local_date(instant, tz)
    return local - timedelta(days=local.weekday())


def week_start(instant: datetime, tz: tzinfo) -> datetime:
    """The UTC instant of local Monday 00:00 of the week holding ``instant``."""
    return local_to_utc(week_start_date(instant, tz), time.min, tz)


def week_end(instant: datetime, tz: tzinfo) -> datetime:
    """The UTC instant of the next local Monday 00:00 (exclusive end of the week)."""
    return local_to_utc(week_start_date(instant, tz) + timedelta(weeks=1), time.min, tz)


def next_day_start(day: date, tz: tzinfo) -> datetime:
    """The UTC instant of local midnight at the end of ``day``."""
    return local_to_utc(day + timedelta(days=1), time.min, tz)
