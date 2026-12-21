"""Alembic environment (adapted from Alembic's async template): online mode only.

The URL comes from ``config.attributes["url"]`` when a caller (the tests) passes one, else from
``COTRAINING_DATABASE_URL``. Offline SQL generation is refused: revision 0001 binds the role
passwords at run time, and a rendered script would have to carry them.
"""

import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import context
from cotraining.adapters.db.config import database_url

config = context.config

if config.config_file_name is not None and config.attributes.get("configure_logger", True):
    fileConfig(config.config_file_name)

target_metadata = None


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    url = config.attributes.get("url") or database_url()
    connectable = create_async_engine(url, poolclass=pool.NullPool)
    try:
        async with connectable.connect() as connection:
            await connection.run_sync(do_run_migrations)
    finally:
        await connectable.dispose()


if context.is_offline_mode():
    raise RuntimeError("offline SQL generation is not supported: role passwords bind at run time")
asyncio.run(run_async_migrations())
