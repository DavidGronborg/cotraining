<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-spike-s2-hosted-r3 | agent: plan:wp4-spike-s2-hosted-r3 -->
# Implementation Plan: Spike S-2 rework round 3 (fix the round-2 review)

**Research:** `.rpi-tracking/research/2026-12-28/wp4-spike-s2-hosted-r3-research.md`
**Date:** 2026-12-28
**Task kind:** change - STAGE-INPUT `taskKind`; this round hardens the existing S-2 harness (research §Start Gates)
Recurrence verdict: DOWN - the class "an offline harness test that never sees the volume or the edge of a real run" goes down through a 50-trial size test with a stated bound, an interrupted-trial test, Go-duration tests and a test that ties the runbook's VERIFY query to the code's query text

Worktree: `C:/dev/af-wt/wp4-spike-s2-hosted-r3` (external repository `cotraining`, branch `run/wp4-spike-s2-hosted-r3`, base 0619c42 with rounds 1 and 2 staged). Every path below is relative to it. The build, test and lint commands come from its `CLAUDE.md` (`uv sync --project services/api`, `npm ci`, `node scripts/check.mjs`).

Assumptions made unattended (nobody could be asked):

- A1. The task's majors (a), (b), (c) and its minors on `minReplicas`, the idle socket, SIGINT and `spikeS2EntryGuarded` are round-1 findings that round 2 fixed and the round-2 review verified (review "Re-review 2", lines 87-97). They are kept unchanged and their controls re-run; only the parts the review left open or the task adds beyond it are new work (research §Key finding, §Already fixed).
- A2. The raw bound is stated as a hard worst case per trial and as a number the 50-trial test asserts (Step 1.3, Open Decision D-03).
- A3. `contains` stays the pull filter (research §Open Decisions "Pull filter wording"); the task allows it.

## Overview

Fix the round-2 review's open findings (RT20 major; RT21, RT22, RT25 minors) in the S-2 harness, add the task's missing pieces (the exact pulls query in the runbook's VERIFY list, tied to the code by a test), keep every fix of rounds 1 and 2, and record the round as rework round 3.

## Objectives

### User Requirements

- "fix every finding of round 2's review, keeping every fix of rounds 1 and 2" — Source: task text.
- (a) "use a filter that matches those lines (e.g. `has_any` on the real terms or `contains`), add the exact query to the runbook's VERIFY list, and test it against recorded synthetic lines of both shapes" — Source: task text, major (a).
- (b) "with executions > 0 and no measured-job pull rows, pull-allowance must read not-measured, never pass, with a test" — Source: task text, major (b).
- (c) "the hold's final probe needs a test that fails when the final echo check is replaced by true, asserting the verdict and the exit code" — Source: task text, major (c); review F-m7 (RT25).
- (d) "RT20: the raw file must not keep every az answer whole (each 2 s execution-list poll): keep a bounded, redacted summary per trial (the fields the verdicts need), with a test that a 50-trial synthetic run writes a small file (state the bound)" — Source: task text, major (d); review F-M4.
- "ws and jobs runs refuse or mark not-measured when minReplicas != 0, not only preflight" — Source: task text, minors.
- "the idle loop opens a fresh socket after a missed echo, as the runbook says" — Source: task text, minors.
- "SIGINT handled with a log, checked during waits, and a second Ctrl-C still writes the results file" — Source: task text, minors.
- "spikeS2EntryGuarded must not depend on exact line layout (parse the condition and the env entry it guards, fail closed)" — Source: task text, minors.
- "DURATION parses Go-style durations such as 1m3.5s" — Source: task text, minors; review F-m5 (RT21).
- "a trial cut by Ctrl-C is recorded as interrupted and excluded from job-moment-lead, not counted as failed" — Source: task text, minors; review F-m6 (RT22).
- "Record the round in the slice's W8 decisions section as rework round 3" — Source: task text.
- "Before handing to review, run the round-2 and round-1 negative controls again and list them in the changes log" — Source: task text.
- Verification: "`node scripts/check.mjs` exits 0 with the slice staged (including node infra/verify.mjs); negative controls: all of rounds 1 and 2, plus: a 'Pulling image' line not matched by the query (fails); no pull rows reading pass (fails); the final probe replaced by true (fails); a 50-trial raw file over the bound (fails)" — Source: task text.
- Bounds: no deploy, no az, gh or eas call, no cloud or network call, no git remote; synthetic only; no secrets; no camera, media capture or push code; the spike flag defaults off everywhere and `infra/verify.mjs` refuses it on in the committed parameters; do not edit `apps/` or `packages/` — Source: task text (D6).

### Derived Objectives

- The jobs raw file's size is independent of the poll count and of the job's execution history — Derived from: review F-M4 "Why", research §Alternative B.
- The runbook's VERIFY query text cannot drift from `pullQuery` — Derived from: requirement (a) "add the exact query"; a doc copy with no test would drift.
- An interrupted trial is excluded from both moment rows (`job-moment-lead`, `job-moment-fires`) and from `job-media-start`, and counted on the row — Derived from: review F-m6, research §Implementation impact RT22.

## Root Cause and Fix

N/A - change: a hardening round of an existing harness, not a bug in shipped behaviour.

## Context

### Files this plan touches

- `scripts/spikes/s2/measure.mjs` — modify: `settle`/`az` gain `record: false`; `jobs` records a bounded per-trial execution-list summary in `raw`; an interrupted trial is marked.
- `scripts/spikes/s2/lib.mjs` — modify: `DURATION` and `parsePullRows` read Go durations (new exported `goDurationSeconds`); `jobsVerdicts`/`trialsRow` exclude interrupted trials and count them.
- `scripts/spikes/s2/s2.test.mjs` — modify: tighten the final-probe test; add the 50-trial size test (with a `history` option on `fakeAz`), the interrupted-trial test, the Go-duration tests, and the runbook-query test.
- `docs/spikes/S-2.md` — modify: VERIFY list gains the exact pulls query; "Where the results go" and "If a step fails" describe the bounded jobs raw record and an interrupted trial; the VERIFY pull-wording bullet names Go durations.
- `docs/DECISIONS.md` — modify: the slice's `## W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)` section gains item 16, "Rework round 3".
- `.rpi-tracking/changes/2026-12-28/wp4-spike-s2-hosted-r3-changes.md` — add: the changes log, with every negative control of rounds 1, 2 and 3.
- `infra/verify.mjs`, `infra/main.bicep`, `infra/main.dev.bicepparam` — read-only: confirm `spikeS2EntryGuarded` and the flag default (kept; control re-run only).
- `services/api/cotraining/http/spike_s2.py`, `services/api/cotraining/settings.py`, `services/api/tests/http/test_spike_s2.py`, `services/api/tests/test_settings.py` — read-only: kept from rounds 1 and 2; run by `check.mjs`.
- `.rpi-tracking/reviews/2026-12-27/wp4-spike-s2-hosted-r2-review.md`, `.rpi-tracking/reviews/2026-12-27/wp4-spike-s2-hosted-review.md`, `.rpi-tracking/changes/2026-12-27/wp4-spike-s2-hosted-changes.md`, `.rpi-tracking/changes/2026-12-27/wp4-spike-s2-hosted-r2-changes.md` — read-only: the work list and the controls to re-run.
- `CLAUDE.md`, `AGENTS.md`, `infra/AGENTS.md`, `services/api/AGENTS.md`, `docs/DEPLOY.md` — read-only: rules and commands.

### Standards to follow

- `CLAUDE.md` (worktree) — install (`uv sync --project services/api`, `npm ci`) before `node scripts/check.mjs`; the check is the one verification entry point.
- Negative-control convention (research §Conventions Observed): this round's edits are staged before controls run; each control is patched by exact string on LF-folded text in a scratch script outside the worktree, refused if it does not apply or changes nothing, run, and restored with `git -C <worktree> checkout -- <file>`; `git diff --name-only` is empty after all of them.
- Every written text passes `redact` then `assertClean` (`measure.mjs:297,305,320`); the new raw shape goes through the same `json(raw)` path.
- Offline test helpers `fakeClock`, `fakeAz`, `fakeDeps`, `fakeSocketFactory` (`s2.test.mjs`); synthetic names only (`caj-cotraining-moment-s2t<n>`, `synthetic-…`).

### External dependencies

- None new. Node's built-in `node:test`; no network. The kubelet's Go-duration format (`time.Duration.String()`: `1h2m3.5s`, `850ms`, `3s`, `1.5µs`) is taken from the review (line 37) and stays VERIFY on the first hosted run.

## Adjacent Code

- `measure.mjs:218` — `az account show` already uses `keep` to narrow its answer; unchanged, and `record: false` is a separate option so `keep` keeps its meaning.
- `measure.mjs:400-425` `cleanupTrial` — calls `listExecutions()`; it now records its list as the trial summary's `cleanup` entry instead of a whole answer. Its behaviour (which executions it stops) does not change.
- `measure.mjs:681` the `pulls` query answer — one call per run, already projected to seven columns by the KQL; unchanged (Out of Scope).
- `lib.mjs` `executionsFromJobsResults` — reads `trial.execution` and `trial.earlyStarts`; an interrupted trial has no execution, so it adds nothing; its early starts still count (they were real executions). Unchanged.
- `lib.mjs` `recomputeVerdicts` (the `verdict` command) — calls `jobsVerdicts` on the results file's trials, so the exclusion applies when a results file is re-read. Unchanged code.
- `s2.test.mjs:395-407` — the KQL `has`/`contains` emulation test over `samples/pull-rows.json`; kept, and is the task's "'Pulling image' line not matched" control.
- `s2.test.mjs:934-970` — the Ctrl-C tests for `ws`; kept. The new jobs interrupted-trial test covers the second press in `jobs`.

## Simplest Version Considered

The smallest change for RT20 is the review's one line: `keep: parseExecutions` on the execution-list call (research §Alternative A). It still grows as polls x history (about 20 MB for 50 trials with a long history), so it does not meet the task's "bounded, redacted summary per trial" with a stated bound. This plan adds a per-trial summary whose size depends on neither, with caps. For RT25 the smallest change is two assertions. For RT21 one regex would do, but a parser function is needed to sum `h`, `m`, `s`, `ms` parts and refuse partial matches. For RT22 the smallest change is a flag on the trial and a filter in `jobsVerdicts`. The runbook-query test is the only addition beyond the review, because the task asks for the exact query in the doc and a copy without a test drifts.

## Implementation Checklist

### [ ] Phase 0: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 0.1: Install per `CLAUDE.md`: `uv sync --project services/api` and `npm ci` in the worktree.
  - Why: task text "Install what CLAUDE.md says before running checks".
  - Success: both exit 0.
  - Validation: `uv sync --project services/api && npm ci`
- [ ] Step 0.2: Baseline: run `node --test scripts/spikes/s2/s2.test.mjs` and `node infra/verify.mjs` before any edit; record the counts (expected 56 of 56 pass) in the changes log.
  - Why: research §Already fixed (keep rounds 1 and 2); a red baseline means the staged tree is not what the review saw.
  - Success: 56 pass, 0 fail; verify prints "all checks ok". A red baseline stops the phase and is recorded.
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs && node infra/verify.mjs`

### [ ] Phase 1: RT20, a bounded jobs raw record

<!-- parallelizable: false -->

- [ ] Step 1.1: In `scripts/spikes/s2/measure.mjs` `settle` (`:178-188`), `az` (`:189`) and `azAsync` (`:192-196`), add an option `record` (default `true`); with `record: false` the answer is parsed and returned but not pushed to `raw`. `keep` is unchanged.
  - Why: review F-M4 (every answer pushed whole at `:185`); research §Selected Approach, Alternative B.
  - Success: an `az(args, { record: false })` call leaves `raw.length` unchanged; every other call records as before.
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs` (Step 1.4 tests it through a run)
- [ ] Step 1.2: In `jobs` (`measure.mjs:331-385`) and `cleanupTrial` (`:400-425`), replace the whole-answer recording of the execution list with one summary entry per trial, pushed to `raw` when the trial starts and filled by reference:
  `{ args: <the list args, redacted as settle shows them>, trial: n, polls: <count>, kept: [{ poll, older, executions: [{ name, startTime, status }], omitted }], droppedLists, cleanup: { older, executions, omitted } | null }`.
  - `listExecutions` calls `az(..., { record: false })`, parses with `parseExecutions` (`lib.mjs:201`), and takes an `observe(list, phase)` callback of the current trial's summary.
  - The window is the cleanup's own: executions whose `startTime` is at or after `trial.insertionTime` (or `timeNextVisible`) less `MATCH_SLACK_SECONDS`; the rest are counted in `older`, never listed.
  - A poll's view is kept only when its `name:status` set differs from the last kept view; at most `MAX_KEPT_LISTS = 6` views per trial (later changes counted in `droppedLists`), and at most `MAX_KEPT_EXECUTIONS = 5` executions per view (the rest counted in `omitted`). Name the two constants at the top of `measure.mjs` beside `POLL_MS` with a comment citing review RT20.
  - The cleanup's list is recorded once as `cleanup` (same window and caps).
  - Matching, early-start noting and cleanup stop decisions keep reading the full parsed list; only what enters `raw` changes.
  - Why: task (d) "a bounded, redacted summary per trial (the fields the verdicts need)"; `parseExecutions` already yields the three fields the verdicts read (research §Evidence `lib.mjs:201-212`).
  - Success: a jobs run's `-raw.json` holds no `properties` key of an execution list and one summary entry per trial; `put`, `delete` and `stop` answers are still recorded as before (runbook step 12 relies on them, research §Alternative C).
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 1.3: State the bound. Compute it in the changes log from the caps: a kept execution pretty-printed at the summary's indent is under 160 B; a trial holds at most 6 views x 5 executions plus the cleanup's 5, so under 6 KB of lists, plus its put, delete and up to 6 stop answers (under 2 KB): under 8 KB per trial, so under 400 KB for 50 trials, whatever the poll count or history. Write the same figure in `docs/spikes/S-2.md` (Step 4.2) and as the constant the test asserts. Measure the real size of the Step 1.4 run and record it beside the bound.
  - Why: task (d) "state the bound"; Open Decision D-03.
  - Success: the bound (400 KB for 50 trials, 8 KB a trial) appears in the changes log with its arithmetic, in the runbook, and in the test.
  - Validation: `(manual verification)` of the arithmetic; the test asserts the number.
- [ ] Step 1.4: In `scripts/spikes/s2/s2.test.mjs`, give `fakeAz` (`:456`) an option `history = 0`: that many earlier executions of the job (synthetic names `caj-cotraining-moment-old<i>`, status `Succeeded`, start times before the first put), each with a padded `properties` object (a synthetic `template` with container name and image `ghcr.io/synthetic-owner/cotraining-moment:sha-0000000`, `endTime`, `provisioningState`) so one execution is about 430 B as JSON, like `samples/executions-moment.json`. Add test `a 50-trial jobs run writes a raw file under the stated bound`: `jobs --job moment --trials 50` with `history: 100` and `earlyStart: true`; assert the run exits 0, the results file holds 50 trials, the raw text is under `RAW_BOUND_BYTES = 400 * 1024` (name it in the test with the per-trial arithmetic in a comment), `raw` holds 50 summary entries with `polls > 1` each, and the raw text does not match `/"properties"/`.
  - Why: task (d) "a test that a 50-trial synthetic run writes a small file"; review "Failure analysis" (a multi-trial size test).
  - Success: the test passes; with Step 1.2 reverted (negative control N3-4) the raw text is tens of MB and the test fails on the bound.
  - Validation: `node --test --test-name-pattern="50-trial" scripts/spikes/s2/s2.test.mjs`

### [ ] Phase 2: RT21 and RT22 in the harness

<!-- parallelizable: false -->

- [ ] Step 2.1: In `scripts/spikes/s2/lib.mjs`, replace `DURATION` (`:262`) and its use (`:283-285`) with an exported `goDurationSeconds(text)`: it finds `\bin\s+` followed by one Go duration made only of `<number><unit>` parts, units `h`, `m`, `s`, `ms`, `us`, `µs`, `ns` (try `ms` before `m`), ending at whitespace, end of text or punctuation; it returns the sum in seconds, or `null` when no duration follows or a part does not parse (`in 1m3.5x` reads null, never 60). `parsePullRows` sets `seconds` from it.
  - Why: review F-m5 (RT21); task "DURATION parses Go-style durations such as 1m3.5s".
  - Success: `in 7.25s` → 7.25, `in 6800ms` → 6.8 (existing sample unchanged), `in 1m3.5s` → 63.5, `in 1m2.5s` → 62.5, `in 2h` → 7200, `in 1h0m5s` → 3605, `in 850ms` → 0.85, `in 1.5µs` → 0.0000015; `in 1m3.5x` and no `in` → null.
  - Validation: `node --test --test-name-pattern="Go duration" scripts/spikes/s2/s2.test.mjs`
- [ ] Step 2.2: In `s2.test.mjs`, add test `goDurationSeconds reads Go durations` covering every case of Step 2.1, and test `a Go-duration pull of a minute or more is timed, not unparsed`: inline synthetic rows (`Successfully pulled image 'ghcr.io/synthetic-owner/cotraining-moment:sha-1a2b3c4' in 1m2.5s` for `JobName_s: 'caj-cotraining-moment'`, plus a `7.25s` row); assert `pull-time` max is 62.5, `samples` 2 and `unparsed` 0.
  - Why: review F-m5 "Parse the h, m, s and ms parts, with a test".
  - Success: both tests pass; with the old regex restored (control N3-5) the second fails.
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 2.3: In `measure.mjs` `jobs` (`:351-385`): after the match loop, when `stop.interrupted` is true, the trial has no execution and no error, set `trial.interrupted = true`; the per-trial log reads `interrupted` instead of `no execution`. A trial finished before the press (matched, or timed out with no match) is not marked. Cleanup still runs.
  - Why: review F-m6 (RT22); task "a trial cut by Ctrl-C is recorded as interrupted".
  - Success: the results file's cut trial carries `interrupted: true`; the log line says `interrupted`.
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs` (Step 2.5)
- [ ] Step 2.4: In `lib.mjs` `jobsVerdicts` (`:363`) and `trialsRow` (`:389`): drop trials with `interrupted === true` from `list` before latencies, lateness and `fireFails`; add `interruptedTrials: <count>` to the extra fields of every jobs row (`job-moment-lead`, `job-moment-fires`, `job-media-start`). A run of only interrupted trials reads `not-measured` (the existing `list.length === 0` branch). Update the doc comment of `jobsVerdicts`.
  - Why: review F-m6; task "excluded from job-moment-lead, not counted as failed"; derived objective (both moment rows and the media row).
  - Success: an interrupted trial counts in neither `trials`, `failedTrials` nor `unmatched`, and `interruptedTrials` counts it.
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`
- [ ] Step 2.5: In `s2.test.mjs`, add test `negative control: Ctrl-C in a jobs trial marks it interrupted, leaves it out of the rows, and a second press still writes the results`: a `jobs --job moment --trials 5` run whose `onInterrupt` callback is captured; the fake runner calls it twice during trial 3's polls (after its put, before its match). Assert: the run returns 0; the results file is written with 3 trials, trial 3 `interrupted: true` and no execution; `job-moment-lead` is `pass` with `trials` 2, `failedTrials` 0, `interruptedTrials` 1; `job-moment-fires` is `not-measured`; the log holds `Ctrl-C: stopping` and `Ctrl-C again: already stopping`; trial 3's message delete was called. Add a unit case: `jobsVerdicts` on two interrupted trials alone reads `not-measured`.
  - Why: review F-m6 "with a test"; task minors (SIGINT: second Ctrl-C still writes the results file).
  - Success: the test passes; with Step 2.4's filter removed (control N3-6) `job-moment-lead` reads `fail` and the run returns 1, so it fails.
  - Validation: `node --test --test-name-pattern="interrupted" scripts/spikes/s2/s2.test.mjs`

### [ ] Phase 3: RT25 and the runbook query

<!-- parallelizable: false -->

- [ ] Step 3.1: In `s2.test.mjs` test `negative control: a hold whose final probe gets no echo has no hold-end and never passes` (`:879-898`): keep `run`'s return value, replace the last assertion with `assert.equal(byId(results.verdicts, 'ws-survives-2h').result, 'fail')` and add `assert.equal(code, 1)`; rename it to `... reads fail and exits 1`.
  - Why: review F-m7 (RT25); task (c) "asserting the verdict and the exit code".
  - Success: the test passes; with the final echo check in `measure.mjs` (about `:593-596`) replaced by `true` (control N3-3) it fails.
  - Validation: `node --test --test-name-pattern="final probe" scripts/spikes/s2/s2.test.mjs`
- [ ] Step 3.2: In `docs/spikes/S-2.md` `## What is VERIFY` (`:76-86`), add a bullet "The exact pulls query" followed by a fenced `kql` block holding `pullQuery('<since>')`'s text verbatim for a stated synthetic time (`2026-12-28T09:00:00Z`), and a sentence: it filters `Log_s contains 'pull'` (a substring; `has` matches whole terms only, so `Pulling image` and `Successfully pulled image` would not match); on the first hosted run confirm it returns the window's `Pulling image` line.
  - Why: task (a) "add the exact query to the runbook's VERIFY list".
  - Success: the runbook's VERIFY list holds the query text.
  - Validation: `node --test --test-name-pattern="runbook" scripts/spikes/s2/s2.test.mjs` (Step 3.3)
- [ ] Step 3.3: In `s2.test.mjs`, add test `the runbook's VERIFY list holds the exact pulls query`: read `docs/spikes/S-2.md` (as the test at `:357` reads `settings.py`), fold `\r\n` to `\n`, take the text after `## What is VERIFY` up to the next `## `, and assert it contains `pullQuery('2026-12-28T09:00:00Z')` verbatim and `PULL_FILTER`.
  - Why: derived objective (the doc query cannot drift); task (a).
  - Success: passes; editing one line of either copy fails it.
  - Validation: `node --test scripts/spikes/s2/s2.test.mjs`

### [ ] Phase 4: Docs and the decision record

<!-- parallelizable: false -->

- [ ] Step 4.1: In `docs/spikes/S-2.md` `## Where the results go` (`:90`), say that a `jobs` raw file keeps one summary per trial of the execution lists it polled (the poll count, the views that changed, at most 6 of at most 5 executions each, in the trial's window, older executions counted only, and the cleanup's list), not each answer, with the bound (under 8 KB a trial, 400 KB for 50 trials). In `**If a step fails**` (`:60`), say that a trial cut by Ctrl-C is recorded `interrupted`, cleaned up, and left out of the rows (`interruptedTrials` counts it). In the VERIFY pull-wording bullet (`:82`), say the duration is read as a Go duration (`in 7.25s`, `in 1m2.5s`).
  - Why: CLAUDE.md non-negotiable 7 (docs ship with the code); task (d) "state the bound"; RT21, RT22.
  - Success: the three passages say so.
  - Validation: `(manual verification)` by reading `docs/spikes/S-2.md`.
- [ ] Step 4.2: In `docs/DECISIONS.md`, section `## W8 decisions (slice wp4-spike-s2-hosted, 2026-12-27)`, after item 15, add item 16 `**Rework round 3 (review wp4-spike-s2-hosted-r2-review.md F-M4, F-m5 to F-m7; branch run/wp4-spike-s2-hosted-r3).** Each choice was made unattended and may be overturned by David.` with sub-bullets: F-M4 (per-trial summary, caps, the bound); F-m5 (Go durations); F-m6 (interrupted trials, `interruptedTrials`); F-m7 (fail and exit 1); the runbook query tied to the code by a test; the task's items already fixed in round 2 kept and their controls re-run; `contains` kept over `has_any`. Touch no other slice's section (the wp6-streak-recap-mobile section sits beside it).
  - Why: task "Record the round in the slice's W8 decisions section as rework round 3".
  - Success: item 16 exists in the slice's section; `git diff -- docs/DECISIONS.md` touches only that section.
  - Validation: `git -C C:/dev/af-wt/wp4-spike-s2-hosted-r3 diff -- docs/DECISIONS.md`

### [ ] Phase 5: Validation and negative controls

<!-- parallelizable: false -->

- [ ] Step 5.1: Stage this round's edits (`git add` of the files above; never commit, stash or reset), then run the project-wide check.
  - Commands: `node --test scripts/spikes/s2/s2.test.mjs`, `node infra/verify.mjs`, `node infra/verify.mjs --self-test`, `node scripts/check.mjs`.
  - Success: every command exits 0; `check.mjs` lists every step ok. A `tests/db` failure `setting the password of role ct_owner failed (SQLSTATE XX000)` is a concurrent run: wait a few minutes, rerun, and record it in the changes log.
- [ ] Step 5.2: Re-run every negative control of round 1 (`.rpi-tracking/changes/2026-12-27/wp4-spike-s2-hosted-changes.md`) and round 2, both passes (`wp4-spike-s2-hosted-r2-changes.md`, its fifteen and the task's A to E), each patched, confirmed as a change, run, observed failing, and restored with `git checkout --`. A control whose patch no longer applies because this round moved its text is re-expressed on the new text and the change noted.
  - Why: task "run the round-2 and round-1 negative controls again and list them in the changes log".
  - Success: every control fails as recorded; listed by name in the changes log with its result.
- [ ] Step 5.3: Run this round's controls, each failing:
  - N3-1 (task: a 'Pulling image' line not matched): `PULL_FILTER` set to `| where Log_s has 'pull'` → the KQL emulation test (`s2.test.mjs:395-407`) and the runbook-query test fail.
  - N3-2 (task: no pull rows reading pass): `lib.mjs` `noJobPulls` forced `false` → `negative control: no measured-job pull row never lets the allowance pass` fails.
  - N3-3 (task: the final probe replaced by true): the final echo check in `measure.mjs` replaced by `true` → the Step 3.1 test fails on the verdict and the exit code.
  - N3-4 (task: a 50-trial raw file over the bound): `listExecutions` back to a recorded call with no summary → the Step 1.4 test fails on the bound.
  - N3-5: the old `DURATION` regex restored → the Step 2.2 minute-pull test fails.
  - N3-6: the interrupted filter removed from `jobsVerdicts` → the Step 2.5 test fails.
  - N3-7: `trial.interrupted` never set in `jobs` → the Step 2.5 test fails.
  - Success: each fails; `git diff --name-only` (unstaged) is empty after all of them; each listed in the changes log.
- [ ] Step 5.4: Confirm the bounds: `git -C C:/dev/af-wt/wp4-spike-s2-hosted-r3 diff --cached --stat 0619c42 -- apps packages` is empty; `node infra/verify.mjs` reports the flag off in the committed parameters; `node scripts/secret-scan.mjs` passes; no new `az`, `gh`, `eas` or network call was made.
  - Success: all hold.
- [ ] Step 5.5: Fix minor issues inline (lint, formatting); anything beyond minor: stop, record it in the changes log, and hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The harness tests pass, the new ones included — Command: `node --test scripts/spikes/s2/s2.test.mjs` — Traces to: task "fix every finding of round 2's review".
- A 50-trial synthetic jobs run writes a raw file under 400 KB with no `properties` key — Command: `node --test --test-name-pattern="50-trial" scripts/spikes/s2/s2.test.mjs` — Traces to: task (d), review F-M4.
- A Go-duration pull of 62.5 s is timed — Command: `node --test --test-name-pattern="Go-duration pull" scripts/spikes/s2/s2.test.mjs` — Traces to: review F-m5.
- An interrupted trial is excluded and counted, and a second press still writes the results — Command: `node --test --test-name-pattern="interrupted" scripts/spikes/s2/s2.test.mjs` — Traces to: review F-m6, task minors.
- The final-probe test asserts fail and exit 1 — Command: `node --test --test-name-pattern="final probe" scripts/spikes/s2/s2.test.mjs` — Traces to: review F-m7, task (c).
- The runbook holds the exact pulls query — Command: `node --test --test-name-pattern="runbook" scripts/spikes/s2/s2.test.mjs` — Traces to: task (a).
- Infra flag off and guarded — Command: `node infra/verify.mjs && node infra/verify.mjs --self-test` — Traces to: task bounds (D6).
- The whole check exits 0 with the slice staged — Command: `node scripts/check.mjs` — Traces to: task verification.
- `apps/` and `packages/` untouched — Command: `git -C C:/dev/af-wt/wp4-spike-s2-hosted-r3 diff --cached --stat 0619c42 -- apps packages` (empty) — Traces to: task file ownership.

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The bound's arithmetic in the changes log matches the caps in `measure.mjs` — How to verify: read the changes log and the two constants — Traces to: task (d) "state the bound".
- Every negative control of rounds 1, 2 and 3 is listed in the changes log with its observed failure — How to verify: read the changes log against the round-1 and round-2 logs — Traces to: task "run the round-2 and round-1 negative controls again".
- Decision 16 in the slice's W8 section, and the runbook's three passages — How to verify: read `docs/DECISIONS.md` and `docs/spikes/S-2.md` — Traces to: task, CLAUDE.md rule 7.
- On the first hosted run (David's, outside this slice): the query returns the `Pulling image` line, the pull duration is a Go duration as parsed, and the jobs raw file is under the bound — How to verify: runbook steps 8 and 13 — Traces to: research §External (VERIFY).

## Testing

All tests are offline, under `node:test`, with the fake clock, az runner and sockets. Characterisation first: Step 0.2 records the 56 passing tests of rounds 1 and 2 before any edit, and they must still pass after (the `6800ms` and `7.25s` samples keep their values, so the existing pull-time tests characterise the parser change). New tests: the 50-trial size test, `goDurationSeconds` cases, the minute-pull test, the interrupted-trial test and its unit case, the tightened final-probe test, the runbook-query test. The negative controls are N3-1 to N3-7 (Step 5.3) plus every control of rounds 1 and 2 (Step 5.2). The API's Python tests and `infra/verify.mjs` run through `node scripts/check.mjs` unchanged.

Why it was not caught: N/A - change; the review's own failure analysis notes the offline tests ran one or two trials, which this round's 50-trial test addresses.

## Falsifiable Verification

- A 50-trial jobs run with a 100-execution history writes a raw file under 400 KB. Fails when: the 50-trial test reports a raw length at or above 409600 bytes, or the raw text matches `"properties"`.
- The pulls filter matches both pull-line shapes and the runbook carries the exact query. Fails when: the KQL emulation test reports a sample pull line not passing `PULL_FILTER`, or the runbook-query test reports the query text missing from the VERIFY section.
- No measured-job pull row with executions above 0 reads `not-measured`. Fails when: `negative control: no measured-job pull row never lets the allowance pass` reports `pull-allowance` `pass` or `needs-allowance`.
- A missed final echo reads `fail` and exits 1. Fails when: the final-probe test reports `ws-survives-2h` other than `fail` or an exit code other than 1.
- A pull timed `in 1m2.5s` counts as 62.5 s. Fails when: the minute-pull test reports `pull-time` max other than 62.5 or `unparsed` above 0.
- A trial cut by Ctrl-C is excluded and the run still writes its results after a second press. Fails when: the interrupted test reports `job-moment-lead` `fail`, `interruptedTrials` other than 1, no results file, or a return other than 0.
- The fixes of rounds 1 and 2 hold. Fails when: any round-1 or round-2 negative control passes with its patch applied, or any of the 56 baseline tests fails.
- The slice stays inside its bounds. Fails when: `git diff --cached --stat 0619c42 -- apps packages` prints a file, `node infra/verify.mjs` exits non-zero, or `node scripts/secret-scan.mjs` reports a finding.

## Bug Class and Guard

N/A - change: no bug class is counted; each fix ships with a test and a negative control, the slice's convention.

## Risks

- The summary's window drops an execution a reviewer needs to audit a match — Mitigation: the window is the cleanup's own (put time less the slack), which contains every matched execution and early start; older executions are counted in `older`; the results file keeps each trial's matched execution and early starts in full.
- The caps hide a real flapping status — Mitigation: `droppedLists` and `omitted` count what was not kept, so the record says something was left out.
- The 50-trial test is slow (50 trials x about 60 polls x 150 executions parsed) — Mitigation: the fake clock advances instantly; if it exceeds a few seconds, pass `--cooldown 0` in the test and record it.
- The Go-duration parser misreads `m` as minutes in `ms` — Mitigation: `ms` is tried before `m`, and `850ms` is a test case.
- A round-1 or round-2 control's patch text moved — Mitigation: Step 5.2 re-expresses it on the new text and notes it; a patch that does not apply is refused, never silently skipped (memory: verify the verification step).
- Concurrent DB test runs from other slices — Mitigation: the `XX000` rule in Step 5.1.

## Open Decisions (resolve before implementing)

- D-01. Task items already fixed in round 2 ((a) filter, (b), the `minReplicas`, idle-socket, SIGINT and `spikeS2EntryGuarded` minors) — Recommended: keep the code, re-run their controls, list them as kept; add only what the task asks beyond the review (the exact query in the runbook, the second-press check in `jobs`, the exit-code assertion). Impact if deferred: none; rewriting them risks a regression with no finding behind it.
- D-02. Pull filter `contains` versus `has_any` — Recommended: keep `contains` (in place and tested; the task allows it). Impact if deferred: none.
- D-03. The raw bound — Recommended: under 8 KB a trial and 400 KB for 50 trials, derived from the caps (6 views x 5 executions), asserted by the test; the real measured size is recorded beside it. David may set another figure. Impact if deferred: the test has no number to assert.
- D-04. Interrupted trial shape — Recommended: `trial.interrupted: true` in the results; `interruptedTrials` on every jobs row; excluded from all jobs rows; only-interrupted reads `not-measured`. Impact if deferred: an interrupted run keeps reading `fail`.

## Out of Scope

- Narrowing the `pulls` query answer in `raw` — Reason: one call per run, already projected to seven columns by the KQL and bounded by the window; not part of RT20's poll problem.
- The `websockets` dependency for the hosted api — Reason: needs network and is David's decision (review "Outstanding").
- Matching pulls to measured trials by execution name (RT16, RT23) and cleanup stopping non-spike executions (RT6) — Reason: notes, not findings; plan §Out of Scope of round 2.
- The remaining notes RT7, RT8, RT11, RT24, RT26, RT27, RT28, RT30 — Reason: notes below the work list; recorded in the review.
- `apps/`, `packages/`, the platform repository, any deploy, `az`, `gh`, `eas`, cloud or network call, any git remote — Reason: task file ownership and D6 bounds.
