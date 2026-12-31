<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp4-moment-job | agent: research:wp4-moment-job -->
# Research: wp4-moment-job (the moment job, E4-5)

**Commit:** e316212a355a1cd0230157395972a2a2e240cd0d
**Branch:** run/wp4-moment-job
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-moment-job; platform spec files read from C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/)
**Date:** 2026-12-31

CoTraining BUILD wave W15b. cotraining-D12 lifts D6's build lock, so the moment job (today an idle heartbeat, `services/api/cotraining/jobs/moment.py:1-17`) is built for real: it fires each drawn moment at its secret `fire_at`, enqueues the snap-now push through the outbox, waits for the foreground ack, and records a missed window. The S-2 hosted run (2026-12-29) showed that the KEDA queue rule starts an execution about 2 s after a put, whatever the message's visibility delay (`docs/spikes/results/S-2-jobs-moment-20261229T230357Z.json`, 9 of 9 trials), so ADR-01's delayed message cannot time the moment. This research chooses a timing mechanism that does not depend on it, and settles how the job stores state without a migration. Research only: no code was written.

## Scope and Success Criteria

- Scope in: `cotraining/jobs/moment.py` and a new `cotraining.app.moment` package (the fire, the ack wait, the window); a `Scheduler` port with one Azure Queue adapter (stdlib HTTP, no new dependency) and the tick step that calls it; the moment job's Bicep (database access and push switch only); `infra/verify.mjs` and its self-test; `docs/spikes/S-2.md` moment steps; `services/api/AGENTS.md`; `docs/DEPLOY.md`; a DECISIONS section; tests.
- Scope out: `apps/`, any deploy, `az`, `gh`, `eas` call or remote, a migration (see Open Decision 1), the `/v1/live` channel (parallel `wp4-live-channel`), the media pipeline and `snaps` table (parallel `wp4-media-pipeline`, revision 0016), the API-side read of an open moment, real users.
- Assumptions:
  - A1. The real-user lock stands (D12): everything runs with David and synthetic testers only; the push switch `COTRAINING_PUSH_SENDER` stays off by default.
  - A2. `snap_window_seconds` 120, `foreground_ack_seconds` 5, `snap_upload_grace_seconds` 60, `snap_trigger_tolerance_seconds` 15, `moment_wake_lead_seconds` 90 are the settings in force (`settings.py:89,92,104-106`). The tick cron is `*/5 * * * *` (`infra/main.bicep:129`).
  - A3. The one login `ct_jobs` serves tick, moment and media (ARCHITECTURE.md:282, TECH-SPEC ADR notes); the moment job reuses `tickSecretRefs` and `tickEnv` (`infra/main.bicep:477-511`).
  - A4. No Azure SDK is a runtime dependency and none may be added; the Expo adapter's stdlib `UrllibTransport` is the pattern (`composition.py:262-286`).
  - A5. Documentation from learn.microsoft.com (below) is correct as fetched; nothing hosted was run.
- Success criteria for this research:
  - the planner can begin without re-investigating the trigger mechanism, the state store, the ack path or the Bicep scope;
  - the selected approach is supported by cited evidence, with its accuracy against AC-4.7 stated as an expectation to be measured, not a result.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-moment-job --repo C:/dev/af-wt/wp4-moment-job --term wp4-moment-job --term moment_triggered --term AzureQueueScheduler` (run from the platform) exited 1 with 7 hits. Dispositioned: three pickaxe hits for `moment_triggered` (b1a5b55, dc05044, 2fab5ec, "dom-state-machines: round 1") are the landed pure state machine (`domain/snap_moment.py`), related and unrelated to the job; four worktree-file hits are sibling slices' research and plan text that name `wp4-moment-job` as a later slice (`wp4-media-pipeline` research, plan, review) or mention the `moment_triggered` frame (`wp4-live-channel` research). No branch, commit or worktree holds the job, the Scheduler or the queue adapter.
- Task kind: new - STAGE-INPUT `taskKind` is `new`; the job is the idle heartbeat today (`jobs/moment.py:12-13`).
- Premise: N/A - new work: there is no behaviour of today the task rests on. The S-2 finding it takes as input was read from the results file (below), not assumed.

## Research Questions

1. How can a moment trigger within `snap_trigger_tolerance_seconds` when a delayed queue message cannot time it?
2. What may the job read and write as `ct_jobs`, and where do triggered, ack and window state live with no migration?
3. How does the snap-now push go out at the moment, given the outbox is drained only by the tick?
4. How is the job idempotent under at-least-once execution and under two executions at once, and how is `fire_at` kept from the API role?
5. How does the ack wait work, and what does the job read it from?
6. What does the moment job's Bicep need, at the cheapest settings?
7. What does warm processing need, and can it be built now?

## Selected Approach

**Tick wake-up plus in-process wait: the tick puts one immediate, short-lived message on `moment-fires` when a moment is due within its next window; the job that the message starts reads the moments from Postgres and sleeps in-process to each `fire_at`.**

The mechanism, in numbers (all settings in `cotraining.settings`, none literal):

1. **Wake.** Each beat the tick lists the moments whose `fire_at` lies in `[now - moment_late_catchup_seconds, now + moment_horizon_seconds)`, where `moment_horizon_seconds = 300 (the tick period) + moment_start_budget_seconds (60)`. It needs no marker: if the list is non-empty it puts one message with no visibility delay and `messagettl` of 30 s. The message carries no moment id (`{"v":1}`): it is only a wake-up, and the work item is the database row, so a lost, duplicated or expired message loses nothing the next tick does not re-find, and nothing reaches the queue that names a moment or a time (T7).
2. **Start.** KEDA starts an execution about 2 s after the put (S-2: put 23:04:00, start 23:04:02). The job reads the same window of moments (`ct_jobs` holds SELECT on `snap_moments` including `fire_at`) and, for each moment in time order, sleeps in-process to `fire_at`: a loop of bounded sleeps (at most 1 s) that re-reads the injected `Clock` and exits the loop when `now >= fire_at`, so a suspended or slow clock is corrected at every step and sub-second accuracy needs no timer.
3. **Fire.** At `fire_at` it runs the Start-of-moment command (below). The window runs from the actual trigger (`domain/snap_moment.py` `_trigger`: `window_ends_at = cmd.at + snap_window_seconds`), as ADR-01 says.
4. **Bound.** The job's run is at most `horizon + foreground_ack_seconds + snap_window_seconds + snap_upload_grace_seconds` = 360 + 5 + 120 + 60 = 545 s of the 600 s `replicaTimeout` (`infra/main.bicep:803`). A `moment_job_budget_seconds` guard (540) stops the job taking a moment whose end would pass it; the tick re-check (item 8) covers that case.
5. **Expected accuracy against AC-4.7.** The trigger is written within about 1 s of `fire_at` whenever the execution starts before `fire_at`, which the tick guarantees for every moment already drawn one tick earlier: a moment drawn at Start is at least `snap_edge_margin_minutes` (5 min) after `started_at` (`settings.py:90`, AC-4.6), the next tick is at most 5 min after Start, and the lead of 60 s covers the 2 s start and the container's cold start. The residual case is a moment in `[tick, tick + ~start time)` drawn in the preceding interval (a first moment within a few seconds of the minimum margin): its job starts late and the trigger is late by the start latency, which `moment_fire_lateness_seconds` records (ADR-01 Consequences). The push follows the trigger by `foreground_ack_seconds` (5 s) plus the Expo hop, so inside the 15 s tolerance (AC-4.7) when the Expo hop is under about 9 s; the foreground frame is at the trigger. These are expectations. The next hosted run measures them (S-2 moment steps below); the stated pass is 50 of 50 triggers within 15 s of `fire_at`.
6. **State, with no migration.** `ct_jobs` has only SELECT on `snap_moments` (`grants.py:591-594`), and only INSERT of content columns plus SELECT of `seq` on `domain_events` (`grants.py:83-90`): it can write an event and cannot read one. So the job keeps no state it must read back in a table it cannot read. The durable, readable markers are (a) the outbox row, whose `dedupe_key` is UNIQUE (`outbox.py:82-87`) and readable by `ct_jobs` (`grants.py:335-343`), and (b) arithmetic on `fire_at` and the clock. The Start-of-moment command is one `run_command` (AC-X2): in one transaction it takes `pg_try_advisory_xact_lock(hashtextextended(<moment_id>, 0))`, then enqueues the snap-now push (below) and writes the one event `moment_triggered` (ids, `window_ends_at` and `at`; never `fire_at`, a count or the seq). The unique `dedupe_key` `snap_now:<moment_id>:<owner_id>` is the first-writer-wins of ADR-01's conditional transition: a second execution (concurrent: the lock is refused, so it skips; repeated after the first finished: `enqueue_push` returns false) writes nothing and no event, which is the AC-X3 guard of the other steps. AC-7.6 (once per moment) holds by construction, and `may_send_snap_now(session_ended_at, already_sent_for_moment)` (`domain/notify.py:296-300`) is its pure guard: a moment whose session has ended is refused before the enqueue and marks `moment_missed (not_reached)` (ARCHITECTURE 3.3).
7. **The push, drained by the job.** The tick drains the outbox once per beat, so a row enqueued at the moment would wait up to 5 minutes, longer than the 120 s window. The job therefore drains itself: `enqueue_push(... trigger=snap_now, policy=exempt, due_at=fire+foreground_ack_seconds)` writes the row with `send_after` after the ack wait, and the job calls `OutboxDrainer.drain_once` (built with `composition.build_outbox_drainer(build_push_sender())`, the tick's wiring) when that instant passes. `snap_now` is `exempt` (`notify.py:116`), so quiet hours never hold it (`release_at` returns `due_at` for `exempt`), and the Expo adapter already sends `priority: high` with sound (`adapters/push/expo.py:143-146`). With the switch off (`COTRAINING_PUSH_SENDER` unset, the default) the sender is `None`, the job still enqueues, and nothing is ever sent, as for the tick (D6/D12). The drain claims the oldest due row with `FOR UPDATE SKIP LOCKED` (`outbox.py:57`), so the tick's drain and the job's never send a row twice.
8. **Ack wait.** `foreground_ack_seconds` (5) is the wait the architecture names (ARCHITECTURE 3.1: "If no `moment.ack` arrives within `foreground_ack_seconds`, the job sends the snap-now push"). An ack cannot be read back from `domain_events` (above), so the ack is a `pg_notify('ct_moment_ack', '<moment_id>')` that the API's live handler issues on a valid `moment.ack` frame (it may also write a `moment_acked` event for the record); the job holds a `LISTEN ct_moment_ack` connection opened before the trigger is written, so no ack can precede it. On an ack the job cancels its own push: the outbox row's drain bookkeeping `given_up_at` is set by the job (`ct_jobs` already updates the drain columns, `outbox.py:9-10`) with a new closed `last_error` code `foreground_acked` added to `ERROR_CODES`; the dedupe key stays, so the moment is still sent at most once. With no ack, the row goes at `send_after`. The API side of the ack lands with the live channel (it is not built in this tree, `grep pg_notify` finds nothing in `cotraining/`), so until then no ack ever arrives and the push always goes: the safe default, and a foreground phone gets both a frame and a banner. The job reads the ack through a small `AckWaiter` port, with a never-acks fake and the LISTEN adapter.
9. **Window and missed.** After the trigger the job waits to `window_ends_at + snap_upload_grace_seconds` and then marks the moment missed with one `moment_missed (window_expired)` event, unless a `CaptureProbe` port says a snap exists. No snap can exist yet (no pairing route, no `snaps` table in this tree, `wp4-media-pipeline` is migration 0016, media research A3), so the production probe answers "none" and the sibling slice's integration switches it to its `snaps` read; a missed window recorded after a later capture would be wrong, so the plan must make the probe a required argument with no default. A moment still `scheduled` when its session ends is `moment_missed (not_reached)`; the session end already exists (`CheckInService` end) and the plan's tick re-check (ARCHITECTURE 3.2 step 5) runs the same two checks for moments the job did not finish (`moment_job_budget_seconds`, a crash after `replicaRetryLimit` 1, a message never put). Re-checks write one `moment_missed` only when no `moment_missed` event was written; since an event cannot be read back, the guard is the outbox row's existence plus `window_ends_at + grace < now`, and a second event for a moment is accepted as a known duplicate of an append-only log (see Open Decision 2).
10. **Warm processing is a port, not wired.** ADR-03 has the job process the pair while it waits for the window and grace. No pair can arrive (no `POST /snaps`, no `snaps` rows, no `MediaProcessor` in this tree; the media research plans one) so the job takes a `WarmProcessor` port called each second of the wait, with a no-op default, and the media job remains the backstop (ADR-03 consequences). The spec does not ask for warm processing of its own: AC-4.13 states the 10 s p90 and ADR-03 chose the warm path to meet it.
11. **Bicep, only what the mechanism needs.** The moment job gets `secrets: tickSecretRefs` and `env: tickEnv` (database URL as `ct_jobs`, the push switch and the optional Expo token by reference), where it has `vaultSecretRefs` and `sharedEnv` today (`infra/main.bicep:~820, ~833`). Nothing else changes in the template: the queue, the KEDA rule (`queueLength '1'`, `pollingInterval 5`), `maxExecutions 8`, `replicaTimeout 600`, 0.5 CPU and 1 GiB and `replicaRetryLimit 1` stay as they are, so no SKU, replica, retention or size changes. The tick job already carries `AZURE_CLIENT_ID` and `CT_STORAGE_ACCOUNT` through `sharedEnv` and the shared identity already holds Storage Queue Data Contributor on the account (`main.bicep:143, 390-398`), so the tick's put needs no new role or variable. `infra/verify.mjs` now refuses database access on the moment job (`verify.mjs:293, 312`; self-test `:535-545`); the plan updates that rule and its negative controls so the moment job may carry exactly `tickSecretRefs` and `tickEnv` and still refuses the api's and the migrate job's references and any role password. Cost: executions only when a moment is due within 6 minutes, each lasting its wait plus the window; zero while no session is live (idle cost unchanged).
12. **Locally.** Without `COTRAINING_DATABASE_URL` the job stays the idle heartbeat (compose's healthcheck depends on the heartbeat file, `jobs/moment.py`, `infra/compose.yaml:47-49`); with it and no queue configured, a `--poll` mode runs the same loop every `moment_poll_seconds` (the `PgScheduler` ADR-01 names), which the tests and a local session use.

**Rationale:** The S-2 result removes the only mechanism that ADR-01 gave for timing; what it leaves is a cheap, working wake (the execution does start about 2 s after a put, and the job role holds the grant to read `fire_at`). Putting the wait inside the process turns the queue into a doorbell, and the database into the work list, so message loss, duplication and the early start are all harmless, and accuracy rests on the process's own clock rather than on KEDA. The tick already runs every 5 minutes with `ct_jobs` and the outbox, so the doorbell needs no new schedule. State is kept in the two stores the job can already read, with no revision, as the task requires.

**Pattern reference:** the tick's step shells and builders (`jobs/tick.py:139-166`, `composition.py:346-362`); `enqueue_push` inside `run_command` (`app/outbox.py:96-145`) as `NotifyTick` uses it (`app/notify/tick.py:160-190`); the injected-transport adapter pattern of `adapters/push/transport.py` and `composition.build_push_sender` (`composition.py:262-286`); frozen-row-count and fake style of `tests/app/test_notify_tick.py`.

**Implementation impact (preview, not a plan):**

- `cotraining/app/moment/` (new): the fire command (`MomentService`), the wait loop, the `AckWaiter`, `CaptureProbe` and `WarmProcessor` ports, the settings use; `app/ports.py` (`MomentStore` read port: moments in a window, `fire_at` revealed only to the job; `Scheduler` port); `domain/notify.py` (`snap_now` row `immediate` instead of `unwired`, `tests/app/test_notify_policy_table.py` and its producer test).
- `cotraining/adapters/db/snap_moments.py` (a `ct_jobs`-only read), `adapters/azure/queue.py` (new: Put Message over `urllib` and the Container Apps identity endpoint, injected transport and clock), `adapters/db/moment_ack.py` (the LISTEN connection), `composition.py` (builders), `jobs/moment.py`, `jobs/tick.py` (the wake step), `settings.py` (new numbers), `app/outbox.py` (`foreground_acked`).
- `infra/main.bicep` (two lines), `infra/verify.mjs` and its self-test, `docs/spikes/S-2.md`, `docs/DEPLOY.md`, `services/api/AGENTS.md`, `docs/DECISIONS.md`, tests (the unit fakes; a real-Postgres twin for the advisory lock and the dedupe; no hosted call).

## Evidence

### Codebase

- `services/api/cotraining/jobs/moment.py:1-17` - the moment job is `run_job("moment", DEFAULTS)`, an idle heartbeat; `jobs/heartbeat.py:46-68` the loop shell.
- `services/api/cotraining/domain/snap_moment.py:12-18, 140-170, 194-209` - the pure machine: `fire_at` is a `SecretInstant`; `Trigger` before `fire_at` is refused like an illegal pair; the window is `cmd.at + snap_window_seconds`; `ExpireWindow` is refused `too_early` while the window is open; `MarkNotReached` is allowed only from `scheduled`.
- `services/api/alembic/versions/0015_snap_moments.py:60-92, 96-111` - the table has `triggered_at`, `window_ends_at`, `delivery`, `status`, `missed_reason`; grants: `ct_api` INSERT only, `ct_jobs` SELECT only, `ct_readonly` all but `fire_at`. No index on `(status, fire_at)`; "the moment job's slice owns its access path" (`:24-25`).
- `services/api/cotraining/adapters/db/grants.py:83-90, 329-343, 591-594` - `ct_jobs`/`ct_api` on `domain_events`: INSERT of content columns and SELECT `seq` only; on `notification_outbox` `ct_jobs` has DELETE and column SELECT incl. `dedupe_key`; on `snap_moments` SELECT only for `ct_jobs`.
- `services/api/cotraining/app/outbox.py:96-145, 193-205` - `enqueue_push` (dedupe key `<trigger>:<entity>:<recipient>`, `release_at` for quiet hours) and `drain_once` (claim per row). `adapters/db/outbox.py:57-61` - `claim_next` uses `FOR UPDATE SKIP LOCKED`.
- `services/api/cotraining/domain/notify.py:116, 296-300` - `snap_now`: self recipient, `unwired`, `exempt`, no opt-out; `may_send_snap_now` is the AC-7.6 guard "wired to nothing before the moment job exists". `domain/push_copy.py:190-` holds the `snap_now` copy (da, en, three variants).
- `services/api/cotraining/adapters/push/expo.py:143-146` - every non-silent message goes `priority: high` with `sound: default`. `composition.py:262-286` - `build_push_sender` is `None` unless `COTRAINING_PUSH_SENDER=expo`; `build_outbox_drainer(sender)` is `None` without a sender.
- `services/api/cotraining/jobs/tick.py:188-198, 212-300` - the tick drains once per beat; its `main` builds the steps from composition builders that are `None` without a database.
- `services/api/pyproject.toml:6-16` - runtime dependencies are fastapi, uvicorn, sqlalchemy, asyncpg, alembic, tzdata, pyjwt, cryptography, websockets; no Azure SDK, `httpx2` is dev-only. Hence a stdlib REST put.
- `services/api/cotraining/settings.py:87-106` - the numbers named above (`snap_window_seconds` 120, `snap_edge_margin_minutes` 5, `snap_trigger_tolerance_seconds` 15, `moment_wake_lead_seconds` 90, `foreground_ack_seconds` 5, `snap_upload_grace_seconds` 60).
- `infra/main.bicep:125, 143, 390-398, 477-511, 748-790, 794-848` - the queue name, the Queue Data Contributor role on the storage account, `tickSecretRefs` and `tickEnv`, the tick job (cron `*/5 * * * *`, `replicaTimeout 240`), the moment job (event trigger, `replicaTimeout 600`, `replicaRetryLimit 1`, `maxExecutions 8`, `pollingInterval 5`, `queueLength '1'`, `secrets: vaultSecretRefs`).
- `infra/verify.mjs:289-312, 413-432, 535-545` - the rule that the moment and media jobs carry no database access, and its negative controls.
- `docs/spikes/results/S-2-jobs-moment-20261229T230357Z.json` (verdicts) and `docs/spikes/S-2.md:111-120` - 9 of 9 trials had an early start about 2 s after the put and about 88 s before `timeNextVisible`; no second execution started in the 300 s match window; `job-moment-lead` and `job-moment-fires` failed ("a delayed queue message cannot time the moment").
- `docs/spikes/S-2.md:13-14, 50, 57, 83` - the moment rows and steps the next run must change; step 12 notes that "a message left on a queue keeps starting executions".
- `docs/DECISIONS.md:1074-1090` (W12a, wp4-session-start-draw) - item 5 ("a later slice may add an internal event if the moment job needs one"), item 8 (`fire_at` unreadable by the API), item 11 (the Scheduler, the moment job, the push at a moment and the `snap_moments` UPDATE grants are named follow-ups).
- `docs/DEPLOY.md:19, 31, 49` - names the moment job and says the moment and media jobs get no database secret (to update).

### Platform record (read-only; AgentFabrikken `delivery/cotraining/`)

- `SPEC.md:161, 164, 202` - AC-4.7 (trigger within `snap_trigger_tolerance_seconds`, window `snap_window_seconds` from the trigger), AC-4.10 (background push loud, exempt from quiet hours, a window with no capture is `missed`), AC-7.6 (once per moment, never for an ended session).
- `design/ARCHITECTURE.md:108-147, 149-156, 340` - the flow; "If no `moment.ack` arrives within `foreground_ack_seconds`, the job sends the snap-now push"; 3.2 steps 2, 4 and 5 (outbox key, stay alive to window plus grace, mark missed and re-check by tick); E4-5 is "fire, ack wait, push fallback, warm processing".
- `design/TECH-SPEC.md:62-70, 76-79, 112-125` - ADR-01 (the part this slice replaces: "puts `{moment_id}` on `moment-fires` with visibility `fire_at - moment_wake_lead_seconds`"; Consequences: lateness is logged and the window runs from the actual trigger), ADR-03 (warm processing; media job as backstop), the config keys.
- `design/PATTERNS.md:47-48, 67-68` - `fire_at` never in an event, log, frame or push; one `409 moment_not_open` for every refusal; upload URL only for a `triggered` moment inside its window.
- `THREAT-MODEL.md:55, 59, 60, 89` - T7 (schedule leak), T11, T12 (triggers only from the server), T22 (the snap-now push capped, only the tick sends it, revocable by ending the session).
- `decisions/2026-12-31-2.md` - D12: builds the moment job; "the S-2 moment-job finding is a design input to wp4-moment-job".

### Sibling slices read (parallel, same wave; not merged into this tree)

- `wp4-live-channel` research (`.rpi-tracking/research/2026-12-31/wp4-live-channel-research.md`): one `ct_live` channel published from `run_command` by a new `UnitOfWork.notify`; frames come from an allow-list `signals_for(event)`, and "`moment_triggered` ... added by `wp4-media-pipeline` and the moment job". It handles no `moment.ack` frame in scope.
- `wp4-media-pipeline` research: migration 0016 (`snaps`); "the moment job's slice owns the moment-side grants"; it also wants `database-url-jobs` on the media job, which touches `infra/verify.mjs` and `main.bicep` as this slice does.

### External

- WebFetch: https://learn.microsoft.com/en-us/rest/api/storageservices/put-message - `POST https://<account>.queue.core.windows.net/<queue>/messages?visibilitytimeout=<s>&messagettl=<s>`, body `<QueueMessage><MessageText>..</MessageText></QueueMessage>`, 201 on success, `messagettl` positive seconds (default 7 days), `Authorization` and `Date` or `x-ms-date` required, `x-ms-version` optional but needed for `visibilitytimeout` (2011-08-18 or later); markup in the text must be Base64 (verified 2026-12-31).
- WebFetch: https://learn.microsoft.com/en-us/azure/container-apps/managed-identity - the token endpoint is `GET $IDENTITY_ENDPOINT?resource=<uri>&api-version=2019-08-01&client_id=<id>` with header `X-IDENTITY-HEADER: $IDENTITY_HEADER`; for a user-assigned identity one of `client_id`, `principal_id`, `object_id` or `mi_res_id` is required, otherwise the token service tries the system identity; the scale rule can authenticate with `identity` (verified 2026-12-31). VERIFY in the plan: that the Storage data plane accepts that token as `Authorization: Bearer` with `x-ms-version` of 2017-11-09 or later, and the audience `https://storage.azure.com/`. Not fetched here; the first hosted run (S-2 step below) is its test.

### Conventions Observed

- One command, one event, in the command's transaction, with outbox and projection writes through the unit - `app/events.py:1-16`, `app/outbox.py:3-8`.
- A new trigger gets a `POLICY` row and a producer test in the same slice - `services/api/AGENTS.md:106` (the table says `snap_now` is `unwired` today).
- A job step is `None` without `COTRAINING_DATABASE_URL`, and never uses a seeded random source - `composition.py:340-362`.
- Never write `notification_outbox` any other way than `enqueue_push` - `services/api/AGENTS.md:105`.
- Frozen revisions, grants declared in `grants.py` in the same slice - `0015_snap_moments.py:46-49`; this slice adds none.
- A hosted-only measurement is a S-2 row with a stated threshold, run by David - `docs/spikes/S-2.md:5-15`.

## Alternatives Evaluated

### Alternative A: a Schedule-triggered moment job every minute

- Summary: change `triggerType` to `Schedule` (`* * * * *`); each execution reads moments due in the next ~90 s and sleeps to them. No queue put code in the tick.
- Pros: no queue client; accuracy by the process clock; independent of KEDA.
- Cons: 1,440 executions a day whether or not a session is live, each paying a cold start (about 4 s at 0.5 vCPU and 1 GiB, about 86,000 vCPU-s and 172,000 GiB-s a month by arithmetic here, against the shared monthly free grant, an estimate and not verified); a changed `triggerType` replaces the job (the media research notes the same, to confirm with a what-if); a 60 s floor on granularity.
- Rejected because: it spends every minute to find a moment that exists in a few minutes of a day, where Selected costs nothing while no session is live, and ARCHITECTURE says nothing should be always on (TECH-SPEC ADR-01 Context). It is the named fallback if David refuses a queue put from the tick (Open Decision 3).

### Alternative B: put one delayed message per moment at Start, as ADR-01 says

- Summary: the API puts `{moment_id}` with `visibilitytimeout = fire_at - lead` at Start.
- Pros: the original design; no tick step.
- Cons: contradicted by S-2: the KEDA rule counts a not-yet-visible message and starts an execution about 2 s after the put, about 88 s early (9 of 9 trials); the API would also need the queue client and the `fire_at` it cannot read (it has no SELECT, `0015_snap_moments.py:96-99`).
- Rejected because: the measured result; and a put from the API breaks "no route, field or log line exposes a moment's time" more easily than a put from `ct_jobs`.

### Alternative C: put at Start with no delay and let the job wait in-process

- Summary: the API puts an immediate message per moment at Start; the job starts at once and sleeps to `fire_at`.
- Pros: no tick step; removes the tick-period lead.
- Cons: the first moment is at least 5 minutes after Start and a later one up to hours away (`session_max_hours` 4), far beyond `replicaTimeout 600`; the API cannot read `fire_at` to decide which messages to put.
- Rejected because: the wait would not fit the replica timeout (`main.bicep:803`).

### Alternative D: a KEDA PostgreSQL scale rule on due moments

- Summary: replace the queue rule with a `postgresql` rule counting moments due in the next minute.
- Pros: no put code; no queue; the table is the trigger.
- Cons: a new scaler type the project has not measured; it needs a database credential in the scale rule (a second place for the `ct_jobs` secret) and KEDA polling the database every `pollingInterval` while idle; one execution per counted moment is unspecified for repeats, and S-2 shows nothing about it.
- Rejected because: it moves the unmeasured behaviour that failed in S-2 to another scaler, with more secrets, and nothing in the record has validated it.

### Alternative E: add `snap_moments` UPDATE grants (a migration) and keep state in the table

- Summary: revision 0016-or-later grants `ct_jobs` UPDATE on `status`, `triggered_at`, `window_ends_at`, `delivery`, `missed_reason`, and `ct_api` SELECT of the same, as the architecture's flow assumes (ARCHITECTURE.md:126-131).
- Pros: matches the diagrams; the API can read the open moment; `UPDATE ... WHERE status='scheduled' RETURNING` is a simple first-writer-wins.
- Cons: a migration (forbidden by the task unless unavoidable) in a wave where `wp4-media-pipeline` already owns 0016; it widens `ct_api`'s grants over a table whose point is that the API reads nothing.
- Rejected because: the job itself does not need it (Selected, item 6). It is still needed for the API to read an open moment and bind uploads to it; that is Open Decision 1.

### Alternative F: wait the ack in the database instead of NOTIFY

- Summary: the API writes the ack into the outbox or an event and the job polls it.
- Rejected because: `ct_jobs` cannot read events (`grants.py:83-90`), and an ack written as an outbox row would be drained and sent (`app/outbox.py` takes every row), so it would need a marker the drain skips, which `AGENTS.md:105` forbids writing by hand.

## Open Decisions for the User

1. **A grants migration for the API's side of a moment.** This job needs none. But the open-moment read (`GET /sessions/{id}` returning the moment id and `window_ends_at`), the upload-URL binding to a `triggered` moment (PATTERNS 67), `POST /snaps` pairing and `delivery = foreground_auto` all need `ct_api` to read some `snap_moments` columns (never `fire_at`) and `ct_jobs` to write the state columns. Options: (a) a later slice (media or the pairing slice) adds revision 0017 with those grants, and the job then also updates the columns; (b) the job keeps its event-and-outbox state for good. Recommendation: (a), kept out of this slice, with the job's events as the state it writes until then. If the planner finds that a state this slice must write cannot be stored in the outbox or an event, it stops at plan and says why.
2. **A duplicate `moment_missed` event in an append-only log.** The job and the tick re-check cannot read events back, so a rare second `moment_missed` for a moment is possible (the job finished late and the tick ran). Options: accept the duplicate (consumers key on `moment_id` and take the first); or give the tick re-check an outbox-row guard such as an extra non-sent marker row. Recommendation: accept, and say so in DECISIONS.
3. **The tick puts onto the queue.** It gives the tick one new outbound call, to the storage account, with the existing identity and role. If David prefers no queue client in the tick, Alternative A is the fallback at an estimated monthly cost above and a job replacement. Recommendation: the queue wake-up.
4. **Landing order with `wp4-live-channel`.** The ack publish (`pg_notify('ct_moment_ack', ...)` on a `moment.ack` frame) and the `moment_triggered` entry in the live channel's allow-list `signals_for` are one line of each slice's code; they cannot land in this tree before the channel does. Recommendation: this slice lands the job, the `AckWaiter` port and the contract in DECISIONS and AGENTS.md; the channel (or its next round) adds the frame and the `signals_for` row, and a test in whichever lands second asserts both ends. Until then the push always goes.
5. **The `moment_horizon_seconds` and `moment_start_budget_seconds` numbers** (360 and 60). They are derived from the tick period and the S-2 start of about 2 s plus a container start that S-2 did not isolate (the pull rows `pull-time` are unmeasured). Recommendation: ship 60 s, let the next hosted run measure start latency from the put, and set the lead from its p90. Note: the cron is a 5-minute `Schedule`; a late tick shifts every window by its lateness.
6. **Concurrent infra edits.** `wp4-media-pipeline` also changes `infra/verify.mjs` and the media job's wiring. Recommendation: keep this slice's edits to the moment job's two assignments and its own verify rule, so an integration rebase is two appends.

## Potential Next Research

- API-side moment reads and the 0017 grants - Reason: Open Decision 1. Reference: ARCHITECTURE.md:126-131, `0015_snap_moments.py:24-25`.
- A Start-time wake-up for a first moment close to the 5-minute margin - Reason: the residual late-start case in Selected item 5. Reference: `settings.py:90`, TECH-SPEC ADR-01 Consequences.
- Snap pairing, `moment_captured`, and the `CaptureProbe` and `WarmProcessor` adapters - Reason: items 9 and 10 are ports until `snaps` exists. Reference: `wp4-media-pipeline` research A3.
- Measured start latency, cold start and image pull time of the moment job - Reason: Open Decision 5. Reference: `docs/spikes/S-2.md` pulls step.
- A queue-depth or tick-late alarm - Reason: a missed tick means a late or missed trigger. Reference: TECH-SPEC metrics line 111 (`moment_fire_lateness_seconds`).

## S-2 changes the plan makes (docs/spikes/S-2.md, moment steps)

- Rows: `job-moment-lead` becomes "an execution started by an immediate message with a 30 s time to live starts within `moment_start_budget_seconds` (60 s)" (start minus put), and `job-moment-fires` becomes "50 of 50 triggers are written within `snap_trigger_tolerance_seconds` (15 s) of the drawn instant", measured from the job's own `moment_triggered` lateness log line, not from a visible time. The "early start" rows and VERIFY item are closed as contradicted-and-superseded by the 2026-12-29 results.
- Step 5 puts an immediate message (no `visibilitytimeout`, `messagettl` 30), against a synthetic moment row inserted by the harness, and reads the trigger from the job's lateness line; the 4-minute trial length falls to about 2 minutes; the cleanup deletes the message and stops the execution as now.
- Precondition: the job needs `database-url-jobs`; the run is a synthetic session on the hosted dev database only.
