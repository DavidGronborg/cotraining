"""The manual check-in's pure helpers (cotraining-D8; SPEC AC-5.1, AC-5.5, AC-5.7, AC-5.8; W7).

A manual check-in is a planned session started and ended by hand by its owner and submitted with
no photo. It runs through the landed planned-session machine unchanged; this module adds only
what the application layer needs around it:

- ``CheckInMode`` names how a session was checked in. The manual mode is the value ``manual`` of
  ``planned_sessions.check_in_mode``, set at the first Start with ``snap_count = 0``. Nothing here,
  in ``verdict`` or in ``week_close`` reads the mode or a snap count, so W13's camera loop
  (``wp5-verify-reproof``) adds its own value and reuses the same approve and dispute path.
- ``VerdictSource`` says who verified a session: the partner, or the automatic approval (AC-5.3).
- ``decide_now`` decides a member's Start, or the tick's MarkMissed, on a ``planned`` session by
  applying ``BecomeDue`` first and the command right after, so a Start at slot time needs no
  earlier tick beat. Only the command's own decision comes back: its state and its one event.
- ``member_tallies`` and ``all_terminal`` prepare a week close (``week_close.close_week``).

Pure: no I/O, no clock, no random; numbers come from ``Settings``.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from enum import StrEnum

from cotraining.domain import planned_session
from cotraining.domain.planned_session import (
    TERMINAL,
    BecomeDue,
    PlannedSessionState,
    SessionCommand,
    SessionCommandKind,
    SessionDecision,
    SessionStatus,
)
from cotraining.domain.state_machine import Refused
from cotraining.domain.week_close import MemberTally
from cotraining.settings import Settings


class CheckInMode(StrEnum):
    """How a session was checked in; W13 adds the camera loop's value."""

    MANUAL = "manual"


class VerdictSource(StrEnum):
    """Who verified a session: the partner, or the automatic approval (AC-5.3)."""

    PARTNER = "partner"
    AUTO = "auto"


_THROUGH_DUE = frozenset({SessionCommandKind.START, SessionCommandKind.MARK_MISSED})


def decide_now(
    state: PlannedSessionState,
    command: SessionCommand,
    settings: Settings,
    *,
    reproof_limit: int,
) -> SessionDecision:
    """Decide ``command`` now. A Start or a MarkMissed on a ``planned`` session first makes it
    ``due`` at the command's instant (a refusal there, such as ``too_early`` before the slot, is
    returned as it is); every other case is ``planned_session.decide`` alone."""
    if state.status is SessionStatus.PLANNED and command.kind in _THROUGH_DUE:
        due = planned_session.decide(
            state, BecomeDue(at=command.at), settings, reproof_limit=reproof_limit
        )
        if isinstance(due, Refused):
            return due
        state = due.state
    return planned_session.decide(state, command, settings, reproof_limit=reproof_limit)


def member_tallies(
    targets: Mapping[str, int], verified_by_member: Mapping[str, int]
) -> tuple[MemberTally, ...]:
    """One tally per member of ``targets``, ordered by member id; no rescue counts yet."""
    return tuple(
        MemberTally(
            member_id=member_id,
            target=targets[member_id],
            verified=verified_by_member.get(member_id, 0),
            rescued=0,
        )
        for member_id in sorted(targets)
    )


def all_terminal(statuses: Iterable[SessionStatus]) -> bool:
    """Whether every session has reached a terminal status, so its week may be counted."""
    return all(status in TERMINAL for status in statuses)
