"""Reports and the admin queue on the fakes (AC-9.1, ARCHITECTURE 6; W10 wp9-report-block-admin).

One event per command and none for a refusal (AC-X2); the report lands in the admin queue with its
24-hour review target; payloads carry ids and codes only; nobody is pushed.
"""

from __future__ import annotations

import json
import uuid
from datetime import timedelta

import pytest

from cotraining.app.ports import BlockRecord, ReportRecord
from cotraining.app.trust.model import ReportNotFound, ReportTargetNotFound, TrustConflict
from cotraining.domain.trust import ReportOutcome, ReportReason, ReportTargetKind
from tests.app.checkin_support import first_session, locked_week, submitted
from tests.app.planning_support import Pair, planned
from tests.app.trust_support import TrustWorld

PROFILE = ReportTargetKind.PROFILE
SESSION = ReportTargetKind.SESSION
REPORT_KEYS = {"report_id", "user_id", "pact_id", "target_kind", "target_id", "reason"}


@pytest.fixture
def world() -> TrustWorld:
    return TrustWorld()


async def _pair(world: TrustWorld) -> Pair:
    pair = await world.pair()
    await locked_week(world, pair)
    return pair


async def _refused(world: TrustWorld, call: object, error: type[Exception]) -> None:
    before = world.everything()
    with pytest.raises(error):
        await call  # type: ignore[misc]
    assert world.everything() == before


# --- filing (AC-9.1) -------------------------------------------------------------------------


async def test_a_profile_report_on_the_partner_lands_in_the_queue(world: TrustWorld) -> None:
    pair = await _pair(world)
    outbox = len(world.outbox.rows)
    events = len(world.events)
    receipt = await world.reports.file(pair.a, PROFILE, pair.b, ReportReason.HARASSMENT)
    assert len(world.events) == events + 1
    event = world.events[-1]
    assert event.type == "report_filed"
    assert event.pact_id == pair.pact_id and event.actor_id == pair.a
    assert dict(event.payload) == {
        "report_id": str(receipt.id),
        "user_id": str(pair.a),
        "pact_id": str(pair.pact_id),
        "target_kind": "profile",
        "target_id": str(pair.b),
        "reason": "harassment",
    }
    assert set(event.payload) == REPORT_KEYS
    row = world.trust_store.tables.reports[receipt.id]
    assert (row.status, row.reporter_id, row.target_id) == ("open", pair.a, pair.b)
    assert row.due_at == row.created_at + timedelta(hours=world.settings.report_review_hours)
    assert len(world.outbox.rows) == outbox  # nobody is pushed (D6)
    queue = await world.admin.queue()
    assert [v.id for v in queue] == [receipt.id]
    assert queue[0].overdue is False and queue[0].on_hold is False


async def test_a_session_report_on_the_partners_check_in(world: TrustWorld) -> None:
    pair = await _pair(world)
    session = await submitted(world, pair.b, first_session(world, pair.b))
    receipt = await world.reports.file(pair.a, SESSION, session.id, ReportReason.UNSAFE)
    row = world.trust_store.tables.reports[receipt.id]
    assert (row.target_kind, row.target_id, row.pact_id) == ("session", session.id, pair.pact_id)
    assert world.events[-1].type == "report_filed"


async def test_unreachable_targets_answer_one_not_found(world: TrustWorld) -> None:
    pair = await _pair(world)
    stranger = await world.user("z")
    own = await submitted(world, pair.a, first_session(world, pair.a))
    not_started = first_session(world, pair.b)
    reason = ReportReason.OTHER
    for kind, target in (
        (PROFILE, stranger),
        (PROFILE, pair.a),  # oneself
        (PROFILE, uuid.uuid4()),
        (SESSION, own.id),  # the reporter's own session
        (SESSION, not_started.id),  # no check-in to report
        (SESSION, uuid.uuid4()),
    ):
        await _refused(
            world, world.reports.file(pair.a, kind, target, reason), ReportTargetNotFound
        )
    # A stranger cannot report a member's session either.
    partner_session = await submitted(world, pair.b, first_session(world, pair.b))
    await _refused(
        world,
        world.reports.file(stranger, SESSION, partner_session.id, reason),
        ReportTargetNotFound,
    )


async def test_block_then_report_files_on_the_pact_the_block_ended(world: TrustWorld) -> None:
    # Review F-M2: a member who blocks first can still report the person they blocked.
    pair = await _pair(world)
    await world.pacts.block(pair.a, pair.pact_id)
    receipt = await world.reports.file(pair.a, PROFILE, pair.b, ReportReason.HARASSMENT)
    row = world.trust_store.tables.reports[receipt.id]
    assert (row.reporter_id, row.target_kind, row.target_id, row.pact_id) == (
        pair.a,
        "profile",
        pair.b,
        pair.pact_id,
    )
    assert world.events[-1].type == "report_filed"
    assert [v.id for v in await world.admin.queue()] == [receipt.id]
    # A block gives neither person a path to a stranger, and a stranger none to either of them.
    stranger = await world.user("z")
    await _refused(
        world,
        world.reports.file(stranger, PROFILE, pair.a, ReportReason.OTHER),
        ReportTargetNotFound,
    )


async def test_the_blocked_person_reports_the_blockers_profile(world: TrustWorld) -> None:
    # W11b decision 1 (review RT1, RT2): the block ended the blocker's membership, and the
    # blocker's block row on the reporter is the evidence that the two were partners.
    pair = await _pair(world)
    await world.pacts.block(pair.a, pair.pact_id)
    receipt = await world.reports.file(pair.b, PROFILE, pair.a, ReportReason.HARASSMENT)
    row = world.trust_store.tables.reports[receipt.id]
    assert (row.reporter_id, row.target_kind, row.target_id, row.pact_id) == (
        pair.b,
        "profile",
        pair.a,
        pair.pact_id,
    )
    assert world.events[-1].type == "report_filed"
    assert [v.id for v in await world.admin.queue()] == [receipt.id]


async def test_a_blocked_person_gains_no_path_to_anyone_else(world: TrustWorld) -> None:
    pair = await _pair(world)
    await world.pacts.block(pair.a, pair.pact_id)
    stranger = await world.user("z")
    reason = ReportReason.OTHER
    for reporter, target in (
        (stranger, pair.a),
        (stranger, pair.b),
        (pair.b, stranger),
        (pair.a, stranger),
        (pair.b, uuid.uuid4()),
    ):
        await _refused(
            world, world.reports.file(reporter, PROFILE, target, reason), ReportTargetNotFound
        )


async def test_both_directions_blocked_each_reports_the_other(world: TrustWorld) -> None:
    pair = await _pair(world)
    await world.pacts.block(pair.a, pair.pact_id)
    # The pact has stopped running, so the block command would refuse pair.b's block on it; the
    # second row is written to the store directly.
    assert await world.trust_store.insert_block(
        BlockRecord(
            blocker_id=pair.b, blocked_id=pair.a, pact_id=pair.pact_id, created_at=world.clock.now()
        )
    )
    on_b = await world.reports.file(pair.a, PROFILE, pair.b, ReportReason.HARASSMENT)
    on_a = await world.reports.file(pair.b, PROFILE, pair.a, ReportReason.HARASSMENT)
    reports = world.trust_store.tables.reports
    assert (reports[on_b.id].target_id, reports[on_b.id].pact_id) == (pair.b, pair.pact_id)
    assert (reports[on_a.id].target_id, reports[on_a.id].pact_id) == (pair.a, pair.pact_id)


async def test_a_member_who_left_without_a_block_is_not_reportable(world: TrustWorld) -> None:
    # The negative control (W10 decision 19): leaving writes no block row, so neither side has a
    # path to the other and both get the stranger's 404.
    pair = await _pair(world)
    await world.pacts.leave(pair.a, pair.pact_id)
    for reporter, target in ((pair.b, pair.a), (pair.a, pair.b)):
        await _refused(
            world,
            world.reports.file(reporter, PROFILE, target, ReportReason.OTHER),
            ReportTargetNotFound,
        )


async def test_a_second_open_report_on_the_target_writes_nothing(world: TrustWorld) -> None:
    pair = await _pair(world)
    first = await world.reports.file(pair.a, PROFILE, pair.b, ReportReason.HARASSMENT)
    before = world.everything()
    # The same reason: another reason is its own report (W10 decision 3, rework round 2).
    again = await world.reports.file(pair.a, PROFILE, pair.b, ReportReason.HARASSMENT)
    assert again == first
    assert world.everything() == before
    # The partner may report back: a different reporter, a different target.
    await world.reports.file(pair.b, PROFILE, pair.a, ReportReason.OTHER)
    assert len(world.trust_store.tables.reports) == 2


async def test_no_report_payload_carries_a_name_or_text(world: TrustWorld) -> None:
    pair = await _pair(world)
    await world.reports.file(pair.a, PROFILE, pair.b, ReportReason.OTHER)
    text = json.dumps(dict(world.events[-1].payload))
    for value in ("user-synthetic-a", "user-synthetic-b", "forfeit-synthetic", "label-synthetic"):
        assert value not in text


# --- the admin queue (ARCHITECTURE 6) -----------------------------------------------------------


async def test_the_queue_orders_by_due_and_flags_overdue_at_the_edge(world: TrustWorld) -> None:
    pair = await _pair(world)
    older = await world.reports.file(pair.a, PROFILE, pair.b, ReportReason.HARASSMENT)
    world.clock.advance(timedelta(hours=1))
    newer = await world.reports.file(pair.b, PROFILE, pair.a, ReportReason.UNSAFE)
    due = world.trust_store.tables.reports[older.id].due_at
    world.at(due - timedelta(seconds=1))
    queue = await world.admin.queue()
    assert [v.id for v in queue] == [older.id, newer.id]
    assert [v.overdue for v in queue] == [False, False]
    world.at(due)
    assert [v.overdue for v in await world.admin.queue()] == [True, False]
    # A closed report goes after the open ones and is never overdue.
    await world.admin.close(pair.a, older.id, ReportOutcome.NO_ACTION)
    queue = await world.admin.queue()
    assert [v.id for v in queue] == [newer.id, older.id]
    assert queue[1].overdue is False and queue[1].status == "closed"


async def test_close_writes_one_event_and_refuses_a_closed_report(world: TrustWorld) -> None:
    pair = await _pair(world)
    admin = await world.user("admin")
    receipt = await world.reports.file(pair.a, PROFILE, pair.b, ReportReason.HARASSMENT)
    events = len(world.events)
    view = await world.admin.close(admin, receipt.id, ReportOutcome.ACTION_TAKEN)
    assert len(world.events) == events + 1
    assert world.events[-1].type == "report_closed"
    assert dict(world.events[-1].payload) == {
        "report_id": str(receipt.id),
        "user_id": str(admin),
        "pact_id": str(pair.pact_id),
        "outcome": "action_taken",
    }
    assert (view.status, view.outcome, view.closed_at) == (
        "closed",
        "action_taken",
        world.clock.now(),
    )
    with pytest.raises(TrustConflict) as caught:
        await world.admin.close(admin, receipt.id, ReportOutcome.NO_ACTION)
    assert caught.value.code == "report_closed"
    assert len(world.events) == events + 1
    await _refused(
        world, world.admin.close(admin, uuid.uuid4(), ReportOutcome.NO_ACTION), ReportNotFound
    )
    await _refused(world, world.admin.get(uuid.uuid4()), ReportNotFound)


async def test_a_legal_hold_is_placed_and_released_as_events(world: TrustWorld) -> None:
    pair = await _pair(world)
    admin = await world.user("admin")
    receipt = await world.reports.file(pair.a, PROFILE, pair.b, ReportReason.UNSAFE)
    held = await world.admin.place_hold(admin, receipt.id)
    assert held.on_hold is True
    placed = world.events[-1]
    assert placed.type == "legal_hold_placed"
    assert set(placed.payload) == {
        "report_id",
        "user_id",
        "pact_id",
        "hold_id",
        "subject_kind",
        "subject_id",
    }
    assert placed.payload["subject_id"] == str(pair.b)
    with pytest.raises(TrustConflict) as caught:
        await world.admin.place_hold(admin, receipt.id)
    assert caught.value.code == "hold_active"
    released = await world.admin.release_hold(admin, receipt.id)
    assert released.on_hold is False
    assert world.events[-1].type == "legal_hold_released"
    (hold,) = world.trust_store.tables.holds.values()
    assert (hold.released_by, hold.released_at) == (admin, world.clock.now())  # history kept
    with pytest.raises(TrustConflict) as caught:
        await world.admin.release_hold(admin, receipt.id)
    assert caught.value.code == "no_hold"
    # A closed report's target can still be held.
    await world.admin.close(admin, receipt.id, ReportOutcome.NO_ACTION)
    assert (await world.admin.place_hold(admin, receipt.id)).on_hold is True


async def test_two_reports_on_one_target_share_its_hold(world: TrustWorld) -> None:
    # W10 decision 11 (review F-m4): a hold is per target, so a second report on the same target
    # reads the same hold, and releasing it from either report releases the target.
    pair = await _pair(world)
    admin = await world.user("admin")
    first = await world.reports.file(pair.a, PROFILE, pair.b, ReportReason.UNSAFE)
    await world.admin.place_hold(admin, first.id)
    # A second reporter cannot exist in a two-person pact, so the same reporter reports again
    # once the first report is closed: the open-report check passes and the target is shared.
    await world.admin.close(admin, first.id, ReportOutcome.NO_ACTION)
    second = await world.reports.file(pair.a, PROFILE, pair.b, ReportReason.HARASSMENT)
    assert second.id != first.id
    assert (await world.admin.get(second.id)).on_hold is True
    with pytest.raises(TrustConflict) as caught:
        await world.admin.place_hold(admin, second.id)
    assert caught.value.code == "hold_active"
    released = await world.admin.release_hold(admin, second.id)
    assert released.on_hold is False
    assert (await world.admin.get(first.id)).on_hold is False
    (hold,) = world.trust_store.tables.holds.values()
    assert world.events[-1].payload["hold_id"] == str(hold.id)


# --- rework round 2 (W10 decisions 3, 19 and 20) ----------------------------------------------


async def test_block_then_report_a_session_from_the_pact_the_block_ended(world: TrustWorld) -> None:
    # Review F-m19: the blocker is no longer a current member, yet may report the checked-in
    # session of the person they blocked, from the pact they shared.
    pair = await _pair(world)
    session = await submitted(world, pair.b, first_session(world, pair.b))
    await world.pacts.block(pair.a, pair.pact_id)
    receipt = await world.reports.file(pair.a, SESSION, session.id, ReportReason.UNSAFE)
    row = world.trust_store.tables.reports[receipt.id]
    assert (row.reporter_id, row.target_kind, row.target_id, row.pact_id) == (
        pair.a,
        "session",
        session.id,
        pair.pact_id,
    )
    assert world.events[-1].type == "report_filed"


async def test_block_then_report_a_session_from_a_second_pact_the_block_ended(
    world: TrustWorld,
) -> None:
    # The block is pair-level (decision 17), so the same holds in a second shared pact.
    pair = await world.pair()
    second = Pair(pact_id=(await world.active(pair.a, pair.b)).id, a=pair.a, b=pair.b, tz=pair.tz)
    await planned(world, pair)
    await planned(world, second)
    world.at(world.lock_instant(pair))
    await world.tick.auto_plan_due()
    await world.tick.lock_due()
    week = world.week_record(second)
    session = next(s for s in world.sessions_of(pair.b) if s.pact_week_id == week.id)
    session = await submitted(world, pair.b, session)
    await world.pacts.block(pair.a, pair.pact_id)
    receipt = await world.reports.file(pair.a, SESSION, session.id, ReportReason.HARASSMENT)
    assert world.trust_store.tables.reports[receipt.id].pact_id == second.pact_id


async def test_a_left_member_without_a_block_still_cannot_report_a_session(
    world: TrustWorld,
) -> None:
    pair = await _pair(world)
    session = await submitted(world, pair.b, first_session(world, pair.b))
    await world.pacts.leave(pair.a, pair.pact_id)
    await _refused(
        world,
        world.reports.file(pair.a, SESSION, session.id, ReportReason.OTHER),
        ReportTargetNotFound,
    )


async def test_a_duplicate_that_loses_to_a_closed_report_files_a_new_report(
    world: TrustWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Review F-m14: the insert lost to a concurrent open report (ON CONFLICT answered nothing),
    # which then closed before it could be read back: the report is filed, not answered 404.
    pair = await _pair(world)
    store = world.trust_store
    real_insert = store.insert_report
    lost: list[uuid.UUID] = []

    async def insert_once_lost(report: ReportRecord) -> bool:
        if not lost:
            lost.append(report.id)
            return False
        return await real_insert(report)

    monkeypatch.setattr(store, "insert_report", insert_once_lost)
    events = len(world.events)
    receipt = await world.reports.file(pair.a, PROFILE, pair.b, ReportReason.HARASSMENT)
    assert lost == [receipt.id]  # the second pass filed the report under the same id
    assert [r.id for r in store.tables.reports.values()] == [receipt.id]
    assert store.tables.reports[receipt.id].status == "open"
    assert len(world.events) == events + 1


async def test_a_second_report_with_a_different_reason_is_recorded(world: TrustWorld) -> None:
    # Review F-m21: another reason on the same open target is its own report and event.
    pair = await _pair(world)
    first = await world.reports.file(pair.a, PROFILE, pair.b, ReportReason.HARASSMENT)
    second = await world.reports.file(pair.a, PROFILE, pair.b, ReportReason.UNSAFE)
    assert second != first
    rows = world.trust_store.tables.reports
    assert {rows[first.id].reason, rows[second.id].reason} == {"harassment", "unsafe"}
    filed = [e for e in world.events if e.type == "report_filed"]
    assert [e.payload["reason"] for e in filed] == ["harassment", "unsafe"]
    # The same reason again is still the first one's receipt and writes nothing.
    before = world.everything()
    assert await world.reports.file(pair.a, PROFILE, pair.b, ReportReason.UNSAFE) == second
    assert world.everything() == before


async def test_a_hold_can_be_placed_and_released_on_a_closed_report(world: TrustWorld) -> None:
    # Review F-m13, W10 decision 20: a hold preserves evidence by target, so a legal request
    # that arrives after the review closed the report can still freeze it.
    pair = await _pair(world)
    admin = await world.user("admin")
    receipt = await world.reports.file(pair.a, PROFILE, pair.b, ReportReason.UNSAFE)
    await world.admin.close(admin, receipt.id, ReportOutcome.NO_ACTION)
    held = await world.admin.place_hold(admin, receipt.id)
    assert (held.status, held.on_hold) == ("closed", True)
    assert world.events[-1].type == "legal_hold_placed"
    released = await world.admin.release_hold(admin, receipt.id)
    assert (released.status, released.on_hold) == ("closed", False)
    assert world.events[-1].type == "legal_hold_released"
