"""The trigger table's pure rules (W12a, wp7-triggers-nudges): due instants and their catch-up
bounds (AC-7.2), the nudge and call-out limits (AC-7.4) and the snap-now guard (AC-7.6).

Fixed synthetic instants only; no clock. The completeness of ``POLICY`` against ``Trigger`` is
``tests/app/test_notify_policy_table.py``.
"""

from __future__ import annotations

import dataclasses
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from cotraining.domain import notify
from cotraining.domain.notify import CallOutRefusal, Window
from cotraining.domain.planning_rules import plan_lock_at
from cotraining.domain.push_copy import Trigger
from cotraining.domain.quiet_hours import QuietPolicy
from cotraining.settings import DEFAULTS, NotifySchedule

CPH = ZoneInfo("Europe/Copenhagen")
NYC = ZoneInfo("America/New_York")
WEEK = date(2026, 12, 28)  # a Monday; its plan locks Sunday 2026-12-27 20:00 local
DST_WEEK = date(2027, 3, 29)  # its plan lock day, Sunday 2027-03-28, is Europe's spring change
SLOT = datetime(2026, 12, 28, 6, 0, tzinfo=UTC)  # 07:00 in Copenhagen
SCHEDULE = DEFAULTS.notify_schedule


def _utc(year: int, month: int, day: int, hour: int, minute: int) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=UTC)


# --- the window ---------------------------------------------------------------------------------


def test_a_window_is_open_from_its_due_instant_until_its_bound() -> None:
    window = Window(due=_utc(2026, 12, 28, 6, 0), late_after=_utc(2026, 12, 28, 7, 0))
    assert not window.open_at(_utc(2026, 12, 28, 5, 59))
    assert window.open_at(_utc(2026, 12, 28, 6, 0))
    assert window.open_at(_utc(2026, 12, 28, 6, 59))
    assert not window.open_at(_utc(2026, 12, 28, 7, 0))


# --- plan not set (Sunday 12:00 and 18:00) ----------------------------------------------------


def test_plan_reminders_fall_on_the_plan_lock_day_in_the_pacts_zone() -> None:
    windows = notify.plan_reminder_windows(WEEK, CPH, DEFAULTS)
    lock = plan_lock_at(WEEK, CPH, DEFAULTS)
    assert [w.due for w in windows] == [_utc(2026, 12, 27, 11, 0), _utc(2026, 12, 27, 17, 0)]
    assert all(w.late_after == lock for w in windows)  # useless once the plan has locked


def test_plan_reminders_in_another_zone() -> None:
    windows = notify.plan_reminder_windows(WEEK, NYC, DEFAULTS)
    assert [w.due for w in windows] == [_utc(2026, 12, 27, 17, 0), _utc(2026, 12, 27, 23, 0)]


def test_plan_reminders_on_a_dst_change_day_keep_the_local_wall_time() -> None:
    windows = notify.plan_reminder_windows(DST_WEEK, CPH, DEFAULTS)
    # 2027-03-28 is the spring change: 12:00 and 18:00 are CEST (UTC+2), no longer CET.
    assert [w.due for w in windows] == [_utc(2027, 3, 28, 10, 0), _utc(2027, 3, 28, 16, 0)]


def test_a_reminder_time_after_the_lock_is_never_open() -> None:
    late = dataclasses.replace(
        DEFAULTS,
        notify_schedule=dataclasses.replace(SCHEDULE, plan_reminder_minutes=(1290,)),
    )
    (window,) = notify.plan_reminder_windows(WEEK, CPH, late)  # 21:30, after the 20:00 lock
    assert window.due >= window.late_after
    assert not window.open_at(window.due)


def test_a_reminder_minute_outside_the_day_is_refused() -> None:
    bad = dataclasses.replace(
        DEFAULTS, notify_schedule=dataclasses.replace(SCHEDULE, plan_reminder_minutes=(-1,))
    )
    with pytest.raises(ValueError, match="minute"):
        notify.plan_reminder_windows(WEEK, CPH, bad)


# --- around a slot ------------------------------------------------------------------------------


def test_slot_starting_is_due_the_lead_before_the_slot_and_not_after_it() -> None:
    window = notify.slot_starting_window(SLOT, DEFAULTS)
    assert window.due == SLOT - timedelta(minutes=SCHEDULE.slot_lead_minutes)
    assert window.due == _utc(2026, 12, 28, 5, 30)
    assert window.late_after == SLOT


def test_partner_due_is_due_at_the_slot_and_not_once_a_call_out_unlocks() -> None:
    window = notify.partner_due_window(SLOT, DEFAULTS)
    assert window.due == SLOT
    assert window.late_after == SLOT + timedelta(minutes=DEFAULTS.callout_after_minutes)


def test_slot_overdue_is_due_at_the_call_out_unlock_and_not_after_the_day() -> None:
    window = notify.slot_overdue_window(SLOT, date(2026, 12, 28), CPH, DEFAULTS)
    assert window.due == _utc(2026, 12, 28, 7, 0)  # 60 min after the slot
    assert window.late_after == _utc(2026, 12, 28, 23, 0)  # local midnight


def test_day_ending_is_due_at_20_local_on_the_sessions_day() -> None:
    window = notify.day_ending_window(SLOT, date(2026, 12, 28), CPH, DEFAULTS)
    assert window.due == _utc(2026, 12, 28, 19, 0)
    assert window.late_after == _utc(2026, 12, 28, 23, 0)
    summer_slot = _utc(2027, 6, 1, 5, 0)  # 07:00 CEST
    summer = notify.day_ending_window(summer_slot, date(2027, 6, 1), CPH, DEFAULTS)
    assert summer.due == _utc(2027, 6, 1, 18, 0)  # CEST


def test_day_ending_waits_for_a_later_slot() -> None:
    late_slot = _utc(2026, 12, 28, 20, 30)  # 21:30 in Copenhagen (review F-m1)
    window = notify.day_ending_window(late_slot, date(2026, 12, 28), CPH, DEFAULTS)
    assert window.due == late_slot
    assert window.late_after == _utc(2026, 12, 28, 23, 0)


# --- quiet hours against the bound (W12a decision 5, review F-M1) -------------------------------


def test_a_hold_push_held_to_or_past_its_bound_is_not_sendable() -> None:
    early = _utc(2026, 12, 28, 5, 0)  # a 06:00 slot in Copenhagen
    window = notify.slot_starting_window(early, DEFAULTS)  # due 05:30, bound 06:00 local
    assert window.open_at(window.due)
    hold = notify.POLICY[Trigger.slot_starting].quiet
    assert not window.sendable_at(window.due, CPH, policy=hold, settings=DEFAULTS)
    # Exactly at the end of quiet hours is stale too: a 07:00 slot's reminder at 06:30.
    seven = notify.slot_starting_window(SLOT, DEFAULTS)
    assert not seven.sendable_at(seven.due, CPH, policy=hold, settings=DEFAULTS)
    # Never held, the same instant is sendable; and so is any instant outside quiet hours.
    assert window.sendable_at(window.due, CPH, policy=QuietPolicy.exempt, settings=DEFAULTS)
    later = notify.slot_starting_window(_utc(2026, 12, 28, 17, 0), DEFAULTS)
    assert later.sendable_at(later.due, CPH, policy=hold, settings=DEFAULTS)


def test_a_hold_push_released_before_its_bound_is_sendable() -> None:
    ended = _utc(2026, 12, 28, 21, 0)  # 22:00 in Copenhagen
    (first, _second) = notify.verification_windows(ended, DEFAULTS)
    hold = notify.POLICY[Trigger.verification_pending].quiet
    assert first.sendable_at(first.due, CPH, policy=hold, settings=DEFAULTS)  # held to 07:00


def test_sendable_reads_quiet_hours_from_settings() -> None:
    window = notify.slot_starting_window(SLOT, DEFAULTS)
    hold = notify.POLICY[Trigger.slot_starting].quiet
    none = dataclasses.replace(DEFAULTS, quiet_hours_start_minute=0, quiet_hours_end_minute=0)
    assert window.sendable_at(window.due, CPH, policy=hold, settings=none)


# --- after the proof, the miss and the week -----------------------------------------------------


def test_verification_reminders_at_4_and_20_hours_until_the_auto_approval() -> None:
    ended = _utc(2026, 12, 28, 7, 0)
    windows = notify.verification_windows(ended, DEFAULTS)
    assert [w.due for w in windows] == [_utc(2026, 12, 28, 11, 0), _utc(2026, 12, 29, 3, 0)]
    deadline = ended + timedelta(hours=DEFAULTS.verify_timeout_hours)
    assert all(w.late_after == deadline for w in windows)


def test_rescue_expiring_is_due_the_lead_before_the_window_ends() -> None:
    missed = _utc(2026, 12, 28, 23, 0)
    window = notify.rescue_expiring_window(missed, DEFAULTS)
    deadline = missed + timedelta(hours=DEFAULTS.rescue_window_hours)
    assert window.late_after == deadline
    assert window.due == deadline - timedelta(hours=SCHEDULE.rescue_expiring_lead_hours)


def test_week_closed_is_due_monday_07_local_or_at_a_later_close() -> None:
    early_close = _utc(2027, 1, 3, 23, 0)  # the week's end, Monday 00:00 local
    window = notify.week_closed_window(WEEK, early_close, CPH, DEFAULTS)
    assert window.due == _utc(2027, 1, 4, 6, 0)  # Monday 07:00 local
    assert window.late_after == window.due + timedelta(hours=SCHEDULE.week_closed_late_hours)
    late_close = _utc(2027, 1, 4, 23, 0)  # a rescue window kept the week open
    assert notify.week_closed_window(WEEK, late_close, CPH, DEFAULTS).due == late_close


# --- nudges and call-outs (AC-7.4) ------------------------------------------------------------


@pytest.mark.parametrize(("sent", "allowed"), [(0, True), (2, True), (3, False), (4, False)])
def test_a_nudge_is_allowed_below_the_daily_limit(sent: int, allowed: bool) -> None:
    assert notify.nudge_allowed(sent, DEFAULTS) is allowed


def test_the_nudge_limit_comes_from_settings() -> None:
    assert not notify.nudge_allowed(1, dataclasses.replace(DEFAULTS, nudges_per_day=1))


def _call_out(
    minutes: int, *, started: bool = False, already_called: bool = False
) -> CallOutRefusal | None:
    return notify.call_out_refusal(
        SLOT,
        SLOT + timedelta(minutes=minutes),
        started=started,
        already_called=already_called,
        settings=DEFAULTS,
    )


def test_a_call_out_unlocks_at_60_minutes_overdue() -> None:
    assert _call_out(59) is CallOutRefusal.NOT_UNLOCKED
    assert _call_out(60) is None
    assert _call_out(61) is None


def test_a_call_out_is_refused_once_sent_or_once_the_session_started() -> None:
    assert _call_out(90, already_called=True) is CallOutRefusal.ALREADY_SENT
    assert _call_out(90, started=True) is CallOutRefusal.NOT_UNLOCKED


def test_the_refusal_codes_are_stable() -> None:
    assert CallOutRefusal.NOT_UNLOCKED.value == "call_out_not_unlocked"
    assert CallOutRefusal.ALREADY_SENT.value == "call_out_already_sent"


# --- snap now (AC-7.6): defined, wired to nothing ------------------------------------------------


def test_snap_now_goes_once_per_moment_and_never_for_an_ended_session() -> None:
    assert notify.may_send_snap_now(session_ended_at=None, already_sent_for_moment=False)
    assert not notify.may_send_snap_now(session_ended_at=None, already_sent_for_moment=True)
    ended = _utc(2026, 12, 28, 7, 0)
    assert not notify.may_send_snap_now(session_ended_at=ended, already_sent_for_moment=False)


def test_the_schedule_type_is_the_settings_one() -> None:
    assert isinstance(DEFAULTS.notify_schedule, NotifySchedule)
