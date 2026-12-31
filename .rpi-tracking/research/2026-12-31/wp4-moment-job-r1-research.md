<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-moment-job-r1 | agent: research:wp4-moment-job-r1 -->
# Research: wp4-moment-job-r1 (rework round 1 of the moment job, E4-5; W15f)

**Commit:** e316212a355a1cd0230157395972a2a2e240cd0d (round 0's work staged on top, not committed)
**Branch:** run/wp4-moment-job-r1
**Repo:** cotraining (worktree `C:/dev/af-wt/wp4-moment-job-r1`)
**Date:** 2026-12-31

Round 0 built the moment job: the tick rings a doorbell, one execution reads the due moments once and times each in-process. Its review (`.rpi-tracking/reviews/2026-12-31/wp4-moment-job-review-carried.md`) is Needs Rework: F-C1 (RT1, critical) a running execution blocks the next ring, so a later moment can be lost; F-M1 (RT2, major) an execution that dies after the trigger leaves a live `snap_now` row the tick can send after the window; 8 minors. This research covers only what those findings need. `file:line` citations are the staged tree (round 0's files) unless a path says otherwise.

## Scope and Success Criteria

- Scope in: how a moment can be lost while an execution runs (F-C1); the cheapest coverage change that closes it inside the Bicep limits of the task; the drain-side expiry for F-M1 and F-m1; the minors that are cheap. Out: `apps/`, migrations, new dependencies, SKU/replica/retention/size raises, any az/gh/eas call, the live-channel ack and the media pipeline (parallel slices).
- Assumptions:
  - A1. KEDA's default job rule counts `messages / queueLength - running executions` (S-2 supports the running-execution term; the formula is KEDA's documented default and is not re-verified here). Everything below that depends on what KEDA does when an execution ends while a message is alive is marked UNVERIFIED and goes to S-2 step 5b.
  - A2. No hosted run is possible in this round (no az call), so the coverage is pinned by a test with a fake scaler, and the hosted behaviour is left as a measurement for David.
  - A3. The tick job is a cron job, `*/5 * * * *`, `replicaTimeout 240` (`infra/main.bicep:766-769`), so a tick process exists for 240 s of every 300 s: a 60 s hole with no tick and no ring.
- Success criteria for this research:
  - The planner can write the coverage change and its test without re-investigating the scaler's behaviour or the outbox's drain path.
  - One approach is selected, with the cases it still loses or runs late named.

### Start Gates

- Already shipped: NO - ran `node scripts/already-shipped.mjs --slug wp4-moment-job-r1 --term moment_wake --term snap_now --term expires_at --repo C:/dev/af-wt/wp4-moment-job-r1` from the platform: exit 1 with pickaxe and head-file hits. Dispositioned: the `snap_now` hits (3c2f631, bbbd103, 67bdffe, 0d00a6f, e3202f6, e316212 and the `.rpi-tracking` logs of wp7-*) are the push copy, outbox and push client, related and unrelated to this change; the `expires_at` hits (wp1, wp2, dom-state-machines) are unrelated invite and token expiry; `moment_wake` hits (739d8fd, 7b7266a, wp0 and S-2 research) are the old lead setting and the S-2 harness, related. Round 0 of this slice is staged in this worktree and in no other branch or commit (`git worktree list`: the only `run/wp4-moment-job*` branch is this one; `main` at e316212 has no `app/moment/`). Nothing implements the rework (rolling coverage, drain expiry) anywhere.
- Task kind: change - STAGE-INPUT `taskKind`: it hardens a staged feature.
- Premise: CONFIRMED - each claim the task rests on, at the staged tree:
  - one `due_moments` read per pass: `services/api/cotraining/app/moment/service.py:343-346`; the pass then only gathers the tasks it started (`service.py:347-349`) and returns.
  - one ring per tick process: `services/api/cotraining/app/moment/wake.py:41-52` (`_last` set on a ring, rate-limited to `moment_wake_interval_seconds` 300, `settings.py:109`), and the tick beats every 5 s for 240 s (`settings.py:144`, `infra/main.bicep:766`).
  - azure-queue rule `queueLength '1'`, no consumer: `infra/main.bicep:811-820`; the job never reads or deletes the message (`jobs/moment.py:41-51`), it expires by `messagettl` 30 s (`settings.py:114`, `adapters/azure/queue.py:77-79`).
  - the S-2 raw file shows the scaler's behaviour: trials 1 to 9 each show exactly one execution `Running` from about 2 s after the put and no second execution over 88 to 102 two-second polls while one message (visible from 90 s on) sat on the queue and the one execution ran; the execution was W0's idle loop, which never consumed the message (`docs/spikes/results/S-2-jobs-moment-20261229T230357Z-raw.json`, entries 8, 12, 16, 20, 24, 28, 32, 36, 40; `docs/spikes/S-2.md:124`).
  - F-M1's path: the trigger commits the row (`service.py:244-259`), the due read skips a moment whose row exists (`adapters/db/moment_jobs.py:39-40`), and the only give-ups are the owner's (`service.py:193`, `199`); the tick's drain claims any row with `send_after <= now` (`adapters/db/outbox.py:41-43`) and `_deliver` has no expiry (`app/outbox.py:302-348`). The row's `send_after` is the trigger time plus 5 s (`service.py:253`).
  - Round 0's own coverage claim, which F-C1 breaks: `wake.py:9-10`, DECISIONS item 11 (`docs/DECISIONS.md`, "Two executions can overlap for the last minute of a horizon") and the plan's "at most two executions per moment" arithmetic.

## Research Questions

1. Can a moment be lost while an execution runs, and under what arithmetic? (F-C1)
2. What coverage change closes it with the least new surface, inside the task's infra limits?
3. What must the test drive so a regression to the single-read pass fails it?
4. How does the drain refuse a late `snap_now` row without a migration? (F-M1, F-m1)
5. Which of the 8 minors are cheap, and which are not worth taking?

## Selected Approach

**A rolling pass, a relay ring at its end, a linger, and a drain-side expiry.** Four small changes, no migration, no new dependency, no Bicep change.

1. **The pass keeps reading (closes F-C1).** `MomentPass.run_once` becomes a loop. Every `moment_wait_step_seconds` (or a coarser reread step) it re-reads `due_moments(now - moment_late_catchup, now + moment_horizon)` and starts a task for each moment id it has not taken yet and may still serve (the admission rule below). It ends when no task is running and nothing is due inside the horizon. The `taken` set lives in the pass (memory only, no state).
2. **Admission by trigger time, with a hard pass deadline.** Admit a moment when `fire_at <= started + replica_timeout - ack - margin`, not when its whole tail (ack 5 + window 120 + grace 60 = 185 s, `settings.py:89,106,107`) fits. At `started + replica_timeout - margin` the pass cuts its tails: it gives a still-unsent row up with `window_closed`, skips the probe and the missed record for moments whose grace is not over, and ends. Reason: a full-tail rule leaves a moment drawn at about start + 386 s with no execution that can take it while the first one is busy until start + 570 s, which is 184 s late, past the 60 s catch-up, so it is lost again; a trigger-time rule leaves one that is at most the relay's start latency late (below). The price: a moment admitted in the last 185 s of a pass can lose its `moment_missed` record (the case DECISIONS item 10 already accepts for a crash); its push is still safe because of change 4.
3. **A relay ring at the end.** Before it ends, a pass that stopped with a moment still due inside the horizon (left unadmitted, or just past the deadline) rings the doorbell once, through the `MomentWake` port the tick already uses (`app/ports.py:882-886`), and exits within the message's life. KEDA then sees one message and no running execution and starts the next one. This needs no tick: the tick has a 60 s hole (A3), and a relay does not depend on the 5-minute cadence. The moment job already has the queue variables: its env is `tickEnv` (`infra/main.bicep:839`), which holds `sharedEnv` with `CT_STORAGE_ACCOUNT` and `AZURE_CLIENT_ID` (`infra/main.bicep:415-425`), and Container Apps injects the identity endpoint and header; `build_moment_pass` builds the wake the way `build_moment_wake` does (`composition.py:458-483`). Without those variables or a database it is `None` and the pass rings nothing (compose).
4. **A linger, so a short pass does not chain empty executions (closes F-m7).** A pass that finds nothing to do stays up for `moment_wake_ttl_seconds` before it ends, so a message still alive after it ends cannot start an empty execution that ends at once and is started again. Keep the TTL at 30 s (several polls of the 5 s `pollingInterval`, `infra/main.bicep:808`), so a relay ring made while the old replica is still shutting down is still alive at the next poll. This is UNVERIFIED for the hosted scaler and is S-2 step 5b's to measure.
5. **The drain refuses a late `snap_now` row (closes F-M1 and F-m1).** `enqueue_push` gets an optional `expires_at`; the trigger command passes `event.window_ends_at` (`service.py:260`); it is written into the row's `payload` as an ISO string under a new key (payload is `Mapping[str, str]` and `ct_api` already inserts it: `adapters/db/grants.py:353-357`, `adapters/db/outbox.py:34-40`; no migration, `last_error` is plain text: `alembic/versions/0004_notification_outbox.py:52`). `_read_payload` and `_deliver` (`app/outbox.py:187-197`, `302-348`) check it first, before the quiet-hours hold: past `expires_at` the row is given up with the existing `window_closed` code, nothing is sent; an `expires_at` that cannot be parsed fails closed as `malformed`; a payload without the key is unchanged, so no other trigger moves. Because the check runs at every claim, it also stops a retry the owner could not cancel (F-m1: `give_up` returns false when another unit holds the row, `outbox.py:242-253`, `service.py:199`) and a row an execution that died left behind.

**Rationale:** The S-2 raw file shows the one fact the failure rests on: a running execution plus a present message starts nothing (A1). So the design must not need a second execution while the first runs: the first keeps taking moments (1, 2), and the second is started only after the first has ended (3, 4). The relay and the linger are the two edges of that handoff. The expiry (5) is independent of the scaler and holds whatever the scaler does, which is why it carries the push-safety property and the scaler-dependent changes carry only coverage.

**Pattern reference:** `MomentPass.run_once` already starts one task per moment and gathers them (`service.py:347-349`); the loop reuses `sleep_until`/`VirtualTime` stepping (`service.py:89-96`, `tests/app/test_moment_service.py:47-75`). The relay reuses `MomentWake` (`ports.py:882`). The expiry mirrors how the drain already carries the quiet policy in the payload and re-applies it at claim (`outbox.py:99-102`, `308-313`).

**Implementation impact (preview, not a plan):**

- `services/api/cotraining/app/moment/service.py`: `MomentPass` loop, `taken` set, admission, deadline, relay, linger; `PassReport` counts `relayed`; the trigger passes `expires_at`.
- `services/api/cotraining/app/outbox.py`: `EXPIRES` payload key, `enqueue_push(expires_at=...)`, `_read_payload`/`_deliver` check; module docstring.
- `services/api/cotraining/composition.py`: `build_moment_pass` builds the wake and hands it in (same environment guard as `build_moment_wake`).
- `services/api/cotraining/app/moment/wake.py`: docstring (F-m3) only; the tick's ring stays as it is. `jobs/moment.py`: docstring, report line.
- `services/api/cotraining/settings.py`: a pass deadline margin and a reread step, if the planner wants them as settings (they join `settings_default_values()` for the literal scan, `tests/test_settings.py:218-223`); `moment_wake_lead_seconds` kept (below).
- Tests: `tests/app/test_moment_service.py` (rolling pass, two overlapping rings, a moment due mid-run, the deadline cut, the relay, the linger), `tests/app/test_outbox_drain.py` (expiry), `tests/test_settings.py` (pins), `tests/test_moment_job.py`, `tests/test_composition.py`. DECISIONS items 2, 11, 13 and the `wake.py` docstring are corrected; `docs/spikes/S-2.md` step 5b gets the new counts. Infra: none. The moment job's Bicep stays as round 0 left it.

**The test that pins F-C1 (what Q3 needs).** A fake scaler in the test module over the existing `VirtualTime` (`tests/app/test_moment_service.py:47`): a queue of doorbell messages that expire after `moment_wake_ttl_seconds`; every virtual 5 s it starts `max(0, messages - running)` executions (capped at 8), each one a fresh `MomentPass` against the shared in-memory store and outbox (`InMemoryOutboxDrainUnit`, `tests/fakes.py:1180`). The scenario, with the session ids of the existing rig:

- ring 1 at T0; moment A due at T0 + 200 s (execution 1 busy until about T0 + 385 s);
- the tick's ring 2 at T0 + 300 s while execution 1 runs: the fake scaler starts nothing, the message expires;
- moment B of another session due at T0 + 500 s, which is outside round 0's one read and past its catch-up at ring 3: assert it fires within `snap_trigger_tolerance_seconds` (15 s) of its instant, written by execution 1;
- moment C due after execution 1's admission limit: assert the relay rings, execution 2 starts, and C fires late by less than `moment_late_catchup_seconds`, with lateness logged;
- assert no moment is unfired, each fires once (`MomentConflict` for the loser), at most 2 executions ran, and an empty execution does not chain.

A negative control: the same scenario against round 0's single-read pass fails on B (record the failure in the changes log, per the review's F-m5 and the test lens).
The F-M1 test: trigger a moment, drop the owning task (an execution that died), move the clock past the window, run the tick's `drain_once`: nothing is sent and the row is `window_closed`; a second case before the window sends. Plus the unit cases in the drain tests (past, before, malformed, absent key).

## Evidence

### Codebase

- `services/api/cotraining/app/moment/service.py:340-364` - `MomentPass.run_once`: one `due_moments(start - 60, start + 360)` read, `gather` of the tasks, a report; nothing re-reads.
- `services/api/cotraining/app/moment/service.py:174-205` - one task's life: wait to `fire_at`, trigger, ack wait, drain, window, give-up at the window's end, grace, probe, missed. Longest 360 + 5 + 120 + 60 = 545 s (`settings.py`, `tests/test_settings.py:230-244`).
- `services/api/cotraining/app/moment/wake.py:38-53` - ring once per `moment_wake_interval_seconds` per process; `any_due` reads the same window.
- `services/api/cotraining/adapters/db/moment_jobs.py:34-50` - the due read: `scheduled`, `fire_at` in the window, and no `snap_now` row. A fired moment drops out of every later read, which is what makes the rolling re-read safe; a moment taken but not fired is returned again, so the pass needs its own `taken` set.
- `services/api/cotraining/adapters/azure/queue.py:73-79` - the put carries `messagettl` = `moment_wake_ttl_seconds`; the job never deletes a message.
- `infra/main.bicep:766-769` - tick: cron every 5 minutes, `replicaTimeout 240`: the 60 s hole. `infra/main.bicep:803-820` - moment job: `replicaTimeout 600`, `replicaRetryLimit 1`, `parallelism 1`, `maxExecutions 8`, `pollingInterval 5`, rule `azure-queue`, `queueLength '1'`. `infra/main.bicep:839` - the moment job's env is `tickEnv`.
- `services/api/cotraining/app/outbox.py:215-240,302-348` - drain claims `send_after <= now` and sends; no expiry. `outbox.py:242-253` - `give_up` returns false when another unit holds the row.
- `services/api/cotraining/adapters/db/outbox.py:41-48` - claim SQL selects `payload`; `adapters/db/grants.py:353-357` - `ct_api` inserts `payload`; `alembic/versions/0004_notification_outbox.py:52` - `last_error text NULL`, no check constraint.
- `services/api/cotraining/settings.py:104-116` - moment settings; `moment_wake_lead_seconds` is read by `tests/test_settings.py`, `scripts/spikes/s2/lib.mjs:22` (a comment on the old rows), `docs/spikes/S-2.md` and `docs/adr/0001-moment-scheduler.md`.
- `services/api/tests/app/test_moment_service.py:47-75` - `VirtualTime`, which runs several tasks on one virtual clock; `:292-302` - two executions of one moment fire it once; `:413-` - a pass with two close moments.

### External

- KEDA's default job scaling (new executions = queue length / target - running executions): not re-fetched in this round (no web tool use); it is assumption A1, and the S-2 raw file is the evidence actually relied on. UNVERIFIED for the behaviour at an execution's end while a message lives.

### Conventions Observed

- Delivery bookkeeping in the outbox writes no event and keeps the dedupe key (`outbox.py:39-47`) - the expiry gives up with an existing fixed code and writes none.
- Injected clock, no seeded random, no wall-clock in the domain (`tools.scan`); a pass reads the injected `Clock` at every step (`service.py:89-96`).
- Settings that mirror the Bicep are asserted against the template (`tests/test_settings.py:247-253`); a new setting joins the literal-scan set.
- Logs carry counts, class names and a lateness only, never `fire_at` or an id (`jobs/moment.py:9-10`).

## Alternatives Evaluated

### Alternative A: the tick rings every beat after a refused start

- Summary: drop the per-process rate limit (`wake.py:41`), so a ring is made every 5 s while a moment is due.
- Pros: no change to the pass.
- Cons: the tick cannot see a refused start; messages with a 30 s TTL pile up to about six live at once, and with six messages and no execution running the default rule starts up to six at once (second opinion B's claim that the review dismissed as shown by the S-2 data applies exactly here, with no execution running). Every one of them reads the same moments and loses the trigger race. Round 0's DECISIONS item 11 chose the rate limit for this reason. The 60 s tick hole is not closed either.
- Rejected because: cost and redundancy, with the hole unaddressed.

### Alternative B: the doorbell outlives a running execution (long TTL, or a consumed message)

- Summary: a ring made during a run stays on the queue until the run ends, so the scaler starts the next execution at once. Either a long `messagettl` (the job does not delete), or the job dequeues and deletes its own message.
- Pros: no change to the pass loop.
- Cons: a long TTL with no consumer starts an empty execution every poll until the message dies, which is the very loop F-m7 names, for 10 minutes; a consumed message needs a new queue adapter (get, delete with a pop receipt) and a new test surface in a path S-2 has never measured. The next execution still starts only after the first has ended, so a moment inside the first's tail is late by the whole tail.
- Rejected because: more new surface than the rolling pass, and the lateness is not better.

### Alternative C: a second message per ring, so a ring made while one execution runs still starts one

- Summary: put two messages, so `messages - running` stays above zero with one running.
- Pros: starts a concurrent execution.
- Cons: with none running it starts two, each waiting the same moments; it depends on the counting rule beyond what S-2 showed, and on `maxExecutions`.
- Rejected because: costs an extra execution on every ring and rests on an unmeasured counting rule.

### Alternative D: the pass admits whole tails only (full-tail rule)

- Summary: part of the selected approach with a stricter admission rule.
- Cons: the arithmetic above: a moment at about start + 386 s with the first execution busy to start + 570 s is 184 s late.
- Rejected because: it re-creates the loss at the handoff; trigger-time admission with a cut tail is the selected rule.

### Alternative E: the tick takes over the tail (the tick re-check of ARCHITECTURE 3.2 step 5)

- Summary: the pass ends after the trigger and the ack; the tick closes the window, gives the row up and writes `moment_missed`.
- Pros: the execution is short, so overlap nearly disappears; also closes decision 10.
- Cons: `ct_jobs` has no UPDATE on `snap_moments` and cannot read events back; the first-writer-wins for the missed record needs the grants slice (round 0's Open Decision 1, DECISIONS item 10). That is a schema/grant change, out of this round (no migration).
- Rejected because: needs a migration; recorded as the follow-up that retires the cut-tail loss.

## Open Decisions for the User

- Hosted proof of the handoff - the relay and the linger rest on the scaler starting an execution when a message is alive at the end of the running one (UNVERIFIED). Recommendation: accept for this round (the rolling pass and the expiry do not depend on it for A, B and the push); extend S-2 step 5b to count executions per ring and moments lost across back-to-back periods; David runs it with his next S-2 session. If the handoff does not hold, the fallback is a tick ring every `moment_wake_ttl_seconds` + a few seconds while a moment is due (at most one live message), with the tick hole still open.
- A moment admitted in the last 185 s of a pass can lose its `moment_missed` record - options: accept now (same class as DECISIONS item 10), or wait for the grants slice. Recommendation: accept now, record it in DECISIONS.
- `moment_wake_lead_seconds` (F-m8) - drop or keep. Recommendation: keep; the S-2 harness and the old rows read it (`scripts/spikes/s2/lib.mjs:22`), and dropping it touches the harness for no gain.
- The ADR-01 / THREAT-MODEL T22 record changes sit outside this repository and stay David's (round 0's Outstanding list).

## Potential Next Research

- The grants slice for `snap_moments` state (UPDATE where `status = 'scheduled'`) - Reason: it retires the lost `moment_missed` after a crash or a cut tail and gives the tick re-check. Reference: DECISIONS item 10, the plan's Open Decisions.
- The moment job's receipt check for `snap_now` (RT10) - Reason: unregistered-device receipts are never acted on from this sender. Reference: review RT10.
- Whether the doorbell's S-2 counts need a harness row of their own - Reason: step 5b reads the log by hand. Reference: `docs/spikes/S-2.md:53`.

### The 8 minors (disposition for the planner)

- F-m1 (RT3): closed by the drain expiry (change 5), with a test of a held row.
- F-m2 (RT4): cheap: mark it where a later consumer meets it, for example `PassReport.line()` names the probe (`probe=none`) while `NoCaptureYet` is wired, and a comment at `composition.py:450`; no behaviour change.
- F-m3 (RT5): rewrite the `wake.py` docstring: the tick rings at most once per tick process; coverage while an execution runs is the pass's rolling read and relay, and the claim carries its margin.
- F-m4 (RT11): cheap: a settings test pinning `moment_late_catchup_seconds` above the ring-to-start latency, the horizon equal to the interval plus the start budget, the pass deadline margin above the ack wait, and the admission limit below the replica timeout.
- F-m5 (RT12): a process item, not code: run the ended-session guard, the not-before-`fire_at` check and the missed record with the guard removed and record each failure in the changes log.
- F-m6 (RT13): fix the comment at `tests/app/test_moment_service.py:331` and add the no-device case (a rig with no registered device, drain gives up `no_device`).
- F-m7 (RT19): closed by the linger (change 4), not by shrinking the TTL (which would risk a ring dying before the next poll, unmeasured).
- F-m8 (RT26): keep (Open Decisions).
- Notes RT6 to RT10, RT14, RT15, RT20, RT21, RT24, RT25: not taken, except RT15 (a pass-level test of the report line with a lost and a skipped outcome), which the rolling-pass tests cover for free.
