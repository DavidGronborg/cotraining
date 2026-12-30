<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-dev-db-test-role-lock | agent: plan:dev-db-test-role-lock -->
# Implementation Plan: dev-db-test-role-lock (serialise the DB tests' role-touching steps across checkouts)

**Research:** `.rpi-tracking/research/2026-12-30/dev-db-test-role-lock-research.md`
**Date:** 2026-12-30
**Task kind:** change - hardens the existing DB test helper; no production code, revision or dependency changes
Recurrence verdict: DOWN - cross-checkout role races on the shared Postgres go down because one server-wide advisory lock in tests/db/support.py serialises every migration call and test-side role statement, and a test with a negative control proves the serialisation

Repo: cotraining, worktree `C:/dev/af-wt/dev-db-test-role-lock`, branch `run/dev-db-test-role-lock`, base `afb9468`. Commands come from the worktree's `CLAUDE.md` and `services/api/AGENTS.md`. Every path below is relative to the worktree. Planned unattended: the research's open-decision defaults are adopted and listed under Open Decisions.

## Overview

Add a session-level `pg_advisory_lock` on a fixed key in the shared `cotraining` admin database (`role_lock()` / `arole_lock()` in `services/api/tests/db/support.py`), route every Alembic call and every test-side `CREATE/ALTER/GRANT/DROP ROLE` group in `tests/db` through it, prove it with a new `tests/db/test_role_lock.py`, and document the rule.

## Objectives

### User Requirements

- "serialise every role-touching migration step across processes on the same server, without slowing a single run noticeably" — Source: STAGE-INPUT task
- "hold a session-level pg_advisory_lock on a fixed key over a connection to the shared ADMIN_DB ... for the duration of each upgrade() and downgrade() call, and route the direct alembic command.upgrade/downgrade calls in tests/db/test_migration_admin.py (and any other direct call research finds) through the same helper" — Source: STAGE-INPUT task (recommended shape; research §Selected Approach adopts it)
- "Also make create_database/drop_database tolerant as needed" — Source: STAGE-INPUT task; research Open Decision 3 finds no need (see Open Decisions)
- "Add a test that proves two concurrent upgrade/downgrade calls are serialised ... with a negative control that fails without the lock), skipped like the rest of tests/db when Postgres is unreachable" — Source: STAGE-INPUT task
- "Document the rule in services/api/AGENTS.md (one or two lines) and the slice's own DECISIONS section" — Source: STAGE-INPUT task
- "No production code path, alembic revision or migration content changes; no new dependency." / "Do not edit apps/, scripts/spikes/, infra/ or services/api/alembic/." — Source: STAGE-INPUT task
- "Verification: node scripts/check.mjs exits 0 with the slice staged", with the collision-retry protocol (wait for no `ct_test_*` database, poll every minute up to 60 minutes, up to 12 reruns, note each) — Source: STAGE-INPUT task

### Derived Objectives

- Cover the test-side role statements (`_database_owner_admin` setup and teardown; the four probe-role tests in `test_migration.py`) — Derived from: research Open Decision 1 (default adopted)
- Close the read-then-act window of the two "roles kept" assertions with one helper that reads the kept set and downgrades under one lock acquisition — Derived from: research Open Decision 2 (option b adopted)
- Never nest the lock: it is taken per step, so a holder never waits on its own key from a second session — Derived from: research §Selected Approach item 6
- A stuck holder surfaces as an error, not a hang: `lock_timeout = '600s'` on the lock connection — Derived from: research Open Decision 4
- The new code passes strict mypy and ruff (`S` rules), as `pyproject.toml` requires — Derived from: research §Evidence (pyproject.toml)

## Root Cause and Fix

N/A - task kind is change: a test-harness hardening. The cause of the collisions (cluster-wide role writes from per-database migrations in parallel processes) is stated in research §Start Gates Premise and is what the lock removes.

## Context

### Files this plan touches

- `services/api/tests/db/support.py` — modify: `ROLE_LOCK_KEY`, `role_lock()`, `arole_lock()`, `upgrade_with()`, `downgrade_with()`, `roles_used_elsewhere()` (moved SQL), `downgrade_reporting_kept()`; `upgrade()`/`downgrade()` route through the lock
- `services/api/tests/db/test_migration_admin.py` — modify: the four direct `command.*` calls (lines 118, 149, 155, 269), `_database_owner_admin` setup and teardown under `arole_lock()`, the kept assertion via `downgrade_reporting_kept`, drop the `command` import and the `_roles_used_elsewhere` import
- `services/api/tests/db/test_migration.py` — modify: `_roles_used_elsewhere` (lines 122-132) replaced by the support helper, `test_downgrade_drops_the_roles_nothing_else_uses` (line 135) via `downgrade_reporting_kept`, four probe-role tests (lines ~224-300) wrapped in `arole_lock()`
- `services/api/tests/db/test_role_lock.py` — add: the lock's tests and negative control
- `services/api/AGENTS.md` — modify: one or two lines after the DB-tests paragraph (line 51)
- `docs/DECISIONS.md` — modify: new section `## W12j decisions (slice dev-db-test-role-lock, 2026-12-30)` directly before `## David's decisions` (line 1000)
- `.rpi-tracking/plans/2026-12-30/dev-db-test-role-lock-plan.md` — this plan; later phases add the changes and review artefacts under `.rpi-tracking/`
- `services/api/tests/db/conftest.py` — read-only reference: imports `upgrade`/`downgrade` from `support` (lines 18-26), so the fixtures get the lock with no edit
- `services/api/alembic/env.py`, `services/api/alembic/versions/0001_domain_events.py` — read-only reference: `asyncio.run` at line 68; the role drops at lines 250-281
- `services/api/cotraining/adapters/db/stats.py:54-55` — read-only reference: the repository's advisory-lock idiom
- `services/api/tests/db/test_trigger.py:202-209` — read-only reference (see Adjacent Code)
- `scripts/check.mjs` — read-only: the verification entry point

### Standards to follow

- `CLAUDE.md` (worktree) Rules — no secrets (only the placeholder `dev-only-not-a-secret`), synthetic data, LF line endings, D6 bounds
- `services/api/AGENTS.md` — DB tests: Alembic only from sync code or `asyncio.to_thread`; NullPool engines disposed in `finally`
- `pyproject.toml` — ruff `E,F,W,I,B,UP,S` (tests ignore `S101`), mypy `strict` over `tests`, pytest `asyncio_mode = "auto"`; f-string SQL carries the existing `# noqa: S608 - <reason>` convention, bound parameters through `text()` need none
- `docs/DECISIONS.md` slice-section convention: `## W<n> decisions (slice <slug>, <date>)`, a one-paragraph lead, numbered items

### External dependencies

- PostgreSQL 16.16 (`cotraining-postgres-1`, host port 4711) advisory locks: `pg_advisory_lock(bigint)`, `pg_advisory_unlock(bigint)`, `lock_timeout`; behaviour measured by the research prototype (strict serialisation of three sessions, 112 ms per acquire and release). No new library: `sqlalchemy`, `asyncpg`, `NullPool`, `alembic` are already imported in `support.py:16-21`.

## Adjacent Code

- `services/api/tests/db/conftest.py:54-82` — `fresh_db`/`migrated_db` call `create_database`, `upgrade`, `downgrade`, `drop_database` from `support`; they inherit the lock through `upgrade`/`downgrade` and do not change.
- `services/api/tests/db/support.py:105-112` — `create_database`/`drop_database` write `pg_database`, not `pg_authid`; `uuid4` names cannot collide and `DROP ... IF EXISTS ... WITH (FORCE)` is idempotent. They stay unchanged (Open Decisions 3).
- `services/api/tests/db/test_trigger.py:202-209` — `GRANT UPDATE (<column>) ON domain_events TO ct_erasure` inside a rolled-back transaction: a table ACL in the test's own database (`pg_class`), not a shared catalog write, so it stays outside the lock.
- About 85 `asyncio.to_thread(upgrade|downgrade, ...)` call sites in `tests/db/test_*.py` — they call the `support` wrappers, so they get the lock with no edit.
- `services/api/cotraining/adapters/db/stats.py:54-55` — production `pg_advisory_xact_lock`; it uses `hashtext(:key)` keys in the application database, so its key space cannot meet the test key in `cotraining` admin DB meaningfully; untouched (production code is out of scope).

## Simplest Version Considered

The smallest change meeting the task's wording: wrap `support.upgrade`/`support.downgrade` and the four direct `command.*` calls in a synchronous `role_lock()`, plus a probe test. This plan adds three things on top, each from a research open decision: an async twin `arole_lock()` so the test-side `CREATE/DROP ROLE` and `GRANT ... TO <admin>` groups (which can deadlock against a locked downgrade's `DROP ROLE`) are serialised too; `downgrade_reporting_kept()` so the two "roles kept" assertions read and act under one lock acquisition instead of failing when another checkout migrates between the read and the downgrade; and a `lock_timeout` so a stuck holder fails loudly. Each is a few lines in files the simplest version already edits.

## Implementation Checklist

### [ ] Phase 1: The lock and the routed helpers in support.py

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `ROLE_LOCK_KEY: int = 7_340_321_001` with a comment ("the one advisory-lock key every test process takes in ADMIN_DB before it writes a cluster-wide role; advisory locks are per database, so it is never taken in a ct_test_ database") and `ROLE_LOCK_TIMEOUT = "600s"` after `HEAD_REVISION` in `services/api/tests/db/support.py` (around line 40)
  - Why: research §Selected Approach design 1, Open Decision 4
  - Success: both constants exist; `grep -n ROLE_LOCK_KEY services/api/tests/db/support.py` shows them
  - Validation: `uv run --directory services/api ruff check tests/db/support.py`
- [ ] Step 1.2: Add `async def _lock_session() -> tuple[AsyncEngine, AsyncConnection]` and `async def _unlock_session(engine, conn)` in `support.py` after `_admin` (line ~102): an AUTOCOMMIT `NullPool` engine on `url_for(ADMIN_DB)` (mirror `_admin`), `await engine.connect()`, `SET lock_timeout = '600s'` (constant, no f-string from input), `SELECT pg_advisory_lock(:key)` with `{"key": ROLE_LOCK_KEY}`; release runs `SELECT pg_advisory_unlock(:key)`, then `conn.close()` and `engine.dispose()` each in `finally` so a failed unlock still closes the session (the server releases a session lock when the session ends). On an error while acquiring, close and dispose before re-raising.
  - Why: research §Selected Approach design 2 and 3; §Conventions (NullPool, dispose in finally)
  - Success: both coroutines exist with full type annotations; `AsyncConnection` imported from `sqlalchemy.ext.asyncio`
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 1.3: Add `role_lock()`, a synchronous `@contextlib.contextmanager` returning `Iterator[None]`, in `support.py`: `loop = asyncio.new_event_loop()`; `engine, conn = loop.run_until_complete(_lock_session())`; `try: yield` `finally: loop.run_until_complete(_unlock_session(engine, conn)); loop.close()` (loop closed in an inner `finally`). Docstring: "Hold the server-wide role lock; call from sync code or a worker thread, never inside a running loop; never nest it."
  - Why: research §Selected Approach design 2 (the prototype's shape, compatible with Alembic's `asyncio.run` inside the held section)
  - Success: `with role_lock(): asyncio.run(asyncio.sleep(0))` runs in a plain thread (proved by the Phase 3 tests)
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 1.4: Add `arole_lock()`, an `@contextlib.asynccontextmanager` returning `AsyncIterator[None]`, in `support.py`: `engine, conn = await _lock_session()`; `try: yield` `finally: await _unlock_session(engine, conn)`. Docstring: the async twin for test bodies already on the event loop; never wrap an `upgrade`/`downgrade` call in it (that call takes the lock itself and would wait on this session until `lock_timeout`).
  - Why: research §Selected Approach design 3
  - Success: function exists, mypy strict clean
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 1.5: Add `upgrade_with(cfg: Config, rev: str = "head") -> None` and `downgrade_with(cfg: Config, rev: str = "base") -> None` in `support.py`, each `with role_lock(): command.upgrade/downgrade(cfg, rev)`; rewrite `upgrade(database, rev)` and `downgrade(database, rev)` (lines 86-91) to `upgrade_with(alembic_config(database), rev)` / `downgrade_with(...)`. Signatures of `upgrade`/`downgrade` unchanged.
  - Why: research §Selected Approach design 4; user requirement (route every Alembic call through the same helper)
  - Success: `grep -n "command\." services/api/tests/db/support.py` shows calls only inside `upgrade_with`/`downgrade_with`
  - Validation: `uv run --directory services/api ruff check tests/db/support.py`
- [ ] Step 1.6: Move the kept-roles query into `support.py` as `ROLES_USED_ELSEWHERE_SQL` (the exact SQL text of `test_migration.py:122-132`) and add `async def roles_used_elsewhere(database: str) -> set[str]` (superuser `engine_for(database)`, NullPool, disposed in `finally`, result intersected with `set(ALL_ROLES)`), then `downgrade_reporting_kept(database: str, rev: str = "base", cfg: Config | None = None) -> set[str]`: `with role_lock(): kept = asyncio.run(roles_used_elsewhere(database)); command.downgrade(cfg or alembic_config(database), rev); return kept`. Sync, so it runs through `asyncio.to_thread` like `downgrade`.
  - Why: research Open Decision 2 option (b); research §Evidence `test_migration.py:114-125`, `test_migration_admin.py:154-170`
  - Success: helper exists; it takes the lock once and does not call `downgrade_with` inside (no nesting)
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 1.7: Extend the module docstring of `support.py` (lines 1-6) with one sentence: every Alembic call and every statement that creates, alters, grants or drops a cluster-wide role runs under `role_lock()`/`arole_lock()`, taken in `ADMIN_DB`.
  - Why: user requirement (document the rule); research §Conventions
  - Success: docstring carries the sentence
  - Validation: (manual verification) read the docstring

### [ ] Phase 2: Route the direct calls and role statements in the migration tests

<!-- parallelizable: false -->

- [ ] Step 2.1: In `services/api/tests/db/test_migration_admin.py`, replace `asyncio.to_thread(command.upgrade, cfg, "head")` at lines 118, 149 and 269 with `asyncio.to_thread(upgrade_with, cfg, "head")`, and the kept-then-downgrade pair at lines 154-155 with `kept = await asyncio.to_thread(downgrade_reporting_kept, fresh_db.name, "base", cfg)`. Import `upgrade_with`, `downgrade_reporting_kept`, `arole_lock` from `tests.db.support`; remove `from alembic import command` (line 34) and `_roles_used_elsewhere` from the `tests.db.test_migration` import (line 46).
  - Why: research §Selected Approach design 5, Open Decision 2; user requirement (route the direct calls)
  - Success: `grep -n "command\.\|_roles_used_elsewhere" services/api/tests/db/test_migration_admin.py` prints nothing
  - Validation: `uv run --directory services/api ruff check tests/db/test_migration_admin.py`
- [ ] Step 2.2: In `_database_owner_admin` (`test_migration_admin.py:80-105`), wrap the setup `_superuser(...)` call (lines 90-99, with the `existing` read before it at lines 84-89, so the role list and the grants are read and written under one acquisition) in `async with arole_lock():`, and wrap the three teardown `_superuser` calls (lines 103-105) in one `async with arole_lock():` inside the `finally`. The `yield` stays outside both, so the upgrade in the body takes its own lock with no nesting.
  - Why: research §Selected Approach design 6, Open Decision 1
  - Success: the `yield admin` line sits outside every `arole_lock()` block
  - Validation: `uv run --directory services/api pytest tests/db/test_migration_admin.py -rs`
- [ ] Step 2.3: In `services/api/tests/db/test_migration.py`, delete `_roles_used_elsewhere` (lines 122-132) and rewrite `test_downgrade_drops_the_roles_nothing_else_uses` (line 135) to `kept = await asyncio.to_thread(downgrade_reporting_kept, fresh_db.name)` in place of the separate read and `downgrade`; update its comment to say the kept set is read under the same lock as the downgrade. Import `downgrade_reporting_kept` and `arole_lock` from `tests.db.support`.
  - Why: research Open Decision 2 option (b)
  - Success: `grep -n "_roles_used_elsewhere" services/api/tests` prints nothing
  - Validation: `uv run --directory services/api ruff check tests/db/test_migration.py`
- [ ] Step 2.4: In `test_migration.py`, wrap the whole body (role creation, the `try` and its `finally: _drop_roles(...)`) of `test_role_setup_runs_as_a_non_superuser_admin`, `test_role_setup_strips_wider_attributes`, `test_role_setup_refuses_a_role_it_cannot_narrow` and `test_failed_password_change_does_not_report_the_value` (lines ~224-300) in `async with arole_lock():`. None of these bodies calls `upgrade`/`downgrade`, so nothing nests.
  - Why: research §Selected Approach design 7, Open Decision 1
  - Success: each of the four tests opens with `async with arole_lock():`; `grep -n "upgrade\|downgrade"` inside those four functions finds nothing
  - Validation: `uv run --directory services/api pytest tests/db/test_migration.py -rs`

### [ ] Phase 3: The lock's own test

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `services/api/tests/db/test_role_lock.py` with a module docstring (what is proved, which test is the negative control) and a helper `_max_overlap(make_guard: Callable[[], AbstractContextManager[object]]) -> int`: two `threading.Thread`s pass a `threading.Barrier(2)`, each enters `make_guard()`, increments a counter under a `threading.Lock`, records the maximum, `time.sleep(0.3)`, decrements, exits; join with a timeout and return the maximum. File sits in `tests/db/`, so `conftest.py:31-35,48-51` adds the `db` marker and skips it when Postgres is down.
  - Why: user requirement (test proving serialisation, skipped like the rest); research §Test design
  - Success: file exists and imports only stdlib plus `tests.db.support`
  - Validation: `uv run --directory services/api ruff check tests/db/test_role_lock.py`
- [ ] Step 3.2: In `test_role_lock.py`, add `test_role_lock_serialises_two_holders` (asserts `_max_overlap(role_lock) == 1`) and the negative control `test_the_probe_sees_an_overlap_without_the_lock` (asserts `_max_overlap(contextlib.nullcontext) == 2`), so the probe is shown able to see an overlap. Both sync tests (they start threads; no running loop is needed).
  - Why: user requirement (negative control that fails without the lock); research §Test design
  - Success: both pass; swapping `role_lock` for `nullcontext` in the first makes it fail (Step 5.2)
  - Validation: `uv run --directory services/api pytest tests/db/test_role_lock.py -rs`
- [ ] Step 3.3: In `test_role_lock.py`, add `test_concurrent_migrations_on_two_databases_both_succeed`: two threads, started through a `Barrier(2)`, each `create_database()`, `upgrade(name)`, `downgrade(name)`, `drop_database(name)` in a `try/finally` that drops the database; collect exceptions from both threads and assert none. Regression test, not the negative control (without the lock the outcome is probabilistic).
  - Why: user requirement ("two concurrent upgrade/downgrade calls are serialised"); research §Test design
  - Success: passes; no `ct_test_*` database is left (`finally`)
  - Validation: `uv run --directory services/api pytest tests/db/test_role_lock.py -rs`
- [ ] Step 3.4: In `test_role_lock.py`, add `test_the_lock_is_released_when_its_body_raises`: in a thread, `with role_lock(): raise RuntimeError` (caught); then a second thread takes `role_lock()` and must finish within 10 s (`thread.join(10)`, assert not alive). Add `test_arole_lock_excludes_role_lock`: inside `async with arole_lock():` start a thread that takes `role_lock()` and sets an `Event`, `await asyncio.sleep(0.3)`, assert the event is not set, leave the block, then `await asyncio.to_thread(thread.join, 10)` and assert the event is set.
  - Why: research §Test design (release on failure); Derived Objective (the async twin shares the key)
  - Success: both pass
  - Validation: `uv run --directory services/api pytest tests/db/test_role_lock.py -rs`

### [ ] Phase 4: Documentation

<!-- parallelizable: false -->

- [ ] Step 4.1: In `services/api/AGENTS.md`, after the paragraph ending "...which makes them fail instead." (line 51), add one or two lines: every Alembic call and every statement that creates, alters, grants or drops a `ct_*` (or other cluster-wide) role runs under `tests.db.support.role_lock()` (sync) or `arole_lock()` (async), a server-wide advisory lock in `ADMIN_DB`, so parallel checkouts on the compose Postgres do not race; a new test calls `upgrade`/`downgrade`/`upgrade_with`/`downgrade_with`, never `alembic.command` directly, and never nests the lock.
  - Why: user requirement (document the rule in services/api/AGENTS.md); research §Selected Approach design 9
  - Success: the lines exist; `grep -n role_lock services/api/AGENTS.md` shows them
  - Validation: (manual verification) read the paragraph
- [ ] Step 4.2: In `docs/DECISIONS.md`, insert `## W12j decisions (slice dev-db-test-role-lock, 2026-12-30)` directly before `## David's decisions` (line 1000): a lead paragraph (developer tooling, test-only, taken unattended on the research's defaults; no revision, production or dependency change; nothing deployed), then numbered items: (1) one server-wide session-level advisory lock in `ADMIN_DB`, key `7_340_321_001`, and why not a per-database lock, an xact lock, a host lock file, a retry or a server per checkout; (2) per step, never nested; (3) test-side role statements are covered; (4) `downgrade_reporting_kept` reads and downgrades under one acquisition, and its residual: the `pg_stat_activity` clause still sees sessions other checkouts open as `ct_*` roles outside the lock; (5) `create_database`/`drop_database` unchanged, and why; (6) `lock_timeout` 600 s; (7) cost about 0.1 s per migration call, accepted; (8) the retries the verification needed against `wp7-triggers-nudges-r1`/`wp4b-pair-chat-api-r3` (filled in by Implement from Step 5.1's log).
  - Why: user requirement (the slice's own DECISIONS section); research §Conventions (slice-section convention)
  - Success: `grep -n "## W12j decisions" docs/DECISIONS.md` prints one line, before `## David's decisions`
  - Validation: `grep -n "^## W12j\|^## David" docs/DECISIONS.md`

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Run project-wide validation from the worktree root, with the slice staged (`git -C C:/dev/af-wt/dev-db-test-role-lock add -A services docs .rpi-tracking`, staging only, never a commit)
  - Commands: `uv sync --project services/api`; `uv run --directory services/api ruff check`; `uv run --directory services/api ruff format --check`; `uv run --directory services/api mypy`; `uv run --directory services/api pytest tests/db -rs` (confirm no `skipped` line names Postgres unreachable); `node scripts/check.mjs`
  - Collision protocol (task note): when a run fails with `tuple concurrently updated`, a duplicate `pg_authid_rolname_index` key or `deadlock detected` in a test this slice does not own, wait until `docker exec cotraining-postgres-1 psql -U cotraining -d cotraining -Atc "select count(*) from pg_database where datname like 'ct\_test\_%'"` prints `0` (poll every minute, up to 60 minutes), then rerun, up to 12 times; log each retry (time, failing test, error) in the changes log and in DECISIONS item 8.
- [ ] Step 5.2: Negative control by hand: temporarily replace `role_lock` with `contextlib.nullcontext` in `test_role_lock_serialises_two_holders` only, run `uv run --directory services/api pytest tests/db/test_role_lock.py -k serialises -rs`, confirm it fails with `2 == 1`, then revert that one edit (the file is new and uncommitted, so `git checkout --` cannot restore it) and confirm `grep -n "_max_overlap(role_lock) == 1" services/api/tests/db/test_role_lock.py` prints the line and the test passes again. Record the failing output in the changes log.
- [ ] Step 5.3: Scope check: `git -C C:/dev/af-wt/dev-db-test-role-lock status --short` lists only the files in "Files this plan touches" plus `.rpi-tracking/`; nothing under `apps/`, `scripts/spikes/`, `infra/`, `services/api/alembic/`, `services/api/cotraining/`; no change to `pyproject.toml` or `uv.lock`.
- [ ] Step 5.4: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 5.5: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole verification passes with the slice staged — Command: `node scripts/check.mjs` (exit 0) — Traces to: user requirement (Verification)
- The lock serialises and the probe can see an overlap — Command: `uv run --directory services/api pytest tests/db/test_role_lock.py -rs` (all pass, none skipped while Postgres is up) — Traces to: user requirement (test with negative control)
- The migration tests still pass through the routed helpers — Command: `uv run --directory services/api pytest tests/db/test_migration.py tests/db/test_migration_admin.py -rs` — Traces to: research §Selected Approach 5-7
- No direct Alembic call outside the helper — Command: `grep -rnE "command\.(upgrade|downgrade)" services/api/tests` prints only `support.py` lines inside `upgrade_with`, `downgrade_with`, `downgrade_reporting_kept` — Traces to: user requirement (route every direct call)
- Strict types and lint — Command: `uv run --directory services/api mypy` and `uv run --directory services/api ruff check` exit 0 — Traces to: research §Evidence (pyproject.toml)
- No forbidden path or dependency changed — Command: `git -C C:/dev/af-wt/dev-db-test-role-lock diff --cached --name-only` lists nothing under `apps/`, `scripts/spikes/`, `infra/`, `services/api/alembic/`, `services/api/cotraining/`, and neither `pyproject.toml` nor `uv.lock` — Traces to: user requirement (bounds)

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Two checkouts running `pytest tests/db` at the same time both go green — How to verify: once `wp7-triggers-nudges-r1` and `wp4b-pair-chat-api-r3` carry this slice (after it lands), run the DB suite in two worktrees at once and compare — Traces to: research §Potential Next Research; user requirement (serialise across processes)
- A single run is not noticeably slower — How to verify: compare the `pytest tests/db` wall time printed by Step 5.1 with a run on `main` at a quiet moment (expected: about +0.1 s per migration call, order of 10-15 s per suite) — Traces to: user requirement ("without slowing a single run noticeably")

## Testing

Characterisation first: the existing `tests/db` suite (fixtures, about 85 routed `upgrade`/`downgrade` call sites, `test_migration.py`, `test_migration_admin.py`) is the characterisation of today's behaviour; it must stay green unchanged except for the routed call sites, since the lock only adds waiting. New suite `tests/db/test_role_lock.py`: a deterministic overlap probe with the lock (max 1) and the negative control without it (max 2); a concurrent create-upgrade-downgrade-drop on two fresh databases; release when the body raises; the async twin excludes the sync form. The hand negative control in Step 5.2 shows the serialisation test itself fails when the lock is removed. Everything runs on synthetic throwaway databases on the local compose server; no client endpoint, no secret.

Why it was not caught: N/A - change, not a bug fix; the race appears only when two processes share the server, which no single-run test exercised.

## Falsifiable Verification

- `role_lock()` admits one holder at a time across sessions. Fails when: `test_role_lock_serialises_two_holders` reports `assert 2 == 1`.
- The probe can observe an overlap, so the previous claim is not vacuous. Fails when: `test_the_probe_sees_an_overlap_without_the_lock` reports `assert 1 == 2`.
- Two concurrent full migrations on two databases both succeed. Fails when: `test_concurrent_migrations_on_two_databases_both_succeed` reports a `DBAPIError` with `tuple concurrently updated`, `pg_authid_rolname_index` or `deadlock detected`.
- A raising body does not leave the lock held. Fails when: `test_the_lock_is_released_when_its_body_raises` finds the second thread still alive after 10 s.
- `arole_lock()` and `role_lock()` share the key. Fails when: `test_arole_lock_excludes_role_lock` sees the event set while the async lock is held.
- No Alembic call bypasses the lock. Fails when: `grep -rnE "command\.(upgrade|downgrade)" services/api/tests` prints a line outside `support.py`'s three helpers.
- The lock never nests. Fails when: any `tests/db` test hangs until `lock_timeout` and fails with `canceling statement due to lock timeout` (SQLSTATE `55P03`).
- The slice stays inside its bounds. Fails when: `git -C C:/dev/af-wt/dev-db-test-role-lock diff --cached --name-only` lists a path under `apps/`, `scripts/spikes/`, `infra/`, `services/api/alembic/`, `services/api/cotraining/`, or `pyproject.toml`/`uv.lock`.
- The verification is green. Fails when: `node scripts/check.mjs` exits non-zero after the 12 allowed reruns.

## Bug Class and Guard

N/A - task kind is change; the plan adds a helper and its tests, and the class/guard count applies to bug fixes.

## Risks

- Nested acquisition (an `arole_lock()` block around an `upgrade`) deadlocks the test against itself until `lock_timeout` — Mitigation: per-step rule (Steps 1.4, 2.2, 2.4 keep every `upgrade`/`downgrade` outside `arole_lock()`); `lock_timeout` 600 s turns a mistake into a named failure; AGENTS.md states the rule.
- Other workflows (`wp7-triggers-nudges-r1`, `wp4b-pair-chat-api-r3`) still run without the lock, so verification can fail on their collisions — Mitigation: the task's wait-and-rerun protocol in Step 5.1, each retry logged.
- The "roles kept" assertions can still fail when another checkout holds a session as a `ct_*` role outside the lock (`pg_stat_activity` clause of revision 0001) — Mitigation: read and downgrade under one acquisition narrows it; the residual is named in DECISIONS item 4 and covered by the retry protocol.
- A private event loop in a worker thread conflicts with Alembic's `asyncio.run` — Mitigation: the research prototype ran exactly this shape; `test_concurrent_migrations_on_two_databases_both_succeed` exercises it with real migrations.
- Added wall time — Mitigation: measured 112 ms per call; checked manually against `main` (Success Criteria, Manual).
- A killed run leaves the lock held — Mitigation: session-level locks are released when the session's connection closes, which a killed process does; `test_the_lock_is_released_when_its_body_raises` covers the in-process failure path.

## Open Decisions (resolve before implementing)

All defaults below are adopted for implementation, because nobody can be asked (unattended); David may override any at the plan gate.

- Cover the test-side role statements, not only `upgrade`/`downgrade` (research OD 1) — Recommended: cover them (Steps 2.2, 2.4). Impact if deferred: `DROP ROLE`/`GRANT ... TO <admin>` from `_database_owner_admin` can still deadlock with another checkout's downgrade.
- Close the read-then-act window in the two "roles kept" tests (research OD 2) — Recommended: option (b), `downgrade_reporting_kept` (Steps 1.6, 2.1, 2.3), with the residual stated in DECISIONS. Impact if deferred: those two tests keep failing whenever another checkout migrates between the read and the downgrade.
- Make `create_database`/`drop_database` tolerant (task wording "as needed"; research OD 3) — Recommended: leave unchanged; no evidence of a failure there (uuid4 names, idempotent forced drop, no `pg_authid` write). Impact if deferred: none known; revisit only on an observed failure.
- Lock wait bound (research OD 4) — Recommended: `lock_timeout = '600s'`. Impact if deferred: a stuck holder would hang the suite silently.
- Per-call cost (research OD 5) — Recommended: accept about 0.1 s per migration call. Impact if deferred: none; the alternative (a persistent connection) cannot release between calls.

## Out of Scope

- Any change under `services/api/alembic/` (revisions, `env.py`) — Reason: task bounds; migration content stays frozen.
- Production code (`services/api/cotraining/`), including `adapters/db/stats.py` — Reason: task bounds ("no production code path").
- `apps/`, `scripts/spikes/`, `infra/` (including a Postgres per checkout, research Alternative E) — Reason: task bounds.
- A new dependency (`pytest-xdist`, a file-lock library) — Reason: task bounds ("no new dependency").
- `scripts/check.mjs` holding one lock for the whole pytest run — Reason: research §Potential Next Research; it would make checkouts strictly sequential and is a separate decision.
- Retrying failed migrations on SQLSTATE `XX000`/`23505`/`40P01` — Reason: research Alternative D; hides the race and weakens the failure tests.
- A scrub of leaked `ct_test_*` databases and `probe_*` roles after killed runs — Reason: research §Potential Next Research; no leak found today.
- `test_trigger.py`'s column `GRANT ... ON domain_events` — Reason: a per-database ACL, not a cluster-wide role write (Adjacent Code).
- Any deploy, `az`, `gh` or `eas` call, git remote, commit or push — Reason: D6 bounds and the main session owns commits.
