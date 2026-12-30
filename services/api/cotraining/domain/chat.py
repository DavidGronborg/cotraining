"""The pair chat: the pure rules (E4-11, AC-4.14; W12a, wp4b-pair-chat-api).

The chat is the pact's one timeline (SPEC A8): items of a closed ``TimelineKind``, ordered by the
server's ``seq``. Before the WP4 gate (D6, cotraining-D10) only two kinds exist: ``message`` (a
member's text) and ``reaction`` (a member's closed ``ReactionCode`` on a message). Snaps, nudges
and the system items are later values: a follow-up revision widens ``ck_timeline_items_kind`` and
this enum together.

A member writes while the pact is pending, active or paused (``can_write``). The list's cursor is
an opaque, versioned, url-safe string over ``seq``, so a client never reads a count from it.

Pure: no I/O, no clock, no random; limits come from the caller (``Settings``, the page bounds).
"""

from __future__ import annotations

import base64
import binascii
from enum import StrEnum

_CURSOR_PREFIX = "v1:"
_BIGINT_MAX = 9_223_372_036_854_775_807  # seq is a Postgres bigint


class TimelineKind(StrEnum):
    """What a timeline item is. Later values (after the WP4 gate): snaps, nudges, system items."""

    MESSAGE = "message"
    REACTION = "reaction"


class ReactionCode(StrEnum):
    """The closed reaction codes, drawn marks in the app (no emoji, UX-SPEC); proposal for David."""

    THUMBS_UP = "thumbs_up"
    STRONG = "strong"
    CLAP = "clap"
    HEART = "heart"


# A member writes while the pact can still be lived in; a completed or ended pact is history.
WRITABLE_PACT_STATUSES: frozenset[str] = frozenset({"pending", "active", "paused"})


class InvalidCursor(ValueError):
    """The cursor is not one this API issued."""


class InvalidMessage(ValueError):
    """The text is empty after stripping, too long, or holds a NUL character."""


def can_write(status: str) -> bool:
    """Whether a member may add an item while the pact has ``status``."""
    return status in WRITABLE_PACT_STATUSES


def encode_cursor(seq: int) -> str:
    """The opaque cursor of the item at ``seq``."""
    if seq < 0:
        raise ValueError("seq is never negative")
    raw = f"{_CURSOR_PREFIX}{seq}".encode("ascii")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def decode_cursor(raw: str) -> int:
    """The ``seq`` a cursor names; ``InvalidCursor`` for anything this API did not issue."""
    if not raw or not raw.isascii():
        raise InvalidCursor
    padded = raw + "=" * (-len(raw) % 4)
    try:
        decoded = base64.b64decode(padded, altchars=b"-_", validate=True).decode("ascii")
    except (binascii.Error, UnicodeDecodeError, ValueError):
        raise InvalidCursor from None
    if not decoded.startswith(_CURSOR_PREFIX):
        raise InvalidCursor
    digits = decoded.removeprefix(_CURSOR_PREFIX)
    if not digits or not digits.isascii() or not digits.isdigit():
        raise InvalidCursor
    seq = int(digits)
    if seq > _BIGINT_MAX:
        raise InvalidCursor
    return seq


def clamp_limit(requested: int | None, *, default: int, maximum: int) -> int:
    """The page size: ``default`` when none is asked, else between one and ``maximum``."""
    if requested is None:
        return default
    return max(1, min(requested, maximum))


def normalise_text(raw: str, max_chars: int) -> str:
    """The message as stored: stripped, not empty, at most ``max_chars``, no NUL character."""
    text = raw.strip()
    if not text or len(text) > max_chars or "\x00" in text:
        raise InvalidMessage
    return text
