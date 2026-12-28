<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-spike-s2-hosted-r3 | agent: research:wp4-spike-s2-hosted-r3 -->
# Research: Spike S-2 rework round 3 (fix the round-2 review)

**Commit:** 0619c42dff762115f301cc293351e806e755b3aa (rounds 1 and 2 staged on top)
**Branch:** run/wp4-spike-s2-hosted-r3
**Repo:** cotraining (external repository, worktree C:/dev/af-wt/wp4-spike-s2-hosted-r3)
**Date:** 2026-12-28

Rework round 3 of slice `wp4-spike-s2-hosted`. The work list is the round-2 review (`.rpi-tracking/reviews/2026-12-27/wp4-spike-s2-hosted-r2-review.md`) and the task text. Line numbers below are in the working tree with rounds 1 and 2 staged. The repo has no `scripts/already-shipped.mjs` or `scripts/start-gates.mjs`; the platform's copies ran with `--root` at the worktree (see Start Gates). The repo's CLAUDE.md, AGENTS.md and the platform record were not re-read in this research stage beyond what the round-2 artefacts cite; the implementer reads them (CLAUDE.md for the install and check commands).

Key finding: most of the task's list is already done. The task's majors (a), (b), (c) and its minors on `minReplicas`, the idle socket, SIGINT and `spikeS2EntryGuarded` are round-1 findings that round 2 fixed, and the round-2 review re-reviewed each as fixed (Re-review 2, review lines 89-96). What round 2's review leaves open is RT20 (major), RT21, RT22, RT25 (minors) and some notes. The plan must therefore split the task into: (1) keep and re-run the controls of what is fixed, (2) fix the four open findings, (3) close the task's few residual asks that the review did not mark fixed (see Open Decisions).

## Scope and Success Criteria

- Scope: in: `scripts/spikes/s2/{lib,measure}.mjs` and `s2.test.mjs`, `docs/spikes/S-2.md`, the slice's W8 section of `docs/DECISIONS.md`, the changes log. Out: `apps/`, `packages/`, any az, gh, eas, cloud or network call, a deploy, the `websockets` dependency.
- Assumptions: (1) The task text was computed from the round-1 list plus round-2's RT20 to RT22 and RT25, so items the review marks `fixed` are verified by control re-runs, not rewritten. (2) A harness change that alters the shape of `raw` keeps `redact` and `assertClean` over the written text. (3) The Postgres role error (`XX000`) is a concurrent run, to be logged if it occurs; nothing in this slice's fixes touches the database.
- Success criteria for this research:
  - the planner can name the exact code site, test and negative control of each open finding without re-investigating;
  - each already-fixed item has a cited site and test, so the plan keeps it and re-runs its control.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-spike-s2-hosted-r3 --term spikeS2EntryGuarded --term "rework round 3" --term wp4-spike-s2-hosted --repo <worktree>` exited 128 (`git grep` in the stale worktree `C:/dev/af-wt/w8c-union`, not a repository), so the search did not run to completion; I ran the by-hand search instead: `git log --all -i -F --grep="rework round 3"` finds nothing, `git branch -a --list "*s2-hosted*"` lists `run/wp4-spike-s2-hosted`, `run/wp4-spike-s2-hosted-r2` and this branch (rounds 1 and 2 of the same slice: related, not the same change; neither is on main 0619c42). Round 3's change (a bounded raw record, Go durations, interrupted trials) appears in no branch.
- Task kind: change - STAGE-INPUT `taskKind`; the task hardens an existing harness.
- Premise: CONFIRMED - the claims the open work rests on, each at the recorded commit with rounds 1 and 2 staged: the execution-list answer is kept whole (`measure.mjs:347` calls `az(...)` with no `keep`; `settle` pushes `keep ? keep(value) : value` at `measure.mjs:185`) and is polled every 2 s (`POLL_MS = 2000`, `measure.mjs:77`; loop at `:362-372`); `DURATION` is `/\bin\s+([\d.]+)\s*(ms|s)\b/i` (`lib.mjs:262`), which cannot read `1m3.5s`; a Ctrl-C leaves the match loop with `trial.execution` null (`measure.mjs:362`) and the trial is pushed (`:381`) and read as failed (`lib.mjs:392-ish`, `trialsRow` `perTrial` maps null latency to `fail`); the final-probe test asserts `notEqual(... 'pass')` only (`s2.test.mjs:898`). Claims of the task that the code already satisfies are listed under Evidence, "Already fixed".

## Research Questions

1. Which of the task's items are open, and which are already fixed and tested?
2. For RT20 (bounded raw): what does `raw` hold, which calls fill it, and what bound is stated and testable?
3. For RT21: what does a Go-style duration look like in the pull line and how does `parsePullRows` read it?
4. For RT22: how does an interrupted trial flow into the verdict rows?
5. For RT25: what must the final-probe test assert?
6. Does the task's "exact query in the runbook's VERIFY list" hold today?

## Selected Approach

Keep rounds 1 and 2 unchanged; fix the four open findings in the harness and its tests, add the round-3 record, and re-run the controls of rounds 1 and 2 plus the new ones.

**Rationale:** the round-2 review finds every round-1 item fixed with a passing test (review lines 89-97) and 56 of 56 tests green; only RT20, RT21, RT22, RT25 are open as findings (review lines 31-39, 72-77). Each is local: RT20 and RT22 to `jobs` in `measure.mjs`, RT21 to one regex in `lib.mjs`, RT25 to one assertion. No design choice is contested.

**Pattern reference:** the `keep` hook that narrows an az answer before it enters `raw` (`measure.mjs:176-188`, used at `:218` for `az account show`); the `interruption` helper (`:274-289`); the existing negative-control test style (`s2.test.mjs:725-737`, `:879-895`).

**Implementation impact (preview, not a plan):**

- RT20, `measure.mjs`: give `listExecutions` (`:347`) a `keep` that stores only what the verdicts read, and bound the per-trial record. Two options, to be chosen in the plan: (A) `keep: (v) => parseExecutions(v)` per poll (name, startTime, status: about 120 bytes per execution as pretty-printed JSON, still O(polls x history)); (B) a per-trial summary: record the first poll in full-parsed form, each later poll only when its set of `name:status` pairs changed, plus the final list. The task asks for "a bounded, redacted summary per trial (the fields the verdicts need)", which is B. State the bound as a number the test asserts (for example: raw file under 200 KB for 50 trials with a 100-execution history), with the arithmetic in the changes log. The same bounded treatment applies to the cleanup's list call (`:412`, it goes through the same `listExecutions`) and to the `pulls` query answer (`:681`, one call; keep rows parsed to `parsePullRows` fields: time, execution, job, kind, seconds plus the line text capped).
- RT20 test: a 50-trial synthetic `jobs` run with a long fake history, assert `raw` text length under the stated bound and that no `properties` object of an execution list is in it; negative control: restore the unbounded call and the test fails.
- RT21, `lib.mjs:262,283-285`: parse `h`, `m`, `s`, `ms` parts (`1m3.5s`, `2h`, `850ms`, `3s`), sum to seconds; tests for each shape, and one that a `1m2.5s` pull is in the p90 and max, not `unparsed`.
- RT22, `measure.mjs:362,381` and `lib.mjs` `jobsVerdicts`/`trialsRow`: when the loop ends on `stop.interrupted` with no execution and no error, set `trial.interrupted = true`; `jobsVerdicts` drops interrupted trials from `list`, `latencies` and `fireFails`, reports their count in the row (`interruptedTrials`), and a run with only interrupted trials reads `not-measured`. Test: interrupt in trial 3 of 5, assert `job-moment-lead` is not `fail` because of it and `interruptedTrials` is 1; negative control: remove the exclusion.
- RT25, `s2.test.mjs:898`: replace `notEqual(..., 'pass')` with `assert.equal(result, 'fail')` and `assert.equal(exitCode, 1)` (capture `run`'s return, which the test ignores today at `:885-886`). The task's (c) negative control: replace the final echo check by true (`measure.mjs:593-596` area), the test fails.
- Docs: `docs/spikes/S-2.md` step 8 and the VERIFY list for the new filter text and the raw bound; W8 section of `docs/DECISIONS.md`, "rework round 3".

## Evidence

### Codebase

- `.rpi-tracking/reviews/2026-12-27/wp4-spike-s2-hosted-r2-review.md:31` - RT20 (major): every az answer kept whole in `raw`; the review estimates 25 to 100 MB for 50 trials (confidence 85; the bound figure itself 70, review line 113).
- `scripts/spikes/s2/measure.mjs:178-188` - `settle` pushes `{ args, value: keep ? keep(value) : value }` into `raw`; `az` and `azAsync` accept `{ keep }`.
- `scripts/spikes/s2/measure.mjs:347` - `listExecutions` calls `az([... 'execution', 'list' ...])` with no `keep`: the unbounded site. `:363` polls it, `:412` calls it again in cleanup.
- `scripts/spikes/s2/measure.mjs:318-325` - `raw` is written pretty-printed through `assertClean(redact(...))`; a refused raw text leaves no raw file and exit 1.
- `scripts/spikes/s2/measure.mjs:681` - the `pulls` query answer is kept whole (one call, bounded by the KQL `contains 'pull'` and the window, not by the harness).
- `scripts/spikes/s2/lib.mjs:262` - `DURATION = /\bin\s+([\d.]+)\s*(ms|s)\b/i`; `:283-285` reads it into seconds; a `pulled` line with no match keeps `seconds: null` and kind `pulled` (counted unparsed in the pull-time row).
- `scripts/spikes/s2/lib.mjs:201-212` - `parseExecutions` already yields `{ name, startTime, status }`, the three fields the verdicts read.
- `scripts/spikes/s2/lib.mjs` `jobsVerdicts`/`trialsRow` (about `:360-405`) - a trial with no execution has latency null and per-trial verdict `fail`; no notion of an interrupted trial.
- `scripts/spikes/s2/measure.mjs:351-385` - the trial loop: `while (!stop.interrupted && now < deadline)`; after a press it leaves with `trial.execution` null and no `trial.error`; `done.push(trial)` at `:381`; the loop ends at `:351` once `stop.interrupted`.
- `scripts/spikes/s2/s2.test.mjs:885-898` - the final-probe test: `await run(...)` result unused (`:886`), last assertion `notEqual(..., 'pass')` (`:898`); the sibling test at `:725-737` asserts `fail`, exit 1 and `missedEchoes`.
- `docs/spikes/S-2.md:53` - runbook step 8 names the filter `Log_s contains 'pull'`, says `has` matches whole terms and a no-row result reads `not-measured`; `:84` lists the KQL table and columns.

### Already fixed in rounds 1 and 2 (keep; re-run the control)

- (a) pull filter: `PULL_FILTER = "| where Log_s contains 'pull'"` (`measure.mjs:645`, comment `:658-659`); a test emulates KQL `has` and `contains` over the sample lines of both shapes (`s2.test.mjs:400-405`, review line 89). `contains` is accepted by KQL; the task allows it ("e.g. `has_any` ... or `contains`").
- (b) no measured-job pull rows with executions > 0: `pullsPerExecution` null and `pull-allowance` `not-measured` with a note (`lib.mjs:503-511`, review line 91).
- (c) final probe: test at `s2.test.mjs:879-897` pins `echo-missed` with `beat: 'final'` and no `hold-end`; only its last assertion is weak (RT25, open).
- `requireMinZero` in `jobs` and `ws` (`measure.mjs:263-267`, calls at `:341`, `:517`; test `s2.test.mjs:899-` negative control `ws and jobs refuse an api whose minReplicas is not 0`).
- Idle loop reconnects after a missed echo (`measure.mjs:589-592`, review line 93).
- SIGINT: `interruption` logs every press, keeps its listener, ends waits at the press (`measure.mjs:274-289`; `onSigint` uses `process.on`, `:741`).
- `spikeS2EntryGuarded` is token-based: comments stripped, whitespace folded, one regex over the folded text (`infra/verify.mjs:236-243`, the function above `:250` with its doc comment); it fails closed. RT24 and RT28 (notes) record two residual limits (a second entry spaced otherwise; braces in the entry), not defects of the task.

### External

- None. No external documentation is claimed. The KQL `has` versus `contains` semantics and the kubelet's Go-duration format are recorded in the review (lines 37, 89) and the runbook (`S-2.md:53`) and are VERIFY items on the first hosted run; no cloud call is allowed here.

### Conventions Observed

- Every fix ships with a named negative control recorded in the changes log; each is applied, checked as a change, run and restored with `git checkout --` (review lines 124, 137; changes logs of rounds 1 and 2).
- Offline tests use `fakeClock`, `fakeAz`, `fakeDeps`, `fakeSocketFactory` (`s2.test.mjs`); a run writes through `deps.write` into `f.writes`, which the tests read back (`:891-894`).
- Written text always passes `redact` then `assertClean` (`measure.mjs:297,305,320`).
- Decisions live in the slice's W8 section of `docs/DECISIONS.md`; the tracking files of a round sit in `.rpi-tracking/*/<date>/<slug>-r<N>-*.md`.

## Alternatives Evaluated

### Alternative A: `keep` the parsed list on every poll

- Summary: `listExecutions` passes `keep: parseExecutions`; each poll stores name, startTime and status only.
- Pros: one line; no state.
- Cons: still grows as polls x history: 45 polls x 50 trials x up to 100 executions x about 90 bytes is roughly 20 MB pretty-printed; the bound is weaker than the task's "bounded summary per trial".
- Rejected because: the task asks for a small file with a stated bound; estimate from the sample's per-execution size (`samples/executions-moment.json`, 21.8 KB for 50 executions per the review, line 32).

### Alternative B: a per-trial summary in `raw` (selected)

- Summary: `listExecutions` is called with a `keep` that returns a small marker (poll count and a digest of names and statuses) and the harness records, per trial, the first parsed list, a parsed list whenever the set changed, and the last list. The per-poll answers never enter `raw`.
- Pros: size is O(trials x changes), independent of poll count; testable bound; keeps what a reviewer needs to audit a match.
- Cons: a little more code in `jobs`; the audit trail of an unchanged poll is a count.
- Rejected because: not rejected; selected.

### Alternative C: stop writing the raw file for `jobs`

- Summary: drop `-raw.json` for jobs runs.
- Pros: no size problem.
- Cons: removes the audit record of every `put`, `delete` and `stop` the runbook relies on (step 12); changes the committed output contract.
- Rejected because: the review asks for a bound, not removal (review line 33).

## Open Decisions for the User

- Stale items in the task text. The task's majors (a), (b), (c) and minors on `minReplicas`, the idle socket, SIGINT and `spikeS2EntryGuarded` match round-1 findings that round 2 fixed and the round-2 review confirmed. Recommendation: do not rewrite them; re-run their controls and list them as kept, as the task also says ("keeping every fix of rounds 1 and 2"). Alternative: rewrite to the task's wording (for example `has_any`), which risks a regression with no finding behind it.
- Pull filter wording. The task suggests `has_any` or `contains`; `contains` is in place and tested. Recommendation: keep `contains`, and add the exact query text (`PULL_FILTER` and the full `pullQuery`) to the runbook's VERIFY list for the first hosted run, as the task asks.
- The raw bound. Recommendation: assert a raw file under 200 KB for 50 trials with a 100-execution history, and under 50 KB for the same run with an empty history; the implementer states the arithmetic. David may set another figure.
- Interrupted trial in the run record. Recommendation: `trial.interrupted: true`, shown in the results and `interruptedTrials` on the row, excluded from the lead and fires rows; a run of only interrupted trials reads `not-measured`.

## Potential Next Research

- The `websockets` dependency for the hosted api (runbook precondition 5) - Reason: without it `ws` cannot read pass on a real run. Reference: `docs/spikes/S-2.md:39`; needs network, not this slice.
- Matching pulls to measured trials by execution name (RT16, RT23) - Reason: the pulls-per-execution denominator can read high. Reference: review lines 68, 75; plan out of scope.
- Cleanup stops non-spike running executions (RT6) - Reason: runbook precondition covers it, code does not. Reference: review line 58.
