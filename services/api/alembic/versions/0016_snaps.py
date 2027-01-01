"""snaps: one row per stored snap image, its upload and its processed renditions.

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-31

Expand only (W14a, wp4-media-pipeline; SPEC AC-4.1 to AC-4.4, SPEC data model; ARCHITECTURE 3
and 7; cotraining-D12): one new table and its grants, and one column grant on ``users``: ``ct_jobs``
reads ``erasure_requested_at`` (rework round 2, F-C1). No table or column of revisions 0001 to 0015
changes.

- ``snaps``: one row per image a member takes in a live camera session, one blob path per row.
  ``side`` is ``front`` or ``back``; ``status`` moves ``pending_upload`` (an upload URL issued),
  ``uploaded`` (the client said complete and the blob is there), ``processing`` (claimed by the
  media job), ``ready`` (renditions in ``proofs``), ``failed`` (after ``media_max_attempts``),
  ``rejected`` (complete found it too large or of another type), ``expired`` (retention, day 91)
  and ``erased`` (account deletion). ``upload_blob`` names the raw upload in ``uploads``,
  ``display_blob`` and ``thumb_blob`` the renditions in ``proofs``: names, never URLs.
  ``moment_id`` is NULL until the moment job's slice binds a snap to its triggered moment
  (DECISIONS W14a item 1). ``attempts`` and ``claimed_at`` are the media job's bookkeeping.

Least privilege (``cotraining.adapters.db.grants``): ``ct_api`` reads every column but
``claimed_at``, inserts, and updates only what ``complete`` writes (``status``, ``byte_size``,
``uploaded_at``, ``failure_code``, ``upload_blob``); it never deletes. ``ct_jobs`` (the media job
and the tick's retention) reads the table and updates only the processing and retention columns,
and reads ``users.erasure_requested_at`` so the media job refuses an erasing owner's snap.
``ct_erasure`` reads ``user_id`` and updates only the columns erasure clears. ``ct_readonly`` reads
every column but the three blob names.

The downgrade revokes the ``users`` column grant (nothing it did not grant; the table's grants go
with it) and drops the table. Recovery path: the rows say which blobs belong to which session;
before real users (cotraining-D12) every row is synthetic, raw uploads age out of ``uploads``
after a day and renditions out of ``proofs`` after 90 days by the storage lifecycle rules, so a
dropped table leaves no blob forever.

Frozen history: role names and grants are literals, never imported from ``cotraining`` (W2
decision 8); ``tests/db/test_grants.py`` compares them with the declared head matrix. For the
ownership change a non-superuser admin grants ``ct_owner`` CREATE on ``public`` and revokes it
after, as revisions 0001 to 0006 and 0008 to 0015 do.
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0016"
down_revision: str | Sequence[str] | None = "0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TABLES: tuple[str, ...] = ("snaps",)

_EXPAND: tuple[str, ...] = (
    """
    CREATE TABLE snaps (
        id uuid PRIMARY KEY,
        user_id uuid NOT NULL REFERENCES users (id),
        planned_session_id uuid NOT NULL REFERENCES planned_sessions (id),
        moment_id uuid NULL REFERENCES snap_moments (id),
        side text NOT NULL,
        status text NOT NULL,
        content_type text NOT NULL,
        byte_size integer NULL,
        upload_blob text NULL,
        display_blob text NULL,
        thumb_blob text NULL,
        attempts integer NOT NULL DEFAULT 0,
        failure_code text NULL,
        claimed_at timestamptz NULL,
        created_at timestamptz NOT NULL,
        upload_expires_at timestamptz NOT NULL,
        uploaded_at timestamptz NULL,
        ready_at timestamptz NULL,
        expired_at timestamptz NULL,
        CONSTRAINT ck_snaps_side CHECK (side IN ('front', 'back')),
        CONSTRAINT ck_snaps_status CHECK (status IN ('pending_upload', 'uploaded', 'processing',
            'ready', 'failed', 'rejected', 'expired', 'erased')),
        CONSTRAINT ck_snaps_byte_size CHECK (byte_size IS NULL OR byte_size >= 0),
        CONSTRAINT ck_snaps_attempts CHECK (attempts >= 0),
        CONSTRAINT ck_snaps_failure_code CHECK (failure_code IS NULL OR failure_code IN (
            'unsupported_type', 'too_large', 'empty', 'not_an_image', 'too_many_pixels',
            'storage_error', 'missing_upload'))
    )
    """,
    "CREATE INDEX ix_snaps_status_claimed ON snaps (status, claimed_at)",
    "CREATE INDEX ix_snaps_session ON snaps (planned_session_id, side)",
    "CREATE INDEX ix_snaps_user ON snaps (user_id)",
)

_GRANTS: tuple[str, ...] = (
    # ct_api: upload intent inserts the row; complete marks it uploaded or rejected.
    "GRANT SELECT (id, user_id, planned_session_id, moment_id, side, status, content_type, "
    "byte_size, upload_blob, display_blob, thumb_blob, attempts, failure_code, created_at, "
    "upload_expires_at, uploaded_at, ready_at, expired_at) ON snaps TO ct_api",
    "GRANT INSERT ON snaps TO ct_api",
    "GRANT UPDATE (status, byte_size, uploaded_at, failure_code, upload_blob) ON snaps TO ct_api",
    # ct_jobs: the media job claims and finishes rows; the tick's retention expires them.
    "GRANT SELECT ON snaps TO ct_jobs",
    "GRANT UPDATE (status, attempts, claimed_at, failure_code, display_blob, thumb_blob, "
    "upload_blob, ready_at, expired_at) ON snaps TO ct_jobs",
    # ct_jobs: the media job refuses a snap whose owner's deletion is requested (rework round 2).
    "GRANT SELECT (erasure_requested_at) ON users TO ct_jobs",
    # ct_erasure: the completion step clears the erased user's rows (the row stays).
    "GRANT SELECT (user_id) ON snaps TO ct_erasure",
    "GRANT UPDATE (status, byte_size, upload_blob, display_blob, thumb_blob, failure_code) "
    "ON snaps TO ct_erasure",
    # ct_readonly: everything but the blob names.
    "GRANT SELECT (id, user_id, planned_session_id, moment_id, side, status, content_type, "
    "byte_size, attempts, failure_code, claimed_at, created_at, upload_expires_at, uploaded_at, "
    "ready_at, expired_at) ON snaps TO ct_readonly",
)

# The one grant on an earlier table, revoked by the downgrade.
_REVOKES: tuple[str, ...] = ("REVOKE SELECT (erasure_requested_at) ON users FROM ct_jobs",)

# Temporary, for a non-superuser admin only: ct_owner needs CREATE on the schema to become an owner.
# Literals, not imported from earlier revisions (frozen history).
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
    # Recovery path in the module docstring: the table's grants and indexes go with it.
    for statement in _REVOKES:
        op.execute(statement)
    for table in reversed(TABLES):
        op.execute(f"DROP TABLE IF EXISTS {table}")
