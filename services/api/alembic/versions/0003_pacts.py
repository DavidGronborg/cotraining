"""pacts: pacts, pact_members, invites.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-22

Expand only: three new tables, their indexes and their grants; nothing of revisions 0001 and
0002 is touched. The downgrade drops the three tables (and with them their indexes and grants)
in reverse dependency order and leaves the event store and the identity tables as they were.

Invite codes are stored only as SHA-256 hashes (``code_hash``). ``ct_readonly`` reads every
column except ``pacts.forfeit_text`` (free text a member wrote) and ``invites.code_hash``.

Frozen history: role names and grants are literals, never imported from ``cotraining`` (W2
decision 8); ``cotraining.adapters.db.grants`` declares the same matrix for the head, and
``tests/db/test_grants.py`` compares the two.

When ``current_user`` is not a superuser (the hosted admin), the upgrade grants ``ct_owner``
CREATE on ``public`` for its ownership changes and revokes it after, as revisions 0001 and 0002
do (W4 hosting round 2 decision 14); it relies on 0001 having given that admin SET and INHERIT on
``ct_owner`` (W4 hosting round 2 decision 15). Edited in place on 2026-12-26: applied nowhere
hosted (W4 hosting round 2 decision 13).
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES: tuple[str, ...] = ("pacts", "pact_members", "invites")

_CREATE: tuple[str, ...] = (
    """
    CREATE TABLE pacts (
        id uuid PRIMARY KEY,
        status text NOT NULL,
        created_by uuid NOT NULL REFERENCES users (id),
        created_at timestamptz NOT NULL,
        timezone text NOT NULL,
        length_weeks integer NOT NULL,
        forfeit_text text NULL,
        starts_on date NULL,
        ends_at timestamptz NULL,
        activated_at timestamptz NULL,
        pause_requested_by uuid NULL REFERENCES users (id),
        paused_until timestamptz NULL,
        renewed_at timestamptz NULL,
        renewed_from uuid NULL REFERENCES pacts (id),
        CONSTRAINT ck_pacts_status
            CHECK (status IN ('pending', 'active', 'paused', 'completed', 'ended')),
        CONSTRAINT ck_pacts_length_weeks CHECK (length_weeks > 0),
        CONSTRAINT uq_pacts_renewed_from UNIQUE (renewed_from)
    )
    """,
    "CREATE INDEX ix_pacts_due ON pacts (status, paused_until, ends_at)",
    """
    CREATE TABLE pact_members (
        pact_id uuid NOT NULL REFERENCES pacts (id),
        user_id uuid NOT NULL REFERENCES users (id),
        joined_at timestamptz NOT NULL,
        signed_at timestamptz NULL,
        weekly_target integer NULL,
        left_at timestamptz NULL,
        PRIMARY KEY (pact_id, user_id),
        CONSTRAINT ck_pact_members_signature
            CHECK ((signed_at IS NULL) = (weekly_target IS NULL))
    )
    """,
    "CREATE INDEX ix_pact_members_user_id ON pact_members (user_id)",
    """
    CREATE TABLE invites (
        id uuid PRIMARY KEY,
        pact_id uuid NOT NULL REFERENCES pacts (id),
        code_hash bytea NOT NULL,
        issued_by uuid NOT NULL REFERENCES users (id),
        issued_at timestamptz NOT NULL,
        expires_at timestamptz NOT NULL,
        accepted_by uuid NULL REFERENCES users (id),
        accepted_at timestamptz NULL,
        CONSTRAINT uq_invites_code_hash UNIQUE (code_hash),
        CONSTRAINT ck_invites_accepted CHECK ((accepted_by IS NULL) = (accepted_at IS NULL))
    )
    """,
    "CREATE INDEX ix_invites_pact_id ON invites (pact_id)",
)

# ct_api reads and inserts the three tables and updates only the columns a command changes; it
# deletes nothing. ct_jobs and ct_erasure get nothing here (the tick wiring and ADR-05's erasure
# are later slices). ct_readonly reads every column except the forfeit text and the code hash.
_GRANTS: tuple[str, ...] = (
    "GRANT SELECT, INSERT ON pacts TO ct_api",
    "GRANT UPDATE (activated_at, ends_at, pause_requested_by, paused_until, renewed_at, "
    "starts_on, status) ON pacts TO ct_api",
    "GRANT SELECT, INSERT ON pact_members TO ct_api",
    "GRANT UPDATE (left_at, signed_at, weekly_target) ON pact_members TO ct_api",
    "GRANT SELECT, INSERT ON invites TO ct_api",
    "GRANT UPDATE (accepted_at, accepted_by) ON invites TO ct_api",
    "GRANT SELECT (activated_at, created_at, created_by, ends_at, id, length_weeks, "
    "pause_requested_by, paused_until, renewed_at, renewed_from, starts_on, status, timezone) "
    "ON pacts TO ct_readonly",
    "GRANT SELECT (joined_at, left_at, pact_id, signed_at, user_id, weekly_target) "
    "ON pact_members TO ct_readonly",
    "GRANT SELECT (accepted_at, accepted_by, expires_at, id, issued_at, issued_by, pact_id) "
    "ON invites TO ct_readonly",
)

# Temporary, for a non-superuser admin only: ct_owner needs CREATE on the schema to become an owner.
# Literals, not imported from 0001 or 0002 (frozen history).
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
    for statement in _CREATE:
        op.execute(statement)
    op.execute(_SCHEMA_CREATE_GRANT)
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} OWNER TO ct_owner")
        op.execute(f"REVOKE ALL ON {table} FROM PUBLIC")
    op.execute(_SCHEMA_CREATE_REVOKE)
    for statement in _GRANTS:
        op.execute(statement)


def downgrade() -> None:
    for table in reversed(TABLES):
        op.execute(f"DROP TABLE IF EXISTS {table}")
