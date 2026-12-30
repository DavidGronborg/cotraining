"""partner nudges and call-outs (AC-7.4).

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-30

Expand only (W12a, wp7-triggers-nudges; SPEC E7-4, AC-7.4): one new table and its grants. Nothing
of revisions 0001 to 0012 is touched. Revisions 0014 to 0016 are reserved by the parallel W12a
slices; the landing order re-points ``down_revision`` (on 0012 since round 1).

- ``partner_nudges``: one row per nudge or call-out a member sent their partner. ``kind`` is a
  closed code list (``nudge``, ``call_out``); ``session_id`` is the called-out session, and only a
  call-out has one (``ck_partner_nudges_session``). ``local_day`` is the recipient's local date at
  the send: the daily nudge limit (``nudges_per_day``) counts by it, through
  ``ix_partner_nudges_daily``. One call-out per session (``ux_partner_nudges_call_out``). There is
  no free-text column: nudges are presets in this slice (DECISIONS W12a).

``ct_api`` reads and inserts the table and updates and deletes nothing; ``ct_readonly`` reads it.
``ct_jobs`` and ``ct_erasure`` get nothing: the tick never reads nudges, and account deletion keeps
both user keys as pseudonyms of the user row, as for 0009's reports and blocks (DECISIONS W12a).

Frozen history: role names and grants are literals, never imported from ``cotraining`` (W2
decision 8); ``cotraining.adapters.db.grants`` declares the same matrix for the head, and
``tests/db/test_grants.py`` compares the two. For the ownership change a non-superuser admin grants
``ct_owner`` CREATE on ``public`` and revokes it after, as 0008 and 0009 do.

Downgrade recovery path: the downgrade refuses while any row exists. A nudge record is user state
no replay rebuilds (the daily limit and the one call-out per session read it); to downgrade with
rows present, export them and delete them by hand first (a destructive step for a human, never
this revision).
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0013"
down_revision: str | Sequence[str] | None = "0012"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES: tuple[str, ...] = ("partner_nudges",)

_EXPAND: tuple[str, ...] = (
    """
    CREATE TABLE partner_nudges (
        id uuid PRIMARY KEY,
        pact_id uuid NOT NULL REFERENCES pacts (id),
        sender_id uuid NOT NULL REFERENCES users (id),
        recipient_id uuid NOT NULL REFERENCES users (id),
        kind text NOT NULL,
        session_id uuid NULL REFERENCES planned_sessions (id),
        local_day date NOT NULL,
        created_at timestamptz NOT NULL,
        CONSTRAINT ck_partner_nudges_kind CHECK (kind IN ('nudge', 'call_out')),
        CONSTRAINT ck_partner_nudges_session CHECK ((kind = 'call_out') = (session_id IS NOT NULL)),
        CONSTRAINT ck_partner_nudges_not_self CHECK (sender_id <> recipient_id)
    )
    """,
    # One call-out per session (AC-7.4).
    "CREATE UNIQUE INDEX ux_partner_nudges_call_out ON partner_nudges (session_id) "
    "WHERE kind = 'call_out'",
    # The daily nudge limit's count: per sender, recipient and the recipient's local day.
    "CREATE INDEX ix_partner_nudges_daily ON partner_nudges (sender_id, recipient_id, local_day)",
)

_GRANTS: tuple[str, ...] = (
    "GRANT SELECT, INSERT ON partner_nudges TO ct_api",
    "GRANT SELECT ON partner_nudges TO ct_readonly",
)

_REFUSE_WITH_ROWS = """
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM partner_nudges) THEN
        RAISE EXCEPTION 'partner nudges exist: export and delete them before downgrading 0013';
    END IF;
END $$
"""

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
    op.execute(_REFUSE_WITH_ROWS)
    for table in reversed(TABLES):
        op.execute(f"DROP TABLE IF EXISTS {table}")
