<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-spike-s2-hosted-r4 | agent: review:wp4-spike-s2-hosted-r4 -->
# Review: Spike S-2 rework round 4 (fix the round-3 review)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp4-spike-s2-hosted-r4-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-28/wp4-spike-s2-hosted-r4-changes.md`
**Research:** `.rpi-tracking/research/2026-12-28/wp4-spike-s2-hosted-r4-research.md`
**Reviewed at commit:** b47c00b6997e3a09104ac54d77257ae81b42824c with rounds 1 to 4 staged, worktree C:/dev/af-wt/wp4-spike-s2-hosted-r4, branch run/wp4-spike-s2-hosted-r4
**Review date:** 2026-12-28

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 3

Every finding of the round-3 review is fixed, and I read each fix in the code. F-M2 (RT19): pull-allowance counts only completed pulls of a measured job, so a window of failed pulls alone reads not-measured. Item (a): a press during an az call reads interrupted and stays out of job-moment-lead, with a new test that uses the real 250 ms grace. F-m2 to F-m5 (RT20, RT24, RT25, RT32) are fixed too. The 72 harness tests pass, node infra/verify.mjs passes, and node scripts/check.mjs exits 0 with the slice staged (Validation Re-run). No major or critical finding stands. Three minors remain, each a small follow-up: a foreign execution mid-run is logged but does not void its trial (F-m1), runbook step 12's peek cannot see an invisible message (F-m2), and a stale docstring on the grace seam (F-m3). Configuration: the worktree is the external repository C:/dev/cotraining. Its CLAUDE.md gave the check command, and the platform's rpi-review skill text was read from the platform.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT13, RT17):** a foreign execution that appears mid-run is logged and stopped, but the run goes on and the trial's result stands. Evidence: `scripts/spikes/s2/measure.mjs:369-372` refuses only before trial 1. `measure.mjs:510-511` logs `extra execution in the trial window` and continues. `scripts/spikes/s2/lib.mjs:219-227` (`matchTrial`) takes the first unused execution after visible less the slack, so a foreign one that starts first is matched as the trial's own. The trial's real execution is then the one logged as extra. Confidence: 80/100.
  - Why (check 5 against the task's RT20 wording, and both second opinions, verified): the task's alternative route is "the runbook precondition says no other trigger may run and the script refuses when an unexpected execution appears". The precondition (`docs/spikes/S-2.md:38`) and the pre-run refusal are in place. The mid-run case, though, is only a log line. The runbook does not tell the operator to discard a trial that logged one. The fidelity check read the route as met, and so do I for the pre-run part, so this stays a minor.
  - Recommended action (a follow-up, not a rework round): when cleanup sees an extra execution, mark the trial (for example `foreignExecution: true`) and leave it out of the rows as an interrupted trial is. Or have the runbook say that a run whose log holds the line is rerun.
- **F-m2 (RT3):** runbook step 12 uses `az storage message peek` to confirm the queues are empty. Peek returns only visible messages. Evidence: `docs/spikes/S-2.md:57`. A put cut by Ctrl-C may store a message without an id (`measure.mjs:428`), and that message is invisible for the 90 s lead. Confidence: 80/100 that the check is incomplete. That it is hit in practice is low, because steps 10 and 11 (an app update and a redeploy) come before step 12 and take longer than 90 s.
  - Why (the zero-context reviewer's finding, verified; lowered from REQUEST_CHANGES for that ordering): step 12 is the safety net for an orphaned message. The runbook says a left message keeps starting executions.
  - Recommended action: one runbook sentence. Peek only 90 s or more after the last jobs command, or read the queue's approximate message count, which includes invisible messages (**VERIFY** the az shape).
- **F-m3 (RT9):** the `pendingInterrupt` docstring says the tests replace the grace with one event-loop turn. No test sets `deps.interruptGrace` any more: the late-press test asserts that it is unset (`s2.test.mjs:1107`). Evidence: `scripts/spikes/s2/measure.mjs:306`, `:310`. Confidence: 100/100 that it is stale. The impact is low: the comment misstates the mechanism behind item (a). Recommended action: correct the comment, or remove the unused seam.

Fixed in this round, from the round-3 review: F-M2 (RT19, with RT29 and RT31), item (a), and F-m2 to F-m5 (RT20, RT24, RT25, RT32). See Re-review of round 3's work list below.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 767, pinned always) ran; security dropped (score 0, no critical path)
Findings log: written

No member raised a BLOCK. I fact-checked each claim against the code:

- Row RT1: dismissed. After a match the poll loop breaks, so no az call is left inside the try (`measure.mjs:404-409`). `cleanupTrial` catches each of its own calls. A post-match press therefore cannot make a trial read errored.
- Row RT3: confirmed, and lowered to SUGGEST, because of the step order (F-m2). The member cited `S-2.md:127`. The step's line in the file is 57.
- Row RT4: confirmed as a NOTE (lowered from SUGGEST). `measure.mjs:721` awaits the sample before the next sleep. The runbook's "never delays a beat" (`S-2.md:51`) says more than DECISIONS RT34 ("never blocks the event loop"). This is round 3's RT3 again, kept as a NOTE.
- Row RT5: confirmed as a NOTE (lowered from SUGGEST). It fails safe to not-measured, as round 3's RT12 said.
- Row RT7: the member cited `S-2.md:138`. The phrase sits at line 68.
- Row RT8: lowered to NOTE. The burst and churn trials measured about 3.6 KB against the 13 KB bound.
- Row RT9: raised to SUGGEST, because I confirmed the docstring is stale (F-m3).
- Row RT12 and row RT18: lowered to NOTE. The grace is the route the task allowed ("e.g."), and the runbook documents its limit (`S-2.md:60`).
- Row RT13 and row RT17: confirmed (F-m1).
- Rows RT14 to RT16, RT19 and RT20: confirmed, as NOTEs.

- RT1 | NOTE | dismissed | - | af-crosscheck | fidelity | scripts/spikes/s2/measure.mjs:420 | After a match the poll loop breaks and no az call remains in the try, and cleanup catches its own calls, so no post-match press can read errored
- RT2 | NOTE | confirmed | - | af-crosscheck | fidelity | scripts/spikes/s2/measure.mjs:510 | RT20 is met by the pre-run refusal plus a log line and stop for extra executions; the or route the task allowed
- RT3 | SUGGEST | confirmed | - | af-reviewer | zero-context | docs/spikes/S-2.md:57 | Step 12 peeks the queues, and peek returns only visible messages, so a message from a cut put stays hidden for its 90 s lead; lowered, steps 10 and 11 run first
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/measure.mjs:721 | The hold awaits the replica sample before sleeping to the next beat, so a sample over 25 s delays a beat; the runbook says a slow az never does
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/lib.mjs:302 | A pull counts toward a job only when JobName_s is set; a job named only in ContainerAppName_s reads not-measured, which fails safe
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | scripts/spikes/s2/lib.mjs:530 | Pulls of executions outside the results files (stopped extras, post-interrupt starts) inflate pulls per execution; DECISIONS 14 records the residual
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | docs/spikes/S-2.md:68 | A garbled phrase, an early start, What is VERIFY, and step 8 is one very long sentence
- RT8 | NOTE | confirmed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:888 | RAW_TRIAL_KB is asserted only as a 50-trial average; the cap tests do not assert a capped trial stays under it, about 3.6 KB today
- RT9 | SUGGEST | confirmed | - | af-reviewer | test | scripts/spikes/s2/measure.mjs:306 | The pendingInterrupt docstring says the tests replace the grace with one loop turn, but no test sets interruptGrace any more; stale comment, unused seam
- RT10 | NOTE | confirmed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:951 | The pre-run refusal test covers a Running execution only; no test pins that a Processing execution refuses too
- RT11 | NOTE | confirmed | - | af-reviewer | test | scripts/spikes/s2/s2.test.mjs:1074 | No test pins the documented late-press outcome, a press after the grace reading failed; only presses inside the grace are tested
- RT12 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/measure.mjs:419 | The interrupt fix rests on a fixed 250 ms grace; a later press reads failed; the task allowed it and the runbook documents the limit
- RT13 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/measure.mjs:369 | RT20 refuses only before trial 1; a foreign execution mid-run is logged and stopped, but may be matched as the trial own and the trial still counts
- RT14 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/lib.mjs:264 | FAILED_PULL is tested before PULLED, so a line with error or failed in an image name reads failed; it only lowers pulls and fails closed
- RT15 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/lib.mjs:530 | RT19 holds: only pulled rows of a measured job count, and failed or started rows alone give not-measured, never pass
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | scripts/spikes/s2/s2.test.mjs:1075 | A press during a cleanup az call is not tested; that path logs and continues, so the risk is low
- RT17 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/measure.mjs:369 | RT20 is met only by a refusal before trial 1; a trigger that starts mid-run is still matched or stopped as the trial own, and only the runbook forbids it
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/measure.mjs:419 | A real az error with a press inside the grace reads interrupted, not failed; documented, and the error text is logged, not kept on the trial
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/lib.mjs:264 | A line holding both a success and a failure word reads failed; the safe direction, never a false pass
- RT20 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | scripts/spikes/s2/lib.mjs:539 | The pull-time row reads report-only with samples 0 when only failed or started rows exist; consistent with the allowance row reading not-measured

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- That a real Ctrl-C reaches the listener within 250 ms on Windows with `cmd /c az` — `scripts/spikes/s2/measure.mjs:419` — Confidence: 70/100. It cannot be verified offline. It is VERIFY on the first hosted run, and the runbook says how to read a miss.
- That the kubelet's pull wording on ContainerAppSystemLogs matches `Pulling image`, `Successfully pulled image` and `Failed to pull image` — `scripts/spikes/s2/lib.mjs:264` — Confidence: 75/100. This is unchanged from round 3. It is VERIFY on the first hosted run.

## Documented Deviations (not findings)

- `fakeAz` `throwListOnce` throws on the first list after a put. Rationale: the new pre-run list would otherwise refuse the run before the trial the test targets (changes log §Additional or Deviating Changes).
- `runningBefore` adds a separate synthetic Running execution, and `foreign` starts 40 s after visible. Rationale: `history` defaults to 0, and at 20 s the foreign execution would have been matched.
- The churn test asserts a range for `kept + droppedLists`. Rationale: the first polls precede the churned execution's start.
- There is an extra control, N5-9 (the extra-execution log removed), and an extra VERIFY pull-wording sentence in the runbook.
- Item (a) adds only a test this round, because round 3's code already fixed it. DECISIONS 17 records this and why async az was not chosen.

## Outstanding (not findings)

- The manual criteria in the changes log are pending human verification:
  - the kubelet pull shape on a real workspace
  - a real Ctrl-C during `cmd /c az` reaching the listener within 250 ms
  - the runbook passages read beside the code
  - DECISIONS item 17

  I read the text items, and they are present as described. David certifies them.
- The `websockets` dependency (runbook precondition 5) is still deferred and is David's decision.
- The negative controls (rows 1 to 48 of the changes log) rest on the implementer's run. I did not rerun them. I did rerun the tests they target, and those pass on the clean tree.

## Validation Re-run (if performed)

- `node --test scripts/spikes/s2/s2.test.mjs`: pass, 72 of 72.
- `node infra/verify.mjs`: pass, "all checks ok".
- `git diff --name-only`: empty, so everything is staged. `git diff --cached --stat b47c00b -- apps packages`: empty.
- `node scripts/check.mjs` with the slice staged: pass, exit 0, "check: all 18 steps ok (--fast)". It ran secret scan, scripts test, infra verify self-test and "spike S-2 flag ok (0 problem(s))", ruff, mypy, pytest (1655 passed, 208 skipped, no ct_owner error), contracts, mobile test (1352 of 1352) and the web steps.

## Follow-Up Work

### Deferred from scope (planned)

- Running every az call asynchronously, reading az's interrupt exit shape, a trial marker in the execution name, and matching pulls to trials by execution name. Source: plan §Out of Scope.

### Discovered during review (new)

- F-m1, F-m2 and F-m3 above, which can be done in one small follow-up or at landing. Reason: the RT20 mid-run case, the step-12 peek, and the stale docstring. Severity: minor.
- The runbook's "never delays a beat" sentence (RT4), and the NOTE rows RT5 to RT8, RT10, RT11, RT14, RT16, RT18 to RT20. Reason: they make the hosted run more robust and the runbook more precise. Severity: note.

## Re-review of round 3's work list

- F-M2 (RT19), fixed. In `lib.mjs:531-534`, `pulls` counts only `pulled` rows of measured jobs. `startedPulls` and `failedPulls` are reported on the allowance row (`lib.mjs:564-571`). `noJobPulls = pulls === 0` makes a window of failed or started rows alone read not-measured, with a note naming both counts. Failed rows are kept (`parsePullRows`, `lib.mjs:294-316`), so `unparsed` is reachable, and the docstring says so. Tests cover the real shape (Pulling then Failed), the failed-alone control and a retry that counts once. Control N5-1 fails as it should.
- Item (a), fixed. The catch at `measure.mjs:415-427` awaits the real 250 ms grace before it classifies an az failure. The new test (`s2.test.mjs:1074-1112`) presses 100 ms after a list or a put returned 130, with no `interruptGrace` override. The trial reads interrupted, carries no error and is left out of job-moment-lead.
- F-m2 (RT20), fixed by the task's alternative route: precondition 4 (`S-2.md:38`), the pre-run refusal (`measure.mjs:369-372`), and the extra-execution log (`measure.mjs:508-511`). The mid-run residual is F-m1.
- F-m3 (RT24), fixed: the burst and churn tests reach both caps, and controls N5-3 and N5-4 fail.
- F-m4 (RT25), fixed: `RAW_TRIAL_KB` and `RAW_BOUND_KB` are exported (`measure.mjs:86-87`), the size test uses them, and a test ties the runbook's figures to them.
- F-m5 (RT32), fixed: `S-2.md:60` states the grace, how a late press reads and how to tell the two apart, and a test ties it to `INTERRUPT_GRACE_MS`.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
