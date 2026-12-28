<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-spike-s2-hosted-r4 | agent: research:wp4-spike-s2-hosted-r4 -->
# Research: Spike S-2 rework round 4 (fix the round-3 review)

**Commit:** b47c00b6997e3a09104ac54d77257ae81b42824c (rounds 1 to 3 staged on top, not committed)
**Branch:** run/wp4-spike-s2-hosted-r4
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-spike-s2-hosted-r4)
**Date:** 2026-12-28

Round 4 fixes the open findings of `.rpi-tracking/reviews/2026-12-28/wp4-spike-s2-hosted-r3-review.md`: F-M2 (RT19, a failed pull's own Pulling line counts as a pull), the Ctrl-C-during-az item (a), and minors RT20, RT24, RT25, RT32. The repo has no CLAUDE.md-independent platform scripts; checks are `node scripts/check.mjs` and `node --test scripts/spikes/s2/s2.test.mjs`. Line citations are on the staged worktree.

## Scope and Success Criteria

- Scope: `scripts/spikes/s2/` (lib.mjs, measure.mjs, s2.test.mjs, samples), `docs/spikes/S-2.md`, the slice's DECISIONS section (add rework round 4). Out: apps/, packages/, infra (unchanged), any new dependency, any widening of the harness, any cloud call (D6).
- Assumptions: (1) the review's kubelet shape (a `Pulling image` line, then `Successfully pulled` or `Failed to pull image`) is right; it is unverifiable offline (review lower-confidence note, 75). (2) Item (a) is already fixed in code by round 3 (see Q1); round 4 hardens and documents it, it does not redo it. (3) Work is unattended; each choice is logged in DECISIONS and may be overturned by David.
- Success criteria for this research:
  - the planner can edit without re-investigating: each finding has the file:line, the chosen fix and its negative control;
  - the selected approach is supported by cited evidence.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs` exists on the platform but exited 128 against a stale r2 worktree path in its repo list (not a git repository), so it did not run cleanly; searched by hand in the worktree instead: `git log --all -i -F --grep=jobPulls` printed nothing, `git branch -a --list "*s2-hosted*"` lists only this slice's own run branches (rounds 1 to 4, same change in progress, the intended rework). No same-change hit outside the slice.
- Task kind: change - STAGE-INPUT `taskKind`.
- Premise: CONFIRMED - (a) `lib.mjs:526-527`: `jobPulls` keeps `pulled` and `pulling` rows, and `pulls` is the pulled count or, when zero, the pulling count; a Pulling line plus a Failed line therefore gives pulls 1 (the review's probe says pass, pulls 1, 0.02 per execution). (b) `measure.mjs:493-498`: `cleanupTrial` stops every RUNNING execution started since the put (less slack), with no ownership check; `lib.mjs:226-231` `matchTrial` takes the first unused execution after visible less slack. (c) `measure.mjs:451,463`: the caps exist; `s2.test.mjs:777-812` asserts only upper bounds, and the history is 100 older plus one early start per trial, so no window exceeds 5 executions or 6 changed views (the review's scratch control passed without the caps). (d) `s2.test.mjs:781` holds `660 * 1024`; `docs/spikes/S-2.md:103` states "660 KB" separately. (e) `measure.mjs:288-304` `pendingInterrupt` is a fixed 250 ms timer, runbook line "the harness waits 250 ms" exists in "If a step fails" but not its failure effect.

## Research Questions

1. Is item (a) (a press during a synchronous az call reads errored) still open in the code?
2. What is the smallest correct pull count that makes a window of failed pulls alone read not-measured, and a failed-then-retried execution read one pull?
3. How should the trial match and the cleanup take only this trial's execution (RT20)?
4. How do tests reach `MAX_KEPT_EXECUTIONS` and `MAX_KEPT_LISTS` and fail with the caps removed (RT24)?
5. How is the 660 KB bound made one constant, tied to the runbook (RT25)?
6. What does the runbook say about the 250 ms grace (RT32)?
7. Which earlier negative controls must be rerun, and where do they live?

## Selected Approach

**Count completed pulls only; keep (a)'s round-3 fix and add a real-shape late-press test; refuse a trial window that already holds a running execution; cap tests by burst and churn fakes; one exported bound constant tied to the runbook; document the grace.**

**Rationale:**

- Q1 (a): round 3 already fixed it. In the trial's catch, `await pendingInterrupt(deps)` runs before the failure is classified (`measure.mjs:404-416`), and the test at `s2.test.mjs:860-905` makes the az call return status 130 and fires the press one turn later, once on a list and once on a put, with the log line `an az call ended with the Ctrl-C` asserted (`:903`). The review confirms it fixed (Re-review 2, "F-M1, fixed"). The task's (a) text matches round 2's finding; round 4 does not change the mechanism. Alternatives to the grace (async az, `azRunnerAsync` at `measure.mjs:803` already exists) would make the run loop async for every call: widening, rejected (Alternatives). Round 4's contribution is RT32: say in the runbook that the grace is 250 ms and what a miss looks like, and add one test where the press lands several event-loop turns after the az failure (still inside the grace) so the test is not a one-turn timing coincidence. A press arriving later than the grace still reads failed; the runbook says to read the log line.
- Q2 (RT19): `pulls` = the number of `pulled` rows of measured jobs, and nothing else; delete the `pulling` fallback (`lib.mjs:527`). `pulling` rows stay parsed (the docstring at `:286-290` is corrected: a `pulling` row is an attempt's start, never a completed pull). The allowance observation `noJobPulls` becomes "no pulled row of a measured job", so a window with failed pulls alone, or Pulling lines alone, reads `not-measured` (the review's recommended outcome and DECISIONS 16's), with a note that names the counts (`N failed, M started, none completed`). The allowance row also reports `failedPulls` so the failures stay visible beside a pass in a mixed window. Retry shape (Pulling, Failed, Pulling, Pulled for one execution) reads pulls 1 by construction. This also fixes RT29 and RT31 (an under-count when pulled lines mix with Pulling-only ones), because only pulled rows are ever counted. The fallback existed only for a window where the success line is missing; counting an attempt start there overstates certainty, and the runbook already tells the operator to confirm the query found `Successfully pulled` lines (S-2.md:104 query note).
- Q3 (RT20): two cheap parts, no new matching machinery. (i) A precondition in the runbook: no manual run of the measured job and no tick enqueue to its queue during the jobs commands. (ii) The harness enforces it at the one point it can see: before trial 1's put, list the job's executions and refuse (throw before any put, results still written with zero trials, exit nonzero with a log line naming the running executions) when any is in a running status. Cleanup keeps its window rule because a trial's own scaler restarts and early starts must be stopped (a left message "keeps starting executions", DECISIONS 8). An execution that started in the window and is neither the matched one nor an early start is logged by cleanup as `extra execution in the trial window` so a foreign trigger is visible in the log; it is still stopped, which the runbook states. This is "the runbook precondition, and the script refuses when an unexpected execution appears" from the task, as far as an offline harness can.
- Q4 (RT24): two new tests on the existing `fakeAz` (`s2.test.mjs`, options `history`, `earlyStarts`, `liveOnly`). A burst case: more than 5 executions inside one trial's window (the fake returns, say, 8 started inside the window), assert `omitted === 3`, `executions.length === MAX_KEPT_EXECUTIONS`. A churn case: status or name changes across more than 6 polls (the fake flips a status each poll), assert `kept.length === MAX_KEPT_LISTS` and `droppedLists > 0`. Negative controls: strip each cap in a scratch copy and see its test fail (the cap lines `measure.mjs:451,463`).
- Q5 (RT25): export `RAW_BOUND_KB = 660` (with a per-trial companion `RAW_TRIAL_KB = 13`) from `measure.mjs` beside `MAX_KEPT_*` (`:82-83`); the size test reads it (replacing `s2.test.mjs:781`); a new test reads `docs/spikes/S-2.md` and asserts the runbook sentence quotes both figures, the pattern the VERIFY-query test already uses for `pullQuery` (named in the review, F-m4). Editing either copy then fails a test.
- Q6 (RT32): the runbook "If a step fails" paragraph (S-2.md, the sentence "the harness waits 250 ms") gains: a trial that reads `failed` right after a Ctrl-C may be an interrupted one (a slow listener, or on Windows a `Terminate batch job (Y/N)?` prompt from `cmd /c az`); check its log line and rerun the trials. A test ties the sentence to `INTERRUPT_GRACE_MS` (exported at `measure.mjs:301`).

**Pattern reference:** `s2.test.mjs` VERIFY-query test (reads the runbook text against `pullQuery`); `lib.mjs:263` `PULL_LINE` as the one filter shared by query and parser; negative-control tests at `s2.test.mjs:814,860`.

**Implementation impact (preview, not a plan):**

- `scripts/spikes/s2/lib.mjs`: `pullsVerdicts` (`:521-575`) count and note, `parsePullRows` docstring (`:286-290`).
- `scripts/spikes/s2/measure.mjs`: exported bound constants (`:82-83` region), pre-trial-1 running-execution refusal in `jobs` (`:~372`), extra-execution log in `cleanupTrial` (`:493`).
- `scripts/spikes/s2/s2.test.mjs`: the new RT19 tests (real shapes), the cap tests, the bound tie, the late-press test, the pre-trial refusal test; the existing failed-pull test (`:157-175`) stays, and the sample `pull-rows.json` keeps working because its rows are Pulling plus Pulled.
- `docs/spikes/S-2.md`: precondition 4 (jobs triggers), the pull-allowance sentence in step 8, the "If a step fails" grace sentence, the bound figures.
- `docs/DECISIONS.md`: the slice's W8 section, a "Rework round 4" item; item 16's text stays true (`:704` family), amended to say only completed pulls count.
- No change to infra, services/api, apps/, packages/.

## Evidence

### Codebase

- `scripts/spikes/s2/lib.mjs:260-264` — `PULL_LINE = /pull/i`, `FAILED_PULL`, `PULLED`: the query's own substring test, failed tried first.
- `scripts/spikes/s2/lib.mjs:292-317` — `parsePullRows`: kinds `failed|pulled|pulling|unparsed`; `job` set only from `JobName_s`.
- `scripts/spikes/s2/lib.mjs:526-527` — `jobPulls` keeps `pulled` and `pulling`; `pulls = pulled count || pulling count`: the RT19 defect.
- `scripts/spikes/s2/lib.mjs:538-553` — `noJobPulls` and the `pullsPerExecution` / note logic the fix keeps; the note text is where counts of failed and started rows go.
- `scripts/spikes/s2/s2.test.mjs:146-150` — the sample test (Pulling then Pulled per execution); `:157-175` the failed-pull test, whose failed lines have no Pulling line first (the unrealistic shape the review names).
- `scripts/spikes/s2/measure.mjs:82-83` — `MAX_KEPT_LISTS = 6`, `MAX_KEPT_EXECUTIONS = 5`, exported; `:440-470` `executionSummary` applies them (`:451-452`, `:463`).
- `scripts/spikes/s2/measure.mjs:288-304` — `INTERRUPT_GRACE_MS = 250`, `pendingInterrupt`; `:404-416` the catch that awaits it before classifying.
- `scripts/spikes/s2/measure.mjs:486-518` — `cleanupTrial`: deletes the message, lists, stops every RUNNING execution started since put less slack.
- `scripts/spikes/s2/measure.mjs:803-826` — `azRunnerAsync` exists (used by the ws hold's replica sampling), `azRunner` is `spawnSync`.
- `scripts/spikes/s2/s2.test.mjs:860-905` — the F-M1 control: az returns 130, press one `setImmediate` later, list and put.
- `scripts/spikes/s2/s2.test.mjs:777-812` — the 50-trial size test with `RAW_BOUND_BYTES = 660 * 1024` at `:781`.
- `docs/spikes/S-2.md:38` precondition 4 (names users, not jobs); `:82` pull wording; `:103` "under 13 KB a trial, under 660 KB for 50 trials"; "If a step fails" paragraph with the 250 ms sentence.
- `docs/DECISIONS.md:704` and `:734` — decision 16 / F-m1: failed pulls alone read not-measured, never pass.

### External

- None. The kubelet log shape is the review's claim and is a VERIFY item on the first hosted run (this slice makes no cloud call).

### Conventions Observed

- Verdict rows are `not-measured` with a `note` when the input was never observed (`lib.mjs:545-553`); one exported constant shared by code, test and runbook (`PULL_FILTER`, `MAX_KEPT_*`).
- Negative controls are named tests that fail when the guarded line is removed (`s2.test.mjs:814,860`); the changes log lists each with its result.
- Earlier rounds' controls (from the round changes logs under `.rpi-tracking/changes/`): the rework must rerun them all and list them. The planner reads those three logs for the exact list; round 3's are N4-1 and N4-2 (the F-M1 control) and the per-round controls named in `wp4-spike-s2-hosted-r3-changes.md`.

## Alternatives Evaluated

### Alternative A: make every az call asynchronous (item (a) by construction)

- Summary: run `az` through `azRunnerAsync` in `jobs`, so the event loop sees SIGINT while the child runs and the flag is set before the call settles.
- Pros: removes the 250 ms timer.
- Cons: `az` is called synchronously from `resolveTarget`, `listExecutions`, `cleanupTrial` and the parsers; all become async. Even then a signal and a child `close` are separate events with no ordering guarantee, so a short grace would remain.
- Rejected because: the task says do not widen the harness; round 3's grace already passes its control and the review marks F-M1 fixed. The grace is documented (RT32) instead.

### Alternative B: read the az exit shape (130, 0xC000013A, signal SIGINT) as interrupted

- Summary: classify an az failure with an interrupt-shaped exit as interrupted without waiting for the listener.
- Pros: independent of timing.
- Cons: the exit codes are unverified on a real `az` and `cmd /c` (RT23 is VERIFY); a wrong code silently hides a real failure.
- Rejected because: unverifiable offline; recorded under Potential Next Research.

### Alternative C: keep the Pulling fallback but pair it with a following Failed row per execution

- Summary: the review's "one way": count a pulling row unless a later failed row follows for the same execution.
- Pros: counts an attempt whose success line is missing.
- Cons: more state (per-execution ordering by time, ties at the same second); a Pulling row with neither outcome is an in-progress or lost attempt, not a completed pull.
- Rejected because: completed-pull counting is simpler, is what the task asks ("count only completed pulls"), and fixes RT29 and RT31 as a side effect.

### Alternative D: a trial marker in the execution name for RT20

- Summary: have the trial's message carry a marker and match on it.
- Rejected because: the job consumes nothing and the execution list shows no message content; the execution name is the platform's. No marker is observable.

## Open Decisions for the User

- Pre-trial refusal (RT20): the harness refuses when a measured job already has a running execution at the start of the run; a manual run in the middle of a run is still only a runbook precondition. Recommendation: accept; the cleanup logs extra executions. Alternative: refuse before every trial (risks a false refusal while the previous stop is still settling).
- Window of failed pulls alone reads `not-measured` (not `fail`): recommendation: not-measured, as DECISIONS 16 states; David may prefer `fail` once real logs show whether the failures are the image's.
- Exit-shape recognition for a Ctrl-C (Alternative B): defer to the first hosted run.
- Whether the first hosted run needs a window mixing cached and cold executions: the allowance reads `not-measured` if every execution reused a cached image (no pulled row), which is the same as before.

## Potential Next Research

- The real `ContainerAppSystemLogs` wording for a pull attempt, a retry and a failure — Reason: the fix rests on the review's kubelet shape. Reference: review lower-confidence note, `docs/spikes/S-2.md:82`, first hosted run VERIFY.
- The exit status and prompt behaviour of `cmd /c az` on a Ctrl-C (RT23, Alternative B) — Reason: would allow a timing-independent classification. Reference: review lower-confidence note 2.
- Matching pulls to measured trials by execution name — Reason: only the denominator is per-execution today. Reference: round 3 plan Out of Scope.
