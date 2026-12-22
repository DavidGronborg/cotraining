"""The production graph: lazy, no I/O at import, 503 until configured, never seeded (T7)."""

from __future__ import annotations

import ast
import os
import secrets
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from cotraining import composition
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
