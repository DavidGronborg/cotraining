<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-spike-s2-hosted-r2 | agent: research:wp4-spike-s2-hosted-r2 -->
# Research: Spike S-2 rework round 2 (fix the round-1 review's last pass)

**Commit:** d5c9e200515b60ffe5fadc575cd625226dde8258 (round 1's whole change is staged, uncommitted, in this worktree)
**Branch:** run/wp4-spike-s2-hosted-r2
**Repo:** cotraining
**Date:** 2026-12-27

Round 1 of slice `wp4-spike-s2-hosted` was reviewed twice. The last pass (`.rpi-tracking/reviews/2026-12-27/wp4-spike-s2-hosted-review.md`, "Re-review 2") left two Major findings (RT31, RT32) and five Minor ones to fix in the harness, plus two test gaps (RT43, RT44), `spikeS2Problems` (RT33) and the lost-run behaviour of `assertClean` (RT51). This research confirms each finding against the code, selects the fix for each, and lists the negative controls. Read-only: no code was changed. The `websockets` dependency (RT40, RT46) stays deferred and is not in this round's task.

## Scope and Success Criteria

- Scope in: `scripts/spikes/s2/` (lib, measure, tests, samples), `docs/spikes/S-2.md`, `infra/verify.mjs` (`spikeS2Problems` and its self-test rows), the slice's section in `docs/DECISIONS.md` (record "rework round 2"). Scope out: `apps/`, `packages/`, the `websockets` dependency, any az/gh/eas/network call, deploy.
- Assumptions:
  - Round 1's staged change is the base; every round-1 test stays green (40 of 40 harness tests per the review).
  - Install per CLAUDE.md (`uv sync --project services/api`, `npm ci`) is NOT run by research. `node_modules` and `services/api/.venv` are absent in this worktree. The implementer must install offline (D6: no network); if that is impossible, `uv run --frozen --offline` as the review used.
  - Database tests share a cluster-wide Postgres: an `XX000` role error is a concurrent run, to be recorded in the changes log.
- Success criteria for this research:
  - The planner can begin without re-investigating any of the 7 Major and Minor fixes or the 3 test additions.
  - Each finding has a cited cause and one selected fix, and each negative control the task names has a concrete test.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-spike-s2-hosted-r2 --repo C:/dev/af-wt/wp4-spike-s2-hosted-r2 --term spikeS2Problems --term pullsVerdicts --term COTRAINING_SPIKE_S2` exited 0 but printed 11 `worktree-file` hits (`ok:false`), all in the round-1 worktree `C:/dev/af-wt/wp4-spike-s2-hosted` and all in its `.rpi-tracking` files (changes, findings, plan, research, review). Disposition: related, not the same change. That worktree holds round 1's own tracking files, which are the staged base of this worktree; none of the hits is a fix of RT31 to RT51 (no commit, pickaxe, branch or head-file hit). The fixes below are absent from the code (see Premise).
- Task kind: change - STAGE-INPUT `taskKind` (a rework of an existing feature).
- Premise: CONFIRMED - each claim the task rests on, against the tree at d5c9e20 with round 1 staged:
  - The `az` wrapper pushes every parsed answer into `raw` (`scripts/spikes/s2/measure.mjs:173-182`); `resolveTarget` calls `az account show -o json` (`measure.mjs:204`) and reads only `account.name`; `writeResults` writes `raw` as `-raw.json` (`measure.mjs:251-253`). `redact` handles GUIDs, storage name, api host and pop receipts only (`lib.mjs:519-531`); `FORBIDDEN` has no email pattern (`lib.mjs:533-540`). The fake az answers `{ name: subscription }` only (`s2.test.mjs:368`).
  - `jobPulls` takes every pull row with a `job` (`lib.mjs:474`), and `parsePullRows` sets `job` from `JobName_s` (`lib.mjs:273`); `pullQuery` includes `caj-cotraining-tick` (`measure.mjs:549`); the denominator counts only executions named in the jobs results files (`lib.mjs:450-460`).
  - `spikeS2Problems` tests `tpl.includes("spikeS2 == 'on'")` anywhere (`infra/verify.mjs:226`).
  - `azRunner` uses `spawnSync` (`measure.mjs:600-608`) and the hold loop calls `replicas('hold')` through it (`measure.mjs:516-519`, `452-455`).
  - `MAX_HOLD_SECONDS = 10800` (`lib.mjs:13`) equals `spike_s2_connection_max_seconds = 10800` (`services/api/cotraining/settings.py:164`).
  - After the cold wait, the cold and hold sockets open whatever `interrupted` says (`measure.mjs:476-481`, `506-508`); only the idle loop checks it (`measure.mjs:486`).
  - The fake clock has `timeout`; `realDeps().clock` has none (`s2.test.mjs:340-349`, `measure.mjs:613-617`), so the `clock.sleep` fallback at `measure.mjs:405` is not exercised by any test.
  - `notEqual(matchTrial(...)?.name, first.name)` passes on null (`s2.test.mjs:111`).
  - `assertClean` is called before either `deps.write` (`measure.mjs:250-253`).

## Research Questions

- Q1 (RT31). What reaches the raw file from `az account show`, and how to stop it without losing the subscription check?
- Q2 (RT32). How to restrict pulls to the measured jobs?
- Q3 (RT33). How to make `spikeS2Problems` check that the condition guards the entry?
- Q4 (RT34). How to avoid a synchronous az call during the hold?
- Q5 (RT35). What cap for `--hold` clears the route's cap?
- Q6 (RT36). Where must the interrupt check sit?
- Q7 (RT43/RT44). How to test the open-timeout fallback and fix the null-passing assertion?
- Q8 (RT51). How to keep a run's measurements when `assertClean` refuses?
- Q9. Which round-1 majors must be re-verified, and by which existing tests?

## Selected Approach

One local fix per finding, all in the files round 1 owns, each with a negative control (a test that fails on the unfixed code).

**Rationale:** every cause is local and cited above; no design choice is contested, so no divergent-design step ran. Each fix reuses a mechanism already in the file (`redact`, `FORBIDDEN`, `topLevelBlock`, the fake clock and fake az), so the diff stays small and the 40 existing tests keep their shape.

**Pattern reference:** `redact`/`assertClean` at `scripts/spikes/s2/lib.mjs:525-548`; `topLevelBlock` and the self-test rows at `infra/verify.mjs:253-262, 438-443`; the fake az `fakeAz` at `scripts/spikes/s2/s2.test.mjs:355-400`.

**Fix list (the planner's input):**

1. **RT31 / M1, personal data.**
   - In `resolveTarget`, keep the `account show` answer out of `raw`: the wrapper records every value, so pass a narrowing step. Preferred: give `az` an optional `{ keep }` option (a function mapping the parsed value to what is recorded) and call it for `account show` with `(a) => ({ name: a?.name })`. The subscription name `AgentFabrikken-Central` is non-personal (it is the fixed `SUBSCRIPTION` constant, `measure.mjs`), so the name is allowed; `id`, `tenantId` and `user` are never recorded. This matches the record: the harness reads only `name`.
   - Add `EMAIL = /[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+/g` to `redact` (replace with `<email>`), so an email-shaped value anywhere is removed (the task says "redact/assertClean catch an email-shaped value anywhere"), and add the same pattern to `FORBIDDEN` as a second line of defence. Order matters: the email pass must not damage the api host or pop-receipt handling; the synthetic ghcr names in samples contain no `@`. Check the committed samples and results-*.json for `@` before adding (grep: none expected; the implementer verifies).
   - Do not reject on `FORBIDDEN` for an email after `redact` has already replaced it: `assertClean` runs after `redact`, so it only fires on text that bypassed `redact`. Keep it as a guard on direct callers and pin it with a unit test on `assertClean` itself.
   - Test: `fakeAz` takes `accountUser` (default none); one test plants `user-synthetic@example.test` as `account show` `user.name` and asserts that neither written file contains it; negative control: remove the narrowing and the redaction and the test fails. A second unit test: `redact('x user-synthetic@example.test y')` has no `@`; `assertClean` throws on an email.
   - Runbook step 13: say the results files carry no account, tenant or email (they record the subscription name only), and tell the person to read the diff of `docs/spikes/results/` for an `@` before committing (a one-line `grep -l "@" docs/spikes/results/S-2-*.json` check).
2. **RT32 / M2, tick pulls.** `pullsVerdicts` takes `inputs.jobs` (an array of job names, `caj-cotraining-<moment|media>`) and counts only pulls whose `e.job` is in it. `executionsFromJobsResults` keeps returning a count; add `jobNamesFromJobsResults(resultsList)` returning the set from each file's `params.job` (`lib.mjs` `recomputeVerdicts` already reads `p.job`, `lib.mjs:510`). `pulls()` (`measure.mjs:568`) passes the names into `params.jobs` so `verdict` recomputes the same row from the file (`recomputeVerdicts` passes `p` as inputs, `lib.mjs:512`). When `inputs.jobs` is absent default to the moment and media names, never to "every job", so the tick can never count. Test: add a tick pull pair to `samples/pull-rows.json` (or a second sample) and assert `pulls` is unchanged with it present (and, as negative control, that it changes if the filter is removed). The pull-time row keeps covering every pull, as documented (`lib.mjs:466`).
3. **RT33, env guard.** Replace the `includes` test at `infra/verify.mjs:226` with a block check: find the line that carries `COTRAINING_SPIKE_S2`, then require that the nearest preceding `spikeS2 == 'on'` condition opens the array that contains it, i.e. the text from `spikeS2 == 'on'` to the entry holds `? [` and no `: [` or `]` at the array level between them, and that the entry is followed by `: []`. A cheaper, adequate rule: between the last `spikeS2 == 'on'` before the entry and the entry itself there is no line `: [` / `: []` and no closing `]` line (one `? [` only). Self-test rows: the existing 6, plus "entry moved out of the conditional while condition text remains" (the case from the review: condition text in a comment or an unrelated expression, entry in an unconditional array) expecting 1 problem. The row text must pass `scripts/secret-scan.mjs` (no `<secret-named> = '<literal>'` shape; use the existing `env()` helper).
4. **RT34, sync az during hold.** Add `deps.runnerAsync?.(args)` (a promise-returning twin of `runner`). In `realDeps`, implement it with `spawn` (same cmd.exe `/d /s /c` form and `checkAzArgs`, `maxBuffer` by collecting chunks). The hold sampler `replicas` becomes async and, in the hold loop, is awaited concurrently with the heartbeat, not before it: start the sample as a promise, send the beat, await both. Tests use a fake `runnerAsync`; when it is absent the sync runner is used (so existing tests keep working). Test: a fake runner that takes (in fake clock time) longer than the echo timeout still lets a beat echo, i.e. the beat is sent while the sample is outstanding (assert the order of events).
5. **RT35, hold cap.** `MAX_HOLD_SECONDS = 10200` (the route cap 10800 less 600 s, covering the server timer's earlier start, the 25 s beat, the 10 s echo timeout and the final probe). Add a test asserting `MAX_HOLD_SECONDS + WS_HEARTBEAT_SECONDS + 10 < 10800`, which fails if the cap is raised again. Runbook: state the cap and why.
6. **RT36, interrupt.** After the zero-replica wait, `if (!interrupted)` guards the cold socket block; the hold block likewise (`if (!interrupted)`); the results file is still written. Test: a fake `onInterrupt` fires during the wait; assert no socket was opened (count `deps.ws` calls) and results were written. Negative control: remove the guard and the test fails.
7. **RT43, open-timeout fallback.** Parametrize `fakeClock` with `{ timeout: false }` and run one ws test (the open-failed one) on it; also make `realDeps().clock` define `timeout` as `sleep` so the two agree (the fallback line stays as a tolerated shape). Assert `open-failed` with `reason: 'timeout'`.
8. **RT44, null assertion.** Assert the exact expected value: the second `matchTrial(trials[0], execs, used)` with the first execution used returns `null`, so `assert.equal(second, null)` (the trial has only one execution in the sample, or the next candidate is trial 2's, rejected by `notAfter`: the implementer reads the sample to pick `null` or the specific name). A null result must not pass a `notEqual`.
9. **RT51, refused write.** In `writeResults`, build both texts first; write the measurements file before the raw file; when `assertClean` throws on a text, write a redacted partial file instead of nothing: `S-2-<label>-<stamp>-refused.json` holding the results with the offending pattern name and `refused: true`, and log the pattern. Concretely: `try { assertClean(text) } catch (e) { text = redact(JSON.stringify({ refused: e.message, ...results with raw omitted }, ...)); mark }`. The partial file must itself pass `assertClean` (drop the offending field: the raw array is the only source of untrusted text in practice, so omit `raw` and keep the results). Return exit 1. Test: a fake az whose answer contains `password` in a raw value: the results file exists and carries the trials; the raw file does not exist; exit 1.
10. **Re-verify the round-1 majors (tests that exist, to be re-run, plus one named negative control each).** Hold loop awaits echoes and runs a final probe (RT1; trace `ws-trace-silent.json`, `ws-trace-dropped.json`); az error in a trial keeps completed trials (RT2; `failPutAt` option of `fakeAz`); cleanup and `matchTrial` cover executions started at put time (RT3; `earlyStart` option); ws-idle fail path through `parseWsTrace` and `wsVerdicts` (RT4; `ws-trace-idle-dropped.json`). The implementer re-runs them and records each in the changes log; no new code is expected.

**Implementation impact (preview, not a plan):**

- `scripts/spikes/s2/lib.mjs`: `MAX_HOLD_SECONDS`, `redact`/`FORBIDDEN` (email), `pullsVerdicts` (`jobs` filter), `jobNamesFromJobsResults`.
- `scripts/spikes/s2/measure.mjs`: `az` keep option and `resolveTarget`, async replica sampling, interrupt guards, `writeResults` refusal path, `realDeps` (`runnerAsync`, `clock.timeout`), `pulls()` params.
- `scripts/spikes/s2/s2.test.mjs` and `samples/`: the new cases above (a tick pull sample, a fake `accountUser`).
- `infra/verify.mjs`: `spikeS2Problems` block check and one self-test row.
- `docs/spikes/S-2.md`: step 13, the hold cap, the refused-write file; `docs/DECISIONS.md`: "Rework round 2" in the W8 section for this slice (`docs/DECISIONS.md:643`); the changes log and tracking files.

## Evidence

### Codebase

- `scripts/spikes/s2/measure.mjs:173-182` — the `az` wrapper records every parsed answer in `raw`; only `--pop-receipt` values and `redact`ed args are masked, not values.
- `scripts/spikes/s2/measure.mjs:203-205` — `account show` read for `name` only; the full answer sits in `raw`.
- `scripts/spikes/s2/measure.mjs:244-257` — `writeResults`: both texts through `assertClean(redact(...))` before either `deps.write`; the exit code follows the verdicts.
- `scripts/spikes/s2/lib.mjs:519-548` — `GUID`, `STORAGE`, `API_HOST`, `POP_RECEIPT`, and `FORBIDDEN` (token, key, SAS, `sig=`, connection string, `password`); no email.
- `scripts/spikes/s2/lib.mjs:450-460, 468-504` — denominator from the jobs results files; numerator from all rows with a `job`.
- `scripts/spikes/s2/lib.mjs:273` — `job = r.JobName_s || null` in `parsePullRows`.
- `scripts/spikes/s2/lib.mjs:506-513` — `recomputeVerdicts` rebuilds `pulls` verdicts from `results.params`, so a `jobs` param written by `pulls()` is read back by `verdict`.
- `scripts/spikes/s2/measure.mjs:544-559` — the KQL covers the api and the tick, moment and media jobs.
- `scripts/spikes/s2/measure.mjs:438-542` — the ws command: the zero wait (`469-475`), cold (`476-481`), idle (`485-501`, checks `interrupted`), hold (`506-538`, awaits each echo, final probe).
- `scripts/spikes/s2/measure.mjs:600-608, 610-631` — `azRunner` is `spawnSync`; `realDeps().clock` has `now`, `wallIso`, `sleep` and no `timeout`.
- `scripts/spikes/s2/measure.mjs:388-406` — `wait` uses `(clock.timeout ?? clock.sleep)`.
- `infra/main.bicep:573-581` — the one conditional env entry, `spikeS2 == 'on' ? [ { name: 'COTRAINING_SPIKE_S2' ... } ] : []`, last argument of a `concat(...)`.
- `infra/verify.mjs:218-230, 370, 438-443` — `spikeS2Problems`, the self-test template in main.bicep's shape, the six rows.
- `services/api/cotraining/settings.py:164` — `spike_s2_connection_max_seconds: int = 10800`; `services/api/cotraining/http/spike_s2.py:61` applies it via `asyncio.timeout`.
- `scripts/spikes/s2/s2.test.mjs:100-118, 340-400` — the `matchTrial` test and the `fakeClock`/`fakeAz` helpers the new tests extend.
- `docs/spikes/S-2.md:58` — step 13 commits `docs/spikes/results/S-2-*.json` (matches the raw file); `docs/spikes/S-2.md:60` — the failure paragraph to extend.

### External

- None. No network call is allowed (D6); nothing external was claimed.

### Conventions Observed

- Pure logic in `lib.mjs`, effects in `measure.mjs`, tests on fakes with no network — `scripts/spikes/s2/lib.mjs:1-9`, `measure.mjs:1-6`.
- Self-test rows in `infra/verify.mjs` use `env()`/`Q` to avoid secret-scan shapes — `infra/verify.mjs:362-370`.
- Review rows and negative controls are recorded in the changes log per round — `.rpi-tracking/changes/2026-12-27/wp4-spike-s2-hosted-changes.md`.
- Every harness test uses injected deps, never `process` or the real clock — `s2.test.mjs:335-400`.

## Alternatives Evaluated

### Alternative A: drop the `account show` answer from `raw` entirely

- Summary: do not record any `account show` value.
- Pros: nothing to leak; simplest.
- Cons: the raw file loses the evidence that the subscription check ran on the right subscription.
- Rejected because: the narrowing option keeps the subscription name (non-personal, fixed constant) as evidence, and redact still protects against any other field. Both remain cheap; the narrowing is the selected fix.

### Alternative B: match pulls to execution names instead of job names

- Summary: count a pull only when its `execution` equals a name in the jobs results files.
- Pros: exact; also excludes any other moment/media execution outside the measured trials.
- Cons: the cached-image case (pull row with no `ExecutionName_s`, `lib.mjs:271` falls back to the replica or job name) would be dropped, and a GUID-redacted name could mismatch (RT53, `lib.mjs:519`).
- Rejected because: filtering by job name is what the task asks ("filter pulls to the measured jobs") and does not depend on name shapes; the residual risk (other executions of the same job in the window) is noted under Open Decisions.

### Alternative C: make the sync az runner safe by raising the echo timeout

- Summary: leave `spawnSync`, lengthen `ECHO_TIMEOUT_SECONDS` above az's worst latency.
- Pros: no new dep shape.
- Cons: a blocked loop also answers no server ping (uvicorn ping timeout, per the review) regardless of the harness timeout; a longer timeout hides the symptom.
- Rejected because: the review names the mechanism (event loop blocked), and only an async spawn removes it.

### Alternative D: `spikeS2Problems` by running `az bicep build` and inspecting the ARM

- Summary: check the compiled template.
- Pros: authoritative.
- Cons: ARM resolves the condition at deploy time, so the output carries the entry in both cases (review, Documented Deviations: "az bicep build output contains COTRAINING_SPIKE_S2 does not hold as written").
- Rejected because: it cannot tell guarded from unguarded; the textual block rule with self-test rows is the guard.

## Open Decisions for the User

- Hold cap value — recommend `MAX_HOLD_SECONDS = 10200` (route cap less 600 s). Alternative: 9000, or keep 10800 and say in the runbook why. Default taken: 10200.
- Pull filter scope — recommend job names from the jobs results files (the moment and media jobs). Other executions of those same jobs in the window (a manual run) would still count; accept, or add execution-name matching later.
- The `websockets` dependency (RT40, RT46) stays deferred and is David's, with the disclosed single PyPI read (RT30). Not in this round.

## Potential Next Research

- Execution-name matching of pulls to measured trials — Reason: the residual risk above. Reference: `lib.mjs:271`, review RT53.
- A passphrase on the spike route — Reason: open question 4 of the runbook (RT21). Reference: `docs/spikes/S-2.md`.
- Cleaning the leftover `s2-test-*` temp directories (RT45) — Reason: machine state, not a slice change.
