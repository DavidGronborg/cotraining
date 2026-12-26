"""identity: users, auth_identities, refresh_tokens, magic_links, devices.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-21

Expand only: five new tables, their indexes and their grants; nothing of revision 0001 is
touched. The downgrade drops the five tables (and with them their indexes and grants) in reverse
dependency order and leaves ``domain_events``, its trigger and the roles as 0001 made them.

Run as a non-superuser CREATEROLE admin, the revision grants ``ct_owner`` CREATE on schema
``public`` only for the ownership changes and revokes it right after, as 0001 does. It relies on
0001 having granted SET and INHERIT on ``ct_owner`` to the same admin; a different admin on a later
revision would lack SET (W4 round 2 decision 15). Edited in place on 2026-12-26: applied nowhere
hosted (W4 round 2 decision 13).

Tokens are stored only as SHA-256 hashes (``token_hash``). ``ct_readonly`` reads every column
except the hashes, the email addresses and the push tokens (ARCHITECTURE 5).

Frozen history: role names and grants are literals, never imported from ``cotraining`` (W2
decision 8); ``cotraining.adapters.db.grants`` declares the same matrix for the head, and
``tests/db/test_grants.py`` compares the two.
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES: tuple[str, ...] = ("users", "auth_identities", "refresh_tokens", "magic_links", "devices")

_CREATE: tuple[str, ...] = (
    """
    CREATE TABLE users (
        id uuid PRIMARY KEY,
        email text NULL,
        display_name text NULL,
        timezone text NOT NULL,
        locale text NOT NULL,
        created_at timestamptz NOT NULL,
        CONSTRAINT ck_users_locale CHECK (locale IN ('da', 'en'))
    )
    """,
    "CREATE UNIQUE INDEX ux_users_email_lower ON users (lower(email)) WHERE email IS NOT NULL",
    """
    CREATE TABLE auth_identities (
        id uuid PRIMARY KEY,
        user_id uuid NOT NULL REFERENCES users (id),
        provider text NOT NULL,
        subject text NOT NULL,
        created_at timestamptz NOT NULL,
        CONSTRAINT ck_auth_identities_provider CHECK (provider IN ('apple', 'google', 'email')),
        CONSTRAINT uq_auth_identities_provider_subject UNIQUE (provider, subject)
    )
    """,
    "CREATE INDEX ix_auth_identities_user_id ON auth_identities (user_id)",
    """
    CREATE TABLE refresh_tokens (
        id uuid PRIMARY KEY,
        family_id uuid NOT NULL,
        user_id uuid NOT NULL REFERENCES users (id),
        token_hash bytea NOT NULL,
        issued_at timestamptz NOT NULL,
        expires_at timestamptz NOT NULL,
        family_expires_at timestamptz NOT NULL,
        used_at timestamptz NULL,
        revoked_at timestamptz NULL,
        CONSTRAINT uq_refresh_tokens_token_hash UNIQUE (token_hash)
    )
    """,
    "CREATE INDEX ix_refresh_tokens_family_id ON refresh_tokens (family_id)",
    "CREATE INDEX ix_refresh_tokens_user_id ON refresh_tokens (user_id)",
    """
    CREATE TABLE magic_links (
        id uuid PRIMARY KEY,
        email text NOT NULL,
        token_hash bytea NOT NULL,
        issued_at timestamptz NOT NULL,
        expires_at timestamptz NOT NULL,
        consumed_at timestamptz NULL,
        CONSTRAINT uq_magic_links_token_hash UNIQUE (token_hash)
    )
    """,
    """
    CREATE TABLE devices (
        id uuid PRIMARY KEY,
        user_id uuid NOT NULL REFERENCES users (id),
        expo_push_token text NOT NULL,
        platform text NOT NULL,
        dual_capture text NOT NULL,
        os_version text NULL,
        app_version text NULL,
        last_seen_at timestamptz NOT NULL,
        CONSTRAINT uq_devices_expo_push_token UNIQUE (expo_push_token),
        CONSTRAINT ck_devices_platform CHECK (platform IN ('ios', 'android')),
        CONSTRAINT ck_devices_dual_capture
            CHECK (dual_capture IN ('simultaneous', 'sequential', 'none'))
    )
    """,
    "CREATE INDEX ix_devices_user_id ON devices (user_id)",
)

# ct_api reads and inserts every identity table, updates only the columns a command changes, and
# deletes only devices. ct_jobs and ct_erasure get nothing here (WP7, WP9). ct_readonly reads
# every column except token hashes, email addresses, push tokens and auth_identities.subject,
# which holds the lower-cased address for the email provider.
_GRANTS: tuple[str, ...] = (
    "GRANT SELECT, INSERT ON users TO ct_api",
    "GRANT UPDATE (display_name, email, locale, timezone) ON users TO ct_api",
    "GRANT SELECT, INSERT ON auth_identities TO ct_api",
    "GRANT SELECT, INSERT ON refresh_tokens TO ct_api",
    "GRANT UPDATE (revoked_at, used_at) ON refresh_tokens TO ct_api",
    "GRANT SELECT, INSERT ON magic_links TO ct_api",
    "GRANT UPDATE (consumed_at) ON magic_links TO ct_api",
    "GRANT SELECT, INSERT, DELETE ON devices TO ct_api",
    "GRANT UPDATE (app_version, dual_capture, last_seen_at, os_version, platform, user_id) "
    "ON devices TO ct_api",
    "GRANT SELECT (created_at, display_name, id, locale, timezone) ON users TO ct_readonly",
    "GRANT SELECT (created_at, id, provider, user_id) ON auth_identities TO ct_readonly",
    "GRANT SELECT (expires_at, family_expires_at, family_id, id, issued_at, revoked_at, used_at, "
    "user_id) ON refresh_tokens TO ct_readonly",
    "GRANT SELECT (consumed_at, expires_at, id, issued_at) ON magic_links TO ct_readonly",
    "GRANT SELECT (app_version, dual_capture, id, last_seen_at, os_version, platform, user_id) "
    "ON devices TO ct_readonly",
)

# Temporary, for a non-superuser admin only: ct_owner needs CREATE on the schema to become an owner.
# Literals, not imported from 0001 (frozen history).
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
