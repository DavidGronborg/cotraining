"""rescue: a planned_sessions row may rescue a missed session (AC-5.6).

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-27

Expand only (W7c, wp5-rescue-api): one nullable column on ``planned_sessions`` of 0005, its
constraints and one column grant. Nothing else of revisions 0001 to 0006 is touched.

- ``planned_sessions.rescue_of``: the missed session this row rescues; NULL for a planned
  session. A rescue is its own manual session (cotraining-D8), owned by the rescuer, so every
  check-in route and tick step reaches it by id.
- ``ck_planned_sessions_rescue_self``: a row never rescues itself.
- ``uq_planned_sessions_rescue``: one rescue row per missed session.
- ``uq_planned_sessions_day`` (0005's UNIQUE constraint on week, member and day) becomes a unique
  index of the same name over planned sessions only (``WHERE rescue_of IS NULL``): a rescue is
  claimed on the day it happens, which may be a day the rescuer already has a planned session.

``ct_api`` (the claim inserts the row) and ``ct_jobs`` hold table-level SELECT and INSERT on
``planned_sessions`` since 0005, which covers the new column; flipping the original to
``rescued`` updates ``status``, granted by 0006. ``ct_readonly`` reads ``rescue_of``.
``ct_erasure`` gets nothing.

No ownership change, so no temporary CREATE grant on ``public`` for a non-superuser admin.
Frozen history: role names and grants are literals, never imported from ``cotraining``;
``cotraining.adapters.db.grants`` declares the same matrix for the head.

Downgrade recovery path: the downgrade refuses while any rescue row exists, because dropping the
column would lose which session a rescue rescued and restoring 0005's constraint can fail on a
rescue sharing a day with a planned session. To downgrade with rescue rows present, export them
and delete them by hand first (a destructive step for a human, never this revision); then the
downgrade restores 0005's constraint and drops the column.
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0007"
down_revision: str | Sequence[str] | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES: tuple[str, ...] = ()

_EXPAND: tuple[str, ...] = (
    "ALTER TABLE planned_sessions ADD COLUMN rescue_of uuid NULL REFERENCES planned_sessions (id)",
    "ALTER TABLE planned_sessions ADD CONSTRAINT ck_planned_sessions_rescue_self "
    "CHECK (rescue_of IS NULL OR rescue_of <> id)",
    "CREATE UNIQUE INDEX uq_planned_sessions_rescue ON planned_sessions (rescue_of) "
    "WHERE rescue_of IS NOT NULL",
    "ALTER TABLE planned_sessions DROP CONSTRAINT uq_planned_sessions_day",
    "CREATE UNIQUE INDEX uq_planned_sessions_day "
    "ON planned_sessions (pact_week_id, user_id, scheduled_day) WHERE rescue_of IS NULL",
)

_GRANTS: tuple[str, ...] = ("GRANT SELECT (rescue_of) ON planned_sessions TO ct_readonly",)

_REVOKES: tuple[str, ...] = ("REVOKE SELECT (rescue_of) ON planned_sessions FROM ct_readonly",)

_REFUSE_WITH_RESCUES = """
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM planned_sessions WHERE rescue_of IS NOT NULL) THEN
        RAISE EXCEPTION 'rescue sessions exist: export and delete them before downgrading 0007';
    END IF;
END $$
"""

_CONTRACT: tuple[str, ...] = (
    "DROP INDEX IF EXISTS uq_planned_sessions_day",
    "ALTER TABLE planned_sessions ADD CONSTRAINT uq_planned_sessions_day "
    "UNIQUE (pact_week_id, user_id, scheduled_day)",
    "DROP INDEX IF EXISTS uq_planned_sessions_rescue",
    "ALTER TABLE planned_sessions DROP CONSTRAINT IF EXISTS ck_planned_sessions_rescue_self",
    "ALTER TABLE planned_sessions DROP COLUMN IF EXISTS rescue_of",
)


def upgrade() -> None:
    for statement in _EXPAND:
        op.execute(statement)
    for statement in _GRANTS:
        op.execute(statement)


def downgrade() -> None:
    op.execute(_REFUSE_WITH_RESCUES)
    for statement in _REVOKES:
        op.execute(statement)
    for statement in _CONTRACT:
        op.execute(statement)
