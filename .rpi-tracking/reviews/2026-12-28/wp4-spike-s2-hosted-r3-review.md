<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-spike-s2-hosted-r3 | agent: review:wp4-spike-s2-hosted-r3 -->
# Review: Spike S-2 rework round 3 (fix the round-2 review)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp4-spike-s2-hosted-r3-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-28/wp4-spike-s2-hosted-r3-changes.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp4-spike-s2-hosted-r3-research.md`
**Reviewed at commit:** 0619c42dff762115f301cc293351e806e755b3aa with rounds 1, 2 and 3 staged, worktree C:/dev/af-wt/wp4-spike-s2-hosted-r3, branch run/wp4-spike-s2-hosted-r3
**Review date:** 2026-12-28

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 1
- Minor: 4

This is review round 2 of this run. Round 1's two findings are fixed, and I read each fix in the code: F-M1 (RT1, RT2, a Ctrl-C that ends an in-flight az call) and F-m1 (RT4, failed-pull rows). The 64 harness tests pass, and node infra/verify.mjs passes. One major stands, a residual of the F-m1 fix. In a real kubelet log, a failed pull is preceded by a Pulling image line for the same attempt. The harness counts that Pulling line as a pull when the window has no pulled line. So a window whose only pulls failed reads pull-allowance pass. DECISIONS item 16 and the runbook both say such a window reads not-measured, never pass. I reproduced it on the harness's own functions (F-M2). The fix is small and stays in this slice's files. The four minors are a runbook sentence on other job triggers, the untested raw caps, the bound stated in two places, and a runbook sentence on the interrupt grace.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

- **F-M2 (RT19):** a failed pull's own Pulling image line counts as a pull, so a window of failed pulls alone reads pull-allowance pass. Evidence: `scripts/spikes/s2/lib.mjs:526` (`jobPulls` keeps `pulling` rows), `lib.mjs:527` (`pulls` falls back to the `pulling` count when no `pulled` row exists), against `docs/DECISIONS.md:704` and `docs/spikes/S-2.md:82` ("a window of failed pulls alone reads pull-allowance not-measured, never pass"). The test at `scripts/spikes/s2/s2.test.mjs:155` feeds failed lines with no Pulling line before them, a shape the kubelet does not write. Confidence: 85/100.
  - Why (checks 4 and 5, and the zero-context reviewer's finding, verified): the kubelet logs `Pulling image "<ref>"` when it starts an attempt, then `Successfully pulled image` or `Failed to pull image`. I ran a probe in the session scratchpad that imports the worktree's `lib.mjs` and writes nothing to the worktree. It feeds one Pulling line and one Failed line for `caj-cotraining-moment`, with 50 executions, 200 MB, 100 GB and 3000 executions a month. `parsePullRows` gives kinds pulling and failed. `pullsVerdicts` gives pull-allowance `pass`, with pulls 1, pullsPerExecution 0.02 and 11.719 GB projected. No pull completed in that window, so pulls per execution was never observed, and the verdict errs toward pass. That is the direction round 2's F-M2 closed for an empty window.
  - Recommended action: `/rpi-implement`. Do not count a pulling row as a pull when a failed row follows it for the same execution (or the same job and image, when the execution is not set). One way: count, per execution, a pull when it has a pulled row, or a pulling row with no later failed row. Correct the docstring at `lib.mjs:286-290`. Add a test with both real shapes, a Pulling line then a Failed line. Assert pull-allowance not-measured, pulls 0 and failed 1. Add a second case in which one execution fails and then retries with Pulling and Successfully pulled lines, and assert pulls 1. Add a negative control that restores the current fallback and fails.

### Minor

- **F-m2 (RT20):** the trial match and the cleanup do not check that an execution belongs to the trial. `scripts/spikes/s2/measure.mjs:493` stops every running execution of the job that started after the put, and `lib.mjs:226` matches the first one that started after visible less 2 s. Another trigger of the same job in the window would be matched and then stopped: a manual run, or a message the product's tick puts on the queue. Runbook precondition 4 (`docs/spikes/S-2.md:38`) names users, not jobs. Confidence: 80/100. Add a precondition to the runbook: no manual run of the measured job and no tick enqueue to its queue during the jobs commands.
- **F-m3 (RT24):** no test reaches the raw-summary caps. `measure.mjs:451` (`MAX_KEPT_EXECUTIONS`) and `measure.mjs:463` (`MAX_KEPT_LISTS`) bound the raw file, but no synthetic trial has more than 5 executions in its window or more than 6 changed views. I removed both caps in a scratch copy of `scripts/spikes/s2/`, outside the worktree. The size test and every jobs test still passed. The only two failures were tests that read files outside that directory. Confidence: 90/100. Add a burst case, more than 5 executions in one window, and a status-churn case, more than 6 changed views. Assert `omitted` and `droppedLists`, with a negative control for each cap.
- **F-m4 (RT25):** the bound is stated twice with nothing tying the copies. `s2.test.mjs:781` holds `660 * 1024` as a literal, and `docs/spikes/S-2.md:103` states 660 KB separately. Editing either fails nothing. Confidence: 80/100. Read the figure from the runbook in the test, as the VERIFY-query test does for `pullQuery`.
- **F-m5 (RT32):** the runbook does not say that the 250 ms grace can misclassify a press. `measure.mjs:304` waits a fixed 250 ms. Under load, the listener could run after the grace, and the trial would then read failed, not interrupted. On Windows, `cmd /c az` may also raise its Terminate batch job prompt (RT23). `docs/spikes/S-2.md:60` describes the grace as if it always works. Confidence: 80/100. Add one sentence: a trial that reads failed right after a Ctrl-C may be an interrupted one. Check its log line and rerun the trials.

Fixed in this round, from review round 1 of this run: F-M1 (RT1, RT2) and F-m1 (RT4); see Re-review 2.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 662, pinned always) ran; security dropped (score 0, no critical path)
Findings log: written

Round 2 of this run. No member raised a BLOCK. Rows RT1 to RT18 are round 1's, with only their status changed: RT1, RT2 and RT4 are fixed, and I verified each fix in the code and its test. Rows RT19 onward are this round's. I fact-checked every claim against the code:

- Row RT19: confirmed with the probe under F-M2.
- Row RT24: confirmed with the scratch-copy control under F-m3.
- Row RT29 and row RT31: both hold, an under-count when a window mixes pulled lines with Pulling-only lines. The pulled count is used alone there. I keep RT31 as SUGGEST because the F-M2 per-execution count also fixes it. RT29 is the same claim at NOTE.
- Row RT32: kept at SUGGEST. The runbook sentence is cheap, so it joins the rework round, together with RT23.
- Row RT35: lowered from SUGGEST to NOTE. It is a necessity option. The bound holds and the machinery has tests, so cutting it now would cost a round for no behaviour.
- Row RT33 and row RT34: confirmed. They are round trips the member found intact, at `lib.mjs:391` and `measure.mjs:726`.

The fidelity verdict (aligned) holds on the task's own items. F-M2 concerns this run's round-1 fix, which the task text does not name.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:392 | Ctrl-C during a synchronous az call also reaches the az child; az exits nonzero, the trial is recorded errored and failed, and job-moment-lead reads fail, against the RT22 requirement
- RT2 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | scripts/spikes/s2/s2.test.mjs:800 | The RT22 control fires the press while the fake az call succeeds; no test covers a press that kills the in-flight az call, so the RT1 path is unguarded
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:682 | The hold awaits the replica sample before the next beat; a sample slower than about 25 s less the echo time delays a beat, against the runbook line that a slow az never does
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | scripts/spikes/s2/lib.mjs:260 | PULL_LINE needs pulling or pulled, so failed-pull rows the query returns are dropped, and the unparsed kind the docstring promises can never be produced
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:689 | After Ctrl-C in the hold the final probe still runs; if it misses, ws-survives-2h reads fail on a run the operator cut rather than not-measured
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:740 | necessity: the pulls query file stays in the results directory until runbook step 13 deletes it by hand; the command could remove it after the query, as RT7 of round 2 noted
- RT7 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2026-12-28/wp4-spike-s2-hosted-r3-changes.md:223 | The changes log records check.mjs exit 1 on one apps/mobile test outside the slice; the lead reran check with the slice staged and it exited 0, all 18 steps ok
- RT8 | NOTE | confirmed | - | af-crosscheck | fidelity | infra/verify.mjs:243 | The guard is a folded-text pattern that refuses braces or brackets inside the env entry; it fails closed, so a correct nested value would be refused; same as round 2 RT28
- RT9 | NOTE | confirmed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:449 | The pulls-filter test accepts only a single contains, has or contains_cs match, so a later switch to has_any would fail on its shape, not its meaning
- RT10 | NOTE | confirmed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:770 | The raw-size test asserts the 50-trial total only, not the per-trial figure, and counts characters rather than bytes; harmless while the samples are ASCII
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/lib.mjs:529 | With executions at 0 the allowance reads not-measured with no explanatory note; lowered from SUGGEST, the row already reads not-measured
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/lib.mjs:294 | Job pulls rely on JobName_s being set only for job rows, unverified against a live workspace; a missing column reads not-measured, which fails safe
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/measure.mjs:592 | The RT20 bound covers the jobs run only; the ws hold keeps each replica-list answer whole and pulls the whole query answer, small in practice but unbounded and untested
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/measure.mjs:622 | A Ctrl-C during the cold open or its first echo wait, up to 120 s each, is observed only when the wait ends; latency only
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | infra/verify.mjs:240 | spikeS2EntryGuarded strips only line comments, so a block comment holding the guarded expression would count as a guard; low risk, the parameter check still binds
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/measure.mjs:689 | After a Ctrl-C in the hold the final probe still runs and writes hold-end when it echoes; the short hold then reads not-measured, but the trace shows a hold-end for a cut hold
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/measure.mjs:690 | After Ctrl-C ends the hold loop the final probe runs and hold-end is written; lowered from SUGGEST, a trace label only, the verdict reads not-measured
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/measure.mjs:705 | necessity: the contains filter on pull is broad and parsePullRows drops the rest; acceptable, and has_any would add risk for little value
- RT19 | REQUEST_CHANGES | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/lib.mjs:527 | A failed pull attempt logs Pulling image before its failure line; that pulling row counts as a pull, so a window of failed pulls alone reads pull-allowance pass, against DECISIONS 16 and the runbook
- RT20 | SUGGEST | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:493 | Trial match and cleanup take any execution of the job in the window; a manual run or a tick enqueue would be matched and stopped; the runbook precondition names users, not jobs
- RT21 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:417 | A put cut by Ctrl-C may still store the message, which starts an execution about 90 s later that the run never stops; runbook step 12 covers it, one sentence would help
- RT22 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/lib.mjs:542 | With jobs-in files recording 0 executions the allowance reads not-measured with no note, as RT11 says; a zero-executions note would explain the row
- RT23 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:794 | On Windows az runs through cmd, and a Ctrl-C may raise the Terminate batch job prompt; the grace path assumes the call returns promptly, unverifiable offline
- RT24 | SUGGEST | confirmed | - | af-reviewer | test | scripts/spikes/s2/measure.mjs:451 | No test reaches the raw-summary caps; with both caps removed in a scratch copy every jobs test and the size test still pass, so the bound rests on untested lines
- RT25 | SUGGEST | confirmed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:781 | The 660 KB bound is a literal in the test and a separate figure in the runbook; editing either copy fails nothing
- RT26 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/spikes/s2/measure.mjs:304 | The 250 ms grace is unverified on a real process; the changes log lists it as pending human verification on the first hosted run
- RT27 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:696 | The 50-trial raw-file control fails at 84 MB against the 660 KB bound as the changes log records; the member did not rerun it
- RT28 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/measure.mjs:738 | The pulls query assumes the ContainerAppSystemLogs column names; column_ifexists hides a wrong name as empty rows reading not-measured; VERIFY on the first hosted run
- RT29 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/lib.mjs:309 | Pulling lines count only when no pulled row exists, so a window mixing cached and cold runs can under-count pulls per execution; same claim as RT31
- RT30 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | infra/verify.mjs:244 | The guard pattern forbids braces and brackets inside the env entry, so a nested value fails closed with a refusal; maintainer guidance would help
- RT31 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/lib.mjs:310 | The pulling fallback applies only with no pulled line at all, so executions that logged only Pulling image are under-counted beside pulled ones; the F-M2 per-execution count fixes it
- RT32 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/measure.mjs:304 | The fixed 250 ms grace can miss a slow listener, so a real Ctrl-C may still read as a failed trial; the runbook should say a failed trial after a press may be an interrupted one
- RT33 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/lib.mjs:391 | Round trip holds: the interrupted flag reaches the results file, the jobs rows drop those trials, and the recompute reads them back
- RT34 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/measure.mjs:726 | Round trip holds: one PULL_FILTER constant feeds the query, a test ties the runbook copy, and the parser uses the same substring test
- RT35 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/measure.mjs:440 | necessity: the per-trial raw summary is more machinery than RT20 needs; lowered from SUGGEST, the bound holds and the code has tests
- RT36 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/s2.test.mjs:1 | necessity: the test file is about 1270 lines for a one-off spike; no cut proposed, later rounds should not grow it for edges a single hosted run cannot reach

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- That the kubelet writes a Pulling image line before every Failed to pull image line, F-M2 — `scripts/spikes/s2/lib.mjs:527` — Confidence: 75/100 on Container Apps' exact system-log text. This is kubelet behaviour, and I did not read a live ContainerAppSystemLogs workspace, because this slice makes no cloud call. The finding stands at 85, because the code passes on that shape and the docs claim it cannot.
- That az exits nonzero on a Ctrl-C, and that `cmd /c az.cmd` does not hang on its batch-job prompt — `measure.mjs:794` — Confidence: 70/100. Kept from round 1 as RT23. It is VERIFY on the first hosted run.

## Documented Deviations (not findings)

- The bound is under 13 KB a trial and under 660 KB for 50 trials, not the plan's 8 KB and 400 KB. Rationale: the plan's figure left out the put, delete and stop answers. The worst case was measured at the raw file's nesting (changes log §Additional or Deviating Changes).
- The 50-trial test runs with `--lead 10 --cooldown 0` on a `liveOnly` fake. Rationale: without it every trial matched at its first poll, and the size test would mean nothing.
- `samples/results-over.json` and `results-pass.json` carry recomputed verdicts with `interruptedTrials`. Rationale: the recompute test compares them. Only that field changed.
- `goDurationSeconds` no longer reads a space between number and unit. Rationale: a Go duration never has one.
- `MAX_KEPT_LISTS` and `MAX_KEPT_EXECUTIONS` are exported, and the VERIFY query block sits at column 0. Rationale: the tests read them verbatim.
- Round 1's F-M1 grace is a 250 ms real timer, not the suggested `setImmediate`. Rationale: `spawnSync` blocks the loop, so the signal waits until the loop next polls for I/O, and a timer is sure to wait for that poll. An `az` error ends the run anyway, so the 250 ms cost is accepted.
- Round 1's F-m1 adds a `failed` field to `pull-time`. Rationale: failed pulls the query returns are counted, not hidden.

## Outstanding (not findings)

- The manual criteria in the changes log are pending human verification. They cover the bound's arithmetic, the control table, decision 16 and the runbook passages, the first hosted run's three checks (the query's lines, the Go duration, the raw size), and the F-M1 press on the real process. Round 2's step 13, Ctrl-C on the real process and `azRunnerAsync` are also still open. I read the text items, and they are present as described. David certifies them.
- The `websockets` dependency (round 1 RT40, RT46) is still deferred and is David's decision.

## Validation Re-run (if performed)

- `node --test scripts/spikes/s2/s2.test.mjs`: pass, 64 of 64.
- `node infra/verify.mjs`: pass, "all checks ok".
- `git diff --cached --stat 0619c42 -- apps packages`: empty. Unstaged diff: empty.
- F-M2 probe: a script in the session scratchpad that imports the worktree's `lib.mjs` and writes nothing to the worktree. Kinds pulling and failed, pull-allowance `pass`, pulls 1, pullsPerExecution 0.02.
- F-m3 control: a copy of `scripts/spikes/s2/` in the session scratchpad, with both caps removed. 62 pass and 2 fail, and the 2 failures are tests that read files outside the copied directory. No test fails on the caps.
- `node scripts/check.mjs` with the slice staged: pass, exit 0, "all 18 steps ok (--fast)". pytest 1655 passed and 208 skipped, mobile test 1271 of 1271, web build ok.

## Follow-Up Work

### Deferred from scope (planned)

- The `websockets` dependency, a passphrase on the spike route, and matching pulls to measured trials by execution name. Source: plan §Out of Scope.

### Discovered during review (new)

- An `apps/mobile` slice to make the RescueScreen and PactBand jest tests robust under the parallel suite, if they fail again on main. Reason: the implementer saw them fail on three runs in round 1; they passed on both of my reruns. Severity: note.
- The notes RT3, RT5, RT6, RT11 to RT18, RT21 to RT23, RT26 to RT30 and RT33 to RT36. Reason: robustness of the hosted run and of the verify guard. Severity: note.

## Re-review 2

Work list: round 1's F-M1 (RT1, RT2) and F-m1 (RT4), from the changes log's section Rework 3, review round 2.

- F-M1, fixed. In `scripts/spikes/s2/measure.mjs:404-416`, the trial's catch awaits `pendingInterrupt` (a 250 ms timer) before it classifies the failure. When the press has come and no execution has matched, the trial is marked interrupted and the Ctrl-C line is logged. A cut put takes the same path. The new test cuts a list and a put. Controls N4-1 and N4-2 fail as they should, per the changes log. The suite passes on my run.
- F-m1, fixed as asked. `PULL_LINE` is the query's own substring test (`lib.mjs:263`). Failed rows read `failed`, and `unparsed` is now reachable (`lib.mjs:303-311`). Only pulled and pulling rows count, and `pull-time` reports `failed`. The residual, a failed attempt's own Pulling line, is the new F-M2 (RT19).
- New this round: F-M2 (RT19), plus minors F-m2 to F-m5 (RT20, RT24, RT25, RT32) and RT31 under F-M2's fix.

### Re-review 2 status

⚠️ Needs Rework

## Failure analysis

Round 1 of this review stage: F-M1, a Ctrl-C during a synchronous az call read as a failed trial, with F-m1 on dropped failed-pull rows. Round 2: F-M2, a failed pull's own Pulling line counts as a pull, so failed pulls alone let the allowance pass. The causes differ, and round 1's cause is fixed. They share a pattern, though. Each time, a fix was tested on synthetic input of a shape the real system does not produce. In round 1, the press arrived while the fake az call succeeded. In round 2, failed lines arrived with no Pulling line before them. F-M2 is a residual of round 1's F-m1 fix, not a regression of the task's items. The fidelity check found every task item met. The next round should test each fix on the real log or process shape: a Pulling line then a Failed line, and a Pulling line then a Successfully pulled line, for the same execution.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp4-spike-s2-hosted-r3` (it reads this review log as its work list).
