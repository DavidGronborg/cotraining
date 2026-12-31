"""The data export on the real database, as ``ct_api`` (W10, AC-9.2): the user's own rows and
events (through ``ct_export_events``), no partner id, one event and one ``data_exports`` row.
Rework round 2 (F-M4): ``ready_export`` answers the newest ready, unexpired export of the window,
and two concurrent requests of one user make one row (the user-row lock). W12n
(wp9-export-chat-messages): the user's own chat messages and reactions and the nudges they sent and
received are in the zip, and none of the partner's messages, reactions or ids."""

from __future__ import annotations

import asyncio
import io
import json
import zipfile
from collections.abc import AsyncIterator
from datetime import timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from cotraining.adapters.auth.ids import Uuid7Ids
from cotraining.adapters.db.roles import ERASURE
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.identity.model import NotFound
from cotraining.app.ports import NudgeRecord
from cotraining.settings import DEFAULTS
from tests.db.test_checkin_events import CheckInRig, rig
from tests.db.test_erasure_store import ADDRESS, NAME_A, NAME_B, scenario

__all__ = ["rig"]


@pytest.fixture
async def erasure_engine(rig: CheckInRig) -> AsyncIterator[AsyncEngine]:
    engine = rig.db.engine(ERASURE)
    yield engine
    await engine.dispose()


async def test_the_export_holds_the_users_data_and_no_partner_id(
    rig: CheckInRig, erasure_engine: AsyncEngine
) -> None:
    s = await scenario(rig, erasure_engine)  # it already requested one export of A
    rig.clock.at += timedelta(minutes=DEFAULTS.export_reuse_minutes + 1)  # past the reuse window
    record = await s.exports.request_export(s.a)
    data = await s.exports.read_export_file(s.a, record.id)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    everything = b"".join(files.values())
    assert str(s.b).encode() not in everything
    assert NAME_B.encode() not in everything
    profile = json.loads(files["profile.json"])
    assert (profile[0]["email"], profile[0]["display_name"]) == (ADDRESS, NAME_A)
    assert [r["provider"] for r in json.loads(files["sign_in.json"])] == ["apple"]
    devices = json.loads(files["devices.json"])
    assert len(devices) == 1 and "expo_push_token" not in devices[0]
    pacts = json.loads(files["pacts.json"])
    assert pacts[0]["id"] == str(s.pact_id) and pacts[0]["created_by_me"] is True
    planning = json.loads(files["planning.json"])
    assert {r["record"] for r in planning} >= {"week_plan", "session"}
    sessions = [r for r in planning if r["record"] == "session"]
    assert sessions and all("planned_minutes" in r for r in sessions)
    assert json.loads(files["checkins.json"])
    events = json.loads(files["events.json"])
    assert events and all(e["record"] == "event" for e in events)
    assert "user_signed_up" in {e["type"] for e in events}
    game = json.loads(files["game.json"])
    assert {r["record"] for r in game} >= {"xp"}

    engine = rig.db.engine()
    try:
        async with engine.connect() as conn:
            rows = await conn.execute(
                text("SELECT count(*) FROM data_exports WHERE user_id = :a"), {"a": s.a}
            )
            assert rows.scalar() == 2
            kinds = await conn.execute(
                text("SELECT count(*) FROM domain_events WHERE type = 'data_export_requested'")
            )
            assert kinds.scalar() == 2
    finally:
        await engine.dispose()


TEXT_A = "text-synthetic-of-a"
TEXT_B = "text-synthetic-of-b"


async def test_the_export_holds_the_users_chat_and_nudges_and_none_of_the_partners(
    rig: CheckInRig, erasure_engine: AsyncEngine
) -> None:
    s = await scenario(rig, erasure_engine)
    ids = Uuid7Ids(rig.clock)
    now = rig.clock.now()
    async with SqlUnitOfWork(rig.engine) as uow:
        mine = await uow.chat.insert_message(ids.new_id(), s.pact_id, s.a, TEXT_A, now)
        theirs = await uow.chat.insert_message(ids.new_id(), s.pact_id, s.b, TEXT_B, now)
        assert await uow.chat.insert_reaction(ids.new_id(), s.pact_id, s.a, theirs.id, "clap", now)
        assert await uow.chat.insert_reaction(ids.new_id(), s.pact_id, s.b, mine.id, "clap", now)
        for sender, recipient in ((s.a, s.b), (s.b, s.a)):
            await uow.nudges.insert(
                NudgeRecord(
                    id=ids.new_id(),
                    pact_id=s.pact_id,
                    sender_id=sender,
                    recipient_id=recipient,
                    kind="nudge",
                    session_id=None,
                    local_day=now.date(),
                    created_at=now,
                )
            )
        await uow.commit()
    rig.clock.at += timedelta(minutes=DEFAULTS.export_reuse_minutes + 1)  # past the reuse window
    record = await s.exports.request_export(s.a)
    data = await s.exports.read_export_file(s.a, record.id)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}

    chat = json.loads(files["chat.json"])
    messages = [r for r in chat if r["record"] == "chat_message"]
    reactions = [r for r in chat if r["record"] == "chat_reaction"]
    assert [m["body"] for m in messages] == [TEXT_A]
    assert len(reactions) == 1  # A's reaction only, never B's on A's message
    assert (reactions[0]["ref_id"], reactions[0]["reaction"]) == (str(theirs.id), "clap")
    nudges = json.loads(files["nudges.json"])
    assert [r["record"] for r in nudges] == ["nudge", "nudge"]
    assert sorted(r["sent_by_me"] for r in nudges) == [False, True]
    assert all("sender_id" not in r and "recipient_id" not in r for r in nudges)
    everything = b"".join(files.values())
    assert TEXT_B.encode() not in everything
    assert str(s.b).encode() not in everything
    assert NAME_B.encode() not in everything


async def test_b_cannot_read_a_s_export(rig: CheckInRig, erasure_engine: AsyncEngine) -> None:
    s = await scenario(rig, erasure_engine)
    record = await s.exports.request_export(s.a)
    with pytest.raises(NotFound):
        await s.exports.get_export(s.b, record.id)
    with pytest.raises(NotFound):
        await s.exports.read_export_file(s.b, record.id)


async def test_ready_export_answers_the_windows_newest_unexpired_row(
    rig: CheckInRig, erasure_engine: AsyncEngine
) -> None:
    s = await scenario(rig, erasure_engine)  # one export of A at the rig's instant
    now = rig.clock.now()
    window = timedelta(minutes=DEFAULTS.export_reuse_minutes)
    ttl = timedelta(hours=DEFAULTS.export_ttl_hours)
    async with SqlUnitOfWork(rig.engine) as uow:
        found = await uow.exports.ready_export(s.a, now - window, now)
        assert found is not None and found.user_id == s.a
        assert await uow.exports.ready_export(s.b, now - window, now) is None
        assert await uow.exports.ready_export(s.a, now + timedelta(seconds=1), now) is None  # old
        assert await uow.exports.ready_export(s.a, now - window, now + ttl) is None  # expired


async def test_two_concurrent_requests_of_one_user_make_one_row(
    rig: CheckInRig, erasure_engine: AsyncEngine
) -> None:
    s = await scenario(rig, erasure_engine)
    rig.clock.at += timedelta(minutes=DEFAULTS.export_reuse_minutes + 1)  # past the first one
    first, second = await asyncio.gather(
        s.exports.request_export(s.a), s.exports.request_export(s.a)
    )
    assert first.id == second.id
    engine = rig.db.engine()
    try:
        async with engine.connect() as conn:
            rows = await conn.execute(
                text("SELECT count(*) FROM data_exports WHERE user_id = :a"), {"a": s.a}
            )
            assert rows.scalar() == 2  # the scenario's and one of the two concurrent ones
    finally:
        await engine.dispose()
