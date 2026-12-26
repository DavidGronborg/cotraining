<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp2-pact-api-r2 | agent: implement:wp2-pact-api-r2 -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp2-pact-api-r2 | agent: implement:wp2-pact-api-r2 -->
# Changes: wp2-pact-api round 2 (revision 0003 runs as the hosted admin)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp2-pact-api-r2-plan.md`
**Research:** `.rpi-tracking/research/2026-12-26/wp2-pact-api-r2-research.md`
**Implementation date:** 2026-12-26
**Cadence:** run-to-handoff (unattended, wf-wave; autonomy `pause` applies to the gates, not to phases inside Implement)

Repo: C:/dev/cotraining, worktree C:/dev/af-wt/wp2-pact-api-r2, branch run/wp2-pact-api-r2, base 4fb8694. Repo rules read: `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`; verification command is the repo's own (`node scripts/check.mjs --full`). The work was done in this agent's own context (no Agent tool in a workflow role agent). `fabrik-data` was run because the change alters a migration revision (the schema's ACL path for a non-superuser admin; no table, column or end-state grant changes).

## Summary

Revision 0003 now carries the guarded `GRANT CREATE ON SCHEMA public TO ct_owner` before its ownership loop and the revoke after it, byte for byte the `DO` blocks of 0002, so the full migration runs to head as the hosted (non-superuser `CREATEROLE`) admin. `test_migration_admin.py` pins head 0003, checks the owner and drop of the three pact tables, and carries a permanent fourth control (`0003-without-schema-create`). The W4 decision references are qualified by slice in `docs/DEPLOY.md`, `services/api/AGENTS.md`, the two docstrings and a new reference note in the pact-api DECISIONS section; round 2's decisions are recorded there as 15 to 18. Both round-1 minors are fixed: F-m1 (an activation at or after the Sunday plan lock now starts a week later, which makes pact-api decision 8 true) and F-m2 (a database race test of two invites, with a control that proves it can fail).

## Changes

### Added

- `.rpi-tracking/changes/2026-12-26/wp2-pact-api-r2-changes.md` — this log

### Modified

- `services/api/alembic/versions/0003_pacts.py` — `_SCHEMA_CREATE_GRANT` / `_SCHEMA_CREATE_REVOKE` (copied from 0002), executed around the owner loop in `upgrade()`; docstring paragraph naming the guard and W4 hosting round 2 decisions 13 to 15
- `services/api/tests/db/test_migration_admin.py` — `PACT_TABLES`; head pin `0003` (twice); both table loops include the pact tables; `STRIPPED` gains `0003-without-schema-create`; docstring names three revisions and qualifies the reference; comment "nothing of 0001 to 0003 is left behind"
- `services/api/cotraining/app/pact/commands.py` — F-m1: `sign()` advances `starts_on` a week while `plan_lock_at(starts_on, zone, settings) <= now`; import `plan_lock_at`; comment cites W4 pact-api decisions 8 and 16
- `services/api/tests/app/test_pact_commands.py` — F-m1: `test_activation_after_the_sunday_lock_starts_a_week_later` (before, at and after the 2026-12-27 19:00 UTC lock)
- `services/api/tests/db/test_pact_events.py` — F-m2: `test_two_invites_raced_never_add_a_third_member` with test-local `_SlowMembersStore` / `_SlowMembersUnitOfWork` subclasses; imports `asyncio`, `Sequence`, `SqlPactStore`, `PactMemberRecord`
- `docs/DEPLOY.md` — lines 35 and 49 only: "W4 hosting decisions 10 and 14", "W4 hosting decision 5"
- `docs/DECISIONS.md` — pact-api section: the "References." paragraph after the preamble and the "Round 2 (slice `wp2-pact-api-r2`)" block, decisions 15 to 18; hosting section: no edit needed (see Step 4.3)
- `services/api/AGENTS.md` — line 50 "revisions 0001, 0002 and 0003 grant"; lines 22 and 89 "W4 pact-api decisions ..."

### Removed

- none

## Validation

### Phase 0: Install and baseline

- `uv sync --project services/api` — pass; `npm ci` — pass (npm audit notice only)
- `docker compose -f infra/compose.yaml up -d --wait postgres` — healthy (127.0.0.1:4711; no other CoTraining stack was up)
- Baseline, `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_migration_admin.py tests/app/test_pact_commands.py tests/db/test_pact_events.py` — **1 failed, 42 passed**, as research predicted: `test_full_upgrade_and_downgrade_run_as_a_non_superuser_database_owner` fails with `permission denied for schema public` on `ALTER TABLE pacts OWNER TO ct_owner`

### Phase 1: Revision 0003 runs as the hosted admin

- `grep -c "op.execute(_SCHEMA_CREATE_GRANT)" services/api/alembic/versions/0003_pacts.py` — 1
- `uv run --directory services/api ruff check` / `ruff format --check` — pass (after one E501 reflow in the admin-test docstring)

### Phase 2: The admin test reaches head 0003

- `pytest tests/db/test_migration_admin.py -v` — **6 passed** (full upgrade, strip-refusal guard, four stripped controls including `0003-without-schema-create`)
- Negative control (Step 2.4): staged `0003_pacts.py`, stripped `    op.execute(_SCHEMA_CREATE_GRANT)` from the real file (`grep -c` 1 → 0), `pytest tests/db/test_migration_admin.py -k full_upgrade` — **1 failed** with `asyncpg.exceptions.InsufficientPrivilegeError: permission denied for schema public`. Restored with `git -C C:/dev/af-wt/wp2-pact-api-r2 checkout -- services/api/alembic/versions/0003_pacts.py` (from the index): `grep -c` 1, `git diff` empty; rerun **1 passed**

### Phase 3: Round-1 minors

- F-m1 red first: `pytest tests/app/test_pact_commands.py -k sunday_lock` on round-1 code — **2 failed, 1 passed** (`at-the-lock` and `after-the-lock`: `date(2026, 12, 28) == date(2027, 1, 4)`)
- F-m1 after the fix: `pytest tests/app/test_pact_commands.py` — **29 passed** (the Monday and Wednesday characterisation tests keep 2026-12-28 and 2027-03-15)
- `uv run --directory services/api python -m tools.scan` — `scan: clean`
- F-m2: `pytest tests/db/test_pact_events.py -k raced` — 1 passed; five more consecutive runs all passed
- F-m2 negative control (Step 3.4): removed ` FOR UPDATE` from `_LOCK_PACT` in `services/api/cotraining/adapters/db/pacts.py` (`grep -c "FOR UPDATE"` 1 → 0): **1 failed** (`assert 2 == 1`, two `PactView` results: both accepts succeeded). Restored with `git checkout --`: count 1, `git diff` empty; rerun **1 passed**. The 0.05 s hold was enough; no increase needed
- `uv run --directory services/api mypy` — `Success: no issues found in 137 source files`

### Phase 4: Decision references and docs

- `grep -n "W4 decision" docs/DEPLOY.md services/api/AGENTS.md` — prints nothing
- Step 4.3, hosting section of `docs/DECISIONS.md` (lines 302-325) read line by line: its references are W2 decision 6, W3 decision 8 and self-references (decision 3, decision 10); none points into the pact-api section, so **no edit needed**. Hosting decision 5's "later slices (pact)" is a slice name, not a decision reference, and was left. Hosting decisions 14 ("both revisions") and 16 ("three negative controls") are that round's record; pact-api decision 15 states that 0003 and the fourth control extend them, rather than rewriting another slice's decisions

### Phase 5: Project-wide validation

- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_migration_admin.py tests/db/test_migration.py tests/db/test_grants.py tests/db/test_pact_events.py tests/db/test_pact_store.py tests/app/test_pact_commands.py tests/http/test_pact_membership.py` — **93 passed**
- Round 1's 404 enumerator control (Step 5.2): removed `dependencies=[Depends(require_member)],` from the `POST /{pact_id}/leave` route (`services/api/cotraining/http/pacts.py:277`; count 8 → 7): **2 failed, 9 passed** (`test_route_answers_404_to_a_non_member[POST /v1/pacts/{pact_id}/leave]` and the in-suite `test_enumeration_flags_a_route_without_the_member_check`), as round 1 recorded. Restored with `git checkout --`: count 8, `git diff` empty; rerun **11 passed**
- `node scripts/check.mjs --full` with the slice's files staged — **exit 0**, `check: all 20 steps ok (--full)`: secret scan, scripts test, infra verify self-test and verify, uv sync, ruff, format, mypy, pytest (1418 passed, database tests required), scan, contracts, mobile lint/typecheck/test (295 passed), web lint/typecheck/test/build, compose smoke ok, then down -v

### Manual verification (pending human)

- The 0003 constants are byte-identical to 0002's `DO` blocks — How to verify: diff `0002_identity.py:134-149` with the two constants in `0003_pacts.py` — Status: **pending human verification**
- The DECISIONS reference note and round-2 block read correctly and renumber nothing — How to verify: read the pact-api section of `docs/DECISIONS.md` — Status: **pending human verification**
- The hosted behaviour is still unproven until David's first `mode: migrate` — How to verify: David runs `docs/DEPLOY.md`'s steps; no agent does (D6, W4 hosting decision 10) — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `uv sync`, `npm ci`; compose postgres started |
| Step 0.2 | `[x]` | baseline 1 failed (full-upgrade admin test), 42 passed |
| Step 1.1 | `[x]` | `0003_pacts.py` constants |
| Step 1.2 | `[x]` | `0003_pacts.py` `upgrade()` order: create, grant, owner loop, revoke, grants |
| Step 1.3 | `[x]` | `0003_pacts.py` docstring |
| Step 2.1 | `[x]` | `test_migration_admin.py` head pins and table loops |
| Step 2.2 | `[x]` | `test_migration_admin.py` `STRIPPED` fourth case |
| Step 2.3 | `[x]` | `test_migration_admin.py` docstring and comment |
| Step 2.4 | `[x]` | negative control red then green |
| Step 3.1 | `[x]` | `test_pact_commands.py`, red 2 of 3 on round-1 code |
| Step 3.2 | `[x]` | `commands.py` fix, green |
| Step 3.3 | `[x]` | `test_pact_events.py` race test |
| Step 3.4 | `[x]` | control red without `FOR UPDATE`, green restored |
| Step 4.1 | `[x]` | `docs/DEPLOY.md` lines 35, 49 |
| Step 4.2 | `[x]` | `docs/DECISIONS.md` References paragraph |
| Step 4.3 | `[x]` | none needed (see Phase 4) |
| Step 4.4 | `[x]` | `docs/DECISIONS.md` round-2 decisions 15 to 18 |
| Step 4.5 | `[x]` | `services/api/AGENTS.md` lines 22, 50, 89 |
| Step 5.1 | `[x]` | 93 passed |
| Step 5.2 | `[x]` | 404 enumerator control red then green |
| Step 5.3 | `[x]` | `node scripts/check.mjs --full` |
| Step 5.4 | `[x]` | one E501 reflow in the admin-test docstring |
| Step 5.5 | `[x]` | nothing beyond minor |

## Additional or Deviating Changes

- The admin-test docstring now says "Revision 0001 grants the first, and revisions 0001, 0002 and 0003 grant the second" rather than the plan's "Revisions 0001, 0002 and 0003 grant both", because only 0001 grants wall 1 (the plan's Step 2.3 notes this itself).
  - Reason: accuracy. Trace: Step 2.3.
- The F-m2 test also asserts one new `domain_events` row (one event for the one success).
  - Reason: AC-X2 is what this file proves; costs one line. Trace: Step 3.3.
- Open decisions taken unattended on the plan's recommendations: O1 (edit `services/api/AGENTS.md`, docs only), O2 (F-m1 by code; recorded as W4 pact-api decision 16, David may prefer the text correction), O3 (unqualified references in `infra/main.bicep` and round-1 code comments left, covered by the reference note).
  - Trace: plan §Open Decisions.

## Blockers

None.

## Release Summary

Eight files changed plus this log: one migration revision (`0003_pacts.py`, edited in place under W4 hosting round 2 decision 13's condition: nothing hosted has been migrated), one handler (`commands.py`), three test files and three docs. No table, column, index or end-state grant changes; the temporary schema grant is revoked inside the same revision, and the end-state ACL assert shows it. Behaviour change: a pact activated at or after Sunday 20:00 local now starts the Monday a week later (nothing reads `starts_on` before W6). Nothing was deployed, no cloud call made, no remote touched. For the hosted run, David's existing `mode: migrate` (docs/DEPLOY.md) runs every revision to head; that remains his step.
