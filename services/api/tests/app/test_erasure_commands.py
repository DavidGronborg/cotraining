"""``DELETE /v1/me``'s request phase on the fakes (W10, AC-9.2): one event, access cut at once.

The request first leaves every open pact (one ``pact_ended`` each, the partner's pact ends) and
erases the blobs once, then writes exactly one ``user_erasure_requested`` event and its request
row, revokes every refresh token, removes every device, and refuses sign-in and refresh from then
on. A leave that fails with anything but the pact's own refusal leaves no request and keeps the
user's access, so the user can ask again (rework round 2, F-M2). A repeated request answers the
open request's id and writes no second request.
"""

from __future__ import annotations

import uuid

import pytest

from cotraining.app.erasure.commands import ErasureService
from cotraining.app.identity.model import (
    InvalidCredentials,
    NotFound,
    Provider,
    RefreshOutcome,
    TokenPair,
)
from cotraining.app.pact.model import PactView
from tests.app.erasure_support import ErasureWorld
from tests.fakes import FakeUnitOfWork, RecordingBlobEraser

PUSH = "push-synthetic-erasure"


async def _sign_in(world: ErasureWorld, name: str) -> TokenPair:
    credential = world.provider_credential("apple", f"sub-synthetic-{name}")
    return await world.service.sign_in_with_provider(
        Provider.APPLE,
        credential,
        "n",
        age_confirmed_16_plus=True,
        timezone="Europe/Copenhagen",
        locale="da",
    )


async def _pair_in_pact(world: ErasureWorld) -> tuple[uuid.UUID, uuid.UUID, PactView]:
    a, b = await world.user("a"), await world.user("b")
    pact = await world.active(a, b)
    await world.service.register_device(
        a,
        expo_push_token=PUSH,
        platform="ios",
        dual_capture="simultaneous",
        os_version=None,
        app_version=None,
    )
    return a, b, pact


async def test_the_request_writes_one_event_and_cuts_access_at_once() -> None:
    world = ErasureWorld()
    a, b, pact = await _pair_in_pact(world)
    pair = await _sign_in(world, "a")
    before = len(world.events)

    request_id = await world.erasure.request_erasure(a)

    types = world.event_types()[before:]
    # The leave first, its own command and event; the request only after it (F-M2).
    assert types == ["pact_ended", "user_erasure_requested"]
    request = world.erasure_store.tables.requests[request_id]
    assert (request.user_id, request.status) == (a, "open")
    assert (request.due_at - request.requested_at).days == world.settings.erasure_completion_days
    user = world.store.tables.users[a]
    assert user.erasure_requested_at is not None
    assert all(
        t.revoked_at is not None for t in world.store.tables.refresh.values() if t.user_id == a
    )
    assert not [d for d in world.store.tables.devices.values() if d.user_id == a]
    assert (await world.pacts.get(b, pact.id)).status == "ended"
    assert world.blobs.calls == [a, a]  # before the request and after its commit (W14a, F-C1)
    payload = next(e.payload for e in world.events if e.type == "user_erasure_requested")
    assert payload == {"user_id": str(a)}  # never the request id (it would link the tombstone)

    with pytest.raises(InvalidCredentials):
        await world.service.refresh(pair.refresh)
    with pytest.raises(InvalidCredentials):
        await _sign_in(world, "a")


def _journaled(world: ErasureWorld, journal: list[str]) -> ErasureService:
    """The world's erasure service on a unit of work whose commit is written to ``journal``."""

    def uow() -> FakeUnitOfWork:
        unit = world.uow()
        commit = unit.commit

        async def journaled_commit() -> None:
            await commit()
            journal.append("commit")

        unit.commit = journaled_commit  # type: ignore[method-assign]
        return unit

    return ErasureService(
        uow_factory=uow,
        clock=world.clock,
        ids=world.ids,
        settings=world.settings,
        pacts=world.pacts,
        blobs=world.blobs,
    )


async def test_the_second_erase_runs_after_the_request_commits() -> None:
    # W14a rework round 1 on the W14c base, F-m8 (RT26): the order, not only the count.
    journal: list[str] = []
    world = ErasureWorld(blobs=RecordingBlobEraser(journal=journal))
    a, _, _ = await _pair_in_pact(world)
    await _journaled(world, journal).request_erasure(a)
    assert journal == ["erase", "commit", "erase"]


async def test_a_raising_second_erase_still_answers_the_request(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # F-m8: the request is committed and answered; no later erase follows (F-m1, W14a item 20).
    world = ErasureWorld(blobs=RecordingBlobEraser(fail_on_call=2))
    a, _, _ = await _pair_in_pact(world)
    request_id = await world.erasure.request_erasure(a)
    (request,) = world.erasure_store.tables.requests.values()
    assert (request.id, request.user_id, request.status) == (request_id, a, "open")
    assert world.store.tables.users[a].erasure_requested_at is not None
    assert world.blobs.calls == [a, a]
    assert "RuntimeError" in caplog.text
    assert "synthetic erase failure" not in caplog.text


async def test_a_repeated_request_answers_the_open_request() -> None:
    world = ErasureWorld()
    a, _, _ = await _pair_in_pact(world)
    first = await world.erasure.request_erasure(a)
    before = len(world.events)
    assert await world.erasure.request_erasure(a) == first
    assert world.event_types()[before:] == []  # no second request, the pact already left
    assert len(world.erasure_store.tables.requests) == 1
    assert world.blobs.calls == [a, a, a, a]  # erasing no blob twice is harmless


async def test_two_concurrent_requests_answer_the_open_request_id() -> None:
    # F-m8 (review of round 2): the second call read no open request before the first committed,
    # so its insert hits the open-request index; it answers the first id, not a 500.
    world = ErasureWorld()
    a, _, _ = await _pair_in_pact(world)
    first = await world.erasure.request_erasure(a)
    store = world.erasure_store
    original = store.open_request
    raced: list[uuid.UUID] = []

    async def open_request(user_id: uuid.UUID):  # type: ignore[no-untyped-def]
        if not raced:  # the race: the second call's read ran before the first commit
            raced.append(user_id)
            return None
        return await original(user_id)

    store.open_request = open_request  # type: ignore[method-assign]
    before = len(world.events)

    assert await world.erasure.request_erasure(a) == first

    assert raced == [a]
    assert world.event_types()[before:] == []
    assert len(store.tables.requests) == 1
    assert [e.type for e in world.events].count("user_erasure_requested") == 1


async def test_an_unknown_user_writes_nothing() -> None:
    world = ErasureWorld()
    with pytest.raises(NotFound):
        await world.erasure.request_erasure(uuid.UUID(int=999_999))
    assert world.events == []
    assert world.erasure_store.tables.requests == {}


async def test_the_partner_is_untouched_and_can_still_sign_in() -> None:
    world = ErasureWorld()
    a, b, _ = await _pair_in_pact(world)
    await world.erasure.request_erasure(a)
    assert world.store.tables.users[b].erasure_requested_at is None
    pair = await _sign_in(world, "b")
    assert world.access.verify(pair.access) == b


async def test_a_failed_leave_leaves_no_request_and_keeps_access() -> None:
    world = ErasureWorld()
    a, b, pact = await _pair_in_pact(world)
    pair = await _sign_in(world, "a")
    attempts = world.fail_leave_once()
    before = len(world.events)

    with pytest.raises(RuntimeError, match="synthetic leave failure"):
        await world.erasure.request_erasure(a)

    assert attempts == [a]
    assert world.events[before:] == []
    assert world.erasure_store.tables.requests == {}
    assert world.store.tables.users[a].erasure_requested_at is None
    assert all(t.revoked_at is None for t in world.store.tables.refresh.values() if t.user_id == a)
    assert (await world.pacts.get(b, pact.id)).status == "active"
    assert world.blobs.calls == []
    outcome, rotated = await world.service.refresh(pair.refresh)  # access kept: the user retries
    assert outcome is RefreshOutcome.ROTATED and rotated is not None


async def test_after_a_failed_leave_the_repeat_leaves_and_records_the_request() -> None:
    world = ErasureWorld()
    a, b, pact = await _pair_in_pact(world)
    world.fail_leave_once()
    with pytest.raises(RuntimeError):
        await world.erasure.request_erasure(a)
    before = len(world.events)

    request_id = await world.erasure.request_erasure(a)

    assert world.event_types()[before:] == ["pact_ended", "user_erasure_requested"]
    assert world.erasure_store.tables.requests[request_id].status == "open"
    assert (await world.pacts.get(b, pact.id)).status == "ended"
    assert world.blobs.calls == [a, a]  # by the call that went through, before and after it
