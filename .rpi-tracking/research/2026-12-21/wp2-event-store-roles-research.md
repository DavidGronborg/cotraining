<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: research:wp2-event-store-roles -->
# Research: wp2-event-store-roles (Alembic base, `domain_events` with trigger, `ct_*` roles, one-event-per-command helper)

**Commit:** 50b18a6cf79f6139ca74c41e6d9dc32fe64701a4
**Branch:** run/wp2-event-store-roles
**Repo:** wp2-event-store-roles (worktree of C:/dev/cotraining)
**Date:** 2026-12-21

CoTraining BUILD wave W2, the persistence base: SQLAlchemy 2 async and Alembic, the first migration creating the append-only `domain_events` table and its trigger, the `ct_*` database roles, and a helper that makes one command write exactly one event in its transaction (AC-X2). This slice is the only W2 slice that may change `pyproject.toml` and `uv.lock`. Provenance of the spec side: platform `delivery/cotraining/` (SPEC, design/ARCHITECTURE.md, design/TECH-SPEC.md, THREAT-MODEL.md, build/WAVE-PLAN.md), read-only. Research steps ran in the worktree only; the one experiment (a throwaway `postgres:16.16` container on an ephemeral loopback port, stopped afterwards) wrote nothing to the repo.

## Scope and Success Criteria

- Scope in: `services/api/alembic.ini` and `services/api/alembic/` (env, versions), `cotraining.adapters.db` (engine, session, event store adapter, role and grant matrix), `cotraining.app` helper plus its port, the `pyproject.toml` and `uv.lock` change, integration tests against compose Postgres (host port 4711), a `check.mjs` change only if DB tests must run inside `--full` (see Open Decisions), `docs/DECISIONS.md` heading `W2 decisions (slice wp2-event-store-roles, 2026-12-21)`, AGENTS.md updates (`services/api`, `infra` if compose changes), ADR-05 status line unchanged.
- Scope out: every table other than `domain_events` (pacts, projections, `snap_moments`, outbox: later slices), the erasure command itself (`cotraining.app.erasure.PERSONAL_KEYS` and the `DELETE /me` step are WP9), AC-X3 job idempotency, FastAPI wiring of a session dependency, the hosted migration step (`deploy.yml`, `.github/` is not ours), any cloud call.
- Assumptions:
  - A1. `services/api/cotraining/adapters/db/` is the persistence package: ARCHITECTURE 2.2 names `cotraining.adapters.db` ("SQLAlchemy 2 async repositories, Alembic migrations, roles and grants", ARCHITECTURE.md:80), and `services/api/AGENTS.md` says adapters arrive with W2. The task's `cotraining/infra/` alternative is not used.
  - A2. "Pinned" means exact `==` pins in `pyproject.toml` for the new packages plus the lock, not the `>=` floor style the W0 dependencies use (pyproject.toml deps are `>=`). Reason: the task says pinned; the lock already pins transitively.
  - A3. Hosted roles are created by the migration or a bootstrap with CREATEROLE rights; the Azure admin login created in `infra/main.bicep:207` can do it. No hosted action happens in this slice.
- Success criteria for this research:
  - The planner can begin without re-investigating the trigger rule, the role matrix, the Postgres facts that shape the helper, or the test and `check.mjs` interplay.
  - The selected approach is supported by cited evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp2-event-store-roles --repo C:/dev/af-wt/wp2-event-store-roles --term domain_events --term ct_erasure --term alembic --term wp2-event-store-roles` exited 1 with 24 hits, all dispositioned unrelated or related: pickaxe 739d8fd (W0 skeleton) adds only the words `domain_events` and `ct_erasure` in docs (ADR-05 and AGENTS text, `docs/adr/0005-erasure-append-only.md:9`), related; pickaxe d600c35 (W1a Bicep) and the head-file and sibling-worktree hits are the W1a plan, research and review files that name the slice `wp2-event-store-roles` as the consumer of the Key Vault hook (`docs/DECISIONS.md:59`), related; no code, migration, table or branch commit exists (`git branch -a` shows `run/wp2-event-store-roles` at main's HEAD 50b18a6; `grep -ril alembic` finds no use outside docs). No same-change hit.
- Task kind: new - STAGE-INPUT `taskKind`; nothing like it exists (no `adapters/` package, no DB dependency in `services/api/pyproject.toml:7-10`).
- Premise: N/A - new work, no behaviour to confirm. (The task's claims about the repository, such as the compose Postgres port and the owned paths, are checked in Evidence anyway.)

## Research Questions

1. What exists today that the slice builds on or must not break (compose Postgres, settings, scan, layout test, check.mjs)?
2. What do SPEC, ARCHITECTURE and TECH-SPEC fix for the table, the trigger, the roles and the helper?
3. How can the append-only rule hold for every role but `ct_erasure`, and what exactly may `ct_erasure` change?
4. How does least privilege interact with the helper (INSERT only, sequence rights, `RETURNING`)?
5. Where do roles and their passwords come from, locally and hosted?
6. How do the integration tests reach Postgres inside `node scripts/check.mjs --full`?
7. Which versions are pinned, and what does the new dependency set do to the existing guards (ruff `S`, mypy strict, literal scan, Docker image)?

## Selected Approach

**Alembic revision `0001` creating `domain_events`, its guard trigger and the five roles' grants, in `cotraining.adapters.db`; a port-based one-event-per-command helper in `cotraining.app`; column-level least privilege declared in one grant matrix that a test checks against `information_schema`.**

**Rationale:** ARCHITECTURE.md:255-262 and 276-286 fix the table and the role table, ADR-05 fixes the trigger rule (TECH-SPEC.md:88-92), and the two Postgres facts verified below (an INSERT-only role needs `SELECT (seq)` for `RETURNING`; an identity column needs no sequence grant) decide the helper's shape. Keeping the SQLAlchemy code in `adapters.db` and the transaction boundary behind a port keeps `cotraining.app` framework-free as `services/api/AGENTS.md` requires.

**Pattern reference:** module boundaries `services/api/AGENTS.md` (Boundaries: `cotraining.app` holds handlers and ports, adapters arrive with W2); ports as `Protocol` classes `services/api/cotraining/app/ports.py:16-29`; fakes in `services/api/tests/fakes.py`.

**Design, in the order a plan would build it (test first throughout):**

1. **Dependencies.** Add `sqlalchemy[asyncio]`, `asyncpg`, `alembic` with `==` pins, and `pytest-asyncio` to the dev group; `uv lock` regenerates `uv.lock`. Candidate versions resolved today with `uv pip compile --python-version 3.12`: sqlalchemy 2.1.10, alembic 1.20.1, asyncpg 0.32.0 (transitive greenlet 3.5.6, mako 1.4.3, markupsafe 3.0.4). The plan re-resolves and records the pinned set; pytest-asyncio's version is not resolved here. `psycopg` is not needed: asyncpg is TECH-SPEC's choice (TECH-SPEC.md:14).
2. **Table `domain_events`** (ARCHITECTURE.md:255-262): `seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY`, `pact_id uuid NULL` (no FK: `pacts` does not exist until a later slice, and identity-level events such as `user_erased` have no pact), `actor_id uuid NULL`, `type text NOT NULL`, `payload jsonb NOT NULL DEFAULT '{}'`, `occurred_at timestamptz NOT NULL` (set from the injected `Clock`, never `now()`, AC-X4 spirit); index on `(pact_id, seq)`. SPEC 6A says every table carries `created_at` (SPEC.md:293); `occurred_at` is the event's creation instant, recorded as a decision rather than duplicating the column.
3. **Trigger.** A `BEFORE UPDATE OR DELETE` row trigger and a `BEFORE TRUNCATE` statement trigger call one `plpgsql` function. Rule (AC-X2, ADR-05, ARCHITECTURE.md:286): DELETE and TRUNCATE are refused for every role, `ct_erasure` included; UPDATE is refused unless `current_user = 'ct_erasure'`, and then only when every column other than `actor_id` and `payload` is unchanged. TRUNCATE is covered although AC-X2 names only UPDATE and DELETE: a role holding the TRUNCATE privilege would otherwise bypass the row triggers. The function raises with SQLSTATE `42501` (insufficient_privilege) so the privilege-denied and trigger-denied failures are one error class in tests. `current_user` (not `session_user`) is used so a `SET ROLE` is judged as the role in force.
   - Payload-key restriction. ARCHITECTURE.md:286 limits `ct_erasure` to keys in `cotraining.app.erasure.PERSONAL_KEYS`, a module this slice does not own (erasure is WP9). The database cannot import it. Selected: the trigger enforces the structural half (payload for `ct_erasure` may only lose keys or have values set to JSON null, never gain a key or change a non-null value to another non-null value), and the key list itself is enforced by the erasure command and its own test in WP9. Recorded as a decision, because it narrows what "only those keys" means in the DB (see Open Decisions D3).
4. **Grants** (ARCHITECTURE.md:278-284), `domain_events` only, since no other table exists:
   - `ct_owner`: owns the schema and table (migration role).
   - `ct_api`, `ct_jobs`: `INSERT` plus column `SELECT (seq)` (needed for `RETURNING seq`, verified below). No UPDATE, DELETE, TRUNCATE.
   - `ct_erasure`: `UPDATE (actor_id, payload)` and `SELECT (seq, actor_id, payload, pact_id)` (an UPDATE with a `WHERE` on `actor_id` needs SELECT on the referenced columns; the plan confirms the minimum by test).
   - `ct_readonly`: `SELECT` on `domain_events`. Its exclusion of `fire_at` and media paths concerns tables that do not exist yet; the later slice that creates them grants per column.
   - No `ALTER DEFAULT PRIVILEGES`: a table-level default grant would cover `snap_moments.fire_at` and a column-level REVOKE cannot undo a table-level GRANT. Instead, a guard test enumerates every table in the schema and compares each role's privileges with a declared matrix in `adapters/db/grants.py`, so a later migration that adds a table without extending the matrix fails.
   - `REVOKE ALL ON SCHEMA public FROM PUBLIC` is not decided here (see Open Decisions D5).
5. **Roles and passwords.** The migration creates the five roles idempotently (`DO $$ ... IF NOT EXISTS ...`), `LOGIN` for `ct_owner`, `ct_api`, `ct_jobs`, `ct_erasure`, `ct_readonly`, with the password taken from the environment (`COTRAINING_DB_PASSWORD_<ROLE>`), never from the revision text. In local and test runs the harness supplies the dev-only placeholder `dev-only-not-a-secret` (W0 decision 8, `docs/DECISIONS.md:25`; CLAUDE.md Rules). A missing variable fails the migration; it never falls back to a default inside the code path that hosted runs use.
   - Roles are cluster-level objects in Postgres, so concurrent test databases share them. Role creation is idempotent, and downgrade revokes grants and drops the roles only when nothing else depends on them (checked in `pg_shdepend`), otherwise leaves the roles in place. This is what "downgrade works" can honestly mean for cluster objects and is recorded as a decision (Open Decisions D4).
6. **Alembic.** `services/api/alembic.ini` (no URL in it), `services/api/alembic/env.py` in the async pattern (`run_sync` on an `AsyncEngine` from `COTRAINING_DATABASE_URL`, connecting as the migration role), `alembic/versions/0001_domain_events.py` with `upgrade` and `downgrade` written together; the migration is expand-only (a new table), downgrade drops it. mypy covers only `cotraining`, `tools`, `tests` (`pyproject.toml` `[tool.mypy] files`); ruff covers everything, including `alembic/`, with rule set `E,F,W,I,B,UP,S` (pyproject.toml `[tool.ruff.lint]`), so the SQL strings in the revision need care with `S608` (the revision's DDL is constant text, not interpolated).
7. **Helper** (`cotraining.app.events`, port in `ports.py`): a frozen `NewEvent(type, pact_id, actor_id, payload)`; a `UnitOfWork` port with `async with` semantics exposing `append(event, occurred_at) -> int`; and `run_command(uow_factory, clock, handler)` where the handler returns the one `NewEvent`. The helper stamps `occurred_at` from the injected `Clock` (`ports.py:16-22`), calls the handler inside the open transaction (so projection writes share it), appends exactly one event, commits. Zero events or a second `append` in one transaction raises `EventCountError` and rolls back; this is the test AC-X2 asks for ("a test per command counts rows"), and the later command slices reuse it. The SQLAlchemy `UnitOfWork` adapter lives in `adapters/db/uow.py` and uses `INSERT ... RETURNING seq` as `ct_api`.
8. **Tests** (integration, against compose Postgres 4711), each created in a throwaway database `ct_test_<uuid>` on the shared server so parallel runs do not collide, upgraded by the real Alembic command: upgrade then downgrade then upgrade; the negative controls (UPDATE refused for `ct_api`, `ct_jobs`, `ct_readonly` and `ct_owner`; DELETE and TRUNCATE refused for all including `ct_erasure`; `ct_erasure` may clear a payload key and rewrite `actor_id` but not change `type`; a role without INSERT cannot write (`ct_readonly`); `ct_api` cannot SELECT `payload`); the grant-matrix guard; the helper's one-event rule with a fake `UnitOfWork` (unit) and the real one (integration). Tests connect as the real login roles (the AC-X2 wording: "test as the application role", SPEC.md:105).

**Implementation impact (preview, not a plan):**

- `services/api/pyproject.toml`, `services/api/uv.lock` (dependencies and the pytest-asyncio setting)
- `services/api/alembic.ini`, `services/api/alembic/env.py`, `services/api/alembic/versions/0001_*.py`
- `services/api/cotraining/adapters/__init__.py`, `adapters/db/` (`config.py`, `engine.py`, `uow.py`, `grants.py`)
- `services/api/cotraining/app/ports.py` (UnitOfWork port), `services/api/cotraining/app/events.py` (helper)
- `services/api/tests/` (a DB fixture module, migration, trigger, roles, grants, helper tests) and `tests/test_layout.py` only if it must list the new paths
- `services/api/AGENTS.md` (commands: migrate; boundaries: adapters), `infra/AGENTS.md` if compose changes, `docs/DECISIONS.md`
- `scripts/check.mjs` and `infra/compose.yaml`: only per Open Decisions D1.

## Evidence

### Codebase

- `services/api/pyproject.toml:7-10` - runtime deps are `fastapi>=0.168.3`, `uvicorn>=0.58.0` only; no DB package. Dev group `:13-18`: pytest, httpx2, ruff, mypy; no pytest-asyncio. `[tool.ruff.lint] select = ["E","F","W","I","B","UP","S"]`, tests ignore `S101`; `[tool.mypy] strict = true`, `files = ["cotraining","tools","tests"]`; pytest `addopts = "-q"`, `testpaths = ["tests"]`.
- `services/api/cotraining/app/ports.py:16-29` - `Clock` (`now()` aware UTC) and `RandomSource` as `Protocol`s; docstring says adapters and the composition root come later. The helper takes `Clock`; it never reads the wall clock.
- `services/api/AGENTS.md` (Boundaries) - `cotraining.app`: command handlers and ports; "Adapters (`cotraining.adapters.*`) arrive with W2; `azure.*` is imported only there"; Stack row "PostgreSQL 16 + SQLAlchemy 2 async and Alembic (from W2; none in W0)". Commands run via `uv run --directory services/api`.
- `services/api/tools/scan_allowlist.py` - scan allows only `0`, `1`, `-1` anywhere and one site entry; any int or float literal in `cotraining/` equal to a settings default fails. Pool sizes, timeouts or the port 4711 as a default in `cotraining/` must not equal a settings default; the plan checks `tools/scan.py` against the new code. `docs/DECISIONS.md:26` (W0 decision 6): settings have no environment override until "the first consumer that needs one (W2 connection settings)": this slice is that consumer; the connection URL is read from the environment in `adapters/db/config.py`, not added to the frozen `Settings` dataclass (a connection string is not a numeric rule, AC-X1).
- `infra/compose.yaml` (service `postgres`) - image `postgres:16.16`, `POSTGRES_USER: cotraining`, `POSTGRES_DB: cotraining`, password `dev-only-not-a-secret` ("NOT a secret"), host `127.0.0.1:4711:5432`, volume `pgdata`, healthcheck `pg_isready`. The compose user is the bootstrap superuser, so a migration run as it can `CREATE ROLE`. Project name is fixed `cotraining` (`name: cotraining`). CLAUDE.md Ports table: postgres 4711.
- `scripts/check.mjs` (FAST list, steps in order) - `secret scan`, `scripts test`, `infra verify self-test`, `infra verify`, `uv sync --frozen --quiet`, `ruff check`, `ruff format --check`, `mypy`, `pytest`, `scan`, contracts, mobile; `--full` appends `compose smoke` (`up -d --build --wait`, GET `/health`, `down -v`). pytest runs before and without any compose service in both modes. Every `uv` call uses `--frozen`, so a changed `pyproject.toml` without a regenerated `uv.lock` fails `uv sync --frozen`.
- `services/worker/Dockerfile` - copies `services/api/pyproject.toml`, `uv.lock` and `services/api/cotraining` only, then `uv sync --frozen --no-dev`. New runtime dependencies enter the image automatically; `services/api/alembic/` does not (a hosted migrate step needs a later decision, out of scope here: `.github/` is not ours, and `ARCHITECTURE.md:311` says migrations run before the new revision takes traffic).
- `docs/DECISIONS.md:59` (W1a decision 2) - `keyVaultSecretNames` is "the hook for W2's database role passwords"; `infra/main.bicep:207-208` - PostgreSQL admin login and password are Bicep parameters. Hosted role passwords therefore arrive as Key Vault secrets David creates; this slice only defines the environment variable names it reads.
- `docs/adr/0005-erasure-append-only.md:9` - ADR-05 text as copied from TECH-SPEC.

### Spec evidence (platform, read-only)

- SPEC.md:105 (AC-X2) - every state change writes exactly one row to `domain_events` in the same transaction as any projection update; "A test per command counts rows"; "`UPDATE` and `DELETE` on `domain_events` are refused at the database level (test as the application role)".
- SPEC.md:106 (AC-X3) - time-based transitions idempotent; for this slice only the helper's event count matters, job-step idempotency is a later slice's test.
- SPEC.md:243-260 (section 4) - SQLAlchemy 2 async, Alembic, PostgreSQL 16; data classes that may not pass through AI include "the contents of `domain_events` from production"; synthetic data only.
- SPEC.md:291-309 (6A) - ids are UUIDv7, timestamps UTC, every table carries `created_at`; "Projections remain rebuildable from `domain_events`".
- ARCHITECTURE.md:255-262 - `domain_events { bigint seq, uuid pact_id, uuid actor_id, text type, jsonb payload "ids, not text or names", timestamptz occurred_at }`; `:206` relation `pacts ||--o{ domain_events`.
- ARCHITECTURE.md:276-286 - the five roles and the trigger sentence: refuses `UPDATE` and `DELETE` for every role except `ct_erasure`, which "may only change `actor_id` and the payload keys listed in `cotraining.app.erasure.PERSONAL_KEYS`".
- ARCHITECTURE.md:79-80 - app layer: "exactly one `domain_events` row per state change ... commit"; `cotraining.adapters.db`: "SQLAlchemy 2 async repositories, Alembic migrations, roles and grants".
- TECH-SPEC.md:14 (asyncpg), :46-48 and :88-92 (ADR-05: erasure through a narrow role, trigger dropped = rejected, "a test proves that `ct_api` and `ct_jobs` still cannot update or delete an event"), :51 (password roles in Container Apps secrets).
- THREAT-MODEL.md:57 (T9) - anonymisation runs under a dedicated, narrow role which "rewrites only identifying fields, writes its own audit event, and is covered by a test"; payloads carry ids not text.
- build/WAVE-PLAN.md:50 (W2 row) - "Alembic base, `domain_events` with its trigger, `ct_*` roles, one-event-per-command helper; the only migration slice in the wave", parallel-safe; WAVE-PLAN.md:19 - "the WP2 event store and DB roles before WP1 identity (W2 before W3)", so `wp1-identity-api` is the first consumer of the helper.

### Experiment (read-only against a throwaway container, 2026-12-21)

A `postgres:16.16` container on an ephemeral loopback port, stopped afterwards, nothing touched in the repo. Verbatim outcomes:

- A login role with only `INSERT` on a table with a `bigint GENERATED ALWAYS AS IDENTITY` key: `insert ... values ('a')` succeeds (`INSERT 0 1`), so no `USAGE` on the identity sequence is needed.
- The same role: `insert ... returning seq` fails with `ERROR: permission denied for table domain_events`.
- After `grant select (seq) on domain_events to ct_api`: `insert ... returning seq` succeeds (returns `2`); `select type from domain_events` is still `permission denied`; `select seq` works.
- A failed insert still consumed a sequence value (seq 2 was skipped on the failed attempt), so `seq` has gaps; with concurrent transactions `seq` order is not commit order. Consumers that fold events must not assume gap-free or commit-ordered `seq` (a note for the projection slices, not a defect here).

### External

- `uv pip compile --python-version 3.12` for `sqlalchemy[asyncio]`, `alembic`, `asyncpg`, `psycopg[binary]`: resolved sqlalchemy 2.1.10, alembic 1.20.1, asyncpg 0.32.0, greenlet 3.5.6, mako 1.4.3, markupsafe 3.0.4, psycopg 3.3.10 (verified 2026-12-21). No library documentation URLs are cited: the async Alembic `env.py` pattern is taken from Alembic's own async template, which the plan reads from the installed package after `uv sync` rather than from memory.

### Conventions Observed

- Test-first, red run recorded in the changes log (`AGENTS.md` Conventions).
- Synthetic names only in fixtures (`user-synthetic-a`, `pact-demo-1`): AGENTS.md Boundaries; applies to event payloads in tests.
- Docs ship with code: DECISIONS.md and package AGENTS.md updated in the slice (AGENTS.md Conventions; this task).
- LF line endings, source-text tests fold `\r\n` (CLAUDE.md Rules).
- Dev-only credential `dev-only-not-a-secret` is the single allowed credential (CLAUDE.md Rules; `scripts/secret-scan.mjs` runs in `check.mjs`); a role-password variable name or a placeholder in tests must not trip the scan, which the plan verifies by running it.
- Ports change in `infra/compose.yaml`, CLAUDE.md, `infra/AGENTS.md` and `scripts/check.mjs` together (CLAUDE.md Ports): no port changes here.

## Alternatives Evaluated

### Alternative A: Roles created by a bootstrap script outside Alembic

- Summary: compose and the hosted server create `ct_*` roles at server init; the migration only grants.
- Pros: no CREATEROLE needed by the migration role; clean cluster/database split.
- Cons: needs an init script mounted into compose (`infra/compose.yaml` change) and a separate hosted path; the roles and the table they guard are no longer one reversible unit, and the test would not exercise role creation.
- Rejected because: ARCHITECTURE.md:80 puts "roles and grants" in the Alembic adapter, and the task asks for the roles in this slice; the idempotent in-migration creation keeps one reviewed path. Kept as the fallback if D4's hosted check shows the admin cannot create roles.

### Alternative B: Drop the privilege for UPDATE and DELETE and rely on grants alone (no trigger)

- Summary: ct_api and others simply lack UPDATE and DELETE.
- Pros: simpler; no plpgsql.
- Cons: the owner and any future grant would bypass it silently; the task and ARCHITECTURE.md:286 require a trigger.
- Rejected because: TECH-SPEC.md:46-48 and ADR-05 choose "narrow `ct_erasure` role + id-only payloads" with the trigger, and AC-X2 says "refused at the database level".

### Alternative C: Return the event key from the app instead of the database (no `RETURNING`)

- Summary: generate the event id client-side (UUIDv7) and skip `SELECT (seq)` for `ct_api`.
- Pros: `ct_api` is strictly INSERT-only, matching ARCHITECTURE.md:281 literally.
- Cons: changes the table's key from `bigint seq` (ARCHITECTURE.md:255) to a UUID, a schema decision beyond this slice that every projection reader would inherit.
- Rejected because: the column grant `SELECT (seq)` exposes only an ever-increasing counter, and the key stays as the architecture accepted it. Raised as D2 so David can choose the stricter reading.

### Alternative D: Sync SQLAlchemy and psycopg for the base

- Summary: sync engine for migrations and tests.
- Pros: no pytest-asyncio, a simpler Alembic `env.py`.
- Cons: the architecture and TECH-SPEC fix "SQLAlchemy 2 async with asyncpg" (TECH-SPEC.md:14); tests would not exercise the production driver or its error classes.
- Rejected because: it diverges from the accepted stack. Alembic still may run sync-style through `run_sync`; the production code path stays asyncpg.

### Alternative E: `testcontainers` or per-test Docker in pytest

- Summary: tests start their own Postgres.
- Pros: no dependency on compose state.
- Cons: a new dependency and docker spawn inside tests; the task says "against the compose Postgres (port per CLAUDE.md)".
- Rejected because: it contradicts the task and CLAUDE.md's single local environment.

## Open Decisions for the User

None blocks the plan; each has a default the plan takes unless David overrides.

- **D1. How DB tests run inside `check.mjs --full` (recommended: the minimal `check.mjs` change).** Today pytest runs before any compose service (`scripts/check.mjs` FAST list), so DB tests cannot reach Postgres in either mode. Options: (a) tests skip when Postgres is unreachable, and `--full` brings up only the `postgres` service before pytest, sets `COTRAINING_REQUIRE_DB=1` so a missing DB fails instead of skipping, and the existing smoke teardown (`down -v`) still ends the run; `--fast` keeps working without Docker (DB tests skip with a visible reason). (b) leave check.mjs alone; DB tests skip in `--full` and are run by hand, which would not satisfy "`--full` exits 0 with integration tests". (c) tests shell out to `docker compose` themselves. Recommend (a); the reason for touching `scripts/check.mjs` goes in DECISIONS.md, as the task requires. Shared-resource risk: compose project `cotraining` and host port 4711 are fixed, so two worktrees running `--full` at once collide on `up` and on `down -v`; the sibling W2 slices share this. The plan should run the full check serially and per-run databases (`ct_test_<uuid>`) keep test data apart only while the server stays up.
- **D2. Is `SELECT (seq)` for `ct_api` and `ct_jobs` acceptable?** ARCHITECTURE.md:281 says "`INSERT` only on `domain_events`"; verified today that `INSERT ... RETURNING seq` fails without it. Options: grant `SELECT (seq)` (recommended; leaks only a counter, nothing else is readable by those roles); or drop `RETURNING` and have the helper not return the key (the helper's callers then cannot learn the event key; fine for W2, awkward for later outbox rows); or switch the key to a client-generated UUID (Alternative C). Recommend the column grant, recorded in DECISIONS.md.
- **D3. Payload-key enforcement split.** The DB trigger enforces "only `actor_id` and payload, payload may only be cleared"; the `PERSONAL_KEYS` list stays in WP9's erasure module. Alternative: duplicate the list into the migration (couples schema to an app constant; changing it needs a migration). Recommend the split; AC-9.2's own test closes the list.
- **D4. Role lifecycle in downgrade.** Roles are cluster-level; downgrade drops them only when no other database depends on them, otherwise leaves them and revokes grants. Alternative: never drop roles. Recommend the conditional drop so a clean database round-trips to empty.
- **D5. `REVOKE ALL ON SCHEMA public FROM PUBLIC`.** PostgreSQL 15 and later already withhold `CREATE` on `public` from PUBLIC; plan to assert that `ct_api` cannot create objects, and revoke explicitly in the migration if the assertion fails on the compose image. No decision needed unless the assertion shows otherwise.
- **D6. Role passwords hosted.** The migration reads `COTRAINING_DB_PASSWORD_<ROLE>`; David creates the Key Vault secrets (the `keyVaultSecretNames` hook, `docs/DECISIONS.md:59`) and the deploy step maps them. Out of this slice; listed so the variable names (to be fixed in the plan) are not a surprise.
- **D7. UUID versions.** SPEC 6A says ids are UUIDv7; `domain_events` keys on `bigint seq`, and `pact_id`, `actor_id` are plain `uuid`. Nothing in this slice generates a UUID. Noted only.

## Potential Next Research

- Hosted migration step (`deploy.yml`, a `migrate` entrypoint or job, copying `alembic/` into the image) - Reason: the Dockerfile copies only `cotraining/`, so a hosted run needs a decision; not W2. Reference: `services/worker/Dockerfile`, `ARCHITECTURE.md:311`.
- `cotraining.app.erasure.PERSONAL_KEYS` and the `ct_erasure` test of the real path - Reason: closes D3 and AC-9.2; WP9. Reference: SPEC.md AC-9.2, TECH-SPEC.md:88-92.
- Event ordering for projection folds (`seq` gaps and commit order, verified above) - Reason: `dom-game-projections` and `streak_state` fold events; advisory-lock or `xmin`-horizon reads may be needed. Reference: Experiment section.
- Compose project isolation for parallel worktrees (fixed project name and port) - Reason: wave-wide; D1's shared-resource risk. Reference: `infra/compose.yaml` `name: cotraining`.
