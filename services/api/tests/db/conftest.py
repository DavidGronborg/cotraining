"""Fixtures for the database tests: reachability gate and throwaway databases.

Every test under ``tests/db/`` carries the ``db`` marker. When the compose Postgres on
127.0.0.1:4711 cannot be reached, those tests are skipped with the reason, unless
``COTRAINING_REQUIRE_DB=1`` (set by ``node scripts/check.mjs --full``), in which case the
session fails instead. Each test database is ``ct_test_<hex>``, created and dropped here, so
runs never touch the compose database ``cotraining`` itself.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.db.support import (
    UNREACHABLE,
    TestDb,
    create_database,
    downgrade,
    drop_database,
    probe,
    upgrade,
)

DB_DIR = Path(__file__).resolve().parent


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    for item in items:
        if DB_DIR in Path(str(item.path)).resolve().parents:
            item.add_marker(pytest.mark.db)


@pytest.fixture(scope="session")
def db_reachable() -> bool:
    try:
        probe()
    except Exception as err:  # any failure to connect means unreachable
        if os.environ.get("COTRAINING_REQUIRE_DB") == "1":
            raise RuntimeError(f"{UNREACHABLE}; COTRAINING_REQUIRE_DB=1 forbids skipping") from err
        return False
    return True


@pytest.fixture(autouse=True)
def _require_db(db_reachable: bool) -> None:
    if not db_reachable:
        pytest.skip(UNREACHABLE)


@pytest.fixture
def fresh_db(db_reachable: bool) -> Iterator[TestDb]:
    """An empty database for one test; dropped afterwards."""
    if not db_reachable:
        pytest.skip(UNREACHABLE)
    name = create_database()
    try:
        yield TestDb(name)
    finally:
        drop_database(name)


@pytest.fixture(scope="module")
def migrated_db(db_reachable: bool) -> Iterator[TestDb]:
    """One database upgraded to head per test module; downgraded and dropped at the module's end.

    Module scope, not session: a test that runs before its module first asks for this fixture
    sees a server on which nothing else depends on the ct_* roles, so the downgrade's role drop
    is exercised (``test_migration.py``).
    """
    if not db_reachable:
        pytest.skip(UNREACHABLE)
    name = create_database()
    try:
        upgrade(name)
        yield TestDb(name)
        downgrade(name)
    finally:
        drop_database(name)
