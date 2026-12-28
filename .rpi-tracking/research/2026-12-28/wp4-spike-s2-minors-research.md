<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-spike-s2-minors | agent: research:wp4-spike-s2-minors -->
# Research: wp4-spike-s2-minors (three minors of the S-2 round-4 review)

**Commit:** 313dd99c18b6b73f0094da1f49a206d6bdc1ec14
**Branch:** run/wp4-spike-s2-minors
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-spike-s2-minors)
**Date:** 2026-12-28

Round 4 of slice `wp4-spike-s2-hosted` left three minors (review `.rpi-tracking/reviews/2026-12-28/wp4-spike-s2-hosted-r4-review.md`): F-m1 a foreign execution in a jobs trial window is logged but the trial still counts; F-m2 runbook step 12's peek cannot see an invisible message; F-m3 a stale `pendingInterrupt` docstring and an unused `interruptGrace` seam. This research settles how to fix each before the hosted run, with no harness widening. The repo's CLAUDE.md gives `node scripts/check.mjs` as verification (it has no `--root` platform scripts); the platform's `already-shipped` and `start-gates` ran from the platform checkout with `--repo`/`--root` set to the worktree.

## Scope and Success Criteria

- Scope in: `scripts/spikes/s2/measure.mjs`, `lib.mjs`, `s2.test.mjs`, `docs/spikes/S-2.md`, a new short DECISIONS section in `docs/DECISIONS.md`. Out: `apps/`, `packages/`, `services/`, `infra/`, async az, an execution-name marker, matching pulls by execution name (all deferred in the review's Follow-Up Work).
- Assumptions: (1) the DECISIONS section is `docs/DECISIONS.md` (the W8/W9 sections live there, line 699 is the base slice's); the task's "new short DECISIONS section" is a new `## W9 decisions (slice wp4-spike-s2-minors, 2026-12-28)` after line 749 and before `## David's decisions` (751). (2) No test needs the real network; all use `fakeAz`. (3) `node_modules` is not needed for the harness tests (they ran: 72 of 72 pass at this commit, today); `npm ci` / `uv sync` are for `scripts/check.mjs`, which the implementer runs per CLAUDE.md:36-38.
- Success criteria:
  - The planner can write the plan without re-reading the harness: the detection points, the data shape, the row fields and the tests are named below.
  - Each selected change is tied to the review's evidence lines.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-spike-s2-minors --repo <worktree> --term foreignExecution --term foreignTrials --term wp4-spike-s2-minors` exited 1 with 4 hits: the pickaxe hit 7b7266a (the base slice `wp4-spike-s2-hosted`, related: it built the harness, not this fix), and three `foreignExecution` hits that are all the round-4 review's own suggestion text (HEAD, C:/dev/cotraining, C:/dev/af-wt/w9c-union): related, not the change. No branch or worktree holds the change.
- Task kind: change - STAGE-INPUT `taskKind`; it hardens an existing harness.
- Premise: CONFIRMED - (a) mid-run foreign execution is only logged: `scripts/spikes/s2/measure.mjs:508-511` (`log(...)` then stopped at `:516-522`), the trial keeps its execution and counts (`lib.mjs:393` filters only `interrupted`). (b) a foreign one that starts first is matched as own: `lib.mjs:219-227` (`matchTrial` returns the first unused execution at or after visible less slack); the cleanup's `own` test (`measure.mjs:509`) then treats it as own and the real one is the "extra". (c) step 12 uses peek: `docs/spikes/S-2.md:57` (step 12, `az storage message peek ... --num-messages 32`). (d) the docstring at `measure.mjs:303-306` says the tests replace the grace; `grep interruptGrace` finds it only at `measure.mjs:306,310` and `s2.test.mjs:1076,1107` (the latter asserts it is unset).

## Research Questions

1. Where can a foreign execution be seen, and what is the smallest rule that flags both the "after the match" and the "starts first, matched as own" cases?
2. How does a flagged trial leave the rows the way an interrupted one does, and what does the row carry?
3. What wording closes the step-12 gap without an unverified az shape?
4. Remove or correct the `interruptGrace` seam?
5. Which tests and negative controls pin each change?

## Selected Approach

One rule in `cleanupTrial`, one at the match, one more field in `jobsVerdicts`, two prose edits.

**Rationale:** Every execution of the job in a trial's window (started at or after the put less `MATCH_SLACK_SECONDS`) is either the trial's match, one of its early starts (before visible less slack) or an earlier trial's match (`used`), or it is foreign: the three own classes and the window are all already computed (`measure.mjs:506-509`, `lib.mjs:219-246`). Today the test applies only to RUNNING rows and only logs. So:

1. **F-m1 detection (measure.mjs).** In `cleanupTrial`, filter the cleanup list to the window, whatever the status; any row that is not own (match name, `trial.earlyStarts`, `used`) is foreign: keep the existing log line text, set `trial.foreignExecution = true`, and keep stopping RUNNING rows as today. At the match in the poll loop (`measure.mjs:404-409`) run the same own test over the list the match was made from, so a foreign one listed beside the match (the "starts first, matched as own" case: both are in the list) flags the trial at once, even if the cleanup's list could not show it. Put early-start names in `used` after a trial (so a later trial's cleanup never calls them foreign when `--cooldown 0`) and run `noteEarlyStarts` on the cleanup list. Share one helper `foreignNames(trial, list, used)`.
2. **F-m1 rows (lib.mjs).** `jobsVerdicts` drops a trial with `foreignExecution === true` from `list` as it drops `interrupted` (`lib.mjs:393`), counts it in a new `foreignTrials` on every row beside `interruptedTrials` (`trialsRow` `:430`, the fires row `:413-418`), adds a `foreignNote` when it is above 0, and a run of such trials only reads `not-measured` (the existing `list.length === 0` branches). The `verdict` command reads the stored trials (`lib.mjs:582`), so the flag persists in the results file.
3. **F-m1 runbook.** Precondition 4 and "If a step fails" say what `extra execution in the trial window` and `foreignTrials` mean and that those trials are rerun (a run below 50 of 50 reads `not-measured` on `job-moment-fires`, `lib.mjs:408-411`). State the residual: a foreign execution that has not started when the cleanup list is read cannot be seen.
4. **F-m2 runbook.** Step 12: peek no earlier than the longest `--lead` used (90 s by default) after the last `jobs` command ended, because a message put with a visibility timeout stays invisible until then and peek returns only visible messages. This needs no az shape, so no VERIFY. A test ties the sentence to `MOMENT_LEAD_SECONDS`, as the existing tests tie `INTERRUPT_GRACE_MS` (`s2.test.mjs:908-913`).
5. **F-m3.** Remove the unused seam: `pendingInterrupt` (`measure.mjs:309-312`) loses the `deps.interruptGrace` branch and its docstring line; the test at `s2.test.mjs:1107` (`assert.equal(f.deps.interruptGrace, undefined)`) is kept or turned into the assertion that the grace is the constant. Removing is smaller than a corrected comment and makes the late-press test the only story.

**Pattern reference:** `interrupted` handling: set in `measure.mjs:414/421`, filtered and counted at `lib.mjs:393-394`, carried per row at `lib.mjs:417,430`, tested with RT22 tests (`s2.test.mjs` around 985+).

**Implementation impact (preview, not a plan):**

- `scripts/spikes/s2/measure.mjs`: `cleanupTrial`, the match block, `pendingInterrupt`, its docstring, `used` upkeep after each trial.
- `scripts/spikes/s2/lib.mjs`: `jobsVerdicts`, `trialsRow`, the fires row, the docstring at `:386-390`.
- `scripts/spikes/s2/s2.test.mjs`: `fakeAz` gains `foreignFirst` (a foreign execution 10 s after visible, before the own at 30 s; the existing `foreign` option starts 40 s after) and tests below; the existing foreign test (`:962-974`) gains assertions.
- `docs/spikes/S-2.md`: precondition 4, step 12, "If a step fails", the table-row text for `foreignTrials` if rows are described.
- `docs/DECISIONS.md`: a new W9 section, items for F-m1, F-m2, F-m3 and the residual.

**Tests to plan (each with a negative control run by the implementer and listed in the changes log):**

- Foreign after the match (existing `foreign` fake, 40 s after visible): trials flagged, exit 0, rows read `not-measured` with `foreignTrials` 2, log line kept, foreign stopped. Control: exclude the foreign test from the cleanup (own test returns true) and this fails.
- Foreign before the match (new `foreignFirst`, both executions listed at the first poll): the match is the foreign one; the trial is flagged by the match-time check and by the cleanup check; same row result. Control: remove the whole foreign exclusion (own test always true in both places) and the new tests fail, as the task requires; the plan may add a control per check using `liveOnly` to separate them.
- Mixed run: one flagged trial among others: the flagged one is out of the rows, the others stand, `foreignTrials: 1`, `job-moment-fires` reads `not-measured` for fewer than 50 trials.
- A clean run (no foreign): `foreignTrials: 0`, no flag; guards the false-positive risk with `--cooldown 0`, early starts and `history`.
- `jobsVerdicts` unit test with `foreignExecution: true` trials (parallel to the RT22 interrupted unit test), and the `verdict` command on a stored file.
- Runbook tie test: step 12 quotes the 90 s after the last `jobs` command via `MOMENT_LEAD_SECONDS`; precondition/`foreignTrials` wording present.

## Evidence

### Codebase

(all at commit 313dd99)

- `scripts/spikes/s2/measure.mjs:369-372` - pre-run refusal only when a RUNNING execution exists before trial 1.
- `scripts/spikes/s2/measure.mjs:401-409` - the poll loop: `noteEarlyStarts`, `matchTrial`, `used.add`, `break` on match; no az call remains after a match.
- `scripts/spikes/s2/measure.mjs:497-523` - `cleanupTrial`: lists, filters to RUNNING rows in the window (`:507`), `own` is match name, `earlyStarts` or `used` (`:509`), logs the extra (`:510`), stops every running row (`:516-522`). Marks nothing on the trial.
- `scripts/spikes/s2/lib.mjs:219-227` - `matchTrial` takes the first unused execution from visible less slack: a foreign one starting first is matched.
- `scripts/spikes/s2/lib.mjs:237-246` - `earlyStarts` window `[insert-slack, visible-slack)`; with `matchTrial`'s `>= visible-slack` the three own classes plus the window `>= insert-slack` cover every execution in the window, so "in the window and not own" is exactly "foreign".
- `scripts/spikes/s2/lib.mjs:391-419`, `:422-437` - `jobsVerdicts` and `trialsRow`: the `interrupted` filter, `interruptedTrials`, and the `list.length === 0` branches that read `not-measured`; `MOMENT_TRIALS_REQUIRED` makes fewer trials read `not-measured` on fires.
- `scripts/spikes/s2/lib.mjs:582` - `verdict` recomputes from stored trials, so a persisted `foreignExecution` flag works with no extra code.
- `scripts/spikes/s2/s2.test.mjs:601-714` - `fakeAz` (the `foreign` option, `:703-710`, starts 40 s after visible; own at 30 s); `:962-974` the existing foreign test; `:889-890` asserts no extra log with `cooldown 0` (guards false positives).
- `scripts/spikes/s2/measure.mjs:303-312` - the docstring says "(the tests: one event-loop turn)"; `grep` finds `interruptGrace` only there and at `s2.test.mjs:1076,1107`; the late-press test asserts it is unset.
- `docs/spikes/S-2.md` - precondition 4 (line 38), step 12 (line 57: peek `--num-messages 32`), "If a step fails" (line 60); the pull-wording and grace sentences are tied to constants by tests at `s2.test.mjs:908-913`.
- `docs/DECISIONS.md:699-749` - the base slice's section (items 1-17); `:751` `## David's decisions`.
- Baseline today: `node --test scripts/spikes/s2/s2.test.mjs` in the worktree: tests 72, pass 72, fail 0.

### External

- None. The chosen step-12 wording needs no az command; the alternative (an approximate message count) would add an unverified az shape and is not selected.

### Conventions Observed

- A cut or unmeasured trial is a flag on the trial, filtered out of every row and counted per row (`interruptedTrials`): `lib.mjs:393-394,417,430`.
- A runbook sentence about a constant is tied to it by a test: `s2.test.mjs:908-913`.
- Each negative control is listed in the changes log; the implementer reruns them (changes logs of rounds 1-4).
- DECISIONS sections: `## W<n> decisions (slice <slug>, <date>)`, numbered items, "unattended and may be overturned by David".

## Alternatives Evaluated

### Alternative A: runbook only (rerun a run whose log holds the line)

- Summary: the review's other route.
- Pros: no code change.
- Cons: the trial's result still stands in the rows and the `verdict` command; the operator must read logs.
- Rejected because: the task asks for a mark and a not-measured reading, and the first hosted run is 3.5 hours long.

### Alternative B: abort the run at the first foreign execution

- Summary: throw like the pre-run refusal.
- Pros: loudest.
- Cons: loses the trials so far to a rerun of the whole run, and stops measurement on a transient foreign execution; widens behaviour the task did not ask for (task says "mark ... leave it out").
- Rejected because: the task names the interrupted-trial treatment, not an abort.

### Alternative C: step 12 by approximate message count

- Summary: replace peek with a count that includes invisible messages.
- Pros: no waiting.
- Cons: needs an az shape that cannot be verified offline (VERIFY), and a new unverified command in the safety net.
- Rejected because: the 90 s wait needs nothing unverified; the task allows either.

### Alternative D: correct the `pendingInterrupt` comment and keep the seam

- Summary: say the seam exists for tests.
- Pros: smallest edit.
- Cons: keeps an unused seam the review flagged; no test uses it.
- Rejected because: removal is equally small and leaves one mechanism.

## Open Decisions for the User

- Foreign flag on any status, not only RUNNING - recommended: yes (an execution that ended before the cleanup list is still another trigger's). Alternative: keep RUNNING only, which misses a foreign run that finished fast. No consequence for David beyond a rerun.
- The residual (a foreign execution not yet started when the cleanup list is read) stays undetected and is stated in the runbook; closing it would need a post-match observation window, which widens the harness (the task says not to). Recommended: accept.
- Remove the `interruptGrace` seam (recommended) rather than correct the comment.

## Potential Next Research

- The review's NOTE rows (RT4 "never delays a beat" wording, RT5, RT6, RT8, RT10, RT11, RT14, RT16, RT18-RT20) - Reason: robustness and precision of the hosted run, not part of this slice. Reference: review "Follow-Up Work".
- Async az, an execution-name marker, pulls matched to trials by execution name - Reason: deferred by round 4's plan. Reference: review "Deferred from scope".
