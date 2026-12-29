"""reports, blocks and legal holds (AC-9.1, ARCHITECTURE 6).

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-28

Expand only (W10, wp9-report-block-admin; SPEC E9-1, AC-9.1): three new tables, their grants, and
one widened CHECK on ``planned_sessions``. Nothing else of revisions 0001 to 0008 is touched.

- ``reports``: one row per report a member files. ``target_kind`` is a closed list that a later
  revision widens (``snap``, ``chat_message`` after the WP4 gate, D6); ``reason``, ``status`` and
  ``outcome`` are closed code lists. There is no free-text column (THREAT-MODEL T13). ``due_at``
  is the 24-hour review target (``report_review_hours``). One open report per reporter, target
  and reason (``ux_reports_open_target``); the admin queue reads by ``(status, due_at)``.
- ``blocks``: who blocked whom, from which pact. One row per ordered pair.
- ``legal_holds``: a freeze placed by an admin from a report, keyed by subject (today the
  report's target; a media asset after the WP4 gate), so the retention job of a later slice can
  check by ``subject_id`` without knowing reports. At most one active hold per subject; a release
  keeps the row (``released_at``, ``released_by``), so the history stays.
- ``ck_planned_sessions_missed_reason`` gains ``pact_ended``: a block ends a live session of the
  pact it ends (``EndForPact``).

``ct_api`` reads and inserts the three tables, updates only a report's close columns and a hold's
release columns, and deletes nothing. ``ct_readonly`` reads the three tables. ``ct_jobs`` and
``ct_erasure`` get nothing (the erasure of reports belongs to wp9-erasure-export-retention).

Frozen history: role names and grants are literals, never imported from ``cotraining`` (W2
decision 8); ``cotraining.adapters.db.grants`` declares the same matrix for the head, and
``tests/db/test_grants.py`` compares the two. For the ownership change of the three tables a
non-superuser admin grants ``ct_owner`` CREATE on ``public`` and revokes it after, as 0008 does.

Downgrade recovery path: the downgrade refuses while any row exists in the three tables, or any
session is missed with ``pact_ended``: a report, a block and a hold are user state that no replay
rebuilds, and restoring 0006's CHECK fails on a ``pact_ended`` row. To downgrade with rows present,
export them and delete them by hand first (a destructive step for a human, never this revision).
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0009"
down_revision: str | Sequence[str] | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES: tuple[str, ...] = ("reports", "blocks", "legal_holds")

_EXPAND: tuple[str, ...] = (
    """
    CREATE TABLE reports (
        id uuid PRIMARY KEY,
        reporter_id uuid NOT NULL REFERENCES users (id),
        target_kind text NOT NULL,
        target_id uuid NOT NULL,
        pact_id uuid NULL REFERENCES pacts (id),
        reason text NOT NULL,
        status text NOT NULL DEFAULT 'open',
        created_at timestamptz NOT NULL,
        due_at timestamptz NOT NULL,
        closed_at timestamptz NULL,
        closed_by uuid NULL REFERENCES users (id),
        outcome text NULL,
        CONSTRAINT ck_reports_target_kind CHECK (target_kind IN ('profile', 'session')),
        CONSTRAINT ck_reports_reason CHECK (reason IN ('harassment', 'unsafe', 'other')),
        CONSTRAINT ck_reports_status CHECK (status IN ('open', 'closed')),
        CONSTRAINT ck_reports_outcome CHECK (outcome IS NULL
            OR outcome IN ('no_action', 'action_taken')),
        CONSTRAINT ck_reports_due CHECK (due_at >= created_at),
        CONSTRAINT ck_reports_closed CHECK (
            (status = 'closed') = (closed_at IS NOT NULL)
            AND (closed_at IS NULL) = (closed_by IS NULL)
            AND (closed_at IS NULL) = (outcome IS NULL)
        )
    )
    """,
    # One open report per reporter, target and reason: a second reason is its own row, the same
    # reason again is the first one's receipt (W10 decision 3, rework round 2).
    "CREATE UNIQUE INDEX ux_reports_open_target "
    "ON reports (reporter_id, target_kind, target_id, reason) WHERE status = 'open'",
    "CREATE INDEX ix_reports_queue ON reports (status, due_at)",
    """
    CREATE TABLE blocks (
        blocker_id uuid NOT NULL REFERENCES users (id),
        blocked_id uuid NOT NULL REFERENCES users (id),
        pact_id uuid NOT NULL REFERENCES pacts (id),
        created_at timestamptz NOT NULL,
        CONSTRAINT pk_blocks PRIMARY KEY (blocker_id, blocked_id),
        CONSTRAINT ck_blocks_not_self CHECK (blocker_id <> blocked_id)
    )
    """,
    "CREATE INDEX ix_blocks_blocked ON blocks (blocked_id)",
    """
    CREATE TABLE legal_holds (
        id uuid PRIMARY KEY,
        report_id uuid NOT NULL REFERENCES reports (id),
        subject_kind text NOT NULL,
        subject_id uuid NOT NULL,
        placed_by uuid NOT NULL REFERENCES users (id),
        placed_at timestamptz NOT NULL,
        released_at timestamptz NULL,
        released_by uuid NULL REFERENCES users (id),
        CONSTRAINT ck_legal_holds_subject_kind CHECK (subject_kind IN ('report_target')),
        CONSTRAINT ck_legal_holds_released CHECK ((released_at IS NULL) = (released_by IS NULL))
    )
    """,
    "CREATE UNIQUE INDEX ux_legal_holds_active ON legal_holds (subject_kind, subject_id) "
    "WHERE released_at IS NULL",
    # A block ends a live session of the pact it ends (EndForPact, W10).
    "ALTER TABLE planned_sessions DROP CONSTRAINT ck_planned_sessions_missed_reason",
    "ALTER TABLE planned_sessions ADD CONSTRAINT ck_planned_sessions_missed_reason "
    "CHECK (missed_reason IS NULL OR missed_reason IN ('below_minimum', 'day_ended', "
    "'disputed_again', 'dispute_expired', 'pact_ended'))",
)

_GRANTS: tuple[str, ...] = (
    "GRANT SELECT, INSERT ON reports TO ct_api",
    "GRANT UPDATE (status, closed_at, closed_by, outcome) ON reports TO ct_api",
    "GRANT SELECT, INSERT ON blocks TO ct_api",
    "GRANT SELECT, INSERT ON legal_holds TO ct_api",
    "GRANT UPDATE (released_at, released_by) ON legal_holds TO ct_api",
    "GRANT SELECT ON reports TO ct_readonly",
    "GRANT SELECT ON blocks TO ct_readonly",
    "GRANT SELECT ON legal_holds TO ct_readonly",
)

_REVOKES: tuple[str, ...] = (
    "REVOKE UPDATE (status, closed_at, closed_by, outcome) ON reports FROM ct_api",
    "REVOKE UPDATE (released_at, released_by) ON legal_holds FROM ct_api",
)

_CONTRACT: tuple[str, ...] = (
    "ALTER TABLE planned_sessions DROP CONSTRAINT IF EXISTS ck_planned_sessions_missed_reason",
    "ALTER TABLE planned_sessions ADD CONSTRAINT ck_planned_sessions_missed_reason "
    "CHECK (missed_reason IS NULL OR missed_reason IN ('below_minimum', 'day_ended', "
    "'disputed_again', 'dispute_expired'))",
)

# The downgrade's guard: reports, blocks and holds are user state no replay rebuilds, and 0006's
# CHECK cannot hold a pact_ended session.
_REFUSE_WITH_ROWS = """
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM reports) OR EXISTS (SELECT 1 FROM blocks)
        OR EXISTS (SELECT 1 FROM legal_holds)
        OR EXISTS (SELECT 1 FROM planned_sessions WHERE missed_reason = 'pact_ended') THEN
        RAISE EXCEPTION 'reports, blocks, legal holds or pact_ended sessions exist: '
            'export and delete them before downgrading 0009';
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
    op.execute(_SCHEMA_CREATE_REVOKE)
    for statement in _GRANTS:
        op.execute(statement)


def downgrade() -> None:
    op.execute(_REFUSE_WITH_ROWS)
    for statement in _REVOKES:
        op.execute(statement)
    for table in reversed(TABLES):
        op.execute(f"DROP TABLE IF EXISTS {table}")
    for statement in _CONTRACT:
        op.execute(statement)
