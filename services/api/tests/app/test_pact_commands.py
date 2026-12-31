"""Pact commands on the fakes: one event per command, none for a refusal (AC-X2, AC-2.1 to 2.5)."""

from __future__ import annotations

import copy
import dataclasses
import json
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest

from cotraining.app.pact.commands import NoLiveSession
from cotraining.app.pact.model import (
    InviteNotFound,
    InviteRateLimited,
    PactConflict,
    PactNotFound,
)
from cotraining.app.ports import LiveSessionProbe, PactRecord
from cotraining.settings import DEFAULTS
from tests.app.checkin_support import CheckInWorld, first_session, locked_week
from tests.app.pact_support import PactWorld
from tests.app.planning_support import Pair, planned

FORFEIT_WORD = "forfeit-synthetic"


@pytest.fixture
def world() -> PactWorld:
    return PactWorld()


async def _refused(
    world: PactWorld, call: Callable[[], Awaitable[object]], error: type[Exception], code: str = ""
) -> None:
    """``call`` raises ``error`` (with ``code`` for a conflict) and writes nothing at all."""
    events = len(world.events)
    pacts = copy.deepcopy(world.pact_store.tables)
    with pytest.raises(error) as caught:
        await call()
    if code:
        assert isinstance(caught.value, PactConflict)
        assert caught.value.code == code
    assert len(world.events) == events
    assert world.pact_store.tables == pacts


def _last(world: PactWorld) -> tuple[str, dict[str, object]]:
    event = world.events[-1]
    return event.type, dict(event.payload)


# --- create, invite, accept (AC-2.1, AC-2.2) ----------------------------------------------------


async def test_create_writes_one_event_and_a_pending_pact(world: PactWorld) -> None:
    a = await world.user("a", timezone="America/New_York")
    before = len(world.events)
    pact = await world.pacts.create(a, DEFAULTS.pact_length_weeks_default, "forfeit-synthetic")
    assert len(world.events) == before + 1
    kind, payload = _last(world)
    assert kind == "pact_created"
    assert payload == {"pact_id": str(pact.id), "user_id": str(a), "length_weeks": 4}
    assert world.events[-1].pact_id == pact.id and world.events[-1].actor_id == a
    assert pact.status == "pending"
    assert pact.timezone == "America/New_York"
    assert [m.user_id for m in pact.members] == [a]


@pytest.mark.parametrize("weeks", [0, DEFAULTS.pact_length_weeks_range.max + 1])
async def test_create_refuses_a_length_outside_the_range(world: PactWorld, weeks: int) -> None:
    a = await world.user("a")
    await _refused(world, lambda: world.pacts.create(a, weeks, None), PactConflict)


async def test_invite_is_returned_once_and_stored_hashed(world: PactWorld) -> None:
    a = await world.user("a")
    pact = await world.pacts.create(a, 4, None)
    invite = await world.pacts.issue_invite(a, pact.id)
    kind, payload = _last(world)
    assert kind == "invite_issued"
    assert payload == {
        "pact_id": str(pact.id),
        "user_id": str(a),
        "invite_id": str(invite.invite_id),
    }
    stored = world.pact_store.tables.invites[invite.invite_id]
    assert invite.code.encode() not in stored.code_hash
    assert stored.expires_at == world.clock.now() + timedelta(days=DEFAULTS.invite_days)


async def test_a_non_member_cannot_issue_an_invite(world: PactWorld) -> None:
    a, c = await world.user("a"), await world.user("c")
    pact = await world.pacts.create(a, 4, None)
    await _refused(world, lambda: world.pacts.issue_invite(c, pact.id), PactNotFound)
    await _refused(world, lambda: world.pacts.issue_invite(a, uuid.uuid4()), PactNotFound)


async def test_a_full_pact_issues_no_invite(world: PactWorld) -> None:
    a, b = await world.user("a"), await world.user("b")
    pact = await world.joined(a, b)
    await _refused(world, lambda: world.pacts.issue_invite(b, pact.id), PactConflict, "pact_full")


async def test_preview_shows_exactly_name_reliability_and_terms(world: PactWorld) -> None:
    a = await world.user("a")
    pact = await world.pacts.create(a, 6, "forfeit-synthetic: buy the coffee")
    invite = await world.pacts.issue_invite(a, pact.id)
    before = len(world.events)
    preview = await world.pacts.preview_invite(invite.code, "client-a")
    assert len(world.events) == before  # a read writes nothing
    assert preview.inviter_display_name == "user-synthetic-a"
    assert preview.reliability == DEFAULTS.reliability_scale
    assert (preview.terms.length_weeks, preview.terms.forfeit_text) == (6, pact.forfeit_text)


async def test_preview_is_rate_limited_per_client(world: PactWorld) -> None:
    a = await world.user("a")
    pact = await world.pacts.create(a, 4, None)
    invite = await world.pacts.issue_invite(a, pact.id)
    for _ in range(DEFAULTS.invite_requests_per_client):
        await world.pacts.preview_invite(invite.code, "client-a")
    with pytest.raises(InviteRateLimited):
        await world.pacts.preview_invite(invite.code, "client-a")
    await world.pacts.preview_invite(invite.code, "client-b")
    world.clock.advance(timedelta(minutes=DEFAULTS.invite_request_window_minutes))
    await world.pacts.preview_invite(invite.code, "client-a")


async def test_accept_writes_one_event_and_joins(world: PactWorld) -> None:
    a, b = await world.user("a"), await world.user("b")
    pact = await world.pacts.create(a, 4, None)
    invite = await world.pacts.issue_invite(a, pact.id)
    before = len(world.events)
    joined = await world.pacts.accept_invite(b, invite.code)
    assert len(world.events) == before + 1
    kind, payload = _last(world)
    assert kind == "invite_accepted"
    assert payload == {
        "pact_id": str(pact.id),
        "user_id": str(b),
        "invite_id": str(invite.invite_id),
    }
    assert [m.user_id for m in joined.members] == [a, b]
    assert joined.status == "pending"


async def test_an_invite_is_single_use_and_refuses_a_third_person(world: PactWorld) -> None:
    a, b, c = await world.user("a"), await world.user("b"), await world.user("c")
    pact = await world.pacts.create(a, 4, None)
    invite = await world.pacts.issue_invite(a, pact.id)
    await world.pacts.accept_invite(b, invite.code)
    await _refused(world, lambda: world.pacts.accept_invite(c, invite.code), InviteNotFound)
    await _refused(world, lambda: world.pacts.accept_invite(b, invite.code), InviteNotFound)
    with pytest.raises(InviteNotFound):
        await world.pacts.preview_invite(invite.code, "client-c")


async def test_a_second_invite_cannot_add_a_third_member(world: PactWorld) -> None:
    a, b, c = await world.user("a"), await world.user("b"), await world.user("c")
    pact = await world.pacts.create(a, 4, None)
    first = await world.pacts.issue_invite(a, pact.id)
    second = await world.pacts.issue_invite(a, pact.id)
    await world.pacts.accept_invite(b, first.code)
    await _refused(world, lambda: world.pacts.accept_invite(c, second.code), InviteNotFound)


async def test_own_unknown_and_expired_invites_are_refused(world: PactWorld) -> None:
    a, b = await world.user("a"), await world.user("b")
    pact = await world.pacts.create(a, 4, None)
    invite = await world.pacts.issue_invite(a, pact.id)
    await _refused(world, lambda: world.pacts.accept_invite(a, invite.code), InviteNotFound)
    unknown = "code-synthetic-" + uuid.uuid4().hex
    await _refused(world, lambda: world.pacts.accept_invite(b, unknown), InviteNotFound)
    world.clock.advance(timedelta(days=DEFAULTS.invite_days, seconds=-1))
    await world.pacts.preview_invite(invite.code, "client-b")  # one second before: still open
    world.clock.advance(timedelta(seconds=1))
    await _refused(world, lambda: world.pacts.accept_invite(b, invite.code), InviteNotFound)
    with pytest.raises(InviteNotFound):
        await world.pacts.preview_invite(invite.code, "client-b")


# --- sign (AC-2.3) -------------------------------------------------------------------------------


async def test_the_creator_alone_cannot_sign(world: PactWorld) -> None:
    a = await world.user("a")
    pact = await world.pacts.create(a, 4, None)
    await _refused(world, lambda: world.pacts.sign(a, pact.id, 3), PactConflict, "awaiting_partner")


async def test_the_pact_activates_only_when_both_have_signed(world: PactWorld) -> None:
    a, b = await world.user("a"), await world.user("b")
    pact = await world.joined(a, b)
    first = await world.pacts.sign(a, pact.id, 3)
    assert first.status == "pending"
    kind, payload = _last(world)
    assert kind == "pact_signed"
    assert payload == {"pact_id": str(pact.id), "user_id": str(a), "weekly_target": 3}
    await _refused(world, lambda: world.pacts.sign(a, pact.id, 3), PactConflict, "already_signed")
    second = await world.pacts.sign(b, pact.id, 5)  # differing targets are allowed
    assert second.status == "active"
    assert _last(world)[0] == "pact_activated"
    assert {(m.user_id, m.weekly_target) for m in second.members} == {(a, 3), (b, 5)}


async def test_both_sign_events_record_the_receive_consent_version(world: PactWorld) -> None:
    # W15a (AC-2.3, THREAT-MODEL T8): the version and locale of the text the signer read.
    a, b = await world.user("a"), await world.user("b")
    pact = await world.joined(a, b)
    await world.pacts.sign(a, pact.id, 3, consent_version="w5-1", consent_locale="da")
    kind, payload = _last(world)
    assert kind == "pact_signed"
    assert payload == {
        "pact_id": str(pact.id),
        "user_id": str(a),
        "weekly_target": 3,
        "consent_version": "w5-1",
        "consent_locale": "da",
    }
    await world.pacts.sign(b, pact.id, 5, consent_version="w5-1", consent_locale="en")
    kind, payload = _last(world)
    assert kind == "pact_activated"
    assert (payload["consent_version"], payload["consent_locale"], payload["weekly_target"]) == (
        "w5-1",
        "en",
        5,
    )


async def test_sign_refuses_a_target_outside_the_range(world: PactWorld) -> None:
    a, b = await world.user("a"), await world.user("b")
    pact = await world.joined(a, b)
    top = DEFAULTS.weekly_target_range.max + 1
    await _refused(
        world, lambda: world.pacts.sign(a, pact.id, top), PactConflict, "target_out_of_range"
    )


async def test_activation_sets_the_next_monday_and_the_end(world: PactWorld) -> None:
    # 2026-12-21 is a Monday: the pact starts the Monday after, never the same day.
    a, b = await world.user("a"), await world.user("b")
    pact = await world.active(a, b, length_weeks=4)
    assert pact.starts_on == date(2026, 12, 28)
    assert pact.ends_at == datetime(2027, 1, 24, 23, 0, tzinfo=UTC)  # 00:00 CET
    assert pact.activated_at == world.clock.now()


async def test_the_end_date_crosses_a_dst_change_in_the_pact_zone(world: PactWorld) -> None:
    world.clock.at = datetime(2027, 3, 10, 12, 0, tzinfo=UTC)  # a Wednesday, CET
    a, b = await world.user("a"), await world.user("b")
    pact = await world.active(a, b, length_weeks=4)
    assert pact.starts_on == date(2027, 3, 15)
    assert pact.ends_at == datetime(2027, 4, 11, 22, 0, tzinfo=UTC)  # 00:00 CEST


@pytest.mark.parametrize(
    ("at", "starts_on", "ends_at"),
    [
        # 2026-12-27 is a Sunday; the plan for 2026-12-28 locks at 20:00 CET (19:00 UTC).
        pytest.param(
            datetime(2026, 12, 27, 18, 59, tzinfo=UTC),
            date(2026, 12, 28),
            datetime(2027, 1, 24, 23, 0, tzinfo=UTC),
            id="before-the-lock",
        ),
        pytest.param(
            datetime(2026, 12, 27, 19, 0, tzinfo=UTC),
            date(2027, 1, 4),
            datetime(2027, 1, 31, 23, 0, tzinfo=UTC),
            id="at-the-lock",
        ),
        pytest.param(
            datetime(2026, 12, 27, 19, 1, tzinfo=UTC),
            date(2027, 1, 4),
            datetime(2027, 1, 31, 23, 0, tzinfo=UTC),
            id="after-the-lock",
        ),
    ],
)
async def test_activation_after_the_sunday_lock_starts_a_week_later(
    world: PactWorld, at: datetime, starts_on: date, ends_at: datetime
) -> None:
    # The first week's plan must still be open: a lock at or after activation moves the start.
    world.clock.at = at
    a, b = await world.user("a"), await world.user("b")
    pact = await world.active(a, b, length_weeks=4)
    assert pact.starts_on == starts_on
    assert pact.ends_at == ends_at


# --- pause and resume (AC-2.4) -------------------------------------------------------------------


async def test_pause_needs_the_partner_and_no_live_session(world: PactWorld) -> None:
    a, b = await world.user("a"), await world.user("b")
    pact = await world.active(a, b)
    await _refused(
        world, lambda: world.pacts.consent_pause(b, pact.id), PactConflict, "no_pause_request"
    )
    requested = await world.pacts.request_pause(a, pact.id)
    assert _last(world) == ("pause_requested", {"pact_id": str(pact.id), "user_id": str(a)})
    assert requested.pause_requested_by == a
    await _refused(
        world, lambda: world.pacts.consent_pause(a, pact.id), PactConflict, "own_pause_request"
    )
    world.live.live.add(pact.id)
    await _refused(
        world, lambda: world.pacts.consent_pause(b, pact.id), PactConflict, "live_session"
    )
    world.live.live.clear()
    paused = await world.pacts.consent_pause(b, pact.id)
    until = world.clock.now() + timedelta(days=DEFAULTS.pause_max_days)
    assert paused.status == "paused" and paused.paused_until == until
    assert _last(world) == (
        "pact_paused",
        {"pact_id": str(pact.id), "user_id": str(b), "paused_until": until.isoformat()},
    )
    resumed = await world.pacts.resume(a, pact.id)
    assert resumed.status == "active" and resumed.paused_until is None
    assert _last(world)[0] == "pact_resumed"


async def test_a_pending_pact_cannot_pause(world: PactWorld) -> None:
    a, b = await world.user("a"), await world.user("b")
    pact = await world.joined(a, b)
    await _refused(
        world, lambda: world.pacts.request_pause(a, pact.id), PactConflict, "illegal_transition"
    )


async def test_expired_pauses_resume_by_command(world: PactWorld) -> None:
    a, b = await world.user("a"), await world.user("b")
    pact = await world.active(a, b)
    await world.pacts.request_pause(a, pact.id)
    await world.pacts.consent_pause(b, pact.id)
    world.clock.advance(timedelta(days=DEFAULTS.pause_max_days, seconds=-1))
    assert await world.pacts.expire_pauses() == 0
    world.clock.advance(timedelta(seconds=1))
    before = len(world.events)
    assert await world.pacts.expire_pauses() == 1
    assert len(world.events) == before + 1
    assert _last(world) == ("pact_resumed", {"pact_id": str(pact.id)})
    assert world.events[-1].actor_id is None
    assert (await world.pacts.get(a, pact.id)).status == "active"


async def test_the_default_probe_reports_no_live_session() -> None:
    probe: LiveSessionProbe = NoLiveSession()
    assert await probe.is_live(uuid.uuid4()) is False


# --- leave, complete, renew (AC-2.5) ------------------------------------------------------------


async def test_leave_ends_the_pact_and_the_leaver_loses_access(world: PactWorld) -> None:
    a, b = await world.user("a"), await world.user("b")
    pact = await world.active(a, b)
    before = len(world.events)
    await world.pacts.leave(a, pact.id)
    assert len(world.events) == before + 1
    assert _last(world) == ("pact_ended", {"pact_id": str(pact.id), "user_id": str(a)})
    with pytest.raises(PactNotFound):
        await world.pacts.get(a, pact.id)
    assert not await world.pacts.is_member(a, pact.id)
    assert [p.id for p in await world.pacts.list_for(a)] == []
    seen = await world.pacts.get(b, pact.id)
    assert seen.status == "ended"
    assert next(m for m in seen.members if m.user_id == a).left_at == world.clock.now()
    await _refused(world, lambda: world.pacts.leave(b, pact.id), PactConflict, "terminal_state")
    await _refused(world, lambda: world.pacts.renew(b, pact.id), PactConflict, "partner_left")


async def test_a_pending_pact_can_be_left(world: PactWorld) -> None:
    a = await world.user("a")
    pact = await world.pacts.create(a, 4, None)
    await world.pacts.leave(a, pact.id)
    assert _last(world)[0] == "pact_ended"


async def test_complete_then_renew_makes_one_new_pending_pact(world: PactWorld) -> None:
    a, b = await world.user("a"), await world.user("b")
    pact = await world.active(a, b, length_weeks=1)
    await _refused(world, lambda: world.pacts.renew(a, pact.id), PactConflict, "illegal_transition")
    assert await world.pacts.complete_due() == 0
    assert pact.ends_at is not None
    world.clock.at = pact.ends_at
    assert await world.pacts.complete_due() == 1
    assert _last(world) == ("pact_completed", {"pact_id": str(pact.id)})

    before = len(world.events)
    renewed = await world.pacts.renew(b, pact.id)
    assert len(world.events) == before + 1
    kind, payload = _last(world)
    assert kind == "pact_renewed"
    assert payload == {"pact_id": str(pact.id), "user_id": str(b), "new_pact_id": str(renewed.id)}
    assert renewed.status == "pending" and renewed.renewed_from == pact.id
    assert (renewed.length_weeks, renewed.forfeit_text) == (1, pact.forfeit_text)
    assert {m.user_id for m in renewed.members} == {a, b}
    assert all(m.signed_at is None for m in renewed.members)
    old = await world.pacts.get(a, pact.id)
    assert old.status == "completed" and old.renewed_at == world.clock.now()
    await _refused(world, lambda: world.pacts.renew(a, pact.id), PactConflict, "already_renewed")
    # The new pact activates as any other: both sign again (AC-2.3).
    await world.pacts.sign(a, renewed.id, 3)
    assert (await world.pacts.sign(b, renewed.id, 3)).status == "active"


async def test_renew_is_refused_when_a_member_has_requested_deletion(world: PactWorld) -> None:
    """A member whose deletion is requested has left: no new pending pact holds them (F-M3)."""
    a, b = await world.user("a"), await world.user("b")
    pact = await world.active(a, b, length_weeks=1)
    assert pact.ends_at is not None
    world.clock.at = pact.ends_at
    assert await world.pacts.complete_due() == 1
    users = world.store.tables.users
    users[a] = dataclasses.replace(users[a], erasure_requested_at=world.clock.now())
    await _refused(world, lambda: world.pacts.renew(b, pact.id), PactConflict, "partner_left")
    assert len(world.pact_store.tables.pacts) == 1


async def test_list_for_names_the_current_pacts(world: PactWorld) -> None:
    a, b, c = await world.user("a"), await world.user("b"), await world.user("c")
    first = await world.joined(a, b)
    second = await world.pacts.create(a, 4, None)
    assert [p.id for p in await world.pacts.list_for(a)] == [first.id, second.id]
    assert [p.id for p in await world.pacts.list_for(b)] == [first.id]
    assert await world.pacts.list_for(c) == []


async def test_no_payload_carries_forfeit_text_a_name_or_a_code(world: PactWorld) -> None:
    a, b = await world.user("a"), await world.user("b")
    pact = await world.pacts.create(a, 4, "forfeit-synthetic: buy the coffee")
    invite = await world.pacts.issue_invite(a, pact.id)
    await world.pacts.accept_invite(b, invite.code)
    await world.pacts.sign(a, pact.id, 3)
    await world.pacts.sign(b, pact.id, 3)
    await world.pacts.request_pause(a, pact.id)
    await world.pacts.consent_pause(b, pact.id)
    await world.pacts.resume(b, pact.id)
    await world.pacts.leave(b, pact.id)
    assert world.pact_events() == [
        "pact_created",
        "invite_issued",
        "invite_accepted",
        "pact_signed",
        "pact_activated",
        "pause_requested",
        "pact_paused",
        "pact_resumed",
        "pact_ended",
    ]
    for event in world.events:
        text = json.dumps(dict(event.payload))
        for value in (FORFEIT_WORD, invite.code, "user-synthetic-a", "user-synthetic-b"):
            assert value not in text, (event.type, value)


# --- characterisation (wp9-report-block-admin, Step 1.1) -----------------------------------------


async def test_characterisation_leave_leaves_a_live_session_live() -> None:
    """Characterisation at 313dd99: a plain leave ends the pact but not its live session; the tick
    reads only sessions of active pacts, so nothing would end it later. The block closes that gap
    (``PactService.block``); this pins that ``leave`` itself is unchanged."""
    world = CheckInWorld()
    pair = await world.pair()
    await locked_week(world, pair)
    session = first_session(world, pair.a)
    world.at(session.slot_start_at)
    await world.checkin.start(pair.a, session.id)
    await world.pacts.leave(pair.a, pair.pact_id)
    assert world.row(session.id).status == "live"
    assert await world.planning_store.open_sessions(["live"]) == []


# --- block (AC-9.1, W10 wp9-report-block-admin) ---------------------------------------------------


async def test_block_ends_the_pact_silently_and_writes_one_event() -> None:
    world = CheckInWorld()
    pair = await world.pair()
    outbox = len(world.outbox.rows)
    events = len(world.events)
    await world.pacts.block(pair.a, pair.pact_id)
    assert len(world.events) == events + 1
    event = world.events[-1]
    assert event.type == "user_blocked"
    assert dict(event.payload) == {
        "pact_id": str(pair.pact_id),
        "user_id": str(pair.a),
        "blocked_id": str(pair.b),
        "ended_session_ids": [],
        "pact_ids": [str(pair.pact_id)],
    }
    assert world.pact_store.tables.pacts[pair.pact_id].status == "ended"
    left = world.pact_store.tables.members[(pair.pact_id, pair.a)].left_at
    assert left == world.clock.now()
    (block,) = world.trust_store.tables.blocks.values()
    assert (block.blocker_id, block.blocked_id, block.pact_id) == (pair.a, pair.b, pair.pact_id)
    assert len(world.outbox.rows) == outbox  # the partner is never pushed or told
    # The blocker loses the pact at once; the partner reads an ended pact (W4 decision 10).
    with pytest.raises(PactNotFound):
        await world.pacts.get(pair.a, pair.pact_id)
    assert (await world.pacts.get(pair.b, pair.pact_id)).status == "ended"


async def test_block_ends_a_live_session_as_pact_ended() -> None:
    world = CheckInWorld()
    pair = await world.pair()
    await locked_week(world, pair)
    session = first_session(world, pair.b)
    world.at(session.slot_start_at)
    await world.checkin.start(pair.b, session.id)
    assert world.row(session.id).status == "live"
    world.at(session.slot_start_at + timedelta(minutes=5))
    await world.pacts.block(pair.a, pair.pact_id)
    row = world.row(session.id)
    assert (row.status, row.missed_reason, row.missed_at) == (
        "missed",
        "pact_ended",
        world.clock.now(),
    )
    assert world.events[-1].type == "user_blocked"
    assert world.events[-1].payload["ended_session_ids"] == [str(session.id)]
    assert "session_missed" not in [e.type for e in world.events[-1:]]
    assert not await world.planning_store.has_live_session(pair.pact_id)


async def test_block_refuses_without_a_partner_or_a_membership(world: PactWorld) -> None:
    a, b, c = await world.user("a"), await world.user("b"), await world.user("c")
    alone = await world.pacts.create(a, 4, None)
    await _refused(world, lambda: world.pacts.block(a, alone.id), PactConflict, "no_partner")
    pact = await world.active(a, b)
    await _refused(world, lambda: world.pacts.block(c, pact.id), PactNotFound)
    await world.pacts.leave(b, pact.id)
    await _refused(world, lambda: world.pacts.block(b, pact.id), PactNotFound)
    assert world.trust_store.tables.blocks == {}


async def test_a_blocked_pair_cannot_form_a_new_pact(world: PactWorld) -> None:
    a, b, c = await world.user("a"), await world.user("b"), await world.user("c")
    pact = await world.active(a, b)
    await world.pacts.block(a, pact.id)
    # B, blocked by A, cannot join A's new pact; nor A B's. Same answer as a bad code.
    from_a = await world.pacts.create(a, 4, None)
    code_a = (await world.pacts.issue_invite(a, from_a.id)).code
    await _refused(world, lambda: world.pacts.accept_invite(b, code_a), InviteNotFound)
    from_b = await world.pacts.create(b, 4, None)
    code_b = (await world.pacts.issue_invite(b, from_b.id)).code
    await _refused(world, lambda: world.pacts.accept_invite(a, code_b), InviteNotFound)
    # Anyone else still joins.
    joined = await world.pacts.accept_invite(c, code_a)
    assert {m.user_id for m in joined.members} == {a, c}


# --- a block is pair-level (W10 decisions 17 and 18, rework round 2) ----------------------------


@pytest.mark.parametrize("blocker_is_a", [True, False])
async def test_renew_refuses_a_pair_one_of_whom_blocked_the_other(
    world: PactWorld, blocker_is_a: bool
) -> None:
    # Review F-M3: a completed pact is not ended by the block, so renew must consult the pair.
    a, b = await world.user("a"), await world.user("b")
    done = await world.active(a, b, length_weeks=1)
    running = await world.active(a, b)
    assert done.ends_at is not None
    world.clock.at = done.ends_at
    assert await world.pacts.complete_due() == 1
    blocker, blocked = (a, b) if blocker_is_a else (b, a)
    await world.pacts.block(blocker, running.id)
    # Either member of the completed pact gets the answer of a partner who left: no new pact,
    # no event, and the completed pact stays completed.
    await _refused(world, lambda: world.pacts.renew(blocked, done.id), PactConflict, "partner_left")
    await _refused(world, lambda: world.pacts.renew(blocker, done.id), PactConflict, "partner_left")
    assert world.pact_store.tables.pacts[done.id].status == "completed"
    assert not any(p.renewed_from == done.id for p in world.pact_store.tables.pacts.values())


async def test_renew_refuses_once_for_a_blocked_pair_with_a_requested_deletion(
    world: PactWorld,
) -> None:
    # Round 4 of wp9-erasure-export-retention: the renewal keeps both checks (main's block test,
    # this slice's requested-deletion test); with both true it refuses once, the same answer.
    a, b = await world.user("a"), await world.user("b")
    done = await world.active(a, b, length_weeks=1)
    running = await world.active(a, b)
    assert done.ends_at is not None
    world.clock.at = done.ends_at
    assert await world.pacts.complete_due() == 1
    await world.pacts.block(a, running.id)
    users = world.store.tables.users
    users[a] = dataclasses.replace(users[a], erasure_requested_at=world.clock.now())
    before = len(world.events)
    await _refused(world, lambda: world.pacts.renew(b, done.id), PactConflict, "partner_left")
    assert len(world.events) == before
    assert world.pact_store.tables.pacts[done.id].status == "completed"
    assert not any(p.renewed_from == done.id for p in world.pact_store.tables.pacts.values())


async def test_a_block_ends_every_running_pact_the_pair_shares() -> None:
    # Review F-M4: active P1 (the route) and P2 with a live session each, paused P3, pending P4
    # end; completed P0 stays as history; A's pact P5 with C is untouched.
    world = CheckInWorld()
    pair = await world.pair()
    a, b = pair.a, pair.b
    c = await world.user("c")
    p2 = (await world.active(a, b)).id
    p3 = (await world.active(a, b)).id
    p4 = (await world.joined(a, b)).id
    p0 = (await world.active(a, b)).id
    p5 = (await world.active(a, c)).id
    await world.pacts.request_pause(a, p3)
    await world.pacts.consent_pause(b, p3)
    world.pact_store.tables.pacts[p0] = replace(
        world.pact_store.tables.pacts[p0], status="completed"
    )  # setup only: completion is due weeks later; the block never sees how it completed
    second = Pair(pact_id=p2, a=a, b=b, tz=pair.tz)
    await planned(world, pair)
    await planned(world, second)
    world.at(world.lock_instant(pair))
    await world.tick.auto_plan_due()
    await world.tick.lock_due()
    live = []
    for pact_id in (pair.pact_id, p2):
        week = world.week_record(Pair(pact_id=pact_id, a=a, b=b, tz=pair.tz))
        session = next(s for s in world.sessions_of(b) if s.pact_week_id == week.id)
        world.at(session.slot_start_at)
        await world.checkin.start(b, session.id)
        live.append(session.id)
    events = len(world.events)
    await world.pacts.block(a, pair.pact_id)
    now = world.clock.now()
    pacts = world.pact_store.tables.pacts
    members = world.pact_store.tables.members
    for ended in (pair.pact_id, p2, p3, p4):
        assert pacts[ended].status == "ended", ended
        assert members[(ended, a)].left_at == now
        assert members[(ended, b)].left_at is None  # the blocked partner reads an ended pact
    assert pacts[p0].status == "completed" and members[(p0, a)].left_at is None
    assert pacts[p5].status == "active" and members[(p5, a)].left_at is None
    for session_id in live:
        row = world.row(session_id)
        assert (row.status, row.missed_reason) == ("missed", "pact_ended")
    assert len(world.events) == events + 1  # one command, one event
    event = world.events[-1]
    assert event.type == "user_blocked" and event.pact_id == pair.pact_id
    assert event.payload["pact_ids"] == [str(pair.pact_id), *(str(p) for p in sorted([p2, p3, p4]))]
    ended_ids = event.payload["ended_session_ids"]
    assert isinstance(ended_ids, list)
    assert sorted(str(s) for s in ended_ids) == sorted(str(s) for s in live)
    (block,) = world.trust_store.tables.blocks.values()
    assert block.pact_id == pair.pact_id


async def test_a_block_locks_pacts_in_id_order_and_open_weeks_before_reading_live_sessions(
    world: PactWorld,
) -> None:
    # W10 decision 17 (review F-m12): pacts first, ascending id, whichever pact is in the route;
    # then for each ended pact its locked weeks before its live sessions are read.
    a, b = await world.user("a"), await world.user("b")
    ids = [(await world.active(a, b)).id for _ in range(3)]
    route = max(ids)
    world.pact_store.calls.clear()
    await world.pacts.block(a, route)
    calls = world.pact_store.calls
    locked = [p for kind, p in calls if kind == "lock_pact"]
    assert locked == sorted(ids)
    first_week_lock = calls.index(("lock_open_weeks", min(ids)))
    assert all(i < first_week_lock for i, (kind, _) in enumerate(calls) if kind == "lock_pact")
    for pact_id in ids:
        assert calls.index(("lock_open_weeks", pact_id)) < calls.index(
            ("live_sessions_of", pact_id)
        )


# --- completion after the last week (W12a) ---------------------------------------------------


async def test_complete_due_waits_while_a_week_is_open() -> None:
    world = CheckInWorld()
    pair = await world.pair(length_weeks=1)
    await locked_week(world, pair)
    pact = world.pact_store.tables.pacts[pair.pact_id]
    assert pact.ends_at is not None
    world.clock.at = pact.ends_at
    (week,) = world.planning_store.tables.weeks.values()
    assert week.status == "locked"
    events = len(world.events)

    assert await world.pacts.complete_due() == 0  # refused weeks_open: no event, still active
    assert world.pact_store.tables.pacts[pair.pact_id].status == "active"
    assert len(world.events) == events

    world.planning_store.tables.weeks[week.id] = replace(week, status="failed")
    assert await world.pacts.complete_due() == 1
    assert world.event_types()[events:] == ["pact_completed"]
    assert await world.pacts.complete_due() == 0  # AC-X3
    assert len(world.events) == events + 1


async def test_complete_ended_skips_a_failing_pact_and_counts_it(
    world: PactWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    a, b, c, d = [await world.user(n) for n in "abcd"]
    first = await world.active(a, b, length_weeks=1)
    second = await world.active(c, d, length_weeks=1)
    assert first.ends_at is not None and second.ends_at is not None
    world.clock.at = max(first.ends_at, second.ends_at)
    real = world.pact_store.lock_pact

    async def failing(pact_id: uuid.UUID) -> PactRecord | None:
        if pact_id == first.id:
            raise RuntimeError("synthetic fault")
        return await real(pact_id)

    monkeypatch.setattr(world.pact_store, "lock_pact", failing)

    report = await world.pacts.complete_ended()
    assert (report.done, report.failures) == (1, ("RuntimeError",))
    assert world.pact_store.tables.pacts[first.id].status == "active"
    assert world.pact_store.tables.pacts[second.id].status == "completed"
