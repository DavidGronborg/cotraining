"""Snap values, results and refusals (W14a, wp4-media-pipeline)."""

from __future__ import annotations

import enum
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


class SnapCode(enum.StrEnum):
    """Stable 409 codes of the snap commands."""

    SESSION_NOT_LIVE = "session_not_live"  # the session is not live now
    NOT_CAMERA_SESSION = "not_camera_session"  # a manual check-in takes no snap (cotraining-D8)
    SNAP_LIMIT_REACHED = "snap_limit_reached"  # snaps_per_session_max of this side already
    NOT_UPLOADED = "not_uploaded"  # complete before the blob exists
    UPLOAD_EXPIRED = "upload_expired"  # complete after the upload URL expired; ask for a new one


class SnapNotFound(Exception):
    """No such snap or session for this caller: absent, not the caller's own (for an upload), not
    a current member of its pact, or a block between the two members. One 404 for every case."""


class SnapConflict(Exception):
    """A snap command the session's or the snap's state refuses; ``code`` is a ``SnapCode``."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class SnapRefused(Exception):
    """An upload refused for its content (AC-4.2); ``code`` is a ``SnapRefusal`` value."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True, slots=True, repr=False)
class UploadIntent:
    """An upload URL for one snap and the headers the client sends with its PUT. ``repr`` hides
    the URL, a bearer credential (THREAT-MODEL T5/T6)."""

    snap_id: UUID
    url: str
    expires_at: datetime
    headers: Mapping[str, str] = field(default_factory=dict)

    def __repr__(self) -> str:
        return f"UploadIntent(snap_id={self.snap_id}, expires_at={self.expires_at.isoformat()})"


@dataclass(frozen=True, slots=True)
class SnapState:
    """A snap's id and status as its owner reads it after ``complete``."""

    snap_id: UUID
    status: str


@dataclass(frozen=True, slots=True, repr=False)
class SnapReadUrl:
    """A short-lived read URL of one rendition, and the snap's side (front or back), so a client
    may treat the back image apart (THREAT-MODEL T1, DECISIONS W14a item 2)."""

    url: str
    expires_at: datetime
    side: str

    def __repr__(self) -> str:
        return f"SnapReadUrl(side={self.side}, expires_at={self.expires_at.isoformat()})"
