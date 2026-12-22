"""AC-X2 for the identity commands on the real database, as ``ct_api``: each command adds exactly
one ``domain_events`` row in its transaction, and a refused request adds none and writes no
projection row. The refresh-reuse case also proves the family revocation survives the 401.
"""

from __future__ import annotations

import asyncio
import secrets
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass, field
from datetime import timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from cotraining.adapters.auth.config import LOCAL, SigningKeys
from cotraining.adapters.auth.dev_signin import DevSignInPolicy
from cotraining.adapters.auth.ids import Uuid7Ids
from cotraining.adapters.auth.jwt_tokens import AccessTokenService
from cotraining.adapters.db.roles import API
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.identity.commands import IdentityService
from cotraining.app.identity.model import (
    AgeConfirmationRequired,
    InvalidCredentials,
    NotFound,
    Provider,
    RefreshOutcome,
)
from cotraining.app.ports import VerifiedIdentity
from cotraining.settings import DEFAULTS
from tests.app.identity_support import DEV_ADDRESS, NOW, dev_config
from tests.db.support import TestDb
from tests.fakes import FakeProviderVerifier, RecordingEmailSender, SettableClock

TZ = "Europe/Copenhagen"
PUSH_PREFIX = "push-synthetic-"
PROJECTION_TABLES = ("users", "auth_identities", "refresh_tokens", "magic_links", "devices")


def _push() -> str:
    return PUSH_PREFIX + secrets.token_hex(4)


@dataclass
class Rig:
    engine: AsyncEngine
    db: TestDb
    clock: SettableClock = field(default_factory=lambda: SettableClock(NOW))
    verifier: FakeProviderVerifier = field(default_factory=FakeProviderVerifier)
    mail: RecordingEmailSender = field(default_factory=RecordingEmailSender)
    phrase: str = field(
        default_factory=lambda: secrets.token_urlsafe(DEFAULTS.dev_signin_passphrase_min_chars)
    )

    def __post_init__(self) -> None:
        self.access = AccessTokenService(
            SigningKeys(secrets.token_bytes(DEFAULTS.signing_key_min_bytes), None),
            "cotraining-api",
            DEFAULTS,
            self.clock,
        )
        self.service = IdentityService(
            uow_factory=lambda: SqlUnitOfWork(self.engine),
            clock=self.clock,
            ids=Uuid7Ids(self.clock),
            settings=DEFAULTS,
            access_tokens=self.access,
            verifier=self.verifier,
            email_sender=self.mail,
            link_base_url="cotraining://auth/magic-link",
            dev_gate=DevSignInPolicy(dev_config(self.phrase, enabled=True), LOCAL, DEFAULTS),
        )

    def credential(self, provider: str = "apple") -> str:
        subject = "sub-synthetic-" + secrets.token_hex(6)
        value = "synthetic-" + secrets.token_hex(8)
        self.verifier.add(provider, value, VerifiedIdentity(subject, None, False))
        return value

    async def sign_up(self) -> tuple[uuid.UUID, str]:
        pair = await self.service.sign_in_with_provider(
            Provider.APPLE,
            self.credential(),
            "n",
            age_confirmed_16_plus=True,
            timezone=TZ,
            locale="da",
        )
        return self.access.verify(pair.access), pair.refresh

    def link_secret(self) -> str:
        return parse_qs(urlparse(self.mail.sent[-1].link).query)["token"][0]

    async def counts(self) -> dict[str, int]:
        superuser = self.db.engine()
        try:
            async with superuser.connect() as conn:
                out = {}
                for table in ("domain_events", *PROJECTION_TABLES):
                    value = (await conn.execute(text(f"SELECT count(*) FROM {table}"))).scalar()  # noqa: S608 - constant names
                    out[table] = int(value or 0)
                return out
        finally:
            await superuser.dispose()

    async def last_event_type(self) -> str:
        superuser = self.db.engine()
        try:
            async with superuser.connect() as conn:
                value = (
                    await conn.execute(text("SELECT type FROM domain_events ORDER BY seq DESC"))
                ).scalar()
                return str(value)
        finally:
            await superuser.dispose()


@pytest.fixture
async def rig(migrated_db: TestDb) -> AsyncIterator[Rig]:
    engine = migrated_db.engine(API)
    yield Rig(engine=engine, db=migrated_db)
    await engine.dispose()


type Command = Callable[[Rig], Awaitable[Callable[[], Awaitable[object]]]]


async def _sign_up(rig: Rig) -> Callable[[], Awaitable[object]]:
    return rig.sign_up


async def _sign_in(rig: Rig) -> Callable[[], Awaitable[object]]:
    value = rig.credential()
    await rig.service.sign_in_with_provider(
        Provider.APPLE, value, "n", age_confirmed_16_plus=True, timezone=TZ, locale="da"
    )
    return lambda: rig.service.sign_in_with_provider(
        Provider.APPLE, value, "n", age_confirmed_16_plus=False, timezone=TZ, locale="da"
    )


async def _magic_request(rig: Rig) -> Callable[[], Awaitable[object]]:
    address = f"user-synthetic-{secrets.token_hex(4)}@example.test"
    return lambda: rig.service.request_magic_link(address, "127.0.0.1")


async def _magic_verify(rig: Rig) -> Callable[[], Awaitable[object]]:
    await rig.service.request_magic_link(
        f"user-synthetic-{secrets.token_hex(4)}@example.test", "127.0.0.2"
    )
    secret = rig.link_secret()
    return lambda: rig.service.verify_magic_link(
        secret, age_confirmed_16_plus=True, timezone=TZ, locale="en"
    )


async def _refresh(rig: Rig) -> Callable[[], Awaitable[object]]:
    _, value = await rig.sign_up()
    return lambda: rig.service.refresh(value)


async def _refresh_reuse(rig: Rig) -> Callable[[], Awaitable[object]]:
    _, value = await rig.sign_up()
    await rig.service.refresh(value)
    return lambda: rig.service.refresh(value)


async def _logout(rig: Rig) -> Callable[[], Awaitable[object]]:
    _, value = await rig.sign_up()
    return lambda: rig.service.logout(value)


async def _logout_revoked_with_device(rig: Rig) -> Callable[[], Awaitable[object]]:
    # F-m25: the family is already revoked by a reuse; logout still removes the named device.
    user_id, value = await rig.sign_up()
    device = await rig.service.register_device(
        user_id,
        expo_push_token=_push(),
        platform="ios",
        dual_capture="none",
        os_version=None,
        app_version=None,
    )
    await rig.service.refresh(value)
    await rig.service.refresh(value)
    return lambda: rig.service.logout(value, device.id)


async def _profile(rig: Rig) -> Callable[[], Awaitable[object]]:
    user_id, _ = await rig.sign_up()
    return lambda: rig.service.update_profile(user_id, locale="en", display_name="user-a")


async def _device_register(rig: Rig) -> Callable[[], Awaitable[object]]:
    user_id, _ = await rig.sign_up()
    return lambda: rig.service.register_device(
        user_id,
        expo_push_token=_push(),
        platform="ios",
        dual_capture="simultaneous",
        os_version=None,
        app_version=None,
    )


async def _device_remove(rig: Rig) -> Callable[[], Awaitable[object]]:
    user_id, _ = await rig.sign_up()
    device = await rig.service.register_device(
        user_id,
        expo_push_token=_push(),
        platform="android",
        dual_capture="none",
        os_version=None,
        app_version=None,
    )
    return lambda: rig.service.remove_device(user_id, device.id)


async def _dev(rig: Rig) -> Callable[[], Awaitable[object]]:
    return lambda: rig.service.dev_sign_in(
        DEV_ADDRESS, rig.phrase, age_confirmed_16_plus=True, timezone=TZ, locale="da"
    )


COMMANDS: list[tuple[str, Command, str]] = [
    ("sign-up", _sign_up, "user_signed_up"),
    ("sign-in", _sign_in, "user_signed_in"),
    ("magic-link request", _magic_request, "magic_link_issued"),
    ("magic-link verify", _magic_verify, "user_signed_up"),
    ("refresh", _refresh, "token_refreshed"),
    ("refresh reuse", _refresh_reuse, "refresh_family_revoked"),
    ("logout", _logout, "user_signed_out"),
    ("logout of a revoked family", _logout_revoked_with_device, "device_removed"),
    ("profile update", _profile, "profile_updated"),
    ("device register", _device_register, "device_registered"),
    ("device remove", _device_remove, "device_removed"),
    ("dev sign-in", _dev, "user_signed_up"),
]


@pytest.mark.parametrize(("name", "prepare", "event_type"), COMMANDS, ids=[c[0] for c in COMMANDS])
async def test_each_command_writes_exactly_one_event(
    rig: Rig, name: str, prepare: Command, event_type: str
) -> None:
    command = await prepare(rig)
    before = await rig.counts()
    await command()
    after = await rig.counts()
    assert after["domain_events"] == before["domain_events"] + 1, name
    assert await rig.last_event_type() == event_type


async def _refused(
    rig: Rig, command: Callable[[], Awaitable[object]], error: type[Exception]
) -> None:
    before = await rig.counts()
    with pytest.raises(error):
        await command()
    assert await rig.counts() == before


async def test_refusals_write_nothing(rig: Rig) -> None:
    await _refused(
        rig,
        lambda: rig.service.sign_in_with_provider(
            Provider.APPLE, "unknown", "n", age_confirmed_16_plus=True, timezone=TZ, locale="da"
        ),
        InvalidCredentials,
    )
    fresh = rig.credential()
    await _refused(
        rig,
        lambda: rig.service.sign_in_with_provider(
            Provider.APPLE, fresh, "n", age_confirmed_16_plus=False, timezone=TZ, locale="da"
        ),
        AgeConfirmationRequired,
    )

    await rig.service.request_magic_link("user-synthetic-r@example.test", "127.0.0.3")
    secret = rig.link_secret()
    await rig.service.verify_magic_link(
        secret, age_confirmed_16_plus=True, timezone=TZ, locale="da"
    )
    await _refused(
        rig,
        lambda: rig.service.verify_magic_link(
            secret, age_confirmed_16_plus=True, timezone=TZ, locale="da"
        ),
        InvalidCredentials,
    )
    await rig.service.request_magic_link("user-synthetic-s@example.test", "127.0.0.4")
    late = rig.link_secret()
    rig.clock.advance(timedelta(minutes=DEFAULTS.magic_link_minutes))
    await _refused(
        rig,
        lambda: rig.service.verify_magic_link(
            late, age_confirmed_16_plus=True, timezone=TZ, locale="da"
        ),
        InvalidCredentials,
    )

    owner, _ = await rig.sign_up()
    other, _ = await rig.sign_up()
    device = await rig.service.register_device(
        owner,
        expo_push_token=_push(),
        platform="ios",
        dual_capture="none",
        os_version=None,
        app_version=None,
    )
    await _refused(rig, lambda: rig.service.remove_device(other, device.id), NotFound)

    before = await rig.counts()
    await rig.service.update_profile(owner, timezone=TZ, locale="da")
    assert await rig.counts() == before


async def test_refresh_reuse_revokes_the_whole_family_and_it_persists(rig: Rig) -> None:
    user_id, first = await rig.sign_up()
    outcome, rotated = await rig.service.refresh(first)
    assert outcome is RefreshOutcome.ROTATED and rotated is not None

    outcome, pair = await rig.service.refresh(first)
    assert (outcome, pair) == (RefreshOutcome.REUSED, None)

    superuser = rig.db.engine()
    try:
        async with superuser.connect() as conn:
            result = await conn.execute(
                text("SELECT revoked_at FROM refresh_tokens WHERE user_id = :u"), {"u": user_id}
            )
            rows = result.all()
    finally:
        await superuser.dispose()
    assert len(rows) == 2
    assert all(r[0] is not None for r in rows)
    with pytest.raises(InvalidCredentials):
        await rig.service.refresh(rotated.refresh)


async def test_magic_link_lifetime_on_the_database(rig: Rig) -> None:
    # Both sides of the AC-1.3 boundary (review F-M4): usable one second before, refused at it.
    await rig.service.request_magic_link("user-synthetic-t@example.test", "127.0.0.5")
    early = rig.link_secret()
    await rig.service.request_magic_link("user-synthetic-u@example.test", "127.0.0.5")
    boundary = rig.link_secret()
    rig.clock.advance(timedelta(minutes=DEFAULTS.magic_link_minutes, seconds=-1))
    await rig.service.verify_magic_link(early, age_confirmed_16_plus=True, timezone=TZ, locale="da")
    rig.clock.advance(timedelta(seconds=1))
    await _refused(
        rig,
        lambda: rig.service.verify_magic_link(
            boundary, age_confirmed_16_plus=True, timezone=TZ, locale="da"
        ),
        InvalidCredentials,
    )


async def test_concurrent_first_sign_ins_make_one_user(migrated_db: TestDb) -> None:
    # Two first sign-ins with one provider subject at once, each on its own connection: the loser
    # hits the unique index, rolls back with no event and signs in instead (review F-m3).
    engine = migrated_db.engine(API)
    try:
        rig = Rig(engine=engine, db=migrated_db)
        subject = "sub-synthetic-" + secrets.token_hex(6)
        credentials = []
        for _ in range(2):
            value = "synthetic-" + secrets.token_hex(8)
            rig.verifier.add("apple", value, VerifiedIdentity(subject, None, False))
            credentials.append(value)
        before = await rig.counts()
        pairs = await asyncio.gather(
            *(
                rig.service.sign_in_with_provider(
                    Provider.APPLE, c, "n", age_confirmed_16_plus=True, timezone=TZ, locale="da"
                )
                for c in credentials
            )
        )
        assert len({rig.access.verify(p.access) for p in pairs}) == 1
        after = await rig.counts()
        assert after["users"] == before["users"] + 1
        assert after["auth_identities"] == before["auth_identities"] + 1
        assert after["domain_events"] == before["domain_events"] + len(credentials)
    finally:
        await engine.dispose()
