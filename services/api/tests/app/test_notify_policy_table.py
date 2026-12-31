"""The trigger table is complete (W12a, wp7-triggers-nudges; AC-7.2, AC-7.3).

``cotraining.domain.notify.POLICY`` has exactly one row per ``Trigger``: a trigger added to the
copy catalogue without a rule, or a rule for a trigger that does not exist, fails here. Every
``immediate`` and ``scheduled`` row names the test that proves its timing and recipient
(``PRODUCER_TESTS``), and that test must exist; the ``unwired`` rows are exactly the four whose
producers do not exist before the WP4 gate or the pair chat. The quiet policies and opt-out flags
are the ones AC-7.3 names.
"""

from __future__ import annotations

import importlib

import pytest

from cotraining.domain.notify import POLICY, Recipient, Timing
from cotraining.domain.push_copy import CATALOGUE, Trigger
from cotraining.domain.quiet_hours import QuietPolicy

# Trigger -> (test module, test function) proving its timing and recipient (AC-7.2).
PRODUCER_TESTS: dict[Trigger, tuple[str, str]] = {
    Trigger.plan_not_set: (
        "tests.app.test_notify_tick",
        "test_plan_not_set_reminds_each_member_without_a_plan_twice_before_the_lock",
    ),
    Trigger.plan_locked: (
        "tests.app.test_planning_tick",
        "test_plan_locked_is_queued_for_both_with_its_dedupe_key",
    ),
    Trigger.slot_starting: (
        "tests.app.test_notify_tick",
        "test_slot_starting_goes_to_the_owner_the_lead_before_the_slot",
    ),
    Trigger.partner_due: (
        "tests.app.test_notify_tick",
        "test_partner_due_goes_to_the_partner_at_the_slot_start",
    ),
    Trigger.session_started: (
        "tests.app.test_checkin_commands",
        "test_a_start_tells_the_partner_once_and_a_reproof_adds_nothing",
    ),
    Trigger.session_finished: (
        "tests.app.test_checkin_commands",
        "test_an_end_from_the_minimum_submits_and_asks_the_partner",
    ),
    Trigger.verification_pending: (
        "tests.app.test_notify_tick",
        "test_verification_reminders_go_to_the_partner_at_4_and_20_hours",
    ),
    Trigger.proof_approved: (
        "tests.app.test_checkin_commands",
        "test_the_partner_approves_with_one_event",
    ),
    Trigger.proof_disputed: (
        "tests.app.test_checkin_commands",
        "test_the_partner_disputes_with_one_event_and_no_text_in_it",
    ),
    Trigger.slot_overdue: (
        "tests.app.test_notify_tick",
        "test_slot_overdue_goes_to_the_partner_60_minutes_after_an_unstarted_slot",
    ),
    Trigger.day_ending: (
        "tests.app.test_notify_tick",
        "test_day_ending_goes_to_the_owner_at_20_local_without_proof",
    ),
    Trigger.session_missed: (
        "tests.app.test_rescue_tick",
        "test_mark_missed_offers_the_rescue_once",
    ),
    Trigger.rescue_expiring: (
        "tests.app.test_notify_tick",
        "test_rescue_expiring_goes_to_the_partner_before_the_window_ends",
    ),
    Trigger.week_closed: (
        "tests.app.test_notify_tick",
        "test_week_closed_goes_to_both_on_the_monday_morning",
    ),
    Trigger.nudge: (
        "tests.app.test_nudges",
        "test_a_nudge_writes_one_record_one_held_push_and_one_event",
    ),
    Trigger.call_out: (
        "tests.app.test_nudges",
        "test_a_call_out_unlocks_at_60_minutes_and_goes_once",
    ),
    # The moment job's trigger command (W15b, wp4-moment-job).
    Trigger.snap_now: (
        "tests.app.test_moment_service",
        "test_the_trigger_writes_one_event_and_one_exempt_snap_now_push",
    ),
}

UNWIRED = {Trigger.partner_live_snap, Trigger.chat_message, Trigger.reaction}


def test_every_trigger_has_exactly_one_rule() -> None:
    assert set(POLICY) == set(Trigger)
    assert set(POLICY) == set(CATALOGUE)


def test_a_trigger_without_a_rule_is_reported() -> None:
    # Negative control: the completeness check names a trigger left out of the table.
    partial = {t: r for t, r in POLICY.items() if t is not Trigger.week_closed}
    assert set(Trigger) - set(partial) == {Trigger.week_closed}


def test_the_unwired_rows_are_exactly_the_partner_snap_and_chat_triggers() -> None:
    assert {t for t, rule in POLICY.items() if rule.timing is Timing.unwired} == UNWIRED


@pytest.mark.parametrize("trigger", sorted(set(Trigger) - UNWIRED))
def test_every_wired_trigger_names_an_existing_producer_test(trigger: Trigger) -> None:
    assert POLICY[trigger].timing in {Timing.immediate, Timing.scheduled}
    module, name = PRODUCER_TESTS[trigger]
    assert callable(getattr(importlib.import_module(module), name, None)), (module, name)


def test_the_producer_table_names_every_wired_trigger_and_nothing_else() -> None:
    assert set(PRODUCER_TESTS) == set(Trigger) - UNWIRED


def test_the_quiet_policies_of_ac_7_3() -> None:
    assert POLICY[Trigger.snap_now].quiet is QuietPolicy.exempt  # never held, mid-session
    assert POLICY[Trigger.partner_live_snap].quiet is QuietPolicy.silent  # not held, no sound
    others = set(Trigger) - {Trigger.snap_now, Trigger.partner_live_snap}
    assert {POLICY[t].quiet for t in others} == {QuietPolicy.hold}


def test_snap_now_proof_to_verify_and_session_missed_cannot_be_switched_off() -> None:
    locked = {t for t, rule in POLICY.items() if not rule.opt_out_allowed}
    assert locked == {
        Trigger.snap_now,
        Trigger.session_finished,
        Trigger.verification_pending,
        Trigger.session_missed,
    }


def test_the_recipients_follow_the_brief_table() -> None:
    expected = {
        Trigger.plan_not_set: Recipient.self_,
        Trigger.plan_locked: Recipient.both,
        Trigger.slot_starting: Recipient.self_,
        Trigger.partner_due: Recipient.partner,
        Trigger.session_started: Recipient.partner,
        Trigger.snap_now: Recipient.self_,
        Trigger.partner_live_snap: Recipient.partner,
        Trigger.session_finished: Recipient.partner,
        Trigger.verification_pending: Recipient.verifier,
        Trigger.proof_approved: Recipient.owner,
        Trigger.proof_disputed: Recipient.owner,
        Trigger.slot_overdue: Recipient.partner,
        Trigger.day_ending: Recipient.self_,
        Trigger.session_missed: Recipient.partner,  # the rescue offer; the owner's is in-app
        Trigger.rescue_expiring: Recipient.partner,
        Trigger.week_closed: Recipient.both,
        Trigger.nudge: Recipient.recipient,
        Trigger.call_out: Recipient.recipient,
        Trigger.chat_message: Recipient.recipient,
        Trigger.reaction: Recipient.recipient,
    }
    assert {t: rule.recipient for t, rule in POLICY.items()} == expected


def test_the_table_is_read_only() -> None:
    with pytest.raises(TypeError):
        POLICY[Trigger.nudge] = POLICY[Trigger.call_out]  # type: ignore[index]
