"""domain_events: the append-only event store, its guard trigger and the ct_* roles.

Revision ID: 0001
Revises:
Create Date: 2026-12-21

Expand only: a new table, a trigger function, five roles and their grants. The downgrade drops
the table, the function and the schema grants, and drops each role only when nothing in another
database still depends on it (roles are cluster-wide; W2 decision 7).

Run as a non-superuser CREATEROLE admin (the Azure Flexible Server admin), the revision grants that
admin SET and INHERIT on the five roles, because PostgreSQL 16 gives a role's creator only ADMIN
and ``OWNER TO ct_owner`` needs SET ROLE on ``ct_owner``; and it grants ``ct_owner`` CREATE on
schema ``public`` only for the two ownership changes, revoking it right after. Both need PostgreSQL
16 (``WITH SET``); the superuser path skips both. Edited in place on 2026-12-26, which was allowed
because the revision had been applied nowhere hosted (W4 round 2 decision 13).

AC-X2 and ADR-05: UPDATE, DELETE and TRUNCATE on domain_events are refused for every role,
superuser and owner included, by the trigger; the one exception is an UPDATE by ct_erasure that
changes only actor_id and only removes payload keys or sets their values to JSON null. Role
passwords come from COTRAINING_DB_PASSWORD_<ROLE>; none is written here.

Frozen history: the role names and the grants below are literals, never imported from
``cotraining`` (W2 decision 8). ``cotraining.adapters.db.grants`` declares the matrix the head
revision must produce; a later change to it needs a new revision, and ``tests/db/test_grants.py``
fails until one grants it.
"""

import os
import re
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLE = "domain_events"
ROLES: tuple[str, ...] = ("ct_owner", "ct_api", "ct_jobs", "ct_erasure", "ct_readonly")
_ENV_PREFIX = "COTRAINING_DB_PASSWORD_"  # a variable-name prefix, no secret
_IDENTIFIER = re.compile(r"^[a-z_]+$")

# ct_api and ct_jobs insert the five content columns, never seq (no OVERRIDING SYSTEM VALUE), and
# read only seq for INSERT ... RETURNING seq. ct_erasure reads what erasure needs and updates
# actor_id and payload. ct_readonly reads everything. ct_owner owns the table.
_GRANTS: tuple[str, ...] = (
    "GRANT INSERT (actor_id, occurred_at, pact_id, payload, type) ON domain_events TO ct_api",
    "GRANT SELECT (seq) ON domain_events TO ct_api",
    "GRANT INSERT (actor_id, occurred_at, pact_id, payload, type) ON domain_events TO ct_jobs",
    "GRANT SELECT (seq) ON domain_events TO ct_jobs",
    "GRANT SELECT (actor_id, pact_id, payload, seq) ON domain_events TO ct_erasure",
    "GRANT UPDATE (actor_id, payload) ON domain_events TO ct_erasure",
    "GRANT SELECT ON domain_events TO ct_readonly",
)

_TRIGGER_FUNCTION = """
CREATE FUNCTION domain_events_append_only() RETURNS trigger
LANGUAGE plpgsql
SET search_path = pg_catalog, public
AS $fn$
BEGIN
    IF TG_OP <> 'UPDATE' OR current_user <> 'ct_erasure' THEN
        RAISE EXCEPTION 'domain_events is append-only: % refused for %', TG_OP, current_user
            USING ERRCODE = 'insufficient_privilege';
    END IF;
    IF NEW.seq IS DISTINCT FROM OLD.seq
       OR NEW.pact_id IS DISTINCT FROM OLD.pact_id
       OR NEW.type IS DISTINCT FROM OLD.type
       OR NEW.occurred_at IS DISTINCT FROM OLD.occurred_at THEN
        RAISE EXCEPTION 'domain_events: ct_erasure may change only actor_id and payload'
            USING ERRCODE = 'insufficient_privilege';
    END IF;
    IF EXISTS (
        SELECT 1 FROM jsonb_each(NEW.payload) AS n(key, value)
        WHERE NOT (OLD.payload ? n.key)
           OR (n.value <> 'null'::jsonb AND n.value IS DISTINCT FROM OLD.payload -> n.key)
    ) THEN
        RAISE EXCEPTION 'domain_events: % may only remove payload keys or null their values',
            current_user USING ERRCODE = 'insufficient_privilege';
    END IF;
    RETURN NEW;
END
$fn$
"""


def _ident(name: str) -> str:
    """A role name from this revision's literals, checked before use in SQL."""
    if not _IDENTIFIER.match(name):
        raise ValueError(f"not a plain identifier: {name!r}")
    return name


def _password_env(role: str) -> str:
    return _ENV_PREFIX + role.upper()


def _role_passwords() -> dict[str, str]:
    """Every role's password from its variable; a missing one stops the migration before any DDL."""
    missing = [_password_env(role) for role in ROLES if not os.environ.get(_password_env(role))]
    if missing:
        raise RuntimeError(f"role password variables not set: {', '.join(missing)}")
    return {role: os.environ[_password_env(role)] for role in ROLES}


def _ensure_role_sql(role: str) -> str:
    """Create ``role`` as a plain login role, or narrow an existing one to that.

    Each ALTER names only an attribute the role actually holds, so an admin that is not a
    superuser (an Azure Flexible Server admin has CREATEROLE only) can run it on a role it
    created. A pre-existing role with an attribute the admin cannot remove makes the ALTER fail,
    and the migration stops rather than leave a wider role behind.
    """
    name = _ident(role)
    return f"""
DO $$
DECLARE r pg_roles%ROWTYPE;
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{name}') THEN
        CREATE ROLE {name} LOGIN;
    END IF;
    SELECT * INTO r FROM pg_roles WHERE rolname = '{name}';
    IF NOT r.rolcanlogin THEN ALTER ROLE {name} LOGIN; END IF;
    IF r.rolsuper THEN ALTER ROLE {name} NOSUPERUSER; END IF;
    IF r.rolcreatedb THEN ALTER ROLE {name} NOCREATEDB; END IF;
    IF r.rolcreaterole THEN ALTER ROLE {name} NOCREATEROLE; END IF;
    IF r.rolbypassrls THEN ALTER ROLE {name} NOBYPASSRLS; END IF;
END $$
"""  # noqa: S608 - the name is a checked literal of this revision, not input


def _set_password_sql(role: str) -> str:
    """Set ``role``'s password from the transaction-local setting ``cotraining.role_pw``.

    A failure is re-raised without the original error, whose context line would carry the
    formatted statement and with it the password; only the role and the SQLSTATE are reported.
    """
    name = _ident(role)
    return f"""
DO $$
BEGIN
    EXECUTE format('ALTER ROLE {name} PASSWORD %L', current_setting('cotraining.role_pw'));
EXCEPTION WHEN OTHERS THEN
    RAISE EXCEPTION 'setting the password of role {name} failed (SQLSTATE %)', SQLSTATE
        USING ERRCODE = SQLSTATE;
END $$
"""


def _grant_roles_to_admin_sql() -> str:
    """Grant every role to a non-superuser ``current_user`` WITH SET and INHERIT (PostgreSQL 16).

    On PostgreSQL 16 a role created by a CREATEROLE non-superuser gives its creator ADMIN only,
    and ``ALTER ... OWNER TO ct_owner`` needs SET ROLE on ``ct_owner``; INHERIT lets the admin act
    as the owner for the triggers and grants that follow. Idempotent, and covers roles that already
    existed (a creator holds ADMIN on them, which is what the grant needs). A superuser skips it.
    """
    grants = "\n".join(
        f"        EXECUTE format('GRANT %I TO %I WITH SET TRUE, INHERIT TRUE', "
        f"'{_ident(role)}', current_user);"
        for role in ROLES
    )
    return f"""
DO $$
BEGIN
    IF NOT (SELECT rolsuper FROM pg_roles WHERE rolname = current_user) THEN
{grants}
    END IF;
END $$
"""  # noqa: S608 - the names are checked literals of this revision, not input


# Temporary: ct_owner needs CREATE on the schema to become an owner when a non-superuser runs the
# ownership changes. Revoked right after them, so the end-state ACL and the downgrade stay as for
# the superuser path, which skips both.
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
    passwords = _role_passwords()

    for role in ROLES:
        op.execute(_ensure_role_sql(role))
        # The password travels as a bound parameter into a transaction-local setting, never as text.
        op.get_bind().execute(
            sa.text("SELECT set_config('cotraining.role_pw', :value, true)"),
            {"value": passwords[role]},
        )
        op.execute(_set_password_sql(role))
    op.execute("SELECT set_config('cotraining.role_pw', '', true)")
    op.execute(_grant_roles_to_admin_sql())

    op.execute(
        f"""
        CREATE TABLE {TABLE} (
            seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            pact_id uuid NULL,
            actor_id uuid NULL,
            type text NOT NULL,
            payload jsonb NOT NULL DEFAULT '{{}}'::jsonb,
            occurred_at timestamptz NOT NULL,
            CONSTRAINT ck_domain_events_payload_object CHECK (jsonb_typeof(payload) = 'object')
        )
        """
    )
    op.execute(f"CREATE INDEX ix_domain_events_pact_id_seq ON {TABLE} (pact_id, seq)")
    op.execute(_SCHEMA_CREATE_GRANT)
    op.execute(f"ALTER TABLE {TABLE} OWNER TO ct_owner")

    op.execute(_TRIGGER_FUNCTION)
    op.execute("ALTER FUNCTION domain_events_append_only() OWNER TO ct_owner")
    op.execute(_SCHEMA_CREATE_REVOKE)
    op.execute(
        f"CREATE TRIGGER domain_events_append_only_row BEFORE UPDATE OR DELETE ON {TABLE} "
        "FOR EACH ROW EXECUTE FUNCTION domain_events_append_only()"
    )
    op.execute(
        f"CREATE TRIGGER domain_events_append_only_truncate BEFORE TRUNCATE ON {TABLE} "
        "FOR EACH STATEMENT EXECUTE FUNCTION domain_events_append_only()"
    )

    op.execute(f"REVOKE ALL ON {TABLE} FROM PUBLIC")
    op.execute("REVOKE ALL ON FUNCTION domain_events_append_only() FROM PUBLIC")
    for role in ROLES:
        op.execute(f"GRANT USAGE ON SCHEMA public TO {_ident(role)}")
    for statement in _GRANTS:
        op.execute(statement)


def downgrade() -> None:
    op.execute(f"DROP TRIGGER IF EXISTS domain_events_append_only_truncate ON {TABLE}")
    op.execute(f"DROP TRIGGER IF EXISTS domain_events_append_only_row ON {TABLE}")
    op.execute(f"DROP TABLE IF EXISTS {TABLE}")
    op.execute("DROP FUNCTION IF EXISTS domain_events_append_only()")
    for role in ROLES:
        name = _ident(role)
        op.execute(
            f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{name}') "  # noqa: S608 - identifiers are checked literals, not input
            f"THEN REVOKE USAGE ON SCHEMA public FROM {name}; END IF; END $$"
        )
    for role in ROLES:
        name = _ident(role)
        # Roles are cluster-wide: drop one only when no other database depends on it and no
        # session uses it; otherwise keep it and say why.
        op.execute(
            f"""
            DO $$ BEGIN
                IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{name}') THEN
                    RETURN;
                END IF;
                IF EXISTS (
                    SELECT 1 FROM pg_shdepend d JOIN pg_roles r ON d.refobjid = r.oid
                    WHERE r.rolname = '{name}' AND d.refclassid = 'pg_authid'::regclass
                ) OR EXISTS (SELECT 1 FROM pg_stat_activity WHERE usename = '{name}') THEN
                    RAISE NOTICE 'keeping role {name}: still used in another database or session';
                ELSE
                    DROP ROLE {name};
                END IF;
            END $$
            """  # noqa: S608 - identifiers are checked literals, not input
        )
