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
