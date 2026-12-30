"""The tick's erasure step on the fakes (W10, AC-9.2, ADR-05; W10 decision 4; rework round 2).

A held user's request is marked ``held`` and nothing of the user is touched; an unheld user is
anonymised in one command with one ``user_erased`` event whose actor is a fresh tombstone and
whose payload is empty; the user's export files go before their rows; a second beat changes
nothing (AC-X3). The event anonymisation itself runs on the database
(``tests/db/test_erasure_store.py``).

Rework round 2: a user still in a pact that has not ended is not anonymised and counts as
``blocked`` (F-M2); without a sink, or for a file whose delete failed, the export row stays
(F-M3); more held or blocked requests than the batch size cannot starve an open one (F-M5); a
request younger than ``erasure_settle_seconds`` waits (F-M1).

Review of round 2: a request whose completion or hold question raises is counted by class and
moved to the back, and the one behind it completes in the same beat (F-M1); a blocked request
past ``due_at`` counts as ``overdue`` (F-m2); blocked open requests cannot starve a held one
(F-m7); the projection lock comes before the erasure (F-m3).
"""

from __future__ import annotations

import dataclasses
import uuid
from datetime import timedelta

import pytest

from cotraining.app.chat.commands import ChatService
from cotraining.app.erasure.tick import ErasureTick
from cotraining.app.pact.model import PactConflict
from cotraining.app.ports import LegalHoldRecord
from cotraining.domain.chat import ReactionCode
from cotraining.settings import DEFAULTS
from tests.app.erasure_support import ErasureWorld
from tests.fakes import FakeUnitOfWork, InMemoryChatStore, InMemoryStatsStore, TrustLegalHold


async def _requested(world: ErasureWorld, name: str) -> uuid.UUID:
    user = await world.user(name)
    await world.erasure.request_erasure(user)
    return user


def _status(world: ErasureWorld, user: uuid.UUID) -> str:
    return next(r.status for r in world.erasure_store.tables.requests.values() if r.user_id == user)


async def test_an_unheld_user_is_completed_with_one_event_and_a_second_beat_is_a_no_op() -> None:
    world = ErasureWorld()
    a = await _requested(world, "a")
    world.settle()
    before = len(world.events)

    counts = await world.erasure_tick.complete_due()

    assert (counts.done, counts.held, counts.blocked) == (1, 0, 0)
    new = world.events[before:]
    assert [e.type for e in new] == ["user_erased"]
    erased = new[0]
    assert erased.actor_id is not None and erased.actor_id != a
    assert erased.payload == {}
    tables = world.erasure_store.tables
    assert tables.tombstones == [(a, erased.actor_id)]
    assert [r.status for r in tables.requests.values()] == ["done"]
    user = world.store.tables.users[a]
    assert (user.email, user.display_name) == (None, None)
    assert not [k for k, v in world.store.tables.identities.items() if v == a]

    again = await world.erasure_tick.complete_due()
    assert (again.done, again.held) == (0, 0)
    assert len(world.events) == before + 1


async def test_a_held_user_stays_held_and_untouched() -> None:
    world = ErasureWorld()
    a = await _requested(world, "a")
    b = await _requested(world, "b")
    world.hold.users.add(a)
    world.settle()
    before = len(world.events)

    counts = await world.erasure_tick.complete_due()

    assert (counts.done, counts.held) == (1, 1)
    statuses = {r.user_id: r.status for r in world.erasure_store.tables.requests.values()}
    assert statuses == {a: "held", b: "done"}
    assert world.store.tables.users[a].display_name == "user-synthetic-a"
    assert a not in world.erasure_store.tables.erased
    assert [e.type for e in world.events[before:]] == ["user_erased"]  # b's only

    # Still held next beat: asked again, nothing written; once released, completed.
    held_again = await world.erasure_tick.complete_due()
    assert (held_again.done, held_again.held) == (0, 1)
    world.hold.users.clear()
    released = await world.erasure_tick.complete_due()
    assert (released.done, released.held) == (1, 0)
    assert world.store.tables.users[a].display_name is None


async def test_a_hold_placed_from_a_report_defers_the_completion_until_released() -> None:
    # Round 4: the hold is the trust slice's own row (``legal_holds``), read with
    # ``SqlLegalHold``'s rule through ``TrustLegalHold``, not a stub's set.
    world = ErasureWorld()
    a = await _requested(world, "a")
    admin = await world.user("admin")
    tick = ErasureTick(
        uow_factory=world.uow,
        clock=world.clock,
        ids=world.ids,
        settings=world.settings,
        legal_hold=TrustLegalHold(world.trust_store),
        exports=world.sink,
    )
    hold = LegalHoldRecord(
        id=uuid.UUID(int=901),
        report_id=uuid.UUID(int=902),
        subject_kind="report_target",
        subject_id=a,
        placed_by=admin,
        placed_at=world.clock.now(),
    )
    world.trust_store.tables.holds[hold.id] = hold
    world.settle()

    held = await tick.complete_due()
    assert (held.done, held.held) == (0, 1)
    assert _status(world, a) == "held"
    assert world.store.tables.users[a].display_name == "user-synthetic-a"

    world.trust_store.tables.holds[hold.id] = dataclasses.replace(
        hold, released_at=world.clock.now(), released_by=admin
    )
    released = await tick.complete_due()
    assert (released.done, released.held) == (1, 0)
    assert _status(world, a) == "done"


async def test_the_users_export_files_go_before_their_rows() -> None:
    world = ErasureWorld()
    a = await world.user("a")
    record = await world.exports.request_export(a)
    assert record.sink_key in world.sink.files
    await world.erasure.request_erasure(a)
    world.settle()

    counts = await world.erasure_tick.complete_due()

    assert (counts.done, counts.exports_kept) == (1, 0)
    assert record.sink_key not in world.sink.files
    assert world.export_store.tables.rows == {}
    assert world.sink.rows_at_delete == [1]  # the row still existed when its file went (F-m9)


async def test_the_batch_takes_the_oldest_requests_first() -> None:
    world = ErasureWorld(settings=dataclasses.replace(DEFAULTS, erasure_batch=1))
    a = await _requested(world, "a")
    world.clock.advance(timedelta(minutes=1))
    b = await _requested(world, "b")
    world.settle()
    first = await world.erasure_tick.complete_due()
    assert first.done == 1
    assert a in world.erasure_store.tables.erased and b not in world.erasure_store.tables.erased
    await world.erasure_tick.complete_due()
    assert b in world.erasure_store.tables.erased


# --- Rework round 2 ---------------------------------------------------------------------------


async def test_a_member_of_an_active_pact_is_blocked_until_the_pact_ends() -> None:
    world = ErasureWorld()
    a = await _requested(world, "a")
    c = await world.user("c")
    pact = await world.active(a, c)  # joined in flight: the request's own leave came first
    world.settle()
    before = len(world.events)

    blocked = await world.erasure_tick.complete_due()

    assert (blocked.done, blocked.blocked) == (0, 1)
    assert a not in world.erasure_store.tables.erased
    assert world.store.tables.users[a].display_name == "user-synthetic-a"
    assert world.events[before:] == []  # bookkeeping only, no event
    request = next(iter(world.erasure_store.tables.requests.values()))
    assert (request.status, request.checked_at) == ("open", world.clock.now())

    await world.pacts.leave(c, pact.id)  # the partner leaves: the pact ends for both
    released = await world.erasure_tick.complete_due()
    assert (released.done, released.blocked) == (1, 0)
    assert a in world.erasure_store.tables.erased


async def test_without_a_sink_every_export_row_is_kept() -> None:
    world = ErasureWorld()
    a = await world.user("a")
    record = await world.exports.request_export(a)
    await world.erasure.request_erasure(a)
    world.settle()
    no_sink = ErasureTick(
        uow_factory=world.uow,
        clock=world.clock,
        ids=world.ids,
        settings=world.settings,
        legal_hold=world.hold,
        exports=None,
    )

    counts = await no_sink.complete_due()

    assert (counts.done, counts.exports_kept) == (1, 1)
    assert _status(world, a) == "done"
    assert list(world.export_store.tables.rows) == [record.id]  # the row still names the file
    assert record.sink_key in world.sink.files


async def test_one_failed_file_delete_keeps_only_its_row() -> None:
    world = ErasureWorld(settings=dataclasses.replace(DEFAULTS, export_reuse_minutes=0))
    a = await world.user("a")
    records = []
    for _ in range(3):
        records.append(await world.exports.request_export(a))
        world.clock.advance(timedelta(minutes=1))
    first, second, third = records
    world.sink.fail = {first.sink_key}
    await world.erasure.request_erasure(a)
    world.settle()

    counts = await world.erasure_tick.complete_due()

    assert (counts.done, counts.exports_kept) == (1, 1)
    assert counts.export_errors == ("OSError",)  # the class only, never the message
    assert _status(world, a) == "done"
    assert list(world.export_store.tables.rows) == [first.id]
    assert first.sink_key in world.sink.files
    assert second.sink_key not in world.sink.files and third.sink_key not in world.sink.files


async def test_more_held_requests_than_the_batch_cannot_starve_an_open_one() -> None:
    world = ErasureWorld(settings=dataclasses.replace(DEFAULTS, erasure_batch=2))
    held = [await _requested(world, f"held-{n}") for n in range(5)]
    world.hold.users.update(held)
    requests = world.erasure_store.tables.requests
    for request_id, request in list(requests.items()):
        requests[request_id] = dataclasses.replace(request, status="held")
    world.clock.advance(timedelta(minutes=1))
    late = await _requested(world, "late")
    world.settle()

    counts = await world.erasure_tick.complete_due()

    assert counts.done == 1
    assert _status(world, late) == "done"
    assert all(_status(world, h) == "held" for h in held)


async def test_blocked_requests_rotate_so_a_newer_one_completes_within_two_beats() -> None:
    world = ErasureWorld(settings=dataclasses.replace(DEFAULTS, erasure_batch=3))
    blocked = []
    for n in range(3):
        user = await _requested(world, f"blocked-{n}")
        await world.active(user, await world.user(f"partner-{n}"))
        blocked.append(user)
        world.clock.advance(timedelta(seconds=1))
    fourth = await _requested(world, "fourth")
    world.settle()

    first = await world.erasure_tick.complete_due()
    second = await world.erasure_tick.complete_due()

    assert (first.done, first.blocked) == (0, 3)
    assert second.done == 1
    assert _status(world, fourth) == "done"
    assert all(_status(world, b) == "open" for b in blocked)


async def test_a_request_younger_than_the_settle_delay_waits() -> None:
    world = ErasureWorld()
    a = await _requested(world, "a")
    world.clock.advance(timedelta(seconds=world.settings.erasure_settle_seconds - 1))

    early = await world.erasure_tick.complete_due()
    assert early.done == 0
    assert _status(world, a) == "open"

    world.clock.advance(timedelta(seconds=1))
    settled = await world.erasure_tick.complete_due()
    assert settled.done == 1


# --- Review of round 2 ------------------------------------------------------------------------


async def test_a_failing_request_does_not_stop_the_one_behind_it() -> None:
    # F-M1: erase_user raises for the older request; the newer one still completes this beat.
    world = ErasureWorld()
    failing = await _requested(world, "failing")
    world.clock.advance(timedelta(seconds=1))
    healthy = await _requested(world, "healthy")
    world.settle()
    store = world.erasure_store
    original = store.erase_user

    async def erase_user(user_id, tombstone_id, at, exports_deleted):  # type: ignore[no-untyped-def]
        if user_id == failing:
            raise RuntimeError("synthetic erase failure: user-synthetic-failing")
        return await original(user_id, tombstone_id, at, exports_deleted)

    store.erase_user = erase_user  # type: ignore[method-assign]
    before = len(world.events)

    counts = await world.erasure_tick.complete_due()

    assert (counts.done, counts.failures) == (1, ("RuntimeError",))  # the class, no message
    assert _status(world, healthy) == "done"
    assert failing not in store.tables.erased
    assert world.store.tables.users[failing].display_name == "user-synthetic-failing"
    assert [e.type for e in world.events[before:]] == ["user_erased"]  # the healthy one's only
    request = next(r for r in store.tables.requests.values() if r.user_id == failing)
    assert (request.status, request.checked_at) == ("open", world.clock.now())  # to the back

    store.erase_user = original  # type: ignore[method-assign]
    again = await world.erasure_tick.complete_due()
    assert (again.done, again.failures) == (1, ())
    assert _status(world, failing) == "done"


async def test_a_failing_hold_question_does_not_stop_the_one_behind_it() -> None:
    # F-M1: the LegalHold port raising for one user is isolated like a failed completion.
    world = ErasureWorld()
    failing = await _requested(world, "failing")
    world.clock.advance(timedelta(seconds=1))
    healthy = await _requested(world, "healthy")
    world.settle()
    original = world.hold.user_held

    async def user_held(user_id: uuid.UUID) -> bool:
        if user_id == failing:
            raise ConnectionError("synthetic hold failure")
        return await original(user_id)

    world.hold.user_held = user_held  # type: ignore[method-assign]

    counts = await world.erasure_tick.complete_due()

    assert (counts.done, counts.failures) == (1, ("ConnectionError",))
    assert (_status(world, failing), _status(world, healthy)) == ("open", "done")


async def test_a_blocked_request_past_its_due_date_counts_as_overdue() -> None:
    # F-m2: the tick line shows a request a pact keeps waiting beyond its 30 days.
    world = ErasureWorld()
    a = await _requested(world, "a")
    await world.active(a, await world.user("c"))
    world.settle()

    early = await world.erasure_tick.complete_due()
    assert (early.blocked, early.overdue) == (1, 0)

    world.clock.advance(timedelta(days=world.settings.erasure_completion_days))
    late = await world.erasure_tick.complete_due()
    assert (late.blocked, late.overdue) == (1, 1)


async def test_blocked_open_requests_cannot_starve_a_held_one() -> None:
    # F-m7: a held request checked before the blocked ones is asked again within two beats.
    world = ErasureWorld(settings=dataclasses.replace(DEFAULTS, erasure_batch=2))
    lifted = await _requested(world, "lifted")
    requests = world.erasure_store.tables.requests
    for request_id, request in list(requests.items()):
        requests[request_id] = dataclasses.replace(
            request, status="held", checked_at=world.clock.now()
        )
    world.clock.advance(timedelta(seconds=1))
    for n in range(2):
        user = await _requested(world, f"blocked-{n}")
        await world.active(user, await world.user(f"partner-{n}"))
    world.settle()  # the hold on "lifted" is gone: StubLegalHold holds no one

    first = await world.erasure_tick.complete_due()
    second = await world.erasure_tick.complete_due()

    assert (first.done, first.blocked) == (0, 2)  # never looked at: the blocked ones go first
    assert second.done == 1
    assert _status(world, lifted) == "done"


async def test_the_projection_lock_comes_before_the_erasure() -> None:
    # F-m3: the shared replay lock is taken before erase_user changes any projection input.
    world = ErasureWorld()
    await _requested(world, "a")
    world.settle()
    stats = InMemoryStatsStore()
    store = world.erasure_store
    original = store.erase_user

    async def erase_user(user_id, tombstone_id, at, exports_deleted):  # type: ignore[no-untyped-def]
        stats.locks.append("erase_user")
        return await original(user_id, tombstone_id, at, exports_deleted)

    store.erase_user = erase_user  # type: ignore[method-assign]

    def uow() -> FakeUnitOfWork:
        return FakeUnitOfWork(
            identity=world.store,
            log=world.events,
            pacts=world.pact_store,
            outbox=world.outbox,
            stats=stats,
            exports=world.export_store,
            erasure=store,
        )

    tick = ErasureTick(
        uow_factory=uow,
        clock=world.clock,
        ids=world.ids,
        settings=world.settings,
        legal_hold=world.hold,
        exports=world.sink,
    )
    counts = await tick.complete_due()

    assert counts.done == 1
    assert stats.locks[:2] == ["projection", "erase_user"]


async def test_a_pending_pact_does_not_block_and_an_active_one_does() -> None:
    # Rework round 3 (F-M3): nobody can sign a pending pact for the user after the request, so
    # it can never activate and cannot block; an active one still does (as the SQL's
    # ``_OPEN_PACTS``, tests/db/test_erasure_store.py).
    world = ErasureWorld()
    a = await _requested(world, "a")
    await world.joined(a, await world.user("c"))  # joined in flight: pending, unsigned
    world.settle()

    pending = await world.erasure_tick.complete_due()
    assert (pending.done, pending.blocked) == (1, 0)
    assert a in world.erasure_store.tables.erased

    other = ErasureWorld()
    b = await _requested(other, "b")
    await other.active(b, await other.user("d"))  # active after the request: still blocks
    other.settle()
    active = await other.erasure_tick.complete_due()
    assert (active.done, active.blocked) == (0, 1)


# --- Rework round 3 ---------------------------------------------------------------------------


async def _completed_pact(world: ErasureWorld, a: uuid.UUID, c: uuid.UUID) -> uuid.UUID:
    pact = await world.active(a, c, length_weeks=1)
    assert pact.ends_at is not None
    world.clock.at = pact.ends_at
    assert await world.pacts.complete_due() == 1
    return pact.id


async def test_a_renewal_after_the_request_is_refused_and_the_request_completes() -> None:
    # F-M3: the partner cannot copy a requester into a new pending pact.
    world = ErasureWorld()
    a, c = await world.user("a"), await world.user("c")
    pact_id = await _completed_pact(world, a, c)
    await world.erasure.request_erasure(a)
    before = len(world.events)

    with pytest.raises(PactConflict) as caught:
        await world.pacts.renew(c, pact_id)
    assert caught.value.code == "partner_left"
    assert len(world.events) == before
    world.settle()

    counts = await world.erasure_tick.complete_due()
    assert (counts.done, counts.blocked) == (1, 0)
    assert a in world.erasure_store.tables.erased


async def test_a_renewal_after_the_completion_is_refused_and_adds_no_pseudonym() -> None:
    # F-M3: after the completion the erased pseudonym stays out of any new pact.
    world = ErasureWorld()
    a, c = await world.user("a"), await world.user("c")
    pact_id = await _completed_pact(world, a, c)
    await world.erasure.request_erasure(a)
    world.settle()
    assert (await world.erasure_tick.complete_due()).done == 1

    with pytest.raises(PactConflict) as caught:
        await world.pacts.renew(c, pact_id)
    assert caught.value.code == "partner_left"
    members = world.pact_store.tables.members
    assert [key for key in members if key[1] == a] == [(pact_id, a)]
    assert len(world.pact_store.tables.pacts) == 1


async def test_a_failing_bookkeeping_write_does_not_stop_the_requests_behind() -> None:
    # F-m10 (review of round 2): the failure handler's own mark_checked raising is counted by
    # class, and the request behind it still completes this beat.
    world = ErasureWorld()
    x = await _requested(world, "x")
    world.clock.advance(timedelta(seconds=1))
    y = await _requested(world, "y")
    world.hold.users.add(x)
    world.settle()
    store = world.erasure_store
    x_request = next(r.id for r in store.tables.requests.values() if r.user_id == x)
    original = store.mark_checked

    async def mark_checked(request_id: uuid.UUID, at):  # type: ignore[no-untyped-def]
        if request_id == x_request:
            raise RuntimeError("synthetic bookkeeping failure")
        return await original(request_id, at)

    store.mark_checked = mark_checked  # type: ignore[method-assign]

    counts = await world.erasure_tick.complete_due()

    # The held branch's write raised, then the guarded retry in the failure handler.
    assert (counts.done, counts.failures) == (1, ("RuntimeError", "RuntimeError"))
    assert _status(world, y) == "done"
    assert x not in store.tables.erased


# --- The pair chat (W12a, wp4b-pair-chat-api) -----------------------------------------------


@dataclasses.dataclass
class _ChatErasureWorld(ErasureWorld):
    """``ErasureWorld`` whose units of work share one chat store, which the erasure clears."""

    chat_store: InMemoryChatStore = dataclasses.field(default_factory=InMemoryChatStore)

    def __post_init__(self) -> None:
        super().__post_init__()
        self.erasure_store.chat = self.chat_store
        self.chat = ChatService(
            uow_factory=self.uow, clock=self.clock, ids=self.ids, settings=self.settings
        )

    def uow(self) -> FakeUnitOfWork:
        return FakeUnitOfWork(
            identity=self.store,
            log=self.events,
            pacts=self.pact_store,
            outbox=self.outbox,
            exports=self.export_store,
            erasure=self.erasure_store,
            trust=self.trust_store,
            chat=self.chat_store,
        )


async def test_the_erased_members_chat_bodies_are_cleared_and_the_partners_kept() -> None:
    world = _ChatErasureWorld()
    a, c = await world.user("a"), await world.user("c")
    pact = await world.active(a, c, length_weeks=1)
    mine = await world.chat.send(a, pact.id, "text-synthetic-of-a")
    theirs = await world.chat.send(c, pact.id, "text-synthetic-of-c")
    reaction, _ = await world.chat.react(a, theirs.id, ReactionCode.HEART)
    assert pact.ends_at is not None
    world.clock.at = pact.ends_at
    assert await world.pacts.complete_due() == 1
    await world.erasure.request_erasure(a)
    world.settle()

    assert (await world.erasure_tick.complete_due()).done == 1

    items = world.chat_store.tables.items
    assert items[mine.id].body is None and items[mine.id].actor_id == a  # kept as a pseudonym
    assert items[theirs.id].body == "text-synthetic-of-c"
    assert items[reaction.id].reaction == "heart"  # no text: kept
    assert not any(i.body and "of-a" in i.body for i in items.values())
