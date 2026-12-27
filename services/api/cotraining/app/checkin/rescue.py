"""The rescue on the manual path (W7c, wp5-rescue-api; SPEC AC-5.6, AC-5.7; cotraining-D8).

When a planned session becomes ``missed`` its owner's partner gets a rescue offer in the outbox
(``session_missed``, action ``rescue``; nothing is sent, D6). The partner claims the rescue
within ``rescue_window_hours`` of the miss, at most ``rescues_per_week`` times per pact per week:
the claim inserts a rescue row, a ``planned_sessions`` row owned by the partner with
``rescue_of`` set to the missed session, ``due`` at once on the claim's local day. The rescue row
then runs through the landed manual check-in unchanged: the partner starts and ends it, the
missed member approves or disputes it, and the tick auto-ends, misses or auto-approves it.

The claim consumes the week's allowance whatever then happens to the rescue row. When the rescue
row is verified, the original flips ``missed -> rescued`` through the planned-session machine in
the same command, judged at the claim's instant (the window binds the claim, not the
verification), and the original's owner counts it as rescued at week close.

These are the rules over records; ``cotraining.app.checkin.commands`` and ``.tick`` call them
(this module imports neither).
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, tzinfo
from uuid import UUID

from cotraining.app.checkin.model import CheckInCode
from cotraining.app.planning.model import PlanningConflict
from cotraining.app.ports import (
    IdSource,
    PlannedSessionRecord,
    PlanningMember,
    PlanningPact,
    PlanningStore,
)
from cotraining.domain import planned_session
from cotraining.domain.planned_session import PlannedSessionState, Rescue, SessionStatus
from cotraining.domain.rescue import open_rescue_deadlines
from cotraining.domain.state_machine import Refused
from cotraining.domain.week_close import rescue_available
from cotraining.settings import Settings

RESCUE_CLAIMED = "rescue_claimed"  # the claim's event type

_MISSED = SessionStatus.MISSED.value
_RESCUED = SessionStatus.RESCUED.value


async def rescue_left(store: PlanningStore, week_id: UUID, settings: Settings) -> bool:
    """Whether the week may still be rescued: fewer rescue rows than ``rescues_per_week``."""
    return rescue_available(len(await store.rescue_sessions(week_id)), settings)


def offer_recipient(
    pact: PlanningPact, session: PlannedSessionRecord, *, left: bool
) -> PlanningMember | None:
    """Who is offered the rescue of ``session``'s miss: the owner's partner, unless the session
    is itself a rescue row or the week has no rescue left."""
    if session.rescue_of is not None or not left:
        return None
    return next((m for m in pact.members if m.id != session.user_id), None)


def claim_refusal(
    missed: PlannedSessionRecord,
    caller_id: UUID,
    state: PlannedSessionState,
    *,
    rescued: bool,
    used: int,
    now: datetime,
    settings: Settings,
    reproof_limit: int,
) -> str | None:
    """Why ``caller_id`` may not rescue ``missed`` now, or ``None`` when the claim may go.

    In order: the owner never rescues their own miss; only a missed planned session is
    rescuable; one rescue per missed session; then the machine's ``Rescue`` (the week's
    allowance, ``no_rescue_available``, and the window, ``window_closed``). The machine's state
    is discarded: the original flips only when the rescue row is verified."""
    if missed.user_id == caller_id:
        return CheckInCode.OWNER_CANNOT_RESCUE.value
    if missed.status != _MISSED or missed.rescue_of is not None:
        return CheckInCode.NOT_RESCUABLE.value
    if rescued:
        return CheckInCode.ALREADY_RESCUED.value
    decision = planned_session.decide(
        state,
        Rescue(at=now, rescue_available=rescue_available(used, settings)),
        settings,
        reproof_limit=reproof_limit,
    )
    if isinstance(decision, Refused):
        return decision.reason.value
    return None


def rescue_record(
    ids: IdSource,
    missed: PlannedSessionRecord,
    caller_id: UUID,
    now: datetime,
    tz: tzinfo,
) -> PlannedSessionRecord:
    """The rescue row: the caller's, ``due`` now on the claim's local day, in the missed
    session's week, with no label or tags."""
    return PlannedSessionRecord(
        id=ids.new_id(),
        pact_week_id=missed.pact_week_id,
        user_id=caller_id,
        scheduled_day=now.astimezone(tz).date(),
        slot_start_at=now,
        label="",
        tags=(),
        status=SessionStatus.DUE.value,
        created_at=now,
        rescue_of=missed.id,
    )


def rescued_state(
    original: PlannedSessionState,
    claimed_at: datetime,
    settings: Settings,
    reproof_limit: int,
) -> PlannedSessionState:
    """The original's state once its rescue row is verified: ``rescued``, judged at the claim.

    The claim already passed the same rule at the same instant, so a refusal here is a bug and
    raises ``PlanningConflict``, rolling the verification back."""
    decision = planned_session.decide(
        original,
        Rescue(at=claimed_at, rescue_available=True),
        settings,
        reproof_limit=reproof_limit,
    )
    if isinstance(decision, Refused):
        raise PlanningConflict(decision.reason.value)
    return decision.state


def week_rescue_counts(
    sessions: Sequence[PlannedSessionRecord],
    rescues: Sequence[PlannedSessionRecord],
    settings: Settings,
) -> tuple[dict[str, int], tuple[datetime, ...]]:
    """The week's rescued count per member (their planned sessions now ``rescued``) and the
    rescue deadlines its close must wait for (misses with no rescue row, while one is left)."""
    rescued: dict[str, int] = {}
    for s in sessions:
        if s.status == _RESCUED:
            rescued[str(s.user_id)] = rescued.get(str(s.user_id), 0) + 1
    claimed = {r.rescue_of for r in rescues}
    missed_at = [
        s.missed_at
        for s in sessions
        if s.status == _MISSED and s.id not in claimed and s.missed_at is not None
    ]
    return rescued, open_rescue_deadlines(missed_at, len(rescues), settings)
