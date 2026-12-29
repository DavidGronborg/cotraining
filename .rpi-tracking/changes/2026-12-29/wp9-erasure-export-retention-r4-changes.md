<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp9-erasure-export-retention-r4 | agent: implement:wp9-erasure-export-retention-r4 -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp9-erasure-export-retention-r4 | agent: implement:wp9-erasure-export-retention-r4 -->
# Changes: wp9-erasure-export-retention-r4 (integration beside wp9-report-block-admin: 20 conflicts, 0010 on 0009, SqlLegalHold, hold grants, 0009 columns in the erasure map)

**Related plan:** `.rpi-tracking/plans/2026-12-29/wp9-erasure-export-retention-r4-plan.md`
**Research:** `.rpi-tracking/research/2026-12-29/wp9-erasure-export-retention-r4-research.md`
**Union review (read-only):** `C:/dev/af-wt/w10c-union/.rpi-tracking/reviews/2026-12-29/wf-wave-wp9-report-block-admin-r3-union-review.md` (F-C1, F-M1, F-m1, F-m2)
**Implementation date:** 2026-12-29
**Cadence:** run-to-handoff (unattended. STAGE-INPUT autonomy `pause` is the workflow's gate setting; nobody was present, so no per-phase pause was taken)

Run notes (unattended): I worked in worktree `C:/dev/af-wt/wp9-erasure-export-retention-r4` of the external repository `C:/dev/cotraining` (branch `run/wp9-erasure-export-retention-r4`, HEAD 6059f15, rounds 1 to 3 staged). The commands came from the worktree's `CLAUDE.md`. I read the skill texts in the platform: rpi-implement v1.0.4 fc18a1a671ed, rpi-conventions v1.1.13 67c025802547 (the project copy and the preloaded personal copy carry the same header) and fabrik-data v1.0.1 960379dedae6. Each one equals `SKILLS.lock.json`. fabrik-data ran because the round changes a schema: revision 0010 now revises 0009 and grants two column privileges on `legal_holds`. There was no Agent tool, so everything ran in this context. I made no commit, push, stash or reset. The round's files are staged (`git add -- services docs`), as rounds 1 to 3 were. No file under `apps/`, `infra/`, `scripts/spikes/` or `packages/contracts/` changed. I made no deploy, az, gh, eas or remote call, and used synthetic data only. Migrations and DB tests ran only against the compose Postgres on 127.0.0.1:4711 (`cotraining-postgres-1`, already up). No SQLSTATE XX000 on `ct_owner` happened. Installed first: `uv sync --project services/api` (exit 0) and `npm ci` (exit 0).

## Summary

The slice now merges beside main's wp9-report-block-admin. All 20 conflicted files are resolved (both sides kept, main's first; the head assertions take `HEAD_REVISION`; the pact renewal keeps the requested-deletion check and the block check). Revision 0010 revises 0009, so there is one head. `SqlLegalHold` over 0009's `legal_holds` replaces the `NoLegalHoldYet` stub. Composition wires it with the tick's own engine: `ct_erasure` for the erasure step, `ct_jobs` for retention. 0010 grants both logins `SELECT (released_at, subject_id, subject_kind)` on `legal_holds` and nothing on `reports` or `blocks` (F-M1), and the downgrade revokes both grants. Every 0009 user key is in `PERSONAL_DATA_MAP` as a pseudonym, and every 0009 code column is in it as not personal. The completion writes nothing to the trust tables. DECISIONS records round 4 as item 17, with V1 to V5 marked VERIFY (David), and report-block decision 12 points at it. STORE-METADATA (F-m1) and RUNBOOK (F-m2) now say what has landed and what is still open.

Rework round 2 (review `.rpi-tracking/reviews/2026-12-29/wp9-erasure-export-retention-r4-review.md`, Needs Rework: F-M1, F-m1 to F-m4): a new test downgrades 0010 to 0009 alone and proves both hold REVOKEs, with a negative control. The two older downgrade tests are renamed for the two steps they take. A fake contract test runs `TrustLegalHold`'s session-owner branch. A DB test runs retention as `ct_jobs` with `SqlLegalHold` over a real `legal_holds` row. The `user` hold kind moved to `cotraining.app.ports.HOLD_USER`. No schema change in this round: 0010 is byte-for-byte as round 4 left it.

## Changes

### Added

- `services/api/tests/db/test_legal_hold_store.py` — tests `SqlLegalHold` as `ct_erasure` and as `ct_jobs`: a profile hold holds the target and not the reporter, a session hold holds the session's owner, a released hold holds nothing, and no other kind is ever held.

### Added (rework round 2)

- `services/api/tests/app/test_trust_legal_hold.py` — `TrustLegalHold` with a planning store against `test_legal_hold_store.py`'s four cases, plus a non-`report_target` kind and a restored planning snapshot (F-m2).

### Modified (rework round 2)

- `services/api/tests/db/test_erasure_migration.py` — new `test_the_downgrade_to_0009_revokes_the_legal_hold_grants` (F-M1); `test_downgrade_restores_0008_and_upgrades_again` renamed `test_downgrade_through_0010_and_0009_restores_0008_and_upgrades_again` and `test_checked_at_and_the_guard_reads_come_and_go_with_0010` renamed `test_checked_at_and_the_guard_reads_go_on_the_downgrade_through_0009_to_0008`, each with a comment on the two steps; the module docstring names both downgrades (F-m1).
- `services/api/tests/db/test_retention_store.py` — new `test_retention_as_ct_jobs_skips_a_user_held_by_a_legal_holds_row`: a profile report and hold on HELD, the tick with `SqlLegalHold(jobs)`; the counts equal the stub test's; after the release the next beat prunes HELD's due refresh token, invite, outbox row and export file; the trust rows stay and are removed in `finally` so the module downgrade is not refused (F-m3). Import order fixed by `ruff check --fix`.
- `services/api/cotraining/app/ports.py` — `HOLD_USER = "user"` beside the `LegalHold` Protocol (F-m4).
- `services/api/cotraining/app/retention/tick.py` — `USER = HOLD_USER`, imported from ports (F-m4).
- `services/api/cotraining/adapters/legal_hold.py` — imports `HOLD_USER` from `cotraining.app.ports`, not from the retention tick (F-m4).
- `services/api/tests/fakes.py` — `TrustLegalHold.held_subjects` compares with `HOLD_USER` (F-m4).
- `docs/DECISIONS.md` — item 17 gains the bullet "Rework of round 4" and the review's named follow-up (RT16: the session clause relies on `ct_jobs`'s `planned_sessions` read).

### Modified

Conflict resolutions (the 20 marked files):

- `docs/DECISIONS.md` — kept both: main's report-block and wp10 sections first, then this slice's section.
- `services/api/cotraining/adapters/db/grants.py` — one docstring covers the 0009 trust tables, the 0010 roles and the round-4 hold columns. The matrix gives `legal_holds` `ERASURE` and `JOBS` column SELECT on `released_at`, `subject_id` and `subject_kind`.
- `services/api/cotraining/adapters/db/uow.py` — the docstring names both sides; the `trust`, `erasure` and `exports` properties are kept.
- `services/api/cotraining/app/events.py` — the `trust`, `erasure` and `exports` properties are kept.
- `services/api/cotraining/app/pact/commands.py` — the renewal runs both checks over the current members: first the requested deletion (this slice), then the blocked pair (main). Both raise `PARTNER_LEFT`.
- `services/api/cotraining/app/ports.py` — kept both in 2 hunks: the unit's `trust`, `erasure` and `exports`, then the trust records and store, then the erasure, export and retention block.
- `services/api/cotraining/composition.py` — kept both in 2 hunks: the `Container` fields `reports`, `admin`, `erasure` and `exports`, and their wiring.
- `services/api/cotraining/settings.py` — kept both setting blocks.
- `services/api/tests/db/test_checkin_migration.py`, `test_identity_migration.py`, `test_migration.py`, `test_outbox_migration.py`, `test_pact_migration.py`, `test_planning_migration.py`, `test_rescue_migration.py`, `test_stats_migration.py` — took `HEAD_REVISION` at every head assertion (this slice's side).
- `services/api/tests/db/test_migration_admin.py` — `HEAD_REVISION` at both head assertions. Both parametrised cases are kept (`0009-without-schema-create`, `0010-without-schema-create`). One docstring names 0009 (reports, blocks, legal holds) and 0010 (erasure and export).
- `services/api/tests/fakes.py` — kept both in 8 hunks: the `LegalHold` and `LegalHoldRecord` imports, the `trust`, `exports` and `erasure` constructor arguments, saved snapshots, properties, snapshot and restore.
- `services/api/tests/http/conftest.py` — kept `reports`, `admin`, `erasure` and `exports`.
- `services/api/tests/test_settings.py` — kept both key blocks. The count is 100 (88 + 2 trust + 10 erasure), as measured.

The round's other files:

- `services/api/alembic/versions/0010_erasure_export_retention.py` — `Revises: 0009` and `down_revision = "0009"`. The docstring names the 0009 tables and drops "whichever slice lands second". Two GRANTs and two REVOKEs on `legal_holds (released_at, subject_id, subject_kind)` for `ct_erasure` and `ct_jobs`, as literals.
- `services/api/cotraining/adapters/legal_hold.py` — `SqlLegalHold(engine)` replaces `NoLegalHoldYet`. It is read-only and opens one connection per call. `user_held` and `held_subjects("user", ids)` read active `report_target` holds by user id, or by a planned session the user owns. Every other kind returns an empty set without a query.
- `services/api/cotraining/composition.py` — `legal_hold(engine: AsyncEngine)` returns `SqlLegalHold(engine)`. `build_erasure_tick` passes its `ct_erasure` engine and `build_retention_tick` its `ct_jobs` engine.
- `services/api/cotraining/app/erasure/model.py` — 13 `PERSONAL_DATA_MAP` entries for `reports`, `blocks` and `legal_holds`: the user keys are `_P`, the codes `_N`. The comments say why.
- `services/api/tests/test_legal_hold_seam.py` — now a wiring test: composition must return a `SqlLegalHold` while a migration has the hold. The negative control is a `StubLegalHold` beside a migration that has the hold.
- `services/api/tests/db/test_grants.py` — new test: `ct_erasure` and `ct_jobs` read exactly the three hold columns (catalog and matrix) and are refused `placed_by`, `reports` and `blocks`. The existing matrix comparison covers the rest.
- `services/api/tests/db/test_reports_migration.py` — the head assertions use `HEAD_REVISION`, including after a refused 0009 downgrade (a comment says why). The least-privilege test asserts the new grant shape for `JOBS` and `ERASURE`.
- `services/api/tests/db/test_erasure_store.py` — new test: an active report hold defers the completion as `ct_erasure` through `SqlLegalHold`, and the release lets it complete. The report, block and hold rows are unchanged afterwards, and the user is erased.
- `services/api/tests/app/test_erasure_tick.py` — new test: a hold placed in the in-memory trust store defers through `TrustLegalHold`, and the release completes.
- `services/api/tests/app/test_pact_commands.py` — new test: a blocked pair with a requested deletion refuses the renewal once, with no event. The single-check tests already existed on both sides.
- `services/api/tests/fakes.py` — `TrustLegalHold(trust_store, planning_store=None)` applies `SqlLegalHold`'s rule over the in-memory stores.
- `services/api/tests/app/erasure_support.py` — `ErasureWorld.uow` passes the world's `trust_store`, so the pact renewal's block check reads the same trust rows.
- `services/api/tests/http/test_erasure_access.py` — the hidden `/v1/admin/` routes are expected to answer a member token 404 with the shared body, and to depend on `require_admin`, not `current_user`.
- `services/api/AGENTS.md` — the seam sentence now describes `SqlLegalHold`: its logins, the 0010 hold grants, the rule and the fake.
- `docs/DECISIONS.md` — report-block decision 12 gains a sentence on the supersession. Items 5, 8, 13, 14 (the integration bullet) and 16 (the named follow-up) are marked superseded by item 17. Item 17 records round 4, with V1 to V5 and the admin-token note marked VERIFY (David), plus the named follow-ups.
- `docs/STORE-METADATA.md` — the deletion line says `DELETE /v1/me` has landed. The in-app screens and the web link are still open. Reports, blocks and holds are kept as pseudonyms, and an active hold defers the completion. The open-items row reads "API landed; in-app screens and web link open".
- `docs/RUNBOOK.md` — two new open items: the hosted erasure login (Key Vault secret, `infra/main.bicep`, `infra/verify.mjs`) and the weekly `overdue=` check. No `infra/` edit.

### Removed

- `NoLegalHoldYet` (class in `services/api/cotraining/adapters/legal_hold.py`) — replaced by `SqlLegalHold`. `git grep -n NoLegalHoldYet -- services/` prints nothing; DECISIONS keeps it only as superseded history.

## Validation

### Phase 1: Install and resolve the 20 conflicts

- `uv sync --project services/api` — pass; `npm ci` — pass.
- A resolver script (scratchpad, outside the repo) resolved every hunk with the action the plan named; `git grep -n -E '^(<<<<<<<|=======|>>>>>>>)'` — prints nothing.
- `uv run --directory services/api ruff check` — 1 import-order error in `tests/fakes.py` after keep-both (`LegalHoldRecord`, `LegalHold`), fixed by `ruff check --fix`; then pass. `mypy` — pass (no duplicate names).
- Characterisation (`pytest --ignore=tests/db` after the resolution, before Phase 2): as expected, `tests/test_legal_hold_seam.py::test_no_legal_hold_is_wired_only_while_no_migration_has_one` failed. Not foreseen: `tests/http/test_erasure_access.py::test_every_protected_route_refuses_the_requested_user` and `::test_every_protected_route_depends_on_current_user` failed on main's 5 `/v1/admin/` routes (see Additional or Deviating Changes). The full run stopped at the first DB test with `alembic ... Multiple head revisions` (the two heads, as expected). Everything else passed.

### Phase 2: Migration chain and grants

- `uv run --directory services/api alembic heads` — `0010 (head)`, one line.
- `pytest tests/db/test_reports_migration.py tests/db/test_grants.py tests/db/test_erasure_coverage.py tests/test_alembic_revisions.py` — pass.

### Phase 3: The real LegalHold and its wiring

- `pytest tests/test_legal_hold_seam.py tests/test_tick.py tests/test_composition.py tests/app` — pass.

### Phase 4: The 0009 columns in the erasure map

- `pytest tests/db/test_erasure_coverage.py` — pass. The guard named no 0009 column beyond the plan's list.

### Phase 5: Tests

- `pytest tests/db/test_legal_hold_store.py` — pass (8: 4 cases × 2 logins).
- `pytest tests/app/test_erasure_tick.py` — pass (20). `pytest tests/app/test_pact_commands.py` — pass (40). `pytest tests/db/test_erasure_store.py` — pass (7). `pytest tests/http/test_erasure_access.py` — pass (11).
- `tests/db/test_erasure_migration.py`, `tests/test_tick.py` and `tests/app/test_retention_tick.py` needed no change. They pass in the full run.
- Negative controls. Each was one `sed` edit, run, then restored with `git checkout -- <file>` from the index, which holds the round's version; `git diff --stat` was empty after each:
  - N1, the `ct_erasure` GRANT removed from 0010: `test_grants.py::test_grant_matrix_matches_database` and `::test_erasure_and_jobs_read_only_the_hold_check_columns[ct_erasure]` fail, as do all 4 `test_legal_hold_store.py` cases for `ct_erasure`.
  - N2, `GRANT SELECT ON legal_holds TO ct_jobs` (table level): `test_reports_migration.py::test_the_grants_are_least_privilege` fails.
  - N3, `blocks.blocker_id` removed from the map: `test_erasure_coverage.py` fails.
  - N4, `composition.legal_hold` returns a non-`SqlLegalHold`: `test_legal_hold_seam.py::test_composition_wires_the_sql_legal_hold` fails.
  - N5, the session clause dropped from `user_held`: exactly `test_a_session_hold_holds_the_member_who_owns_the_session[ct_erasure]` and `[ct_jobs]` fail. My first attempt left the SQL with unbalanced parentheses, so every case failed on syntax. I redid it with balanced SQL, and only the two session cases failed.
  - N6, main's block check disabled in the renewal: `test_pact_commands.py::test_renew_refuses_a_pair_one_of_whom_blocked_the_other` fails.

### Phase 7: Project-wide validation

- `git grep -n -E '^(<<<<<<<|>>>>>>>)'` — prints nothing (working tree), and `git grep --cached` prints nothing either (index).
- `git grep -n NoLegalHoldYet -- services/` — prints nothing.
- `uv run --directory services/api ruff check`, `ruff format --check`, `mypy` — pass (250 source files).
- `uv run --directory services/api pytest` (full, DB tests on the compose Postgres) — pass, no failure.
- `node scripts/check.mjs` (slice staged) — first run exit 1: 17 of 18 steps passed, pytest included; `mobile test` failed on one jest 5000 ms timeout in `apps/mobile/components/PactBand.test.tsx:46` ("draws %j with its words and its own mark"). This round changes nothing under `apps/` (`git diff --cached 6059f15 -- apps` is empty). Run alone, `npm test -w @cotraining/mobile` passed 1433/1433. Second full run: **exit 0, `check: all 18 steps ok (--fast)`** (pytest 343 s, mobile test 1433 passed). Logged as a load flake. Fix it in its own slice if it happens a second time.

### Conformance rerun: three-direction diff against the stage baseline

The conformance check could not pass the stage baseline (`since`: HEAD 6059f15, 88 dirty entries, 2026-12-29T17:46:48Z) to `wf-snapshot --since -`, so it left changed, new and gone unverified. This rerun computed them itself and changed no code. Method: the 88 `since.dirty` entries in a scratchpad file outside the repo. Current dirty set = `git diff --name-only HEAD` plus untracked files not ignored. Hashes come from `git hash-object <path>`, the same blob form the baseline uses. HEAD is still 6059f15.

- **Gone** (dirty at the baseline, clean or absent now): none.
- **New** (dirty now, not at the baseline), 5: this changes log, `docs/RUNBOOK.md`, `docs/STORE-METADATA.md`, `services/api/tests/db/test_legal_hold_store.py` and `services/api/tests/db/test_reports_migration.py`. Each one is listed under Changes above.
- **Changed** (hash differs from the baseline), 31: `docs/DECISIONS.md`, `services/api/AGENTS.md`, `alembic/versions/0010_erasure_export_retention.py`, `adapters/db/grants.py`, `adapters/db/uow.py`, `adapters/legal_hold.py`, `app/erasure/model.py`, `app/events.py`, `app/pact/commands.py`, `app/ports.py`, `composition.py`, `settings.py`, `tests/app/erasure_support.py`, `tests/app/test_erasure_tick.py`, `tests/app/test_pact_commands.py`, `tests/db/test_checkin_migration.py`, `test_erasure_store.py`, `test_grants.py`, `test_identity_migration.py`, `test_migration.py`, `test_migration_admin.py`, `test_outbox_migration.py`, `test_pact_migration.py`, `test_planning_migration.py`, `test_rescue_migration.py`, `test_stats_migration.py`, `tests/fakes.py`, `tests/http/conftest.py`, `tests/http/test_erasure_access.py`, `tests/test_legal_hold_seam.py` and `tests/test_settings.py` (paths under `services/api/` and `services/api/cotraining/` except the two docs). Each one is listed under Changes above.
- **Unchanged** since the baseline: the other 52 entries. They include the r4 plan and research (`forbid`: untouched), all earlier rounds' tracking files, `packages/contracts/*`, and `tests/db/support.py` (HEAD_REVISION stays 0010).
- So the round's footprint is 35 code and doc paths plus this log, the same as the Release Summary's count. Every path is inside `writes` (`**`), and none is under `forbid` or `hookOwned`. Nothing is unstaged in the working tree. `git grep -n -E '^(<<<<<<<|>>>>>>>)'` and its `--cached` form print nothing.

### Rework round 2

- `uv run --directory services/api pytest -q tests/app/test_trust_legal_hold.py` — pass (6).
- `uv run pytest -q tests/db/test_retention_store.py tests/db/test_erasure_migration.py tests/db/test_legal_hold_store.py` — first run: the new retention test passed but its module teardown errored, because 0009's downgrade refuses while `reports` or `legal_holds` rows exist. I added the cleanup in `finally`; then pass (20).
- `pytest -q tests/app tests/test_legal_hold_seam.py tests/test_tick.py tests/db/test_legal_hold_store.py tests/db/test_retention_store.py tests/db/test_erasure_migration.py tests/db/test_grants.py tests/db/test_reports_migration.py tests/db/test_erasure_coverage.py tests/db/test_erasure_store.py` — pass.
- Negative controls (file copied to the scratchpad, one `sed` edit, run, copied back; `git diff --stat -- services/api/alembic` empty afterwards):
  - N7, `REVOKE ... ON legal_holds FROM ct_jobs` deleted from 0010: exactly `test_erasure_migration.py::test_the_downgrade_to_0009_revokes_the_legal_hold_grants` fails.
  - N8, `TrustLegalHold._held` returns `subjects` without the session owners: exactly the session-hold, released-hold and planning-snapshot cases of `test_trust_legal_hold.py` fail.
  - N9, `SqlLegalHold.held_subjects` returns nothing for every kind: exactly `test_retention_store.py::test_retention_as_ct_jobs_skips_a_user_held_by_a_legal_holds_row` fails.
- `uv run ruff check` — 1 import-order error in `test_retention_store.py`, fixed with `--fix`; then pass. `ruff format --check` — 263 files already formatted. `mypy` — pass (251 source files).
- Line endings: every file this round wrote holds 0 CRLF (counted in Python).
- `git add -- services docs`; `git grep -n -E '^(<<<<<<<|>>>>>>>)'` and its `--cached` form — print nothing.
- `node scripts/check.mjs` (slice staged) — **exit 0, `check: all 18 steps ok (--fast)`**, pytest 2128 passed in 352 s, mobile 1433 passed, 7 min 34 s in total. No SQLSTATE XX000.

### Manual verification (pending human)

- V1 to V5 and the admin-token note, accepted or overturned. How to verify: David reads `docs/DECISIONS.md`, wp9-erasure-export-retention item 17. Status: **pending human verification**
- STORE-METADATA and RUNBOOK read correctly for a store submission. How to verify: read the deletion bullet and the account-deletion row in `docs/STORE-METADATA.md`, and the last two `## Open items` in `docs/RUNBOOK.md`. Status: **pending human verification**

## Rework 2

Work list: `.rpi-tracking/reviews/2026-12-29/wp9-erasure-export-retention-r4-review.md` (RT1 to RT5; RT6 is RT3's duplicate; RT7 to RT22 are NOTEs or dismissed, no work).

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `services/api/tests/db/test_erasure_migration.py` | downgrade to `"0009"`: no column privilege of `ct_erasure` or `ct_jobs` on `legal_holds`, version 0009, and the grants return on upgrade; negative control N7 |
| F-m1 (RT2) | `services/api/tests/db/test_erasure_migration.py` | both downgrade tests renamed and commented for 0010 then 0009; module docstring |
| F-m2 (RT3, RT6) | `services/api/tests/app/test_trust_legal_hold.py` (new) | the fake against the SQL adapter's cases with a planning store; negative control N8 |
| F-m3 (RT4) | `services/api/tests/db/test_retention_store.py` | retention as `ct_jobs` with `SqlLegalHold` over a real hold, then its release; negative control N9 |
| F-m4 (RT5) | `cotraining/app/ports.py`, `cotraining/app/retention/tick.py`, `cotraining/adapters/legal_hold.py`, `tests/fakes.py` | `HOLD_USER` beside the port |
| record | `docs/DECISIONS.md` | item 17, "Rework of round 4", plus RT16 as a named follow-up |

No stray path: every dirty path at this round's start is one of the earlier rounds' and was left as it was.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `uv sync` and `npm ci` exit 0 |
| Step 1.2 | `[x]` | `docs/DECISIONS.md`: both sections, main's first |
| Step 1.3 | `[x]` | uow, events, ports, settings, composition, http/conftest |
| Step 1.4 | `[x]` | grants.py docstring merged |
| Step 1.5 | `[x]` | pact/commands.py: both checks |
| Step 1.6 | `[x]` | fakes.py: 8 hunks, plus a ruff import-order fix |
| Step 1.7 | `[x]` | test_settings.py: count 100, as measured |
| Step 1.8 | `[x]` | nine migration tests: `HEAD_REVISION`; admin docstring and both cases |
| Step 1.9 | `[x]` | no marker in the tree |
| Step 2.1 | `[x]` | 0010 revises 0009; docstring |
| Step 2.2 | `[x]` | two GRANTs, two REVOKEs |
| Step 2.3 | `[x]` | grants.py `legal_holds` ERASURE and JOBS |
| Step 2.4 | `[x]` | test_grants.py: new explicit test; the matrix comparison covers the catalog |
| Step 3.1 | `[x]` | `SqlLegalHold` |
| Step 3.2 | `[x]` | `composition.legal_hold(engine)` |
| Step 3.3 | `[x]` | `TrustLegalHold` takes the stores, not the tables (see Additional or Deviating Changes) |
| Step 3.4 | `[x]` | seam test is a wiring test with a negative control |
| Step 4.1 | `[x]` | 13 map entries |
| Step 4.2 | `[x]` | no extra column; coverage test unchanged |
| Step 5.1 | `[x]` | test_reports_migration head asserts |
| Step 5.2 | `[x]` | least-privilege test, new grant shape (one assertion dropped, see Additional or Deviating Changes) |
| Step 5.3 | `[x]` | test_legal_hold_store.py |
| Step 5.4 | `[x]` | test_erasure_tick.py new test |
| Step 5.5 | `[x]` | test_pact_commands.py: the two single checks already existed; added the "both" case |
| Step 5.6 | `[x]` | test_erasure_store.py new test |
| Step 5.7 | `[x]` | no conditional file needed a change |
| Step 6.1 | `[x]` | DECISIONS item 17; superseded marks |
| Step 6.2 | `[x]` | report-block decision 12 sentence |
| Step 6.3 | `[x]` | STORE-METADATA deletion bullet and row |
| Step 6.4 | `[x]` | RUNBOOK two open items |
| Step 6.5 | `[x]` | services/api/AGENTS.md seam sentence |
| Step 7.1 | `[x]` | marker grep empty; check.mjs result above |
| Step 7.2 | `[x]` | ruff import order (fakes.py), ruff format; nothing else |
| Step 7.3 | `[x]` | nothing beyond minor |
| Step 1.10 (added) | `[x]` | `tests/http/test_erasure_access.py` and `tests/app/erasure_support.py`, see Additional or Deviating Changes |
| Step 2.2 (rework 2, F-M1) | `[x]` | the downgrade-to-0009 check the step's Success names now exists: `test_the_downgrade_to_0009_revokes_the_legal_hold_grants` |
| Rework 2 F-m1 to F-m4 (added) | `[x]` | see `## Rework 2` |

## Additional or Deviating Changes

- `tests/http/test_erasure_access.py`: the hidden admin surface.
  - Reason: the merged tree has main's 5 `/v1/admin/` routes. They depend on `require_admin` and answer a member token 404 with `{"detail": "not found"}` (report-block decision 9), so the erasure slice's enumeration, which expected `current_user`'s 401 on every protected route, failed on them. The test now expects 404 with the shared body for the `HIDDEN_PREFIX` routes, and asks those routes to depend on `require_admin`. The intent is unchanged: the requested user's member token opens no route. The in-suite negative control (a token-only probe route) still reports in both checks. Neither the research nor the plan listed this file. DECISIONS item 17 records it, along with a VERIFY note: `require_admin` does not ask `access_open`, so an admin whose own deletion is requested keeps the admin token for up to 15 minutes.
  - Trace: Phase 1 (the merge), out of the plan's file list.
- `tests/app/erasure_support.py`: `ErasureWorld.uow` passes `trust=self.trust_store`.
  - Reason: without it every unit got a fresh, empty in-memory trust store, so after the merge the renewal's block check in an erasure world read no blocks, and `TrustLegalHold` could not see holds placed in the world. One line.
  - Trace: Steps 1.5 and 5.4.
- `TrustLegalHold` takes `(InMemoryTrustStore, InMemoryPlanningStore | None)`, where the plan said `(TrustTables, PlanningTables)`.
  - Reason: a rolled-back fake unit replaces the store's `tables` object with its snapshot (`restore`), so a reference to the tables goes stale. The first version of the Step 5.4 test failed on exactly that (the hold stayed visible after release). Reading `store.tables` on each call fixes it.
  - Trace: Step 3.3.
- `tests/db/test_reports_migration.py`: no refusal of `SELECT count(*) FROM legal_holds` for `JOBS` and `ERASURE`.
  - Reason: Postgres allows a query that references no column when the role holds SELECT on any column, so after the 0010 grant that refusal would not hold. The test asserts the reads of the three columns, a refused `placed_by`, and refused UPDATE and DELETE on `legal_holds`, as Step 5.2 lists. The plan did not ask for a `count(*)` refusal on `legal_holds`.
  - Trace: Step 5.2.
- Line endings: my Python edits wrote CRLF into 15 LF files in the working tree, because `Path.write_text` translates newlines on Windows. I rewrote them as LF before the final staging. The index held LF throughout (`core.autocrlf=true`).
  - Trace: out-of-band.

## Blockers

None. Every plan step is done; the open VERIFY choices are for David at the gate, not blockers.

## Release Summary

Rework round 2 adds one test file (`tests/app/test_trust_legal_hold.py`) and changes 7 already-staged paths (4 tests and fakes, 3 source modules for the `HOLD_USER` move, plus DECISIONS). No schema, route or contract change. The paragraph below still holds for the round as a whole.

There are 67 staged paths under `services/` and `docs/` against 6059f15, including rounds 1 to 3. This round touched 35 of them, one new (`tests/db/test_legal_hold_store.py`). The schema change is in revision 0010, which has not landed: it now revises 0009 and adds two column-level SELECT grants on `legal_holds` (for `ct_erasure` and `ct_jobs`), with matching REVOKEs in the downgrade. Nothing else in the schema changed. It is expand only, and the downgrade guard (an erased account or an open request refuses it) is unchanged. No backfill. Reconciliation is the catalog comparison in `tests/db/test_grants.py`, which passes. There is no route or contract change, so `packages/contracts` was not regenerated. For an operator: the hosted erasure step stays off until the infra slice wires `COTRAINING_DATABASE_URL_ERASURE` (RUNBOOK open item). Retention reads holds as `ct_jobs` wherever the tick has its database. Landing this on the client repository's `main` is David's step (A10).
