"""AC-X2 for the pact commands on the real database, as ``ct_api``: each command adds exactly one
``domain_events`` row in its transaction, and a refused command adds none and writes no
projection row.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from dataclasses import dataclass
from datetime import timedelta

import pytest
from sqlalchemy import text

from cotraining.adapters.auth.ids import Uuid7Ids
from cotraining.adapters.db.pacts import SqlPactStore
from cotraining.adapters.db.roles import API
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.pact.commands import PactService
from cotraining.app.pact.model import InviteNotFound, PactConflict, PactNotFound, PactView
from cotraining.app.ports import PactMemberRecord
from cotraining.settings import DEFAULTS
from tests.db.support import TestDb
from tests.db.test_identity_events import Rig
from tests.fakes import FakeLiveSessions

PACT_TABLES = ("pacts", "pact_members", "invites")


@dataclass
class PactRig(Rig):
    def __post_init__(self) -> None:
        super().__post_init__()
        self.live = FakeLiveSessions()
        self.pacts = PactService(
            uow_factory=lambda: SqlUnitOfWork(self.engine),
            clock=self.clock,
            ids=Uuid7Ids(self.clock),
            settings=DEFAULTS,
            live_sessions=self.live,
        )

    async def user(self) -> uuid.UUID:
        user_id, _ = await self.sign_up()
        return user_id

    async def pact_counts(self) -> dict[str, int]:
        superuser = self.db.engine()
        try:
            async with superuser.connect() as conn:
                out = {}
                for table in ("domain_events", *PACT_TABLES):
                    value = (await conn.execute(text(f"SELECT count(*) FROM {table}"))).scalar()  # noqa: S608 - constant names
                    out[table] = int(value or 0)
                return out
        finally:
            await superuser.dispose()

    async def joined(self) -> tuple[uuid.UUID, uuid.UUID, PactView]:
        a, b = await self.user(), await self.user()
        pact = await self.pacts.create(a, 1, "forfeit-synthetic")
        invite = await self.pacts.issue_invite(a, pact.id)
        return a, b, await self.pacts.accept_invite(b, invite.code)

    async def active(self) -> tuple[uuid.UUID, uuid.UUID, PactView]:
        a, b, pact = await self.joined()
        await self.pacts.sign(a, pact.id, 3)
        return a, b, await self.pacts.sign(b, pact.id, 2)


@pytest.fixture
async def rig(migrated_db: TestDb) -> AsyncIterator[PactRig]:
    engine = migrated_db.engine(API)
    yield PactRig(engine=engine, db=migrated_db)
    await engine.dispose()


type Prepared = Callable[[], Awaitable[object]]
type Command = Callable[[PactRig], Awaitable[Prepared]]


async def _create(rig: PactRig) -> Prepared:
    a = await rig.user()
    return lambda: rig.pacts.create(a, 4, "forfeit-synthetic")


async def _invite(rig: PactRig) -> Prepared:
    a = await rig.user()
    pact = await rig.pacts.create(a, 4, None)
    return lambda: rig.pacts.issue_invite(a, pact.id)


async def _accept(rig: PactRig) -> Prepared:
    a, b = await rig.user(), await rig.user()
    pact = await rig.pacts.create(a, 4, None)
    invite = await rig.pacts.issue_invite(a, pact.id)
    return lambda: rig.pacts.accept_invite(b, invite.code)


async def _sign(rig: PactRig) -> Prepared:
    a, _, pact = await rig.joined()
    return lambda: rig.pacts.sign(a, pact.id, 3)


async def _activate(rig: PactRig) -> Prepared:
    a, b, pact = await rig.joined()
    await rig.pacts.sign(a, pact.id, 3)
    return lambda: rig.pacts.sign(b, pact.id, 4)


async def _pause(rig: PactRig) -> Prepared:
    a, _, pact = await rig.active()
    return lambda: rig.pacts.request_pause(a, pact.id)


async def _consent(rig: PactRig) -> Prepared:
    a, b, pact = await rig.active()
    await rig.pacts.request_pause(a, pact.id)
    return lambda: rig.pacts.consent_pause(b, pact.id)


async def _resume(rig: PactRig) -> Prepared:
    a, b, pact = await rig.active()
    await rig.pacts.request_pause(a, pact.id)
    await rig.pacts.consent_pause(b, pact.id)
    return lambda: rig.pacts.resume(a, pact.id)


async def _leave(rig: PactRig) -> Prepared:
    a, _, pact = await rig.active()
    return lambda: rig.pacts.leave(a, pact.id)


async def _flush_due(rig: PactRig) -> None:
    """Complete the earlier cases' pacts in the module's database, so a due command that follows
    completes this case's pact alone."""
    start = rig.clock.now()
    rig.clock.at = start + timedelta(weeks=DEFAULTS.pact_length_weeks_range.max * 2)
    await rig.pacts.complete_due()
    rig.clock.at = start


async def _complete(rig: PactRig) -> Prepared:
    await _flush_due(rig)
    _, _, pact = await rig.active()
    assert pact.ends_at is not None
    rig.clock.at = pact.ends_at
    return rig.pacts.complete_due


async def _renew(rig: PactRig) -> Prepared:
    await _flush_due(rig)
    a, _, pact = await rig.active()
    assert pact.ends_at is not None
    rig.clock.at = pact.ends_at
    assert await rig.pacts.complete_due() == 1
    return lambda: rig.pacts.renew(a, pact.id)


COMMANDS: list[tuple[str, Command, str]] = [
    ("create", _create, "pact_created"),
    ("invite", _invite, "invite_issued"),
    ("accept", _accept, "invite_accepted"),
    ("sign", _sign, "pact_signed"),
    ("last signature", _activate, "pact_activated"),
    ("pause request", _pause, "pause_requested"),
    ("pause consent", _consent, "pact_paused"),
    ("resume", _resume, "pact_resumed"),
    ("leave", _leave, "pact_ended"),
    ("complete", _complete, "pact_completed"),
    ("renew", _renew, "pact_renewed"),
]


@pytest.mark.parametrize(("name", "prepare", "event_type"), COMMANDS, ids=[c[0] for c in COMMANDS])
async def test_each_command_writes_exactly_one_event(
    rig: PactRig, name: str, prepare: Command, event_type: str
) -> None:
    command = await prepare(rig)
    before = await rig.pact_counts()
    await command()
    after = await rig.pact_counts()
    assert after["domain_events"] == before["domain_events"] + 1, name
    assert await rig.last_event_type() == event_type


async def test_the_sign_event_stores_the_receive_consent_version(rig: PactRig) -> None:
    # W15a (AC-2.3, THREAT-MODEL T8): both signatures record the text version and locale read.
    a, b, pact = await rig.joined()
    superuser = rig.db.engine()

    async def last_payload() -> dict[str, object]:
        async with superuser.connect() as conn:
            value = (
                await conn.execute(
                    text("SELECT payload::text FROM domain_events ORDER BY seq DESC")
                )
            ).scalar()
        loaded = json.loads(str(value))
        assert isinstance(loaded, dict)
        return loaded

    try:
        await rig.pacts.sign(a, pact.id, 3, consent_version="w5-1", consent_locale="da")
        assert await rig.last_event_type() == "pact_signed"
        first = await last_payload()
        assert (first["consent_version"], first["consent_locale"]) == ("w5-1", "da")
        assert first["weekly_target"] == 3
        await rig.pacts.sign(b, pact.id, 2, consent_version="w5-1", consent_locale="en")
        assert await rig.last_event_type() == "pact_activated"
        second = await last_payload()
        assert (second["consent_version"], second["consent_locale"]) == ("w5-1", "en")
    finally:
        await superuser.dispose()


async def _refused(rig: PactRig, command: Prepared, error: type[Exception]) -> None:
    before = await rig.pact_counts()
    with pytest.raises(error):
        await command()
    assert await rig.pact_counts() == before


async def test_refusals_write_nothing(rig: PactRig) -> None:
    a, b, c = await rig.user(), await rig.user(), await rig.user()
    await _refused(rig, lambda: rig.pacts.create(a, 0, None), PactConflict)
    pact = await rig.pacts.create(a, 4, None)
    await _refused(rig, lambda: rig.pacts.sign(a, pact.id, 3), PactConflict)  # awaiting partner
    await _refused(rig, lambda: rig.pacts.issue_invite(c, pact.id), PactNotFound)
    invite = await rig.pacts.issue_invite(a, pact.id)
    await _refused(rig, lambda: rig.pacts.accept_invite(a, invite.code), InviteNotFound)
    await rig.pacts.accept_invite(b, invite.code)
    await _refused(rig, lambda: rig.pacts.accept_invite(c, invite.code), InviteNotFound)
    await _refused(rig, lambda: rig.pacts.issue_invite(a, pact.id), PactConflict)  # pact full
    await _refused(rig, lambda: rig.pacts.request_pause(a, pact.id), PactConflict)  # pending
    await rig.pacts.sign(a, pact.id, 3)
    await _refused(rig, lambda: rig.pacts.sign(a, pact.id, 3), PactConflict)  # already signed
    await rig.pacts.sign(b, pact.id, 3)
    await _refused(rig, lambda: rig.pacts.consent_pause(b, pact.id), PactConflict)  # no request
    await rig.pacts.request_pause(a, pact.id)
    await _refused(rig, lambda: rig.pacts.consent_pause(a, pact.id), PactConflict)  # own request
    rig.live.live.add(pact.id)
    await _refused(rig, lambda: rig.pacts.consent_pause(b, pact.id), PactConflict)  # live
    await _refused(rig, lambda: rig.pacts.renew(a, pact.id), PactConflict)  # active
    await rig.pacts.leave(b, pact.id)
    await _refused(rig, lambda: rig.pacts.renew(a, pact.id), PactConflict)  # partner left
    await _refused(rig, lambda: rig.pacts.leave(a, pact.id), PactConflict)  # terminal

    other = await rig.pacts.create(a, 4, None)
    expiring = await rig.pacts.issue_invite(a, other.id)
    rig.clock.advance(timedelta(days=DEFAULTS.invite_days))
    await _refused(rig, lambda: rig.pacts.accept_invite(c, expiring.code), InviteNotFound)


# --- two invites raced on one pact (review F-m2) -------------------------------------------------


class _SlowMembersStore(SqlPactStore):
    """Holds its transaction open after reading the members, so a second accept overlaps it."""

    async def members(self, pact_id: uuid.UUID) -> Sequence[PactMemberRecord]:
        found = await super().members(pact_id)
        await asyncio.sleep(0.05)  # hold the pact row lock while the other accept tries
        return found


class _SlowMembersUnitOfWork(SqlUnitOfWork):
    @property
    def pacts(self) -> SqlPactStore:
        return _SlowMembersStore(self.connection)


async def test_two_invites_raced_never_add_a_third_member(rig: PactRig) -> None:
    a, b, c = await rig.user(), await rig.user(), await rig.user()
    pact = await rig.pacts.create(a, 1, None)
    first = await rig.pacts.issue_invite(a, pact.id)
    second = await rig.pacts.issue_invite(a, pact.id)
    slow = PactService(
        uow_factory=lambda: _SlowMembersUnitOfWork(rig.engine),
        clock=rig.clock,
        ids=Uuid7Ids(rig.clock),
        settings=DEFAULTS,
        live_sessions=rig.live,
    )
    before = await rig.pact_counts()

    results = await asyncio.gather(
        slow.accept_invite(b, first.code),
        slow.accept_invite(c, second.code),
        return_exceptions=True,
    )

    assert sum(isinstance(r, PactView) for r in results) == 1, results
    assert sum(isinstance(r, InviteNotFound) for r in results) == 1, results
    after = await rig.pact_counts()
    assert after["pact_members"] == before["pact_members"] + 1
    assert after["domain_events"] == before["domain_events"] + 1
