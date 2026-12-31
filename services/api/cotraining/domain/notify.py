"""The trigger table: who gets each push, when, and under which quiet policy (AC-7.2 to AC-7.4,
AC-7.6; W12a, ``wp7-triggers-nudges``).

``POLICY`` holds one ``TriggerRule`` per ``cotraining.domain.push_copy.Trigger``: the recipient,
the timing kind, the ``QuietPolicy`` and whether the recipient may switch the category off (BRIEF
Notifications, as amended by SPEC 6A). ``tests/app/test_notify_policy_table.py`` fails on a
trigger with no row, or a row with no trigger. A trigger is:

- ``immediate``: enqueued by the command that causes it (a check-in command, a nudge, and since
  W15b the moment job's trigger command for ``snap_now``, ``cotraining.app.moment.service``);
- ``scheduled``: enqueued by the tick when its due instant has come (``NotifyTick``, and the
  plan-lock step for ``plan_locked``);
- ``unwired``: defined here, with no producer yet. ``partner_live_snap`` waits for the media job
  after the WP4 gate (D6); ``chat_message`` and ``reaction`` for the pair chat. ``snap_now`` is
  ``exempt`` (never held, the user is mid-session) and guarded by ``may_send_snap_now``;
  ``partner_live_snap`` is ``silent``.

The due-instant functions return a ``Window``: the instant the push falls due and the catch-up
bound after which it is no longer useful (the next phase of its cause has begun), so a tick that
was down never sends a stale reminder. A ``hold`` push that falls due inside quiet hours is
enqueued only when the end of quiet hours still lies before its bound (``Window.sendable_at``):
otherwise it would go out stale, so it is not enqueued at all (review F-M1). Every number comes
from ``Settings`` (``notify_schedule``, ``callout_after_minutes``, ``verify_timeout_hours``,
``rescue_window_hours``, ``nudges_per_day``, the quiet-hours minutes).

Pure: no I/O, no clock, no random. Wall times are built in the pact's zone with
``zone_time.local_to_utc``, so a reminder on a DST change day keeps its local time.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, tzinfo
from enum import StrEnum
from types import MappingProxyType

from cotraining.domain.planning_rules import (
    day_close_at,
    plan_lock_at,
    rescue_deadline,
    slot_overdue_at,
    verify_deadline,
)
from cotraining.domain.push_copy import Trigger
from cotraining.domain.quiet_hours import MINUTES_PER_DAY, QuietPolicy, release_at
from cotraining.domain.zone_time import as_utc, local_date, local_to_utc
from cotraining.settings import Settings

__all__ = [
    "POLICY",
    "CallOutRefusal",
    "Recipient",
    "Timing",
    "TriggerRule",
    "Window",
    "call_out_refusal",
    "day_ending_window",
    "may_send_snap_now",
    "nudge_allowed",
    "partner_due_window",
    "plan_reminder_windows",
    "rescue_expiring_window",
    "slot_overdue_window",
    "slot_starting_window",
    "verification_windows",
    "week_closed_window",
]

_WEEK = timedelta(weeks=1)


class Recipient(StrEnum):
    """Who a trigger's push goes to, relative to its cause."""

    self_ = "self"  # the member the cause is about
    partner = "partner"  # the other member of the pact
    both = "both"  # each current member
    verifier = "verifier"  # the partner asked to verify a session
    owner = "owner"  # the session's owner, after the partner's verdict
    recipient = "recipient"  # whoever a member addressed (nudge, call-out, chat)


class Timing(StrEnum):
    """How a trigger's push is produced."""

    immediate = "immediate"  # by the command that causes it
    scheduled = "scheduled"  # by the tick, at its due instant
    unwired = "unwired"  # no producer yet (named follow-ups, see the module doc)


@dataclass(frozen=True, slots=True)
class TriggerRule:
    """One row of the trigger table."""

    recipient: Recipient
    timing: Timing
    quiet: QuietPolicy
    opt_out_allowed: bool  # False: "snap now", "proof to verify", "session missed" (AC-7.3)


_HOLD = QuietPolicy.hold


def _rule(recipient: Recipient, timing: Timing, *, opt_out: bool = True) -> TriggerRule:
    return TriggerRule(recipient, timing, _HOLD, opt_out)


POLICY: Mapping[Trigger, TriggerRule] = MappingProxyType(
    {
        Trigger.plan_not_set: _rule(Recipient.self_, Timing.scheduled),
        Trigger.plan_locked: _rule(Recipient.both, Timing.scheduled),
        Trigger.slot_starting: _rule(Recipient.self_, Timing.scheduled),
        Trigger.partner_due: _rule(Recipient.partner, Timing.scheduled),
        Trigger.session_started: _rule(Recipient.partner, Timing.immediate),
        # Mid-session: never held and never switched off (AC-7.3); once per moment (AC-7.6).
        Trigger.snap_now: TriggerRule(Recipient.self_, Timing.immediate, QuietPolicy.exempt, False),
        # Into the chat without sound inside quiet hours, never held (AC-7.3).
        Trigger.partner_live_snap: TriggerRule(
            Recipient.partner, Timing.unwired, QuietPolicy.silent, True
        ),
        # "Proof to verify" is the pact itself: no opt-out (BRIEF:358, AC-7.3).
        Trigger.session_finished: _rule(Recipient.partner, Timing.immediate, opt_out=False),
        Trigger.verification_pending: _rule(Recipient.verifier, Timing.scheduled, opt_out=False),
        Trigger.proof_approved: _rule(Recipient.owner, Timing.immediate),
        Trigger.proof_disputed: _rule(Recipient.owner, Timing.immediate),
        Trigger.slot_overdue: _rule(Recipient.partner, Timing.scheduled),
        Trigger.day_ending: _rule(Recipient.self_, Timing.scheduled),
        # The partner's rescue offer, at the miss (main since W7c); the owner's side is in-app
        # (DECISIONS W12a). No opt-out (AC-7.3).
        Trigger.session_missed: _rule(Recipient.partner, Timing.immediate, opt_out=False),
        Trigger.rescue_expiring: _rule(Recipient.partner, Timing.scheduled),
        Trigger.week_closed: _rule(Recipient.both, Timing.scheduled),
        # Partner-sent: held to the end of quiet hours (AC-7.3).
        Trigger.nudge: _rule(Recipient.recipient, Timing.immediate),
        Trigger.call_out: _rule(Recipient.recipient, Timing.immediate),
        Trigger.chat_message: _rule(Recipient.recipient, Timing.unwired),
        Trigger.reaction: _rule(Recipient.recipient, Timing.unwired),
    }
)


# --- due instants ---------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Window:
    """When a push falls due and the instant after which it is no longer sent (catch-up bound)."""

    due: datetime
    late_after: datetime

    def open_at(self, now: datetime) -> bool:
        """Whether a push of this window is enqueued at ``now``: due, and not yet stale."""
        at = as_utc(now, "now")
        return as_utc(self.due, "due") <= at < as_utc(self.late_after, "late_after")

    def sendable_at(
        self, now: datetime, tz: tzinfo, *, policy: QuietPolicy, settings: Settings
    ) -> bool:
        """Whether a push of this window enqueued at ``now`` for a recipient in ``tz`` would be
        released before its bound: quiet hours hold a ``hold`` push to their end, and a release
        at or after ``late_after`` is stale (W12a decision 5)."""
        released = release_at(
            as_utc(now, "now"),
            tz,
            start_minute=settings.quiet_hours_start_minute,
            end_minute=settings.quiet_hours_end_minute,
            policy=policy,
        )
        return released < as_utc(self.late_after, "late_after")


def _wall_time(minute: int) -> time:
    if not 0 <= minute < MINUTES_PER_DAY:
        raise ValueError(f"a minute of the day must lie in [0, {MINUTES_PER_DAY})")
    return (datetime.min + timedelta(minutes=minute)).time()


def _at_minute(day: date, minute: int, tz: tzinfo) -> datetime:
    return local_to_utc(day, _wall_time(minute), tz)


def plan_reminder_windows(
    week_start_day: date, tz: tzinfo, settings: Settings
) -> tuple[Window, ...]:
    """``plan_not_set``: each reminder time on the plan lock's local day, until the lock."""
    lock = plan_lock_at(week_start_day, tz, settings)
    day = local_date(lock, tz)
    return tuple(
        Window(due=_at_minute(day, minute, tz), late_after=lock)
        for minute in settings.notify_schedule.plan_reminder_minutes
    )


def slot_starting_window(slot_start: datetime, settings: Settings) -> Window:
    """``slot_starting``: the lead before the slot, until the slot starts."""
    start = as_utc(slot_start, "slot_start")
    lead = timedelta(minutes=settings.notify_schedule.slot_lead_minutes)
    return Window(due=start - lead, late_after=start)


def partner_due_window(slot_start: datetime, settings: Settings) -> Window:
    """``partner_due``: at the slot start, until a call-out unlocks."""
    return Window(
        due=as_utc(slot_start, "slot_start"), late_after=slot_overdue_at(slot_start, settings)
    )


def slot_overdue_window(
    slot_start: datetime, scheduled_day: date, tz: tzinfo, settings: Settings
) -> Window:
    """``slot_overdue``: ``callout_after_minutes`` after the slot start, until the day ends."""
    return Window(
        due=slot_overdue_at(slot_start, settings), late_after=day_close_at(scheduled_day, tz)
    )


def day_ending_window(
    slot_start: datetime, scheduled_day: date, tz: tzinfo, settings: Settings
) -> Window:
    """``day_ending``: at ``day_ending_minute`` on the session's local day, or at the slot start
    when the slot is later (never before the slot has begun, review F-m1); until the day ends."""
    evening = _at_minute(scheduled_day, settings.notify_schedule.day_ending_minute, tz)
    return Window(
        due=max(evening, as_utc(slot_start, "slot_start")),
        late_after=day_close_at(scheduled_day, tz),
    )


def verification_windows(ended_at: datetime, settings: Settings) -> tuple[Window, ...]:
    """``verification_pending``: each reminder after the proof, until the automatic approval."""
    end = as_utc(ended_at, "ended_at")
    deadline = verify_deadline(end, settings)
    return tuple(
        Window(due=end + timedelta(hours=hours), late_after=deadline)
        for hours in settings.notify_schedule.verify_reminder_hours
    )


def rescue_expiring_window(missed_at: datetime, settings: Settings) -> Window:
    """``rescue_expiring``: the lead before the rescue window ends, until it ends."""
    deadline = rescue_deadline(missed_at, settings)
    lead = timedelta(hours=settings.notify_schedule.rescue_expiring_lead_hours)
    return Window(due=deadline - lead, late_after=deadline)


def week_closed_window(
    week_start_day: date, closed_at: datetime, tz: tzinfo, settings: Settings
) -> Window:
    """``week_closed``: ``week_closed_minute`` on the Monday after the week, or at the close when
    a rescue window kept the week open longer; for ``week_closed_late_hours`` after that."""
    schedule = settings.notify_schedule
    morning = _at_minute(week_start_day + _WEEK, schedule.week_closed_minute, tz)
    due = max(morning, as_utc(closed_at, "closed_at"))
    return Window(due=due, late_after=due + timedelta(hours=schedule.week_closed_late_hours))


# --- nudges and call-outs (AC-7.4) ------------------------------------------------------------


class CallOutRefusal(StrEnum):
    """Why a call-out is refused; the value is the stable 409 code."""

    NOT_UNLOCKED = "call_out_not_unlocked"
    ALREADY_SENT = "call_out_already_sent"


def nudge_allowed(sent_today: int, settings: Settings) -> bool:
    """Whether one more nudge to the same partner may go today: fewer than ``nudges_per_day``."""
    return sent_today < settings.nudges_per_day


def call_out_refusal(
    slot_start_at: datetime,
    now: datetime,
    *,
    started: bool,
    already_called: bool,
    settings: Settings,
) -> CallOutRefusal | None:
    """``None`` when the partner may call out the session now; else the reason it may not.

    Once per session; only while the session has not started, from ``callout_after_minutes``
    after its slot start (BRIEF:57-58).
    """
    if already_called:
        return CallOutRefusal.ALREADY_SENT
    if started or as_utc(now, "now") < slot_overdue_at(slot_start_at, settings):
        return CallOutRefusal.NOT_UNLOCKED
    return None


# --- snap now (AC-7.6) --------------------------------------------------------------------------


def may_send_snap_now(*, session_ended_at: datetime | None, already_sent_for_moment: bool) -> bool:
    """Whether a ``snap_now`` push may go for a moment: once per moment (its dedupe key is the
    moment), never for a moment of a session that has ended. Wired to the moment job's trigger
    command since W15b (``cotraining.app.moment.service``)."""
    return session_ended_at is None and not already_sent_for_moment
