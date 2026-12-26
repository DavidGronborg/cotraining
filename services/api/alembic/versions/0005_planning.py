"""planning: pact weeks, week plans, planned sessions and reschedule requests.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-26

Expand only: four new tables, their constraints and grants, and the column grants ``ct_jobs``
needs on tables of 0002 to 0004 for the tick's planning steps (W6, wp3-planning-api). Nothing
else of revisions 0001 to 0004 is touched. The downgrade revokes those column grants and drops
the four tables (and with them their indexes and grants), leaving 0004's schema as it was.

- ``pact_weeks``: one row per pact and local Monday, ``planning`` until the plan lock, then
  ``locked`` (the week close's ``succeeded`` and ``failed`` are W7's). ``locks_at`` is stored when
  the row is created, so a later change of the pact's zone cannot move a lock.
- ``week_plans``: one row per member and week once the member planned or was auto-planned. It is
  the auto-plan step's idempotency marker and records a shortfall (``placed < target``).
- ``planned_sessions``: one row per planned session, addressable by id (cotraining-D8's manual
  check-in adds its own columns in a later revision). At most one per member and local day.
- ``reschedule_requests``: a member's request to move one session, and the partner's answer.

``ct_api`` reads and inserts all four, updates only the columns a command changes and deletes
only ``planned_sessions`` (a plan is replaced before its lock). ``ct_jobs`` reads and inserts the
weeks, plans and sessions, updates only a week's ``status`` and ``locked_at``, reads the pact,
member and user columns the steps need, and inserts into the outbox, with ``SELECT
(dedupe_key)`` for ``ON CONFLICT (dedupe_key)``. That amends W5 decision 6 ("the slice that
enqueues from the tick adds it in its own revision"). ``ct_readonly`` reads every new column
except a session's free text (``label``, ``tags``). ``ct_erasure`` gets nothing yet.

Frozen history: role names and grants are literals, never imported from ``cotraining`` (W2
decision 8); ``cotraining.adapters.db.grants`` declares the same matrix for the head, and
``tests/db/test_grants.py`` compares the two. When ``current_user`` is not a superuser (the hosted
admin), the upgrade grants ``ct_owner`` CREATE on ``public`` for its ownership change and revokes
it after, as revisions 0001 to 0004 do (W4 hosting round 2 decisions 13 to 15).
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0005"
down_revision: str | Sequence[str] | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES: tuple[str, ...] = ("pact_weeks", "week_plans", "planned_sessions", "reschedule_requests")

_CREATE: tuple[str, ...] = (
    """
    CREATE TABLE pact_weeks (
        id uuid PRIMARY KEY,
        pact_id uuid NOT NULL REFERENCES pacts (id),
        week_start date NOT NULL,
        status text NOT NULL,
        locks_at timestamptz NOT NULL,
        locked_at timestamptz NULL,
        created_at timestamptz NOT NULL,
        CONSTRAINT uq_pact_weeks_pact_week UNIQUE (pact_id, week_start),
        CONSTRAINT ck_pact_weeks_status
            CHECK (status IN ('planning', 'locked', 'succeeded', 'failed')),
        CONSTRAINT ck_pact_weeks_monday CHECK (extract(isodow FROM week_start) = 1),
        CONSTRAINT ck_pact_weeks_locked CHECK ((status = 'planning') = (locked_at IS NULL))
    )
    """,
    """
    CREATE TABLE week_plans (
        pact_week_id uuid NOT NULL REFERENCES pact_weeks (id),
        user_id uuid NOT NULL REFERENCES users (id),
        source text NOT NULL,
        target integer NOT NULL,
        placed integer NOT NULL,
        planned_at timestamptz NOT NULL,
        PRIMARY KEY (pact_week_id, user_id),
        CONSTRAINT ck_week_plans_source CHECK (source IN ('member', 'auto')),
        CONSTRAINT ck_week_plans_target CHECK (target > 0),
        CONSTRAINT ck_week_plans_placed CHECK (placed >= 0 AND placed <= target)
    )
    """,
    """
    CREATE TABLE planned_sessions (
        id uuid PRIMARY KEY,
        pact_week_id uuid NOT NULL REFERENCES pact_weeks (id),
        user_id uuid NOT NULL REFERENCES users (id),
        scheduled_day date NOT NULL,
        slot_start_at timestamptz NOT NULL,
        label text NOT NULL,
        tags text[] NOT NULL DEFAULT '{}',
        status text NOT NULL,
        rescheduled_from timestamptz NULL,
        created_at timestamptz NOT NULL,
        CONSTRAINT uq_planned_sessions_day UNIQUE (pact_week_id, user_id, scheduled_day),
        CONSTRAINT ck_planned_sessions_status CHECK (status IN ('planned', 'due', 'live',
            'submitted', 'disputed', 'verified', 'missed', 'rescued'))
    )
    """,
    """
    CREATE TABLE reschedule_requests (
        id uuid PRIMARY KEY,
        planned_session_id uuid NOT NULL REFERENCES planned_sessions (id),
        requested_by uuid NOT NULL REFERENCES users (id),
        new_start_at timestamptz NOT NULL,
        status text NOT NULL,
        requested_at timestamptz NOT NULL,
        responded_by uuid NULL REFERENCES users (id),
        responded_at timestamptz NULL,
        CONSTRAINT ck_reschedule_requests_status
            CHECK (status IN ('pending', 'approved', 'declined')),
        CONSTRAINT ck_reschedule_requests_answered CHECK (
            (status = 'pending') = (responded_at IS NULL)
            AND (responded_at IS NULL) = (responded_by IS NULL)
        )
    )
    """,
    "CREATE INDEX ix_reschedule_requests_session ON reschedule_requests (planned_session_id)",
)

_GRANTS: tuple[str, ...] = (
    # ct_api: the member commands and reads.
    "GRANT SELECT, INSERT ON pact_weeks TO ct_api",
    "GRANT UPDATE (locked_at, status) ON pact_weeks TO ct_api",
    "GRANT SELECT, INSERT ON week_plans TO ct_api",
    "GRANT UPDATE (placed, planned_at, source, target) ON week_plans TO ct_api",
    "GRANT SELECT, INSERT, DELETE ON planned_sessions TO ct_api",
    "GRANT UPDATE (rescheduled_from, scheduled_day, slot_start_at) ON planned_sessions TO ct_api",
    "GRANT SELECT, INSERT ON reschedule_requests TO ct_api",
    "GRANT UPDATE (responded_at, responded_by, status) ON reschedule_requests TO ct_api",
    # ct_jobs: the tick's auto-plan and plan-lock steps.
    "GRANT SELECT, INSERT ON pact_weeks TO ct_jobs",
    "GRANT UPDATE (locked_at, status) ON pact_weeks TO ct_jobs",
    "GRANT SELECT, INSERT ON week_plans TO ct_jobs",
    "GRANT SELECT, INSERT ON planned_sessions TO ct_jobs",
    "GRANT SELECT (ends_at, id, starts_on, status, timezone) ON pacts TO ct_jobs",
    "GRANT SELECT (left_at, pact_id, user_id, weekly_target) ON pact_members TO ct_jobs",
    "GRANT SELECT (display_name, id, locale, timezone) ON users TO ct_jobs",
    "GRANT INSERT (created_at, dedupe_key, id, kind, payload, send_after, user_id) "
    "ON notification_outbox TO ct_jobs",
    "GRANT SELECT (dedupe_key) ON notification_outbox TO ct_jobs",
    # ct_readonly: everything but a session's free text.
    "GRANT SELECT (created_at, id, locked_at, locks_at, pact_id, status, week_start) "
    "ON pact_weeks TO ct_readonly",
    "GRANT SELECT (pact_week_id, placed, planned_at, source, target, user_id) "
    "ON week_plans TO ct_readonly",
    "GRANT SELECT (created_at, id, pact_week_id, rescheduled_from, scheduled_day, "
    "slot_start_at, status, user_id) ON planned_sessions TO ct_readonly",
    "GRANT SELECT (id, new_start_at, planned_session_id, requested_at, requested_by, "
    "responded_at, responded_by, status) ON reschedule_requests TO ct_readonly",
)

_REVOKES: tuple[str, ...] = (
    "REVOKE SELECT (ends_at, id, starts_on, status, timezone) ON pacts FROM ct_jobs",
    "REVOKE SELECT (left_at, pact_id, user_id, weekly_target) ON pact_members FROM ct_jobs",
    "REVOKE SELECT (display_name, id, locale, timezone) ON users FROM ct_jobs",
    "REVOKE INSERT (created_at, dedupe_key, id, kind, payload, send_after, user_id) "
    "ON notification_outbox FROM ct_jobs",
    "REVOKE SELECT (dedupe_key) ON notification_outbox FROM ct_jobs",
)

# Temporary, for a non-superuser admin only: ct_owner needs CREATE on the schema to become an owner.
# Literals, not imported from 0001 to 0004 (frozen history).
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
    for statement in _REVOKES:
        op.execute(statement)
    for table in reversed(TABLES):
        op.execute(f"DROP TABLE IF EXISTS {table}")
