<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-spike-s2-minors | agent: implement:wp4-spike-s2-minors -->
# Changes: wp4-spike-s2-minors (the three minors of S-2 round 4)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp4-spike-s2-minors-plan.md`
**Implementation date:** 2026-12-28
**Cadence:** run-to-handoff (unattended workflow stage; nobody to pause for)

Repository: cotraining, worktree `C:/dev/af-wt/wp4-spike-s2-minors`, branch `run/wp4-spike-s2-minors`, base 313dd99. Rules and commands from the worktree's `CLAUDE.md`. The `Agent` tool is not available to this role: everything ran in this agent's own context.

## Summary

Round 4's three minors are fixed before the hosted run. F-m1: a jobs trial whose window holds an execution it did not start (another trigger of the job) is now marked `foreignExecution: true`, left out of every jobs row and counted in `foreignTrials` with a `foreignNote`, as an interrupted trial is; a run of only such trials reads `not-measured`. One pure helper (`lib.mjs` `foreignExecutions`) decides it, used at match time (catches a stranger that started first and was matched as the trial's own) and at the cleanup (catches one that appears after the match, of any status). F-m2: runbook step 12 now says to peek no earlier than 90 s after the last `jobs` command ended, tied to `MOMENT_LEAD_SECONDS` by a test. F-m3: the unused `interruptGrace` seam and its stale docstring are removed. The slice is recorded in a new DECISIONS section. Nothing was deployed or called; no az, gh or eas; synthetic data only.

Rework round 2 (this slice's own review, `.rpi-tracking/reviews/2026-12-28/wp4-spike-s2-minors-review.md`) fixed all six findings inside the owned paths: the runbook's rerun advice now says a moment run with any foreign trial is repeated whole (F-M1); the starts-first case is pinned honestly, with live-only tests for what is caught at the match, what is caught at the cleanup and the limit where neither sees it, and the runbook and DECISIONS say so (F-M2, F-m4); a foreign trial that errored stays a failed trial (F-m1); the cleanup test is now isolated by control B (F-m2); and the module-level `WeakMap` is a per-trial set (F-m3). Suite 81/0, `check.mjs` exit 0, five controls each fail the tests they should.

## Changes

### Added

- `docs/DECISIONS.md` — new section `## W9 decisions (slice wp4-spike-s2-minors, 2026-12-28)`, five items, before `## David's decisions`.

### Modified

- `scripts/spikes/s2/lib.mjs` — new exported `foreignExecutions(trial, executions, used)`; `jobsVerdicts` leaves `foreignExecution` trials out and counts `foreignTrials` (a trial both interrupted and foreign counts once, as interrupted); `trialsRow` carries `foreignTrials` and a `foreignNote`; docstring names the flag.
- `scripts/spikes/s2/measure.mjs` — imports `foreignExecutions`; new `markForeign` (logs each stranger once per trial through a per-trial `reported` set since rework round 2, round 1 used a `WeakMap`; sets `trial.foreignExecution`); called after the match in the poll loop and in `cleanupTrial` over the whole cleanup list (which now also runs `noteEarlyStarts`); a trial's early starts join `used` after its cleanup; the per-trial log line gets the suffix `(foreign execution in the window: left out of the rows; rerun)`; `pendingInterrupt` loses the `deps.interruptGrace` branch and its docstring sentence (F-m3); `cleanupTrial` docstring updated.
- `scripts/spikes/s2/s2.test.mjs` — `fakeAz` option `foreignFirst`; helpers `jobsResults`, `stoppedNames`, `cleanupListEditor`, `stranger`; 7 new tests (below); the existing foreign test extended and renamed; clean-run assertions on the 50-trial, burst and churn tests; the runbook tie test extended to the peek wait and the foreign-line words; the `interruptGrace` assertion and comment removed.
- `scripts/spikes/s2/samples/results-over.json`, `scripts/spikes/s2/samples/results-pass.json` — `"foreignTrials": 0` in each jobs row (the sample deep-equal at `s2.test.mjs` `recomputeVerdicts`).
- `docs/spikes/S-2.md` — precondition 4 (what the check does, the flag, the residual), step 12 (the 90 s peek wait), "If a step fails" (what the line means, `foreignTrials`, not-measured, rerun those trials).

### Removed

- None (the `interruptGrace` seam is removed inside `measure.mjs`, listed above).

New tests: `foreignExecutions returns only the executions in the window that the trial did not start`; `foreign trials are left out of every jobs row and counted; only foreign reads not-measured`; `the verdict command honours a stored foreignExecution flag`; `a foreign execution that appears after the match flags the trial at cleanup, whatever its status`; `a foreign execution that starts first is matched as the trial's own, and the match-time check flags the trial`; `a foreign execution that starts first is caught at cleanup too, and named once`; `a mixed run: one flagged trial among clean ones keeps the clean trials on the lead row`. Extended: `an execution of another trigger in a trial window is logged, stopped, and leaves the trial out of the rows`; `the runbook quotes the raw bound, the interrupt grace and the peek wait the harness uses`.

## Validation

### Phases 1 to 3: harness and tests

- `node --test scripts/spikes/s2/s2.test.mjs` — pass: 79 tests, 79 pass, 0 fail (baseline 72; 7 new).
- `grep -rn interruptGrace scripts/spikes/s2` — prints nothing.

### Phase 4: negative controls

Run by a script that changes one anchor, runs the suite, restores the exact bytes and checks the restore by hash; `git diff | sha256sum` was identical before and after (5f1e1dee…), and the suite was 79/0 afterwards.

- **A: the foreign-execution exclusion removed** (`foreignExecutions` returns `[]`) — 73 pass, 6 fail: the `foreignExecutions` unit test; `an execution of another trigger … leaves the trial out of the rows`; `… appears after the match flags the trial at cleanup …`; `… starts first is matched as the trial's own, and the match-time check flags the trial`; `… starts first is caught at cleanup too, and named once`; `a mixed run …`. As the plan expected.
- **B: no cleanup check** (the `markForeign` call in `cleanupTrial` removed) — 77 pass, 2 fail: `… appears after the match flags the trial at cleanup …`, `a mixed run …`. The match-time test passes.
- **C: no match-time check** (the call in the poll loop removed) — 78 pass, 1 fail: `… starts first is matched as the trial's own, and the match-time check flags the trial`. The cleanup test passes.
- **D: `jobsVerdicts` keeps foreign trials** (filter removed) — 73 pass, 6 fail: `foreign trials are left out of every jobs row …`, `the verdict command honours a stored foreignExecution flag`, the extended foreign test, the after-match test, the starts-first match-time test, the mixed run.
- **E: runbook peek wait changed alone** (90 s to 60 s) — 78 pass, 1 fail: the runbook tie test.
- **F: the possible-own rule for an unmatched trial removed** (see Additional or Deviating Changes) — 77 pass, 2 fail: `cleanup runs when the runner fails mid-trial` (an errored trial would have turned unmeasured) and the `foreignExecutions` unit test.

### Phase 6: project-wide validation

- `npm ci --offline --no-audit --no-fund` — pass (1430 packages from the local cache; no network, D6).
- `uv sync --offline --project services/api` — pass (from the local cache).
- `git add -A scripts/spikes/s2 docs/spikes/S-2.md docs/DECISIONS.md` — staged, not committed.
- `node scripts/check.mjs` (slice staged) — first run: 17 steps ok, `mobile test` FAIL on one jest 5 s timeout in `apps/mobile/components/PactBand.test.tsx` (`draws %j with its words and its own mark`), a file this slice does not touch, on the first run after `npm ci` (cold transform cache). Second run: exit 0, `all 18 steps ok (--fast)`, including `secret scan ok` and `scripts test ok`.
- `git status --short` — only the seven files above (staged) and the untracked `.rpi-tracking/` research and plan; nothing under `apps/`, `packages/`, `services/` or `infra/`.

### Rework 2: harness, tests and controls

- `node --test scripts/spikes/s2/s2.test.mjs` — pass: 81 tests, 81 pass, 0 fail (79 before; new: `limit: a foreign execution that starts first goes unseen when the trial's own has not started by the cleanup`, `a foreign trial that errored stays a failed trial, and the run exits 1`; reworked: the two starts-first tests; extended: `foreign trials are left out …` and the runbook tie test).
- Negative controls, by a script that changes one anchor, runs the suite, restores the exact bytes and checks each restore by hash; `git diff | sha256sum` was `85f5aa16…` before and after:
  - **A: the foreign-execution exclusion removed** (`foreignExecutions` returns `[]`) — 74 pass, 7 fail: the `foreignExecutions` unit test; `an execution of another trigger …`; `… appears after the match flags the trial at cleanup …`; `… starts first is matched as the trial's own, and the match-time check flags the trial`; `… starts first, alone at the match, is caught at cleanup once the trial's own has started`; `a foreign trial that errored stays a failed trial, and the run exits 1`; `a mixed run …`.
  - **B: no cleanup check** — 77 pass, 4 fail: `… appears after the match …`; `… starts first, alone at the match, is caught at cleanup …` (F-m2: now isolated); `a foreign trial that errored …`; `a mixed run …`.
  - **C: no match-time check** — 80 pass, 1 fail: `… starts first is matched as the trial's own, and the match-time check flags the trial` (now on a live-only list).
  - **D: a foreign trial that errored left out of the rows again** (`&& !t?.error` removed) — 79 pass, 2 fail: `foreign trials are left out of every jobs row …` (its errored case) and `a foreign trial that errored stays a failed trial, and the run exits 1`.
  - **E: the runbook's rerun advice changed back towards a top-up** — 80 pass, 1 fail: the runbook tie test.
  - The limit test passes under every control by design: it pins what the harness does not catch, and fails only when a change closes the case (and must then update the runbook).
- `git add -A scripts/spikes/s2 docs/spikes/S-2.md docs/DECISIONS.md` then `UV_OFFLINE=1 npm_config_offline=true node scripts/check.mjs` — exit 0, `all 18 steps ok (--fast)` on the first run (offline, D6). `git status --short`: the seven slice files staged and the untracked `.rpi-tracking/` files; nothing under `apps/`, `packages/`, `services/` or `infra/`.

### Manual verification (pending human)

- The runbook's precondition 4, step 12 and "If a step fails" read as one consistent instruction to an operator at the hosted run (what the line means, that the trials are rerun, when to peek) — How to verify: read `docs/spikes/S-2.md` precondition 4, step 12 and the "If a step fails" paragraph — Status: **pending human verification**
- The 90 s wait is enough on the hosted queue — How to verify: at the hosted run, step 12's peeks after the wait return `[]`, or show the left message — Status: **pending human verification**

## Rework 2

Work list: `.rpi-tracking/reviews/2026-12-28/wp4-spike-s2-minors-review.md` (Needs Rework: F-M1, F-M2, F-m1 to F-m4). Every item was fixed; none deferred.

| Finding | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `docs/spikes/S-2.md`, `scripts/spikes/s2/s2.test.mjs` | "If a step fails": `verdict` reads one results file and never combines two; `job-moment-fires` needs 50 measured trials in that file, so a moment run with any foreign trial is repeated whole (about 3.5 hours); a shorter top-up reads only as its own run. The self-contradicting top-up advice is gone. No multi-file `verdict` (it would widen the harness). The runbook tie test now pins the new sentence (`only a whole new ${MOMENT_TRIALS_REQUIRED}-trial run`, `A shorter top-up run reads only as its own run`), which also answers the lower-confidence note on RT13. |
| F-M2 (RT6, RT2, RT3, RT7, RT9) | `scripts/spikes/s2/s2.test.mjs`, `docs/spikes/S-2.md`, `docs/DECISIONS.md` | `fakeAz` `foreignFirst` takes a number (seconds after visible). The match-time test now uses `liveOnly: true` with the stranger at +29 s and the own at +30 s, so both start within one 2 s poll, a list a real `az` can return. New limit test (`liveOnly`, stranger at +10 s): the trial is not flagged and reads measured with the stranger's 10 s, as the review verified. Precondition 4, DECISIONS item 1 and residual item 3 now say a starts-first stranger is caught only when the trial's own has started by the match's poll or the cleanup's list, and otherwise reads measured with the stranger's latency; precondition 4 prevents it. Closing the case stays out of scope. |
| F-m1 (RT10, RT14, RT15, RT8) | `scripts/spikes/s2/lib.mjs`, `scripts/spikes/s2/s2.test.mjs`, `docs/spikes/S-2.md`, `docs/DECISIONS.md` | Chose the first option: `jobsVerdicts` keeps a foreign trial that errored in the rows (a failed trial; `foreignTrials` counts only the foreign trials left out), so the run reads `fail` and `verdict` exits 1. The runbook's "recorded with its error as a failed trial" sentence now holds and says so; DECISIONS item 6. Tests: a unit case in `foreign trials are left out …` and the run-level `a foreign trial that errored stays a failed trial, and the run exits 1`. |
| F-m2 (RT12) | `scripts/spikes/s2/s2.test.mjs` | The cleanup test now uses `liveOnly: true` (the match's poll cannot list the own) and gives the cleanup's list the own execution, as when it has started by then; it asserts the `CLEANUP` prefix and no match-time line. Control B now fails it. Renamed `a foreign execution that starts first, alone at the match, is caught at cleanup once the trial's own has started`. |
| F-m3 (RT16) | `scripts/spikes/s2/measure.mjs` | The module-level `WeakMap` is replaced by `reported`, a `Set` created per trial in the `jobs` loop and passed to `markForeign` and `cleanupTrial`. Nothing new enters the written results. |
| F-m4 (RT3, RT7) | `docs/spikes/S-2.md`, `docs/DECISIONS.md` | Fixed by F-M2's doc correction. |

No stray paths: every dirty path at the start of this round was this slice's own (round 1).

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `lib.mjs` `foreignExecutions` (plus the possible-own rule, see deviations) |
| Step 1.2 | `[x]` | `lib.mjs` `jobsVerdicts` |
| Step 1.3 | `[x]` | `lib.mjs` `trialsRow`, docstring |
| Step 1.4 | `[x]` | both sample results files |
| Step 2.1 | `[x]` | `measure.mjs` `markForeign` (`WeakMap` of reported names) |
| Step 2.2 | `[x]` | `measure.mjs` poll-loop match block |
| Step 2.3 | `[x]` | `measure.mjs` `cleanupTrial` |
| Step 2.4 | `[x]` | `measure.mjs` `finally`: early starts join `used` |
| Step 2.5 | `[x]` | `measure.mjs` per-trial log suffix |
| Step 2.6 | `[x]` | `measure.mjs` `pendingInterrupt`; `s2.test.mjs` assertion and comment |
| Step 3.1 | `[x]` | three unit tests |
| Step 3.2 | `[x]` | `fakeAz` `foreignFirst` |
| Step 3.3 | `[x]` | after-match test (`--cooldown 0` added to keep it short) |
| Step 3.4 | `[x]` | starts-first match-time test |
| Step 3.5 | `[x]` | starts-first cleanup test |
| Step 3.6 | `[x]` | existing foreign test extended; its log assertion widened (see deviations) |
| Step 3.7 | `[x]` | mixed-run test |
| Step 3.8 | `[x]` | 50-trial, burst, churn assertions |
| Step 3.9 | `[x]` | runbook tie test |
| Step 4.1 | `[x]` | control A |
| Step 4.2 | `[x]` | controls B, C, D (and E, F) |
| Step 5.1 | `[x]` | `S-2.md` precondition 4 |
| Step 5.2 | `[x]` | `S-2.md` "If a step fails" |
| Step 5.3 | `[x]` | `S-2.md` step 12 |
| Step 5.4 | `[x]` | `DECISIONS.md` new section |
| Step 6.1 | `[x]` | suite 79/0, grep empty, status clean |
| Step 6.2 | `[x]` | offline installs, `check.mjs` exit 0 on the second run |
| Step 6.3 | `[x]` | a regex escape lost in the patch script fixed inline |
| Step 6.4 | `[x]` | nothing beyond minor; the first-run mobile timeout is outside the slice (recorded above) |
| Rework 2: F-M1 (added) | `[x]` | `S-2.md` rerun advice; tie test |
| Rework 2: F-M2 (added) | `[x]` | live-only starts-first tests and the limit test; `S-2.md`, `DECISIONS.md` |
| Rework 2: F-m1 (added) | `[x]` | `lib.mjs` `jobsVerdicts`; two tests; docs |
| Rework 2: F-m2 (added) | `[x]` | cleanup test isolated by control B |
| Rework 2: F-m3 (added) | `[x]` | `measure.mjs` per-trial `reported` set |
| Rework 2: F-m4 (added) | `[x]` | with F-M2 |
| Rework 2: validation (added) | `[x]` | suite 81/0, controls A to E, `check.mjs` exit 0 |

## Additional or Deviating Changes

- **Possible-own rule for an unmatched trial** in `foreignExecutions`: when the trial has no match, the execution `matchTrial` would pick (from visible, not in `used` or the early starts) is treated as the trial's own.
  - Reason: as planned, the cleanup check flagged the existing `cleanup runs when the runner fails mid-trial` trial (its own execution shows only at the cleanup), which turned an errored, failed trial into an unmeasured one and hid the error. The same would hide a trial that got no execution in time but whose execution starts just before the cleanup. A failed trial must stay failed. Control F shows the existing test fails without the rule.
  - Trace: Step 1.1.
- **Step 3.6's log assertion widened** to `/(CLEANUP|trial 1:) extra execution in the trial window: caj-cotraining-moment-manual1 /`.
  - Reason: in that test the stranger is already in the match's list, so the match-time check names it first, and Step 3.5's "each name once per trial" means the cleanup does not repeat it. The plan's "keep its assertions" and "named once" conflict; the name-once rule was kept and the assertion takes either prefix.
  - Trace: Steps 3.5, 3.6.
- **Step 3.3 uses `--cooldown 0`** (the plan named none): shorter, and it also runs the after-match check where an earlier trial's match sits in the window.
  - Trace: Step 3.3.
- **Runbook and DECISIONS name one more residual:** a stranger that starts between the put and the visible time reads as an early start (the existing classification, unchanged by this slice).
  - Reason: found while reading the foreign test's output (trial 2 listed trial 1's stranger as an early start, as it did before this slice). Recorded, not changed: changing it widens the harness.
  - Trace: Step 5.1, Step 5.4.
- **`npm ci` and `uv sync` ran with `--offline`**, so the installs could not reach the network (D6).
  - Trace: Step 6.2.

## Blockers

None.

## Release Summary

Seven files changed in the cotraining worktree (rework round 2 changed the same seven), all staged, none committed: `scripts/spikes/s2/lib.mjs`, `measure.mjs`, `s2.test.mjs`, the two sample results files, `docs/spikes/S-2.md` and `docs/DECISIONS.md`. No deploy, no migration, no infrastructure or app change, no az call. Results files the new harness writes carry `foreignTrials` on every jobs row (and `foreignExecution: true` on a flagged trial); the `verdict` command recomputes them. For the operator at the hosted run: a trial whose line ends `(foreign execution in the window: left out of the rows; rerun)` was not measured; end the other trigger and repeat the whole run (a moment run needs 50 measured trials in one results file; a top-up never combines). A foreign trial that errored still reads failed. A stranger that starts first is caught only when the trial's own has started by the match's poll or the cleanup's list; precondition 4 is what prevents the rest. Wait 90 s after the last `jobs` command before step 12's peeks.
