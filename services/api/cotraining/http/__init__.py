"""The HTTP surface: FastAPI app and routers (ARCHITECTURE 2.2).

``GET /health`` is unversioned and reads no database and no storage. Product routes live under
``/v1``: ``/v1/auth/*`` (public, sign-in), ``/v1/me`` and ``/v1/pacts`` (bearer token), and
``/v1/invites`` (the preview is public, the code is its credential; accepting needs a token),
``/v1/pacts/{pact_id}/weeks/*`` and ``/v1/sessions/{session_id}`` (planning, W6; bearer token),
``/v1/sessions/{session_id}/start|end|approve|dispute`` (the manual check-in, W7; bearer token),
``/v1/pacts/{pact_id}/stats``, ``.../weeks/{week_start}/recap`` and ``.../forfeits`` (the game
projections and the forfeit ledger, W7; bearer token and membership),
``/v1/pacts/{pact_id}/nudges`` and ``/v1/sessions/{session_id}/call-out`` (nudges and call-outs,
W12a; bearer token and membership).
``/v1/reports`` (a member's report, W10; bearer token), ``/v1/pacts/{pact_id}/block`` (W10) and
``/v1/admin/*`` (the admin queue, W10: 404 without the admin claim; ``/v1/auth/admin/sign-in``
issues it), and ``/v1/admin/metrics`` (the AC-10.2 beta metrics, W12b; counts and rates only).
Every HTTP request passes ``cotraining.http.crash.CrashReportMiddleware``, which reports an
unhandled exception's closed ``CrashEvent`` to the ``CrashReporter`` port and re-raises it; the
port is the no-op until David decides Q-P8 (W12b).
``/v1/pacts/{pact_id}/timeline`` and ``.../timeline/messages``, and
``/v1/timeline/{item_id}/reactions`` (the pair chat, text and reactions over HTTP, W12a; bearer
token and membership).
``/v1/media/upload-url``, ``/v1/media/{snap_id}/complete`` and ``/v1/media/{snap_id}/url`` (the
media pipeline's upload intent, completion and members' signed read, W14a; bearer token and, for
a snap, membership; 503 without a storage account).
``/spike/s2/ws`` is the S-2 spike's synthetic WebSocket echo, refused unless
``COTRAINING_SPIKE_S2=on`` and never in the schema (W8, docs/spikes/S-2.md).
``/v1/live`` is the live channel's WebSocket (W14e, wp4-live-channel; ``cotraining.http.live``):
first-frame auth, membership per subscription, ids and states only; outside the schema too, so the
app's ``description`` (``LIVE_NOTE``) names it in the generated contract.
``create_app`` takes the container provider, so tests wire fakes; the module-level ``app``
(``production_app``) builds the production graph lazily
(``cotraining.composition.LazyContainer``), so importing it needs no configuration.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

from cotraining.adapters.crash import NoopCrashReporter
from cotraining.app.ports import CrashReporter
from cotraining.composition import Container, LazyContainer
from cotraining.composition import crash_reporter as production_crash_reporter
from cotraining.http import (
    admin,
    auth,
    chat,
    checkin,
    invites,
    live,
    me,
    nudges,
    pacts,
    planning,
    reports,
    snaps,
    spike_s2,
    stats,
)
from cotraining.http.crash import CrashReportMiddleware

TITLE = "CoTraining API"
VERSION = "0.0.0"
LIVE_NOTE = (
    "The live channel is a WebSocket at `/v1/live`, outside this schema (W14e, wp4-live-channel; "
    'documented in services/api/AGENTS.md, "Live channel"). The first frame authenticates with '
    "the access token, never the URL; each subscribe is checked like the pact and session routes; "
    "frames carry ids and states only. It is a hint channel: after any reconnect, read the state "
    "with `GET /v1/sessions/{session_id}`, `GET /v1/pacts/{pact_id}/weeks/current` and "
    "`GET /v1/pacts/{pact_id}/timeline`."
)


class HealthResponse(BaseModel):
    """The liveness answer."""

    status: Literal["ok"]


def get_health() -> HealthResponse:
    """Liveness: the process is up and serving."""
    return HealthResponse(status="ok")


def _utc_now() -> datetime:
    """The crash event's instant: the wall clock in UTC (the HTTP layer, never the domain)."""
    return datetime.now(UTC)


def create_app(
    container_provider: Callable[[], Container], crash_reporter: CrashReporter | None = None
) -> FastAPI:
    """The app with every route; ``container_provider`` is called per request that needs it.

    ``crash_reporter`` receives one closed event per unhandled exception (the no-op by default).
    """
    application = FastAPI(title=TITLE, version=VERSION, description=LIVE_NOTE)
    application.add_middleware(
        CrashReportMiddleware,
        reporter=crash_reporter or NoopCrashReporter(),
        release=VERSION,
        now=_utc_now,
    )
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
    application.include_router(nudges.router)
    application.include_router(stats.router)
    application.include_router(reports.router)
    application.include_router(admin.router)
    application.include_router(chat.router)
    application.include_router(snaps.router)
    application.include_router(spike_s2.router)
    application.include_router(live.router)
    return application


def production_app() -> FastAPI:
    """The production app: the lazy graph and composition's crash reporter (the module ``app``)."""
    return create_app(LazyContainer(), production_crash_reporter())


app = production_app()
