"""Connection settings read from the environment (W0 decision 6: W2 is the first consumer).

The connection URL is not a numeric rule, so it stays out of ``cotraining.settings``.
"""

from __future__ import annotations

import os

DATABASE_URL_ENV = "COTRAINING_DATABASE_URL"


def database_configured() -> bool:
    """Whether ``COTRAINING_DATABASE_URL`` is set; reads nothing else, opens nothing."""
    return bool(os.environ.get(DATABASE_URL_ENV))


def database_url() -> str:
    """The SQLAlchemy URL (``postgresql+asyncpg://...``) from ``COTRAINING_DATABASE_URL``."""
    url = os.environ.get(DATABASE_URL_ENV)
    if not url:
        raise RuntimeError(f"{DATABASE_URL_ENV} is not set")
    return url


# W10 (wp9-erasure-export-retention): the tick's erasure step logs in as ct_erasure with its own
# URL, so the privileged credential never reaches the API; the export sink's local directory.
ERASURE_DATABASE_URL_ENV = "COTRAINING_DATABASE_URL_ERASURE"
EXPORT_DIR_ENV = "COTRAINING_EXPORT_DIR"


def erasure_database_url() -> str | None:
    """The ``ct_erasure`` login's URL from ``COTRAINING_DATABASE_URL_ERASURE``, or ``None``."""
    return os.environ.get(ERASURE_DATABASE_URL_ENV) or None


def export_dir() -> str | None:
    """The export sink's directory from ``COTRAINING_EXPORT_DIR``, or ``None`` when unset."""
    return os.environ.get(EXPORT_DIR_ENV) or None
