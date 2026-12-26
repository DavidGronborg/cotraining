"""Pact commands on the fakes: one event per command, none for a refusal (AC-X2, AC-2.1 to 2.5)."""

from __future__ import annotations

import copy
import json
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, date, datetime, timedelta

import pytest

from cotraining.app.pact.commands import NoLiveSession
from cotraining.app.pact.model import (
    InviteNotFound,
    InviteRateLimited,
    PactConflict,
    PactNotFound,
)
from cotraining.app.ports import LiveSessionProbe
from cotraining.settings import DEFAULTS
from tests.app.pact_support import PactWorld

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
