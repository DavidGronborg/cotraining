"""game projections: the fact ledger, XP entries, badge awards and the amount-ready forfeit ledger.

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-27

Expand only (W7, wp6-projections-stats-api; SPEC E6-4, AC-6.4, AC-6.6): three new tables, four
nullable columns on ``forfeit_entries`` of 0006 and one constraint, and their grants. Nothing else
of revisions 0001 to 0007 is touched. The downgrade revokes the new grants, drops the three tables
and drops the added constraint and columns, leaving 0007's schema as it was. It refuses while a
forfeit entry is settled or carries a currency or an amount: those are user state the replay never
rebuilds (recovery path: docs/DECISIONS.md, slice wp6-projections-stats-api, item 18).

- ``game_facts``: one row per mapped domain event (``session_verified``, ``session_missed``,
  ``week_closed``, ``pact_completed``), keyed by the event's ``seq``, so applying an event twice
  inserts nothing (AC-X3). Its columns are the fields of the four fact types of
  ``cotraining.domain.game_facts``; a CHECK per kind requires that kind's fields.
- ``xp_entries``: one row per XP entry of the pure XP fold, keyed by pact, kind and subject.
- ``badge_awards``: one row per badge awarded, keyed by badge and owner.
- ``forfeit_entries`` gains ``currency``, ``amount_minor`` (amount-ready, E6-4: nothing writes or
  reads them before WP11), ``settled_at`` and ``settled_by`` (the creditor's settle, AC-6.4), the
  last two set together.

No table holds a counter: a streak, XP total, level, reliability score or badge count is computed
from these rows when read (AC-6.6). Every row of the three tables is rebuilt from
``domain_events`` by the replay, which runs as the owner or admin login.

``ct_api`` (the commands) and ``ct_jobs`` (the tick's steps) read and insert facts and read,
insert and delete XP entries and badge awards (a pact's rebuild replaces them). ``ct_api`` also
reads the forfeit entries, except the two amount columns, and updates only ``settled_at`` and
``settled_by``. ``ct_jobs``'s table-wide SELECT and INSERT on them (0006) become the same
privileges on 0006's seven columns, which the week close writes, so it reaches none of the four
new ones. ``ct_readonly`` reads the three tables and the four new columns. ``ct_erasure`` gets
nothing.

Frozen history: role names and grants are literals, never imported from ``cotraining`` (W2
decision 8); ``cotraining.adapters.db.grants`` declares the same matrix for the head, and
``tests/db/test_grants.py`` compares the two. For the ownership change of the three tables a
non-superuser admin grants ``ct_owner`` CREATE on ``public`` and revokes it after, as revisions
0001 to 0006 do (0007 changes no ownership) (W4 hosting round 2 decisions 13 to 15).
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0008"
down_revision: str | Sequence[str] | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES: tuple[str, ...] = ("game_facts", "xp_entries", "badge_awards")

_EXPAND: tuple[str, ...] = (
    """
    CREATE TABLE game_facts (
        seq bigint PRIMARY KEY,
        kind text NOT NULL,
        pact_id uuid NOT NULL REFERENCES pacts (id),
        session_id uuid NULL,
        owner_id uuid NULL,
        verifier_id uuid NULL,
        week_start date NULL,
        is_rescue boolean NULL,
        due_at timestamptz NULL,
        started_at timestamptz NULL,
        submitted_at timestamptz NULL,
        at timestamptz NOT NULL,
        snap_count integer NULL,
        succeeded boolean NULL,
        rescue_count integer NULL,
        length_weeks integer NULL,
        CONSTRAINT ck_game_facts_kind CHECK (kind IN ('session_verified', 'session_missed',
            'week_closed', 'pact_completed')),
        CONSTRAINT ck_game_facts_session_verified CHECK (kind <> 'session_verified' OR (
            session_id IS NOT NULL AND owner_id IS NOT NULL AND is_rescue IS NOT NULL
            AND due_at IS NOT NULL AND started_at IS NOT NULL AND submitted_at IS NOT NULL
            AND snap_count IS NOT NULL)),
        CONSTRAINT ck_game_facts_session_missed CHECK (kind <> 'session_missed' OR (
            session_id IS NOT NULL AND owner_id IS NOT NULL AND due_at IS NOT NULL)),
        CONSTRAINT ck_game_facts_week_closed CHECK (kind <> 'week_closed' OR (
            week_start IS NOT NULL AND succeeded IS NOT NULL AND rescue_count IS NOT NULL)),
        CONSTRAINT ck_game_facts_pact_completed CHECK (kind <> 'pact_completed'
            OR length_weeks IS NOT NULL)
    )
    """,
    "CREATE INDEX ix_game_facts_pact ON game_facts (pact_id)",
    "CREATE INDEX ix_game_facts_owner ON game_facts (owner_id)",
    "CREATE INDEX ix_game_facts_verifier ON game_facts (verifier_id)",
    """
    CREATE TABLE xp_entries (
        pact_id uuid NOT NULL REFERENCES pacts (id),
        kind text NOT NULL,
        subject_id text NOT NULL,
        xp integer NOT NULL,
        earned_by text NULL,
        CONSTRAINT pk_xp_entries PRIMARY KEY (pact_id, kind, subject_id)
    )
    """,
    """
    CREATE TABLE badge_awards (
        badge text NOT NULL,
        owner_kind text NOT NULL,
        owner_id text NOT NULL,
        at timestamptz NOT NULL,
        seq bigint NOT NULL,
        CONSTRAINT pk_badge_awards PRIMARY KEY (badge, owner_kind, owner_id),
        CONSTRAINT ck_badge_awards_owner_kind CHECK (owner_kind IN ('pact', 'user'))
    )
    """,
    """
    ALTER TABLE forfeit_entries
        ADD COLUMN currency char(3) NULL,
        ADD COLUMN amount_minor bigint NULL,
        ADD COLUMN settled_at timestamptz NULL,
        ADD COLUMN settled_by uuid NULL REFERENCES users (id),
        ADD CONSTRAINT ck_forfeit_entries_settled
            CHECK ((settled_at IS NULL) = (settled_by IS NULL))
    """,
)

_GRANTS: tuple[str, ...] = (
    # ct_api and ct_jobs: the projection hook in every command and tick step.
    "GRANT SELECT, INSERT ON game_facts TO ct_api",
    "GRANT SELECT, INSERT ON game_facts TO ct_jobs",
    "GRANT SELECT, INSERT, DELETE ON xp_entries TO ct_api",
    "GRANT SELECT, INSERT, DELETE ON xp_entries TO ct_jobs",
    "GRANT SELECT, INSERT, DELETE ON badge_awards TO ct_api",
    "GRANT SELECT, INSERT, DELETE ON badge_awards TO ct_jobs",
    # ct_api: the ledger read and the creditor's settle; never the amount columns (E6-4).
    "GRANT SELECT (created_at, creditor_id, forfeit_text, id, pact_id, pact_week_id, settled_at, "
    "settled_by, user_id) ON forfeit_entries TO ct_api",
    "GRANT UPDATE (settled_at, settled_by) ON forfeit_entries TO ct_api",
    # ct_jobs: the week close's 0006 columns only, so it never reaches the new ones (E6-4).
    "REVOKE SELECT, INSERT ON forfeit_entries FROM ct_jobs",
    "GRANT SELECT (created_at, creditor_id, forfeit_text, id, pact_id, pact_week_id, user_id), "
    "INSERT (created_at, creditor_id, forfeit_text, id, pact_id, pact_week_id, user_id) "
    "ON forfeit_entries TO ct_jobs",
    # ct_readonly: the three tables and the new columns.
    "GRANT SELECT ON game_facts TO ct_readonly",
    "GRANT SELECT ON xp_entries TO ct_readonly",
    "GRANT SELECT ON badge_awards TO ct_readonly",
    "GRANT SELECT (amount_minor, currency, settled_at, settled_by) "
    "ON forfeit_entries TO ct_readonly",
)

_REVOKES: tuple[str, ...] = (
    "REVOKE SELECT (created_at, creditor_id, forfeit_text, id, pact_id, pact_week_id, "
    "settled_at, settled_by, user_id) ON forfeit_entries FROM ct_api",
    "REVOKE UPDATE (settled_at, settled_by) ON forfeit_entries FROM ct_api",
    "REVOKE SELECT (created_at, creditor_id, forfeit_text, id, pact_id, pact_week_id, user_id), "
    "INSERT (created_at, creditor_id, forfeit_text, id, pact_id, pact_week_id, user_id) "
    "ON forfeit_entries FROM ct_jobs",
    "GRANT SELECT, INSERT ON forfeit_entries TO ct_jobs",
    "REVOKE SELECT (amount_minor, currency, settled_at, settled_by) "
    "ON forfeit_entries FROM ct_readonly",
)

_CONTRACT: tuple[str, ...] = (
    """
    ALTER TABLE forfeit_entries
        DROP CONSTRAINT IF EXISTS ck_forfeit_entries_settled,
        DROP COLUMN IF EXISTS settled_by,
        DROP COLUMN IF EXISTS settled_at,
        DROP COLUMN IF EXISTS amount_minor,
        DROP COLUMN IF EXISTS currency
    """,
)

# The downgrade's guard, as 0007's: the settle mark and the amount columns are not projections.
_REFUSE_WITH_SETTLED = """
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM forfeit_entries
        WHERE settled_at IS NOT NULL OR currency IS NOT NULL OR amount_minor IS NOT NULL
    ) THEN
        RAISE EXCEPTION 'settled forfeit entries exist: export them before downgrading 0008';
    END IF;
END $$
"""

# Temporary, for a non-superuser admin only: ct_owner needs CREATE on the schema to become an owner.
# Literals, not imported from 0001 to 0007 (frozen history).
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
    op.execute(_REFUSE_WITH_SETTLED)
    for statement in _REVOKES:
        op.execute(statement)
    for table in reversed(TABLES):
        op.execute(f"DROP TABLE IF EXISTS {table}")
    for statement in _CONTRACT:
        op.execute(statement)
