"""The tick's reminder step on the fakes (W12a, wp7-triggers-nudges; AC-7.2, AC-X3).

Per scheduled trigger: the recipient, the due instant, nothing before it, nothing after its
catch-up bound, once per occasion (a second beat and a replayed stale candidate add nothing), and
nothing once the condition no longer holds. Frozen clock, fake unit of work, synthetic names; the
outbox is written, nothing is sent (D6).
"""

from __future__ import annotations

import uuid
from dataclasses import replace
from datetime import datetime, time, timedelta

import pytest

from cotraining.domain import push_copy
from cotraining.domain.notify import POLICY, Timing
from cotraining.domain.planning import SlotInput
from cotraining.domain.planning_rules import day_close_at, plan_lock_at
from cotraining.domain.push_copy import Trigger
from cotraining.domain.zone_time import local_to_utc
from cotraining.settings import DEFAULTS
from tests.app.checkin_support import first_session, locked_week, state, submitted
from tests.app.notify_support import NotifyWorld
from tests.app.planning_support import FIRST, SECOND, Pair, planned, slots

ONE_SECOND = timedelta(seconds=1)


@pytest.fixture
def world() -> NotifyWorld:
    return NotifyWorld()


@pytest.fixture
async def pair(world: NotifyWorld) -> Pair:
    return await world.pair()


@pytest.fixture
async def ready(world: NotifyWorld, pair: Pair) -> Pair:
    await locked_week(world, pair)
    return pair


def _events(world: NotifyWorld) -> list[dict[str, object]]:
    return [dict(e.payload) for e in world.events if e.type == "reminder_queued"]


# --- slot starting (self) -----------------------------------------------------------------------


async def test_slot_starting_goes_to_the_owner_the_lead_before_the_slot(
    world: NotifyWorld, ready: Pair
) -> None:
    session = first_session(world, ready.b)  # Tuesday 18:00 local
    lead = timedelta(minutes=world.settings.notify_schedule.slot_lead_minutes)
    world.at(session.slot_start_at - lead - ONE_SECOND)
    assert await world.notify.slot_starting() == 0

    world.at(session.slot_start_at - lead)
    assert await world.notify.slot_starting() == 1
    assert world.recipients("slot_starting") == [ready.b]
    (row,) = world.pushes("slot_starting")
    assert row.message.dedupe_key == f"slot_starting:{session.id}:{ready.b}"
    assert row.message.payload["body"] == push_copy.render(
        Trigger.slot_starting, "da", 0, "user-synthetic-a"
    )
    (payload,) = _events(world)
    assert payload == {
        "pact_id": str(ready.pact_id),
        "trigger": "slot_starting",
        "entity_id": str(session.id),
        "recipient_id": str(ready.b),
        "occasion": None,
    }


async def test_slot_starting_runs_once_and_a_stale_candidate_adds_nothing(
    world: NotifyWorld, ready: Pair
) -> None:
    session = first_session(world, ready.b)
    world.at(session.slot_start_at - ONE_SECOND)
    assert await world.notify.slot_starting() == 1
    before = state(world)
    assert await world.notify.slot_starting() == 0
    assert await world.notify.remind_session(Trigger.slot_starting, session.id, None) is False
    assert state(world) == before  # no row, no event (AC-X3)


async def test_slot_starting_is_not_sent_once_the_slot_has_started(
    world: NotifyWorld, ready: Pair
) -> None:
    session = first_session(world, ready.b)
    world.at(session.slot_start_at)  # the tick was down through the lead
    assert await world.notify.slot_starting() == 0
    assert world.pushes("slot_starting") == []


async def test_the_copy_rotates_with_the_recipients_earlier_rows(
    world: NotifyWorld, ready: Pair
) -> None:
    first, second = world.sessions_of(ready.b)[:2]
    for session in (first, second):
        world.at(session.slot_start_at - ONE_SECOND)
        assert await world.notify.slot_starting() == 1
    bodies = [r.message.payload["body"] for r in world.pushes("slot_starting")]
    assert bodies == [
        push_copy.render(Trigger.slot_starting, "da", index, "user-synthetic-a") for index in (0, 1)
    ]


# --- partner due and slot overdue (partner) ---------------------------------------------------


async def test_partner_due_goes_to_the_partner_at_the_slot_start(
    world: NotifyWorld, ready: Pair
) -> None:
    session = first_session(world, ready.b)
    world.at(session.slot_start_at - ONE_SECOND)
    assert await world.notify.partner_due() == 0
    world.at(session.slot_start_at)
    assert await world.notify.partner_due() == 1
    assert world.recipients("partner_due") == [ready.a]
    (row,) = world.pushes("partner_due")
    assert row.message.payload["body"] == push_copy.render(
        Trigger.partner_due, "da", 0, "user-synthetic-b"
    )


async def test_partner_due_is_not_sent_once_a_call_out_unlocks_or_the_session_started(
    world: NotifyWorld, ready: Pair
) -> None:
    session = first_session(world, ready.b)
    overdue = timedelta(minutes=world.settings.callout_after_minutes)
    world.at(session.slot_start_at + overdue)
    assert await world.notify.partner_due() == 0

    started = world.sessions_of(ready.b)[1]
    world.at(started.slot_start_at)
    await world.checkin.start(ready.b, started.id)
    assert await world.notify.partner_due() == 0
    assert world.pushes("partner_due") == []


async def test_slot_overdue_goes_to_the_partner_60_minutes_after_an_unstarted_slot(
    world: NotifyWorld, ready: Pair
) -> None:
    session = first_session(world, ready.b)
    overdue = timedelta(minutes=world.settings.callout_after_minutes)
    world.at(session.slot_start_at + overdue - ONE_SECOND)
    assert await world.notify.slot_overdue() == 0
    world.at(session.slot_start_at + overdue)
    assert await world.notify.slot_overdue() == 1
    assert world.recipients("slot_overdue") == [ready.a]
    assert await world.notify.slot_overdue() == 0


async def test_slot_overdue_is_skipped_for_a_started_session_and_after_the_day(
    world: NotifyWorld, ready: Pair
) -> None:
    session = first_session(world, ready.b)
    world.at(session.slot_start_at)
    await world.checkin.start(ready.b, session.id)
    world.at(session.slot_start_at + timedelta(minutes=world.settings.callout_after_minutes))
    assert await world.notify.slot_overdue() == 0

    other = world.sessions_of(ready.b)[1]
    world.at(day_close_at(other.scheduled_day, ready.tz))  # the tick was down all evening
    assert await world.notify.slot_overdue() == 0
    assert world.pushes("slot_overdue") == []


# --- quiet hours against the catch-up bound (W12a decision 5, review F-M1) --------------------


async def _plan_at(world: NotifyWorld, pair: Pair, *, hour_a: int, hour_b: int) -> None:
    """Both members plan the first week, A at ``hour_a`` and B at ``hour_b`` local, and one tick
    beat locks it."""
    await world.planning.put_plan(
        pair.a, pair.pact_id, FIRST, slots(pair, FIRST, (0, 2, 4), hour_a)
    )
    await world.planning.put_plan(pair.b, pair.pact_id, FIRST, slots(pair, FIRST, (1, 3), hour_b))
    world.at(world.lock_instant(pair))
    await world.tick.auto_plan_due()
    await world.tick.lock_due()


async def test_a_reminder_held_past_its_bound_is_never_enqueued(
    world: NotifyWorld, pair: Pair
) -> None:
    await _plan_at(world, pair, hour_a=6, hour_b=18)
    session = first_session(world, pair.a)  # Monday 06:00 local, inside quiet hours
    lead = timedelta(minutes=world.settings.notify_schedule.slot_lead_minutes)
    overdue = timedelta(minutes=world.settings.callout_after_minutes)

    world.at(session.slot_start_at - lead)  # 05:30: held to 07:00, after the slot
    before = state(world)
    assert await world.notify.slot_starting() == 0
    assert await world.notify.remind_session(Trigger.slot_starting, session.id, None) is False
    world.at(session.slot_start_at)  # 06:00: held to 07:00, when a call-out unlocks
    assert await world.notify.partner_due() == 0
    assert state(world) == before  # no row, no event

    world.at(session.slot_start_at + overdue)  # 07:00: quiet hours are over
    assert await world.notify.slot_overdue() == 1
    (row,) = world.pushes("slot_overdue")
    assert row.message.send_after == session.slot_start_at + overdue
    assert world.pushes("slot_starting") == world.pushes("partner_due") == []


async def test_a_reminder_held_to_before_its_bound_is_enqueued_held(
    world: NotifyWorld, ready: Pair
) -> None:
    session = await submitted(world, ready.b, first_session(world, ready.b))
    assert session.ended_at is not None
    first = world.settings.notify_schedule.verify_reminder_hours[0]
    world.at(session.ended_at + timedelta(hours=first))  # after 22:00 local
    assert await world.notify.verification_pending() == 1
    (row,) = world.pushes("verification_pending")
    morning = local_to_utc(session.scheduled_day + timedelta(days=1), time(7, 0), ready.tz)
    assert row.message.send_after == morning  # held to 07:00, well before the auto-approval


# --- day ending (self) --------------------------------------------------------------------------


async def test_day_ending_goes_to_the_owner_at_20_local_without_proof(
    world: NotifyWorld, ready: Pair
) -> None:
    session = first_session(world, ready.b)  # Tuesday
    minute = world.settings.notify_schedule.day_ending_minute
    at = local_to_utc(
        session.scheduled_day, (datetime.min + timedelta(minutes=minute)).time(), ready.tz
    )
    assert at == local_to_utc(session.scheduled_day, time(20, 0), ready.tz)
    world.at(at - ONE_SECOND)
    assert await world.notify.day_ending() == 0
    world.at(at)
    assert await world.notify.day_ending() == 1
    assert world.recipients("day_ending") == [ready.b]


async def test_day_ending_is_skipped_once_the_session_is_proven(
    world: NotifyWorld, ready: Pair
) -> None:
    session = first_session(world, ready.b)
    await submitted(world, ready.b, session)
    world.at(local_to_utc(session.scheduled_day, time(20, 0), ready.tz))
    assert await world.notify.day_ending() == 0


async def test_day_ending_waits_for_a_slot_later_than_20_local(
    world: NotifyWorld, pair: Pair
) -> None:
    await _plan_at(world, pair, hour_a=7, hour_b=21)
    session = first_session(world, pair.b)  # Tuesday 21:00 local
    world.at(local_to_utc(session.scheduled_day, time(20, 0), pair.tz))
    assert await world.notify.day_ending() == 0  # the slot has not begun (review F-m1)
    world.at(session.slot_start_at - ONE_SECOND)
    assert await world.notify.day_ending() == 0
    world.at(session.slot_start_at)
    assert await world.notify.day_ending() == 1
    assert world.recipients("day_ending") == [pair.b]


# --- verification pending (verifier) ------------------------------------------------------------


async def test_verification_reminders_go_to_the_partner_at_4_and_20_hours(
    world: NotifyWorld, ready: Pair
) -> None:
    session = await submitted(world, ready.b, first_session(world, ready.b))
    assert session.ended_at is not None
    first, second = world.settings.notify_schedule.verify_reminder_hours
    world.at(session.ended_at + timedelta(hours=first) - ONE_SECOND)
    assert await world.notify.verification_pending() == 0
    world.at(session.ended_at + timedelta(hours=first))
    assert await world.notify.verification_pending() == 1
    assert await world.notify.verification_pending() == 0  # once per occasion
    world.at(session.ended_at + timedelta(hours=second))
    assert await world.notify.verification_pending() == 1
    assert world.recipients("verification_pending") == [ready.a, ready.a]
    keys = [r.message.dedupe_key for r in world.pushes("verification_pending")]
    assert keys == [
        f"verification_pending:{session.id}:{ready.a}:0:{first}",
        f"verification_pending:{session.id}:{ready.a}:0:{second}",
    ]


async def test_verification_reminders_stop_once_verified_or_at_the_auto_approval(
    world: NotifyWorld, ready: Pair
) -> None:
    session = await submitted(world, ready.b, first_session(world, ready.b))
    assert session.ended_at is not None
    world.at(session.ended_at + timedelta(hours=world.settings.verify_timeout_hours))
    assert await world.notify.verification_pending() == 0  # past the bound

    other = await submitted(world, ready.b, world.sessions_of(ready.b)[1])
    assert other.ended_at is not None
    await world.checkin.approve(ready.a, other.id)
    world.at(
        other.ended_at + timedelta(hours=world.settings.notify_schedule.verify_reminder_hours[0])
    )
    assert await world.notify.verification_pending() == 0
    assert world.pushes("verification_pending") == []


# --- rescue expiring (partner) ------------------------------------------------------------------


async def test_rescue_expiring_goes_to_the_partner_before_the_window_ends(
    world: NotifyWorld, ready: Pair
) -> None:
    session = first_session(world, ready.b)
    world.at(day_close_at(session.scheduled_day, ready.tz))
    assert await world.checkin_tick.mark_missed() >= 1
    missed = world.row(session.id)
    assert missed.missed_at is not None
    deadline = missed.missed_at + timedelta(hours=world.settings.rescue_window_hours)
    lead = timedelta(hours=world.settings.notify_schedule.rescue_expiring_lead_hours)
    world.at(deadline - lead - ONE_SECOND)
    assert await world.notify.rescue_expiring() == 0
    world.at(deadline - lead)
    # A's Monday session was missed in the same beat: each partner is told of the other's miss.
    assert await world.notify.rescue_expiring() == 2
    keys = {r.message.dedupe_key for r in world.pushes("rescue_expiring")}
    assert f"rescue_expiring:{session.id}:{ready.a}" in keys
    assert await world.notify.rescue_expiring() == 0
    world.at(deadline)
    assert await world.notify.rescue_expiring() == 0


async def test_rescue_expiring_is_skipped_once_the_rescue_is_claimed(
    world: NotifyWorld, ready: Pair
) -> None:
    session = first_session(world, ready.b)
    world.at(day_close_at(session.scheduled_day, ready.tz))
    await world.checkin_tick.mark_missed()
    missed = world.row(session.id)
    assert missed.missed_at is not None
    await world.checkin.rescue(ready.a, session.id)
    deadline = missed.missed_at + timedelta(hours=world.settings.rescue_window_hours)
    world.at(deadline - ONE_SECOND)
    assert await world.notify.rescue_expiring() == 0
    assert await world.notify.remind_rescue(session.id) is False


# --- plan not set (self) ------------------------------------------------------------------------


async def test_plan_not_set_reminds_each_member_without_a_plan_twice_before_the_lock(
    world: NotifyWorld, pair: Pair
) -> None:
    noon, evening = world.settings.notify_schedule.plan_reminder_minutes
    lock = plan_lock_at(FIRST, pair.tz, world.settings)
    lock_day = lock.astimezone(pair.tz).date()

    def at(minute: int) -> datetime:
        return local_to_utc(lock_day, (datetime.min + timedelta(minutes=minute)).time(), pair.tz)

    world.at(at(noon) - ONE_SECOND)
    assert await world.notify.plan_not_set() == 0
    world.at(at(noon))
    assert await world.notify.plan_not_set() == 2
    assert sorted(world.recipients("plan_not_set")) == sorted([pair.a, pair.b])
    assert await world.notify.plan_not_set() == 0

    await world.planning.put_plan(pair.a, pair.pact_id, FIRST, _slots_for(world, pair, pair.a))
    world.at(at(evening))
    assert await world.notify.plan_not_set() == 1  # A has a plan now
    assert world.recipients("plan_not_set")[-1] == pair.b
    week = world.week_record(pair)
    keys = {r.message.dedupe_key for r in world.pushes("plan_not_set")}
    assert f"plan_not_set:{week.id}:{pair.b}:{noon}" in keys
    assert f"plan_not_set:{week.id}:{pair.b}:{evening}" in keys

    world.at(lock)
    assert await world.notify.plan_not_set() == 0  # useless once the plan has locked


def _slots_for(world: NotifyWorld, pair: Pair, user: uuid.UUID) -> list[SlotInput]:
    return slots(pair, FIRST, (0, 2, 4), 7) if user == pair.a else slots(pair, FIRST, (1, 3), 18)


async def test_plan_not_set_skips_a_week_both_have_planned(world: NotifyWorld, pair: Pair) -> None:
    await planned(world, pair, SECOND)
    noon = world.settings.notify_schedule.plan_reminder_minutes[0]
    lock_day = plan_lock_at(SECOND, pair.tz, world.settings).astimezone(pair.tz).date()
    world.at(local_to_utc(lock_day, (datetime.min + timedelta(minutes=noon)).time(), pair.tz))
    assert await world.notify.plan_not_set() == 0


# --- week closed (both) -------------------------------------------------------------------------


async def test_week_closed_goes_to_both_on_the_monday_morning(
    world: NotifyWorld, ready: Pair
) -> None:
    week = world.week_record(ready)
    end = world.week_end(ready)
    world.planning_store.tables.weeks[week.id] = replace(
        week, status="failed", closed_at=end, streak_after=0
    )
    minute = world.settings.notify_schedule.week_closed_minute
    morning = local_to_utc(SECOND, (datetime.min + timedelta(minutes=minute)).time(), ready.tz)
    world.at(morning - ONE_SECOND)
    assert await world.notify.week_closed() == 0
    world.at(morning)
    assert await world.notify.week_closed() == 2
    assert sorted(world.recipients("week_closed")) == sorted([ready.a, ready.b])
    assert await world.notify.week_closed() == 0
    late = timedelta(hours=world.settings.notify_schedule.week_closed_late_hours)
    assert await world.notify.remind_week_closed(week.id, ready.a) is False
    world.at(morning + late)
    assert await world.notify.week_closed() == 0


async def test_an_open_week_gets_no_week_closed(world: NotifyWorld, ready: Pair) -> None:
    world.at(world.week_end(ready) + timedelta(hours=12))
    assert await world.notify.week_closed() == 0


def _close_with_status(world: NotifyWorld, pair: Pair, status: str) -> tuple[uuid.UUID, datetime]:
    """Close the pair's week at its end and set the pact's status (completed, ended); return the
    week id and the Monday morning the reminder is due (W12a round 1, RT1)."""
    week = world.week_record(pair)
    world.planning_store.tables.weeks[week.id] = replace(
        week, status="failed", closed_at=world.week_end(pair), streak_after=0
    )
    pact = world.pact_store.tables.pacts[pair.pact_id]
    world.pact_store.tables.pacts[pair.pact_id] = replace(pact, status=status)
    minute = world.settings.notify_schedule.week_closed_minute
    morning = local_to_utc(SECOND, (datetime.min + timedelta(minutes=minute)).time(), pair.tz)
    return week.id, morning


async def test_the_final_week_closed_reaches_both_after_the_pact_completed(
    world: NotifyWorld, ready: Pair
) -> None:
    # RT1: wp5's completion step completes the pact once its last week closes, before the
    # Monday morning; the final week's reminder still reaches both members.
    week_id, morning = _close_with_status(world, ready, "completed")
    world.at(morning - ONE_SECOND)
    assert await world.notify.week_closed() == 0
    world.at(morning)
    assert await world.notify.week_closed() == 2
    assert sorted(world.recipients("week_closed")) == sorted([ready.a, ready.b])
    assert await world.notify.week_closed() == 0
    assert await world.notify.remind_week_closed(week_id, ready.a) is False
    late = timedelta(hours=world.settings.notify_schedule.week_closed_late_hours)
    world.at(morning + late)
    assert await world.notify.week_closed() == 0


async def test_an_ended_pact_gets_no_week_closed(world: NotifyWorld, ready: Pair) -> None:
    week_id, morning = _close_with_status(world, ready, "ended")
    world.at(morning)
    assert await world.notify.week_closed() == 0
    assert await world.notify.remind_week_closed(week_id, ready.a) is False
    assert world.recipients("week_closed") == []


async def test_week_closed_ignores_a_close_older_than_the_bound(
    world: NotifyWorld, ready: Pair
) -> None:
    week = world.week_record(ready)
    end = world.week_end(ready)
    world.planning_store.tables.weeks[week.id] = replace(
        week, status="failed", closed_at=end, streak_after=0
    )
    late = timedelta(hours=world.settings.notify_schedule.week_closed_late_hours)
    now = end + late + timedelta(weeks=1, days=1)
    world.at(now)
    since = now - late - timedelta(weeks=1)  # the scan's bound: one day after the close
    assert await world.planning_store.pacts_with_week_closed_since(since) == []
    assert await world.planning_store.pacts_with_week_closed_since(end) != []
    assert await world.notify.week_closed() == 0


async def test_week_closed_still_lists_a_sunday_end_close_late_in_its_window() -> None:
    # Round 2, F-m6: the scan's margin is what keeps a week closed at its Sunday end in the
    # candidate list until the window's last hour; with no margin it drops out an hour after the
    # Monday morning. Quiet hours 03:00-04:00 here, so the default 22:00-07:00 hold does not
    # make the last hour unsendable and hide the scan's bound.
    world = NotifyWorld(
        settings=replace(DEFAULTS, quiet_hours_start_minute=180, quiet_hours_end_minute=240)
    )
    ready = await world.pair()
    await locked_week(world, ready)
    _, morning = _close_with_status(world, ready, "active")
    late = timedelta(hours=world.settings.notify_schedule.week_closed_late_hours)
    world.at(morning + late - timedelta(hours=1))
    assert await world.notify.week_closed() == 2
    assert sorted(world.recipients("week_closed")) == sorted([ready.a, ready.b])


async def test_the_final_week_closed_follows_the_real_completion_step(world: NotifyWorld) -> None:
    # Round 2, F-m5: wp5's own steps close the last week and complete the pact, then the Monday
    # morning's reminder reaches both members (RT1 end to end on the fakes).
    pair = await world.pair(length_weeks=1)
    await locked_week(world, pair)
    sessions = sorted(
        world.sessions_of(pair.a) + world.sessions_of(pair.b), key=lambda s: s.slot_start_at
    )
    for session in sessions:
        partner = pair.b if session.user_id == pair.a else pair.a
        done = await submitted(world, session.user_id, session)
        await world.checkin.approve(partner, done.id)
    world.at(world.week_end(pair))
    assert await world.checkin_tick.close_weeks() == 1
    assert (await world.pacts.complete_ended()).done == 1
    assert world.pact_store.tables.pacts[pair.pact_id].status == "completed"
    minute = world.settings.notify_schedule.week_closed_minute
    morning = local_to_utc(SECOND, (datetime.min + timedelta(minutes=minute)).time(), pair.tz)
    world.at(morning)
    assert await world.notify.week_closed() == 2
    assert sorted(world.recipients("week_closed")) == sorted([pair.a, pair.b])
    assert await world.notify.week_closed() == 0


async def test_a_completed_pacts_final_week_never_says_a_new_week_starts(
    world: NotifyWorld, ready: Pair, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Round 2, F-m4: the third week_closed variant says a new week starts; at the count that
    # would pick it, a completed pact's final week gets the first variant instead.
    async def third(user_id: uuid.UUID, kind: str) -> int:
        return 2

    monkeypatch.setattr(world.outbox, "count_kind", third)
    _, morning = _close_with_status(world, ready, "completed")
    world.at(morning)
    assert await world.notify.week_closed() == 2
    names = ("user-synthetic-a", "user-synthetic-b")
    first = {push_copy.render(Trigger.week_closed, "da", 0, name) for name in names}
    bodies = [r.message.payload["body"] for r in world.pushes("week_closed")]
    assert len(bodies) == 2
    assert all(body in first for body in bodies)


async def test_an_active_pacts_week_closed_keeps_the_full_rotation(
    world: NotifyWorld, ready: Pair, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def third(user_id: uuid.UUID, kind: str) -> int:
        return 2

    monkeypatch.setattr(world.outbox, "count_kind", third)
    _, morning = _close_with_status(world, ready, "active")
    world.at(morning)
    assert await world.notify.week_closed() == 2
    names = ("user-synthetic-a", "user-synthetic-b")
    third_variant = {push_copy.render(Trigger.week_closed, "da", 2, name) for name in names}
    assert all(r.message.payload["body"] in third_variant for r in world.pushes("week_closed"))


def test_the_final_week_variants_do_not_say_a_new_week_starts() -> None:
    from cotraining.app.notify.tick import _FINAL_WEEK_VARIANTS

    variants = push_copy.CATALOGUE[Trigger.week_closed].variants
    langs: tuple[tuple[push_copy.Lang, str], ...] = (("da", "ny uge"), ("en", "new week"))
    for lang, words in langs:
        picked = [variants[lang][i] for i in _FINAL_WEEK_VARIANTS]
        assert picked and all(words not in v.lower() for v in picked)
        assert any(words in v.lower() for v in variants[lang])  # the variant it steers round


async def test_a_candidate_that_raises_does_not_stop_the_next_one(
    world: NotifyWorld, ready: Pair, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Round 2, F-M1: the command of one candidate raises; it rolls back, is counted by class, and
    # the candidate behind it still gets its reminder. The next beat retries the first.
    real = world.outbox.count_kind

    async def failing(user_id: uuid.UUID, kind: str) -> int:
        if user_id == ready.a:
            raise RuntimeError("synthetic fault: user-synthetic-a")
        return await real(user_id, kind)

    monkeypatch.setattr(world.outbox, "count_kind", failing)
    _, morning = _close_with_status(world, ready, "active")
    world.at(morning)
    assert await world.notify.week_closed() == 1
    assert world.recipients("week_closed") == [ready.b]
    assert world.notify.take_failures() == ["RuntimeError"]
    assert world.notify.take_failures() == []
    reminders = len(_events(world))

    monkeypatch.setattr(world.outbox, "count_kind", real)
    assert await world.notify.week_closed() == 1
    assert sorted(world.recipients("week_closed")) == sorted([ready.a, ready.b])
    assert len(_events(world)) == reminders + 1
    assert world.notify.take_failures() == []


# --- the beat -------------------------------------------------------------------------------------


async def test_a_paused_pact_gets_no_reminders(world: NotifyWorld, ready: Pair) -> None:
    session = first_session(world, ready.b)
    pact = world.pact_store.tables.pacts[ready.pact_id]
    world.pact_store.tables.pacts[ready.pact_id] = replace(pact, status="paused")
    world.at(session.slot_start_at - ONE_SECOND)
    assert await world.notify.slot_starting() == 0
    assert await world.notify.remind_session(Trigger.slot_starting, session.id, None) is False


async def test_the_steps_are_every_scheduled_trigger_but_the_plan_lock(world: NotifyWorld) -> None:
    names = {name for name, _ in world.notify.steps()}
    scheduled = {t.value for t, rule in POLICY.items() if rule.timing is Timing.scheduled}
    assert names == scheduled - {"plan_locked"}  # the plan-lock step enqueues that one (W6)
