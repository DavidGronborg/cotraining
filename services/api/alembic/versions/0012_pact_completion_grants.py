"""pact completion grants: the tick's completion step as ``ct_jobs``.

Revision ID: 0012
Revises: 0010
Create Date: 2026-12-30

Expand only (W12a, wp5-miss-rescue-weekclose; SPEC AC-5.7, AC-2.5): grants only, no table, column
or constraint changes. The tick completes an active pact at or past its ``ends_at`` once every one
of its weeks has closed (``PactService.complete_ended``, W12a decision 3), as ``ct_jobs``. The
command row-locks the pact (``SELECT ... FOR UPDATE``, which needs an UPDATE privilege), reads the
pact's and its members' rows, updates the columns the pact machine owns, and projects
``pact_completed`` with the pact's ``length_weeks`` in the same transaction.

``ct_jobs`` already reads ``pacts (id, status, timezone, starts_on, ends_at)`` and
``pact_members (pact_id, user_id, weekly_target, left_at)`` (revision 0005) and
``pacts.forfeit_text`` (revision 0006); this revision adds exactly the rest, and its downgrade
revokes exactly what it granted, so 0005's and 0006's grants survive a downgrade.

``down_revision`` is 0010, the landed head: revision 0011 is unused (wp6-projections-replay-ledger
closed as already shipped) and this revision lands first of W12a's migrations.
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0012"
down_revision: str | Sequence[str] | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_GRANTS: tuple[str, ...] = (
    "GRANT SELECT (activated_at, created_at, created_by, length_weeks, pause_requested_by, "
    "paused_until, renewed_at, renewed_from) ON pacts TO ct_jobs",
    "GRANT UPDATE (activated_at, ends_at, pause_requested_by, paused_until, renewed_at, "
    "starts_on, status) ON pacts TO ct_jobs",
    "GRANT SELECT (joined_at, signed_at) ON pact_members TO ct_jobs",
)

_REVOKES: tuple[str, ...] = (
    "REVOKE SELECT (joined_at, signed_at) ON pact_members FROM ct_jobs",
    "REVOKE UPDATE (activated_at, ends_at, pause_requested_by, paused_until, renewed_at, "
    "starts_on, status) ON pacts FROM ct_jobs",
    "REVOKE SELECT (activated_at, created_at, created_by, length_weeks, pause_requested_by, "
    "paused_until, renewed_at, renewed_from) ON pacts FROM ct_jobs",
)


def upgrade() -> None:
    for statement in _GRANTS:
        op.execute(statement)


def downgrade() -> None:
    for statement in _REVOKES:
        op.execute(statement)
