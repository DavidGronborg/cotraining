"""An app on the fakes: the identity, pact, planning and check-in services of ``tests.app``, no
database."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from cotraining.app.chat.commands import ChatService
from cotraining.app.checkin.commands import CheckInService
from cotraining.app.notify.service import NudgeService
from cotraining.app.pact.commands import NoLiveSession, PactService
from cotraining.app.planning.commands import PlanningService
from cotraining.app.snaps.commands import SnapService
from cotraining.app.stats.service import StatsService
from cotraining.app.trust.commands import AdminService, ReportService
from cotraining.composition import Container
from cotraining.http import create_app
from tests.app.checkin_support import DRAW_SEED
from tests.app.identity_support import World
from tests.fakes import SeededRandom


def _pacts(world: World) -> PactService:
    """The world's pact service; a plain identity ``World`` gets one on its own fakes."""
    found = getattr(world, "pacts", None)
    if isinstance(found, PactService):
        return found
    return PactService(
        uow_factory=world.uow,
        clock=world.clock,
        ids=world.ids,
        settings=world.settings,
        live_sessions=NoLiveSession(),
    )


def _planning(world: World) -> PlanningService:
    """The world's planning service; any other ``World`` gets one on its own fakes."""
    found = getattr(world, "planning", None)
    if isinstance(found, PlanningService):
        return found
    return PlanningService(
        uow_factory=world.uow, clock=world.clock, ids=world.ids, settings=world.settings
    )


def _checkin(world: World) -> CheckInService:
    """The world's check-in service; any other ``World`` gets one on its own fakes."""
    found = getattr(world, "checkin", None)
    if isinstance(found, CheckInService):
        return found
    return CheckInService(
        uow_factory=world.uow,
        clock=world.clock,
        ids=world.ids,
        settings=world.settings,
        planning=_planning(world),
        random=SeededRandom(DRAW_SEED),
    )


def _stats(world: World) -> StatsService:
    """The world's stats service; any other ``World`` gets one on its own fakes."""
    found = getattr(world, "stats", None)
    if isinstance(found, StatsService):
        return found
    return StatsService(uow_factory=world.uow, clock=world.clock, settings=world.settings)


def _reports(world: World) -> ReportService:
    """The world's report service; any other ``World`` gets one on its own fakes."""
    found = getattr(world, "reports", None)
    if isinstance(found, ReportService):
        return found
    return ReportService(
        uow_factory=world.uow, clock=world.clock, ids=world.ids, settings=world.settings
    )


def _admin(world: World) -> AdminService:
    """The world's admin service; any other ``World`` gets one on its own fakes."""
    found = getattr(world, "admin", None)
    if isinstance(found, AdminService):
        return found
    return AdminService(
        uow_factory=world.uow, clock=world.clock, ids=world.ids, settings=world.settings
    )


def _nudges(world: World) -> NudgeService:
    """The world's nudge service (W12a); any other ``World`` gets one on its own fakes."""
    found = getattr(world, "nudges", None)
    if isinstance(found, NudgeService):
        return found
    return NudgeService(
        uow_factory=world.uow, clock=world.clock, ids=world.ids, settings=world.settings
    )


def _chat(world: World) -> ChatService:
    """The world's chat service; any other ``World`` gets one on its own fakes (W12a)."""
    found = getattr(world, "chat", None)
    if isinstance(found, ChatService):
        return found
    return ChatService(
        uow_factory=world.uow, clock=world.clock, ids=world.ids, settings=world.settings
    )


def _snaps(world: World) -> SnapService | None:
    """The world's snap service (W14a); ``None`` for any other world (503 on /v1/media)."""
    found = getattr(world, "snaps", None)
    return found if isinstance(found, SnapService) else None


def container_for(world: World, *, google: bool = True) -> Container:
    configured = {"apple", "google"} if google else {"apple"}
    return Container(
        identity=world.service,
        access_tokens=world.access,
        provider_configured=lambda provider: provider in configured,
        pacts=_pacts(world),
        planning=_planning(world),
        checkin=_checkin(world),
        stats=_stats(world),
        reports=_reports(world),
        admin=_admin(world),
        nudges=_nudges(world),
        chat=_chat(world),
        # W10: an ``ErasureWorld`` carries them; any other world answers 503 on their routes.
        erasure=getattr(world, "erasure", None),
        exports=getattr(world, "exports", None),
        # W12b: a world with a ``metrics`` service answers the admin metrics; any other 503.
        metrics=getattr(world, "metrics", None),
        # W14e: a ``LiveWorld`` carries the live hub (``live_hub``); any other world closes
        # /v1/live with 1013.
        live=getattr(world, "live_hub", None),
        # W14a: a ``SnapWorld`` carries the snap service; any other world answers 503 on /v1/media.
        snaps=_snaps(world),
    )


def app_for(world: World, *, google: bool = True) -> FastAPI:
    container = container_for(world, google=google)
    return create_app(lambda: container)


@pytest.fixture
def world() -> World:
    return World()


@pytest.fixture
def client(world: World) -> Iterator[TestClient]:
    with TestClient(app_for(world)) as test_client:
        yield test_client


def sign_up(client: TestClient, world: World, subject: str = "sub-synthetic-a") -> dict[str, Any]:
    """Sign a synthetic user up with Apple; return the token-pair body."""
    credential = world.provider_credential("apple", subject)
    response = client.post(
        "/v1/auth/apple",
        json={"id_token": credential, "nonce": "n", "age_confirmed_16_plus": True},
    )
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


def bearer(pair: dict[str, Any]) -> dict[str, str]:
    return {"Authorization": f"Bearer {pair['access_token']}"}
