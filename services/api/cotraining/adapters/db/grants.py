"""The declared grant matrix: every privilege a ``ct_*`` role holds, per table and column.

This is what the head revision must produce: ``tests/db/test_grants.py`` compares the
database's catalogs with this mapping after ``upgrade head``. Revisions never import it; each
writes its grants as literals (frozen history, W2 decision 8), so editing this mapping without a
revision that grants the change fails that test. A migration that adds a table adds its entry
here in the same slice; a table without an entry fails that test too. There is no ``ALTER DEFAULT
PRIVILEGES``: a table-level default would grant columns (``snap_moments.fire_at``) that a role
must never read, and a column-level REVOKE cannot narrow a table-level GRANT.

``ct_owner`` has no entry: it owns the tables.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from cotraining.adapters.db.roles import API, ERASURE, JOBS, READONLY


@dataclass(frozen=True, slots=True)
class RoleGrant:
    """One role's privileges on one table: table-wide, and per privilege the columns it covers."""

    table_privileges: frozenset[str] = frozenset()
    column_privileges: Mapping[str, frozenset[str]] = field(default_factory=dict)


_EVENT_WRITER = RoleGrant(
    column_privileges={
        # The content columns only: without INSERT on seq, OVERRIDING SYSTEM VALUE is refused.
        "INSERT": frozenset({"pact_id", "actor_id", "type", "payload", "occurred_at"}),
        # INSERT ... RETURNING seq needs SELECT on seq; nothing else is readable (W2 decision 3).
        "SELECT": frozenset({"seq"}),
    },
)

GRANTS: Mapping[str, Mapping[str, RoleGrant]] = {
    "domain_events": {
        API: _EVENT_WRITER,
        JOBS: _EVENT_WRITER,
        ERASURE: RoleGrant(
            column_privileges={
                "UPDATE": frozenset({"actor_id", "payload"}),
                "SELECT": frozenset({"seq", "pact_id", "actor_id", "payload"}),
            },
        ),
        READONLY: RoleGrant(table_privileges=frozenset({"SELECT"})),
    },
}
