<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp1-identity-hosting-r2 | agent: research:wp1-identity-hosting-r2 -->
# Research: wp1-identity-hosting-r2 (round 2: revision 0001 and 0002 as a non-superuser admin, password-holder test, minors)

**Commit:** 53f0672d4dbafed6c1a11c101d39f8a02984e46a
**Branch:** run/wp1-identity-hosting-r2
**Repo:** cotraining (worktree C:/dev/af-wt/wp1-identity-hosting-r2)
**Date:** 2026-12-26

Round 2 of slice `wp1-identity-hosting` (CoTraining W4). Round 1's review (`.rpi-tracking/reviews/2026-12-26/wp1-identity-hosting-review.md`) blocked on F-C1: the hosted migrate job signs in as the PostgreSQL admin, and revision 0001 fails for that login. David decided on 2026-12-26 to widen this slice's ownership to revision 0001 and `services/api/tests/db/test_migration.py`. This research reproduces the wall, finds a second one in revision 0002, proves a fix on a throwaway local database, and routes F-M1 and the minors. Nothing in the repository was edited; the probe ran on a scratch copy of `services/api` outside the repository and a throwaway `postgres:16.16` container on 127.0.0.1 with the repository's placeholder password. The container is removed.

## Scope and Success Criteria

- Scope in: revision 0001 (`services/api/alembic/versions/0001_domain_events.py`) and revision 0002 (`0002_identity.py`) as a non-superuser admin; `services/api/tests/db/test_migration.py` and a new test file under `services/api/tests/db/`; F-M1 (`scripts/deploy-workflow.test.mjs`); minors RT3 to RT9 and the doc items RT10 to RT24 where cheap; `services/api/AGENTS.md` (RT24 and the "hosted admin" sentence); this slice's DECISIONS section.
- Scope out: `services/api/cotraining/`, `apps/`, any cloud call, `az`, `gh`, deploy, remote.
- Assumptions:
  - Azure Flexible Server runs PostgreSQL 16 (`infra/main.bicep:268`, `version: '16'`) and its admin is a `CREATEROLE` non-superuser that owns the `cotraining` database. The ownership of the hosted database is not checked (a cloud read is out of bounds); the reproduction used an admin that owns the database, as the review did.
  - Revision 0001 and 0002 are applied nowhere hosted (David, in the task), so editing them in place is allowed.
- Success criteria for this research:
  - The planner can write the revision edits, the new test and the negative controls without re-investigating the privilege model.
  - The selected approach is backed by a run of the full `alembic upgrade head` and `downgrade base` as a `CREATEROLE` non-superuser.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp1-identity-hosting-r2 --repo <worktree> --term "WITH SET" --term "createrole_self_grant" --term "wp1-identity-hosting-r2"` exited 1 with hits only in review and plan text and in W2 commits. Dispositions: the W2 pickaxe hits (676b455, 693017c, fee94a1, 0242380, wp2-event-store-roles) and `wp2-event-store-roles-review.md` RT29 are related, not the same change: they name the wall as a deferred item ("It must carry RT29's fix"). `wp1-identity-hosting` round 1 (53f0672) is the same slice's earlier round and only reports the wall. The plan hits ("WITH SET" in dom-* plans) are unrelated SQL or prose. `grep -c -i "with set|self_grant|GRANT CREATE ON SCHEMA"` on `0001_domain_events.py` in this worktree and four sibling worktrees returned 0 in each, so no branch carries the fix.
- Task kind: change - STAGE-INPUT taskKind; the F-C1 part fixes a defect in a shipped revision, so the root cause and a sibling pass are recorded as well.
- Premise: CONFIRMED - (1) Revision 0001 runs `ALTER TABLE domain_events OWNER TO ct_owner` at `0001_domain_events.py:175` (`op.execute(f"ALTER TABLE {TABLE} OWNER TO ct_owner")`). (2) On `postgres:16.16` as `ct_admin` (`LOGIN CREATEROLE CREATEDB`, owns database `cotraining`, `createrole_self_grant` empty), unpatched `alembic upgrade head` ended with `must be able to SET ROLE "ct_owner"` on that statement (probe run today). (3) The existing test `test_role_setup_runs_as_a_non_superuser_admin` (`tests/db/test_migration.py:222`) runs only `_ensure_role_sql` and `_set_password_sql`, never the full upgrade. (4) Revision 0001 is applied nowhere hosted: the task says so and DEPLOY.md's migrate is David's first run.
- Root cause: CONFIRMED - two walls in sequence, both reproduced today. Wall 1: a role created by a non-superuser `CREATEROLE` role gives its creator ADMIN only, with no SET and no INHERIT on PostgreSQL 16, and `ALTER ... OWNER TO` needs SET ROLE on the new owner. Wall 2: with wall 1 fixed, `ALTER ... OWNER TO ct_owner` needs `ct_owner` to hold CREATE on the schema; on a patched 0001 (grant, then revoke of CREATE after the ownership changes) the unpatched-for-CREATE revision 0002 failed with `permission denied for schema public` at `ALTER TABLE users OWNER TO ct_owner`.
- Sibling sites: 4 - searched by the defect's shape (`OWNER TO`, `SET ROLE`, `GRANT ... TO` run by a CREATEROLE admin, `DROP ROLE` with schema ACLs) across `services/api/alembic/`, `services/api/tests/db/`, `infra/` and `scripts/`; see the bullets under Sibling sites.

## Research Questions

1. Does revision 0001 fail as a non-superuser admin, where, and why? Answered: yes, two walls (above).
2. Does revision 0002 have the same wall? Answered: yes (wall 2). Fix it there.
3. What is the smallest fix that keeps the superuser path unchanged and leaves the end state's ACL as today? Answered: Selected Approach.
4. Does the downgrade work as the admin after the fix? Answered: yes, and it needs no edit if CREATE is revoked again after the ownership changes.
5. How is the full-upgrade test built on a shared test server, where the `ct_*` roles often already exist, and how does it prove it fails without the fix?
6. How is F-M1 fixed and its negative control built? What of RT3 to RT24 is cheap and safe?

## Selected Approach

**In each of revisions 0001 and 0002, when `current_user` is not a superuser, grant `ct_owner` CREATE on schema `public` just before the `OWNER TO` statements and revoke it right after the last one; in 0001 also grant each of the five roles to `current_user WITH SET TRUE, INHERIT TRUE` right after the role loop. A new `tests/db` test runs the full `upgrade head` and `downgrade base` as a `LOGIN CREATEROLE CREATEDB` non-superuser that owns the database.**

**Rationale:** The probe ran this exact design: on a fresh `postgres:16.16`, patched 0001 and 0002 upgraded as `ct_admin` to `0002`, a rerun at head changed nothing, and `downgrade base` ran and dropped all five roles. A second run as a non-superuser `pa` on a second database, with the five roles already existing (created by the superuser and granted to `pa` with ADMIN only, which is what a creator gets), also upgraded, and `DROP OWNED BY pa; DROP ROLE pa` cleaned up with no membership left behind. The temporary CREATE grant keeps the end-state ACL on `public` as it is today (`{pg_database_owner=UC/..., =U/..., ct_*=U/...}` after the run, no `ct_owner=C`), so `test_app_roles_cannot_create_objects` (`test_grants.py:85-89`) and the ACL comparison in `test_grants.py` are unaffected, and the downgrade's `REVOKE USAGE` (`0001_domain_events.py:225`) still leaves nothing that blocks `DROP ROLE`. The superuser path skips both blocks (an `IF NOT rolsuper` guard), so compose and every existing test run the code they ran before.

**Pattern reference:** `_ensure_role_sql` (`0001_domain_events.py:116-136`) already uses a `DO $$ ... pg_roles ... $$` guard that names only what the admin can change; the new blocks follow the same shape, with literal role names from `ROLES` and `_ident` checks. Frozen history applies: literals in each revision, no import from `cotraining` (`0001:19-22`, `0002:15-17`).

**Implementation impact (preview, not a plan):**

- `services/api/alembic/versions/0001_domain_events.py`: a `_ADMIN_GRANTS` statement (for each role in `ROLES`: `GRANT <role> TO <current_user> WITH SET TRUE, INHERIT TRUE`, built with `format('%I')`, plus `GRANT CREATE ON SCHEMA public TO ct_owner`, both inside `IF NOT (SELECT rolsuper FROM pg_roles WHERE rolname = current_user)`) executed before `ALTER TABLE ... OWNER TO` (line 175); a revoke block after `ALTER FUNCTION ... OWNER TO` (line 178). Update the module docstring (it says "expand only", add the non-superuser rule).
- `services/api/alembic/versions/0002_identity.py`: grant CREATE before the owner loop (`:117-121`), revoke after it. Needs no role grants: 0001 already left `SET, INHERIT` on `ct_owner` for the same admin. A different admin on a later revision would lack SET; record it as a limit (the grant needs ADMIN on the role, which a second admin does not hold either).
- `services/api/tests/db/test_migration_nonsuperuser.py` (new, or appended to `test_migration.py`): the full-upgrade test and the negative control (see Evidence, test design).
- `scripts/deploy-workflow.test.mjs`, `scripts/hosting-secrets.test.mjs`, `.github/workflows/deploy.yml`, `docs/DEPLOY.md`, `services/api/AGENTS.md`, `docs/DECISIONS.md`: see Evidence, F-M1 and the minors.

## Evidence

### Codebase

- `services/api/alembic/versions/0001_domain_events.py:158-175` - the role loop (`_ensure_role_sql`, bound `set_config` password, `_set_password_sql`), then the table, the index and `ALTER TABLE domain_events OWNER TO ct_owner` at :175. The first statement that needs SET on `ct_owner`.
- `0001_domain_events.py:178-190` - `ALTER FUNCTION ... OWNER TO ct_owner` (needs SET and CREATE on the schema), two `CREATE TRIGGER` statements (need TRIGGER on the table; as a member of the owner with INHERIT the admin has it), `REVOKE ALL ... FROM PUBLIC`, `GRANT USAGE ON SCHEMA public TO <role>` (the admin owns the schema through `pg_database_owner`), and the column grants (run as the admin through the inherited owner membership). All of these passed in the probe once the two walls were handled.
- `0001_domain_events.py:204-236` (downgrade) - drops triggers, table and function, revokes `USAGE`, and drops each role when no other database or session depends on it. The probe's `downgrade base` as `ct_admin` dropped all five roles (only `ct_admin` remained), because CREATE was revoked again after the upgrade; a permanent `ct_owner` CREATE grant would leave an ACL entry on `public` that `REVOKE USAGE` does not remove and `DROP ROLE` would refuse.
- `services/api/alembic/versions/0002_identity.py:117-121` - `CREATE TABLE`s run first, then `ALTER TABLE <t> OWNER TO ct_owner` and `REVOKE ALL ... FROM PUBLIC` per table: the second wall. The FK `REFERENCES users (id)` is created by the admin before the owner change, so it needed no extra privilege; the grants after it run as the inherited owner.
- `services/api/alembic/env.py:24-35` - the URL comes from `config.attributes["url"]` or `COTRAINING_DATABASE_URL`; one transaction wraps every revision (the log read "Will assume transactional DDL"), so a failure at 0002 rolls 0001 back too. That is why the first probe, on a patched 0001 and an unpatched 0002, left no version row.
- `services/api/tests/db/test_migration.py:222-239` - the existing non-superuser test: `CREATE ROLE <admin> NOLOGIN CREATEROLE`, then `SET LOCAL ROLE <admin>` through `_as` (`:198-212`) and the two role statements. It cannot see the ownership walls: it never runs the table steps and it uses `SET ROLE`, not a login.
- `services/api/tests/db/support.py:44-58,72-78` - `url_for(database, user)` builds an asyncpg URL (non-superuser password from the `COTRAINING_DB_PASSWORD_*` variables, which does not fit a probe admin); `alembic_config(database)` sets `attributes["url"]`. The new test builds its own `URL.create(...)` for the admin and copies `alembic_config`'s Config handling; it does not need to edit `support.py`.
- `services/api/tests/db/conftest.py:41-49` - `fresh_db` creates `ct_test_<hex>` as the superuser and drops it with `WITH (FORCE)`. The new test makes the probe admin the owner of that database (`ALTER DATABASE ... OWNER TO`), and gives the ownership back before dropping the role.
- `services/api/tests/db/test_grants.py:85-89` - `test_app_roles_cannot_create_objects` covers `ct_api`, `ct_jobs`, `ct_erasure`, `ct_readonly`, not `ct_owner`; the ACL comparison at :92-140 reads `public` tables and columns. The temporary-grant design leaves both as they are.
- `scripts/deploy-workflow.test.mjs:29-43` (`steps()`) recognises only `      - name:` and `      - uses:` as a step start (regex at :32). `:78-81` computes `holders` from steps only. The job-level `env:` block (`.github/workflows/deploy.yml:51-52`) holds only `CT_IMAGE_TAG` today and sits outside every step, so a `PG_ADMIN_PASSWORD` entry there would reach the Migrate step and the test would pass (F-M1 confirmed by reading).
- `.github/workflows/deploy.yml:112-122` - the poll runs under GitHub's default `bash -e`; `status="$(az containerapp job execution show ...)"` aborts the step on one transient CLI error before the summary lines at :123-127 (RT3).
- `scripts/hosting-secrets.ps1:27-31` - `PgServer 'psql-cotraining'`, `PgAdminLogin 'ctadmin'`, `Database 'cotraining'` repeat `infra/main.bicep:260,291`. `main.bicep:29` declares `param pgAdminLogin string = 'ctadmin'`. `hosting-secrets.test.mjs` already loads the bicep text (:20) but asserts none of the three defaults (RT4).
- `scripts/hosting-secrets.test.mjs:22-28` - `valueLeaks` filters lines that match `OUTPUT` and `VALUE_VARS` on the same line; a bare `$rolePw` line, `${rolePw}` and here-string bodies do not match (RT7). The script has none today.

### Test design (for the plan)

- **The full-upgrade test.** (a) As the superuser: `CREATE ROLE probe_admin_<rand> LOGIN CREATEROLE CREATEDB PASSWORD '<placeholder>'` (the repository's `dev-only-not-a-secret`, never another value), `ALTER DATABASE <fresh> OWNER TO probe_admin_<rand>`. (b) For every `ct_*` role that already exists on the server (the `migrated_db` fixture and other modules create them): `GRANT <role> TO probe_admin_<rand> WITH ADMIN TRUE, SET FALSE, INHERIT FALSE`. That equals what `CREATE ROLE` by a `CREATEROLE` creator yields on PG16, so the negative control stays meaningful on a shared server; on an empty server the revision creates the roles itself. (c) Run `command.upgrade(cfg, "head")` in `asyncio.to_thread` with `cfg.attributes["url"]` set to a URL for the probe admin (as in `support.alembic_config`). (d) Assert: version `0002`; `domain_events` and the five identity tables are owned by `ct_owner`; the probe admin is `rolsuper = false`; `ct_owner` has no CREATE on `public` afterwards (`has_schema_privilege('ct_owner','public','CREATE')` false); rerun at head is a no-op. (e) `downgrade base` as the admin: the tables are gone; the roles are gone or are exactly `_roles_used_elsewhere` (reuse `test_migration.py:158-170`). (f) Cleanup in a `finally`: `ALTER DATABASE ... OWNER TO <superuser>`, `DROP OWNED BY <probe admin>` in that database, `DROP ROLE <probe admin>`. The probe ran this order and left no membership behind.
- **The negative control for F-C1.** Preferred, in the suite: the same flow against a copy of the versions directory in `tmp_path` whose 0001 has the fix removed (delete the `_ADMIN_GRANTS` execute line and the CREATE grant by text replace). Assert first that the replace changed the text (a patch that silently no-ops would pass the control for the wrong reason: memory note "verify the verification step"), then that `upgrade` raises `DBAPIError` containing `must be able to SET ROLE`. A second control for wall 2: remove only the CREATE grant and expect `permission denied for schema public`. Needs `script_location` pointed at a copy of `alembic/` (`env.py` plus the versions); `alembic.ini:7` resolves it relative to `/app` or the ini directory, so the copy sets the main option explicitly. Alternative (manual, recorded in the changes log): revert the revision edit in the worktree, run the new test, expect red, restore with `git checkout --`.
- **PG16 syntax.** `WITH SET TRUE, INHERIT TRUE` is a syntax error before PG16. Compose pins `postgres:16.16` (`infra/compose.yaml:58`) and Azure is `'16'` (`main.bicep:268`). The revision's docstring says so; the block runs only for a non-superuser, so a PG15 superuser path is unchanged.

### F-M1 and the minors (disposition proposal)

- **F-M1 (fix):** extract `passwordHolders(textOfWorkflow)` returning the step names that hold `secrets.PG_ADMIN_PASSWORD }}` and a total count of references; assert the count is exactly 2 (What-if and Deploy) and the job-level `env` block holds none. Planted-mutation control: run the same function on the workflow text with a `PG_ADMIN_PASSWORD: ${{ secrets.PG_ADMIN_PASSWORD }}` line added under the job's `env:` and on a version with an extra step, and assert the check reports each. Then run once by hand with the same line planted in the real file and confirm red, then restore.
- **RT5 (fix, same file):** let `steps()` start a step at any `      - <key>:` line; then add a case with a planted step that starts with `id:`.
- **RT6 (fix, same file):** a planted-mutation case per assertion that guards a secret or a gate: the Migrate step with `secrets.` added, the poll unbounded, `-o json` added.
- **RT3 (fix, `deploy.yml:118`):** `status="$(az ... || true)"` (an empty status keeps polling; the final summary line already prints `unknown`). Extend the structural test to expect it.
- **RT4 (fix):** test that the script's three defaults equal the template's `psql-cotraining` (`main.bicep:260`), `pgAdminLogin` default (`:29`) and database name (`:291`). Read-only change to the test, no script edit.
- **RT7 (fix, test only):** widen `valueLeaks` to a line that is only a value variable or `${name}`, and to here-string bodies between `@"` and `"@`; keep the planted-line cases.
- **RT8, RT10, RT17 (doc):** one sentence each in DEPLOY.md: a deploy before the secret script fails on missing vault references; rerun the script after an admin password change; a fresh environment needs a first deploy before the script (RT12 and RT17 are the same fact).
- **RT24 (required):** replace the manual dev sign-in mapping paragraph in `services/api/AGENTS.md:71` with a pointer to DEPLOY.md and the four template parameters (decision 6 of W4); also fix `:50` ("an admin login with `CREATEROLE`") to say the revision grants itself SET and INHERIT on the roles it creates.
- **Leave, with reasons:** RT9 (template env scan of an inline `secrets:` value: optional hardening that adds a `verify.mjs` branch and self-test cases; the template has no inline secret today); RT13 (entropy cost negligible, shuffle changes a script the slice's review accepted); RT14 and RT11, RT15, RT18, RT20, RT21, RT22 (unverified-offline facts and tightenings that David's first run proves or that are decided: W4 decisions 3 and 10); RT16 (a landing instruction: keep the plan and research files out of the cotraining commit); RT19 and RT23 (no defect); All recorded in this slice's DECISIONS section.
- **DECISIONS record:** W4 round 2 section gains: the in-place edit of 0001 and 0002 and why it is allowed (applied nowhere hosted); the two walls and the grant design; the PG16 requirement; the temporary CREATE grant; the limit that a second admin on a later revision lacks SET; the supersession of W2 decision 6's sentence "tests run the role setup as a `CREATEROLE` non-superuser" (the full upgrade now runs as one) without editing W2's text; every minor left, with its reason.

### External

- None used. The PostgreSQL 16 behaviour (creator receives ADMIN only; `WITH SET`, `INHERIT`; `createrole_self_grant`) was measured on `postgres:16.16` today instead of cited from the documentation. `SHOW createrole_self_grant` returned an empty string.

### Conventions Observed

- Frozen history, role names as literals, no import from `cotraining` - `0001_domain_events.py:19-22`, `0002_identity.py:15-17`.
- `DO $$ ... pg_roles ... $$` guards that act only on what the admin may change - `0001_domain_events.py:116-136`.
- Database tests skip when Postgres is down and fail under `COTRAINING_REQUIRE_DB=1` - `tests/db/conftest.py:28-38`; throwaway `ct_test_<hex>` databases - `conftest.py:41-49`.
- A negative control shows the assertion fails for a planted mutation - `scripts/hosting-secrets.test.mjs:48-52`.
- Alembic runs only from sync code or `asyncio.to_thread` - `tests/db/support.py:3-5`.

### Sibling sites

- `services/api/alembic/versions/0001_domain_events.py:175` and `:178` - has the defect: `OWNER TO ct_owner` for the table and the function.
- `services/api/alembic/versions/0002_identity.py:119` - has the defect: `OWNER TO ct_owner` for five tables (wall 2; wall 1 is closed by 0001's grant).
- `services/api/alembic/versions/0001_domain_events.py:204-236` (downgrade) - does not have the defect after the fix; it breaks only if CREATE stays granted (see above).
- `infra/main.bicep:609-645` (migrate job) and `docs/DEPLOY.md` step 4 - not code with the defect, but both rest on the admin login completing the upgrade; they need no change, only the recorded fact.

## Alternatives Evaluated

### Alternative A: a permanent `GRANT CREATE ON SCHEMA public TO ct_owner` (review's wording)

- Summary: grant once in 0001 and leave it.
- Pros: one statement per revision; 0002 needs nothing.
- Cons: `ct_owner` keeps CREATE on `public`, changing the end-state ACL that `test_grants.py` and the downgrade assume; the downgrade then needs `REVOKE CREATE` too, or `DROP ROLE` fails on the schema ACL entry.
- Rejected because: a temporary grant produces the same upgrade with an unchanged end state and an untouched downgrade, and costs two small blocks (probe: all green).

### Alternative B: `SET createrole_self_grant = 'set, inherit'` before the role loop

- Summary: a PG16 setting that gives a `CREATEROLE` creator SET and INHERIT on roles it creates.
- Pros: no explicit `GRANT`.
- Cons: only affects roles created in this session; a role that already exists (a second database on the same server, or a rerun) keeps ADMIN only; the setting is empty by default and unverified on Azure (review F-C1 notes the same gap); wall 2 remains.
- Rejected because: the explicit `GRANT ... WITH SET TRUE, INHERIT TRUE` also covers roles that already exist and is idempotent (probe: second database with pre-existing roles upgraded).

### Alternative C: a dedicated migration role, or Entra authentication, instead of the admin login

- Summary: W4 decision 3's tightening.
- Pros: no job holds the admin password.
- Cons: a new role is still a non-superuser `CREATEROLE` role and hits the same two walls (the review says so); it changes infra and the secret script, beyond this round.
- Rejected because: it is the later tightening David already named; the fix here is required either way.

### Alternative D: stop altering owners (leave tables owned by the admin)

- Summary: avoid `OWNER TO`.
- Pros: no SET, no CREATE.
- Cons: breaks AC-X2 and ADR-05's design (the guard trigger and grants assume `ct_owner` owns the table, `0001_domain_events.py:11-13`) and `test_upgrade_creates_table_trigger_and_roles` (`tests/db/test_migration.py:81-84`, owner is `OWNER`).
- Rejected because: it changes the spec'd ownership model.

## Open Decisions for the User

- None blocking. Two choices taken unattended, on this research's recommendation, David may override:
  1. The CREATE grant is temporary (grant, then revoke after the ownership changes) in both revisions; the alternative is permanent (Alternative A). Recommendation: temporary.
  2. The F-C1 negative control lives in the suite (a stripped copy of 0001), not only as a manual run. Recommendation: in the suite, with the no-op guard; the implementer also runs the manual revert once and records it.
- Unverified until David's first `mode: migrate` (cannot be checked offline; add to DEPLOY.md's "first run proves" list): the hosted admin owns the `cotraining` database (needed to grant `USAGE` and `CREATE` on `public`; the probe's admin did); Azure's `azure_pg_admin` behaves as a plain `CREATEROLE` admin for `GRANT <role> TO <admin> WITH SET TRUE, INHERIT TRUE`.

## Potential Next Research

- The dedicated migration role or Entra login (W4 decision 3) - Reason: it hits the same two walls; the new test is the harness to prove it. Reference: DECISIONS W4 decision 3.
- A second admin running a later revision - Reason: it would lack SET on the roles the first admin created. Reference: Selected Approach, 0002 impact.
- `verify.mjs` scan of inline values in a `secrets:` array (RT9) - Reason: optional hardening left in this round. Reference: review F-m7.
