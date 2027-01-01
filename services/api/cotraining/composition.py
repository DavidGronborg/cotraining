"""The production object graph (ARCHITECTURE 2.2): built lazily, once, on the first request that
needs it.

Importing this module (or ``cotraining.http``) reads no environment variable and opens no socket,
so ``GET /health``, the OpenAPI dump and the compose smoke run with no configuration. A missing
``COTRAINING_DATABASE_URL`` or ``COTRAINING_JWT_SIGNING_KEY`` makes every route that needs the
graph answer 503 (W3 decision 10). It wires the system clock and ``secrets``-based ids and never a
seeded random source (T7).

Storage (W14a, wp4-media-pipeline): with ``CT_STORAGE_ACCOUNT`` set, one ``AzureBlobStore`` (a
user-delegation-key signer over the managed identity), ``AzureBlobEraser`` and
``AzureQueueWakeup`` are built when the graph is; building them opens no connection (the first
blob call does). Without it the media routes answer 503, erasure wires ``NoBlobsYet`` and the
retention tick has no media step.
"""

from __future__ import annotations

import os
import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncEngine

from cotraining.adapters.analytics.config import build_analytics
from cotraining.adapters.auth import config
from cotraining.adapters.auth.config import AuthNotConfigured
from cotraining.adapters.auth.dev_signin import DevSignInPolicy
from cotraining.adapters.auth.email_acs import (
    AcsEmailSender,
    parse_connection_string,
    urllib_transport,
)
from cotraining.adapters.auth.email_logging import LoggingEmailSender
from cotraining.adapters.auth.ids import Uuid7Ids
from cotraining.adapters.auth.jwt_tokens import AccessTokenService
from cotraining.adapters.auth.providers import APPLE, GOOGLE, JwksProviderVerifier, https_jwks
from cotraining.adapters.azure import config as azure_config
from cotraining.adapters.azure.blobs import AzureBlobEraser, AzureBlobStore, blob_service
from cotraining.adapters.azure.config import CLIENT_ID_ENV, STORAGE_ACCOUNT_ENV
from cotraining.adapters.azure.queue import AzureQueueWakeup
from cotraining.adapters.blobs import NoBlobsYet
from cotraining.adapters.crash import NoopCrashReporter
from cotraining.adapters.db.captures import SqlCaptureProbe
from cotraining.adapters.db.config import database_configured, erasure_database_url, export_dir
from cotraining.adapters.db.engine import create_engine, create_engine_from_env
from cotraining.adapters.db.listen import PgListener
from cotraining.adapters.db.metrics import SqlMetricsReader
from cotraining.adapters.db.moment_jobs import SqlMomentJobStore
from cotraining.adapters.db.outbox import SqlOutboxDrainUnit
from cotraining.adapters.db.retention import SqlRetentionUnit
from cotraining.adapters.db.snaps import SqlAssetRetention, SqlMediaClaims
from cotraining.adapters.db.uow import SqlUnitOfWork
from cotraining.adapters.export_files import LocalFileExportSink
from cotraining.adapters.legal_hold import SqlLegalHold
from cotraining.adapters.system_random import SystemRandom
from cotraining.app.chat.commands import ChatService
from cotraining.app.checkin.commands import CheckInService, PlanningLiveSessions
from cotraining.app.checkin.tick import CheckInTick
from cotraining.app.erasure.commands import ErasureService
from cotraining.app.erasure.tick import ErasureTick
from cotraining.app.export.service import ExportService
from cotraining.app.identity.commands import IdentityService
from cotraining.app.live.access import LiveAccess
from cotraining.app.live.hub import LiveHub
from cotraining.app.metrics import MetricsService
from cotraining.app.moment.service import (
    MomentPass,
    MomentService,
    NeverAcks,
    NoWarmProcessing,
)
from cotraining.app.moment.wake import MomentWakeStep
from cotraining.app.notify.service import NudgeService
from cotraining.app.notify.tick import NotifyTick
from cotraining.app.outbox import OutboxDrainer
from cotraining.app.pact.commands import PactService
from cotraining.app.planning.commands import PlanningService
from cotraining.app.planning.tick import PlanningTick
from cotraining.app.ports import (
    AssetRetention,
    BlobEraser,
    Clock,
    CrashReporter,
    EmailSender,
    ExportSink,
    LegalHold,
    MediaWakeup,
    PushSender,
    WarmProcessor,
)
from cotraining.app.retention.tick import RetentionTick
from cotraining.app.snaps.commands import SnapService
from cotraining.app.snaps.processor import MediaProcessor
from cotraining.app.snaps.warm import WarmMedia
from cotraining.app.stats.service import StatsService
from cotraining.app.trust.commands import AdminService, ReportService
from cotraining.settings import DEFAULTS, Settings

if TYPE_CHECKING:
    from cotraining.adapters.azure.queue import AzureQueueWake
    from cotraining.adapters.push.expo import ExpoPushSender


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
    nudges: NudgeService  # W12a (wp7-triggers-nudges): nudges and call-outs, outbox only
    chat: ChatService  # the pair chat (W12a, wp4b-pair-chat-api)
    # W10 (wp9-erasure-export-retention): None answers 503 on their routes.
    erasure: ErasureService | None = None
    exports: ExportService | None = None
    # W12b (wp10-admin-metrics-crash): None answers 503 on GET /v1/admin/metrics.
    metrics: MetricsService | None = None
    # W14e (wp4-live-channel): the live channel's hub; None closes /v1/live with 1013.
    live: LiveHub | None = None
    # W14a (wp4-media-pipeline): None (no storage account) answers 503 on /v1/media.
    snaps: SnapService | None = None


@dataclass(frozen=True, slots=True)
class Storage:
    """The Azure adapters of one configured storage account (W14a)."""

    blobs: AzureBlobStore
    eraser: AzureBlobEraser
    wakeup: AzureQueueWakeup


def storage(
    clock: SystemClock, settings: Settings = DEFAULTS, environ: Mapping[str, str] | None = None
) -> Storage | None:
    """The storage adapters from ``CT_STORAGE_ACCOUNT``, or ``None`` when it is unset (W14a).

    ``environ`` is the process environment unless a builder passes its own (the moment job's,
    integration round 3). The managed identity's credential and the clients are built here but
    connect on first use; no account key, connection string or SAS is read (the account has
    shared keys off)."""
    account = azure_config.storage_account(environ)
    if account is None:
        return None
    credential = azure_config.credential(environ)
    blobs = AzureBlobStore(blob_service(account, credential), account, clock, settings)
    return Storage(
        blobs=blobs,
        eraser=AzureBlobEraser(blobs),
        wakeup=AzureQueueWakeup(account, credential, settings),
    )


def legal_hold(engine: AsyncEngine) -> LegalHold:
    """The legal-hold port erasure and retention ask (W10 decision 5), over ``engine``.

    ``SqlLegalHold`` reads revision 0009's ``legal_holds`` (round 4): the erasure tick passes its
    ``ct_erasure`` engine and the retention tick its ``ct_jobs`` engine, the two logins revision
    0010 grants the three columns the check reads. ``tests/test_legal_hold_seam.py`` fails if this
    returns anything else while a migration has the hold.
    """
    return SqlLegalHold(engine)


def export_sink() -> ExportSink | None:
    """The export sink: a local directory from ``COTRAINING_EXPORT_DIR``, or ``None`` (W10).

    The blob sink is the WP4 follow-up (D6); without a directory the export routes answer 503.
    """
    root = export_dir()
    return None if root is None else LocalFileExportSink(Path(root))


def crash_reporter() -> CrashReporter:
    """The API's crash reporter: the no-op until David decides Q-P8 (W12b decisions 8 and 9).

    No provider, no DSN and no network: a provider adapter is a follow-up, off by default, with
    its DSN from the environment (Key Vault in the hosted environment), never from the repository.
    """
    return NoopCrashReporter()


def email_sender(clock: Clock, settings: Settings) -> EmailSender:
    """The magic-link sender from ``COTRAINING_EMAIL_SENDER`` (W14d): the logging sender unless
    it is exactly ``acs``. A misconfigured ``acs`` raises ``AuthNotConfigured`` (W14d decision 7),
    so the graph answers 503 instead of silently sending nothing. Builds without any I/O."""
    cfg = config.email_sender_config()
    if cfg.kind == "log" or cfg.connection is None or cfg.sender_address is None:
        return LoggingEmailSender()
    try:
        connection = parse_connection_string(cfg.connection)
    except ValueError as err:
        raise AuthNotConfigured(f"{config.ACS_EMAIL_CONNECTION_ENV}: {err}") from None
    return AcsEmailSender(connection, cfg.sender_address, clock, settings, urllib_transport)


def build_container(settings: Settings = DEFAULTS) -> Container:
    """The production graph from the environment; ``ServiceUnavailable`` when unconfigured."""
    clock = SystemClock()
    try:
        # The key first: while it is unset, no engine is created (review F-m9).
        keys = config.jwt_signing_keys(settings)
        sender = email_sender(clock, settings)
        engine = create_engine_from_env()
    except (RuntimeError, AuthNotConfigured) as err:
        raise ServiceUnavailable(type(err).__name__) from None
    access = AccessTokenService(keys, config.jwt_issuer(), settings, clock)
    jwks = https_jwks()
    verifier = JwksProviderVerifier(
        jwks,
        {APPLE: config.apple_audiences(), GOOGLE: config.google_audiences()},
        clock,
        refresh_jwks=jwks.refresh,
    )
    ids = Uuid7Ids(clock)
    media = storage(clock, settings)
    identity = IdentityService(
        uow_factory=lambda: SqlUnitOfWork(engine, settings),
        clock=clock,
        ids=ids,
        settings=settings,
        access_tokens=access,
        verifier=verifier,
        email_sender=sender,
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
    # Start draws the snap moments (W12a, AC-4.6) from the CSPRNG, never a seeded source (T7).
    checkin = CheckInService(
        uow_factory=lambda: SqlUnitOfWork(engine, settings),
        clock=clock,
        ids=ids,
        settings=settings,
        planning=planning,
        # No transport before the consent decision (cotraining-D10): the no-op, and consent denies.
        analytics=build_analytics(clock, settings),
        random=SystemRandom(),
    )
    # DELETE /v1/me: the request phase as ct_api; the user's blobs in both containers go at once
    # (W14a), or nothing without a storage account.
    eraser: BlobEraser = NoBlobsYet() if media is None else media.eraser
    erasure = ErasureService(
        uow_factory=lambda: SqlUnitOfWork(engine, settings),
        clock=clock,
        ids=ids,
        settings=settings,
        pacts=pacts,
        blobs=eraser,
    )
    snaps = (
        None
        if media is None
        else SnapService(
            uow_factory=lambda: SqlUnitOfWork(engine, settings),
            clock=clock,
            ids=ids,
            settings=settings,
            blobs=media.blobs,
            wakeup=media.wakeup,
        )
    )
    exports = ExportService(
        uow_factory=lambda: SqlUnitOfWork(engine, settings),
        clock=clock,
        ids=ids,
        settings=settings,
        sink=export_sink(),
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
        nudges=NudgeService(
            uow_factory=lambda: SqlUnitOfWork(engine, settings),
            clock=clock,
            ids=ids,
            settings=settings,
        ),
        erasure=erasure,
        exports=exports,
        # The beta metrics (W12b, AC-10.2): aggregates over the projections as ct_api.
        metrics=MetricsService(reader=SqlMetricsReader(engine), clock=clock, settings=settings),
        chat=ChatService(
            uow_factory=lambda: SqlUnitOfWork(engine, settings),
            clock=clock,
            ids=ids,
            settings=settings,
        ),
        # The live channel (W14e, cotraining-D12): one LISTEN connection per replica, opened on
        # the first socket and closed on the last.
        live=LiveHub(
            source=PgListener(engine, settings),
            access=LiveAccess(
                uow_factory=lambda: SqlUnitOfWork(engine, settings),
                planning=planning,
                identity=identity,
            ),
            settings=settings,
            clock=clock,
        ),
        snaps=snaps,
    )


def build_outbox_drainer(
    sender: PushSender | None, settings: Settings = DEFAULTS
) -> OutboxDrainer | None:
    """The tick job's outbox drainer, or ``None`` when there is no ``PushSender`` to send with.

    The tick passes ``build_push_sender()``, which is ``None`` unless ``COTRAINING_PUSH_SENDER`` is
    ``expo`` (W14c; cotraining-D12 amends D6). With ``None`` no environment variable is read and
    no engine is created, so the drain stays off. With a sender it connects with
    ``COTRAINING_DATABASE_URL``, whose login for the tick is ``ct_jobs``. Never a seeded random
    source (T7).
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


def build_push_sender(
    settings: Settings = DEFAULTS, environ: Mapping[str, str] | None = None
) -> ExpoPushSender | None:
    """The tick's Expo ``PushSender`` (W14c), or ``None`` while the switch is off.

    Off unless ``COTRAINING_PUSH_SENDER`` is ``expo``: then only that variable is read, no HTTP
    client is imported and no socket is opened, so compose and an unswitched hosted tick stay
    idle. On, the sender posts over ``UrllibTransport`` with the optional
    ``COTRAINING_EXPO_ACCESS_TOKEN`` (a Key Vault ``secretRef`` hosted), which is never logged. It
    serves as the receipt check too.
    """
    from cotraining.adapters.push.config import access_token_from, push_sender_enabled

    env: Mapping[str, str] = os.environ if environ is None else environ
    if not push_sender_enabled(env):
        return None
    from cotraining.adapters.push.expo import ExpoPushSender
    from cotraining.adapters.push.transport import UrllibTransport

    return ExpoPushSender(
        transport=UrllibTransport(),
        clock=SystemClock(),
        settings=settings,
        access_token=access_token_from(env),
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


def build_pact_tick(settings: Settings = DEFAULTS) -> PactService | None:
    """The tick job's completion step (W12a): a ``PactService`` whose ``complete_ended`` the tick
    runs after week close, or ``None`` without a database, as ``build_checkin_tick``. With
    ``COTRAINING_DATABASE_URL`` it connects as the tick's login, ``ct_jobs``, which needs revision
    0012's grants on ``pacts`` and ``pact_members``. Never a seeded random source (T7).
    """
    if not database_configured():
        return None
    engine = create_engine_from_env()
    clock = SystemClock()
    return PactService(
        uow_factory=lambda: SqlUnitOfWork(engine, settings),
        clock=clock,
        ids=Uuid7Ids(clock),
        settings=settings,
        live_sessions=PlanningLiveSessions(lambda: SqlUnitOfWork(engine, settings)),
    )


def build_notify_tick(settings: Settings = DEFAULTS) -> NotifyTick | None:
    """The tick job's reminder step (the scheduled triggers, W12a), or ``None`` without a
    database, as ``build_checkin_tick``. With ``COTRAINING_DATABASE_URL`` it connects as the
    tick's login, ``ct_jobs``, and writes the outbox only: nothing is sent (D6). Never a seeded
    random source (T7).
    """
    if not database_configured():
        return None
    engine = create_engine_from_env()
    clock = SystemClock()
    return NotifyTick(
        uow_factory=lambda: SqlUnitOfWork(engine, settings),
        clock=clock,
        ids=Uuid7Ids(clock),
        settings=settings,
    )


def build_erasure_tick(settings: Settings = DEFAULTS) -> ErasureTick | None:
    """The tick's erasure step (W10, ADR-05), or ``None`` without an erasure login.

    It connects with ``COTRAINING_DATABASE_URL_ERASURE``, whose login is ``ct_erasure``: the one
    credential that may anonymise events, kept out of the API. Without it nothing else is read
    and no engine is created; hosted, no erasure login is wired yet (W10 decision 7, a named infra
    follow-up), so the step is off there. Never a seeded random source (T7).
    """
    url = erasure_database_url()
    if url is None:
        return None
    engine = create_engine(url)
    clock = SystemClock()
    return ErasureTick(
        uow_factory=lambda: SqlUnitOfWork(engine, settings),
        clock=clock,
        ids=Uuid7Ids(clock),
        settings=settings,
        legal_hold=legal_hold(engine),
        exports=export_sink(),
    )


def build_retention_tick(settings: Settings = DEFAULTS) -> RetentionTick | None:
    """The tick's retention steps (W10, AC-9.3), or ``None`` without a database.

    As ``build_planning_tick``: with ``COTRAINING_DATABASE_URL`` the steps connect as the tick's
    login, ``ct_jobs``. Media expiry (``SqlAssetRetention``, W14a) runs when a storage account is
    configured too, since it deletes the renditions; without one none is wired.
    """
    if not database_configured():
        return None
    engine = create_engine_from_env()
    clock = SystemClock()
    media = storage(clock, settings)
    assets: AssetRetention | None = (
        None if media is None else SqlAssetRetention(engine, media.blobs, settings)
    )
    return RetentionTick(
        unit_factory=lambda: SqlRetentionUnit(engine),
        clock=clock,
        settings=settings,
        legal_hold=legal_hold(engine),
        exports=export_sink(),
        assets=assets,
    )


@dataclass(frozen=True, slots=True)
class MediaJob:
    """What one media job execution needs (W14a): the wake-up to drain and the processor."""

    wakeup: MediaWakeup
    processor: MediaProcessor


def build_media_job(settings: Settings = DEFAULTS) -> MediaJob | None:
    """The media job's step (W14a), or ``None`` without a database or a storage account.

    With ``COTRAINING_DATABASE_URL`` (hosted: ``database-url-jobs``, the ``ct_jobs`` login) and
    ``CT_STORAGE_ACCOUNT`` it claims and processes uploaded snaps; with either missing the job
    stays the idle heartbeat. Nothing connects at build time."""
    if not database_configured():
        return None
    clock = SystemClock()
    media = storage(clock, settings)
    if media is None:
        return None
    engine = create_engine_from_env()
    processor = MediaProcessor(
        claims=SqlMediaClaims(engine), blobs=media.blobs, clock=clock, settings=settings
    )
    return MediaJob(wakeup=media.wakeup, processor=processor)


# The moment job's doorbell (W15b): the storage account and the shared identity, from sharedEnv
# (infra/main.bicep), and the identity endpoint Container Apps injects. Names, not secrets; the
# identity header is a per-replica value that is never logged. The first two are imported from
# ``cotraining.adapters.azure.config``, their one definition (integration round 3, RT4).
IDENTITY_ENDPOINT_ENV = "IDENTITY_ENDPOINT"
IDENTITY_HEADER_ENV = "IDENTITY_HEADER"
WAKE_ENV = (STORAGE_ACCOUNT_ENV, CLIENT_ID_ENV, IDENTITY_ENDPOINT_ENV, IDENTITY_HEADER_ENV)


def build_moment_pass(
    settings: Settings = DEFAULTS, environ: Mapping[str, str] | None = None
) -> MomentPass | None:
    """One execution of the moment job (W15b, wp4-moment-job), or ``None`` without a database.

    Without ``COTRAINING_DATABASE_URL`` nothing else is read and no engine is created, so the
    compose moment service stays the idle heartbeat. With it the job reads and writes as its
    login, ``ct_jobs`` (``database-url-jobs``, shared with the tick). It drains the outbox with
    the tick's ``build_outbox_drainer(build_push_sender())``, which is ``None`` while
    ``COTRAINING_PUSH_SENDER`` is off: the snap-now row is enqueued and nothing is sent. The ack
    port is the placeholder ``NeverAcks`` until the live channel publishes ``moment.ack`` (W15b
    decision 6). Since integration round 3 of the media pipeline (DECISIONS W14a item 22) the
    capture probe is ``SqlCaptureProbe``, a read of ``snaps`` by the time rule of
    ``domain.snaps.capture_span``, and with a storage account (``CT_STORAGE_ACCOUNT``) the warm
    port is ``WarmMedia`` over the media job's ``MediaProcessor``, single flight, never
    raising, off each moment's await path and settled by the pass's deadline, re-waking the media
    job through ``media-jobs`` for what a run leaves behind; without one it is
    ``NoWarmProcessing`` and the media job alone processes. Never a seeded random source (T7).
    With every queue variable (``WAKE_ENV``) the pass also gets the doorbell, for its relay ring
    at its end (W15f); without them it relays nothing. No socket is opened here.
    """
    if not database_configured():
        return None
    engine = create_engine_from_env()
    clock = SystemClock()
    wake = _queue_wake(settings, environ, clock)
    media = storage(clock, settings, environ)
    warm: WarmProcessor = (
        NoWarmProcessing()
        if media is None
        else WarmMedia(
            MediaProcessor(
                claims=SqlMediaClaims(engine), blobs=media.blobs, clock=clock, settings=settings
            ),
            wakeup=media.wakeup,
            clock=clock,
            settings=settings,
        )
    )
    service = MomentService(
        uow_factory=lambda: SqlUnitOfWork(engine, settings),
        drainer=build_outbox_drainer(build_push_sender(settings, environ), settings),
        clock=clock,
        ids=Uuid7Ids(clock),
        settings=settings,
        acks=NeverAcks(clock, settings),
        probe=SqlCaptureProbe(engine, settings),
        warm=warm,
    )
    return MomentPass(
        store=SqlMomentJobStore(engine), service=service, clock=clock, settings=settings, wake=wake
    )


def _queue_wake(
    settings: Settings, environ: Mapping[str, str] | None, clock: SystemClock
) -> AzureQueueWake | None:
    """The ``moment-fires`` doorbell, or ``None`` unless every ``WAKE_ENV`` variable is set."""
    from cotraining.adapters.azure.queue import AzureQueueWake, UrllibQueueTransport

    env: Mapping[str, str] = os.environ if environ is None else environ
    if not all(env.get(name) for name in WAKE_ENV):
        return None
    return AzureQueueWake(
        account=env[STORAGE_ACCOUNT_ENV],
        client_id=env[CLIENT_ID_ENV],
        identity_endpoint=env[IDENTITY_ENDPOINT_ENV],
        identity_header=env[IDENTITY_HEADER_ENV],
        transport=UrllibQueueTransport(),
        clock=clock,
        settings=settings,
    )


def build_moment_wake(
    settings: Settings = DEFAULTS, environ: Mapping[str, str] | None = None
) -> MomentWakeStep | None:
    """The tick's doorbell for the moment job (W15b), or ``None`` unless the tick has a database
    and every queue variable: the storage account and client id (``sharedEnv``) and the identity
    endpoint and header Container Apps injects. Compose sets none of them, so locally the tick
    rings nothing. No socket is opened here."""
    if not database_configured():
        return None
    clock = SystemClock()
    wake = _queue_wake(settings, environ, clock)
    if wake is None:
        return None
    engine = create_engine_from_env()
    return MomentWakeStep(
        store=SqlMomentJobStore(engine), wake=wake, clock=clock, settings=settings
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
