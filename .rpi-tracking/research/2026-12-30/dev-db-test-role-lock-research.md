<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-dev-db-test-role-lock | agent: research:dev-db-test-role-lock -->
# Research: dev-db-test-role-lock (serialise the DB tests' role-touching steps across checkouts)

**Commit:** afb946814074870bee5b59776e41fc3a8d08a4f5
**Branch:** run/dev-db-test-role-lock
**Repo:** cotraining (worktree C:/dev/af-wt/dev-db-test-role-lock)
**Date:** 2026-12-30

`services/api/tests/db` runs on the shared compose Postgres 16.16 (`cotraining-postgres-1`, port 4711). Each module or test gets its own `ct_test_<hex>` database, but the Alembic revisions create, alter, grant and drop the cluster-wide `ct_*` roles. Two checkouts running the DB suite at once race on `pg_authid` and the role grants (`tuple concurrently updated`, duplicate `pg_authid_rolname_index` key, `deadlock detected`). This research settles where a cross-process lock goes, which call sites it must cover, and how to test it. Wave W12j, developer tooling, test-only. Research wrote no code. Verification ran only `uv sync` in the worktree, a read-only `psql` look at the server and one scratch prototype outside the repository.

## Scope and Success Criteria

- Scope in: `services/api/tests/db/support.py` (the one helper layer), the direct `command.upgrade/downgrade` calls in `tests/db/test_migration_admin.py`, the role-touching statements the tests issue outside Alembic, a new test of the lock, one or two lines in `services/api/AGENTS.md`, a slice section in `docs/DECISIONS.md`.
- Scope out: `services/api/alembic/` (frozen revisions), production code, `apps/`, `scripts/spikes/`, `infra/`, any dependency, any change to what a migration does.
- Assumptions:
  - The compose server is the only shared resource; locks on a different `COTRAINING_TEST_DB_PORT` are on a different server and need no coordination (`support.py:31`).
  - Tests inside one pytest process run serially: `pyproject.toml` has no `pytest-xdist` (its dependency list, lines 8-26 area, names none; `grep` for xdist finds nothing). The race is across processes only.
  - Nobody can be asked, so the open decisions below carry a default the plan may adopt.
- Success criteria for this research:
  - The planner can name every file to write and every call site to route through the lock without re-investigating.
  - The selected approach is backed by cited code and by a measured prototype of the lock mechanism.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug dev-db-test-role-lock --repo C:/dev/af-wt/dev-db-test-role-lock` with terms `role-lock`, `pg_advisory_lock`, `create_database`, `advisory`. Exit 1 with 4 pickaxe hits, all `create_database` introduced in `wp2-event-store-roles` round 1 (commits 676b455, 693017c, fee94a1, 0242380): the original helper, unrelated (related, not the same change). `advisory` hits (wp1-identity-api, wp6-projections-stats-api, wp9-erasure-export-retention and their tracking files) are the production projection locks `pg_advisory_xact_lock` in `cotraining/adapters/db/stats.py:54-55`: unrelated. No branch matches `*role-lock*` except this slice's own; no other worktree holds the slice.
- Task kind: change - STAGE-INPUT `taskKind` is `change`: hardens an existing test helper.
- Premise: CONFIRMED - each claim the task rests on, cited below:
  1. Each module gets its own `ct_test_<hex>` database: `tests/db/support.py:105-108` (`create_database`), used by `conftest.py:59` (`fresh_db`) and `conftest.py:76` (`migrated_db`).
  2. `upgrade()`/`downgrade()` call Alembic directly with no coordination: `support.py:86-91`.
  3. The revisions create, alter and grant cluster-wide roles: revision 0001 creates the five roles (`alembic/versions/0001_domain_events.py`, `_ensure_role_sql`, exercised by `tests/db/test_migration.py:215-300`) and its `downgrade` runs `DROP ROLE` for each role not used elsewhere (`0001_domain_events.py:261-281`); `docs` in `test_migration_admin.py:1-17` lists revisions 0001-0010 that grant `ct_owner` CREATE on `public`.
  4. The roles are `ct_owner`, `ct_api`, `ct_jobs`, `ct_erasure`, `ct_readonly`: `ALL_ROLES` imported at `support.py:23`.
  5. Direct `command.upgrade/downgrade` calls exist in `test_migration_admin.py`: lines 118, 149, 155, 269.
  6. No existing cross-process coordination: `grep pg_advisory` over `alembic/` and `cotraining/` finds only the production `pg_advisory_xact_lock` calls on projections (`adapters/db/stats.py:54-55`), none in `tests/`.
  The symptom itself (8 to 11 failed `check.mjs` runs) is the task's report and was not reproduced: other workflows (`wp7-triggers-nudges-r1`, `wp4b-pair-chat-api-r3`) hold worktrees that run the same suite; at research time `psql` listed no `ct_test_*` database and no session in them, so nothing could be provoked or observed.

## Research Questions

1. Where do role-touching steps run, and which of them go through `support.py`? Answer: Evidence, Codebase.
2. Is `pg_advisory_lock` on a connection to `ADMIN_DB` workable given that Alembic runs `asyncio.run` inside `upgrade()`? Answer: prototype, Evidence, Codebase and Conventions.
3. What does the lock cost per call? Answer: measured 112 ms per acquire plus release, Evidence.
4. Which role-touching statements bypass `upgrade()`/`downgrade()`, and do they need the lock too? Answer: yes, three groups, Evidence.
5. Does the lock leave a read-then-act race in the tests that compare "roles kept" with a downgrade's outcome? Answer: yes, Evidence and Open Decisions.
6. How is "two concurrent calls are serialised" proved, with a negative control, deterministically? Answer: Selected Approach.
7. Does `create_database`/`drop_database` need to tolerate anything? Answer: no evidence it does; Open Decisions.

## Selected Approach

**One server-wide session-level advisory lock in `tests/db/support.py`, taken over a short-lived connection to `ADMIN_DB`, held for the duration of each `upgrade()`/`downgrade()` call and around the test-side role statements; every direct Alembic call routes through the same helper.**

**Rationale:** Advisory locks are per database, so the key is taken in `cotraining` (`ADMIN_DB`, `support.py:32`), which every process shares, never in a `ct_test_` database. A session-level lock is released by the server when its connection dies, so a killed pytest run cannot leave the next run waiting. The prototype shows the shape works with Alembic's own `asyncio.run` in the same thread, serialises three contending sessions strictly (`in0 out0 in1 out1 in2 out2`), and costs 112 ms per call, small against a migration that creates tables, grants and triggers for ten revisions. No revision, production file or dependency changes: `sqlalchemy`, `asyncpg` and `NullPool` are already imported in `support.py:17-20`.

**Pattern reference:** `support.py:94-102` (`_admin`: a `NullPool` AUTOCOMMIT engine on `ADMIN_DB`, disposed in `finally`) is the connection shape to mirror. `cotraining/adapters/db/stats.py:54-55` is the repository's existing advisory-lock idiom (`SELECT pg_advisory_xact_lock(...)` through `text()`).

**Design, in the order the plan should write it:**

1. `support.py` gains `ROLE_LOCK_KEY` (a fixed int64 literal with a comment naming it, for example `7_340_321_001`; any int that is not a `settings` default, and the file is under `tests/`, outside `tools.scan`, which scans `cotraining/`).
2. `role_lock()`, a synchronous `@contextmanager`: creates a private event loop with `asyncio.new_event_loop()`, builds the `_admin`-style AUTOCOMMIT NullPool engine, `loop.run_until_complete(engine.connect())`, `SET lock_timeout = '600s'` then `SELECT pg_advisory_lock(:key)`; on exit `pg_advisory_unlock`, close, dispose, `loop.close()`. The prototype did exactly this, with an `asyncio.run(...)` inside the held section (what Alembic's `env.py:68` does at import of the revision environment), and it worked: the private loop is not running while Alembic's loop runs.
3. `arole_lock()`, the async twin for the test bodies that already run on the event loop (same key, same connection shape, `await`). A synchronous lock cannot be taken in a running loop (`run_until_complete` would refuse), so the async twin is required by the `_superuser(...)` call sites below.
4. `upgrade(database, rev)` and `downgrade(database, rev)` wrap their `command.*` call in `with role_lock():`. A new `upgrade_with(cfg, rev)` and `downgrade_with(cfg, rev)` take a ready `Config` (what `_admin_config` builds) and are the same wrapper; `upgrade`/`downgrade` call them.
5. `test_migration_admin.py`: lines 118, 149, 155 and 269 call `asyncio.to_thread(upgrade_with, cfg, "head")` etc. instead of `command.upgrade/downgrade`; the `command` import (line 34) goes if nothing else uses it.
6. The lock is per step, never per context: `_database_owner_admin` (`test_migration_admin.py:80-105`) wraps the whole upgrade in its `async with`, so holding the lock across it would deadlock against the upgrade's own lock (two sessions, one key). The lock goes around its setup `_superuser(...)` call (lines 90-99) and around each of its teardown calls (lines 103-105) separately.
7. `test_migration.py` role tests (`test_role_setup_runs_as_a_non_superuser_admin`, `..._strips_wider_attributes`, `..._refuses_a_role_it_cannot_narrow`, `..._failed_password_change...`, lines 224-300): wrap their `CREATE ROLE`/`_as`/`_drop_roles` groups in `arole_lock()`. They use random `probe_*` names, so a rolname collision is unlikely, but `CREATE ROLE`/`DROP ROLE` write `pg_authid` and `pg_auth_members` and can deadlock with a locked upgrade, so "serialise every role-touching step" covers them.
8. New `tests/db/test_role_lock.py` (see Test design).
9. Docs: `services/api/AGENTS.md` (one or two lines in the paragraph at line 51 that already describes the DB tests: "a step that creates, alters, grants or drops a `ct_*` role runs under `support.role_lock()`; a new test calls `upgrade`/`downgrade`/`upgrade_with` and never `command.*`"); `docs/DECISIONS.md` gets `## W12j decisions (slice dev-db-test-role-lock, 2026-12-30)` placed before `## David's decisions` (line 1000), the file's slice-section convention (see Conventions).

**Test design (`tests/db/test_role_lock.py`):**

- Marked and skipped like the rest: the file sits in `tests/db/`, so `conftest.py:31-35` adds the `db` marker and the autouse `_require_db` (`conftest.py:48-51`) skips it when Postgres is down, or fails under `COTRAINING_REQUIRE_DB=1`.
- Probe: two threads, started together through a `threading.Barrier`, each enters a context manager, increments a shared counter under a `threading.Lock`, records the maximum, sleeps about 0.3 s, decrements. With `role_lock()` the maximum is 1; with the negative control `contextlib.nullcontext()` in place of the lock the maximum is 2 (deterministic: both pass the barrier and both sleep inside). The control fails the assertion for the lock-free variant, which is what proves the probe can see an overlap.
- Real work: two threads each `create_database()`, `upgrade()` to head, `downgrade()` to base and `drop_database()`, concurrently. With the lock it is green on any run; without it the outcome is probabilistic, so it is a regression test and not the negative control (the deterministic control is the probe).
- Release on failure: a body that raises inside `role_lock()` leaves the lock free (a second acquire in another thread returns within a bound).
- Test data synthetic; no secrets: the only credential is the placeholder `PLACEHOLDER` already in `support.py:28`.

**Implementation impact (preview, not a plan). Every file the plan writes:**

- `services/api/tests/db/support.py` (edit)
- `services/api/tests/db/test_migration_admin.py` (edit: four call sites, the grant-setup and teardown groups, import)
- `services/api/tests/db/test_migration.py` (edit: wrap the probe-role groups; optionally the `kept` helper, Open Decision 2)
- `services/api/tests/db/test_role_lock.py` (new)
- `services/api/AGENTS.md` (edit)
- `docs/DECISIONS.md` (edit: one new section)
- `.rpi-tracking/` research, plan, changes and review artefacts for this slice
- Not written: `conftest.py` (it already imports `upgrade`/`downgrade` from `support`, lines 18-26, so the lock reaches every fixture with no edit), any file under `alembic/`, `cotraining/`, `apps/`, `scripts/spikes/`, `infra/`.

## Evidence

### Codebase

- `services/api/tests/db/support.py:86-91` - `upgrade` and `downgrade` are the only wrappers; both call `command.upgrade/downgrade(alembic_config(database), rev)` with nothing around them.
- `support.py:79-83` - `alembic_config` passes the URL in `cfg.attributes["url"]`; the superuser URL is `url_for(database)` (`support.py:48-61`).
- `support.py:94-112` - `_admin`, `create_database`, `drop_database`: `CREATE DATABASE "ct_test_<uuid4 hex>"` and `DROP DATABASE IF EXISTS ... WITH (FORCE)` on `ADMIN_DB` over an AUTOCOMMIT NullPool engine, each in its own `asyncio.run`.
- `support.py:32` - `ADMIN_DB = "cotraining"`, the database every process shares; `support.py:31` - the port comes from `COTRAINING_TEST_DB_PORT`, default 4711.
- `tests/db/conftest.py:54-82` - `fresh_db` (create, yield, drop) and `migrated_db` (module scope: `upgrade(name)`, yield, `downgrade(name)`, drop). `conftest.py:18-26` imports both helpers from `support`.
- `alembic/env.py:30-40, 68` - the environment runs `asyncio.run(run_async_migrations())` at import, on a `NullPool` engine; so `upgrade()` must be called from a thread with no running loop, which every call already does through `asyncio.to_thread` (about 85 call sites in `tests/db/test_*.py`, found by `grep "asyncio.to_thread(upgrade|downgrade"`).
- `alembic/versions/0001_domain_events.py:250-281` - `downgrade` drops each `ct_*` role only when `pg_shdepend` shows no dependency from another database and `pg_stat_activity` shows no session as that role; `DROP ROLE` is a `pg_authid` write.
- `tests/db/test_migration_admin.py:80-105` - `_database_owner_admin`: `CREATE ROLE <admin> LOGIN CREATEROLE CREATEDB`, `ALTER DATABASE ... OWNER TO`, `GRANT ct_* TO <admin>` for every existing `ct_*` role (writes `pg_auth_members`), and on exit `DROP OWNED BY` and `DROP ROLE IF EXISTS`. It wraps the upgrade (lines 116-118, 266-269).
- `tests/db/test_migration_admin.py:63-77` - `_admin_config` builds its own `Config` (admin user, optional stripped script copy); lines 118, 149, 155, 269 are the only direct `command.upgrade/downgrade` calls in `tests/` (`grep "command\.(upgrade|downgrade)"` over `tests tools cotraining` finds only these and `support.py:87,91`).
- `tests/db/test_migration.py:215-300` - the role tests issue `CREATE ROLE`, `DROP ROLE IF EXISTS` and `SET LOCAL ROLE` through `_superuser`/`_as`/`_drop_roles` directly; names are random `probe_role_<10 letters>` (`test_migration.py:_probe_role`).
- `tests/db/test_migration.py:114-125, test_migration_admin.py:154-170` - `_roles_used_elsewhere(db)` reads which `ct_*` roles other databases or sessions still use, then `downgrade` runs, then the test asserts the surviving roles equal that set. The read and the downgrade are two steps with no lock between them.
- `tests/db/test_migration.py:108-111` (`test_downgrade_drops_the_roles_nothing_else_uses`) states the assumption outright: "on a server no other run uses, nothing depends on the roles".
- `pyproject.toml` (ruff `select = ["E","F","W","I","B","UP","S"]`, tests ignore `S101`; mypy `strict` over `cotraining tools tests`; pytest `asyncio_mode = "auto"`, marker `db`) - the new code must pass strict mypy and the `S` rules; `text()` with a bound parameter needs no `noqa`, an f-string SQL does (the existing `# noqa: S608` convention).
- `tools/scan.py` scans `cotraining/` only (AGENTS.md "The scan", line 94), so a numeric lock key in `tests/` is not a scan hit.
- `cotraining/adapters/db/stats.py:54-55` - the production advisory-lock idiom (`SELECT pg_advisory_xact_lock(hashtext(:key))`); the test lock uses the session-level `pg_advisory_lock` instead because it must span an Alembic call that opens its own connection.

### External

- Prototype run today (verified 2026-12-30), scratch script outside the repository, against `cotraining-postgres-1` (PostgreSQL 16.16, `select version()`), using a scratch key and no role or database writes: ten sequential acquire-and-release cycles of the proposed `role_lock` shape (new loop, AUTOCOMMIT NullPool engine, `pg_advisory_lock`, an inner `asyncio.run(asyncio.sleep(0))` as Alembic does, unlock, dispose) averaged 112 ms each. Three threads, each its own session, each holding 0.5 s, produced `[in0, out0, in1, out1, in2, out2]`: strict serialisation. The cost is a connection set-up (the figure includes a fresh engine and TCP connect from the Windows host into Docker), paid once per `upgrade`/`downgrade`; with about 85 call sites plus fixtures, order of 10 to 15 s added over a suite whose migrations run for far longer each (the suite's own wall time was not measured: running it now would collide with the two other workflows).
- PostgreSQL documentation on advisory locks: not fetched; the prototype's behaviour (per-session, blocking, released with the connection) stands as the evidence for those properties here. The claims "per database" and "released at session end" follow the task text and the prototype only to the extent the prototype showed blocking across sessions; session-end release is standard server behaviour and the plan's test for "released on failure" proves it for the helper.

### Conventions Observed

- Test helpers live in `tests/db/support.py`, imported by `conftest.py:18-26` and by each test module (`from tests.db.support import ...`, for example `test_migration_admin.py:36-45`).
- Alembic runs only from sync code or `asyncio.to_thread` (`support.py:3-5` docstring; every call site).
- Local credential is the placeholder `dev-only-not-a-secret` only (`support.py:3, 28`; CLAUDE.md Rules).
- NullPool and `engine.dispose()` in `finally` for every admin connection (`support.py:64-66, 94-102, 115-121`).
- A test that proves a guard has a negative control: `test_grants.py:3` ("negative control"), `test_migration_admin.py:176` ("Each case removes one grant line ... the upgrade must then fail"), `test_a_strip_of_an_absent_line_is_refused` (`test_migration_admin.py:251`).
- `docs/DECISIONS.md` holds one section per slice, headed `## W<n> decisions (slice <slug>, <date>)`, numbered items, ahead of `## David's decisions` (heading list at DECISIONS.md:501-1000, last slice section `## W11 decisions (slice wp9-retract-and-retention-mobile, 2026-12-29)`, then `## David's decisions` at line 1000).
- Rules about the DB tests live in `services/api/AGENTS.md:51` (paragraph ending "...unless `COTRAINING_REQUIRE_DB=1`..."), where the plan adds the one or two lines.
- Line endings are LF (CLAUDE.md Rules); a script comparing text folds `\r\n` first.

## Alternatives Evaluated

### Alternative A: lock inside `ct_test_<hex>` (per-database lock)

- Summary: take `pg_advisory_lock` over the connection to the module's own database.
- Pros: none over the selected approach.
- Cons: advisory locks are per database; two processes use different `ct_test_` databases, so they never contend.
- Rejected because: the task states it and the code confirms the premise: each module has its own database (`support.py:105-108`), roles are cluster-wide (`0001_domain_events.py:261-281`). The key must live in `ADMIN_DB` (`support.py:32`).

### Alternative B: transaction-level lock (`pg_advisory_xact_lock`) like production

- Summary: reuse the idiom from `adapters/db/stats.py:54-55`.
- Pros: released automatically at commit.
- Cons: Alembic opens its own connection and transaction inside `upgrade()` (`env.py:30-40`); a transaction-scoped lock on a different connection would have to stay open on a connection held by the helper, which is the session-level shape with an extra open transaction.
- Rejected because: the helper's connection is separate from Alembic's in either case, so the xact variant adds an open transaction for nothing, and an AUTOCOMMIT session lock needs none.

### Alternative C: a lock file on the host

- Summary: `fcntl`/`msvcrt` or an atomic-create file in the temp directory, held across the call.
- Pros: no connection per call.
- Cons: protects only processes on one host and one temp directory; if the compose server were reached from two hosts, or the port pointed elsewhere, the file would not follow the server; a crashed process can leave a stale file; Windows and POSIX file-lock APIs differ.
- Rejected because: the shared resource is the server, and the server's own lock releases when a session dies; the task's recommended shape agrees.

### Alternative D: retry the failed migration

- Summary: catch SQLSTATE `XX000`, `23505`, `40P01` in `upgrade`/`downgrade` and rerun.
- Pros: no lock, no per-call cost.
- Cons: a failed role step can leave the other process's half-applied role changes (`DROP ROLE` against a role the other migration is mid-grant on), a retry masks real failures, and the deadlock may be on the other process's statement, not ours.
- Rejected because: it hides the race instead of removing it and weakens the tests' ability to show a genuine migration failure (`test_migration_admin.py:259-273` relies on the upgrade failing with a specific error).

### Alternative E: a dedicated Postgres instance per checkout

- Summary: each worktree gets its own compose project and port.
- Pros: removes sharing.
- Cons: `infra/compose.yaml` and the port table (CLAUDE.md "Ports") are outside this slice's scope (`infra/` is forbidden), and `check.mjs --full` refuses to start when the compose project is already running (`scripts/check.mjs:10-12`).
- Rejected because: out of the slice's bounds and a heavier change than the lock.

## Open Decisions for the User

1. Cover the test-side `CREATE ROLE`/`DROP ROLE`/`GRANT` statements too (Selected Approach items 6 and 7), or only `upgrade`/`downgrade`? Recommended: cover them. Evidence: `_database_owner_admin` writes `pg_auth_members` and runs `DROP OWNED BY`/`DROP ROLE` while another process's downgrade drops `ct_*` roles; a `deadlock detected` needs two lock holders in opposite orders, and only the migrations plus these statements hold role locks. Cost: two async wrappers in `test_migration_admin.py`, four in `test_migration.py`. The task's "serialise every role-touching migration step" is met by the narrower version; the recommended one covers the symptoms it lists with more margin. Default adopted for the plan: cover them.
2. Close the read-then-act window in the two "roles kept" tests (`test_migration.py:114-125`, `test_migration_admin.py:154-170`)? Another process that upgrades or downgrades a database between `_roles_used_elsewhere` and `downgrade` changes which roles survive, so the equality assertion can fail with no lock violation. Options: (a) leave, document as a known residual that the retry protocol covers; (b) add `support.downgrade_reporting_kept(database, rev)` that computes the kept set and runs the downgrade under one lock acquisition (the SQL of `_roles_used_elsewhere` moves into `support`, the two tests call the new helper). Recommended: (b), a small addition, because it removes the only failure left for these two tests that the lock leaves open; the `pg_stat_activity` clause of the kept check can still see a session another process opens outside the lock (store tests log in as `ct_*` roles), so (b) narrows the window and does not eliminate it. Default adopted for the plan: (b), with that limit stated in DECISIONS.
3. Make `create_database`/`drop_database` tolerant (retry on SQLSTATE `55006`/`object_in_use` from `CREATE DATABASE`)? Recommended: no. No evidence in the task's symptoms or the code shows it failing: `uuid4` names cannot collide (`support.py:106`), `DROP ... WITH (FORCE)` is idempotent (`support.py:112`), and neither writes `pg_authid`. Revisit only if a run fails there. Default: leave unchanged.
4. Lock wait bound: `lock_timeout` 600 s on the lock connection, so a stuck holder surfaces as an error and not a silent hang. Recommended: keep 600 s (the longest known contention is one migration run). Default: 600 s.
5. Per-call cost: accept about 0.1 s per migration call (order of 10 to 15 s per full DB suite) in exchange for correctness. Recommended: accept; lowering it would need a persistent connection, which cannot release between calls and so cannot let other processes proceed. Default: accept.

## Potential Next Research

- The `kept` equality test cannot be fully made safe while other checkouts open sessions as `ct_*` roles - Reason: the `pg_stat_activity` clause in revision 0001's downgrade (`0001_domain_events.py:274`) is a live observation of other processes. Reference: `test_migration.py:108-125`.
- Whether `check.mjs` should hold the same server lock for the whole pytest run - Reason: it would make cross-checkout runs strictly sequential and remove every remaining shared-state race, at the cost of long waits. Reference: `scripts/check.mjs:10-12`, this slice's out-of-scope boundary.
- Run the new tests with two real worktrees at once as an acceptance check, once `wp7-triggers-nudges-r1` and `wp4b-pair-chat-api-r3` have finished - Reason: during research they were running the suite, so a clean multi-process proof was unsafe. Reference: STAGE-INPUT task note.
- A scrub of leaked `ct_test_*` databases and `probe_*` roles on the server after killed runs - Reason: a killed run leaves them (`conftest.py` drops only on normal teardown); none found today (`pg_database` held no `ct_test_%` row at research time). Reference: `conftest.py:54-82`.
