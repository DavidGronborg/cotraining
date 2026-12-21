<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: implement:wp2-event-store-roles -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: implement:wp2-event-store-roles -->
# Changes: wp2-event-store-roles (Alembic base, `domain_events` with its trigger, `ct_*` roles, one-event-per-command helper)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp2-event-store-roles-plan.md`
**Implementation date:** 2026-12-21
**Cadence:** run-to-handoff (unattended, wf-wave; no pause requested)
**Repository:** worktree `C:/dev/af-wt/wp2-event-store-roles` of `C:/dev/cotraining`, branch `run/wp2-event-store-roles`, base `50b18a6`. Commands from the worktree's `CLAUDE.md` and `services/api/AGENTS.md`. The Agent tool was not available; everything ran in this context.

## Summary

The persistence base for CoTraining W2. `services/api` gains SQLAlchemy 2 async, asyncpg and Alembic (exact pins, `uv.lock` regenerated) and pytest-asyncio for the tests. Alembic revision `0001` creates the five `ct_*` login roles (passwords from `COTRAINING_DB_PASSWORD_CT_*`, bound as parameters, never written), the `domain_events` table owned by `ct_owner`, and a trigger that refuses UPDATE, DELETE and TRUNCATE for every role, superuser and owner included, except an UPDATE by `ct_erasure` that only rewrites `actor_id` and removes or nulls payload values (ADR-05). Grants come from one declared matrix (`cotraining.adapters.db.grants`) that a test compares with the catalogs. `cotraining.app.events.run_command` makes one command write exactly one event in its transaction, behind a `UnitOfWork` port, with `SqlUnitOfWork` as the adapter. The downgrade reverses everything; roles are dropped only when no other database depends on them. `scripts/check.mjs --full` now starts the compose postgres first and requires the database tests (reason in DECISIONS W2 decision 10). 52 new tests, written first; `node scripts/check.mjs --full` exits 0 with 185 passed and none skipped.

**Rework round 2** (review `.rpi-tracking/reviews/2026-12-21/wp2-event-store-roles-review.md`, all 11 findings): revision `0001` is now frozen history. It imports nothing from `cotraining`, and its role names and grants are literals, so a matrix edit without a revision fails `test_grant_matrix_matches_database` (F-M1). `ct_api`/`ct_jobs` get column-level INSERT on the five content columns, so `OVERRIDING SYSTEM VALUE` is refused (F-m1). The role setup alters only attributes a role holds, so a CREATEROLE non-superuser admin can run it (F-m2). A failed password change is re-raised without the statement (F-m3). New tests cover a swallowed refusal and a rollback over two real rows (F-m4), the downgrade's role drop (F-m5), the trigger's column guard against `ct_erasure` (F-m6), and each refusal's message, grant or trigger (F-m7). `check.mjs --full` refuses a stack it did not start (F-m8), and the docstrings say the projection path does not exist yet and name `wp1-identity-api` (F-m9, F-m10). `node scripts/check.mjs --full` exits 0 with 201 passed.

## Changes

### Added

- `services/api/alembic.ini` — Alembic config: script location, `prepend_sys_path`, logging; no URL
- `services/api/alembic/env.py` — async online-only env (adapted from the installed async template); URL from `config.attributes["url"]` or `COTRAINING_DATABASE_URL`; offline `--sql` refused
- `services/api/alembic/script.py.mako` — revision template (expand-contract note, modern typing)
- `services/api/alembic/versions/0001_domain_events.py` — roles, table (+ payload-object CHECK), index, trigger function, two triggers, grants from the matrix; conditional-drop downgrade
- `services/api/cotraining/adapters/__init__.py`, `services/api/cotraining/adapters/db/__init__.py` — package docstrings
- `services/api/cotraining/adapters/db/roles.py` — the five role names, `ALL_ROLES`, `password_env(role)`
- `services/api/cotraining/adapters/db/grants.py` — `RoleGrant` and the `GRANTS` matrix for `domain_events`
- `services/api/cotraining/adapters/db/config.py` — `database_url()` from `COTRAINING_DATABASE_URL`
- `services/api/cotraining/adapters/db/engine.py` — `create_engine(url)`, `create_engine_from_env()`
- `services/api/cotraining/adapters/db/uow.py` — `SqlUnitOfWork` (`INSERT ... RETURNING seq`, explicit transaction, idempotent rollback)
- `services/api/cotraining/app/events.py` — `NewEvent`, `EventCountError`, `run_command`
- `services/api/tests/app/__init__.py`, `services/api/tests/app/test_events.py` — 6 unit tests of the helper
- `services/api/tests/db/__init__.py`, `services/api/tests/db/conftest.py` — `db` marker, reachability gate (`COTRAINING_REQUIRE_DB`), `fresh_db`, `migrated_db`
- `services/api/tests/db/support.py` — URLs, engines, throwaway databases, Alembic calls, SQLSTATE helper
- `services/api/tests/db/test_migration.py` — 4 tests: upgrade shape, round trip, idempotent roles, missing password
- `services/api/tests/db/test_trigger.py` — 20 tests: UPDATE/DELETE/TRUNCATE refusals, erasure allowed and refused paths
- `services/api/tests/db/test_grants.py` — 19 tests: no-INSERT roles cannot write, RETURNING, unreadable content, readonly read, no CREATE, matrix guard
- `services/api/tests/db/test_uow.py` — 3 tests: one row, none on failure, none on a second append
- `services/api/tests/test_alembic_revisions.py` — (round 2) no revision imports from `cotraining`

### Modified

- `services/api/pyproject.toml` — `sqlalchemy[asyncio]==2.1.10`, `asyncpg==0.32.0`, `alembic==1.20.1`; dev `pytest-asyncio==1.5.0`; pytest `asyncio_mode`, loop scope, `db` marker
- `services/api/uv.lock` — regenerated by `uv lock` (adds alembic, asyncpg, greenlet, mako, markupsafe, pytest-asyncio, sqlalchemy)
- `services/api/cotraining/app/ports.py` — `UnitOfWork` protocol after `RandomSource`
- `services/api/tests/fakes.py` — `FakeUnitOfWork`
- `scripts/check.mjs` — `--full`: `postgres up` step first, `COTRAINING_REQUIRE_DB=1`, `down -v` when stopped before the smoke; `--fast` step list unchanged
- `services/api/AGENTS.md` — Stack row, Boundaries (adapters, `run_command`), Commands (migrate, DB tests, variables), Conventions (migrations, append-only)
- `docs/DECISIONS.md` — `## W2 decisions (slice wp2-event-store-roles, 2026-12-21)`, 13 items, before `## David's decisions`

### Removed

- None.

## Validation

### Phase 1: Dependencies and the test harness

- `uv sync --project services/api`; `npm ci` — pass
- Baseline `node scripts/check.mjs --fast` before any edit — pass (`check: all 14 steps ok (--fast)`, pytest `133 passed`)
- `docker compose -f infra/compose.yaml up -d --wait postgres` — pass (`cotraining-postgres-1 ... (healthy) 127.0.0.1:4711->5432/tcp`)
- `uv lock` — pass (`Added alembic v1.20.1, asyncpg v0.32.0, greenlet v3.5.6, mako v1.4.3, markupsafe v3.0.4, pytest-asyncio v1.5.0, sqlalchemy v2.1.10`); research's versions held
- `uv run --frozen python -c "import sqlalchemy, alembic, asyncpg, pytest_asyncio; ..."` — pass (`2.1.10 1.20.1 0.32.0`)

### Phase 2: Tests first (red)

- `uv run --frozen pytest tests/app -q` — fail as intended: `ModuleNotFoundError: No module named 'cotraining.app.events'`
- `uv run --frozen pytest tests/app tests/db -q` — fail as intended (exit 4): `ImportError while loading conftest ... ModuleNotFoundError: No module named 'cotraining.adapters'`

### Phase 3: Alembic base and revision 0001

- `uv run --frozen alembic heads` before 0001 — pass (empty, exit 0)
- `COTRAINING_REQUIRE_DB=1 uv run --frozen pytest tests/app tests/db -q -x` — pass (52 passed)
- Step 3.6, by hand on the compose database `cotraining` (URL and the five password variables set in the shell to the placeholder, never in a file): `alembic upgrade head`, `downgrade base`, `upgrade head`, `downgrade base` — all exit 0 (`Running upgrade  -> 0001 ...`, `Running downgrade 0001 -> ...`); `alembic current` shows `0001 (head)` after upgrade and nothing after downgrade; afterwards `\dt` lists only `alembic_version`, `count(*)` 0, no `ct_%` role left
- Without `COTRAINING_DB_PASSWORD_CT_API`: `alembic upgrade head` — refused, `RuntimeError: role password variables not set: COTRAINING_DB_PASSWORD_CT_API`
- `alembic upgrade head --sql` — refused, `RuntimeError: offline SQL generation is not supported: role passwords bind at run time`

### Phase 4: The one-event-per-command helper

- `uv run --frozen pytest tests/app -q` — pass (6)
- `COTRAINING_REQUIRE_DB=1 uv run --frozen pytest tests/db/test_uow.py -q` — pass (3)
- `uv run --frozen mypy` — pass (`no issues found in 45 source files`)

### Phase 5: `check.mjs --full` runs the DB tests

- `node scripts/check.mjs --full` — pass, exit 0: `check: postgres up ok`, pytest `185 passed` (none skipped), `GET http://127.0.0.1:4710/health -> 200 {"status":"ok"}`, `check: all 16 steps ok (--full)`
- `node scripts/check.mjs --fast` with Postgres stopped — pass, exit 0: pytest `139 passed, 46 skipped`, `check: all 14 steps ok (--fast)`; skip reason `compose Postgres on 127.0.0.1:4711 unreachable (start it: docker compose -f infra/compose.yaml up -d --wait postgres)`
- `COTRAINING_REQUIRE_DB=1 uv run --frozen pytest tests/db -q` with Postgres stopped — fail as intended, exit 1 (`RuntimeError: ... COTRAINING_REQUIRE_DB=1 forbids skipping`)

### Phase 6: Docs

- `grep -c "## W2 decisions (slice wp2-event-store-roles, 2026-12-21)" docs/DECISIONS.md` — `1`

### Phase 7: Project-wide validation

- `uv run --frozen ruff check` — pass (`All checks passed!`; first run had 14 findings: E501 and S608, fixed by `ruff format` and `# noqa: S608` with a reason where SQL text carries only checked constants)
- `uv run --frozen ruff format --check` — pass (`48 files already formatted`)
- `uv run --frozen mypy` — pass
- `uv run --frozen pytest -rs` (Postgres up, `COTRAINING_REQUIRE_DB=1`) — pass (`185 passed`)
- `uv run --frozen python -m tools.scan` — pass (`scan: clean`); no allowlist entry added
- `uv lock --check` — pass
- `node scripts/secret-scan.mjs` — pass (`137 files, 0 findings`); no allowlist entry added
- `node scripts/check.mjs --full` — pass (above)
- Negative controls (Step 7.2), each restored from a byte copy and confirmed by `cmp` and a green rerun:
  - (a) row trigger statement disabled in `0001`: `test_trigger.py` fails 6 — UPDATE as `ct_owner` and as the superuser `cotraining`, DELETE as both, and both erasure add/rewrite payload cases; the privilege-refused cases still pass. Restored: `test_trigger.py` 20 passed.
  - (b) matrix widened (`ct_readonly` gains INSERT): `test_role_without_insert_cannot_write[ct_readonly]` fails. `test_grant_matrix_matches_database` stays green, because the migration grants from the matrix (see Additional or Deviating Changes). Restored.
  - (b2) drift outside the matrix: a raw `GRANT DELETE ON domain_events TO ct_api` in the migration fails the matrix test (`Extra items in the left set: ('domain_events', 'ct_api', 'DELETE')`); an undeclared table fails it (`tables without a grant matrix entry: ['control_probe']`). Restored: `tests/db` 46 passed.
- Step 7.5: no `ct_test_%` database and no other session left; no `ct_%` role left; `docker compose -f infra/compose.yaml down -v` run (this run started that postgres; nothing else was connected).

### Rework 2 validation

Iterations ran against a throwaway `postgres:16.16` container on 127.0.0.1:47713 (stopped afterwards), so they did not touch the shared compose project. The final `--full` ran on the compose stack after checking that it was down.

- Red first: `COTRAINING_TEST_DB_PORT=47713 COTRAINING_REQUIRE_DB=1 uv run --frozen pytest -q tests/db tests/app` failed as intended: `test_api_and_jobs_cannot_choose_seq[ct_api, ct_jobs]`, the three role-setup tests and the password test. `tests/test_alembic_revisions.py` also failed (`0001_domain_events.py imports [...cotraining...]`)
- Green: same command over the whole suite — pass (`201 passed`); afterwards no `ct_*` or `probe_role_*` role and no `ct_test_*` database was left
- Negative controls, each restored from a byte copy and confirmed by `cmp`:
  - (b, rerun) `ct_readonly` gains INSERT in `grants.py` only: `test_grant_matrix_matches_database` FAILS (the round-1 blind spot is closed). Restored
  - (c) the password handler removed: `test_failed_password_change_does_not_report_the_value` FAILS. Restored
  - (d) the unconditional `ALTER ROLE ... LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS` put back: `test_role_setup_runs_as_a_non_superuser_admin` FAILS. Restored
  - (e) the trigger's column guard disabled (`IF false AND ...`): all four `test_trigger_refuses_erasure_changing_other_columns` cases FAIL. Restored
  - (f) `DROP ROLE` replaced by `NULL`: `test_downgrade_drops_the_roles_nothing_else_uses` FAILS. Restored
- Hand round trip, `alembic upgrade head` / `downgrade base` / `upgrade head` / `downgrade base` on the throwaway server's `cotraining` database (URL and the five password variables set in the shell to the placeholder): all exit 0, `alembic current` = `0001 (head)` after the upgrade; afterwards only `alembic_version` in public and 0 `ct_*` roles. Inserting as `ct_readonly` gave `permission denied for table domain_events`
- `uv run --frozen ruff check` — pass; `ruff format --check` — pass (49 files); `mypy` — pass (46 source files)
- `node scripts/check.mjs --full` — pass, exit 0: pytest `201 passed`, mobile 79 passed, `GET /health -> 200`, `check: all 16 steps ok (--full)`
- F-m8 control: with `postgres` started by hand, `node scripts/check.mjs --full` — exit 1, `check: compose project cotraining is already running ...`, `postgres up FAIL`; the hand-started container was still `Up (healthy)` afterwards, so this run did not tear it down. It was then stopped with `down -v`
- Not exercised: `--full --keep-going` with a foreign stack. The smoke guard (`ownsStack`) was read, not run

### Manual verification (pending human)

- The trigger function's `ct_erasure` branch matches ADR-05 and the D3 split — How to verify: read `services/api/alembic/versions/0001_domain_events.py` (`_TRIGGER_FUNCTION`) beside `docs/adr/0005-erasure-append-only.md` and W2 decisions 4-5 — Status: **pending human verification**
- The `check.mjs` change and its reason are acceptable to David (the task asks to avoid the file unless unavoidable) — How to verify: read `git diff scripts/check.mjs` and W2 decision 10 — Status: **pending human verification**
- `services/api/AGENTS.md` describes the new commands and variables correctly — How to verify: read-through — Status: **pending human verification**
- (Round 2) The `check.mjs --full` refusal of a running stack (F-m8) is acceptable: it also refuses when David left a stack up by hand — How to verify: read `git diff scripts/check.mjs` and W2 decision 10 — Status: **pending human verification**

## Rework 2

Work list: every finding of `.rpi-tracking/reviews/2026-12-21/wp2-event-store-roles-review.md` (1 major, 10 minor). Tests first: the new tests ran red against the round-1 code (the seq override, the three role-setup tests, the password test and the frozen-revision guard failed), then green.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `services/api/alembic/versions/0001_domain_events.py`, `services/api/cotraining/adapters/db/grants.py` (docstring), `services/api/tests/test_alembic_revisions.py` (new), `services/api/tests/db/test_grants.py` (docstring), `services/api/AGENTS.md`, `docs/DECISIONS.md` (W2 decision 8) | 0001 imports nothing from `cotraining`: `ROLES`, the seven `GRANT` statements, `ct_owner` and `ct_erasure` in the trigger, and the password-variable prefix are literals. `grants.py` stays the declaration the test compares with. Control (b) rerun: widening `ct_readonly` in the matrix now fails `test_grant_matrix_matches_database` |
| F-m1 (RT2) | `services/api/cotraining/adapters/db/grants.py`, `0001_domain_events.py`, `services/api/cotraining/adapters/db/uow.py` (docstring), `services/api/tests/db/test_grants.py`, `docs/DECISIONS.md` (3) | `INSERT (actor_id, occurred_at, pact_id, payload, type)` instead of table INSERT; new `test_api_and_jobs_cannot_choose_seq[ct_api, ct_jobs]` (red before, green after) |
| F-m2 (RT3) | `0001_domain_events.py` (`_ensure_role_sql`), `services/api/tests/db/test_migration.py`, `services/api/cotraining/adapters/db/roles.py` (docstring), `services/api/AGENTS.md`, `docs/DECISIONS.md` (6) | Each `ALTER ROLE` names only an attribute the role holds. New tests: the setup runs as a `CREATEROLE` non-superuser; as the superuser it strips `CREATEDB CREATEROLE BYPASSRLS`; it refuses a role the admin cannot narrow. The `ct_owner` "runs migrations" wording (RT9) is corrected with it |
| F-m3 (RT4) | `0001_domain_events.py` (`_set_password_sql`), `test_migration.py`, `docs/DECISIONS.md` (6) | `EXCEPTION WHEN OTHERS` re-raises "setting the password of role <name> failed (SQLSTATE ...)" with the original SQLSTATE; new test with a synthetic value checks message, detail, hint and context |
| F-m4 (RT5) | `services/api/tests/db/test_uow.py`, `services/api/tests/app/test_events.py` | Renamed to `test_handler_append_is_refused_and_writes_nothing`; added `test_handler_swallowing_the_refusal_still_writes_nothing` (DB) and `test_handler_swallowing_the_append_refusal_still_fails` (unit), and `test_rollback_discards_every_row_the_transaction_wrote`, which puts two real rows in a transaction and rolls back |
| F-m5 (RT11) | `services/api/tests/db/test_migration.py`, `services/api/tests/db/conftest.py` | `migrated_db` is module-scoped; new `test_downgrade_drops_the_roles_nothing_else_uses` runs before its module's `migrated_db` exists and asserts the roles left equal those another database or session still uses (none on an unshared server) |
| F-m6 (RT12) | `services/api/tests/db/test_trigger.py` | New `test_trigger_refuses_erasure_changing_other_columns[seq, type, pact_id, occurred_at]`: one superuser transaction grants the column, `SET LOCAL ROLE ct_erasure`, updates; the trigger's message is asserted and the rollback leaves the grants as they were |
| F-m7 (RT13) | `services/api/tests/db/test_trigger.py` | Every refusal asserts its message too (`permission denied` or the trigger's); the old test is renamed `test_erasure_column_grants_refuse_other_columns` and asserts the grant refusal |
| F-m8 (RT14) | `scripts/check.mjs`, `docs/DECISIONS.md` (10) | `--full` runs `docker compose ps --quiet` first and fails when project `cotraining` is already running; only a run that started the stack runs `down -v`, the compose smoke included (also under `--keep-going`). Per-worktree projects and ports remain open (DECISIONS 10) |
| F-m9 (RT20, RT23) | `services/api/cotraining/app/events.py`, `docs/DECISIONS.md` (11) | The docstring says that projection writes have no path yet, and that `wp1-identity-api` (W3) adds a projection port |
| F-m10 (RT24) | `services/api/cotraining/app/ports.py`, `docs/DECISIONS.md` (11) | The `UnitOfWork` docstring names the missing projection accessor and the slice that adds it |

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.0 | `[x]` | installed; baseline `--fast` green; postgres up |
| Step 1.1 | `[x]` | `pyproject.toml`, `uv.lock`; pytest-asyncio resolved 1.5.0 |
| Step 1.2 | `[x]` | `tests/db/conftest.py` + `tests/db/support.py` (split, see deviations) |
| Step 2.1 | `[x]` | `tests/app/test_events.py`, `tests/fakes.py` (+1 test, see deviations) |
| Step 2.2 | `[x]` | `tests/db/test_migration.py` |
| Step 2.3 | `[x]` | `tests/db/test_trigger.py` |
| Step 2.4 | `[x]` | `tests/db/test_grants.py` (catalogs instead of information_schema) |
| Step 2.5 | `[x]` | `tests/db/test_uow.py` |
| Step 3.1 | `[x]` | `adapters/__init__.py`, `adapters/db/__init__.py`, `roles.py` |
| Step 3.2 | `[x]` | `adapters/db/grants.py` |
| Step 3.3 | `[x]` | `adapters/db/config.py`, `engine.py` |
| Step 3.4 | `[x]` | `alembic.ini`, `alembic/env.py`, `alembic/script.py.mako` |
| Step 3.5 | `[x]` | `alembic/versions/0001_domain_events.py` |
| Step 3.6 | `[x]` | hand round trip on `cotraining`, output above |
| Step 4.1 | `[x]` | `app/ports.py` `UnitOfWork` |
| Step 4.2 | `[x]` | `app/events.py` |
| Step 4.3 | `[x]` | `adapters/db/uow.py` |
| Step 5.1 | `[x]` | `scripts/check.mjs` |
| Step 6.1 | `[x]` | `services/api/AGENTS.md` |
| Step 6.2 | `[x]` | `docs/DECISIONS.md` |
| Step 7.1 | `[x]` | all commands green |
| Step 7.2 | `[x]` | controls (a), (b), plus (b2) added |
| Step 7.3 | `[x]` | ruff E501/S608 fixed inline |
| Step 7.4 | `[x]` | nothing beyond minor |
| Step 7.5 | `[x]` | compose down; nothing left on the server |
| Rework 2: F-M1 to F-m10 (added) | `[x]` | see `## Rework 2` |

## Additional or Deviating Changes

- (Round 2) `migrated_db` is module-scoped instead of session-scoped.
  - Reason: F-m5. With a session fixture, the downgrade's role drop could never run inside the suite. Each of the four DB modules now migrates its own database (four upgrades instead of one, about a second more).
  - Trace: Rework 2, F-m5
- (Round 2) The role tests create probe roles named `probe_role_<letters>`, not `ct_*`, and drop them in `finally`.
  - Reason: roles are cluster-wide, and other tests read every `ct_%` role.
  - Trace: Rework 2, F-m2/F-m3
- (Round 2) The trigger's payload message is now `'domain_events: % may only remove payload keys or null their values', current_user`.
  - Reason: with the literal `ct_erasure` the line exceeded ruff's 100 columns. In that branch `current_user` is always `ct_erasure`, so the text is the same.
  - Trace: Rework 2, F-M1
- (Round 2) `cotraining/adapters/db/roles.py`: the `OWNER` docstring no longer says the owner runs migrations (RT9, a NOTE). It changed with F-m2's documentation of who runs migrations.
  - Trace: Rework 2, F-m2

- Test helpers live in `services/api/tests/db/support.py`, not in `conftest.py`.
  - Reason: test modules import the helpers (`TestDb`, `sqlstate`, `upgrade`), and importing a conftest module directly is fragile; conftest keeps only hooks and fixtures.
  - Trace: Step 1.2
- `migrated_db` downgrades before it drops its database.
  - Reason: exercises the downgrade on a used database, and leaves no `ct_*` role on the shared server after a run (verified: none left).
  - Trace: Step 1.2
- The superuser password variable for tests is `COTRAINING_TEST_DB_PASSWORD` (default the placeholder), as the plan says; the port variable `COTRAINING_TEST_DB_PORT` (default 4711).
  - Trace: Step 1.2
- Added `test_handler_may_not_commit_itself` (unit).
  - Reason: `run_command` owns the transaction boundary; a handler that commits would break "one event in its transaction", so the view's `commit`/`rollback` raise `EventCountError`, and this test covers it.
  - Trace: Step 2.1 / 4.2
- The handler receives a view of the unit of work, not the adapter's own object: `append`, `commit` and `rollback` on it raise `EventCountError`. The plan's "wrapped so that any direct append counts" is implemented as a refusal (and the count is also checked after the handler, in case it swallowed the error). No accessor to the inner unit of work is exposed; the first projection slice adds a projection port (W2 decision 11).
  - Trace: Step 4.2
- `test_grants.py` reads privileges from `pg_class.relacl` / `pg_attribute.attacl` via `aclexplode`, not `information_schema`.
  - Reason: `information_schema.column_privileges` repeats a table-level grant on every column, so an exact comparison with the matrix needs the catalogs. PUBLIC is included in the comparison (it must hold nothing).
  - Trace: Step 2.4
- `test_migration.py` also asserts that no `ct_*` role is superuser, CREATEROLE, CREATEDB or BYPASSRLS; `0001` sets `NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS` explicitly on every role.
  - Reason: least privilege holds even if a role pre-existed with wider attributes.
  - Trace: Step 2.2 / 3.5
- `0001` adds `CONSTRAINT ck_domain_events_payload_object CHECK (jsonb_typeof(payload) = 'object')` and `REVOKE ALL ON FUNCTION domain_events_append_only() FROM PUBLIC`.
  - Reason: the erasure rule iterates payload keys and needs an object; the trigger function need not be callable by anyone directly. Recorded in W2 decision 4.
  - Trace: Step 3.5
- The trigger's payload rule is one query: a key in NEW absent from OLD, or a non-null NEW value differing from OLD, is refused.
  - Trace: Step 3.5
- `alembic.ini` uses `prepend_sys_path = %(here)s` and `path_separator = os` (the plan said `.`); `env.py` calls `fileConfig` only when `config.attributes["configure_logger"]` is not False, so tests keep pytest's logging.
  - Reason: `%(here)s` works whatever the cwd; `path_separator` silences Alembic's legacy-format warning.
  - Trace: Step 3.4
- Negative control (b) behaved differently from the plan's expectation: widening the matrix also widens the migration (it grants from the matrix), so `test_grant_matrix_matches_database` stays green while `test_role_without_insert_cannot_write` fails. Control (b2) was added to show what the matrix test does catch: a grant outside the matrix, and a table without an entry. The plan's Falsifiable Verification line for the matrix ("fails when ... passes after Step 7.2(b) widens the matrix") does not hold as written; the guard against a widened matrix is the behavioural tests (`test_role_without_insert_cannot_write`, `test_api_and_jobs_cannot_read_event_content`) and review of `grants.py`. For Review.
  - Trace: Step 7.2
- The shared compose stack was removed by another process (most likely a sibling W2 worktree's `check.mjs --full` `down -v`) mid-run; the DB tests then skipped (probe timed out). Postgres was started again and the run repeated. This is the shared-resource risk of research D1, now recorded in W2 decision 10. Postgres was also restarted by someone else once ("Up 2 minutes" before `--full`).
  - Trace: out-of-band

## Blockers

None.

## Release Summary

Round 2 adds `services/api/tests/test_alembic_revisions.py` and changes files already in the slice; the count below is round 1's. 29 files: 7 modified (`services/api/pyproject.toml`, `services/api/uv.lock`, `services/api/cotraining/app/ports.py`, `services/api/tests/fakes.py`, `scripts/check.mjs`, `services/api/AGENTS.md`, `docs/DECISIONS.md`) and 22 added (Alembic base and revision `0001`, `cotraining.adapters.db`, `cotraining.app.events`, `tests/app/`, `tests/db/`). Nothing is applied anywhere: no hosted migration, no cloud call, no remote. Operator notes: running a migration needs `COTRAINING_DATABASE_URL` and the five `COTRAINING_DB_PASSWORD_CT_*` variables (locally the placeholder `dev-only-not-a-secret`; hosted, Key Vault secrets David creates before any hosted migration, W2 decision 6). `node scripts/check.mjs --full` now needs Docker from its first step, and two `--full` runs on one machine collide on compose project `cotraining` and port 4711: run them serially. Since round 2, `--full` refuses to start when the project is already running. The image gains the new runtime dependencies through `uv.lock`; `alembic/` is not in the image yet (W2 decision 12).
