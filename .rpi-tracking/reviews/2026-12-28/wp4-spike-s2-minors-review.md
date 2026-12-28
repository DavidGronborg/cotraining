<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-spike-s2-minors | agent: review:wp4-spike-s2-minors -->
# Review: wp4-spike-s2-minors (the three minors of S-2 round 4)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp4-spike-s2-minors-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-28/wp4-spike-s2-minors-changes.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp4-spike-s2-minors-research.md`
**Reviewed at commit:** 313dd99c18b6b73f0094da1f49a206d6bdc1ec14 (the slice is staged, not committed)
**Review date:** 2026-12-28

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 3

Round 2 of this review. Repository: cotraining, worktree `C:/dev/af-wt/wp4-spike-s2-minors`, branch `run/wp4-spike-s2-minors`. The rules and the verification command come from the worktree's `CLAUDE.md` (`node scripts/check.mjs`). Rework round 2 fixed all six findings of round 1 (F-M1, F-M2, F-m1 to F-m4), and I verified each fix against the code and with negative controls on a scratch copy (see Re-review 2). Three minors remain open. Two of them are test gaps for defensive lines, and one is a narrow over-flagging edge. None of them affects a verdict the hosted run can read as measured, and each errs on the side of not-measured. Rpi-conventions loaded: v1.1.13 | 67c025802547. The preloaded copy and the project copy carry the same header, and both equal the lock. The rpi-review copy I loaded is 1.0.8 | 1e94c1dec59a, which also equals the lock.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below. Round 1's findings are all fixed and are listed under Re-review 2.

### Critical

None.

### Major

None open. Round 1's F-M1 and F-M2 are fixed (Re-review 2).

### Minor

- **F-m5 (RT23, RT24, RT25):** Two defensive lines and the window's lower edge have no test — `scripts/spikes/s2/measure.mjs:437`, `scripts/spikes/s2/measure.mjs:532`, `scripts/spikes/s2/s2.test.mjs:289` — Confidence: 100/100
  - I verified this on a scratch copy. With either line 437 (a trial's early starts join `used`) or the `noteEarlyStarts` call at line 532 (an early start first seen at the cleanup) replaced by a no-op, the suite reads 80/1, the same as the copy's baseline (the one failure is the hold-cap test, which reads `services/`, a directory the copy does not have). The `foreignExecutions` unit test has no execution just inside and none just outside `put − MATCH_SLACK_SECONDS`. Both lines guard against a false foreign flag, so losing either one would turn clean trials into not-measured ones without any test failing. Recommended: add a `--cooldown 0` case in which trial N's early start falls in trial N+1's window, a case in which the cleanup list alone carries an early start, and two edge executions in the unit test. Then list each as a control.
- **F-m6 (RT30):** A foreign execution never joins `used`, so it can also flag the next trial — `scripts/spikes/s2/measure.mjs:505` — Confidence: 80/100
  - This holds only when the stranger started within 2 s (`MATCH_SLACK_SECONDS`) before the next trial's put. That needs `--cooldown 0` and a fast cleanup, because the stranger was seen at the cleanup of trial N, before that put. The error is on the safe side (one more not-measured trial and a rerun), and the runbook does not say that one stranger can cost two trials. Add one sentence, or add flagged names to `used`.
- **F-m7 (RT20):** A second execution that the trial's own message starts would read as foreign — `scripts/spikes/s2/measure.mjs:533` — Confidence: 80/100
  - What I checked in the code: the cleanup check marks the trial for any execution in the window that is not the match, an early start or in `used`, whatever its status. The runbook says the jobs consume nothing, and the harness already treats one message starting more than one execution as possible (early starts). What I could not verify: whether the scaler starts a second execution between the match and the delete. That needs the hosted run. If it does, a clean trial reads not-measured, which costs a rerun and never gives a wrong pass. This was round 1's RT4 note. It is raised to a minor here because the lens and the zero-context reviewer both name it. Watch for it in the hosted run's log: an `extra execution` line naming an execution whose start falls right after the trial's own match.

## Re-review 2

### Re-review 2 status

✅ Complete

Each round-1 finding, checked against the reworked tree:

| Round 1 | Fix verified | Evidence |
|---|---|---|
| F-M1 (RT1) top-up rerun cannot measure fires | Fixed | `docs/spikes/S-2.md:60` now says `verdict` reads one file, `job-moment-fires` needs 50 measured trials in it, a moment run with any foreign trial is repeated whole, and a top-up reads only as its own run. The runbook tie test pins the new sentence (control E in the changes log). |
| F-M2 (RT2, RT3, RT6, RT7, RT9) starts-first overstated | Fixed | The match-time test uses `liveOnly: true`, with the stranger at +29 s and the trial's own at +30 s, which is a list a real `az` can return (`s2.test.mjs:1140`). The limit test pins the residual (`s2.test.mjs:1178`: `foreignExecution` undefined, observed 10 s). Precondition 4 (`S-2.md:38`), DECISIONS item 1 and residual item 3 (`docs/DECISIONS.md:13`, `:15`) now state the limit. I reran control C myself: only the match-time test fails. |
| F-m1 (RT8, RT10, RT14, RT15) errored foreign trial hidden | Fixed | `lib.mjs:416` `leftOutForeign` excludes a trial with `error`, so it stays failed and `verdict` exits 1. I reran control D (`&& !t?.error` removed): the two tests fail. |
| F-m2 (RT12) cleanup test not isolated | Fixed | The test now uses a live-only list and asserts no match-time line (`s2.test.mjs:1155`). I reran control B: it fails, along with the after-match, errored and mixed tests. |
| F-m3 (RT16) module-level WeakMap | Fixed | A per-trial `reported` Set (`measure.mjs:391`), passed to `markForeign` and `cleanupTrial`. `grep WeakMap` finds nothing in `measure.mjs`. |
| F-m4 (RT3, RT7) docs overstate | Fixed | Same as F-M2's doc correction. |
| RT13 (NOTE) runbook tie test misses the rerun line | Fixed | The tie test pins `only a whole new 50-trial run` and `A shorter top-up run reads only as its own run`. |

The five checks on round 2:

1. **Plan coverage.** Every plan step and every rework item is `[x]` in the changes log's `## Plan step status`, with a file behind each. No finding.
2. **Research fidelity.** The rework keeps the selected approach: one pure helper (`foreignExecutions`) used at the match and at the cleanup, and the interrupted-trial pattern for the rows. Research commit 313dd99 equals the base, and the citations I spot-checked resolve (`lib.mjs` `matchTrial`, `earlyStarts`, `jobsVerdicts`; `measure.mjs` `cleanupTrial`, `pendingInterrupt`). No finding.
3. **Convention compliance.** Plain ESM with `node:test`, and the docs follow the runbook's VERIFY convention. Step 12 adds no new `az` shape, so it carries no new VERIFY. No finding.
4. **Validation evidence.** The suite reads 81/0 (I reran it). The changes log records `check.mjs` exit 0 with the slice staged, offline. I reran controls A, B, C and D myself, with the same results as the log. The round-1 controls F (the possible-own rule) and the jobsVerdicts filter were not rerun on the reworked tree. My control A shows the unit test and the row tests still fail without the helper, and the two named tests still exist, so this is a NOTE (RT26).
5. **Scope discipline.** The staged diff is exactly the seven owned files: `scripts/spikes/s2/` (including the two sample results files), `docs/spikes/S-2.md` and `docs/DECISIONS.md`. Nothing is under `apps/`, `packages/`, `services/` or `infra/`. There is no multi-file `verdict`, so the harness is not widened. No finding.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed); fidelity on another tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test 135.5 (pinned always, ran); security 0 dropped (no critical path). Budget 4, total 318.1, not small, no fallback.
Findings log: written

Round 2. I fact-checked every second-opinion claim against the code. RT30 holds, but only in the narrow case described under F-m6. RT33 asked for a check that no test still injects `interruptGrace`: `grep -rn interruptGrace scripts/ docs/spikes` prints nothing, so the claim holds and nothing is silently skipped. The test lens's three gaps (RT23 to RT25) were confirmed by my own no-op controls. Rows RT1 to RT19 are round 1's, with only their status changed.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | docs/spikes/S-2.md:60 | The top-up rerun advice cannot reach a measured fires row: verdict reads one file and fires needs 50 measured trials
- RT2 | SUGGEST | fixed | - | af-reviewer | zero-context | docs/DECISIONS.md:13 | The match-time check sees the trial own execution only if it already started; otherwise the stranger is measured as the own and never flagged
- RT3 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | docs/spikes/S-2.md:38 | Precondition 4 reads as if a starts-first stranger is always flagged; say it may read measured with the stranger latency
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/lib.mjs:259 | One message may start a second execution if the first ends before the delete, which would flag a clean trial foreign; unverified, errs toward not-measured
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:434 | With cooldown 0 a trial own execution that starts after its cleanup list falls into the next trial window; the default cooldown avoids it
- RT6 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/s2.test.mjs:1123 | Starts-first tests use a fake that lists the own execution before it starts; with a live-only list the trial is not flagged
- RT7 | SUGGEST | fixed | - | af-reviewer | lead | docs/DECISIONS.md:755 | DECISIONS says a starts-first stranger shows beside the real one; true only if the own execution started before the cleanup list
- RT8 | NOTE | fixed | - | af-reviewer | zero-context | scripts/spikes/s2/lib.mjs:417 | An errored trial that also saw a stranger leaves the rows as foreign; the log still names the failure
- RT9 | REQUEST_CHANGES | fixed | - | af-reviewer | lead | scripts/spikes/s2/measure.mjs:410 | Verified on a copy: with liveOnly the starts-first trial reads measured with the stranger start and foreignExecution unset
- RT10 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/measure.mjs:528 | An errored or interrupted trial that saw a stranger is dropped as foreign, so a real az failure no longer counts as failed
- RT11 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/spikes/S-2.md:57 | The 90 s peek wait matches the default lead 90, and the largest-lead clause covers a larger one
- RT12 | SUGGEST | fixed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:1142 | The caught-at-cleanup-too test passes with the cleanup check removed; no control isolates it
- RT13 | NOTE | fixed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:990 | The runbook tie checks a phrase present at base; only foreignTrials is new, so the rerun explanation is not tied
- RT14 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/lib.mjs:416 | A foreign trial that also errored or went unmatched is counted only in foreignTrials, so the rows hide its error
- RT15 | SUGGEST | fixed | - | af-reviewer | lead | docs/spikes/S-2.md:60 | The runbook still says an az error trial is recorded as failed, which no longer holds when the trial is foreign
- RT16 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/measure.mjs:499 | necessity: the module-level WeakMap only de-duplicates log lines; a per-trial set or cleanup-only logging would do
- RT17 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/lib.mjs:262 | Claimed no own check for an unmatched trial; the possible-own rule at line 133 excludes it and no put time returns empty
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/measure.mjs:310 | The interruptGrace seam is removed and nothing else references it
- RT19 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/spikes/s2/s2.test.mjs:1 | The fidelity member ran the s2 tests at 79 of 79 and took check.mjs and the controls from the changes log
- RT20 | SUGGEST | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:533 | The cleanup flags any unknown execution in the window, so a second execution started by the trial own message would read foreign; unverified, errs to not-measured
- RT21 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/lib.mjs:416 | An unmatched trial keeps only the first late execution as its own; two late starts before the cleanup list turn a failed trial into an unmeasured one
- RT22 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:532 | The cleanup now records early starts it alone sees, which changes earlyStartTrials; the W9 DECISIONS section does not say so
- RT23 | SUGGEST | confirmed | - | af-reviewer | test | scripts/spikes/s2/measure.mjs:437 | The line adding a trial early starts to used has no test; a no-op in its place fails nothing, verified on a scratch copy
- RT24 | SUGGEST | confirmed | - | af-reviewer | test | scripts/spikes/s2/measure.mjs:532 | The cleanup call to noteEarlyStarts has no test; a no-op in its place fails nothing, verified on a scratch copy
- RT25 | SUGGEST | confirmed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:289 | The foreignExecutions unit test does not probe the window lower edge, the put less the match slack
- RT26 | NOTE | confirmed | - | af-reviewer | test | .rpi-tracking/changes/2026-12-28/wp4-spike-s2-minors-changes.md:66 | Round 1 controls for the jobsVerdicts filter and the possible-own rule were not rerun on the reworked tree; the tests they relied on remain
- RT27 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/lib.mjs:418 | A foreign trial that errored stays in the rows as failed, a documented reading of the task that keeps an az error visible
- RT28 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/measure.mjs:415 | A starts-first stranger is caught only when the real execution started within the same listing; the runbook states the limit
- RT29 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | docs/spikes/S-2.md:57 | The 90 s step 12 wait equals the default lead and is measured from the last jobs command, so it errs on the safe side
- RT30 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/measure.mjs:505 | A foreign execution never joins used, so with cooldown near 0 it can also flag the next trial; safe side, the runbook does not say so
- RT31 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/spikes/S-2.md:38 | Precondition 4 states the residual blind spots and names the precondition as the real prevention
- RT32 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/lib.mjs:420 | A foreign trial that errored stays a failed trial, matching the runbook; failure outranks unmeasured
- RT33 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/spikes/S-2.md:57 | necessity: the interruptGrace seam is removed; no test still injects it, checked by grep, so no grace timer is silently skipped
- RT34 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/spikes/S-2.md:38 | A starts-first stranger is caught only if the trial own execution has started by the match or cleanup listing; runbook and a limit test state it
- RT35 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/spikes/s2/lib.mjs:408 | A foreign trial that also errored stays in the rows as failed, a rework-round choice recorded in the runbook and tests

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- An unmatched trial with two late starts reads unmeasured — `scripts/spikes/s2/lib.mjs:416` — Confidence: 60/100 — This needs two executions to start in the short gap between the last poll after the timeout and the cleanup list. It is rare, and it would hide a failure as not-measured, so it is the one edge that does not err to the safe side (RT21).
- The cleanup's early-start recording is not in DECISIONS — `scripts/spikes/s2/measure.mjs:532` — Confidence: 70/100 — The behaviour is correct and needed. Only the record is missing (RT22).
- A late own execution under `--cooldown 0` — `scripts/spikes/s2/measure.mjs:434` — Confidence: 55/100 — Carried from round 1 (RT5). The default cooldown of 120 s avoids it.

## Documented Deviations (not findings)

- The possible-own rule for an unmatched trial in `foreignExecutions` keeps a failed trial failed. Rationale: changes log §Additional or Deviating Changes.
- Step 3.6's log assertion takes either prefix, because each name is logged once per trial. Rationale: changes log.
- Step 3.3 uses `--cooldown 0`. Rationale: changes log.
- One more residual is named: a stranger between the put and the visible time reads as an early start. It is recorded, not changed. Rationale: changes log.
- `npm ci`, `uv sync` and `check.mjs` ran offline (D6). Rationale: changes log.
- Rework round 2 chose to keep an errored foreign trial in the rows as failed (DECISIONS item 6). The task text says "leave it out of every jobs row". This choice keeps an az error visible, and the fidelity member and both second opinions read it as the intended meaning.

## Outstanding (not findings)

- The runbook's precondition 4, step 12 and the "If a step fails" paragraph must read as one consistent instruction to an operator. This is pending human verification (changes log §Manual verification).
- Whether the 90 s wait is enough on the hosted queue is pending the hosted run.
- Whether the scaler starts a second execution for one message between the match and the delete (F-m7) is answered only by the hosted run's log.

## Validation Re-run (if performed)

- `node --test scripts/spikes/s2/s2.test.mjs` (worktree) — pass: 81 tests, 81 pass, 0 fail.
- `grep -rn interruptGrace scripts/ docs/spikes` — prints nothing.
- Controls on a scratch copy (baseline 80/1; the one failure is the hold-cap test, which needs `services/`):
  - A (`foreignExecutions` returns `[]`) — 7 new failures, as the changes log lists.
  - B (no cleanup `markForeign`) — 4 new failures, including the cleanup starts-first test.
  - C (no match-time `markForeign`) — 1 new failure: the live-only match-time test.
  - D (`&& !t?.error` removed) — 2 new failures.
  - Line 437 replaced by a no-op — 0 new failures (F-m5).
  - The cleanup `noteEarlyStarts` call removed — 0 new failures (F-m5).
  - The scratch copy is outside the worktree. Nothing in the worktree was changed.
- `node scripts/check.mjs` was not rerun here, because the D6 bounds keep its install steps off the network. The changes log's offline run (exit 0, all 18 steps ok, with the slice staged) is the evidence.

## Follow-Up Work

### Deferred from scope (planned)

- A post-match observation window or an execution-name marker, to close the starts-first and not-yet-started residuals. Source: plan §Out of Scope.
- Leaving a foreign execution's pulls out of the `pulls` denominator. Source: plan §Out of Scope.
- A `verdict` that combines several jobs results files. Source: round 1 review, barred here ("do not widen the harness").

### Discovered during review (new)

- F-m5: tests for the two defensive lines and the window's lower edge. Reason: verified by no-op controls. Severity: Minor.
- F-m6: add flagged names to `used`, or one runbook sentence. Reason: second opinion B. Severity: Minor.
- F-m7: read the hosted run's log for an `extra execution` that follows the trial's own match closely. Reason: zero-context reviewer. Severity: Minor.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
