"""PostgreSQL through SQLAlchemy 2 async (asyncpg): engine, unit of work, roles and grants.

Alembic migrations live in ``services/api/alembic/``; revision ``0001`` creates ``domain_events``,
its append-only trigger and the ``ct_*`` roles declared in ``roles`` and ``grants``.
"""
