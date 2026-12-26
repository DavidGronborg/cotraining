"""notification_outbox: the transactional outbox of push messages.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-26

Expand only: one new table, its due index and its grants, and one column grant on ``devices`` for
``ct_jobs`` (it reads the push tokens of a recipient's devices to send). Nothing else of revisions
0001 to 0003 is touched. The downgrade revokes that column grant and drops the table (and with it
its index and grants), leaving 0003's schema as it was.

A message is written in the same transaction as the command that causes it; ``dedupe_key`` is
unique, so one cause yields one message per recipient (W5 decisions 1 and 2). ``ct_api`` reads
and inserts; ``ct_jobs`` reads the delivery columns and updates only ``sent_at``, ``attempts``,
``send_after``, ``last_error`` and ``given_up_at``; nobody deletes; ``ct_readonly`` reads every
column except ``payload`` (the push text, which carries a partner's first name). ``ct_jobs`` gets
no INSERT and ``ct_erasure`` nothing yet (W5 decision 6).

Frozen history: role names and grants are literals, never imported from ``cotraining`` (W2
decision 8); ``cotraining.adapters.db.grants`` declares the same matrix for the head, and
``tests/db/test_grants.py`` compares the two. A new revision rather than an edit of 0003, because
0001 to 0003 may now be applied hosted (W4 hosting round 2 decision 13).

When ``current_user`` is not a superuser (the hosted admin), the upgrade grants ``ct_owner``
CREATE on ``public`` for its ownership change and revokes it after, as revisions 0001 to 0003 do
(W4 hosting round 2 decision 14); it relies on 0001 having given that admin SET and INHERIT on
``ct_owner`` (W4 hosting round 2 decision 15).
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES: tuple[str, ...] = ("notification_outbox",)

_CREATE: tuple[str, ...] = (
    """
    CREATE TABLE notification_outbox (
        id uuid PRIMARY KEY,
        user_id uuid NOT NULL REFERENCES users (id),
        kind text NOT NULL,
        payload jsonb NOT NULL,
        send_after timestamptz NOT NULL,
        sent_at timestamptz NULL,
        attempts integer NOT NULL DEFAULT 0,
        last_error text NULL,
        given_up_at timestamptz NULL,
        created_at timestamptz NOT NULL,
        dedupe_key text NOT NULL,
        CONSTRAINT notification_outbox_dedupe_key_key UNIQUE (dedupe_key),
        CONSTRAINT ck_notification_outbox_attempts CHECK (attempts >= 0),
        CONSTRAINT ck_notification_outbox_settled
            CHECK (sent_at IS NULL OR given_up_at IS NULL)
    )
    """,
    "CREATE INDEX notification_outbox_due_idx ON notification_outbox (send_after, id) "
    "WHERE sent_at IS NULL AND given_up_at IS NULL",
)

_GRANTS: tuple[str, ...] = (
    "GRANT SELECT, INSERT ON notification_outbox TO ct_api",
    "GRANT SELECT (attempts, given_up_at, id, kind, last_error, payload, send_after, sent_at, "
    "user_id) ON notification_outbox TO ct_jobs",
    "GRANT UPDATE (attempts, given_up_at, last_error, send_after, sent_at) "
    "ON notification_outbox TO ct_jobs",
    "GRANT SELECT (attempts, created_at, dedupe_key, given_up_at, id, kind, last_error, "
    "send_after, sent_at, user_id) ON notification_outbox TO ct_readonly",
    "GRANT SELECT (expo_push_token, user_id) ON devices TO ct_jobs",
)

# Temporary, for a non-superuser admin only: ct_owner needs CREATE on the schema to become an owner.
# Literals, not imported from 0001 to 0003 (frozen history).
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
    op.execute("REVOKE SELECT (expo_push_token, user_id) ON devices FROM ct_jobs")
    for table in reversed(TABLES):
        op.execute(f"DROP TABLE IF EXISTS {table}")
