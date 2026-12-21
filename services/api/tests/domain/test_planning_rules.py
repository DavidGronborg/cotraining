"""Plan lock, auto-plan, reschedule and deadlines: written before the domain code.

Every instant is synthetic. Zones are the test-only rule zones (tests/domain/zones.py).
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

import pytest

from cotraining.domain.planning_rules import (
    AutoPlan,
    LockDecision,
    PlacedSlot,
    RescheduleCheck,
    SlotTemplate,
    auto_plan,
    check_reschedule,
    day_close_at,
    decide_lock,
    is_past,
    plan_lock_at,
    rescue_deadline,
    resolve_reschedule,
    slot_overdue_at,
    slot_template,
    verify_deadline,
    week_close_at,
)
from cotraining.settings import IntRange, PlanLock, Settings, Weekday
from tests.domain.zones import ADELAIDE, COPENHAGEN, KOLKATA
from tests.fakes import FixedClock

SETTINGS = Settings()
ONE_SECOND = timedelta(seconds=1)


# --- plan lock --------------------------------------------------------------------------------


def test_lock_on_the_spring_forward_day_is_20_local() -> None:
    lock = plan_lock_at(date(2027, 3, 29), COPENHAGEN, SETTINGS)
    assert lock == datetime(2027, 3, 28, 18, 0, tzinfo=UTC)  # 20:00 CEST
    local = lock.astimezone(COPENHAGEN)
    assert (local.date(), local.time()) == (date(2027, 3, 28), time(20, 0))


def test_lock_on_the_fall_back_day_is_20_local() -> None:
    lock = plan_lock_at(date(2026, 10, 26), COPENHAGEN, SETTINGS)
    assert lock == datetime(2026, 10, 25, 19, 0, tzinfo=UTC)  # 20:00 CET
    local = lock.astimezone(COPENHAGEN)
    assert (local.date(), local.time()) == (date(2026, 10, 25), time(20, 0))


def test_lock_in_adelaide_on_its_spring_forward_day() -> None:
    assert plan_lock_at(date(2026, 10, 5), ADELAIDE, SETTINGS) == datetime(
        2026, 10, 4, 9, 30, tzinfo=UTC
    )


def test_lock_in_kolkata() -> None:
    assert plan_lock_at(date(2026, 12, 21), KOLKATA, SETTINGS) == datetime(
        2026, 12, 20, 14, 30, tzinfo=UTC
    )


def test_lock_follows_the_setting() -> None:
    saturday = Settings(plan_lock=PlanLock(weekday=Weekday.SATURDAY, hour=9, minute=15))
    assert plan_lock_at(date(2026, 12, 21), COPENHAGEN, saturday) == datetime(
        2026, 12, 19, 8, 15, tzinfo=UTC
    )


def test_lock_needs_a_monday() -> None:
    with pytest.raises(ValueError):
        plan_lock_at(date(2026, 12, 22), COPENHAGEN, SETTINGS)


def test_decide_lock_edges() -> None:
    lock = plan_lock_at(date(2027, 3, 29), COPENHAGEN, SETTINGS)
    assert decide_lock(FixedClock(lock - ONE_SECOND).now(), lock, False) is LockDecision.NOT_YET
    assert decide_lock(FixedClock(lock).now(), lock, False) is LockDecision.LOCK
    assert decide_lock(FixedClock(lock + ONE_SECOND).now(), lock, False) is LockDecision.LOCK


def test_second_lock_run_is_a_no_op() -> None:
    lock = plan_lock_at(date(2027, 3, 29), COPENHAGEN, SETTINGS)
    now = FixedClock(lock + ONE_SECOND).now()
    assert decide_lock(now, lock, True) is LockDecision.ALREADY_LOCKED


def test_decide_lock_compares_instants_not_wall_times() -> None:
    # In the fall-back hour, 02:45 (first occurrence, 00:45Z) reads later on the wall than
    # 02:30 (second occurrence, 01:30Z) but is the earlier instant. Python compares two
    # datetimes sharing one tzinfo as wall times, so the rule must compare in UTC.
    lock = datetime(2026, 10, 25, 2, 30, fold=1, tzinfo=COPENHAGEN)
    now = datetime(2026, 10, 25, 2, 45, fold=0, tzinfo=COPENHAGEN)
    assert decide_lock(now, lock, False) is LockDecision.NOT_YET


def test_decide_lock_refuses_naive_datetimes() -> None:
    lock = datetime(2026, 10, 25, 19, 0, tzinfo=UTC)
    with pytest.raises(ValueError):
        decide_lock(datetime(2026, 10, 25, 20, 0), lock, False)  # naive on purpose


# --- auto-plan --------------------------------------------------------------------------------

WEEK = date(2026, 12, 21)  # a Monday
NEXT_WEEK = date(2026, 12, 28)


def _template(day: date, hour: int, label: str = "run") -> SlotTemplate:
    start = datetime.combine(day, time(hour, 0), tzinfo=COPENHAGEN)
    return slot_template(start, COPENHAGEN, label, ("synthetic",))


def test_slot_template_round_trips_weekday_and_local_start() -> None:
    start = datetime(2026, 12, 23, 6, 15, tzinfo=UTC)  # Wednesday 07:15 CET
    template = slot_template(start, COPENHAGEN, "run", ("outdoor",))
    assert template == SlotTemplate(
        weekday=Weekday.WEDNESDAY, local_start=time(7, 15), label="run", tags=("outdoor",)
    )


def test_auto_plan_with_as_many_slots_as_the_target() -> None:
    last = [
        _template(WEEK, 7),
        _template(date(2026, 12, 23), 18),
        _template(WEEK + timedelta(5), 9),
    ]
    plan = auto_plan(last, NEXT_WEEK, 3, COPENHAGEN, SETTINGS)
    assert plan.shortfall == 0
    assert [s.start_at for s in plan.slots] == [
        datetime(2026, 12, 28, 6, 0, tzinfo=UTC),
        datetime(2026, 12, 30, 17, 0, tzinfo=UTC),
        datetime(2027, 1, 2, 8, 0, tzinfo=UTC),
    ]
    assert all(s.tags == ("synthetic",) for s in plan.slots)


def test_auto_plan_with_more_slots_drops_the_latest() -> None:
    last = [_template(date(2026, 12, 26), 9, "late"), _template(WEEK, 7, "early")]
    last.append(_template(date(2026, 12, 23), 18, "middle"))
    plan = auto_plan(last, NEXT_WEEK, 2, COPENHAGEN, SETTINGS)
    assert [s.label for s in plan.slots] == ["early", "middle"]
    assert plan.shortfall == 0


def test_auto_plan_with_fewer_slots_reports_the_shortfall() -> None:
    plan = auto_plan([_template(WEEK, 7)], NEXT_WEEK, 3, COPENHAGEN, SETTINGS)
    assert len(plan.slots) == 1
    assert plan.shortfall == 2


def test_auto_plan_with_no_slots_is_empty() -> None:
    assert auto_plan([], NEXT_WEEK, 3, COPENHAGEN, SETTINGS) == AutoPlan(slots=(), shortfall=3)


def test_auto_plan_output_is_chronological() -> None:
    last = [_template(date(2026, 12, 27), 8), _template(WEEK, 20), _template(WEEK, 6)]
    plan = auto_plan(last, NEXT_WEEK, 3, COPENHAGEN, SETTINGS)
    starts = [s.start_at for s in plan.slots]
    assert starts == sorted(starts)


def test_auto_plan_places_a_gap_time_after_the_gap() -> None:
    template = SlotTemplate(weekday=Weekday.SUNDAY, local_start=time(2, 30), label="run", tags=())
    plan = auto_plan([template], date(2027, 3, 22), 1, COPENHAGEN, SETTINGS)
    assert plan.slots == (
        PlacedSlot(start_at=datetime(2027, 3, 28, 1, 30, tzinfo=UTC), label="run", tags=()),
    )
    local = plan.slots[0].start_at.astimezone(COPENHAGEN)
    assert (local.hour, local.minute) == (3, 30)


def test_auto_plan_keeps_local_time_across_the_dst_change() -> None:
    # 07:00 CET on Monday 2027-03-22 becomes 07:00 CEST on Monday 2027-03-29
    template = _template(date(2027, 3, 22), 7)
    plan = auto_plan([template], date(2027, 3, 29), 1, COPENHAGEN, SETTINGS)
    assert plan.slots[0].start_at == datetime(2027, 3, 29, 5, 0, tzinfo=UTC)


def test_auto_plan_target_outside_the_range_is_refused() -> None:
    low = SETTINGS.weekly_target_range.min - 1
    high = SETTINGS.weekly_target_range.max + 1
    with pytest.raises(ValueError):
        auto_plan([], NEXT_WEEK, low, COPENHAGEN, SETTINGS)
    with pytest.raises(ValueError):
        auto_plan([], NEXT_WEEK, high, COPENHAGEN, SETTINGS)


def test_auto_plan_target_follows_the_setting() -> None:
    wide = Settings(weekly_target_range=IntRange(min=1, max=9))
    assert auto_plan([], NEXT_WEEK, 9, COPENHAGEN, wide).shortfall == 9


def test_auto_plan_needs_a_monday() -> None:
    with pytest.raises(ValueError):
        auto_plan([], date(2026, 12, 29), 1, COPENHAGEN, SETTINGS)


# --- reschedule -------------------------------------------------------------------------------

SLOT = datetime(2026, 12, 23, 17, 0, tzinfo=UTC)  # Wednesday 18:00 CET
WEEK_END = datetime(2026, 12, 27, 23, 0, tzinfo=UTC)  # Monday 2026-12-28 00:00 CET
BEFORE = SLOT - timedelta(hours=5)
LATER = SLOT + timedelta(days=1)


def test_reschedule_allowed() -> None:
    now = FixedClock(BEFORE).now()
    assert check_reschedule(now, SLOT, LATER, 0, COPENHAGEN, SETTINGS) is RescheduleCheck.ALLOWED


def test_reschedule_refused_once_the_slot_started() -> None:
    for at in (SLOT, SLOT + ONE_SECOND):
        now = FixedClock(at).now()
        result = check_reschedule(now, SLOT, LATER, 0, COPENHAGEN, SETTINGS)
        assert result is RescheduleCheck.SLOT_STARTED
    now = FixedClock(SLOT - ONE_SECOND).now()
    assert check_reschedule(now, SLOT, LATER, 0, COPENHAGEN, SETTINGS) is RescheduleCheck.ALLOWED


def test_reschedule_quota() -> None:
    now = FixedClock(BEFORE).now()
    limit = SETTINGS.reschedules_per_user_per_week
    exhausted = check_reschedule(now, SLOT, LATER, limit, COPENHAGEN, SETTINGS)
    assert exhausted is RescheduleCheck.QUOTA_EXHAUSTED
    below = check_reschedule(now, SLOT, LATER, limit - 1, COPENHAGEN, SETTINGS)
    assert below is RescheduleCheck.ALLOWED


def test_reschedule_quota_follows_the_setting() -> None:
    two = Settings(reschedules_per_user_per_week=2)
    now = FixedClock(BEFORE).now()
    assert check_reschedule(now, SLOT, LATER, 1, COPENHAGEN, two) is RescheduleCheck.ALLOWED
    assert check_reschedule(now, SLOT, LATER, 2, COPENHAGEN, two) is RescheduleCheck.QUOTA_EXHAUSTED


def test_reschedule_new_start_in_the_past() -> None:
    now = FixedClock(BEFORE).now()
    for new in (BEFORE, BEFORE - ONE_SECOND):
        result = check_reschedule(now, SLOT, new, 0, COPENHAGEN, SETTINGS)
        assert result is RescheduleCheck.NEW_IN_PAST


def test_reschedule_new_start_must_stay_in_the_slot_week() -> None:
    now = FixedClock(BEFORE).now()
    inside = check_reschedule(now, SLOT, WEEK_END - ONE_SECOND, 0, COPENHAGEN, SETTINGS)
    assert inside is RescheduleCheck.ALLOWED
    outside = check_reschedule(now, SLOT, WEEK_END, 0, COPENHAGEN, SETTINGS)
    assert outside is RescheduleCheck.NEW_OUTSIDE_WEEK


def test_reschedule_into_a_future_week_has_a_lower_bound() -> None:
    # A slot next week (Wednesday 2026-12-30 18:00 CET); its week starts at WEEK_END, local
    # Monday 2026-12-28 00:00 CET. A new start after now but before that Monday is refused.
    now = FixedClock(BEFORE).now()
    future_slot = SLOT + timedelta(weeks=1)
    before_week = WEEK_END - ONE_SECOND
    assert before_week > now
    assert (
        check_reschedule(now, future_slot, before_week, 0, COPENHAGEN, SETTINGS)
        is RescheduleCheck.NEW_OUTSIDE_WEEK
    )
    assert (
        check_reschedule(now, future_slot, WEEK_END, 0, COPENHAGEN, SETTINGS)
        is RescheduleCheck.ALLOWED
    )


def test_reschedule_week_is_the_local_week_in_kolkata() -> None:
    # Kolkata week of 2026-12-21 ends Monday 2026-12-28 00:00 IST = 2026-12-27 18:30Z
    now = FixedClock(BEFORE).now()
    end = datetime(2026, 12, 27, 18, 30, tzinfo=UTC)
    assert (
        check_reschedule(now, SLOT, end - ONE_SECOND, 0, KOLKATA, SETTINGS)
        is RescheduleCheck.ALLOWED
    )
    assert (
        check_reschedule(now, SLOT, end, 0, KOLKATA, SETTINGS) is RescheduleCheck.NEW_OUTSIDE_WEEK
    )


def test_reschedule_reasons_are_checked_in_order() -> None:
    limit = SETTINGS.reschedules_per_user_per_week
    started = FixedClock(SLOT).now()
    assert (
        check_reschedule(started, SLOT, BEFORE, limit, COPENHAGEN, SETTINGS)
        is RescheduleCheck.SLOT_STARTED
    )
    now = FixedClock(BEFORE).now()
    assert (
        check_reschedule(now, SLOT, BEFORE, limit, COPENHAGEN, SETTINGS)
        is RescheduleCheck.QUOTA_EXHAUSTED
    )
    assert (
        check_reschedule(now, SLOT, BEFORE, 0, COPENHAGEN, SETTINGS) is RescheduleCheck.NEW_IN_PAST
    )


def test_resolve_reschedule() -> None:
    assert resolve_reschedule(SLOT, LATER, SLOT - ONE_SECOND) == LATER
    assert resolve_reschedule(SLOT, LATER, SLOT) == SLOT
    assert resolve_reschedule(SLOT, LATER, SLOT + ONE_SECOND) == SLOT
    assert resolve_reschedule(SLOT, LATER, None) == SLOT


def test_resolve_reschedule_to_an_earlier_start_needs_approval_before_it() -> None:
    # Move Wednesday 18:00 CET to 10:00 CET (09:00Z): an approval at 11:00 CET would return a
    # start already in the past, so only an approval strictly before 10:00 CET moves the slot.
    earlier = SLOT - timedelta(hours=8)
    assert resolve_reschedule(SLOT, earlier, earlier - ONE_SECOND) == earlier
    assert resolve_reschedule(SLOT, earlier, earlier) == SLOT
    assert resolve_reschedule(SLOT, earlier, earlier + timedelta(hours=1)) == SLOT
    assert resolve_reschedule(SLOT, earlier, SLOT - ONE_SECOND) == SLOT


def test_reschedule_refuses_naive_datetimes() -> None:
    naive = datetime(2026, 12, 23, 12, 0)  # naive on purpose
    with pytest.raises(ValueError):
        check_reschedule(naive, SLOT, LATER, 0, COPENHAGEN, SETTINGS)
    with pytest.raises(ValueError):
        resolve_reschedule(SLOT, LATER, naive)


# --- deadlines --------------------------------------------------------------------------------


def test_slot_overdue_at() -> None:
    expected = SLOT + timedelta(minutes=SETTINGS.callout_after_minutes)
    assert slot_overdue_at(SLOT, SETTINGS) == expected
    assert slot_overdue_at(SLOT, Settings(callout_after_minutes=30)) == SLOT + timedelta(minutes=30)


def test_day_close_on_the_copenhagen_transition_days_and_in_kolkata() -> None:
    assert day_close_at(date(2027, 3, 28), COPENHAGEN) == datetime(2027, 3, 28, 22, 0, tzinfo=UTC)
    assert day_close_at(date(2026, 10, 25), COPENHAGEN) == datetime(2026, 10, 25, 23, 0, tzinfo=UTC)
    assert day_close_at(date(2026, 12, 21), KOLKATA) == datetime(2026, 12, 21, 18, 30, tzinfo=UTC)


def test_verify_deadline_is_elapsed_time_across_fall_back() -> None:
    submitted = datetime(2026, 10, 24, 22, 0, tzinfo=COPENHAGEN)  # 20:00Z, CEST
    deadline = verify_deadline(submitted, SETTINGS)
    assert deadline == datetime(2026, 10, 25, 20, 0, tzinfo=UTC)
    local = deadline.astimezone(COPENHAGEN)
    assert (local.hour, local.minute) == (21, 0)  # 21:00 CET, not 22:00 local
    assert deadline.utcoffset() == timedelta(0)


def test_verify_deadline_follows_the_setting() -> None:
    submitted = datetime(2026, 12, 21, 8, 0, tzinfo=UTC)
    assert verify_deadline(submitted, Settings(verify_timeout_hours=12)) == datetime(
        2026, 12, 21, 20, 0, tzinfo=UTC
    )


def test_is_past_at_the_deadline_edge() -> None:
    deadline = verify_deadline(datetime(2026, 12, 21, 8, 0, tzinfo=UTC), SETTINGS)
    assert not is_past(FixedClock(deadline - ONE_SECOND).now(), deadline)
    assert is_past(FixedClock(deadline).now(), deadline)
    assert is_past(FixedClock(deadline + ONE_SECOND).now(), deadline)


def test_rescue_deadline() -> None:
    missed = datetime(2026, 12, 27, 22, 59, 59, tzinfo=UTC)
    assert rescue_deadline(missed, SETTINGS) == missed + timedelta(
        hours=SETTINGS.rescue_window_hours
    )
    assert rescue_deadline(missed, Settings(rescue_window_hours=6)) == missed + timedelta(hours=6)


def test_week_close_waits_for_the_latest_rescue_window() -> None:
    end = datetime(2026, 12, 27, 23, 0, tzinfo=UTC)
    early = end - timedelta(hours=30)
    late = rescue_deadline(end - ONE_SECOND, SETTINGS)
    assert week_close_at(end, []) == end
    assert week_close_at(end, [early]) == end
    assert week_close_at(end, [early, late]) == late
    assert week_close_at(end, [late.astimezone(KOLKATA)]).utcoffset() == timedelta(0)


def test_deadlines_refuse_naive_datetimes() -> None:
    naive = datetime(2026, 12, 21, 8, 0)  # naive on purpose
    for rule in (slot_overdue_at, verify_deadline, rescue_deadline):
        with pytest.raises(ValueError):
            rule(naive, SETTINGS)
    with pytest.raises(ValueError):
        week_close_at(naive, [])
    with pytest.raises(ValueError):
        is_past(naive, SLOT)
