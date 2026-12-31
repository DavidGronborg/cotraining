<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-moment-job-r1 | agent: plan:wp4-moment-job-r1 -->
# Implementation Plan: wp4-moment-job-r1 (rework round 1 of the moment job, E4-5; W15f)

**Research:** `.rpi-tracking/research/2026-12-31/wp4-moment-job-r1-research.md`
**Carried review:** `.rpi-tracking/reviews/2026-12-31/wp4-moment-job-review-carried.md` (F-C1, F-M1, F-m1 to F-m8)
**Date:** 2026-12-31
**Repo:** cotraining, worktree `C:/dev/af-wt/wp4-moment-job-r1`, branch `run/wp4-moment-job-r1`, base e316212 with round 0 staged
**Task kind:** change - it hardens the staged moment job (STAGE-INPUT `taskKind`)
Recurrence verdict: DOWN - the class "a moment lost because coverage assumed a second execution starts while one runs" goes down because a fake-scaler test that starts nothing while an execution runs now drives overlapping rings and a mid-run moment and fails on any single-read pass

Start gates (research `### Start Gates`): already shipped NO, task kind change, premise CONFIRMED. Nothing blocks. All file paths below are relative to the worktree; `services/api/` is abbreviated `api/` only in prose, never in a step path.

## Overview

Make a running moment-job execution keep re-reading the due window and take on new moments until its own deadline, hand off by a relay ring and a linger, and make the outbox drain refuse a `snap_now` row past its capture window, with tests that pin both (F-C1, F-M1) and the cheap minors.

## Objectives

### User Requirements

- "Re-plan the coverage so no moment can be lost while an execution runs ... and pin it with a test that drives two overlapping rings and a moment due mid-run." — Source: STAGE-INPUT `task` (F-C1, RT1)
- "Make the drain refuse a snap_now row past its window (an expiry instant in the payload the drain checks, no migration) and test it." — Source: STAGE-INPUT `task` (F-M1, RT2)
- "Take the 8 Minors where cheap." — Source: STAGE-INPUT `task`
- "Record round 1 in one line in the slice's DECISIONS section." — Source: STAGE-INPUT `task`
- "Fix any Major the review finds." — Source: STAGE-INPUT `task` (applies to the review stage after implement)
- Bounds: no `apps/` edit, no new dependency, no migration, infra only on the moment job and cheapest settings (this plan changes no infra), no deploy/az/gh/eas call, no git remote, synthetic data only. — Source: STAGE-INPUT `task`
- Verification: `node scripts/check.mjs` exits 0 with the slice staged; a `tests/db` XX000 on `ct_owner`, a deadlock or a jest timeout under load is retried up to 12 times, each retry noted. — Source: STAGE-INPUT `task`

### Derived Objectives

- A running execution never needs a second concurrent execution to reach a moment: it re-reads `due_moments` every `moment_reread_seconds` and admits every moment whose `fire_at` is at or before its admission limit. — Derived from: research §Selected Approach 1-2
- An execution ends no later than its own deadline (`replica_timeout - margin` after start) and cuts any tail that would outlive it. — Derived from: research §Selected Approach 2
- An execution that ends while a moment is still due rings the doorbell once (relay); an execution that finds nothing stays up `moment_wake_ttl_seconds` (linger), so a live message cannot chain empty executions (F-m7). — Derived from: research §Selected Approach 3-4
- The push-safety property (no `snap_now` invites a capture after the window) holds whatever the scaler does, because the drain checks the row's own expiry at every claim (closes F-M1 and F-m1). — Derived from: research §Selected Approach 5
- DECISIONS items 2, 3, 11 and 13, the `wake.py` docstring (F-m3) and S-2 step 5b say what round 1 does. — Derived from: review F-C1 recommended action

## Root Cause and Fix

N/A - change: the task hardens a staged, unshipped feature; the review's F-C1 is a design gap in round 0, not a bug in shipped code. For the record: round 0's pass read the due window once (`services/api/cotraining/app/moment/service.py:343-346`), and the S-2 raw file shows the scaler starts no execution while one runs, so a moment drawn outside that read and older than the 60 s catch-up at the next execution is never fired. The rolling read removes the dependence on a concurrent start.

## Context

### Files this plan touches

- `services/api/cotraining/app/moment/service.py` — modify: `MomentPass` rolling loop, admission, deadline, relay, linger, `PassReport` fields; `MomentService.run(..., deadline)` and the tail cut; `MomentOutcome.CUT`; the trigger passes `expires_at`; module docstring.
- `services/api/cotraining/app/outbox.py` — modify: `EXPIRES` payload key, `enqueue_push(expires_at=...)`, `_read_payload` returns the expiry, `_deliver` refuses a row past it, `_record_failure` unpack; module docstring.
- `services/api/cotraining/settings.py` — modify: add `moment_reread_seconds` (5) and `moment_pass_margin_seconds` (30).
- `services/api/cotraining/composition.py` — modify: `build_moment_pass` builds the `AzureQueueWake` (same guard as `build_moment_wake`) and hands it to `MomentPass`; a placeholder marker comment at the `NoCaptureYet()` wiring (F-m2).
- `services/api/cotraining/app/moment/wake.py` — modify: docstring only (F-m3).
- `services/api/cotraining/jobs/moment.py` — modify: docstring (rolling pass, relay, linger).
- `services/api/tests/app/test_moment_service.py` — modify: the fake scaler, the overlap scenario, the rolling read, the deadline cut, the relay, the linger, the F-M1 dead-owner cases, the no-device case and comment fix (F-m6), the pass report with lost and skipped (RT15); the existing single-read window assertion updated.
- `services/api/tests/app/test_outbox_drain.py` — modify: expiry past, before, malformed (naive and unparseable), absent key, held-row retry past expiry (F-m1).
- `services/api/tests/test_settings.py` — modify: the two new keys in `EXPECTED`, the key count 116 to 118 and its comment, the timing relations (F-m4).
- `services/api/tests/test_moment_job.py` — modify: the expected report line gains `cut=0 relayed=0`.
- `services/api/tests/test_composition.py` — modify: `build_moment_pass` has a wake only with the database and every queue variable.
- `docs/DECISIONS.md` — modify: W15b items 2, 3, 10, 11 and 13 corrected; one "Rework round 1" line.
- `docs/spikes/S-2.md` — modify: step 5b also counts executions per ring, relays and moments lost across back-to-back periods.
- `services/api/AGENTS.md` — read-only (rules); modify only if it names the moment job's pass shape (Step 4.4 checks).
- `services/api/cotraining/app/ports.py` — read-only (`MomentWake`, `MomentJobStore`, `DueMoment`).
- `services/api/cotraining/adapters/db/moment_jobs.py` — read-only (the due read skips a moment whose `snap_now` row exists).
- `services/api/cotraining/adapters/azure/queue.py` — read-only (`AzureQueueWake`, `QueueWakeError`).
- `services/api/tests/fakes.py` — read-only (`InMemoryOutboxDrainUnit`, `SettableClock`, `RecordingPushSender`); not changed (round 0 deviation 5 keeps the moment fakes in the test module).
- `infra/main.bicep`, `infra/verify.mjs` — read-only: no infra change in this round.

### Standards to follow

- `CLAUDE.md` and `AGENTS.md` (worktree root) — the verification command `node scripts/check.mjs`; no new dependency; synthetic data.
- `services/api/AGENTS.md` — injected clock, no wall clock in the domain, no seeded random (`tools.scan`); logs carry counts, class names and a lateness only, never `fire_at` or an id (T7).
- Settings convention — a new setting joins `EXPECTED` in `tests/test_settings.py` and the literal scan (`settings_default_values()`); settings mirroring Bicep are asserted against the template (no new mirrored value here).
- Outbox convention — delivery bookkeeping writes no event and keeps the dedupe key; `last_error` is one of `ERROR_CODES` (`app/outbox.py:73-96`).
- `docs/DECISIONS.md` — the slice's own W15b section; round lines as earlier slices write them (`### Rework round N`).

### External dependencies

- KEDA default job scaling (assumption A1: new executions = messages / queueLength - running executions) — not re-verified; the evidence relied on is `docs/spikes/results/S-2-jobs-moment-20261229T230357Z-raw.json`. The relay/linger handoff is UNVERIFIED on the hosted scaler (Open Decision 1).
- No new library. Python stdlib `asyncio`, `datetime.fromisoformat`.

## Adjacent Code

- `services/api/cotraining/adapters/db/moment_jobs.py:34-50` — the due read returns a taken-but-unfired moment again and drops a fired one; unchanged. It is why the pass keeps its own `taken` set and why re-reading is safe.
- `services/api/cotraining/app/moment/wake.py:38-53` — the tick's ring, rate-limited per tick process; behaviour unchanged (research rejected Alternative A). Docstring only.
- `services/api/cotraining/app/outbox.py:242-253` — `give_up` returns false when another unit holds the row; unchanged, because the claim-time expiry now covers the row it could not cancel (F-m1).
- `services/api/cotraining/app/outbox.py:187-197` — `_read_payload` is also used by `_record_failure` (`outbox.py:280-283`); both callers change together.
- `services/api/cotraining/adapters/db/outbox.py:34-48` and `adapters/db/grants.py:353-357` — the payload is a JSON map `ct_api`/`ct_jobs` already insert and the claim already selects; a new key needs no migration or grant.
- Other `enqueue_push` callers (`app/planning/tick.py`, `app/checkin/*`, `app/notify/*`) — unchanged: `expires_at` defaults to `None`, and a payload without the key drains exactly as before.
- `infra/main.bicep:803-839` — the moment job's trigger, `replicaTimeout 600`, `pollingInterval 5`, `tickEnv`; unchanged. The relay uses the env the job already has.

## Simplest Version Considered

The smallest change that meets F-C1 is the rolling re-read alone: the running execution keeps reading and admits new moments. On its own it still loses a moment drawn into the last part of a pass (the next ring is refused while the pass runs, and the tick has a 60 s hole each 5 minutes), so the plan adds the deadline (a pass must end before `replicaTimeout` kills it mid-tail), the relay ring (the handoff to the next execution, independent of the tick) and the linger (so the relay or a tick ring that outlives a short pass does not chain empty executions, F-m7). The smallest change for F-M1 is the payload expiry checked in `_deliver`; the plan adds nothing to it beyond the malformed fail-closed case. Minors: only the cheap ones (F-m1 via F-M1, F-m2 comment, F-m3 docstring, F-m4 settings test, F-m5 negative controls in the changes log, F-m6, F-m7 via linger); F-m8 is kept as is.

## Implementation Checklist

### [ ] Phase 1: The drain refuses a late snap_now row (F-M1, F-m1)

<!-- parallelizable: true -->

- [ ] Step 1.1: In `services/api/cotraining/app/outbox.py`, add the payload key `EXPIRES = "expires_at"` beside `BODY`, `ZONE`, `QUIET`; give `enqueue_push` a keyword `expires_at: datetime | None = None`; when given, `require_aware(expires_at, "expires_at")` and write `payload[EXPIRES] = expires_at.isoformat()`. A payload without it is byte-for-byte the old one.
  - Why: research §Selected Approach 5; user requirement F-M1 (no migration: payload is a text map, `adapters/db/grants.py:353-357`).
  - Success: a row enqueued with `expires_at` carries the ISO string; one without has exactly the keys `body`, `tz`, `quiet`.
  - Validation: `uv run --directory services/api pytest tests/app/test_outbox_drain.py -q -p no:cacheprovider`
- [ ] Step 1.2: In the same file, change `_read_payload` to return `tuple[str, _Quiet, datetime | None] | None`: when `EXPIRES` is present, parse it with `datetime.fromisoformat`; a parse error or a naive result returns `None` (malformed, fail closed). Update `_record_failure` (`read[1]`) to the new shape.
  - Why: research §Selected Approach 5 ("an `expires_at` that cannot be parsed fails closed as `malformed`").
  - Success: mypy passes; an unparseable or naive expiry is given up `malformed`.
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 1.3: In `_deliver`, after the payload read and before the quiet-hours hold, when the expiry is not `None` and `now >= expiry`: `mark_given_up(record.id, now, record.attempts, WINDOW_CLOSED)` and return `_GIVEN_UP`, with no send and no token read. Extend the module docstring's "Give up" paragraph with one sentence: the drain itself gives up a row past its payload expiry, so a row whose owner died or could not cancel never goes out after the window.
  - Why: user requirement F-M1; review F-m1 (a held row that ends in a retry is now refused at its next claim).
  - Success: a past-expiry row is `window_closed` with `sent_at None` and the sender saw no call.
  - Validation: `uv run --directory services/api pytest tests/app/test_outbox_drain.py -q -p no:cacheprovider`
- [ ] Step 1.4: Add to `services/api/tests/app/test_outbox_drain.py`: `test_a_row_past_its_expiry_is_given_up_without_a_send` (expiry before `AT`: `window_closed`, no send, `given_up_at == AT`); `test_a_row_before_its_expiry_is_sent` (expiry after `AT`: sent); `test_a_row_with_no_expiry_drains_as_before` (unchanged behaviour); extend the `test_an_unreadable_row_is_given_up_and_blocks_nothing` parametrisation with `bad-expiry` (`"expires_at": "not-an-instant"`) and `naive-expiry` (`"2026-12-31T12:00:00"`); `test_a_retry_claimed_after_its_expiry_is_given_up` (a first claim fails retryably before the expiry, the retry is claimed after it: `window_closed`, one send call total) for F-m1.
  - Why: user requirement "test it"; review F-m1.
  - Success: six new cases pass.
  - Validation: `uv run --directory services/api pytest tests/app/test_outbox_drain.py -q -p no:cacheprovider`
- [ ] Step 1.5: In `services/api/cotraining/app/moment/service.py` `_trigger`, pass `expires_at=event.window_ends_at` to `enqueue_push` (`service.py:244-257`).
  - Why: research §Selected Approach 5 (the trigger passes the window's end).
  - Success: the snap-now row's payload carries `expires_at` equal to the event's `window_ends_at`; `test_the_trigger_writes_one_event_and_one_exempt_snap_now_push` is extended to assert it.
  - Validation: `uv run --directory services/api pytest tests/app/test_moment_service.py -q -p no:cacheprovider`

### [ ] Phase 2: Settings for the rolling pass (F-m4)

<!-- parallelizable: true -->

- [ ] Step 2.1: In `services/api/cotraining/settings.py`, after `moment_wait_step_seconds`, add `moment_reread_seconds: int = 5  # W15f: the running pass re-reads the due window this often` and `moment_pass_margin_seconds: int = 30  # W15f: a pass ends this long before replicaTimeout`.
  - Why: research §Implementation impact ("a pass deadline margin and a reread step ... as settings").
  - Success: `Settings()` has both with these defaults.
  - Validation: `uv run --directory services/api pytest tests/test_settings.py -q -p no:cacheprovider`
- [ ] Step 2.2: In `services/api/tests/test_settings.py`, add both keys to `EXPECTED` under the moment-job block, change the count to 118 and its comment to "+ 10 moment-job keys (W15b, W15f)", and add `test_moment_pass_timing_relations` asserting: `moment_late_catchup_seconds >= moment_start_budget_seconds` (a ring-to-start inside the budget is still caught); `moment_pass_margin_seconds > foreground_ack_seconds`; the admission limit `moment_replica_timeout_seconds - moment_pass_margin_seconds - foreground_ack_seconds > moment_horizon_seconds` (the first read's moments are all admissible); the handoff gap `moment_pass_margin_seconds + foreground_ack_seconds + moment_reread_seconds + 5 < moment_late_catchup_seconds` (5 = the template's `pollingInterval`, read from `infra/main.bicep`'s `momentJob` block with the existing `_block` helper, not a literal); `moment_wake_ttl_seconds > 5` (a relay outlives at least one poll). Keep `test_moment_job_run_fits_its_replica_timeout` and reword its comment: the run bound now holds per admitted moment, the pass's own end is the deadline.
  - Why: review F-m4 (RT11); research §The 8 minors F-m4.
  - Success: the new test passes at the defaults and fails if `moment_pass_margin_seconds` is set to 60.
  - Validation: `uv run --directory services/api pytest tests/test_settings.py -q -p no:cacheprovider`

### [ ] Phase 3: The rolling pass, the tail cut, the relay and the linger (F-C1, F-m7)

<!-- parallelizable: false -->

- [ ] Step 3.1: In `services/api/cotraining/app/moment/service.py`, add `MomentOutcome.CUT = "cut"` (fired; its window or grace outlived the pass's deadline, so no probe and no missed record) and give `MomentService.run` a keyword `deadline: datetime | None = None`. With a deadline: keep warm until `min(window_ends_at, deadline)`; give the row up `window_closed` (as today); if `deadline < window_ends_at + grace`, keep warm until the deadline and return `CUT` without probe or `_missed`; otherwise run as today. Without a deadline the behaviour is round 0's (every existing service test unchanged).
  - Why: research §Selected Approach 2 (hard pass deadline, cut tail); Open Decision 2.
  - Success: a moment whose grace ends after the deadline returns `CUT`, writes `moment_triggered` and no `moment_missed`, and its row is not sendable after the deadline.
  - Validation: `uv run --directory services/api pytest tests/app/test_moment_service.py -q -p no:cacheprovider`
- [ ] Step 3.2: Rewrite `MomentPass` in the same file: the constructor takes `sleep: Sleep = asyncio.sleep`, `wake: MomentWake | None = None`, `log: Callable[[str], None] = _log`. `run_once`: `started = now`; `deadline = started + moment_replica_timeout_seconds - moment_pass_margin_seconds`; `admit_until = deadline - foreground_ack_seconds`; loop: read `clock.now()`; stop at the deadline; while `now <= admit_until`, read `due_moments(now - moment_late_catchup_seconds, now + moment_horizon_seconds)` and start one `asyncio.Task` of `service.run(m, deadline=deadline)` for each moment whose id is not in `taken` and whose `fire_at <= admit_until` (the reveal stays inside the pass, never logged); track an idle instant when no task runs and stop when idle for `moment_wake_ttl_seconds` (the linger); otherwise sleep `min(moment_reread_seconds, deadline - now)`. After the loop, gather every task (`return_exceptions=True`), count outcomes as today plus `cut`. A read that raises propagates as today (the job logs the class and exits 1).
  - Why: research §Selected Approach 1, 2, 4; user requirement F-C1.
  - Success: a pass started at T re-reads every 5 s, admits a moment added to the store mid-run, never starts a moment twice, and ends by `deadline`.
  - Validation: `uv run --directory services/api pytest tests/app/test_moment_service.py -q -p no:cacheprovider`
- [ ] Step 3.3: At the pass's end, when a `wake` is wired: `any_due(now - moment_late_catchup_seconds, now + moment_horizon_seconds)` and, when true, `await wake.wake()` once (the relay); an exception from the read or the ring is caught and named by class in `failures` (never its text); `PassReport` gains `cut: int = 0` and `relayed: int = 0`, and `line()` prints `... skipped_ended=<n> cut=<n> relayed=<n>` before any failures. `due` is `len(taken)`.
  - Why: research §Selected Approach 3 (relay ring, through the `MomentWake` port, `app/ports.py:882-886`).
  - Success: a pass that ends with an unadmitted due moment rings exactly once and reports `relayed=1`; one that ends with nothing due rings nothing.
  - Validation: `uv run --directory services/api pytest tests/app/test_moment_service.py -q -p no:cacheprovider`
- [ ] Step 3.4: Rewrite the `service.py` module docstring's timing paragraph and `MomentPass`'s docstring for the rolling read, admission by trigger time, deadline, cut tail, relay and linger; and the `services/api/cotraining/jobs/moment.py` docstring's W15b paragraph to match (one pass now re-reads until its deadline, relays, lingers). No log content changes beyond the report line.
  - Why: research §Implementation impact (docstrings); review F-C1 recommended action.
  - Success: no docstring claims "reads ... once"; ruff passes.
  - Validation: `uv run --directory services/api ruff check`
- [ ] Step 3.5: Replace the `services/api/cotraining/app/moment/wake.py` docstring's coverage sentence ("so every moment already drawn at a tick is covered by an execution that starts before it") with: the tick rings at most once per tick process; a ring made while an execution runs starts nothing (S-2), so coverage while one runs is that execution's rolling read, and the handoff at its end is its relay; the claim's margin is `moment_late_catchup_seconds` against the start budget, asserted in `tests/test_settings.py`. No code change.
  - Why: review F-m3 (RT5).
  - Success: the docstring names the relay and the asserted margin.
  - Validation: `uv run --directory services/api ruff format --check`
- [ ] Step 3.6: In `services/api/cotraining/composition.py` `build_moment_pass`, build an `AzureQueueWake` exactly as `build_moment_wake` does when every `WAKE_ENV` variable is set (else `wake=None`), and pass `wake=` to `MomentPass`. Add above `probe=NoCaptureYet()` the comment `# PLACEHOLDER until wp4-media-pipeline: every hosted window records moment_missed (W15b decision 7).`
  - Why: research §Selected Approach 3 (the moment job's env is `tickEnv`, `infra/main.bicep:839`); review F-m2 (RT4).
  - Success: with a database and no queue variables the pass has no wake; with all of them it has one; no socket is opened.
  - Validation: `uv run --directory services/api pytest tests/test_composition.py -q -p no:cacheprovider`

### [ ] Phase 4: Tests that pin the coverage, the dead owner and the minors

<!-- parallelizable: false -->

- [ ] Step 4.1: In `services/api/tests/app/test_moment_service.py`, add `UnfiredMoments` (like `ListedMoments`, but drops a moment whose `snap_now:<moment>:<owner>` key is in `world.outbox.tables.by_key`, as the real read does, and lets a test append a moment mid-run) and `FakeScaler` over `VirtualTime`: `wake()` appends a message expiring `moment_wake_ttl_seconds` later; `run(until)` polls every 5 virtual seconds, drops expired messages and starts `max(0, min(8, live - running))` executions, each a fresh `MomentPass(store, rig.service(), clock, settings, sleep=time.sleep, wake=scaler)`; it records each execution's start and its `PassReport`.
  - Why: research §The test that pins F-C1 (Q3); review F-C1 ("a fake scaler that starts nothing while an execution runs").
  - Success: the helpers type-check under mypy.
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 4.2: Add `test_no_moment_is_lost_while_an_execution_runs` (two overlapping rings, a moment due mid-run): ring 1 at T0; moment A due T0+200 s; the tick's ring 2 at T0+300 s (execution 1 is running: the scaler starts nothing and the message expires); moment B appended to the store at T0+250 s, due T0+500 s (outside round 0's one read and past its catch-up at the next tick ring); moment C due between execution 1's admission limit and its deadline. Assert: A and B are triggered by execution 1 within `snap_trigger_tolerance_seconds` of their instants; execution 1 relays once; execution 2 starts after execution 1 ends and triggers C less than `moment_late_catchup_seconds` late (its lateness log line read); every moment triggers exactly once (one `moment_triggered` each); exactly 2 executions ran; B's tail is reported `cut` by execution 1 and its row is not sendable after the deadline. All ids are synthetic (`uuid.UUID(int=...)`) on the rig's synthetic session.
  - Why: user requirement F-C1 test; research §The test that pins F-C1.
  - Success: the test passes.
  - Validation: `uv run --directory services/api pytest tests/app/test_moment_service.py -k "lost_while" -q -p no:cacheprovider`
- [ ] Step 4.3: Add `test_a_ring_with_nothing_due_starts_one_execution_that_lingers` (one ring, an empty store: one execution, it ends `moment_wake_ttl_seconds` after it started, no second execution, `relayed=0`) and `test_a_pass_admits_a_moment_drawn_mid_run` (a pass with one moment; a second appended 30 s in: both trigger, `due=2`); and update `test_a_pass_fires_two_close_moments_each_at_its_own_instant` so it asserts the first window read is round 0's window and every later read is `moment_reread_seconds` apart, instead of exactly one read.
  - Why: research §Selected Approach 1 and 4; review F-m7 (RT19).
  - Success: the three tests pass.
  - Validation: `uv run --directory services/api pytest tests/app/test_moment_service.py -q -p no:cacheprovider`
- [ ] Step 4.4: Add `test_a_dead_owner_leaves_no_push_after_the_window` (an `AckWaiter` that raises after the trigger stands in for an execution that died; the clock is moved past `window_ends_at`; a tick-side `OutboxDrainer.drain_once` sends nothing and the row is `window_closed`) and `test_a_dead_owner_push_still_goes_inside_the_window` (same, drain at trigger + 10 s: one send to the device). Read `services/api/AGENTS.md` and update it only if it describes the pass as one read.
  - Why: user requirement F-M1 test; research §The test that pins F-C1, last paragraph.
  - Success: both pass.
  - Validation: `uv run --directory services/api pytest tests/app/test_moment_service.py -k dead_owner -q -p no:cacheprovider`
- [ ] Step 4.5: Fix the comment of `test_an_unsent_push_is_given_up_when_the_window_closes` (`tests/app/test_moment_service.py:331`) to describe the failing sender only, and add `test_with_no_device_the_drain_gives_the_push_up` (the rig's device list emptied: the row is `no_device`, no send). Add `test_a_pass_reports_a_lost_and_a_skipped_moment` (one moment already fired by another service, one with `session_ended_at` set: `lost=1 skipped_ended=1` in `line()`).
  - Why: review F-m6 (RT13), RT15 (research §The 8 minors).
  - Success: the tests pass; the comment matches the test.
  - Validation: `uv run --directory services/api pytest tests/app/test_moment_service.py -q -p no:cacheprovider`
- [ ] Step 4.6: In `services/api/tests/test_moment_job.py` change the expected line to `moment: pass due=2 triggered=2 missed=1 lost=0 skipped_ended=0 cut=0 relayed=0`; in `services/api/tests/test_composition.py` extend `test_the_wake_is_off_with_a_database_but_no_identity` to assert `build_moment_pass(DEFAULTS, partial)` has no wake and `build_moment_pass(DEFAULTS, full)` has one (through a read-only attribute or the constructor argument; no private-state reach beyond what the test file already does).
  - Why: Steps 3.3 and 3.6.
  - Success: both files pass.
  - Validation: `uv run --directory services/api pytest tests/test_moment_job.py tests/test_composition.py -q -p no:cacheprovider`
- [ ] Step 4.7: Negative controls, recorded in the changes log only (F-m5): (a) the scenario of Step 4.2 against a single-read pass: a temporary subclass of `MomentPass` whose `run_once` is round 0's one read (written in a throwaway test file under the worktree's `services/api/tests/`, run, then deleted with `rm`, never by `git checkout`, which would restore round 0 over round 1's staged edits); it must fail on B; (b) the drain expiry check removed in `_deliver`: Step 1.4's past-expiry test must fail; (c) the AC-7.6 ended-session guard, the AC-4.7 not-before-`fire_at` check and the AC-4.10 missed record each disabled in turn: name the test that fails. Restore each edit by hand (re-apply the saved text), then confirm `git diff --stat` shows no stray change. Paste each failing assertion line in the changes log.
  - Why: review F-m5 (RT12); research §Selected Approach, negative control.
  - Success: five recorded failures, the tree restored.
  - Validation: (manual verification) the changes log names each failing test and its assertion.

### [ ] Phase 5: Decisions and the S-2 step

<!-- parallelizable: true -->

- [ ] Step 5.1: In `docs/DECISIONS.md` W15b section: item 2 replace "Every moment already drawn when a tick execution starts is covered ... (decision 3)" with the rolling read, the relay and the remaining late case (a moment in a pass's last `margin + ack` seconds is late by at most that plus the relay's start latency, below the catch-up); item 3 add `moment_reread_seconds` 5 and `moment_pass_margin_seconds` 30 and the per-moment run bound; item 10 add the cut tail (a moment admitted in a pass's last 185 s can lose its `moment_missed`, same class, retired by the grants slice) and that the drain now refuses the dead owner's push after the window; item 11 replace "Two executions can overlap ..." with "a ring made while an execution runs starts nothing (S-2): the running execution re-reads and relays"; item 13's cost: an execution runs while a moment is due, up to its deadline (570 s) and lingers 30 s when idle. Append `### Rework round 1 (W15f, wp4-moment-job-r1)` with one line: rolling pass, relay, linger, payload expiry in the drain; F-C1, F-M1 and minors F-m1 to F-m7 closed, F-m8 kept.
  - Why: user requirement (one DECISIONS line); review F-C1 recommended action (correct 2, 11, 13).
  - Success: no DECISIONS sentence still claims overlapping executions start.
  - Validation: `grep -n "Two executions can overlap" docs/DECISIONS.md` prints nothing
- [ ] Step 5.2: In `docs/spikes/S-2.md` step 5b, add: count executions per ring (the job's `moment: pass ... relayed=` lines against the tick's `tick: moment wake woken` lines), verify that a relay ring starts the next execution within `moment_start_budget_seconds` after the previous one ends (the UNVERIFIED handoff), and count moments lost across back-to-back periods (drawn moments with no `moment_triggered`, from the session's draw count). Synthetic testers only.
  - Why: review F-C1 recommended action; research Open Decision 1.
  - Success: step 5b names the three counts.
  - Validation: `grep -n "relayed=" docs/spikes/S-2.md` prints the step

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Run project-wide validation with the slice staged (`git -C C:/dev/af-wt/wp4-moment-job-r1 add -A` of the slice's files only, never a commit)
  - Commands: `uv run --directory services/api ruff check`, `uv run --directory services/api ruff format --check`, `uv run --directory services/api mypy`, `uv run --directory services/api pytest tests/app/test_moment_service.py tests/app/test_moment_wake.py tests/azure tests/test_settings.py tests/test_tick.py tests/test_moment_job.py tests/app/test_outbox_drain.py tests/app/test_notify_policy_table.py tests/test_composition.py -q -p no:cacheprovider`, `node infra/verify.mjs --self-test`, then `node scripts/check.mjs` (exit 0 required). A failure only in `tests/db` with XX000 on `ct_owner` or a deadlock, or a jest timeout under load: wait and rerun, up to 12 times, each retry noted in the changes log.
- [ ] Step 6.2: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 6.3: For anything beyond minor: stop, document in the changes log, hand back to Review
- [ ] Step 6.4: Confirm the diff against e316212 touches nothing under `apps/`, `services/api/alembic/versions/`, `pyproject.toml`, `uv.lock` or `infra/`.
  - Success: `git -C C:/dev/af-wt/wp4-moment-job-r1 diff --cached --stat e316212 -- apps services/api/alembic/versions services/api/pyproject.toml services/api/uv.lock infra` lists only round 0's infra files, unchanged by round 1.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- No moment is lost while an execution runs; two rings overlap and a mid-run moment fires — Command: `uv run --directory services/api pytest tests/app/test_moment_service.py -k "lost_while or mid_run or lingers" -q -p no:cacheprovider` — Traces to: user requirement F-C1
- The drain refuses a `snap_now` row past its window, also after a dead owner — Command: `uv run --directory services/api pytest tests/app/test_outbox_drain.py tests/app/test_moment_service.py -k "expiry or dead_owner" -q -p no:cacheprovider` — Traces to: user requirement F-M1, F-m1
- Timing relations pinned — Command: `uv run --directory services/api pytest tests/test_settings.py -q -p no:cacheprovider` — Traces to: F-m4
- Whole project green — Command: `node scripts/check.mjs` exits 0 — Traces to: STAGE-INPUT verification
- No migration, no dependency, no `apps/` or infra change — Command: Step 6.4's `git diff --cached --stat` — Traces to: STAGE-INPUT bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The relay/linger handoff holds on the hosted scaler — How to verify: David runs S-2 step 5b with synthetic testers and reads the three new counts — Traces to: research Open Decision 1, A1
- DECISIONS items 2, 3, 10, 11, 13 read true to the code — How to verify: the reviewer reads them against `service.py` — Traces to: review F-C1 recommended action
- Negative controls recorded — How to verify: the changes log lists five failing tests with their assertion lines — Traces to: F-m5

## Testing

Characterisation first: every existing test in `tests/app/test_moment_service.py`, `tests/app/test_outbox_drain.py` and `tests/test_moment_job.py` runs unchanged against the new code except the two named edits (the window-read assertion of `test_a_pass_fires_two_close_moments_each_at_its_own_instant` and the report line of `test_moment_job.py`), which change because the behaviour changes on purpose. Run the moment and outbox suites before Phase 3 to get a green baseline with the round 0 code. New tests: the fake-scaler overlap scenario, the linger, the mid-run admission, the cut tail, the relay, the dead-owner drain before and after the window, the drain expiry unit cases, the no-device case, the lost and skipped report, the timing relations. Negative controls (Step 4.7): single-read pass, the expiry check removed, the ended-session guard, the not-before-`fire_at` check and the missed record, each must turn a named test red. All on virtual time and in-memory fakes; no database is needed for the new tests, and `node scripts/check.mjs` runs the rest.

Why it was not caught: N/A - change: round 0's fakes had no scaler, so no test could start or refuse an execution; the fake scaler is the new guard.

## Falsifiable Verification

- A moment drawn mid-run and due outside the execution's first read fires on time. Fails when: `test_no_moment_is_lost_while_an_execution_runs` reports B with no `moment_triggered` event, or the negative control with a single-read pass passes.
- A ring made while an execution runs is not needed for coverage. Fails when: the overlap test needs the scaler to start a second execution before execution 1 ends (more than one execution running at any poll).
- An execution ends at or before its deadline. Fails when: the scaler records an execution still running after `start + moment_replica_timeout_seconds - moment_pass_margin_seconds`.
- A moment past the admission limit is handed off. Fails when: C is not triggered, triggers later than `moment_late_catchup_seconds`, or execution 1's report shows `relayed=0`.
- An idle execution does not chain. Fails when: `test_a_ring_with_nothing_due_starts_one_execution_that_lingers` records two executions.
- No `snap_now` goes out after its window. Fails when: `test_a_dead_owner_leaves_no_push_after_the_window` or `test_a_row_past_its_expiry_is_given_up_without_a_send` records a send, or the row's `last_error` is not `window_closed`.
- Other triggers' rows drain unchanged. Fails when: `test_a_row_with_no_expiry_drains_as_before` or any pre-existing drain test fails.
- An unreadable expiry fails closed. Fails when: the `bad-expiry` or `naive-expiry` case is sent instead of given up `malformed`.

## Bug Class and Guard

N/A - change: a hardening of an unshipped feature, not a bug fix of shipped code; the fake-scaler test is the class's guard by design.

## Risks

- The hosted scaler does not start an execution from a relay message alive at the previous one's end (UNVERIFIED) — Mitigation: the rolling read and the payload expiry do not depend on it; the tick still rings every 5 minutes; S-2 step 5b measures it; fallback in Open Decision 1.
- A cut tail loses `moment_missed` for a moment admitted in a pass's last 185 s — Mitigation: same class as DECISIONS item 10, recorded; retired by the grants slice.
- A pass now re-reads every 5 s for up to 570 s (about 114 small `ct_jobs` queries per execution) — Mitigation: the same indexed due read as the tick's `any_due` every beat; executions run only while a moment is due.
- The linger costs up to 30 s of 0.5 vCPU per idle ring — Mitigation: a ring happens only when a moment is due; this replaces the empty-execution chain F-m7 named.
- The `VirtualTime` driver stalls if a pass awaits something other than its sleep — Mitigation: the pass sleeps only through the injected `sleep`; `VirtualTime.run` raises on a stall, so a hang shows as a failure.
- Parallel slices (`wp4-media-pipeline-r1`, `wp4-live-channel-r1`) touch `outbox.py` or `composition.py` — Mitigation: the edits are additive (a keyword with a default, a new payload key, a builder argument); the union review catches an overlap.
- The negative control's restore overwrites round 1 — Mitigation: Step 4.7 forbids `git checkout` for restores (staged round 0 would come back) and checks `git diff --stat` after.

## Open Decisions (resolve before implementing)

- The relay/linger handoff is UNVERIFIED on the hosted scaler — Recommended: accept for this round and measure in S-2 step 5b (Step 5.2); fallback if it fails: the tick rings every `moment_wake_ttl_seconds + 5` s while a moment is due. Impact if deferred: none for the push safety; a moment in a pass's last 35 s could be late by up to the next tick ring.
- A moment admitted in a pass's last 185 s loses its `moment_missed` record — Recommended: accept now, record in DECISIONS item 10 (Step 5.1). Impact if deferred: AC-4.10 coverage gap for those moments until the grants slice.
- `moment_wake_lead_seconds` (F-m8) — Recommended: keep, the S-2 harness's old rows read it. Impact if deferred: none.
- The new settings' values (`moment_reread_seconds` 5, `moment_pass_margin_seconds` 30) — Recommended: these, as proposals pinned by Step 2.2. Impact if deferred: none; David may change them.
- TECH-SPEC ADR-01 and THREAT-MODEL T22 record changes — Recommended: stay David's, outside this repository. Impact if deferred: none here.

Assumptions made unattended (nobody could be asked): the research's Selected Approach is taken as is; the second predecessor path in STAGE-INPUT is the same research file read in the worktree; the `pollingInterval` 5 is read from the template in the settings test, not added as a setting.

## Out of Scope

- Any infra change (`infra/main.bicep`, `infra/verify.mjs`) — Reason: the selected approach needs none; the task allows only moment-job edits at cheapest settings.
- A consuming queue adapter or a longer TTL (Alternative B), a two-message ring (C), a per-beat tick ring (A) — Reason: rejected in research §Alternatives Evaluated.
- The tick re-check and a duplicate-free `moment_missed` after a crash (Alternative E) — Reason: needs the grants migration; out of this round.
- RT6, RT7, RT8, RT9, RT10, RT14, RT20, RT21, RT24, RT25 notes — Reason: notes, not findings; research §The 8 minors.
- The LISTEN `AckWaiter`, the `snaps` capture probe, a warm media processor — Reason: parallel slices `wp4-live-channel-r1` and `wp4-media-pipeline-r1`.
- `apps/`, migrations, new dependencies, deploy/az/gh/eas calls, git remote, commits — Reason: STAGE-INPUT bounds; the main session commits.
