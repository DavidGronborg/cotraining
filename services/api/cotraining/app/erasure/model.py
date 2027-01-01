"""What account deletion does to each column, and its records (W10, AC-9.2, ADR-05).

``PERSONAL_KEYS`` are the event payload keys whose value is a user id (ARCHITECTURE 5 and 7):
the completion step removes them when they name the erased user, and also any other top-level
payload value equal to the user's id, so a key a later command adds cannot escape (W10 decision
1). ``claimed_at`` of ``rescue_claimed`` is an instant, not a user id, and is not listed.

``PERSONAL_DATA_MAP`` names, per table and column, every column that references ``users (id)``,
every ``uuid`` column with no foreign key that holds a user id (``NOT_A_USER_ID`` names those
that hold none) and every ``text``, ``text[]`` and ``jsonb`` column, with how the completion step
handles it.
``tests/db/test_erasure_coverage.py`` reads the catalogs and fails on a column missing here, so a
later table that holds personal data cannot be forgotten (the plan's recurrence guard).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum


class Handling(StrEnum):
    """How the completion step treats a column of the erased user's rows."""

    DELETE_ROW = "delete_row"  # the row is deleted
    CLEAR = "clear"  # the value is cleared (null, empty text or empty list)
    KEEP_PSEUDONYM = "keep_pseudonym"  # a key to the user row, which keeps no personal column
    KEEP_NOT_PERSONAL = "keep_not_personal"  # an enum, a code or a value that names no one
    EVENTS = "events"  # domain_events: tombstoned actor, payload values equal to the id removed


class ErasureStatus(StrEnum):
    OPEN = "open"
    HELD = "held"
    DONE = "done"


PERSONAL_KEYS: frozenset[str] = frozenset({"user_id", "owner_id", "by", "missed_owner_id"})

_D, _C, _P, _N = (
    Handling.DELETE_ROW,
    Handling.CLEAR,
    Handling.KEEP_PSEUDONYM,
    Handling.KEEP_NOT_PERSONAL,
)

PERSONAL_DATA_MAP: Mapping[str, Mapping[str, Handling]] = {
    "domain_events": {"type": _N, "payload": Handling.EVENTS, "actor_id": Handling.EVENTS},
    "users": {"email": _C, "display_name": _C, "timezone": _N, "locale": _N},
    "auth_identities": {"user_id": _D, "provider": _D, "subject": _D},
    "refresh_tokens": {"user_id": _D},
    "magic_links": {"email": _D},  # by the erased user's address
    "devices": {
        "user_id": _D,
        "expo_push_token": _D,
        "platform": _D,
        "dual_capture": _D,
        "os_version": _D,
        "app_version": _D,
    },
    "pacts": {
        "status": _N,
        "created_by": _P,
        "timezone": _N,
        "forfeit_text": _C,  # of a pact the erased user created
        "pause_requested_by": _P,
    },
    "pact_members": {"user_id": _P},
    "invites": {"issued_by": _D, "accepted_by": _P},  # an unaccepted invite the user issued
    # The user's rows and every outbox row naming the user's display name in its text.
    "notification_outbox": {
        "user_id": _D,
        "kind": _D,
        "payload": _D,
        "last_error": _D,
        "dedupe_key": _D,
    },
    "pact_weeks": {"status": _N},
    "week_plans": {"user_id": _P, "source": _N},
    "planned_sessions": {
        "user_id": _P,
        "label": _C,
        "tags": _C,
        "status": _N,
        "missed_reason": _N,
        "check_in_mode": _N,
        "verdict_source": _N,
        "verified_by": _P,
        "dispute_reason": _C,  # every dispute text in the erased user's pacts
    },
    "reschedule_requests": {"requested_by": _P, "responded_by": _P, "status": _N},
    "forfeit_entries": {
        "user_id": _P,
        "creditor_id": _P,
        "forfeit_text": _C,  # copied from a pact the erased user created
        "currency": _N,  # char(3) ISO code, no free text (found by the widened guard, F-m5)
        "settled_by": _P,
    },
    "game_facts": {"kind": _N, "owner_id": _P, "verifier_id": _C},
    "xp_entries": {"kind": _N, "subject_id": _N, "earned_by": _P},
    "badge_awards": {"badge": _N, "owner_kind": _N, "owner_id": _P},
    "erasure_requests": {"user_id": _P, "status": _N},
    # Deleted with its file; a row whose file the beat could not delete (no sink on the tick, or
    # a failed delete) is kept until retention expires it with its file (rework round 2, F-M3).
    "data_exports": {"user_id": _D, "status": _D, "sink_key": _D},
    # Revision 0009's trust tables (round 4, union review F-M1; DECISIONS item 17, VERIFY David).
    # Every user key is kept as a pseudonym of the user row, which keeps no personal column after
    # erasure, so the completion writes nothing here and ct_erasure holds no privilege on them.
    # A report stays as filed (V3: an erased reporter's report is evidence of the target, not of
    # the reporter); its target is a user id (a profile) or a planned-session id (a session), held
    # without a foreign key (V2, V4); the closing admin is a key to a user row. No free text
    # exists: reason, status and outcome are codes (report-block decision 1).
    "reports": {
        "reporter_id": _P,
        "target_kind": _N,
        "target_id": _P,
        "reason": _N,
        "status": _N,
        "closed_by": _P,
        "outcome": _N,
    },
    # A block keeps working after either party is erased (V1): both ids stay as pseudonyms.
    "blocks": {"blocker_id": _P, "blocked_id": _P},
    # A hold is the admin's freeze and is not undone by the erasure it defers; its subject is a
    # user id or a planned-session id (V4), its placing and releasing admins keys to users.
    "legal_holds": {
        "subject_kind": _N,
        "subject_id": _P,
        "placed_by": _P,
        "released_by": _P,
    },
    # Revision 0013's nudges and call-outs (W12a, wp7-triggers-nudges), as the trust tables: both
    # user keys stay as pseudonyms of the user row, which keeps no personal column after erasure,
    # so the completion writes nothing here and ct_erasure holds no privilege on it. No free text:
    # a nudge is a preset; ``kind`` is a code (``nudge``, ``call_out``). ``pact_id`` and
    # ``session_id`` are foreign keys to rows that name no one.
    "partner_nudges": {"sender_id": _P, "recipient_id": _P, "kind": _N},
    # The pair chat (revision 0014, W12a wp4b-pair-chat-api; ARCHITECTURE 7): the erased user's
    # message bodies are cleared and the rows stay, the author kept as a pseudonym of the user
    # row, so the partner sees a removed message and never its text. A reaction holds a code,
    # no text, and stays. ``pact_id`` and ``ref_id`` key non-user tables.
    "timeline_items": {"actor_id": _P, "kind": _N, "body": _C, "reaction": _N},
    # The moments drawn at Start (revision 0015, W12a wp4-session-start-draw): codes only, no free
    # text and no user key; a moment belongs to a session row, which erasure keeps.
    "snap_moments": {"delivery": _N, "status": _N, "missed_reason": _N},
    # The stored snaps (revision 0016, W14a wp4-media-pipeline; ARCHITECTURE 7): the blobs go at
    # request time (``BlobEraser``, both containers); the completion step marks the user's rows
    # ``erased`` and clears the blob names and the failure code, so no row points at an image. The
    # owner is kept as a pseudonym of the user row, so the partner's view of the session stays.
    "snaps": {
        "user_id": _P,
        "side": _N,
        "status": _N,
        "content_type": _N,
        "upload_blob": _C,
        "display_blob": _C,
        "thumb_blob": _C,
        "failure_code": _C,
    },
}

# Uuid columns with no foreign key that hold no user id (rework round 2, F-M6): the coverage test
# asks every uuid column without a foreign key to be here or in ``PERSONAL_DATA_MAP``.
NOT_A_USER_ID: Mapping[tuple[str, str], str] = {
    ("domain_events", "pact_id"): "the pact an event belongs to; a pact row names no one",
    ("refresh_tokens", "family_id"): "groups one sign-in's rotated tokens; random, no user",
    ("game_facts", "session_id"): "the planned session a fact scores, not a person",
}


@dataclass(frozen=True, slots=True)
class ErasureCounts:
    """One completion beat: requests completed, requests a legal hold deferred, requests an open
    pact blocked, blocked requests already past their ``due_at`` (F-m2), export rows kept because
    their file could not be deleted, the exception class of each failed file delete, and the
    exception class of each request whose completion failed and was moved to the back (F-M1,
    review of round 2). Class names only, never a message."""

    done: int
    held: int
    blocked: int = 0
    exports_kept: int = 0
    export_errors: tuple[str, ...] = ()
    overdue: int = 0
    failures: tuple[str, ...] = ()
