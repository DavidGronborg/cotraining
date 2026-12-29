"""The HTTP surface: FastAPI app and routers (ARCHITECTURE 2.2).

``GET /health`` is unversioned and reads no database and no storage. Product routes live under
``/v1``: ``/v1/auth/*`` (public, sign-in), ``/v1/me`` and ``/v1/pacts`` (bearer token), and
``/v1/invites`` (the preview is public, the code is its credential; accepting needs a token),
``/v1/pacts/{pact_id}/weeks/*`` and ``/v1/sessions/{session_id}`` (planning, W6; bearer token),
``/v1/sessions/{session_id}/start|end|approve|dispute`` (the manual check-in, W7; bearer token),
``/v1/pacts/{pact_id}/stats``, ``.../weeks/{week_start}/recap`` and ``.../forfeits`` (the game
projections and the forfeit ledger, W7; bearer token and membership).
``/v1/reports`` (a member's report, W10; bearer token), ``/v1/pacts/{pact_id}/block`` (W10) and
``/v1/admin/*`` (the admin queue, W10: 404 without the admin claim; ``/v1/auth/admin/sign-in``
issues it).
``/spike/s2/ws`` is the S-2 spike's synthetic WebSocket echo, refused unless
``COTRAINING_SPIKE_S2=on`` and never in the schema (W8, docs/spikes/S-2.md).
``create_app`` takes the container provider, so tests wire fakes; the module-level ``app``
builds the production graph lazily (``cotraining.composition.LazyContainer``), so importing it
needs no configuration.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

from cotraining.composition import Container, LazyContainer
from cotraining.http import (
    admin,
    auth,
    checkin,
    invites,
    me,
    pacts,
    planning,
    reports,
    spike_s2,
    stats,
)

TITLE = "CoTraining API"
VERSION = "0.0.0"


class HealthResponse(BaseModel):
    """The liveness answer."""

    status: Literal["ok"]


def get_health() -> HealthResponse:
    """Liveness: the process is up and serving."""
    return HealthResponse(status="ok")


def create_app(container_provider: Callable[[], Container]) -> FastAPI:
    """The app with every route; ``container_provider`` is called per request that needs it."""
    application = FastAPI(title=TITLE, version=VERSION)
    application.state.container_provider = container_provider
    application.add_api_route(
        "/health",
        get_health,
        methods=["GET"],
        response_model=HealthResponse,
        operation_id="getHealth",
        tags=["health"],
    )
    application.include_router(auth.router)
    application.include_router(me.router)
    application.include_router(pacts.router)
    application.include_router(invites.router)
    application.include_router(planning.router)
    application.include_router(checkin.router)
    application.include_router(stats.router)
    application.include_router(reports.router)
    application.include_router(admin.router)
    application.include_router(spike_s2.router)
    return application


app = create_app(LazyContainer())
