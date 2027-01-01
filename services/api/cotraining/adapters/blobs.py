"""The ``BlobEraser`` without a storage account (W10; W14a, wp4-media-pipeline).

When ``CT_STORAGE_ACCOUNT`` is unset (locally, in tests, in compose without Azure) no blob can
exist, so ``NoBlobsYet`` erases nothing and says so by returning zero. With a storage account
composition wires ``cotraining.adapters.azure.blobs.AzureBlobEraser``, which deletes the user's
blobs in both containers at once (ARCHITECTURE 7), and the media routes answer 503 without one.
"""

from __future__ import annotations

from uuid import UUID


class NoBlobsYet:
    """``BlobEraser`` with no blob store: nothing to erase."""

    async def erase_user_blobs(self, user_id: UUID) -> int:
        return 0
