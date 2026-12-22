"""Identity values, results and refusals."""

from __future__ import annotations

import enum
from dataclasses import dataclass


class Provider(enum.StrEnum):
    """How a user proves who they are. ``email`` is the magic link (and the dev sign-in)."""

    APPLE = "apple"
    GOOGLE = "google"
    EMAIL = "email"


class Platform(enum.StrEnum):
    IOS = "ios"
    ANDROID = "android"


class DualCapture(enum.StrEnum):
    """Whether a device can take both camera snaps at once (SPEC:306)."""

    SIMULTANEOUS = "simultaneous"
    SEQUENTIAL = "sequential"
    NONE = "none"


class Locale(enum.StrEnum):
    DA = "da"
    EN = "en"


class RefreshOutcome(enum.Enum):
    ROTATED = "rotated"
    REUSED = "reused"


@dataclass(frozen=True, slots=True)
class TokenPair:
    """What a sign-in or a refresh returns to the client."""

    access: str
    refresh: str
    expires_in_seconds: int


class AgeConfirmationRequired(Exception):
    """A new user cannot be created without the 16+ confirmation (AC-1.5)."""


class InvalidCredentials(Exception):
    """A token, link or passphrase was refused. Never says which part failed."""


class NotFound(Exception):
    """The thing named does not exist for this caller."""
