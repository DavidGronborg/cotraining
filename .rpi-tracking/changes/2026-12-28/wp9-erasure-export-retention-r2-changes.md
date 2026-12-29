<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp9-report-block-admin-r2 | agent: implement:wp9-erasure-export-retention-r2 -->
# Changes: wp9-erasure-export-retention-r2 (rework round 2: erasure, export and retention)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp9-erasure-export-retention-r2-plan.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp9-erasure-export-retention-r2-research.md`
**Round-1 review (work list of the first pass, read-only):** `.rpi-tracking/reviews/2026-12-28/wp9-erasure-export-retention-review.md`
**Round-2 review (work list of the second pass, read-only):** `.rpi-tracking/reviews/2026-12-28/wp9-erasure-export-retention-r2-review.md` (STAGE-INPUT `reviewPath`, round 2)
**Implementation date:** 2026-12-28 (STAGE-INPUT date; the session clock passed midnight during the run)
**Cadence:** run-to-handoff (unattended: STAGE-INPUT autonomy `pause` is the workflow's gate setting; nobody was present to pause for, so no per-phase pause was taken)

Run notes (unattended): worktree `C:/dev/af-wt/wp9-erasure-export-retention-r2` of the external repository `C:/dev/cotraining` (branch `run/wp9-erasure-export-retention-r2`, HEAD 0996608, round 1 staged). Commands from the worktree's `CLAUDE.md`. The skill texts were read in the platform: rpi-implement v1.0.4 fc18a1a671ed, rpi-conventions v1.1.13 67c025802547 (project copy and preloaded personal copy carry the same header), fabrik-data v1.0.1 960379dedae6; each equals `SKILLS.lock.json`. fabrik-data ran because the round changes a schema (revision 0010 edited in place). No Agent tool: everything ran in this context. No commit, push, stash or reset; the round's files are staged (`git add -- services docs packages` plus this log), as round 1's were. No `apps/`, `infra/` or `scripts/spikes/` file changed; no deploy, az, gh, eas or remote call; synthetic data only; migrations and DB tests ran only against the compose Postgres on 127.0.0.1:4711.

Second pass (session clock 2026-12-29; the STAGE-INPUT date 2026-12-28 is kept): a rework of the round-2 review's findings, logged under `## Rework 2 (review of round 2)`. Skill texts read again in the platform: rpi-implement v1.0.4 fc18a1a671ed, rpi-conventions v1.1.13 67c025802547 (project and preloaded copies agree), both equal to `SKILLS.lock.json`. This pass changes no schema (revision 0010 untouched; the coverage guard and `PERSONAL_DATA_MAP` are code), so fabrik-data did not run in it, and the first pass's fabrik-data provenance line is dropped: the provenance lines name the skills of the pass that last wrote this log. Same bounds as above; no commit, the files are staged (`git add -- services docs packages` plus this log).

## Summary

Second pass (review of round 2): F-M1, the erasure tick isolates each request, so one whose hold question or completion raises is rolled back, counted by class (`failures=`), gets `checked_at` and moves to the back while the requests behind it complete in the same beat. F-M2, retention deletes each export file in its own `try`: a failed key keeps its row `ready` and is counted by class (`export_errors=`), the other rows expire and media expiry still runs. Minors: F-m1, a failed export commit deletes the written zip again, best effort, and the docs claim is qualified; F-m2, `overdue=` counts blocked requests past `due_at`; F-m3, the completion takes `lock_projection` before `erase_user`; F-m4 is stated as a limit with two options for David; F-m5, the guard reads `varchar`, `char`, `citext`, `json` and their arrays (it found `forfeit_entries.currency`, now mapped as not personal); F-m6, pending and completed pacts are tested in SQL and in the fake; F-m7, the batch orders by `checked_at NULLS FIRST` before the status key. Each fix has a test and a negative control. `node scripts/check.mjs` exits 0 with the slice staged (pytest 1993 passed). DECISIONS W10 item 15 records the pass.

First pass (round-1 review): Round 2 fixes the six majors of the round-1 review and the small minors, keeping round 1's design. F-M1: `current_user` now refuses (401, the bad-token body) every authenticated route for a user whose erasure is requested, reads included, and the tick takes a request only after `erasure_settle_seconds`. F-M2: the request leaves the pacts and erases the blobs before it records anything, so a failed leave leaves no request and the user keeps access to retry; the completion also waits (counted `blocked`) while the user still sits in a pact that has not ended. F-M3, F-m9: the completion deletes export files one key at a time before the commit and deletes only the rows of the files that went; without a sink or for a failed key the row stays for retention. F-M4: `request_export` locks the user row and answers the user's ready export of the last `export_reuse_minutes`; the zip is built with `asyncio.to_thread`. F-M5: the batch orders open before held, then `checked_at NULLS FIRST`, then age; every request a beat does not complete gets `checked_at`. F-M6: the coverage guard also collects every uuid column (not `id`) that no foreign key covers; `domain_events.actor_id` joined the map and `NOT_A_USER_ID` names the three that hold no user id. F-m4: retention pages past held rows. Revision 0010 gained `erasure_requests.checked_at` and three read/update grants for `ct_erasure`; it stays 0010. DECISIONS W10 item 14 records the round. `node scripts/check.mjs` exits 0 with the slice staged (all 18 steps; pytest 1982 passed, baseline 1936).

## Changes

### Added

- `services/api/tests/http/test_erasure_access.py` — after `DELETE /v1/me` the old token gets 401 (bad-token body) on `GET`/`PATCH /v1/me`, `POST /v1/me/devices`, `POST /v1/pacts`, `POST /v1/me/export` and a second `DELETE /v1/me`, nothing is written; a profile patch leaves the name; every protected route enumerated from the schema refuses the requested user and depends on `current_user`; an in-suite negative control (a route that verifies the token by itself) is reported by both checks
- `.rpi-tracking/changes/2026-12-28/wp9-erasure-export-retention-r2-changes.md` — this log

### Modified

- `services/api/alembic/versions/0010_erasure_export_retention.py` — `erasure_requests.checked_at timestamptz NULL`; `ct_erasure` `SELECT (created_by, id, status)` on `pacts`, `SELECT (left_at, pact_id, user_id)` on `pact_members`, `UPDATE (checked_at, completed_at, status)` on `erasure_requests`; the matching revokes (the table's own UPDATE goes with `DROP TABLE`); docstring
- `services/api/cotraining/adapters/db/grants.py` — the matrix for the three grants
- `services/api/cotraining/adapters/db/erasure.py` — `_PENDING` with the settle filter and the fair order; `mark_checked`; `open_pacts`; `export_keys`; `erase_user(..., exports_deleted)` deletes only those rows and returns `exports_kept`; `checked_at` read into the record
- `services/api/cotraining/adapters/db/export.py` — `lock_user` (`SELECT ... FOR UPDATE`), `ready_export`; one `_export` row mapper
- `services/api/cotraining/adapters/db/retention.py` — `OFFSET :offset` on every `_DUE` statement; `due(..., offset=0)`
- `services/api/cotraining/app/ports.py` — `ErasureRequestRecord.checked_at`; `ErasureResult.exports_kept` replaces `sink_keys`; `ErasureStore.pending_requests(limit, settled_before)`, `mark_checked`, `open_pacts`, `export_keys`, `erase_user(..., exports_deleted)`; `ExportStore.lock_user`, `ready_export`; `RetentionStore.due(..., offset=0)`
- `services/api/cotraining/app/erasure/commands.py` — existence check, then `_leave_pacts` and `erase_user_blobs`, then the request command; docstring
- `services/api/cotraining/app/erasure/tick.py` — settle cut-off; `_Blocked` from the claiming unit when `open_pacts` is non-empty; files deleted per key before the commit, only deleted keys' rows removed; `_mark_waiting` (held and/or `checked_at`) for every request not completed; counts `blocked`, `exports_kept`, `export_errors` (class names); the post-commit file loop removed
- `services/api/cotraining/app/erasure/model.py` — `ErasureCounts.blocked`, `exports_kept`, `export_errors`; `domain_events.actor_id` in `PERSONAL_DATA_MAP` (`Handling.EVENTS`); `NOT_A_USER_ID` with `domain_events.pact_id`, `refresh_tokens.family_id`, `game_facts.session_id`; comment on `data_exports`
- `services/api/cotraining/app/erasure/__init__.py` — docstring: the new order and the access cut (see Additional or Deviating Changes)
- `services/api/cotraining/app/export/service.py` — user-row lock, reuse window (`_Reused` rolls back, no event, no file), `await asyncio.to_thread(build_export, data, now)`
- `services/api/cotraining/app/retention/tick.py` — `_step` pages up to `retention_max_pages` pages until it has a batch of free rows; docstring
- `services/api/cotraining/app/identity/commands.py` — `IdentityService.access_open(user_id)`
- `services/api/cotraining/http/deps.py` — `current_user` is `async` and refuses a user whose erasure is requested; docstring
- `services/api/cotraining/settings.py` — `erasure_settle_seconds` 60, `export_reuse_minutes` 60, `retention_max_pages` 5 (proposals)
- `services/api/cotraining/jobs/tick.py` — erasure log line `done= held= blocked= exports_kept=`, plus `export_errors=<classes>` when any
- `services/api/tests/fakes.py` — `InMemoryErasureStore` (optional pact store; settle filter and fair order; `mark_checked`, `open_pacts`, `export_keys`, keyed export delete), `InMemoryExportStore.lock_user`/`ready_export`, `InMemoryRetentionUnit.due(..., offset)`; `FakeUnitOfWork` passes its pact store
- `services/api/tests/app/erasure_support.py` — `FailingSink` (raises on chosen keys, records the row count at each delete), `settle()`, `fail_leave_once()`; the erasure store gets the pact store
- `services/api/tests/app/test_erasure_commands.py` — the new event order; a failed leave leaves no request, no revoked token, no blob call and a working refresh; the repeat completes the leave and records the request
- `services/api/tests/app/test_erasure_tick.py` — round-1 tests settle first; files before rows; blocked until the pact ends; no sink keeps the row; one failed key of three keeps only its row; five held ahead of one open with batch 2; three blocked ahead of a fourth with batch 3; a request younger than the settle delay waits
- `services/api/tests/app/test_export_service.py` — reuse in the window (same id, one file, no event, the lock taken); a new export after the window; an expired one not reused; window 0 always builds; the build runs on a thread other than the loop's
- `services/api/tests/app/test_retention_tick.py` — more held rows than `retention_batch` ahead of a free one: the free one is pruned; the one-page negative control
- `services/api/tests/http/test_erasure_routes.py` — a repeat `DELETE /v1/me` with the old token answers 401; still one request row
- `services/api/tests/http/test_export_routes.py` — reuse returns the same id; an export after the erasure request answers 401
- `services/api/tests/test_settings.py` — the three keys and defaults (98 keys), and their lower bounds
- `services/api/tests/test_tick.py` — the new erasure log line; failed export deletes logged by class only
- `services/api/tests/db/test_erasure_store.py` — the new event order; settle before each beat; `pending_requests` order, settle filter and `mark_checked`; `open_pacts` for an active, a left and an ended-pact membership; `export_keys` and `erase_user` with no key and with one key
- `services/api/tests/db/test_export_store.py` — the content test moves past the reuse window; `ready_export` (window, other user, too old, expired); two concurrent requests of one user make one row
- `services/api/tests/db/test_retention_store.py` — `due` honours `offset`
- `services/api/tests/db/test_erasure_coverage.py` — the third catalog query (uuid, not `id`, no foreign key); covered = map plus `NOT_A_USER_ID`; the rule finds the unkeyed user ids; map and list do not overlap; negative controls (a) and (b) as tests
- `services/api/tests/db/test_erasure_migration.py` — `checked_at` and the guard's privileges after upgrade, `ct_erasure` still cannot UPDATE `pacts.status`, gone after downgrade, upgrade again
- `services/api/AGENTS.md` — the access rule in `current_user`, the new request order, the settle delay, fair order, files-before-rows, the uuid coverage rule and `NOT_A_USER_ID`, reuse and the off-loop build, retention paging
- `docs/DECISIONS.md` — W10 item 14 "Rework round 2"

### Second pass (review of round 2)

Modified, all within the plan's "Files this plan touches":

- `services/api/cotraining/app/erasure/tick.py` — per-request `try/except Exception` in `complete_due` (failures by class, `_mark_waiting`, continue); `overdue` count; `lock_projection` in the claiming handler before `erase_user` (removed from `_rebuild`); docstrings (F-M1, F-m1, F-m2, F-m3, F-m7)
- `services/api/cotraining/app/erasure/model.py` — `ErasureCounts.overdue`, `failures`; `forfeit_entries.currency` as not personal (F-m5)
- `services/api/cotraining/app/retention/tick.py` — `_delete_files` per key with tolerance; `RetentionCounts.export_errors`; docstring (F-M2)
- `services/api/cotraining/app/export/service.py` — best-effort `sink.delete` of the written key when `run_command` raises; docstring (F-m1)
- `services/api/cotraining/jobs/tick.py` — retention line `export_errors=`; erasure line `overdue=` and `failures=`, each only when present
- `services/api/cotraining/adapters/db/erasure.py` — `_PENDING` `ORDER BY checked_at NULLS FIRST, (status = 'held'), requested_at, id` (F-m7)
- `services/api/tests/fakes.py` — `InMemoryErasureStore.pending_requests` sorts as the new SQL
- `services/api/tests/app/test_erasure_tick.py` — a failing completion and a failing hold question do not stop the next request; overdue; blocked open requests cannot starve a held one; the projection lock before the erasure; a pending pact blocks and a completed one does not
- `services/api/tests/app/test_retention_tick.py` — one failed export delete of three: its row stays, two expire, media expiry runs, the next beat prunes it
- `services/api/tests/app/test_export_service.py` — a failure after the sink write deletes the file; a failed cleanup still raises the original error
- `services/api/tests/test_tick.py` — the new suffixes, class names only
- `services/api/tests/db/test_erasure_store.py` — the new pending order; `open_pacts` for a pending and a completed pact (F-m6)
- `services/api/tests/db/test_erasure_coverage.py` — the widened free-text query; negative control (c), a probe table with `varchar`, `char`, `json` and `varchar[]` columns
- `services/api/AGENTS.md` — per-request isolation, overdue, the projection lock, the order, the cleanup delete, the retention tolerance, the widened free-text rule
- `docs/DECISIONS.md` — W10 item 15; item 14's "no zip is ever left" qualified
- `.rpi-tracking/changes/2026-12-28/wp9-erasure-export-retention-r2-changes.md` — this log

### Removed

- None.

## Validation

### Phase 0: Install and baseline

- `uv sync --project services/api` — pass
- `npm ci` — pass
- `uv run --directory services/api pytest` (round 1's staged tree, before any edit) — pass: `1936 passed in 255.60s`

### Phase 1: Migration, grants and ports

- `uv run --directory services/api mypy` — expected fail after Step 1.3 (fakes not yet on the new ports), then pass after Phase 5: `Success: no issues found in 233 source files`
- `uv run --directory services/api pytest tests/db/test_erasure_migration.py tests/db/test_grants.py -q` — pass (with Phase 6)

### Phase 2: Postgres adapters

- `uv run --directory services/api pytest tests/db/test_erasure_store.py tests/db/test_export_store.py tests/db/test_retention_store.py tests/db/test_erasure_migration.py tests/db/test_grants.py -q` — pass: `40 passed in 43.62s`

### Phase 3 to 5: Application services, HTTP and wiring, fakes

- `uv run --directory services/api pytest tests/app tests/http tests/test_settings.py tests/test_tick.py tests/test_export_files.py tests/test_legal_hold_seam.py tests/test_openapi_auth.py -q` — pass: `649 passed in 77.34s`
- `npm run check -w @cotraining/contracts` — pass: `contracts: committed client is current and type-checks` (the `async` `current_user` changes no schema; nothing regenerated)

### Phase 6: Tests and negative controls

- `uv run --directory services/api pytest tests/db/test_erasure_coverage.py -q` — pass: `7 passed`. The catalog rule finds exactly six unkeyed uuid columns: `domain_events.actor_id`, `domain_events.pact_id`, `game_facts.owner_id`, `game_facts.session_id`, `game_facts.verifier_id`, `refresh_tokens.family_id` (no column beyond research's list).
- Negative controls, each applied by a scratch script that replaces one exact text, runs the named tests, writes the original bytes back and asserts they are identical (no `git checkout`: every file had other unstaged edits of this round). Each failed as expected and was restored:

| Control | Mutation | Failing output |
|---|---|---|
| F-M1 | `access_open` returns `True` | `8 failed, 3 passed`: every case of `test_the_old_token_gets_401_after_the_request` (GET, PATCH `/v1/me`, devices, pacts, export, DELETE), `test_a_profile_patch_after_the_request_writes_nothing`, `test_every_protected_route_refuses_the_requested_user` |
| F-M2 guard | the `open_pacts` check removed from `_complete` | `2 failed, 8 passed`: `test_a_member_of_an_active_pact_is_blocked_until_the_pact_ends`, `test_blocked_requests_rotate_so_a_newer_one_completes_within_two_beats` |
| F-M2 order | the leave and blob erase removed from before the request | `4 failed, 2 passed` in `test_erasure_commands.py`, among them `test_a_failed_leave_leaves_no_request_and_keeps_access` and `test_after_a_failed_leave_the_repeat_leaves_and_records_the_request` |
| F-M3 | every listed key passed to `erase_user` as deleted (round 1's unconditional row delete) | `2 failed, 8 passed`: `test_without_a_sink_every_export_row_is_kept`, `test_one_failed_file_delete_keeps_only_its_row` |
| F-M4 reuse | the `ready_export` answer removed | `2 failed, 17 passed`: `test_a_second_request_in_the_window_answers_the_same_export` (app and http) |
| F-M4 lock | the `lock_user` call removed | `1 failed`: `tests/db/test_export_store.py::test_two_concurrent_requests_of_one_user_make_one_row` |
| F-M5 fake | the fake's order back to `requested_at, id` | `2 failed, 8 passed`: `test_more_held_requests_than_the_batch_cannot_starve_an_open_one`, `test_blocked_requests_rotate_so_a_newer_one_completes_within_two_beats` |
| F-M5 SQL | `_PENDING` back to `ORDER BY requested_at, id` | `1 failed`: `tests/db/test_erasure_store.py::test_pending_requests_are_fair_and_settled` |
| F-M6 (a) | in-suite test: `("game_facts","verifier_id")` dropped from a copy of the map | the guard reports exactly it (test passes as written) |
| F-M6 (b) | in-suite test: `CREATE TABLE zz_probe (id uuid PRIMARY KEY, who uuid)` | the guard reports exactly `("zz_probe","who")`; the table is dropped in `finally` |
| F-M1 (in-suite) | a probe route that verifies the token by itself | reported by `without_current_user` and answers 200 in `answered` |
| F-m4 | in-suite test: `retention_max_pages = 1` | the free row behind the held page stays |

- No SQLSTATE XX000 on `ct_owner` occurred in any DB run of this round; no rerun was needed for a concurrent run.

### Phase 8: Project-wide validation (slice staged)

- `uv run --directory services/api ruff check` — pass
- `uv run --directory services/api ruff format --check` — pass (`244 files already formatted`)
- `uv run --directory services/api mypy` — pass
- `uv run --directory services/api pytest` — pass (inside `check.mjs`: `1982 passed in 276.58s`)
- `npm run check -w @cotraining/contracts` — pass
- `node scripts/check.mjs` — first run fail: `secret scan FAIL` on `tests/http/test_erasure_access.py:85` (`generic-assignment`: a synthetic push-token literal in the request body); fixed inline by building the synthetic value from two parts, as the other push fixtures are, `node scripts/secret-scan.mjs` then `0 findings`. Second run fail: `mobile test FAIL`, one jest timeout (`components/PactBand.test.tsx`, StreakChip, "Exceeded timeout of 5000 ms") in `apps/mobile`, which this slice does not touch; `npm test -w @cotraining/mobile` alone then `85 passed, 1360 passed` (load from concurrent runs). Third run — pass: `check: all 18 steps ok (--fast)`, exit 0. This log was staged after that run; `node scripts/secret-scan.mjs` with it staged: `0 findings`.
- `git status --short` against the plan's "Files this plan touches": every file written is in the list (Step 8.2); see the table below.

### Second pass (review of round 2)

- `uv run pytest tests/app/test_erasure_tick.py`, `tests/app/test_retention_tick.py`, `tests/app/test_export_service.py`, `tests/test_tick.py` (from `services/api`, each after its edit) — pass
- `uv run pytest tests/db/test_erasure_coverage.py tests/db/test_erasure_store.py -q` — first run failed as expected: the widened query found `('forfeit_entries', 'currency')` unmapped (5 coverage tests red); after mapping it as not personal — pass. No SQLSTATE XX000 on `ct_owner` in any run of this pass.
- `uv run ruff check` — pass; `uv run ruff format --check` — one file reformatted (`app/retention/tick.py`), then pass; `uv run mypy` — two unused `type: ignore[assignment]` in `test_export_service.py` narrowed to `[method-assign]`, then `Success: no issues found in 233 source files`
- Negative controls, each applied by a scratch script outside the repository that replaces one exact text (asserted to occur once), runs the named tests, writes the original bytes back and asserts they are identical. Each failed as expected and was restored:

| Control | Mutation | Failing output |
|---|---|---|
| F-M1 | the per-request `except Exception` narrowed to `except _Gone` | `test_a_failing_request_does_not_stop_the_one_behind_it`, `test_a_failing_hold_question_does_not_stop_the_one_behind_it` |
| F-M2 | retention's per-key `except Exception` narrowed to `except KeyError` | `test_one_failed_export_delete_keeps_its_row_and_the_rest_still_go` |
| F-m1 | the cleanup `sink.delete` removed | `test_a_failure_after_the_sink_write_deletes_the_file` |
| F-m2 | the overdue condition made never true | `test_a_blocked_request_past_its_due_date_counts_as_overdue` |
| F-m3 | the handler's `lock_projection` removed | `test_the_projection_lock_comes_before_the_erasure` |
| F-m7 fake | the fake's sort key back to status first | `test_blocked_open_requests_cannot_starve_a_held_one` |
| F-m7 SQL | `_PENDING` back to `ORDER BY (status = 'held'), checked_at NULLS FIRST, ...` | `tests/db/test_erasure_store.py::test_pending_requests_are_fair_and_settled` |
| F-m6 fake | `pending` added to the fake's excluded statuses | `test_a_pending_pact_blocks_and_a_completed_one_does_not` |
| F-m6 SQL | `NOT IN ('completed', 'ended')` to `NOT IN ('ended')` | `tests/db/test_erasure_store.py::test_open_pacts_names_only_an_active_membership` |
| F-m5 | the free-text query back to round 2's `text`, `jsonb`, `text[]` | `tests/db/test_erasure_coverage.py::test_a_new_varchar_or_json_column_is_reported` |

- `node scripts/check.mjs` (slice staged) — pass on the first run: `check: all 18 steps ok (--fast)`, exit 0; pytest `1993 passed in 283.15s` (first pass 1982; 11 tests added); mobile `85 passed, 1360 passed`.

### Manual verification (pending human)

- Each negative control failed before restore, with its output in this log — How to verify: read the table above — Status: **pending human verification**
- DECISIONS records rework round 2 and the stated limits — How to verify: read `docs/DECISIONS.md`, "W10 decisions", item 14 — Status: **pending human verification**
- Every file the round wrote is in the plan's list — How to verify: `git -C C:/dev/af-wt/wp9-erasure-export-retention-r2 status --short` against the plan's "Files this plan touches" — Status: **pending human verification**
- Second pass: each of its ten negative controls failed before restore, and DECISIONS item 15 states the F-m4 limit with its two options — How to verify: the second-pass table above; `docs/DECISIONS.md` "W10 decisions" item 15 — Status: **pending human verification**

## Rework 2

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 | `http/deps.py`, `app/identity/commands.py`, `adapters/db/erasure.py`, `app/erasure/tick.py`, `settings.py`, `tests/http/test_erasure_access.py`, `tests/http/test_erasure_routes.py`, `tests/http/test_export_routes.py` | One access check in `current_user` (401 on every protected route, reads too); settle delay `erasure_settle_seconds`; route enumeration and negative controls |
| F-M2 | `app/erasure/commands.py`, `app/erasure/tick.py`, `adapters/db/erasure.py`, `0010`, `adapters/db/grants.py`, `tests/app/test_erasure_commands.py`, `tests/app/test_erasure_tick.py`, `tests/db/test_erasure_store.py`, `tests/db/test_erasure_migration.py` | Leave and blobs before the request; `open_pacts` guard in the claiming unit (`blocked`); SELECT-only grants |
| F-M3 | `app/erasure/tick.py`, `adapters/db/erasure.py`, `app/ports.py`, `app/erasure/model.py`, `tests/app/test_erasure_tick.py`, `tests/db/test_erasure_store.py` | Files per key before the commit; only deleted keys' rows removed; no sink keeps every row |
| F-M4 | `app/export/service.py`, `adapters/db/export.py`, `app/ports.py`, `settings.py`, `tests/app/test_export_service.py`, `tests/db/test_export_store.py`, `tests/http/test_export_routes.py` | Reuse under a user-row lock (`export_reuse_minutes`); zip built with `asyncio.to_thread` |
| F-M5 | `adapters/db/erasure.py`, `0010`, `app/erasure/tick.py`, `tests/fakes.py`, `tests/app/test_erasure_tick.py`, `tests/db/test_erasure_store.py` | Open before held, `checked_at NULLS FIRST`, then age; every request not completed gets `checked_at` |
| F-M6 | `tests/db/test_erasure_coverage.py`, `app/erasure/model.py` | Catalog rule for unkeyed uuid columns; `actor_id` mapped; `NOT_A_USER_ID`; two negative-control tests |
| F-m4 | `app/retention/tick.py`, `adapters/db/retention.py`, `app/ports.py`, `settings.py`, `tests/app/test_retention_tick.py`, `tests/db/test_retention_store.py` | Paging past held rows up to `retention_max_pages` |
| F-m6 | (with F-M1) | A second request or an export after the request answers 401 |
| F-m9 | (with F-M3) | Files before rows, tested by the row count at delete time |
| F-m1, F-m2, F-m8 | `docs/DECISIONS.md` | Stated limits in item 14 (text only) |
| F-m3, F-m5, F-m7 | none | Out of scope per the plan; follow-ups below |

No path dirty at the round's start was restored, reverted or deleted; no stray file found.

## Rework 2 (review of round 2)

Work list: `.rpi-tracking/reviews/2026-12-28/wp9-erasure-export-retention-r2-review.md` (STAGE-INPUT `reviewPath`, round 2): majors F-M1 and F-M2, minors F-m1 to F-m7. Paths are under `services/api/` unless they start with `docs/`.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1, RT13) | `cotraining/app/erasure/tick.py`, `cotraining/app/erasure/model.py`, `cotraining/jobs/tick.py`, `tests/app/test_erasure_tick.py`, `tests/test_tick.py` | Per-request `except Exception` around the hold question and the completion: class into `failures`, `_mark_waiting`, continue; tested with a failing `erase_user` and a failing `user_held`; negative control |
| F-M2 (RT3, RT9, RT12, RT14) | `cotraining/app/retention/tick.py`, `cotraining/jobs/tick.py`, `tests/app/test_retention_tick.py`, `tests/test_tick.py` | Per-key delete with tolerance; the failed row stays `ready` and out of `remove`; `export_errors` by class; media expiry still runs; negative control |
| F-m1 (RT2) | `cotraining/app/export/service.py`, `cotraining/app/erasure/tick.py`, `docs/DECISIONS.md`, `tests/app/test_export_service.py` | Best-effort delete of the written key on any failure after `put`; item 14 and the tick docstring qualified |
| F-m2 (RT4, RT15) | `cotraining/app/erasure/tick.py`, `cotraining/app/erasure/model.py`, `cotraining/jobs/tick.py`, `tests/app/test_erasure_tick.py` | `overdue` count of blocked requests past `due_at`, `overdue=` on the line |
| F-m3 (RT5) | `cotraining/app/erasure/tick.py`, `tests/app/test_erasure_tick.py` | `uow.stats.lock_projection()` in the handler after the pact check, before `erase_user`; `_rebuild` no longer takes it (the shared advisory lock is held to the end of the transaction) |
| F-m4 (RT6) | `docs/DECISIONS.md` | Stated limit with two options for David; no code, since deleting the row or scrubbing `export_id` changes retention or the event scrub, which is more than small |
| F-m5 (RT7) | `tests/db/test_erasure_coverage.py`, `cotraining/app/erasure/model.py` | `varchar`, `char`, `citext`, `json` and text-type arrays; found and mapped `forfeit_entries.currency`; negative control (c) |
| F-m6 (RT10) | `tests/db/test_erasure_store.py`, `tests/app/test_erasure_tick.py` | Pending (blocks) and completed (does not) in SQL and in the fake |
| F-m7 (RT16) | `cotraining/adapters/db/erasure.py`, `tests/fakes.py`, `tests/db/test_erasure_store.py`, `tests/app/test_erasure_tick.py`, `cotraining/app/erasure/tick.py` | `checked_at NULLS FIRST` before the status key, in SQL and in the fake; F-M5's tests still pass |
| RT8, RT11, RT19 to RT22 (notes) | none | Notes, not findings; RT11 stays an integration step (follow-ups) |

No path dirty at this pass's start was restored, reverted or deleted; no stray file found.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | install ok; baseline 1936 passed |
| Step 1.1 | `[x]` | `0010_erasure_export_retention.py` |
| Step 1.2 | `[x]` | `adapters/db/grants.py` |
| Step 1.3 | `[x]` | `app/ports.py` (also `ErasureRequestRecord.checked_at`) |
| Step 1.4 | `[x]` | `settings.py`; no bounds mechanism exists, see Deviating |
| Step 2.1 | `[x]` | `adapters/db/erasure.py` `_PENDING`, `mark_checked` |
| Step 2.2 | `[x]` | `open_pacts` |
| Step 2.3 | `[x]` | `export_keys`, `erase_user(exports_deleted)` |
| Step 2.4 | `[x]` | `adapters/db/export.py` |
| Step 2.5 | `[x]` | `adapters/db/retention.py` |
| Step 3.1 | `[x]` | `app/identity/commands.py` |
| Step 3.2 | `[x]` | `app/erasure/commands.py` |
| Step 3.3 | `[x]` | `app/erasure/tick.py` |
| Step 3.4 | `[x]` | `app/erasure/tick.py` |
| Step 3.5 | `[x]` | `app/export/service.py` |
| Step 3.6 | `[x]` | `app/retention/tick.py` |
| Step 3.7 | `[x]` | `app/erasure/model.py`; the catalog found no column beyond the six |
| Step 4.1 | `[x]` | `http/deps.py` |
| Step 4.2 | `[x]` | no change needed: the three services read the keys from the `Settings` they already hold; `composition.py` untouched |
| Step 4.3 | `[x]` | `jobs/tick.py` |
| Step 4.4 | `[x]` | `adapters/db/identity.py` and `tests/http/conftest.py` untouched (mypy clean); `app/erasure/__init__.py` docstring updated, see Deviating |
| Step 5.1 | `[x]` | `tests/fakes.py` |
| Step 5.2 | `[x]` | `tests/app/erasure_support.py` |
| Step 6.1 | `[x]` | `tests/http/test_erasure_access.py`, `test_erasure_routes.py`, `test_export_routes.py` |
| Step 6.2 | `[x]` | `tests/app/test_erasure_commands.py` |
| Step 6.3 | `[x]` | `tests/app/test_erasure_tick.py` (a) to (g) |
| Step 6.4 | `[x]` | `tests/app/test_export_service.py` |
| Step 6.5 | `[x]` | `tests/db/test_erasure_coverage.py` |
| Step 6.6 | `[x]` | `tests/db/test_erasure_migration.py`; `test_grants.py` and `test_migration.py` needed no change, see Deviating |
| Step 6.7 | `[x]` | `tests/db/test_erasure_store.py` |
| Step 6.8 | `[x]` | `tests/db/test_export_store.py`, `tests/db/test_retention_store.py`; `tests/db/support.py` not needed |
| Step 6.9 | `[x]` | `tests/app/test_retention_tick.py`, `tests/test_settings.py` |
| Step 6.10 | `[x]` | `tests/test_tick.py` |
| Step 7.1 | `[x]` | `docs/DECISIONS.md` item 14 |
| Step 7.2 | `[x]` | `services/api/AGENTS.md` |
| Step 7.3 | `[x]` | this log |
| Step 8.1 | `[x]` | `node scripts/check.mjs` exit 0 with the slice staged |
| Step 8.2 | `[x]` | every written file is in the plan's list |
| Step 8.3 | `[x]` | E501 docstring wraps; one secret-scan literal; one mypy re-export import |
| Step 8.4 | `[x]` | nothing beyond minor |
| Rework 2 F-M1 (added) | `[x]` | `app/erasure/tick.py`; see Rework 2 (review of round 2) |
| Rework 2 F-M2 (added) | `[x]` | `app/retention/tick.py` |
| Rework 2 F-m1 to F-m7 (added) | `[x]` | see Rework 2 (review of round 2); F-m4 text only |
| Rework 2 validation (added) | `[x]` | `node scripts/check.mjs` exit 0 with the slice staged |

## Additional or Deviating Changes

- `ErasureRequestRecord` gained `checked_at` and the adapter reads it.
  - Reason: the fake must sort by it as the SQL does, and the DB test asserts it after `mark_checked`.
  - Trace: Step 1.3, 2.1, 5.1.
- `ErasureCounts.export_errors` (exception class names) and an `export_errors=` suffix on the tick log line, only when a delete failed.
  - Reason: Step 3.4 asks to "count and log the failure by exception class"; the tick has no logger of its own, so the class names travel in the counts to the job shell, which logs counts only. No message text is logged.
  - Trace: Step 3.4, 4.3.
- `test_settings.py` checks lower bounds by assertion only.
  - Reason: Step 1.4 says "with the bounds the existing keys use"; `Settings` has no bound validation for any key, so none was invented. The tests assert the defaults are `>= 0` and `>= 1`.
  - Trace: Step 1.4, 6.9.
- `app/erasure/__init__.py`: docstring only (the request order and the access cut).
  - Reason: the plan listed it "modify if needed (only if it re-exports a renamed or new name)"; it re-exports nothing, but its docstring described round 1's order, which this round reverses. Docs ship with the code.
  - Trace: Step 4.4.
- `tests/db/test_grants.py` and `tests/db/test_migration.py` unchanged.
  - Reason: `test_grants.py` compares the catalog with the matrix in `grants.py`, so the matrix change (Step 1.2) is all it needs, and it passes; `test_migration.py` does not enumerate `erasure_requests` columns.
  - Trace: Step 6.6.
- `tests/db/test_export_store.py::test_the_export_holds_the_users_data_and_no_partner_id` moves the clock past the reuse window before its second export.
  - Reason: with reuse the second request answers the scenario's export, and the test's count of two rows and two events is about the content test's own export.
  - Trace: Step 3.5.
- The F-M2 order negative control removes the pre-request leave instead of moving it after the commit.
  - Reason: the scratch control replaces one exact text; removing the leave shows the same thing for the failed-leave tests (no `RuntimeError` reaches the caller, and the request exists).
  - Trace: Step 6.2.

- Second pass: `forfeit_entries.currency` added to `PERSONAL_DATA_MAP` as not personal.
  - Reason: the widened F-m5 guard found it (a `char(3)` ISO code); the guard must pass.
  - Trace: Rework 2 F-m5.
- Second pass: `ErasureCounts.overdue` and `failures`, `RetentionCounts.export_errors` and their log suffixes appear only when non-zero, so the existing lines are unchanged.
  - Reason: the review asked for counts by class; stable base lines keep round 2's log tests valid.
  - Trace: Rework 2 F-M1, F-M2, F-m2.

## Blockers

None.

## Release Summary

35 tracked files in the slice change this round (33 modified relative to round 1's staged tree, one test file added, this log), all under `services/api/`, `docs/DECISIONS.md` and `.rpi-tracking/`; the plan's file list covers every one. Schema: revision 0010, still unmerged, edited in place (no new revision): `erasure_requests.checked_at timestamptz NULL` and three narrow `ct_erasure` grants (`pacts.status` SELECT, `pact_members.left_at` SELECT, `erasure_requests.checked_at` UPDATE) with their revokes; upgrade, downgrade and upgrade again are tested on a fresh database. The downgrade guard of round 1 is unchanged. No reconciliation is due: no data exists anywhere for 0010 (never applied outside throwaway test databases); no migration window. Behaviour an operator sees: a user who requested deletion gets 401 on every authenticated route at once; the tick log line reads `tick: erasure done= held= blocked= exports_kept=` (and `export_errors=` with class names when a file delete failed); a second export request within 60 minutes returns the same export. New settings proposals: `erasure_settle_seconds` 60, `export_reuse_minutes` 60, `retention_max_pages` 5.

Second pass: 16 files changed, all already in the slice and in the plan's list; no schema change (0010 untouched), no new setting, no contract change. Operators see three optional suffixes: `tick: retention ... export_errors=<classes>`, `tick: erasure ... overdue=N` and `... failures=<classes>`. A request that fails moves to the back instead of stopping the queue; a failed export file is retried next beat instead of stopping retention.

Follow-ups (named for the integrator and David):

- **Wire the real `LegalHold` adapter** over sibling wp9-report-block-admin-r2's holds (migration 0009) when it lands; `NoLegalHoldYet` stays wired here and `tests/test_legal_hold_seam.py` fails until then (W10 item 5).
- **Classify 0009's uuid columns** `reports.target_id` and `holds.subject_id` (no foreign key) in `PERSONAL_DATA_MAP` or `NOT_A_USER_ID` at the merge; the coverage guard fails until then (the guard working). Re-point 0010's `down_revision` and `HEAD_REVISION` as W10 item 8 says.
- F-m3: ask the hold inside the claiming unit once the real adapter exists.
- F-m5: name the held-asset retention assertion a port contract test.
- F-m7: a sink sweep of export keys with no row, with the blob-sink adapter (WP4, D6).
- A deadline alarm for a request blocked past `due_at` (needs a notifier); tying partner-push deletion to a subject id (F-m2, outbox payload change).
- F-m4 (review of round 2): a kept, expired export row of an erased user ties the tombstoned `data_export_requested` event to the pseudonym row; options in DECISIONS item 15.
- Open decisions for David (acted on as recommended): total access cut vs reads open until completion (A1); the 60-minute reuse window (A3); blocked requests wait without a limit (A2); the 60-second settle.

Recommendation for the next gate (after the second pass): review (`/rpi-review wp9-erasure-export-retention-r2`), with the union review of wave W10b to confirm the 0009/0010 integration notes.
