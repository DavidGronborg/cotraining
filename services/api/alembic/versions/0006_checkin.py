"""checkin: the manual check-in's session columns, the week close and forfeit entries.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-27

Expand only (W7, wp5-manual-checkin-api; cotraining-D8): nullable or defaulted columns on two
tables of 0005, one new table, their constraints and grants. Nothing else of revisions 0001 to
0005 is touched. The downgrade revokes the new column grants, drops the new table and drops the
added constraints and columns, leaving 0005's schema as it was.

- ``planned_sessions`` gains the session machine's progress (``started_at``, ``ended_at``,
  ``missed_at``, ``missed_reason``, ``reproof_count``), the check-in's mode and snap count
  (``check_in_mode`` is ``manual`` for cotraining-D8's check-in with ``snap_count`` 0; W13's
  camera loop widens ``ck_planned_sessions_mode`` in its own revision), the verdict
  (``verdict_source`` ``partner`` or ``auto``, ``verified_by`` NULL for the automatic approval,
  ``verified_at``) and the dispute (``dispute_reason``, the partner's text, ``disputed_at``).
- ``pact_weeks`` gains ``closed_at`` and ``streak_after`` (the pact's streak once this week
  closed): set together when the week becomes ``succeeded`` or ``failed``.
- ``forfeit_entries``: one row per member who missed target in a closed week (AC-5.8), with the
  pact's forfeit text copied and the other member as creditor. UNIQUE per week and member.

``ct_api`` (the member commands) and ``ct_jobs`` (the tick's check-in steps) update the session
status and the new session columns. ``ct_jobs`` also updates a week's ``closed_at`` and
``streak_after``, reads ``pacts.forfeit_text`` (copied at week close; the planning statements
read it too) and reads and inserts forfeit entries. ``ct_readonly`` reads every new column except
the free text: ``planned_sessions.dispute_reason`` and ``forfeit_entries.forfeit_text``.
``ct_erasure`` gets nothing.

Frozen history: role names and grants are literals, never imported from ``cotraining`` (W2
decision 8); ``cotraining.adapters.db.grants`` declares the same matrix for the head, and
``tests/db/test_grants.py`` compares the two. Adding columns to a table ``ct_owner`` owns needs no
ownership change (the hosted admin acts as ``ct_owner`` through 0001's INHERIT grant); for the one
ownership change, of ``forfeit_entries``, a non-superuser admin grants ``ct_owner`` CREATE on
``public`` and revokes it after, as revisions 0001 to 0005 do (W4 hosting round 2 decisions 13 to
15).
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0006"
down_revision: str | Sequence[str] | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES: tuple[str, ...] = ("forfeit_entries",)

_EXPAND: tuple[str, ...] = (
    """
    ALTER TABLE planned_sessions
        ADD COLUMN started_at timestamptz NULL,
        ADD COLUMN ended_at timestamptz NULL,
        ADD COLUMN missed_at timestamptz NULL,
        ADD COLUMN missed_reason text NULL,
        ADD COLUMN reproof_count integer NOT NULL DEFAULT 0,
        ADD COLUMN check_in_mode text NULL,
        ADD COLUMN snap_count integer NOT NULL DEFAULT 0,
        ADD COLUMN verdict_source text NULL,
        ADD COLUMN verified_by uuid NULL REFERENCES users (id),
        ADD COLUMN verified_at timestamptz NULL,
        ADD COLUMN dispute_reason text NULL,
        ADD COLUMN disputed_at timestamptz NULL,
        ADD CONSTRAINT ck_planned_sessions_mode
            CHECK (check_in_mode IS NULL OR check_in_mode IN ('manual')),
        ADD CONSTRAINT ck_planned_sessions_counts
            CHECK (snap_count >= 0 AND reproof_count >= 0),
        ADD CONSTRAINT ck_planned_sessions_missed_reason CHECK (missed_reason IS NULL
            OR missed_reason IN ('below_minimum', 'day_ended', 'disputed_again',
                'dispute_expired')),
        ADD CONSTRAINT ck_planned_sessions_missed
            CHECK ((missed_at IS NULL) = (missed_reason IS NULL)),
        ADD CONSTRAINT ck_planned_sessions_verdict CHECK (
            (verdict_source IS NULL OR verdict_source IN ('partner', 'auto'))
            AND (verdict_source IS NULL) = (verified_at IS NULL)
            AND (verified_by IS NULL
                OR (verdict_source IS NOT NULL AND verdict_source = 'partner'))
        )
    """,
    """
    ALTER TABLE pact_weeks
        ADD COLUMN closed_at timestamptz NULL,
        ADD COLUMN streak_after integer NULL,
        ADD CONSTRAINT ck_pact_weeks_closed CHECK (
            (status IN ('succeeded', 'failed')) = (closed_at IS NOT NULL)
            AND (closed_at IS NULL) = (streak_after IS NULL)
            AND (streak_after IS NULL OR streak_after >= 0)
        )
    """,
    """
    CREATE TABLE forfeit_entries (
        id uuid PRIMARY KEY,
        pact_id uuid NOT NULL REFERENCES pacts (id),
        pact_week_id uuid NOT NULL REFERENCES pact_weeks (id),
        user_id uuid NOT NULL REFERENCES users (id),
        creditor_id uuid NULL REFERENCES users (id),
        forfeit_text text NULL,
        created_at timestamptz NOT NULL,
        CONSTRAINT uq_forfeit_entries_week_member UNIQUE (pact_week_id, user_id)
    )
    """,
)

_SESSION_UPDATE_COLUMNS = (
    "check_in_mode, disputed_at, dispute_reason, ended_at, missed_at, missed_reason, "
    "reproof_count, snap_count, started_at, status, verdict_source, verified_at, verified_by"
)

_GRANTS: tuple[str, ...] = (
    # ct_api: the owner's start and end, the partner's approve and dispute.
    f"GRANT UPDATE ({_SESSION_UPDATE_COLUMNS}) ON planned_sessions TO ct_api",
    # ct_jobs: the tick's auto-end, expire-dispute, mark-missed, auto-approve and week close.
    f"GRANT UPDATE ({_SESSION_UPDATE_COLUMNS}) ON planned_sessions TO ct_jobs",
    "GRANT UPDATE (closed_at, streak_after) ON pact_weeks TO ct_jobs",
    "GRANT SELECT (forfeit_text) ON pacts TO ct_jobs",
    "GRANT SELECT, INSERT ON forfeit_entries TO ct_jobs",
    # ct_readonly: everything new but the free text (dispute_reason, forfeit_text).
    "GRANT SELECT (check_in_mode, disputed_at, ended_at, missed_at, missed_reason, "
    "reproof_count, snap_count, started_at, verdict_source, verified_at, verified_by) "
    "ON planned_sessions TO ct_readonly",
    "GRANT SELECT (closed_at, streak_after) ON pact_weeks TO ct_readonly",
    "GRANT SELECT (created_at, creditor_id, id, pact_id, pact_week_id, user_id) "
    "ON forfeit_entries TO ct_readonly",
)

_REVOKES: tuple[str, ...] = (
    f"REVOKE UPDATE ({_SESSION_UPDATE_COLUMNS}) ON planned_sessions FROM ct_api",
    f"REVOKE UPDATE ({_SESSION_UPDATE_COLUMNS}) ON planned_sessions FROM ct_jobs",
    "REVOKE UPDATE (closed_at, streak_after) ON pact_weeks FROM ct_jobs",
    "REVOKE SELECT (forfeit_text) ON pacts FROM ct_jobs",
)

_CONTRACT: tuple[str, ...] = (
    """
    ALTER TABLE pact_weeks
        DROP CONSTRAINT IF EXISTS ck_pact_weeks_closed,
        DROP COLUMN IF EXISTS streak_after,
        DROP COLUMN IF EXISTS closed_at
    """,
    """
    ALTER TABLE planned_sessions
        DROP CONSTRAINT IF EXISTS ck_planned_sessions_verdict,
        DROP CONSTRAINT IF EXISTS ck_planned_sessions_missed,
        DROP CONSTRAINT IF EXISTS ck_planned_sessions_missed_reason,
        DROP CONSTRAINT IF EXISTS ck_planned_sessions_counts,
        DROP CONSTRAINT IF EXISTS ck_planned_sessions_mode,
        DROP COLUMN IF EXISTS disputed_at,
        DROP COLUMN IF EXISTS dispute_reason,
        DROP COLUMN IF EXISTS verified_at,
        DROP COLUMN IF EXISTS verified_by,
        DROP COLUMN IF EXISTS verdict_source,
        DROP COLUMN IF EXISTS snap_count,
        DROP COLUMN IF EXISTS check_in_mode,
        DROP COLUMN IF EXISTS reproof_count,
        DROP COLUMN IF EXISTS missed_reason,
        DROP COLUMN IF EXISTS missed_at,
        DROP COLUMN IF EXISTS ended_at,
        DROP COLUMN IF EXISTS started_at
    """,
)

# Temporary, for a non-superuser admin only: ct_owner needs CREATE on the schema to become an owner.
# Literals, not imported from 0001 to 0005 (frozen history).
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
    for statement in _REVOKES:
        op.execute(statement)
    for table in reversed(TABLES):
        op.execute(f"DROP TABLE IF EXISTS {table}")
    for statement in _CONTRACT:
        op.execute(statement)
