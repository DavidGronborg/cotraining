<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-session-start-draw-r1 | agent: implement:wp4-session-start-draw-r1 -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp4-session-start-draw-r1 | agent: implement:wp4-session-start-draw-r1 -->
# Changes: wp4-session-start-draw round 1 (integration onto main 5ce5a26, RT2)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp4-session-start-draw-r1-plan.md`
**Research:** `.rpi-tracking/research/2026-12-30/wp4-session-start-draw-r1-research.md`
**Implementation date:** 2026-12-30
**Cadence:** run-to-handoff (unattended, wf-wave; nobody could be asked)
**Repository:** cotraining, worktree `C:/dev/af-wt/wp4-session-start-draw-r1`, branch `run/wp4-session-start-draw-r1`, base main 5ce5a26. Verification command from the worktree's `CLAUDE.md` and the task: `node scripts/check.mjs` (= `--fast`).

## Summary

Round 1 integrates the round-0 slice (reviewed Complete) onto main 5ce5a26. The six files staged with conflict markers are resolved keep-both. Revision 0015 now revises 0012, `HEAD_REVISION` is 0015, and the 0015 downgrade test targets 0012 and checks that one of 0012's grants survives. The W12a union review's RT2 is fixed: the Start handler hands back the mode it wrote, so a drawn Start's product event records `camera`, and a body-less Start or a re-proof records `manual`. `EventProperties` is unchanged (`mode` and `reproof` only), so the event cannot carry a moment, `fire_at` or a count. Main's analytics test world was the one `CheckInService(...)` call without the now-required `random`, and it now passes the world's seeded source. Two RT2 tests were added. The contracts regenerate unchanged. `docs/DECISIONS.md` records round 1. No dependency, no `apps/`, `scripts/spikes/` or `infra/` edit, and no I/O beyond the local compose Postgres. **Verification is open:** `node scripts/check.mjs` did not exit 0 in 8 retries. Other runs on the shared compose Postgres kept colliding with its `tests/db/` step. Every other step is green, and the sampled DB failures pass alone (see Validation, Phase 5, and Blockers).

## Changes

### Added

- (none new this round; round 0's added files stay staged as they were)

### Modified

- `services/api/AGENTS.md` — conflict resolved: main's Overview paragraph ("then pact completion (W12a),") plus the slice's closing sentence on the Start draw and revision 0015.
- `services/api/cotraining/adapters/db/grants.py` — docstring conflict resolved: main's revision-0012 sentences, then the slice's revision-0015 sentences. The shared clause "``reports`` or ``blocks`` (round 4)." is written once. No grant data changed.
- `services/api/cotraining/app/checkin/commands.py` — both conflicts resolved (`analytics` and `random` parameters, then `_analytics`, `_random` and main's `_record`). RT2: `start()`'s handler sets `mode` in each branch, writes `check_in_mode=mode.value` and returns `((reproof, mode), event)`. The caller records `EventProperties(mode=mode, reproof=reproof)`. Docstring extended.
- `services/api/cotraining/app/ports.py` — conflict resolved: both TYPE_CHECKING imports (`MetricCounts`, `SecretInstant`).
- `services/api/cotraining/composition.py` — conflict resolved: `analytics=build_analytics(clock, settings)` with its comment, then `random=SystemRandom()`.
- `services/api/tests/db/support.py` — conflict resolved: `HEAD_REVISION = "0015"`.
- `services/api/alembic/versions/0015_snap_moments.py` — `down_revision = "0012"`. Docstring: "Revises: 0012", "revisions 0001 to 0012", and the parent and parallel-round sentence (0013 and 0014 also on 0012; the later lander re-points).
- `services/api/tests/db/test_snap_moments_migration.py` — downgrade test renamed `test_downgrade_to_0012_relabels_camera_and_drops_the_moments`. It downgrades to and asserts `0012`, and asserts `has_column_privilege('ct_jobs', 'pacts', 'status', 'UPDATE')` (one of 0012's grants) after the downgrade.
- `services/api/tests/app/test_checkin_analytics.py` — `AnalyticsWorld.wire` passes `random=self.random`. Added `_longest`, `test_a_drawn_start_records_camera_and_no_moment` and `test_a_reproof_of_a_drawn_session_records_manual`, and `UTC` imported.
- `docs/DECISIONS.md` — W12a wp4-session-start-draw section: decision 10 rewritten (0015 on 0012, the parallel rounds, the grants check), and decision 12 added for round 1 (keep-both resolution, RT2, required `random`, the VERIFY follow-up on later events).
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated from the merged app. Identical to the staged round-0 output, so no diff this round.

### Removed

- (none)

## Validation

### Phase 1: Resolve the staged conflicts

- `git grep -n -e '^<<<<<<<' -e '^=======$' -e '^>>>>>>>' -- services docs packages` before: hits only at AGENTS.md:5/7/9, grants.py:49/53/60, commands.py:315/317/319 and 326/336/338, ports.py:22/24/26, composition.py:169/172/174, support.py:41/43/45. These match the research exactly.
- Same grep after resolution, over the whole tree: exit 1 (no marker).
- `grep -c "then pact completion (W12a)" services/api/AGENTS.md` prints 1, on line 5, the same line as "Since W12a (`wp4-session-start-draw`".
- `grep -n HEAD_REVISION services/api/tests/db/support.py` gives only `41:HEAD_REVISION = "0015"`.

### Phase 2: Re-point 0015 onto 0012

- `grep -n "down_revision\|Revises"` gives `Revises: 0012` and `down_revision ... = "0012"`. 0013 and 0014 are referenced only in the docstring.
- `uv run pytest tests/db/test_snap_moments_migration.py tests/db/test_pact_completion_migration.py tests/db/test_migration_admin.py tests/db/test_grants.py -q`:
  - first run: failures with `setting the password of role ct_owner failed (SQLSTATE XX000)` and one `pg_authid_rolname_index` duplicate. A `ct_test_*` database of another run (`ct_test_31e7943f…`) existed, so this was a concurrent run.
  - **Retry 1:** waited until no `ct_test_*` database remained, then 47 passed.
- Negative control (downgrade): with lines 162-163 set back to `"0010"` by `sed`, `-k downgrade` fails with `assert False is True` at the 0012-grant check. Restored by `sed` to `"0012"`, and the diff was re-checked.

### Phase 3: RT2

- Characterisation: with Step 3.2 only, `uv run pytest tests/app/test_checkin_analytics.py -q` passed all 12 (the existing manual Start and re-proof tests are unchanged).
- Negative control: with the two RT2 tests added and the fix not yet applied, `-k drawn` gave 1 failed, 1 passed. `test_a_drawn_start_records_camera_and_no_moment` failed with `('session_started', {'mode': 'manual', 'reproof': False}) != ('session_started', {'mode': 'camera', 'reproof': False})`.
- With the fix: `uv run pytest tests/app/ tests/http tests/test_system_random.py -q` all passed, and `uv run mypy` printed "Success: no issues found in 280 source files". `uv run ruff check .` and `ruff format --check .` are clean.
- The first fix attempt returned a 3-tuple from the handler and broke `run_command`'s `(result, event)` contract (two `test_snap_moment_draw` failures). It was corrected to `((reproof, mode), event)`. A second mypy error (`CheckInMode(str | None)`) was removed by setting `mode` in each branch. Both were minor and fixed in the same step.

### Phase 4: Integration, contracts, record

- `git grep -n "CheckInService(" -- services/api`: composition.py:163, checkin_support.py:36, test_checkin_analytics.py:36, test_snap_moment_draw.py:166, test_checkin_events.py:57, http/conftest.py:54. All of them pass `random`.
- `git grep -n '"0010"\|"0012"\|"0015"'` over tests and alembic: only 0012's own parent (`0012...py:29`, `test_pact_completion_migration.py:33 BEFORE = "0010"`), 0015's `"0012"` and `HEAD_REVISION = "0015"`. No stale parent literal.
- `git grep -n MANUAL commands.py`: `MANUAL` (113) remains only as `_record`'s default for the later events, plus the Start's own manual branch (405). This matches Open Decision 1 (a).
- Other landed code: `adapters/db/metrics.py` (W12b admin metrics) counts by status and verdict and not by mode, so it is unaffected. `rescue.py`, `planning/commands.py` and `planning/tick.py` build `PlannedSessionRecord` with `planned_minutes` left at its `None` default. The export (`adapters/db/export.py`) does not list `planned_minutes`, already a named follow-up in decision 11. Nothing further broke.
- `npm ci` at the worktree root (locked install, no new dependency; the worktree had no `node_modules`). Then `node packages/contracts/scripts/generate.mjs` wrote both files with no diff against the staged ones, and `node packages/contracts/scripts/check-stale.mjs` printed "committed client is current and type-checks".
- `git diff -- docs/DECISIONS.md` changes only decision 10 and adds decision 12 inside the wp4-session-start-draw section.

### Phase 5: Project-wide validation

- `git add -A -- services packages docs` (staged, not committed). Then `node scripts/check.mjs` (= `--fast`), each run started only after no `ct_test_*` database was left in `cotraining-postgres-1`.
  - **Result: it did not exit 0 in 8 retries.** In every run every step before pytest passed: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy. pytest failed only in `tests/db/`.
  - Every failure was one of the concurrent-run class the task names: `setting the password of role ct_owner failed (SQLSTATE XX000)`, `duplicate key value violates unique constraint "pg_authid_rolname_index"` (a second `ct_owner` create) or `deadlock detected`. No failure was of any other kind.
  - Retry log:
    - retry 1: started at once; 230 failed or errored.
    - retry 2: 37 failed, 66 errors.
    - retry 3: 28 failed, 86 errors.
    - retries 4 and 5: 16/85 and 13/76.
    - retry 6: 123 failed or errored.
    - retry 7: started after 970 s with no test database; 2 failed, 6 errors, 2256 passed. The 8 failures were XX000 and one deadlock, after another run started.
    - retry 8: 54 failed, 107 errors, 2107 passed.
  - **Two caveats on that log.**
    - The session scratchpad is shared with sibling workflow agents. The logs of retries 1 to 5 were partly overwritten by another tree's run (they name `tests/db/test_notify_events.py`, which is wp7's and not in this tree). From retry 6 on, every log sits in a private subdirectory.
    - Retry 4 had moved to the background when its foreground call timed out, and retry 5 was started before 4 finished. So retries 4, 5 and 6 overlapped and partly collided with each other. This was the implementer's error; retries 7 and 8 ran alone.
  - Evidence that the failures are contention, not the slice:
    - the 8 tests that failed in retry 7 pass when run alone (`8 passed in 22.09s`);
    - the slice's own DB tests pass alone (`test_snap_moments_migration`, `test_pact_completion_migration`, `test_migration_admin`, `test_grants`: 47 passed);
    - the five tests that failed in retries 6, 7 and 8 alike are in `test_stats_*` and `test_trust_events`, which round 1 does not touch, and those from retry 7 pass alone.
  - The steps after pytest, which check.mjs skips once a step fails, were run one by one with check.mjs's own commands:
    - `pytest --ignore=tests/db`: exit 0.
    - `python -m tools.scan`: exit 0.
    - contracts `check-stale.mjs`: exit 0.
    - mobile lint and mobile typecheck: exit 0.
    - mobile test: 1488 passed and 1 failed, a jest timeout in `components/PactBand.test.tsx:46`. That file passes alone (42/42), and the slice changes nothing under `apps/`.
    - web lint, web typecheck, web test and web build: exit 0.

### Manual verification (pending human)

- The keep-both resolutions changed no line of either side, except the one de-duplicated grants clause. How to verify: compare each resolved hunk with main 5ce5a26 and the round-0 branch ea24027. The seal reads `rebased` only where the slice's lines arrived intact. Status: **pending human verification**. Expect `grants.py` to read as an integration edit, because the slice's line "``reports`` or ``blocks`` (round 4). The snap moments (revision 0015, W12a" is now "The snap moments (revision 0015, W12a".
- The DECISIONS round-1 record reads correctly, and the later-event follow-up is acceptable. How to verify: David reads W12a wp4-session-start-draw decisions 10 and 12. Status: **pending human verification**.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.0 | `[x]` | marker grep: only the six files, at the researched lines |
| Step 1.1 | `[x]` | services/api/AGENTS.md |
| Step 1.2 | `[x]` | adapters/db/grants.py (shared clause once) |
| Step 1.3 | `[x]` | commands.py, parameters |
| Step 1.4 | `[x]` | commands.py, attributes then `_record` |
| Step 1.5 | `[x]` | app/ports.py |
| Step 1.6 | `[x]` | composition.py |
| Step 1.7 | `[x]` | tests/db/support.py `HEAD_REVISION = "0015"` |
| Step 1.8 | `[x]` | marker grep exits 1 |
| Step 2.1 | `[x]` | 0015_snap_moments.py `down_revision = "0012"`, docstring |
| Step 2.2 | `[x]` | test_snap_moments_migration.py downgrade to 0012 plus the 0012-grant assertion; negative control recorded |
| Step 3.1 | `[x]` | commands.py `start()` returns and records the written mode |
| Step 3.2 | `[x]` | test_checkin_analytics.py `random=self.random` |
| Step 3.3 | `[x]` | two RT2 tests; negative control recorded |
| Step 4.1 | `[x]` | three greps plus the landed-code check; no further break |
| Step 4.2 | `[x]` | contracts regenerated (no diff), stale check passes |
| Step 4.3 | `[x]` | DECISIONS decision 10 rewritten, decision 12 added |
| Step 5.1 | `[?]` | staged; `node scripts/check.mjs` did not exit 0 in 8 retries: concurrent-run DB failures only (see Phase 5 and Blockers) |
| Step 5.2 | `[x]` | the two minor fixes in Phase 3 |
| Step 5.3 | `[x]` | nothing beyond minor |

## Additional or Deviating Changes

- The handler returns `((reproof, mode), event)`, not `reproof, mode, event` as Step 3.1 worded it.
  - Reason: `run_command` (`app/events.py:128`) takes a handler that returns `(result, event)`. A 3-tuple broke it.
  - Trace: Step 3.1.
- `mode` is set in each branch of `start()` and used for `check_in_mode=mode.value`, instead of `CheckInMode(updated.check_in_mode)`.
  - Reason: `check_in_mode` is `str | None`, which mypy refuses. Using the local value is the same mode with no conversion.
  - Trace: Step 3.1.
- The RT2 tests use a local `_longest` helper, the `_planned` expression of `test_snap_moment_draw.py`, and move the clock by `snap_min_gap_minutes` before the re-proof, as that file's re-proof test does.
  - Reason: this mirrors the existing test exactly.
  - Trace: Step 3.3.
- `npm ci` at the worktree root.
  - Reason: the worktree had no `node_modules`, and both the contracts generator and `scripts/check.mjs` need the locked install. No dependency was added and `package-lock.json` is unchanged.
  - Trace: Step 4.2 and Step 5.1.
- The 0012-grant check uses `has_column_privilege('ct_jobs', 'pacts', 'status', 'UPDATE')`.
  - Reason: 0012 grants column-level UPDATE on `pacts`, and `status` is one of its seven columns.
  - Trace: Step 2.2.

## Blockers

- **Environment, not the slice:** `node scripts/check.mjs` did not exit 0 within the task's 8 retries. Other workflows' runs on the shared compose Postgres kept colliding with it in `tests/db/` (XX000 on `ct_owner`, a duplicate role, a deadlock). Everything else is green, and each sampled DB failure passes alone (Phase 5).
  - Options: (a) run `node scripts/check.mjs` once in a window when no other wave runs DB tests, for example after W12e-g's sibling rounds finish, before the review seal or the land; (b) accept the per-step evidence above.
  - Recommended: (a). The verification command is the gate, and one quiet run settles it.

## Release Summary

- Files changed in round 1: 11 (6 conflict resolutions, the 0015 migration, 2 tests, DECISIONS). The contracts were regenerated with no diff.
- No new migration this round: 0015's parent moves from 0010 to 0012, and 0015 stays expand-only with its stated reversal (downgrade relabels `camera` to `manual` and drops `snap_moments` and `planned_minutes`). Before the WP4 gate every such row is synthetic.
- Migration order for the landing session: 0013 (`wp7-triggers-nudges-r1`) and 0014 (`wp4b-pair-chat-api-r1`) also revise 0012. Whichever of the three lands later must re-point its `down_revision` and `HEAD_REVISION`, or alembic has several heads.
- Behaviour change: the `session_started` product event now says `camera` for a drawn Start. It never carries a moment, `fire_at` or a count. Later events of a drawn session still say `manual` (DECISIONS W12a decision 12, VERIFY David).
- Nothing deploys, pushes, schedules or captures (D6). No commit was made; the main session owns it, and a merge on this repository is David's.
