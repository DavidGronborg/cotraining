"""The production graph: lazy, no I/O at import, 503 until configured, never seeded (T7)."""

from __future__ import annotations

import ast
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from cotraining import composition
from cotraining.adapters.analytics.noop import NoopAnalytics
from cotraining.adapters.auth.email_acs import AcsEmailSender
from cotraining.adapters.auth.email_logging import LoggingEmailSender
from cotraining.adapters.auth.providers import HttpsJwks
from cotraining.adapters.azure.blobs import AzureBlobEraser
from cotraining.adapters.azure.queue import AzureQueueWakeup
from cotraining.adapters.blobs import NoBlobsYet
from cotraining.adapters.db.captures import SqlCaptureProbe
from cotraining.adapters.db.snaps import SqlAssetRetention
from cotraining.app.analytics import AnalyticsRecorder, NoConsentYet
from cotraining.app.checkin.commands import CheckInService, PlanningLiveSessions
from cotraining.app.moment.service import MomentPass, NoCaptureYet, NoWarmProcessing
from cotraining.app.planning.commands import PlanningService
from cotraining.app.snaps.commands import SnapService
from cotraining.app.snaps.processor import MediaProcessor
from cotraining.app.snaps.warm import WarmMedia
from cotraining.app.stats.service import StatsService
from cotraining.composition import LazyContainer, ServiceUnavailable, build_container
from cotraining.settings import DEFAULTS

API_DIR = Path(__file__).resolve().parents[1]


def test_import_reads_no_environment_and_opens_no_socket() -> None:
    # A fresh interpreter, so the import really runs: every environment read and socket is trapped.
    probe = (
        "import os, socket\n"
        "reads = []\n"
        "class Env(dict):\n"
        "    def get(self, k, d=None):\n"
        "        reads.append(k); return super().get(k, d)\n"
        "    def __getitem__(self, k):\n"
        "        reads.append(k); return super().__getitem__(k)\n"
        "os.environ = Env(os.environ)\n"
        "def refuse(*a, **k): raise AssertionError('socket opened')\n"
        "socket.socket.connect = refuse\n"
        "socket.create_connection = refuse\n"
        "import cotraining.composition, cotraining.http\n"
        "print(sorted(k for k in reads if k.startswith('COTRAINING_')))\n"
    )
    result = subprocess.run(  # noqa: S603 - a fixed probe on this interpreter
        [sys.executable, "-c", probe],
        cwd=API_DIR,
        capture_output=True,
        text=True,
        check=False,
        env={k: v for k, v in os.environ.items() if not k.startswith("COTRAINING_")},
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "[]"


def test_unconfigured_graph_is_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("COTRAINING_DATABASE_URL", raising=False)
    monkeypatch.delenv("COTRAINING_JWT_SIGNING_KEY", raising=False)
    lazy = LazyContainer()
    with pytest.raises(ServiceUnavailable):
        lazy()
    monkeypatch.setenv("COTRAINING_DATABASE_URL", "postgresql+asyncpg://user-synthetic@127.0.0.1/x")
    with pytest.raises(ServiceUnavailable) as caught:
        lazy()
    assert "127.0.0.1" not in str(caught.value)


def test_no_engine_is_created_while_the_signing_key_is_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Review F-m9: the lazy container retries per request; without a key it builds nothing.
    engines: list[object] = []
    monkeypatch.setattr(composition, "create_engine_from_env", lambda: engines.append(1))
    monkeypatch.setenv("COTRAINING_DATABASE_URL", "postgresql+asyncpg://user-synthetic@127.0.0.1/x")
    monkeypatch.delenv("COTRAINING_JWT_SIGNING_KEY", raising=False)
    lazy = LazyContainer()
    for _ in range(2):
        with pytest.raises(ServiceUnavailable):
            lazy()
    assert engines == []


def test_configured_graph_builds_without_connecting(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("a socket was opened")

    monkeypatch.setenv("COTRAINING_DATABASE_URL", "postgresql+asyncpg://user-synthetic@127.0.0.1/x")
    monkeypatch.setenv(
        "COTRAINING_JWT_SIGNING_KEY", secrets.token_urlsafe(DEFAULTS.signing_key_min_bytes)
    )
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    lazy = LazyContainer()
    container = lazy()
    assert lazy() is container
    assert container.provider_configured("apple")
    assert not container.provider_configured("google")
    assert isinstance(container.planning, PlanningService)
    assert build_container() is not container


def test_composition_never_wires_a_seeded_source() -> None:
    tree = ast.parse(Path(composition.__file__).read_text(encoding="utf-8"))
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
    assert "SeededRandom" not in names
    assert not any(m == "random" or m.startswith("tests") for m in imported)


def test_concurrent_first_calls_build_the_graph_once() -> None:
    # Review F-m18: get_container runs in FastAPI's threadpool, so two first requests may race.
    calls: list[int] = []
    entered = threading.Event()
    release = threading.Event()
    sentinel = object()

    def slow_build() -> composition.Container:
        calls.append(1)
        entered.set()
        release.wait(timeout=5)
        return sentinel  # type: ignore[return-value]

    lazy = LazyContainer(build=slow_build)
    barrier = threading.Barrier(2)
    results: list[object] = []

    def first_request() -> None:
        barrier.wait(timeout=5)
        results.append(lazy())

    threads = [threading.Thread(target=first_request) for _ in range(2)]
    for thread in threads:
        thread.start()
    assert entered.wait(timeout=5)
    time.sleep(0.05)  # give the second thread time to reach the build, were it unguarded
    release.set()
    for thread in threads:
        thread.join(timeout=5)
    assert calls == [1]
    assert results == [sentinel, sentinel]


def test_a_failed_build_is_retried() -> None:
    attempts: list[int] = []
    sentinel = object()

    def build() -> composition.Container:
        attempts.append(1)
        if len(attempts) == 1:
            raise ServiceUnavailable("AuthNotConfigured")
        return sentinel  # type: ignore[return-value]

    lazy = LazyContainer(build=build)
    with pytest.raises(ServiceUnavailable):
        lazy()
    assert lazy() is sentinel
    assert lazy() is sentinel
    assert len(attempts) == 2


def test_the_verifier_refreshes_through_the_same_key_set_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Review F-m22: an unknown kid is looked up again in a refreshed set from the same fetch.
    monkeypatch.setattr(composition, "create_engine_from_env", lambda: object())
    monkeypatch.setenv(
        "COTRAINING_JWT_SIGNING_KEY", secrets.token_urlsafe(DEFAULTS.signing_key_min_bytes)
    )
    container = build_container()
    verifier = container.identity._verifier  # noqa: SLF001 - wiring under test
    fetch = verifier._jwks_for  # type: ignore[attr-defined]  # noqa: SLF001
    assert isinstance(fetch, HttpsJwks)
    assert verifier._refresh_jwks == fetch.refresh  # type: ignore[attr-defined]  # noqa: SLF001


def test_the_graph_wires_the_check_in_and_the_session_backed_live_probe(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # W7: live sessions exist, so the pact service asks the sessions (AC-2.4).
    monkeypatch.setattr(composition, "create_engine_from_env", lambda: object())
    monkeypatch.setenv(
        "COTRAINING_JWT_SIGNING_KEY", secrets.token_urlsafe(DEFAULTS.signing_key_min_bytes)
    )
    container = build_container()
    assert isinstance(container.checkin, CheckInService)
    assert isinstance(container.stats, StatsService)
    assert isinstance(container.pacts._live, PlanningLiveSessions)  # noqa: SLF001 - wiring under test


def test_default_graph_records_no_analytics(monkeypatch: pytest.MonkeyPatch) -> None:
    # W12b (cotraining-D10): the graph wires the no-op sink and a consent source that denies.
    def refuse(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("a socket was opened")

    monkeypatch.setenv("COTRAINING_DATABASE_URL", "postgresql+asyncpg://user-synthetic@127.0.0.1/x")
    monkeypatch.setenv(
        "COTRAINING_JWT_SIGNING_KEY", secrets.token_urlsafe(DEFAULTS.signing_key_min_bytes)
    )
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    container = build_container()
    recorder = container.checkin._analytics  # noqa: SLF001 - wiring under test
    assert isinstance(recorder, AnalyticsRecorder)
    assert isinstance(recorder.sink, NoopAnalytics)
    assert isinstance(recorder.consent, NoConsentYet)


# --- the magic-link sender (W14d) ---------------------------------------------------------------

# A synthetic connection: the key is base64 of a fixed test byte string, no credential.
SYNTHETIC_ACS = "endpoint=https://acs.example.test/;accesskey=c3ludGhldGljLXRlc3QtYnl0ZXM="
EMAIL_ENV = (
    "COTRAINING_EMAIL_SENDER",
    "COTRAINING_EMAIL_SENDER_ADDRESS",
    "COTRAINING_ACS_EMAIL_CONNECTION",
    "COTRAINING_MAGIC_LINK_BASE_URL",
)
LINK_BASE = "https://links.example.test/auth/magic-link"


@pytest.fixture
def _no_email_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in EMAIL_ENV:
        monkeypatch.delenv(name, raising=False)


@pytest.mark.usefixtures("_no_email_env")
def test_the_logging_sender_is_the_default() -> None:
    sender = composition.email_sender(composition.SystemClock(), DEFAULTS)
    assert isinstance(sender, LoggingEmailSender)


@pytest.mark.usefixtures("_no_email_env")
def test_acs_with_its_companions_gives_the_acs_sender(monkeypatch: pytest.MonkeyPatch) -> None:
    called: list[object] = []

    def transport(*args: object) -> int:
        called.append(args)
        return 202

    monkeypatch.setattr(composition, "urllib_transport", transport)
    monkeypatch.setenv("COTRAINING_EMAIL_SENDER", "acs")
    monkeypatch.setenv("COTRAINING_EMAIL_SENDER_ADDRESS", "DoNotReply@mail.example.test")
    monkeypatch.setenv("COTRAINING_ACS_EMAIL_CONNECTION", SYNTHETIC_ACS)
    monkeypatch.setenv("COTRAINING_MAGIC_LINK_BASE_URL", LINK_BASE)
    sender = composition.email_sender(composition.SystemClock(), DEFAULTS)
    assert isinstance(sender, AcsEmailSender)
    assert called == []  # building it touches no network


@pytest.mark.usefixtures("_no_email_env")
@pytest.mark.parametrize(
    "env",
    [
        {"COTRAINING_EMAIL_SENDER": "acs", "COTRAINING_ACS_EMAIL_CONNECTION": SYNTHETIC_ACS},
        {
            "COTRAINING_EMAIL_SENDER": "acs",
            "COTRAINING_EMAIL_SENDER_ADDRESS": "DoNotReply@mail.example.test",
            "COTRAINING_ACS_EMAIL_CONNECTION": "endpoint=http://acs.example.test/;accesskey=x",
            "COTRAINING_MAGIC_LINK_BASE_URL": LINK_BASE,
        },
        # Review F-m1: an access key that is not base64 is refused at build, not at the first send.
        {
            "COTRAINING_EMAIL_SENDER": "acs",
            "COTRAINING_EMAIL_SENDER_ADDRESS": "DoNotReply@mail.example.test",
            "COTRAINING_ACS_EMAIL_CONNECTION": "endpoint=https://acs.example.test/;accesskey=not*b64",
            "COTRAINING_MAGIC_LINK_BASE_URL": LINK_BASE,
        },
        # Review F-m3: acs with the custom-scheme default link base.
        {
            "COTRAINING_EMAIL_SENDER": "acs",
            "COTRAINING_EMAIL_SENDER_ADDRESS": "DoNotReply@mail.example.test",
            "COTRAINING_ACS_EMAIL_CONNECTION": SYNTHETIC_ACS,
        },
        {"COTRAINING_EMAIL_SENDER": "smtp"},
    ],
)
def test_a_misconfigured_sender_makes_the_graph_unavailable(
    monkeypatch: pytest.MonkeyPatch, env: dict[str, str]
) -> None:
    engines: list[object] = []
    monkeypatch.setattr(composition, "create_engine_from_env", lambda: engines.append(1))
    monkeypatch.setenv("COTRAINING_DATABASE_URL", "postgresql+asyncpg://user-synthetic@127.0.0.1/x")
    monkeypatch.setenv(
        "COTRAINING_JWT_SIGNING_KEY", secrets.token_urlsafe(DEFAULTS.signing_key_min_bytes)
    )
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    with pytest.raises(ServiceUnavailable) as caught:
        build_container()
    assert str(caught.value) == "AuthNotConfigured"
    assert engines == []  # refused before any engine exists


def test_the_moment_builders_are_off_without_their_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # W15b: no database, no moment pass and no wake; compose's moment service stays idle.
    monkeypatch.delenv("COTRAINING_DATABASE_URL", raising=False)
    assert composition.build_moment_pass(DEFAULTS, {}) is None
    assert composition.build_moment_wake(DEFAULTS, {}) is None


def test_the_wake_is_off_with_a_database_but_no_identity(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "COTRAINING_DATABASE_URL",
        "postgresql+asyncpg://ct_jobs:dev-only-not-a-secret@127.0.0.1:4711/cotraining",
    )
    partial = {"CT_STORAGE_ACCOUNT": "stsynthetic", "AZURE_CLIENT_ID": "client-id-synthetic"}
    assert composition.build_moment_wake(DEFAULTS, partial) is None
    full = partial | {
        "IDENTITY_ENDPOINT": "http://localhost:42356/msi/token",
        "IDENTITY_HEADER": "identity-header-synthetic",
    }
    wake = composition.build_moment_wake(DEFAULTS, full)
    assert wake is not None  # built without connecting: the engine is lazy
    moment_pass = composition.build_moment_pass(DEFAULTS, {})
    assert moment_pass is not None
    assert moment_pass.wake is None
    # W15f: the pass's relay ring has the same guard as the tick's doorbell.
    partial_pass = composition.build_moment_pass(DEFAULTS, partial)
    assert partial_pass is not None and partial_pass.wake is None
    full_pass = composition.build_moment_pass(DEFAULTS, full)
    assert full_pass is not None and full_pass.wake is not None


# --- Storage (W14a, wp4-media-pipeline) -------------------------------------------------------


def _configured(monkeypatch: pytest.MonkeyPatch, *, storage: bool) -> None:
    def refuse(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("a socket was opened")

    monkeypatch.setenv("COTRAINING_DATABASE_URL", "postgresql+asyncpg://user-synthetic@127.0.0.1/x")
    monkeypatch.setenv(
        "COTRAINING_JWT_SIGNING_KEY", secrets.token_urlsafe(DEFAULTS.signing_key_min_bytes)
    )
    if storage:
        monkeypatch.setenv("CT_STORAGE_ACCOUNT", "stsynthetic01")
        monkeypatch.setenv("AZURE_CLIENT_ID", "00000000-0000-0000-0000-000000000000")
    else:
        monkeypatch.delenv("CT_STORAGE_ACCOUNT", raising=False)
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


def test_without_storage_no_media_is_wired(monkeypatch: pytest.MonkeyPatch) -> None:
    _configured(monkeypatch, storage=False)
    container = build_container()
    assert container.snaps is None  # the media routes answer 503
    assert isinstance(container.erasure._blobs, NoBlobsYet)  # type: ignore[union-attr]  # noqa: SLF001
    retention = composition.build_retention_tick()
    assert retention is not None
    assert retention._assets is None  # noqa: SLF001 - wiring under test
    assert composition.build_media_job() is None


def test_with_storage_the_azure_adapters_are_wired_without_connecting(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _configured(monkeypatch, storage=True)
    container = build_container()
    assert isinstance(container.snaps, SnapService)
    assert isinstance(container.erasure._blobs, AzureBlobEraser)  # type: ignore[union-attr]  # noqa: SLF001
    retention = composition.build_retention_tick()
    assert retention is not None
    assert isinstance(retention._assets, SqlAssetRetention)  # noqa: SLF001 - wiring under test
    job = composition.build_media_job()
    assert job is not None
    assert isinstance(job.wakeup, AzureQueueWakeup)
    assert isinstance(job.processor, MediaProcessor)


def test_the_media_job_needs_a_database_too(monkeypatch: pytest.MonkeyPatch) -> None:
    _configured(monkeypatch, storage=True)
    monkeypatch.delenv("COTRAINING_DATABASE_URL")
    assert composition.build_media_job() is None


# --- The moment job's capture and warm ports (integration round 3, RT2) -------------------------


def _ports(moment_pass: MomentPass | None) -> tuple[object, object]:
    assert moment_pass is not None
    service = moment_pass._service  # noqa: SLF001 - wiring under test
    return service._probe, service._warm  # noqa: SLF001 - wiring under test


def test_the_moment_pass_probes_snaps_and_has_no_warm_run_without_storage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _configured(monkeypatch, storage=False)
    probe, warm = _ports(composition.build_moment_pass(DEFAULTS, {}))
    assert isinstance(probe, SqlCaptureProbe)  # never the NoCaptureYet placeholder again
    assert not isinstance(probe, NoCaptureYet)
    assert isinstance(warm, NoWarmProcessing)


def test_the_moment_pass_warms_with_a_storage_account_without_connecting(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _configured(monkeypatch, storage=True)
    probe, warm = _ports(composition.build_moment_pass())  # the process environment
    assert isinstance(probe, SqlCaptureProbe)
    assert isinstance(warm, WarmMedia)
    # An injected environment decides on its own: no account there, no warm run.
    _probe, injected = _ports(composition.build_moment_pass(DEFAULTS, {}))
    assert isinstance(injected, NoWarmProcessing)
    _probe, named = _ports(composition.build_moment_pass(DEFAULTS, {"CT_STORAGE_ACCOUNT": "st1a"}))
    assert isinstance(named, WarmMedia)


def test_the_warm_run_re_wakes_the_media_job_through_its_queue(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Rework F-M2: the warm run posts its re-wake through the storage's media-jobs wake-up.
    _configured(monkeypatch, storage=True)
    _probe, warm = _ports(composition.build_moment_pass())
    assert isinstance(warm, WarmMedia)
    assert isinstance(warm._wakeup, AzureQueueWakeup)  # noqa: SLF001 - wiring under test


def test_an_injected_environment_decides_the_identity_too(monkeypatch: pytest.MonkeyPatch) -> None:
    # Rework F-m1: one environment decides both the account and the managed identity's client id.
    from cotraining.adapters.azure import config as azure_config

    seen: list[object] = []
    from azure.identity import DefaultAzureCredential as real

    def recording(**kwargs: Any) -> object:  # builds the real one: it connects on first use only
        seen.append(kwargs.get("managed_identity_client_id"))
        return real(**kwargs)

    _configured(monkeypatch, storage=True)  # the process environment has another client id
    monkeypatch.setattr(azure_config, "DefaultAzureCredential", recording)
    injected = {"CT_STORAGE_ACCOUNT": "st1a", "AZURE_CLIENT_ID": "client-synthetic-injected"}
    _probe, warm = _ports(composition.build_moment_pass(DEFAULTS, injected))
    assert isinstance(warm, WarmMedia)
    assert seen == ["client-synthetic-injected"]
    seen.clear()
    azure_config.credential()  # no environment given: the process environment, as before
    assert seen == ["00000000-0000-0000-0000-000000000000"]
