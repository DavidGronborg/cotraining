<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: research:wp7-triggers-nudges -->
# Research: wp7-triggers-nudges (full trigger table, quiet-hours wiring, nudges and call-outs, outbox only)

**Commit:** ea24027a1d2db131fb7b5aa926c95891bb849308
**Branch:** run/wp7-triggers-nudges
**Repo:** wp7-triggers-nudges (worktree of C:/dev/cotraining)
**Date:** 2026-12-30

CoTraining BUILD wave W12a, slice `wp7-triggers-nudges` (WP7, E7-2 to E7-4, AC-7.2 to AC-7.4, AC-7.6). cotraining-D10 pulled it forward before the WP4 gate "behind ports with no sending" (`delivery/cotraining/decisions/2026-12-30-1.md` in the platform repo): the outbox is written, the push sender stays the stub that is on main, `wp7-push-client` stays HELD. This research records what main already has, what is missing for each trigger of the Brief's table as amended by SPEC 6A, and the approach for the plan. Paths below are relative to the worktree unless they start with `delivery/` (platform repo, `C:/dev/AgentFabrikken/AgentFabrikken`). No install was run: research changes no code (the implementer runs `uv sync --project services/api` and `npm ci`, CLAUDE.md "Commands").

## Scope and Success Criteria

- Scope in: (1) the full trigger table as a pure policy (recipient, timing, quiet policy, opt-out class) over the 20 triggers of `cotraining.domain.push_copy.Trigger`; (2) the tick step that enqueues the schedule-driven triggers into the existing outbox; (3) quiet-hours wiring per trigger, including the "silent, not held" rule for a partner live snap; (4) nudges and call-outs with the AC-7.4 limits enforced server-side; (5) copy rotation from `push_copy`'s catalogue; (6) the AC-7.6 once-per-moment, never-for-an-ended-session guard for `snap_now`, as a defined pure rule wired to nothing; (7) the slice's own DECISIONS section, AGENTS.md and tests.
- Scope out (D6, D10): any `PushSender` adapter, Expo/APNs/FCM call, HTTP client, new dependency; device-token use beyond what `ct_jobs` already reads; the snap, moment, media and realtime producers (`snap_now`, `partner_live_snap` have no producer on main); the pair chat (`chat_message`, `reaction`, owned by parallel slice `wp4b-pair-chat-api`); `apps/`, `scripts/spikes/`, `infra/`; the device test AC-7.5 (`wp7-device-delivery`).
- Assumptions (nobody could be asked):
  1. A scheduled push with no state change is enqueued through `run_command` with its own small event (see Open Decision 1); the alternative is a documented exception to AC-X2.
  2. Nudge and call-out carry no free text in this slice (presets only; custom text waits for the pair chat); this avoids a new category of personal data (AC-X12) and an erasure entry for free text.
  3. Every number is a proposal in `settings.py`, as W5 decision 8 did; the Brief gives the schedule, this slice only names the numbers it fixes.
  4. `PERSONAL_DATA_MAP` handling of the new table follows the `reports` and `blocks` precedent (pseudonym keys, no `ct_erasure` privilege).
  5. The platform's `scripts/already-shipped.mjs` was run with `--repo <worktree>`; its hits are the earlier `wp7-trigger-copy` slice (related, not the same change).
- Success criteria for this research:
  - the planner can write every file of the slice without re-investigating the outbox, the tick, the grants, the erasure map or the HTTP layer;
  - the selected approach cites evidence for each of AC-7.2, 7.3, 7.4 and 7.6;
  - the parallel-slice collision points (migration 0013, `settings.py`, `tests/fakes.py`, `composition.py`, `jobs/tick.py`) are named.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --repo C:/dev/af-wt/wp7-triggers-nudges --slug wp7-triggers-nudges --term NotifyTick --term partner_nudges --term call_out` exited 1 with 35 hits, all for the term `call_out`: one pickaxe commit (3c2f631 `wp7-trigger-copy`, the copy catalogue that defines `Trigger.call_out`), its plan and research files at HEAD, and copies of those two files in 16 worktrees. Dispositioned: related (the catalogue this slice calls), not the same change. `NotifyTick` and `partner_nudges` have no hit anywhere. A manual `git grep -il nudge -- services/api/cotraining` in `wp4b-pair-chat-api`, `wp5-miss-rescue-weekclose`, `wp6-projections-replay-ledger` and `wp4-session-start-draw` lists only `outbox.py`, `push_copy.py`, `quiet_hours.py`, `settings.py` (all as on main): no sibling implements nudges.
- Task kind: change - STAGE-INPUT `taskKind`: the slice extends the landed outbox (W5) and the five triggers already wired.
- Premise: CONFIRMED - the claims the task rests on, each checked at ea24027:
  - the push sender is a port with no adapter and the tick runs the drain only when one is injected: `services/api/cotraining/app/ports.py:474-478` (`PushSender`), `services/api/cotraining/composition.py` `build_outbox_drainer(None)` returns `None` (called at `services/api/cotraining/jobs/tick.py:223`), `DRAIN_OFF` at `tick.py:54`;
  - the outbox exists and is written only through `enqueue_push`: `services/api/cotraining/app/outbox.py:97-129`, dedupe key `<trigger>:<entity_id>:<recipient_id>` at `outbox.py:81-83`;
  - the copy catalogue exists with 20 triggers and `render`/`variant`: `services/api/cotraining/domain/push_copy.py:39-61` (`Trigger`), `:113` (`CATALOGUE`), `:425` and `:434` (`variant`, `render`);
  - five triggers are already wired: `plan_locked` (`services/api/cotraining/app/planning/tick.py:271-284`), `session_finished` (`services/api/cotraining/app/checkin/commands.py:378` and `checkin/tick.py:210`), `proof_approved` (`commands.py:434`), `proof_disputed` (`commands.py:477`), `session_missed` (`commands.py:218`); no other `Trigger.*` is referenced outside `push_copy.py` (grep over `cotraining/`);
  - the per-trigger quiet policy is still open: `services/api/cotraining/domain/quiet_hours.py:14-15` ("The per-trigger policy table ... is W16's") and DECISIONS "W5 decisions" item 9 (W16 keeps trigger wiring, recipient resolution, the per-trigger quiet policy and the module name `notify`);
  - the nudge and call-out limits have settings but no code: `services/api/cotraining/settings.py:63-64` (`nudges_per_day` 3, `callout_after_minutes` 60); no table named `timeline_items` or `nudges` exists in `alembic/versions/0001` to `0010`, and no `nudge` appears in `cotraining/` outside `push_copy.py`, `outbox.py`, `quiet_hours.py` and `settings.py`;
  - the head revision is 0010: `services/api/tests/db/support.py:41` (`HEAD_REVISION = "0010"`), `alembic/versions/0010_erasure_export_retention.py`.

## Research Questions

1. What does main already provide for each of the 20 triggers (producer, recipient, key, policy), and what is missing?
2. How should a schedule-driven trigger (reminders, overdue, day-ending, rescue-expiring, week-closed, verification-pending) be produced given that `run_command` writes exactly one event and the tick has no per-reminder state?
3. How is the per-trigger quiet policy expressed, and how does the "partner live snap is delivered silently, not held" rule (AC-7.3) fit the outbox, the drain and the `PushSender` port?
4. Where do nudges and call-outs live (storage, limits, API, erasure), given that the pair chat's `timeline_items` is a parallel slice's?
5. How do `snap_now` and `partner_live_snap` (no producer before the WP4 gate) satisfy AC-7.6 and AC-7.2 without inventing?
6. How is the copy rotation index chosen (the catalogue leaves it to the caller)?
7. What does the slice touch that other W12a slices also touch?

## Selected Approach

**A pure policy module `cotraining.domain.notify`, a `NotifyTick` step and a `NudgeService` in a new `cotraining.app.notify` package, one new table `partner_nudges` (revision 0013), a `silent` quiet policy, and a send-nothing wiring: everything ends in `notification_outbox`.**

**Rationale:** W5 decision 9 and `quiet_hours.py:14-15` name exactly this split (this slice keeps trigger wiring, recipients, the per-trigger quiet policy and the module name `notify`), and PATTERNS 11 names the shape (`domain.notify.schedule(trigger, local_time, rules) -> send_at | silent`, `delivery/cotraining/design/PATTERNS.md:97`). The outbox already deduplicates per recipient and applies quiet hours at enqueue and again at claim (`outbox.py:97-129`, DECISIONS W5 decisions 3 and 12), so the slice adds producers and a policy, not a second delivery path. Schedule-driven triggers are found by scanning the planning projection each beat, the pattern every existing tick step uses (`checkin/tick.py:1-47`, candidates then one `run_command` per candidate, a refusal as the idempotency guard). Nudges and call-outs need a durable record to count per day and per session, and neither the outbox (no sender column, retention prunes it) nor `domain_events` (`ct_api` reads no event content) can give it; `timeline_items` does not exist and belongs to `wp4b-pair-chat-api`, so a small own table is the only option that does not wait on or collide with a sibling.

**Pattern reference:** producers: `services/api/cotraining/app/checkin/commands.py:168-195` (`push`, the one helper that enqueues a trigger keyed by session and recipient) and `app/planning/tick.py:271-284` (a tick step enqueuing into its own command). Tick step shape: `app/checkin/tick.py:96-150` (`_attempt`, `_due_sessions`). Policy-as-data with a stable key set: `domain/push_copy.py:113` (`CATALOGUE`, `MappingProxyType`). Table with pseudonym keys and no erasure privilege: revision `0009_reports_blocks.py` and `app/erasure/model.py:112-133` (`reports`, `blocks`). Route shape: `http/checkin.py:70-84` (`SessionMember` dependency, 404 for a non-member, 409 with a stable code).

**Implementation impact (preview, not a plan; the plan must list every file, tests and tests/db included):**

New files:

- `services/api/alembic/versions/0013_partner_nudges.py` (revision `0013`, `down_revision = "0010"`; table, indexes, grants as literals);
- `services/api/cotraining/domain/notify.py` (the policy table `POLICY: Mapping[Trigger, TriggerRule]`, the due-instant rules, the nudge and call-out rules, the AC-7.6 guard);
- `services/api/cotraining/app/notify/__init__.py`, `app/notify/tick.py` (`NotifyTick`), `app/notify/service.py` (`NudgeService`: `nudge`, `call_out`), `app/notify/model.py` (stable codes);
- `services/api/cotraining/adapters/db/nudges.py` (`SqlNudgeStore`);
- `services/api/cotraining/http/nudges.py` (`POST /v1/pacts/{pact_id}/nudges`, `POST /v1/sessions/{session_id}/call-out`, per BRIEF:279);
- tests: `tests/domain/test_notify.py`, `tests/app/test_notify_tick.py`, `tests/app/test_nudges.py`, `tests/app/test_notify_policy_table.py` (every trigger has a row, recipient and timing test, AC-7.2), `tests/http/test_nudge_routes.py`, `tests/db/test_nudge_migration.py`, `tests/db/test_nudge_store.py`, `tests/db/test_notify_events.py`, and additions to `tests/app/test_outbox.py`, `tests/app/test_outbox_drain.py`, `tests/domain/test_quiet_hours.py`, `tests/db/test_outbox_store.py`.

Edited files:

- `services/api/cotraining/domain/quiet_hours.py` (a third `QuietPolicy` value `silent`, a pure `in_quiet_window`), `app/outbox.py` (dedupe `occasion` suffix, the `silent` flag in the payload and on the `PushMessage`), `app/ports.py` (`NudgeStore`, `UnitOfWork.nudges`, `OutboxStore.count_kind`, `PushMessage.silent`);
- `services/api/cotraining/adapters/db/outbox.py`, `adapters/db/uow.py`, `adapters/db/grants.py`, `app/erasure/model.py` (`PERSONAL_DATA_MAP` entry), `settings.py` (one nested `NotifySchedule` key, see Open Decision 3), `composition.py` (`build_notify_tick`, `Container.nudges`), `jobs/tick.py` (the step, its log line), `http/__init__.py` (router), `http/deps.py` only if a new dependency is needed;
- `services/api/cotraining/app/checkin/commands.py` (one `push` call in `start` for `session_started`);
- `services/api/tests/fakes.py` (`InMemoryNudgeStore`, `RecordingPushSender` silent flag, `FakeUnitOfWork.nudges`), `tests/db/support.py` (`HEAD_REVISION = "0013"`), `tests/test_settings.py`, `tests/test_composition.py`, `tests/test_tick.py`, `tests/http/test_pact_membership.py` and `test_session_membership.py` (enumerated routes), `tests/test_openapi.py`;
- `packages/contracts/openapi.json` and the generated `packages/contracts/src/schema.d.ts` (`npm run generate -w @cotraining/contracts`; `check.mjs` fails on a stale client);
- `docs/DECISIONS.md` (the slice's own section), `services/api/AGENTS.md` (notify, nudges, the silent policy, the table), and `docs/STORE-METADATA.md` privacy answers only if the plan finds a nudge row changes them (a nudge record holds two user ids and an instant, no text).

**What each acceptance criterion maps to:**

- AC-7.2: `POLICY` has one row per `Trigger`; each wired trigger has a test for timing and recipient; rotation index from `OutboxStore.count_kind` (Q6); copy is the existing catalogue (three variants da/en, one action, partner named: already tested in `tests/domain/test_push_copy.py`).
- AC-7.3: the policy per trigger (`hold`, `exempt`, `silent`) lives in `POLICY`; `snap_now` is `exempt`, `partner_live_snap` is `silent`, nudge and chat pushes `hold`, `session_missed`, `verification_pending` and `snap_now` `opt_out_allowed = False`.
- AC-7.4: `NudgeService.nudge` (per sender per recipient per local day, `nudges_per_day`) and `call_out` (not before `callout_after_minutes` overdue, one per session), both server-side with stable 409 codes.
- AC-7.6: `notify.may_send_snap_now(...)` and the dedupe key `snap_now:<moment_id>:<recipient>`; wired to nothing; the test proves once per moment and never for an ended session against the guard.

## Evidence

### Codebase

Outbox and drain (what the slice builds on):

- `services/api/cotraining/app/outbox.py:97-129` - `enqueue_push(uow, message_id, trigger, entity_id, recipient, lang, variant_index, partner_first_name, due_at, policy, now, settings)`: renders the body, applies `release_at` for `send_after`, writes payload `{body, tz, quiet}`, inserts with the dedupe key.
- `services/api/cotraining/app/outbox.py:152-163` and `:250-278` - the drain re-reads the payload, holds a row claimed inside the window (`mark_held`), sends one `PushMessage(token, kind, body)` per device token. There is no per-message silent flag today; `PushMessage` is `services/api/cotraining/app/ports.py:454-463` (`token`, `kind`, `body`).
- `services/api/cotraining/domain/quiet_hours.py:31-35` - `QuietPolicy` has `hold` and `exempt` only; `release_at` (`:47-86`) returns `due` for `exempt` and for an empty window. "Delivered silently" (AC-7.3) therefore needs a new value or a flag; nothing in main expresses it.
- `services/api/cotraining/settings.py:144-150` - quiet window 1320 to 420 minutes, retry, batch keys; `settings.py:63-64` - `nudges_per_day`, `callout_after_minutes`; `settings.py:57-61` - `verify_timeout_hours` 24, `rescue_window_hours` 24; `settings.py:46-48` - `plan_lock` Sunday 20:00.
- `services/api/alembic/versions/0004_notification_outbox.py:45-75` and `services/api/cotraining/adapters/db/grants.py:281-300` - `ct_api` SELECT and INSERT on the outbox; `ct_jobs` INSERT since 0005, SELECT on `kind` and `payload`. A `count of the recipient's rows of a kind` query is allowed for both roles on `user_id` and `kind`.
- `delivery/cotraining/SPEC.md:199` (AC-7.3) and `docs/DECISIONS.md` "W5 decisions" items 3, 9 and 12.

Producers on main and what remains (20 triggers; the BRIEF table is `delivery/cotraining/BRIEF.md:337-352`, amended by `delivery/cotraining/SPEC.md:327-341`):

| Trigger | Recipient | Timing (Brief / 6A) | On main | This slice |
| --- | --- | --- | --- | --- |
| `plan_not_set` | self | Sunday 12:00 and 18:00 | none | `NotifyTick`: members with no `week_plans` row for the due `planning` week; two occasions |
| `plan_locked` | both | Sunday 20:00 | wired, `planning/tick.py:271` | unchanged; policy row only |
| `slot_starting` | self | slot start minus 30 min | none | `NotifyTick`, planned sessions of a locked week |
| `partner_due` | partner | slot start | none | `NotifyTick` |
| `session_started` | partner | immediately (6A) | none | one `push` call in `CheckInService.start` (`commands.py:315`), keyed by session |
| `snap_now` | self | at the drawn moment (6A) | no producer: `snap_moments` does not exist | policy row, AC-7.6 guard, wired to nothing |
| `partner_live_snap` | partner | on each snap upload (6A) | no producer | policy row `silent`, wired to nothing |
| `session_finished` | partner | immediately (6A) | wired, `commands.py:378`, `checkin/tick.py:210` | unchanged |
| `verification_pending` | verifier | 4 h and 20 h after proof | none | `NotifyTick`, `submitted` sessions, two occasions |
| `proof_approved` / `proof_disputed` | owner | immediately | wired, `commands.py:434`, `:477` | unchanged |
| `slot_overdue` | partner | 60 min after slot start | none | `NotifyTick` (uses `callout_after_minutes`, the same 60) |
| `day_ending` | self | 20:00 on session day | none | `NotifyTick` |
| `session_missed` | both | 00:00 | wired for the partner's rescue offer, `commands.py:218` | unchanged; the owner's own copy (Brief says "Both") is Open Decision 5 |
| `rescue_expiring` | partner | 4 h before expiry | none | `NotifyTick`, missed sessions with an open rescue |
| `week_closed` | both | Monday 07:00 | none | `NotifyTick` over closed weeks (`pact_weeks.closed_at`, `ports.py:526-537`), so `checkin/tick.py` is not edited |
| `nudge` / `call_out` | recipient | immediately, held to 07:00 | none | `NudgeService` |
| `chat_message` / `reaction` | recipient | immediately | no `timeline_items` | policy row; producers are `wp4b-pair-chat-api`'s (named follow-up) |

Tick, composition and planning data the step reads:

- `services/api/cotraining/jobs/tick.py:143-177` (`beat_loop`) runs planner, check-in, retention, erasure, then drain; `:180-228` (`run_tick`, `main`) takes each step as an optional argument; `composition.py:237-252` (`build_checkin_tick`) shows the construction (`SqlUnitOfWork(engine, settings)`, `SystemClock`, `Uuid7Ids`). A `build_notify_tick` follows it and a `notify` keyword is added beside `checkin`.
- `services/api/cotraining/app/ports.py:616-728` - `PlanningStore`: `active_pacts` (members with `timezone` and `locale`), `locked_weeks`, `open_sessions(statuses)`, `pact_weeks`, `week_plans`, `sessions`; `PlannedSessionRecord` (`ports.py:553-585`) has `slot_start_at`, `scheduled_day`, `status`, `ended_at`, `missed_at`. No new read is needed for the schedule scans except a closed-week list, which `pact_weeks` already gives.
- `services/api/cotraining/app/checkin/tick.py:123-148` (`_due_sessions`), `:156-157` (`day_close_at`) - the candidate-listing and local-day-end helpers to mirror.
- `services/api/cotraining/app/checkin/rescue.py:53-60` (`offer_recipient`) and `domain/rescue.py:42-48` (`open_rescue_deadlines`; `rescue_deadline` is in `domain/planning_rules.py`) give the rescue expiry for `rescue_expiring`.
- `services/api/cotraining/app/events.py:123-148` - `run_command` requires exactly one event, `project` ignores an unmapped event type (`app/stats/projector.py:137-139`), so a `notification_queued`-style event does not touch the game projections.
- `services/api/cotraining/app/planning/tick.py:82-85` (`partner_name`, `PARTNER_FALLBACK`) and `:79-80` (`recipient_lang`) - the name and language resolution to reuse; `render` refuses an empty name.

Nudges, call-outs, storage and erasure:

- `delivery/cotraining/BRIEF.md:56-58` - "Nudge: one-tap preset or short custom text, sent as a push. Max 3 per partner per day. Call-out: unlocked only when a partner's slot is overdue by 60 minutes. Louder notification, one per session."; `BRIEF.md:279` (`POST /pacts/{id}/nudges`, `POST /sessions/{id}/call-out`); `delivery/cotraining/SPEC.md:200` (AC-7.4, "both enforced server-side"); `BRIEF.md:372` (wellbeing guardrail: limits enforced server-side).
- `services/api/alembic/versions/` has revisions 0001 to 0010 only; none creates `timeline_items` or a nudge table (`ls`, run today at ea24027). `delivery/cotraining/design/ARCHITECTURE.md:163` puts nudges in `timeline_items` once the pair chat exists (`delivery/cotraining/build/WAVE-PLAN.md:143`, slice `wp4b-pair-chat-api`, parallel in W12a).
- `services/api/cotraining/app/erasure/model.py:112-133` - `reports` and `blocks` keep user keys as pseudonyms (`_P`) and `ct_erasure` holds no privilege on them; `services/api/tests/db/test_erasure_coverage.py:1-60` fails until a new table's user-keyed, unkeyed-uuid and text columns are all named in `PERSONAL_DATA_MAP` or `NOT_A_USER_ID`. A `partner_nudges` table with `pact_id`, `sender_id`, `recipient_id` (user FKs), `kind` (text code), `session_id` (nullable, FK) and `created_at` has to be entered there.
- `services/api/AGENTS.md` "Outbox" paragraph - "A new trigger that enqueues adds a fake test (`tests/app/test_outbox.py`) and a database twin as `ct_api` (`tests/db/test_outbox_store.py`)"; this slice follows it for every trigger it enqueues.
- `services/api/cotraining/http/deps.py:81-100` (`require_member`, `require_session_member`: 404 for a non-member before the body is read, AC-X7), `http/checkin.py:70-84` (route shape), `tests/http/test_pact_membership.py:31-35` and `test_session_membership.py` (enumerate routes from the OpenAPI schema, so a new `{pact_id}` or `{session_id}` route is covered or fails).

Parallel-slice collision points (CLAUDE.md "Commands" and the task's migration note):

- Migration `0013`, `down_revision = "0010"`, reserved for this slice; siblings reserve 0011, 0012 and 0014 to 0016; the landing order re-points `down_revision`; `HEAD_REVISION` in `tests/db/support.py:41` becomes `"0013"` here.
- `services/api/cotraining/settings.py` and `services/api/tests/test_settings.py:141` (`assert len(names) == 100`) are touched by every slice that adds a key; a nested dataclass adds one key (Open Decision 3).
- `services/api/tests/fakes.py`, `composition.py`, `jobs/tick.py`, `app/ports.py` and `adapters/db/uow.py` each get a small additive edit that siblings also make.
- `PERSONAL_DATA_MAP` in `app/erasure/model.py` is a dict literal every table-adding slice appends to.

### External

- None. No SDK, API or URL is needed: no push, HTTP client or dependency (D6, D10).

### Conventions Observed

- Pure domain, injected clock and random, numbers only in `settings.py`: `tools/scan.py` enforces it (AGENTS.md "Domain purity"). The new module must not hard-code a literal that equals a settings number (30, 60, 4, 20, 12, 18, 7 appear in the schedule), which is why the schedule goes into a `NotifySchedule` settings dataclass, as `plan_lock` is (`settings.py:47-49`).
- One `run_command` and one event per state change; ids and instants in payloads, never text (`app/planning/commands.py:72-80`). A tick step lists candidates, then one command per candidate, and a machine refusal rolls back as a no-op, the idempotency guard (`checkin/tick.py:1-47`).
- A refused command answers 409 with a stable code as `detail`; a non-member gets one 404 (`http/checkin.py:44-62`, `deps.py:81-100`).
- Migrations are frozen history: role names and grants as literals, no `cotraining` import (`tests/test_alembic_revisions.py:1-60`); `adapters/db/grants.py` declares the same matrix for the head and `tests/db/test_grants.py` compares.
- A new table with user keys gets a `PERSONAL_DATA_MAP` entry in the same slice (`AGENTS.md` "Erasure, export and retention").
- A new trigger that enqueues has a fake test and a database twin (`services/api/AGENTS.md`).
- Dated decisions section per slice in `docs/DECISIONS.md` ("W5 decisions (slice wp7-outbox-pushsender, 2026-12-26)"); this slice adds "W12a decisions (slice wp7-triggers-nudges, 2026-12-30)".

## Alternatives Evaluated

### Alternative A: enqueue every future reminder at the cause (no scan)

- Summary: when a week locks, enqueue `slot_starting`, `partner_due`, `slot_overdue` and `day_ending` for each session with `send_after` set to its future time, as the existing code enqueues `plan_locked`.
- Pros: no tick step; the drain already holds a row until `send_after`.
- Cons: a reschedule (`PlanningService`, `commands.py:423-500`) or a start before the slot leaves stale rows queued with no way to cancel them (the outbox has no cancel; ct_jobs updates only five delivery columns, `grants.py:281-300`); `slot_overdue` would fire for a session already started.
- Rejected because: the conditions of these triggers (not yet started, not rescheduled) can only be judged at send time, and the outbox cannot withdraw a row.

### Alternative B: put the scan inside `CheckInTick`

- Summary: add the reminder scans as further steps of `checkin/tick.py`.
- Pros: reuses `_due_sessions`, `_attempt`; one fewer class.
- Cons: `wp5-miss-rescue-weekclose` (W12a, parallel) edits the same file and `commands.py`; the check-in tick is already five steps and 451 lines.
- Rejected because: a certain merge collision on the file the sibling owns, for no gain over a separate `NotifyTick` that reads the same `PlanningStore`.

### Alternative C: record nudges in `domain_events` or the outbox, no new table

- Summary: count `nudge` events or outbox rows per sender per day.
- Pros: no migration, no erasure entry.
- Cons: `ct_api` reads no event content (`services/api/AGENTS.md`, "`domain_events` is append-only"), the outbox has no sender column (`0004_notification_outbox.py:45-75`), and its sent or given-up rows are pruned by retention (`retention_outbox_days`, `settings.py:174`), which would silently reset the call-out "one per session" rule.
- Rejected because: the limits must be exact and server-side (AC-7.4); neither store can answer them.

### Alternative D: wait for the pair chat's `timeline_items` and store nudges there

- Summary: nudges and call-outs are `timeline_items` rows, as ARCHITECTURE 163 describes.
- Pros: the end-state shape; the chat shows nudges.
- Cons: the table does not exist on this tree and belongs to `wp4b-pair-chat-api`, which runs in the same wave with its own reserved revision; the dependency would block this slice, or invent the sibling's schema.
- Rejected because: D10 asks both slices to run now. The own table is small, and the pair chat can write a timeline row beside it later (Potential Next Research).

### Alternative E: a `silent` flag in the payload instead of a third `QuietPolicy` value

- Summary: keep `QuietPolicy` as is; `enqueue_push` takes `silent: bool`.
- Pros: no enum change.
- Cons: the policy then lives in two places; `release_at` and the drain would need the flag anyway to know "inside the window, send without sound".
- Rejected because: `silent` is a quiet-hours policy (never held, delivered without sound inside the window), so it belongs in `QuietPolicy` with one pure `in_quiet_window` the drain reuses (`outbox.py:152-163`, `:250-278`).

## Open Decisions for the User

1. **A scheduled push with no state change: one event per reminder, or an exception to AC-X2?** Options: (a) `run_command` per reminder with a small event (`reminder_queued`: trigger, entity and recipient ids, no text); AC-X2 stays absolute and the idempotency guard is the dedupe insert returning false, which raises and rolls the command back as every other tick step does; cost: more rows in the append-only log (a few per session, closed beta of 10 pairs); (b) enqueue in a bare unit, as the drain does for its bookkeeping (W5 decision 5), no event; saves rows, adds a second exception to "every state change runs through `run_command`". Recommend (a). Taken unattended on the recommendation; David may override.
2. **Does `snap_now` and `partner_live_snap` stay wired to nothing?** Options: (a) policy rows, the AC-7.6 guard and its tests only, the producers named as follow-ups for the moment and media slices; (b) a stub `enqueue_snap_now(...)` helper for the moment job to call. Recommend (a): the helper's signature would be invented before `snap_moments` exists (SPEC 6A tables, `delivery/cotraining/SPEC.md:300-306`).
3. **How are the schedule numbers held in `settings.py`?** Options: (a) one nested frozen dataclass `NotifySchedule` (plan reminders at 12:00 and 18:00, slot lead 30 min, day-ending 20:00, rescue-expiring lead 4 h, week-closed 07:00, verify reminders at 4 h and 20 h, a catch-up grace) as `PlanLock` is; adds one settings key; (b) about ten flat keys; changes the test count by ten and collides with each sibling's count. Recommend (a), and the tests flatten it as `settings_default_values` already does for `PlanLock`.
4. **Catch-up grace.** A reminder whose instant passed while the tick was down is useful for a while and silly after (a "30 minutes before your slot" push after the slot). Recommend a per-trigger `late_after` bound inside `NotifySchedule` (default: the push is skipped once the next phase of the cause has begun, e.g. `slot_starting` not after the slot start). Name the numbers as proposals in DECISIONS.
5. **Does the owner get their own `session_missed`?** BRIEF:346 says To "Both"; main sends only the partner a rescue offer (`commands.py:204-228`, `offer_recipient`) and the copy is "Rescue (partner)". Recommend leave as is and record in DECISIONS that the owner's side is in-app (the Brief row's "Rescue (partner)" action exists only for the partner), pending David's read.
6. **Manual check-in and `session_finished` / `session_started` before the gate.** W15 decision 4 and union review F-m1 left to this slice whether a manual check-in pushes at all before the gate (D8 said no push I/O; the outbox is not push I/O, and `session_finished` is already enqueued on main for the manual path). Recommend `session_started` also enqueues for the manual path (outbox only), and say so in DECISIONS; a separate no-photo wording stays a copy follow-up.
7. **Nudge text.** BRIEF:57 allows "short custom text". Recommend presets only in this slice (the push carries no body text, PATTERNS 11, so custom text could only live in the chat), so no new personal-data category or free-text column (AC-X12 is not triggered). If David wants custom text, it arrives with the pair chat.
8. **Per-category opt-outs (BRIEF:358).** No preference table exists. Recommend this slice only records `opt_out_allowed` in `POLICY` (false for `snap_now`, `verification_pending`, `session_missed`, the pact itself) and builds no preference store; the settings screen's switches are a named follow-up with a revision of their own.

## Potential Next Research

- Pair chat linkage - Reason: when `wp4b-pair-chat-api` lands, `nudge`, `call_out`, `chat_message` and `reaction` should also write a `timeline_items` row and push through `NudgeService` or a shared helper; the landing order decides which slice re-points. Reference: `delivery/cotraining/build/WAVE-PLAN.md:143`, `delivery/cotraining/design/ARCHITECTURE.md:163`.
- Moment job producers - Reason: `snap_now` and `partner_live_snap` producers belong to the moment and media jobs after the WP4 gate; AC-7.6's guard and the `silent` policy are ready for them. Reference: `delivery/cotraining/design/ARCHITECTURE.md:152`, SPEC AC-7.6.
- Per-user opt-out store - Reason: BRIEF:358; needs a table, a settings route and the screen. Reference: `delivery/cotraining/BRIEF.md:355-358`.
- Drain lock while sending - Reason: W5 decision 4 notes the send runs under the row lock; a real sender (`wp7-push-client`, HELD) must revisit it. Reference: `docs/DECISIONS.md` "W5 decisions" item 4.
- AC-7.5 device test and the 120-character cap - Reason: `wp7-device-delivery`. Reference: `docs/DECISIONS.md` "W15 early" item 6.
- Concurrent DB test runs - Reason: parallel slices share the compose Postgres; SQLSTATE XX000 on `ct_owner` or a lock error is a concurrent run, wait a minute and rerun (task note). Reference: STAGE-INPUT `task`.
