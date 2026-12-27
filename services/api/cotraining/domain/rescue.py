"""The rescue's pure helpers for a week close (SPEC AC-5.6, AC-5.7; W7c, wp5-rescue-api).

A partner may rescue a missed session within ``rescue_window_hours`` of the miss, at most
``rescues_per_week`` times per pact per week (AC-5.6). A week succeeds only if every member's
verified plus rescued count meets their target (AC-5.7), and it closes at its end or, later, when
its last open rescue window ends:

- ``rescue_tallies`` builds one ``MemberTally`` per member with both counts.
- ``open_rescue_deadlines`` gives the deadlines the week close must wait for: one per missed
  session that could still be rescued, or none once the week's allowance is used.

Pure: no I/O, no clock, no random; numbers come from ``Settings``.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime

from cotraining.domain.planning_rules import rescue_deadline
from cotraining.domain.week_close import MemberTally, rescue_available
from cotraining.settings import Settings


def rescue_tallies(
    targets: Mapping[str, int],
    verified_by_member: Mapping[str, int],
    rescued_by_member: Mapping[str, int],
) -> tuple[MemberTally, ...]:
    """One tally per member of ``targets``, ordered by member id, with verified and rescued."""
    return tuple(
        MemberTally(
            member_id=member_id,
            target=targets[member_id],
            verified=verified_by_member.get(member_id, 0),
            rescued=rescued_by_member.get(member_id, 0),
        )
        for member_id in sorted(targets)
    )


def open_rescue_deadlines(
    missed_at: Iterable[datetime], rescues_used: int, settings: Settings
) -> tuple[datetime, ...]:
    """The rescue deadlines still open for these misses: none once no rescue is left."""
    if not rescue_available(rescues_used, settings):
        return ()
    return tuple(rescue_deadline(at, settings) for at in missed_at)
