<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-spike-s2-hosted-r2 | agent: implement:wp4-spike-s2-hosted-r2 -->
# Changes: Spike S-2 rework round 2 (fix the round-1 review's last pass)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp4-spike-s2-hosted-r2-plan.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp4-spike-s2-hosted-r2-research.md`
**Review worked:** `.rpi-tracking/reviews/2026-12-27/wp4-spike-s2-hosted-review.md` ("Re-review 2": RT31 to RT36, RT43, RT44, RT51; RT1 to RT4 re-verified); then, second pass, `.rpi-tracking/reviews/2026-12-27/wp4-spike-s2-hosted-r2-review.md` (F-M1 to F-M3, F-m1 to F-m4; section `## Rework 2, second pass`)
**Implementation date:** 2026-12-27
**Cadence:** run-to-handoff (unattended, `/wf-wave`; autonomy `pause` is the script's gate setting, not a per-phase pause request)
**Worktree:** `C:/dev/af-wt/wp4-spike-s2-hosted-r2`, branch `run/wp4-spike-s2-hosted-r2`, base `d5c9e20`; round 1's change staged, and this round's edits staged on top of it (see Additional or Deviating Changes)

## Summary

This round fixes both Major and all seven Minor findings of the round-1 review's last pass in the S-2 harness, `infra/verify.mjs` and the runbook. The four earlier-pass majors are re-verified with their existing tests.

- **M1 / RT31.** `az account show` is narrowed to `{ name }` before it reaches the raw file. `redact` replaces any email-shaped value with `<email>`, and `assertClean` refuses one that bypassed it. A planted `user-synthetic@example.test` test pins this. Runbook step 13 now says the results carry no personal data and adds a `grep -l "@"` check before the commit.
- **M2 / RT32.** `pullsVerdicts` counts only the measured jobs' pulls. The `pulls` command records the job list as `params.jobs`, from the jobs results files; when a file has none, the moment and media jobs are counted, never every job. A tick-pull sample pins this.
- **RT33.** `spikeS2Problems` now checks that the condition guards the env entry, with a new self-test row.
- **RT34.** The hold samples replicas through an async `az` child process started beside the beat.
- **RT35.** The hold cap is 10200 s, below the route's 10800 s cap, and a test pins the margin.
- **RT36.** Ctrl-C during the zero-replica wait opens no socket.
- **RT43.** The `clock.sleep` open-timeout fallback is tested.
- **RT44.** The `matchTrial` test asserts exact values, so a null fails it.
- **RT51.** A refused write keeps the measurements: the results file is written first; the raw file is skipped, or a `-refused.json` partial is written in place of the results file; either exits 1.

The round is recorded as decision 14 in the slice's W8 section of `docs/DECISIONS.md`.

**Second pass** (this round's own review, `wp4-spike-s2-hosted-r2-review.md`: Needs Rework, 3 major and 4 minor). All seven are fixed, each with a test and a negative control that fails without the fix:

- **F-M1 (RT1).** The pulls KQL filters `Log_s contains 'pull'` (new export `PULL_FILTER`), not `has 'pull'`, which matches whole terms only and would return no row for `Pulling image` and `Successfully pulled image`.
- **F-M2 (RT2).** With executions known and no pull row of a measured job, `pull-allowance` reads `not-measured` with a note, never `pass`.
- **F-M3 (RT10).** A new test drives a full hold whose final probe alone gets no echo: no `hold-end`, `echo-missed` with `beat: 'final'`, never `pass`.
- **F-m1 (RT3).** `ws` and `jobs` refuse a `minReplicas` other than 0 (`requireMinZero`).
- **F-m2 (RT4).** An idle probe with no echo closes its socket; the next period reconnects.
- **F-m3 (RT5, RT12).** Ctrl-C is logged at once, every wait ends at the press, a second press is logged and does not kill the run (`onSigint`: `process.on`).
- **F-m4 (RT15).** `spikeS2EntryGuarded` reads tokens, not lines, and refuses a condition on the right of `||` or `&&`.

Recorded as decision 15 in the slice's W8 section of `docs/DECISIONS.md`.

## Changes

### Added

- `scripts/spikes/s2/samples/pull-rows-tick.json`: the rows of `pull-rows.json` plus three synthetic `caj-cotraining-tick` executions' pulling/pulled rows (synthetic names only, no `@`, no GUID).
- `.rpi-tracking/changes/2026-12-27/wp4-spike-s2-hosted-r2-changes.md`: this log.

### Modified

- `scripts/spikes/s2/lib.mjs`:
  - `MAX_HOLD_SECONDS` 10800 -> 10200, with its reason.
  - `EMAIL` pass in `redact`.
  - `FORBIDDEN` as named shapes, with `email` added and the password shape named `passwd` (no name matches a shape).
  - `assertClean` errors carry `pattern` and name the shape, never the matched text.
  - New `scrubForbidden`.
  - New `jobNamesFromJobsResults` and `MEASURED_JOBS`.
  - `pullsVerdicts` counts only the pulls of `inputs.jobs` (default `MEASURED_JOBS`).
- `scripts/spikes/s2/measure.mjs`:
  - The `az` wrapper takes `{ keep }`, and a new `azAsync` uses `deps.runnerAsync`.
  - `resolveTarget` keeps only the account name.
  - The raw args record `--analytics-query`'s `@path` as `<query-file>`.
  - `writeResults` writes results first. A refused raw text skips `-raw.json`; a refused results text writes `-refused.json`; either refusal exits 1, and the log names every file written.
  - The ws hold samples via `replicasAsync`: started before the beat, awaited after the echo, with a miss stamped before the await. The cold and hold blocks are guarded by `!interrupted`.
  - `pulls()` records `params.jobs`.
  - New `azRunnerAsync`, built on `spawn` with the same `cmd.exe /d /s /c` form and `checkAzArgs`.
  - `realDeps` gains `runnerAsync` and `clock.timeout`.
  - `ECHO_TIMEOUT_SECONDS` is exported.
- `scripts/spikes/s2/s2.test.mjs`:
  - Helpers:
    - `fakeClock({ timeout })`.
    - `fakeAz` options `accountUser`, `rawSecretWord` and `pullRows`; its account answer now also carries the placeholder id.
  - The RT44 exact-value assertions.
  - The open-failed test runs on both clock shapes.
  - Nine new tests: email redaction/refusal; `scrubForbidden`; tick pulls; hold cap; beat-while-sampling order; Ctrl-C in the wait; email never reaches a file; refused writes; pulls records jobs (plus no `@` in written pulls files).
- `infra/verify.mjs`: `spikeS2Problems` uses the new `spikeS2EntryGuarded`. The entry must be the one object of the `spikeS2 == 'on'` / `? [` ... `]` / `: []` true branch, and a comment never counts as the condition. A new self-test row puts the entry outside the conditional while the condition's text remains.
- `docs/spikes/S-2.md`:
  - Step 7: the hold cap and why, the async sampler, Ctrl-C in the wait.
  - Step 8: only the measured jobs' pulls count.
  - Step 13: no personal data, plus the `grep -l "@"` check.
  - "If a step fails": the refused-write behaviour.
  - "Where the results go": emails redacted and refused, and only the subscription name is recorded.
- `docs/DECISIONS.md`: decision 14, "Rework round 2", inside `## W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)`, before `## David's decisions`.

Second pass (review `wp4-spike-s2-hosted-r2-review.md`):

- `scripts/spikes/s2/lib.mjs`: `pullsVerdicts` reads `pull-allowance` `not-measured`, with a note naming the measured jobs, when executions are known but no pull row of a measured job exists (F-M2).
- `scripts/spikes/s2/measure.mjs`:
  - New export `PULL_FILTER` (`| where Log_s contains 'pull'`), used by `pullQuery` (F-M1).
  - New `requireMinZero`, called by `jobs` and `ws` after `resolveTarget` (F-m1).
  - New `interruption(deps, log, what)`: logs every press, keeps `interrupted`, and its `sleep` races the clock against the press; `jobs` and `ws` use it for every wait (F-m3).
  - The idle loop breaks before the probe when interrupted, and closes and drops a socket whose probe got no echo (F-m2, F-m3).
  - New export `onSigint` (`process.on`, returns its remover); `realDeps().onInterrupt` uses it (F-m3).
- `scripts/spikes/s2/s2.test.mjs`: `fakeAz` option `minReplicas`; `fakeSocketFactory` option `silentOn`; seven new tests (the pulls filter against the samples with `has` and `contains` emulated; no measured-job pulls; the final probe; min-1 refusal in `ws` and `jobs`; idle reconnect; Ctrl-C in an idle wait with a second press; `onSigint`).
- `infra/verify.mjs`: `spikeS2EntryGuarded` on comment-stripped, whitespace-folded text with an anchored condition (F-m4); three self-test rows (one-line layout passes; commented-out guard fails; a guard on the right of an or fails).
- `docs/spikes/S-2.md`: step 7 (min-0 refusal in `ws` and `jobs`, Ctrl-C behaviour); step 8 (the `contains` filter, `not-measured` without a measured-job pull, check for a cold start).
- `docs/DECISIONS.md`: decision 15, "Rework round 2, second pass", after decision 14 in the same section.

### Removed

- None.

## Validation

### Phase 0: Install and baseline

- `uv sync --project services/api --offline`: pass (installed from the uv cache; no network).
- `npm ci --offline --no-audit --no-fund`: pass (1430 packages from the npm cache; no network).
- `node --test scripts/spikes/s2/s2.test.mjs` (baseline): pass, 40 of 40.
- `node scripts/check.mjs` (baseline, before edits): exit 1. Only `mobile test` failed: 3 tests in `components/streak-motion.test.tsx`, `components/PactBand.test.tsx` and `features/rescue/RescueScreen.test.tsx`, each on jest's 5000 ms timeout, on the first run after a cold install while pytest ran beside other slices' load. The other 13 steps were ok. `apps/` is outside this slice and was not touched; the final run passed 1162 of 1162 (Phase 7). I treat these as load timeouts, not a regression.

### Phase 1 to 6: per-step validation

- `node --test scripts/spikes/s2/s2.test.mjs` after each phase: pass, 49 of 49 at the end (40 + 9 new).
- `node infra/verify.mjs --self-test`: pass. There are 7 spike rows, including "spike S-2 env entry outside the conditional while the condition text remains: ok (findings 1, expected 1)".
- `node infra/verify.mjs`: pass ("spike S-2 flag ok (0 problem(s))", "all checks ok"; the committed `main.bicep` passes the guard rule).
- `node scripts/secret-scan.mjs`: pass (900 files, 0 findings).
- `grep -ln "@" scripts/spikes/s2/samples/*.json`: no file, so the email pass changes no sample.
- `grep -n "Rework round 2" docs/DECISIONS.md`: present (decision 14).

### Phase 7: Re-verification of the earlier-pass majors (RT1 to RT4)

All pass after this round's edits:

| Major | Test(s) | Result |
|---|---|---|
| RT1 hold awaits echoes, final probe | `parseWsTrace summarises the cold, idle and hold phases` (`ws-trace-dropped.json`, `ws-trace-silent.json`); `negative control: heartbeats that stop echoing with no close never pass ws-survives-2h`; `negative control: a hold whose echoes stop with no close reads fail, never pass` | pass |
| RT2 az error in a jobs trial keeps completed trials | `negative control: an az error in trial 2 still writes a results file that holds trial 1` (`failPutAt`); `cleanup runs when the runner fails mid-trial` | pass |
| RT3 cleanup and matchTrial cover put-time starts | `an execution that starts before the message is visible is reported and stopped, never matched` (`earlyStart`) | pass |
| RT4 ws-idle fail path through parseWsTrace and wsVerdicts | `negative control: an idle probe that does not echo reads ws-idle fail, the other rows unaffected` (`ws-trace-idle-dropped.json`) | pass |

### Phase 7: Negative controls

Each control patched one file (two for d) by exact string replacement in a scratch script. The script refused a patch that did not apply or was a no-op. It ran the named check, then restored from the index with `git -C <worktree> checkout -- <file>`. `git diff --name-only` was empty after every control.

| Control | Patch | Check | Result |
|---|---|---|---|
| (a) spike endpoint answers with the flag off | `spike_s2.py`: `if not spike_s2_enabled():` -> `if False:` | `uv run --frozen --offline --directory services/api pytest -q tests/http/test_spike_s2.py` | exit 1: "Failed: DID NOT RAISE WebSocketDisconnect" (`test_spike_s2.py:55`) |
| (b) committed parameters with the flag on | `main.dev.bicepparam`: `spikeS2 = 'off'` -> `'on'` | `node infra/verify.mjs` | exit 1: "spike S-2 flag FAIL (1 problem(s))" |
| (c) a sample over a threshold reads pass | `lib.mjs` `verdictFor` `le`: `<=` -> `>=` | the verdict tests | exit 1: `recomputeVerdicts over the recorded results files` and `verdictFor ... an over-threshold value fails` fail |
| (d) a planted synthetic email reaches the results file | `lib.mjs`: email pass removed; `measure.mjs`: `keep` narrowing removed | `email never reaches a results file` | exit 1: that test fails |
| (e) tick pulls counted against the measured jobs | `lib.mjs`: `e.job && measured.has(e.job)` -> `e.job` | the tick-pulls tests | exit 1: `tick pulls do not change pulls per execution` and `pulls records the measured jobs ...` fail |
| (f) RT36 interrupt guard removed | `measure.mjs`: both `if (!interrupted)` -> `if (true)` | `Ctrl-C during the zero-replica wait ...` | exit 1: fails |
| (g) RT34 sample awaited before the beat | `measure.mjs`: `await sample;` moved before `beat += 1` | `the hold sends a beat while a replica sample is outstanding` | exit 1: fails |
| (h) RT33 text-only guard rule | `verify.mjs`: guard -> `tpl.includes("spikeS2 == 'on'")` | `node infra/verify.mjs --self-test` | exit 1: "env entry outside the conditional while the condition text remains: FAIL (findings 0, expected 1)" |
| (i) RT44 matchTrial returns null on reuse | `lib.mjs` `matchTrial`: `if (used.size > 0) return null;` | `matchTrial never matches ...` | exit 1: fails (the old `notEqual` would have passed) |
| (j) RT51 refused raw text loses the run | `measure.mjs`: raw refusal `throw e` | `a refused raw write keeps the measurements ...` | exit 1: fails |

### Phase 7: Project-wide validation (slice staged)

- `node scripts/check.mjs`: **exit 0**, "all 18 steps ok (--fast)". The steps: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (1655 passed, 208 skipped), scan, contracts, mobile lint, mobile typecheck, mobile test (1162 of 1162), web lint, web typecheck, web test and web build. No `tests/db` XX000 concurrent-run error occurred.
- `git status --short` after the check: no untracked output beyond the plan and research files (written by the earlier stages, left as they are).

### Second pass: validation

- `node --test scripts/spikes/s2/s2.test.mjs` before the edits: pass, 49 of 49; after: pass, 56 of 56 (49 + 7 new).
- `node infra/verify.mjs --self-test`: pass, 10 spike rows (3 new) ok. `node infra/verify.mjs`: "spike S-2 flag ok (0 problem(s))", "all checks ok": the committed `main.bicep` passes the token-based guard.
- `node scripts/secret-scan.mjs`: pass, 902 files, 0 findings.
- `git diff --cached --stat d5c9e20 -- apps packages`: empty.

Negative controls, second pass. The edits of this pass were staged first (as in the first pass), so each control is restored with `git -C <worktree> checkout -- <file>`. A scratch script (outside the worktree) patched by exact string on LF-folded text, refused a patch that did not apply or changed nothing, ran the check, and restored. `git diff --name-only` was empty after all fifteen. The task's five controls (A to E) were re-run on this tree.

| Control | Patch | Check | Result |
|---|---|---|---|
| A spike endpoint answers with the flag off | `spike_s2.py`: `if not spike_s2_enabled():` -> `if False:` | `uv run --frozen --offline --directory services/api pytest -q tests/http/test_spike_s2.py` | exit 1: "DID NOT RAISE WebSocketDisconnect" (`test_spike_s2.py:55`) |
| B committed parameters with the flag on | `main.dev.bicepparam`: `'off'` -> `'on'` | `node infra/verify.mjs` | exit 1: "spike S-2 flag FAIL (1 problem(s))" |
| C a sample over a threshold reads pass | `lib.mjs` `verdictFor` `le`: `<=` -> `>=` | s2 tests | exit 1: four verdict tests fail |
| D planted synthetic email reaches the results file | `lib.mjs` email pass removed; `measure.mjs` `keep` removed | s2 tests | exit 1: both email tests fail |
| E tick pulls counted against the measured jobs | `lib.mjs`: `e.job && measured.has(e.job)` -> `e.job` | s2 tests | exit 1: three pulls tests fail |
| F-M1 pulls KQL back to `has` | `PULL_FILTER` -> `has 'pull'` | s2 tests | exit 1: the pulls filter test fails |
| F-M2 no measured-job pulls reads 0 | `executions && !noJobPulls ?` -> `executions ?` | s2 tests | exit 1: the no-measured-job-pulls test fails |
| F-M3 final probe always echoes (the review's control) | the final `if (await h.echo(... final ...))` -> `if (true)` | s2 tests | exit 1: the final-probe test fails |
| F-m1 ws and jobs do not refuse min-1 | both `requireMinZero(target);` calls removed | s2 tests | exit 1: the min-1 test fails |
| F-m2 idle reuses a silent socket | the `if (!echoed) { sock.close(); sock = null; }` block removed | s2 tests | exit 1: the idle reconnect test fails |
| F-m3a sleep not interruptible | `Promise.race([deps.clock.sleep(ms), woken])` -> `deps.clock.sleep(ms)` | s2 tests with `--test-timeout=30000` | exit 1: the Ctrl-C idle test times out (the run never ends) |
| F-m3b second press not logged | the press log made first-press only | s2 tests | exit 1: the Ctrl-C idle test fails |
| F-m3c `onSigint` uses `once` | `process.on` -> `process.once` | s2 tests | exit 1: the `onSigint` test fails |
| F-m4a guard anchor removed | the anchor before `spikeS2` in the guard pattern (start, `(`, `,` or `=`) removed | `node infra/verify.mjs --self-test` | exit 1: the self-test row for a guard on the right of an or reads "FAIL (findings 0, expected 1)" |
| F-m4b whitespace not folded | the `.replace(/\s+/g, ' ')` fold removed | `node infra/verify.mjs` | exit 1: "spike S-2 flag FAIL (1 problem(s))" on the committed `main.bicep` |

Earlier-pass majors after the second pass: RT1 (hold awaits echoes, final probe) is now pinned on both halves, the per-beat half by `negative control: a hold whose echoes stop with no close reads fail, never pass` and the final probe by the new F-M3 test; RT2 (`an az error in trial 2 still writes a results file that holds trial 1`), RT3 (`an execution that starts before the message is visible is reported and stopped, never matched`) and RT4 (`an idle probe that does not echo reads ws-idle fail`) pass unchanged.

- `node scripts/check.mjs` with the second pass staged: **exit 0**, "check: all 18 steps ok (--fast)" (secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest, scan, contracts, mobile lint, mobile typecheck, mobile test 1162 of 1162, web lint, web typecheck, web test, web build). No `tests/db` XX000 concurrent-run error occurred.

### Manual verification (pending human)

- Runbook step 13 names the subscription-name-only record and the `@` check. How to verify: read `docs/spikes/S-2.md` step 13. Status: **pending human verification**.
- The hold cap and the refused-write behaviour are stated in the runbook. How to verify: read `docs/spikes/S-2.md` step 7 and "If a step fails". Status: **pending human verification**.
- `docs/DECISIONS.md`'s W8 slice section carries "Rework round 2". How to verify: read decision 14 of that section. Status: **pending human verification**.
- The pulls KQL with `Log_s contains 'pull'` returns the `Pulling image` and `Successfully pulled image` rows of the window. How to verify: the first hosted `pulls` run records pull events for the moment and media jobs. No query may run in this slice (D6). Status: **pending human verification** (first hosted run).
- Ctrl-C on the real process: one press logs `Ctrl-C: stopping` at once and the run ends with its results file; a second press logs `Ctrl-C again` and does not kill it. How to verify: press Ctrl-C during the idle phase of a hosted `ws` run (or a short `jobs` run). Status: **pending human verification**.
- `azRunnerAsync` (`spawn` through `cmd.exe`) behaves like `azRunner`. How to verify: the first hosted run's `ws` command logs replica samples with no "replica list failed". `realDeps` is never called by a test, and no az call runs in this slice (D6). Status: **pending human verification** (first hosted run).

## Rework 2

| Finding | Files changed | Note |
|---|---|---|
| RT31 (M1) | `lib.mjs`, `measure.mjs`, `s2.test.mjs`, `docs/spikes/S-2.md`, `docs/DECISIONS.md` | `account show` narrowed to `{ name }`; email redacted and refused; synthetic `user-synthetic@example.test` test; step 13; `@path` recorded as `<query-file>` |
| RT32 (M2) | `lib.mjs`, `measure.mjs`, `s2.test.mjs`, `samples/pull-rows-tick.json`, `docs/spikes/S-2.md` | pulls filtered to `params.jobs` (default moment and media); tick-pull sample and tests |
| RT33 | `infra/verify.mjs` | `spikeS2EntryGuarded` plus a self-test row |
| RT34 | `measure.mjs`, `s2.test.mjs` | `azRunnerAsync` / `azAsync` / `replicasAsync`; order test |
| RT35 | `lib.mjs`, `s2.test.mjs`, `docs/spikes/S-2.md` | 10200 s, with an inequality test and a settings.py literal check |
| RT36 | `measure.mjs`, `s2.test.mjs`, `docs/spikes/S-2.md` | `!interrupted` guards on cold and hold; test |
| RT43 | `s2.test.mjs`, `measure.mjs` | `fakeClock({ timeout: false })` run; `realDeps().clock.timeout` |
| RT44 | `s2.test.mjs` | exact-value asserts (`s2t02`, then `null` bounded by trial 2's insertion time) |
| RT51 | `lib.mjs`, `measure.mjs`, `s2.test.mjs`, `docs/spikes/S-2.md` | results first, raw skipped, `-refused.json` partial, exit 1 |
| RT1 to RT4 | none | re-verified by their existing tests (table above) |

No path that was dirty at my start and that I did not write was restored, reverted or deleted. The untracked r2 plan and research files are left as they are.

## Rework 2, second pass

Work list: `.rpi-tracking/reviews/2026-12-27/wp4-spike-s2-hosted-r2-review.md`, findings F-M1 to F-M3 and F-m1 to F-m4. Its notes (RT6, RT7, RT8, RT11, RT13, RT16 to RT19) are not findings and were not worked, except where a fix covers them: RT13 (Ctrl-C in the zero-replica wait takes up to 30 s) is covered by F-m3's interruptible sleep, and RT11 (no recorded control for the `clock.sleep` fallback) is unchanged.

| Finding | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `measure.mjs`, `s2.test.mjs`, `docs/spikes/S-2.md`, `docs/DECISIONS.md` | `PULL_FILTER` = `Log_s contains 'pull'`; test emulates KQL `has` and `contains` over the samples; control F-M1 |
| F-M2 (RT2) | `lib.mjs`, `s2.test.mjs`, `docs/spikes/S-2.md`, `docs/DECISIONS.md` | no measured-job pull row reads `not-measured` with a note; test over empty, tick-only and api-only events; control F-M2 |
| F-M3 (RT10) | `s2.test.mjs` | `fakeSocketFactory` `silentOn`; full-hold test with a silent final probe; the review's `if (true)` control now fails |
| F-m1 (RT3) | `measure.mjs`, `s2.test.mjs`, `docs/spikes/S-2.md`, `docs/DECISIONS.md` | `requireMinZero` in `jobs` and `ws`; `fakeAz` `minReplicas`; control F-m1 |
| F-m2 (RT4) | `measure.mjs`, `s2.test.mjs`, `docs/DECISIONS.md` | a socket whose probe got no echo is closed and replaced; control F-m2 |
| F-m3 (RT5, RT12) | `measure.mjs`, `s2.test.mjs`, `docs/spikes/S-2.md`, `docs/DECISIONS.md` | `interruption` (logged presses, interruptible sleep), no probe after a cut idle wait, `onSigint`; controls F-m3a to F-m3c |
| F-m4 (RT15) | `infra/verify.mjs`, `docs/DECISIONS.md` | the reviewer offered it as an option; taken: token-based guard plus three self-test rows; controls F-m4a, F-m4b |

No path that was dirty at my start and that I did not write was restored, reverted or deleted. The untracked r2 plan, research, review and findings files are left as they are.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | offline install ok; baseline check recorded (mobile load timeouts) |
| Step 0.2 | `[x]` | 40 of 40 |
| Step 1.1 | `[x]` | `lib.mjs` `EMAIL`, `FORBIDDEN` `email` |
| Step 1.2 | `[x]` | `measure.mjs` `keep`, `resolveTarget` |
| Step 1.3 | `[x]` | `s2.test.mjs` `accountUser`, the email tests |
| Step 1.4 | `[x]` | `docs/spikes/S-2.md` step 13 |
| Step 2.1 | `[x]` | `jobNamesFromJobsResults`, the `pullsVerdicts` filter |
| Step 2.2 | `[x]` | `pulls()` `params.jobs` |
| Step 2.3 | `[x]` | `samples/pull-rows-tick.json`, the tick tests |
| Step 3.1 | `[x]` | `spikeS2EntryGuarded` |
| Step 3.2 | `[x]` | self-test row; secret scan clean |
| Step 4.1 | `[x]` | `azRunnerAsync`, `azAsync` |
| Step 4.2 | `[x]` | `replicasAsync` in the hold |
| Step 4.3 | `[x]` | order test |
| Step 4.4 | `[x]` | `MAX_HOLD_SECONDS = 10200`, test, runbook |
| Step 4.5 | `[x]` | interrupt guards |
| Step 4.6 | `[x]` | Ctrl-C test |
| Step 4.7 | `[x]` | `fakeClock({ timeout: false })`, `realDeps().clock.timeout` |
| Step 5.1 | `[x]` | exact values; the bounded call uses `trials[1].insertionTime` (see deviations) |
| Step 5.2 | `[x]` | `writeResults` refusal path |
| Step 5.3 | `[x]` | refused-write tests |
| Step 5.4 | `[x]` | runbook "If a step fails" |
| Step 6.1 | `[x]` | DECISIONS decision 14 |
| Step 7.1 | `[x]` | RT1 to RT4 table |
| Step 7.2 | `[x]` | 10 controls, tree restored |
| Step 7.3 | `[x]` | `node scripts/check.mjs` exit 0 |
| Step 7.4 | `[x]` | nothing minor to fix |
| Step 7.5 | `[x]` | nothing beyond minor |
| Step 1.5 (added) | `[x]` | `--analytics-query` `@path` recorded as `<query-file>` (see deviations) |
| Step 7.0 (added) | `[x]` | this round's edits staged before the controls (see deviations) |
| Rework 2.2 F-M1 (added) | `[x]` | `measure.mjs` `PULL_FILTER`; test and control |
| Rework 2.2 F-M2 (added) | `[x]` | `lib.mjs` `pullsVerdicts`; test and control |
| Rework 2.2 F-M3 (added) | `[x]` | `s2.test.mjs` final-probe test; control |
| Rework 2.2 F-m1 (added) | `[x]` | `measure.mjs` `requireMinZero`; test and control |
| Rework 2.2 F-m2 (added) | `[x]` | `measure.mjs` idle reconnect; test and control |
| Rework 2.2 F-m3 (added) | `[x]` | `measure.mjs` `interruption`, `onSigint`; tests and controls |
| Rework 2.2 F-m4 (added) | `[x]` | `infra/verify.mjs` token-based guard; self-test rows and controls |
| Rework 2.2 docs (added) | `[x]` | `docs/spikes/S-2.md` steps 7 and 8; `docs/DECISIONS.md` decision 15 |
| Rework 2.2 check (added) | `[x]` | `node scripts/check.mjs` with the slice staged (see Second pass: validation) |

## Additional or Deviating Changes

- **The `pulls` raw record shows `--analytics-query`'s value as `<query-file>`.**
  - Reason: step 13's new `grep -l "@"` check (Step 1.4) would otherwise flag every pulls raw file, which recorded the `@<path>` argument; the path is also a local machine path. A test pins that no written pulls file holds `@`.
  - Trace: Step 1.4 (added as Step 1.5).
- **This round's edits are staged (`git add`), on top of round 1's staged change.**
  - Reason: the plan restores each negative control with `git checkout -- <file>`, which restores the index version. With only round 1 staged, that would have erased this round's edits. The task's verification also runs "with the slice staged" (the secret scan reads the staged diff). Staging is neither a commit nor a stash; the main session still owns the commit.
  - Trace: Step 7.2 (added as Step 7.0).
- **`FORBIDDEN` became named shapes, and the password shape's name is `passwd`.**
  - Reason: Step 5.2's refused file records the shape's name under `refused` and must pass `assertClean` itself. A name of `password` would match `/password/i` and refuse its own file.
  - Trace: Step 5.2.
- **New exported `scrubForbidden` in `lib.mjs`.**
  - Reason: Step 5.2 asks for every string field that matched the pattern to be replaced with `<refused>`. Pure logic belongs in `lib.mjs` by the harness convention, and it has its own unit test.
  - Trace: Step 5.2.
- **The RT44 bounded `matchTrial` call uses `trials[1].insertionTime`, as `matchTrials` bounds it.**
  - Reason: the plan said to run it and assert the value it returns. Both `timeNextVisible` and `insertionTime` return `null` on the sample; `insertionTime` mirrors the production call.
  - Trace: Step 5.1.
- **`ECHO_TIMEOUT_SECONDS` is exported from `measure.mjs`.**
  - Reason: Step 4.4's test uses the constant's real name. It lives in `measure.mjs`, not `lib.mjs`.
  - Trace: Step 4.4.
- **The fake `account show` answer now always carries the placeholder `id`.**
  - Reason: this makes the narrowing assertion (`{ name }` only) meaningful in every jobs test.
  - Trace: Step 1.3.
- **`delivery/<slug>/STATUS.json` was not written.**
  - Reason: this worktree is the external CoTraining repository, which has no `delivery/` folder, and STAGE-INPUT `writes` names no STATUS.json path. Stage status went through `fabrikken_emit_event` only.
  - Trace: out-of-band (agent procedure step 6).

- **Second pass: this pass's edits were staged too (`git add`), for the same reason as Step 7.0.**
  - Reason: the controls restore from the index.
  - Trace: Rework 2, second pass.
- **Second pass: `onSigint` is a new export of `measure.mjs`.**
  - Reason: F-m3 asks that a second press find a listener; `realDeps` is not exported and is never called by a test, so the listener registration got its own small function that a test can call (it uses `process.emit`, which raises no signal).
  - Trace: F-m3.
- **Second pass: F-m4 was taken, though the review calls it an option.**
  - Reason: the line-based rule failed closed on any reformat of `main.bicep`; the token rule keeps every earlier self-test row's result and adds the `||` refusal the line rule only had by layout.
  - Trace: F-m4.

## Blockers

None.

## Release Summary

This round touches 7 tracked files plus 1 new sample and this log:

- `scripts/spikes/s2/lib.mjs`
- `scripts/spikes/s2/measure.mjs`
- `scripts/spikes/s2/s2.test.mjs`
- `scripts/spikes/s2/samples/pull-rows-tick.json` (new)
- `infra/verify.mjs`
- `docs/spikes/S-2.md`
- `docs/DECISIONS.md`

The second pass changes `lib.mjs`, `measure.mjs`, `s2.test.mjs`, `infra/verify.mjs`, `docs/spikes/S-2.md`, `docs/DECISIONS.md` and this log, and adds no file.

It changes nothing in `apps/`, `packages/`, the API route, its settings or its tests, and no schema. Nothing was deployed. No az, gh, eas, cloud or network call was made; both installs ran offline from the local caches. The spike flag stays `off` in `infra/main.bicep` and `infra/main.dev.bicepparam`, and `infra/verify.mjs` still refuses it on (control b). An operator should know:

- The first hosted run is the real check of `azRunnerAsync` and of the pulls KQL's `contains` filter.
- `pull-allowance` reading `not-measured` with "no pull row of a measured job" means the window held no cold pull or the query found none: check before reading the row.
- `ws` and `jobs` now refuse a `minReplicas` other than 0, as `preflight` does.
- Before committing results, run step 13's `grep -l "@"` check.
- The `websockets` dependency (precondition 5, RT40 and RT46) is still deferred and is David's decision.
