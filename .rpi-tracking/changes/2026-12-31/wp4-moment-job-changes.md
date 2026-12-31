<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp4-moment-job | agent: implement:wp4-moment-job -->
# Changes: wp4-moment-job (the moment job, E4-5; W15b)

**Related plan:** `.rpi-tracking/plans/2026-12-31/wp4-moment-job-plan.md`
**Related research:** `.rpi-tracking/research/2026-12-31/wp4-moment-job-research.md` (commit e316212)
**Implementation date:** 2026-12-31
**Cadence:** run-to-handoff (unattended; STAGE-INPUT `autonomy` pause applies to the workflow's gates, not to phase pauses inside Implement)
**Worktree:** `C:/dev/af-wt/wp4-moment-job` (repository `C:/dev/cotraining`, branch `run/wp4-moment-job`, base `e316212`). Rules from its `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` and `infra/AGENTS.md`; verification command from its CLAUDE.md (`node scripts/check.mjs`). Installed as CLAUDE.md says (`uv sync --project services/api`, `npm ci`).

## Summary

The moment job is built: the tick rings it, and the job times each moment itself. A delayed queue message cannot time a moment (S-2, 2026-12-29), so the queue is now only a doorbell. When a drawn moment is due within the 6-minute horizon, each tick beat puts one `{"v":1}` message with a 30 s time to live on `moment-fires`, at most once per 5 minutes per tick process. The queue client is stdlib HTTP with the managed-identity token, and the message holds no moment id and no time. The execution that starts reads the due moments as `ct_jobs` and runs each moment as its own asyncio task. Each task waits in 1 s bounded steps against the injected clock until `fire_at`. Then one `run_command` re-reads the session under its week lock, refuses an ended session, enqueues the `snap_now` push through `enqueue_push` with the `exempt` policy `notify.POLICY` gives it, and writes `moment_triggered`. After that the task waits for the foreground ack (`NeverAcks` until the live channel exists). With no ack it drains the outbox itself; on an ack it gives the row up (`foreground_acked`). It calls the warm processor (a no-op for now) each step through the window, gives an unsent row up when the window closes (`window_closed`), and records `moment_missed (window_expired)` after the grace unless the capture probe (`NoCaptureYet` until the media pipeline replaces it) finds a capture. No migration: the snap-now row's UNIQUE `dedupe_key` is the first-writer-wins marker. A second execution, concurrent or later, writes nothing, which the fake tests and the real-Postgres tests show. `fire_at` reaches no event, no log line and no queue message, and `ct_api` cannot run the read. The moment job's Bicep gets the tick's references and env, and nothing else changes. `infra/verify.mjs`, `services/api/AGENTS.md`, `infra/AGENTS.md`, `docs/DEPLOY.md`, `docs/spikes/S-2.md` (new rows `job-moment-wake` and `job-moment-trigger`, step 5 with `--lead 0`, step 5b) and a W15b DECISIONS section (14 items, with the mechanism and its expected accuracy against AC-4.7) are updated. `node scripts/check.mjs` passes with the slice staged (Validation).

## Changes

### Added

- `services/api/cotraining/app/moment/__init__.py`: the package docstring.
- `services/api/cotraining/app/moment/service.py`: `sleep_until`; the production placeholders `NeverAcks`, `NoCaptureYet` and `NoWarmProcessing`; `MomentService.run` (the wait, the trigger command, the lateness log, the ack wait, the drain or give-up, the window with warm processing, the window-close give-up, the missed record); `MomentPass.run_once` (one task per moment, `PassReport` counts, failures by class); `MomentOutcome`; `MomentConflict`.
- `services/api/cotraining/app/moment/wake.py`: `MomentWakeStep.beat` (rate-limited doorbell; `woken`, `rate_limited`, `none_due`).
- `services/api/cotraining/adapters/db/moment_jobs.py`: `SqlMomentJobStore` (`due_moments`, `any_due`), `ct_jobs` only; `fire_at` wrapped in `SecretInstant` at the read site.
- `services/api/cotraining/adapters/azure/__init__.py`, `services/api/cotraining/adapters/azure/queue.py`: `AzureQueueWake` (identity token, Put Message with `messagettl`), `UrllibQueueTransport` (https, or http to loopback only), `QueueWakeError` (stage and status only).
- `services/api/tests/app/test_moment_service.py`: 16 cases on the fakes with a virtual clock (the producer test for `snap_now`, trigger at `fire_at`, no `fire_at` in logs or payloads, exempt in quiet hours, sequential and concurrent idempotency, ended session, ack, window close, capture, grace, warm, switch off, late start, two close moments in one pass, a failure named by class).
- `services/api/tests/app/test_moment_wake.py`: no due moment, once per interval, a failed ring retried.
- `services/api/tests/azure/__init__.py`, `services/api/tests/azure/test_queue_wake.py`: the token request, the put URL (`messagettl=30`, no `visibilitytimeout`), the body `{"v":1}`, failures without the token, the repr, the loopback rule. No network.
- `services/api/tests/db/test_moment_job_store.py`: real Postgres. `ct_jobs` reads in time order with a half-open window, `ct_api` gets 42501 on the read, a fired moment is not due again (one exempt row, one `moment_triggered`, one `moment_missed`), two concurrent trigger commands give one row and one event, an End after the read is honoured by the command.
- `services/api/tests/test_moment_job.py`: the job shell (idle without a pass, one pass with a heartbeat and a count line, a failed pass named by class with exit 1).
- `.rpi-tracking/changes/2026-12-31/wp4-moment-job-changes.md`: this log.

### Modified

- `services/api/cotraining/settings.py`: eight moment-job settings (W15b decisions 3 and 12), and the comment that `moment_wake_lead_seconds` is superseded.
- `services/api/cotraining/domain/notify.py`: `snap_now` is `Timing.immediate` (still `exempt`, no opt-out); module doc; `may_send_snap_now` docstring.
- `services/api/cotraining/app/ports.py`: section "Moment job": `DueMoment`, `MomentJobStore`, `MomentWake`, `AckWaiter`, `CaptureProbe`, `WarmProcessor`; `field` import.
- `services/api/cotraining/app/outbox.py`: codes `FOREGROUND_ACKED`, `WINDOW_CLOSED` in `ERROR_CODES`; `OutboxDrainer.give_up(record_id, code)`; a "Give up" paragraph in the module doc.
- `services/api/cotraining/composition.py`: `build_moment_pass`, `build_moment_wake`, the wake environment names.
- `services/api/cotraining/jobs/moment.py`: `run_moment` (one pass, or the W0 idle heartbeat without a database); `main`.
- `services/api/cotraining/jobs/tick.py`: the `_wake` shell first in each beat; `wake` on `beat_loop` and `run_tick`; `WAKE_OFF`; `main` passes `build_moment_wake(DEFAULTS)`; module doc.
- `services/api/tests/test_settings.py`: the eight keys in `EXPECTED`, the key count 108 to 116, `test_moment_job_run_fits_its_replica_timeout`, `test_moment_queue_and_timeout_match_the_template`.
- `services/api/tests/app/test_notify_policy_table.py`: `snap_now` leaves `UNWIRED`, its producer test named; one test renamed.
- `services/api/tests/app/test_outbox_drain.py`: the two codes in the fixed set; three `give_up` tests.
- `services/api/tests/test_tick.py`: `WAKE_OFF` in the five `run_tick` log expectations and the idle-heartbeat one; `main`'s fake takes `wake`; three wake tests (first in each beat, a failing wake does not stop the beat, `WAKE_OFF`).
- `services/api/tests/test_composition.py`: the builders are `None` without their environment; the wake is `None` without the identity variables.
- `infra/main.bicep`: the moment job's `secrets: tickSecretRefs` and `env: tickEnv`, and the two comments. Nothing else.
- `infra/verify.mjs`: the moment job must carry exactly `tickSecretRefs` and `tickEnv` and nothing else that gives database access; the media job keeps the old rule; the doc comments; the self-test fixture and cases (`momentWith`; new positive and negative cases; the api-refs and role-password cases now sit beside the tick refs).
- `scripts/secret-scan.mjs`: one allowlist value entry (see Additional or Deviating Changes).
- `docs/DECISIONS.md`: "W15b decisions (slice wp4-moment-job, 2026-12-31)", 14 items, before "David's decisions".
- `docs/spikes/S-2.md`: `job-moment-lead` and `job-moment-fires` marked superseded; new rows `job-moment-wake` and `job-moment-trigger`; precondition 4 (no live session during step 5); step 5 with `--lead 0`; new step 5b; step 12's peek note; a VERIFY item for the bearer token.
- `docs/DEPLOY.md`: the moment job's references (line 31, line 49 and a new "The moment job (W15b)" paragraph); the push section names the moment job.
- `services/api/AGENTS.md`: overview (the media job idle, the moment job's pass, the draw sentence), job shells bullet (the wake first, `jobs.moment.run_moment`), the outbox codes, the triggers bullet (`snap_now` `immediate`), a new "Moment job" bullet.
- `infra/AGENTS.md`: the secret-reference sentence (the moment job shares the tick's).

### Removed

- None.

## Validation

Characterisation, on the unchanged tree before Phase 2: `uv run --directory services/api pytest tests/test_tick.py tests/test_heartbeat.py tests/test_entrypoints.py tests/app/test_notify_policy_table.py` passed (91 tests); `node infra/verify.mjs --self-test` all ok (including "moment job given the tick env", "no tick job" 6). The behaviour preserved: the tick's beat order (the wake is a new first step; every existing step keeps its place, `test_tick.py` 56 existing cases pass with only the new `WAKE_OFF` line added to their expected logs), the tick's and the moment job's idle heartbeat without a database, the media job's refusal of database access in verify, every other policy row.

### Phase 1: Settings, policy and ports

- `uv run --directory services/api pytest tests/test_settings.py`: pass.
- `uv run --directory services/api pytest tests/app/test_outbox_drain.py tests/app/test_notify_policy_table.py tests/domain/test_notify.py`: pass, except the `snap_now` producer parametrisation until Phase 2 added its module (expected).
- `uv run --directory services/api mypy`: pass.

### Phase 2: The moment service

- `uv run --directory services/api pytest tests/app/test_moment_service.py`: pass (16).

### Phase 3: Adapters and the wake

- `uv run --directory services/api pytest tests/db/test_moment_job_store.py`: pass (5, against the compose Postgres on 127.0.0.1:4711, throwaway databases).
- `uv run --directory services/api pytest tests/azure`: pass (8).
- `uv run --directory services/api pytest tests/app/test_moment_wake.py`: pass (3).

### Phase 4: Wiring the jobs

- `uv run --directory services/api pytest tests/test_composition.py`: pass (12).
- `uv run --directory services/api pytest tests/test_moment_job.py tests/test_entrypoints.py tests/test_heartbeat.py`: pass.
- `uv run --directory services/api pytest tests/test_tick.py`: pass (59).

### Phase 5: Infra

- `node infra/verify.mjs --self-test`: all ok (exit 0).
- `node infra/verify.mjs`: all checks ok (Bicep CLI 0.43.8; build and build-params, 0 diagnostics).
- `git diff -- infra/main.bicep`: the moment job's two assignments and two comments only.

### Phase 6: Documentation

- `node --test scripts/spikes/s2/s2.test.mjs`: pass (81; no harness change).
- `node scripts/secret-scan.mjs` with the slice staged: 0 findings after the allowlist entry (1 pre-existing finding before it).

### Negative controls (each run once, then restored with `git checkout -- <file>` from the staged copy; `git diff` empty afterwards)

- (a) `if not queued:` replaced by `if False:` in `service.py`: `test_a_second_run_of_the_same_moment_writes_nothing`, `test_two_executions_at_once_fire_the_moment_once` and `tests/db/test_moment_job_store.py::test_two_executions_at_once_write_one_row_and_one_event` FAILED.
- (b) `"fire_at"` added to the `moment_triggered` payload: `test_the_trigger_writes_one_event_and_one_exempt_snap_now_push` and `test_fire_at_reaches_no_event_and_no_log_line` FAILED.
- (c) the rate-limit condition disabled in `wake.py`: `test_a_due_moment_rings_once_per_interval` FAILED.
- (d) `env: sharedEnv` put back on the moment job in `infra/main.bicep`: verify printed `TICK-JOB moment job: env is not tickEnv`, `tick job database wiring FAIL (1 problem(s))`.

### Phase 7: Project-wide validation

- `uv sync --project services/api`: done; `npm ci`: done (exit 0).
- `node scripts/check.mjs` with the slice staged (`git add -A services infra docs scripts`), run 1: 17 of 18 steps ok (secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff, format, mypy, pytest 2670 passed with the database tests running against the compose Postgres, scan, contracts, mobile lint, mobile typecheck, web steps). **mobile test FAIL**: `features/today/TodayScreen.test.tsx` "Test suite failed to run", `jest: failed to read cache file ... EPERM: operation not permitted` in the shared `%TEMP%\jest` transform cache, with the parallel wave slices running. Every test that ran passed (1768 of 1768). This slice changes nothing under `apps/`. Counted as a load flake under the STAGE-INPUT retry rule: **retry 1**.
- `node scripts/check.mjs` with the slice and this log staged, run 2 (retry 1): **exit 0**, `check: all 18 steps ok (--fast)`; pytest 2670 passed; mobile test ok.

### Manual verification (pending human)

- The DECISIONS section states the mechanism and its expected accuracy against AC-4.7, labelled as an expectation. How to verify: read `docs/DECISIONS.md` "W15b decisions" items 1 and 2. Status: **pending human verification**.
- S-2's moment steps measure the new mechanism with the harness as it is. How to verify: read `docs/spikes/S-2.md` rows `job-moment-wake` and `job-moment-trigger` and steps 5 and 5b; `--lead 0` is accepted by `measure.mjs` `num()` (non-negative). Status: **pending human verification**.
- Hosted accuracy (50 of 50 within 15 s) and the bearer-token put. How to verify: David's next S-2 run, steps 5 and 5b and the VERIFY item. Status: **pending human verification** (not measurable in this slice: no az call).
- The diff touches no file under `apps/`, `alembic/versions/`, `pyproject.toml` or `uv.lock`. How to verify: `git -C C:/dev/af-wt/wp4-moment-job diff --cached --stat`. Status: **pending human verification** (the implementer's read of the stat shows none).

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `settings.py`: the eight settings, the superseded comment |
| Step 1.2 | `[x]` | `tests/test_settings.py`: both tests, the key table and count |
| Step 1.3 | `[x]` | `domain/notify.py`, `tests/app/test_notify_policy_table.py` |
| Step 1.4 | `[x]` | `app/outbox.py` `give_up` and codes; tests in `tests/app/test_outbox_drain.py` |
| Step 1.5 | `[x]` | `app/ports.py`; `DueMoment` without zone and locale (deviation 4) |
| Step 2.1 | `[x]` | `app/moment/service.py` `MomentService` (deviations 1 to 3) |
| Step 2.2 | `[x]` | `MomentPass`, `PassReport` |
| Step 2.3 | `[x]` | `tests/app/test_moment_service.py` (fakes in the test module; deviation 5) |
| Step 3.1 | `[x]` | `adapters/db/moment_jobs.py` (engine, not connection; deviation 6); every column is in the JOBS grants |
| Step 3.2 | `[x]` | `tests/db/test_moment_job_store.py` |
| Step 3.3 | `[x]` | `adapters/azure/queue.py` |
| Step 3.4 | `[x]` | `tests/azure/test_queue_wake.py` |
| Step 3.5 | `[x]` | `app/moment/wake.py` (takes the store, not a factory) |
| Step 3.6 | `[x]` | `tests/app/test_moment_wake.py` |
| Step 4.1 | `[x]` | `composition.py` builders; `tests/test_composition.py` |
| Step 4.2 | `[x]` | `jobs/moment.py`; `tests/test_moment_job.py` |
| Step 4.3 | `[x]` | `jobs/tick.py`; `tests/test_tick.py` |
| Step 5.1 | `[x]` | `infra/main.bicep` |
| Step 5.2 | `[x]` | `infra/verify.mjs` |
| Step 6.1 | `[x]` | `docs/DECISIONS.md` (14 items: the plan's 13 and the deviations) |
| Step 6.2 | `[x]` | `docs/spikes/S-2.md` |
| Step 6.3 | `[x]` | `docs/DEPLOY.md` |
| Step 6.4 | `[x]` | `services/api/AGENTS.md`, `infra/AGENTS.md` |
| Step 7.1 | `[x]` | `node scripts/check.mjs` with the slice staged |
| Step 7.2 | `[x]` | ruff format applied; S101 asserts replaced; literal scan clean |
| Step 7.3 | `[x]` | nothing beyond minor; no blocker |
| Step 7.4 (added) | `[x]` | `scripts/secret-scan.mjs` allowlist entry (deviation 7) |

## Additional or Deviating Changes

1. The trigger command re-reads the session under its week's row lock (`locked_session`, the lock End takes) and takes the owner and the partner from the pact.
   - Reason: the plan's guard read only the pass's snapshot (`DueMoment.session_ended_at`), but a pass waits up to 6 minutes. A session ended during the wait would still get a push, which AC-7.6 forbids. The lock also serialises a racing End. The pass's early skip is kept.
   - Trace: Step 2.1 item 2.
2. The window-close give-up (`window_closed`) runs at `window_ends_at`, before the grace, not after it.
   - Reason: the derived objective is "a snap-now row still unsent when its window closes is given up". After the grace would let a retry invite a capture during the grace.
   - Trace: Step 2.1 item 7.
3. `partner_first_name` is the partner's display name (`partner_name(other_member(pact, owner))`), not `""`.
   - Reason: every `snap_now` variant contains `{partner}`, and `push_copy.render` raises on an empty name (plan assumption A4 asked to confirm this).
   - Trace: Step 2.1 item 3.
4. `DueMoment` has no `owner_timezone` or `owner_locale`, and the read joins no `users` row.
   - Reason: the command reads the owner as a `PlanningMember` from the pact (decision 1), the same source the check-in pushes use, so the fields would be unused.
   - Trace: Steps 1.5, 3.1.
5. `tests/fakes.py` is unchanged. The test-only fakes (virtual time, acks, probe, warm, a counting drainer, a listed store) live in the test modules that use them.
   - Reason: each is used by one module, and `fakes.py` stays as it was.
   - Trace: Step 2.3.
6. `SqlMomentJobStore` takes the engine and opens one short connection per call, as `SqlMetricsReader` does, rather than taking a connection.
   - Reason: the pass and the wake call it outside any unit of work.
   - Trace: Step 3.1.
7. `scripts/secret-scan.mjs` gains one allowlist value entry, `ACCESS_TOKEN_ENV = "COTRAINING_EXPO_ACCESS_TOKEN"` (rule `generic-assignment`).
   - Reason: the committed `.rpi-tracking/plans/2026-12-31/wp7-expo-push-sender-plan.md:149` quotes that variable name. The scan flags it on the tracked tree, so `node scripts/check.mjs` failed on the base `e316212` (since 2e4b732) whatever this slice changes. The file is under `forbid`, so it is not edited. A name is not a credential (W1b). Recorded as DECISIONS W15b item 14.
   - Trace: Step 7.1 (verification), out-of-band.
8. A test constant was named `BEARER`, not `TOKEN`.
   - Reason: ruff S105 and the secret scan's `generic-assignment` both flag a `TOKEN = "..."` literal. The value is a made-up placeholder.
   - Trace: Step 3.4.
9. `run_moment` returns 1 and logs the class name when the pass itself raises (the read failed). Each moment's own failures are counted in `PassReport.failures`.
   - Reason: an execution whose read failed must not read as a clean pass in the Container Apps execution history.
   - Trace: Step 4.2.
10. `TaskCreate`/`TaskUpdate` are not available to this role agent. The step marks live only in `## Plan step status` above.
   - Reason: tool set.
   - Trace: out-of-band.

## Blockers

None.

## Release Summary

32 files changed in the slice (staged), plus this log: 13 new source and test files, 19 modified. No migration, no grant change, no new dependency, nothing under `apps/`. Deployment notes for David (none performed here):

- The next deploy's what-if shows the moment job's new secret reference `database-url-jobs` and env entry `COTRAINING_DATABASE_URL`, plus `COTRAINING_PUSH_SENDER` and the optional Expo token reference when `pushSender` is `expo`. It shows no SKU, replica, size or retention change (`docs/DEPLOY.md`).
- Hosted, the tick rings the moment job as soon as a camera session is live. The first `tick: moment wake woken` line confirms that the queue accepts the managed-identity bearer token (S-2 VERIFY item). A `tick: moment wake failed: QueueWakeError` line means it does not; the fallback is research Alternative A, a Schedule-triggered job every minute, which is David's decision.
- Until `wp4-live-channel` publishes `moment.ack`, every moment's push goes (with the switch on). Until `wp4-media-pipeline` replaces the capture probe, every window is recorded `moment_missed (window_expired)`.
- Records for David outside this repository: TECH-SPEC ADR-01 (the delayed message is superseded) and THREAT-MODEL T22 ("the tick and the moment job" send the snap-now push).
- S-2's next run: step 5 with `--lead 0`, then step 5b.
