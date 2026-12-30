"""The role lock serialises the DB tests' role-touching steps across processes (W12j).

Every Alembic call and every test-side role statement runs under ``support.role_lock()`` (or
``arole_lock()``), one session-level advisory lock taken in ``ADMIN_DB``, so two checkouts that
share the compose Postgres no longer race on ``pg_authid`` and the role grants. The overlap probe
shows the lock admits one holder at a time; ``test_the_probe_sees_an_overlap_without_the_lock`` is
the negative control: the same probe without the lock sees both holders inside at once, so the
first claim is not vacuous. Every database here is a synthetic throwaway ``ct_test_`` database.
"""

from __future__ import annotations

import asyncio
import contextlib
import threading
import time
from collections.abc import Callable
from contextlib import AbstractContextManager

from tests.db.support import (
    arole_lock,
    create_database,
    downgrade,
    drop_database,
    role_lock,
    upgrade,
)

HOLD_S = 0.3
JOIN_S = 60.0


def _max_overlap(make_guard: Callable[[], AbstractContextManager[object]]) -> int:
    """Two threads enter ``make_guard()`` together; the most that were inside at once."""
    barrier = threading.Barrier(2)
    counter = threading.Lock()
    inside = 0
    most = 0
    errors: list[BaseException] = []

    def hold() -> None:
        nonlocal inside, most
        try:
            barrier.wait(timeout=JOIN_S)
            with make_guard():
                with counter:
                    inside += 1
                    most = max(most, inside)
                time.sleep(HOLD_S)
                with counter:
                    inside -= 1
        except BaseException as err:  # reported by the caller
            errors.append(err)

    threads = [threading.Thread(target=hold) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(JOIN_S)
        assert not thread.is_alive()
    assert errors == []
    return most


def test_role_lock_serialises_two_holders() -> None:
    assert _max_overlap(role_lock) == 1


def test_the_probe_sees_an_overlap_without_the_lock() -> None:
    # Negative control: without the lock both threads are inside together.
    assert _max_overlap(contextlib.nullcontext) == 2


def test_concurrent_migrations_on_two_databases_both_succeed() -> None:
    barrier = threading.Barrier(2)
    errors: list[BaseException] = []

    def migrate() -> None:
        try:
            barrier.wait(timeout=JOIN_S)
            name = create_database()
            try:
                upgrade(name)
                downgrade(name)
            finally:
                drop_database(name)
        except BaseException as err:  # reported by the test
            errors.append(err)

    threads = [threading.Thread(target=migrate) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(600)
        assert not thread.is_alive()
    assert errors == []


def test_the_lock_is_released_when_its_body_raises() -> None:
    def fail_inside() -> None:
        with contextlib.suppress(RuntimeError), role_lock():
            raise RuntimeError("synthetic failure inside the lock")

    first = threading.Thread(target=fail_inside)
    first.start()
    first.join(JOIN_S)
    assert not first.is_alive()

    acquired = threading.Event()

    def take() -> None:
        with role_lock():
            acquired.set()

    second = threading.Thread(target=take)
    second.start()
    second.join(10)
    assert not second.is_alive()
    assert acquired.is_set()


async def test_arole_lock_excludes_role_lock() -> None:
    acquired = threading.Event()

    def take() -> None:
        with role_lock():
            acquired.set()

    thread = threading.Thread(target=take)
    async with arole_lock():
        thread.start()
        await asyncio.sleep(HOLD_S)
        assert not acquired.is_set()
    await asyncio.to_thread(thread.join, 10)
    assert acquired.is_set()
