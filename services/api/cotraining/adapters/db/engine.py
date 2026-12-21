"""The async engine. Pool sizes and timeouts keep SQLAlchemy's defaults until a rule needs one."""

from __future__ import annotations

from sqlalchemy import URL
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from cotraining.adapters.db.config import database_url


def create_engine(url: str | URL) -> AsyncEngine:
    """An asyncpg engine for ``url``."""
    return create_async_engine(url)


def create_engine_from_env() -> AsyncEngine:
    """An asyncpg engine for ``COTRAINING_DATABASE_URL``."""
    return create_engine(database_url())
