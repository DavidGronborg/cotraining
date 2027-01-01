"""The Azure Blob adapter (W14a, wp4-media-pipeline; AC-4.1, AC-4.4, AC-9.2) against a stubbed
``BlobServiceClient``: no network, no Azurite. The SAS is signed by the real
``azure.storage.blob.generate_blob_sas`` with a user-delegation key built at test time."""

from __future__ import annotations

import ast
import asyncio
import base64
import logging
import secrets
import threading
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, cast
from urllib.parse import parse_qs, urlsplit

import pytest
from azure.core.exceptions import ResourceNotFoundError
from azure.storage.blob import BlobServiceClient, UserDelegationKey

from cotraining.adapters.azure import config
from cotraining.adapters.azure.blobs import AzureBlobEraser, AzureBlobStore
from cotraining.app.ports import PROOFS, UPLOADS, BlobMissing, BlobTooLarge
from cotraining.settings import Settings
from tests.fakes import SettableClock

SETTINGS = Settings()
NOW = datetime(2026, 3, 2, 7, 0, tzinfo=UTC)
ACCOUNT = "stsynthetic01"
USER = uuid.UUID("00000000-0000-7000-8000-00000000000a")
NAME = f"{USER}/00000000-0000-7000-8000-0000000000f1.jpg"
API_ROOT = Path(__file__).resolve().parents[1]


def _key(start: datetime, expiry: datetime) -> UserDelegationKey:
    key = UserDelegationKey()  # type: ignore[no-untyped-call]
    key.signed_oid = str(uuid.UUID(int=101))  # a synthetic identity object id
    key.signed_tid = str(uuid.UUID(int=102))
    key.signed_start = start.strftime("%Y-%m-%dT%H:%M:%SZ")
    key.signed_expiry = expiry.strftime("%Y-%m-%dT%H:%M:%SZ")
    key.signed_service = "b"
    key.signed_version = "2025-01-05"
    key.value = base64.b64encode(secrets.token_bytes(32)).decode()
    return key


class _Props:
    def __init__(self, size: int, content_type: str | None) -> None:
        self.size = size
        self.content_settings = type("CS", (), {"content_type": content_type})()


class _Download:
    def __init__(self, data: bytes) -> None:
        self._data = data

    def readall(self) -> bytes:
        return self._data


class _Blob:
    def __init__(self, service: _Service, container: str, name: str) -> None:
        self._service = service
        self._box = service.blobs.setdefault(container, {})
        self._name = name

    def get_blob_properties(self) -> _Props:
        if self._name not in self._box:
            raise ResourceNotFoundError("missing")
        data, content_type = self._box[self._name]
        props = _Props(len(data), content_type)
        grown = self._service.grow_after_stat.pop(self._name, None)
        if grown is not None:  # the client writes the blob again, larger, after the stat
            self._box[self._name] = (grown, content_type)
        return props

    def download_blob(self, offset: int | None = None, length: int | None = None) -> _Download:
        if self._name not in self._box:
            raise ResourceNotFoundError("missing")
        self._service.ranges.append((offset, length))
        data = self._box[self._name][0]
        start = offset or 0
        return _Download(data[start:] if length is None else data[start : start + length])

    def upload_blob(self, data: bytes, *, overwrite: bool, content_settings: Any) -> None:
        assert overwrite
        self._box[self._name] = (data, content_settings.content_type)

    def delete_blob(self) -> None:
        if self._name not in self._box:
            raise ResourceNotFoundError("missing")
        del self._box[self._name]


class _Container:
    def __init__(self, service: _Service, container: str) -> None:
        self._box = service.blobs.setdefault(container, {})
        self.prefixes: list[str] = []

    def list_blob_names(self, *, name_starts_with: str) -> Iterator[str]:
        self.prefixes.append(name_starts_with)
        return iter([n for n in sorted(self._box) if n.startswith(name_starts_with)])

    def delete_blob(self, name: str) -> None:
        if name not in self._box:
            raise ResourceNotFoundError("missing")
        del self._box[name]


class _Service:
    url = f"https://{ACCOUNT}.blob.core.windows.net/"

    def __init__(self) -> None:
        self.blobs: dict[str, dict[str, tuple[bytes, str | None]]] = {}
        self.key_calls: list[tuple[datetime, datetime]] = []
        self.threads: list[int] = []
        self.ranges: list[tuple[int | None, int | None]] = []
        self.grow_after_stat: dict[str, bytes] = {}

    def get_user_delegation_key(self, start: datetime, expiry: datetime) -> UserDelegationKey:
        self.key_calls.append((start, expiry))
        return _key(start, expiry)

    def get_blob_client(self, container: str, name: str) -> _Blob:
        self.threads.append(threading.get_ident())
        return _Blob(self, container, name)

    def get_container_client(self, container: str) -> _Container:
        self.threads.append(threading.get_ident())
        return _Container(self, container)


def _store(clock: SettableClock | None = None) -> tuple[AzureBlobStore, _Service]:
    service = _Service()
    store = AzureBlobStore(
        cast(BlobServiceClient, service), ACCOUNT, clock or SettableClock(NOW), SETTINGS
    )
    return store, service


def _query(url: str) -> dict[str, str]:
    return {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}


def _iso(at: datetime) -> str:
    return at.strftime("%Y-%m-%dT%H:%M:%SZ")


def test_the_upload_url_is_a_user_delegation_sas_for_create_and_write_on_one_blob() -> None:
    store, _ = _store()
    expires = NOW + timedelta(minutes=SETTINGS.upload_sas_minutes)
    signed = store.upload_url(UPLOADS, NAME, "image/jpeg", expires)
    parts = urlsplit(signed.url)
    q = _query(signed.url)
    assert parts.scheme == "https"
    assert parts.netloc == f"{ACCOUNT}.blob.core.windows.net"
    assert parts.path == f"/{UPLOADS}/{NAME}"
    assert set(q["sp"]) == {"c", "w"}  # never read, delete, list or add
    assert q["sr"] == "b"  # one blob
    assert q["se"] == _iso(expires)
    assert q["spr"] == "https"
    assert q["skoid"] == str(uuid.UUID(int=101))  # signed with a user-delegation key
    assert "sig" in q
    assert "rsct" not in q  # a content-type override is a read option; none is signed
    assert signed.expires_at == expires


def test_the_read_url_is_read_only() -> None:
    store, _ = _store()
    expires = NOW + timedelta(minutes=SETTINGS.read_sas_minutes)
    q = _query(store.read_url(PROOFS, NAME, expires).url)
    assert q["sp"] == "r"
    assert q["sr"] == "b"
    assert q["se"] == _iso(expires)
    assert "skoid" in q


def test_the_signed_url_starts_before_now_by_the_clock_skew() -> None:
    store, _ = _store()
    q = _query(store.read_url(PROOFS, NAME, NOW + timedelta(minutes=5)).url)
    assert q["st"] == _iso(NOW - timedelta(seconds=SETTINGS.sas_start_skew_seconds))


def test_the_delegation_key_is_reused_until_a_url_would_outlive_it() -> None:
    clock = SettableClock(NOW)
    store, service = _store(clock)
    store.read_url(PROOFS, NAME, NOW + timedelta(minutes=5))
    store.upload_url(UPLOADS, NAME, "image/jpeg", NOW + timedelta(minutes=5))
    assert len(service.key_calls) == 1
    start, expiry = service.key_calls[0]
    assert expiry == NOW + timedelta(minutes=SETTINGS.delegation_key_minutes)
    assert start < NOW
    clock.advance(timedelta(minutes=SETTINGS.delegation_key_minutes - 2))
    store.read_url(PROOFS, NAME, clock.now() + timedelta(minutes=5))  # would outlive the key
    assert len(service.key_calls) == 2


def test_the_signed_url_hides_in_its_repr_and_nothing_is_logged(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    store, _ = _store()
    signed = store.upload_url(UPLOADS, NAME, "image/jpeg", NOW + timedelta(minutes=5))
    sig = _query(signed.url)["sig"]
    assert sig not in repr(signed)
    assert NAME not in repr(signed)
    assert sig not in caplog.text
    assert str(USER) not in caplog.text


def test_stat_reads_size_and_type_and_none_when_missing() -> None:
    store, _ = _store()
    assert store.stat(UPLOADS, NAME) is None
    store.put(UPLOADS, NAME, b"abc", "image/jpeg")
    info = store.stat(UPLOADS, NAME)
    assert info is not None
    assert (info.size, info.content_type) == (3, "image/jpeg")


def test_download_refuses_above_the_cap_and_a_missing_blob() -> None:
    store, _ = _store()
    with pytest.raises(BlobMissing):
        store.download(UPLOADS, NAME, 10)
    store.put(UPLOADS, NAME, b"0123456789!", "image/jpeg")
    with pytest.raises(BlobTooLarge):
        store.download(UPLOADS, NAME, 10)
    assert store.download(UPLOADS, NAME, 11) == b"0123456789!"


def test_download_never_reads_more_than_one_byte_past_the_cap() -> None:
    # Rework round 2, F-m1: a blob written again larger after the stat is not read whole.
    store, service = _store()
    store.put(UPLOADS, NAME, b"0123", "image/jpeg")
    service.grow_after_stat[NAME] = b"x" * 1000
    with pytest.raises(BlobTooLarge):
        store.download(UPLOADS, NAME, 10)
    assert service.ranges == [(0, 11)]


def test_delete_ignores_a_missing_blob() -> None:
    store, service = _store()
    store.delete(UPLOADS, NAME)
    store.put(UPLOADS, NAME, b"x", "image/jpeg")
    store.delete(UPLOADS, NAME)
    assert service.blobs[UPLOADS] == {}


def test_delete_prefix_deletes_only_names_under_the_prefix() -> None:
    store, service = _store()
    other = uuid.UUID("00000000-0000-7000-8000-00000000000b")  # user-synthetic-b
    store.put(PROOFS, f"{USER}/a/display.jpg", b"x", "image/jpeg")
    store.put(PROOFS, f"{USER}/a/thumb.jpg", b"x", "image/jpeg")
    store.put(PROOFS, f"{other}/b/display.jpg", b"x", "image/jpeg")
    assert store.delete_prefix(PROOFS, f"{USER}/") == 2
    assert sorted(service.blobs[PROOFS]) == [f"{other}/b/display.jpg"]


async def test_the_eraser_deletes_the_users_blobs_in_both_containers_off_the_loop() -> None:
    store, service = _store()
    store.put(UPLOADS, NAME, b"x", "image/jpeg")
    store.put(PROOFS, f"{USER}/s/display.jpg", b"x", "image/jpeg")
    store.put(PROOFS, f"{USER}/s/thumb.jpg", b"x", "image/jpeg")
    service.threads.clear()
    assert await AzureBlobEraser(store).erase_user_blobs(USER) == 3
    assert service.blobs[UPLOADS] == {}
    assert service.blobs[PROOFS] == {}
    loop_thread = threading.get_ident()
    assert service.threads and all(t != loop_thread for t in service.threads)
    assert asyncio.get_running_loop() is not None


def test_storage_account_is_none_unset_or_invalid(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(config.STORAGE_ACCOUNT_ENV, raising=False)
    assert config.storage_account() is None
    for bad in ("", "UPPER", "a", "evil.example.test/x", "x" * 25):
        monkeypatch.setenv(config.STORAGE_ACCOUNT_ENV, bad)
        assert config.storage_account() is None
    monkeypatch.setenv(config.STORAGE_ACCOUNT_ENV, ACCOUNT)
    assert config.storage_account() == ACCOUNT
    assert config.blob_url(ACCOUNT) == f"https://{ACCOUNT}.blob.core.windows.net"
    assert config.queue_url(ACCOUNT) == f"https://{ACCOUNT}.queue.core.windows.net"


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module)
    return names


def test_only_the_azure_adapter_package_imports_azure() -> None:
    root = API_ROOT / "cotraining"
    azure_pkg = root / "adapters" / "azure"
    offenders = [
        p.relative_to(API_ROOT).as_posix()
        for p in sorted(root.rglob("*.py"))
        if azure_pkg not in p.parents
        and any(n == "azure" or n.startswith("azure.") for n in _imports(p))
    ]
    assert offenders == []
