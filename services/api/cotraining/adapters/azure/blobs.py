"""Azure Blob behind the ``BlobStore`` and ``BlobEraser`` ports (W14a, wp4-media-pipeline).

``AzureBlobStore`` signs every URL with a user-delegation key (AC-4.1): the key comes from the
managed identity's token (``get_user_delegation_key``, which Storage Blob Data Contributor allows),
never from an account key, which the account does not have (``allowSharedKeyAccess: false``). The
key is reused for at most ``delegation_key_minutes`` and fetched again before it would end before
a URL it signs. An upload URL is for one blob in ``uploads``, create and write only, over HTTPS,
until the expiry the caller gives (``upload_sas_minutes``); a read URL is for one blob, read only
(``read_sas_minutes``, AC-4.4). A SAS cannot cap the bytes a client writes: ``complete`` and the
media job check the size (DECISIONS W14a item 4).

Every method blocks on the network: the application calls them through ``asyncio.to_thread``.
Nothing here logs a URL, a signature, a blob name or a key.
"""

from __future__ import annotations

import asyncio
import threading
from collections.abc import Callable
from datetime import datetime, timedelta
from urllib.parse import quote
from uuid import UUID

from azure.core.credentials import TokenCredential
from azure.core.exceptions import ResourceNotFoundError
from azure.storage.blob import (
    BlobSasPermissions,
    BlobServiceClient,
    ContentSettings,
    UserDelegationKey,
    generate_blob_sas,
)

from cotraining.adapters.azure.config import blob_url
from cotraining.app.ports import (
    PROOFS,
    UPLOADS,
    BlobInfo,
    BlobMissing,
    BlobTooLarge,
    Clock,
    SignedUrl,
)
from cotraining.domain.snaps import user_prefix
from cotraining.settings import DEFAULTS, Settings

# Containers in ``infra/main.bicep`` (storage account, blob service): private, lifecycle-managed.
CONTAINERS: tuple[str, ...] = (UPLOADS, PROOFS)


def blob_service(account: str, credential: TokenCredential) -> BlobServiceClient:
    """The account's blob service client over a token credential; it connects on first use."""
    return BlobServiceClient(blob_url(account), credential=credential)


class AzureBlobStore:
    """Implements ``cotraining.app.ports.BlobStore`` over a ``BlobServiceClient`` built with a
    token credential."""

    def __init__(
        self,
        service: BlobServiceClient,
        account: str,
        clock: Clock,
        settings: Settings = DEFAULTS,
        *,
        sign: Callable[..., str] = generate_blob_sas,
    ) -> None:
        self._service = service
        self._account = account
        self._clock = clock
        self._settings = settings
        self._sign = sign
        self._lock = threading.Lock()
        self._key: UserDelegationKey | None = None
        self._key_expires: datetime | None = None

    def _delegation_key(self, until: datetime) -> UserDelegationKey:
        """A user-delegation key valid at least ``until``; fetched again when the cached one ends
        earlier."""
        with self._lock:
            if self._key is None or self._key_expires is None or self._key_expires < until:
                now = self._clock.now()
                start = now - timedelta(seconds=self._settings.sas_start_skew_seconds)
                expires = max(until, now + timedelta(minutes=self._settings.delegation_key_minutes))
                self._key = self._service.get_user_delegation_key(start, expires)
                self._key_expires = expires
            return self._key

    def _signed(
        self, container: str, name: str, permission: BlobSasPermissions, until: datetime
    ) -> SignedUrl:
        key = self._delegation_key(until)
        start = self._clock.now() - timedelta(seconds=self._settings.sas_start_skew_seconds)
        sas = self._sign(
            account_name=self._account,
            container_name=container,
            blob_name=name,
            user_delegation_key=key,
            permission=permission,
            expiry=until,
            start=start,
            protocol="https",
        )
        url = f"{self._service.url.rstrip('/')}/{container}/{quote(name)}?{sas}"
        return SignedUrl(url=url, expires_at=until)

    def upload_url(
        self, container: str, name: str, content_type: str, expires_at: datetime
    ) -> SignedUrl:
        """Create and write only, this one blob; the client sends ``content_type`` itself as
        ``x-ms-blob-content-type`` (a SAS ``rsct`` is a read override, so none is signed)."""
        return self._signed(
            container, name, BlobSasPermissions(create=True, write=True), expires_at
        )

    def read_url(self, container: str, name: str, expires_at: datetime) -> SignedUrl:
        return self._signed(container, name, BlobSasPermissions(read=True), expires_at)

    def stat(self, container: str, name: str) -> BlobInfo | None:
        try:
            props = self._service.get_blob_client(container, name).get_blob_properties()
        except ResourceNotFoundError:
            return None
        return BlobInfo(size=int(props.size), content_type=props.content_settings.content_type)

    def download(self, container: str, name: str, max_bytes: int) -> bytes:
        info = self.stat(container, name)
        if info is None:
            raise BlobMissing
        if info.size > max_bytes:
            raise BlobTooLarge
        try:
            # Never more than one byte past the cap: a blob written again larger inside the upload
            # URL's minutes is not read whole into the job (rework round 2, F-m1).
            data = (
                self._service.get_blob_client(container, name)
                .download_blob(offset=0, length=max_bytes + 1)
                .readall()
            )
        except ResourceNotFoundError:
            raise BlobMissing from None
        if len(data) > max_bytes:  # written again between the two calls
            raise BlobTooLarge
        return bytes(data)

    def put(self, container: str, name: str, data: bytes, content_type: str) -> None:
        self._service.get_blob_client(container, name).upload_blob(
            data, overwrite=True, content_settings=ContentSettings(content_type=content_type)
        )

    def delete(self, container: str, name: str) -> None:
        try:
            self._service.get_blob_client(container, name).delete_blob()
        except ResourceNotFoundError:
            return

    def delete_prefix(self, container: str, prefix: str) -> int:
        client = self._service.get_container_client(container)
        gone = 0
        for name in list(client.list_blob_names(name_starts_with=prefix)):
            try:
                client.delete_blob(name)
            except ResourceNotFoundError:
                continue
            gone += 1
        return gone


class AzureBlobEraser:
    """Implements ``cotraining.app.ports.BlobEraser``: on ``DELETE /v1/me`` every blob of the user
    in both containers goes at once (ARCHITECTURE 7, AC-9.2), off the event loop."""

    def __init__(self, store: AzureBlobStore) -> None:
        self._store = store

    def _erase(self, user_id: UUID) -> int:
        prefix = user_prefix(user_id)
        return sum(self._store.delete_prefix(container, prefix) for container in CONTAINERS)

    async def erase_user_blobs(self, user_id: UUID) -> int:
        return await asyncio.to_thread(self._erase, user_id)
