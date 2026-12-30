"""the pair chat: one timeline per pact, text messages and reactions (E4-11, AC-4.14).

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-30

Expand only (W12a, wp4b-pair-chat-api; cotraining-D10: text over plain HTTP before the WP4 gate,
no realtime): one new table and its grants. Nothing of revisions 0001 to 0013 is touched.

- ``timeline_items``: the pact's one thread (SPEC A8: the timeline reshaped, not a second system).
  ``seq`` is the server-time order and the list's cursor. ``kind`` is a closed list, ``message``
  or ``reaction`` today; a later revision widens the CHECK (``chat_snap``,
  ``nudge`` and the system items after the WP4 gate, D6). A message holds ``body`` (NULL only
  after erasure); a reaction points at a message of the same pact (``ref_id``, a composite key
  with ``pact_id``) and holds a closed ``reaction`` code. One reaction per member, message and
  code (``ux_timeline_items_reaction``): a repeat is an ``ON CONFLICT DO NOTHING`` receipt. The
  body's length is not a CHECK: the limit is a setting (``chat_message_max_chars``), enforced by
  the request model and the service.

``ct_api`` reads and inserts the table and never updates or deletes it (a message cannot be edited
or deleted in this slice). ``ct_readonly`` reads every column except ``body``. ``ct_erasure``
reads ``actor_id`` and ``kind`` and updates only ``body``: exactly what the completion step's
``UPDATE timeline_items SET body = NULL WHERE actor_id = :user_id AND kind = 'message'`` needs.
``ct_jobs`` gets nothing (no job reads the chat).

Frozen history: role names and grants are literals, never imported from ``cotraining`` (W2
decision 8); ``cotraining.adapters.db.grants`` declares the same matrix for the head, and
``tests/db/test_grants.py`` compares the two. For the ownership change of the table a
non-superuser admin grants ``ct_owner`` CREATE on ``public`` and revokes it after, as 0009 does.
This revision sits on 0013 (the landed head, W12a wp7-triggers-nudges, 67bdffe; round 4 of the
slice); 0015 (wp4-session-start-draw) re-points its ``down_revision`` when it lands later.

Downgrade recovery path: the downgrade refuses while the table holds any row: a chat message is
user state that no replay rebuilds. To downgrade with rows present, export them and delete them
by hand first (a destructive step for a human, never this revision).
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0014"
down_revision: str | Sequence[str] | None = "0013"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES: tuple[str, ...] = ("timeline_items",)

_EXPAND: tuple[str, ...] = (
    """
    CREATE TABLE timeline_items (
        id uuid PRIMARY KEY,
        seq bigint GENERATED ALWAYS AS IDENTITY NOT NULL,
        pact_id uuid NOT NULL REFERENCES pacts (id),
        actor_id uuid NOT NULL REFERENCES users (id),
        kind text NOT NULL,
        ref_id uuid NULL,
        body text NULL,
        reaction text NULL,
        created_at timestamptz NOT NULL,
        CONSTRAINT uq_timeline_items_seq UNIQUE (seq),
        CONSTRAINT uq_timeline_items_id_pact UNIQUE (id, pact_id),
        CONSTRAINT fk_timeline_items_ref FOREIGN KEY (ref_id, pact_id)
            REFERENCES timeline_items (id, pact_id),
        CONSTRAINT ck_timeline_items_kind CHECK (kind IN ('message', 'reaction')),
        CONSTRAINT ck_timeline_items_reaction_code CHECK (reaction IS NULL
            OR reaction IN ('thumbs_up', 'strong', 'clap', 'heart')),
        CONSTRAINT ck_timeline_items_shape CHECK (
            (kind = 'message' AND ref_id IS NULL AND reaction IS NULL)
            OR (kind = 'reaction' AND body IS NULL AND ref_id IS NOT NULL
                AND reaction IS NOT NULL)
        )
    )
    """,
    "CREATE INDEX ix_timeline_items_pact_seq ON timeline_items (pact_id, seq)",
    # One reaction per member, message and code: a repeat is the first one's receipt.
    "CREATE UNIQUE INDEX ux_timeline_items_reaction "
    "ON timeline_items (ref_id, actor_id, reaction) WHERE kind = 'reaction'",
)

_GRANTS: tuple[str, ...] = (
    "GRANT SELECT, INSERT ON timeline_items TO ct_api",
    "GRANT SELECT (id, seq, pact_id, actor_id, kind, ref_id, reaction, created_at) "
    "ON timeline_items TO ct_readonly",
    "GRANT SELECT (actor_id, kind) ON timeline_items TO ct_erasure",
    "GRANT UPDATE (body) ON timeline_items TO ct_erasure",
)

_REVOKES: tuple[str, ...] = (
    "REVOKE UPDATE (body) ON timeline_items FROM ct_erasure",
    "REVOKE SELECT (actor_id, kind) ON timeline_items FROM ct_erasure",
    "REVOKE SELECT (id, seq, pact_id, actor_id, kind, ref_id, reaction, created_at) "
    "ON timeline_items FROM ct_readonly",
    "REVOKE SELECT, INSERT ON timeline_items FROM ct_api",
)

# The downgrade's guard: a chat item is user state no replay rebuilds.
_REFUSE_WITH_ROWS = """
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM timeline_items) THEN
        RAISE EXCEPTION 'timeline items exist: export and delete them before downgrading 0014';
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
    for statement in _REVOKES:
        op.execute(statement)
    for table in reversed(TABLES):
        op.execute(f"DROP TABLE IF EXISTS {table}")
