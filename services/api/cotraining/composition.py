"""The production object graph (ARCHITECTURE 2.2): built lazily, once, on the first request that
needs it.

Importing this module (or ``cotraining.http``) reads no environment variable and opens no socket,
so ``GET /health``, the OpenAPI dump and the compose smoke run with no configuration. A missing
``COTRAINING_DATABASE_URL`` or ``COTRAINING_JWT_SIGNING_KEY`` makes every route that needs the
graph answer 503 (W3 decision 10). It wires the system clock and ``secrets``-based ids and never a
seeded random source (T7).
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime

from cotraining.adapters.auth import config
from cotraining.adapters.auth.config import AuthNotConfigured
from cotraining.adapters.auth.dev_signin import DevSignInPolicy
from cotraining.adapters.auth.email_logging import LoggingEmailSender
from cotraining.adapters.auth.ids import Uuid7Ids
from cotraining.adapters.auth.jwt_tokens import AccessTokenService
from cotraining.adapters.auth.providers import APPLE, GOOGLE, JwksProviderVerifier, https_jwks
from cotraining.adapters.db.config import database_configured
from cotraining.adapters.db.engine import create_engine_from_env
from cotraining.adapters.db.outbox import SqlOutboxDrainUnit
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.app.checkin.commands import CheckInService, PlanningLiveSessions
from cotraining.app.checkin.tick import CheckInTick
from cotraining.app.identity.commands import IdentityService
from cotraining.app.outbox import OutboxDrainer
from cotraining.app.pact.commands import PactService
from cotraining.app.planning.commands import PlanningService
from cotraining.app.planning.tick import PlanningTick
from cotraining.app.ports import PushSender
from cotraining.app.stats.service import StatsService
from cotraining.app.trust.commands import AdminService, ReportService
from cotraining.settings import DEFAULTS, Settings


class ServiceUnavailable(RuntimeError):
    """The graph cannot be built: configuration is missing. Carries no configuration value."""


class SystemClock:
    """The wall clock, in UTC. Only composition wires it."""

    def now(self) -> datetime:
        return datetime.now(UTC)


@dataclass(frozen=True, slots=True)
class Container:
    """What the HTTP layer needs."""

    identity: IdentityService
    access_tokens: AccessTokenService
    provider_configured: Callable[[str], bool]
    pacts: PactService
    planning: PlanningService
    checkin: CheckInService
    stats: StatsService
    reports: ReportService
    admin: AdminService


def build_container(settings: Settings = DEFAULTS) -> Container:
    """The production graph from the environment; ``ServiceUnavailable`` when unconfigured."""
    try:
        # The key first: while it is unset, no engine is created (review F-m9).
        keys = config.jwt_signing_keys(settings)
        engine = create_engine_from_env()
    except (RuntimeError, AuthNotConfigured) as err:
        raise ServiceUnavailable(type(err).__name__) from None
    clock = SystemClock()
    access = AccessTokenService(keys, config.jwt_issuer(), settings, clock)
    jwks = https_jwks()
    verifier = JwksProviderVerifier(
        jwks,
        {APPLE: config.apple_audiences(), GOOGLE: config.google_audiences()},
        clock,
        refresh_jwks=jwks.refresh,
    )
    ids = Uuid7Ids(clock)
    identity = IdentityService(
        uow_factory=lambda: SqlUnitOfWork(engine, settings),
        clock=clock,
        ids=ids,
        settings=settings,
        access_tokens=access,
        verifier=verifier,
        email_sender=LoggingEmailSender(),
        link_base_url=config.magic_link_base_url(),
        dev_gate=DevSignInPolicy(config.dev_signin(), config.environment(), settings),
        # The admin claim (ARCHITECTURE 6, W10): unset allow-list means admin sign-in is 404.
        admin_tokens=access,
        admin_subjects=config.admin_subjects(),
    )
    # A pact is live while one of its sessions is live: the manual check-in (W7) starts them
    # (AC-2.4; this replaces W4's NoLiveSession, decision 9).
    pacts = PactService(
        uow_factory=lambda: SqlUnitOfWork(engine, settings),
        clock=clock,
        ids=ids,
        settings=settings,
        live_sessions=PlanningLiveSessions(lambda: SqlUnitOfWork(engine, settings)),
    )
    planning = PlanningService(
        uow_factory=lambda: SqlUnitOfWork(engine, settings), clock=clock, ids=ids, settings=settings
    )
    checkin = CheckInService(
        uow_factory=lambda: SqlUnitOfWork(engine, settings),
        clock=clock,
        ids=ids,
        settings=settings,
        planning=planning,
    )
    return Container(
        identity=identity,
        access_tokens=access,
        provider_configured=verifier.configured,
        pacts=pacts,
        planning=planning,
        checkin=checkin,
        stats=StatsService(
            uow_factory=lambda: SqlUnitOfWork(engine, settings), clock=clock, settings=settings
        ),
        reports=ReportService(
            uow_factory=lambda: SqlUnitOfWork(engine, settings),
            clock=clock,
            ids=ids,
            settings=settings,
        ),
        admin=AdminService(
            uow_factory=lambda: SqlUnitOfWork(engine, settings),
            clock=clock,
            ids=ids,
            settings=settings,
        ),
    )


def build_outbox_drainer(
    sender: PushSender | None, settings: Settings = DEFAULTS
) -> OutboxDrainer | None:
    """The tick job's outbox drainer, or ``None`` when there is no ``PushSender`` to send with.

    No production ``PushSender`` exists until the WP4 gate (D6, W5 decision 7), so production
    passes ``None``: then no environment variable is read and no engine is created, and the tick
    job stays an idle heartbeat. With a sender it connects with ``COTRAINING_DATABASE_URL``, whose
    login for the tick is ``ct_jobs``. Never a seeded random source (T7).
    """
    if sender is None:
        return None
    engine = create_engine_from_env()
    return OutboxDrainer(
        unit_factory=lambda: SqlOutboxDrainUnit(engine),
        sender=sender,
        clock=SystemClock(),
        settings=settings,
    )


def build_planning_tick(settings: Settings = DEFAULTS) -> PlanningTick | None:
    """The tick job's planning steps (auto-plan, then plan-lock), or ``None`` without a database.

    Without ``COTRAINING_DATABASE_URL`` nothing else is read and no engine is created, so the
    compose tick and today's hosted tick (which has no database login, W4 hosting decision 5)
    stay the idle heartbeat. With it the steps connect with that URL, whose login for the tick is
    ``ct_jobs`` (W6). Never a seeded random source (T7).
    """
    if not database_configured():
        return None
    engine = create_engine_from_env()
    clock = SystemClock()
    return PlanningTick(
        uow_factory=lambda: SqlUnitOfWork(engine, settings),
        clock=clock,
        ids=Uuid7Ids(clock),
        settings=settings,
    )


def build_checkin_tick(settings: Settings = DEFAULTS) -> CheckInTick | None:
    """The tick job's check-in steps (auto-end, expire-dispute, mark-missed, auto-approve, week
    close), or ``None`` without a database, as ``build_planning_tick`` (W7). With
    ``COTRAINING_DATABASE_URL`` the steps connect as the tick's login, ``ct_jobs``. Never a
    seeded random source (T7).
    """
    if not database_configured():
        return None
    engine = create_engine_from_env()
    clock = SystemClock()
    return CheckInTick(
        uow_factory=lambda: SqlUnitOfWork(engine, settings),
        clock=clock,
        ids=Uuid7Ids(clock),
        settings=settings,
    )


class LazyContainer:
    """Builds the production graph on first use and keeps it; retries while unconfigured."""

    def __init__(self, build: Callable[[], Container] = build_container) -> None:
        self._build = build
        self._container: Container | None = None
        # The dependency runs in FastAPI's threadpool: two first requests must not both build
        # (and leak an engine). Double-checked, so a built graph is read without the lock
        # (review F-m18). A failed build leaves the slot empty, so the next request retries.
        self._lock = threading.Lock()

    def __call__(self) -> Container:
        container = self._container
        if container is None:
            with self._lock:
                container = self._container
                if container is None:
                    container = self._build()
                    self._container = container
        return container
