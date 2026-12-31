<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp4-moment-job-r1 | agent: review:wp4-moment-job-r1 -->
# Review: wp4-moment-job-r1 (rework round 1 of the moment job, E4-5; W15f)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-moment-job-r1-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-31/wp4-moment-job-r1-changes.md`
**Research:** `.rpi-tracking/research/2026-12-31/wp4-moment-job-r1-research.md`
**Reviewed at commit:** e316212a355a1cd0230157395972a2a2e240cd0d with round 0, round 1 and the round-2 rework staged (worktree C:/dev/af-wt/wp4-moment-job-r1, branch run/wp4-moment-job-r1)
**Review date:** 2026-12-31

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 4

This is the second review round (STAGE-INPUT round 2). The rework closes both Majors and all five Minors of the first round, and the lead verified each fix in the code and its test (see Re-review 1). The team found no BLOCK and no REQUEST_CHANGES on the reworked tree. Four new Minors are confirmed. None of them loses a moment or sends a push after its window, so they go to follow-up work rather than a third round.

Skill texts loaded: rpi-review 1.0.8 | 1e94c1dec59a (platform `.claude/skills/rpi-review/SKILL.md`, equal to SKILLS.lock.json) and rpi-conventions 1.1.13 | 67c025802547 (the project copy and the preloaded personal copy carry the same header, equal to the lock). The rules applied to the changed files are the worktree's CLAUDE.md, AGENTS.md and services/api/AGENTS.md.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None. Every plan step and every round-2 rework item has an `[x]` row in the changes log's Plan step status, and validation ran and passed (see Validation Re-run).

### Major

None. The round-1 Majors are fixed (Re-review 1).

### Minor

- **F-m1 (RT28):** When every read fails, a pass exits 0. Evidence: `services/api/cotraining/jobs/moment.py:51`. Confidence: 85/100. The round-2 guard means `run_once` no longer raises on a read. A pass where every read fails during a database outage now exits 0 and only names the failures in its report line. The `except` comment ("the read failed") is stale. Cheap fix: exit non-zero when a report has failures and no due moments, or correct the comment.
- **F-m2 (RT29):** A late-admitted moment's push is given up at the pass deadline while its window is still open. Evidence: `services/api/cotraining/app/moment/service.py:216`. Confidence: 85/100. `closes` is the earlier of the window end and the deadline. A retryable first send is therefore cancelled as `window_closed` before the window really closes. The payload's `expires_at` already stops a send after the window, so the row could be given up at the window's end. This is round 1's RT6 note, now raised as a Minor.
- **F-m3 (RT31, RT32):** Two branches of the failure guards have no test: a failing relay `due_moments` read (`service.py:467`; only a failing wake is tested) and a failing `give_up` (`service.py:212`; only a failing `drain_once` is tested). Confidence: 80/100. The same `except` covers both, so the risk is low. One parametrised case each would pin them.
- **F-m4 (RT36):** An ended session's moment keeps the tick ringing. Evidence: `services/api/cotraining/adapters/db/moment_jobs.py:38`. Confidence: 80/100. The due and any-due reads do not filter on `ended_at`. Until the moment ages out of the window (catch-up 90 s plus horizon 360 s), each tick ring starts an execution that skips it and lingers for 30 s. The cost is bounded at about two empty executions per moment. The behaviour comes from round 0 (DECISIONS item 4 keeps the moment `scheduled`), and round 2's catch-up raise widens it by 30 s. The relay is already safe (RT13 fix). Cheap fix: add `s.ended_at IS NULL` to the any-due read the tick uses.

## Re-review 1

Round 1 (the first review of this slice, the log's earlier content) was Needs Rework with two Majors and five Minors. The lead checked each fix in the code and its test:

- **F-M1 (RT1, RT2, RT12, RT20), fixed.** The re-read in the rolling loop is guarded (`service.py:413-417`): the class name goes to `failures`, the read counts as empty, and the loop keeps going, then gathers and relays. `test_a_failed_reread_mid_pass_keeps_the_moments_in_flight` (`test_moment_service.py:866`) fails reads 2 and 3 while a moment waits for its fire time. It asserts the trigger, the missed record, the report's two class names and that reading continued. Negative control r2-b is recorded.
- **F-M2 (RT9, RT10, RT11), fixed.** `moment_late_catchup_seconds` is now 90 (`settings.py:112`). `test_moment_pass_timing_relations` asserts that ack + reread + poll + start budget < catch-up, so 75 < 90 (`test_settings.py:286-289`, with the poll read from the Bicep). `FakeScaler` takes a start delay (`test_moment_service.py:522-539`), and the overlap test is parametrised at 0 and at the full 60 s budget (`:598`). Negative control r2-a (catch-up 60) loses moment C. DECISIONS item 2 now gives the same numbers, and item 3 gives 90.
- **F-m1 (RT3), fixed.** The relay excludes only `handled` moments, meaning those whose task returned an outcome (`service.py:434-442`). The test is at `:891`.
- **F-m2 (RT4), fixed.** `_bookkeep` wraps the drain and both `give_up` calls (`service.py:212-219`, `:230-237`). The test is at `:920`.
- **F-m3 (RT13), fixed.** `test_an_ended_session_moment_starts_exactly_one_execution` (`:942`) asserts one execution and one ring.
- **F-m4 (RT14), fixed.** `_types_of` filters by the moment's id (`:583`, used at `:714`).
- **F-m5 (RT22), fixed.** DECISIONS item 2 names the relayed moment as an expected AC-4.7 outlier, and the overlap test asserts its lateness against the start delay (`:650`).

### Re-review 1 status

✅ Complete

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, other tier than the implementer; implementer tier opus (assumed))
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 0, pinned always) ran; security dropped (no critical path)
Findings log: written

Round 2. The first-round rows RT1 to RT27 keep their fields, and the lead changed only their status: the twelve rows whose fixes are verified above now read fixed. The new rows start at RT28.

Fact-checks:

- No member raised a BLOCK.
- Second opinion B's necessity claim (RT38) is dismissed. The `MomentPass.wake` property has a reader: `tests/test_composition.py:242-247` asserts the relay wiring through it.
- Second opinion A's claim that the ended-session moment keeps the tick ringing (RT36) is confirmed against `_FROM_DUE` (`moment_jobs.py:34-40`, no `ended_at` term) and the tick's any-due read.
- Second opinion A's linger-against-TTL claim (RT35) holds as a note. A message put at ring time expires 30 s later. The execution it starts lingers 30 s after its own start, so it ends after the message has expired and cannot chain.
- The fidelity member's note that check.mjs was unverified (RT42) is answered. The changes log records check.mjs exit 0 for round 2 on the first run (2694 passed), and the lead re-ran the moment suites, 293 passed.

Citations adjusted:

- Row RT28 cites `jobs/moment.py:51`, because the file has 63 lines and the reviewer gave line 521.
- Row RT30 cites `S-2.md:53`, the step 5b line, where the reviewer gave line 69, a line about replicas.
- Row RT36 cites `moment_jobs.py:38`, the WHERE clause, where the reviewer gave line 44.

- RT1 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/moment/service.py:403 | A failed due_moments re-read mid-pass escapes run_once; running moment tasks are cancelled when asyncio.run closes, so fired ones lose window close and missed record and no relay rings
- RT2 | REQUEST_CHANGES | fixed | - | af-reviewer | zero-context | services/api/tests/app/test_moment_service.py:589 | No test makes the store raise on a later re-read while moment tasks run; the failure tests cover only a task exception and a relay exception
- RT3 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/moment/service.py:449 | The relay skips every taken moment, including one whose task failed before its trigger wrote the outbox row, so that moment stays due with nothing ringing for it
- RT4 | SUGGEST | fixed | - | af-reviewer | zero-context | services/api/cotraining/app/moment/service.py:214 | A transient error in drain_once or in either give_up after the trigger commits ends the task, so moment_missed is never written for a fired moment
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/moment/service.py:221 | CUT moments admitted in the last 185 s of a pass never get moment_missed; documented in DECISIONS item 10
- RT6 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/moment/service.py:222 | On the CUT path the row is given up at the deadline while the window is still open; the payload expiry would already cover it, so a retryable failure loses its retry early
- RT7 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/jobs/moment.py:59 | build_moment_pass runs outside any try in main, so a config error ends the job with an unguarded traceback instead of the class-name line
- RT8 | NOTE | confirmed | - | af-reviewer | zero-context | services/api/cotraining/settings.py:117 | The relay handoff relies on the scaler seeing a 30 s TTL message after the execution ends; UNVERIFIED until S-2 step 5b
- RT9 | REQUEST_CHANGES | fixed | - | af-reviewer | test | services/api/tests/test_settings.py:284 | The handoff relation leaves out the start latency; under the 60 s start budget a relayed moment can age past the 60 s catch-up and be lost silently
- RT10 | REQUEST_CHANGES | fixed | - | af-reviewer | test | services/api/tests/app/test_moment_service.py:558 | FakeScaler starts an execution at the poll with zero start latency, so the overlap test cannot catch a relayed moment that ages past catch-up
- RT11 | REQUEST_CHANGES | fixed | - | af-reviewer | test | docs/DECISIONS.md:1160 | Item 2 says the relayed moment is late by at most 35 s plus the start latency, below catch-up, and calls this asserted; the test asserts it with the poll only
- RT12 | REQUEST_CHANGES | fixed | - | af-reviewer | test | services/api/cotraining/app/moment/service.py:403 | The rolling loop makes about 114 reads per execution with no guard and no test; one transient read failure drops every in-flight moment, the same defect as RT1
- RT13 | SUGGEST | fixed | - | af-reviewer | test | services/api/cotraining/app/moment/service.py:449 | Deviation 1, relaying only for untaken moments, has no test that runs FakeScaler with an ended-session moment and asserts exactly one execution
- RT14 | SUGGEST | fixed | - | af-reviewer | test | services/api/tests/app/test_moment_service.py:699 | The no-missed-record check for the cut moment reads only the last event; filter by the tail moment id so it does not depend on event order
- RT15 | NOTE | confirmed | - | af-reviewer | test | services/api/cotraining/app/outbox.py:212 | expires_at is tested only on the in-memory outbox; no tests/db case round-trips it through the JSONB payload and the SQL drain claim
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/moment/service.py:451 | The relay depends on a message put while an execution runs still being seen after it ends; S-2 does not show it, step 5b must count executions per ring
- RT17 | NOTE | dismissed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/moment/service.py:395 | Claimed a late-started execution can end without noticing the moment its ring was for; its first read window moves with its start and still covers the moment
- RT18 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/composition.py:471 | With any WAKE_ENV variable missing the relay is silently None; a log line when the relay is off in a hosted run would make that visible
- RT19 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/outbox.py:330 | The drain expiry check sits before the quiet-hours hold, covers any owner and fails closed on an unreadable or naive expiry; matches F-M1
- RT20 | REQUEST_CHANGES | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/moment/service.py:403 | An exception from due_moments in the rolling loop orphans every in-flight task; catch it, name it by class, keep looping and still gather, the same defect as RT1
- RT21 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/moment/service.py:441 | Asked to state that coverage past admit_until is unproven; the changes log Release Summary and the DECISIONS round line already say it is UNVERIFIED
- RT22 | SUGGEST | fixed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/moment/service.py:405 | A relayed moment fires about 10 s plus the start latency late, near or past the 15 s trigger tolerance of AC-4.7; document or count it
- RT23 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/outbox.py:330 | The enqueue expiry is the event window_ends_at, so the event, the row and the drain agree; fails closed on a malformed expiry
- RT24 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/moment/service.py:396 | necessity: linger, relay and periodic re-read are three mechanisms for one problem; a per-beat tick ring would need the same unmeasured scaler behaviour
- RT25 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/moment/service.py:441 | The relay and linger handoff on the hosted scaler is UNVERIFIED; plan Open Decision 1 accepts it and S-2 step 5b measures it
- RT26 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/moment/service.py:221 | A cut tail writes no moment_missed for a moment admitted in a pass's last 185 s; accepted by the plan and DECISIONS item 10
- RT27 | NOTE | confirmed | - | af-crosscheck | fidelity | - | check.mjs exit 0 and the negative controls could not be confirmed from the diff; the changes log records both and the lead re-ran the moment suites green
- RT28 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/jobs/moment.py:51 | run_once now catches every read failure, so a pass whose reads all fail in a database outage exits 0 and only logs failures; the except comment is stale and its exit 1 is reached only by test fakes
- RT29 | SUGGEST | confirmed | - | af-reviewer | zero-context | services/api/cotraining/app/moment/service.py:216 | For a moment admitted late in a pass the snap-now row is given up at the pass deadline while its 120 s window is open, so a retryable first send is cancelled inside the window
- RT30 | NOTE | confirmed | - | af-reviewer | zero-context | docs/spikes/S-2.md:53 | The relay handoff assumes a ring during a run starts nothing and the next execution starts inside the 60 s budget; only the simulated scaler shows it, UNVERIFIED until step 5b
- RT31 | SUGGEST | confirmed | - | af-reviewer | test | services/api/cotraining/app/moment/service.py:467 | A failing relay due_moments read at the end of a pass is not tested; only a failing wake is, so one test with a store that fails on its last read would pin the class and relayed 0
- RT32 | SUGGEST | confirmed | - | af-reviewer | test | services/api/cotraining/app/moment/service.py:212 | The bookkeeping guard has a test for a failing drain_once only; a failing give_up on a foreground ack or at window close is not tested
- RT33 | NOTE | confirmed | - | af-reviewer | test | - | team.lensFiles was empty because the platform test-lens globs match no path in the external repository; the lens reviewed the changed test files instead
- RT34 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/moment/service.py:459 | The relay needs the scaler to start an execution for a message still alive when the old replica ends; hosted behaviour UNVERIFIED, and an unproven handoff costs lateness only
- RT35 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/moment/service.py:428 | The linger equals the message TTL and starts after the tasks end, so the waking message has expired before the execution ends; the margin is tight if a put is retried late
- RT36 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/adapters/db/moment_jobs.py:38 | The due reads do not filter on session ended_at, so an ended session moment keeps the tick ringing for its window, each ring starting an execution that skips it and lingers
- RT37 | NOTE | confirmed | - | af-crosscheck | second-opinion-a | services/api/cotraining/app/outbox.py:324 | The expiry is checked at claim time after the malformed check, both instants are aware, a naive one fails closed, and the new error codes are known; the drain edge holds
- RT38 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | services/api/cotraining/app/moment/service.py:386 | necessity: claimed the MomentPass wake property has no reader; tests/test_composition.py reads it three times to check the relay wiring
- RT39 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | docs/spikes/S-2.md:53 | The relay handoff is UNVERIFIED until the hosted run; the rolling re-read and the drain expiry do not depend on it, so loss is bounded by the catch-up window
- RT40 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | services/api/cotraining/adapters/db/moment_jobs.py:42 | A moment older than the catch-up is outside both reads and gets neither a trigger nor a missed record; the existing W15b decision, and the tick and the pass agree on the window
- RT41 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/moment/service.py:419 | The relay and handoff to a second execution are unverified on the hosted scaler; the fake scaler encodes the S-2 raw behaviour and step 5b is left for David
- RT42 | NOTE | confirmed | - | af-crosscheck | fidelity | services/api/cotraining/app/moment/service.py:471 | The rolling pass failure paths are covered by named tests the member did not run; the lead ran them, 293 passed

## Lower-confidence notes (below report threshold)

Confidence 50–79. These are recorded, not filed as findings. Confidence below 50 is left out.

- An empty `team.lensFiles` list was read as covering the changed code and tests, as in round 1 (RT33). The platform's test-lens globs could be fixed for runs on external repositories. Location: none. Confidence: 60/100.

## Documented Deviations (not findings)

- Round 1 deviations 1 to 9 are as recorded in round 1 (the relay excludes moments the pass handled, the loop stops at the admission limit, the shared `_queue_wake`, the `wake` property, the added tests, the virtual sleep, the order of assertions, `TypeError`, and AGENTS.md).
- Deviation 10: for F-M2 the implementer took the settings-only fix (catch-up 90). The relation drops the pass margin, because the relay rings by the deadline. Rationale: ringing earlier does not close the gap on its own (70 s > 60 s). The lead checked the arithmetic, and it holds.
- Deviation 11: the relay's exclusion set is the handled moments. A task that raised after its trigger committed is not relayed, because the real read excludes a fired moment.

## Outstanding (not findings)

- The relay and linger handoff on the hosted scaler: David runs docs/spikes/S-2.md step 5b with synthetic testers (from changes log, Manual verification).
- The new settings values (catch-up 90, reread 5, margin 30) are proposals for David.
- Record changes left for David: TECH-SPEC ADR-01 and THREAT-MODEL T22 (from changes log, Release Summary).
- The four round-2 negative controls (r2-a to r2-d) are recorded in the changes log with their failing assertions. The lead did not repeat them.

## Validation Re-run (if performed)

- `uv run --directory services/api pytest tests/app/test_moment_service.py tests/app/test_moment_wake.py tests/azure tests/test_settings.py tests/test_tick.py tests/test_moment_job.py tests/app/test_outbox_drain.py tests/test_composition.py -p no:cacheprovider`: pass, 293 passed in 5.83 s.
- `uv run --directory services/api ruff check`: pass. `ruff format --check`: pass (347 files). `mypy`: pass (331 source files).
- Bounds: `git diff --cached --stat e316212 -- apps services/api/alembic services/api/pyproject.toml services/api/uv.lock` is empty. The blob hashes of infra/main.bicep (3c2bab99) and infra/verify.mjs (9167e70c) equal STAGE-INPUT since.dirty, so the rework changed no infra file.
- The full `node scripts/check.mjs` was not re-run here, because parallel slices share the machine. The changes log records exit 0 for round 2 with all 18 steps passing on the first run.
- Research fidelity: the research commit e316212 equals HEAD, so there is no stale-citation drift.

## Follow-Up Work

### Deferred from scope (planned)

- Alternative E (the tick re-check and a duplicate-free moment_missed after a crash) needs the grants migration. Source: plan Out of Scope.
- A consuming queue adapter, a longer TTL, a two-message ring and a per-beat tick ring were rejected in the research. Source: plan Out of Scope.

### Discovered during review (new)

- F-m1 to F-m4 above: the exit code when every read fails, giving up the push at the window's end instead of the deadline, the two guard tests, and an `ended_at` filter in the tick's any-due read. Reason: cheap Minors found on the reworked tree. Severity: minor.
- Round-trip `expires_at` through the JSONB payload and the SQL drain claim in a tests/db case (RT15), and log once when the relay is off in a hosted run (RT18). Reason: carried from round 1. Severity: note.
- Fix the test-lens globs for runs on external repositories (RT33). Reason: `team.lensFiles` was empty. Severity: note (platform).

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
