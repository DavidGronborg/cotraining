<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp7-triggers-nudges-r1 | agent: implement:wp7-triggers-nudges-r1 -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp7-triggers-nudges-r1 | agent: implement:wp7-triggers-nudges-r1 -->
# Changes: wp7-triggers-nudges-r1 (integration and rework round 1 of wp7-triggers-nudges)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp7-triggers-nudges-r1-plan.md`
**Implementation date:** 2026-12-30
**Cadence:** run-to-handoff (unattended: nobody was present to confirm a pause, so no pause-per-phase was requested; STAGE-INPUT autonomy is `pause`, logged here as an assumption)

Repo: cotraining worktree `C:/dev/af-wt/wp7-triggers-nudges-r1`, branch `run/wp7-triggers-nudges-r1`, base main 5ce5a26. Rules and commands taken from the worktree's `CLAUDE.md` and `services/api/AGENTS.md`. Skill texts read in the platform directory (`C:/dev/AgentFabrikken/AgentFabrikken/.claude/skills/`); rpi-conventions header `v1.1.13 | 67c025802547`, equal to the lock. No Agent tool: everything ran in this context. Nothing committed; every change is staged.

## Summary

Round 1 resolves the ten files staged with conflict markers keeping both main's and the slice's intent, regenerates the contracts, re-points migration 0013 onto 0012 (`HEAD_REVISION` 0013), and fixes RT1 of the W12a union review: wp5's completion step now completes a pact once its last week closes, so the `week_closed` reminder, which scanned only active pacts, never reached either member for the final week. `NotifyTick.week_closed` now scans a new bounded read, `PlanningStore.pacts_with_week_closed_since(since)` (active or completed pacts with a week closed since `now - week_closed_late_hours - 1 week`), and `remind_week_closed` accepts an active or completed pact; an ended pact still gets none. The beat order is check-in, completion, reminders, retention, erasure, drain, pinned by a test. No analytics event is added (the closed catalogue names none for reminders, nudges or call-outs). DECISIONS records round 1 as item 17 of the slice's section. Verification is incomplete: `node scripts/check.mjs` failed in all 8 allowed runs, each time only on `tests/db/`, with errors pointing at concurrent runs on the shared compose Postgres. The affected DB files pass alone, and the other check steps pass when run separately (see Validation and Blockers).

Rework 2 (the review of round 1, `wp7-triggers-nudges-r1-review.md`) works its open findings. F-M1: `NotifyTick` now isolates each candidate as `CheckInTick` does, so a command that raises is rolled back, counted by class in `take_failures()` and skipped, and the beat appends ` failures=`. F-m1: a failed reminder step is logged by name and the counts of the others still log. F-m2: the recently-closed query uses `_PACT_COLUMNS`. F-m3: `not_a_partner` is in the nudge route's 409 text and the contracts are regenerated. F-m4: a completed pact's final `week_closed` never gets the "A new week starts" variant. F-m5 and F-m6: a fake test runs wp5's real completion then the reminder, and a test pins the scan margin. Four negative controls each fail the new test. F-C1: `node scripts/check.mjs` exits 0 with the slice staged, its DB tests on a private loopback Postgres, after one more failed run on the shared compose Postgres under concurrent runs.

## Changes

### Added

- (none: every file of the slice existed in round 0)

### Modified

- `services/api/cotraining/jobs/tick.py` — conflicts resolved: docstring keeps wp5's completion paragraph and wp7's reminder paragraph with one merged order sentence; `beat_loop`/`run_tick` take `pacts` then `notify`; the loop runs `_complete` then `_notify`; `steps` is the 7-tuple; `main` wires both builders.
- `services/api/cotraining/composition.py` — conflicts resolved: imports keep `MetricsService` plus `NudgeService`, `NotifyTick`; `build_pact_tick` (main's, byte for byte) and `build_notify_tick` (round 0's) as two whole functions.
- `services/api/cotraining/settings.py` — main's two metrics keys, a blank line, then the slice's `notify_schedule` block.
- `services/api/tests/test_settings.py` — `EXPECTED` keeps both groups; `len(names) == 103` with the merged comment.
- `services/api/tests/test_tick.py` — fake `run_tick` takes `pacts` then `notify`, 7-tuple; new `test_each_beat_runs_completion_before_the_reminders`.
- `services/api/cotraining/adapters/db/grants.py` — docstring only: the 0012 sentence then the 0013 sentence. Matrix rows of 0012 and the `partner_nudges` entry untouched.
- `services/api/AGENTS.md` — the three conflict hunks merged: Overview names completion then the reminder step; `cotraining.app` bullet keeps main's `Analytics`, `ConsentSource` ports and analytics sentence plus the notify sentence; jobs bullet names `build_pact_tick()` and `build_notify_tick()` and the order; main's Pact commands bullet verbatim, the slice's Outbox and Triggers bullets, the Triggers bullet with the new order and the RT1 scan.
- `services/api/tests/db/support.py` — `HEAD_REVISION = "0013"`.
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated with `npm run generate -w @cotraining/contracts` (never hand-merged); `npm run check -w @cotraining/contracts` reports the committed client current.
- `services/api/alembic/versions/0013_partner_nudges.py` — `Revises: 0012`, `down_revision = "0012"`, docstring "Nothing of revisions 0001 to 0012 is touched. Revisions 0014 to 0016 are reserved ..."; upgrade and downgrade bodies unchanged.
- `services/api/tests/db/test_nudge_migration.py` — downgrade target 0012 in both tests, test renamed `test_the_downgrade_to_0012_and_back_on_an_empty_table`, and it checks 0012's `ct_jobs` column grant (`UPDATE (status) ON pacts`) survives; module docstring says 0012.
- `services/api/cotraining/app/ports.py` — `PlanningStore.pacts_with_week_closed_since(since)`.
- `services/api/cotraining/adapters/db/planning.py` — `_RECENTLY_CLOSED` SQL (`status IN ('active','completed') AND EXISTS (... closed_at >= :since)`) and the method; no grant change (ct_jobs already reads `pacts` and `pact_weeks`).
- `services/api/tests/fakes.py` — in-memory twin of the new read.
- `services/api/cotraining/app/notify/tick.py` — `_CLOSE_MARGIN = _WEEK`, `_WEEK_CLOSED_STATUSES`; `week_closed` scans the new read with `since = now - week_closed_late_hours - _CLOSE_MARGIN`; `remind_week_closed`'s guard accepts active or completed; module header line for `week_closed`.
- `services/api/tests/app/test_notify_tick.py` — `_close_with_status` helper and three tests: `test_the_final_week_closed_reaches_both_after_the_pact_completed`, `test_an_ended_pact_gets_no_week_closed`, `test_week_closed_ignores_a_close_older_than_the_bound`.
- `services/api/tests/db/test_planning_store.py` — `test_pacts_with_week_closed_since_lists_active_and_completed_recent_closes` as `ct_jobs` on synthetic rows.
- `docs/DECISIONS.md` — slice section header (0013 on 0012 since round 1), decision 4 count (103 with W12b), decision 6 order, new item 17 (round 1); wp5 section's RT1 line gets only the back reference "(Fixed in wp7-triggers-nudges round 1, item 17.)".

- Rework 2 (review `wp7-triggers-nudges-r1-review.md`), see `## Rework 2`:
  - `services/api/cotraining/app/notify/tick.py` — `_attempt` isolates each candidate (`except Exception`, class name into `take_failures()`), `_FINAL_WEEK_VARIANTS = (0, 1)` and `_enqueue(..., variants=...)` for a completed pact's final `week_closed`; module docstring.
  - `services/api/cotraining/jobs/tick.py` — `_notify` names a failed step (`tick: reminders <step> failed: <Class>`), still logs the counts of the steps that ran, appends ` failures=<Class,...>` and drains `take_failures()` on every path; module docstring.
  - `services/api/cotraining/adapters/db/planning.py` — `_RECENTLY_CLOSED` builds its columns from `_PACT_COLUMNS`.
  - `services/api/cotraining/http/nudges.py` — the nudge route's 409 description names `not_a_partner`.
  - `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated (`npm run generate -w @cotraining/contracts`): the one description line.
  - `services/api/tests/test_tick.py` — `_Notify` fake gains `failures`/`take_failures`; the failed-step test expects the named line and the counts line; two new tests (candidate failures named and drained; drained also when a step fails).
  - `services/api/tests/app/test_notify_tick.py` — six new tests: one raising candidate does not stop the next (F-M1), the scan margin late in the window (F-m6), the real `close_weeks` + `complete_ended` then `week_closed` (F-m5), the completed pact's final-week variant, the active pact's full rotation, and the picked variants' text (F-m4).
  - `services/api/AGENTS.md` (Triggers bullet), `docs/DECISIONS.md` (item 17, new sub-bullet "Rework of round 1").

### Removed

- (none)

## Validation

### Phase 1: Resolve the conflicts

- `git grep -n "^<<<<<<< \|^=======$\|^>>>>>>> " -- .` before editing — exactly the ten files the task names (openapi.json 6, schema.d.ts 3, AGENTS.md 9, grants.py 3, composition.py 12, jobs/tick.py 21, settings.py 3, tests/db/support.py 3, tests/test_settings.py 6, tests/test_tick.py 3 marker lines); docs/DECISIONS.md had none.
- `uv run pytest tests/app/test_notify_tick.py tests/app/test_notify_policy_table.py tests/test_tick.py tests/test_settings.py` — pass.
- `git diff HEAD -- services/api/cotraining/app/checkin/commands.py` — only the slice's `session_started` enqueue and policy lines; no `_record` line removed.

### Phase 2: Migration 0013 on 0012

- `git grep -n "^down_revision" -- services/api/alembic/versions/` — 0012 on `0010`, 0013 on `0012`: one linear head.
- `uv run pytest tests/db/test_planning_store.py tests/db/test_nudge_migration.py tests/db/test_grants.py tests/db/test_pact_completion_migration.py tests/db/test_migration.py tests/db/test_notify_events.py tests/db/test_nudge_store.py` — 67 passed (after waiting for a quiet compose Postgres; see the retry log below).

### Phase 3: RT1

- `uv run pytest tests/app/test_notify_tick.py` — pass.
- Negative control (Step 5.1): the scan line set back to `store.active_pacts()` → `test_the_final_week_closed_reaches_both_after_the_pact_completed` FAILED at `tests/app/test_notify_tick.py:447` (`week_closed() == 2` saw 0); line restored (`cmp` equal to the saved copy) → passed.

### Phase 4: Integration, contracts, docs

- `uv run pytest tests/test_tick.py` — pass, including the new order test.
- `npm run generate -w @cotraining/contracts`, then `npm run check -w @cotraining/contracts` — "contracts: committed client is current and type-checks". `npm ci` ran first (the worktree had no node_modules; lockfile install, no dependency added).
- `git grep -n "AnalyticsEvent\|_record" -- services/api/cotraining/app/notify` — prints nothing.

### Phase 5: Project-wide validation

- `uv run python -m tools.scan` — clean (after the LIT001 fix below).
- `node scripts/check.mjs` (slice staged) — **FAIL in all 8 runs the task allows.** In every run the steps before pytest passed (secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy). In every run `pytest` failed, and the check stopped there, so its later steps (scan, contracts, mobile, web) did not run inside `check.mjs`; they were run separately below. Every pytest failure or error was under `tests/db/`, with errors that point at concurrent runs on the shared compose Postgres: SQLSTATE XX000 "setting the password of role ct_owner failed", `pg_authid_rolname_index` duplicates, "role ct_owner cannot be dropped". Before each run the implementer waited until no `ct_test_*` database had existed for 30 s (runs 3 to 8: 60 s), but the parallel rounds started again during the 7-to-8-minute runs. Per run:
  - Run 1: 53 failed, 2106 passed, 107 errors. Mostly XX000, plus two real failures of this round, both fixed afterwards: `tests/test_scan.py::test_the_real_tree_is_clean` (LIT001 on `timedelta(days=2)` in `app/notify/tick.py`) and the new DB test hitting `ck_pact_weeks_locked` (see Deviations).
  - Run 2: 37 failed, 2286 passed, 54 errors; nothing outside `tests/db/`.
  - Run 3: 31 failed, 2279 passed, 66 errors; nothing outside `tests/db/`.
  - Run 4: 16 failed, 2274 passed, 85 errors; nothing outside `tests/db/`.
  - Run 5: 13 failed, 2285 passed, 76 errors; nothing outside `tests/db/`.
  - Run 6: 18 failed, 2291 passed, 66 errors; nothing outside `tests/db/`.
  - Run 7: 37 failed, 2187 passed, 151 errors; nothing outside `tests/db/`.
  - Run 8: 4 failed, 2347 passed, 27 errors; nothing outside `tests/db/`. Every error line was one of the three concurrency messages above.
  - Diagnostic after run 8, not a ninth check run: the twelve files that held run 8's 30 failing or erroring tests, run alone in a quiet window (`uv run --frozen pytest tests/db/test_pact_completion_migration.py tests/db/test_pact_events.py tests/db/test_pact_migration.py tests/db/test_pact_store.py tests/db/test_planning_events.py tests/db/test_planning_store.py tests/db/test_reports_migration.py tests/db/test_retention_store.py tests/db/test_stats_events.py tests/db/test_trigger.py tests/db/test_trust_events.py tests/db/test_uow.py`): 99 passed. The slice's own DB files passed too (67 passed, Phase 2). Runs 2 to 7 had other failing files; those files were not rerun alone, so this evidence covers run 8's set and the slice's files, not every DB file.
- The check steps after pytest, run one by one with the same commands `check.mjs` uses: `uv run --frozen python -m tools.scan`, clean; `node packages/contracts/scripts/check-stale.mjs`, current; mobile eslint `--max-warnings 0`, pass; mobile `tsc --noEmit`, pass; mobile jest `--ci`, **1 failed of 1489 on the first run**, then 1489 passed on each of three reruns (the failing test was not captured; this round changes no file under `apps/` beyond what the regenerated contract types feed in, and the typecheck passes); web eslint, tsc and node tests (71 pass); web `next build`, `write-association.mjs` and `verify-export.mjs`, pass.

### Rework 2: the review of round 1

- `uv run --frozen pytest tests/app/test_notify_tick.py tests/test_tick.py tests/app/test_notify_policy_table.py tests/app/test_nudges.py tests/http/test_nudge_routes.py` — pass.
- Negative controls, each on a copy of `app/notify/tick.py` restored with `cp` and confirmed with `cmp`, then the file passes again:
  - `_CLOSE_MARGIN = timedelta(0)` → `test_week_closed_still_lists_a_sunday_end_close_late_in_its_window` FAILED (F-m6).
  - `except Exception` changed to `except ZeroDivisionError` in `_attempt` → `test_a_candidate_that_raises_does_not_stop_the_next_one` FAILED (F-M1).
  - `variants=()` for a completed pact → `test_a_completed_pacts_final_week_never_says_a_new_week_starts` FAILED (F-m4).
  - the scan set back to `store.active_pacts()` → `test_the_final_week_closed_follows_the_real_completion_step` FAILED, with the two other RT1 tests (F-m5).
- `uv run --frozen ruff check .`, `ruff format --check .`, `mypy` (after typing the test's language tuple), `python -m tools.scan` — pass, clean.
- `npm run generate -w @cotraining/contracts`, then `npm run check -w @cotraining/contracts` — current and type-checks.
- `node scripts/check.mjs` (slice staged) — see the run log below.
  - Rework run 1, against the shared compose Postgres (127.0.0.1:4711), after it had had no `ct_test_*` database for 90 s (waited 410 s), 12:44 to 12:53 UTC — **exit 1**. Every step before pytest passed. pytest: 35 failed, 2243 passed, 105 errors, all under `tests/db/`, 672 `XX000` lines ("setting the password of role ct_owner failed"). A watcher on `pg_database` saw one `ct_test_*` database (this run's) at 12:46:11 and three from 12:46:27 on: two other workflows started their DB suites two minutes in. A concurrent run, not the slice (the task's note); retry 1 of 8.
  - Rework run 2, `COTRAINING_TEST_DB_PORT=4791 node scripts/check.mjs` (slice staged) against a private throwaway `postgres:16.16` container on 127.0.0.1:4791 (`ct-wp7r1-check-pg`, the compose service's image, user, database and documented local placeholder password; created for this run, removed with `docker rm -f` afterwards), 12:55 to 13:04 UTC — **exit 0: "check: all 18 steps ok (--fast)"**. pytest 2381 passed (the DB tests ran, none skipped), scan clean, contracts current, mobile lint, typecheck and jest (1489 passed), web lint, typecheck, test and build ok. See Additional or Deviating Changes for why a private Postgres.

### Manual verification (pending human)

- Each AGENTS.md and DECISIONS paragraph keeps both slices' facts once and states the new order — How to verify: read `git diff 5ce5a26 -- services/api/AGENTS.md docs/DECISIONS.md` — Status: **pending human verification**
- No sender, device token or provider call was added — How to verify: `git diff --cached --name-only 5ce5a26` lists no file under `apps/`, `infra/`, `scripts/spikes/` and no lockfile (checked by the implementer: none listed) — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | ten files, as the task lists |
| Step 1.2 | `[x]` | `jobs/tick.py` |
| Step 1.3 | `[x]` | `composition.py` |
| Step 1.4 | `[x]` | `settings.py` |
| Step 1.5 | `[x]` | `tests/test_settings.py`, 103 |
| Step 1.6 | `[x]` | `tests/test_tick.py`; the only tuple assertion is the 7-tuple of None (:108) |
| Step 1.7 | `[x]` | `grants.py` docstring; matrix untouched |
| Step 1.8 | `[x]` | `services/api/AGENTS.md` |
| Step 1.9 | `[x]` | no `_record` removed |
| Step 2.1 | `[x]` | `0013_partner_nudges.py` |
| Step 2.2 | `[x]` | `tests/db/support.py` |
| Step 2.3 | `[x]` | `test_nudge_migration.py`; grant check uses `has_column_privilege` (see Deviations) |
| Step 3.1 | `[x]` | `ports.py` |
| Step 3.2 | `[x]` | `adapters/db/planning.py` |
| Step 3.3 | `[x]` | `tests/fakes.py` |
| Step 3.4 | `[x]` | `app/notify/tick.py`; margin one week (see Deviations) |
| Step 3.5 | `[x]` | `tests/db/test_planning_store.py`; weeks locked before close (see Deviations) |
| Step 3.6 | `[x]` | `tests/app/test_notify_tick.py` |
| Step 4.1 | `[x]` | `tests/test_tick.py` |
| Step 4.2 | `[x]` | contracts regenerated |
| Step 4.3 | `[x]` | grep empty; recorded in DECISIONS item 17 |
| Step 4.4 | `[x]` | `docs/DECISIONS.md` |
| Step 5.1 | `[x]` | negative control recorded above |
| Step 5.2 | `[x]` | no markers; all resolved files staged with `git add` |
| Step 5.3 | `[x]` | rework 2: `node scripts/check.mjs` exited 0 with the slice staged, the DB tests on a private loopback Postgres (Validation, Rework 2); the shared compose run failed on concurrency again |
| Step 5.4 | `[x]` | LIT001 and the check constraint fixed inline |
| Step 5.5 | `[x]` | nothing beyond minor |

## Rework 2

Work list: `.rpi-tracking/reviews/2026-12-30/wp7-triggers-nudges-r1-review.md` (every open finding; the notes RT10 to RT22 are not findings and are left as they are).

| Finding | Files changed | Note |
|---|---|---|
| F-C1 (RT1, RT2) | none (verification) | `node scripts/check.mjs` exits 0 with the slice staged (rework run 2, private loopback Postgres). The shared compose run failed again on concurrent runs (rework run 1). |
| F-M1 (RT3) | `services/api/cotraining/app/notify/tick.py`, `services/api/tests/app/test_notify_tick.py`, `services/api/tests/test_tick.py`, `services/api/cotraining/jobs/tick.py` | `_attempt` mirrors `CheckInTick._attempt`; `take_failures()`; the beat's ` failures=`; fake test with a negative control. |
| F-m1 (RT4) | `services/api/cotraining/jobs/tick.py`, `services/api/tests/test_tick.py` | `tick: reminders <step> failed: <Class>`, then the counts of the steps that ran. |
| F-m2 (RT5) | `services/api/cotraining/adapters/db/planning.py` | `f"SELECT {_PACT_COLUMNS} FROM pacts ..."`, the subquery on `pacts.id`; `tests/db/test_planning_store.py` passes in rework run 2. |
| F-m3 (RT6) | `services/api/cotraining/http/nudges.py`, `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` | `not_a_partner` documented; contracts regenerated. |
| F-m4 (RT7) | `services/api/cotraining/app/notify/tick.py`, `services/api/tests/app/test_notify_tick.py` | completed pact: variants 0 and 1 only; the copy file `domain/push_copy.py` (main's) is unchanged. |
| F-m5 (RT8) | `services/api/tests/app/test_notify_tick.py` | real `close_weeks` and `complete_ended`, then `week_closed` at the Monday morning. |
| F-m6 (RT9) | `services/api/tests/app/test_notify_tick.py` | margin pinned an hour before the bound, in a world whose quiet hours are 03:00-04:00. |
| docs | `services/api/AGENTS.md`, `docs/DECISIONS.md` | Triggers bullet; item 17 sub-bullet "Rework of round 1". |

No path dirty at the start was restored, reverted or deleted. No stray path found.

## Additional or Deviating Changes

- Rework 2: the green `check.mjs` ran its DB tests against a private loopback Postgres (`COTRAINING_TEST_DB_PORT=4791`, the knob `tests/db/support.py` reads), not the shared compose one.
  - Reason: the shared compose Postgres failed again on concurrent runs (rework run 1, plus the 8 runs of round 1 and the review's rerun), because every run shares the cluster-level roles (`ct_owner` and the others). The private container uses the compose service's image (`postgres:16.16`), user, database and documented non-secret local password, is bound to 127.0.0.1 only, held only synthetic test data, and was removed after the run. It changes no file and is not a new dependency. The review's own recommendation (F-C1) was a quiet window on the shared database; this gives the same evidence without waiting for one. If the reviewer wants the compose run itself, rerun it in a quiet window.
  - Trace: F-C1, Step 5.3.
- Rework 2, F-m6: the reviewer's suggested assertion (`morning + late - 1 h` on a fresh world) cannot pin the margin under the default quiet hours, because that instant is Tuesday 06:00 local, inside 22:00-07:00, and a `hold` reminder there is never enqueued (`Window.sendable_at`), margin or not. The test uses a world with quiet hours 03:00-04:00 (test settings only); the negative control shows it fails with the margin at zero.
  - Trace: F-m6.
- Rework 2, F-m4: the fix picks the variants in the tick (`_FINAL_WEEK_VARIANTS`), not in the copy catalogue, so main's `domain/push_copy.py` and its tests stay as they are; `test_the_final_week_variants_do_not_say_a_new_week_starts` fails if the catalogue's wording moves.
  - Trace: F-m4.

- The `week_closed` scan margin is one week (`_CLOSE_MARGIN = _WEEK`), not the plan's two days.
  - Reason: `tools.scan` LIT001 refuses `2` outside `cotraining/settings.py` (it is a settings default), and the allowlist is for numbers that are not rules. Reusing the module's `_WEEK` keeps the read bounded (closes in the last week plus a day) with no new settings key or allowlist entry; the window function still decides each reminder, so behaviour inside the window is unchanged. AGENTS.md and DECISIONS item 17 say one week.
  - Trace: Step 3.4 (and the bound test of Step 3.6, which now sits one week and a day after the close).
- `tests/db/test_nudge_migration.py` checks 0012's grant with `has_column_privilege('ct_jobs', 'pacts', 'status', 'UPDATE')`, not the plan's `has_table_privilege(... 'UPDATE')`.
  - Reason: 0012 grants column-level UPDATE, so the table-level check would read false whatever the downgrade did.
  - Trace: Step 2.3.
- The DB test locks each week (`set_week_status(..., "locked", AT)`) before closing it.
  - Reason: `ck_pact_weeks_locked` (revision 0005) refuses a non-planning week without `locked_at`; the first run failed on it.
  - Trace: Step 3.5.
- `npm ci` in the worktree root before regenerating.
  - Reason: the worktree had no `node_modules`; `openapi-typescript` is a locked devDependency. No dependency or lockfile changed.
  - Trace: Step 4.2.

## Blockers

None open. Round 1's one blocker, "`node scripts/check.mjs` exits 0 with the slice staged is not met" (8 failing runs on the shared compose Postgres), is resolved in Rework 2: the check exits 0 with its DB tests on a private loopback Postgres (see Validation, Rework 2, and Additional or Deviating Changes). The shared compose Postgres failed once more in this round for the same concurrency reason (retry 1 of 8, noted).

## Release Summary

19 tracked files changed in this round (the round-0 slice stays staged around them; 55 files differ from 5ce5a26 in all). Migration chain 0010 → 0012 → 0013, one head; 0013 is expand-only and its downgrade refuses while a `partner_nudges` row exists (recovery path in the revision); nothing auto-applies anywhere, and only localhost compose Postgres was touched. When `wp4b-pair-chat-api-r1` (0014) or `wp4-session-start-draw-r1` (0015) lands after this slice, that slice re-points onto 0013. Nothing is sent: the push sender stays the stub, no provider, camera, media or realtime I/O, no files under `apps/`, `infra/` or `scripts/spikes/`. Named follow-up kept: a `pact_completed` push message (research Alternative C).

Rework 2 changes 10 tracked files beside the tracking log (code: `app/notify/tick.py`, `jobs/tick.py`, `adapters/db/planning.py`, `http/nudges.py`; tests: `tests/app/test_notify_tick.py`, `tests/test_tick.py`; the regenerated contracts; `services/api/AGENTS.md`, `docs/DECISIONS.md`), all staged. No migration, grant, settings key, dependency or analytics event changes. The tick's `tick: reminders` log line now names a failed step (`tick: reminders <step> failed: <Class>`) and still prints the counts of the steps that ran, plus ` failures=<Class,...>` for skipped candidates: an operator reading the tick logs sees the new shape. `node scripts/check.mjs` exits 0 (rework run 2); a rerun against the shared compose Postgres in a quiet window remains open for whoever wants that exact environment.
