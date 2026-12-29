"""erasure, export and retention: the erasure request, the data export and their grants.

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-28

Expand only (W10, wp9-erasure-export-retention; SPEC AC-9.2, AC-9.3, ADR-05): two nullable
columns on ``users``, two new tables, one function and the grants that let ``ct_erasure`` run the
deletion step, ``ct_api`` record a request and an export, and ``ct_jobs`` run the retention steps.
Nothing of revisions 0001 to 0009 is changed beyond added grants.

- ``users`` gains ``erasure_requested_at`` (``DELETE /v1/me``: sign-in and refresh refuse the user
  from then on) and ``erased_at`` (the completion step ran).
- ``erasure_requests``: one row per request, ``open``, ``held`` (a legal hold defers it) or
  ``done``; at most one not ``done`` per user. ``checked_at`` is when a beat last looked at a
  request it did not complete (held, or blocked by an open pact): the batch takes the request
  looked at longest ago first, so no group of waiting requests starves the rest (rework round
  2). It stores no tombstone id, so nothing links the anonymised events back to the user row.
- ``data_exports``: one row per export zip, ``ready`` until retention removes the file, then
  ``expired``; ``sink_key`` names the file in the export sink. ``delete_attempted_at`` is when
  retention last failed to delete the file: the retention batch takes untried rows first, so
  files whose delete keeps failing cannot fill it for good (rework round 3, F-m9).
- ``ct_export_events(p_actor)``: the given actor's events, ``SECURITY DEFINER`` and owned by
  ``ct_owner``, executable by ``ct_api`` only. The export reads the user's own events through it,
  so ``ct_api`` keeps no SELECT on ``domain_events`` (W10 decision 3).

``ct_erasure`` (the deletion step only, ARCHITECTURE 5) gains INSERT on the event content columns
(it writes ``user_erased``) and exactly the reads, updates and deletes the step needs: delete the
user's identities, tokens, devices, magic links, exports, outbox rows and unaccepted invites; clear
the user's names, a session's label, tags and dispute text, and the forfeit text of a pact the user
created; read whether the user still sits in a pact that has not ended (``pacts.status``,
``pact_members.left_at``: completion waits until none is open, rework round 2); null
``game_facts.verifier_id`` and rebuild the XP and badges that changes, as the projection hook
does. ``ct_api`` gains the request and export tables and the
function. ``ct_jobs`` gains DELETE on the four tables retention prunes and UPDATE on the export's
status and failed delete attempt.
``ct_readonly`` reads the two new tables and columns.

On revision 0009's trust tables (W10, wp9-report-block-admin: reports, blocks, legal holds), which
0009 left to ``ct_api`` and ``ct_readonly``: ``ct_erasure`` and ``ct_jobs`` each gain SELECT on
``legal_holds (released_at, subject_id, subject_kind)``, the three columns the legal-hold check
reads before an erasure completes and before retention deletes a row (round 4, union review F-M1),
and nothing on ``reports`` or ``blocks``: erasure keeps their user keys as pseudonyms of the user
row, which keeps no personal column (``cotraining.app.erasure.model.PERSONAL_DATA_MAP``).

The downgrade revokes those grants, drops the function and the two tables and drops the two
columns. It refuses while a user is erased or a request is not ``done``: an erased account cannot
be un-erased, and dropping ``erased_at`` would make an anonymised row look like a live one
(recovery path: docs/DECISIONS.md, W10 decisions, item 9).

Frozen history: role names and grants are literals, never imported from ``cotraining`` (W2
decision 8); ``cotraining.adapters.db.grants`` declares the same matrix for the head, and
``tests/db/test_grants.py`` compares the two. For the ownership change of the two tables and the
function a non-superuser admin grants ``ct_owner`` CREATE on ``public`` and revokes it after, as
revisions 0001 to 0006, 0008 and 0009 do. This revision revises 0009, the reports, blocks and
legal holds of slice wp9-report-block-admin (round 4; W10 decision 8).
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0010"
down_revision: str | Sequence[str] | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES: tuple[str, ...] = ("erasure_requests", "data_exports")

_EXPAND: tuple[str, ...] = (
    """
    ALTER TABLE users
        ADD COLUMN erasure_requested_at timestamptz NULL,
        ADD COLUMN erased_at timestamptz NULL
    """,
    """
    CREATE TABLE erasure_requests (
        id uuid PRIMARY KEY,
        user_id uuid NOT NULL REFERENCES users (id),
        requested_at timestamptz NOT NULL,
        due_at timestamptz NOT NULL,
        status text NOT NULL,
        completed_at timestamptz NULL,
        checked_at timestamptz NULL,
        CONSTRAINT ck_erasure_requests_status CHECK (status IN ('open', 'held', 'done')),
        CONSTRAINT ck_erasure_requests_done CHECK ((status = 'done') = (completed_at IS NOT NULL))
    )
    """,
    "CREATE UNIQUE INDEX ux_erasure_requests_open ON erasure_requests (user_id) "
    "WHERE status <> 'done'",
    """
    CREATE TABLE data_exports (
        id uuid PRIMARY KEY,
        user_id uuid NOT NULL REFERENCES users (id),
        status text NOT NULL,
        created_at timestamptz NOT NULL,
        expires_at timestamptz NOT NULL,
        size_bytes integer NOT NULL,
        sink_key text NOT NULL,
        delete_attempted_at timestamptz,
        CONSTRAINT ck_data_exports_status CHECK (status IN ('ready', 'expired')),
        CONSTRAINT ck_data_exports_size CHECK (size_bytes >= 0)
    )
    """,
    "CREATE INDEX ix_data_exports_user_id ON data_exports (user_id)",
    """
    CREATE FUNCTION ct_export_events(p_actor uuid)
    RETURNS TABLE (seq bigint, pact_id uuid, type text, payload jsonb, occurred_at timestamptz)
    LANGUAGE sql STABLE SECURITY DEFINER
    SET search_path = pg_catalog, public
    AS $fn$
        SELECT e.seq, e.pact_id, e.type, e.payload, e.occurred_at
        FROM public.domain_events e
        WHERE e.actor_id = p_actor
        ORDER BY e.seq
    $fn$
    """,
)

_GRANTS: tuple[str, ...] = (
    # ct_erasure: the deletion step (ADR-05), and nothing else.
    "GRANT INSERT (actor_id, occurred_at, pact_id, payload, type) ON domain_events TO ct_erasure",
    "GRANT SELECT (display_name, email, erased_at, erasure_requested_at, id) ON users "
    "TO ct_erasure",
    "GRANT UPDATE (display_name, email, erased_at) ON users TO ct_erasure",
    "GRANT SELECT, DELETE ON auth_identities TO ct_erasure",
    "GRANT SELECT, DELETE ON refresh_tokens TO ct_erasure",
    "GRANT SELECT, DELETE ON magic_links TO ct_erasure",
    "GRANT SELECT, DELETE ON devices TO ct_erasure",
    "GRANT SELECT, DELETE ON data_exports TO ct_erasure",
    "GRANT SELECT (accepted_by, id, issued_by) ON invites TO ct_erasure",
    "GRANT DELETE ON invites TO ct_erasure",
    "GRANT SELECT (left_at, pact_id, user_id) ON pact_members TO ct_erasure",
    "GRANT SELECT (created_by, id, status) ON pacts TO ct_erasure",
    "GRANT UPDATE (forfeit_text) ON pacts TO ct_erasure",
    "GRANT SELECT (id, pact_id) ON pact_weeks TO ct_erasure",
    "GRANT SELECT (id, pact_week_id, user_id) ON planned_sessions TO ct_erasure",
    "GRANT UPDATE (dispute_reason, label, tags) ON planned_sessions TO ct_erasure",
    "GRANT SELECT (id, pact_id) ON forfeit_entries TO ct_erasure",
    "GRANT UPDATE (forfeit_text) ON forfeit_entries TO ct_erasure",
    "GRANT SELECT (id, payload, user_id) ON notification_outbox TO ct_erasure",
    "GRANT DELETE ON notification_outbox TO ct_erasure",
    # The cleared verifier changes XP and badges: the step rebuilds them as the hook does.
    "GRANT SELECT ON game_facts TO ct_erasure",
    "GRANT UPDATE (verifier_id) ON game_facts TO ct_erasure",
    "GRANT SELECT, INSERT, DELETE ON xp_entries TO ct_erasure",
    "GRANT SELECT, INSERT, DELETE ON badge_awards TO ct_erasure",
    "GRANT SELECT ON erasure_requests TO ct_erasure",
    "GRANT UPDATE (checked_at, completed_at, status) ON erasure_requests TO ct_erasure",
    # ct_api: the request and the export; the user's events only through the function.
    "GRANT UPDATE (erasure_requested_at) ON users TO ct_api",
    "GRANT SELECT, INSERT ON erasure_requests TO ct_api",
    "GRANT SELECT, INSERT ON data_exports TO ct_api",
    "GRANT EXECUTE ON FUNCTION ct_export_events(uuid) TO ct_api",
    # ct_jobs: retention deletes expired credentials, stale invites and delivered pushes, and
    # marks an export expired once its file is gone.
    "GRANT SELECT (family_expires_at, id, user_id) ON refresh_tokens TO ct_jobs",
    "GRANT DELETE ON refresh_tokens TO ct_jobs",
    "GRANT SELECT (expires_at, id) ON magic_links TO ct_jobs",
    "GRANT DELETE ON magic_links TO ct_jobs",
    "GRANT SELECT (accepted_by, expires_at, id, issued_by) ON invites TO ct_jobs",
    "GRANT DELETE ON invites TO ct_jobs",
    "GRANT DELETE ON notification_outbox TO ct_jobs",
    "GRANT SELECT ON data_exports TO ct_jobs",
    "GRANT UPDATE (status, delete_attempted_at) ON data_exports TO ct_jobs",
    # The legal-hold check (round 4, F-M1): three columns of 0009's holds, nothing of reports or
    # blocks.
    "GRANT SELECT (released_at, subject_id, subject_kind) ON legal_holds TO ct_erasure",
    "GRANT SELECT (released_at, subject_id, subject_kind) ON legal_holds TO ct_jobs",
    # ct_readonly: the new tables and columns.
    "GRANT SELECT ON erasure_requests TO ct_readonly",
    "GRANT SELECT ON data_exports TO ct_readonly",
    "GRANT SELECT (erased_at, erasure_requested_at) ON users TO ct_readonly",
)

_REVOKES: tuple[str, ...] = (
    "REVOKE SELECT (released_at, subject_id, subject_kind) ON legal_holds FROM ct_erasure",
    "REVOKE SELECT (released_at, subject_id, subject_kind) ON legal_holds FROM ct_jobs",
    "REVOKE INSERT (actor_id, occurred_at, pact_id, payload, type) ON domain_events "
    "FROM ct_erasure",
    "REVOKE SELECT (display_name, email, erased_at, erasure_requested_at, id) ON users "
    "FROM ct_erasure",
    "REVOKE UPDATE (display_name, email, erased_at) ON users FROM ct_erasure",
    "REVOKE SELECT, DELETE ON auth_identities FROM ct_erasure",
    "REVOKE SELECT, DELETE ON refresh_tokens FROM ct_erasure",
    "REVOKE SELECT, DELETE ON magic_links FROM ct_erasure",
    "REVOKE SELECT, DELETE ON devices FROM ct_erasure",
    "REVOKE SELECT (accepted_by, id, issued_by) ON invites FROM ct_erasure",
    "REVOKE DELETE ON invites FROM ct_erasure",
    "REVOKE SELECT (left_at, pact_id, user_id) ON pact_members FROM ct_erasure",
    "REVOKE SELECT (created_by, id, status) ON pacts FROM ct_erasure",
    "REVOKE UPDATE (forfeit_text) ON pacts FROM ct_erasure",
    "REVOKE SELECT (id, pact_id) ON pact_weeks FROM ct_erasure",
    "REVOKE SELECT (id, pact_week_id, user_id) ON planned_sessions FROM ct_erasure",
    "REVOKE UPDATE (dispute_reason, label, tags) ON planned_sessions FROM ct_erasure",
    "REVOKE SELECT (id, pact_id) ON forfeit_entries FROM ct_erasure",
    "REVOKE UPDATE (forfeit_text) ON forfeit_entries FROM ct_erasure",
    "REVOKE SELECT (id, payload, user_id) ON notification_outbox FROM ct_erasure",
    "REVOKE DELETE ON notification_outbox FROM ct_erasure",
    "REVOKE SELECT ON game_facts FROM ct_erasure",
    "REVOKE UPDATE (verifier_id) ON game_facts FROM ct_erasure",
    "REVOKE SELECT, INSERT, DELETE ON xp_entries FROM ct_erasure",
    "REVOKE SELECT, INSERT, DELETE ON badge_awards FROM ct_erasure",
    "REVOKE UPDATE (erasure_requested_at) ON users FROM ct_api",
    "REVOKE SELECT (family_expires_at, id, user_id) ON refresh_tokens FROM ct_jobs",
    "REVOKE DELETE ON refresh_tokens FROM ct_jobs",
    "REVOKE SELECT (expires_at, id) ON magic_links FROM ct_jobs",
    "REVOKE DELETE ON magic_links FROM ct_jobs",
    "REVOKE SELECT (accepted_by, expires_at, id, issued_by) ON invites FROM ct_jobs",
    "REVOKE DELETE ON invites FROM ct_jobs",
    "REVOKE DELETE ON notification_outbox FROM ct_jobs",
    "REVOKE SELECT (erased_at, erasure_requested_at) ON users FROM ct_readonly",
)

_CONTRACT: tuple[str, ...] = (
    "DROP FUNCTION IF EXISTS ct_export_events(uuid)",
    "DROP TABLE IF EXISTS data_exports",
    "DROP TABLE IF EXISTS erasure_requests",
    """
    ALTER TABLE users
        DROP COLUMN IF EXISTS erased_at,
        DROP COLUMN IF EXISTS erasure_requested_at
    """,
)

# The downgrade's guard: an erasure is not undone, and an open request would be lost.
_REFUSE_WITH_ERASURES = """
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM users WHERE erased_at IS NOT NULL OR erasure_requested_at IS NOT NULL)
       OR EXISTS (SELECT 1 FROM erasure_requests WHERE status <> 'done') THEN
        RAISE EXCEPTION 'erased users or open erasure requests exist: see docs/DECISIONS.md W10 '
            'item 9 before downgrading 0010';
    END IF;
END $$
"""

# Temporary, for a non-superuser admin only: ct_owner needs CREATE on the schema to become an owner.
# Literals, not imported from 0001 to 0008 (frozen history).
_SCHEMA_CREATE_GRANT = """
DO $$
BEGIN
    IF NOT (SELECT rolsuper FROM pg_roles WHERE rolname = current_user) THEN
        GRANT CREATE ON SCHEMA public TO ct_owner;
    END IF;
END $$
"""
_SCHEMA_CREATE_REVOKE = """
DO $$
BEGIN
    IF NOT (SELECT rolsuper FROM pg_roles WHERE rolname = current_user) THEN
        REVOKE CREATE ON SCHEMA public FROM ct_owner;
    END IF;
END $$
"""


def upgrade() -> None:
    for statement in _EXPAND:
        op.execute(statement)
    op.execute(_SCHEMA_CREATE_GRANT)
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} OWNER TO ct_owner")
        op.execute(f"REVOKE ALL ON {table} FROM PUBLIC")
    op.execute("ALTER FUNCTION ct_export_events(uuid) OWNER TO ct_owner")
    op.execute(_SCHEMA_CREATE_REVOKE)
    op.execute("REVOKE ALL ON FUNCTION ct_export_events(uuid) FROM PUBLIC")
    for statement in _GRANTS:
        op.execute(statement)


def downgrade() -> None:
    op.execute(_REFUSE_WITH_ERASURES)
    for statement in _REVOKES:
        op.execute(statement)
    for statement in _CONTRACT:
        op.execute(statement)
