<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp1-identity-hosting-r2 | agent: plan:wp1-identity-hosting-r2 -->
# Implementation Plan: wp1-identity-hosting-r2 (round 2: revisions 0001 and 0002 as a non-superuser admin, F-M1, minors)

**Research:** `.rpi-tracking/research/2026-12-26/wp1-identity-hosting-r2-research.md`
**Date:** 2026-12-26
**Task kind:** change - STAGE-INPUT taskKind; round 2 of slice wp1-identity-hosting, fixing review findings F-C1, F-M1 and minors RT3 to RT24
Recurrence verdict: DOWN - the class "a migration that passes only as the local superuser" goes down because the suite now runs the full `alembic upgrade head` and `downgrade base` as a LOGIN CREATEROLE non-superuser database owner on every `check.mjs` run, with in-suite negative controls that fail when either privilege grant is removed

Repository: the external repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp1-identity-hosting-r2`, branch `run/wp1-identity-hosting-r2`, HEAD `53f0672`. Every path below is relative to the worktree. Commands come from the worktree's `CLAUDE.md` (`## Commands`). The planner ran unattended with no Agent tool; the plan was written in this context.

## Overview

Make revisions 0001 and 0002 complete as the Azure PostgreSQL admin (a CREATEROLE non-superuser on PostgreSQL 16) through two guarded grant blocks, prove it with a full-upgrade test as such an admin plus in-suite negative controls, close F-M1 in `scripts/deploy-workflow.test.mjs`, and fix the cheap minors (RT3 to RT7, RT10, RT17, RT24), recording every one left.

## Objectives

### User Requirements

- "when current_user is not a superuser, the revision grants each role it creates to current_user WITH SET and INHERIT (PG16 syntax; keep it working on the local superuser path) and grants ct_owner CREATE on schema public, before the ownership changes; then the triggers and grants after it must work as that admin." — Source: STAGE-INPUT task (F-C1, David's decision 2026-12-26)
- "Add a test that runs the full `alembic upgrade head` (every revision, including 0002) as a LOGIN CREATEROLE CREATEDB non-superuser that owns the database, against the test postgres, and a negative control showing that test fails without the fix." — Source: STAGE-INPUT task
- "Revision 0001 is applied nowhere hosted ... editing it in place is allowed; record that in DECISIONS." — Source: STAGE-INPUT task
- "Also check revision 0002 (identity) for the same wall and fix it there the same way if it has one." — Source: STAGE-INPUT task; research found wall 2 there (research §Root cause)
- "the major F-M1 (the password-holder test must also cover the job-level env, plus a planted-mutation negative control)" — Source: STAGE-INPUT task; review F-M1 (RT2)
- "the minors RT3 to RT7 where cheap and safe; record each one you leave with its reason." — Source: STAGE-INPUT task
- "services/api/AGENTS.md for the superseded dev sign-in sentence (RT24)" — Source: STAGE-INPUT task, file ownership
- Bounds: no secrets in any file; no cloud call, no `az` or `gh` command, no deploy, no git remote; local docker postgres with synthetic placeholder passwords only; do not edit `services/api/cotraining/` or `apps/`. — Source: STAGE-INPUT task (D6)
- "`node scripts/check.mjs --full` exits 0 with this slice's files staged; negative controls for F-C1 ... and F-M1." — Source: STAGE-INPUT task, Verification

### Derived Objectives

- The CREATE grant on `public` is temporary (granted before the `OWNER TO` statements, revoked after the last one) in both revisions, so the end-state ACL and the downgrade stay as today. — Derived from: research §Selected Approach, Alternative A rejected
- The grant blocks are named module-level constants executed by one line each, so the in-suite negative control can strip each one by exact text and assert the strip changed the file. — Derived from: research §Test design (no-op guard), memory note "verify the verification step"
- The full-upgrade test works on a shared test server where the `ct_*` roles already exist, by giving the probe admin exactly what a PG16 CREATEROLE creator holds (ADMIN, no SET, no INHERIT). — Derived from: research §Test design (b)
- Record the two facts only David's first `mode: migrate` can prove (the hosted admin owns `cotraining`; Azure accepts `GRANT <role> TO <admin> WITH SET TRUE, INHERIT TRUE`) in DEPLOY.md and DECISIONS. — Derived from: research §Open Decisions, "Unverified until"
- Supersede W2 decision 6's sentence that tests run only the role setup as a non-superuser, by a new W4 round-2 decision, without editing W2's text. — Derived from: research §DECISIONS record

## Root Cause and Fix

Root cause (research `Root cause:` CONFIRMED, reproduced on `postgres:16.16`): two walls in sequence when the migration runs as a CREATEROLE non-superuser that owns the database.

1. On PostgreSQL 16 a role created by a non-superuser CREATEROLE role gives its creator ADMIN only, with no SET and no INHERIT (`createrole_self_grant` is empty), and `ALTER TABLE ... OWNER TO ct_owner` needs SET ROLE on `ct_owner`. It fails at `services/api/alembic/versions/0001_domain_events.py:175` with `must be able to SET ROLE "ct_owner"`.
2. With wall 1 fixed, `ALTER ... OWNER TO ct_owner` also needs `ct_owner` to hold CREATE on schema `public`; it fails with `permission denied for schema public` at `0001:175`/`:178` and at `0002_identity.py:119`.

Fix: in 0001, guarded by `NOT rolsuper` of `current_user`, grant each of the five roles to `current_user WITH SET TRUE, INHERIT TRUE` right after the role loop, grant `ct_owner` CREATE on `public` just before `:175`, and revoke it after `:178`. In 0002 the same guarded CREATE grant before the owner loop (`:117-120`) and the revoke after it; 0002 needs no role grant because 0001 left SET and INHERIT on `ct_owner` for the same admin. The superuser path skips every new block, so compose and every existing test run the statements they ran before.

## Context

### Files this plan touches

- `services/api/alembic/versions/0001_domain_events.py` — modify: module docstring, three new constants/helpers, three new `op.execute` lines in `upgrade()`
- `services/api/alembic/versions/0002_identity.py` — modify: module docstring sentence, two new constants, two new `op.execute` lines in `upgrade()`
- `services/api/tests/db/test_migration_admin.py` — add: the full-upgrade test as a non-superuser admin and three parametrized negative controls
- `services/api/tests/db/test_migration.py` — read-only reference (helpers `_roles_used_elsewhere` at :120, `_superuser`, `_rows`, `_error_texts`; the existing non-superuser test at :222 stays)
- `services/api/tests/db/support.py` — read-only reference (`API_DIR`, `ALEMBIC_INI`, `PLACEHOLDER`, `SUPERUSER`, `HOST`, `PORT`, `TestDb`)
- `services/api/tests/db/conftest.py` — read-only reference (`fresh_db`, `migrated_db`)
- `services/api/tests/db/test_grants.py` — read-only reference (end-state ACL must stay as it is, :85-140)
- `services/api/alembic/env.py`, `services/api/alembic.ini` — read-only reference (one transaction for every revision; `script_location`)
- `scripts/deploy-workflow.test.mjs` — modify: F-M1, RT5, RT6
- `.github/workflows/deploy.yml` — modify: RT3, the poll line at :118-119
- `scripts/hosting-secrets.test.mjs` — modify: RT4, RT7
- `scripts/hosting-secrets.ps1`, `infra/main.bicep` — read-only reference (defaults at ps1 :28-31; bicep :29, :260, :291)
- `docs/DEPLOY.md` — modify: RT10, RT17 sentences, the "facts the first run proves" paragraph (:35)
- `services/api/AGENTS.md` — modify: :50 hosted-admin sentence, :71 dev sign-in paragraph (RT24)
- `docs/DECISIONS.md` — modify: append a round-2 block to `## W4 decisions (slice wp1-identity-hosting, 2026-12-26)` (:284-300)

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `infra/AGENTS.md`, `services/api/AGENTS.md` of the worktree — read before editing; the commands and rules there bind.
- Frozen history (`0001_domain_events.py:16-19`, `0002_identity.py:15-17`) — role names and SQL are literals in each revision; no import from `cotraining`, no import between revisions.
- `DO $$ ... pg_roles ... $$` guard shape and `_ident` checks (`0001_domain_events.py:104-125`) — the new blocks follow it; `# noqa: S608` comments only where the pattern already uses them.
- Database tests: skip when Postgres is down, fail under `COTRAINING_REQUIRE_DB=1` (`tests/db/conftest.py`); Alembic only from sync code or `asyncio.to_thread` (`tests/db/support.py:3-5`); the only credential is `support.PLACEHOLDER`.
- Negative controls in tests assert the planted mutation changed the text before asserting the failure (`scripts/hosting-secrets.test.mjs:48-52` pattern, research §Test design).
- Text parsing folds `\r\n` to `\n` first (existing tests do so).
- Ruff, ruff format and mypy strict apply to the new Python file.

### External dependencies

- PostgreSQL 16 — `WITH SET TRUE, INHERIT TRUE` in `GRANT <role> TO <role>` is PG16 syntax; compose pins `postgres:16.16` (`infra/compose.yaml:58`), Azure `version: '16'` (`infra/main.bicep:268`). Behaviour measured in research on `postgres:16.16`, no doc URL.
- Alembic `Config`, `command.upgrade` / `command.downgrade` — already used by `tests/db/support.py`.
- Docker with Compose — the test postgres on 127.0.0.1:4711.

## Adjacent Code

- `services/api/alembic/versions/0001_domain_events.py:178-190` — `ALTER FUNCTION ... OWNER TO ct_owner`, two `CREATE TRIGGER`s, the `REVOKE`s and grants run after the ownership change. They do not change: research's probe showed they pass as the admin once it inherits `ct_owner` (TRIGGER through ownership, grants through owner membership).
- `0001_domain_events.py:204-236` (downgrade) — revokes USAGE and drops roles conditionally. It does not change: with the CREATE grant revoked again in the upgrade, no ACL entry remains that blocks `DROP ROLE` (research probe: `downgrade base` dropped all five roles). A permanent grant would have required a change here.
- `0001_domain_events.py:104-125` (`_ensure_role_sql`) and `:128-144` (`_set_password_sql`) — the role loop the new role-grant block follows; unchanged.
- `0002_identity.py:136-139` (downgrade) — drops the five tables; unchanged (owner `ct_owner`, the admin inherits it).
- `services/api/tests/db/test_migration.py:222-239` (`test_role_setup_runs_as_a_non_superuser_admin`) — tests the role statements only with `SET ROLE`; it stays as the unit-level check, and the new file covers the full upgrade as a login.
- `services/api/tests/db/test_grants.py:85-140` — reads the end-state ACL; unchanged and must still pass, which shows the temporary grant leaves no trace.
- `infra/main.bicep:609-645` (migrate job) and `docs/DEPLOY.md` step 4 — rely on the admin completing the upgrade; no code change, only the recorded facts.
- `.github/workflows/deploy.yml:114` (`execution="$(az containerapp job start ...)"`) — stays aborting on error: without an execution name there is nothing to poll.

## Simplest Version Considered

The smallest change meeting F-C1 is one permanent `GRANT CREATE ON SCHEMA public TO ct_owner` plus the role grants in 0001 and a manual revert as the only negative control. This plan adds (a) the revoke after the ownership changes, in 0001 and 0002, so the end-state ACL, `test_grants.py` and the downgrade stay untouched (research Alternative A); (b) constants executed by single lines, so the negative control can live in the suite and keep failing if anyone removes a grant later; (c) the test on a shared server with pre-existing roles, because the test postgres usually has them. F-M1 needs only the job-level env check; the planted-mutation cases are what the task asks for. The minors are each a few lines in files this slice already owns.

## Implementation Checklist

### [ ] Phase 0: Set up the worktree

<!-- parallelizable: false -->

- [ ] Step 0.1: Install per `CLAUDE.md`: `uv sync --project services/api` and `npm ci` from the worktree root.
  - Why: STAGE-INPUT task ("The worktree is fresh: install what CLAUDE.md says before running checks")
  - Success: both exit 0.
  - Validation: `uv sync --project services/api && npm ci`
- [ ] Step 0.2: Start only the test postgres: `docker compose -f infra/compose.yaml up -d --wait postgres`. If Docker is not running, start it, and record in the changes log that starting Docker Desktop restarts other local compose projects (review RT23).
  - Why: the database tests and the negative controls need it (research §Test design)
  - Success: postgres healthy on 127.0.0.1:4711; `uv run --directory services/api pytest tests/db -q` passes on the unchanged tree (characterisation baseline).
  - Validation: `uv run --directory services/api pytest tests/db -rs`

### [ ] Phase 1: Revisions 0001 and 0002

<!-- parallelizable: false -->

- [ ] Step 1.1: In `services/api/alembic/versions/0001_domain_events.py`, add a function `_grant_roles_to_admin_sql() -> str` after `_set_password_sql` returning one `DO $$ ... $$` block: `IF NOT (SELECT rolsuper FROM pg_roles WHERE rolname = current_user) THEN` and, for each role in `ROLES` (literal names through `_ident`), `EXECUTE format('GRANT %I TO %I WITH SET TRUE, INHERIT TRUE', '<role>', current_user);` `END IF;`. Docstring: why (PG16 creator gets ADMIN only; `OWNER TO` needs SET), and that the block is idempotent and also covers roles that already exist.
  - Why: research §Selected Approach, wall 1; user requirement (WITH SET and INHERIT, superuser path unchanged)
  - Success: the function exists; the SQL names exactly the five `ROLES` and `current_user`; it contains `rolsuper`.
  - Validation: `uv run --directory services/api ruff check` and `mypy`
- [ ] Step 1.2: In the same file add two module-level constants after the new function: `_SCHEMA_CREATE_GRANT` = a `DO $$` block running `GRANT CREATE ON SCHEMA public TO ct_owner` only when `current_user` is not a superuser, and `_SCHEMA_CREATE_REVOKE` = the same guard with `REVOKE CREATE ON SCHEMA public FROM ct_owner`. A comment says the grant is temporary so the end-state ACL and the downgrade stay as before.
  - Why: research §Selected Approach, wall 2, Alternative A rejected
  - Success: both constants exist and are guarded by `rolsuper`.
  - Validation: `uv run --directory services/api ruff check`
- [ ] Step 1.3: In `upgrade()` of 0001 add exactly three lines, each on its own line so a text strip can remove it: `op.execute(_grant_roles_to_admin_sql())` right after `op.execute("SELECT set_config('cotraining.role_pw', '', true)")` (:171); `op.execute(_SCHEMA_CREATE_GRANT)` right before `op.execute(f"ALTER TABLE {TABLE} OWNER TO ct_owner")` (:175); `op.execute(_SCHEMA_CREATE_REVOKE)` right after `op.execute("ALTER FUNCTION domain_events_append_only() OWNER TO ct_owner")` (:178). Nothing else in `upgrade()` or `downgrade()` changes.
  - Why: user requirement ("before the ownership changes"); research §Implementation impact
  - Success: `git diff` of 0001's `upgrade()` shows only these three added lines; the downgrade is untouched.
  - Validation: `git -C C:/dev/af-wt/wp1-identity-hosting-r2 diff -- services/api/alembic/versions/0001_domain_events.py`
- [ ] Step 1.4: Update 0001's module docstring: after the "Expand only" paragraph add one paragraph: run as a non-superuser CREATEROLE admin (the Azure Flexible Server admin), the revision grants itself SET and INHERIT on the five roles and grants `ct_owner` CREATE on `public` only for the ownership changes; this needs PostgreSQL 16 (`WITH SET`); the superuser path skips both; edited in place on 2026-12-26 because the revision was applied nowhere hosted (W4 round 2 decision).
  - Why: research §Implementation impact; user requirement (record the in-place edit)
  - Success: the docstring names PG16, the non-superuser path and the in-place edit.
  - Validation: `(manual verification)` reading the docstring
- [ ] Step 1.5: In `services/api/alembic/versions/0002_identity.py` add the same two constants `_SCHEMA_CREATE_GRANT` and `_SCHEMA_CREATE_REVOKE` as literals (frozen history: no import from 0001), and in `upgrade()` add `op.execute(_SCHEMA_CREATE_GRANT)` on its own line before `for table in TABLES:` (:118) and `op.execute(_SCHEMA_CREATE_REVOKE)` on its own line after that loop, before the `_GRANTS` loop. Add one docstring sentence: the temporary CREATE grant for a non-superuser admin; it relies on 0001 having granted SET and INHERIT on `ct_owner` to the same admin (a different admin on a later revision would lack SET, recorded in DECISIONS).
  - Why: user requirement ("check revision 0002 ... fix it there the same way"); research §Sibling sites (`0002_identity.py:119`)
  - Success: `git diff` of 0002 shows the two constants, the two lines and the docstring sentence only.
  - Validation: `git -C C:/dev/af-wt/wp1-identity-hosting-r2 diff -- services/api/alembic/versions/0002_identity.py`
- [ ] Step 1.6: Run the existing database tests unchanged against the edited revisions (superuser path).
  - Why: brownfield: existing behaviour is an acceptance criterion; research (superuser path unchanged)
  - Success: `tests/db` passes with the same count as the Phase 0 baseline, `test_grants.py` included.
  - Validation: `uv run --directory services/api pytest tests/db -rs`

### [ ] Phase 2: Full-upgrade test as a non-superuser admin and its negative controls

<!-- parallelizable: false -->

- [ ] Step 2.1: Create `services/api/tests/db/test_migration_admin.py` with a module docstring (what it proves: the hosted admin path, F-C1) and helpers: `_admin_name()` (plain letters, like `_probe_role` at `test_migration.py:180`), `_admin_url(database, user)` building `URL.create("postgresql+asyncpg", username=user, password=PLACEHOLDER, host=HOST, port=PORT, database=database)`, `_admin_config(database, user, script_location=None)` copying `support.alembic_config` (`Config(str(ALEMBIC_INI))`, `attributes["url"]`, `attributes["configure_logger"] = False`) and, when given, `cfg.set_main_option("script_location", str(script_location))`. Import `_roles_used_elsewhere`, `_superuser`, `_rows` from `tests.db.test_migration` or copy them; no edit to `support.py` or `test_migration.py`.
  - Why: research §Codebase (`support.py:44-58,72-78` does not fit a probe admin) and §Test design (c)
  - Success: the file imports cleanly; ruff and mypy pass.
  - Validation: `uv run --directory services/api ruff check && uv run --directory services/api mypy`
- [ ] Step 2.2: Add an async context helper (or a setup/teardown pair in a `try/finally`) `_as_database_owner_admin(db)`: as the superuser, `CREATE ROLE <admin> LOGIN CREATEROLE CREATEDB PASSWORD` with the value of `PLACEHOLDER` passed through `format('%L')` or a literal built from the constant (never another value), `ALTER DATABASE <db> OWNER TO <admin>`, and for every `ct_*` role in `ALL_ROLES` that already exists `GRANT <role> TO <admin> WITH ADMIN TRUE, SET FALSE, INHERIT FALSE`. Teardown in `finally`: as the superuser `ALTER DATABASE <db> OWNER TO cotraining` (`SUPERUSER`), `DROP OWNED BY <admin>` connected to `<db>`, `DROP ROLE IF EXISTS <admin>`.
  - Why: research §Test design (a), (b), (f): the probe ran this order and left no membership behind
  - Success: after the test, `SELECT count(*) FROM pg_roles WHERE rolname LIKE 'probe_admin_%'` is 0 and `pg_auth_members` has no row for it.
  - Validation: `uv run --directory services/api pytest tests/db/test_migration_admin.py -rs`
- [ ] Step 2.3: Add `test_full_upgrade_and_downgrade_run_as_a_non_superuser_database_owner(fresh_db)`: inside the helper, run `command.upgrade(_admin_config(db, admin), "head")` via `asyncio.to_thread`; assert as the superuser: `alembic_version` is `0002`; `domain_events` and each of `users`, `auth_identities`, `refresh_tokens`, `magic_links`, `devices` have `tableowner = 'ct_owner'`; the admin has `rolsuper = false`; `has_schema_privilege('ct_owner', 'public', 'CREATE')` is false; both triggers exist. Run `upgrade head` again: version still `0002`, no error. Run `command.downgrade(..., "base")` as the admin: `domain_events` and the identity tables are gone; the remaining `ct_*` roles equal the set `_roles_used_elsewhere` reports, or none.
  - Why: user requirement (full `upgrade head`, every revision, as a LOGIN CREATEROLE CREATEDB non-superuser owning the database); research §Test design (c)-(e)
  - Success: the test passes on the fixed revisions.
  - Validation: `uv run --directory services/api pytest tests/db/test_migration_admin.py -rs`
- [ ] Step 2.4: Add a parametrized negative control `test_upgrade_as_the_admin_fails_without_the_fix(fresh_db, tmp_path, case)`: copy `API_DIR / "alembic"` to `tmp_path / "alembic"` with `shutil.copytree(..., ignore=shutil.ignore_patterns("__pycache__"))`; in the copy remove one exact line; assert the file text changed and the removed line occurred exactly once (no-op guard); run `upgrade head` as the admin with `script_location` pointed at the copy; expect `DBAPIError` whose text contains the expected message; assert afterwards that `alembic_version` and `domain_events` do not exist (one transaction). Cases: (1) 0001 without `op.execute(_grant_roles_to_admin_sql())` expects `must be able to SET ROLE`; (2) 0001 without `op.execute(_SCHEMA_CREATE_GRANT)` expects `permission denied for schema public`; (3) 0002 without `op.execute(_SCHEMA_CREATE_GRANT)` expects `permission denied for schema public`.
  - Why: user requirement (negative control showing the test fails without the fix); research §Test design ("The negative control for F-C1"), Open Decision 2
  - Success: all three cases pass (each stripped copy fails with its message); stripping a line that is absent fails the no-op assertion.
  - Validation: `uv run --directory services/api pytest tests/db/test_migration_admin.py -rs`
- [ ] Step 2.5: Manual negative control, recorded in the changes log: copy the edited 0001 and 0002 to the scratchpad, `git -C <worktree> checkout -- services/api/alembic/versions/0001_domain_events.py services/api/alembic/versions/0002_identity.py` (restores HEAD's unfixed revisions), run `pytest tests/db/test_migration_admin.py -k full_upgrade`, expect it red with `must be able to SET ROLE`; copy the edited files back and confirm by `sha256sum` that they equal the scratch copies, then rerun green.
  - Why: STAGE-INPUT Verification ("the non-superuser full-upgrade test fails without the fix"); memory note "verify the verification step"
  - Success: the changes log shows the red run's failure line, the hash match and the green rerun.
  - Validation: `(manual verification)` recorded output

### [ ] Phase 3: Deploy workflow test (F-M1, RT5, RT6) and the poll (RT3)

<!-- parallelizable: true -->

- [ ] Step 3.1: In `scripts/deploy-workflow.test.mjs`, make the parsers take the workflow text as an argument (`blockAfter(text, re, indent)`, `steps(text)`), keeping the module-level `text` for the real file, so planted copies can be checked.
  - Why: review F-m4/RT6 and F-M1 need the same checks on mutated text; research §F-M1
  - Success: every existing test still passes unchanged in meaning.
  - Validation: `node --test scripts/deploy-workflow.test.mjs`
- [ ] Step 3.2: RT5: in `steps(text)` start a step at any line matching `/^ {6}- ([A-Za-z_-]+):/`; the step's name is the value of its `name:` line (first line or a later `        name:` line), else its `uses:` value, else the first line's text. Add a test that plants a step beginning with `      - id: leak` followed by `        name: Leak` and a `run:` line holding `secrets.PG_ADMIN_PASSWORD }}`, and asserts `steps()` returns it named `Leak`.
  - Why: review F-m3 (RT5), `scripts/deploy-workflow.test.mjs:31`
  - Success: the planted id-first step is found.
  - Validation: `node --test scripts/deploy-workflow.test.mjs`
- [ ] Step 3.3: F-M1: add `export function passwordHolders(text)` returning `{ steps: <names of steps whose text holds secrets.PG_ADMIN_PASSWORD }}>, jobEnv: <the lines of each job-level env: block (the block under /^ {4}env:$/) holding it>, total: <count of secrets.PG_ADMIN_PASSWORD }} in the whole text> }`. Replace the holders assertion with: `steps` deep-equals `['What-if', 'Deploy']`, `jobEnv` is empty, `total` equals 2. Keep the `!= ''` check assertion.
  - Why: review F-M1 (RT2), `scripts/deploy-workflow.test.mjs:80`, `deploy.yml:51-52`
  - Success: the test passes on the real workflow.
  - Validation: `node --test scripts/deploy-workflow.test.mjs`
- [ ] Step 3.4: F-M1 planted-mutation control: a test that inserts `      PG_ADMIN_PASSWORD: ${{ secrets.PG_ADMIN_PASSWORD }}` under the job's `    env:` line in a copy of the text, asserts the copy differs from the original, and asserts `passwordHolders(copy)` reports a non-empty `jobEnv` and `total` 3; a second planted copy adds an extra step holding the secret and asserts `steps` has three names. Both in memory only.
  - Why: user requirement (F-M1 "plus a planted-mutation negative control")
  - Success: both planted cases are reported.
  - Validation: `node --test scripts/deploy-workflow.test.mjs`
- [ ] Step 3.5: RT6: extract the Migrate-step assertions into `export function migrateProblems(text)` returning a list of strings (empty when every rule holds), and keep the existing test as `assert.deepEqual(migrateProblems(text), [])`. Add planted-mutation cases on copies, each asserting the copy changed and that `migrateProblems` reports it: `secrets.` added to the Migrate step; the bounded `for _ in $(seq 1 72); do` replaced by `while true; do`; `-o json` added to the status line; the `|| true` of Step 3.6 removed.
  - Why: review F-m4 (RT6), `scripts/deploy-workflow.test.mjs:71`
  - Success: every planted case reports at least one problem; the real file reports none.
  - Validation: `node --test scripts/deploy-workflow.test.mjs`
- [ ] Step 3.6: RT3: in `.github/workflows/deploy.yml` change the poll's status line (:118-119) so the command substitution ends `--query properties.status -o tsv || true)"`. An empty status keeps polling; the summary already prints `unknown`. Add a rule to `migrateProblems`: the status assignment inside the loop ends with `|| true)"`. Leave the `job start` line (:114) aborting.
  - Why: review F-m1 (RT3); research §F-M1 and the minors
  - Success: the workflow line carries `|| true`; the test passes; no other line of `deploy.yml` changes.
  - Validation: `node --test scripts/deploy-workflow.test.mjs`; `git -C C:/dev/af-wt/wp1-identity-hosting-r2 diff --stat -- .github/workflows/deploy.yml` shows one line changed
- [ ] Step 3.7: F-M1 manual control, recorded in the changes log: add the job-level `PG_ADMIN_PASSWORD` line under `    env:` in the real `deploy.yml`, run the test, expect red; restore with `git -C <worktree> checkout -- .github/workflows/deploy.yml` only if Step 3.6 is not yet applied, otherwise remove the planted line by hand and confirm with `git diff` that only the RT3 line differs from HEAD.
  - Why: research §F-M1 ("run once by hand with the same line planted in the real file"); memory note "verify the verification step"
  - Success: the changes log shows the red run and the clean diff after the restore.
  - Validation: `(manual verification)` recorded output

### [ ] Phase 4: Secret-script test (RT4, RT7)

<!-- parallelizable: true -->

- [ ] Step 4.1: RT4: in `scripts/hosting-secrets.test.mjs` add a test that reads the script's `param(` defaults for `$PgServer`, `$PgAdminLogin` and `$Database` and asserts they equal, from the already loaded `bicep` text, the postgres resource's `name:` (`'psql-cotraining'`, `main.bicep:260`), the `param pgAdminLogin string = '<x>'` default (`:29`) and the database resource's `name:` (`'cotraining'`, `:291`), each parsed by regex, not hard-coded twice. No edit to `hosting-secrets.ps1`.
  - Why: review F-m2 (RT4); research §Codebase (`hosting-secrets.ps1:27-31`)
  - Success: the test passes; changing one default in an in-memory copy makes the comparison fail (one planted case).
  - Validation: `node --test scripts/hosting-secrets.test.mjs`
- [ ] Step 4.2: RT7: widen `valueLeaks` to also report (a) a non-comment line that is only a value variable (`/^\s*\$\{?(value|current|back|rolePw|url|raw|chars|all)\}?\s*$/i`), (b) an output line using the braced form `${name}`, and (c) any line inside a here-string body (between a line ending `@"` and a line starting `"@`) that references a value variable. Add one planted case per form, in memory, asserting each is reported. The real script must still report none (its only here-string, `hosting-secrets.ps1:191-199`, holds no value variable).
  - Why: review F-m5 (RT7), `scripts/hosting-secrets.test.mjs:22`
  - Success: the three planted cases are reported; `valueLeaks(text)` on the real script is empty.
  - Validation: `node --test scripts/hosting-secrets.test.mjs`

### [ ] Phase 5: Docs and decisions

<!-- parallelizable: false -->

- [ ] Step 5.1: `docs/DEPLOY.md`: (a) in "Identity, database and migrations" step 1 add one sentence: after a change of the admin password (`PG_ADMIN_PASSWORD`), run the script again with `-Overwrite database-url-admin`, because that URL copies it (RT10); (b) one sentence before the numbered steps: a fresh environment needs a first deploy (the top "Hand steps") before the script, because the script needs the vault and `pg-admin-password` that deploy creates (RT17, RT12); (c) extend the "Three facts are from knowledge" paragraph (:35) to five facts: the hosted admin owns database `cotraining`, and Azure's admin accepts `GRANT <role> TO <admin> WITH SET TRUE, INHERIT TRUE` (step 4 proves both). RT8 is already covered by "First deploy with vault references" (:65); no change for it.
  - Why: review RT10, RT12, RT17, RT8; research §Open Decisions ("Unverified until")
  - Success: the three additions are present; no other DEPLOY.md text changes.
  - Validation: `git -C C:/dev/af-wt/wp1-identity-hosting-r2 diff -- docs/DEPLOY.md`
- [ ] Step 5.2: `services/api/AGENTS.md`: at :50 change "hosted, an admin login with `CREATEROLE`" to also say that, as a non-superuser, revision 0001 grants that login SET and INHERIT on the roles it creates and both revisions grant `ct_owner` CREATE on `public` only for the ownership changes (PostgreSQL 16; `tests/db/test_migration_admin.py`); at :71 replace the manual mapping description with: enabling it is David's act; he sets the four template parameters `devSignin`, `devSigninEmails`, `devSigninAllowHosted` and `devSigninPassphraseSecretName` in `infra/main.dev.bicepparam` and creates the passphrase with `scripts/hosting-secrets.ps1 -DevPassphrase`, steps in `docs/DEPLOY.md`; keep the "no passphrase in any file" and "no app screen yet" sentences.
  - Why: STAGE-INPUT (RT24); review RT24; research §RT24
  - Success: :71 no longer tells anyone to map a `secretRef` by hand; :50 names the non-superuser grants.
  - Validation: `git -C C:/dev/af-wt/wp1-identity-hosting-r2 diff -- services/api/AGENTS.md`
- [ ] Step 5.3: `docs/DECISIONS.md`: append to `## W4 decisions (slice wp1-identity-hosting, 2026-12-26)` a round-2 paragraph and numbered decisions continuing after 12: (13) revisions 0001 and 0002 edited in place, allowed because neither was applied anywhere hosted (the hosted database has never been migrated), David's decision 2026-12-26 to widen ownership; (14) the two walls and the grant design: role grants WITH SET, INHERIT in 0001, a temporary CREATE grant on `public` in both, guarded by `NOT rolsuper`; PG16 required; (15) the limit: a different admin on a later revision lacks SET on roles the first admin created; (16) supersedes W2 decision 6's sentence that tests run only the role setup as a non-superuser (the full upgrade now runs as one) without editing W2's text; (17) the minors left, each with its reason: RT9 (optional `verify.mjs` hardening; no inline secret exists), RT13 (negligible entropy cost; would change an accepted script), RT11, RT14, RT15, RT18, RT20, RT21, RT22 (facts David's first run proves, or decided: decisions 3 and 10), RT16 (a landing instruction: keep plan and research files out of the cotraining commit), RT19 and RT23 (no defect; RT23 recorded); and any of RT3 to RT7 the implementer could not do, with its reason.
  - Why: user requirement ("record that in DECISIONS", "record each one you leave with its reason"); research §DECISIONS record
  - Success: the section holds decisions 13 to 17; no other section changes.
  - Validation: `git -C C:/dev/af-wt/wp1-identity-hosting-r2 diff -- docs/DECISIONS.md`

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Run the focused suites: `uv run --directory services/api pytest tests/db -rs`, `node --test scripts/deploy-workflow.test.mjs scripts/hosting-secrets.test.mjs`, `uv run --directory services/api ruff check`, `uv run --directory services/api ruff format --check`, `uv run --directory services/api mypy`.
  - Success: all exit 0; `tests/db` count is the baseline plus the new tests, none skipped.
- [ ] Step 6.2: Stage this slice's files only (the Files list's modified and added files; never `.rpi-tracking/` plan or research files, RT16) with `git -C <worktree> add <paths>`, then run `node scripts/check.mjs --full` from the worktree.
  - Commands: `node scripts/check.mjs --full`
  - Success: exit 0 (secret scan, scripts tests, infra verify, ruff, mypy, pytest under `COTRAINING_REQUIRE_DB=1`, contracts, mobile, compose smoke).
- [ ] Step 6.3: Confirm scope: `git -C <worktree> status --short` lists no path under `services/api/cotraining/` or `apps/`, and no file outside the Files list besides `.rpi-tracking/`.
  - Success: the list matches.
- [ ] Step 6.4: Fix minor issues inline (lint, formatting, obvious type errors).
- [ ] Step 6.5: For anything beyond minor (a wall the probe did not show, a failing existing test, a scan hit that is not a placeholder): stop, record it in the changes log, and hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The full upgrade and downgrade run as a LOGIN CREATEROLE CREATEDB non-superuser database owner — Command: `uv run --directory services/api pytest tests/db/test_migration_admin.py -rs` — Traces to: user requirement (F-C1 test)
- Each of the three stripped copies fails with its expected message, and an absent line fails the no-op guard — Command: same — Traces to: user requirement (negative control)
- The superuser path and end-state ACL are unchanged — Command: `uv run --directory services/api pytest tests/db -rs` (`test_grants.py`, `test_migration.py`, `test_identity_migration.py` pass) — Traces to: research §Selected Approach
- The password-holder check covers the job-level env and its planted mutations are reported; the id-first step is parsed; the migrate rules have planted cases; the poll tolerates a CLI error — Command: `node --test scripts/deploy-workflow.test.mjs` — Traces to: F-M1, RT3, RT5, RT6
- Script defaults equal the template's; the widened leak check reports each planted form and nothing in the real script — Command: `node --test scripts/hosting-secrets.test.mjs` — Traces to: RT4, RT7
- The whole repository check passes with the slice staged — Command: `node scripts/check.mjs --full` — Traces to: STAGE-INPUT Verification

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The F-C1 manual revert run is red, the restore is byte-exact, the rerun is green — How to verify: read the changes log for the failure line, the two hash pairs and the green run — Traces to: STAGE-INPUT Verification
- The F-M1 real-file plant is red and the restore leaves only the RT3 line in the diff — How to verify: read the changes log and `git diff -- .github/workflows/deploy.yml` — Traces to: STAGE-INPUT Verification
- The hosted migrate completes as the Azure admin — How to verify: David's first `mode: migrate` (DEPLOY.md step 4); not checkable offline — Traces to: research §Open Decisions ("Unverified until")

## Testing

Characterisation first: Phase 0 records the `tests/db` pass count on the unchanged tree, and Phase 1 Step 1.6 reruns it after the revision edits, before any new test, so the superuser path is shown unchanged. Then the new `tests/db/test_migration_admin.py` exercises the hosted path end to end (every revision, as a login, owning the database, on a server where the roles may already exist). Negative controls: three in-suite stripped copies (one per grant line), each guarded against a silent no-op; one manual revert of both revisions to HEAD; for F-M1 two in-memory plants plus one real-file plant; for RT4, RT5, RT6, RT7 one in-memory plant per rule. Suites: `pytest tests/db`, `node --test scripts/*.test.mjs` (both inside `check.mjs`), ruff, mypy, then `check.mjs --full`.

Why it was not caught: the existing non-superuser test ran only the role statements through SET ROLE, never the full upgrade as a login, so the ownership walls never executed outside the superuser path.

## Falsifiable Verification

- Revisions 0001 and 0002 complete as a CREATEROLE non-superuser that owns the database. Fails when: `test_full_upgrade_and_downgrade_run_as_a_non_superuser_database_owner` raises `DBAPIError` (`must be able to SET ROLE` or `permission denied for schema public`) or the version is not `0002`.
- The fix is what makes that test pass. Fails when: any negative-control case upgrades without error, or the manual revert run is green.
- The temporary CREATE grant leaves no trace. Fails when: `has_schema_privilege('ct_owner','public','CREATE')` is true after the upgrade, or `test_grants.py` fails, or `downgrade base` as the admin raises on `DROP ROLE`.
- The superuser path runs what it ran before. Fails when: any pre-existing test in `tests/db` fails or the count drops.
- A job-level `PG_ADMIN_PASSWORD` is caught. Fails when: the planted job-env case passes `passwordHolders` with an empty `jobEnv`, or the real-file plant leaves `node --test scripts/deploy-workflow.test.mjs` green.
- The poll survives one CLI error. Fails when: `deploy.yml`'s status line lacks `|| true)"` or the RT3 planted case reports nothing.
- No secret enters the repository. Fails when: `check.mjs --full`'s secret scan reports a staged file, or any new file holds a password other than `support.PLACEHOLDER`.

## Bug Class and Guard

N/A - task kind is change (STAGE-INPUT taskKind). The defect inside it (a migration that only the superuser can run) gets a mechanical guard anyway: the full-upgrade test as a non-superuser and its in-suite negative controls run in every `check.mjs`.

## Risks

- Azure's admin differs from a plain PG16 CREATEROLE role (for example it does not own `cotraining`, or the `WITH SET` grant is refused) — Mitigation: recorded as unverified facts in DEPLOY.md and DECISIONS; David's first `mode: migrate` proves it and fails visibly in one transaction, leaving nothing half-applied.
- The probe admin's cleanup leaves a role or membership on the shared test server, breaking later runs — Mitigation: `finally` teardown in the research-proven order; Step 2.2's success check; random names so a leftover never collides.
- The admin test's downgrade drops shared `ct_*` roles another module needs — Mitigation: the downgrade drops a role only when no other database depends on it; `migrated_db` and the other modules create the roles again when absent, and the assertion uses `_roles_used_elsewhere`.
- The stripped-copy control runs with `script_location` in `tmp_path` while `prepend_sys_path` stays `services/api`, so `env.py`'s `cotraining` import still resolves — Mitigation: if it does not, fall back to the manual control only and record the reason under decision 17.
- Exact error texts differ in the asyncpg wrapper — Mitigation: match against `_error_texts`-style joined text (message, detail, context), as `test_migration.py:242` does.
- Starting Docker Desktop restarts unrelated local compose projects (RT23) — Mitigation: use a running Docker when there is one; record it when it had to be started.
- Plan and research text trip the secret scan when staged (RT16) — Mitigation: Step 6.2 stages only the slice's code and docs.

## Open Decisions (resolve before implementing)

- The CREATE grant is temporary (grant, then revoke) rather than permanent — Recommended: temporary (research Open Decision 1, Alternative A rejected). Impact if deferred: none; taken unattended, David may override at the plan gate.
- The F-C1 negative control lives in the suite as stripped copies, plus one manual revert — Recommended: both (research Open Decision 2). Impact if deferred: none; taken unattended.
- New test file `test_migration_admin.py` rather than appending to `test_migration.py` — Recommended: the new file (the task allows it "if cleaner"; it keeps `test_migration.py` untouched). Impact if deferred: none.

## Out of Scope

- Any edit under `services/api/cotraining/` or `apps/` — Reason: STAGE-INPUT file ownership.
- Any cloud call, `az`, `gh`, deploy, git remote, commit or push — Reason: D6 bounds; landing is the main session's and David's.
- A dedicated migration role or Entra login (W4 decision 3) — Reason: the later tightening David named; it hits the same walls and this test is its harness.
- RT9 (`verify.mjs` scan of inline values in a `secrets:` array) — Reason: optional hardening, no inline secret exists; recorded in DECISIONS.
- RT13 (shuffle in the random value) — Reason: negligible entropy cost; changes a script the review accepted.
- RT11, RT14, RT15, RT18, RT20, RT21, RT22 — Reason: facts David's first run proves, or decided tightenings (W4 decisions 3, 10).
- RT16, RT19, RT23 — Reason: a landing instruction and two no-defect notes; recorded only.
- A second admin running a later revision — Reason: recorded as a limit (decision 15); no hosted case exists.
