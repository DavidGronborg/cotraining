<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: implement:wp5-miss-rescue-weekclose -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: implement:wp5-miss-rescue-weekclose -->
# Changes: wp5-miss-rescue-weekclose (E5-4 to E5-6, AC-5.5 to AC-5.8)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp5-miss-rescue-weekclose-plan.md`
**Implementation date:** 2026-12-30
**Cadence:** run-to-handoff (unattended, STAGE-INPUT autonomy `pause` applies to gates, not to plan phases)

Worktree `C:/dev/af-wt/wp5-miss-rescue-weekclose` (repository cotraining, branch `run/wp5-miss-rescue-weekclose`, base `ea24027`). Its `CLAUDE.md` governs: verification `node scripts/check.mjs`. No Agent tool was available; every step ran in this context. Skill texts loaded from the platform's `.claude/skills/`: rpi-implement v1.0.4 `fc18a1a671ed`, rpi-conventions v1.1.13 `67c025802547`, fabrik-data v1.0.1 `960379dedae6`, each equal to `SKILLS.lock.json`. fabrik-data ran because the slice adds revision 0012 (grants only: no table, column or data change; no backfill; reversal is the downgrade's REVOKEs).

## Summary

The manual loop (W7 `wp5-manual-checkin-api`, W7c `wp5-rescue-api`, the tick) already delivers automatic miss detection, the rescue window rules and week close with their events and projections; the delivered list is DECISIONS "W12a decisions" item 1. Two gaps in "week close run by the tick" are closed. (1) A check-in tick candidate whose command raises anything but the refusal is now rolled back, counted by class (`CheckInTick.take_failures()`, ` failures=` on the tick's log line) and skipped, so one bad row no longer stops a step. (2) Pacts now complete: the tick runs `PactService.complete_ended()` after week close each beat, completing an ended active pact only once every week row is terminal (refusal `weeks_open` otherwise), so the last week keeps its streak and forfeit entries, with per-pact isolation; revision 0012 grants `ct_jobs` the `pacts` and `pact_members` columns that needs, and `HEAD_REVISION` is `0012`. Snap misses, `week_closed`/`rescue_expiring` notifications and the pause freeze are named follow-ups.

## Changes

### Added

- `services/api/alembic/versions/0012_pact_completion_grants.py` — revision 0012, `down_revision` 0010: `ct_jobs` SELECT on eight more `pacts` columns, UPDATE on the seven columns the pact machine writes, SELECT `pact_members (joined_at, signed_at)`; downgrade revokes exactly these; literals, no `cotraining` import
- `services/api/tests/db/test_pact_completion_migration.py` — head equals `HEAD_REVISION`; `ct_jobs` holds the 0012 privileges; downgrade to 0010 revokes them and keeps 0005/0006's grants; upgrade restores them

### Modified

- `services/api/cotraining/app/checkin/tick.py` — `_attempt` isolates any other exception per candidate and records its class; `take_failures()`; class and module docstrings
- `services/api/cotraining/app/pact/model.py` — `PactHandlerCode.WEEKS_OPEN`; frozen dataclass `DueReport(done, failures)`
- `services/api/cotraining/app/pact/commands.py` — `_weeks_closed` guard; `_due(..., guard=)` awaited under the pact row lock; `complete_ended()` (guarded, isolated, `DueReport`); `complete_due()` returns `complete_ended().done`; section comment
- `services/api/cotraining/composition.py` — `build_pact_tick(settings)`: `PactService` as `ct_jobs`, or `None` without a database
- `services/api/cotraining/jobs/tick.py` — `_complete` step after check-in, before retention; `pacts` keyword on `beat_loop` and `run_tick`; `main` wires `build_pact_tick`; `_check_in` drains `take_failures()` on every path and appends ` failures=`; module docstring (W12a paragraph, beat order)
- `services/api/cotraining/adapters/db/grants.py` — `ct_jobs` on `pacts`: SELECT all fourteen columns, UPDATE seven; on `pact_members`: SELECT all six; module docstring sentence for 0012
- `services/api/tests/db/support.py` — `HEAD_REVISION = "0012"`
- `services/api/tests/app/test_checkin_tick.py` — `test_a_candidate_that_raises_is_skipped_and_counted_by_class`; `test_the_pact_completes_only_after_its_last_week_closes`; import `PlannedSessionRecord`
- `services/api/tests/app/test_rescue_tick.py` — `test_completion_waits_for_the_last_weeks_rescue_window`
- `services/api/tests/app/test_pact_commands.py` — `test_complete_due_waits_while_a_week_is_open`; `test_complete_ended_skips_a_failing_pact_and_counts_it`; import `PactRecord`
- `services/api/tests/test_tick.py` — `_CheckIn` fake gains `take_failures()`; `main` wiring test carries `pacts`; six new tests (beat order, class-only failure logging, failures drained on a failed step, `run_tick` with only completion, `build_pact_tick` None / `PactService`); module docstring
- `services/api/tests/db/test_checkin_events.py` — `CheckInRig.pact_tick` (`PactService` over the `ct_jobs` engine); `test_completion_as_ct_jobs_writes_one_event_and_its_fact`; `test_completion_as_ct_jobs_waits_for_a_locked_week`; module docstring
- `services/api/tests/db/test_planning_migration.py` — added step 3.6 (not in the plan's file list): `test_ct_jobs_reads_only_what_the_tick_needs` no longer expects `ct_jobs` to be refused `pacts.created_by` and `pact_members.joined_at` at head, which 0012 grants; it asserts the read and keeps the `users.email` and outbox refusals (see Deviations)
- `docs/DECISIONS.md` — new section "W12a decisions (slice wp5-miss-rescue-weekclose, 2026-12-30)", seven decisions, before "David's decisions"; no earlier section edited
- `services/api/AGENTS.md` — Overview tick steps, `cotraining.jobs` bullet (`build_pact_tick`, beat order), Pact commands (`complete_ended`, `weeks_open`, `expire_pauses` unwired), Check-in (isolation sentence)

### Removed

- none

## Validation

### Phase 0: Characterisation (untouched tree)

- `uv sync --project services/api` — pass
- `uv run pytest tests/app/test_checkin_tick.py tests/app/test_rescue_tick.py tests/app/test_rescue_properties.py tests/app/test_pact_commands.py tests/app/test_stats_projection.py tests/test_tick.py tests/http/test_pact_routes.py` — pass (144 passed)
- `uv run pytest tests/db/test_checkin_events.py tests/db/test_pact_events.py tests/db/test_grants.py tests/db/test_rescue_migration.py` — first two runs errored with `role "ct_owner" cannot be dropped because some objects depend on it` (a concurrent run on the shared compose Postgres); third run pass (47 passed)

### Phase 1: Isolation

- `uv run pytest tests/app/test_checkin_tick.py -k raises` — pass
- Negative control: `except Exception` removed from `_attempt` → red (`RuntimeError: synthetic fault` escapes `mark_missed`); edit re-applied → green

### Phase 2: Completion

- `uv run mypy` — pass
- `uv run pytest tests/app/test_pact_commands.py tests/app/test_rescue_tick.py tests/app/test_checkin_tick.py -k complet` — pass
- `uv run pytest tests/test_tick.py` — pass (36 passed)
- Negative control: `guard=_weeks_closed` dropped → red in `test_the_pact_completes_only_after_its_last_week_closes`, `test_completion_waits_for_the_last_weeks_rescue_window`, `test_complete_due_waits_while_a_week_is_open`; restored → green

### Phase 3: Revision 0012

- `uv run pytest tests/db/test_pact_completion_migration.py tests/db/test_grants.py tests/db/test_checkin_events.py tests/db/test_pact_events.py` — three runs errored with `setting the password of role ct_owner failed (SQLSTATE XX000)` while another run's `ct_test_*` database existed (concurrent, per the task note); after polling until no `ct_test_*` database remained: pass (46 passed)
- `uv run pytest tests/test_alembic_revisions.py` — pass
- `git grep '"0012"' -- services/api/tests` — only `tests/db/support.py` (`HEAD_REVISION`)
- Negative control: the `pact_members` GRANT line removed from 0012 → red in `test_grant_matrix_matches_database` and `test_completion_as_ct_jobs_writes_one_event_and_its_fact`; line restored → green. `test_completion_as_ct_jobs_waits_for_a_locked_week` stays green under that control, as expected: the `weeks_open` guard refuses before the members are read.

### Phase 4: Docs

- `grep -n "W12a decisions (slice wp5-miss-rescue-weekclose" docs/DECISIONS.md` — line 899
- `grep -n "does not call them yet" services/api/AGENTS.md` — no match

### Phase 5: Project-wide validation

- `uv run ruff check` — pass (after the Step 5.3 fixes below)
- `uv run ruff format --check` — pass (after `ruff format` on `tests/test_tick.py`)
- `uv run mypy` — pass (252 source files)
- `uv run python -m tools.scan` — pass (`scan: clean`)
- `uv run pytest -m "not db"` — pass (1875 passed)
- `npm ci` — installed (worktree had no `node_modules`; CLAUDE.md install step)
- `git add -- <the slice files>` (staging only, no commit)
- `node scripts/check.mjs` (slice staged, `tests/db/test_planning_migration.py` included) — **did not reach exit 0 in six attempts; every failing test in each attempt was a collision on the shared compose Postgres** (other wave slices' DB runs; roles are cluster-wide): `setting the password of role ct_owner failed (SQLSTATE XX000)`, `role "ct_owner" cannot be dropped ... 27 objects in database ct_test_<other run>`, `duplicate key ... (rolname)=(ct_owner)`. Each attempt waited until no `ct_test_*` database existed before it started; another run began during the 6-minute pytest step every time.
  - Every other step passes: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, scan, contracts, mobile lint, mobile typecheck, mobile test (92 suites, 1433 tests), web lint, web typecheck, web test, web build (`--keep-going` runs 4 and 5). In run 4 one mobile test (`components/PactBand.test.tsx`, StreakChip) hit jest's 5 s timeout under load; it passes alone (42/42) and in run 5. This slice does not touch `apps/`.
  - pytest, split: `pytest -m "not db"` 1875 passed. `pytest tests/db` on a quiet server: 276 passed, 1 failed (`test_planning_migration.py::test_ct_jobs_reads_only_what_the_tick_needs`, real, fixed as added Step 3.6, then `test_planning_migration.py` + `test_pact_completion_migration.py` 12 passed). Run 5's 14 failing or erroring tests, rerun on a quiet server: 14 passed. Run 5 overall: 2138 passed, 9 failed, 5 errors, all 14 XX000.
  - Recommendation: the integrator reruns `node scripts/check.mjs` once no other slice is running DB tests (no `ct_test_*` database in `cotraining-postgres-1`). If it is not green, that is a fact to bring to review.

### Manual verification (pending human)

- The DECISIONS section states the delivered matrix, the pause gap and the follow-ups accurately — How to verify: read "W12a decisions (slice wp5-miss-rescue-weekclose, 2026-12-30)" against research §Evidence — Status: **pending human verification**
- The hosted completion step is not live until David applies revision 0012 — How to verify: David's migration step on the hosted database (not this slice's action) — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | 144 app + 47 db passed on the untouched tree (db after two concurrent-run reruns) |
| Step 1.1 | `[x]` | `app/checkin/tick.py` `_attempt` |
| Step 1.2 | `[x]` | `take_failures()`, class docstring |
| Step 1.3 | `[x]` | module docstring paragraph |
| Step 1.4 | `[x]` | `tests/app/test_checkin_tick.py`; fault injected on `update_session_progress` (see Deviations) |
| Step 2.1 | `[x]` | `app/pact/model.py` |
| Step 2.2 | `[x]` | `_due(..., guard=)` |
| Step 2.3 | `[x]` | `_weeks_closed` |
| Step 2.4 | `[x]` | `complete_ended`, `complete_due`, section comment |
| Step 2.5 | `[x]` | `composition.build_pact_tick` |
| Step 2.6 | `[x]` | `tests/app/test_pact_commands.py` (a) on `CheckInWorld`, (b) on `PactWorld` |
| Step 2.7 | `[x]` | `tests/app/test_checkin_tick.py` |
| Step 2.8 | `[x]` | `tests/app/test_rescue_tick.py` |
| Step 2.9 | `[x]` | `jobs/tick.py` |
| Step 2.10 | `[x]` | `tests/test_tick.py` |
| Step 3.1 | `[x]` | `alembic/versions/0012_pact_completion_grants.py` |
| Step 3.2 | `[x]` | `adapters/db/grants.py` |
| Step 3.3 | `[x]` | `tests/db/support.py` |
| Step 3.4 | `[x]` | `tests/db/test_pact_completion_migration.py` |
| Step 3.5 | `[x]` | `tests/db/test_checkin_events.py` |
| Step 3.6 (added) | `[x]` | `tests/db/test_planning_migration.py`, see Additional or Deviating Changes |
| Step 4.1 | `[x]` | `docs/DECISIONS.md` |
| Step 4.2 | `[x]` | `services/api/AGENTS.md` |
| Step 5.1 | `[x]` | see Phase 5 |
| Step 5.2 | `[x]` | three negative controls red then green, restored by re-applying the edit |
| Step 5.3 | `[x]` | two S608 (f-string SQL) in 0012 and one E501 fixed; `ruff format` on `tests/test_tick.py` |
| Step 5.4 | `[x]` | nothing beyond minor: no blocker |

## Additional or Deviating Changes

- Step 1.4 injects the fault on the planning store's `update_session_progress` for the first candidate's session id, not on `lock_week`, and uses one pair with two candidates (A's Monday, B's Tuesday at Tuesday's day end) rather than two pacts.
  - Reason: both candidates share one week, so a `lock_week` fault cannot fail one candidate alone; `world.pair()` twice would reuse the same synthetic users.
  - Trace: Step 1.4
- Step 2.6 (a) builds its own `CheckInWorld` (a `PactService` over a planning store) and flips the locked week to `failed` in the store.
  - Reason: the plan's fallback ("use `PlanningWorld` if `PactWorld` cannot reach the store"); `PactWorld`'s unit of work has an empty planning store.
  - Trace: Step 2.6
- Step 2.10 adds `test_a_failed_check_in_step_still_drains_the_candidate_failures`, beyond the five named tests.
  - Reason: Step 2.9 requires the failure list to be drained on the failed path too; this proves it.
  - Trace: Step 2.9, 2.10
- Step 3.1 writes the GRANT and REVOKE statements as plain string literals rather than f-strings over shared column constants.
  - Reason: ruff S608 flags f-string SQL; the plan asked for literals anyway.
  - Trace: Step 3.1, 5.3
- `PactHandlerCode.WEEKS_OPEN`'s comment is shortened ("once all its weeks have closed") for E501.
  - Reason: line length 100.
  - Trace: Step 2.1, 5.3
- Step 3.5's first test uses `rig.two_week_pair()` on a fresh database per test, so no `_flush_due` is needed (the rig's `fresh_db` is function-scoped).
  - Reason: the plan's flush applies to `tests/db/test_pact_events.py`'s module-scoped database only.
  - Trace: Step 3.5
- Step 3.6 (added): `services/api/tests/db/test_planning_migration.py::test_ct_jobs_reads_only_what_the_tick_needs` amended.
  - Reason: the first quiet full `tests/db` run (276 passed, 1 failed) failed it with `DID NOT RAISE DBAPIError`. It pinned at head that `ct_jobs` cannot read `pacts.created_by` and `pact_members.joined_at`, which revision 0012 grants by design (plan Step 3.1). The plan's file list missed it. The fix follows the 0006 precedent comment already in that test: it now asserts `ct_jobs` reads `created_by` and keeps the `users.email` and `notification_outbox.created_at` refusals. That 0012 alone grants these columns is pinned by `tests/db/test_pact_completion_migration.py`'s downgrade test. For review: this is a least-privilege test the slice narrows on purpose, not a test edited to make an unrelated failure pass.
  - Trace: Step 3.1, 5.4
- The W4 handoff note pointer listed under `docs/DECISIONS.md` in the file list is carried as text in decision 3 ("closes the `complete_due` part of W4 handoff 14"); handoff 14 itself is not edited, as Step 4.1 says.
  - Trace: Step 4.1

## Blockers

None in the code. The verification's literal bar (`node scripts/check.mjs` exits 0) was not met, because of shared-Postgres contention outside this slice; see Validation, Phase 5. Options: (a) the integrator reruns check.mjs while no other DB run is active (recommended); (b) accept the split evidence above.

## Release Summary

17 files (2 added, 15 modified) in `services/api/` and `docs/`, staged, not committed. Revision 0012 is grants only (expand; reversal = its downgrade, proven by `tests/db/test_pact_completion_migration.py`); `down_revision` is 0010 in this tree and the landing order re-points it to the revision landed before it (0011 and 0013 to 0016 are reserved by parallel slices); `HEAD_REVISION` follows the last landed. Merge conflicts to expect with parallel slices: `adapters/db/grants.py`, `tests/db/support.py`, `docs/DECISIONS.md`, `services/api/AGENTS.md`, `jobs/tick.py`. Hosted: until David's migration step applies 0012, the hosted tick's completion step logs `tick: pacts completed=0 failures=<DB error class>` per due pact and changes nothing; no deploy, az, gh or eas call was made and no remote exists. No new dependency. No outbox trigger added. DB tests share the compose Postgres: SQLSTATE XX000 on `ct_owner` or "role ct_owner cannot be dropped" is a concurrent run, not this slice.
