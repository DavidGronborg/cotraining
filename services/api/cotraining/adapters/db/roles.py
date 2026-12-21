"""The ``ct_*`` database roles (ARCHITECTURE 5) and where each one's password comes from.

Each role's password is read from ``COTRAINING_DB_PASSWORD_<ROLE>`` when a migration runs, for
example ``COTRAINING_DB_PASSWORD_CT_API``. Locally that is the dev-only placeholder (W0 decision
8); hosted it is a Key Vault secret David creates. No password is ever written in this repository.
"""

from __future__ import annotations

OWNER = "ct_owner"
"""Owns the tables. It cannot create roles, so an admin login runs migrations (W2 decision 6)."""
API = "ct_api"
"""The API: inserts events, writes projections."""
JOBS = "ct_jobs"
"""The tick, moment and media jobs: inserts events, writes projections."""
ERASURE = "ct_erasure"
"""Anonymisation (ADR-05): may only rewrite ``actor_id`` and clear payload values."""
READONLY = "ct_readonly"
"""Read access for support and reporting."""

ALL_ROLES: tuple[str, ...] = (OWNER, API, JOBS, ERASURE, READONLY)

_ENV_PREFIX = "COTRAINING_DB_PASSWORD_"


def password_env(role: str) -> str:
    """The environment variable holding ``role``'s password."""
    if role not in ALL_ROLES:
        raise ValueError(f"unknown database role {role!r}")
    return _ENV_PREFIX + role.upper()
