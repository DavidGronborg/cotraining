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
to send; ``ct_readonly`` reads every outbox column except ``payload`` (the push text). The
planning tables (revision 0005, W6 wp3-planning-api): ``ct_api`` reads and inserts them, updates
only the columns a command changes and deletes only ``planned_sessions`` (a plan is replaced
before its lock); ``ct_jobs`` reads and inserts weeks, plans and sessions, updates only a week's
``status`` and ``locked_at``, reads the pact, member and user columns the tick's planning steps
need, and inserts into the outbox with ``SELECT (dedupe_key)`` for its ``ON CONFLICT`` (amending
W5 decision 6); ``ct_readonly`` reads every planning column except a session's ``label`` and
``tags``. The check-in (revision 0006, W7 wp5-manual-checkin-api): ``ct_api`` and ``ct_jobs``
update a session's ``status`` and its check-in columns; ``ct_jobs`` also updates a week's
``closed_at`` and ``streak_after``, reads ``pacts.forfeit_text`` and reads and inserts
``forfeit_entries``; ``ct_readonly`` reads every new column except the free text
(``planned_sessions.dispute_reason``, ``forfeit_entries.forfeit_text``). The game projections
(revision 0008, W7 wp6-projections-stats-api): ``ct_api`` and ``ct_jobs`` read and insert
``game_facts`` and read, insert and delete ``xp_entries`` and ``badge_awards``; ``ct_api`` reads
``forfeit_entries`` except ``currency`` and ``amount_minor`` and updates only ``settled_at`` and
``settled_by``; ``ct_jobs`` keeps ``forfeit_entries`` SELECT and INSERT on 0006's seven columns
only; ``ct_readonly`` reads the three tables and the four new ledger columns. The trust tables
(revision 0009, W10 wp9-report-block-admin): ``ct_api`` reads and inserts ``reports``, ``blocks``
and ``legal_holds``, updates only a report's ``status``, ``closed_at``, ``closed_by`` and
``outcome`` and a hold's ``released_at`` and ``released_by``, and deletes nothing; ``ct_readonly``
reads the three tables; ``ct_jobs`` and ``ct_erasure`` get nothing in 0009. Erasure, export and
retention (revision 0010, W10 wp9-erasure-export-retention): ``ct_erasure`` gains INSERT on the
event content columns and exactly the reads, updates and deletes of the deletion step
(``cotraining.adapters.db.erasure``); ``ct_api`` sets ``users.erasure_requested_at`` and reads and
inserts ``erasure_requests`` and ``data_exports`` (and executes ``ct_export_events``, a function,
which this matrix does not list); ``ct_jobs`` deletes expired refresh tokens, magic links, stale
invites and delivered outbox rows and marks an export expired or its failed delete attempt;
``ct_readonly`` reads the new tables and columns; ``ct_erasure`` and ``ct_jobs`` read
``legal_holds (released_at, subject_id, subject_kind)``, for the legal-hold check, and nothing of
``reports`` or ``blocks`` (round 4). Pact completion (revision 0012, W12a
wp5-miss-rescue-weekclose): ``ct_jobs`` reads every ``pacts`` and ``pact_members`` column and
updates the seven ``pacts`` columns the pact machine owns, so the tick can complete an ended pact.
Nudges and call-outs (revision 0013, W12a
wp7-triggers-nudges): ``ct_api`` reads and inserts ``partner_nudges`` and updates and deletes
nothing; ``ct_readonly`` reads it; ``ct_jobs`` and ``ct_erasure`` get nothing.
The pair chat (revision 0014, W12a wp4b-pair-chat-api):
``ct_api`` reads and inserts ``timeline_items`` and never updates or deletes it; ``ct_readonly``
reads every column except ``body``; ``ct_erasure`` reads ``actor_id`` and ``kind`` and updates only
``body``; ``ct_jobs`` has nothing.
The snap moments (revision 0015, W12a
wp4-session-start-draw): ``ct_api`` inserts ``snap_moments`` and holds nothing else there, and
``ct_readonly`` reads every column but ``fire_at``, so ``snap_moments.fire_at`` is the column no API
or readonly grant reaches; ``ct_jobs`` reads the table for the moment job; ``ct_api`` and
``ct_jobs`` also update ``planned_sessions.planned_minutes`` with the check-in columns and
``ct_readonly`` reads it.
The stored snaps (revision 0016, W14a wp4-media-pipeline): ``ct_api`` reads every ``snaps`` column
but ``claimed_at``, inserts, and updates only the columns upload completion writes; ``ct_jobs``
reads it and updates the processing and retention columns, and reads ``users.erasure_requested_at``
(the media job refuses an erasing owner's snap); ``ct_erasure`` reads ``user_id`` and
updates only the columns erasure clears; ``ct_readonly`` reads every column but the three blob
names. Nobody deletes a snap row.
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


# The session columns the check-in commands and steps write (revision 0006, W7).
_CHECKIN_UPDATE: frozenset[str] = frozenset(
    {
        "status",
        "started_at",
        "ended_at",
        "missed_at",
        "missed_reason",
        "reproof_count",
        "check_in_mode",
        "snap_count",
        "verdict_source",
        "verified_by",
        "verified_at",
        "dispute_reason",
        "disputed_at",
        "planned_minutes",  # the Start's planned length (revision 0015, W12a)
    }
)


# ct_erasure on a table whose rows of the erased user it deletes (W10).
_DELETER = RoleGrant(table_privileges=frozenset({"SELECT", "DELETE"}))


def _pruner(*columns: str) -> RoleGrant:
    """ct_jobs on a table retention prunes: DELETE, and SELECT on the columns it filters on."""
    return RoleGrant(
        table_privileges=frozenset({"DELETE"}),
        column_privileges={"SELECT": frozenset(columns)},
    )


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
                # The completion step writes its one event, user_erased (W10).
                "INSERT": frozenset({"pact_id", "actor_id", "type", "payload", "occurred_at"}),
            },
        ),
        READONLY: RoleGrant(table_privileges=frozenset({"SELECT"})),
    },
    "users": {
        API: _api(update={"email", "display_name", "timezone", "locale", "erasure_requested_at"}),
        # The plan-lock step reads the recipients' name, zone and language (W6); the media job
        # whether the snap owner's deletion is requested (revision 0016, W14a rework round 2).
        JOBS: RoleGrant(
            column_privileges={
                "SELECT": frozenset(
                    {"id", "display_name", "timezone", "locale", "erasure_requested_at"}
                )
            }
        ),
        # The completion step clears the names and stamps erased_at (W10).
        ERASURE: RoleGrant(
            column_privileges={
                "SELECT": frozenset(
                    {"id", "email", "display_name", "erasure_requested_at", "erased_at"}
                ),
                "UPDATE": frozenset({"email", "display_name", "erased_at"}),
            }
        ),
        READONLY: _readonly(
            "id",
            "display_name",
            "timezone",
            "locale",
            "created_at",
            "erasure_requested_at",
            "erased_at",
        ),
    },
    "auth_identities": {
        API: _api(),
        ERASURE: _DELETER,
        # Not subject: for the email provider it is the address (W3 decision 11).
        READONLY: _readonly("id", "user_id", "provider", "created_at"),
    },
    "refresh_tokens": {
        API: _api(update={"used_at", "revoked_at"}),
        ERASURE: _DELETER,
        # Retention deletes a family once it can no longer be used (W10).
        JOBS: _pruner("id", "user_id", "family_expires_at"),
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
        ERASURE: _DELETER,
        JOBS: _pruner("id", "expires_at"),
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
        ERASURE: _DELETER,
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
        # The planning steps (W6), week close's forfeit text (W7) and the completion step, which
        # locks, reads and updates the pact and projects its length (W12a, revision 0012).
        JOBS: RoleGrant(
            column_privileges={
                "SELECT": frozenset(
                    {
                        "id",
                        "status",
                        "created_by",
                        "created_at",
                        "timezone",
                        "length_weeks",
                        "forfeit_text",
                        "starts_on",
                        "ends_at",
                        "activated_at",
                        "pause_requested_by",
                        "paused_until",
                        "renewed_at",
                        "renewed_from",
                    }
                ),
                "UPDATE": frozenset(
                    {
                        "status",
                        "starts_on",
                        "ends_at",
                        "activated_at",
                        "pause_requested_by",
                        "paused_until",
                        "renewed_at",
                    }
                ),
            }
        ),
        # The forfeit text of a pact the erased user created is cleared (W10); completion waits
        # while the user sits in a pact that has not ended (status, rework round 2).
        ERASURE: RoleGrant(
            column_privileges={
                "SELECT": frozenset({"id", "created_by", "status"}),
                "UPDATE": frozenset({"forfeit_text"}),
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
        # The completion step reads every member column (W12a, revision 0012).
        JOBS: RoleGrant(
            column_privileges={
                "SELECT": frozenset(
                    {"pact_id", "user_id", "joined_at", "signed_at", "weekly_target", "left_at"}
                )
            }
        ),
        ERASURE: RoleGrant(
            column_privileges={"SELECT": frozenset({"pact_id", "user_id", "left_at"})}
        ),
        READONLY: _readonly(
            "pact_id", "user_id", "joined_at", "signed_at", "weekly_target", "left_at"
        ),
    },
    "invites": {
        API: _api(update={"accepted_by", "accepted_at"}),
        # An unaccepted invite the erased user issued is deleted; retention deletes stale ones.
        ERASURE: RoleGrant(
            table_privileges=frozenset({"DELETE"}),
            column_privileges={"SELECT": frozenset({"id", "issued_by", "accepted_by"})},
        ),
        JOBS: _pruner("id", "issued_by", "expires_at", "accepted_by"),
        READONLY: _readonly(
            "id", "pact_id", "issued_by", "issued_at", "expires_at", "accepted_by", "accepted_at"
        ),
    },
    # The outbox (revision 0004, W5 decision 6). ct_jobs inserts since 0005 (W6: the plan-lock
    # step enqueues plan_locked), with SELECT (dedupe_key) for ON CONFLICT. Since 0010 retention
    # deletes delivered or given-up rows (ct_jobs) and erasure the user's rows (ct_erasure).
    "notification_outbox": {
        API: RoleGrant(table_privileges=frozenset({"SELECT", "INSERT"})),
        ERASURE: RoleGrant(
            table_privileges=frozenset({"DELETE"}),
            column_privileges={"SELECT": frozenset({"id", "user_id", "payload"})},
        ),
        JOBS: RoleGrant(
            table_privileges=frozenset({"DELETE"}),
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
                        "dedupe_key",
                    }
                ),
                "UPDATE": frozenset(
                    {"sent_at", "attempts", "send_after", "last_error", "given_up_at"}
                ),
                "INSERT": frozenset(
                    {"id", "user_id", "kind", "payload", "send_after", "created_at", "dedupe_key"}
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
    # The planning tables (revision 0005, W6 wp3-planning-api).
    "pact_weeks": {
        API: _api(update={"status", "locked_at"}),
        ERASURE: RoleGrant(column_privileges={"SELECT": frozenset({"id", "pact_id"})}),
        # Week close writes the outcome, its instant and the streak (W7).
        JOBS: _api(update={"status", "locked_at", "closed_at", "streak_after"}),
        READONLY: _readonly(
            "id",
            "pact_id",
            "week_start",
            "status",
            "locks_at",
            "locked_at",
            "created_at",
            "closed_at",
            "streak_after",
        ),
    },
    "week_plans": {
        API: _api(update={"source", "target", "placed", "planned_at"}),
        JOBS: _api(),
        READONLY: _readonly("pact_week_id", "user_id", "source", "target", "placed", "planned_at"),
    },
    "planned_sessions": {
        API: _api(
            update={"scheduled_day", "slot_start_at", "rescheduled_from", *_CHECKIN_UPDATE},
            delete=True,
        ),
        JOBS: _api(update=set(_CHECKIN_UPDATE)),
        # Erasure clears a session's free text (W10).
        ERASURE: RoleGrant(
            column_privileges={
                "SELECT": frozenset({"id", "pact_week_id", "user_id"}),
                "UPDATE": frozenset({"label", "tags", "dispute_reason"}),
            }
        ),
        # Not label, tags or dispute_reason: a session's free text (W6, W7).
        READONLY: _readonly(
            "id",
            "pact_week_id",
            "user_id",
            "scheduled_day",
            "slot_start_at",
            "status",
            "rescheduled_from",
            "created_at",
            "started_at",
            "ended_at",
            "missed_at",
            "missed_reason",
            "reproof_count",
            "check_in_mode",
            "snap_count",
            "verdict_source",
            "verified_by",
            "verified_at",
            "disputed_at",
            "rescue_of",
            "planned_minutes",
        ),
    },
    "reschedule_requests": {
        API: _api(update={"status", "responded_by", "responded_at"}),
        READONLY: _readonly(
            "id",
            "planned_session_id",
            "requested_by",
            "new_start_at",
            "status",
            "requested_at",
            "responded_by",
            "responded_at",
        ),
    },
    # The forfeit entries (revision 0006, W7): written by week close; no delete. Revision 0008
    # adds the amount-ready columns, which no code reads (E6-4), and the creditor's settle.
    "forfeit_entries": {
        API: RoleGrant(
            column_privileges={
                "SELECT": frozenset(
                    {
                        "id",
                        "pact_id",
                        "pact_week_id",
                        "user_id",
                        "creditor_id",
                        "forfeit_text",
                        "created_at",
                        "settled_at",
                        "settled_by",
                    }
                ),
                "UPDATE": frozenset({"settled_at", "settled_by"}),
            }
        ),
        # The week close writes and reads 0006's columns only; 0008 scopes it to them (E6-4).
        JOBS: RoleGrant(
            column_privileges={
                privilege: frozenset(
                    {
                        "id",
                        "pact_id",
                        "pact_week_id",
                        "user_id",
                        "creditor_id",
                        "forfeit_text",
                        "created_at",
                    }
                )
                for privilege in ("SELECT", "INSERT")
            }
        ),
        # The copied forfeit text of a pact the erased user created is cleared (W10).
        ERASURE: RoleGrant(
            column_privileges={
                "SELECT": frozenset({"id", "pact_id"}),
                "UPDATE": frozenset({"forfeit_text"}),
            }
        ),
        # Not forfeit_text: the pact's free text.
        READONLY: _readonly(
            "id",
            "pact_id",
            "pact_week_id",
            "user_id",
            "creditor_id",
            "created_at",
            "currency",
            "amount_minor",
            "settled_at",
            "settled_by",
        ),
    },
    # The game projections (revision 0008, W7 wp6-projections-stats-api): rebuilt per pact by
    # the projection hook, every row derived from domain_events (AC-6.6).
    "game_facts": {
        API: RoleGrant(table_privileges=frozenset({"SELECT", "INSERT"})),
        JOBS: RoleGrant(table_privileges=frozenset({"SELECT", "INSERT"})),
        # The erased verifier's id goes, as the replay drops it with the payload's "by" (W10).
        ERASURE: RoleGrant(
            table_privileges=frozenset({"SELECT"}),
            column_privileges={"UPDATE": frozenset({"verifier_id"})},
        ),
        READONLY: RoleGrant(table_privileges=frozenset({"SELECT"})),
    },
    "xp_entries": {
        API: _api(delete=True),
        JOBS: _api(delete=True),
        ERASURE: _api(delete=True),  # rebuilt after the verifier is cleared (W10)
        READONLY: RoleGrant(table_privileges=frozenset({"SELECT"})),
    },
    "badge_awards": {
        API: _api(delete=True),
        JOBS: _api(delete=True),
        ERASURE: _api(delete=True),  # rebuilt after the verifier is cleared (W10)
        READONLY: RoleGrant(table_privileges=frozenset({"SELECT"})),
    },
    # Erasure, export and retention (revision 0010, W10 wp9-erasure-export-retention).
    "erasure_requests": {
        API: RoleGrant(table_privileges=frozenset({"SELECT", "INSERT"})),
        ERASURE: RoleGrant(
            table_privileges=frozenset({"SELECT"}),
            column_privileges={"UPDATE": frozenset({"status", "completed_at", "checked_at"})},
        ),
        READONLY: RoleGrant(table_privileges=frozenset({"SELECT"})),
    },
    "data_exports": {
        API: RoleGrant(table_privileges=frozenset({"SELECT", "INSERT"})),
        ERASURE: _DELETER,
        JOBS: RoleGrant(
            table_privileges=frozenset({"SELECT"}),
            column_privileges={"UPDATE": frozenset({"status", "delete_attempted_at"})},
        ),
        READONLY: RoleGrant(table_privileges=frozenset({"SELECT"})),
    },
    # The trust tables (revision 0009, W10 wp9-report-block-admin): no delete, no free text.
    "reports": {
        API: _api(update={"status", "closed_at", "closed_by", "outcome"}),
        READONLY: RoleGrant(table_privileges=frozenset({"SELECT"})),
    },
    "blocks": {
        API: _api(),
        READONLY: RoleGrant(table_privileges=frozenset({"SELECT"})),
    },
    "legal_holds": {
        API: _api(update={"released_at", "released_by"}),
        READONLY: RoleGrant(table_privileges=frozenset({"SELECT"})),
        # The legal-hold check before an erasure completes and before retention deletes a row
        # (revision 0010, round 4 of wp9-erasure-export-retention, union review F-M1).
        ERASURE: RoleGrant(
            column_privileges={"SELECT": frozenset({"released_at", "subject_id", "subject_kind"})}
        ),
        JOBS: RoleGrant(
            column_privileges={"SELECT": frozenset({"released_at", "subject_id", "subject_kind"})}
        ),
    },
    # Nudges and call-outs (revision 0013, W12a wp7-triggers-nudges): no update, no delete.
    "partner_nudges": {
        API: _api(),
        READONLY: RoleGrant(table_privileges=frozenset({"SELECT"})),
    },
    # The pair chat (revision 0014, W12a wp4b-pair-chat-api): no edit, no delete; the body is the
    # one free-text column and only erasure touches it.
    "timeline_items": {
        API: RoleGrant(table_privileges=frozenset({"SELECT", "INSERT"})),
        # Not body: the message text.
        READONLY: _readonly(
            "id", "seq", "pact_id", "actor_id", "kind", "ref_id", "reaction", "created_at"
        ),
        ERASURE: RoleGrant(
            column_privileges={
                "SELECT": frozenset({"actor_id", "kind"}),
                "UPDATE": frozenset({"body"}),
            }
        ),
    },
    # The moments drawn at Start (revision 0015, W12a): fire_at stays unreadable to the API and
    # to readonly (ARCHITECTURE 3); a plain INSERT needs no SELECT.
    "snap_moments": {
        API: RoleGrant(table_privileges=frozenset({"INSERT"})),
        JOBS: RoleGrant(table_privileges=frozenset({"SELECT"})),
        READONLY: _readonly(
            "id",
            "planned_session_id",
            "seq",
            "triggered_at",
            "window_ends_at",
            "delivery",
            "status",
            "missed_reason",
            "created_at",
        ),
    },
    # The stored snaps (revision 0016, W14a wp4-media-pipeline): no delete; the blob names are
    # hidden from readonly, the claim instant from the API.
    "snaps": {
        API: RoleGrant(
            table_privileges=frozenset({"INSERT"}),
            column_privileges={
                "SELECT": frozenset(
                    {
                        "id",
                        "user_id",
                        "planned_session_id",
                        "moment_id",
                        "side",
                        "status",
                        "content_type",
                        "byte_size",
                        "upload_blob",
                        "display_blob",
                        "thumb_blob",
                        "attempts",
                        "failure_code",
                        "created_at",
                        "upload_expires_at",
                        "uploaded_at",
                        "ready_at",
                        "expired_at",
                    }
                ),
                "UPDATE": frozenset(
                    {"status", "byte_size", "uploaded_at", "failure_code", "upload_blob"}
                ),
            },
        ),
        JOBS: RoleGrant(
            table_privileges=frozenset({"SELECT"}),
            column_privileges={
                "UPDATE": frozenset(
                    {
                        "status",
                        "attempts",
                        "claimed_at",
                        "failure_code",
                        "display_blob",
                        "thumb_blob",
                        "upload_blob",
                        "ready_at",
                        "expired_at",
                    }
                )
            },
        ),
        ERASURE: RoleGrant(
            column_privileges={
                "SELECT": frozenset({"user_id"}),
                "UPDATE": frozenset(
                    {
                        "status",
                        "byte_size",
                        "upload_blob",
                        "display_blob",
                        "thumb_blob",
                        "failure_code",
                    }
                ),
            }
        ),
        READONLY: _readonly(
            "id",
            "user_id",
            "planned_session_id",
            "moment_id",
            "side",
            "status",
            "content_type",
            "byte_size",
            "attempts",
            "failure_code",
            "claimed_at",
            "created_at",
            "upload_expires_at",
            "uploaded_at",
            "ready_at",
            "expired_at",
        ),
    },
}
