"""The production ``BlobEraser`` before the WP4 gate (W10, D6).

No snap or other blob exists before WP4, and no blob client may be wired (D6), so ``NoBlobsYet``
erases nothing and says so by returning zero. The Azure Blob adapter that deletes both containers'
blobs of a user at once (ARCHITECTURE 7) is the named WP4 follow-up.
"""

from __future__ import annotations

from uuid import UUID


class NoBlobsYet:
    """``BlobEraser`` with no blob store: nothing to erase."""

    async def erase_user_blobs(self, user_id: UUID) -> int:
        return 0
