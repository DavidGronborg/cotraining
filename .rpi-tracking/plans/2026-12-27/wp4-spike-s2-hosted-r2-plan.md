<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-spike-s2-hosted-r2 | agent: plan:wp4-spike-s2-hosted-r2 -->
# Implementation Plan: Spike S-2 rework round 2 (fix the round-1 review's last pass)

**Research:** `.rpi-tracking/research/2026-12-27/wp4-spike-s2-hosted-r2-research.md`
**Date:** 2026-12-27
**Task kind:** change - rework round 2 of an existing slice (STAGE-INPUT `taskKind`)
Recurrence verdict: DOWN - personal data and miscounted verdicts reaching committed spike results go down because redact and assertClean reject email-shaped values, pullsVerdicts filters to the measured jobs, and a negative-control test pins each

## Overview

Fix the two Major (RT31, RT32) and seven Minor (RT33, RT34, RT35, RT36, RT43, RT44, RT51) findings of the round-1 review's "Re-review 2" in the S-2 harness, `infra/verify.mjs` and the runbook, re-verify the four earlier-pass majors (RT1-RT4) with their existing tests, and record the round in the slice's W8 decisions section.

## Objectives

### User Requirements

- (M1) "the raw results file records the `az account show` answer including user.name (the signed-in email); record only non-personal fields ..., make redact/assertClean catch an email-shaped value anywhere, with a test that plants a synthetic email (user-synthetic@example.test) and fails; runbook step 13 must not commit personal data." — Source: STAGE-INPUT `task`; review RT31
- (M2) "pullsVerdicts counts the tick job's pulls against a denominator of moment and media executions only; filter pulls to the measured jobs, with a test where tick pulls are present." — Source: STAGE-INPUT `task`; review RT32
- "spikeS2Problems in infra/verify.mjs must check that the condition guards the env entry, not just that its text exists" — Source: `task`; RT33
- "no synchronous spawnSync az during the WebSocket hold (async, or move it outside the hold)" — Source: `task`; RT34
- "MAX_HOLD_SECONDS below the route's duration cap, or the runbook says why" — Source: `task`; RT35
- "Ctrl-C during the zero-replica wait aborts before opening sockets" — Source: `task`; RT36
- "test the clock.sleep open-timeout fallback" — Source: `task`; RT43
- "the matchTrial notEqual assertion must fail on null" — Source: `task`; RT44
- "assertClean failure must still write a redacted partial results file so a long run is not lost" — Source: `task`; RT51
- "Earlier-pass majors that must hold (re-verify with tests)": hold loop awaits echoes and runs a final probe; an az error in a jobs trial keeps completed trials; cleanup and matchTrial cover executions started at put time; ws-idle fail path through parseWsTrace and wsVerdicts — Source: `task`; review RT1-RT4
- "Record the round in the slice's W8 decisions section as rework round 2." — Source: `task`
- Bounds (D6): no deploy, no az/gh/eas call, no cloud or network call, no git remote; synthetic only; no secrets; the spike flag defaults off and verify refuses it on — Source: `task`
- Verification: `node scripts/check.mjs` exits 0 with the slice staged; five named negative controls — Source: `task`

### Derived Objectives

- Keep every existing harness test (40 of 40 per the review) and every API spike test green — Derived from: research §Scope assumptions
- Keep the subscription check's evidence in the raw file as the subscription name only — Derived from: research §Fix list 1, Alternative A
- A pulls verdict recomputed by `verdict` from a results file equals the one `pulls()` wrote — Derived from: research §Evidence `lib.mjs:506-513`

## Root Cause and Fix

N/A - change task (rework of review findings on an unmerged slice); each finding's cause is cited in research §Premise and fixed by the step that names it.

## Context

### Files this plan touches

- `scripts/spikes/s2/lib.mjs` — modify: `MAX_HOLD_SECONDS`, `redact`/`FORBIDDEN` (email), `pullsVerdicts` (`jobs` filter), new `jobNamesFromJobsResults`
- `scripts/spikes/s2/measure.mjs` — modify: `az` wrapper `keep` option, `resolveTarget`, async replica sampling in the hold, interrupt guards, `writeResults` refusal path, `realDeps` (`runnerAsync`, `clock.timeout`), `pulls()` params
- `scripts/spikes/s2/s2.test.mjs` — modify: new tests and helper options (`fakeAz` `accountUser`, `rawPassword`; `fakeClock` `{ timeout: false }`; fake `runnerAsync`; interrupt during the wait), the RT44 assertion
- `scripts/spikes/s2/samples/pull-rows-tick.json` — add: `pull-rows.json`'s rows plus synthetic tick-job pull rows (`JobName_s: caj-cotraining-tick`)
- `infra/verify.mjs` — modify: `spikeS2Problems` guard rule and one self-test row
- `docs/spikes/S-2.md` — modify: step 13 (no personal data, the `@` check), the hold cap and why, the refused-write file
- `docs/DECISIONS.md` — modify: "Rework round 2" in `## W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)` (line 643)
- `.rpi-tracking/changes/2026-12-27/wp4-spike-s2-hosted-r2-changes.md` — add (by Implement): the round's log, negative controls, re-verification rows
- `infra/main.bicep`, `infra/main.dev.bicepparam` — read-only reference (the conditional env entry at `main.bicep:573-581`; the flag off)
- `services/api/cotraining/settings.py:164`, `services/api/cotraining/http/spike_s2.py:61`, `services/api/tests/http/test_spike_s2.py` — read-only reference (route cap 10800; the flag-off negative control test)
- `scripts/check.mjs` — read-only (the verification entry point)
- `.rpi-tracking/reviews/2026-12-27/wp4-spike-s2-hosted-review.md` — read-only (the findings list)

### Standards to follow

- `CLAUDE.md`, `AGENTS.md` (repo root) — install with `uv sync --project services/api` and `npm ci`, verify with `node scripts/check.mjs`; offline only (D6). If installation needs the network, use `uv run --frozen --offline` as round 1's review did, and record it
- `infra/AGENTS.md` — verify.mjs self-test rows use the `env()`/`Q` helpers so `scripts/secret-scan.mjs` finds no secret shape (`infra/verify.mjs:362-370`)
- `services/api/AGENTS.md` — not edited this round; read for the spike route's contract
- Harness convention: pure logic in `lib.mjs`, effects in `measure.mjs`, tests on injected fakes only, never `process` or the real clock (`s2.test.mjs:335-400`)
- Git stores LF, Windows tree CRLF: any test that parses source text folds `\r\n` first (as `spikeS2Problems` already does)

### External dependencies

- Node 20+ built-ins only (`node:child_process` `spawn`, `node:test`); no new package. The `websockets` dependency (RT40, RT46) stays deferred
- No network service is called (D6)

## Adjacent Code

- `scripts/spikes/s2/lib.mjs:466` (pull-time row) — reads the same pull rows; keeps covering every pull, as documented; does not change
- `scripts/spikes/s2/lib.mjs:450-460` `executionsFromJobsResults` — the denominator; unchanged, the new `jobNamesFromJobsResults` sits beside it
- `scripts/spikes/s2/lib.mjs:506-513` `recomputeVerdicts` — passes `params` as `inputs`, so the `jobs` param written by `pulls()` reaches `pullsVerdicts` on recompute; unchanged
- `scripts/spikes/s2/measure.mjs:388-406` `wait` — uses `(clock.timeout ?? clock.sleep)`; unchanged, now exercised on both shapes
- `scripts/spikes/s2/measure.mjs:486` idle loop — already checks `interrupted`; the new guards mirror it
- `infra/main.bicep:573-581` — the guarded entry the new rule reads; unchanged
- `services/api/cotraining/settings.py:164` — the route cap 10800 the new hold cap sits below; unchanged

## Simplest Version Considered

The smallest version: add an email regex to `redact`, filter `pullsVerdicts` to two hard-coded job names, and change the `includes` check to a regex. That meets M1 and M2 alone but leaves the five minors and RT51 open, which the task requires. This plan adds, per finding, the one local fix research selected plus its negative-control test, and narrows the `account show` record (so the raw file never holds the user object in the first place, rather than relying on redaction alone). It adds no new module, dependency or file beyond one sample.

## Implementation Checklist

### [ ] Phase 0: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 0.1: Install offline per `CLAUDE.md` (`uv sync --project services/api --offline`, `npm ci --offline`); on failure fall back to `uv run --frozen --offline` for the API steps and record it in the changes log
  - Why: task "Install what CLAUDE.md says before running checks"; research §Scope assumptions (no `node_modules`, no `.venv`)
  - Success: `node scripts/check.mjs` can start; the baseline result is recorded
  - Validation: `node scripts/check.mjs` (record pass/fail as the baseline before edits)
- [ ] Step 0.2: Run the harness tests alone and record the baseline count
  - Why: research §Scope assumptions (40 of 40 green)
  - Success: `node --test scripts/spikes/s2/s2.test.mjs` reports 40 pass, 0 fail
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`

### [ ] Phase 1: M1, personal data out of the results files (RT31)

<!-- parallelizable: false -->

- [ ] Step 1.1: In `scripts/spikes/s2/lib.mjs` `redact` (`lib.mjs:519-531`), add `EMAIL = /[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+/g` replaced with `<email>`, applied after the existing passes; add the same pattern to `FORBIDDEN` (`lib.mjs:533-540`) with the name `email`
  - Why: research §Fix list 1; task "make redact/assertClean catch an email-shaped value anywhere"
  - Success: `redact('x user-synthetic@example.test y')` contains no `@`; `assertClean('user-synthetic@example.test')` throws naming `email`; `grep -n "@" scripts/spikes/s2/samples/*.json` finds nothing, so no sample changes meaning
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 1.2: In `scripts/spikes/s2/measure.mjs`, give the `az` wrapper (`measure.mjs:173-182`) an optional second argument `{ keep }`, a function from the parsed value to what goes into `raw` (default: the value); in `resolveTarget` (`measure.mjs:203-205`) call `az(['account','show','-o','json'], { keep: (a) => ({ name: a?.name ?? null }) })`
  - Why: research §Fix list 1 (subscription name is the fixed non-personal `SUBSCRIPTION` constant; `id`, `tenantId`, `user` never recorded); Alternative A rejected
  - Success: the raw entry for `account show` holds `{ name }` only
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 1.3: In `scripts/spikes/s2/s2.test.mjs`, give `fakeAz` (`s2.test.mjs:355-400`) an `accountUser` option that adds `user: { name: <value>, type: 'user' }` and a synthetic `tenantId` to the `account show` answer; add test "the az account answer's email never reaches a results file": plant `user-synthetic@example.test`, run a jobs command on fakes, assert neither written file contains `user-synthetic` or `@`; add unit tests on `redact` and `assertClean` with the same synthetic email
  - Why: task "a test that plants a synthetic email (user-synthetic@example.test) and fails"
  - Success: the tests pass; negative control (Step 7.2) fails them
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 1.4: In `docs/spikes/S-2.md` step 13 (line 58), state that the results files record the subscription name only (no account id, tenant or email), and add before the commit: `grep -l "@" docs/spikes/results/S-2-*.json` must print nothing
  - Why: task "runbook step 13 must not commit personal data"; research §Fix list 1
  - Success: step 13 carries both sentences and the command
  - Validation: (manual verification) read step 13

### [ ] Phase 2: M2, tick pulls out of pulls per execution (RT32)

<!-- parallelizable: false -->

- [ ] Step 2.1: In `scripts/spikes/s2/lib.mjs`, add exported `jobNamesFromJobsResults(resultsList)` returning the sorted unique `params.job` of each file (beside `executionsFromJobsResults`, `lib.mjs:450-460`); in `pullsVerdicts` (`lib.mjs:468-504`, filter at `lib.mjs:474`) count only rows whose `e.job` is in `inputs.jobs`, defaulting to `['caj-cotraining-moment','caj-cotraining-media']` when `inputs.jobs` is absent (never every job)
  - Why: research §Fix list 2; task "filter pulls to the measured jobs"
  - Success: tick rows never enter the numerator
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 2.2: In `scripts/spikes/s2/measure.mjs` `pulls()` (`measure.mjs:560-575`), put `jobs: jobNamesFromJobsResults(list)` into `params` so `recomputeVerdicts` (`lib.mjs:506-513`) rebuilds the same verdict; the KQL (`measure.mjs:544-559`) keeps the tick for the pull-time row
  - Why: research §Fix list 2, §Evidence `lib.mjs:506-513`
  - Success: `verdict` on a written pulls results file returns the same pulls verdicts as `pulls()` logged
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 2.3: Add `scripts/spikes/s2/samples/pull-rows-tick.json`: the rows of `pull-rows.json` plus synthetic tick pull rows (`JobName_s: 'caj-cotraining-tick'`, synthetic execution names); add test "tick pulls do not change pulls per execution": the pulls verdict values on `pull-rows-tick.json` equal those on `pull-rows.json` for the same jobs results; and a `verdict`-recompute check on a results file without `params.jobs` uses the moment/media default
  - Why: task "with a test where tick pulls are present"
  - Success: test passes; negative control (Step 7.2) fails it
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`

### [ ] Phase 3: verify.mjs guard rule (RT33)

<!-- parallelizable: false -->

- [ ] Step 3.1: In `infra/verify.mjs` `spikeS2Problems` (`verify.mjs:218-230`), replace `tpl.includes("spikeS2 == 'on'")` (line 226) with a guard rule: locate the line with `name: 'COTRAINING_SPIKE_S2'`; find the last `spikeS2 == 'on'` occurrence before it; require that occurrence is followed by `? [` and that the text between `? [` and the entry contains no `]` line and no `: [` (the entry sits inside the true-branch array), and that the first array close after the entry is followed by `: []`. A missing entry, or an entry outside such a block, gives the existing problem text
  - Why: research §Fix list 3; task "check that the condition guards the env entry"; Alternative D rejected
  - Success: the committed `main.bicep` gives no problem; an entry moved into an unconditional array while `spikeS2 == 'on'` text remains elsewhere gives one problem
  - Validation: `node infra/verify.mjs --self-test` and `node infra/verify.mjs`
- [ ] Step 3.2: Add a self-test row to the spike rows (`verify.mjs:438-443`): "entry outside the conditional while the condition text remains" (condition text in a comment or an unrelated `spikeS2 == 'on' ? 1 : 0` expression, entry in an unconditional `env` array), expecting exactly 1 problem; build it with the existing `env()`/`Q` helpers
  - Why: review RT33 "add a self-test row for an entry outside it"; `infra/AGENTS.md` secret-scan convention
  - Success: self-test passes with 7 spike rows; `node scripts/secret-scan.mjs` stays clean
  - Validation: `node infra/verify.mjs --self-test`; `node scripts/secret-scan.mjs`

### [ ] Phase 4: the ws command (RT34, RT35, RT36, RT43)

<!-- parallelizable: false -->

- [ ] Step 4.1: In `scripts/spikes/s2/measure.mjs` `realDeps` (`measure.mjs:600-631`), add `runnerAsync(args)`: the same `cmd.exe /d /s /c` form and `checkAzArgs` as `azRunner`, built on `spawn`, collecting stdout/stderr chunks, resolving `{ status, stdout, stderr, error }`; add an `azAsync` wrapper beside `az` (same `keep`, `raw` and redaction) that uses `deps.runnerAsync` when present and otherwise `deps.runner`
  - Why: research §Fix list 4; task "no synchronous spawnSync az during the WebSocket hold"; Alternative C rejected
  - Success: `azAsync` returns the same value shape as `az`
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 4.2: In the hold loop (`measure.mjs:506-538`), sample replicas through `azAsync`: start the sample as a promise, send the heartbeat and await its echo, then await the sample; the `replicas('hold')` helper (`measure.mjs:452-455`) gains an async twin used only in the hold
  - Why: research §Fix list 4
  - Success: a beat is sent while a sample is outstanding
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 4.3: Add test "the hold sends a beat while a replica sample is outstanding": a fake `runnerAsync` that resolves only after the fake clock passes the echo timeout; assert from the recorded event order that the beat send precedes the sample's resolution and that the trace shows no drop
  - Why: research §Fix list 4 (assert the order of events)
  - Success: test passes; it fails if the sample is awaited before the beat
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 4.4: In `scripts/spikes/s2/lib.mjs:13` set `MAX_HOLD_SECONDS = 10200` (route cap 10800 less 600 s); add test `MAX_HOLD_SECONDS + WS_HEARTBEAT_SECONDS + ECHO_TIMEOUT_SECONDS < 10800` (use the constants' real names in lib.mjs; 10800 as a literal with a comment naming `settings.py:164`); state the cap and the reason in `docs/spikes/S-2.md` beside the `--hold` flag
  - Why: research §Fix list 5; task "MAX_HOLD_SECONDS below the route's duration cap"
  - Success: `--hold 10800` is refused by the existing cap check; test passes
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 4.5: In the ws command (`measure.mjs:476-481`, `506-508`), guard the cold socket block and the hold block with `if (!interrupted)`; the results file is still written with the phases skipped
  - Why: research §Fix list 6; task "Ctrl-C during the zero-replica wait aborts before opening sockets"
  - Success: no socket opens after an interrupt in the wait
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 4.6: Add test "Ctrl-C during the zero-replica wait opens no socket": a fake `onInterrupt` fires while the replica count is still above 0; assert `deps.ws` was called 0 times and a results file was written
  - Why: research §Fix list 6
  - Success: test passes; negative control (Step 7.2) fails it
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 4.7: Give `fakeClock` (`s2.test.mjs:340-349`) a `{ timeout: false }` option that omits `timeout`; run the open-failed ws test a second time on that clock and assert `open-failed` with `reason: 'timeout'`; in `realDeps().clock` (`measure.mjs:613-617`) add `timeout` equal to `sleep`, so both shapes agree and the fallback at `measure.mjs:405` stays tolerated
  - Why: research §Fix list 7; task "test the clock.sleep open-timeout fallback"
  - Success: both runs of the test pass
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`

### [ ] Phase 5: matchTrial assertion and the refused write (RT44, RT51)

<!-- parallelizable: false -->

- [ ] Step 5.1: In `scripts/spikes/s2/s2.test.mjs:111`, replace `assert.notEqual(matchTrial(trials[0], execs, used)?.name, first.name)` with `assert.equal(matchTrial(trials[0], execs, used)?.name, 'caj-cotraining-moment-s2t02')` (the planner ran it: the unbounded second call returns s2t02) and add `assert.equal(matchTrial(trials[0], execs, used, trials[1].timeNextVisible), null)` if that call returns null on the sample (the implementer runs it and asserts the value it returns, never a `notEqual`)
  - Why: research §Fix list 8; task "the matchTrial notEqual assertion must fail on null"
  - Success: the assertion fails if `matchTrial` returns null on the first call
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 5.2: In `scripts/spikes/s2/measure.mjs` `writeResults` (`measure.mjs:244-257`): build the results text; when `assertClean` throws on it, write `S-2-<label>-<stamp>-refused.json` instead, holding `{ refused: <pattern name>, ...results }` through `redact`, with every string field that matched the pattern replaced by `<refused>`, and confirm it passes `assertClean` before writing; write the results (or refused) file before the raw file; when `assertClean` throws on the raw text, skip the raw file and log the pattern name. Any refusal returns exit 1
  - Why: research §Fix list 9; task "assertClean failure must still write a redacted partial results file"
  - Success: a run whose raw az answer contains `password` leaves a results file with its trials and no raw file, exit 1
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 5.3: Add test "a refused raw write keeps the measurements": `fakeAz` option `rawPassword` puts a synthetic value containing `password` in an az answer; assert the results file exists and carries the trials, the raw file is absent, exit 1; add a second case where a results-text refusal writes the `-refused.json` file that itself passes `assertClean`
  - Why: research §Fix list 9
  - Success: tests pass
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 5.4: In `docs/spikes/S-2.md` (failure paragraph, line 60), describe the refused-write behaviour (raw file skipped, `-refused.json`, exit 1)
  - Why: research §Fix list 9, §Evidence `S-2.md:60`
  - Success: the paragraph names both files
  - Validation: (manual verification) read the paragraph

### [ ] Phase 6: Record the round

<!-- parallelizable: false -->

- [ ] Step 6.1: In `docs/DECISIONS.md` section `## W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)` (line 643), add "Rework round 2": RT31 (account show narrowed to the subscription name, email redaction and refusal), RT32 (pulls filtered to the measured jobs), RT33-RT36, RT43, RT44, RT51 in one line each, the hold cap 10200 and its reason, and the deferred `websockets` dependency (RT40, RT46) unchanged
  - Why: task "Record the round in the slice's W8 decisions section as rework round 2"
  - Success: the subsection exists inside the slice's section, before `## David's decisions`
  - Validation: `grep -n "Rework round 2" docs/DECISIONS.md`

### [ ] Phase 7: Validation

<!-- parallelizable: false -->

- [ ] Step 7.1: Re-verify the earlier-pass majors with their existing tests and record each test name and result in the changes log: RT1 (hold awaits echoes, final probe: `ws-trace-silent.json`, `ws-trace-dropped.json`), RT2 (`fakeAz` `failPutAt`: completed trials kept, results written), RT3 (`earlyStart`: cleanup and `matchTrial` cover put-time starts), RT4 (`ws-trace-idle-dropped.json` through `parseWsTrace` and `wsVerdicts`)
  - Why: task "Earlier-pass majors that must hold (re-verify with tests)"; research §Fix list 10
  - Success: each named test passes after this round's edits
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 7.2: Run the five negative controls, each by a temporary edit restored afterwards (never commit, never stash), and record the failing output in the changes log: (a) the spike endpoint with the flag off answers (break the flag check in `services/api/cotraining/http/spike_s2.py`; `test_spike_s2.py` fails); (b) `spikeS2 = 'on'` in `infra/main.dev.bicepparam` (`node infra/verify.mjs` fails); (c) a recorded sample over a threshold reads pass (flip the comparison in the verdict; the `results-over.json` verdict test fails); (d) remove the `keep` narrowing and the email pass: the planted-email test fails; (e) remove the `jobs` filter: the tick-pulls test fails. Also: remove the interrupt guard (Step 4.6 test fails) and move the sample await before the beat (Step 4.3 test fails). Since files are staged, restore each with `git -C <worktree> checkout -- <file>` (restores the staged version), and confirm `git -C <worktree> diff` is empty after each
  - Why: task "negative controls"; memory note "verify the verification step" (a control's patch can silently no-op)
  - Success: each control shows a failing test or verify output; the tree is restored
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`; `node infra/verify.mjs`; `uv run --directory services/api pytest tests/http/test_spike_s2.py`
- [ ] Step 7.3: Run project-wide validation with the slice staged
  - Commands: `node scripts/check.mjs` (includes the secret scan, scripts tests, `node infra/verify.mjs --self-test`, `node infra/verify.mjs`, ruff, mypy, pytest, scan, contracts, mobile and web steps). A `tests/db` failure `setting the password of role ct_owner failed (SQLSTATE XX000)` is a concurrent run: wait a few minutes, rerun, record it
- [ ] Step 7.4: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 7.5: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The harness suite passes with the new tests (40 + the new ones, 0 fail) — Command: `node --test scripts/spikes/s2/s2.test.mjs` — Traces to: all user requirements
- No email-shaped value reaches a results file; `redact`/`assertClean` catch one — Command: `node --test scripts/spikes/s2/s2.test.mjs` — Traces to: M1
- Tick pulls do not change pulls per execution — Command: `node --test scripts/spikes/s2/s2.test.mjs` — Traces to: M2
- `spikeS2Problems` refuses an entry outside the conditional; the committed template passes; the flag on in the parameters fails — Command: `node infra/verify.mjs --self-test`; `node infra/verify.mjs` — Traces to: RT33, D6 bounds
- The whole check exits 0 with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification
- Every negative control fails as named (recorded output) — Command: Step 7.2 commands — Traces to: task Verification

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Runbook step 13 names the subscription-name-only record and the `@` check — How to verify: read `docs/spikes/S-2.md` step 13 — Traces to: M1
- The hold cap and refused-write behaviour are stated in the runbook — How to verify: read `docs/spikes/S-2.md` — Traces to: RT35, RT51
- `docs/DECISIONS.md` W8 slice section carries "Rework round 2" — How to verify: read the section — Traces to: task

## Testing

Characterisation first: the 40 existing harness tests, `node infra/verify.mjs --self-test` and the API spike tests are the baseline (Step 0.2) and must stay green throughout; the round-1 majors are re-verified by their existing tests (Step 7.1). New tests, one per finding: the planted synthetic email (`user-synthetic@example.test`) in the fake `account show` answer plus `redact`/`assertClean` unit tests (RT31); tick pulls present in `pull-rows-tick.json` (RT32); a self-test row with the entry outside the conditional (RT33); the beat-while-sampling order test (RT34); the hold-cap inequality (RT35); interrupt during the wait opens no socket (RT36); the open-failed test on a clock without `timeout` (RT43); the exact-value `matchTrial` assertion (RT44); the refused-write tests (RT51). Negative controls in Step 7.2, each restored from the staged version and confirmed with an empty `git diff`. All tests run on fakes: no az, network or real clock.

Why it was not caught: N/A - change task; the review that raised these findings is the catch.

## Falsifiable Verification

- The `account show` user's email never reaches a results file. Fails when: the planted-email test reports a written file containing `user-synthetic@example.test`, or `grep -l "@"` over test output files prints a path
- `redact` removes, and `assertClean` refuses, an email anywhere. Fails when: `redact('x user-synthetic@example.test y')` contains `@`, or `assertClean` on that string does not throw
- Pulls per execution ignore the tick job. Fails when: the pulls verdict values on `pull-rows-tick.json` differ from those on `pull-rows.json`
- `spikeS2Problems` requires the condition to guard the entry. Fails when: the new self-test row reports 0 problems, or the committed `main.bicep` reports any
- The committed parameters never turn the spike on. Fails when: `node infra/verify.mjs` exits 0 with `spikeS2 = 'on'` in `infra/main.dev.bicepparam`
- No synchronous az runs while a beat is due. Fails when: the order test records the sample resolving before the beat is sent, or the trace shows a drop
- The hold cap clears the route cap. Fails when: the inequality test fails, or `--hold 10800` is accepted
- Ctrl-C in the wait opens no socket. Fails when: the interrupt test counts a `deps.ws` call above 0, or no results file is written
- The open-timeout fallback works without `clock.timeout`. Fails when: the open-failed test on the `{ timeout: false }` clock does not report `open-failed` with `reason: 'timeout'`
- The `matchTrial` assertion fails on null. Fails when: changing `matchTrial` to return null still passes the test
- A refused write keeps the measurements. Fails when: the refused-raw test finds no results file, a raw file, or exit 0
- The spike endpoint is closed with the flag off. Fails when: `test_spike_s2.py` passes with the flag check removed
- A sample over a threshold reads fail. Fails when: the verdict test on `results-over.json` passes with the comparison flipped
- The whole check is green. Fails when: `node scripts/check.mjs` exits non-zero for a reason other than the recorded XX000 concurrent-run case

## Bug Class and Guard

N/A - change task; each finding gets its own negative-control test, which is the guard for this slice.

## Risks

- The email regex damages a redacted value (api host, pop receipt, ghcr image name) — Mitigation: apply it after the existing passes; Step 1.1 greps samples for `@`; all existing redact tests stay green
- The new guard rule in `spikeS2Problems` is too strict for the committed `main.bicep` (the entry is the last argument of a `concat(...)`) — Mitigation: Step 3.1's success criterion is the committed template passing; the six existing self-test rows stay green
- `spawn` through `cmd.exe` behaves differently from `spawnSync` (quoting, exit code) — Mitigation: same argument form and `checkAzArgs`; `realDeps` is not called by tests and no az call runs in this slice (D6), so the runbook's first hosted run is the real check; say so in the changes log
- A negative-control edit is left in the tree — Mitigation: restore with `git checkout --` from the staged version and confirm an empty `git diff` after each (Step 7.2)
- A concurrent DB test run gives XX000 — Mitigation: wait and rerun, record it (task note)
- Offline install fails — Mitigation: `uv run --frozen --offline`, recorded; no network call is made

## Open Decisions (resolve before implementing)

- Hold cap value — Recommended: `MAX_HOLD_SECONDS = 10200` (route cap 10800 less 600 s), research default. Impact if deferred: none; any value below 10800 less beat and echo timeout satisfies the task, and the runbook states it
- Pull filter scope — Recommended: filter by the job names in the jobs results files (moment, media), as the task asks; other executions of those jobs in the window still count, noted in the runbook. Impact if deferred: execution-name matching stays a possible follow-up (research §Potential Next Research)
- What the raw file keeps from `account show` — Recommended: the subscription name only (the fixed `AgentFabrikken-Central` constant, non-personal). Impact if deferred: none; dropping it entirely (Alternative A) is a one-line change

## Out of Scope

- The `websockets` dependency (RT40, RT46) — Reason: deferred, David's decision, not in this round's task
- `apps/` and `packages/` — Reason: task forbids editing them
- Any az, gh, eas, cloud or network call, deploy, or git remote — Reason: D6 bounds
- Execution-name matching of pulls to measured trials — Reason: research Alternative B rejected; residual risk noted
- A passphrase on the spike route (RT21) — Reason: runbook open question, not in this round
- Cleaning leftover `s2-test-*` temp directories (RT45) — Reason: machine state, not a slice change
- Changes to the API spike route, settings or their tests — Reason: no finding of this round touches them; used only as the flag-off negative control
