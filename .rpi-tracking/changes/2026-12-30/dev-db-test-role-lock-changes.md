<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-dev-db-test-role-lock | agent: implement:dev-db-test-role-lock -->
# Changes: dev-db-test-role-lock (serialise the DB tests' role-touching steps across checkouts)

**Related plan:** `.rpi-tracking/plans/2026-12-30/dev-db-test-role-lock-plan.md`
**Implementation date:** 2026-12-30
**Cadence:** run-to-handoff (unattended; STAGE-INPUT autonomy `pause` applies to the workflow's gates, not to plan phases)

Repo: cotraining, worktree `C:/dev/af-wt/dev-db-test-role-lock`, branch `run/dev-db-test-role-lock`, base `afb9468`. Commands from the worktree's `CLAUDE.md` and `services/api/AGENTS.md`. Skills read from the platform: rpi-implement 1.0.4 (`fc18a1a671ed`) and rpi-conventions 1.1.13 (`67c025802547`), both equal to `SKILLS.lock.json`. fabrik-data was not run: the change alters no schema (its condition `schemaChange` does not hold). The `Agent` tool is not available to this role; all work ran in this context.

## Summary

The DB tests now serialise every role-touching step across processes on the shared compose Postgres. `tests/db/support.py` gains `role_lock()` (sync) and `arole_lock()` (async): one session-level `pg_advisory_lock` on a fixed key, taken over a short-lived connection to the shared admin database `cotraining`, never in a `ct_test_` database. `upgrade`/`downgrade` and the new `upgrade_with`/`downgrade_with` hold it for each Alembic call; the four direct `command.*` calls in `test_migration_admin.py` route through those helpers; the test-side `CREATE/GRANT/DROP ROLE` groups run under `arole_lock()`; and the two "roles kept" assertions read the kept set and downgrade under one acquisition (`downgrade_reporting_kept`). A new `tests/db/test_role_lock.py` proves the serialisation with a negative control. The rule is in `services/api/AGENTS.md` and `docs/DECISIONS.md` (W12j). No production code, alembic revision, migration content or dependency changed. `node scripts/check.mjs` passed all 18 steps with the slice staged on reruns 3 and 5 (exit 0). Run 1 and reruns 1 and 4 failed only on collisions with checkouts that do not take the lock yet, and rerun 2 on a missing `npm ci` in this worktree.

## Changes

### Added

- `services/api/tests/db/test_role_lock.py` â€” the lock's tests: overlap probe with the lock (max 1) and its negative control without it (max 2), two concurrent create-upgrade-downgrade-drop runs on two fresh databases, release when the body raises, `arole_lock()` excludes `role_lock()`. Skipped with the rest of `tests/db` when Postgres is down.

### Modified

- `services/api/tests/db/support.py` â€” `ROLE_LOCK_KEY` (7_340_321_001), `ROLE_LOCK_TIMEOUT` ("600s"), `ROLES_USED_ELSEWHERE_SQL` (moved from `test_migration.py`, same SQL text), `_lock_session`/`_unlock_session`, `role_lock()` (sync, private event loop), `arole_lock()` (async), `upgrade_with`/`downgrade_with`, `roles_used_elsewhere()`, `downgrade_reporting_kept()`; `upgrade`/`downgrade` now route through `upgrade_with`/`downgrade_with` (signatures unchanged); module docstring states the rule.
- `services/api/tests/db/test_migration_admin.py` â€” the three `command.upgrade` calls go through `upgrade_with`, the kept read plus `command.downgrade` through `downgrade_reporting_kept`; `_database_owner_admin` setup (role read, CREATE ROLE, ALTER DATABASE, GRANTs) and teardown (ALTER DATABASE, DROP OWNED, DROP ROLE) each under one `arole_lock()`, the `yield` outside both; `from alembic import command` and the `_roles_used_elsewhere` import removed.
- `services/api/tests/db/test_migration.py` â€” `_roles_used_elsewhere` removed; `test_downgrade_drops_the_roles_nothing_else_uses` uses `downgrade_reporting_kept`; the four probe-role tests run their bodies under `arole_lock()`; imports `arole_lock`, `downgrade_reporting_kept`.
- `services/api/AGENTS.md` â€” one paragraph after the DB-tests paragraph: the role-lock rule, the helpers to call, never `alembic.command` directly, never nest.
- `docs/DECISIONS.md` â€” new section `## W12j decisions (slice dev-db-test-role-lock, 2026-12-30)` before `## David's decisions`, items 1 to 8.

### Removed

- none (the `_roles_used_elsewhere` helper moved into `support.py`, see Modified)

## Validation

### Phase 1: support.py

- `uv run --directory services/api ruff check` â€” pass after one fix (E501 on the `ROLE_LOCK_TIMEOUT` comment, shortened)
- `uv run --directory services/api mypy` â€” pass (`Success: no issues found in 274 source files`)

### Phase 2: routed calls

- `uv run --directory services/api ruff format` on the four files â€” 1 file reformatted (`test_migration.py`, the wrapped lines), then `ruff format --check` â€” pass (287 files already formatted)
- `grep -rnE "command\.(upgrade|downgrade)" services/api/tests` â€” only `support.py` inside `upgrade_with`, `downgrade_with`, `downgrade_reporting_kept`
- `grep -rn "_roles_used_elsewhere" services/api/tests` â€” nothing

### Phase 3: the lock's tests

- `uv run --directory services/api pytest tests/db/test_role_lock.py tests/db/test_migration.py tests/db/test_migration_admin.py -rs -q` â€” pass, 26 passed, 0 skipped, 1 min 3 s, run while no `ct_test_*` database existed on the server (22:05 UTC)
- Step 5.2 hand negative control: `assert _max_overlap(role_lock) == 1` changed to `assert _max_overlap(contextlib.nullcontext) == 1`; `pytest tests/db/test_role_lock.py -k serialises` failed with `AssertionError: assert 2 == 1`; the edit reverted, `cmp` against a scratch copy taken before the edit printed identical, `grep -n "_max_overlap(role_lock) == 1"` prints line 66, and the test passes again.

### Phase 4: documentation

- `grep -n "^## W12j\|^## David" docs/DECISIONS.md` â€” `1000:## W12j decisions ...`, `1015:## David's decisions`
- `grep -n role_lock services/api/AGENTS.md` â€” the new paragraph

### Phase 5: Project-wide validation

Slice staged with `git -C C:/dev/af-wt/dev-db-test-role-lock add -A services docs .rpi-tracking` (staging only, no commit).

- `uv sync --project services/api` — pass
- `uv run --directory services/api ruff check` — pass (`All checks passed!`)
- `uv run --directory services/api ruff format --check` — pass (287 files already formatted)
- `uv run --directory services/api mypy` — pass
- `npm ci` (root) — run before rerun 3; the worktree had none (CLAUDE.md install step, missed at first)
- `node scripts/check.mjs`, collision protocol (wait for no `ct_test_*` database, polled each minute, then rerun; up to 12 reruns). Times UTC, 2026-12-30:
  - Run 1, 22:07-22:14 — **fail**, pytest step: 31 failed, 2131 passed, 59 errors (406.9 s). Errors: `setting the password of role ct_owner failed (SQLSTATE XX000)` (the revision's wrapper over `tuple concurrently updated`), duplicate key in `pg_authid_rolname_index`, `role "ct_owner" cannot be dropped because some objects depend on it`. During the wait afterwards another checkout's `ct_test_` database was seen live (`CREATE INDEX ix_auth_identities_user_id ...`), so the collisions were with a run that takes no lock. No `lock timeout`/`55P03` anywhere, so no nesting.
  - Rerun 1, 22:16-22:23 (waited 1 min; 0 `ct_test_` databases at start) — **fail**, pytest step: 22 failed, 2108 passed, 94 errors (429.1 s), the same three collision kinds (736 `ct_owner` password lines, 25 `pg_authid_rolname_index`, 25 dependent-objects). A checkout without the lock started during the run.
  - Rerun 2, 22:24-22:32 (waited 1 min) — **fail**, contracts step: `openapi-typescript is not installed: run npm ci at the repository root`. Pytest passed: 2219 passed (411.5 s). Not a collision: this worktree had never run `npm ci`. Fixed by running it.
  - Rerun 3, 22:32-22:40 (waited 0 min) — **pass**, `check: all 18 steps ok (--fast)`, exit 0; pytest 2219 passed in 411.9 s, none skipped. Run on the tree with the slice staged; DECISIONS item 8 and this log were written after it (docs and tracking only).
  - Rerun 4, 22:41-22:49 (0 `ct_test_` databases at start), after DECISIONS item 8 and this log were filled and restaged — **fail**, pytest step: 20 failed, 2178 passed, 23 errors (406.1 s): 247 `ct_owner` password lines, 20 `pg_authid_rolname_index`, 5 `deadlock detected`, 5 dependent-objects; no `55P03`. One of them was this slice's own `test_concurrent_migrations_on_two_databases_both_succeed` (one thread got the `ct_owner` XX000): while another checkout migrates without the lock, that regression test can fail too, since the lock only orders holders that take it. `test_role_lock_serialises_two_holders` and the other lock tests passed in the same run.
  - Rerun 5, 22:51-22:59 (waited 2 min for the other checkout's databases to go) — **pass**, `check: all 18 steps ok (--fast)`, exit 0; pytest 2219 passed in 402.2 s. Final tree, everything staged; afterwards only DECISIONS item 8 and this log changed (docs and tracking text).
- Scope check (Step 5.3): `git status --short` lists only `docs/DECISIONS.md`, `services/api/AGENTS.md`, `services/api/tests/db/{support,test_migration,test_migration_admin,test_role_lock}.py` and `.rpi-tracking/` (research, plan, this log). Nothing under `apps/`, `scripts/spikes/`, `infra/`, `services/api/alembic/`, `services/api/cotraining/`; `pyproject.toml`, `uv.lock` and `package-lock.json` unchanged (`npm ci` installs from the lock and writes none).
- Suite wall time: pytest 411-413 s on the green reruns; no main-branch baseline measured at a quiet moment (handed to Review as manual).

### Manual verification (pending human)

- Two checkouts running `pytest tests/db` at the same time both go green â€” How to verify: once `wp7-triggers-nudges-r1` and `wp4b-pair-chat-api-r3` carry this slice (after it lands), run the DB suite in two worktrees at once and compare â€” Status: **pending human verification**
- A single run is not noticeably slower â€” How to verify: compare the `pytest tests/db` wall time from check.mjs (see the runs above) with a run on `main` at a quiet moment (expected about +0.1 s per migration call) â€” Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `support.py`: `ROLE_LOCK_KEY`, `ROLE_LOCK_TIMEOUT` |
| Step 1.2 | `[x]` | `support.py`: `_lock_session`, `_unlock_session` (lock_timeout set through `set_config` with a bound parameter, see Deviations) |
| Step 1.3 | `[x]` | `support.py`: `role_lock()` |
| Step 1.4 | `[x]` | `support.py`: `arole_lock()` |
| Step 1.5 | `[x]` | `support.py`: `upgrade_with`, `downgrade_with`; `upgrade`/`downgrade` routed |
| Step 1.6 | `[x]` | `support.py`: `ROLES_USED_ELSEWHERE_SQL`, `roles_used_elsewhere`, `downgrade_reporting_kept` |
| Step 1.7 | `[x]` | `support.py` module docstring |
| Step 2.1 | `[x]` | `test_migration_admin.py`: three `upgrade_with`, one `downgrade_reporting_kept`, imports |
| Step 2.2 | `[x]` | `test_migration_admin.py`: `_database_owner_admin` setup and teardown under `arole_lock()` |
| Step 2.3 | `[x]` | `test_migration.py`: `_roles_used_elsewhere` removed, kept test via helper |
| Step 2.4 | `[x]` | `test_migration.py`: four probe-role tests under `arole_lock()` |
| Step 3.1 | `[x]` | `test_role_lock.py`: docstring, `_max_overlap` |
| Step 3.2 | `[x]` | `test_role_lock.py`: serialisation test and negative control |
| Step 3.3 | `[x]` | `test_role_lock.py`: concurrent migrations on two databases |
| Step 3.4 | `[x]` | `test_role_lock.py`: release on raise; async twin excludes sync |
| Step 4.1 | `[x]` | `services/api/AGENTS.md` |
| Step 4.2 | `[x]` | `docs/DECISIONS.md` W12j section |
| Step 5.1 | `[x]` | `node scripts/check.mjs` exit 0 on reruns 3 and 5 (of 12 allowed); each run logged in Phase 5 and DECISIONS item 8 | |
| Step 5.2 | `[x]` | hand negative control, see Phase 3 |
| Step 5.3 | `[x]` | scope check, see Phase 5 |
| Step 5.4 | `[x]` | E501 fix and `ruff format` |
| Step 5.5 | `[x]` | nothing beyond minor in the slice's own code; see Blockers for the verification |

## Additional or Deviating Changes

- `lock_timeout` is set with `SELECT set_config('lock_timeout', :value, false)` and a bound `ROLE_LOCK_TIMEOUT` instead of a literal `SET lock_timeout = '600s'`.
  - Reason: keeps the constant the single source and avoids an f-string in SQL; same effect for the session.
  - Trace: Step 1.2
- `_max_overlap` collects exceptions from its threads and asserts none, and the threads wait on the barrier with a timeout.
  - Reason: an exception inside a thread would otherwise be lost and the probe would return a wrong count.
  - Trace: Step 3.1
- `test_arole_lock_excludes_role_lock` starts its thread inside the `arole_lock()` block (the plan says the same) and joins through `asyncio.to_thread`, so the event loop is never blocked.
  - Trace: Step 3.4

## Blockers

None open. The verification failed three times on collisions with checkouts that do not take the lock (`wp7-triggers-nudges-r1`, `wp4b-pair-chat-api-r3` or others; the server shows databases, not which checkout owns them) and once on a missing `npm ci` in this worktree, then failed once more on a collision (rerun 4) after the docs were filled; it passed on reruns 3 and 5.

## Release Summary

Six files: four under `services/api/tests/db/` (one new), `services/api/AGENTS.md`, `docs/DECISIONS.md`; plus this slice's `.rpi-tracking/` artefacts. Test-only: no production code, no alembic revision, no dependency, nothing to deploy. Operator notes: the lock takes effect only for checkouts that carry it, so other worktrees' DB runs keep colliding until they are rebased onto this slice; each migration call pays one extra connection (about 0.1 s); a stuck holder fails after 600 s with SQLSTATE `55P03`; a killed run frees the lock when its connection closes. New DB tests must call `upgrade`/`downgrade`/`upgrade_with`/`downgrade_with`/`downgrade_reporting_kept`, never `alembic.command`, and never wrap those in `arole_lock()`.
