"""The data export on the real database, as ``ct_api`` (W10, AC-9.2): the user's own rows and
events (through ``ct_export_events``), no partner id, one event and one ``data_exports`` row.
Rework round 2 (F-M4): ``ready_export`` answers the newest ready, unexpired export of the window,
and two concurrent requests of one user make one row (the user-row lock)."""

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

from cotraining.adapters.db.roles import ERASURE
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.identity.model import NotFound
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
