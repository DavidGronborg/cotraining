"""AC-X2 for the trust commands on the real database, as ``ct_api`` (W10, wp9-report-block-admin).

The database twins of ``tests/app/test_trust_commands.py``, the block of
``tests/app/test_pact_commands.py`` and the admin sign-in of
``tests/app/test_identity_commands.py``: each command adds exactly one ``domain_events`` row with
ids-only payloads in its transaction, a refusal adds none, and the block's pact, member, block
and session rows commit or roll back together.
"""

from __future__ import annotations

import asyncio
import json
import secrets
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from typing import Any

import pytest
from sqlalchemy import text

from cotraining.adapters.auth.config import LOCAL
from cotraining.adapters.auth.dev_signin import DevSignInPolicy
from cotraining.adapters.auth.ids import Uuid7Ids
from cotraining.adapters.db.planning import SqlPlanningStore
from cotraining.adapters.db.roles import API, JOBS
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.identity.commands import IdentityService
from cotraining.app.identity.model import Provider
from cotraining.app.pact.model import InviteNotFound
from cotraining.app.ports import PlannedSessionRecord, VerifiedIdentity
from cotraining.app.trust.commands import AdminService, ReportService
from cotraining.app.trust.model import ReportTargetNotFound, TrustConflict
from cotraining.domain.trust import ReportOutcome, ReportReason, ReportTargetKind
from cotraining.settings import DEFAULTS
from tests.app.identity_support import dev_config
from tests.db.support import TestDb, upgrade
from tests.db.test_checkin_events import CheckInRig, _locked_pair

TABLES = ("domain_events", "reports", "blocks", "legal_holds", "notification_outbox")
ADMIN_SUBJECT = "synthetic-admin-1"


@dataclass
class TrustRig(CheckInRig):
    def __post_init__(self) -> None:
        super().__post_init__()
        self.reports = ReportService(
            uow_factory=lambda: SqlUnitOfWork(self.engine),
            clock=self.clock,
            ids=Uuid7Ids(self.clock),
            settings=DEFAULTS,
        )
        self.admin = AdminService(
            uow_factory=lambda: SqlUnitOfWork(self.engine),
            clock=self.clock,
            ids=Uuid7Ids(self.clock),
            settings=DEFAULTS,
        )
        self.admin_identity = IdentityService(
            uow_factory=lambda: SqlUnitOfWork(self.engine),
            clock=self.clock,
            ids=Uuid7Ids(self.clock),
            settings=DEFAULTS,
            access_tokens=self.access,
            verifier=self.verifier,
            email_sender=self.mail,
            link_base_url="cotraining://auth/magic-link",
            dev_gate=DevSignInPolicy(dev_config(self.phrase, enabled=False), LOCAL, DEFAULTS),
            admin_tokens=self.access,
            admin_subjects=frozenset({("apple", ADMIN_SUBJECT)}),
        )

    async def table_counts(self) -> dict[str, int]:
        superuser = self.db.engine()
        try:
            async with superuser.connect() as conn:
                out = {}
                for table in TABLES:
                    value = (await conn.execute(text(f"SELECT count(*) FROM {table}"))).scalar()  # noqa: S608 - constant names
                    out[table] = int(value or 0)
                return out
        finally:
            await superuser.dispose()

    async def last_event(self) -> tuple[str, dict[str, Any]]:
        superuser = self.db.engine()
        try:
            async with superuser.connect() as conn:
                row = (
                    await conn.execute(
                        text("SELECT type, payload FROM domain_events ORDER BY seq DESC LIMIT 1")
                    )
                ).one()
                return str(row[0]), dict(row[1])
        finally:
            await superuser.dispose()

    async def scalar(self, sql: str, **params: object) -> object:
        superuser = self.db.engine()
        try:
            async with superuser.connect() as conn:
                return (await conn.execute(text(sql), params)).scalar()
        finally:
            await superuser.dispose()


@pytest.fixture
async def rig(fresh_db: TestDb) -> AsyncIterator[TrustRig]:
    await asyncio.to_thread(upgrade, fresh_db.name)
    api = fresh_db.engine(API)
    jobs = fresh_db.engine(JOBS)
    yield TrustRig(engine=api, db=fresh_db, jobs=jobs)
    await api.dispose()
    await jobs.dispose()


def _ids_only(payload: dict[str, Any]) -> None:
    text_ = json.dumps(payload)
    for word in ("user-synthetic", "label-synthetic", "forfeit-synthetic", "synthetic-admin"):
        assert word not in text_


async def test_each_report_and_admin_command_writes_exactly_one_event(rig: TrustRig) -> None:
    a, b, pact_id, _, _ = await _locked_pair(rig)
    admin = await rig.user()

    before = await rig.table_counts()
    receipt = await rig.reports.file(a, ReportTargetKind.PROFILE, b, ReportReason.HARASSMENT)
    after = await rig.table_counts()
    assert after["domain_events"] == before["domain_events"] + 1
    assert after["reports"] == before["reports"] + 1
    assert after["notification_outbox"] == before["notification_outbox"]  # nobody is pushed
    kind, payload = await rig.last_event()
    assert kind == "report_filed"
    assert set(payload) == {"report_id", "user_id", "pact_id", "target_kind", "target_id", "reason"}
    _ids_only(payload)
    (view,) = await rig.admin.queue()
    assert view.id == receipt.id and view.pact_id == pact_id

    # A duplicate (the same reason) writes nothing; another reason is its own report (W10
    # decision 3, rework round 2).
    again = await rig.reports.file(a, ReportTargetKind.PROFILE, b, ReportReason.HARASSMENT)
    assert again == receipt
    assert await rig.table_counts() == after
    other = await rig.reports.file(a, ReportTargetKind.PROFILE, b, ReportReason.OTHER)
    assert other != receipt
    assert (await rig.table_counts())["reports"] == after["reports"] + 1

    commands: list[tuple[Callable[[], Awaitable[object]], str]] = [
        (lambda: rig.admin.place_hold(admin, receipt.id), "legal_hold_placed"),
        (lambda: rig.admin.release_hold(admin, receipt.id), "legal_hold_released"),
        (lambda: rig.admin.close(admin, receipt.id, ReportOutcome.NO_ACTION), "report_closed"),
    ]
    for command, expected in commands:
        count = (await rig.table_counts())["domain_events"]
        await command()
        assert (await rig.table_counts())["domain_events"] == count + 1
        kind, payload = await rig.last_event()
        assert kind == expected
        _ids_only(payload)

    # Refusals write nothing.
    before = await rig.table_counts()
    with pytest.raises(TrustConflict):
        await rig.admin.close(admin, receipt.id, ReportOutcome.NO_ACTION)
    with pytest.raises(TrustConflict):
        await rig.admin.release_hold(admin, receipt.id)
    assert await rig.table_counts() == before


async def test_the_blocked_person_reports_the_blocker_on_the_db(rig: TrustRig) -> None:
    # W11b decision 1 (review RT1, RT2): the block ended a's membership, and a's blocks row on b
    # admits b's report on a's profile under the pact the block ended.
    a, b, pact_id, _, _ = await _locked_pair(rig)
    await rig.pacts.block(a, pact_id)
    before = await rig.table_counts()
    receipt = await rig.reports.file(b, ReportTargetKind.PROFILE, a, ReportReason.HARASSMENT)
    after = await rig.table_counts()
    assert after["domain_events"] == before["domain_events"] + 1
    assert after["reports"] == before["reports"] + 1
    assert after["notification_outbox"] == before["notification_outbox"]  # nobody is pushed
    kind, payload = await rig.last_event()
    assert kind == "report_filed"
    assert payload["user_id"] == str(b) and payload["target_id"] == str(a)
    assert payload["pact_id"] == str(pact_id)
    _ids_only(payload)
    (view,) = await rig.admin.queue()
    assert view.id == receipt.id and view.pact_id == pact_id

    # The block gives neither side a path to a stranger, nor a stranger one to them.
    stranger = await rig.user()
    after = await rig.table_counts()  # the stranger's sign-up wrote its own event
    for reporter, target in ((stranger, a), (b, stranger)):
        with pytest.raises(ReportTargetNotFound):
            await rig.reports.file(reporter, ReportTargetKind.PROFILE, target, ReportReason.OTHER)
    assert await rig.table_counts() == after


async def test_block_ends_the_pact_and_the_live_session_in_one_event(rig: TrustRig) -> None:
    a, b, pact_id, _, theirs = await _locked_pair(rig)
    session = theirs[0]
    rig.clock.at = session.slot_start_at
    await rig.checkin.start(b, session.id)
    before = await rig.table_counts()
    await rig.pacts.block(a, pact_id)
    after = await rig.table_counts()
    assert after["domain_events"] == before["domain_events"] + 1
    assert after["blocks"] == before["blocks"] + 1
    assert after["notification_outbox"] == before["notification_outbox"]  # silent
    kind, payload = await rig.last_event()
    assert kind == "user_blocked"
    assert payload == {
        "pact_id": str(pact_id),
        "user_id": str(a),
        "blocked_id": str(b),
        "ended_session_ids": [str(session.id)],
        "pact_ids": [str(pact_id)],
    }
    assert await rig.scalar("SELECT status FROM pacts WHERE id = :p", p=pact_id) == "ended"
    status = await rig.scalar(
        "SELECT status || ':' || missed_reason FROM planned_sessions WHERE id = :s", s=session.id
    )
    assert status == "missed:pact_ended"
    left = await rig.scalar(
        "SELECT left_at IS NOT NULL FROM pact_members WHERE pact_id = :p AND user_id = :u",
        p=pact_id,
        u=a,
    )
    assert left is True
    # The blocked pair cannot form a new pact (either direction), and that refusal writes nothing.
    new = await rig.pacts.create(b, 2, None)
    code = (await rig.pacts.issue_invite(b, new.id)).code
    before = await rig.table_counts()
    with pytest.raises(InviteNotFound):
        await rig.pacts.accept_invite(a, code)
    assert await rig.table_counts() == before


class _FailingPlanning(SqlPlanningStore):
    """The planning store with a session write that fails: after the block row is inserted."""

    async def update_session_progress(self, session: PlannedSessionRecord) -> None:
        raise RuntimeError("synthetic failure after the block insert")


class _FailingUnit(SqlUnitOfWork):
    @property
    def planning(self) -> SqlPlanningStore:
        return _FailingPlanning(self.connection)


async def test_a_failed_block_persists_nothing(rig: TrustRig) -> None:
    a, b, pact_id, _, theirs = await _locked_pair(rig)
    session = theirs[0]
    rig.clock.at = session.slot_start_at
    await rig.checkin.start(b, session.id)
    rig.pacts._uow_factory = lambda: _FailingUnit(rig.engine)  # noqa: SLF001 - fault injection
    before = await rig.table_counts()
    with pytest.raises(RuntimeError, match="synthetic failure"):
        await rig.pacts.block(a, pact_id)
    assert await rig.table_counts() == before
    assert await rig.scalar("SELECT status FROM pacts WHERE id = :p", p=pact_id) == "active"
    status = await rig.scalar("SELECT status FROM planned_sessions WHERE id = :s", s=session.id)
    assert status == "live"
    left = await rig.scalar(
        "SELECT count(*) FROM pact_members WHERE pact_id = :p AND left_at IS NOT NULL", p=pact_id
    )
    assert left == 0


async def test_admin_sign_in_writes_one_event(rig: TrustRig) -> None:
    credential = "synthetic-" + secrets.token_hex(8)
    rig.verifier.add("apple", credential, VerifiedIdentity(ADMIN_SUBJECT, None, False))
    pair = await rig.service.sign_in_with_provider(
        Provider.APPLE, credential, "n", age_confirmed_16_plus=True, timezone="UTC", locale="da"
    )
    user = rig.access.verify(pair.access)
    before = await rig.table_counts()
    token = await rig.admin_identity.admin_sign_in(Provider.APPLE, credential, "n")
    assert rig.access.verify_admin(token.access) == user
    assert (await rig.table_counts())["domain_events"] == before["domain_events"] + 1
    assert await rig.last_event() == ("admin_signed_in", {"user_id": str(user)})
