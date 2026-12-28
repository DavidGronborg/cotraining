<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-spike-s2-hosted | agent: implement:wp4-spike-s2-hosted -->
# Changes: Spike S-2 (E4-0) measurement harness and runbook

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp4-spike-s2-hosted-plan.md`
**Implementation date:** 2026-12-27
**Cadence:** run-to-handoff (unattended, STAGE-INPUT autonomy `pause` has no human present in this stage; no pause-per-phase was asked)

Worktree `C:/dev/af-wt/wp4-spike-s2-hosted` (external repo cotraining, branch `run/wp4-spike-s2-hosted`, base d5c9e20). Rules from the worktree's `CLAUDE.md` and `AGENTS.md` files; verification is `node scripts/check.mjs`. No Agent tool in this stage: every phase ran in this context. Nothing was committed; the slice is staged.

## Summary

Spike S-2 is built as a harness and a runbook, and nothing was measured. The pieces: a flag-gated synthetic WebSocket echo `/spike/s2/ws` in the API (refused with 1008 unless `COTRAINING_SPIKE_S2` is exactly `on`; prefixed synthetic text only; caps on frame size, connections and duration; not in the OpenAPI schema), three settings keys (85 to 88), the `spikeS2` Bicep parameter (default `off`, emitted only when `on`) with an `infra/verify.mjs` rule and self-test rows that refuse it on in the committed parameters, a zero-dependency Node harness under `scripts/spikes/s2/` (`preflight`, `jobs`, `ws`, `pulls`, `verdict`; pure verdict logic, thresholds quoted with their sources, cleanup on error, target refusal, redacted results) with 32 offline tests over recorded synthetic samples, `check.mjs` discovery of `scripts/spikes/*/*.test.mjs`, the runbook `docs/spikes/S-2.md`, and a W8 DECISIONS section. One plan step is blocked: `websockets==15.0.1` could not be locked offline, so the hosted API still cannot serve a WebSocket. The runbook lists it as precondition 5, and David decides (Blockers). `node scripts/check.mjs` passes all 18 steps with the slice staged, and all three negative controls fail as the plan says they should.

Rework round 2 fixed the 13 findings of `.rpi-tracking/reviews/2026-12-27/wp4-spike-s2-hosted-review.md` (F-M1 to F-M4, F-m1 to F-m9). The hold now waits for each heartbeat's echo and runs a final probe, so a silent drop reads fail. An `az` error in a trial stops the run but still writes the results file. An execution that starts before visible is recorded as an early start and stopped. The ws-idle fail path and a socket that never opens have tests. The spike route counts a connection before `accept()`. Pulls per execution now divides by the executions recorded in the jobs results files (`--jobs-in`). The log-analytics extension is a precondition and a preflight check. The KQL uses `column_ifexists`. The 403 wording is corrected. The fires row's note says it is implied by the lead row. The harness tests went from 32 to 40, and `check.mjs` passes all 18 steps again (see `## Rework 2`).

## Changes

### Added

- `services/api/cotraining/adapters/spike.py`: `SPIKE_S2_ENV`, `ON`, `spike_s2_enabled()` (true only for exactly `on`, read per call).
- `services/api/cotraining/http/spike_s2.py`: the router with `WebSocket /spike/s2/ws`, synthetic prefix, close codes from `starlette.status` (1008 refused or unprefixed, 1009 oversize, 1003 binary, 1013 over the connection cap, 1000 at the duration cap), per-process counter, `SETTINGS_PROVIDER` hook for tests.
- `services/api/tests/http/test_spike_s2.py`: flag unset and eight wrong values refused, echo, the three refusals, the cap at and one byte over, the connection cap and its release, the duration cap, the schema absence, the adapter function.
- `scripts/spikes/s2/lib.mjs`: `THRESHOLDS` (stated and proposed, with source and quote), parsers (queue put, execution list, pull rows, ws trace), `matchTrial` and `matchTrials`, `percentile`, `verdictFor`, `jobsVerdicts`, `wsVerdicts`, `pullsVerdicts`, `recomputeVerdicts`, `redact`, `assertClean`, `buildResults`, `formatVerdict`, the hard caps.
- `scripts/spikes/s2/measure.mjs`: the CLI, `run(argv, deps)` with every effect injected, `checkAzArgs`, `resolveTarget`, `pullQuery`, the real `az` runner (argument check, `cmd.exe` on win32 with verbatim arguments), cleanup in `finally`, SIGINT hook.
- `scripts/spikes/s2/s2.test.mjs`: 32 offline tests (no `az`, no socket, no network).
- `scripts/spikes/s2/samples/*.json` (12 files): queue put, trials and az-shaped execution lists for moment (on time and late with one unmatched) and media, pull rows, three ws traces, two results files. Synthetic names and the placeholder GUID only.
- `docs/spikes/S-2.md`: the runbook (thresholds table, open questions, preconditions, 13 commands in order, failure path, cost note, VERIFY list, results location, safety, an empty `## Results`).

### Modified

- `services/api/cotraining/http/__init__.py`: imports and mounts `spike_s2.router`; docstring sentence.
- `services/api/cotraining/settings.py`: block `Spike S-2 (W8, wp4-spike-s2-hosted)`: `spike_s2_frame_max_bytes = 256`, `spike_s2_connections_max = 4`, `spike_s2_connection_max_seconds = 10800`.
- `services/api/tests/test_settings.py`: the three keys in `EXPECTED`; count 85 to 88 and its comment.
- `services/api/AGENTS.md`: Overview sentence, the D6 bullet's named spike exception, the `COTRAINING_SPIKE_S2` row in the variable table.
- `infra/main.bicep`: `param spikeS2 string = 'off'` (`@allowed` off, on; description), the conditional `COTRAINING_SPIKE_S2` entry at the end of `apiEnv`, the apiEnv comment line.
- `infra/main.dev.bicepparam`: `param spikeS2 = 'off'` with its comment.
- `infra/verify.mjs`: `spikeS2Problems` (exported), its run step (`verify: SPIKE-S2 ...`, `spike S-2 flag ok|FAIL`), six self-test rows, header comment lines.
- `infra/AGENTS.md`: the spike flag bullet; the `verify.mjs` command comment names the spike check.
- `scripts/check.mjs`: `SCRIPT_TESTS` also collects `scripts/spikes/<dir>/*.test.mjs` (`existsSync` import); header comment.
- `docs/DECISIONS.md`: new section `## W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)` (12 items) before `## David's decisions`.

### Removed

- None.

## Validation

### Phase 1: Install and baseline

- `uv sync --project services/api`: pass (44 packages, nothing to install).
- `npm ci` (run as `npm --prefix C:/dev/af-wt/wp4-spike-s2-hosted ci`): pass (audit notices only).
- Bicep CLI: `az bicep version` was refused by this stage's permissions (no az call), so the CLI was confirmed through `infra/verify.mjs`, which found `C:\Users\astma\.azure\bin\bicep.exe` (Bicep CLI 0.43.8).
- Baseline `node scripts/check.mjs` on the untouched tree: **fail, 1 step**: `mobile test` with 3 timeouts ("Exceeded timeout of 5000 ms") in `components/streak-motion.test.tsx`, `components/PactBand.test.tsx`, `features/rescue/RescueScreen.test.tsx`, under load from parallel runs. Every other step passed (pytest 1627 passed, 208 skipped; scripts test 45 passed). Recorded, not fixed. The same step passed in the final run (1162 tests).

### Phase 2: API spike route

- Step 2.1: `uv lock --project services/api --offline`: **fail**: "websockets==15.0.1 needs to be downloaded from a registry ... the network was disabled". The edit was reverted (`git checkout -- services/api/pyproject.toml services/api/uv.lock`) and the environment re-synced with `uv sync --frozen --offline` (it removed websockets). See Blockers.
- Step 2.2: uvicorn 0.58.0 defaults read from `services/api/.venv/Lib/site-packages/uvicorn/config.py`: `ws_max_size: int = 16 * 1024 * 1024` (line 206), `ws_ping_interval: float | None = 20.0` (line 208), `ws_ping_timeout: float | None = 20.0` (line 209), `ws_per_message_deflate: bool = True` (line 210); `ws = "auto"` (line 205). Without a library, `h11_impl.py:169` answers "No supported WebSocket library detected".
- `uv run --frozen python -m tools.scan`: pass (no LIT001 collision for 256, 4 or 10800; values unchanged).
- `uv run --frozen pytest tests/test_settings.py`: pass.
- `uv run --frozen --offline pytest tests/http/test_spike_s2.py tests/test_openapi.py tests/test_openapi_auth.py tests/test_layout.py`: pass (62).
- `ruff check`: first run failed on two E501 lines (a settings comment and the adapter docstring); fixed and re-run: pass. `ruff format`: one file reformatted (the test), then clean. `mypy`: first run failed on `dataclasses.replace(Settings(), **changes)` in the test helper (arg-type); the helper now takes a built `Settings`; re-run: pass (202 files).

### Phase 3: Infra flag

- `node infra/verify.mjs --self-test`: pass, all six new `spike S-2` rows `ok`.
- `node infra/verify.mjs`: first run failed (`BCP237` at `main.bicep(97,7)`: the description's `\'` apostrophe from a heredoc edit); the description was reworded without the apostrophe; re-run: pass, `verify: spike S-2 flag ok (0 problem(s))`, `verify: all checks ok`.

### Phase 4: Measurement harness

- `node --test scripts/spikes/s2/s2.test.mjs`: first run 29 pass and 3 fail (a test helper built `trials-moment.json.json`); fixed; an earlier failure showed a pop receipt in a raw `-raw.json` argument list, so `run`'s raw record now writes `<pop-receipt>` for the argument after `--pop-receipt`. Final: pass 32, fail 0.
- `node scripts/spikes/s2/measure.mjs --help`: prints usage, exit 0, no az call.
- `node scripts/spikes/s2/measure.mjs verdict --in scripts/spikes/s2/samples/results-pass.json`: exit 0 (`job-moment-lead pass observed=60`, `job-moment-fires pass observed=0`).
- `node scripts/secret-scan.mjs`: pass (886 files, 0 findings) with the samples staged.

### Phase 6: Decisions

- `grep -c "^## W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)$" docs/DECISIONS.md`: 1; the heading sits at line 643, after the wp5-rescue-mobile section (627) and before `## David's decisions` (660).

### Phase 7: Project-wide validation

- `node scripts/check.mjs --keep-going` with the slice staged: **pass, exit 0, `check: all 18 steps ok (--fast)`**: secret scan, scripts test (77 pass, including the 32 of `scripts/spikes/s2/s2.test.mjs`; 45 at baseline), infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (1654 passed, 208 skipped), scan, contracts (no stale contract), mobile lint, mobile typecheck, mobile test (1162 passed), web lint, web typecheck, web test, web build. No `ct_owner` `SQLSTATE XX000` failure occurred (the database tests skip without the compose Postgres in `--fast`).
- Negative controls, each applied, seen failing, then reverted with `git checkout -- <file>` (the index holds the slice) and confirmed by an empty `git diff --stat`:
  - (a) `services/api/cotraining/adapters/spike.py`, `spike_s2_enabled` returning `True`: `uv run --directory services/api --frozen --offline pytest tests/http/test_spike_s2.py` gave "17 failed, 7 passed", first `FAILED tests/http/test_spike_s2.py::test_flag_unset_refuses_the_handshake`.
  - (b) `infra/main.dev.bicepparam` with `param spikeS2 = 'on'`: `node infra/verify.mjs` printed `verify: SPIKE-S2 spikeS2 is on in the committed parameter file`, `verify: spike S-2 flag FAIL (1 problem(s))`, `verify: 1 check(s) failed`, exit 1.
  - (c) `scripts/spikes/s2/lib.mjs`, the `le` comparison in `verdictFor` flipped (`<=` to `>`): `node --test scripts/spikes/s2/s2.test.mjs` gave pass 20, fail 12, including `✖ negative control: the late sample (one at 91 s, one unmatched) reads fail, the unmatched counted` and `✖ verdictFor reads at most, at least and must-hold, and an over-threshold value fails`.
- After the reverts: `git diff --stat` empty, `s2.test.mjs` pass 32, `param spikeS2 = 'off'`, secret scan 0 findings.

### Rework 2 validation

- `node --test scripts/spikes/s2/s2.test.mjs`: pass 40, fail 0 (32 before the round).
- `uv run --frozen --offline pytest -q tests/http/test_spike_s2.py` (in services/api): pass, 25 tests, including the new concurrency test.
- `uv run --frozen --offline ruff check`, `ruff format --check`, `mypy`: pass (212 files formatted, 202 source files typed).
- Negative controls for this round, each applied, seen failing, then restored from a scratch copy. `git checkout --` would have restored round 1 from the index, so it was not used. Each restore was confirmed with `cmp`, and the test file passed 40 of 40 again:
  - F-M1: drop the missed-echo clause in `wsVerdicts`. 2 fail: `negative control: a hold whose echoes stop with no close reads fail, never pass` and `negative control: heartbeats that stop echoing with no close never pass ws-survives-2h`.
  - F-M2: `throw e` at the top of the trial `catch`. 2 fail: `cleanup runs when the runner fails mid-trial` and `negative control: an az error in trial 2 still writes a results file that holds trial 1`.
  - F-M3: the cleanup filter set back to visible less 2 s. 1 fails: `an execution that starts before the message is visible is reported and stopped, never matched`.
  - F-M4: `parseWsTrace` reads every idle probe as echoed. 2 fail, including `negative control: an idle probe that does not echo reads ws-idle fail, the other rows unaffected`.
  - F-m2: `accept()` moved back before `_open += 1`. `test_concurrent_handshakes_cannot_exceed_the_cap` fails (`TimeoutError`).
- `node scripts/check.mjs --keep-going` with the slice staged: **pass, `check: all 18 steps ok (--fast)`**. The secret scan read 890 files with 0 findings. The scripts test ran 85 tests and passed all 85. infra verify and its self-test passed. pytest, the mobile steps and the web steps were green. There was no `ct_owner` `SQLSTATE XX000` (the database tests skip in `--fast`). The task's three negative controls (the flag-off route, `spikeS2 = 'on'` in the parameter file, and an over-threshold sample) cover files and tests that this round did not change in that respect, so they were not run again. The over-threshold verdict test still passes on the regenerated `results-over.json`.

### Manual verification (pending human)

- The runbook's commands run in order and leave the environment as found (flag unset, no running executions, empty queues). How to verify: the session with `az` follows `docs/spikes/S-2.md` and confirms step 12. Status: **pending human verification**.
- The quoted thresholds match the platform record word for word. How to verify: compare `docs/spikes/S-2.md` and `lib.mjs` `THRESHOLDS` with `design/ARCH-EVALUATION.md:151`, `design/ARCHITECTURE.md:94`, `COST.md:41` (this stage read those lines and copied the quotes; the reviewer re-reads them). Status: **pending human verification**.
- The `az` command shapes and RBAC roles hold. How to verify: `az <command> --help` in the session that holds `az`, before the first run. Status: **pending human verification**.
- David answers the open decisions: the D6 reading, how 90 s and 15 s combine, the proposed thresholds, no auth on the route, and the `websockets` dependency. How to verify: his answer at the WP4 gate. Status: **pending human verification**.

## Rework 2

Work list: the review log `.rpi-tracking/reviews/2026-12-27/wp4-spike-s2-hosted-review.md` (round 2). Every confirmed finding, F-M1 to F-M4 and F-m1 to F-m9, is fixed. The NOTE rows were not on the work list, but two were cheap and are done: RT18 (runbook step 13 now deletes the `.kql` query file before the commit) and RT24 (an explicit assertion on the failing row of `results-over.json`). No path dirty at the start was restored, reverted or deleted.

| Finding | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `scripts/spikes/s2/measure.mjs`, `lib.mjs`, `s2.test.mjs`, `samples/ws-trace-silent.json` (new), `docs/spikes/S-2.md`, `docs/DECISIONS.md` | Each heartbeat now goes through `h.echo` (a 10 s wait for its own frame; an echo settles only the wait for the frame it carries), and the next beat comes 25 s after the last one started. A missed echo writes `echo-missed` and ends the hold. `hold-end` is written only after a final probe has echoed. `parseWsTrace` treats a missed echo as a drop (`missedEchoes`, `heldSeconds` up to the first drop), and `wsVerdicts` fails on a close or on a missed echo. Tests: the silent sample reads fail with no close, and a fake run whose hold socket goes silent after 3 frames reads fail with no `hold-end` |
| F-M2 (RT2) | `measure.mjs`, `s2.test.mjs`, `S-2.md`, `DECISIONS.md` | The trial's put and its matching now sit in one `try`, with a `catch` that records `trial.error` (redacted), stops the loop and still reaches `writeResults`. The `finally` cleans up whenever the put returned. An errored trial has no execution, so it counts as unmatched and failed, and the row counts it as `errored`. Tests: a put error in trial 2 writes a results file that holds trial 1 and the errored trial 2, with no third put. The existing list-error test now also checks the results file. The runbook's failure paragraph and DECISIONS item 8 say what actually happens |
| F-M3 (RT3) | `lib.mjs` (`earlyStarts`, `trialsRow`), `measure.mjs` (`noteEarlyStarts`, cleanup filter), `s2.test.mjs`, `S-2.md` (VERIFY, cost), `DECISIONS.md` item 13 | Cleanup now stops every running execution that started at or after `insertionTime` less the 2 s slack, or every running one when no time can be parsed. An execution that starts between the put and visible is recorded once in `trial.earlyStarts`, is never matched, and is counted in the row as `earlyStartTrials` with an `earlyStartNote`. The scaler's visible-only behaviour is on the VERIFY list. The cost note's job bound is recomputed: cleanup runs at the latest 390 s after the put, about 11,700 vCPU-s, or 23,400 vCPU-s with early starts, still inside the free grant. Tests: a pure `earlyStarts` test, and a fake run with early starts that are stopped and reported |
| F-M4 (RT4) | `samples/ws-trace-idle-dropped.json` (new), `s2.test.mjs` | A trace in which the 300 s idle probe finds a 1006 close and does not echo. The test asserts `ws-idle` fail with that period's detail, and `ws-survives-2h` and `ws-cold-first-echo` still pass |
| F-m1 (RT5) | `measure.mjs`, `lib.mjs`, `s2.test.mjs` | `open` records `open-failed` (reason timeout or closed, code, error). `echo` sends nothing unless the socket is open, and catches a throwing `send`. An idle period on a socket that never opened is written as not echoed (`openFailed`), and the next period reconnects. Test: a fake socket that stays CONNECTING and throws on `send`. The run writes results with 4 `open-failed`, cold reads fail, idle reads fail and hold reads not-measured |
| F-m2 (RT6) | `services/api/cotraining/http/spike_s2.py`, `services/api/tests/http/test_spike_s2.py` | `_open += 1` now runs before `await websocket.accept()`, inside the `try` whose `finally` releases it. New test: two handshakes overlap on a fake whose `accept()` waits, with the cap at 1. The second is refused with 1013 and never accepted. Negative control: with the old order, the test fails (`TimeoutError` in `asyncio.wait_for`), and it passes once restored |
| F-m3 (RT7) | `lib.mjs` (`executionsFromJobsResults`, `pullsVerdicts`, `parsePullRows` `job`), `measure.mjs` (`--jobs-in`), `s2.test.mjs`, `S-2.md` step 8 | The denominator is now the number of distinct executions (matched executions and early starts) in the jobs results files passed with `--jobs-in`, recorded in `params.executions` and `params.jobsIn` so that `verdict` can recompute it. Only rows that carry a `JobName_s` count as pulls. An api replica's pull counts in the pull time only. Without `--jobs-in` the row reads `not-measured` with a note. Tests: 3 job pulls over 50 executions give 0.06, an api pull is excluded, and a non-jobs file is refused |
| F-m4 (RT8) | `s2.test.mjs` | `mkdtempSync`, `tmp()` and `rmSync` are removed. The fakes write to a Map, so the tests use a path that is never created (`OUT`), and one test asserts that it does not exist |
| F-m5 (RT9) | `measure.mjs` (`resolveTarget`, `preflight`, `pulls`), `S-2.md` precondition 6, `s2.test.mjs` | `resolveTarget` reads `az extension list --query [].name`. `preflight` refuses without `log-analytics`, and so does `pulls`. The runbook's precondition 6 gives `az extension add --name log-analytics` and `az config set extension.use_dynamic_install=no`, so a missing extension fails instead of prompting. Tests for both refusals |
| F-m6 (RT10) | `measure.mjs` (`pullQuery`), `S-2.md` VERIFY, `s2.test.mjs` | The KQL `extend`s each projected column through `column_ifexists(...)`, so a missing column reads empty. The table and its column names are on the VERIFY list |
| F-m7 (RT11) | `S-2.md` (failure paragraph, Safety), `DECISIONS.md` item 2, `services/api/AGENTS.md`, `spike_s2.py` docstring, `measure.mjs` (`error` and `open-failed` trace events) | The wording now says that a real client sees an HTTP 403, and that only the `TestClient` reports 1008. The trace records the error event's text and the open failure. The runbook explains how to tell flag-off, a missing library and an ingress failure apart: `preflight` for the flag, and the api log for the library (wording VERIFY) |
| F-m8 (RT12) | as F-M3 | The VERIFY entry and the early-start case |
| F-m9 (RT13) | `lib.mjs` (`job-moment-fires` note), `S-2.md` table and open question 2, `s2.test.mjs` | The note says the row cannot fail while `job-moment-lead` passes. Open question 2 says which readings would change that |
| (samples) | `samples/results-over.json`, `samples/results-pass.json` | The stored `verdicts` were regenerated with `recomputeVerdicts`, which adds `errored: 0` and `earlyStartTrials: 0` to the lead row. The measurements are unchanged |

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | uv sync and npm ci pass; Bicep CLI found by verify.mjs (az call refused by permissions) |
| Step 1.2 | `[x]` | baseline red on mobile test only (3 load timeouts), recorded |
| Step 2.1 | `[?]` | offline lock failed; dependency left out, pyproject and uv.lock unchanged; runbook precondition 5 (see Blockers) |
| Step 2.2 | `[x]` | uvicorn defaults recorded above, in the runbook and in DECISIONS item 11 |
| Step 2.3 | `[x]` | `settings.py`, three keys; scan clean, values unchanged |
| Step 2.4 | `[x]` | `tests/test_settings.py`, count 88 |
| Step 2.5 | `[x]` | `cotraining/adapters/spike.py` |
| Step 2.6 | `[x]` | `cotraining/http/spike_s2.py` |
| Step 2.7 | `[x]` | `cotraining/http/__init__.py` |
| Step 2.8 | `[x]` | `tests/http/test_spike_s2.py` |
| Step 2.9 | `[x]` | `services/api/AGENTS.md`, three edits |
| Step 3.1 | `[x]` | `infra/main.bicep` |
| Step 3.2 | `[x]` | `infra/main.dev.bicepparam` |
| Step 3.3 | `[x]` | `infra/verify.mjs` (six self-test rows, one more than planned) |
| Step 3.4 | `[x]` | `infra/AGENTS.md` |
| Step 4.1 | `[x]` | `scripts/check.mjs` |
| Step 4.2 | `[x]` | `scripts/spikes/s2/lib.mjs` |
| Step 4.3 | `[x]` | `scripts/spikes/s2/measure.mjs` |
| Step 4.4 | `[x]` | `scripts/spikes/s2/samples/` (12 files) |
| Step 4.5 | `[x]` | `scripts/spikes/s2/s2.test.mjs` (32 tests) |
| Step 5.1 | `[x]` | `docs/spikes/S-2.md` |
| Step 6.1 | `[x]` | `docs/DECISIONS.md` |
| Step 7.1 | `[x]` | staged; check.mjs all 18 steps ok |
| Step 7.2 | `[x]` | three negative controls fail as planned, reverted |
| Step 7.3 | `[x]` | ruff E501, format, mypy and the Bicep apostrophe fixed inline |
| Step 7.4 | `[x]` | the offline lock failure documented (Blockers); nothing else beyond minor |

## Additional or Deviating Changes

- `matchTrial` takes an optional `notAfter` bound and `matchTrials` passes the next trial's `insertionTime`.
  - Reason: without it, offline matching of a trial with no execution took the next trial's execution and shifted every later match, so the unmatched trial in `executions-moment-late.json` would not have read as a failure.
  - Trace: Step 4.2.
- Extra samples `trials-moment.json` and `trials-media.json` (the queue side of each trial), beside the az-shaped execution lists.
  - Reason: a verdict needs both server times, `timeNextVisible` from the put and `startTime` from the execution.
  - Trace: Step 4.4.
- `verify.mjs` has six spike self-test rows, not five: one more for a duplicated env entry.
  - Reason: the rule refuses a second `COTRAINING_SPIKE_S2` entry, and every rule needs a row that proves it fires (`infra/AGENTS.md`).
  - Trace: Step 3.3.
- The spike env entry's duplicate check counts `name: 'COTRAINING_SPIKE_S2'` entries, not every mention of the name.
  - Reason: the template's comments may name the variable.
  - Trace: Step 3.3.
- The plan's falsifiable line "`az bicep build` output for the committed parameters contains `COTRAINING_SPIKE_S2`" does not hold as written. `bicep build-params` output holds the name once, inside the compiled conditional expression (`if(equals(parameters('spikeS2'), 'on'), ...)`), because the parameter is resolved at deploy time. The guard that holds is `verify.mjs`'s textual rule plus its self-test rows.
  - Reason: a fact about ARM compilation, recorded for Review.
  - Trace: plan, Falsifiable Verification.
- The bicep `@description` of `spikeS2` reads "on opens the synthetic WebSocket echo", without the planned "S-2 spike's".
  - Reason: the escaped apostrophe from the edit broke the Bicep parse (BCP237).
  - Trace: Step 3.1.
- `measure.mjs` takes `--commit <sha>` (validated as a git sha) and otherwise reads `git rev-parse HEAD`; `--threshold <id>=<n>` overrides a proposed threshold only.
  - Reason: the plan asks for proposed thresholds as parameters, and the results file records the commit.
  - Trace: Step 4.3.
- The `pulls` command writes its KQL to a dotfile in the output directory and passes it as `@file`.
  - Reason: KQL needs `|`, which `cmd.exe` would read, and every az argument is refused if it holds a shell metacharacter or whitespace.
  - Trace: Step 4.3.
- DECISIONS item 12 and the runbook cost note add one fact not in the plan: `docs/DEPLOY.md` step 4 makes the GHCR package public, so the private-package allowance may not apply. The runbook marks the package's visibility VERIFY.
  - Reason: found while copying the deploy commands from `docs/DEPLOY.md`.
  - Trace: Steps 5.1 and 6.1.
- `delivery/<slug>/STATUS.json` was not written.
  - Reason: this worktree is the cotraining repository, which has no `delivery/` folder, and the task forbids editing the platform repository.
  - Trace: stage procedure step 6.

- Rework 2 deviations, each small:
  - The hold heartbeat now waits up to 10 s for each echo (`ECHO_TIMEOUT_SECONDS`), and a single missed echo ends the hold as a drop. A slow echo of more than 10 s therefore reads as a drop.
    - Reason: F-M1 asks that a silent drop never pass. A threshold of more than one miss would be a new number to propose, and is not part of this fix.
    - Trace: F-M1.
  - `resolveTarget` makes one more read-only `az` call (`az extension list`) for every command.
    - Reason: F-m5. `preflight` reports it, and `pulls` refuses without it.
    - Trace: F-m5.

## Blockers

- **`websockets` is not in the API's dependencies (Step 2.1 `[?]`).** `uv lock --offline` cannot resolve `websockets==15.0.1`: the wheel is in the uv cache, but its registry index is not. The slice may make no network call. Without the library, uvicorn 0.58 refuses every WebSocket upgrade, so the hosted `/spike/s2/ws` cannot answer even with the flag on, and the `ws` rows cannot pass. The `jobs` and `pulls` rows are unaffected.
  - **Bound note.** Before the revert I ran a plain `uv sync --project services/api`, without `--offline` or `--frozen`, on the edited `pyproject.toml`. It re-resolved, wrote a `websockets` entry into `uv.lock` and installed websockets 15.0.1. It most likely fetched the index from PyPI: one unintended read-only network request to the public package index, with no cloud call and no client endpoint. Both files were restored from git and the environment re-synced `--frozen --offline`, so nothing from that resolve remains in the slice.
  - Options: (a) David, or a session allowed network, runs `uv add --project services/api "websockets==15.0.1"` as its own reviewed slice before the image is built (runbook precondition 5); (b) `wsproto` instead, by the same route; (c) S-2 measures only the jobs and the pulls, and the keep-alive question waits for WP8.
  - Recommended: (a), because ADR-02 already puts the WebSocket in the API and WP8's `/v1/live` needs the same library.

## Release Summary

Rework 2: 10 files modified and 2 samples added (`ws-trace-idle-dropped.json`, `ws-trace-silent.json`), all staged. The staged slice now has 31 files. Nothing was deployed or called. The `jobs` and `pulls` commands have one new flag (`--jobs-in`) and one new precondition (the az log-analytics extension). The runbook's step 8 and step 13 changed with them.


There are 29 staged files: 19 added (12 samples, 3 harness files, the runbook, `spike.py`, `spike_s2.py` and `test_spike_s2.py`) and 10 modified, plus this changes log, which is not staged. Nothing is deployed and nothing is enabled. With the slice landed, the hosted environment changes only on the next template deploy, and then not at all: `spikeS2` is `off`, so no variable is emitted, and the route answers every handshake with 1008. The contract is unchanged.

To measure, the session that holds `az` follows `docs/spikes/S-2.md`. It first lands the `websockets` dependency (precondition 5, Blockers), then turns the flag on with `az containerapp update` and off again, redeploys and commits `docs/spikes/results/`. The measurement window costs an estimated well under 1 USD, with no SKU, replica or retention change, and `apiMinReplicas` stays 0. David's open questions are in the runbook and in DECISIONS items 1, 3, 6 and 7.
