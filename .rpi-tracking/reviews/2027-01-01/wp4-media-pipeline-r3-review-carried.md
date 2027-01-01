<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-media-pipeline-r3 | agent: review:wp4-media-pipeline-r3 -->
# Review: wp4-media-pipeline round 3 (integration onto main bf2f5fb)

**Related plan:** `.rpi-tracking/plans/2027-01-01/wp4-media-pipeline-r3-plan.md`
**Changes log:** `.rpi-tracking/changes/2027-01-01/wp4-media-pipeline-r3-changes.md`
**Research:** `.rpi-tracking/research/2027-01-01/wp4-media-pipeline-r3-research.md`
**Reviewed at commit:** bf2f5fb155e175d86f4df7d232216b2a221f3a16 (worktree C:/dev/af-wt/wp4-media-pipeline-r3, branch run/wp4-media-pipeline-r3, the slice and rework 2 staged on top)
**Review date:** 2027-01-01

## Overall Status

⚠️ Needs Rework

- Critical: 0
- Major: 1
- Minor: 2

This is review round 2. Rework 2 fixed every finding from round 1. `WarmMedia` now runs off each moment's await path, the pass settles the run by its deadline, a run that leaves work behind re-wakes the media job, the credential reads the injected environment, and the probe's status table has `expired`. `node scripts/check.mjs` exits 0 on the re-run, and the targeted suites pass. No conflict marker is left.

One Major is still open, and it is a small test gap. No probe test pins the probe's lower time bound, `uploaded_at >= fire_at` (`captures.py:35`). If that bound were deleted, an earlier moment's pair would count for a later moment with no capture, and a real miss would go unrecorded. That is the failure RT2 exists to prevent, seen from the other side, and every current probe test would still pass. The fix is one or two test cases in `tests/db/test_capture_probe.py`, plus a negative control.

Repository rules: the worktree's `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` and `infra/AGENTS.md` apply. Skill text: rpi-review v1.0.8 | 1e94c1dec59a (the platform's `.claude/skills/rpi-review/SKILL.md`) and rpi-conventions v1.1.13 | 67c025802547 (the platform copy and the preloaded copy carry the same header). Both match `SKILLS.lock.json`. The Agent tool was not available, so every check ran in this context.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below. Round 1's F-M1, F-M2 and F-m1 to F-m3 are fixed and were verified this round (see Re-review 1).

### Critical

None. Every plan step and every Rework 2 row is `[x]` in the changes log's `## Plan step status`, each with a matching file. Validation ran and passed, and this review re-ran it (below).

### Major

- **F-M3 (RT30):** The probe's lower time bound is untested. Evidence: `services/api/tests/db/test_capture_probe.py:160-166` and `services/api/cotraining/adapters/db/captures.py:35`. Confidence: 90/100
  - Why (check 4, validation coverage, the test lens): `test_the_next_moments_pair_does_not_count_for_this_one` puts the pair after the second moment and probes the first one, so only the upper bound (`:36`) stops it. The half-open test (`:119-127`) puts the front before `fire_at` and the back at the span's end, so the upper bound already fails the back and the lower bound is never decisive. The status, one-side and other-session cases all sit inside the span. If `AND s.uploaded_at >= m.fire_at` were deleted, every probe test would still pass. A session's second moment would then find the first moment's pair and read captured, and its `moment_missed` would not be written. That breaks the docstring's "two moments of one session never share a snap" (`captures.py:12-13`) in the direction the tests leave open.
  - Recommended action: `/rpi-implement`. Add a case with the first moment's pair inside the first span, then assert that the second moment is not captured and the first one is. Record a negative control: delete the lower bound, show the new case fail, and restore it with `git checkout --`, or with a reversed edit checked by a hash. Fold in F-m4 while in this file.

### Minor

- **F-m4 (RT31):** The half-open boundary test moves both sides at once. Evidence: `services/api/tests/db/test_capture_probe.py:119-127`. The first half puts the front before `fire_at` and the back at `fire_at + SPAN` together, so making the end inclusive (`<=` at `captures.py:36`) still reads False. Split it so each half keeps one side inside and moves only the other. Confidence: 85/100
- **F-m5 (RT46):** necessity: `_count` duck-types the report. Evidence: `services/api/cotraining/app/snaps/warm.py:51` and `:58-60`. `MediaRun.run_once` is typed `-> object`, so `_count` accepts either an int or a tuple by `getattr`. `MediaReport` is fixed, with `retried: int` and `errors: tuple[str, ...]` (`processor.py:65-70`). Typing the Protocol as `-> MediaReport` would drop that branch. This is an option, not a verdict. Confidence: 80/100

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, implementer opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test picked (score 0, pinned always); security dropped (no critical path)
Findings log: written

Lead verification, round 2. No member raised a BLOCK. I checked each new claim against the code. RT30 holds: I traced every probe test against the two bounds (`captures.py:35-36`), and none fails with the lower bound gone. RT31 holds for the same reason. RT25 is dismissed, as RT8 was: the domain records that a processing failure is not a missed capture (`domain/snaps.py:170-175`), and the cited line (`:1040`) does not exist in that 195-line file. RT45 is dismissed: the pass loop catches a failed re-read (`service.py:426-430`), and the gather returns exceptions rather than raising them (`:446`), so no realistic fault skips the settle. At process exit, `asyncio.run` cancels any task left, and the claim lease covers its snaps. RT37 keeps RT16's deferral, because unifying the token paths needs S-2's hosted VERIFY of the doorbell. RT38 is deferred as a contract change: binding `snaps.moment_id` needs a grants revision, which is David's. I downgraded RT46 from REQUEST_CHANGES to SUGGEST, because a necessity finding is an option. The fidelity verdict (aligned) holds for the task's list, and RT30 is a test-coverage gap it did not check.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/snaps/warm.py:47 | The task holding the warm lock awaits a whole run_once inside MomentService keep-warm, which can delay the window-closed give-up and overrun the pass deadline margin
- RT2 | REQUEST_CHANGES | fixed | - | af-reviewer | test | services/api/cotraining/app/snaps/warm.py:52 | WarmMedia awaits a full MediaProcessor run_once inline in the moment loop, and no test covers a slow run against the pass deadline, window give-up or probe time
- RT3 | NOTE | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/snaps/warm.py:50 | WarmMedia.process awaits a full run_once inline in the moment wait loop, so a long batch can delay the probe and the missed record past the window
- RT4 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/snaps/warm.py:52 | A warm run may release a snap for retry or die mid-snap, and WarmMedia posts no delayed wake, so the snap waits for an unrelated upload
- RT5 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/adapters/azure/config.py:48 | credential reads AZURE_CLIENT_ID from the process environment while storage takes the account from the injected environment
- RT6 | SUGGEST | fixed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/azure/config.py:48 | credential ignores an injected environment, so a non-process environment maps the account name but not the identity client id
- RT7 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/composition.py:170 | storage takes the account from the passed environment but the credential reads the client id from the process one; pass the environment through
- RT8 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/cotraining/domain/snaps.py:175 | Captured statuses include failed, so a non-JPEG pair still counts as captured; dismissed because the domain records that a processing fault is not a missed capture
- RT9 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/tests/app/test_warm_media.py:1 | The tests cover WarmMedia alone; none drives MomentService with a slow or retry-releasing warm run
- RT10 | NOTE | fixed | - | af-reviewer | test | services/api/tests/app/test_warm_media.py:25 | The fake run returns at once unless held, so the single-flight tests never show a held run delaying the owning moment loop
- RT11 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/db/test_capture_probe.py:137 | The database status table leaves out the expired status, which the domain test lists as not captured; one more row pins the real query
- RT12 | NOTE | confirmed | - | af-reviewer | test | scripts/check.mjs:150 | The fast check skips tests/db without the compose postgres, so the probe cases ran only by hand on a throwaway local server
- RT13 | NOTE | confirmed | - | af-reviewer | test | services/api/cotraining/domain/snaps.py:191 | capture_span is checked as arithmetic only; no test ties it to trigger lateness in the service
- RT14 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/app/test_snap_commands.py:357 | The collision test pins only that no snap event maps to a live signal; that the media path writes no outbox row is not pinned
- RT15 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/db/test_capture_probe.py:60 | The probe tests seed snaps as the superuser with a chosen upload time, not through SnapService complete
- RT16 | SUGGEST | deferred | deploy-step | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/azure/__init__.py:14 | The package keeps two queue token paths and defers unifying them until S-2 verifies the doorbell; the choice is recorded
- RT17 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/captures.py:32 | The probe binds a snap to a moment by upload time because snaps.moment_id is never written; documented, span tested against the gap
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/snaps/warm.py:53 | WarmMedia swallows every exception and logs the class only, so a persistent storage fault shows only as repeated log lines
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/composition.py:596 | The moment pass builds a storage credential beside the queue doorbell token path, two credential setups in one container
- RT20 | REQUEST_CHANGES | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/captures.py:32 | Front and back from different users could read as captured; dismissed because an upload intent requires the caller own the session
- RT21 | NOTE | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/composition.py:182 | necessity: storage always builds AzureQueueWakeup although the moment pass never uses it; the F-M2 fix would use it
- RT22 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/adapters/db/captures.py:9 | The probe binds snaps to a moment by a time rule, a documented follow-up needing a grants revision
- RT23 | NOTE | confirmed | - | af-crosscheck | fidelity | .rpi-tracking/changes/2027-01-01/wp4-media-pipeline-r3-changes.md:1 | Manual checks are pending human verification: the doc reading order, the RT1 wording and the hosted warm path
- RT24 | NOTE | confirmed | - | af-reviewer | lead | services/api/cotraining/adapters/azure/blobs.py:53 | The blob client uses the SDK default timeouts and retries and the warm run has no budget, which is what lets F-M1 run long
- RT25 | SUGGEST | dismissed | - | af-reviewer | zero-context | services/api/cotraining/domain/snaps.py:1040 | Captured statuses include failed, so content the media job refused still avoids moment_missed; dismissed as RT8, the domain rule is that a processing fault is not a miss
- RT26 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/snaps/warm.py:853 | Delayed re-wakes rely on message visibility; if the media-jobs scale rule counts invisible messages, executions start early and claim nothing
- RT27 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/snaps/warm.py:837 | Cancelling a warm run awaiting a database call can drop the connection mid-statement; the lease recovers the snap, and no test covers it
- RT28 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/db/captures.py:30 | The probe uses the upload time of the complete call, so a client that completes after the span reads as missed; documented interim rule
- RT29 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/adapters/azure/queue.py:280 | drain reads at most 32 messages per call, so a larger backlog keeps starting executions until later drains clear it
- RT30 | REQUEST_CHANGES | confirmed | - | af-reviewer | test | services/api/tests/db/test_capture_probe.py:160 | No probe test pins the lower time bound, so deleting it lets an earlier moment's pair count for a later one and every probe test still passes
- RT31 | SUGGEST | confirmed | - | af-reviewer | test | services/api/tests/db/test_capture_probe.py:122 | The boundary test moves both sides outside the span at once, so an inclusive span end still reads not captured; split it per side
- RT32 | NOTE | confirmed | - | af-reviewer | test | services/api/cotraining/adapters/db/captures.py:30 | Negative controls cover the probe wiring and the warm path but not the probe SQL time rule itself
- RT33 | NOTE | confirmed | - | af-reviewer | test | services/api/tests/domain/test_snaps.py:195 | The span below min-gap invariant is asserted only at the default settings; no validator guards an overridden min gap
- RT34 | NOTE | confirmed | - | af-reviewer | test | - | The fast check skips tests/db without the compose postgres; the probe and database suites ran on throwaway local servers only
- RT35 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/adapters/azure/queue.py:1 | Two named token paths remain, standard-library REST for the doorbell and the SDK credential for blobs and wake-up, until S-2 verifies the doorbell
- RT36 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/adapters/db/captures.py:10 | The probe binds snaps to moments by a time rule because moment_id is never written; the grants revision follow-up is named
- RT37 | SUGGEST | deferred | deploy-step | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/azure/__init__.py:16 | One token path where feasible is deferred to S-2; the follow-up is documented but names no slice or owner
- RT38 | SUGGEST | deferred | contract-change | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/captures.py:14 | Two unrelated uploads of one session inside the span could make a missed moment read captured; binding moment_id needs a grants revision
- RT39 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/composition.py:596 | The moment pass builds a storage credential beside the doorbell token path; the moment container gets the account through the tick env
- RT40 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/snaps/warm.py:104 | A thread call already running cannot be cancelled by settle, so the replica timeout still bounds it; documented
- RT41 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/moment/service.py:446 | settle runs after the gather and is guarded, so a settle fault cannot lose the moment outcomes
- RT42 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/captures.py:30 | The probe reads snap_moments and snaps as ct_jobs, which revisions 0015 and 0016 already grant, so no migration is needed
- RT43 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/azure/queue.py:14 | The doorbell and the media wake-up keep two queue token paths; deferred to a named S-2 follow-up, both queues whole
- RT44 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/captures.py:14 | A same-session pair uploaded in the span counts even if it did not answer the moment; documented known limit
- RT45 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/moment/service.py:447 | A raise earlier in the pass loop would skip settle; dismissed because the loop catches re-read faults and the gather returns exceptions
- RT46 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/snaps/warm.py:50 | necessity: _count duck-types an int or tuple report field; typing the run Protocol as returning MediaReport would drop the branch

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The warm run's Pillow memory in a job sized for waiting. Evidence: `services/api/cotraining/composition.py:596-603`. Confidence: 60/100. The plan's Risks section names it, and only a hosted run shows it.
- A late trigger leaves part of a pair outside the span. Evidence: `services/api/cotraining/domain/snaps.py:191` (RT13). Confidence: 55/100. The span covers the worst lateness, because it is catch-up + ack + window + grace from `fire_at`.
- The media-jobs scale rule may count delayed (invisible) messages (RT26). Evidence: `services/api/cotraining/app/snaps/warm.py:127-129`. Confidence: 55/100. The media job's own delayed re-wake from round 1 shares the same behaviour. Each such execution finds nothing to claim and stops, which costs executions, not correctness.

## Documented Deviations (not findings)

- `config.storage_account`, `config.credential` and `composition.storage` take an optional `environ`. Rationale: one environment decides the account and the identity (changes log, Additional or Deviating Changes; Rework 2 F-m1).
- `domain.snaps.CAPTURED_STATUSES` sits beside `capture_span`. Rationale: the status set is a domain rule.
- `infra/verify.mjs` dropped four self-test rows and recomputed one. Rationale: they no longer apply to the merged template, and the other side's rows still cover each behaviour.
- The slice's D6 bullet in `services/api/AGENTS.md` was folded into main's. Rationale: otherwise D12 is stated twice.
- `var vaultSecretRefs` was removed from `infra/main.bicep`. Rationale: Bicep's `no-unused-vars` warning fails `verify.mjs`. No deployed property changes.
- Rework 2: the `WarmProcessor` port (main's) gained `settle(until)`, and `RecordingWarm` and `NoWarmProcessing` gained a no-op. Rationale: only the pass knows its deadline, and only the adapter owns the run.
- Rework 2: the held-run `MomentPass` test runs with no wake-up. Rationale: the virtual clock cannot wait on a real thread. The re-wake after an abandon is pinned in `test_warm_media.py:152`.
- Throwaway local Postgres servers on 127.0.0.1:4791 and 4792 ran for `tests/db`, with synthetic data only, and were removed afterwards.

## Outstanding (not findings)

- Manual: DECISIONS and DEPLOY read in order. Pending human verification (changes log, Manual verification).
- Manual: the RT1 decision reads as a decision. Pending human verification.
- Manual: the hosted warm path, with real storage and a real pair, including a warm re-wake on `media-jobs`. Pending the next hosted run (S-2 VERIFY).
- Carried from round 2 and David's to decide: the F-m1 residual, the best-effort second erase, and the item 18 hosted checks.

## Validation Re-run (if performed)

- `git -C C:/dev/af-wt/wp4-media-pipeline-r3 grep -n -e '^<<<<<<< ' -e '^>>>>>>> ' -e '^=======$'`: pass (no output).
- `uv run pytest -q tests/app/test_warm_media.py tests/app/test_moment_service.py tests/test_composition.py tests/domain/test_snaps.py tests/test_settings.py tests/test_azure_queue.py tests/azure` (services/api): pass, with no failure.
- `node scripts/check.mjs` (in the worktree, slice staged): pass. It exited 0 with "all 18 steps ok (--fast)" on the first run, with no retry, and left no tracked file changed.
- `tests/db/test_capture_probe.py`: not re-run. The compose Postgres was not started, because David's deploy session may use project `cotraining`. The changes log records 14 passing cases on a throwaway server (RT12, RT34). F-M3 comes from reading the test cases against the SQL, not from a test run.

## Re-review 1

Round 1 of this review found 2 Major and 3 Minor. Rework 2 addressed all of them, and this round checked each fix against the code:

- F-M1 (RT1, RT2, RT3): fixed. `WarmMedia.process` starts `_run` with `asyncio.ensure_future` and returns at once (`warm.py:92-96`). `settle` waits on the injected clock and abandons the run at `until` (`:98-118`). `MomentPass.run_once` calls `settle(deadline)` after the gather (`service.py:447`). `test_a_held_warm_run_neither_delays_the_window_nor_outlives_the_pass` (`test_moment_service.py:1052`) pins the window give-up, the probe time, the missed record and the deadline. The changes log records a negative control (the inline await restored makes the test fail).
- F-M2 (RT4, RT21): fixed. A run with `errors` re-wakes after the lease, a run with `retried` re-wakes after the backoff, and an abandoned run re-wakes after the lease (`warm.py:118`, `:126-129`). Composition passes `media.wakeup` (`composition.py:602`). Tests: `test_warm_media.py:152`, `:187`, `:197`, `:206` and `:216`.
- F-m1 (RT5, RT6, RT7): fixed. `credential(environ)` is at `config.py:46-52`, and `storage()` passes it (`composition.py:167`).
- F-m2 (RT9, RT10): fixed by the held-run test above.
- F-m3 (RT11): fixed. `(SnapStatus.EXPIRED, False)` is at `test_capture_probe.py:146`.

Round 2 found one new Major (F-M3, RT30) and two new Minors (F-m4, F-m5).

### Re-review 1 status

⚠️ Needs Rework

## Failure analysis

- Round 1: the warm path this round added blocked the moment that held the lock, with no time bound (F-M1), and a run that left a snap behind got no re-wake (F-M2). Both were runtime defects in `app/snaps/warm.py`.
- Round 2: the round-1 defects are fixed. What remains is a coverage gap in `tests/db/test_capture_probe.py`: no test makes the probe's lower time bound decisive (F-M3).
- The causes differ. They are different files and different kinds of defect: round 1 was the warm path's behaviour, and round 2 is the probe's test cases. The open work is test-only and stays inside the diff.

## Follow-Up Work

### Deferred from scope (planned)

- Bind `snaps.moment_id` to replace the probe's time rule (a grants revision, David's; RT38). Source: plan §Out of Scope.
- One queue token path after S-2's hosted VERIFY (RT16, RT37). Source: plan §Out of Scope.

### Discovered during review (new)

- A test that the media path writes no outbox row (RT14). Reason: the collision claim rests on the changes log. Severity: note.
- A round-trip test from `SnapService.complete` to the probe's `uploaded_at` (RT15). Reason: the probe tests seed rows directly. Severity: note.
- A settings validator, or a test at non-default values, for capture span below the minimum gap (RT33). Reason: the probe's time rule is exact only while it holds. Severity: note.

## Iteration Path

- ⚠️ Needs Rework, critical/major findings concentrated in one phase → `/clear`, then `/rpi-implement wp4-media-pipeline-r3` (it reads this review log as its work list).
