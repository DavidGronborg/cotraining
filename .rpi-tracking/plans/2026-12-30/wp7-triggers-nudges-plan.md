<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: plan:wp7-triggers-nudges -->
# Implementation Plan: wp7-triggers-nudges (full trigger table, quiet-hours wiring, nudges and call-outs, outbox only)

**Research:** `.rpi-tracking/research/2026-12-30/wp7-triggers-nudges-research.md`
**Date:** 2026-12-30
**Task kind:** change - STAGE-INPUT `taskKind`; extends the landed outbox (W5) and the five triggers already wired
Recurrence verdict: DOWN - the class "a push trigger enqueued with no agreed recipient, timing or quiet rule" goes down because one policy table keyed by every `Trigger` value is enforced by a completeness test that fails on a missing or extra row, and every producer reads its quiet policy from that table

Paths are relative to the worktree `C:/dev/af-wt/wp7-triggers-nudges` (repository `C:/dev/cotraining`, branch `run/wp7-triggers-nudges`, cut from `ea24027`). `delivery/...` paths are in the platform repo `C:/dev/AgentFabrikken/AgentFabrikken` and are read only. Verification is this repository's own: `node scripts/check.mjs` (worktree `CLAUDE.md` "Commands"), never the platform's chain.

Unattended run: the research's eight Open Decisions are taken on their recommendations (logged under Open Decisions below); David may override at the plan gate.

## Overview

Add the full 20-trigger policy table (`cotraining.domain.notify`), a `NotifyTick` that enqueues the schedule-driven triggers, the `session_started` producer, a `silent` quiet policy, and server-side nudges and call-outs over a new `partner_nudges` table (revision 0013), all ending in the existing `notification_outbox` with the stub push sender unchanged.

## Objectives

### User Requirements

- "the full trigger table, quiet hours wiring and nudges/call-outs, written to the existing outbox only" — Source: STAGE-INPUT `task`
- "The push sender stays the stub that is on main: no APNs/FCM/Expo push call, no device token use beyond what main already stores (D6; wp7-push-client stays HELD by David)" — Source: STAGE-INPUT `task`
- "Triggers that fire on snap, live or media events are defined but wired to nothing, or named follow-ups, whichever the spec allows without inventing" — Source: STAGE-INPUT `task`
- "Copy comes from wp7-trigger-copy's catalogue" — Source: STAGE-INPUT `task`
- "Add the slice's own DECISIONS section" — Source: STAGE-INPUT `task`
- "if a migration is needed, it is revision 0013 with down_revision 0010 ... tests/db/support.py HEAD_REVISION becomes 0013 ... Head assertions in tests use HEAD_REVISION, never a literal" — Source: STAGE-INPUT `task`
- "No new dependency" and the D6 bounds (no camera, media, push or realtime I/O; synthetic only; no secrets; no deploy, az, gh or eas call; no git remote; do not edit `apps/`, `scripts/spikes/` or `infra/`) — Source: STAGE-INPUT `task`
- AC-7.2 (every trigger: timing and recipient tested, copy rotated), AC-7.3 (per-trigger quiet policy; partner live snap silent, not held), AC-7.4 (nudge max 3 per partner per day, call-out only 60 min overdue, one per session, server-side), AC-7.6 (`snap_now` once per moment, never for an ended session) — Source: research §Scope, `delivery/cotraining/SPEC.md:198-202`
- Verification: `node scripts/check.mjs` exits 0 with the slice staged — Source: STAGE-INPUT `task`

### Derived Objectives

- One `POLICY` row per `Trigger` (recipient, timing kind, quiet policy, `opt_out_allowed`) with a completeness test — Derived from: research §Selected Approach, AC-7.2/7.3
- Schedule numbers live in one nested `NotifySchedule` settings dataclass (one new settings key) — Derived from: research Open Decision 3, AGENTS.md "Domain purity"
- Every scheduled enqueue runs through `run_command` with one `reminder_queued` event (ids only) — Derived from: research Open Decision 1, AC-X2
- New table entered in `PERSONAL_DATA_MAP` (pseudonym keys, no `ct_erasure` privilege) and in the grants matrix — Derived from: research §Evidence "Nudges, call-outs, storage and erasure", `services/api/AGENTS.md`
- Every new enqueuing trigger has a fake test and a database twin as `ct_api`/`ct_jobs` — Derived from: `services/api/AGENTS.md` "Outbox"
- The OpenAPI contract and the generated TS client are regenerated for the two new routes — Derived from: research §Implementation impact, CLAUDE.md (AC-X6)

## Root Cause and Fix

N/A - change task: new triggers and nudges, no defect being fixed.

## Context

### Files this plan touches

Add:

- `services/api/alembic/versions/0013_partner_nudges.py` — add: revision `"0013"`, `down_revision = "0010"`; table `partner_nudges`, indexes, grants as literals
- `services/api/cotraining/domain/notify.py` — add: `Recipient`, `Timing`, `TriggerRule`, `POLICY`, due-instant functions, nudge and call-out rules, `may_send_snap_now`
- `services/api/cotraining/app/notify/__init__.py` — add: package docstring
- `services/api/cotraining/app/notify/model.py` — add: stable refusal codes and the `reminder_queued` event type constant
- `services/api/cotraining/app/notify/tick.py` — add: `NotifyTick`
- `services/api/cotraining/app/notify/service.py` — add: `NudgeService` (`nudge`, `call_out`)
- `services/api/cotraining/adapters/db/nudges.py` — add: `SqlNudgeStore`
- `services/api/cotraining/http/nudges.py` — add: `POST /v1/pacts/{pact_id}/nudges`, `POST /v1/sessions/{session_id}/call-out`
- `services/api/tests/app/notify_support.py` — add: builders for pacts, members and sessions used by the notify tests (synthetic names only)
- `services/api/tests/domain/test_notify.py` — add
- `services/api/tests/app/test_notify_policy_table.py` — add
- `services/api/tests/app/test_notify_tick.py` — add
- `services/api/tests/app/test_nudges.py` — add
- `services/api/tests/http/test_nudge_routes.py` — add
- `services/api/tests/db/test_nudge_migration.py` — add
- `services/api/tests/db/test_nudge_store.py` — add
- `services/api/tests/db/test_notify_events.py` — add

Modify:

- `services/api/cotraining/domain/quiet_hours.py` — `QuietPolicy.silent`; pure `in_quiet_window`; `release_at` treats `silent` as due
- `services/api/cotraining/app/outbox.py` — `dedupe_key(..., occasion=None)`; `silent` handling in the drain (`PushMessage.silent`)
- `services/api/cotraining/app/ports.py` — `PushMessage.silent`, `NudgeRecord`, `NudgeStore`, `UnitOfWork.nudges`, `OutboxStore.count_kind`
- `services/api/cotraining/adapters/db/outbox.py` — `count_kind`
- `services/api/cotraining/adapters/db/uow.py` — `nudges` property
- `services/api/cotraining/adapters/db/grants.py` — `partner_nudges` rows of the matrix
- `services/api/cotraining/app/erasure/model.py` — `PERSONAL_DATA_MAP["partner_nudges"]`
- `services/api/cotraining/settings.py` — `NotifySchedule` dataclass and the `notify_schedule` key
- `services/api/cotraining/composition.py` — `build_notify_tick`, `Container.nudges`
- `services/api/cotraining/jobs/tick.py` — `notify` step and its log line in `beat_loop`, `run_tick`, `main`
- `services/api/cotraining/http/__init__.py` — `include_router(nudges.router)`
- `services/api/cotraining/app/checkin/commands.py` — `push` reads its quiet policy from `notify.POLICY`; one `push(... Trigger.session_started ...)` in `CheckInService.start`
- `services/api/tests/fakes.py` — `InMemoryNudgeStore`, `FakeUnitOfWork.nudges`, `count_kind` on the fake outbox, `RecordingPushSender` keeps `silent`
- `services/api/tests/db/support.py` — `HEAD_REVISION = "0013"`
- `services/api/tests/app/test_outbox.py` — dedupe occasion, `silent` enqueue, one test per new enqueuing trigger
- `services/api/tests/app/test_outbox_drain.py` — `silent` row inside the window is sent with `silent=True`, not held
- `services/api/tests/domain/test_quiet_hours.py` — `silent` and `in_quiet_window`
- `services/api/tests/db/test_outbox_store.py` — `count_kind` as `ct_api` and `ct_jobs`; database twin of each new trigger's insert
- `services/api/tests/app/test_checkin_commands.py` — `start` enqueues `session_started` for the partner (and only it)
- `services/api/tests/test_settings.py` — names count 100 to 101; `notify_schedule` defaults
- `services/api/tests/test_composition.py` — `build_notify_tick` returns `None` without a database URL, as its siblings
- `services/api/tests/test_tick.py` — the notify step runs in the beat and logs its line
- `services/api/tests/test_openapi.py` — the two new operations (only if it enumerates paths)
- `services/api/tests/http/test_pact_membership.py` and `services/api/tests/http/test_session_membership.py` — only if a new route needs a body fixture for the 404 check
- `services/api/tests/http/conftest.py` — only if the test container needs `nudges`
- `packages/contracts/openapi.json` — regenerated
- `packages/contracts/src/schema.d.ts` — regenerated
- `docs/DECISIONS.md` — section "W12a decisions (slice wp7-triggers-nudges, 2026-12-30)"
- `services/api/AGENTS.md` — notify, nudges, the `silent` policy, the new table
- `docs/STORE-METADATA.md` — only if Step 6.3 finds a privacy answer changes

Read-only reference:

- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`, `packages/contracts/AGENTS.md`, `docs/DECISIONS.md` (W5 decisions, W15 early)
- `services/api/cotraining/domain/push_copy.py` (`Trigger`, `CATALOGUE`, `variant`, `render`)
- `services/api/cotraining/app/events.py` (`run_command`, `NewEvent`), `app/checkin/tick.py` (`_attempt`, `_due_sessions`, `day_close_at`), `app/planning/tick.py` (`partner_name`, `recipient_lang`), `app/checkin/rescue.py`, `domain/rescue.py`, `domain/planning_rules.py`
- `services/api/alembic/versions/0009_reports_blocks.py` (table and grants shape), `0004_notification_outbox.py`
- `services/api/http/deps.py`, `http/checkin.py` (route shape)
- `services/api/tests/db/test_erasure_coverage.py`, `tests/db/test_grants.py`, `tests/test_alembic_revisions.py` (they pick up the new table automatically; they are run, not edited)
- `delivery/cotraining/BRIEF.md:56-58, 279, 337-358`, `delivery/cotraining/SPEC.md:198-202, 327-341` (platform repo)

### Standards to follow

- `CLAUDE.md` "Commands" and "Rules" — every command, the `check.mjs` verification, synthetic data only
- `services/api/AGENTS.md` — domain purity (no literal equal to a settings number in `domain/`, `tools/scan.py`), one `run_command` and one event per state change, ids not text in payloads, frozen migrations with literal role names, a `PERSONAL_DATA_MAP` entry per new user-keyed table, "a new trigger that enqueues adds a fake test and a database twin"
- `packages/contracts/AGENTS.md` — regenerate with `npm run generate -w @cotraining/contracts`, never hand-edit
- `docs/DECISIONS.md` — dated slice section shape

### External dependencies

- None. No new package; no SDK, HTTP client or push provider (D6, D10). `uv sync --project services/api` and `npm ci` install only what the lockfiles already pin.

## Adjacent Code

- `services/api/cotraining/app/checkin/commands.py:168-195` (`push`) — the one enqueue helper of the check-in commands; it changes only to take its quiet policy from `notify.POLICY[trigger].quiet` (every wired row is `hold`, so the existing producers' rows are byte-identical); `variant_index=0` stays for the existing producers (Open Decision 9).
- `services/api/cotraining/app/planning/tick.py:271-284` (`plan_locked`) — reads and writes the outbox; unchanged, only its `POLICY` row is added.
- `services/api/cotraining/app/checkin/tick.py` — the sibling `wp5-miss-rescue-weekclose` edits it; not edited here (research Alternative B). `NotifyTick` reads the same `PlanningStore`.
- `services/api/cotraining/app/outbox.py:152-163, 250-278` (payload read, drain) — reads `quiet`; changes so a `silent` row inside the window is sent with `silent=True` instead of held.
- `services/api/cotraining/app/retention/` — prunes sent outbox rows; unchanged, which is why nudge limits do not count outbox rows (research Alternative C).
- `services/api/cotraining/app/erasure/model.py:112-133` (`reports`, `blocks`) — the precedent the new entry copies.

## Simplest Version Considered

The smallest change meeting the requirements: the `POLICY` table and its completeness test, plus `NudgeService` limits. That alone leaves AC-7.2 untrue for the twelve schedule-driven and immediate triggers that have no producer, and AC-7.3 unexpressible (no `silent`). The plan adds: the `NotifyTick` (the schedule-driven triggers, judged at send time because the outbox cannot withdraw a row, research Alternative A), the `session_started` producer, `silent`, an `occasion` suffix for the two-reminder triggers, and the `partner_nudges` table (the only store that can count exactly, research Alternative C). It does not add an opt-out store, custom nudge text, chat-linked nudges or snap producers (Out of Scope).

## Implementation Checklist

### [ ] Phase 0: Install and characterise

<!-- parallelizable: false -->

- [ ] Step 0.1: Install per `CLAUDE.md` "Commands": `uv sync --project services/api` and `npm ci` at the worktree root
  - Why: STAGE-INPUT `task` ("install what CLAUDE.md says")
  - Success: both exit 0; `git -C C:/dev/af-wt/wp7-triggers-nudges status --short` shows no lockfile change
  - Validation: `git -C C:/dev/af-wt/wp7-triggers-nudges diff --stat -- uv.lock services/api/uv.lock package-lock.json` prints nothing
- [ ] Step 0.2: Run the baseline `node scripts/check.mjs` before any edit and record its result in the changes log
  - Why: characterisation before change (platform CLAUDE.md non-negotiable 2); separates pre-existing reds from this slice's
  - Success: exit code and failing step (if any) recorded
  - Validation: `node scripts/check.mjs`
- [ ] Step 0.3: Add characterisation assertions to `services/api/tests/app/test_outbox.py`: `dedupe_key(Trigger.plan_locked, e, r)` equals `"plan_locked:<e>:<r>"`, and the payload of a `hold` enqueue is exactly `{body, tz, quiet}`
  - Why: the existing key and payload shape must survive the `occasion` and `silent` edits (research §Evidence "Outbox and drain")
  - Success: the new tests pass on the unedited code
  - Validation: `uv run --directory services/api pytest tests/app/test_outbox.py`

### [ ] Phase 1: Policy, quiet hours and settings (pure)

<!-- parallelizable: false -->

- [ ] Step 1.1: In `services/api/cotraining/domain/quiet_hours.py` add `QuietPolicy.silent = "silent"` (never held; sent at its due instant without sound when inside the window), a pure `in_quiet_window(at, tz, *, start_minute, end_minute) -> bool` extracted from `release_at`'s `inside` computation, and make `release_at` return `due_utc` for `silent` as for `exempt`; update the module docstring lines 14-15 to point at `domain.notify`
  - Why: AC-7.3 "partner live snap is delivered silently, not held"; research Alternative E
  - Success: `release_at(..., policy=QuietPolicy.silent)` inside the window returns `due`; `in_quiet_window` agrees with `release_at` for `hold` across midnight-spanning and non-spanning windows
  - Validation: `uv run --directory services/api pytest tests/domain/test_quiet_hours.py`
- [ ] Step 1.2: In `services/api/cotraining/settings.py` add a frozen `NotifySchedule` dataclass (as `PlanLock`): `plan_reminder_times` (12:00, 18:00 as minutes of day, BRIEF table), `slot_lead_minutes` 30, `day_ending_minute` 20:00, `rescue_expiring_lead_hours` 4, `week_closed_minute` 07:00 (Monday), `verify_reminder_hours` (4, 20), and the per-trigger catch-up bounds (Open Decision 4); add one `Settings` key `notify_schedule` with a `default_factory`, each value commented with its BRIEF/SPEC line. `slot_overdue` reuses `callout_after_minutes`.
  - Why: research Open Decision 3; domain purity (no settings-equal literals in `domain/`)
  - Success: `DEFAULTS.notify_schedule` exists; the settings names count is 101
  - Validation: `uv run --directory services/api pytest tests/test_settings.py` after Step 1.3's test edit
- [ ] Step 1.3: In `services/api/tests/test_settings.py` change `assert len(names) == 100` to `101` and add a defaults test for `notify_schedule` flattened as `settings_default_values` does for `PlanLock`
  - Why: research §Parallel-slice collision points (one key, one count change)
  - Success: test passes
  - Validation: `uv run --directory services/api pytest tests/test_settings.py`
- [ ] Step 1.4: Add `services/api/cotraining/domain/notify.py`: enums `Recipient` (`self_`, `partner`, `both`, `verifier`, `owner`, `recipient`), `Timing` (`immediate`, `scheduled`, `unwired`); frozen `TriggerRule(recipient, timing, quiet: QuietPolicy, opt_out_allowed: bool)`; `POLICY: Mapping[Trigger, TriggerRule]` as a `MappingProxyType` with one row per `Trigger` per the research table (`snap_now` exempt and not opt-out-able; `partner_live_snap` silent and unwired; `session_missed`, `verification_pending` not opt-out-able; nudge, call-out, chat and reaction `hold`; `chat_message`, `reaction`, `snap_now`, `partner_live_snap` `unwired`); pure due-instant functions taking the `NotifySchedule` and zone (`plan_reminder_dues(week, tz, schedule)`, `slot_starting_due`, `partner_due_due`, `slot_overdue_due`, `day_ending_due`, `rescue_expiring_due`, `week_closed_due`, `verification_dues`) each returning UTC instants and a `late_after` bound; `nudge_allowed(sent_today: int, settings) -> bool`; `call_out_allowed(slot_start_at, now, already_called: bool, status, settings) -> bool`; `may_send_snap_now(moment_id, session_ended_at, already_sent_for_moment: bool) -> bool`
  - Why: research §Selected Approach, PATTERNS 11 (`delivery/cotraining/design/PATTERNS.md:97`), AC-7.2/7.3/7.4/7.6
  - Success: module imports only `domain` and `settings`; `tools/scan.py` reports nothing
  - Validation: `uv run --directory services/api python -m tools.scan` (or the scan step inside `check.mjs` if it has no standalone entry)
- [ ] Step 1.5: Add `services/api/tests/domain/test_notify.py`: each due function at a fixed synthetic instant in two zones (one across a DST change), `late_after` bounds, `nudge_allowed` at 2/3/4, `call_out_allowed` at 59/60 minutes and when already called or the session started, `may_send_snap_now` true once, false on the second call for the same moment and false for an ended session
  - Why: AC-7.2 timing, AC-7.4, AC-7.6
  - Success: tests pass
  - Validation: `uv run --directory services/api pytest tests/domain/test_notify.py tests/domain/test_quiet_hours.py`

### [ ] Phase 2: Ports, outbox and fakes

<!-- parallelizable: false -->

- [ ] Step 2.1: In `services/api/cotraining/app/ports.py` add `PushMessage.silent: bool = False` (kept out of `repr`'s secret fields), `OutboxStore.count_kind(user_id, kind) -> int`, frozen `NudgeRecord(id, pact_id, sender_id, recipient_id, kind, session_id, local_day, created_at)`, a `NudgeStore` protocol (`insert`, `count_sent(sender_id, recipient_id, local_day)`, `called_out(session_id) -> bool`) and `UnitOfWork.nudges: NudgeStore`
  - Why: research §Implementation impact "Edited files"
  - Success: mypy strict passes after Steps 2.2-2.4
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 2.2: In `services/api/cotraining/app/outbox.py` give `dedupe_key` an optional `occasion: str | None = None` appended as `:<occasion>` (unchanged key when `None`), thread `occasion` through `enqueue_push`, and in the drain send a row whose policy is `silent` with `PushMessage(..., silent=True)` instead of `mark_held` when claimed inside the window (via `in_quiet_window`)
  - Why: two-reminder triggers (`plan_not_set`, `verification_pending`) need two keys per cause; AC-7.3
  - Success: Step 0.3's characterisation still passes; a `silent` row inside the window is sent, a `hold` row is still held
  - Validation: `uv run --directory services/api pytest tests/app/test_outbox.py tests/app/test_outbox_drain.py`
- [ ] Step 2.3: In `services/api/cotraining/adapters/db/outbox.py` add `count_kind` (`SELECT count(*) ... WHERE user_id = :u AND kind = :k`, allowed to `ct_api` and `ct_jobs` by `grants.py:281-300`)
  - Why: research Q6 (copy rotation index)
  - Success: database twin in Step 5.3 passes
  - Validation: `uv run --directory services/api pytest tests/db/test_outbox_store.py`
- [ ] Step 2.4: In `services/api/tests/fakes.py` add `InMemoryNudgeStore`, `FakeUnitOfWork.nudges`, `count_kind` on the in-memory outbox, and keep `silent` in `RecordingPushSender`'s record
  - Why: `services/api/AGENTS.md` "a new trigger that enqueues adds a fake test"
  - Success: existing app tests unchanged and green
  - Validation: `uv run --directory services/api pytest tests/app`
- [ ] Step 2.5: Extend `services/api/tests/app/test_outbox.py` (occasion keys distinct, `silent` payload) and `services/api/tests/app/test_outbox_drain.py` (`silent` inside the window: sent, `silent=True`, not held; outside: sent, `silent=False`)
  - Why: AC-7.3
  - Success: tests pass
  - Validation: `uv run --directory services/api pytest tests/app/test_outbox.py tests/app/test_outbox_drain.py`

### [ ] Phase 3: Migration, store, grants, erasure

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `services/api/alembic/versions/0013_partner_nudges.py` (`revision = "0013"`, `down_revision = "0010"`): table `partner_nudges` (`id uuid pk`, `pact_id uuid fk pacts`, `sender_id uuid fk users`, `recipient_id uuid fk users`, `kind text CHECK (kind IN ('nudge','call_out'))`, `session_id uuid null fk planned sessions`, `local_day date`, `created_at timestamptz`), a partial unique index on `session_id WHERE kind = 'call_out'` (one per session), an index on `(sender_id, recipient_id, local_day)`; grants as literals mirroring `0009_reports_blocks.py`: `ct_api` SELECT, INSERT; `ct_jobs` none unless the erasure pseudonymisation needs UPDATE as for `reports` (copy exactly what 0009 grants); `downgrade` drops the table. No `cotraining` import.
  - Why: research §Selected Approach, Alternative C/D; STAGE-INPUT migration note
  - Success: `tests/test_alembic_revisions.py` passes; upgrade and downgrade run on localhost
  - Validation: `uv run --directory services/api pytest tests/test_alembic_revisions.py tests/db/test_nudge_migration.py`
- [ ] Step 3.2: In `services/api/tests/db/support.py` set `HEAD_REVISION = "0013"`
  - Why: STAGE-INPUT migration note
  - Success: no test asserts a literal head (grep `"0010"` in `services/api/tests` shows none outside revision-specific migration tests)
  - Validation: `git -C C:/dev/af-wt/wp7-triggers-nudges grep -n '"0010"' -- services/api/tests`
- [ ] Step 3.3: In `services/api/cotraining/adapters/db/grants.py` add the `partner_nudges` rows equal to the migration's grants
  - Why: `tests/db/test_grants.py` compares the declared matrix with the head
  - Success: `test_grants.py` passes
  - Validation: `uv run --directory services/api pytest tests/db/test_grants.py`
- [ ] Step 3.4: Add `services/api/cotraining/adapters/db/nudges.py` (`SqlNudgeStore`: `insert` returns false on the call-out unique violation, `count_sent`, `called_out`) and the `nudges` property in `services/api/cotraining/adapters/db/uow.py`
  - Why: research §Implementation impact
  - Success: Step 5.2 passes
  - Validation: `uv run --directory services/api pytest tests/db/test_nudge_store.py tests/db/test_uow.py`
- [ ] Step 3.5: In `services/api/cotraining/app/erasure/model.py` add `PERSONAL_DATA_MAP["partner_nudges"]` with `sender_id`, `recipient_id` as pseudonym (`_P`) and `pact_id`, `session_id` as not-a-user-id, following `reports`/`blocks`
  - Why: research assumption 4; `tests/db/test_erasure_coverage.py` fails otherwise
  - Success: erasure coverage passes
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_coverage.py tests/db/test_erasure_store.py`

### [ ] Phase 4: Producers, service, tick, routes, wiring

<!-- parallelizable: false -->

- [ ] Step 4.1: Add `services/api/cotraining/app/notify/__init__.py` and `app/notify/model.py` (`REMINDER_QUEUED = "reminder_queued"`, `NUDGE_SENT = "nudge_sent"`, `CALL_OUT_SENT = "call_out_sent"`; refusal codes `nudge_limit_reached`, `call_out_not_unlocked`, `call_out_already_sent`, `not_a_partner`)
  - Why: stable codes as `http/checkin.py:44-62`
  - Success: imported by Steps 4.2-4.5
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 4.2: Add `services/api/cotraining/app/notify/tick.py`, `NotifyTick(unit_factory, clock, ids, settings)` with one method per scheduled trigger (`plan_not_set`, `slot_starting`, `partner_due`, `slot_overdue`, `day_ending`, `verification_pending`, `rescue_expiring`, `week_closed`), each listing candidates from `PlanningStore` (`active_pacts`, `locked_weeks`, `open_sessions`, `pact_weeks`, `week_plans`) whose due instant is past and whose `late_after` is not, then one `run_command` per candidate that appends one `reminder_queued` event (trigger, entity, recipient, occasion ids only) and calls `enqueue_push` with `POLICY[trigger].quiet`, the occasion, and `variant_index = await uow.outbox.count_kind(...)` (rotation); a dedupe `False` raises the module's refusal so the command rolls back as a no-op (pattern `checkin/tick.py:96-150`). Names and languages via `planning/tick.py`'s `partner_name` and `recipient_lang`. `rescue_expiring` uses `domain/rescue.py` deadlines and `checkin/rescue.py:offer_recipient`.
  - Why: research Q1/Q2, Open Decisions 1 and 4, AC-7.2
  - Success: Step 5.1 passes; a second beat at the same instant enqueues nothing new
  - Validation: `uv run --directory services/api pytest tests/app/test_notify_tick.py`
- [ ] Step 4.3: Add `services/api/cotraining/app/notify/service.py`, `NudgeService(unit_factory, clock, ids, settings)`: `nudge(sender_id, pact_id)` refuses a non-member (404 path) and `nudge_limit_reached` when `nudge_allowed(count_sent(...))` is false, else in one `run_command` (`nudge_sent`) inserts the record and enqueues `Trigger.nudge` for the partner with `hold`, keyed by the nudge record id; `call_out(sender_id, session_id)` refuses the session owner calling himself, `call_out_not_unlocked` before `callout_after_minutes` past `slot_start_at` or once the session started, `call_out_already_sent` when `called_out`, else one `run_command` (`call_out_sent`), record and `Trigger.call_out` keyed by session. Presets only: no text field (Open Decision 7).
  - Why: AC-7.4, BRIEF:56-58, 372
  - Success: Step 5.1's `test_nudges.py` passes
  - Validation: `uv run --directory services/api pytest tests/app/test_nudges.py`
- [ ] Step 4.4: In `services/api/cotraining/app/checkin/commands.py` make `push` take `policy=POLICY[trigger].quiet` and add one `push(uow, ..., trigger=Trigger.session_started, session=..., recipient=other_member(pact, user_id), about=member)` in `CheckInService.start` (`commands.py:315`), inside the existing command, for both the photo and the manual path (Open Decision 6)
  - Why: research table row `session_started` (6A "immediately")
  - Success: `test_checkin_commands.py` gains a test that `start` enqueues exactly one `session_started` for the partner; the existing tests still pass (update any that assert an empty outbox after `start`)
  - Validation: `uv run --directory services/api pytest tests/app/test_checkin_commands.py tests/app/test_checkin_tick.py tests/app/test_rescue_commands.py`
- [ ] Step 4.5: Add `services/api/cotraining/http/nudges.py` (two routes, `require_member` / `require_session_member` before the body, 202 or 201 with the record id, 409 with the stable code as `detail`, empty request bodies) and register it in `services/api/cotraining/http/__init__.py`
  - Why: BRIEF:279, AC-X7, route shape `http/checkin.py:70-84`
  - Success: Step 5.4 passes; membership tests enumerate and cover both routes
  - Validation: `uv run --directory services/api pytest tests/http`
- [ ] Step 4.6: In `services/api/cotraining/composition.py` add `Container.nudges: NudgeService` built in `build_container` and `build_notify_tick(settings)` returning `None` without a database (mirror `build_checkin_tick`, `composition.py:237-252`); in `services/api/cotraining/jobs/tick.py` add a `notify` keyword to `beat_loop` and `run_tick`, a `_notify` step logging one count line per trigger, run after check-in and before the drain, and `notify=build_notify_tick(DEFAULTS)` in `main`; update the module docstring
  - Why: research §Evidence "Tick, composition"
  - Success: `test_composition.py` and `test_tick.py` pass with the new step
  - Validation: `uv run --directory services/api pytest tests/test_composition.py tests/test_tick.py tests/test_entrypoints.py`

### [ ] Phase 5: Tests for each trigger and route

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `services/api/tests/app/notify_support.py`, `services/api/tests/app/test_notify_policy_table.py` (the `POLICY` keys equal `set(Trigger)`; every `scheduled`/`immediate` row has a producer test named in a table in the test module; `unwired` rows are exactly `snap_now`, `partner_live_snap`, `chat_message`, `reaction`; `snap_now` exempt, `partner_live_snap` silent, opt-out flags per Step 1.4), `services/api/tests/app/test_notify_tick.py` (per scheduled trigger: recipient, due instant, not before due, not after `late_after`, once per occasion, skipped when the condition no longer holds e.g. session already started, rotation index increments) and `services/api/tests/app/test_nudges.py` (3 nudges then `nudge_limit_reached`; the count resets on the recipient's next local day; call-out at 59 min refused, at 60 min sent, second refused, refused once started; non-member refused)
  - Why: AC-7.2, AC-7.4, AC-7.6
  - Success: tests pass with fakes
  - Validation: `uv run --directory services/api pytest tests/app/test_notify_policy_table.py tests/app/test_notify_tick.py tests/app/test_nudges.py`
- [ ] Step 5.2: Add `services/api/tests/db/test_nudge_migration.py` (upgrade to `HEAD_REVISION`, columns, CHECK, partial unique index, downgrade to 0010 and back) and `services/api/tests/db/test_nudge_store.py` (insert, count per day, call-out uniqueness, `ct_api` allowed, `ct_jobs` and `ct_erasure` per the grants)
  - Why: migration and store twins
  - Success: tests pass against compose Postgres on localhost
  - Validation: `uv run --directory services/api pytest tests/db/test_nudge_migration.py tests/db/test_nudge_store.py`
- [ ] Step 5.3: Extend `services/api/tests/db/test_outbox_store.py` with `count_kind` as `ct_api` and `ct_jobs` and an insert twin per new enqueuing trigger (`session_started` as `ct_api`; tick triggers as `ct_jobs`; `nudge`, `call_out` as `ct_api`), and add `services/api/tests/db/test_notify_events.py` (one `reminder_queued` / `nudge_sent` / `call_out_sent` event per command, payload ids only, refusal leaves neither an event nor an outbox row)
  - Why: `services/api/AGENTS.md` "a database twin as `ct_api`"; AC-X2
  - Success: tests pass
  - Validation: `uv run --directory services/api pytest tests/db/test_outbox_store.py tests/db/test_notify_events.py`
- [ ] Step 5.4: Add `services/api/tests/http/test_nudge_routes.py` (201/202 path, 409 codes, 404 for a non-member before the body is read, no free-text field accepted); adjust `tests/http/test_pact_membership.py`, `tests/http/test_session_membership.py`, `tests/http/conftest.py` and `tests/test_openapi.py` only where they fail for the new routes
  - Why: AC-X7, AC-7.4 server-side
  - Success: `tests/http` and `tests/test_openapi.py` pass
  - Validation: `uv run --directory services/api pytest tests/http tests/test_openapi.py tests/test_openapi_auth.py`

### [ ] Phase 6: Contracts and docs

<!-- parallelizable: false -->

- [ ] Step 6.1: Regenerate `packages/contracts/openapi.json` and `packages/contracts/src/schema.d.ts` with `npm run generate -w @cotraining/contracts`
  - Why: CLAUDE.md (AC-X6); `check.mjs` fails on a stale client
  - Success: `npm run check -w @cotraining/contracts` exits 0
  - Validation: `npm run check -w @cotraining/contracts`
- [ ] Step 6.2: Add "W12a decisions (slice wp7-triggers-nudges, 2026-12-30)" to `docs/DECISIONS.md` before "David's decisions": the policy table and its numbers as proposals, `silent`, `reminder_queued` per reminder (no AC-X2 exception), catch-up bounds, `occasion` keys, rotation by `count_kind`, `partner_nudges` instead of `timeline_items` until the pair chat, presets only, `session_missed` owner side in-app, `session_started` for the manual path, existing producers keep variant 0, no opt-out store, `snap_now`/`partner_live_snap`/`chat_message`/`reaction` unwired with their follow-up owners, push sender still the stub (D6, D10)
  - Why: STAGE-INPUT `task`; every Open Decision below
  - Success: section present with each item
  - Validation: `git -C C:/dev/af-wt/wp7-triggers-nudges grep -n "W12a decisions (slice wp7-triggers-nudges" -- docs/DECISIONS.md`
- [ ] Step 6.3: Update `services/api/AGENTS.md` (notify module, `NotifyTick` place in the beat, the `silent` policy, `partner_nudges` and its erasure entry, "a new trigger gets a `POLICY` row"); read `docs/STORE-METADATA.md` and edit its privacy answers only if a nudge record (two user ids, a date, no text) changes one, recording the finding in the changes log either way
  - Why: platform non-negotiable 7 (docs ship with the code); research §Implementation impact
  - Success: AGENTS.md names each new piece
  - Validation: `git -C C:/dev/af-wt/wp7-triggers-nudges grep -n "partner_nudges" -- services/api/AGENTS.md`

### [ ] Phase 7: Validation

<!-- parallelizable: false -->

- [ ] Step 7.1: Run project-wide validation with the slice staged (`git -C C:/dev/af-wt/wp7-triggers-nudges add -A -- services packages docs` is staging, not a commit; the main session owns commits)
  - Commands: `node scripts/check.mjs`
  - Success: exit 0. A SQLSTATE XX000 on `ct_owner` or a lock error is a concurrent run by a sibling: wait a minute, rerun, and note it in the changes log
- [ ] Step 7.2: Confirm the bounds: no new dependency and no forbidden path touched
  - Commands: `git -C C:/dev/af-wt/wp7-triggers-nudges diff --cached --stat -- apps scripts/spikes infra services/api/pyproject.toml services/api/uv.lock package.json package-lock.json` prints nothing; `git -C C:/dev/af-wt/wp7-triggers-nudges grep -n -i "expo\|apns\|fcm\|httpx" -- services/api/cotraining/app/notify services/api/cotraining/domain/notify.py` prints nothing
- [ ] Step 7.3: Fix minor issues inline (ruff, format, mypy, obvious test fixture gaps)
- [ ] Step 7.4: For anything beyond minor (a needed dependency, a spec contradiction, a sibling-owned file): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The slice's verification passes — Command: `node scripts/check.mjs` — Traces to: STAGE-INPUT `task`
- Every `Trigger` has exactly one `POLICY` row, and the unwired set is exactly the four snap/chat triggers — Command: `uv run --directory services/api pytest tests/app/test_notify_policy_table.py` — Traces to: AC-7.2, user requirement "defined but wired to nothing"
- Each scheduled trigger enqueues once per occasion for the right recipient at its due instant — Command: `uv run --directory services/api pytest tests/app/test_notify_tick.py` — Traces to: AC-7.2
- `silent` rows inside quiet hours are sent with `silent=True`, `hold` rows held — Command: `uv run --directory services/api pytest tests/app/test_outbox_drain.py tests/domain/test_quiet_hours.py` — Traces to: AC-7.3
- Nudge and call-out limits refuse with stable codes, server-side — Command: `uv run --directory services/api pytest tests/app/test_nudges.py tests/http/test_nudge_routes.py` — Traces to: AC-7.4
- `may_send_snap_now` is true once per moment and false for an ended session — Command: `uv run --directory services/api pytest tests/domain/test_notify.py` — Traces to: AC-7.6
- Migration head is 0013 and the new table is covered by grants and erasure — Command: `uv run --directory services/api pytest tests/db/test_nudge_migration.py tests/db/test_grants.py tests/db/test_erasure_coverage.py` — Traces to: STAGE-INPUT migration note, `services/api/AGENTS.md`
- No forbidden path or dependency changed — Command: Step 7.2's two commands print nothing — Traces to: STAGE-INPUT bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The proposed numbers (12:00/18:00, 30 min, 20:00, 4 h, 07:00, 4 h/20 h, catch-up bounds) and the policy rows match David's reading of the BRIEF table — How to verify: read `docs/DECISIONS.md` "W12a decisions" against `delivery/cotraining/BRIEF.md:337-352` and `SPEC.md:327-341` — Traces to: research assumption 3
- The DECISIONS section's follow-up owners (moment job, media, pair chat, opt-out store, `wp7-push-client`) are right — How to verify: compare with `delivery/cotraining/build/WAVE-PLAN.md` — Traces to: user requirement "named follow-ups"

## Testing

Characterisation first: Step 0.2 records the baseline `check.mjs`; Step 0.3 pins today's dedupe key and payload shape before `outbox.py` changes, and the existing producers' tests (planning tick, check-in, rescue, outbox, drain) must stay green unchanged except where `start` now enqueues `session_started` (Step 4.4 updates only those assertions). Suites: domain (`tests/domain/test_notify.py`, `test_quiet_hours.py`), app with fakes (`test_notify_policy_table.py`, `test_notify_tick.py`, `test_nudges.py`, `test_outbox*.py`, `test_checkin_commands.py`), database twins on localhost compose Postgres (`tests/db/test_nudge_*.py`, `test_outbox_store.py`, `test_notify_events.py`, `test_grants.py`, `test_erasure_coverage.py`), HTTP (`tests/http/test_nudge_routes.py`, membership enumerations), and the whole of `check.mjs`. All data synthetic (fixed uuids, invented first names).

Negative controls (run once, recorded in the changes log, then restored with `git -C <worktree> checkout -- <file>`): delete one row from `POLICY` and see `test_notify_policy_table.py` fail; set `nudges_per_day` to 4 in a test's settings and see the third-plus-one nudge accepted (the test fails); change `silent` to be held in the drain and see `test_outbox_drain.py` fail.

Why it was not caught: N/A - change task, no defect

## Falsifiable Verification

- Every trigger has a policy row. Fails when: `test_notify_policy_table.py` reports a `Trigger` missing from `POLICY` or a key not in `Trigger`
- Scheduled reminders are enqueued once and only while still useful. Fails when: a second `NotifyTick` beat at the same instant adds an outbox row, or a `slot_starting` row is enqueued after the slot start
- A partner live snap is never held. Fails when: `test_outbox_drain.py` sees `mark_held` for a `silent` row inside the quiet window
- Nudges stop at the limit server-side. Fails when: a fourth nudge from the same sender to the same recipient on the same local day returns other than 409 `nudge_limit_reached`
- A call-out unlocks only at 60 minutes overdue and once. Fails when: a call-out at 59 minutes, a second call-out, or one after the session started is accepted
- `snap_now` is guarded. Fails when: `may_send_snap_now` returns true for an ended session or twice for one moment
- Nothing sends. Fails when: Step 7.2's grep finds a push-provider or HTTP-client reference, or `build_outbox_drainer(None)` stops returning `None`
- The migration is 0013 on 0010. Fails when: `tests/db/test_nudge_migration.py` or `tests/test_alembic_revisions.py` fails, or a test asserts a literal head

## Bug Class and Guard

N/A - change task: no defect class is being fixed; the completeness test in `test_notify_policy_table.py` is a property of the new table, not a bug-class guard.

## Risks

- Sibling slices edit `settings.py` (names count), `fakes.py`, `composition.py`, `jobs/tick.py`, `ports.py`, `uow.py`, `erasure/model.py` and `PERSONAL_DATA_MAP` — Mitigation: additive edits only, one settings key; the landing order resolves the count and re-points `down_revision`
- `wp5-miss-rescue-weekclose` changes `checkin/commands.py` too — Mitigation: this slice adds one call in `start` and one argument in `push`; nothing in the miss/rescue/week-close paths
- Shared compose Postgres with parallel runs — Mitigation: wait a minute and rerun on XX000 or a lock error, noted in the changes log
- Adding `session_started` changes outbox counts other tests assert — Mitigation: Step 4.4 updates only those assertions and records each
- A `domain/notify.py` literal equal to a settings number trips `tools/scan.py` — Mitigation: every number comes from `NotifySchedule` or `Settings`
- The append-only log grows by one event per reminder — Mitigation: closed beta (10 pairs), a few events per session; recorded in DECISIONS (Open Decision 1)

## Open Decisions (resolve before implementing)

Taken unattended on the research's recommendations; each is written into the DECISIONS section (Step 6.2) so David can override at the plan gate.

- 1. Scheduled push with no state change — Recommended: one `reminder_queued` event per reminder through `run_command`, no AC-X2 exception. Impact if deferred: the tick has no idempotency guard pattern to follow
- 2. `snap_now` and `partner_live_snap` — Recommended: policy rows, the AC-7.6 guard and tests only; producers are the moment and media slices' follow-ups. Impact if deferred: none; an invented helper signature would be the risk
- 3. Schedule numbers — Recommended: one nested `NotifySchedule` settings key. Impact if deferred: ten flat keys collide with every sibling's count
- 4. Catch-up grace — Recommended: per-trigger `late_after` bounds in `NotifySchedule`, skipping a reminder once the cause's next phase has begun. Impact if deferred: stale pushes after downtime
- 5. Owner's own `session_missed` — Recommended: leave as on main (partner rescue offer only), owner side in-app, recorded for David. Impact if deferred: none
- 6. `session_started` on the manual check-in path — Recommended: enqueue it for both paths (outbox only). Impact if deferred: AC-7.2 untested for that path
- 7. Nudge text — Recommended: presets only; custom text arrives with the pair chat. Impact if deferred: a new free-text personal-data category
- 8. Per-category opt-outs — Recommended: record `opt_out_allowed` in `POLICY` only, no preference store. Impact if deferred: none before the settings screen
- 9. Rotation for the existing producers (planner's own addition) — Recommended: new producers rotate by `count_kind`; `plan_locked`, `session_finished`, `proof_*`, `session_missed` keep `variant_index=0` to keep this slice's diff off their tests. Impact if deferred: AC-7.2's rotation holds only for the new producers until a follow-up switches the five

## Out of Scope

- Any `PushSender` adapter, Expo/APNs/FCM call or HTTP client; `wp7-push-client` — Reason: D6, D10; HELD by David
- Producers of `snap_now` and `partner_live_snap` — Reason: `snap_moments` and media do not exist before the WP4 gate (SPEC 6A); a producer would be invented
- `chat_message`, `reaction` producers and `timeline_items` linkage of nudges — Reason: `wp4b-pair-chat-api` owns the chat (WAVE-PLAN:143)
- Per-user opt-out store and settings screen — Reason: no table or screen yet (BRIEF:355-358); its own slice
- AC-7.5 device delivery test and the 120-character cap — Reason: `wp7-device-delivery`
- Changes to `app/checkin/tick.py` and the miss/rescue/week-close paths — Reason: sibling `wp5-miss-rescue-weekclose`
- `apps/`, `scripts/spikes/`, `infra/` — Reason: STAGE-INPUT bounds
- Any deploy, az, gh or eas call, git remote, commit or push — Reason: D6 and A10; the main session owns commits
