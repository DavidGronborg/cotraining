<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-spike-s2-hosted-r3 | agent: implement:wp4-spike-s2-hosted-r3 -->
# Changes: Spike S-2 rework round 3 (fix the round-2 review)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp4-spike-s2-hosted-r3-plan.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp4-spike-s2-hosted-r3-research.md`
**Work list:** `.rpi-tracking/reviews/2026-12-27/wp4-spike-s2-hosted-r2-review.md` (F-M4, F-m5 to F-m7) and the task text; round 1's review `.rpi-tracking/reviews/2026-12-27/wp4-spike-s2-hosted-review.md` read for context. Review round 2 of this run: `.rpi-tracking/reviews/2026-12-28/wp4-spike-s2-hosted-r3-review.md` (F-M1, F-m1), logged under `## Rework 3, review round 2`
**Implementation date:** 2026-12-28
**Cadence:** run-to-handoff (unattended; nobody could be asked for pause-per-phase)
**Worktree:** `C:/dev/af-wt/wp4-spike-s2-hosted-r3` (external repository `cotraining`, branch `run/wp4-spike-s2-hosted-r3`, base 0619c42 with rounds 1 and 2 staged). Rules from its `CLAUDE.md`; the skill text and `SKILLS.lock.json` were read in the platform checkout. The `Agent` tool is not available to this role; all work ran in this context.

## Summary

This round fixes the four open findings of round 2's review. Each fix has a test and a negative control that fails without it.

- **F-M4 (RT20), major.** A `jobs` raw file now keeps one bounded summary per trial of the execution lists it polled. It no longer keeps each 2 s answer whole. The stated bound is under 13 KB a trial and under 660 KB for 50 trials, whatever the poll count or the job's history. A synthetic 50-trial run with a 100-execution history writes 188 KB. With the old recording the same run writes 84 MB.
- **F-m5 (RT21).** Pull durations are read as Go durations, so `in 1m2.5s` is 62.5 s.
- **F-m6 (RT22).** A trial cut by Ctrl-C is recorded `interrupted` and left out of every jobs row. It is never counted as failed.
- **F-m7 (RT25).** The final-probe test asserts `fail` and exit 1.

**Review round 2 of this run** (`wp4-spike-s2-hosted-r3-review.md`) found two more, both fixed with a test and negative controls:

- **F-M1 (RT1, RT2), major.** A Ctrl-C during a synchronous `az` call also ends that `az`, so the call failed before the press was seen and the trial read failed. A failed `az` call in a trial now waits `INTERRUPT_GRACE_MS` (250 ms, a real timer) for a pending press before it is classified. When the press came, the trial is `interrupted`, for a cut list and a cut put alike.
- **F-m1 (RT4), minor.** `parsePullRows` keeps every row the query's `contains 'pull'` returns. A failed pull reads `failed` and is counted in `pull-time`'s new `failed` field. A line of no known shape reads `unparsed`. Neither counts as a pull, so failed pulls alone never let `pull-allowance` pass.

After this round the harness tests pass 64 of 64. All 38 negative controls fail as they should, and `node scripts/check.mjs` exits 0 with the slice staged ("all 18 steps ok").

The task's other items were fixed in round 2 and verified by its review: the pulls filter, no pull rows reading `not-measured`, `minReplicas` in `ws` and `jobs`, the idle reconnect, SIGINT, and the token-based `spikeS2EntryGuarded`. They are kept unchanged, and their negative controls were run again. Two task asks had no finding behind them, and both are done: the runbook's VERIFY list now holds the exact pulls query, tied to `pullQuery` by a test, and `jobs` now has a second-press test. All 33 negative-control runs of rounds 1, 2 and 3 fail as they should. The harness tests pass 62 of 62 (56 at baseline). `node scripts/check.mjs` passes every step but `mobile test`. That step fails on one `apps/mobile` test, a different one on different runs, only under the parallel full suite. The suite passes 1271 of 1271 in band and 42 of 42 for that file alone. `apps/` is byte-identical to main 0619c42 (see Blockers).

## Changes

### Added

- `.rpi-tracking/changes/2026-12-28/wp4-spike-s2-hosted-r3-changes.md`: this log.

### Modified

- `scripts/spikes/s2/measure.mjs`:
  - `MAX_KEPT_LISTS = 6` and `MAX_KEPT_EXECUTIONS = 5` are new exported constants, with an RT20 comment.
  - `settle`, `az` and `azAsync` take `record` (default `true`). With `record: false` an answer is parsed and returned but not pushed to `raw`.
  - `jobs` lists executions with `record: false`. It pushes one `executionSummary` entry per trial, filled by each poll and by the cleanup's list.
  - `jobs` marks a trial cut by Ctrl-C before its match `interrupted: true`, and the trial's log line reads `interrupted`.
- `scripts/spikes/s2/lib.mjs`:
  - `DURATION` is replaced by an exported `goDurationSeconds` (Go duration parts `h`, `m`, `s`, `ms`, `us`, `µs`, `ns`, summed; null unless the whole token parses). `parsePullRows` uses it.
  - `jobsVerdicts` drops interrupted trials before every row, and adds `interruptedTrials` to `job-moment-lead`, `job-moment-fires` and `job-media-start`. Its doc comment says so.
- `scripts/spikes/s2/s2.test.mjs`:
  - `fakeAz` gains `history` (earlier executions of about 450 B each) and `liveOnly` (an execution is listed only once started).
  - New tests: `goDurationSeconds reads Go durations`, `a Go-duration pull of a minute or more is timed, not unparsed`, `interrupted trials are left out of every jobs row and counted; only interrupted reads not-measured`, `the runbook's VERIFY list holds the exact pulls query`, `a 50-trial jobs run writes a raw file under the stated bound` (with `RAW_BOUND_BYTES` and its arithmetic), and `negative control: Ctrl-C in a jobs trial marks it interrupted, leaves it out of the rows, and a second press still writes the results`.
  - The final-probe test is renamed `... has no hold-end, reads fail and exits 1`. It asserts `fail` and the exit code.
- `scripts/spikes/s2/samples/results-over.json`, `results-pass.json`: the recorded `verdicts` are recomputed with `recomputeVerdicts`, which adds `interruptedTrials: 0` to the three jobs rows. No other byte changed: a JSON round trip of each file was identical before the rewrite.
- `docs/spikes/S-2.md`:
  - "If a step fails" covers an interrupted trial.
  - "Where the results go" describes the bounded jobs raw record and states the bound.
  - The VERIFY pull-wording bullet names Go durations.
  - The VERIFY list ends with the exact pulls query for a synthetic `--since`, and a sentence on `contains` versus `has`.
- `docs/DECISIONS.md`: item 16, "Rework round 3", is added to the slice's own section `## W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)`. No other section is touched.
- Review round 2 of this run (F-M1, F-m1):
  - `scripts/spikes/s2/measure.mjs`: the trial `catch` awaits `pendingInterrupt(deps)` and records the trial `interrupted`, not errored, when a press arrived. The new exported `INTERRUPT_GRACE_MS = 250` sets the wait, and `deps.interruptGrace` can replace it (no test uses that hook, so the tests run the real timer).
  - `scripts/spikes/s2/lib.mjs`: `PULL_LINE` is `/pull/i`, the query's own test. The new `FAILED_PULL` gives the kind `failed`, tried first. `pullsVerdicts` counts only `pulled` and `pulling` rows as job pulls, and adds `failed` to the `pull-time` row. The `parsePullRows` docstring now describes all four kinds.
  - `scripts/spikes/s2/s2.test.mjs`: two new tests, `a failed pull is its own kind, counted in pull-time, never a pull` and `negative control: a Ctrl-C that ends the in-flight az call marks the trial interrupted, never failed`. The second cuts a list and a put: the fake az returns 130 and fires the press on the next turn.
  - `docs/spikes/S-2.md`: "If a step fails" covers a press during an `az` call. The VERIFY pull-wording bullet covers failed and unparsed rows.
  - `docs/DECISIONS.md`: two sub-items under item 16, in the slice's own section only.

### Removed

- None.

## Validation

### Phase 0: Install and baseline

- `uv sync --project services/api --offline`: pass (from the uv cache; no network).
- `npm ci --offline --no-audit --no-fund`: pass (1430 packages from the npm cache; no network).
- `node --test scripts/spikes/s2/s2.test.mjs` before any edit: pass, 56 of 56.
- `node infra/verify.mjs`: "all checks ok".

### Phase 1: RT20, a bounded jobs raw record

- `node --test scripts/spikes/s2/s2.test.mjs` after Steps 1.1 and 1.2: 56 of 56. The recorded results samples were then regenerated for the new `interruptedTrials` field (see Additional or Deviating Changes).
- `node --test --test-name-pattern="50-trial" scripts/spikes/s2/s2.test.mjs`: pass. The test's diagnostic reads "raw file 188316 B for 50 trials and 1100 polls (bound 675840 B)".
- The bound (Step 1.3). A worst-case summary entry was built with `JSON.stringify(_, null, 2)` at the raw file's nesting. It holds 6 kept views of 5 executions plus the cleanup's view of 5, with 64-character names and 16-character statuses, and comes to 8314 B. The other answers measured: a put 620 B, a delete 318 B, a stop (id and name) 579 B. With up to 5 stops a trial: 8314 + 620 + 318 + 5 × 579 = 12,147 B, so under 13 KB a trial. Fifty trials plus the preflight answers (about 3 KB) come to under 660 KB, the `RAW_BOUND_BYTES` the test asserts. Each stop beyond 5 in one trial adds about 0.6 KB. The real stop answer's shape is VERIFY on the first hosted run.

### Phase 2: RT21 and RT22

- `node --test --test-name-pattern="Go duration" scripts/spikes/s2/s2.test.mjs`: pass. Cases: 7.25, 6.8, 63.5, 62.5, 7200, 3605, 0.85, 0.0000015, a line with a parenthesised repeat, and null for `in 1m3.5x`, `in 3 seconds` and a line with no `in`.
- `node --test --test-name-pattern="interrupted" scripts/spikes/s2/s2.test.mjs`: pass (the unit case and the jobs run).

### Phase 3: RT25 and the runbook query

- `node --test --test-name-pattern="final probe" scripts/spikes/s2/s2.test.mjs`: pass.
- `node --test --test-name-pattern="runbook" scripts/spikes/s2/s2.test.mjs`: pass.

### Phase 5: Project-wide validation (this round staged)

- `node --test scripts/spikes/s2/s2.test.mjs`: pass, 62 of 62 (56 + 6 new).
- `node infra/verify.mjs`: "spike S-2 flag ok (0 problem(s))", "all checks ok". `node infra/verify.mjs --self-test`: ok.
- `node scripts/secret-scan.mjs`: 948 files, 0 findings.
- `git -C C:/dev/af-wt/wp4-spike-s2-hosted-r3 diff --cached --stat 0619c42 -- apps packages`: empty. `git diff --name-only` (unstaged): empty after every control.
- `node scripts/check.mjs`, run three times with the slice staged: exit 1 each time.
  - Ok every run: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (1655 passed, 208 skipped), scan, contracts, mobile lint and mobile typecheck.
  - `mobile test` failed every run, on one test of 1271. Run 1: `components/PactBand.test.tsx`, StreakChip "draws {state: building, weeks: 3}", on jest's 5000 ms timeout (the first run after a cold install). Runs 2 and 3: `features/rescue/RescueScreen.test.tsx`, "a claim refused with no_rescue_available says no rescues are left (da)", "Unable to find an element with testID: rescue-take". `npm test -w @cotraining/mobile` failed the same way.
  - `npx jest features/rescue/RescueScreen.test.tsx` alone: 42 of 42. `npx jest features/rescue`: 95 of 95. `npx jest --runInBand`, the whole mobile suite: **1271 of 1271**.
  - `apps/` and `packages/` are byte-identical to main 0619c42 (empty cached diff, no untracked file). So this is a load-dependent `apps/mobile` failure, which this slice does not own and did not cause. The web steps after `mobile test` did not run, because check stops at the first failed step. Round 2's changes log records the same kind of mobile timeouts at its baseline. No `tests/db` `ct_owner` `SQLSTATE XX000` error occurred.

### Negative controls (Steps 5.2 and 5.3)

A scratch script outside the worktree (`controls.mjs` in the session scratchpad) ran every control:

1. Patch the named file by exact string on LF-folded text. The script refuses a patch that does not apply, matches more than once when one match is meant, or changes nothing; none was refused.
2. Run the named check.
3. Restore with `git -C <worktree> checkout -- <file>`; this round's edits were staged first.
4. Fail the run if `git diff --name-only` is not empty.

Every control below failed its check (exit 1), as it should. Patch sites that rounds 1 and 2 named by their old text are re-expressed on the current text. R1-F-M3 now names the `cleanupTrial` line, because the new `executionSummary` holds the same window expression. R2-f now reads `if (!stop.interrupted) {` (two sites).

| Control | Patch | Check | Result (failing tests or lines) |
|---|---|---|---|
| R1-a flag check always on | `adapters/spike.py`: `return os.environ.get(SPIKE_S2_ENV) == ON` -> `return True` | pytest `tests/http/test_spike_s2.py` | exit 1: `test_flag_unset_refuses_the_handshake`, `test_only_the_exact_value_on_opens_it[...]` |
| R1-b / R2-b / B committed parameters with the flag on | `main.dev.bicepparam`: `spikeS2 = 'off'` -> `'on'` | `node infra/verify.mjs` | exit 1: "spike S-2 flag FAIL (1 problem(s))" |
| R1-c le flipped (`<=` to `>`) | `lib.mjs` `verdictFor` | s2 tests | exit 1: `verdictFor reads at most ...`, `the moment sample inside 90 s ...`, `the late sample ...`, `fewer than 50 moment trials ...` |
| R1 rework F-M1 missed-echo clause dropped | `lib.mjs` `wsVerdicts`: `h.closes.length > 0 \|\| (h.missedEchoes ?? []).length > 0` -> `h.closes.length > 0` | s2 tests | exit 1: `heartbeats that stop echoing ...`, `a hold whose echoes stop ...`, the final-probe test |
| R1 rework F-M2 `throw e` atop the trial catch | `measure.mjs` `jobs` | s2 tests | exit 1: `cleanup runs when the runner fails mid-trial`, `an az error in trial 2 ...` |
| R1 rework F-M3 cleanup window back to visible less 2 s | `measure.mjs` `cleanupTrial`: `trial.insertionTime ?? trial.timeNextVisible ?? ''` -> `trial.timeNextVisible ?? ''` | s2 tests | exit 1: `an execution that starts before the message is visible ...` |
| R1 rework F-M4 every idle probe read as echoed | `lib.mjs` `parseWsTrace`: `echoed: e.echoed === true` -> `echoed: true` | s2 tests | exit 1: `an idle probe that does not echo reads ws-idle fail ...`, `a socket that never opens ...` |
| R1 rework F-m2 `accept()` before the count | `spike_s2.py`: `await websocket.accept()` moved before `_open += 1` | pytest `tests/http/test_spike_s2.py` | exit 1: `test_concurrent_handshakes_cannot_exceed_the_cap` |
| R2-a / A spike endpoint answers with the flag off | `spike_s2.py`: `if not spike_s2_enabled():` -> `if False:` | pytest `tests/http/test_spike_s2.py` | exit 1: `test_flag_unset_refuses_the_handshake` and the exact-value cases |
| R2-c / C le flipped (`<=` to `>=`) | `lib.mjs` `verdictFor` | s2 tests | exit 1: four verdict tests |
| R2-d / D email pass and account keep removed | `lib.mjs` `.replace(EMAIL, '<email>')` -> identity; `measure.mjs` account `keep` -> `{}` | s2 tests | exit 1: `redact removes, and assertClean refuses, an email-shaped value ...`, `the az account answer's email never reaches a results file` |
| R2-e / E tick pulls counted | `lib.mjs`: `e.job && measured.has(e.job)` -> `e.job` | s2 tests | exit 1: `tick pulls do not change pulls per execution`, `no measured-job pull row ...`, `pulls records the measured jobs ...` |
| R2-f RT36 interrupt guards removed | `measure.mjs`: both `if (!stop.interrupted) {` before a connect -> `if (true) {` | s2 tests | exit 1: `Ctrl-C during the zero-replica wait opens no socket ...` |
| R2-g RT34 sample awaited before the beat | `measure.mjs`: `await sample;` before `beat += 1` | s2 tests | exit 1: `the hold sends a beat while a replica sample is outstanding` |
| R2-h RT33 text-only guard rule | `verify.mjs`: `return guarded.test(flat);` -> `return tpl.includes("spikeS2 == 'on'");` | `node infra/verify.mjs --self-test` | exit 1: "env entry outside the conditional while the condition text remains: FAIL", "guard commented out: FAIL", "guard on the right of an \|\|: FAIL" |
| R2-i RT44 matchTrial null on reuse | `lib.mjs` `matchTrial`: `if (used.size > 0) return null;` | s2 tests | exit 1: `matchTrial never matches one execution twice ...` and three verdict tests |
| R2-j RT51 refused raw text loses the run | `measure.mjs` raw refusal: `throw e` | s2 tests | exit 1: `a refused raw write keeps the measurements ...` |
| R2 second pass F-M1 = **N3-1** ('Pulling image' not matched) | `PULL_FILTER` -> `"\| where Log_s has 'pull'"` | s2 tests | exit 1: "every pull line passes \| where Log_s has 'pull'" in `the pulls filter matches the real pull lines ...`, and `the runbook's VERIFY list holds the exact pulls query` |
| R2 second pass F-M2 no measured-job pulls reads 0 | `lib.mjs`: `executions && !noJobPulls ?` -> `executions ?` | s2 tests | exit 1: `no measured-job pull row never lets the allowance pass` |
| R2 second pass F-M3 = **N3-3** (final probe replaced by true) | `measure.mjs`: ``if (await h.echo(`${SYNTHETIC_PREFIX}final`, ECHO_TIMEOUT_SECONDS)) {`` -> `if (true) {` | s2 tests | exit 1: `a hold whose final probe gets no echo has no hold-end, reads fail and exits 1` |
| R2 second pass F-m1 min-1 not refused | `measure.mjs`: both `requireMinZero(target);` removed | s2 tests | exit 1: `ws and jobs refuse an api whose minReplicas is not 0` |
| R2 second pass F-m2 idle reuses a silent socket | `measure.mjs`: the `if (!echoed) { sock.close(); sock = null; }` block removed | s2 tests | exit 1: `an idle probe with no echo and no close gets a fresh socket ...` |
| R2 second pass F-m3a sleep not interruptible | `Promise.race([deps.clock.sleep(ms), woken])` -> `deps.clock.sleep(ms)` | s2 tests, `--test-timeout=30000` | exit 1: `Ctrl-C in an idle wait ends it at once ...` |
| R2 second pass F-m3b second press not logged | the press log made first-press only | s2 tests | exit 1: the `ws` idle Ctrl-C test and the new `jobs` Ctrl-C test |
| R2 second pass F-m3c `onSigint` uses `once` | `process.on` -> `process.once` | s2 tests | exit 1: `onSigint keeps its listener ...` |
| R2 second pass F-m4a guard anchor removed | `verify.mjs`: `/(?:^\|[(,=])\s?spikeS2 ?==` -> `/spikeS2 ?==` | `node infra/verify.mjs --self-test` | exit 1: "guard on the right of an \|\|: FAIL (findings 0, expected 1)" |
| R2 second pass F-m4b whitespace not folded | `verify.mjs`: the `.replace(/\s+/g, ' ')` fold removed | `node infra/verify.mjs` | exit 1: "spike S-2 flag FAIL (1 problem(s))" on the committed `main.bicep` |
| **N3-2** no pull rows reading pass | `lib.mjs`: `const noJobPulls = jobPulls.length === 0;` -> `= false;` | s2 tests | exit 1: `no measured-job pull row never lets the allowance pass` |
| **N3-4** a 50-trial raw file over the bound | `measure.mjs`: `az(listArgs, { record: false })` -> `az(listArgs)` | s2 tests | exit 1: "raw file 84427657 B, bound 675840 B" in `a 50-trial jobs run writes a raw file under the stated bound` |
| N3-5 old `DURATION` regex | `lib.mjs`: `seconds = goDurationSeconds(text);` -> the round-2 `/\bin\s+([\d.]+)\s*(ms\|s)\b/i` reading | s2 tests | exit 1: `a Go-duration pull of a minute or more is timed, not unparsed` |
| N3-6 interrupted filter removed | `lib.mjs`: `const list = all.filter(...)` -> `const list = all;` | s2 tests | exit 1: the interrupted unit test and the `jobs` Ctrl-C test |
| N3-7 `trial.interrupted` never set | `measure.mjs`: the marking line removed | s2 tests | exit 1: the `jobs` Ctrl-C test |

The script made 33 runs: 28 for rounds 1 and 2, and 5 for round 3 alone. Round 2's A to E are the same patches as its (a) to (e), so each ran once. Round 1's (b) and round 2's (b) are the same patch and ran twice, both failing, shown as one row. N3-1 and N3-3 share the second pass's F-M1 and F-M3 patches. After all of them `git diff --name-only` was empty, and `node --test scripts/spikes/s2/s2.test.mjs` passed 62 of 62 again.

### Review round 2 of this run (F-M1, F-m1)

- `node --test scripts/spikes/s2/s2.test.mjs`: pass, 64 of 64 (62 + 2 new). The in-flight Ctrl-C test takes about 0.5 s, because it runs the real 250 ms grace twice.
- Negative controls: a copy of the script above (`controls-r3b.mjs` in the session scratchpad), with the same apply, run, restore and clean-tree checks. It ran with this round's edits staged, and every control's restore was `git checkout --`. **All 38 runs failed as they should (exit 1), and none was refused.**
  - The 33 earlier runs are the ones in the table above. One patch site was re-expressed on the current text: R1r2-F-M2 now inserts `throw e;` above the catch's new F-M1 comment. That control now also fails the new in-flight test.
  - Five new runs:

| Control | Patch | Check | Result |
|---|---|---|---|
| N4-1 F-M1 grace removed | `measure.mjs`: `await pendingInterrupt(deps);` deleted | s2 tests | exit 1: `a Ctrl-C that ends the in-flight az call ...` |
| N4-2 F-M1 failed call never read as interrupted | `measure.mjs`: `if (stop.interrupted && !trial.execution) {` in the catch -> `if (false) {` | s2 tests | exit 1: the same test |
| N4-3 F-m1 failed-pull lines dropped again | `lib.mjs`: `PULL_LINE = /pull/i` -> the old `/\bpull(?:ing\|ed)\b/i` | s2 tests | exit 1: `a failed pull is its own kind ...` |
| N4-4 F-m1 failed kind removed | `lib.mjs`: `if (FAILED_PULL.test(text)) {` -> `if (false) {` | s2 tests | exit 1: the same test |
| N4-5 F-m1 failed rows counted as pulls | `lib.mjs`: the `pulled`/`pulling` kind filter on `jobPulls` removed | s2 tests | exit 1: the same test (the allowance would read `pass` on failed pulls alone) |

  - After the last run, `git diff --name-only` was empty.
- `node scripts/check.mjs` with the slice staged: **exit 0**, "check: all 18 steps ok (--fast)". It covered the secret scan, scripts test, infra verify self-test and infra verify ("spike S-2 flag ok (0 problem(s))"), uv sync, ruff, mypy, pytest (1655 passed, 208 skipped), scan, contracts, mobile lint, typecheck and test (1271 of 1271), and the web steps. There was no `ct_owner` `SQLSTATE XX000` error, and the earlier `apps/mobile` failure did not recur.
- `node scripts/secret-scan.mjs`: 950 files, 0 findings. `git diff --cached --stat 0619c42 -- apps packages`: empty.

### Manual verification (pending human)

- F-M1 on the real process: a Ctrl-C during an `az` call of a `jobs` trial on the first hosted run should log `an az call ended with the Ctrl-C` and record the trial `interrupted`. If `cmd /c az.cmd` waits on its "Terminate batch job" prompt instead of exiting, record that. How to verify: runbook step 5, one deliberate press. Status: **pending human verification**.

- The bound's arithmetic matches the caps in `measure.mjs`. How to verify: read Phase 1 above against `MAX_KEPT_LISTS`, `MAX_KEPT_EXECUTIONS` and the comment above `RAW_BOUND_BYTES` in `s2.test.mjs`. Status: **pending human verification**.
- Every negative control of rounds 1, 2 and 3 is listed above with its observed failure. How to verify: compare the table with the two 2026-12-27 changes logs. Status: **pending human verification**.
- Decision 16 in the slice's W8 section, and the runbook's three passages plus the VERIFY query. How to verify: read `docs/DECISIONS.md` and `docs/spikes/S-2.md`. Status: **pending human verification**.
- On the first hosted run (David's, outside this slice), three checks:
  - the query returns the window's `Pulling image` and `Successfully pulled image` lines;
  - the pull duration is a Go duration as parsed;
  - the jobs raw file is under the bound, and the real `az containerapp job stop` answer is no larger than assumed.
  How to verify: runbook steps 5, 8 and 13. Status: **pending human verification**.
- Round 2's manual items still stand: step 13, Ctrl-C on the real process, and `azRunnerAsync` on the first hosted run. Status: **pending human verification**.

## Rework 3

Work list: `.rpi-tracking/reviews/2026-12-27/wp4-spike-s2-hosted-r2-review.md` F-M4, F-m5, F-m6 and F-m7, plus the task text. The review's notes (RT6, RT7, RT8, RT16, RT23, RT24, RT26, RT27, RT28, RT30) are not findings and were not worked. No path dirty at the start was restored, reverted or deleted. Nothing looked stray.

| Finding | Files changed | Note |
|---|---|---|
| F-M4 (RT20) | `measure.mjs`, `s2.test.mjs`, `docs/spikes/S-2.md`, `docs/DECISIONS.md` | Bounded per-trial execution-list summary (`record: false`, `executionSummary`, caps 6 and 5). Bound: under 13 KB a trial, 660 KB for 50. 50-trial test (188 KB measured). Control N3-4 (84 MB) |
| F-m5 (RT21) | `lib.mjs`, `s2.test.mjs`, `docs/spikes/S-2.md`, `docs/DECISIONS.md` | `goDurationSeconds`. Unit and minute-pull tests. Control N3-5 |
| F-m6 (RT22) | `measure.mjs`, `lib.mjs`, `s2.test.mjs`, `samples/results-*.json`, `docs/spikes/S-2.md`, `docs/DECISIONS.md` | `trial.interrupted`, excluded from every jobs row, `interruptedTrials`. Unit and `jobs` Ctrl-C tests (second press, results written). Controls N3-6, N3-7 |
| F-m7 (RT25) | `s2.test.mjs` | Asserts `fail` and exit 1. Control N3-3 |
| Task (a) exact query in the VERIFY list | `docs/spikes/S-2.md`, `s2.test.mjs`, `docs/DECISIONS.md` | Query block plus a test tying it to `pullQuery`. Control N3-1 |
| Task (b), (c) and the minors already fixed in round 2 | none | Kept unchanged. Controls re-run (table above) |

## Rework 3, review round 2

Work list: `.rpi-tracking/reviews/2026-12-28/wp4-spike-s2-hosted-r3-review.md` F-M1 and F-m1 (findings log rows RT1, RT2, RT4). Its NOTE rows (RT3, RT5 to RT18) are not findings and were not worked. Every fix of rounds 1, 2 and 3 is kept, and their controls were run again. No path dirty at the start was restored, reverted or deleted, and nothing looked stray.

| Finding | Files changed | Note |
|---|---|---|
| F-M1 (RT1, RT2) | `scripts/spikes/s2/measure.mjs`, `s2.test.mjs`, `docs/spikes/S-2.md`, `docs/DECISIONS.md` | The trial catch waits `INTERRUPT_GRACE_MS` (250 ms) for a pending press, then records `interrupted` instead of `error`; a cut put works the same way. A test cuts a list and a put, with the press fired after the failed call returns. It asserts `interrupted`, no `error`, `interruptedTrials 1`, `failedTrials 0`, `errored 0`, exit 0 and the Ctrl-C line. Controls N4-1 (the review's "remove the yield") and N4-2 |
| F-m1 (RT4) | `scripts/spikes/s2/lib.mjs`, `s2.test.mjs`, `docs/spikes/S-2.md`, `docs/DECISIONS.md` | Chose to read a failed pull as its own kind (`failed`), not to delete the branch. `unparsed` is now reachable, and only `pulled` and `pulling` count as pulls. Test and controls N4-3 to N4-5 |

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | offline `uv sync` and `npm ci` |
| Step 0.2 | `[x]` | 56 of 56; verify "all checks ok" |
| Step 1.1 | `[x]` | `measure.mjs` `settle`, `az`, `azAsync` `record` |
| Step 1.2 | `[x]` | `measure.mjs` `executionSummary`, `listExecutions(observe)` |
| Step 1.3 | `[x]` | bound stated as 13 KB a trial and 660 KB for 50 (deviation: the plan's 8 KB and 400 KB undercounted; see below) |
| Step 1.4 | `[x]` | `fakeAz` `history`, `liveOnly`; 50-trial test |
| Step 2.1 | `[x]` | `lib.mjs` `goDurationSeconds` |
| Step 2.2 | `[x]` | two tests |
| Step 2.3 | `[x]` | `measure.mjs` `trial.interrupted` |
| Step 2.4 | `[x]` | `lib.mjs` `jobsVerdicts`, `trialsRow` |
| Step 2.5 | `[x]` | `jobs` Ctrl-C test and unit case |
| Step 3.1 | `[x]` | final-probe test tightened |
| Step 3.2 | `[x]` | VERIFY query block in `docs/spikes/S-2.md` |
| Step 3.3 | `[x]` | runbook-query test |
| Step 4.1 | `[x]` | `docs/spikes/S-2.md` three passages |
| Step 4.2 | `[x]` | `docs/DECISIONS.md` item 16 |
| Step 5.1 | `[?]` | every slice-owned step green; `node scripts/check.mjs` exits 1 on an `apps/mobile` load failure outside the slice (Blockers) |
| Step 5.2 | `[x]` | 28 round-1 and round-2 control runs fail |
| Step 5.3 | `[x]` | N3-1 to N3-7 fail |
| Step 5.4 | `[x]` | no `apps`/`packages` diff; flag off; secret scan 0; no az, gh, eas or network call |
| Step 5.5 | `[x]` | no lint issue |
| Step 1.5 (added) | `[x]` | `samples/results-over.json`, `results-pass.json` verdicts recomputed (see deviations) |
| Review round 2: F-M1 (added) | `[x]` | `measure.mjs` grace before classifying a failed az call; test; N4-1, N4-2 |
| Review round 2: F-m1 (added) | `[x]` | `lib.mjs` `failed` kind; test; N4-3 to N4-5 |
| Review round 2: Step 5.1 rerun (added) | `[x]` | `node scripts/check.mjs` exit 0, all 18 steps ok; the `[?]` on Step 5.1 above is resolved by this run |

## Additional or Deviating Changes

- The bound is 13 KB a trial and 660 KB for 50 trials, not the plan's 8 KB and 400 KB.
  - Reason: built at the raw file's nesting with 64-character names, a worst-case summary alone is 8.3 KB. The plan's figure also left out the put, delete and stop answers. The stated figure is the measured worst case rounded up (Validation, Phase 1). The real run measured 188 KB.
  - Trace: Step 1.3, Open Decision D-03.
- The 50-trial test runs with `--lead 10 --cooldown 0`, and on a `fakeAz` with `liveOnly`.
  - Reason: the existing fake lists an execution before its start time, so every trial matched at its first poll. That would make the size test meaningless: `polls > 1` would fail. `liveOnly` makes each trial poll about 20 times (1100 polls in all). The 10 s lead keeps the negative control's unbounded raw file at 84 MB instead of about 250 MB with the 90 s lead. The summary's size does not depend on the lead.
  - Trace: Step 1.4.
- The 50-trial test's view assertion allows the previous trial's execution.
  - Reason: with `--cooldown 0` the previous trial's execution starts inside the 2 s slack before the next put, so it is in that trial's window. That is the cleanup's own window, by design.
  - Trace: Step 1.4.
- `samples/results-over.json` and `results-pass.json` have their recorded verdicts recomputed.
  - Reason: `recomputeVerdicts over the recorded results files` compares the recorded rows with recomputed ones, and every jobs row now carries `interruptedTrials`. Only that field was added.
  - Trace: Step 2.4 (added Step 1.5).
- `MAX_KEPT_LISTS` and `MAX_KEPT_EXECUTIONS` are exported.
  - Reason: the test asserts the caps by name.
  - Trace: Step 1.2.
- `goDurationSeconds` no longer reads a space between number and unit (`in 7.25 s`), which the old `DURATION` did.
  - Reason: a Go duration never has one. No sample has one, and the recorded samples read the same values.
  - Trace: Step 2.1.
- The VERIFY query block is the last item of the VERIFY list, with its fence at column 0.
  - Reason: the test checks the query verbatim, line for line. Indenting it inside a list item would change its text.
  - Trace: Step 3.2.
- The 50-trial test prints the measured raw size as a `t.diagnostic`.
  - Reason: so the measured figure can be checked on any run.
  - Trace: Step 1.3.

- Review round 2, F-M1: the grace is a 250 ms real timer, not the review's suggested `setImmediate`.
  - Reason: `spawnSync` blocks the loop, so the signal waits in libuv until the loop next polls for I/O. A `setImmediate` queued from a check-phase or poll-phase callback can run before that poll. A timer cannot, because the loop polls while it waits for the timer. The cost is 250 ms on an `az` error, which ends the run anyway. Whether a real press arrives within 250 ms of `az` exiting is VERIFY on the first hosted run (Manual verification).
  - Trace: review F-M1, recommended action.
- Review round 2, F-m1: `pull-time` gains a `failed` field.
  - Reason: so failed pulls the query returns are counted in the results, not hidden. No recorded sample changes, because none holds a failed-pull line.
  - Trace: review F-m1.

## Blockers

None open. The entry below is the first pass's; it was resolved by review round 2's rerun (`node scripts/check.mjs` exit 0, `mobile test` 1271 of 1271).

- (resolved) `node scripts/check.mjs` exits 1 on `mobile test`. On every run one `apps/mobile` test of 1271 fails under the parallel full suite: `RescueScreen.test.tsx` "no_rescue_available ... (da)" on two runs, `PactBand.test.tsx` StreakChip on a jest timeout on the first. That file passes alone (42 of 42), and the whole suite passes in band (1271 of 1271). `apps/` and `packages/` are byte-identical to main 0619c42, so this slice did not cause it and may not edit it. Every other step of check is ok.
  - Options: (a) review and land this slice with the failure recorded, and rerun `node scripts/check.mjs` on main when the machine is less loaded; (b) a separate `apps/mobile` slice that makes those tests robust under parallel load, for example the `rescue-take` wait.
  - Recommended: (a) for this slice, plus (b) as a follow-up if `--full` on main fails the same way.

## Release Summary

Seven files changed: `scripts/spikes/s2/measure.mjs`, `lib.mjs`, `s2.test.mjs`, `samples/results-over.json`, `samples/results-pass.json`, `docs/spikes/S-2.md` and `docs/DECISIONS.md`. Every edit is staged on top of rounds 1 and 2; nothing is committed.

Nothing changed in `apps/`, `packages/`, the API route, its settings or its tests, `infra/` or any schema. Nothing was deployed. No az, gh, eas, cloud or network call was made, and both installs ran offline. The spike flag stays `off`, and `infra/verify.mjs` still refuses it on (control R1-b).

For an operator:

- A `jobs` raw file now holds one summary per trial of the execution lists, not each poll's answer. It stays under the stated bound (13 KB a trial, 660 KB for 50 trials), so runbook step 13 can commit it.
- A minute-long pull is now timed.
- A Ctrl-C run reads its completed trials only, and counts the cut trial in `interruptedTrials`.
- The runbook's VERIFY list carries the exact pulls query to confirm on the first hosted run.
- Review round 2: a Ctrl-C that ends an in-flight `az` call also records the trial `interrupted`, after a 250 ms wait. Failed-pull rows are counted as `failed` in `pull-time` and never as pulls. This round touched five files, all within the slice: `measure.mjs`, `lib.mjs`, `s2.test.mjs`, `docs/spikes/S-2.md` and `docs/DECISIONS.md`. They are staged, nothing is committed, and nothing was deployed or called.
