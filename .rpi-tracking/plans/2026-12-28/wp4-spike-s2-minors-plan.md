<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-spike-s2-minors | agent: plan:wp4-spike-s2-minors -->
# Implementation Plan: wp4-spike-s2-minors (the three minors of S-2 round 4)

**Research:** `.rpi-tracking/research/2026-12-28/wp4-spike-s2-minors-research.md`
**Date:** 2026-12-28
**Task kind:** change - hardens the landed S-2 harness and runbook before the hosted run (STAGE-INPUT `taskKind`)
Recurrence verdict: DOWN - the class "a hosted spike result that silently counts a trial it did not measure" goes down because a foreign execution in a trial window now marks the trial, the rows exclude and count it, and tests with negative controls fail when the exclusion is removed

Repository: cotraining, worktree `C:/dev/af-wt/wp4-spike-s2-minors`, branch `run/wp4-spike-s2-minors`, base 313dd99. Every path below is relative to the worktree. Rules: the worktree's `CLAUDE.md` and `AGENTS.md`. Verification command: `node scripts/check.mjs` (CLAUDE.md "Commands"), which runs every `scripts/spikes/<dir>/*.test.mjs` (`scripts/check.mjs:34`).

Start gates (research `### Start Gates`): already shipped NO, task kind change, premise CONFIRMED. None blocks.

## Overview

Mark and exclude jobs trials that saw a foreign execution in their window (F-m1), make runbook step 12 wait out invisible messages (F-m2), remove the unused `interruptGrace` seam (F-m3), and record the slice in a new DECISIONS section.

## Objectives

### User Requirements

- F-m1: "when a jobs trial's cleanup or polling sees an execution in the trial window that the trial did not start (the 'extra execution in the trial window' case, including one that started first and would be matched as the trial's own), mark the trial (for example foreignExecution: true), leave it out of every jobs row as an interrupted trial is (counted per row, e.g. foreignTrials), and make a run of such trials only read not-measured; the runbook says what the line means and that those trials are rerun." — Source: task (STAGE-INPUT)
- F-m1 tests: "Test both a foreign execution that starts before the trial's own and one that appears after the match, with a negative control." — Source: task
- F-m2: "runbook step 12 must catch a message that is still invisible: either say to peek no earlier than 90 s after the last jobs command, or use a count that includes invisible messages (state any az shape as VERIFY, as the runbook does elsewhere)." — Source: task
- F-m3: "correct or remove the stale pendingInterrupt docstring / unused interruptGrace seam." — Source: task
- "Record the slice in a new short DECISIONS section. Keep the change focused; do not widen the harness." — Source: task
- "File ownership: scripts/spikes/s2/, docs/spikes/S-2.md, the new DECISIONS section. Do not edit apps/, packages/, services/ or infra/." — Source: task
- "Bounds (D6 still holds): no deploy, no az, gh or eas call, no cloud or network call, no git remote; synthetic only; no secrets." — Source: task
- "Verification: node scripts/check.mjs exits 0 with the slice staged; the s2 harness tests pass; negative controls: with the foreign-execution exclusion removed, the new tests fail; list them in the changes log." — Source: task

### Derived Objectives

- One pure helper decides "foreign" from data the harness already holds (window, match, early starts, `used`), so the poll-time and cleanup-time checks cannot disagree — Derived from: research §Selected Approach 1
- No false positive on a clean run (`--cooldown 0`, early starts, bursts, churn, `history`): a clean run keeps `foreignTrials: 0` and logs no extra line — Derived from: research §Selected Approach 1, `s2.test.mjs:889-890`
- The `verdict` command (offline recompute) honours a stored `foreignExecution` flag — Derived from: research §Evidence `lib.mjs:582`
- The step-12 wait figure is tied to `MOMENT_LEAD_SECONDS` by a test, as the existing runbook figures are tied to constants — Derived from: research §Conventions Observed, `s2.test.mjs:908-913`

## Root Cause and Fix

N/A - change: a review's minors on a harness that has not run yet; no defect has been observed in a measured run.

## Context

### Files this plan touches

- `scripts/spikes/s2/lib.mjs` — modify: new exported `foreignExecutions(trial, executions, used)`; `jobsVerdicts` and `trialsRow` exclude and count `foreignExecution` trials; docstring at `:386-390`
- `scripts/spikes/s2/measure.mjs` — modify: match block in the `jobs` poll loop (`:401-409`), `cleanupTrial` (`:497-523`) and its docstring (`:490-496`), per-trial log line (`:441`), `used` upkeep, `pendingInterrupt` and its docstring (`:301-312`)
- `scripts/spikes/s2/s2.test.mjs` — modify: `fakeAz` gains a `foreignFirst` option (`:601-714`); the existing foreign test (`:962-974`) gains assertions; new tests below; the late-press test's `interruptGrace` line (`:1076`, `:1107`)
- `scripts/spikes/s2/samples/results-over.json`, `scripts/spikes/s2/samples/results-pass.json` — modify: add `"foreignTrials": 0` to each jobs row, because `s2.test.mjs:384` deep-equals `recomputeVerdicts(results-over.json)` with the stored `verdicts`
- `docs/spikes/S-2.md` — modify: precondition 4 (line 38), step 12 (line 57), "If a step fails" (line 60)
- `docs/DECISIONS.md` — modify: new section `## W9 decisions (slice wp4-spike-s2-minors, 2026-12-28)` inserted directly before `## David's decisions` (line 751), after the base slice's section (sections are appended in landing order)
- `scripts/check.mjs`, `CLAUDE.md`, `AGENTS.md`, `.rpi-tracking/reviews/2026-12-28/wp4-spike-s2-hosted-r4-review.md` — read-only reference

### Standards to follow

- Worktree `CLAUDE.md` "Rules": no secrets, synthetic names only (`caj-cotraining-moment-*` fakes), D6 bounds, no network
- Worktree `AGENTS.md` (root rules) and the harness's own conventions: a cut trial is a flag on the trial, filtered from every row and counted per row (`lib.mjs:393-394,417,430`); a runbook figure is tied to its constant by a test (`s2.test.mjs:908-913`); git stores LF, a test that reads source text folds `\r\n` first (as `s2.test.mjs:910` does)
- DECISIONS convention: `## W<n> decisions (slice <slug>, <date>)`, one intro sentence ("made unattended and may be overturned by David"), numbered items

### External dependencies

- None new. Node 22.13+ (`node:test`). `node scripts/check.mjs` needs `npm ci` and `uv sync --project services/api` first (CLAUDE.md "Commands"; `node_modules` is absent in the worktree today) and a Bicep CLI for `infra/verify.mjs`.

## Adjacent Code

- `scripts/spikes/s2/measure.mjs:369-372` — the pre-run refusal of a RUNNING execution before trial 1. Unchanged: it guards the start, this slice guards each trial window.
- `scripts/spikes/s2/lib.mjs:219-227` `matchTrial` — unchanged. It still picks the first unused execution from visible less slack; the new check detects when that pick is ambiguous instead of changing the pick (changing it needs an execution-name marker, deferred by the review).
- `scripts/spikes/s2/lib.mjs:237-246` `earlyStarts` — unchanged; read by the new helper's "own" test through `trial.earlyStarts`.
- `scripts/spikes/s2/measure.mjs` `executionSummary` (the raw-file view, same window) — unchanged: the raw file already records the cleanup list's window, so the foreign names stay visible there.
- `scripts/spikes/s2/lib.mjs` `executionsFromJobsResults` / `pullsVerdicts` (pulls denominator from jobs results files) — unchanged: a foreign execution's pulls are still pulls in the window; the pulls command does not read `foreignExecution`. Noted under Out of Scope.

## Simplest Version Considered

The smallest change: in `cleanupTrial`, set `trial.foreignExecution = true` where the extra line is logged, and filter that flag in `jobsVerdicts`. It misses two cases the task names: a foreign execution that started first and was matched as the trial's own when the cleanup list cannot show the real one, and a foreign execution that already ended (the cleanup filters to RUNNING rows, `measure.mjs:507`). This plan adds (a) the same test at match time over the list the match came from, (b) detection on any status, with RUNNING-only stopping kept, (c) early-start names added to `used`, and `noteEarlyStarts` on the cleanup list, so (b) raises no false positive with `--cooldown 0`, and (d) one pure helper both checks share. Each addition is a line or two; none adds an az call, a wait or a new option.

## Implementation Checklist

### [ ] Phase 1: Foreign-execution rule and rows (lib.mjs)

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `export function foreignExecutions(trial, executions, used = new Set())` to `scripts/spikes/s2/lib.mjs` directly after `earlyStarts` (after `:246`). It returns the executions whose start is at or after the trial's window start (`Date.parse(trial.insertionTime ?? trial.timeNextVisible) - MATCH_SLACK_SECONDS * 1000`; an empty array when that is NaN, so a trial with no put time never flags the whole history) and whose name is neither `trial.execution?.name`, nor in `trial.earlyStarts` names, nor in `used`. Any status. JSDoc: the three own classes plus the window cover every execution of the job since the put, so the rest are another trigger's (review F-m1).
  - Why: research §Selected Approach 1 (`foreignNames` helper); `lib.mjs:237-246` window argument
  - Success: the function exists, is exported, and the unit test in Step 3.1 passes
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 1.2: In `jobsVerdicts` (`lib.mjs:391-419`): keep `list` as the trials with neither `interrupted === true` nor `foreignExecution === true`; `interruptedTrials` counts `interrupted === true`; new `foreignTrials` counts `foreignExecution === true && interrupted !== true` (so the two counts sum to the trials left out). Pass `foreignTrials` to `trialsRow` and add it to the fires row's extra beside `interruptedTrials` (`:413-418`). The existing `list.length === 0` branches then give `not-measured` for a run of only such trials, and `list.length < MOMENT_TRIALS_REQUIRED` gives `not-measured` on `job-moment-fires` for a partial run.
  - Why: task F-m1 ("leave it out of every jobs row as an interrupted trial is ... a run of such trials only read not-measured"); research §Selected Approach 2
  - Success: `jobsVerdicts` rows carry `foreignTrials`; flagged trials are absent from `trials`, `failedTrials`, `unmatched`, p50/p90
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 1.3: In `trialsRow` (`lib.mjs:422-437`) take `foreignTrials` as a sixth argument, put it in `extra` after `interruptedTrials`, and when it is above 0 add `extra.foreignNote`: `"<k> trial(s) saw an execution in the trial window that the trial did not start (another trigger of the job, docs/spikes/S-2.md precondition 4): left out of this row; rerun them."`. Update the docstring at `:386-390` to name `foreignExecution: true` beside `interrupted`.
  - Why: research §Selected Approach 2 (`foreignNote`); convention `earlyStartNote` (`lib.mjs:431-435`)
  - Success: a row with flagged trials carries `foreignTrials` and `foreignNote`; a row without carries `foreignTrials: 0` and no note
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 1.4: Add `"foreignTrials": 0` after each `"interruptedTrials": 0` in the jobs rows of `scripts/spikes/s2/samples/results-over.json` (`:528`, `:544`) and `scripts/spikes/s2/samples/results-pass.json` (`:532`, `:548`), keeping the files' formatting.
  - Why: `s2.test.mjs:384` deep-equals the recomputed verdicts with the stored ones; the samples model a results file written by the new harness
  - Success: the `recomputeVerdicts` sample test (`s2.test.mjs:~380-386`) passes
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`

### [ ] Phase 2: Detection in the jobs command (measure.mjs)

<!-- parallelizable: false -->

- [ ] Step 2.1: Import `foreignExecutions` from `./lib.mjs` in `scripts/spikes/s2/measure.mjs`. Add a small local function `markForeign(trial, list, used, log, where)`: for each execution `foreignExecutions(trial, list, used)` returns that the trial has not yet reported, log `s2: <where> extra execution in the trial window: <name> (another trigger of the job? docs/spikes/S-2.md precondition 4): trial <n> is not measured` (keep the phrase `extra execution in the trial window` and the precondition reference) and set `trial.foreignExecution = true`. Report each name once per trial (a local `Set` on a non-serialised closure or a `WeakMap` keyed by trial; do not add a names array to the stored trial).
  - Why: research §Selected Approach 1; task "keep the change focused"
  - Success: one helper used at both detection points; the trial record gains only `foreignExecution: true`
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 2.2: In the poll loop's match block (`measure.mjs:404-409`), after `trial.execution = e; used.add(e.name);` and before `break`, call `markForeign(trial, list, used, log, 'trial <n>:')` over the same `list` the match came from. This catches "starts first, matched as own" whenever the trial's real execution is listed beside the foreign one.
  - Why: task F-m1 ("including one that started first and would be matched as the trial's own"); research §Selected Approach 1
  - Success: Step 3.4's test passes with the cleanup list failing (so only this check can flag)
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 2.3: In `cleanupTrial` (`measure.mjs:497-523`): read the list once (`const list = listExecutions()`), call `noteEarlyStarts(trial, list)`, then `markForeign(trial, list, used, log, 'CLEANUP')` over the whole list (any status), and keep `running` as today: the RUNNING executions in the window, all stopped. Remove the old per-row `own` test and log (`:508-511`), now in `markForeign`. The catch branch (`:512-515`) is unchanged: with no list, nothing is flagged. Update the docstring (`:490-496`) to say a foreign execution of any status flags the trial (`foreignExecution: true`, left out of the rows) and a running one is still stopped.
  - Why: task F-m1 ("cleanup or polling sees"); research §Selected Approach 1 ("whatever the status", `noteEarlyStarts` on the cleanup list)
  - Success: Step 3.3's test passes; the existing cleanup tests (burst, churn, early start, stop calls) still pass
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 2.4: After `cleanupTrial` returns (in the `finally` at `measure.mjs:432-434`, or right after it), add every `trial.earlyStarts` name to `used`, so a later trial's window (`--cooldown 0`) never counts an earlier trial's early start as foreign.
  - Why: research §Selected Approach 1 ("Put early-start names in `used` after a trial")
  - Success: the 50-trial `--cooldown 0` test (`s2.test.mjs:~875-906`, `earlyStart` on) still logs no `extra execution in the trial window` and every trial reads unflagged
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 2.5: In the per-trial log line (`measure.mjs:441`), append ` (foreign execution in the window: left out of the rows; rerun)` when `trial.foreignExecution` is true.
  - Why: task "the runbook says what the line means and that those trials are rerun"; the operator reads this line during the 3.5 h run
  - Success: Step 3.3's test finds the suffix in `f.lines`
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 2.6: F-m3: in `measure.mjs:301-312` delete the `deps.interruptGrace` branch of `pendingInterrupt` and the docstring sentence "`deps.interruptGrace()` replaces it (the tests: one event-loop turn)."; the function becomes the `INTERRUPT_GRACE_MS` timer only. In `s2.test.mjs` delete `assert.equal(f.deps.interruptGrace, undefined);` (`:1107`) and reword the comment at `:1076` "(fakeDeps sets no interruptGrace)" to "(the harness has no grace seam)".
  - Why: task F-m3; research §Selected Approach 5 (remove rather than correct; `grep interruptGrace` finds only these four sites)
  - Success: `grep -rn interruptGrace scripts/spikes/s2` prints nothing; the late-press tests still pass
  - Validation: `grep -rn interruptGrace scripts/spikes/s2; node --test scripts/spikes/s2/s2.test.mjs`

### [ ] Phase 3: Tests (s2.test.mjs)

<!-- parallelizable: false -->

- [ ] Step 3.1: Unit tests in `scripts/spikes/s2/s2.test.mjs` beside the RT22 unit test (`:286-299`): (a) `foreignExecutions` returns only the stranger: given a trial (insertion, visible, `execution` s2t1, one `earlyStarts` entry), a `used` holding an earlier match, an execution before the window and one `Succeeded` stranger in the window, it returns exactly the stranger; it returns `[]` for a trial with no insertion or visible time. (b) `jobsVerdicts` with one ok trial and one `foreignExecution: true` trial (moment): lead `['pass', 1, 0, 0, 0, 1]` for `[result, trials, failedTrials, unmatched, interruptedTrials, foreignTrials]`, `foreignNote` present; fires `trials 1, foreignTrials 1`, result `not-measured`; a run of two flagged trials reads `not-measured` on every row with `foreignTrials: 2`; a media run of one flagged trial reads `not-measured`; a trial both interrupted and flagged counts once, in `interruptedTrials`. (c) `recomputeVerdicts` on a synthetic jobs results object whose stored trials carry `foreignExecution: true` gives the same rows (the `verdict` command path).
  - Why: research §Tests to plan ("`jobsVerdicts` unit test ... and the `verdict` command on a stored file"); task F-m1
  - Success: the three tests pass
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 3.2: In `fakeAz` (`s2.test.mjs:601-714`) add the option `foreignFirst = false` (document it in the JSDoc at `:594-600`): per put, an execution `caj-cotraining-moment-first<i>` of another trigger starting 10 s after visible (before the trial's own at 30 s), status `Running`, included in the list beside the others.
  - Why: research §Implementation impact (`foreignFirst`); task "a foreign execution that starts before the trial's own"
  - Success: the option exists and Steps 3.4-3.5 use it
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 3.3: Test "a foreign execution that appears after the match flags the trial at cleanup" (new): `fakeAz(clock, { liveOnly: true })`, `--trials 2`, and a wrapping `runner` (the pattern of the Ctrl-C tests, `:977-1000`) that, for the first `containerapp job execution list` after each `storage message delete`, appends one `Succeeded` execution `caj-cotraining-moment-manual<n>` started 31 s after the trial's visible time (after the match at 30 s). Assert: exit 0; both stored trials carry `foreignExecution: true` and their own execution `s2t<n>`; the log holds `CLEANUP extra execution in the trial window: caj-cotraining-moment-manual1 ` and the per-trial suffix; both rows read `not-measured` with `foreignTrials: 2`; no `containerapp job stop` for the `Succeeded` stranger. This test isolates the cleanup check: the poll lists never show the stranger.
  - Why: task "one that appears after the match"; research §Tests to plan (foreign after the match; any status)
  - Success: the test passes; with the cleanup's `markForeign` call removed it fails (Step 4.2)
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 3.4: Test "a foreign execution that starts first is matched as own, and the match-time check flags the trial" (new): `fakeAz(clock, { foreignFirst: true })` (no `liveOnly`, so the first poll lists both `first1` and `s2t1`), `--trials 1`, and a wrapping `runner` that makes the cleanup's execution list fail (the first list after `storage message delete` returns status 1), so only the match-time check can flag. Assert: exit 0; the stored trial's `execution.name` is `caj-cotraining-moment-first1` (the wrong match the review describes) and `foreignExecution` is true; the log names `caj-cotraining-moment-s2t1` as the extra execution; `job-moment-lead` reads `not-measured` with `foreignTrials: 1`.
  - Why: task "a foreign execution that starts before the trial's own"; research §Tests to plan (separate control per check)
  - Success: the test passes; with the match-time `markForeign` call removed it fails (Step 4.2)
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 3.5: Test "a foreign execution that starts first is caught at cleanup too" (new): `fakeAz(clock, { foreignFirst: true })`, `--trials 1`, no wrapper. Assert: `foreignExecution` true, both the match-time line (`trial 1: extra execution ...`) and no duplicate report of the same name from the cleanup (each name once per trial), `s2t1` is stopped by the cleanup.
  - Why: research §Tests to plan ("flagged by the match-time check and by the cleanup check")
  - Success: the test passes
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 3.6: Extend the existing test "an execution of another trigger in a trial window is logged and stopped" (`s2.test.mjs:962-974`, `foreign: true`, 2 trials): keep its assertions (matches `s2t1`, `s2t2`; `manual1` logged and stopped) and add: both trials carry `foreignExecution: true`; `job-moment-lead` and `job-moment-fires` read `not-measured` with `foreignTrials: 2`; rename it "... is logged, stopped, and leaves the trial out of the rows".
  - Why: research §Tests to plan ("the existing foreign test gains assertions")
  - Success: the test passes
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 3.7: Test "a mixed run: one flagged trial among clean ones" (new): `fakeAz(clock, { liveOnly: true })`, `--trials 3`, a wrapping `runner` that injects a `Running` stranger into trial 2's cleanup list only. Assert: only trial 2 is flagged; `job-moment-lead` reads `pass` with `trials 2`, `foreignTrials 1`, `foreignNote` present; `job-moment-fires` reads `not-measured` (fewer than `MOMENT_TRIALS_REQUIRED`); the stranger is stopped.
  - Why: research §Tests to plan (mixed run)
  - Success: the test passes
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 3.8: False-positive guard: in the existing 50-trial `--cooldown 0` test (`s2.test.mjs:~875-906`) add that no stored trial has `foreignExecution` and both rows carry `foreignTrials: 0`; in the burst and churn negative controls (`:917-945`) add that the trial is not flagged.
  - Why: derived objective "no false positive on a clean run"; research §Tests to plan ("A clean run (no foreign)")
  - Success: the assertions pass
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 3.9: Extend the runbook tie test (`s2.test.mjs:907-913`), renamed to "... the raw bound, the interrupt grace and the peek wait": `doc.includes(\`no earlier than ${MOMENT_LEAD_SECONDS} s after the last \\\`jobs\\\` command ended\`)` (import `MOMENT_LEAD_SECONDS` from `./lib.mjs` if not imported), and that the doc includes `foreignTrials` and `extra execution in the trial window`.
  - Why: task F-m2 and F-m1 runbook; convention `s2.test.mjs:908-913`
  - Success: the test passes after Phase 5
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`

### [ ] Phase 4: Negative controls

<!-- parallelizable: false -->

- [ ] Step 4.1: Control A (the task's control): make `foreignExecutions` in `lib.mjs` return `[]` (the whole foreign-execution exclusion removed), run `node --test scripts/spikes/s2/s2.test.mjs`, record which tests fail (expected: 3.1a, 3.3, 3.4, 3.5, 3.6, 3.7; and the runbook test is unaffected), then restore with `git -C C:/dev/af-wt/wp4-spike-s2-minors checkout -- scripts/spikes/s2/lib.mjs` only if the file had no other uncommitted change; otherwise revert the one edit by hand and diff to confirm.
  - Why: task "negative controls: with the foreign-execution exclusion removed, the new tests fail"
  - Success: every new F-m1 test fails under the control and passes after the restore; recorded in the changes log with test names and counts
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs` (under the control and after)
- [ ] Step 4.2: Controls B and C, one per detection point: B removes only the cleanup's `markForeign` call (expect 3.3 and 3.7 to fail, 3.4 to pass); C removes only the match-time call (expect 3.4 to fail, 3.3 to pass). Control D: in `jobsVerdicts` stop filtering `foreignExecution` from `list` (expect 3.1b, 3.6, 3.7 to fail). Restore after each and rerun the suite green.
  - Why: research §Tests to plan ("a control per check"); verify-the-verification: each control must make a named test fail, or it proves nothing
  - Success: each control fails exactly the tests named, recorded in the changes log
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`

### [ ] Phase 5: Runbook and DECISIONS

<!-- parallelizable: false -->

- [ ] Step 5.1: `docs/spikes/S-2.md` precondition 4 (line 38): replace the last sentence's "its cleanup logs, then stops, any running execution ..." with: the harness checks each trial window when the match is made and at the cleanup; an execution of the job in the window, of any status, that is not the trial's own, one of its early starts or an earlier trial's is logged as `extra execution in the trial window`, marks the trial `foreignExecution: true` and is stopped if it runs. Add the residual: an execution of another trigger that has not started when the cleanup lists the executions cannot be seen; the precondition is what prevents it.
  - Why: task F-m1 runbook ("the runbook says what the line means"); research §Selected Approach 3
  - Success: the sentence names the line, the flag and the residual
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs` (Step 3.9)
- [ ] Step 5.2: `docs/spikes/S-2.md` "If a step fails" (line 60), after the Ctrl-C sentence: a trial with `foreignExecution: true` was not measured: it is left out of every jobs row and counted in `foreignTrials`, and a run of only such trials reads `not-measured`; a moment run with fewer than 50 measured trials reads `not-measured` on `job-moment-fires`. Find and end the other trigger (precondition 4), then rerun those trials (a new `jobs` run with `--trials` set to the missing count, or the whole run).
  - Why: task F-m1 ("those trials are rerun"); research §Selected Approach 3; `lib.mjs:408-411`
  - Success: the text names `foreignTrials` and the rerun
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs` (Step 3.9)
- [ ] Step 5.3: `docs/spikes/S-2.md` step 12 (line 57): before the peek clause, insert "Run the peeks no earlier than 90 s after the last `jobs` command ended (or the largest `--lead` you passed, when larger): a trial's message is put with that visibility timeout, and `peek` returns only visible messages, so a message left by a failed delete stays hidden until then." Use the exact phrase `no earlier than 90 s after the last \`jobs\` command ended`. No new az command, so no VERIFY.
  - Why: task F-m2 (first option); research §Selected Approach 4 and Alternative C (rejected: unverified az shape)
  - Success: step 12 holds the phrase; Step 3.9's test passes
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 5.4: `docs/DECISIONS.md`: insert `## W9 decisions (slice wp4-spike-s2-minors, 2026-12-28)` directly before `## David's decisions` (line 751), with one intro sentence (round 4's three minors of `wp4-spike-s2-hosted`; nothing measured, deployed or called, cotraining-D6; each choice made unattended and may be overturned by David) and items: 1. foreign execution marks the trial (`foreignExecution`, `foreignTrials`, not-measured; detection at match and cleanup, any status; early starts join `used`); 2. not an abort (research Alternative B); 3. residual: a foreign execution not started at the cleanup list stays unseen, closing it needs a post-match observation window or an execution-name marker (deferred); 4. step 12 waits 90 s rather than an approximate-count az shape (no VERIFY needed); 5. the `interruptGrace` seam is removed, not documented.
  - Why: task "Record the slice in a new short DECISIONS section"; research §Assumptions (1)
  - Success: the section exists between the base slice's section and `## David's decisions`, five numbered items
  - Validation: `grep -n "^## " docs/DECISIONS.md`

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Run the harness suite and the scope checks
  - Commands: `node --test scripts/spikes/s2/s2.test.mjs` (baseline 72 pass; expect 72 + the new tests, 0 fail); `grep -rn interruptGrace scripts/spikes/s2` (prints nothing); `git -C C:/dev/af-wt/wp4-spike-s2-minors status --short` (only the files under "Files this plan touches" plus `.rpi-tracking/`; nothing under `apps/`, `packages/`, `services/`, `infra/`)
- [ ] Step 6.2: Install and run the repo verification with the slice staged
  - Commands: `npm ci` and `uv sync --project services/api` (CLAUDE.md "Commands"; from the local cache: if either needs the network, stop and record it, as D6 forbids a network call), then `git -C C:/dev/af-wt/wp4-spike-s2-minors add -A scripts/spikes/s2 docs/spikes/S-2.md docs/DECISIONS.md` and `node scripts/check.mjs` (exit 0; the secret scan reads the staged diff). Staging is not committing: the main session commits.
- [ ] Step 6.3: Fix minor issues inline (formatting, a missed import, a sample field)
- [ ] Step 6.4: For anything beyond minor (a false positive on an existing test that needs a rule change, a check failure outside the slice's files): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The s2 harness suite passes with the new tests — Command: `node --test scripts/spikes/s2/s2.test.mjs` — Traces to: task Verification
- The repo verification exits 0 with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification
- Negative controls A-D each fail the named tests and the suite is green after each restore — Command: `node --test scripts/spikes/s2/s2.test.mjs` under each control, listed in the changes log — Traces to: task Verification
- The seam is gone — Command: `grep -rn interruptGrace scripts/spikes/s2` prints nothing — Traces to: task F-m3
- Nothing outside the owned files changed — Command: `git -C C:/dev/af-wt/wp4-spike-s2-minors status --short` — Traces to: task File ownership

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The runbook's precondition 4, step 12 and "If a step fails" read as one consistent instruction to an operator at the hosted run (what the line means, that the trials are rerun, when to peek) — How to verify: read `docs/spikes/S-2.md` lines 38, 57, 60 — Traces to: task F-m1, F-m2
- The 90 s wait is enough on the hosted queue (a visibility timeout of `--lead` seconds is the only reason a message is invisible) — How to verify: at the hosted run, step 12's peeks after the wait return `[]`, or show the left message — Traces to: task F-m2

## Testing

Characterisation first: the baseline is 72 of 72 passing at 313dd99 (research §Evidence). Every existing test must keep passing; the existing tests that pin the clean-run behaviour (the 50-trial `--cooldown 0` test with early starts, burst, churn, the foreign test, the RT22 interrupted tests and the `recomputeVerdicts` sample deep-equal) are the characterisation of the behaviour to preserve, and Step 3.8 adds explicit "not flagged" assertions to them. New tests (Steps 3.1, 3.3-3.7, 3.9) use `fakeAz` and `fakeClock` only: no network, synthetic names. Negative controls A-D (Phase 4) prove each new test can fail; each restore is checked by rerunning the suite, and the changes log lists every control with the tests it failed.

Why it was not caught: N/A - change; round 4's review raised these as minors before any hosted run.

## Falsifiable Verification

- A trial whose window holds a foreign execution after the match is marked and left out. Fails when: Step 3.3's test reports `foreignExecution` undefined, or `job-moment-lead` `trials` is 2 or its result is not `not-measured`.
- A foreign execution that starts first and is matched as the trial's own flags the trial at match time. Fails when: Step 3.4's test (cleanup list failing) reports `foreignExecution` undefined.
- A clean run raises no false positive. Fails when: the 50-trial `--cooldown 0` test finds `foreignExecution` on any trial, `foreignTrials` above 0, or the line `extra execution in the trial window` in the log.
- A partial run with flagged trials reads `not-measured` on fires and keeps the clean trials on lead. Fails when: Step 3.7's test reads `job-moment-fires` as `pass` or `fail`, or `job-moment-lead` `trials` is not 2.
- The removal of the exclusion is caught. Fails when: under control A any of the new F-m1 tests still passes.
- The runbook's peek wait is tied to the lead constant. Fails when: Step 3.9's test passes after `MOMENT_LEAD_SECONDS` or the runbook figure is changed alone (check by editing the figure under a control, then restoring).
- The `interruptGrace` seam is gone. Fails when: `grep -rn interruptGrace scripts/spikes/s2` prints a line.

## Bug Class and Guard

N/A - change: no defect class is fixed; the new tests guard the new behaviour.

## Risks

- A false positive turns a good trial into a not-measured one (for example a second execution the scaler starts for the same message, or a list latency that shows an early start only at cleanup) — Mitigation: `noteEarlyStarts` on the cleanup list and early starts in `used` (Steps 2.3-2.4); clean-run assertions (Step 3.8); the log names each execution, so the operator can judge; the trial is rerun, not failed, so the cost is time, not a wrong verdict.
- The hosted scaler does start two executions for one message (`parallelism`/replica behaviour unknown, What is VERIFY) and every trial reads not-measured — Mitigation: the log line and `foreignTrials` make it visible on the first trials; the runbook says to stop and look; recorded in DECISIONS item 3 as a reading for David.
- The sample results files drift from what the harness writes — Mitigation: Step 1.4 updates both; `s2.test.mjs:384` deep-equals them.
- `node scripts/check.mjs` needs installs that may reach the network (D6) or a Bicep CLI that is missing — Mitigation: Step 6.2 uses the local cache and stops on a network need; a failure outside the slice's files is recorded, not worked around.
- A negative-control restore silently overwrites another edit — Mitigation: restore by reverting the one edit and checking `git diff` against the expected change, rerun the suite green after each control.
- CRLF on the Windows tree breaks the runbook tie test — Mitigation: the test reads the doc with `\r\n` folded, as `s2.test.mjs:910` already does.

## Open Decisions (resolve before implementing)

- Flag a foreign execution of any status, not only RUNNING — Recommended: any status (a foreign run that ended fast is still another trigger's in the window); stopping stays RUNNING-only. Impact if deferred: a fast foreign run would still count as measured. Assumed recommended (unattended; research Open Decisions 1).
- Accept the residual (a foreign execution not yet started when the cleanup lists the executions stays unseen) — Recommended: accept and state it in the runbook and DECISIONS; closing it needs a post-match observation window, which widens the harness. Impact if deferred: none for this slice. Assumed recommended (research Open Decisions 2).
- F-m2 route — Recommended: the 90 s wait (no unverified az shape), not an approximate message count. Assumed recommended (research Alternative C).
- F-m3 route — Recommended: remove the seam rather than correct the comment. Assumed recommended (research Open Decisions 3).

## Out of Scope

- Async az calls, an execution-name marker, matching pulls to trials by execution name — Reason: deferred in round 4's review "Follow-Up Work"; the task says do not widen the harness.
- A post-match observation window to close the residual — Reason: widens the harness and lengthens every trial.
- Aborting the run at the first foreign execution — Reason: the task names the interrupted-trial treatment (research Alternative B).
- Excluding a foreign execution's pulls from the `pulls` denominator — Reason: the pulls command reads executions in the window, not trial verdicts; not named by the task.
- The review's NOTE rows (RT4, RT5, RT6, RT8, RT10, RT11, RT14, RT16, RT18-RT20) — Reason: not part of these three minors (research §Potential Next Research).
- `apps/`, `packages/`, `services/`, `infra/` — Reason: task file ownership.
- Any az, gh or eas call, deploy, network call or git remote — Reason: D6 bounds in the task.
