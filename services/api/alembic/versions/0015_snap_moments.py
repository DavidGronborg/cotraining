"""snap moments: the moments drawn at Start, and the Start's planned length.

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-30

Expand only (W12a, wp4-session-start-draw; SPEC AC-4.5, AC-4.6, SPEC data model; ARCHITECTURE 3;
cotraining-D10): one nullable column on ``planned_sessions``, a widened mode CHECK, one new table
and their grants. Nothing else of revisions 0001 to 0014 is changed beyond added grants.

- ``planned_sessions`` gains ``planned_minutes``, the length the owner's Start asks for (AC-4.5),
  NULL for a manual Start, and ``ck_planned_sessions_mode`` accepts ``camera``: a Start that drew
  moments (revision 0006 accepted ``manual`` only and left the widening to a later revision).
- ``snap_moments``: one row per moment drawn at Start (SPEC data model): ``seq`` from 1 per
  session, ``fire_at`` the secret instant, the trigger and window columns the moment job fills
  later, ``delivery`` (``foreground_auto`` or ``prompt``), ``status`` (``scheduled`` at Start, then
  ``triggered``, ``captured`` or ``missed``) and ``missed_reason``. UNIQUE per session and ``seq``.
  No index on ``(status, fire_at)``: the moment job's slice owns its access path.

``fire_at`` is secret before it triggers (ADR-01, PATTERNS): ``ct_api`` gets INSERT on
``snap_moments`` and nothing else there, so the API that answers the client cannot read a moment,
its time or how many exist (a plain INSERT, its foreign key and its unique key need no SELECT);
``ct_jobs`` reads the table, ``fire_at`` included, for the moment job; ``ct_readonly`` reads every
column except ``fire_at``; ``ct_erasure`` gets nothing (no user key, no free text). ``ct_api`` and
``ct_jobs`` update ``planned_sessions.planned_minutes`` with the other check-in columns (the tick's
steps write the session row back whole) and ``ct_readonly`` reads it.

The downgrade revokes the grants and drops the table, then relabels every ``camera`` session
``manual`` before it restores 0006's mode CHECK, and drops ``planned_minutes``. Recovery path: a
session started with a draw becomes a manual-labelled one and its moments are lost; before the
WP4 gate (D6) every such row is synthetic.

Frozen history: role names and grants are literals, never imported from ``cotraining`` (W2
decision 8); ``cotraining.adapters.db.grants`` declares the same matrix for the head, and
``tests/db/test_grants.py`` compares the two. For the ownership change of the new table a
non-superuser admin grants ``ct_owner`` CREATE on ``public`` and revokes it after, as revisions
0001 to 0006 and 0008 to 0010 do. This revision revises 0014 (W12a wp4b-pair-chat-api, landed
fc3248e), which sits on 0013 (wp7-triggers-nudges, 67bdffe) on 0012 (wp5-miss-rescue-weekclose):
round 3 re-pointed it from 0012 as W12a decision 10 says the later lander does.
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0015"
down_revision: str | Sequence[str] | None = "0014"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES: tuple[str, ...] = ("snap_moments",)

_EXPAND: tuple[str, ...] = (
    """
    ALTER TABLE planned_sessions
        ADD COLUMN planned_minutes integer NULL,
        ADD CONSTRAINT ck_planned_sessions_planned_minutes
            CHECK (planned_minutes IS NULL OR planned_minutes > 0),
        DROP CONSTRAINT ck_planned_sessions_mode,
        ADD CONSTRAINT ck_planned_sessions_mode
            CHECK (check_in_mode IS NULL OR check_in_mode IN ('manual', 'camera'))
    """,
    """
    CREATE TABLE snap_moments (
        id uuid PRIMARY KEY,
        planned_session_id uuid NOT NULL REFERENCES planned_sessions (id),
        seq smallint NOT NULL,
        fire_at timestamptz NOT NULL,
        triggered_at timestamptz NULL,
        window_ends_at timestamptz NULL,
        delivery text NULL,
        status text NOT NULL DEFAULT 'scheduled',
        missed_reason text NULL,
        created_at timestamptz NOT NULL,
        CONSTRAINT ck_snap_moments_seq CHECK (seq >= 1),
        CONSTRAINT ck_snap_moments_delivery
            CHECK (delivery IS NULL OR delivery IN ('foreground_auto', 'prompt')),
        CONSTRAINT ck_snap_moments_status
            CHECK (status IN ('scheduled', 'triggered', 'captured', 'missed')),
        CONSTRAINT ck_snap_moments_missed_reason CHECK (missed_reason IS NULL
            OR missed_reason IN ('window_expired', 'not_reached', 'capture_failed')),
        CONSTRAINT uq_snap_moments_session_seq UNIQUE (planned_session_id, seq)
    )
    """,
)

_GRANTS: tuple[str, ...] = (
    # ct_api: the owner's Start writes planned_minutes and inserts the moments, never reads them.
    "GRANT UPDATE (planned_minutes) ON planned_sessions TO ct_api",
    "GRANT INSERT ON snap_moments TO ct_api",
    # ct_jobs: the tick's check-in steps write the session row back whole; the moment job reads.
    "GRANT UPDATE (planned_minutes) ON planned_sessions TO ct_jobs",
    "GRANT SELECT ON snap_moments TO ct_jobs",
    # ct_readonly: everything new but fire_at.
    "GRANT SELECT (planned_minutes) ON planned_sessions TO ct_readonly",
    "GRANT SELECT (created_at, delivery, id, missed_reason, planned_session_id, seq, status, "
    "triggered_at, window_ends_at) ON snap_moments TO ct_readonly",
)

_REVOKES: tuple[str, ...] = (
    "REVOKE UPDATE (planned_minutes) ON planned_sessions FROM ct_api",
    "REVOKE UPDATE (planned_minutes) ON planned_sessions FROM ct_jobs",
    "REVOKE SELECT (planned_minutes) ON planned_sessions FROM ct_readonly",
)

_CONTRACT: tuple[str, ...] = (
    # Recovery path (module docstring): a drawn session becomes manual-labelled.
    "UPDATE planned_sessions SET check_in_mode = 'manual' WHERE check_in_mode = 'camera'",
    """
    ALTER TABLE planned_sessions
        DROP CONSTRAINT IF EXISTS ck_planned_sessions_mode,
        ADD CONSTRAINT ck_planned_sessions_mode
            CHECK (check_in_mode IS NULL OR check_in_mode IN ('manual')),
        DROP CONSTRAINT IF EXISTS ck_planned_sessions_planned_minutes,
        DROP COLUMN IF EXISTS planned_minutes
    """,
)

# Temporary, for a non-superuser admin only: ct_owner needs CREATE on the schema to become an owner.
# Literals, not imported from 0001 to 0010 (frozen history).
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
