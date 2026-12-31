"""Identity commands on the fakes: one event per command, none for a refusal (AC-X2, AC-1.1-1.5)."""

from __future__ import annotations

import asyncio
import json
import logging
import threading
import uuid
from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlparse

import pytest

from cotraining.adapters.auth.jwt_tokens import InvalidAccessToken
from cotraining.app.identity.model import (
    AgeConfirmationRequired,
    InvalidCredentials,
    NotFound,
    Provider,
    RefreshOutcome,
)
from cotraining.app.ports import UserRecord, VerifiedIdentity
from cotraining.app.trust.model import AdminNotFound
from tests.app.identity_support import DEV_ADDRESS, World
from tests.fakes import InMemoryIdentityStore, RecordingEmailSender

ADDRESS = "user-synthetic-a@example.test"
TZ = "Europe/Copenhagen"
PUSH = "push-synthetic-1"


async def _sign_up(world: World, subject: str = "sub-synthetic-a") -> tuple[uuid.UUID, str]:
    credential = world.provider_credential("apple", subject)
    pair = await world.service.sign_in_with_provider(
        Provider.APPLE, credential, "n", age_confirmed_16_plus=True, timezone=TZ, locale="da"
    )
    return world.access.verify(pair.access), pair.refresh


def _no_personal_values(world: World, *values: str) -> None:
    for event in world.events:
        text = json.dumps(dict(event.payload))
        for value in values:
            assert value not in text, (event.type, value)


async def test_same_provider_subject_maps_to_the_same_user() -> None:
    world = World()
    first, _ = await _sign_up(world)
    again = world.provider_credential("apple", "sub-synthetic-a")
    pair = await world.service.sign_in_with_provider(
        Provider.APPLE, again, "n", age_confirmed_16_plus=False, timezone=TZ, locale="da"
    )
    assert world.access.verify(pair.access) == first
    assert world.event_types() == ["user_signed_up", "user_signed_in"]
    assert len(world.store.tables.users) == 1
    signed_up = world.events[0]
    assert dict(signed_up.payload) == {
        "user_id": str(first),
        "provider": "apple",
        "age_confirmed_16_plus": True,
    }
    assert signed_up.actor_id == first


async def test_other_provider_same_subject_is_another_user() -> None:
    world = World()
    apple_user, _ = await _sign_up(world)
    credential = world.provider_credential("google", "sub-synthetic-a")
    pair = await world.service.sign_in_with_provider(
        Provider.GOOGLE, credential, "n", age_confirmed_16_plus=True, timezone=TZ, locale="en"
    )
    assert world.access.verify(pair.access) != apple_user


async def test_invalid_provider_token_writes_nothing() -> None:
    world = World()
    with pytest.raises(InvalidCredentials):
        await world.service.sign_in_with_provider(
            Provider.APPLE, "unknown", "n", age_confirmed_16_plus=True, timezone=TZ, locale="da"
        )
    assert world.events == []
    assert world.store.tables.users == {}


async def test_sign_up_without_16_plus_creates_nothing() -> None:
    world = World()
    credential = world.provider_credential("apple", "sub-synthetic-b")
    with pytest.raises(AgeConfirmationRequired):
        await world.service.sign_in_with_provider(
            Provider.APPLE, credential, "n", age_confirmed_16_plus=False, timezone=TZ, locale="da"
        )
    assert world.events == []
    assert world.store.tables.users == {}
    assert world.store.tables.refresh == {}


async def test_magic_link_works_once() -> None:
    world = World()
    await world.service.request_magic_link(" User-Synthetic-A@example.test ", "127.0.0.1")
    assert world.event_types() == ["magic_link_issued"]
    assert world.mail.sent[-1].to == ADDRESS
    secret = world.last_link_secret()

    pair = await world.service.verify_magic_link(
        secret, age_confirmed_16_plus=True, timezone=TZ, locale="en"
    )
    user_id = world.access.verify(pair.access)
    assert world.event_types() == ["magic_link_issued", "user_signed_up"]
    assert world.store.tables.users[user_id].email == ADDRESS

    with pytest.raises(InvalidCredentials):
        await world.service.verify_magic_link(
            secret, age_confirmed_16_plus=True, timezone=TZ, locale="en"
        )
    assert len(world.events) == 2
    _no_personal_values(world, ADDRESS, secret, "synthetic-a")


async def test_magic_link_expires_after_the_configured_minutes() -> None:
    world = World()
    await world.service.request_magic_link(ADDRESS, "127.0.0.1")
    secret = world.last_link_secret()
    world.clock.advance(timedelta(minutes=world.settings.magic_link_minutes))
    with pytest.raises(InvalidCredentials):
        await world.service.verify_magic_link(
            secret, age_confirmed_16_plus=True, timezone=TZ, locale="da"
        )
    assert world.event_types() == ["magic_link_issued"]


async def test_magic_link_without_16_plus_stays_usable() -> None:
    world = World()
    await world.service.request_magic_link(ADDRESS, "127.0.0.1")
    secret = world.last_link_secret()
    with pytest.raises(AgeConfirmationRequired):
        await world.service.verify_magic_link(
            secret, age_confirmed_16_plus=False, timezone=TZ, locale="da"
        )
    assert world.event_types() == ["magic_link_issued"]
    await world.service.verify_magic_link(
        secret, age_confirmed_16_plus=True, timezone=TZ, locale="da"
    )
    assert world.event_types() == ["magic_link_issued", "user_signed_up"]


async def test_magic_link_requests_are_rate_limited_silently() -> None:
    world = World()
    for _ in range(world.settings.magic_link_requests_per_address + 1):
        await world.service.request_magic_link(ADDRESS, "127.0.0.1")
    assert len(world.mail.sent) == world.settings.magic_link_requests_per_address
    assert len(world.events) == world.settings.magic_link_requests_per_address


class _RaisingSender(RecordingEmailSender):
    """Records the call and its thread, then fails like a provider outage (W14d)."""

    def __init__(self) -> None:
        super().__init__()
        self.thread_ids: list[int] = []

    def send_magic_link(self, *, to: str, link: str, link_id: uuid.UUID) -> None:
        self.thread_ids.append(threading.get_ident())
        super().send_magic_link(to=to, link=link, link_id=link_id)
        raise RuntimeError("synthetic provider outage")


async def test_a_failing_send_never_fails_the_request(caplog: pytest.LogCaptureFixture) -> None:
    # W14d decision 4: the 202 stands, the link row is committed, one warning by class and id.
    world = World(mail=_RaisingSender())
    with caplog.at_level(logging.WARNING, logger="cotraining.app.identity.commands"):
        await world.service.request_magic_link(ADDRESS, "127.0.0.1")
    assert world.event_types() == ["magic_link_issued"]
    [link] = world.store.tables.links.values()
    assert "RuntimeError" in caplog.text
    assert str(link.id) in caplog.text
    for forbidden in (ADDRESS, "synthetic-a", world.mail.sent[-1].link, "outage"):
        assert forbidden not in caplog.text


async def test_the_send_runs_off_the_event_loop() -> None:
    sender = _RaisingSender()
    world = World(mail=sender)
    loop_thread = threading.get_ident()
    await world.service.request_magic_link(ADDRESS, "127.0.0.1")
    assert sender.thread_ids and sender.thread_ids[0] != loop_thread


async def test_refresh_rotates() -> None:
    world = World()
    user_id, first = await _sign_up(world)
    outcome, pair = await world.service.refresh(first)
    assert outcome is RefreshOutcome.ROTATED
    assert pair is not None and pair.refresh != first
    assert world.access.verify(pair.access) == user_id
    assert world.event_types()[-1] == "token_refreshed"
    families = {r.family_id for r in world.store.tables.refresh.values()}
    assert len(families) == 1


async def test_refresh_reuse_revokes_the_whole_family() -> None:
    world = World()
    _, token_a = await _sign_up(world)
    _, rotated = await world.service.refresh(token_a)
    assert rotated is not None
    token_b = rotated.refresh

    outcome, pair = await world.service.refresh(token_a)
    assert (outcome, pair) == (RefreshOutcome.REUSED, None)
    assert world.event_types()[-1] == "refresh_family_revoked"
    assert all(r.revoked_at is not None for r in world.store.tables.refresh.values())

    count = len(world.events)
    with pytest.raises(InvalidCredentials):
        await world.service.refresh(token_b)
    with pytest.raises(InvalidCredentials):
        await world.service.refresh(token_a)
    assert len(world.events) == count


async def test_refresh_unknown_or_expired_is_refused() -> None:
    world = World()
    _, first = await _sign_up(world)
    count = len(world.events)
    with pytest.raises(InvalidCredentials):
        await world.service.refresh("not-issued")
    world.clock.advance(timedelta(days=world.settings.refresh_token_days))
    with pytest.raises(InvalidCredentials):
        await world.service.refresh(first)
    assert len(world.events) == count


async def test_family_cap_bounds_every_successor() -> None:
    world = World()
    _, current = await _sign_up(world)
    step = timedelta(days=world.settings.refresh_token_days - 1)
    cap = world.clock.now() + timedelta(days=world.settings.refresh_family_max_days)
    while world.clock.now() + step < cap:
        world.clock.advance(step)
        _, pair = await world.service.refresh(current)
        assert pair is not None
        current = pair.refresh
    assert all(r.expires_at <= cap for r in world.store.tables.refresh.values())
    world.clock.at = cap
    with pytest.raises(InvalidCredentials):
        await world.service.refresh(current)


async def test_logout_revokes_the_family_and_removes_the_device() -> None:
    world = World()
    user_id, token = await _sign_up(world)
    device = await world.service.register_device(
        user_id,
        expo_push_token=PUSH,
        platform="ios",
        dual_capture="simultaneous",
        os_version=None,
        app_version=None,
    )
    await world.service.logout(token, device.id)
    assert world.event_types()[-1] == "user_signed_out"
    assert dict(world.events[-1].payload)["device_removed"] is True
    assert world.store.tables.devices == {}
    with pytest.raises(InvalidCredentials):
        await world.service.refresh(token)

    count = len(world.events)
    await world.service.logout(token)
    await world.service.logout("never-issued")
    assert len(world.events) == count


async def test_profile_update_writes_only_changes() -> None:
    world = World()
    user_id, _ = await _sign_up(world)
    count = len(world.events)
    await world.service.update_profile(user_id, timezone=TZ, locale="da")
    assert len(world.events) == count

    profile = await world.service.update_profile(
        user_id, timezone="America/New_York", display_name="user-synthetic-a"
    )
    assert profile.user.timezone == "America/New_York"
    assert profile.user.display_name == "user-synthetic-a"
    assert world.event_types()[-1] == "profile_updated"
    assert dict(world.events[-1].payload)["fields"] == ["display_name", "timezone"]
    _no_personal_values(world, "user-synthetic-a", "America/New_York")


async def test_device_token_moves_between_users() -> None:
    world = World()
    first, _ = await _sign_up(world, "sub-synthetic-a")
    second, _ = await _sign_up(world, "sub-synthetic-b")
    kwargs: dict[str, str | None] = {
        "expo_push_token": PUSH,
        "platform": "ios",
        "dual_capture": "sequential",
        "os_version": "18.2",
        "app_version": "0.1.0",
    }
    one = await world.service.register_device(first, **kwargs)  # type: ignore[arg-type]
    two = await world.service.register_device(second, **kwargs)  # type: ignore[arg-type]
    assert one.id == two.id and two.user_id == second
    assert (await world.service.get_profile(first)).devices == []
    assert world.event_types()[-2:] == ["device_registered", "device_registered"]
    _no_personal_values(world, PUSH)


async def test_removing_a_foreign_device_is_not_found() -> None:
    world = World()
    first, _ = await _sign_up(world, "sub-synthetic-a")
    second, _ = await _sign_up(world, "sub-synthetic-b")
    device = await world.service.register_device(
        first,
        expo_push_token=PUSH,
        platform="android",
        dual_capture="none",
        os_version=None,
        app_version=None,
    )
    count = len(world.events)
    with pytest.raises(NotFound):
        await world.service.remove_device(second, device.id)
    assert len(world.events) == count
    await world.service.remove_device(first, device.id)
    assert world.event_types()[-1] == "device_removed"


async def test_dev_sign_in_is_not_found_when_off() -> None:
    world = World()
    with pytest.raises(NotFound):
        await world.service.dev_sign_in(
            DEV_ADDRESS, world.dev_phrase, age_confirmed_16_plus=True, timezone=TZ, locale="da"
        )
    assert world.events == []


async def test_dev_sign_in_when_every_guard_holds() -> None:
    world = World(dev_enabled=True)
    with pytest.raises(InvalidCredentials):
        await world.service.dev_sign_in(
            DEV_ADDRESS, "wrong-phrase", age_confirmed_16_plus=True, timezone=TZ, locale="da"
        )
    with pytest.raises(AgeConfirmationRequired):
        await world.service.dev_sign_in(
            DEV_ADDRESS, world.dev_phrase, age_confirmed_16_plus=False, timezone=TZ, locale="da"
        )
    pair = await world.service.dev_sign_in(
        DEV_ADDRESS, world.dev_phrase, age_confirmed_16_plus=True, timezone=TZ, locale="da"
    )
    assert world.access.verify(pair.access)
    assert world.event_types() == ["user_signed_up"]
    assert dict(world.events[0].payload)["provider"] == "dev"


# --- rework round 2 (review F-M3, F-M4, F-m3, F-m7, F-m11) ------------------------------------


async def test_magic_link_still_works_just_before_its_lifetime_ends() -> None:
    # The positive side of the AC-1.3 boundary: a lifetime that is too short fails here.
    world = World()
    await world.service.request_magic_link(ADDRESS, "127.0.0.1")
    secret = world.last_link_secret()
    world.clock.advance(timedelta(minutes=world.settings.magic_link_minutes, seconds=-1))
    await world.service.verify_magic_link(
        secret, age_confirmed_16_plus=True, timezone=TZ, locale="da"
    )
    assert world.event_types() == ["magic_link_issued", "user_signed_up"]


class _LostRaceStore(InMemoryIdentityStore):
    """Another request used the token between this one's read and its conditional update."""

    async def mark_refresh_used(self, token_id: uuid.UUID, at: datetime) -> bool:
        await super().mark_refresh_used(token_id, at)
        return False


async def test_refresh_that_loses_the_race_revokes_the_family() -> None:
    world = World(store=_LostRaceStore())
    _, token = await _sign_up(world)
    outcome, pair = await world.service.refresh(token)
    assert (outcome, pair) == (RefreshOutcome.REUSED, None)
    assert world.event_types() == ["user_signed_up", "refresh_family_revoked"]
    assert all(r.revoked_at is not None for r in world.store.tables.refresh.values())


class _StaleReadStore(InMemoryIdentityStore):
    """The first identity lookup misses a user a concurrent sign-up has just committed."""

    def __init__(self) -> None:
        super().__init__()
        self.stale_reads = 0

    async def find_user_by_identity(self, provider: str, subject: str) -> UserRecord | None:
        if self.stale_reads > 0:
            self.stale_reads -= 1
            return None
        return await super().find_user_by_identity(provider, subject)


async def test_concurrent_first_provider_sign_in_becomes_a_sign_in() -> None:
    store = _StaleReadStore()
    world = World(store=store)
    first, _ = await _sign_up(world)
    store.stale_reads = 1
    second, _ = await _sign_up(world)
    assert second == first
    assert world.event_types() == ["user_signed_up", "user_signed_in"]
    assert len(world.store.tables.users) == 1


async def test_concurrent_first_magic_link_sign_in_becomes_a_sign_in() -> None:
    store = _StaleReadStore()
    world = World(store=store)
    for _ in range(2):
        await world.service.request_magic_link(ADDRESS, "127.0.0.1")
    first_link, second_link = (world.secret_of(sent) for sent in world.mail.sent)
    first = await world.service.verify_magic_link(
        first_link, age_confirmed_16_plus=True, timezone=TZ, locale="da"
    )
    store.stale_reads = 2  # the age check and the sign-in-or-up both miss the new user
    second = await world.service.verify_magic_link(
        second_link, age_confirmed_16_plus=True, timezone=TZ, locale="da"
    )
    assert world.access.verify(second.access) == world.access.verify(first.access)
    assert world.event_types()[-2:] == ["user_signed_up", "user_signed_in"]
    assert len(world.store.tables.users) == 1
    assert all(link.consumed_at is not None for link in world.store.tables.links.values())


async def test_provider_verification_runs_off_the_event_loop() -> None:
    world = World()
    loop_thread = threading.get_ident()
    seen: list[int] = []
    verify = world.verifier.verify

    def recording(provider: str, id_token: str, nonce: str | None) -> VerifiedIdentity:
        seen.append(threading.get_ident())
        return verify(provider, id_token, nonce)

    world.verifier.verify = recording  # type: ignore[method-assign]
    await _sign_up(world)
    assert len(seen) == 1
    assert seen[0] != loop_thread


async def test_a_slow_provider_does_not_stall_other_requests() -> None:
    world = World()
    release = threading.Event()
    verify = world.verifier.verify

    def slow(provider: str, id_token: str, nonce: str | None) -> VerifiedIdentity:
        release.wait(timeout=5)
        return verify(provider, id_token, nonce)

    world.verifier.verify = slow  # type: ignore[method-assign]
    credential = world.provider_credential("apple", "sub-synthetic-slow")
    pending = asyncio.create_task(
        world.service.sign_in_with_provider(
            Provider.APPLE, credential, "n", age_confirmed_16_plus=True, timezone=TZ, locale="da"
        )
    )
    await asyncio.sleep(0)
    # The loop is free while the provider is slow: another command completes meanwhile.
    await world.service.request_magic_link(ADDRESS, "127.0.0.1")
    assert not pending.done()
    release.set()
    await pending
    assert world.event_types() == ["magic_link_issued", "user_signed_up"]


async def test_dev_sign_in_locks_after_repeated_failures() -> None:
    world = World(dev_enabled=True)
    for _ in range(world.settings.dev_signin_failures_per_window):
        with pytest.raises(InvalidCredentials):
            await world.service.dev_sign_in(
                DEV_ADDRESS, "wrong-phrase", age_confirmed_16_plus=True, timezone=TZ, locale="da"
            )
    with pytest.raises(InvalidCredentials):
        await world.service.dev_sign_in(
            DEV_ADDRESS, world.dev_phrase, age_confirmed_16_plus=True, timezone=TZ, locale="da"
        )
    assert world.events == []
    world.clock.advance(timedelta(minutes=world.settings.magic_link_request_window_minutes))
    await world.service.dev_sign_in(
        DEV_ADDRESS, world.dev_phrase, age_confirmed_16_plus=True, timezone=TZ, locale="da"
    )
    assert world.event_types() == ["user_signed_up"]


# --- round 2 (wp1-identity-api-r2: review F-m20, F-m21, F-m25, RT54) ---------------------------


async def test_a_request_refused_for_its_address_spends_no_client_budget() -> None:
    # F-m20 (the cheap half): both budgets are checked before either is spent.
    world = World()
    for _ in range(world.settings.magic_link_requests_per_address):
        await world.service.request_magic_link(ADDRESS, "client-synthetic-1")
    sent = len(world.mail.sent)
    for _ in range(world.settings.magic_link_requests_per_client):
        await world.service.request_magic_link(ADDRESS, "client-synthetic-2")
    assert len(world.mail.sent) == sent
    fresh = "user-synthetic-fresh@example.test"
    await world.service.request_magic_link(fresh, "client-synthetic-2")
    assert world.mail.sent[-1].to == fresh


async def test_logout_of_a_revoked_family_still_removes_the_named_device() -> None:
    # F-m25: a second logout, or one after a reuse revoked the family, must not leave the
    # device and its push token behind.
    world = World()
    user_id, token = await _sign_up(world)
    device = await world.service.register_device(
        user_id,
        expo_push_token=PUSH,
        platform="ios",
        dual_capture="simultaneous",
        os_version=None,
        app_version=None,
    )
    await world.service.refresh(token)
    outcome, _ = await world.service.refresh(token)
    assert outcome is RefreshOutcome.REUSED
    count = len(world.events)
    await world.service.logout(token, device.id)
    assert world.event_types()[count:] == ["device_removed"]
    assert dict(world.events[-1].payload)["device_id"] == str(device.id)
    assert (await world.service.get_profile(user_id)).devices == []

    count = len(world.events)
    await world.service.logout(token, device.id)
    await world.service.logout(token)
    assert len(world.events) == count


async def test_logout_of_a_revoked_family_cannot_remove_another_users_device() -> None:
    world = World()
    _, token = await _sign_up(world)
    other_id, _ = await _sign_up(world, "sub-synthetic-b")
    device = await world.service.register_device(
        other_id,
        expo_push_token=PUSH,
        platform="ios",
        dual_capture="simultaneous",
        os_version=None,
        app_version=None,
    )
    await world.service.logout(token)
    count = len(world.events)
    await world.service.logout(token, device.id)
    assert len(world.events) == count
    assert [d.id for d in (await world.service.get_profile(other_id)).devices] == [device.id]


async def test_an_expired_token_of_a_revoked_family_removes_no_device() -> None:
    # Round-2 review F-m1: a token that leaked once must not keep the power to remove the
    # user's device after it expires.
    world = World()
    user_id, token = await _sign_up(world)
    device = await world.service.register_device(
        user_id,
        expo_push_token=PUSH,
        platform="ios",
        dual_capture="simultaneous",
        os_version=None,
        app_version=None,
    )
    await world.service.refresh(token)
    outcome, _ = await world.service.refresh(token)
    assert outcome is RefreshOutcome.REUSED
    world.clock.advance(timedelta(days=world.settings.refresh_token_days))
    count = len(world.events)
    await world.service.logout(token, device.id)
    assert len(world.events) == count
    assert [d.id for d in (await world.service.get_profile(user_id)).devices] == [device.id]


async def test_a_link_base_with_a_token_gets_exactly_one_token() -> None:
    # Round-2 review F-m2: the issued token replaces a token already in the base URL.
    world = World(link_base="cotraining://auth/magic-link?token=configured&src=app")
    await world.service.request_magic_link(ADDRESS, "127.0.0.1")
    query = parse_qs(urlparse(world.mail.sent[-1].link).query)
    assert query["src"] == ["app"]
    assert len(query["token"]) == 1
    assert query["token"] != ["configured"]
    count = len(world.events)
    await world.service.verify_magic_link(
        query["token"][0], age_confirmed_16_plus=True, timezone=TZ, locale="da"
    )
    assert len(world.events) == count + 1


async def test_a_link_base_with_a_query_gives_a_well_formed_link() -> None:
    # RT54: the token is added as a query parameter, not glued on with a second "?".
    world = World(link_base="cotraining://auth/magic-link?src=app")
    await world.service.request_magic_link(ADDRESS, "127.0.0.1")
    link = world.mail.sent[-1].link
    assert link.count("?") == 1
    query = parse_qs(urlparse(link).query)
    assert query["src"] == ["app"]
    assert len(query["token"]) == 1
    count = len(world.events)
    await world.service.verify_magic_link(
        query["token"][0], age_confirmed_16_plus=True, timezone=TZ, locale="da"
    )
    assert len(world.events) == count + 1


async def test_dev_sign_in_still_works_one_failure_below_the_limit() -> None:
    # F-m21: the lockout starts at the limit, not one before it.
    world = World(dev_enabled=True)
    for _ in range(world.settings.dev_signin_failures_per_window - 1):
        with pytest.raises(InvalidCredentials):
            await world.service.dev_sign_in(
                DEV_ADDRESS, "wrong-phrase", age_confirmed_16_plus=True, timezone=TZ, locale="da"
            )
    await world.service.dev_sign_in(
        DEV_ADDRESS, world.dev_phrase, age_confirmed_16_plus=True, timezone=TZ, locale="da"
    )
    assert world.event_types() == ["user_signed_up"]


# --- admin sign-in (ARCHITECTURE 6, W10 wp9-report-block-admin) --------------------------------

ADMIN_SUBJECT = "synthetic-admin-1"


async def test_an_allow_listed_user_gets_an_admin_token_and_one_event() -> None:
    world = World(admin_subjects=frozenset({("apple", ADMIN_SUBJECT)}))
    user, _ = await _sign_up(world, ADMIN_SUBJECT)
    events = len(world.events)
    credential = world.provider_credential("apple", ADMIN_SUBJECT)
    token = await world.service.admin_sign_in(Provider.APPLE, credential, "n")
    assert world.access.verify_admin(token.access) == user
    assert token.expires_in_seconds == world.settings.admin_token_minutes * 60
    assert len(world.events) == events + 1
    assert world.events[-1].type == "admin_signed_in"
    assert dict(world.events[-1].payload) == {"user_id": str(user)}
    with pytest.raises(InvalidAccessToken):
        world.access.verify(token.access)  # never a member token


async def test_every_admin_sign_in_miss_is_one_not_found_and_writes_nothing() -> None:
    listed = frozenset({("apple", ADMIN_SUBJECT)})
    # A listed subject with no user; an unlisted user; a bad provider token; the other provider.
    world = World(admin_subjects=listed)
    await _sign_up(world, "sub-synthetic-member")
    events = len(world.events)
    users = len(world.store.tables.users)
    cases = [
        (Provider.APPLE, world.provider_credential("apple", ADMIN_SUBJECT)),
        (Provider.APPLE, world.provider_credential("apple", "sub-synthetic-member")),
        (Provider.APPLE, "synthetic-unknown-credential"),
        (Provider.GOOGLE, world.provider_credential("google", ADMIN_SUBJECT)),
        (Provider.EMAIL, "synthetic-unknown-credential"),
    ]
    for provider, credential in cases:
        with pytest.raises(AdminNotFound):
            await world.service.admin_sign_in(provider, credential, "n")
    assert len(world.events) == events
    assert len(world.store.tables.users) == users
    # An empty allow-list refuses even a user who would otherwise match.
    empty = World()
    await _sign_up(empty, ADMIN_SUBJECT)
    with pytest.raises(AdminNotFound):
        await empty.service.admin_sign_in(
            Provider.APPLE, empty.provider_credential("apple", ADMIN_SUBJECT), "n"
        )


async def test_a_dev_sign_in_token_is_never_an_admin_token() -> None:
    world = World(dev_enabled=True, admin_subjects=frozenset({("apple", ADMIN_SUBJECT)}))
    pair = await world.service.dev_sign_in(
        DEV_ADDRESS, world.dev_phrase, age_confirmed_16_plus=True, timezone=TZ, locale="da"
    )
    with pytest.raises(InvalidAccessToken):
        world.access.verify_admin(pair.access)
