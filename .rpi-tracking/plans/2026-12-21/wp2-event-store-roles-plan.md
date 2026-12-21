<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: plan:wp2-event-store-roles -->
# Implementation Plan: wp2-event-store-roles (Alembic base, `domain_events` with its trigger, `ct_*` roles, one-event-per-command helper)

**Research:** `.rpi-tracking/research/2026-12-21/wp2-event-store-roles-research.md`
**Date:** 2026-12-21
**Task kind:** new - STAGE-INPUT `taskKind`; research Start Gates: already shipped NO, no DB code exists (`services/api/pyproject.toml:7-10`)
Recurrence verdict: DOWN - the class "an event row changed or deleted after it was written, or a command that writes zero or two events" goes down through a database trigger refusing UPDATE, DELETE and TRUNCATE, a grant-matrix test against `information_schema`, and one `run_command` helper that rolls back on any count but one

Repository: worktree `C:/dev/af-wt/wp2-event-store-roles` of `C:/dev/cotraining`, branch `run/wp2-event-store-roles`, base commit `50b18a6`. Every path below is relative to the worktree. Commands come from the worktree's `CLAUDE.md` and `services/api/AGENTS.md`, never the platform's. Start gates (research `### Start Gates`): none blocks. This plan was written unattended; the Agent tool was not available, so no design subagent ran.

## Overview

Add SQLAlchemy 2 async, asyncpg and Alembic to `services/api`, an Alembic base whose revision `0001` creates the append-only `domain_events` table with its guard trigger and the five `ct_*` roles with least-privilege grants, a `cotraining.app` helper that makes one command write exactly one event in its transaction, and integration tests against the compose Postgres on port 4711 that `node scripts/check.mjs --full` runs.

## Objectives

### User Requirements

- "SQLAlchemy and Alembic (pinned, added to services/api/pyproject.toml and uv.lock: this slice is the only W2 slice allowed to change them)" — Source: task (STAGE-INPUT `task`)
- "an Alembic base with the first migration creating `domain_events` (append-only: a trigger refuses UPDATE and DELETE except the erasure path ADR-05 names)" — Source: task; SPEC AC-X2 (SPEC.md:105); TECH-SPEC ADR-05 (TECH-SPEC.md:88-92)
- "the `ct_*` database roles with least privilege as ARCHITECTURE names them" — Source: task; ARCHITECTURE.md:276-286
- "a one-event-per-command helper in the application layer (one command writes exactly one event in its transaction)" — Source: task; AC-X2; ARCHITECTURE.md:79
- "Migrations are expand-contract and reversible (downgrade works)" — Source: task; platform CLAUDE.md non-negotiable 6
- "Integration tests against the compose Postgres (port per CLAUDE.md), test first" — Source: task; worktree CLAUDE.md Ports (postgres 4711); AGENTS.md Conventions (test first)
- "Record unattended decisions in docs/DECISIONS.md under a heading `W2 decisions (slice wp2-event-store-roles, 2026-12-21)`" — Source: task
- File ownership: pyproject, uv.lock, `alembic*`, the persistence package, `cotraining/app/` for the helper, `infra/compose.yaml` only if a migration step is needed; not `cotraining/domain/`, `packages/`, `apps/`, `scripts/check.mjs` or `.github/` unless unavoidable, and a `check.mjs` change is explained in DECISIONS.md — Source: task
- D6 bounds: synthetic only, no secrets (dev-only placeholder as W0 decision 8), no cloud call, no git remote — Source: task; worktree CLAUDE.md Rules
- Verification: `node scripts/check.mjs --full` exits 0; the migration upgrades and downgrades cleanly against compose Postgres; negative controls: an UPDATE on `domain_events` is refused by the trigger, and a role without the grant cannot write — Source: task

### Derived Objectives

- The persistence package is `cotraining.adapters.db` — Derived from: research Assumption A1 (ARCHITECTURE.md:80; `services/api/AGENTS.md` Boundaries)
- New runtime dependencies are pinned with `==` — Derived from: research A2 (the task says "pinned")
- `ct_api` and `ct_jobs` get `INSERT` plus column `SELECT (seq)`, because `INSERT ... RETURNING seq` is refused without it — Derived from: research Experiment; research D2
- The trigger refuses TRUNCATE as well, and DELETE for `ct_erasure` too; `ct_erasure` may change only `actor_id` and may only remove or null payload values — Derived from: research Selected Approach 3; D3
- A grant-matrix guard test fails when a later table is added without a declared matrix entry — Derived from: research Selected Approach 4
- DB tests skip visibly when Postgres is unreachable, and fail instead of skipping under `--full` — Derived from: research D1 (pytest runs before any compose service in `scripts/check.mjs`)
- Docs ship with the code: `services/api/AGENTS.md` (adapters, migrate command, DB tests) and `docs/DECISIONS.md` — Derived from: AGENTS.md Conventions; platform CLAUDE.md non-negotiable 7

## Root Cause and Fix

N/A - new work: there is no defect; the slice adds the persistence base.

## Context

### Files this plan touches

- `services/api/pyproject.toml` — modify: runtime deps `sqlalchemy[asyncio]`, `asyncpg`, `alembic` (`==`), dev dep `pytest-asyncio` (`==`), pytest `markers` and asyncio options
- `services/api/uv.lock` — modify: regenerated by `uv lock`
- `services/api/alembic.ini` — add: script location, no URL
- `services/api/alembic/env.py` — add: async env (`run_sync` on an `AsyncEngine`)
- `services/api/alembic/script.py.mako` — add: revision template (from Alembic's async template)
- `services/api/alembic/versions/0001_domain_events.py` — add: roles, table, index, trigger function, triggers, grants; `upgrade` and `downgrade`
- `services/api/cotraining/adapters/__init__.py` — add: package docstring
- `services/api/cotraining/adapters/db/__init__.py` — add: package docstring
- `services/api/cotraining/adapters/db/roles.py` — add: the five role names and their password environment variable names
- `services/api/cotraining/adapters/db/grants.py` — add: the declared grant matrix (table, role, privilege, columns)
- `services/api/cotraining/adapters/db/config.py` — add: reads `COTRAINING_DATABASE_URL` from the environment
- `services/api/cotraining/adapters/db/engine.py` — add: `create_engine_from_env()` / `create_engine(url)` returning an `AsyncEngine`
- `services/api/cotraining/adapters/db/uow.py` — add: `SqlUnitOfWork` implementing the `UnitOfWork` port with `INSERT ... RETURNING seq`
- `services/api/cotraining/app/ports.py` — modify: add the `UnitOfWork` protocol (after `RandomSource`, line 29)
- `services/api/cotraining/app/events.py` — add: `NewEvent`, `EventCountError`, `run_command`
- `services/api/tests/fakes.py` — modify: add `FakeUnitOfWork`
- `services/api/tests/app/__init__.py`, `services/api/tests/app/test_events.py` — add: unit tests of the helper
- `services/api/tests/db/__init__.py`, `services/api/tests/db/conftest.py` — add: reachability gate, throwaway database, role connections
- `services/api/tests/db/test_migration.py` — add: upgrade, downgrade, upgrade round trip
- `services/api/tests/db/test_trigger.py` — add: append-only negative controls and the `ct_erasure` path
- `services/api/tests/db/test_grants.py` — add: least privilege and the grant-matrix guard
- `services/api/tests/db/test_uow.py` — add: the helper against the real database as `ct_api`
- `scripts/check.mjs` — modify (research D1, explained in DECISIONS.md): `--full` starts `postgres` before pytest, requires the DB tests, and tears down at the end
- `services/api/AGENTS.md` — modify: Stack row, Boundaries (adapters now exist), Commands (migrate, DB tests), Conventions (one event per command)
- `docs/DECISIONS.md` — modify: new heading `## W2 decisions (slice wp2-event-store-roles, 2026-12-21)` after the W1b section (before `## David's decisions`)
- Read-only references: `infra/compose.yaml` (postgres 4711, superuser `cotraining`, placeholder password), `services/worker/Dockerfile` (copies only `cotraining/`), `services/api/tools/scan.py` and `tools/scan_allowlist.py`, `scripts/secret-scan.mjs` (allowlist value `dev-only-not-a-secret`), `services/api/tests/test_layout.py`, `docs/adr/0005-erasure-append-only.md`
- Not touched: `infra/compose.yaml` (no migration step needed: the api uses no database yet), `cotraining/domain/`, `packages/`, `apps/`, `.github/`, `services/worker/Dockerfile`, `cotraining/settings.py`

### Standards to follow

- Worktree `CLAUDE.md` — commands, ports, No secrets (only `dev-only-not-a-secret`), synthetic data only, LF line endings, `Repeat threshold: 3`
- `AGENTS.md` and `services/api/AGENTS.md` — test first with the red run recorded in the changes log; module boundaries (`cotraining.app` framework-free: it imports no SQLAlchemy); the literal scan (no int literal under `cotraining/` equal to a settings default; numbers that are rules go to `settings.py`)
- `pyproject.toml` tooling — ruff `E,F,W,I,B,UP,S` over everything including `alembic/`; mypy strict on `cotraining`, `tools`, `tests`; `ruff format`
- `infra/AGENTS.md` and CLAUDE.md Ports — a port changes in four files together (no port changes here)
- Platform CLAUDE.md non-negotiable 6 — expand-contract, reversible migrations

### External dependencies

- `sqlalchemy[asyncio]==2.1.10`, `alembic==1.20.1`, `asyncpg==0.32.0` (transitive greenlet 3.5.6, mako 1.4.3, markupsafe 3.0.4) — resolved by `uv pip compile --python-version 3.12` on 2026-12-21 (research §External). Step 1.1 re-resolves; when `uv lock` picks a different version, the lock's version is pinned and recorded in DECISIONS.md.
- `pytest-asyncio` — version not resolved in research; Step 1.1 takes the latest that `uv lock` resolves for Python 3.12 and pins it with `==`.
- `postgres:16.16` from `infra/compose.yaml`, host port 4711.
- Alembic's async `env.py` template — read from the installed package (`alembic/templates/async/env.py` under the venv's site-packages) after `uv sync`, not from memory (research §External).

## Adjacent Code

- `services/api/cotraining/app/ports.py:16-29` — `Clock` and `RandomSource`; the helper takes `Clock` and the new `UnitOfWork` protocol sits beside them. They do not change.
- `services/api/tests/fakes.py` — `FixedClock` is reused by the helper tests; `FakeUnitOfWork` is added beside it.
- `services/api/tools/scan.py` / `scan_allowlist.py` — the scan walks every new file under `cotraining/`; the new code uses no int literal other than 0, 1, -1, so no allowlist entry is planned. If one is needed, it is a site entry with a reason, not a settings key.
- `scripts/check.mjs` FAST list and `composeSmoke` — pytest runs before compose; `composeSmoke` ends with `down -v`. The change keeps FAST identical for `--fast` and wraps `--full` (Phase 5).
- `scripts/secret-scan.mjs` ALLOWLIST — `dev-only-not-a-secret` is allowed by value for every rule; DSNs are built with `sqlalchemy.URL.create`, never written as `scheme://user:pass@` text, so `url-credentials` has nothing to match.
- `services/worker/Dockerfile` — new runtime deps enter the image through `uv.lock`; `alembic/` is not copied. The hosted migration step is out of scope; the image still builds and the compose smoke still runs.
- `services/api/tests/test_layout.py` — lists top-level paths only; it does not change.
- `infra/compose.yaml` — read only; the postgres service and its healthcheck are what `--full` starts.

## Simplest Version Considered

The smallest change: one migration creating `domain_events`, `REVOKE UPDATE, DELETE` from every role, and no trigger, roles or helper. It fails the task: the trigger is required (AC-X2 "refused at the database level", ARCHITECTURE.md:286; research Alternative B), the owner and any later grant would bypass grants alone, and AC-X2 needs the helper.

This plan adds, each for a cited reason: the trigger with the `ct_erasure` exception (ADR-05); TRUNCATE refusal (a TRUNCATE privilege would bypass row triggers); five roles with a column-level grant matrix (ARCHITECTURE.md:276-284); a guard test comparing the matrix with `information_schema` (stops a future table from silently widening a role); a port-based helper (keeps `cotraining.app` framework-free); and a `check.mjs` change so `--full` actually runs the DB tests (research D1). It does not add projections, other tables, the erasure command, a FastAPI session dependency or a hosted migration step.

## Implementation Checklist

### [ ] Phase 1: Dependencies and the test harness

<!-- parallelizable: false -->

- [ ] Step 1.0: Install the fresh worktree: `uv sync --project services/api` and `npm ci` from the worktree root; run `node scripts/check.mjs --fast` once as the baseline (output to the changes log); start only Postgres with `docker compose -f infra/compose.yaml up -d --wait postgres`
  - Why: task ("the worktree is fresh: install what CLAUDE.md says"); CLAUDE.md Commands
  - Success: both commands exit 0; `docker compose -f infra/compose.yaml ps postgres` shows healthy
  - Validation: `docker compose -f infra/compose.yaml ps postgres`
  - Note: compose project `cotraining` and port 4711 are shared by every W2 worktree (research D1). If `up` fails with a port or name conflict, another slice holds it: wait and retry, never `down -v` a stack this run did not start.
- [ ] Step 1.1: Add dependencies to `services/api/pyproject.toml`: `dependencies` gains `"sqlalchemy[asyncio]==2.1.10"`, `"asyncpg==0.32.0"`, `"alembic==1.20.1"`; `[dependency-groups] dev` gains `"pytest-asyncio==<resolved>"`; `[tool.pytest.ini_options]` gains `asyncio_mode = "auto"`, `asyncio_default_fixture_loop_scope = "function"` and `markers = ["db: needs the compose Postgres on 127.0.0.1:4711"]`. Then run `uv lock --directory services/api` (or `uv lock --project services/api`) and `uv sync --project services/api`
  - Why: user requirement (pinned SQLAlchemy and Alembic); research Selected Approach 1; TECH-SPEC.md:14 (asyncpg)
  - Success: `uv.lock` lists the four packages at the pinned versions; `uv sync --frozen` exits 0; `uv run --directory services/api python -c "import sqlalchemy, alembic, asyncpg"` exits 0
  - Validation: `uv run --directory services/api --frozen python -c "import sqlalchemy, alembic, asyncpg, pytest_asyncio; print(sqlalchemy.__version__, alembic.__version__)"`
- [ ] Step 1.2: Add `services/api/tests/db/__init__.py` and `services/api/tests/db/conftest.py`:
  - every test in `tests/db/` gets the `db` marker (a `pytest_collection_modifyitems` hook in this conftest, scoped to items under `tests/db/`);
  - `admin_url()` builds the superuser URL with `sqlalchemy.URL.create("postgresql+asyncpg", username="cotraining", password=os.environ.get("COTRAINING_TEST_DB_PASSWORD", "dev-only-not-a-secret"), host="127.0.0.1", port=int(os.environ.get("COTRAINING_TEST_DB_PORT", "4711")), database="cotraining")`;
  - a session-scoped reachability probe (a 2 s connect); when it fails, every `db` test is skipped with the reason "compose Postgres on 127.0.0.1:4711 unreachable (start it: docker compose -f infra/compose.yaml up -d --wait postgres)", unless `COTRAINING_REQUIRE_DB=1`, in which case the probe raises and the session fails;
  - before any migration, each `COTRAINING_DB_PASSWORD_CT_*` variable missing from the environment is set to `dev-only-not-a-secret` (W0 decision 8);
  - `fresh_db` (function scope) creates `ct_test_<uuid4 hex>` as the superuser, yields its name and URL, then drops it `WITH (FORCE)`; `migrated_db` (session scope) does the same and runs `alembic upgrade head` once;
  - `role_engine(role)` returns an `AsyncEngine` connecting to a given test database as that login role (password from its variable);
  - Alembic is driven by `alembic.command.upgrade/downgrade` with an `alembic.config.Config` pointing at `services/api/alembic.ini`, the target URL passed as `cfg.attributes["url"]`, called only from sync fixtures or via `asyncio.to_thread` so `env.py`'s `asyncio.run` never runs inside the test's event loop.
  - Why: research Selected Approach 8; research D1; CLAUDE.md No secrets (only the placeholder)
  - Success: `uv run --directory services/api pytest tests/db` with Postgres stopped reports the `db` tests skipped with the reason above, exit 0; with `COTRAINING_REQUIRE_DB=1` and Postgres stopped it exits non-zero
  - Validation: `uv run --directory services/api --frozen pytest tests/db -rs` (after Phases 2-3 add tests)

### [ ] Phase 2: Tests first (red)

<!-- parallelizable: false -->

Write every test of this phase before any code of Phases 3-4, run them, and record the red output in the changes log (AGENTS.md Conventions). Synthetic values only: event types such as `test_event_recorded`, ids from `uuid.UUID(int=...)` or `uuid4()`, payloads `{"pact_ref": "pact-demo-1", "display": "user-synthetic-a"}`.

- [ ] Step 2.1: `services/api/tests/app/__init__.py` and `services/api/tests/app/test_events.py` (unit, no DB) against `FakeUnitOfWork` (added to `services/api/tests/fakes.py`: records `append` calls, `committed`, `rolled_back`) and `FixedClock`:
  - `test_one_event_is_appended_and_committed`: the handler returns one `NewEvent`; exactly one append, stamped with the clock's instant, then commit; `run_command` returns the handler's result and the event's `seq`.
  - `test_handler_returning_no_event_rolls_back`: the handler returns `None` (typed as a misuse via `cast`) → `EventCountError`, no commit, rollback.
  - `test_second_append_in_one_command_rolls_back`: a handler that calls `uow.append` itself and also returns an event → `EventCountError`, rollback.
  - `test_handler_exception_rolls_back_and_propagates`.
  - `test_naive_clock_is_refused`: a clock returning a naive datetime → `ValueError` before any append.
  - Why: AC-X2 ("exactly one row ... a test per command counts rows"); research Selected Approach 7
  - Success: the file collects and fails with `ImportError`/`ModuleNotFoundError` for `cotraining.app.events` (red)
  - Validation: `uv run --directory services/api --frozen pytest tests/app -q`
- [ ] Step 2.2: `services/api/tests/db/test_migration.py`, using `fresh_db`:
  - `test_upgrade_creates_table_trigger_and_roles`: after `upgrade head`, `domain_events` exists with columns `seq bigint` (identity ALWAYS), `pact_id uuid NULL`, `actor_id uuid NULL`, `type text NOT NULL`, `payload jsonb NOT NULL`, `occurred_at timestamptz NOT NULL`, index on `(pact_id, seq)`, triggers `domain_events_append_only_row` and `domain_events_append_only_truncate`, owner `ct_owner`, and the five roles exist with `LOGIN`.
  - `test_downgrade_then_upgrade_round_trips`: `upgrade head` → `downgrade base` (table, function, triggers gone; `has_table_privilege` for each role on the dropped table no longer applicable; `alembic_version` empty) → `upgrade head` again succeeds.
  - `test_upgrade_is_idempotent_on_existing_roles`: with the roles already present (from `migrated_db` or a previous test), a second database's `upgrade head` succeeds.
  - `test_migration_without_role_password_fails`: with `COTRAINING_DB_PASSWORD_CT_API` removed (monkeypatch) the upgrade raises and names the variable, and the database has no `domain_events` table afterwards.
  - Why: user requirement (reversible, downgrade works); research D4
  - Success: red (no `alembic.ini`/revision yet)
  - Validation: `uv run --directory services/api --frozen pytest tests/db/test_migration.py -q`
- [ ] Step 2.3: `services/api/tests/db/test_trigger.py`, using `migrated_db` and one seeded event inserted as `ct_api`:
  - `test_update_refused_for_every_non_erasure_role`, parametrized over `ct_owner`, `ct_api`, `ct_jobs`, `ct_readonly` and the superuser `cotraining`: `UPDATE domain_events SET type = 'x' WHERE seq = :s` raises a `DBAPIError` whose SQLSTATE is `42501` (from the trigger for `ct_owner` and `cotraining`, from the privilege check for the others); the row is unchanged afterwards. The superuser and owner cases are the task's negative control "an UPDATE on domain_events is refused by the trigger": they hold the UPDATE privilege, so only the trigger can refuse.
  - `test_delete_refused_for_every_role_including_erasure`, parametrized over all five roles and the superuser: SQLSTATE `42501`, row count unchanged.
  - `test_truncate_refused`: as `ct_owner` and as the superuser: SQLSTATE `42501`, row count unchanged.
  - `test_erasure_may_rewrite_actor_and_null_payload_values`: as `ct_erasure`, `UPDATE ... SET actor_id = :new, payload = jsonb_set(payload, '{display}', 'null')` succeeds; removing a key (`payload - 'display'`) succeeds.
  - `test_erasure_may_not_change_other_columns`: as `ct_erasure` a change to `type`, `pact_id` or `occurred_at` is refused (`42501`, privilege or trigger).
  - `test_erasure_may_not_add_or_rewrite_payload_values`: adding a key, or changing `"pact-demo-1"` to another non-null string, is refused by the trigger (`42501`).
  - Why: AC-X2; ADR-05 (TECH-SPEC.md:88-92 "a test proves that `ct_api` and `ct_jobs` still cannot update or delete an event"); research Selected Approach 3; task negative control
  - Success: red
  - Validation: `uv run --directory services/api --frozen pytest tests/db/test_trigger.py -q`
- [ ] Step 2.4: `services/api/tests/db/test_grants.py`, using `migrated_db`:
  - `test_role_without_insert_cannot_write`: as `ct_readonly` (and `ct_erasure`), `INSERT INTO domain_events ...` raises SQLSTATE `42501`. This is the task's negative control "a role without the grant cannot write".
  - `test_api_and_jobs_insert_returning_seq`: as `ct_api` and `ct_jobs`, `INSERT ... RETURNING seq` returns an int.
  - `test_api_and_jobs_cannot_read_event_content`: `SELECT type FROM domain_events` and `SELECT payload ...` raise `42501`; `SELECT seq` works.
  - `test_readonly_can_read`: `SELECT * FROM domain_events` works as `ct_readonly`.
  - `test_app_roles_cannot_create_objects`: as `ct_api`, `CREATE TABLE public.ct_probe(x int)` raises `42501` (research D5).
  - `test_grant_matrix_matches_database`: for every table in schema `public` other than `alembic_version`, every `ct_*` role's table privileges (`information_schema.role_table_grants`) and column privileges (`information_schema.column_privileges`, granted to the role directly) equal `cotraining.adapters.db.grants.GRANTS`; a table missing from `GRANTS` fails with its name.
  - Why: ARCHITECTURE.md:276-284; research Selected Approach 4; research D2 and D5
  - Success: red
  - Validation: `uv run --directory services/api --frozen pytest tests/db/test_grants.py -q`
- [ ] Step 2.5: `services/api/tests/db/test_uow.py`, using `migrated_db` and an engine as `ct_api`:
  - `test_run_command_writes_exactly_one_row`: count rows before and after one `run_command` with `SqlUnitOfWork`; delta is 1; the row's `type`, `pact_id`, `actor_id`, `payload` and `occurred_at` (the `FixedClock` instant) match, read back as `ct_readonly`.
  - `test_failed_command_writes_no_row`: a handler that raises → delta 0.
  - `test_second_append_rolls_back_both`: delta 0 and `EventCountError`.
  - Why: AC-X2 ("in the same transaction ... a test per command counts rows"); research Selected Approach 7
  - Success: red
  - Validation: `uv run --directory services/api --frozen pytest tests/db/test_uow.py -q`

### [ ] Phase 3: Alembic base and revision 0001

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `services/api/cotraining/adapters/__init__.py`, `adapters/db/__init__.py` and `adapters/db/roles.py`: `OWNER = "ct_owner"`, `API = "ct_api"`, `JOBS = "ct_jobs"`, `ERASURE = "ct_erasure"`, `READONLY = "ct_readonly"`, `ALL_ROLES` (tuple), and `password_env(role) -> str` returning `COTRAINING_DB_PASSWORD_<ROLE upper>` (`COTRAINING_DB_PASSWORD_CT_API`, ...)
  - Why: research A1; Selected Approach 5; D6 (variable names fixed here)
  - Success: `python -c "from cotraining.adapters.db.roles import password_env; print(password_env('ct_api'))"` prints `COTRAINING_DB_PASSWORD_CT_API`
  - Validation: `uv run --directory services/api --frozen mypy`
- [ ] Step 3.2: Add `services/api/cotraining/adapters/db/grants.py`: `GRANTS: Mapping[str, Mapping[str, RoleGrant]]` keyed by table then role, where `RoleGrant` is a frozen dataclass of `table_privileges: frozenset[str]` and `column_privileges: Mapping[str, frozenset[str]]`. For `domain_events`: `ct_api` and `ct_jobs` table `{INSERT}`, column `SELECT {seq}`; `ct_erasure` column `UPDATE {actor_id, payload}`, column `SELECT {seq, pact_id, actor_id, payload}`; `ct_readonly` table `{SELECT}`; `ct_owner` absent (it is the owner; ownership is asserted in Step 2.2). The module docstring says a new table needs an entry here in the same migration slice.
  - Why: ARCHITECTURE.md:278-284; research Selected Approach 4; D2
  - Success: imported by the migration and by `test_grants.py`
  - Validation: `uv run --directory services/api --frozen mypy`
- [ ] Step 3.3: Add `services/api/cotraining/adapters/db/config.py` (`database_url() -> str` reading `COTRAINING_DATABASE_URL`, raising `RuntimeError` naming the variable when missing; no default) and `adapters/db/engine.py` (`create_engine(url: str | URL) -> AsyncEngine` with `sqlalchemy.ext.asyncio.create_async_engine`, no pool numbers set so the literal scan has nothing to compare)
  - Why: W0 decision 6 ("W2 connection settings" are the first environment consumer, read outside `Settings`); research Codebase (scan)
  - Success: mypy clean; `python -m tools.scan` passes
  - Validation: `uv run --directory services/api --frozen python -m tools.scan`
- [ ] Step 3.4: Add `services/api/alembic.ini` (`script_location = %(here)s/alembic`, `prepend_sys_path = .`, `file_template` producing `0001_domain_events`-style names, logging sections; no `sqlalchemy.url`), `services/api/alembic/script.py.mako` and `services/api/alembic/env.py`, adapted from the installed async template: the URL comes from `config.attributes.get("url")`, else `cotraining.adapters.db.config.database_url()`; online mode only (offline mode raises "offline SQL generation is not supported" since role passwords are bound at run time); `target_metadata = None` (no autogenerate in this slice)
  - Why: research Selected Approach 6
  - Success: `uv run --directory services/api --frozen alembic heads` prints nothing and exits 0 before 0001 exists
  - Validation: `uv run --directory services/api --frozen alembic heads`
- [ ] Step 3.5: Add `services/api/alembic/versions/0001_domain_events.py` (`revision = "0001"`, `down_revision = None`). `upgrade()`, in order, all constant SQL text except bound parameters:
  1. Read each role's password from `os.environ[password_env(role)]`; a missing one raises `RuntimeError` naming the variable before any DDL.
  2. For each role: `DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '<role>') THEN CREATE ROLE <role> LOGIN; END IF; END $$`; then set its password without string-building: `SELECT set_config('cotraining.pw', :pw, true)` with a bound parameter, followed by `DO $$ BEGIN EXECUTE format('ALTER ROLE <role> PASSWORD %L', current_setting('cotraining.pw')); END $$`, then `SELECT set_config('cotraining.pw', '', true)`. The role names come from `roles.ALL_ROLES` (constants, not input).
  3. `CREATE TABLE domain_events (seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, pact_id uuid NULL, actor_id uuid NULL, type text NOT NULL, payload jsonb NOT NULL DEFAULT '{}'::jsonb, occurred_at timestamptz NOT NULL)`, `CREATE INDEX ix_domain_events_pact_id_seq ON domain_events (pact_id, seq)` and `ALTER TABLE domain_events OWNER TO ct_owner` (the migration runs as the compose superuser locally, which may hand ownership to any role).
  4. `CREATE FUNCTION domain_events_append_only() RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog, public AS $$ ... $$` (SECURITY INVOKER, the default, so `current_user` is the caller): on `TG_OP` `DELETE` or `TRUNCATE` → `RAISE EXCEPTION 'domain_events is append-only: % refused' USING ERRCODE = '42501'`; on `UPDATE` when `current_user <> 'ct_erasure'` → same; when `ct_erasure`: refuse if `NEW.seq`, `NEW.pact_id`, `NEW.type` or `NEW.occurred_at` is distinct from `OLD`'s; refuse if any key of `NEW.payload` is absent from `OLD.payload`; refuse if any key's new value is not JSON `null` and is distinct from its old value; otherwise `RETURN NEW`. Then `CREATE TRIGGER domain_events_append_only_row BEFORE UPDATE OR DELETE ON domain_events FOR EACH ROW EXECUTE FUNCTION domain_events_append_only()` and `CREATE TRIGGER domain_events_append_only_truncate BEFORE TRUNCATE ON domain_events FOR EACH STATEMENT EXECUTE FUNCTION domain_events_append_only()`; `ALTER FUNCTION ... OWNER TO ct_owner`.
  5. `REVOKE ALL ON domain_events FROM PUBLIC`; then one `GRANT` per entry of `grants.GRANTS["domain_events"]`, generated from the matrix (table privileges `GRANT INSERT ON domain_events TO ct_api`; column privileges `GRANT SELECT (seq) ON domain_events TO ct_api`). Identifiers come from the constant matrix and are checked against `^[a-z_]+$` before use, which also keeps ruff `S608` quiet with a reason comment if it fires. `GRANT USAGE ON SCHEMA public` to each role, and `REVOKE CREATE ON SCHEMA public FROM PUBLIC` only if the D5 test (Step 2.4) shows the image grants it.
  `downgrade()`, the reverse: drop both triggers, the function, the index and the table (this removes every grant on it); revoke schema usage; then for each role, `DROP ROLE` only when `pg_shdepend` shows no dependency in any other database (`SELECT 1 FROM pg_shdepend d JOIN pg_roles r ON d.refobjid = r.oid WHERE r.rolname = :role`, executed after the table is dropped) and no other database is connected as it; otherwise keep it and log why (research D4).
  - Why: AC-X2; ADR-05; ARCHITECTURE.md:255-262 and 276-286; research Selected Approach 2-5; D3; D4
  - Success: Steps 2.2, 2.3 and 2.4 pass
  - Validation: `uv run --directory services/api --frozen pytest tests/db/test_migration.py tests/db/test_trigger.py tests/db/test_grants.py -q`
- [ ] Step 3.6: Round trip by hand against the compose database `cotraining` itself, as the task asks: with `COTRAINING_DATABASE_URL` set to the superuser URL and the five password variables set to the placeholder, run `alembic upgrade head`, `alembic downgrade base`, `alembic upgrade head`, `alembic downgrade base`, and record the output in the changes log
  - Why: user requirement ("the migration upgrades and downgrades cleanly against compose Postgres")
  - Success: all four commands exit 0; after the last, `\dt` in `cotraining` shows only `alembic_version` (empty)
  - Validation: `uv run --directory services/api --frozen alembic upgrade head` / `downgrade base` (environment set in the shell, values never written to a file)

### [ ] Phase 4: The one-event-per-command helper

<!-- parallelizable: false -->

- [ ] Step 4.1: Add the `UnitOfWork` protocol to `services/api/cotraining/app/ports.py` after `RandomSource` (line 29): an async context manager (`__aenter__` returning itself, `__aexit__`), `async def append(self, event: NewEvent, occurred_at: datetime) -> int`, `async def commit(self) -> None`, `async def rollback(self) -> None`. `NewEvent` is imported under `TYPE_CHECKING` from `cotraining.app.events` to avoid a cycle. No SQLAlchemy import in `cotraining.app`.
  - Why: research Selected Approach 7; `services/api/AGENTS.md` Boundaries (ports in `cotraining.app`)
  - Success: mypy strict clean
  - Validation: `uv run --directory services/api --frozen mypy`
- [ ] Step 4.2: Add `services/api/cotraining/app/events.py`: frozen, slotted `NewEvent(type: str, pact_id: UUID | None, actor_id: UUID | None, payload: Mapping[str, JsonValue])`; `EventCountError(RuntimeError)`; `async def run_command(uow_factory: Callable[[], UnitOfWork], clock: Clock, handler: Callable[[UnitOfWork], Awaitable[tuple[R, NewEvent]]]) -> tuple[R, int]`. It reads `clock.now()` once (refusing a naive value), opens the unit of work, awaits the handler inside it (so projection writes share the transaction), refuses a missing event, appends the one event, and commits. The `UnitOfWork` it passes to the handler is wrapped so that any direct `append` counts; a count other than one raises `EventCountError` and rolls back. Any exception rolls back and propagates.
  - Why: AC-X2; ARCHITECTURE.md:79; research Selected Approach 7
  - Success: Step 2.1 tests pass
  - Validation: `uv run --directory services/api --frozen pytest tests/app -q`
- [ ] Step 4.3: Add `services/api/cotraining/adapters/db/uow.py`: `SqlUnitOfWork(engine: AsyncEngine)` implementing the port with an `AsyncConnection` and an explicit transaction; `append` runs `INSERT INTO domain_events (pact_id, actor_id, type, payload, occurred_at) VALUES (...) RETURNING seq` through `sqlalchemy.text` with bound parameters (payload bound as JSONB) and returns the `seq`; `connection` is exposed for adapters that write projections in the same transaction; `__aexit__` rolls back when not committed
  - Why: research Selected Approach 7; D2 (`RETURNING seq` needs `SELECT (seq)`)
  - Success: Step 2.5 tests pass as `ct_api`
  - Validation: `uv run --directory services/api --frozen pytest tests/db/test_uow.py -q`

### [ ] Phase 5: `check.mjs --full` runs the DB tests

<!-- parallelizable: false -->

- [ ] Step 5.1: Modify `scripts/check.mjs` so that `--fast` is unchanged and `--full`:
  1. sets `process.env.COTRAINING_REQUIRE_DB = '1'` before any step (spawned steps inherit it), so a DB test that cannot reach Postgres fails rather than skips;
  2. runs a new first step `postgres up` = `docker compose -f infra/compose.yaml up -d --wait --wait-timeout 180 postgres`;
  3. keeps every FAST step, then the compose smoke as today (its `up -d --build --wait` reuses the running postgres; its `finally` runs `down -v`);
  4. after the loop, if `postgres up` ran and the smoke did not run (an earlier step failed without `--keep-going`), runs `docker compose -f infra/compose.yaml down -v` so a failed run leaves nothing behind.
  Update the header comment to say so. The argument lists stay constant and nothing runs through a shell.
  - Why: research D1 option (a); task ("if check.mjs must run migrations, say why in DECISIONS.md"); CLAUDE.md "`--full` runs on main after each land"
  - Success: `node scripts/check.mjs --full` runs the `db` tests (pytest output shows them passed, not skipped); `node scripts/check.mjs --fast` with Postgres stopped skips them with the reason
  - Validation: `node scripts/check.mjs --full`; `node scripts/check.mjs --fast`

### [ ] Phase 6: Docs

<!-- parallelizable: false -->

- [ ] Step 6.1: Update `services/api/AGENTS.md`: Stack row Database → "PostgreSQL 16 + SQLAlchemy 2 async (asyncpg) and Alembic"; Boundaries → `cotraining.adapters.db` exists (engine, unit of work, roles, grant matrix), `cotraining.app` imports no SQLAlchemy, every state change goes through `run_command` (one event per command); Commands → `uv run --directory services/api alembic upgrade head` with `COTRAINING_DATABASE_URL` and the five `COTRAINING_DB_PASSWORD_CT_*` variables, and `uv run --directory services/api pytest tests/db` needing compose Postgres; Conventions → a new table extends `adapters/db/grants.py` in the same migration, `domain_events` is append-only
  - Why: AGENTS.md Conventions (docs ship with code); platform CLAUDE.md non-negotiable 7
  - Success: the file names every new command and variable
  - Validation: `(manual verification)` read-through in Review
- [ ] Step 6.2: Add `## W2 decisions (slice wp2-event-store-roles, 2026-12-21)` to `docs/DECISIONS.md` after the W1b section, one numbered item per decision taken unattended: (1) persistence package `cotraining.adapters.db` (not `cotraining/infra/`); (2) exact `==` pins and the resolved versions; (3) `SELECT (seq)` for `ct_api`/`ct_jobs` (D2) and why; (4) trigger rule incl. TRUNCATE, DELETE refused for `ct_erasure`, SQLSTATE 42501; (5) the `PERSONAL_KEYS` split (D3): the DB enforces "only remove or null payload values", WP9 closes the key list; (6) roles created in the migration, passwords from `COTRAINING_DB_PASSWORD_CT_*`, the dev placeholder locally, Key Vault hosted (David, W1a decision 2's hook) (D6); (7) role downgrade is conditional (D4); (8) no `ALTER DEFAULT PRIVILEGES`, the grant-matrix guard instead; (9) `occurred_at` stands for 6A's `created_at` on this table, stamped from the injected `Clock`; `seq` has gaps and is not commit order (research Experiment) — readers must not assume either; (10) why `scripts/check.mjs` changed (D1), and the shared compose project and port 4711 between parallel worktrees; (11) no hosted migration step and `alembic/` not in the image yet; (12) the D5 outcome
  - Why: task (heading and content); research Open Decisions
  - Success: `grep -n "W2 decisions (slice wp2-event-store-roles, 2026-12-21)" docs/DECISIONS.md` finds one line
  - Validation: `grep -c "## W2 decisions (slice wp2-event-store-roles, 2026-12-21)" docs/DECISIONS.md` prints 1

### [ ] Phase 7: Validation

<!-- parallelizable: false -->

- [ ] Step 7.1: Run project-wide validation from the worktree root, serially (no other check in this worktree at the same time; another worktree's `--full` on the same compose project collides, research D1)
  - Commands: `uv run --directory services/api --frozen ruff check`; `uv run --directory services/api --frozen ruff format --check`; `uv run --directory services/api --frozen mypy`; `uv run --directory services/api --frozen pytest -rs`; `uv run --directory services/api --frozen python -m tools.scan`; `node scripts/secret-scan.mjs`; `node scripts/check.mjs --full`
- [ ] Step 7.2: Negative controls, recorded with their output in the changes log: (a) temporarily comment out the `CREATE TRIGGER domain_events_append_only_row` statement, run `pytest tests/db/test_trigger.py` and see the superuser/owner UPDATE cases fail; restore with `git checkout -- services/api/alembic/versions/0001_domain_events.py` only if the file was committed, otherwise by re-applying the edit, and confirm with a passing rerun; (b) temporarily add `INSERT` for `ct_readonly` to the matrix and see `test_role_without_insert_cannot_write` and `test_grant_matrix_matches_database` fail; restore and rerun green
- [ ] Step 7.3: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 7.4: For anything beyond minor: stop, document in the changes log, hand back to Review
- [ ] Step 7.5: Leave compose down at the end (`docker compose -f infra/compose.yaml ps` empty for this run's services), unless another slice's run is using it

## Success Criteria

### Automated (scriptable — Implement runs the command)

- `node scripts/check.mjs --full` exits 0 and its pytest output shows the `tests/db` tests passed, none skipped — Command: `node scripts/check.mjs --full` — Traces to: task Verification
- `node scripts/check.mjs --fast` exits 0 with Postgres stopped (DB tests skipped with the reason) — Command: `node scripts/check.mjs --fast` — Traces to: research D1; CLAUDE.md ("`--fast` is every slice's verification")
- Upgrade, downgrade, upgrade round trip passes in a throwaway database and by hand on `cotraining` — Command: `uv run --directory services/api --frozen pytest tests/db/test_migration.py -q` and Step 3.6 — Traces to: task Verification; non-negotiable 6
- An UPDATE on `domain_events` is refused by the trigger (superuser and owner) and by privilege (app roles) — Command: `uv run --directory services/api --frozen pytest tests/db/test_trigger.py -q` — Traces to: task negative control; AC-X2
- A role without the grant cannot write — Command: `uv run --directory services/api --frozen pytest tests/db/test_grants.py -q -k without_insert` — Traces to: task negative control
- One command writes exactly one row; zero or two roll back — Command: `uv run --directory services/api --frozen pytest tests/app tests/db/test_uow.py -q` — Traces to: AC-X2
- `uv.lock` matches `pyproject.toml` — Command: `uv lock --check --project services/api` (or `uv sync --frozen`) — Traces to: task (pinned, in the lock)
- The secret scan passes with no new allowlist entry — Command: `node scripts/secret-scan.mjs` — Traces to: CLAUDE.md No secrets
- The DECISIONS heading exists once — Command: `grep -c "## W2 decisions (slice wp2-event-store-roles, 2026-12-21)" docs/DECISIONS.md` — Traces to: task

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The trigger function's `ct_erasure` branch matches ADR-05 and the D3 split — How to verify: read `alembic/versions/0001_domain_events.py` beside `docs/adr/0005-erasure-append-only.md` — Traces to: ADR-05; research D3
- The `check.mjs` change and its reason in DECISIONS.md are acceptable to David (the task asks to avoid the file unless unavoidable) — How to verify: read the diff of `scripts/check.mjs` and W2 decision 10 — Traces to: task file ownership
- `services/api/AGENTS.md` describes the new commands and variables correctly — How to verify: read-through — Traces to: Step 6.1

## Testing

Test first: Phase 2 writes every test and records the red run before Phases 3-4. There is no existing behaviour to characterise beyond the current suite, which must stay green (`pytest` before and after, `tools.scan`, `test_layout.py`); Step 1.0 runs `node scripts/check.mjs --fast` once before any edit as the baseline (recorded in the changes log; a failure there that is not this slice's, for example a missing Bicep CLI, is noted, not fixed).

Suites: unit `tests/app/test_events.py` (fake unit of work, `FixedClock`); integration `tests/db/` against compose Postgres 4711, each in a throwaway database `ct_test_<hex>` (one per session for `migrated_db`, one per test for `fresh_db`), connecting as the real login roles (AC-X2 "test as the application role").

Negative controls: UPDATE refused for owner and superuser by the trigger alone; DELETE and TRUNCATE refused for every role; `ct_readonly` and `ct_erasure` cannot INSERT; `ct_api` cannot read `payload`; plus the two mutation controls of Step 7.2 (remove the trigger, widen the matrix) that show the tests can fail.

Why it was not caught: N/A - new work; no earlier code existed to fail.

## Falsifiable Verification

- `domain_events` is append-only for every role but the erasure path. Fails when: `pytest tests/db/test_trigger.py` reports an UPDATE, DELETE or TRUNCATE that succeeded, or Step 7.2(a) with the row trigger removed still passes.
- `ct_erasure` can only clear identifying data. Fails when: `test_erasure_may_not_change_other_columns` or `test_erasure_may_not_add_or_rewrite_payload_values` passes an UPDATE that changes `type`, adds a key or rewrites a non-null value.
- A role without the grant cannot write. Fails when: `test_role_without_insert_cannot_write` sees an INSERT by `ct_readonly` or `ct_erasure` succeed.
- Grants equal the declared matrix. Fails when: `test_grant_matrix_matches_database` passes after Step 7.2(b) widens the matrix, or reports a privilege the matrix does not hold.
- The migration is reversible. Fails when: `alembic downgrade base` exits non-zero, or after it `domain_events` or the trigger function still exists in the database.
- One command writes exactly one event in its transaction. Fails when: `test_run_command_writes_exactly_one_row` sees a delta other than 1, or `test_second_append_rolls_back_both` sees a delta other than 0.
- `--full` runs the DB tests. Fails when: `node scripts/check.mjs --full` output shows `tests/db` tests skipped, or it exits 0 with Postgres unreachable.
- No secret entered the repository. Fails when: `node scripts/secret-scan.mjs` reports a finding, or the diff contains a password other than `dev-only-not-a-secret`.

## Bug Class and Guard

N/A - new work, not a bug fix; no class fix count applies.

## Risks

- Parallel W2 worktrees share compose project `cotraining` and host port 4711; one slice's `--full` ends with `down -v` and can kill another's DB tests mid-run — Mitigation: run `--full` serially, per-test databases keep data apart while the server is up, record the risk in DECISIONS.md (W2 decision 10); a mid-run failure from a foreign `down -v` is rerun, not debugged.
- Roles are cluster-level: concurrent test databases share them and a downgrade could drop a role another database uses — Mitigation: idempotent create, conditional drop on `pg_shdepend` (D4), passwords reset to the same placeholder each upgrade.
- The owner and the superuser can still `DROP TRIGGER`, `ALTER TABLE ... DISABLE TRIGGER` or set `session_replication_role = replica` — Mitigation: inherent to Postgres; the app roles cannot. Recorded in DECISIONS.md; the hosted admin login is David's (THREAT-MODEL T9 stays satisfied for the app roles).
- `env.py` uses `asyncio.run`, which fails inside pytest-asyncio's running loop — Mitigation: Alembic is invoked only from sync fixtures or `asyncio.to_thread` (Step 1.2).
- SQLSTATE access differs by driver wrapper — Mitigation: the tests read it from the wrapped DBAPI exception (`err.orig.sqlstate`, falling back to `pgcode`) in one helper in `tests/db/conftest.py`.
- `uv lock` resolves versions other than research's — Mitigation: pin what the lock resolves and record it (Step 1.1).
- New runtime deps change the image; asyncpg must have a wheel for `python:3.12-slim-bookworm` — Mitigation: `--full` rebuilds the image in the compose smoke; a build failure stops the slice for Review.
- ruff `S608` (SQL built from strings) on the generated GRANT statements — Mitigation: identifiers come from constants and are checked against `^[a-z_]+$`; a `# noqa: S608` with its reason only where ruff still fires.
- The task discourages editing `scripts/check.mjs` — Mitigation: the change is limited to `--full`, `--fast` is byte-for-byte the same step list, and the reason is in DECISIONS.md as the task requires.

## Open Decisions (resolve before implementing)

None blocks; each is taken unattended on research's recommendation and recorded in DECISIONS.md, and David can override at the plan gate.

- D1, DB tests in `--full` — Recommended: the minimal `scripts/check.mjs` change of Step 5.1 (start postgres first, `COTRAINING_REQUIRE_DB=1`, teardown on failure). Impact if deferred: `--full` exits 0 without running any DB test, so the task's verification would be hollow.
- D2, `SELECT (seq)` for `ct_api` and `ct_jobs` — Recommended: grant the column, recorded. Impact if deferred: the helper cannot return the event key; ARCHITECTURE.md:281's literal "INSERT only" stays unmet either way only by this one counter column.
- D3, `PERSONAL_KEYS` enforcement split — Recommended: DB enforces "only remove or null existing payload values, only `actor_id` otherwise"; WP9 closes the key list. Impact if deferred: none for this slice; WP9 must add its test.
- D4, role lifecycle on downgrade — Recommended: conditional drop. Impact if deferred: a downgrade leaves roles or fails on shared roles.
- D5, `CREATE` on schema `public` — Recommended: assert by test, revoke only if the image grants it. Impact if deferred: none (PostgreSQL 16 withholds it by default).
- D6, hosted role passwords — Recommended: variable names `COTRAINING_DB_PASSWORD_CT_OWNER|API|JOBS|ERASURE|READONLY`; David creates the Key Vault secrets later. Impact if deferred: none locally; a hosted migration cannot run until they exist.
- Assumption on `pytest-asyncio`: added to the dev group although the task names only SQLAlchemy and Alembic, because async tests need it and this is the only W2 slice allowed to change the lock — Recommended: keep. Impact if deferred: sibling W2 slices could not write async DB tests.

## Out of Scope

- Every table but `domain_events` (pacts, projections, `snap_moments`, outbox) — Reason: later slices (research Scope out); the grant-matrix guard makes them extend `grants.py`.
- The erasure command, `cotraining.app.erasure.PERSONAL_KEYS` and the `DELETE /me` step — Reason: WP9 (research D3).
- AC-X3 job idempotency — Reason: later slices; only the helper's event count is in scope.
- A FastAPI session dependency, `cotraining.composition` wiring — Reason: no route uses the database in W2; first consumer `wp1-identity-api` (WAVE-PLAN.md:19).
- A hosted migration step (`deploy.yml`, an image entrypoint, copying `alembic/` into the image) and any `.github/` change — Reason: `.github/` is not this slice's; research Potential Next Research.
- `infra/compose.yaml` changes, compose project isolation per worktree — Reason: no migration step is needed in compose; isolation is wave-wide (research Potential Next Research).
- Event ordering guarantees for projection folds (`seq` gaps, commit order) — Reason: a note for projection slices, recorded in DECISIONS.md only.
- Any cloud call, git remote, push, merge or deployment — Reason: D6 bounds; David's actions.
