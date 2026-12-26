"""The declared grant matrix: every privilege a ``ct_*`` role holds, per table and column.

This is what the head revision must produce: ``tests/db/test_grants.py`` compares the
database's catalogs with this mapping after ``upgrade head``. Revisions never import it; each
writes its grants as literals (frozen history, W2 decision 8), so editing this mapping without a
revision that grants the change fails that test. A migration that adds a table adds its entry
here in the same slice; a table without an entry fails that test too. There is no ``ALTER DEFAULT
PRIVILEGES``: a table-level default would grant columns (``snap_moments.fire_at``) that a role
must never read, and a column-level REVOKE cannot narrow a table-level GRANT.

``ct_owner`` has no entry: it owns the tables. The identity tables (revision 0002, W3 decision 11):
``ct_api`` reads and inserts them, updates only the columns a command changes and deletes only
devices; ``ct_readonly`` reads every column except token hashes, email addresses, push tokens and
``auth_identities.subject`` (the address, for the email provider). The pact tables (revision
0003, W4): the same shape, no DELETE, and ``ct_readonly`` reads neither ``pacts.forfeit_text``
nor ``invites.code_hash``. The outbox (revision 0004, W5 decision 6): ``ct_api`` reads and
inserts it (``INSERT ... ON CONFLICT ... RETURNING id``); ``ct_jobs`` reads the delivery columns
(not ``dedupe_key`` or ``created_at``), updates only ``sent_at``, ``attempts``, ``send_after``,
``last_error`` and ``given_up_at``, and reads ``devices.user_id`` and ``devices.expo_push_token``
to send; ``ct_readonly`` reads every outbox column except ``payload`` (the push text).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from cotraining.adapters.db.roles import API, ERASURE, JOBS, READONLY


@dataclass(frozen=True, slots=True)
class RoleGrant:
    """One role's privileges on one table: table-wide, and per privilege the columns it covers."""

    table_privileges: frozenset[str] = frozenset()
    column_privileges: Mapping[str, frozenset[str]] = field(default_factory=dict)


_EVENT_WRITER = RoleGrant(
    column_privileges={
        # The content columns only: without INSERT on seq, OVERRIDING SYSTEM VALUE is refused.
        "INSERT": frozenset({"pact_id", "actor_id", "type", "payload", "occurred_at"}),
        # INSERT ... RETURNING seq needs SELECT on seq; nothing else is readable (W2 decision 3).
        "SELECT": frozenset({"seq"}),
    },
)


def _api(*, update: set[str] | None = None, delete: bool = False) -> RoleGrant:
    """ct_api on an identity table: SELECT and INSERT, UPDATE on ``update``, DELETE if asked."""
    table = {"SELECT", "INSERT"} | ({"DELETE"} if delete else set())
    columns = {"UPDATE": frozenset(update)} if update else {}
    return RoleGrant(table_privileges=frozenset(table), column_privileges=columns)


def _readonly(*columns: str) -> RoleGrant:
    """ct_readonly on an identity table: SELECT on the named columns only."""
    return RoleGrant(column_privileges={"SELECT": frozenset(columns)})


GRANTS: Mapping[str, Mapping[str, RoleGrant]] = {
    "domain_events": {
        API: _EVENT_WRITER,
        JOBS: _EVENT_WRITER,
        ERASURE: RoleGrant(
            column_privileges={
                "UPDATE": frozenset({"actor_id", "payload"}),
                "SELECT": frozenset({"seq", "pact_id", "actor_id", "payload"}),
            },
        ),
        READONLY: RoleGrant(table_privileges=frozenset({"SELECT"})),
    },
    "users": {
        API: _api(update={"email", "display_name", "timezone", "locale"}),
        READONLY: _readonly("id", "display_name", "timezone", "locale", "created_at"),
    },
    "auth_identities": {
        API: _api(),
        # Not subject: for the email provider it is the address (W3 decision 11).
        READONLY: _readonly("id", "user_id", "provider", "created_at"),
    },
    "refresh_tokens": {
        API: _api(update={"used_at", "revoked_at"}),
        READONLY: _readonly(
            "id",
            "family_id",
            "user_id",
            "issued_at",
            "expires_at",
            "family_expires_at",
            "used_at",
            "revoked_at",
        ),
    },
    "magic_links": {
        API: _api(update={"consumed_at"}),
        READONLY: _readonly("id", "issued_at", "expires_at", "consumed_at"),
    },
    "devices": {
        API: _api(
            update={
                "user_id",
                "platform",
                "dual_capture",
                "os_version",
                "app_version",
                "last_seen_at",
            },
            delete=True,
        ),
        # The drain reads the push tokens of a recipient's devices (W5 decision 6).
        JOBS: RoleGrant(column_privileges={"SELECT": frozenset({"user_id", "expo_push_token"})}),
        READONLY: _readonly(
            "id", "user_id", "platform", "dual_capture", "os_version", "app_version", "last_seen_at"
        ),
    },
    # The pact tables (revision 0003, W4 decision 12): no DELETE; ct_readonly never reads the
    # forfeit text or the invite code hash.
    "pacts": {
        API: _api(
            update={
                "status",
                "starts_on",
                "ends_at",
                "activated_at",
                "pause_requested_by",
                "paused_until",
                "renewed_at",
            }
        ),
        READONLY: _readonly(
            "id",
            "status",
            "created_by",
            "created_at",
            "timezone",
            "length_weeks",
            "starts_on",
            "ends_at",
            "activated_at",
            "pause_requested_by",
            "paused_until",
            "renewed_at",
            "renewed_from",
        ),
    },
    "pact_members": {
        API: _api(update={"signed_at", "weekly_target", "left_at"}),
        READONLY: _readonly(
            "pact_id", "user_id", "joined_at", "signed_at", "weekly_target", "left_at"
        ),
    },
    "invites": {
        API: _api(update={"accepted_by", "accepted_at"}),
        READONLY: _readonly(
            "id", "pact_id", "issued_by", "issued_at", "expires_at", "accepted_by", "accepted_at"
        ),
    },
    # The outbox (revision 0004, W5 decision 6): no DELETE for anyone, no INSERT for ct_jobs yet.
    "notification_outbox": {
        API: RoleGrant(table_privileges=frozenset({"SELECT", "INSERT"})),
        JOBS: RoleGrant(
            column_privileges={
                "SELECT": frozenset(
                    {
                        "id",
                        "user_id",
                        "kind",
                        "payload",
                        "send_after",
                        "sent_at",
                        "attempts",
                        "last_error",
                        "given_up_at",
                    }
                ),
                "UPDATE": frozenset(
                    {"sent_at", "attempts", "send_after", "last_error", "given_up_at"}
                ),
            },
        ),
        READONLY: _readonly(
            "id",
            "user_id",
            "kind",
            "send_after",
            "sent_at",
            "attempts",
            "last_error",
            "given_up_at",
            "created_at",
            "dedupe_key",
        ),
    },
}
