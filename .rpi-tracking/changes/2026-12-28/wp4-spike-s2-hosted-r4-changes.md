<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-spike-s2-hosted-r4 | agent: implement:wp4-spike-s2-hosted-r4 -->
# Changes: Spike S-2 rework round 4 (fix the round-3 review)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp4-spike-s2-hosted-r4-plan.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp4-spike-s2-hosted-r4-research.md`
**Work list:** `.rpi-tracking/reviews/2026-12-28/wp4-spike-s2-hosted-r3-review.md` (F-M2, F-m2 to F-m5) and the task's item (a)
**Implementation date:** 2026-12-28
**Cadence:** run-to-handoff (unattended: rpi-conventions "Running unattended"; nobody was asked, and every choice is logged in `docs/DECISIONS.md` item 17)
**Worktree:** `C:/dev/af-wt/wp4-spike-s2-hosted-r4`, branch `run/wp4-spike-s2-hosted-r4`, base `b47c00b`, with rounds 1 to 3 staged and this round staged on top. The verification commands come from the worktree's `CLAUDE.md`.

## Summary

This round fixes the five open findings of the round-3 review and the task's Ctrl-C item, and keeps every fix of rounds 1 to 3.

- **F-M2 (RT19).** `pullsVerdicts` now counts only completed pulls: `pulled` rows of a measured job. A `Pulling image` line is an attempt's start, and the kubelet writes it before a failure as well as before a success. Such rows are counted in `startedPulls`, failures in `failedPulls`, and the allowance row reports both. A window of failed pulls alone reads `not-measured`, with a note naming the counts, and never `pass`. A retried pull counts once. RT29 and RT31 close as a side effect. The `parsePullRows` docstring now says that every `pull` row is kept, so `unparsed` stays reachable.
- **Item (a).** Round 3 had already fixed the code: a 250 ms grace runs before a failed `az` call is classified. This round adds a test that uses the real timing. The press reaches the listener 100 ms after the call returned 130, once on a list and once on a put. The trial must read interrupted and stay out of `job-moment-lead`.
- **F-m2 (RT20).** Runbook precondition 4 now forbids another trigger of a measured job. `jobs` refuses before any put while the job has a running execution. Each cleanup logs a running execution in its window that is not the run's own, as `extra execution in the trial window`, and still stops it.
- **F-m3 (RT24).** A burst test and a status-churn test now reach both raw caps.
- **F-m4 (RT25).** `RAW_TRIAL_KB` and `RAW_BOUND_KB` are exported constants. The size test uses them, and a test ties the runbook's sentence to them.
- **F-m5 (RT32).** The runbook states the 250 ms grace, how a late press reads, and how to tell the two cases apart. A test ties the figure to `INTERRUPT_GRACE_MS`.

Harness tests: 72 of 72 pass (64 before this round). `node scripts/check.mjs` exits 0. All 38 earlier controls and the 9 new ones fail as they should.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-28/wp4-spike-s2-hosted-r4-changes.md`: this log.

### Modified

- `scripts/spikes/s2/lib.mjs`:
  - `pullsVerdicts` counts `pulled` rows of measured jobs only (`jobRows`, `pulls`, `startedPulls`, `failedPulls`), and `noJobPulls = pulls === 0`.
  - The note now reads `no completed pull of a measured job (...) in the window (<n> failed, <m> started): pulls per execution not measured`.
  - The allowance row carries `startedPulls` and `failedPulls`.
  - The `parsePullRows` docstring is corrected.
- `scripts/spikes/s2/measure.mjs`:
  - New exports `RAW_TRIAL_KB = 13` and `RAW_BOUND_KB = 660`.
  - `jobs` lists the job's executions once before trial 1 and throws a refusal (`... running execution(s) <names> before trial 1: another trigger of the job is active (docs/spikes/S-2.md, precondition 4): refusing`) when any is `Running` or `Processing`. The `listArgs` declaration moved above that check.
  - `cleanupTrial` takes `used` and logs `s2: CLEANUP extra execution in the trial window: <name> (...); stopping it` for a running execution in its window that is not the trial's match, one of its early starts, or an earlier trial's match. How it stops executions is unchanged.
- `scripts/spikes/s2/s2.test.mjs`:
  - The failed-pull test now uses the real shape: a Pulling line before the failures. It asserts `failedPulls`, `startedPulls` and the note.
  - The RT2 control's regex follows the new note.
  - `fakeAz` gains `burst`, `churn`, `runningBefore` and `foreign`. Its `throwListOnce` now throws on the first list after a put (see Deviations).
  - The size test takes its bound from `RAW_BOUND_KB`, asserts the per-trial figure against `RAW_TRIAL_KB`, and asserts that no extra-execution line is logged.
  - Eight new tests:
    - a window of failed pulls alone never reads pass
    - a retried pull counts once
    - a late Ctrl-C (100 ms) during an `az` call
    - the runbook quotes the bound and the grace
    - the burst cap
    - the churn cap
    - the pre-run refusal
    - another trigger's execution logged and stopped
- `docs/spikes/S-2.md`:
  - Precondition 4: no other trigger of a measured job, the refusal, and the extra-execution log.
  - Step 8: only `Successfully pulled image` counts, failed and started attempts are counted on their own, and a window of failed pulls alone reads `not-measured`.
  - "If a step fails": the 250 ms grace, what a late press reads as and how to tell, and the refusal.
  - VERIFY pull wording: a `Pulling image` line is no pull.
  - The bound sentence names `RAW_TRIAL_KB`, `RAW_BOUND_KB` and the cap tests.
- `docs/DECISIONS.md`, the slice's section `## W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)`:
  - Item 16's F-m1 sentence is amended: from round 4 a `Pulling image` line is no pull either.
  - New item 17, "Rework round 4", one bullet per finding and for item (a).

### Removed

- None.

## Validation

### Characterisation (before any edit)

- `node --test scripts/spikes/s2/s2.test.mjs`: pass, 64 of 64 (round 3's count).

### Phase 1: RT19 (lib.mjs)

- `node --test scripts/spikes/s2/s2.test.mjs`: 63 of 64. The only failure was the RT2 control, whose regex named the old note text. That was expected, and Step 3.1 updated it.

### Phase 2: RT20, RT25 (measure.mjs)

- `node --test scripts/spikes/s2/s2.test.mjs`: 62 of 64. One failure was the RT2 regex. The other was `cleanup runs when the runner fails mid-trial`: the fake's `throwListOnce` fired on the new pre-run list instead of in a trial. It was fixed in the fixture (Deviations).
- `RAW_TRIAL_KB` and `RAW_BOUND_KB` are exported, and the tests import them.

### Phase 3: Tests (s2.test.mjs)

- `node --test scripts/spikes/s2/s2.test.mjs`: pass, 72 of 72. The 50-trial raw file is 188,316 B over 1,101 polls, against a bound of 675,840 B.

### Phase 4: Runbook and decisions

- `node --test scripts/spikes/s2/s2.test.mjs`: pass, 72 of 72, including the runbook ties.

### Phase 5: Project-wide validation

- `uv sync --project services/api --offline`: pass, from the uv cache, with no network.
- `npm ci --offline --no-audit --no-fund`: pass, 1430 packages from the npm cache, with no network.
- `node scripts/check.mjs` with the slice staged, first run: **exit 1**. 17 steps were ok and `mobile test` failed: one jest timeout of 5000 ms in `apps/mobile/components/PactBand.test.tsx:46`, a file outside this slice. It is the same kind of load flake round 3 recorded. Rerun once, with no change.
- `node scripts/check.mjs` with the slice staged, second run: **exit 0**, "check: all 18 steps ok (--fast)":
  - secret scan and scripts test (the s2 tests among them)
  - infra verify self-test, with every spike S-2 row ok
  - infra verify: "spike S-2 flag ok (0 problem(s))"
  - uv sync, ruff check, ruff format, mypy
  - pytest: 1655 passed, 208 skipped, with no `ct_owner` `SQLSTATE XX000` error
  - scan and contracts
  - mobile lint, typecheck and test (1352 of 1352)
  - the four web steps
- Bounds:
  - `git diff --cached --stat b47c00b -- apps packages` is empty.
  - `git diff --name-only` is empty: everything is staged.
  - `spikeS2` is still `'off'` in `infra/main.bicep:99` and `infra/main.dev.bicepparam:49`.
  - No `az`, `gh`, `eas`, cloud or network call was made, and no git remote was touched.

### Negative controls

Method, as in rounds 2 and 3: a scratch script outside the worktree patches by exact string on LF-folded text. It refuses a patch that does not apply, matches more than once, or changes nothing, then runs the check and expects it to fail. It restores with `git -C <worktree> checkout -- <file>`, from the index, which holds this round's edits. After each run it asserts that `git diff --name-only` is empty.

- S2 = `node --test scripts/spikes/s2/s2.test.mjs`
- PY = `uv run --frozen --offline --directory services/api pytest -q tests/http/test_spike_s2.py`
- VERIFY = `node infra/verify.mjs`
- SELF = `node infra/verify.mjs --self-test`

Rows 1 to 38 are the earlier rounds' controls, with the same patches as round 3's log. Three are re-expressed where this round moved their site:

- **N3-2** patches `const noJobPulls = pulls === 0;`.
- **N4-5** removes the `pulled` filter on `pulls`.
- **N3-4** patches both `az(listArgs, { record: false })` sites, because the new pre-run list added a second one. The first run refused on two matches (row 30), and the re-expressed run is row 48.

R2-e's site, `e.job && measured.has(e.job)`, now sits on the `jobRows` line. It still matched exactly once.

Rows 39 to 47 are this round's controls (N5-1 to N5-9). Every run exits 1 except row 30, which refused its patch and was rerun as row 48. None passed. After the last control the tree was clean, and the s2 tests passed again, 72 of 72.

| # | Control | Outcome | Failing tests or check (first two) |
|---|---|---|---|
| 1 | R1-a flag check always on | exit 1 (fails, as expected) | tests/http/test_spike_s2.py::test_flag_unset_refuses_the_handshake; tests/http/test_spike_s2.py::test_only_the_exact_value_on_opens_it[] |
| 2 | R1-b committed parameters with the flag on | exit 1 (fails, as expected) | verify: spike S-2 flag FAIL (1 problem(s)) |
| 3 | R1-c le flipped (<= to >) | exit 1 (fails, as expected) | verdictFor reads at most, at least and must-hold, and an over-threshold value fails; the moment sample inside 90 s passes both moment rows |
| 4 | R1r2-F-M1 missed-echo clause dropped in wsVerdicts | exit 1 (fails, as expected) | negative control: heartbeats that stop echoing with no close never pass ws-survives-2h; negative control: a hold whose echoes stop with no close reads fail, never pass |
| 5 | R1r2-F-M2 throw e at the top of the trial catch | exit 1 (fails, as expected) | cleanup runs when the runner fails mid-trial; negative control: an az error in trial 2 still writes a results file that holds trial 1 |
| 6 | R1r2-F-M3 cleanup window back to visible less 2 s | exit 1 (fails, as expected) | an execution that starts before the message is visible is reported and stopped, never matched |
| 7 | R1r2-F-M4 every idle probe read as echoed | exit 1 (fails, as expected) | negative control: an idle probe that does not echo reads ws-idle fail, the other rows unaffected; a socket that never opens is recorded and the ws run still writes its results, on a clock with or without timeout |
| 8 | R1r2-F-m2 accept() before the count | exit 1 (fails, as expected) | tests/http/test_spike_s2.py::test_concurrent_handshakes_cannot_exceed_the_cap |
| 9 | R2-a/A spike endpoint answers with the flag off | exit 1 (fails, as expected) | tests/http/test_spike_s2.py::test_flag_unset_refuses_the_handshake; tests/http/test_spike_s2.py::test_only_the_exact_value_on_opens_it[] |
| 10 | R2-b/B committed parameters with the flag on | exit 1 (fails, as expected) | verify: spike S-2 flag FAIL (1 problem(s)) |
| 11 | R2-c/C le flipped (<= to >=) | exit 1 (fails, as expected) | verdictFor reads at most, at least and must-hold, and an over-threshold value fails; the moment sample inside 90 s passes both moment rows |
| 12 | R2-d/D email pass and account keep removed | exit 1 (fails, as expected) | negative control: redact removes, and assertClean refuses, an email-shaped value anywhere; negative control: the az account answer's email never reaches a results file |
| 13 | R2-e/E tick pulls counted | exit 1 (fails, as expected) | negative control: tick pulls do not change pulls per execution; negative control: no measured-job pull row never lets the allowance pass |
| 14 | R2-f RT36 interrupt guards removed | exit 1 (fails, as expected) | negative control: Ctrl-C during the zero-replica wait opens no socket and still writes the results |
| 15 | R2-g RT34 sample awaited before the beat | exit 1 (fails, as expected) | negative control: the hold sends a beat while a replica sample is outstanding |
| 16 | R2-h RT33 text-only guard rule | exit 1 (fails, as expected) | verify: self-test spike S-2 env entry outside the conditional while the condition text remains: FAIL (findings 0, expected 1); verify: self-test spike S-2 guard commented out: FAIL (findings 0, expected 1) |
| 17 | R2-i RT44 matchTrial null on reuse | exit 1 (fails, as expected) | matchTrial never matches one execution twice and stops at the next trial; the moment sample inside 90 s passes both moment rows |
| 18 | R2-j RT51 refused raw text loses the run | exit 1 (fails, as expected) | negative control: a refused raw write keeps the measurements, and a refused results text leaves a refused file |
| 19 | R2p2-F-M1 / N3-1 pulls filter back to has | exit 1 (fails, as expected) | every pull line passes; where Log_s has 'pull' |
| 20 | R2p2-F-M2 no measured-job pulls reads 0 | exit 1 (fails, as expected) | a failed pull is its own kind, counted in pull-time, never a pull; negative control: no measured-job pull row never lets the allowance pass |
| 21 | R2p2-F-M3 / N3-3 final probe replaced by true | exit 1 (fails, as expected) | negative control: a hold whose final probe gets no echo has no hold-end, reads fail and exits 1 |
| 22 | R2p2-F-m1 ws and jobs do not refuse min-1 | exit 1 (fails, as expected) | negative control: ws and jobs refuse an api whose minReplicas is not 0 |
| 23 | R2p2-F-m2 idle reuses a silent socket | exit 1 (fails, as expected) | negative control: an idle probe with no echo and no close gets a fresh socket for the next period |
| 24 | R2p2-F-m3a sleep not interruptible | exit 1 (fails, as expected) | negative control: Ctrl-C in an idle wait ends it at once, probes nothing more, and a second press is logged |
| 25 | R2p2-F-m3b second press not logged | exit 1 (fails, as expected) | negative control: Ctrl-C in a jobs trial marks it interrupted, leaves it out of the rows, and a second press still writes the results; negative control: Ctrl-C in an idle wait ends it at once, probes nothing more, and a  |
| 26 | R2p2-F-m3c onSigint uses once | exit 1 (fails, as expected) | onSigint keeps its listener, so a second Ctrl-C reaches it too |
| 27 | R2p2-F-m4a guard anchor removed | exit 1 (fails, as expected) | verify: self-test spike S-2 guard on the right of an ||: FAIL (findings 0, expected 1) |
| 28 | R2p2-F-m4b whitespace not folded | exit 1 (fails, as expected) | verify: spike S-2 flag FAIL (1 problem(s)) |
| 29 | N3-2 noJobPulls forced false | exit 1 (fails, as expected) | a failed pull is its own kind, counted in pull-time, never a pull; negative control: no measured-job pull row never lets the allowance pass |
| 30 | N3-4 execution lists recorded whole again | refused (patch site matched twice; re-expressed below) |  |
| 31 | N3-5 old DURATION regex restored | exit 1 (fails, as expected) | a Go-duration pull of a minute or more is timed, not unparsed |
| 32 | N3-6 interrupted filter removed | exit 1 (fails, as expected) | interrupted trials are left out of every jobs row and counted; only interrupted reads not-measured; negative control: Ctrl-C in a jobs trial marks it interrupted, leaves it out of the rows, and a second press still write |
| 33 | N3-7 trial.interrupted never set | exit 1 (fails, as expected) | negative control: Ctrl-C in a jobs trial marks it interrupted, leaves it out of the rows, and a second press still writes the results |
| 34 | N4-1 F-M1 grace before classifying removed | exit 1 (fails, as expected) | negative control: a Ctrl-C that ends the in-flight az call marks the trial interrupted, never failed; negative control: a Ctrl-C that lands several turns after the failed az call still reads interrupted |
| 35 | N4-2 F-M1 failed call never read as interrupted | exit 1 (fails, as expected) | negative control: a Ctrl-C that ends the in-flight az call marks the trial interrupted, never failed; negative control: a Ctrl-C that lands several turns after the failed az call still reads interrupted |
| 36 | N4-3 F-m1 failed-pull lines dropped again | exit 1 (fails, as expected) | a failed pull is its own kind, counted in pull-time, never a pull; negative control: a window of failed pulls alone never reads pull-allowance pass |
| 37 | N4-4 F-m1 failed kind removed | exit 1 (fails, as expected) | a failed pull is its own kind, counted in pull-time, never a pull; negative control: a window of failed pulls alone never reads pull-allowance pass |
| 38 | N4-5 F-m1 failed rows counted as pulls (re-expressed: the pulled filter on pulls removed) | exit 1 (fails, as expected) | a failed pull is its own kind, counted in pull-time, never a pull; pull verdicts: report-only time, the allowance needs David's figure, snap is never measured |
| 39 | N5-1 F-M2 pulling fallback restored (failed pulls alone read pass) | exit 1 (fails, as expected) | a failed pull is its own kind, counted in pull-time, never a pull; negative control: a window of failed pulls alone never reads pull-allowance pass |
| 40 | N5-2 (a) grace replaced by one setImmediate (a Ctrl-C during an az call read as failed) | exit 1 (fails, as expected) | negative control: a Ctrl-C that lands several turns after the failed az call still reads interrupted |
| 41 | N5-3 F-m3 MAX_KEPT_EXECUTIONS cap removed | exit 1 (fails, as expected) | negative control: a burst of executions in one trial window is capped at MAX_KEPT_EXECUTIONS, the rest counted |
| 42 | N5-4 F-m3 MAX_KEPT_LISTS cap removed | exit 1 (fails, as expected) | negative control: a status churn past MAX_KEPT_LISTS views is counted in droppedLists |
| 43 | N5-5 F-m4 runbook bound edited (660 KB to 700 KB) | exit 1 (fails, as expected) | the runbook quotes the raw bound and the interrupt grace the harness uses |
| 44 | N5-6 F-m4 RAW_BOUND_KB changed (660 to 700) | exit 1 (fails, as expected) | the runbook quotes the raw bound and the interrupt grace the harness uses |
| 45 | N5-7 F-m2 pre-run refusal removed | exit 1 (fails, as expected) | negative control: jobs refuses to start while the job already has a running execution |
| 46 | N5-8 F-m5 runbook grace edited (250 ms to 500 ms) | exit 1 (fails, as expected) | the runbook quotes the raw bound and the interrupt grace the harness uses |
| 47 | N5-9 F-m2 extra-execution log removed | exit 1 (fails, as expected) | an execution of another trigger in a trial window is logged and stopped |
| 48 | N3-4 execution lists recorded whole again (re-expressed: both list sites) | exit 1 (fails, as expected) | raw file 84495262 B, bound 675840 B; a 50-trial jobs run writes a raw file under the stated bound |

The task's three named controls map to rows as follows:

- "A Ctrl-C during an az call read as failed" is N5-2 (row 40), with N4-1 and N4-2 (rows 34 and 35). All three fail.
- "A window of failed pulls alone reading pass" is N5-1 (row 39). It fails.
- "Either kept-cap removed" is N5-3 and N5-4 (rows 41 and 42). Both fail.

### Manual verification (pending human)

- **The kubelet's pull shape on a real `ContainerAppSystemLogs` workspace.** The shape is a `Pulling image` line, then `Successfully pulled image` or `Failed to pull image`. How to verify: the first hosted run's VERIFY step and runbook step 8. Status: **pending human verification**.
- **A real Ctrl-C during `cmd /c az` reaches the listener within 250 ms.** How to verify: on the first hosted run, press during a trial and read the log line, `an az call ended with the Ctrl-C` against `trial <n> failed`. Status: **pending human verification**.
- **The runbook passages read as the code behaves.** The passages are precondition 4, step 8, "If a step fails", the VERIFY pull wording and the bound. How to verify: read them beside `lib.mjs` `pullsVerdicts` and `measure.mjs` `jobs` and `cleanupTrial`. Status: **pending human verification**.
- **DECISIONS item 17 covers every Open Decision of the plan.** How to verify: read it. Status: **pending human verification**.

## Rework 4

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M2 (RT19), with RT29 and RT31 | `scripts/spikes/s2/lib.mjs`, `scripts/spikes/s2/s2.test.mjs`, `docs/spikes/S-2.md`, `docs/DECISIONS.md` | Only completed pulls count, and failed and started attempts are reported apart. A window of failed pulls alone reads `not-measured`. The docstring is corrected, and `unparsed` stays reachable. Real-shape tests are added, with control N5-1. |
| Task item (a), Ctrl-C during an `az` call | `scripts/spikes/s2/s2.test.mjs`, `docs/DECISIONS.md` | The code was already fixed in round 3 (grace before classifying). This round adds the late-press test, on a list and on a put, with control N5-2. N4-1 and N4-2 are rerun. |
| F-m2 (RT20) | `scripts/spikes/s2/measure.mjs`, `scripts/spikes/s2/s2.test.mjs`, `docs/spikes/S-2.md`, `docs/DECISIONS.md` | This round adds the precondition, the pre-run refusal (N5-7) and the extra-execution log (N5-9). No ownership marker is observable. |
| F-m3 (RT24) | `scripts/spikes/s2/s2.test.mjs` | Burst and churn tests; N5-3 and N5-4. |
| F-m4 (RT25) | `scripts/spikes/s2/measure.mjs`, `scripts/spikes/s2/s2.test.mjs`, `docs/spikes/S-2.md` | `RAW_TRIAL_KB` and `RAW_BOUND_KB` are exported and tied to the runbook; N5-5 and N5-6. |
| F-m5 (RT32) | `docs/spikes/S-2.md`, `scripts/spikes/s2/s2.test.mjs` | The runbook states the grace, how a late press reads and how to tell; N5-8. |

Stray paths: none. The dirty paths at the start were rounds 1 to 3 and this round's research and plan, and none was restored, reverted or deleted.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `lib.mjs` `pullsVerdicts`: `pulled`-only count, `startedPulls`, `failedPulls`, `noJobPulls = pulls === 0` |
| Step 1.2 | `[x]` | `lib.mjs`: the note names the failed and started counts; both are fields on the allowance row |
| Step 1.3 | `[x]` | `lib.mjs` `parsePullRows` docstring |
| Step 2.1 | `[x]` | `measure.mjs`: `RAW_TRIAL_KB`, `RAW_BOUND_KB` |
| Step 2.2 | `[x]` | `measure.mjs` `jobs`: pre-trial-1 refusal; `listArgs` moved up |
| Step 2.3 | `[x]` | `measure.mjs` `cleanupTrial`: takes `used`, logs extra executions |
| Step 3.1 | `[x]` | `s2.test.mjs`: failed-pull test on the real shape; RT2 regex |
| Step 3.2 | `[x]` | `s2.test.mjs`: failed-alone control and the retry test |
| Step 3.3 | `[x]` | `s2.test.mjs`: the late-press test (100 ms), on a list and on a put |
| Step 3.4 | `[x]` | `s2.test.mjs` `fakeAz`: `burst`, `churn`, `runningBefore`, `foreign` (see Deviations) |
| Step 3.5 | `[x]` | `s2.test.mjs`: the burst cap test |
| Step 3.6 | `[x]` | `s2.test.mjs`: the churn cap test (see Deviations) |
| Step 3.7 | `[x]` | `s2.test.mjs`: the size test from the constants; the runbook tie test |
| Step 3.8 | `[x]` | `s2.test.mjs`: the refusal test and the foreign-execution test |
| Step 4.1 | `[x]` | `docs/spikes/S-2.md` precondition 4 |
| Step 4.2 | `[x]` | `docs/spikes/S-2.md` step 8 (and the VERIFY pull wording, see Deviations) |
| Step 4.3 | `[x]` | `docs/spikes/S-2.md` "If a step fails" |
| Step 4.4 | `[x]` | `docs/spikes/S-2.md` bound sentence |
| Step 4.5 | `[x]` | `docs/DECISIONS.md` item 17; item 16 amended |
| Step 5.1 | `[x]` | offline `uv sync` and `npm ci`; this round's edits staged |
| Step 5.2 | `[x]` | s2 tests 72 of 72; `check.mjs` exit 0 on the second run (first run: an `apps/mobile` jest timeout) |
| Step 5.3 | `[x]` | 38 earlier controls rerun; N3-2, N4-5 and N3-4 re-expressed; all fail |
| Step 5.4 | `[x]` | N5-1 to N5-9; all fail; tree clean afterwards |
| Step 5.5 | `[x]` | bounds confirmed |
| Step 5.6 | `[x]` | nothing to fix |
| Step 5.7 | `[x]` | nothing beyond minor |

## Additional or Deviating Changes

- **`fakeAz` `throwListOnce` now throws on the first execution list after a put, not on the first list.**
  - Reason: the new pre-run list (Step 2.2) is the run's first list, so the old fixture made the run refuse before trial 1. The test `cleanup runs when the runner fails mid-trial` exists to fail a trial's list. The test's own assertions are unchanged.
  - Trace: Step 2.2 and Step 3.4.
- **`runningBefore` adds a separate synthetic `caj-cotraining-moment-manual0` execution, `Running`, started 60 s before the run.** The plan said to set the last `history` execution to `Running`.
  - Reason: `history` defaults to 0, so the plan's form needed a history. The new execution also names the other trigger in the assertion.
  - Trace: Step 3.4.
- **`foreign` starts 40 s after visible, not the plan's 20 s.**
  - Reason: the trial's own execution starts 30 s after visible in `fakeAz`, and `matchTrial` takes the earliest. At 20 s the foreign execution would be matched, the opposite of what the test pins.
  - Trace: Step 3.4 and Step 3.8.
- **The churn test asserts `kept + droppedLists` between `polls - 2` and `polls`, not equal to `polls`.**
  - Reason: the first polls precede the churned execution's start (4 s after the put), so they are one unchanged view.
  - Trace: Step 3.6.
- **One more control, N5-9, which removes the extra-execution log.**
  - Reason: the foreign-execution test needed a control of its own.
  - Trace: Step 3.8 and Step 5.4.
- **The runbook's VERIFY pull-wording bullet also says that a `Pulling image` line is no pull.**
  - Reason: it repeated round 3's "neither counts as a pull" for failed and unparsed rows. Without the change it would stay true but incomplete beside step 8.
  - Trace: Step 4.2.
- **The scratch script names were reused by mistake.** The patch scripts for Phases 1 and 2 were first written as `p1.mjs` and `p2.mjs` at the top of the session scratchpad, which other runs share, and overwrote files of those names. Later scripts live in its `s2r4/` subdirectory. Nothing in the worktree is affected.
  - Trace: out-of-band.

## Blockers

None in the slice. The first `node scripts/check.mjs` run failed on an `apps/mobile` jest timeout (`components/PactBand.test.tsx:46`, 5000 ms) outside this slice, under machine load. The rerun passed 1352 of 1352. `apps/` is byte-identical to `b47c00b`.

## Release Summary

Five files changed this round: `scripts/spikes/s2/lib.mjs`, `scripts/spikes/s2/measure.mjs`, `scripts/spikes/s2/s2.test.mjs`, `docs/spikes/S-2.md` and `docs/DECISIONS.md`. This log is added. Everything is staged with rounds 1 to 3, and nothing is committed.

Nothing in `infra/`, `services/api/`, `apps/` or `packages/` changed this round, and no schema changed. The spike flag stays `off`, and `infra/verify.mjs` still refuses it on (controls R1-b and R2-b). Nothing was deployed. No `az`, `gh`, `eas`, cloud or network call was made, both installs ran offline, and the data is synthetic only.

For the operator, before the first hosted run:

- `jobs` now refuses to start while the measured job has a running execution.
- `pull-allowance` reports `startedPulls` and `failedPulls`, and reads `not-measured` when no completed pull came back.
- The pull wording and the 250 ms grace remain VERIFY items on the first hosted run.
