<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp4-moment-job | agent: plan:wp4-moment-job -->
# Implementation Plan: wp4-moment-job (the moment job, E4-5; W15b)

**Research:** `.rpi-tracking/research/2026-12-31/wp4-moment-job-research.md` (commit e316212, branch run/wp4-moment-job)
**Date:** 2026-12-31
**Task kind:** new - the moment job is an idle heartbeat today (`services/api/cotraining/jobs/moment.py:12-13`); STAGE-INPUT `taskKind` is `new`
Recurrence verdict: DOWN - moments fired late because their timing rests on an unmeasured platform trigger behaviour: the job now times each moment by an in-process clock wait that re-reads the injected Clock every bounded step, the queue message is only a wake-up with no timing role, and S-2 gains rows that measure the wake latency and the trigger lateness on the next hosted run

Repository rules: `C:/dev/af-wt/wp4-moment-job/CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`, `infra/AGENTS.md`. The verification command is the repository's own (`node scripts/check.mjs`, CLAUDE.md "Commands"), never the platform's. Run unattended: no question was asked; every assumption is logged under "Assumptions made unattended" at the end.

## Overview

Build the moment job for real: the tick wakes it with an immediate, short-lived queue message when a moment is due within its next window, and the job reads the due moments as `ct_jobs`, sleeps in-process to each `fire_at`, writes `moment_triggered` with the snap-now push enqueued through the outbox, waits the foreground ack, drains the push, keeps the moment through its window plus grace and records `moment_missed (window_expired)` when no capture arrived, with no migration.

## Objectives

### User Requirements

- "jobs/moment: at each moment enqueue the snap-now push through the outbox (enqueue_push, the exempt or silent policy notify.POLICY gives snap-now)" — Source: STAGE-INPUT `task`
- "the ack wait the spec names (the capture window of AC-4.7; a missed window is recorded as the spec says)" — Source: STAGE-INPUT `task`; SPEC AC-4.7, AC-4.10; ARCHITECTURE 3.1 ("If no `moment.ack` arrives within `foreground_ack_seconds`, the job sends the snap-now push")
- "warm processing for the media job if the spec asks for it" — Source: STAGE-INPUT `task`; TECH-SPEC ADR-03
- "never leaking fire_at to the API role" — Source: STAGE-INPUT `task`; THREAT-MODEL T7; PATTERNS 47-48
- "idempotent under at-least-once execution and under two executions at once" — Source: STAGE-INPUT `task`; AC-X3, AC-7.6
- "Design the timing so it does not depend on [a delayed queue message] ... state the chosen mechanism and its measured or expected accuracy against AC-4.7 in DECISIONS, and update docs/spikes/S-2.md's moment steps so the next hosted run measures the new mechanism" — Source: STAGE-INPUT `task`; `docs/spikes/results/S-2-jobs-moment-20261229T230357Z.json`
- "The moment job's Bicep changes only what the mechanism needs, at the cheapest settings; no SKU, replica, retention or size raise" — Source: STAGE-INPUT `task`
- "No migration: store ack and window state in the existing event store or outbox" — Source: STAGE-INPUT `task`
- "Update services/api/AGENTS.md and docs/DEPLOY.md; add the slice's DECISIONS section" — Source: STAGE-INPUT `task`
- "no real users; synthetic only; no secrets; no deploy, az, gh or eas call; no git remote. Do not edit apps/. No new dependency." — Source: STAGE-INPUT `task` bounds
- "keep infra edits small and local to the moment job" — Source: STAGE-INPUT `task` (parallel `wp4-media-pipeline`, `wp4-live-channel`, `wp1-signin-live`, `wp4-mobile-start-live`)
- "node scripts/check.mjs exits 0 with the slice staged" — Source: STAGE-INPUT `task` verification

### Derived Objectives

- The queue message is a doorbell only (`{"v":1}`, no moment id, no time) and the database row is the work item, so a lost, duplicated or expired message loses nothing — Derived from: research §Selected Approach items 1-2, T7
- The first writer of the snap-now outbox row (`dedupe_key` `snap_now:<moment_id>:<owner_id>`, UNIQUE) owns the moment: only that execution writes `moment_triggered` and later `moment_missed`; every other execution writes nothing — Derived from: research §Selected Approach item 6; `adapters/db/outbox.py` insert; `app/outbox.py:79-85`
- Moments of different sessions that fall close together fire on time: each moment runs as its own asyncio task inside one execution — Derived from: research item 2 (time order) and the 120 s window; a sequential loop would make the second moment late by the first moment's window
- The tick wakes at most once per `moment_wake_interval_seconds` per tick process, because the hosted tick beats every `job_heartbeat_seconds` (5 s) for up to `replicaTimeout 240` (`infra/main.bicep:764`, `settings.py:134`) and one put per beat would start up to `maxExecutions 8` executions — Derived from: `jobs/tick.py:212-256` beat loop, `infra/main.bicep:805-810`
- An execution's run fits its replica timeout: `moment_horizon_seconds + foreground_ack_seconds + snap_window_seconds + snap_upload_grace_seconds` (360 + 5 + 120 + 60 = 545) is below `replicaTimeout 600` (`infra/main.bicep:803`), asserted by a settings test — Derived from: research item 4
- A snap-now row still unsent when its window closes is given up (`window_closed`), so a push never invites a capture after the window — Derived from: AC-4.10 (a tap opens a countdown of the remaining window) and the drain's retries with backoff (`app/outbox.py` `retry_delay`, base 60 s) that could outlast a 120 s window

## Root Cause and Fix

N/A - new work: there is no defect; the S-2 result is a design input (research §Start Gates "Premise: N/A").

## Context

### Files this plan touches

All paths are relative to the worktree `C:/dev/af-wt/wp4-moment-job`.

- `services/api/cotraining/settings.py` — modify: new moment-job numbers
- `services/api/cotraining/domain/notify.py` — modify: `snap_now` row `Timing.immediate`; module doc
- `services/api/cotraining/app/ports.py` — modify: `DueMoment`, `MomentJobStore`, `MomentWake`, `AckWaiter`, `CaptureProbe`, `WarmProcessor` ports
- `services/api/cotraining/app/outbox.py` — modify: codes `FOREGROUND_ACKED`, `WINDOW_CLOSED` in `ERROR_CODES`; a `give_up(record_id, code)` helper on `OutboxDrainer`; module doc
- `services/api/cotraining/app/moment/__init__.py` — add
- `services/api/cotraining/app/moment/service.py` — add: `MomentService` (trigger command, ack wait, drain, window, missed) and `MomentPass` (one execution: read, one task per moment)
- `services/api/cotraining/app/moment/wake.py` — add: `MomentWakeStep` (the tick's rate-limited doorbell)
- `services/api/cotraining/adapters/db/moment_jobs.py` — add: `SqlMomentJobStore`, the `ct_jobs`-only read of due moments
- `services/api/cotraining/adapters/azure/__init__.py` — add
- `services/api/cotraining/adapters/azure/queue.py` — add: `AzureQueueWake` (Put Message over stdlib HTTP with the Container Apps managed-identity token; injected transport)
- `services/api/cotraining/composition.py` — modify: `build_moment_pass`, `build_moment_wake`
- `services/api/cotraining/jobs/moment.py` — modify: one pass with a database, else the idle heartbeat
- `services/api/cotraining/jobs/tick.py` — modify: the wake step, first in the beat; module doc
- `services/api/tests/fakes.py` — modify: fakes for the new ports (read first; extend, never rewrite)
- `services/api/tests/app/test_moment_service.py` — add
- `services/api/tests/app/test_moment_wake.py` — add
- `services/api/tests/app/test_notify_policy_table.py` — modify: `snap_now` leaves `UNWIRED`; producer test
- `services/api/tests/azure/__init__.py`, `services/api/tests/azure/test_queue_wake.py` — add
- `services/api/tests/db/test_moment_job_store.py` — add: real-Postgres read, grants and concurrent first-writer
- `services/api/tests/test_moment_job.py` — add: the job shell
- `services/api/tests/test_tick.py` — modify: the wake step's order and its off message
- `services/api/tests/test_settings.py` — modify: the budget inequality and the queue name
- `services/api/tests/test_composition.py` — modify: builders `None` without their environment
- `infra/main.bicep` — modify: the moment job's `secrets` and `env` only (two lines plus its comment)
- `infra/verify.mjs` — modify: `tickJobProblems` lets the moment job carry exactly `tickSecretRefs`/`tickEnv`; self-test cases
- `docs/spikes/S-2.md` — modify: the moment rows, step 5, a new step 5b, step 12's peek note
- `docs/DECISIONS.md` — modify: append "W15b decisions (slice wp4-moment-job, 2026-12-31)" before "## David's decisions"
- `docs/DEPLOY.md` — modify: lines 19, 31, 49 (the moment job's database secret and push switch)
- `services/api/AGENTS.md` — modify: the overview paragraph (line 5), the job shells bullet (line 25), the triggers bullet (line 106), a new "Moment job" bullet
- `infra/AGENTS.md` — read, and modify only if it states that the moment job has no database access
- Read-only references: `services/api/cotraining/domain/snap_moment.py` (`decide`, `Trigger`, `ExpireWindow`), `services/api/cotraining/app/events.py` (`run_command`, `NewEvent`), `services/api/cotraining/adapters/db/outbox.py`, `services/api/cotraining/adapters/db/grants.py`, `services/api/cotraining/adapters/push/transport.py`, `services/api/cotraining/app/notify/tick.py`, `services/api/cotraining/app/planning/tick.py` (`recipient_lang`), `services/api/alembic/versions/0015_snap_moments.py`, `scripts/spikes/s2/measure.mjs`

### Standards to follow

- `services/api/AGENTS.md:105-106` — the outbox is written only by `enqueue_push`; a trigger that gets a producer changes its `POLICY` row and gets a producer test in the same slice
- `app/events.py:1-16` — one command, one event, in the command's transaction (`run_command`, AC-X2)
- `composition.py:340-362` — a job step is `None` without `COTRAINING_DATABASE_URL`; never a seeded random source
- `python -m tools.scan` — clock/random guard (AC-X4: the domain and app read time only through the injected `Clock`; only job shells may read the wall clock) and the literal scan (AC-X1: every number is a `Settings` field)
- `services/api/AGENTS.md:25` — job shells are thin; logs carry counts and exception class names only, never a name, token, body, `fire_at` or moment id (T7)
- PATTERNS 47-48 — `fire_at` never in an event, log, frame or push; it leaves `SecretInstant` only at the job's wait
- CLAUDE.md — synthetic names only in fixtures (`user-synthetic-a`); no secret; ports 4710-4714
- `docs/DECISIONS.md` W14c section — the shape of a slice's DECISIONS section

### External dependencies

- Azure Storage Queue Put Message REST — `POST https://<account>.queue.core.windows.net/<queue>/messages?messagettl=<s>`, body `<QueueMessage><MessageText>..</MessageText></QueueMessage>`, 201 on success, `x-ms-version` and `x-ms-date` headers (https://learn.microsoft.com/en-us/rest/api/storageservices/put-message, fetched 2026-12-31 by research). VERIFY on the first hosted run: the data plane accepts a managed-identity bearer token with audience `https://storage.azure.com/` and `x-ms-version` 2017-11-09 or later.
- Container Apps managed identity — `GET $IDENTITY_ENDPOINT?resource=https://storage.azure.com/&api-version=2019-08-01&client_id=$AZURE_CLIENT_ID` with header `X-IDENTITY-HEADER: $IDENTITY_HEADER` (https://learn.microsoft.com/en-us/azure/container-apps/managed-identity, fetched 2026-12-31).
- No new package: stdlib `urllib` through an injected transport, as `adapters/push/transport.py` (research A4; `pyproject.toml:6-16`).

## Adjacent Code

- `services/api/cotraining/app/checkin/commands.py:425` — the Start inserts the moments as `ct_api`; unchanged: the job reads what it wrote.
- `services/api/cotraining/adapters/db/snap_moments.py` — the API's insert-only store; unchanged, and the new read lives in a separate jobs-only module so the API's unit of work never gains a read of `fire_at` (`app/events.py:111-112` exposes only the write-only store).
- `services/api/cotraining/app/outbox.py` `OutboxDrainer.drain_once` — reused unchanged by the job; `claim_next` uses `FOR UPDATE SKIP LOCKED` (`adapters/db/outbox.py:57`), so the tick's drain and the job's never send one row twice.
- `services/api/cotraining/app/notify/tick.py:153-190` — the pattern the trigger command mirrors (`enqueue_push` in `run_command`, a false return refuses the command); unchanged.
- `services/api/cotraining/app/retention/tick.py` — prunes sent or given-up outbox rows after `retention_outbox_days` (30); the job's "already triggered" check reads the outbox row only for moments within `moment_late_catchup_seconds` of now, far inside 30 days, so unchanged.
- `services/api/cotraining/app/checkin` End — AC-4.12's `not_reached` is counted at End; unchanged here (Out of Scope), the job only skips a moment whose session has ended.
- `infra/verify.mjs` `tickJobProblems` loop over `['momentJob', 'mediaJob']` — `wp4-media-pipeline` also edits this rule for the media job; this plan splits the moment job out of the loop and leaves the media job's line as it is, so a rebase is two local edits.

## Simplest Version Considered

The smallest change that meets the requirements: a moment job that, started by a tick put, reads due moments, sleeps to each, writes `moment_triggered` with `enqueue_push(snap_now, exempt)` in one `run_command`, and later writes `moment_missed`. This plan adds four things to it, each because a requirement fails without it: (1) the job drains the outbox itself after the ack wait, because the tick drains once per beat in an execution that runs only at each 5-minute cron (a row enqueued at the moment could wait longer than the 120 s window); (2) one asyncio task per moment, because two sessions' moments a few seconds apart would otherwise fire a window late; (3) the tick's wake is rate-limited per process, because the hosted tick beats every 5 s and one put per beat would start up to 8 executions; (4) giving up an unsent row at window close and on a foreground ack, because the drain's retries could otherwise deliver a snap-now after its window. It leaves out a LISTEN ack adapter, a local poll mode, a tick re-check and the `not_reached` record (Out of Scope, with reasons).

## Implementation Checklist

### [ ] Phase 1: Settings, policy and ports

<!-- parallelizable: false -->

- [ ] Step 1.1: Add the moment-job numbers to `services/api/cotraining/settings.py` in the TECH-SPEC section 5 block after `snap_upload_grace_seconds` (line 106): `moment_wake_interval_seconds: int = 300` (the tick cron period, `infra/main.bicep` `*/5 * * * *`), `moment_start_budget_seconds: int = 60`, `moment_horizon_seconds: int = 360` (interval plus budget), `moment_late_catchup_seconds: int = 60`, `moment_wait_step_seconds: int = 1`, `moment_wake_ttl_seconds: int = 30`, `moment_replica_timeout_seconds: int = 600` (mirrors `infra/main.bicep` momentJob `replicaTimeout`), `moment_queue_name: str = "moment-fires"` (mirrors `var momentQueue`), each with a `# W15b wp4-moment-job decision <n>` comment. Leave `moment_wake_lead_seconds` in place, its comment changed to "superseded by moment_start_budget_seconds (W15b); kept for S-2's old rows".
  - Why: research §Selected Approach items 1, 2, 4; AC-X1 (no literal numbers)
  - Success: `Settings()` exposes the fields with these defaults
  - Validation: `uv run --directory services/api pytest tests/test_settings.py`
- [ ] Step 1.2: In `services/api/tests/test_settings.py` add `test_moment_job_run_fits_its_replica_timeout` (`moment_horizon_seconds + foreground_ack_seconds + snap_window_seconds + snap_upload_grace_seconds < moment_replica_timeout_seconds`; `moment_horizon_seconds == moment_wake_interval_seconds + moment_start_budget_seconds`) and `test_moment_queue_and_timeout_match_the_template`, which reads `infra/main.bicep` (fold `\r\n`), and asserts `var momentQueue = '<moment_queue_name>'` and that the `resource momentJob` block holds `replicaTimeout: <moment_replica_timeout_seconds>`.
  - Why: derived objective (fits the replica timeout); the settings mirror two template values
  - Success: both tests pass; changing either number in a scratch copy makes one fail
  - Validation: `uv run --directory services/api pytest tests/test_settings.py`
- [ ] Step 1.3: In `services/api/cotraining/domain/notify.py:116` change the `snap_now` row to `TriggerRule(Recipient.self_, Timing.immediate, QuietPolicy.exempt, False)` and update the module doc (lines 12-15) and `may_send_snap_now`'s docstring ("wired to the moment job since W15b"). In `services/api/tests/app/test_notify_policy_table.py:89` remove `Trigger.snap_now` from `UNWIRED`, and make whatever test checks `immediate` rows accept it (read the file first; change only what the move requires).
  - Why: `services/api/AGENTS.md:106` (a trigger with a producer leaves `unwired`); research §Implementation impact
  - Success: the policy-table tests pass with `snap_now` immediate, still `exempt`, still no opt-out
  - Validation: `uv run --directory services/api pytest tests/app/test_notify_policy_table.py tests/domain/test_notify.py`
- [ ] Step 1.4: In `services/api/cotraining/app/outbox.py` add the codes `FOREGROUND_ACKED = "foreground_acked"` and `WINDOW_CLOSED = "window_closed"` to `ERROR_CODES`, and a method `OutboxDrainer.give_up(record_id: UUID, code: str) -> bool` that opens one `OutboxDrainUnit`, calls `claim(record_id)` (``None``: already sent, given up or held by a sending unit: return false), then `mark_given_up(record_id, now, record.attempts, code)` and `commit`; it refuses a code outside `ERROR_CODES` with `ValueError`. Extend the module doc with one paragraph (the job's cancel on a foreground ack and at window close; drain bookkeeping, no event, W5 decision 5).
  - Why: research item 8 (cancel on ack through drain bookkeeping, not a hand write); derived objective (window close)
  - Success: a unit test with the existing fake drain unit shows `give_up` marks an unsent row given up with the code, returns false for a sent row and for a row claimed elsewhere
  - Validation: `uv run --directory services/api pytest tests/app -k outbox`
- [ ] Step 1.5: In `services/api/cotraining/app/ports.py` add a section "Moment job (W15b, wp4-moment-job; ADR-01 as amended)" with: `DueMoment` (frozen dataclass: `moment_id`, `session_id`, `pact_id`, `owner_id`, `owner_timezone`, `owner_locale`, `session_ended_at: datetime | None`, `fire_at: SecretInstant` with `repr=False`); `MomentJobStore` Protocol (`async def due_moments(self, start: datetime, end: datetime) -> Sequence[DueMoment]`: moments with `fire_at` in `[start, end)` whose snap-now row does not exist; `async def any_due(self, start: datetime, end: datetime) -> bool`); `MomentWake` Protocol (`async def wake(self) -> None`); `AckWaiter` Protocol (`async def wait(self, moment_id: UUID, until: datetime) -> bool`, true on an ack before `until`); `CaptureProbe` Protocol (`async def captured(self, moment_id: UUID) -> bool`); `WarmProcessor` Protocol (`async def process(self, moment_id: UUID) -> None`). Docstrings state that `MomentJobStore` is `ct_jobs`-only and never reachable from `UnitOfWork`.
  - Why: research items 6-10 and §Implementation impact
  - Success: `uv run --directory services/api mypy` passes
  - Validation: `uv run --directory services/api mypy`

### [ ] Phase 2: The moment service

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `services/api/cotraining/app/moment/__init__.py` (a docstring naming the package) and `services/api/cotraining/app/moment/service.py` with `MomentService(uow_factory, drain_unit_factory-backed OutboxDrainer | None, clock, ids, settings, acks: AckWaiter, probe: CaptureProbe, warm: WarmProcessor, sleep)`. `probe` and `acks` are required keyword arguments with no default (research item 9). Method `async def run(self, moment: DueMoment) -> MomentOutcome` does, in order:
  1. **Wait.** Loop: `now = clock.now()`; if `now >= moment.fire_at.reveal()` break; else `await sleep(min(moment_wait_step_seconds, remaining))`. `fire_at` is revealed only in this loop and the domain call (PATTERNS 47).
  2. **Guard.** If `not notify.may_send_snap_now(session_ended_at=moment.session_ended_at, already_sent_for_moment=False)`, return `skipped_ended` with no write.
  3. **Trigger command.** One `run_command` whose handler: builds `SnapMomentState(status=SCHEDULED, fire_at=moment.fire_at)` and calls `snap_moment.decide(state, Trigger(at=now), settings)`; on a refusal raises `MomentConflict`; on `Transitioned` calls `enqueue_push(uow, trigger=Trigger.snap_now, entity_id=moment.moment_id, recipient=<owner as PushRecipient>, lang=<from owner_locale, as recipient_lang>, variant_index=await uow.outbox.count_kind(owner_id, "snap_now") % <variant count>, partner_first_name="", due_at=now + foreground_ack_seconds, policy=notify.POLICY[Trigger.snap_now].quiet, now=now, settings=...)`; a false return raises `MomentConflict` (rolled back: no event); otherwise returns `NewEvent("moment_triggered", moment.pact_id, None, {"moment_id", "session_id", "window_ends_at"})` (ISO string; never `fire_at`, a count or the seq). `MomentConflict` from `run_command` returns `lost` (another execution owns the moment).
  4. **Lateness.** Log `moment: triggered lateness_ms=<int((now - fire_at) * 1000)>` through the injected log (no id).
  5. **Ack wait.** `acked = await acks.wait(moment.moment_id, now + foreground_ack_seconds)`; if acked, `drainer.give_up(<row id>, FOREGROUND_ACKED)` when a drainer exists; else, when a drainer exists, `await drainer.drain_once()`. The row id is the `message_id` the command generated.
  6. **Window.** Until `window_ends_at + snap_upload_grace_seconds`: each `moment_wait_step_seconds`, `await warm.process(moment_id)` then sleep (the same bounded-step loop, re-reading the clock).
  7. **Close.** `give_up(row id, WINDOW_CLOSED)` when a drainer exists (false when already sent: fine); then if `not await probe.captured(moment_id)`, one `run_command` returning `NewEvent("moment_missed", pact_id, None, {"moment_id", "session_id", "reason": "window_expired"})`, the reason computed by `decide(state_triggered, ExpireWindow(at=now))`. Return `triggered` or `triggered_missed`.
  Every exception inside `run` other than `MomentConflict` propagates to the pass (Step 2.2), which names it by class.
  - Why: research §Selected Approach items 2, 3, 5-10; AC-4.7, AC-4.10, AC-7.6, AC-X2, AC-X3
  - Success: the tests of Step 2.3 pass
  - Validation: `uv run --directory services/api pytest tests/app/test_moment_service.py`
- [ ] Step 2.2: In the same module add `MomentPass(store_factory, service, clock, settings, log)` with `async def run_once(self) -> PassReport`: `start = clock.now()`; `moments = await store.due_moments(start - moment_late_catchup_seconds, start + moment_horizon_seconds)`; run `service.run(m)` for each as its own `asyncio.Task` (`asyncio.gather(..., return_exceptions=True)`); count `triggered`, `lost`, `skipped_ended`, `missed`, and `failures` by exception class name; log one line of counts. No moment's `fire_at` or id is logged.
  - Why: derived objective (one task per moment); research items 2, 4
  - Success: two moments 10 s apart in one pass both trigger at their own instants in the fake-clock test
  - Validation: `uv run --directory services/api pytest tests/app/test_moment_service.py`
- [ ] Step 2.3: Add `services/api/tests/app/test_moment_service.py` with fakes (a fake clock that advances on `sleep`, the outbox and unit-of-work fakes of `tests/fakes.py`, `NeverAcks`, an `AlwaysAcks`, a probe answering false or true, a recording warm processor). Cases: triggers at `fire_at` and not one step before (the sleep loop exits on `now >= fire_at`); the event payload keys are exactly `{"moment_id", "session_id", "window_ends_at"}` and no logged line or payload value contains the `fire_at` ISO text; the push row has `kind="snap_now"`, `send_after == trigger + foreground_ack_seconds` even inside the owner's quiet hours (exempt); a second `run` of the same moment (sequential, at-least-once) writes no event and returns `lost`; two concurrent `run`s of the same moment with the outbox fake's unique key give one `triggered` and one `lost`, one event; an ended session writes nothing (AC-7.6); with `AlwaysAcks` the row is given up `foreground_acked` and `drain_once` is not called; with `NeverAcks` `drain_once` is called once after the ack wait; no capture writes one `moment_missed` with reason `window_expired` after `window_ends_at + grace`, a capture writes none; the warm processor is called during the window; with no drainer (push switch off) the row is still enqueued and nothing is drained; a late start (`now = fire_at + 20 s`) triggers at once and the window runs from the actual trigger.
  - Why: user requirements (idempotent, fire_at, missed, ack); AC-7.6 "test per trigger"
  - Success: all cases pass
  - Validation: `uv run --directory services/api pytest tests/app/test_moment_service.py`

### [ ] Phase 3: Adapters and the wake

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `services/api/cotraining/adapters/db/moment_jobs.py`: `SqlMomentJobStore(connection)` implementing `MomentJobStore`. `due_moments`: `SELECT m.id, m.planned_session_id, m.fire_at, s.user_id, s.ended_at, w.pact_id, u.timezone, u.locale FROM snap_moments m JOIN planned_sessions s ON s.id = m.planned_session_id JOIN pact_weeks w ON w.id = s.pact_week_id JOIN users u ON u.id = s.user_id WHERE m.status = 'scheduled' AND m.fire_at >= :start AND m.fire_at < :end AND NOT EXISTS (SELECT 1 FROM notification_outbox o WHERE o.dedupe_key = 'snap_now:' || m.id::text || ':' || s.user_id::text) ORDER BY m.fire_at`; `fire_at` wrapped in `SecretInstant` at the read site. `any_due`: the same predicate as `SELECT EXISTS(...)`. Confirm each column against `grants.py` JOBS entries for `snap_moments`, `planned_sessions`, `pact_weeks`, `users` (`id, display_name, timezone, locale`), `notification_outbox` (`dedupe_key`); if one is missing, stop and hand back (no grant change in this slice). The key text must equal `app.outbox.dedupe_key(Trigger.snap_now, moment_id, owner_id)`; build the SQL prefix from `Trigger.snap_now.value`.
  - Why: research item 6 and §Implementation impact; no migration
  - Success: Step 3.2 passes
  - Validation: `uv run --directory services/api pytest tests/db/test_moment_job_store.py` (needs the compose Postgres; `--full` requires it)
- [ ] Step 3.2: Add `services/api/tests/db/test_moment_job_store.py` (mirror `tests/db/test_snap_moments_store.py` and `tests/db/support.py`): synthetic pact, week, session (`user-synthetic-a`), three moments inserted as `ct_api`; as `ct_jobs`, `due_moments` returns the ones inside `[start, end)` in time order and drops one whose `snap_now` row exists; as `ct_api` the same SELECT raises a permission error (fire_at stays unreadable); two concurrent `MomentService` trigger commands on separate connections for one moment produce exactly one outbox row and one `moment_triggered` event (count by `seq`/type as `ct_owner` or the test's admin path the support module offers).
  - Why: user requirement (two executions at once; fire_at never to the API role)
  - Success: the db tests pass; with `COTRAINING_REQUIRE_DB` unset and no Postgres they skip as the other db tests do
  - Validation: `uv run --directory services/api pytest tests/db/test_moment_job_store.py`
- [ ] Step 3.3: Add `services/api/cotraining/adapters/azure/__init__.py` and `services/api/cotraining/adapters/azure/queue.py`: `AzureQueueWake(account, queue, client_id, identity_endpoint, identity_header, transport, clock, settings)` implementing `MomentWake`. `wake()`: GET the token (`resource=https://storage.azure.com/`, `api-version=2019-08-01`, `client_id`, header `X-IDENTITY-HEADER`), then POST `https://<account>.queue.core.windows.net/<queue>/messages?messagettl=<moment_wake_ttl_seconds>` with body `<QueueMessage><MessageText>{"v":1}</MessageText></QueueMessage>`, headers `Authorization: Bearer <token>`, `x-ms-version: 2021-08-06`, `x-ms-date` (RFC 1123 from the injected clock), `Content-Type: application/xml`; a non-201 raises `QueueWakeError(status)` with no body text; no visibility timeout is sent. The transport is a small injected callable `(method, url, body, headers, timeout) -> TransportResponse` with a `UrllibQueueTransport` default (https only; the identity endpoint is `http://localhost` in Container Apps, so allow `http` only for the identity URL when its host is `localhost` or `127.0.0.1`); reuse `TransportResponse` from `adapters/push/transport.py` without editing that file. The token, the account key and the body are never logged or in a `repr`.
  - Why: research item 1, A4 (no SDK); External dependencies
  - Success: Step 3.4 passes
  - Validation: `uv run --directory services/api pytest tests/azure/test_queue_wake.py`
- [ ] Step 3.4: Add `services/api/tests/azure/__init__.py` and `services/api/tests/azure/test_queue_wake.py` with a recording fake transport: the token request carries the client id and the header; the put URL has `messagettl=30` and no `visibilitytimeout`; the body has no moment id and no time; a 403 raises `QueueWakeError` whose text holds no token; `repr(AzureQueueWake(...))` names no token; a plain-http non-loopback URL is refused. No network call.
  - Why: research item 1; T7; no hosted call in tests
  - Success: all pass
  - Validation: `uv run --directory services/api pytest tests/azure`
- [ ] Step 3.5: Add `services/api/cotraining/app/moment/wake.py`: `MomentWakeStep(store_factory, wake: MomentWake, clock, settings)` with `async def beat(self) -> str`: if a put happened less than `moment_wake_interval_seconds` ago in this process, return `"rate_limited"`; `now = clock.now()`; if `await store.any_due(now - moment_late_catchup_seconds, now + moment_horizon_seconds)`, `await wake.wake()` and remember `now`, return `"woken"`; else `"none_due"`. A failed put is not remembered, so the next beat retries.
  - Why: derived objective (rate limit); research item 1
  - Success: Step 3.6 passes
  - Validation: `uv run --directory services/api pytest tests/app/test_moment_wake.py`
- [ ] Step 3.6: Add `services/api/tests/app/test_moment_wake.py`: no due moment puts nothing; a due moment puts once, the next beats inside the interval put nothing, a beat after the interval puts again; a failing put is retried on the next beat.
  - Why: derived objective (at most once per interval)
  - Success: all pass
  - Validation: `uv run --directory services/api pytest tests/app/test_moment_wake.py`

### [ ] Phase 4: Wiring the jobs

<!-- parallelizable: false -->

- [ ] Step 4.1: In `services/api/cotraining/composition.py` add `build_moment_pass(settings) -> MomentPass | None` (``None`` without `COTRAINING_DATABASE_URL`; the jobs engine as the tick's builders do; drainer `build_outbox_drainer(build_push_sender(settings))`, which is `None` with the switch off; `acks` a `NeverAcks` adapter defined in `app/moment/service.py` with the docstring "until the live channel publishes moment.ack (W15b decision 6)"; `probe` a `NoCaptureYet` adapter returning false, docstring "until wp4-media-pipeline's snaps read replaces it (W15b decision 7)"; `warm` a `NoWarmProcessing` no-op) and `build_moment_wake(settings) -> MomentWakeStep | None` (``None`` unless `COTRAINING_DATABASE_URL`, `CT_STORAGE_ACCOUNT`, `AZURE_CLIENT_ID`, `IDENTITY_ENDPOINT` and `IDENTITY_HEADER` are all set). Never a seeded random source; ids from the production `IdSource`.
  - Why: research items 7-12; `composition.py:340-362` convention
  - Success: `tests/test_composition.py` gains cases: both `None` with an empty environment; the wake `None` with the database but no identity variables
  - Validation: `uv run --directory services/api pytest tests/test_composition.py`
- [ ] Step 4.2: Rewrite `services/api/cotraining/jobs/moment.py`: `run_moment(settings, moment_pass, log) -> int`: with `moment_pass is None` log `moment: off: no database configured` and return `run_job("moment", settings)` (the idle heartbeat, compose's healthcheck, `infra/compose.yaml:47-49`); otherwise write the heartbeat once, `asyncio.run(moment_pass.run_once())`, log the counts and return 0 (one pass, then the execution ends). `main()` calls it with `build_moment_pass(DEFAULTS)`. Docstring: ADR-01 as amended by W15b. Add `services/api/tests/test_moment_job.py`: `None` runs the heartbeat (monkeypatch `run_job`); a fake pass runs once and returns 0.
  - Why: research items 2, 12; hosted the job is event-triggered and must end
  - Success: the tests pass; `tests/test_entrypoints.py` still passes
  - Validation: `uv run --directory services/api pytest tests/test_moment_job.py tests/test_entrypoints.py tests/test_heartbeat.py`
- [ ] Step 4.3: In `services/api/cotraining/jobs/tick.py` add a `wake: MomentWakeStep | None` parameter to `beat_loop` and `run_tick`, a `_wake` shell (logs the outcome only for `woken` and a failure's class name; never raises), run first in each beat; add `wake` to the `steps` tuple; `main` passes `build_moment_wake(DEFAULTS)`; a `WAKE_OFF` message is logged when it is `None`. Extend the module doc with a W15b paragraph. In `services/api/tests/test_tick.py` add: the wake runs before the other steps; a raising wake does not stop the beat; `WAKE_OFF` is logged without it.
  - Why: research item 1; the tick is the one scheduler (ARCHITECTURE 2.3)
  - Success: the tick tests pass
  - Validation: `uv run --directory services/api pytest tests/test_tick.py`

### [ ] Phase 5: Infra

<!-- parallelizable: false -->

- [ ] Step 5.1: In `infra/main.bicep` resource `momentJob` change `secrets: vaultSecretRefs` to `secrets: tickSecretRefs` and `env: sharedEnv` to `env: tickEnv`, and update the comments at the `tickSecretNames` and `vaultSecretRefs` declarations (lines ~433 and ~474: "moment and media keep vaultSecretRefs" becomes "media keeps vaultSecretRefs; the moment job shares the tick's (W15b)"). Nothing else: trigger, queue rule, `pollingInterval`, `maxExecutions`, `replicaTimeout`, `replicaRetryLimit`, CPU and memory stay as they are; no tick change (it has `sharedEnv`'s `AZURE_CLIENT_ID` and `CT_STORAGE_ACCOUNT` and the identity holds Storage Queue Data Contributor, `main.bicep:143, 390-398`).
  - Why: research item 11; user requirement (Bicep only what the mechanism needs, no raise)
  - Success: `git -C C:/dev/af-wt/wp4-moment-job diff -- infra/main.bicep` shows exactly the two assignments and comments
  - Validation: `node infra/verify.mjs`
- [ ] Step 5.2: In `infra/verify.mjs` `tickJobProblems`: take `momentJob` out of the `['momentJob', 'mediaJob']` loop (leave the media line); add a moment-job check: it must have `secrets: tickSecretRefs` and `env: tickEnv`, and its block, with those two lines removed, must not match `DB_ACCESS` (so the api's and the migrate job's references and any role password stay refused). Update the doc comment. In the self-test (around lines 535-545): the case 'moment job given the tick env' becomes the positive state; add negatives 'moment job on the shared refs' (1), 'moment job on the shared env' (1), keep 'moment job given the api refs', 'moment job given a role password' (now against the moment block's `env: tickEnv` line), and fix every `replace`/`replaceLast` target and the expected counts (including 'no tick job') to the new template. Read the whole self-test before editing.
  - Why: research item 11; `verify.mjs:293, 312` refuses database access on the moment job today
  - Success: the self-test and the verify pass
  - Validation: `node infra/verify.mjs --self-test` (or the self-test command `scripts/check.mjs` runs; read its step list) and `node infra/verify.mjs`

### [ ] Phase 6: Documentation

<!-- parallelizable: false -->

- [ ] Step 6.1: Append to `docs/DECISIONS.md`, before `## David's decisions`, a section `## W15b decisions (slice wp4-moment-job, 2026-12-31)` with numbered decisions: (1) the timing mechanism (tick doorbell, in-process wait; ADR-01's delayed message superseded by the S-2 result of 2026-12-29); (2) the expected accuracy against AC-4.7, stated as an expectation: the trigger is written within about `moment_wait_step_seconds` (1 s) of `fire_at` whenever the execution starts before `fire_at`, which holds for every moment that a wake reaches at least `moment_start_budget_seconds` early; the residual case is a moment within about the start latency after a wake (a first moment drawn near the 5-minute margin just after a tick), triggered late by that latency and logged as `lateness_ms`; the snap-now push leaves `foreground_ack_seconds` (5 s) after the trigger plus the Expo hop; S-2 measures both; (3) the numbers and the budget inequality; (4) the state with no migration: the snap-now outbox row is the first-writer-wins marker, events are write-only for `ct_jobs`; (5) the job drains the outbox itself, and THREAT-MODEL T22's "only the server tick sends it" now reads "the tick and the moment job" (a record change for David; this repository does not hold it); (6) the ack: `AckWaiter` port with `NeverAcks` in production until `wp4-live-channel` publishes `moment.ack` (contract: `pg_notify('ct_moment_ack', '<moment_id>')`, a LISTEN adapter in that slice or its follow-up); until then the push always goes; (7) the capture probe answers "no capture" until `wp4-media-pipeline`'s `snaps` read replaces it, so every window is marked missed until then; (8) warm processing is a port with a no-op (ADR-03; nothing can arrive yet); (9) `not_reached` stays End's count (AC-4.12, the proof's `missed_count` is drawn minus captured), and the job writes nothing for an ended session; (10) a crashed owner loses its `moment_missed` record (never duplicated); the tick re-check of ARCHITECTURE 3.2 step 5 waits for the grants slice (research Open Decision 1); (11) the wake is rate-limited per tick process; (12) the queue message is `{"v":1}` with `messagettl` 30 s, so a message left behind starts at most the executions of 30 s; (13) the Bicep change and its cost (executions only while a moment is due within 6 minutes; zero idle).
  - Why: user requirement (DECISIONS section, mechanism and accuracy)
  - Success: the section exists with the thirteen items
  - Validation: `(manual verification)`; `node scripts/secret-scan.mjs` passes
- [ ] Step 6.2: Update `docs/spikes/S-2.md`: in "What S-2 must show" mark `job-moment-lead` and `job-moment-fires` "superseded (W15b): measured on the old mechanism, see Results" and add two rows: `job-moment-wake` ("an execution started by an immediate message with a 30 s time to live starts within `moment_start_budget_seconds` (60 s) of the put, every trial"; proposed) and `job-moment-trigger` ("50 of 50 triggers are written within `snap_trigger_tolerance_seconds` (15 s) of the drawn instant", from the job's `moment: triggered lateness_ms=` lines; stated, ARCH-EVALUATION 151 "50 fires within 15 s of the drawn second"), both "measured by hand until a harness slice adds them". Step 5 becomes `jobs --job moment --trials 50 --lead 0 --commit <sha>` (start minus put read from each trial record; about 2 minutes a trial plus the 300 s match timeout noted in Results) judged against `job-moment-wake`; a new step 5b: with `database-url-jobs` on the moment job, synthetic sessions started by the synthetic testers (dev sign-in, `planned_minutes` 30 or more) until 50 moments have fired, then `az monitor log-analytics query` for the moment job's `lateness_ms` lines in the window, counting how many are at most 15000. Step 12's peek note: a `--lead 0` message is visible at once. Precondition 4: no tick wake during step 5 (no live session, or the tick's wake would start executions). Add a VERIFY item: a managed-identity bearer token is accepted by the queue data plane (the tick's first wake).
  - Why: user requirement (S-2's moment steps measure the new mechanism); research §S-2 changes
  - Success: the rows and steps read as above; the existing harness flags (`--lead`) are the only ones used
  - Validation: `(manual verification)`; `node --test scripts/spikes/s2/s2.test.mjs` still passes (no harness change)
- [ ] Step 6.3: Update `docs/DEPLOY.md` lines 19, 31 and 49: the moment job now gets `database-url-jobs` (as `ct_jobs`), the push switch and the optional Expo token like the tick; a what-if after this slice shows the moment job's new secret reference and env entries and no SKU, replica, size or retention change; the media job still gets no database secret.
  - Why: user requirement (DEPLOY.md)
  - Success: no line says the moment job has no database secret
  - Validation: `grep -n "moment" docs/DEPLOY.md` (manual read)
- [ ] Step 6.4: Update `services/api/AGENTS.md`: line 5 ("The moment and media jobs are idle heartbeat loops" becomes the moment job's one-pass behaviour; "nothing schedules, pushes or captures one yet" becomes "the moment job fires them; nothing captures one yet"); line 25 (the tick's wake step first in the beat; `jobs.moment` runs `composition.build_moment_pass()` once per execution); line 106 (`snap_now` is produced by the moment job, `immediate`); add a bullet "**Moment job** (W15b, `wp4-moment-job`)" summarising the doorbell, the wait, the outbox marker, the ack and window ports, the codes `foreground_acked` and `window_closed`, and that `MomentJobStore` is `ct_jobs`-only. Read `infra/AGENTS.md` and change only a statement this slice makes false.
  - Why: user requirement (AGENTS.md); CLAUDE.md (docs ship with the code)
  - Success: no AGENTS.md line says the moment job is idle or has no database
  - Validation: `grep -rn "moment" services/api/AGENTS.md infra/AGENTS.md` (manual read)

### [ ] Phase 7: Validation

<!-- parallelizable: false -->

- [ ] Step 7.1: Run project-wide validation from the worktree root with the slice staged (`git -C C:/dev/af-wt/wp4-moment-job add -A` is the main session's choice; the implementer stages only to run the staged secret scan and never commits)
  - Commands: `uv sync --project services/api`; `npm ci` if `node_modules` is absent; `node scripts/check.mjs`
  - If it fails only in `tests/db` with `XX000` on `ct_owner` or a deadlock, or a jest timeout under load: wait, rerun up to 12 times, and note each retry in the changes log (STAGE-INPUT `task`).
- [ ] Step 7.2: Fix minor issues inline (ruff, format, mypy strict, the literal scan's numbers moved into `Settings`)
- [ ] Step 7.3: For anything beyond minor (a missing grant, a test that needs the API side of the ack, a `verify.mjs` conflict with a sibling): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: STAGE-INPUT verification
- The moment service triggers at `fire_at`, once, with no `fire_at` in an event or log, and records a missed window — Command: `uv run --directory services/api pytest tests/app/test_moment_service.py` — Traces to: AC-4.7, AC-4.10, AC-7.6, T7
- Two concurrent trigger commands give one row and one event, and `ct_api` cannot read the due moments — Command: `uv run --directory services/api pytest tests/db/test_moment_job_store.py` (with the compose Postgres up: `docker compose -f infra/compose.yaml up -d postgres --wait`) — Traces to: AC-X3, the fire_at requirement
- The wake puts an immediate 30 s message with no moment data, at most once per interval — Command: `uv run --directory services/api pytest tests/azure tests/app/test_moment_wake.py` — Traces to: research item 1
- The template gives the moment job the tick's references and nothing else, and verify refuses the others — Command: `node infra/verify.mjs` and its self-test — Traces to: research item 11
- The run fits the replica timeout and the settings mirror the template — Command: `uv run --directory services/api pytest tests/test_settings.py` — Traces to: derived objectives

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The DECISIONS section states the mechanism and its expected accuracy against AC-4.7, labelled as an expectation — How to verify: read `docs/DECISIONS.md` "W15b decisions" items 1-2 — Traces to: user requirement
- S-2's moment steps measure the new mechanism with the harness as it is — How to verify: read `docs/spikes/S-2.md` rows and steps 5, 5b; check `--lead 0` is accepted by `scripts/spikes/s2/measure.mjs` (`num(flags, '--lead', ...)`, line 360) — Traces to: user requirement
- Hosted accuracy (50 of 50 within 15 s) and the bearer-token put — How to verify: David's next S-2 run, steps 5 and 5b — Traces to: AC-4.7; not measurable in this slice (no az call)
- `git -C C:/dev/af-wt/wp4-moment-job diff --stat` touches no file under `apps/`, no `alembic/versions/`, no `pyproject.toml` or `uv.lock` — How to verify: read the stat — Traces to: bounds

## Testing

Characterisation first: before Phase 2, run `uv run --directory services/api pytest tests/test_tick.py tests/test_heartbeat.py tests/test_entrypoints.py tests/app/test_notify_policy_table.py` and `node infra/verify.mjs` on the unchanged tree and record the pass counts; the existing behaviour to preserve is the tick's beat order and its idle heartbeat with no database, the moment job's idle heartbeat with no database (compose's healthcheck), the media job's refusal of database access in verify, and every other policy row. Unit suites with fakes for the service, the wake and the queue adapter (fake clock advanced by the injected sleep; no real sleep, no network). One real-Postgres suite for the read, the grants and the concurrent first-writer. Negative controls, each run once and reverted with `git -C C:/dev/af-wt/wp4-moment-job checkout -- <file>`: (a) make the trigger command ignore `enqueue_push`'s false return, and the concurrent test must fail with two events; (b) put `fire_at` into the `moment_triggered` payload, and the payload-keys test must fail; (c) drop the rate-limit check in `MomentWakeStep`, and the wake test must fail; (d) put `env: sharedEnv` back on the moment job, and the verify self-test must fail. Record each control's failing output in the changes log.

Why it was not caught: N/A - new work, no defect

## Falsifiable Verification

- A moment is triggered at or after its `fire_at` and within one wait step of it when the pass starts early. Fails when: `test_moment_service.py` shows a trigger before `fire_at` or more than `moment_wait_step_seconds` after it with a fake clock.
- A moment is triggered at most once whatever the number of executions. Fails when: the concurrent db test counts two `moment_triggered` events or two outbox rows for one moment.
- `fire_at` reaches no event, log line, queue message or API-role query. Fails when: the payload-keys test finds a key outside `{moment_id, session_id, window_ends_at}`, a captured log line contains the `fire_at` ISO text, the queue body holds anything but `{"v":1}`, or the `ct_api` SELECT in the db test succeeds.
- The snap-now push is exempt from quiet hours and goes after the ack wait. Fails when: the row's `send_after` differs from trigger plus `foreground_ack_seconds` for an owner inside quiet hours.
- No push goes for an ended session. Fails when: the ended-session case writes an outbox row or an event.
- A window with no capture is recorded missed once. Fails when: the no-capture case writes zero or two `moment_missed` events, or the capture case writes one.
- The moment job's run fits its replica timeout. Fails when: `test_moment_job_run_fits_its_replica_timeout` fails.
- The Bicep change is only the moment job's references. Fails when: `git diff -- infra/main.bicep` shows a changed line outside the moment job's `secrets`/`env` and the two comments, or `node infra/verify.mjs` exits non-zero.
- The tick starts at most one execution per interval. Fails when: the wake test records two puts inside `moment_wake_interval_seconds`.

## Bug Class and Guard

N/A - new work, not a bug fix: no defect class to count or guard.

## Risks

- The managed-identity bearer put is unverified on the queue data plane (research VERIFY) — Mitigation: a failed put is logged by class and retried next beat; S-2 VERIFY item and step 5b test it; if refused, the fallback is research Alternative A (David's decision).
- A tick that runs late or misses a cron slot leaves a moment unwoken until the next wake — Mitigation: the 60 s budget and the catch-up window fire it late with `lateness_ms` logged; a tick-late alarm is a named follow-up.
- `infra/verify.mjs` and its self-test are also edited by `wp4-media-pipeline` — Mitigation: the media line is left as it is and the moment check is a separate block (research Open Decision 6); the integration rebase resolves two local edits.
- `test_export_coverage.py`, the erasure model or the stats mapper may require every event type to be registered — Mitigation: read those tests in Phase 2; register `moment_triggered` and `moment_missed` (ids only, no personal data) where a coverage test asks; if that needs an erasure-map change beyond a list entry, stop and hand back.
- The literal scan may flag the URL path parts or the `x-ms-version` string — Mitigation: module constants as the Expo adapter does (`adapters/push/expo.py`); numbers only in `Settings`.
- A pass that crashes after triggering loses its `moment_missed` record — Mitigation: documented (W15b decision 10); counts derive by arithmetic at End (AC-4.12).
- Several executions can overlap the 60 s window overlap and each sleep to the same moment — Mitigation: losers exit at the trigger (one outbox row), so the cost is the wait only; at most two executions per moment by the horizon arithmetic.

## Open Decisions (resolve before implementing)

- Wake from the tick through a queue put (one new outbound call, existing identity and role) versus research Alternative A (a Schedule-triggered moment job every minute) — Recommended: the tick put, as planned (research Open Decision 3). Impact if deferred: none for this slice; Alternative A would replace the job resource and cost about 1,440 executions a day.
- The numbers `moment_start_budget_seconds` 60 and `moment_horizon_seconds` 360 — Recommended: ship them and set the budget from step 5's p90 on the next hosted run (research Open Decision 5). Impact if deferred: none; they are settings.
- The ack contract with `wp4-live-channel` (`pg_notify('ct_moment_ack', '<moment_id>')` and a LISTEN `AckWaiter`) — Recommended: this slice lands the port, `NeverAcks` and the contract in DECISIONS; the channel slice or its follow-up adds the publisher and the adapter, with a test asserting both ends (research Open Decision 4). Impact if deferred: a foreground phone gets both the frame (when the channel sends `moment_triggered`) and the banner.
- A duplicate-free `moment_missed` record after a crashed owner, and the tick re-check — Recommended: defer to the grants slice (revision 0017, research Open Decision 1 (a)), where `UPDATE ... WHERE status = 'triggered'` is the first-writer-wins. Impact if deferred: a crashed owner's moment has no `moment_missed` event; End's arithmetic count is unaffected.
- THREAT-MODEL T22 wording ("only the server tick sends it") — Recommended: David updates the record to "the tick and the moment job"; this slice states it in DECISIONS item 5. Impact if deferred: the record misdescribes the sender; the property (only the server, only the owner's live session) holds.
- S-2 harness automation of `job-moment-wake` and `job-moment-trigger` — Recommended: a follow-up harness slice; this slice documents hand measurement with the existing `--lead` flag and a KQL count. Impact if deferred: the next run's two new rows are judged by hand.

## Out of Scope

- A migration, new grants, `snap_moments` UPDATE and `delivery = prompt` — Reason: the task forbids a migration unless unavoidable, and the job needs none (research item 6, Alternative E); `wp4-media-pipeline` owns 0016.
- The API side of the ack (`moment.ack` frame, `pg_notify`), the `moment_triggered` frame on `/v1/live`, and a LISTEN adapter — Reason: `wp4-live-channel` runs in parallel and owns the channel (research Open Decision 4).
- Snap pairing, the `snaps` read for `CaptureProbe`, the warm `MediaProcessor` — Reason: no `snaps` table or upload route in this tree; `wp4-media-pipeline` (research items 9-10).
- `not_reached` records at End and the tick re-check of ARCHITECTURE 3.2 step 5 — Reason: `ct_api` cannot read `snap_moments` to enumerate them, events cannot be read back by `ct_jobs`, and AC-4.12 counts by arithmetic; the grants slice owns them.
- A local poll mode (`PgScheduler`) — Reason: hosted the job is event-triggered and ends after one pass; tests call the pass directly; compose keeps the idle heartbeat without a database.
- Harness code changes in `scripts/spikes/s2/` — Reason: the task asks for S-2's moment steps; the existing `--lead` flag measures the wake, and the trigger lateness is read from logs; automation is a follow-up.
- `apps/`, any deploy, `az`, `gh`, `eas` call, a remote, a new dependency, real users — Reason: STAGE-INPUT bounds; D12.
- The platform record's ADR-01 and THREAT-MODEL text — Reason: the record lives in the AgentFabrikken repository and is David's; DECISIONS names the changes.

## Assumptions made unattended

- A1. The research's facts are taken as verified at e316212; the planner re-read `jobs/moment.py`, `jobs/tick.py` (the 5 s beat loop inside a 240 s execution, which is why the wake is rate-limited), `app/outbox.py`, `app/ports.py` (`OutboxDrainUnit.claim`, `mark_given_up`), `domain/notify.py`, `domain/snap_moment.py` (`decide`, `_trigger`), `adapters/db/grants.py` (JOBS on `users`, `pact_weeks`, `planned_sessions`, `snap_moments`), `infra/main.bicep` (momentJob, tickJob, tickEnv, sharedEnv) and `infra/verify.mjs` (the moment rule and its self-test); none contradicts the research.
- A2. The planner departs from research items 6 and 9 in three places, as decisions rather than contradicted facts: no advisory lock (the UNIQUE `dedupe_key` alone is the first-writer-wins, and a refused command rolls back its event, as `NotifyTick` does); no tick re-check and no `not_reached` event (they would duplicate events `ct_jobs` cannot read back); no local `--poll` mode. Each is under Out of Scope or Open Decisions.
- A3. One asyncio task per moment replaces research item 2's "in time order" loop, so moments of two sessions close together both fire on time.
- A4. The snap-now copy needs no partner name (`partner_first_name=""`); the implementer confirms against `domain/push_copy.py` `snap_now` and uses the owner's locale through the same mapping as `planning.tick.recipient_lang`.
- A5. The infra self-test lives in `infra/verify.mjs` itself (research cites `verify.mjs:535-545`); its run command is whatever `scripts/check.mjs` calls.
