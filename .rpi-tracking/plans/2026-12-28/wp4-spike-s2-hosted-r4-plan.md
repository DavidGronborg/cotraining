<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-spike-s2-hosted-r4 | agent: plan:wp4-spike-s2-hosted-r4 -->
# Implementation Plan: Spike S-2 rework round 4 (fix the round-3 review)

**Research:** `.rpi-tracking/research/2026-12-28/wp4-spike-s2-hosted-r4-research.md`
**Date:** 2026-12-28
**Task kind:** change - STAGE-INPUT `taskKind`; a rework round of a spike harness, the findings are residuals of earlier rounds' fixes
Recurrence verdict: DOWN - the class "a fix tested on synthetic input of a shape the real system does not produce" goes down because every fix in this round is pinned by a test fed the real shape (a Pulling line then a Failed line for the same execution, a press that lands several event-loop turns after the az call returns, a burst and a churn that reach the caps), each with a negative control that fails when the fixed line is removed, and the bound and the grace figures are tied to the runbook text by tests so neither copy can drift.

Unattended run (rpi-conventions "Running unattended"): nobody was asked; every choice below is logged under Open Decisions with its recommendation, and the implementer records them in the slice's DECISIONS section as rework round 4. The Agent tool is not available to this role; the planning was done in this context.

## Overview

Fix the five open findings of `.rpi-tracking/reviews/2026-12-28/wp4-spike-s2-hosted-r3-review.md` (F-M2/RT19, F-m2/RT20, F-m3/RT24, F-m4/RT25, F-m5/RT32) and harden task item (a), the Ctrl-C during an az call, in `scripts/spikes/s2/`, `docs/spikes/S-2.md` and the slice's DECISIONS section, keeping every fix of rounds 1 to 3.

## Objectives

### User Requirements

- (a) "a Ctrl-C during a synchronous az call in a jobs trial ... make an interrupted trial read interrupted whatever the az exit ..., exclude it from job-moment-lead, and test a press during an az call, not only during a sleep" — Source: STAGE-INPUT `task`, Majors (a). Research Q1: already fixed by round 3 (`measure.mjs:404-416`, test `s2.test.mjs:860-905`, review "Re-review 2, F-M1, fixed"); this round adds the late-press test and documents the grace (RT32).
- (b) RT19: count only completed pulls; record failed pulls as their own kind; a window of failed pulls alone reads fail or not-measured, never pass; keep failed-pull rows (unparsed reachable) or correct the docstring — Source: STAGE-INPUT `task`, Majors (b); review F-M2.
- RT20: the trial match and cleanup take only this trial's execution, or the runbook states the precondition and the script refuses when an unexpected execution appears — Source: STAGE-INPUT `task`, Minors; review F-m2.
- RT24: tests that reach `MAX_KEPT_EXECUTIONS` and `MAX_KEPT_LISTS` and fail with the caps removed — Source: STAGE-INPUT `task`; review F-m3.
- RT25: one exported bound constant used by the test and quoted by the runbook, tied by a test — Source: STAGE-INPUT `task`; review F-m4.
- RT32: the runbook states the 250 ms grace and its effect — Source: STAGE-INPUT `task`; review F-m5.
- Record the round in the slice's W8 decisions section as rework round 4 — Source: STAGE-INPUT `task`.
- Rerun every earlier round's negative controls and list them in the changes log — Source: STAGE-INPUT `task`.
- Bounds: no deploy, no az, gh or eas call, no cloud or network call, no git remote; synthetic only; no secrets; no camera, media or push code; the spike flag stays off; no edit of `apps/` or `packages/` — Source: STAGE-INPUT `task` (D6).

### Derived Objectives

- RT29 and RT31 (under-count when pulled and Pulling-only lines mix) close as a side effect of counting `pulled` rows only — Derived from: research §Selected Approach Q2.
- The allowance row reports `failedPulls` and `startedPulls` beside `pulls`, so failures stay visible in a mixed window — Derived from: research Q2.
- Cleanup logs an execution in the trial window that is neither this trial's match, one of its early starts, nor an earlier trial's match, as `extra execution in the trial window`, and still stops it — Derived from: research Q3 (ii).

## Root Cause and Fix

N/A - change: a rework round of new spike code. For the record, F-M2's cause is `lib.mjs:526-527`: `jobPulls` keeps `pulling` rows and `pulls` falls back to the pulling count, so a failed attempt's own `Pulling image` line counts as a pull; the fix counts `pulled` rows only.

## Context

### Files this plan touches

- `scripts/spikes/s2/lib.mjs` — modify: `parsePullRows` docstring (`:286-290`), `pullsVerdicts` (`:521-575`) count, note and row fields.
- `scripts/spikes/s2/measure.mjs` — modify: export `RAW_TRIAL_KB` and `RAW_BOUND_KB` beside `MAX_KEPT_*` (`:78-83`); a pre-trial-1 running-execution refusal in `jobs` (after `requireMinZero(target)`, `:~347`); `cleanupTrial` (`:486-518`) takes `used` and logs extra executions.
- `scripts/spikes/s2/s2.test.mjs` — modify: the failed-pull test (`:155-179`) to the real shape; new RT19, late-press, cap, bound-tie, grace-tie, pre-trial-refusal and extra-execution tests; `fakeAz` (`:543-630`) gains options `burst`, `churn`, `runningBefore`, `foreign`; `RAW_BOUND_BYTES` (`:781`) from the exported constant.
- `docs/spikes/S-2.md` — modify: precondition 4 (`:38`), step 8's allowance sentence (`:53`), "If a step fails" (`:60`), the bound sentence (`:103`).
- `docs/DECISIONS.md` — modify: the slice's section `## W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)` (`:691-735`): add item 17 "Rework round 4"; amend item 16's F-m1 sentence (`:734`).
- `.rpi-tracking/changes/2026-12-28/wp4-spike-s2-hosted-r4-changes.md` — add (Implement's output; the negative-control table lives here).
- `scripts/spikes/s2/samples/*.json` — read-only; no sample changes (every pull sample is Pulling plus Pulled pairs, so `pulled`-only counting keeps their counts; the jobs results samples carry no pulls row).
- `.rpi-tracking/changes/2026-12-27/wp4-spike-s2-hosted-changes.md`, `.rpi-tracking/changes/2026-12-27/wp4-spike-s2-hosted-r2-changes.md`, `.rpi-tracking/changes/2026-12-28/wp4-spike-s2-hosted-r3-changes.md` — read-only: the list of earlier controls (r3 log table at `:116-166`, 38 runs).
- `services/api/`, `infra/` — read-only: their controls (R1-a, R1-b, R1 F-m2, R2-a, R2-h) are rerun, nothing is edited.

### Standards to follow

- `C:/dev/af-wt/wp4-spike-s2-hosted-r4/CLAUDE.md` — install (`uv sync --project services/api`, `npm ci`), verify with `node scripts/check.mjs`; offline installs only.
- `AGENTS.md`, `infra/AGENTS.md`, `services/api/AGENTS.md` — file ownership and the flag rule.
- `docs/DECISIONS.md` slice-section convention: numbered items, "Each choice was made unattended and may be overturned by David."
- Negative-control discipline from rounds 2 and 3: patch by exact string on LF-folded text in a scratch script outside the worktree, refuse a no-op patch, run the check, restore with `git -C <worktree> checkout -- <file>` (this round's edits staged first), confirm `git diff --name-only` empty.
- Memory note "Worktree LF, main CRLF": a test that reads `docs/spikes/S-2.md` folds `\r\n` before matching.

### External dependencies

- None new. Node's built-in `node:test`; Python `uv`/pytest for the rerun of the API controls; the Bicep CLI for `infra/verify.mjs`.

## Adjacent Code

- `lib.mjs:263-264` `PULL_LINE`, `FAILED_PULL` — the query's own filter and the failed shape; unchanged, so `unparsed` stays reachable (review "F-m1, fixed as asked").
- `lib.mjs:226-231` `matchTrial` — unchanged: the match already excludes `used`; the runbook precondition plus the pre-run refusal cover a foreign trigger (research Q3; Alternative D rejects a marker, none is observable).
- `measure.mjs:288-304` `pendingInterrupt`, `INTERRUPT_GRACE_MS` — unchanged in value; tied to the runbook by a test.
- `measure.mjs:803-826` `azRunnerAsync` — unchanged; making every az call async is rejected (research Alternative A: widening).
- `measure.mjs` `executionSummary` (`:440-470`) — unchanged code; the cap tests exercise its two cap lines.
- `measure.mjs` `pulls` command and `pullQuery` — unchanged; the query already returns failed rows.

## Simplest Version Considered

The smallest change: delete the `pulling` fallback in `pullsVerdicts`, add two runbook sentences (precondition and grace), two cap tests and one exported constant. This plan adds to it: (1) the pre-run refusal and the extra-execution log, because the task offers "the script refuses when an unexpected execution appears" as the alternative to ownership and a sentence alone enforces nothing; (2) `failedPulls`/`startedPulls` on the allowance row and the note naming counts, because a not-measured row with failed pulls must say why; (3) a late-press test, because the review's closing lesson is that each fix be tested on the real timing shape, and the existing test fires one turn later only.

## Implementation Checklist

### [ ] Phase 1: RT19 — count completed pulls only (lib.mjs)

<!-- parallelizable: true -->

- [ ] Step 1.1: In `scripts/spikes/s2/lib.mjs` `pullsVerdicts` (`:526-527`), replace the two lines with `const jobRows = list.filter((e) => e.job && measured.has(e.job));`, `const pulls = jobRows.filter((e) => e.kind === 'pulled').length;`, `const startedPulls = jobRows.filter((e) => e.kind === 'pulling').length;`, `const failedPulls = jobRows.filter((e) => e.kind === 'failed').length;`. Set `noJobPulls = pulls === 0` (`:545`). Update the comment above to say only a completed pull (`pulled`) counts; a `pulling` row is an attempt's start and a `failed` row its failure (review F-M2).
  - Why: research §Selected Approach Q2; user requirement (b).
  - Success: a window whose measured-job rows are Pulling plus Failed reads `pull-allowance` `not-measured`, `pulls 0`; a Pulling, Failed, Pulling, Pulled execution reads `pulls 1`.
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 1.2: In the same function's note logic (`:547-553`): when `executions` is a number and `pulls === 0`, the note reads `no completed pull of a measured job (<jobs>) in the window (<failedPulls> failed, <startedPulls> started): pulls per execution not measured`, keeping the substring `no pull row of a measured job` out and changing the RT2 test's regex (Step 3.1) to `/no completed pull of a measured job/`. Add `failedPulls` and `startedPulls` to the allowance row's extra fields beside `pulls`.
  - Why: research Q2 (note names the counts; failures visible in a mixed window).
  - Success: the row carries `failedPulls` and `startedPulls`; the note names both counts.
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 1.3: Correct the `parsePullRows` docstring (`:286-290`): kinds `failed|pulled|pulling|unparsed`; every row whose line contains `pull` is kept; only `pulled` rows of a measured job count as pulls in `pullsVerdicts`; a `pulling` row is an attempt's start, never a completed pull.
  - Why: user requirement (b) minor ("or the docstring is corrected"); research Q2.
  - Success: the docstring states the new rule; no code change in `parsePullRows`.
  - Validation: `(manual verification)` — read the docstring.

### [ ] Phase 2: RT20, RT25 — harness edits (measure.mjs)

<!-- parallelizable: true -->

- [ ] Step 2.1: In `scripts/spikes/s2/measure.mjs` beside `MAX_KEPT_EXECUTIONS` (`:83`), add `export const RAW_TRIAL_KB = 13;` and `export const RAW_BOUND_KB = 660;` with a comment that `docs/spikes/S-2.md` quotes both and a test ties them (review F-m4).
  - Why: research Q5; user requirement RT25.
  - Success: both constants exported.
  - Validation: `node -e "import('./scripts/spikes/s2/measure.mjs').then(m=>console.log(m.RAW_TRIAL_KB,m.RAW_BOUND_KB))"` prints `13 660`.
- [ ] Step 2.2: In `jobs` (`measure.mjs`, after `requireMinZero(target)` and before `interruption(...)`), list the job's executions once (`parseExecutions(az(listArgs, { record: false }))`) and, when any has a status in `RUNNING`, throw `Error("<app> has running execution(s) <names> before trial 1: another trigger of the job is active (docs/spikes/S-2.md, precondition 4): refusing")`, as `requireMinZero` refuses. No message is put and no results file is written. Move the `listArgs` declaration above the check.
  - Why: research Q3 (ii), Open Decision 1; user requirement RT20 ("the script refuses when an unexpected execution appears").
  - Success: with a running execution before the run, `jobs` exits nonzero, logs the refusal naming the execution, and makes no `storage message put` call.
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 2.3: In `cleanupTrial` (`measure.mjs:486-518`), take `used` (pass it from `jobs`), and for each running execution in the window that is not `trial.execution`, not in `trial.earlyStarts` and not in `used`, log `s2: CLEANUP extra execution in the trial window: <name> (another trigger of the job? docs/spikes/S-2.md precondition 4); stopping it`. Stopping behaviour is unchanged. Update the docstring.
  - Why: research Q3 (ii); a foreign trigger becomes visible in the log.
  - Success: a fake foreign running execution in a trial window yields the log line and a stop call; the 50-trial size test (cooldown 0) logs no extra line (earlier trials' matches are in `used`).
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`

### [ ] Phase 3: Tests (s2.test.mjs)

<!-- parallelizable: false -->

- [ ] Step 3.1: Rewrite `a failed pull is its own kind, counted in pull-time, never a pull` (`s2.test.mjs:155-179`) to the real shape: each failed line is preceded by `Pulling image "ghcr.io/synthetic-owner/cotraining-moment:sha-1a2b3c4"` for the same execution. Assert kinds, `pull-time` `failed` count, `pull-allowance` `not-measured` with `pulls 0`, `failedPulls` and `startedPulls` as expected, the note matching `/no completed pull of a measured job .*failed, .*started/`, and the mixed-window equality with `pull-rows.json` kept. Update `negative control: no measured-job pull row never lets the allowance pass` (`:495-510`) regex to the new note.
  - Why: user requirement (b); review F-M2 and closing note ("test each fix on the real log shape").
  - Success: test passes; fails with the pulling fallback restored (control N5-1).
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 3.2: Add `negative control: a window of failed pulls alone never reads pull-allowance pass` — the review's probe as a test: one execution of `caj-cotraining-moment`, a Pulling line then a Failed line, `executions: 50, imageMb: 200, allowanceGb: 100, executionsPerMonth: 3000`; assert `not-measured`, `pulls 0`, `projected null`. Add `a retried pull counts once; Pulling-only executions never count` — execution A: Pulling, Failed, Pulling, Successfully pulled; execution B: Pulling, Successfully pulled; execution C: Pulling only; assert `pulls 2`, `startedPulls 4`, `failedPulls 1`, `pullsPerExecution` = 2 / executions.
  - Why: user requirement (b); RT29, RT31 (derived).
  - Success: both pass; N5-1 fails the first.
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 3.3: Add `negative control: a Ctrl-C that lands several turns after the failed az call still reads interrupted` — copy of the test at `:860-905` for `list` and `put`, but the press fires from `setTimeout(() => interrupt(), 100)` (inside the real 250 ms grace; `fakeDeps` sets no `interruptGrace`, so the real timer runs). Assert `interrupted true`, no `error`, `job-moment-lead` `[pass, 2, 0, 0, 1]` (`result, trials, failedTrials, errored, interruptedTrials`), the Ctrl-C log line, no `trial 3 failed`.
  - Why: user requirement (a) ("test a press during an az call", "exclude it from job-moment-lead"); research Q1; review RT32.
  - Success: passes; fails when the grace is replaced by one `setImmediate` (control N5-2) and when `await pendingInterrupt(deps)` is removed (N4-1).
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 3.4: Extend `fakeAz` (`:543`) with `burst = 0` (that many extra `Running` executions per put, started 3 s after insertion, i.e. inside the window and before visible), `churn = false` (one extra execution per put, started 4 s after insertion, whose status alternates `Running`/`Processing` on every list call), `runningBefore = false` (the last `history` execution's status `Running`), and `foreign = false` (one `Running` execution per put named `caj-cotraining-moment-manual<i>`, started 20 s after visible, i.e. after the match's start ordering puts the trial's own first). Defaults keep every existing test unchanged.
  - Why: research Q3, Q4; user requirements RT20, RT24.
  - Success: all existing tests still pass with defaults.
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 3.5: Add `negative control: a burst of executions in one trial window is capped at MAX_KEPT_EXECUTIONS, the rest counted` — `jobs --trials 1 --cooldown 0` with `burst: 8, earlyStart: false`; in the raw summary, a kept view holds exactly `MAX_KEPT_EXECUTIONS` executions and `omitted === inWindow - MAX_KEPT_EXECUTIONS` (`inWindow` = 9 with the on-time execution), and the cleanup view the same.
  - Why: user requirement RT24; review F-m3.
  - Success: passes; fails with `.slice(0, MAX_KEPT_EXECUTIONS)` removed (control N5-3).
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 3.6: Add `negative control: a status churn past MAX_KEPT_LISTS views is counted in droppedLists` — `jobs --trials 1 --lead 30` with `churn: true, liveOnly: true` so the trial polls many times before its match; assert `kept.length === MAX_KEPT_LISTS`, `droppedLists > 0`, and `kept.length + droppedLists` equal to the number of changed views (polls in the trial, since every poll changes the churn status).
  - Why: user requirement RT24; review F-m3.
  - Success: passes; fails with the `entry.kept.length < MAX_KEPT_LISTS` cap removed (control N5-4).
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 3.7: In `a 50-trial jobs run writes a raw file under the stated bound` (`:783`), replace `RAW_BOUND_BYTES = 660 * 1024` (`:781`) with `RAW_BOUND_KB * 1024` imported from `measure.mjs`, and assert the per-trial figure: `text.length / 50 < RAW_TRIAL_KB * 1024`. Add `the runbook quotes the raw bound and the interrupt grace the harness uses` — read `docs/spikes/S-2.md` (fold `\r\n`), assert it contains `under ${RAW_TRIAL_KB} KB a trial, under ${RAW_BOUND_KB} KB for 50 trials` and `waits ${INTERRUPT_GRACE_MS} ms`.
  - Why: user requirements RT25 and RT32; research Q5, Q6; pattern: `the runbook's VERIFY list holds the exact pulls query` (`:484`).
  - Success: passes; fails when the runbook figure is edited (control N5-5) or the constant changes (N5-6).
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 3.8: Add `negative control: jobs refuses to start while the job already has a running execution` (`runningBefore: true`): exit code nonzero (match what `requireMinZero`'s refusal returns, read from its existing test), the log names the execution and `precondition 4`, zero `storage message put` calls, no results file. Add `an execution of another trigger in a trial window is logged and stopped` (`foreign: true`, `--trials 2`): the trials still match their own `s2t<n>` execution, the log holds `extra execution in the trial window: caj-cotraining-moment-manual1`, and a `containerapp job stop` call names it.
  - Why: user requirement RT20; research Q3.
  - Success: both pass; the first fails with the refusal check removed (control N5-7).
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`

### [ ] Phase 4: Runbook and decisions (docs)

<!-- parallelizable: true -->

- [ ] Step 4.1: `docs/spikes/S-2.md` precondition 4 (`:38`): add "and no other trigger of a measured job during the `jobs` commands: no manual run of `caj-cotraining-moment` or `caj-cotraining-media` and no tick enqueue to `moment-fires` or `media-jobs`. `jobs` refuses to start while the job has a running execution, and its cleanup logs, then stops, any running execution in a trial's window that is not the trial's own (`extra execution in the trial window`)."
  - Why: user requirement RT20; review F-m2's recommended sentence.
  - Success: sentence present.
  - Validation: `(manual verification)` — read precondition 4.
- [ ] Step 4.2: Step 8 (`:53`): replace "when no pull row of a measured job comes back ... and that the query found its `Pulling image` line" with: only a completed pull (`Successfully pulled image`) counts; a `Pulling image` line is an attempt's start and a failed pull (`Failed to pull image`, `ErrImagePull`, `ImagePullBackOff`, `Back-off pulling image`) is counted in `failedPulls`, never as a pull; when no completed pull of a measured job comes back (an empty window, cached starts only, or failed pulls alone), `pull-allowance` reads `not-measured` with a note naming the failed and started counts, never `pass`: check that the window held at least one cold start and that the query found its `Successfully pulled` line.
  - Why: user requirement (b); DECISIONS 16 and the review's F-M2.
  - Success: the runbook matches the code.
  - Validation: `(manual verification)`
- [ ] Step 4.3: "If a step fails" (`:60`): keep "the harness waits 250 ms for the press before it reads the error" verbatim (the Step 3.7 test needs `waits 250 ms`) and add: "If the press reaches the harness later than that (a loaded machine, or on Windows a `Terminate batch job (Y/N)?` prompt from `cmd /c az`), the trial reads failed, not interrupted: a trial that reads failed right after a Ctrl-C may be an interrupted one; check its log line (`an az call ended with the Ctrl-C` means interrupted) and rerun the trials." Also add, beside the precondition: `jobs` refusing to start on a running execution.
  - Why: user requirement RT32; review F-m5.
  - Success: sentence present; Step 3.7's grace tie passes.
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 4.4: `:103` bound sentence: keep "under 13 KB a trial, under 660 KB for 50 trials" verbatim and add "(`RAW_TRIAL_KB`, `RAW_BOUND_KB` in `measure.mjs`; a test ties these figures to them)".
  - Why: user requirement RT25.
  - Success: Step 3.7's bound tie passes.
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 4.5: `docs/DECISIONS.md`, the slice's W8 section: add item `17. **Rework round 4 (review `wp4-spike-s2-hosted-r3-review.md` F-M2, F-m2 to F-m5; branch `run/wp4-spike-s2-hosted-r4`).** Each choice was made unattended and may be overturned by David.` with sub-bullets: F-M2 completed pulls only, `failedPulls`/`startedPulls`, failed-alone reads not-measured (not fail; Open Decision 2); task (a) already fixed in round 3, late-press test added, grace kept at 250 ms and documented (async az rejected as widening, exit-shape reading deferred to the first hosted run); F-m2 precondition, pre-run refusal, extra-execution log (no ownership marker is observable); F-m3 burst and churn tests; F-m4 `RAW_TRIAL_KB`/`RAW_BOUND_KB` tied to the runbook; F-m5 the grace sentence. Amend item 16's F-m1 sentence (`:734`): "Neither counts as a pull" becomes "Neither counts as a pull, and from rework round 4 neither does a `Pulling image` line: only a completed pull counts".
  - Why: user requirement "Record the round in the slice's W8 decisions section as rework round 4".
  - Success: item 17 present; item 16 still true.
  - Validation: `(manual verification)`

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Install as CLAUDE.md says (offline caches): `uv sync --project services/api`, `npm ci`. Stage this round's edits (`git -C C:/dev/af-wt/wp4-spike-s2-hosted-r4 add` of the files in "Files this plan touches"), so controls restore from the index.
- [ ] Step 5.2: Run `node --test scripts/spikes/s2/s2.test.mjs` (all pass; record the count against round 3's 64) and `node scripts/check.mjs` (exit 0, including `node infra/verify.mjs`). A `ct_owner ... SQLSTATE XX000` in pytest `tests/db` is a concurrent run: wait and rerun, record it. A flaky `apps/mobile` test under the parallel suite (round 3's Blockers): rerun, record it, `apps/` stays byte-identical to main.
- [ ] Step 5.3: Rerun every earlier control: the 38 runs of `.rpi-tracking/changes/2026-12-28/wp4-spike-s2-hosted-r3-changes.md` (table `:116-166`: rounds 1 and 2's R1-a to R2-j and the R1/R2 rework rows, round 2 second pass N3-1, N3-3, F-m1 to F-m4 rows, round 3's N3-2 and N3-4 to N3-7, review round 2's N4-1 to N4-5), with the r3 log's scratch-script method. Re-express a patch site that moved: N4-5 ("the `pulled`/`pulling` kind filter on `jobPulls` removed") becomes "the `e.kind === 'pulled'` filter on `pulls` removed" (expected: the failed-alone tests fail); N3-2 (`const noJobPulls = jobPulls.length === 0;` -> `= false;`) becomes `const noJobPulls = pulls === 0;` -> `= false;`; R2-e (`e.job && measured.has(e.job)` -> `e.job`) on the new `jobRows` line. Each must fail; list every run with its failing tests in the changes log.
- [ ] Step 5.4: Run this round's controls, each must fail: N5-1 (Ctrl-C/RT19) the pulling fallback restored, `pulls = ... || startedPulls` and `noJobPulls` over `pulled || pulling`, i.e. a window of failed pulls alone reads pass -> the Step 3.1/3.2 tests fail; N5-2 the grace replaced by `new Promise((r) => setImmediate(r))` -> the Step 3.3 test fails (a Ctrl-C during an az call read as failed); N4-1 and N4-2 again cover the same claim; N5-3 `MAX_KEPT_EXECUTIONS` slice removed -> Step 3.5 fails; N5-4 `MAX_KEPT_LISTS` cap removed -> Step 3.6 fails; N5-5 runbook "660 KB" -> "700 KB" -> Step 3.7 tie fails; N5-6 `RAW_BOUND_KB = 660` -> `700` -> Step 3.7 tie fails; N5-7 the pre-run refusal `throw` removed -> Step 3.8 refusal test fails; N5-8 runbook "waits 250 ms" -> "waits 500 ms" -> grace tie fails. After all, `git diff --name-only` empty and the s2 tests pass again.
- [ ] Step 5.5: Confirm the bounds: `git -C C:/dev/af-wt/wp4-spike-s2-hosted-r4 diff --cached --stat b47c00b -- apps packages` empty; `git -C ... diff --cached --name-only` lists only owned paths; `spikeS2` still `'off'` in `infra/main.bicep` and `infra/main.dev.bicepparam`; no az, gh, eas or network call was made.
- [ ] Step 5.6: Fix minor issues inline (lint, formatting).
- [ ] Step 5.7: For anything beyond minor: stop, document in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The harness tests pass, including the new RT19, late-press, cap, tie and refusal tests — Command: `node --test scripts/spikes/s2/s2.test.mjs` — Traces to: user requirements (a), (b), RT20, RT24, RT25, RT32.
- The slice's whole check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: STAGE-INPUT Verification.
- The flag stays off in the committed parameters — Command: `node infra/verify.mjs` — Traces to: D6 bounds.
- Every earlier and every new negative control fails its check — Command: the scratch control script (Step 5.3, 5.4), exit 1 for each — Traces to: STAGE-INPUT Verification ("negative controls: all earlier rounds', plus ...").

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The kubelet shape (Pulling, then Successfully pulled or Failed to pull image) on a real `ContainerAppSystemLogs` workspace — How to verify: the first hosted run's VERIFY step — Traces to: research Potential Next Research 1.
- A real Ctrl-C during `cmd /c az` reaches the listener within 250 ms — How to verify: the first hosted run, press during a trial, read the log line — Traces to: RT23, RT26.
- The runbook passages (precondition 4, step 8, "If a step fails", the bound) read as the code behaves — How to verify: read them beside `lib.mjs` and `measure.mjs` — Traces to: RT19, RT20, RT32.
- DECISIONS item 17 covers every choice in Open Decisions — How to verify: read it — Traces to: user requirement "Record the round".

## Testing

Characterisation first: before any edit, run `node --test scripts/spikes/s2/s2.test.mjs` and record the baseline (round 3: 64 of 64). The existing pull tests over `pull-rows.json` and `pull-rows-tick.json` characterise the behaviour to keep (every sample execution is a Pulling plus Pulled pair, so the counts 3 and 2 must not change); the existing Ctrl-C tests (`:814`, `:860`) characterise (a). Then the new tests (Phase 3), each written on the real shape. The suites: the s2 tests, and `node scripts/check.mjs` for the whole slice (secret scan, scripts tests, infra verify and self-test, pytest including the spike route, mobile steps untouched). Negative controls: every earlier round's (38 runs) and N5-1 to N5-8 (Phase 5).

Why it was not caught: N/A - change; the review names the pattern: fixes tested on synthetic shapes the real system does not produce, addressed by the real-shape tests above.

## Falsifiable Verification

- A window whose only measured-job pull rows are a Pulling line and a Failed line reads `pull-allowance` `not-measured` with `pulls 0`. Fails when: the Step 3.2 test reports `pass`, `pulls 1` or `pullsPerExecution 0.02` (the review's probe output).
- A retried pull (Pulling, Failed, Pulling, Pulled) counts once and a Pulling-only execution counts zero. Fails when: the Step 3.2 retry test reports `pulls` other than 2.
- A Ctrl-C that reaches the listener 100 ms after the az call returns nonzero reads `interrupted` and is excluded from `job-moment-lead`. Fails when: the Step 3.3 test logs `trial 3 failed`, or `lead.errored` is 1, or `failedTrials` is 1.
- A trial window with more than `MAX_KEPT_EXECUTIONS` executions keeps exactly that many and counts the rest. Fails when: with the cap removed the Step 3.5 test still passes (N5-3 exits 0), or with it present `omitted` is 0.
- A trial with more than `MAX_KEPT_LISTS` changed views keeps that many and counts the rest. Fails when: N5-4 exits 0, or `droppedLists` is 0 with the cap present.
- The runbook's bound and grace figures equal the code's constants. Fails when: N5-5, N5-6 or N5-8 exits 0.
- `jobs` refuses before any put while the job has a running execution. Fails when: the Step 3.8 test sees a `storage message put` call or exit 0, or N5-7 exits 0.
- A foreign running execution in a trial window is logged and stopped, and the trial still matches its own execution. Fails when: the Step 3.8 foreign test finds no `extra execution in the trial window` line, or a trial's `execution.name` is a `manual` one.
- Every earlier round's fix holds. Fails when: any of the 38 earlier control runs exits 0, or `node scripts/check.mjs` exits nonzero.

## Bug Class and Guard

N/A - change: a rework round of new spike code; the findings are review findings on this slice's own unlanded harness, not a recurring defect class with earlier landed fixes. The mechanical guards this round adds (the real-shape tests and the constant-to-runbook ties) are listed under Testing.

## Risks

- The kubelet's real failed-pull wording differs from the synthetic lines — Mitigation: `FAILED_PULL` is unchanged and already broad; the runbook's step 8 asks the operator to confirm `Successfully pulled` lines; VERIFY on the first hosted run.
- The late-press test is timing-dependent (100 ms inside a 250 ms timer) and could flake under a loaded chain — Mitigation: 150 ms of margin; `setTimeout` ordering is deterministic for timers of 100 ms and 250 ms scheduled in that order on one loop (the 100 ms one is scheduled before the az call returns, the 250 ms one after); if it still flakes, lower to 50 ms and record it.
- The pre-run refusal falsely refuses when an earlier run's stopped execution still reads `Running` — Mitigation: the refusal names the executions and points at precondition 4 and runbook step 12; it runs once, before trial 1, never between trials (Open Decision 1).
- The churn fake makes every poll a changed view, so the test runs many polls — Mitigation: `--lead 30` and `--trials 1` keep it to about 30 polls on the fake clock.
- Re-expressed earlier controls silently no-op — Mitigation: the scratch script refuses a patch that does not apply or changes nothing (memory "Verify the verification step"); restore with `git checkout --` only.
- Concurrent DB tests (`ct_owner` SQLSTATE XX000) — Mitigation: wait and rerun, record in the changes log.

## Open Decisions (resolve before implementing)

- RT20 enforcement point: refuse once before trial 1 when the job has a running execution, and log extra executions in each trial's cleanup — Recommended: accept (research Open Decision 1). Alternative: refuse before every trial, which risks a false refusal while the previous trial's stop settles. Impact if deferred: none for this round; David can ask for the stricter check.
- A window of failed pulls alone reads `not-measured`, not `fail` — Recommended: `not-measured`, as DECISIONS item 16 and the runbook already state (the allowance was never observed); the note names the failed count so David sees it. Impact if deferred: David may switch to `fail` after real logs show whether failures are the image's.
- Item (a): keep round 3's 250 ms grace, add a late-press test and document it; no async az, no exit-shape reading — Recommended: accept (research Alternatives A and B: widening, unverifiable offline). Impact if deferred: a press slower than 250 ms reads failed; the runbook tells the operator how to see it.
- The extra-execution log uses `used` to exclude earlier trials' matches, so a foreign execution that started inside the 2 s slack before a put and then was stopped by an earlier cleanup is not logged twice — Recommended: accept. Impact if deferred: none.

## Out of Scope

- Making every az call asynchronous (`azRunnerAsync` throughout `jobs`) — Reason: widening, rejected by the task ("do not widen the harness") and research Alternative A.
- Reading az's exit shape (130, 0xC000013A) as an interrupt — Reason: unverifiable offline (RT23); deferred to the first hosted run.
- A trial marker in the execution name — Reason: not observable (research Alternative D).
- The NOTE rows RT3, RT5, RT6, RT11 to RT18, RT21 to RT23, RT26 to RT28, RT30, RT33 to RT36 — Reason: notes, not findings (review); RT29 and RT31 close as a side effect of F-M2.
- Matching pulls to measured trials by execution name — Reason: round 3 plan Out of Scope; widening.
- Any edit of `apps/`, `packages/`, `infra/`, `services/api/` — Reason: file ownership and D6; their controls are rerun only.
- Any az, gh, eas, cloud or network call, deploy, or git remote — Reason: D6 bounds; A10.
