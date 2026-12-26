<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp3-planning-api | agent: research:wp3-planning-api -->
# Research: wp3-planning-api (CoTraining W6: the planning API)

**Commit:** 4f58fa1d8fae41fc7ed193d622f2bbcd90d45a3a
**Branch:** run/wp3-planning-api
**Repo:** cotraining (worktree C:/dev/af-wt/wp3-planning-api, external repository C:/dev/cotraining)
**Date:** 2026-12-26

The task is WP3's backend: handlers to plan, view and change a member's sessions for the coming week against the pact's weekly target, and two idempotent tick steps, plan-lock and auto-plan, that run on the landed pure rules (`zone_time`, `planning_rules`, `pact_week`, `planned_session`). Planning events that cause a push write to the landed outbox in the same transaction. Nothing is sent (D6). A planned session must be addressable by id for D8's later manual check-in, and no check-in route is built here. All `file:line` citations are in `services/api/` at the commit above unless a path says otherwise. The repo's rules are `CLAUDE.md`, `AGENTS.md` and `services/api/AGENTS.md`; verification is `node scripts/check.mjs --full`. Where the task says "the test_settings.py key count", that is `tests/test_settings.py:114` (80 today).

## Scope and Success Criteria

- Scope in: a new schema revision 0005 (the planning tables and the grants the tick needs); `cotraining.domain` additions as new modules; `cotraining.app.planning` (service and tick steps); `cotraining.adapters.db` planning store and its grants entry; `http/planning.py` routes; composition and tick wiring; settings keys; fakes; tests (fake level and database level); `services/api/AGENTS.md`; `docs/DECISIONS.md` "W6 decisions (slice wp3-planning-api, 2026-12-26)"; regenerated `packages/contracts`.
- Scope out: any check-in route (D8, slice `wp5-manual-checkin-api`); the `plan_not_set` reminders at Sunday 12:00 and 18:00 (W16 `wp7-triggers-nudges`, `domain/push_copy.py:8-9`); any push sender, camera, realtime, network I/O; `apps/`, `infra/`; week close, streak and rescue; slot-starting, due, missed transitions of sessions (W7).
- Assumptions (nobody can be asked; each is also under Open Decisions):
  - A1. The slice follows the BRIEF's route shapes (BRIEF.md:273-274) under `/v1`.
  - A2. Reschedule request and respond are in scope: the task title names E3-4 and AC-3.4, and `planning_rules.check_reschedule` and `resolve_reschedule` exist for them (`domain/planning_rules.py:157-192`).
  - A3. The hosted tick job gets no database login in this slice (`infra/` is not mine): the planning steps run only when `COTRAINING_DATABASE_URL` is set, and the tick stays the idle heartbeat otherwise.
  - A4. `pact_members.weekly_target` is final once the pact is active (set at signing, no route changes it: `app/pact/commands.py:302-330`).
- Success criteria for this research:
  - The planner can begin without re-investigating which tables exist (none of the planning tables does), which grants `ct_jobs` lacks, how a no-op step avoids writing an event, or where the first week comes from.
  - The selected approach is supported by cited evidence, and every choice the spec leaves open is a recorded decision with a recommendation.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp3-planning-api --term planning-api --term plan_lock --term auto_plan --repo C:/dev/af-wt/wp3-planning-api` exited 1 with 102 hits, all dispositioned: the 10 pickaxe hits are W2 `dom-time-rules` (db12f7c, 6c47a13: the pure rules, related), W4 `wp2-pact-api` (7bc22d6, 4fb8694, de18317: `plan_lock_at` used when a pact activates, related), `wp7-trigger-copy` (3c2f631, copy only, related), `wp7-outbox-pushsender` (bbbd103: mentions "no trigger enqueues yet", related) and `wp0-skeleton` (739d8fd, the settings key, unrelated); the head-file and worktree-file hits are those slices' own research, plan, change and review files in this repository and in the open worktrees `w6-union` and `wp8-pact-profile-settings-shell` (all at 4f58fa1). No branch other than this slice's own `run/wp3-planning-api` exists, and a grep of `services/` in every worktree finds no `pact_weeks`, `planned_sessions` or planning service (only `badge_pact_weeks`). No same-change hit.
- Task kind: new - STAGE-INPUT `taskKind`; nothing like a planning table, handler or tick step exists (`grep` of `cotraining/` and `alembic/` for `pact_weeks|planned_sessions` finds only `domain/badges.py:9,93` and `settings.py:111`, the `badge_pact_weeks` key).
- Premise: N/A - new work. The one claim the task makes about landed behaviour, that the domain time rules, state machines and the outbox with the push copy catalogue are landed, is confirmed in Evidence below, and the one that matters most for the schema, "a new revision only if the schema changes", is answered: the schema changes (Evidence, "Schema").

## Research Questions

1. What of WP3 already exists, and what is missing? (pure rules, state machines, tables, ports, routes, tick)
2. Which tables, columns and grants does the slice need, and does the schema change? (answers the task's "only if")
3. How is a command with a possible no-op (the tick steps) written when `run_command` demands exactly one event?
4. How do the two tick steps stay idempotent (AC-X3), and what makes "no plan" detectable the second time?
5. How is the first week of a pact found, and which weeks does a tick consider?
6. What does AC-3.1 mean when a member has no history to auto-plan from?
7. What does a planning event enqueue, to whom, and what does the push copy catalogue offer? (AC-3.3)
8. How is reschedule (E3-4, AC-3.4) shaped: request, respond, quota, effective start?
9. How are routes authorised, in particular session-scoped ones, and how is "addressable by id" met without a check-in route?
10. How does the tick get a database, given it is an idle heartbeat in production today?
11. Which existing tests move with revision 0005 and with the new settings keys and routes?

## Selected Approach

**Planning service plus two tick steps on four new tables (revision 0005), reusing the pure rules unchanged.**

**Rationale:**

- Every rule WP3 needs is already pure and tested: lock instant and decision (`domain/planning_rules.py:45-65`), auto-plan with shortfall (`:111-141`), reschedule check and resolution (`:157-192`), the week machine (`domain/pact_week.py:108-153`) and the session machine (`domain/planned_session.py`). The slice adds persistence, handlers, wiring and tests, and writes no new rule. A rule found missing is a W2-style domain addition in a new module (the task allows "domain additions as new modules").
- The schema does change: there is no `pact_weeks` or `planned_sessions` table in any revision (`alembic/versions/` holds 0001 to 0004 only; grep above), and `ct_jobs` holds no grant on `pacts`, `pact_members` or `users`, nor `INSERT` on the outbox (`adapters/db/grants.py`: `notification_outbox` entry; `devices` is the only identity table `JOBS` touches). Revision 0005 is therefore required.
- The pact command pattern is the template: one `run_command` per command, rows through a store on `uow`, the domain `decide` called for every transition it models, a refusal raised inside the handler so nothing is written (`app/pact/commands.py:140-170`, `:433-449`). A tick step is a loop over due entities with one `run_command` each, catching the conflict of a stale candidate and counting it as a no-op, exactly as `PactService._due` does (`app/pact/commands.py:433-449`).

**Design, in the order a planner can lift it:**

1. **Tables (0005), expand only, owned by `ct_owner`, the non-superuser admin pattern of 0001 to 0004** (guarded `GRANT CREATE ON SCHEMA public TO ct_owner` around the ownership change, revoked after: `alembic/versions/0004_notification_outbox.py:81-100`):
   - `pact_weeks` (`id`, `pact_id` FK, `week_start` date, `status` CHECK over `WeekStatus`, `locks_at` timestamptz, `locked_at` null, `closed_at` null, `created_at`; UNIQUE `(pact_id, week_start)`). BRIEF:240 lists `status, locked_at, closed_at, rescue_used`; `rescue_used` and `closed_at` belong to W7 and later and are left out (expand-contract: they are a nullable column each, cheap to add then).
   - `week_plans` (`pact_week_id`, `user_id`, `source` CHECK `member|auto`, `target` int, `placed` int, `planned_at`; PK `(pact_week_id, user_id)`). This row is the idempotency marker (question 4) and records the shortfall (question 6). It is not in the BRIEF's table list; it is the smallest thing that makes "this member was handled" a stored fact rather than an inference from a possibly empty session set.
   - `planned_sessions` (`id` UUIDv7, `pact_week_id` FK, `user_id`, `scheduled_day` date, `slot_start_at` timestamptz, `type_text`, `tags` text[] or jsonb, `status` CHECK over `SessionStatus`, `rescheduled_from` timestamptz null, `created_at`; indexes on `(pact_week_id, user_id)`). Columns from BRIEF:241 only. SPEC 6A and ARCHITECTURE:210-221 add `started_at`, `ended_at`, `planned_minutes`, `is_rescue`, `reproof_count`; those are the check-in slice's own revision (nullable adds), so 0005 does not guess them. The session machine's `due_at` is `slot_start_at` and `day_ends_at` is `day_close_at(scheduled_day, tz)` (`domain/planning_rules.py:203-205`), derived, not stored.
   - `reschedule_requests` (`id`, `planned_session_id` FK, `requested_by`, `new_start_at`, `status` CHECK `pending|approved|declined`, `requested_at`, `responded_by` null, `responded_at` null).
   - Grants (literals in the revision; declared in `adapters/db/grants.py`; `tests/db/test_grants.py` compares the two): `ct_api` SELECT, INSERT and column-limited UPDATE (`pact_weeks.status/locked_at`, `planned_sessions.slot_start_at/scheduled_day/rescheduled_from/type_text/tags`, `reschedule_requests.status/responded_*`), no DELETE (a plan replace is a status or a keyed rewrite, see decision D-3); `ct_jobs` the same on the same tables as it writes the same rows, plus `SELECT` on the pact and member columns the steps read (`pacts.id,status,timezone,starts_on,ends_at`; `pact_members.pact_id,user_id,weekly_target,left_at`; `users.id,display_name,timezone,locale`), plus `INSERT` on `notification_outbox` and `SELECT (dedupe_key)` there, because `ON CONFLICT (dedupe_key)` reads the conflict column (`adapters/db/outbox.py:33-36`) and 0004 withheld it (`alembic/versions/0004_notification_outbox.py:66-68`). That amends W5 decision 6 ("`ct_jobs` gets no INSERT yet": `0004` docstring lines 21-24 and `docs/DECISIONS.md` W5 decision 6); the W6 decisions record it. `ct_readonly` reads every new column except `planned_sessions.type_text` and `tags` (free text, a partner may not be the only reader; the same reasoning as `payload`, `0004:66-68`) and `reschedule_requests`'s nothing sensitive.
   - Head moves to `0005`: `tests/db/test_migration_admin.py:112,131` (the pin and `TABLES`: add `PLANNING_TABLES` next to `OUTBOX_TABLES` at `:46`, used at `:116,135`) and its `0004-without-schema-create` case at `:173-176` which needs a 0005 twin, and the same pin in `tests/db/test_migration.py:116`, `tests/db/test_identity_migration.py:203`, `tests/db/test_outbox_migration.py:90,131` and `tests/db/test_pact_migration.py:126` (`grep '"0004"' tests`). The task names only `test_migration_admin.py`; five more files hold the pin and fail otherwise.

2. **Domain additions (new modules, pure).**
   - `cotraining.domain.planning`: `validate_plan(slots, now, week_start_day, target, tz, settings) -> Plan | PlanRefusal` (count equals `target`; every start in the future (AC-3.4's "future start" reading applied to a plan: `now < start`), inside `[week_start, week_end)`, one per local day (see D-4), type text length cap from a new key), and `week_window(pact, now, tz)` helpers: which week a PUT may target. Uses `zone_time` and `planning_rules` only.
   - Candidate-week selection for the tick lives here too, as a pure function from `(now, starts_on, ends_at, tz, settings)` to the week starts whose `plan_lock_at <= now` and which are not past the pact's last week (question 5).

3. **App layer.** `cotraining.app.planning` with `PlanningService` (member commands) and `PlanningTick` (the two steps):
   - Member commands, each one `run_command`, each locking the pact row first (`store.lock_pact`, as `_member_pact` does: `app/pact/commands.py:152-163`) so a plan and a lock never interleave: `put_plan(user, pact, week_start, slots)` (event `week_planned`, payload ids and counts, never `type_text`), `request_reschedule(user, session, new_start)` (event `reschedule_requested`), `respond_reschedule(user, request, approve)` (event `reschedule_approved` or `reschedule_declined`), and reads `current_week`, `week(week_start)` (own sessions always; the partner's only once the week is `locked`, AC-3.1 "both plans are visible to both after lock") and `session(id)` (the addressability the task asks for: a read by id that returns the session to its two pact members and 404 to anyone else).
   - `PlanningTick.auto_plan_due()` and `PlanningTick.lock_due()`: select candidates (below), one `run_command` per member (auto-plan, event `plan_auto_set`) or per week (lock, event `week_locked`), return the number acted on. The tick calls auto-plan, then lock, each beat.
   - Both steps' handlers re-read under the pact row lock and raise a conflict when there is nothing left to do, so `run_command` rolls back with no event and the caller counts a no-op (`app/pact/commands.py:433-449` is the precedent; `run_command` refuses a handler that returns no event: `app/events.py:88-112`).

4. **Idempotency (AC-X3) mechanics.**
   - Lock: the candidate query selects `status = 'planning'` weeks; the handler decides with `planning_rules.decide_lock(now, locks_at, already_locked)` (`domain/planning_rules.py:59-65`) and then `pact_week.decide(Lock)`; `ALREADY_LOCKED`, `NOT_YET`, and the machine's `Refused` (`domain/pact_week.py:141-153`: `LOCKED+LOCK` is `illegal_transition`) all raise. A second run therefore writes no row and no event, and the week's `status` and event count are unchanged: the AC-X3 test asserts both after two runs.
   - Auto-plan: the marker is the `week_plans` row. The step selects members with no `week_plans` row for a due week; the handler inserts the row (PK `(pact_week_id, user_id)`) and the sessions together, so a concurrent or repeated run finds the row and raises. A member whose auto-plan placed 0 sessions (shortfall equal to the target) still has the row, so the second run does not repeat the event. Without the marker an empty auto-plan would be indistinguishable from "not yet handled" and would write a new event every beat; that is the reason `week_plans` exists.
   - Negative controls (the task's verification): remove the `status = 'planning'` selection and the in-handler `decide_lock` check and run the step twice, and the AC-X3 test must fail; remove the step that makes each member's count equal their target (or the check that refuses a lock when one differs, see D-5) and lock a week whose member has fewer sessions than the target, and the AC-3.1 test must fail. Restore with `git checkout --`. Each control is run and its red output recorded in the changes log (the repo's test-first convention, `AGENTS.md` "Conventions").

5. **Which weeks a tick considers, and the first week.**
   - `pacts.starts_on` and `ends_at` are set at activation (`app/pact/commands.py:322-329`): the first local Monday whose plan lock is still ahead, `length_weeks` later at local midnight. Pact weeks are `starts_on + k weeks`, `k = 0 .. length_weeks-1`.
   - Rows for a week are created idempotently (INSERT ... ON CONFLICT `(pact_id, week_start)` DO NOTHING) by whichever first needs them: a member's PUT or GET for a week in the pact, or the tick. `locks_at` is stored at creation from `plan_lock_at(week_start, tz, settings)` (`domain/planning_rules.py:45-56`), so the week machine's `PactWeekState.locks_at` (`domain/pact_week.py:108-113`) reads a column, and a later change of the pact's zone cannot move it.
   - The tick considers, for each `active` pact (not `pending`, `paused`, `completed`, `ended`; see D-6), the week starts `{local Monday of now, that + 1 week}` that lie in `[starts_on, last week]` and whose `plan_lock_at <= now`. The current week is included so a tick that was down across Sunday 20:00 still locks it late (`decide_lock` locks "at or after" the instant: `domain/planning_rules.py:59-65`) instead of skipping the week for good.
   - A week with `PUT` before it is created is allowed only for a week whose lock is still ahead and which is in the pact's range; a PUT after lock is refused 409 (`too_late`).

6. **Notifications (AC-3.3, E7).**
   - At lock the step enqueues `Trigger.plan_locked` ("Both": `domain/push_copy.py:43`; the catalogue's copy is "the week is locked for you and {partner}. View week.", action `view_week`) for each of the two members, inside the lock command's transaction, through `cotraining.app.outbox.enqueue_push` (`app/outbox.py:93-129`): `entity_id` = the week id, so the dedupe key is `plan_locked:<week_id>:<recipient>` (`app/outbox.py:77-79`), `policy` `QuietPolicy.hold`, `due_at` = `locks_at`, `lang` from `users.locale`, `partner_first_name` from the partner's `display_name`, `variant_index` 0 (the rotation counter is W16's: `domain/push_copy.py:429-431`). Quiet hours then move the push in the recipient's own zone (`app/outbox.py:112-118`), and the lock instant Sunday 20:00 is outside 22:00 to 07:00 for a Copenhagen pair, so it goes at once.
   - The auto-plan step enqueues nothing of its own: the catalogue has no "auto-planned" trigger (`domain/push_copy.py:42-61` lists 20 triggers; none fits) and D8's note says new triggers are not invented here. AC-3.3's "both partners are notified" is met by `plan_locked` going to both at the lock that follows the auto-plan, in the same beat. This is D-2, a decision for David because it reads AC-3.3 narrowly; the alternative, `plan_not_set` to the member who did not plan, is a reminder with a Sunday 12:00 and 18:00 timing (BRIEF.md:339) and belongs to W16.
   - Reschedule request and respond: the catalogue has no reschedule trigger either, so none is enqueued (recorded in D-2).
   - `partner_first_name` must be non-empty or `render` raises (`domain/push_copy.py:442-444`), and `display_name` may be `None` (`app/ports.py` `UserRecord`; `app/pact/model.py` `MemberView.display_name: str | None`). The planner needs a fallback rule (D-7).

7. **Reschedule (AC-3.4).**
   - Request: loads the session, derives the user's used count for the pact week from `reschedule_requests` with status `pending` or `approved` (`check_reschedule`'s own docstring: "counts the user's approved and pending requests in that week", `domain/planning_rules.py:157-167`), calls `check_reschedule(now, slot_start, new_start, used, tz, settings)` and maps each non-`ALLOWED` result to a stable 409 code (`slot_started`, `quota_exhausted`, `new_in_past`, `new_outside_week`), the same pattern as `PactConflict(code)` (`app/pact/model.py` `PactConflict`). A session not in `planned` status is refused too (the machine has no reschedule transition, so the handler checks status itself).
   - Respond: only the partner (not the requester) and only while `now < min(slot_start, new_start)`, which is the same instant `resolve_reschedule` uses for "approved strictly before both" (`domain/planning_rules.py:182-192`). On approval the row's `slot_start_at` becomes the new start and `rescheduled_from` keeps the original, with `scheduled_day` recomputed in the pact zone. A late approval is refused `window_closed`, so the stored start always equals `resolve_reschedule(...)`: the original stands without approval. A decline frees the quota (status `declined` is not counted).
   - No tick step is needed: "without partner approval the original stands" needs no state change, only that a pending request never moves the start. A pending request left open is harmless and still counts toward the quota; whether to expire it is D-8.

8. **Routes (under `/v1`, every one with `current_user`, AC-X8).**
   - `GET /v1/pacts/{pact_id}/weeks/current`, `GET /v1/pacts/{pact_id}/weeks/{week_start}`, `PUT /v1/pacts/{pact_id}/weeks/{week_start}/plan`: pact-scoped, so `Depends(require_member)` (`http/deps.py:65-69`) and the existing enumeration `tests/http/test_pact_membership.py` (`MEMBER_ROUTES` at `:36-45`) gains the three rows.
   - `GET /v1/sessions/{session_id}`, `POST /v1/sessions/{session_id}/reschedule`, `POST /v1/sessions/{session_id}/reschedule/respond`: session-scoped, so a new dependency `require_session_member` resolves session to pact and answers the same single 404 body for a missing session and a non-member (AC-X7's no-existence-leak). `tests/http/test_pact_membership.py` enumerates `{pact_id}` paths only (`PACT_PARAM` at `:34`, `pact_scoped` at `:49-51`), so the slice adds a parallel enumeration for `{session_id}`. `GET /v1/sessions/{session_id}` is the "addressable by id" read; SPEC 6A already names `GET /sessions/{id}` for WP4/5 (SPEC.md:322), so W7 extends this route's response rather than adding one (the check-in slice adds `start` and `end`, not here). The name `SessionView` must leave its status, `slot_start_at` and `scheduled_day` as the fields W7 reads.
   - Every request string has a `max_length` from `cotraining.http.fields` (`services/api/AGENTS.md`, "Request caps"); a new `type_text` cap is a settings key (below). `tests/test_openapi_auth.py` enumerates operations and needs no change (it reads the schema), but `unguarded()` posts `json={}` to every secured route with a garbage token and expects 401 (`tests/test_openapi_auth.py:76-92`): the new routes must answer 401 before touching the body, which `current_user` as a router dependency does.
   - After the route change, `npm run generate -w @cotraining/contracts` and commit the regenerated `openapi.json` and `schema.d.ts` (`services/api/AGENTS.md` "Conventions"; `CLAUDE.md` Commands).

9. **Composition and tick wiring.**
   - `Container` (`composition.py:48-54`) gains `planning: PlanningService`, built next to `pacts` (`composition.py:88-96`) on the same `SqlUnitOfWork`, clock and ids.
   - The tick's planner is built by a new `build_planning_tick(settings)` beside `build_outbox_drainer` (`composition.py:101-122`): it returns `None` when `COTRAINING_DATABASE_URL` is unset, creating no engine (the existing pattern, and `tests/test_tick.py::test_no_sender_builds_no_drainer_and_reads_no_environment` is the template for its test), else a `PlanningTick` on `SqlUnitOfWork` over the `ct_jobs` login. `run_tick` (`jobs/tick.py:63-76`) gains a `planner` argument; with neither a drainer nor a planner it is the W0 idle heartbeat exactly as now (`jobs/tick.py:68-70`). `drain_loop` (`jobs/tick.py:31-60`) is generalised (or a sibling loop added) so each beat runs auto-plan, lock, then drain when present, logging counts only, never names, bodies or exception text (`jobs/tick.py:12-13`). `tests/test_tick.py` and `tests/test_entrypoints.py` pin the current signatures (`run_tick(DEFAULTS, None, ...)` at `test_tick.py:62`, `fake_run_tick(settings, drainer)` at `:73`) and move with it. No production random source (T7, `tests/test_composition.py`); the clock is `SystemClock` (`composition.py:39-43`).
   - Hosted consequence, not this slice's to fix and recorded for David: the hosted tick job has no database credentials today, so the planning steps stay off there until `infra/` gives it a `ct_jobs` login and `COTRAINING_DATABASE_URL` (an `infra/` slice, David's). A hosted lock that never runs would be a silent failure of AC-3.2 in the beta, so the changes log and `docs/DECISIONS.md` say so in words.

10. **Settings (AC-X1: numbers only in `cotraining.settings`; `tools/scan.py` fails on a literal equal to a default elsewhere).** Candidates, each a "proposal" in the file's own idiom: `plan_type_text_max_chars` (cap on a session's free text; follows `forfeit_text_max_chars = 200` at `settings.py` Pact block), `plan_tags_max` and `plan_tag_max_chars` (preset tags), and, if D-4 says several sessions a day are allowed, none. `tests/test_settings.py` lists `EXPECTED` and pins `len(names) == 80` at `:114` with the sum in the comment at `:112-113`; each added key adds a row to `EXPECTED` and moves the count and its comment. The number of keys is for the plan; the research cannot fix it before D-4 and D-7 are decided.

11. **Fakes and tests.** `tests/fakes.py` gains `InMemoryPlanningStore` (with `snapshot`/`restore`, as `InMemoryPactStore` at `:201-295` and `InMemoryOutboxStore` at `:301-365`) and `FakeUnitOfWork` a `planning` property and its snapshot in `__aenter__/commit/rollback` (`tests/fakes.py:484-566`); `app/events.py` `_HandlerView` and `app/ports.py` `UnitOfWork` gain `planning` (`app/events.py:41-62`, `app/ports.py:38-80`); `adapters/db/uow.py` gains `SqlPlanningStore` on the connection (`adapters/db/uow.py:46-63`). Tests per the repo convention ("one event per command is proven twice", `services/api/AGENTS.md`): fake level in `tests/app/test_planning_commands.py` and `tests/app/test_planning_tick.py`, database twin as `ct_api` and `ct_jobs` in `tests/db/test_planning_*.py` (store, events, migration, grants; templates `tests/db/test_outbox_store.py`, `test_pact_events.py`, `test_pact_migration.py`). The two named AC-X3 tests (one per step) and the AC-3.1 and AC-3.2 tests (non-UTC zone, across a DST change: `tests/domain/zones.py` and `test_zone_time.py` hold the zones and dates the W2 rules use) are written red first.

**Pattern reference:** `app/pact/commands.py:433-449` (due step: one command per entity, conflict means no-op), `app/pact/commands.py:322-329` (pact start and end columns the planning reads), `app/outbox.py:93-129` (enqueue in the command's transaction), `alembic/versions/0004_notification_outbox.py:77-107` (non-superuser admin pattern for a new revision), `tests/http/test_pact_membership.py` (route enumeration).

**Implementation impact (preview, not a plan):**

- `services/api/alembic/versions/0005_planning.py` (new), `adapters/db/grants.py`, `adapters/db/planning.py` (new), `adapters/db/uow.py`.
- `app/ports.py`, `app/events.py`, `app/planning/` (new: `commands.py`, `model.py`, `tick.py`), `domain/planning.py` (new).
- `http/planning.py` (new), `http/deps.py`, `http/__init__.py`, `composition.py`, `jobs/tick.py`, `settings.py`.
- Tests: `tests/fakes.py`, `tests/app/`, `tests/db/` (new files plus the six head pins), `tests/http/`, `tests/jobs`-level changes in `tests/test_tick.py`, `tests/test_settings.py`, `tests/test_composition.py`.
- `services/api/AGENTS.md`, `docs/DECISIONS.md` (W6 decisions), `packages/contracts` (generated).

## Evidence

### Codebase

- `domain/planning_rules.py:45-56` - `plan_lock_at(week_start_day, tz, settings)`: last `plan_lock` weekday and time before that Monday in `tz`; `:59-65` `decide_lock` returns `NOT_YET`, `LOCK` or `ALREADY_LOCKED`, locking at or after the instant.
- `domain/planning_rules.py:98-141` - `slot_template` and `auto_plan(last_week, week_start_day, target, tz, settings)`: last week's weekdays and local times, chronological, truncated to the target by dropping the latest, no day invented, a `shortfall` when short; raises on a target outside `weekly_target_range`.
- `domain/planning_rules.py:157-192` - `check_reschedule` (reasons in order: started, quota, new in past, outside week) and `resolve_reschedule` (the new start only when approved strictly before both starts).
- `domain/planning_rules.py:198-205` - `slot_overdue_at`, `day_close_at(day, tz)`; used for a session's `day_ends_at`.
- `domain/zone_time.py:40-47` (`local_to_utc`: fold 0), `:61-64` (`week_start_date`), `:67-69` (`week_start`), `:72-74` (`week_end`): add to the date, never to a local aware datetime; a pact week is half-open, 167 or 169 hours across DST.
- `domain/pact_week.py:108-153` - `_lock` refuses `too_early` before `locks_at`; `RULES`: `PLANNING+LOCK` allowed, `LOCKED+LOCK` `illegal_transition`, terminal states `terminal_state`; `decide` takes no setting.
- `domain/planned_session.py` - states `planned, due, live, submitted, disputed, verified, missed, rescued`; `PlannedSessionState` needs `due_at` and `day_ends_at` "computed in the pact's timezone by dom-time-rules"; the machine has no creation or reschedule transition.
- `app/ports.py:38-80` (`UnitOfWork` exposes `identity`, `pacts`, `outbox`), `:365-370` (`OutboxStore.insert` returns false on a duplicate key), `:448-452` (`LiveSessionProbe`, "Sessions arrive in W6 and W8").
- `app/events.py:41-62` (`_HandlerView` forwards the projection ports only), `:88-112` (`run_command`: exactly one event, any exception rolls back).
- `app/pact/commands.py:152-163` (`_member_pact` row-locks the pact then re-checks membership), `:322-329` (activation sets `starts_on` and `ends_at`), `:433-449` (`_due`: catches `PactConflict`/`PactNotFound` and returns false), `:451-455` (`_due_pacts` reads `due_pacts`), `:68-72` (`NoLiveSession`). `PactService.expire_pauses` and `complete_due` exist and "the tick job does not call them yet" (module docstring, W4 decision 9); the planning step is the first tick step to call a command.
- `app/outbox.py:77-79` (`dedupe_key`), `:93-129` (`enqueue_push` renders the copy, applies quiet hours in the recipient's zone, writes through `uow.outbox`); module docstring `:1-30` ("No trigger enqueues yet").
- `domain/push_copy.py:39-61` (the `Trigger` set: `plan_not_set` Self, `plan_locked` Both, no reschedule trigger), `:113-143` (catalogue entries), `:425-445` (`variant`, `render`; `render` raises on an empty partner name), docstring `:8-9` (recipients and timing "belong to W16").
- `adapters/db/grants.py:160-190` - `notification_outbox`: `API` SELECT and INSERT; `JOBS` column SELECT without `dedupe_key`, UPDATE on delivery columns only; `READONLY` without `payload`. `JOBS` appears under `devices` and `domain_events` only otherwise.
- `adapters/db/outbox.py:33-36` - the insert is `ON CONFLICT (dedupe_key) DO NOTHING RETURNING id`; PostgreSQL requires `SELECT` on a conflict-target column, so a `ct_jobs` insert needs `SELECT (dedupe_key)`; to be proven on the database in the slice (see Open Decisions D-9).
- `alembic/versions/0004_notification_outbox.py:21-31` (docstring: ownership change under the schema grant, relies on 0001's SET and INHERIT), `:66-68` (`ct_jobs` and `ct_readonly` grants), `:77-107` (`upgrade`/`downgrade` shape: create, schema grant, owner and revoke, grants).
- `jobs/tick.py:63-76` - `run_tick(settings, drainer)`: no drainer means the idle heartbeat via `run_job`; `:79-80` `main` passes `build_outbox_drainer(None)`.
- `composition.py:101-122` - `build_outbox_drainer(None)` returns `None` and reads no environment; with a sender it uses `COTRAINING_DATABASE_URL` as `ct_jobs`.
- `http/deps.py:65-69` - `require_member`: 404 with one body, before the body is read; `tests/http/test_pact_membership.py:34-45,49-51` the `{pact_id}` enumeration.
- `tests/db/test_migration_admin.py:46,112,116,131,135,173-176,212` - the head pin `"0004"`, `OUTBOX_TABLES`, the without-schema-create negative control, and the "nothing of 0001 to 0004 left behind" comment, all moving to 0005; the same pin in `tests/db/test_migration.py:116`, `test_identity_migration.py:203`, `test_outbox_migration.py:90,131`, `test_pact_migration.py:126`.
- `tests/test_settings.py:112-114` - `len(names) == 80` with the key-sum comment.
- `tests/test_tick.py:62,73` - the `run_tick(settings, drainer)` signature is pinned.
- Platform (read-only): `delivery/cotraining/SPEC.md:142-147` (AC-3.1 to AC-3.4), `:106` (AC-X3), `:322` (`GET /sessions/{id}`); `BRIEF.md:41` (plan flow), `:240-241,273-274` (tables, routes), `:339-340` (plan notifications); `build/WAVE-PLAN.md:27` (change 8: the manual check-in slice follows this one) and `:87-91` (W6 slice row); `decisions/2026-12-21-1.md` (cotraining-D8: no camera, media, push or realtime I/O; testers are David and synthetic accounts); `design/ARCHITECTURE.md:193-221` (`pact_weeks ||--o{ planned_sessions`, session columns).

### External

- None. The one PostgreSQL behaviour the design leans on (`INSERT ... ON CONFLICT (col) DO NOTHING` needs `SELECT` on the conflict column) is stated from memory of the PostgreSQL documentation and is not cited; the planner treats it as unverified and the slice proves it with a database test as `ct_jobs` (D-9) rather than relying on it.

### Conventions Observed

- One command, one event, in the command's transaction; a refusal raises inside the handler (`app/pact/commands.py:1-10`, `app/events.py:88-112`).
- Event payloads carry ids, field names and numbers, never free text or names (`app/pact/commands.py:1-10`; `docs/DECISIONS.md` W3 decision 6): a plan's `type_text` stays out of its event.
- Stable refusal codes as 409 `detail` (`PactConflict(code)`, `app/pact/model.py`).
- A new table or grant change declares its grants in `adapters/db/grants.py` and in a literal-only revision in the same slice (`services/api/AGENTS.md`; `tests/db/test_grants.py`).
- A revision imports nothing from `cotraining` (`tests/test_alembic_revisions.py`) and carries the guarded schema-CREATE grant (0001 to 0004).
- Every secured route depends on `current_user`; pact routes also on `require_member`; request strings carry `max_length` from `cotraining.http.fields`.
- Number literals only in `cotraining.settings`; `tools/scan.py` enforces it, with a no-inline-waiver allowlist.
- Fakes carry `snapshot`/`restore` so a rolled-back command leaves nothing (`tests/fakes.py:201-295,301-365,484-566`); synthetic names only (`user-synthetic-a`, `example.test`).
- Generated contract regenerated and committed after a route change; docs ship with the code; LF endings.

## Alternatives Evaluated

### Alternative A: Derive "planned" state from sessions only, no `week_plans` table

- Summary: three tables (`pact_weeks`, `planned_sessions`, `reschedule_requests`); "member planned" means the member has at least one session in the week.
- Pros: one fewer table; matches the BRIEF's table list (BRIEF.md:240-241).
- Cons: an auto-plan that places nothing (week 1, no history, shortfall equals target) leaves no trace, so the step's second run repeats the event; no place to store the shortfall; "no plan" and "plan with zero sessions" collide.
- Rejected because: AC-X3 requires the same state and the same event count after a second run, and `auto_plan` is documented to return an empty plan with a shortfall (`domain/planning_rules.py:111-141`, "no day is invented, so a shorter week reports a `shortfall`").

### Alternative B: Auto-plan inside the lock step (one step, not two)

- Summary: the lock handler fills each member's plan, then locks, as one command and one event.
- Pros: one command; the week can never lock without a plan.
- Cons: one event cannot describe two members' auto-plans; the task and AC-X3 name two steps with one test each; one failing member would block the week's lock.
- Rejected because: the task text lists "the tick job's plan-lock step ... and auto-plan step ... both idempotent per AC-X3 ... one test per step", and the one-event-per-command rule (`app/events.py:88-112`) makes a per-member auto-plan its own command.

### Alternative C: Run the tick's planning steps as `ct_api`

- Summary: the tick logs in as `ct_api`, which already can insert events, write the pact projection, and insert into the outbox, so 0005 needs no `ct_jobs` grants.
- Pros: smaller grants diff; no amendment of W5 decision 6.
- Cons: breaks the role design (`adapters/db/roles.py:21-22`: `ct_jobs` is "the tick, moment and media jobs: inserts events, writes projections"); gives the job the API's identity-table reach (`refresh_tokens`, `magic_links`) it does not need.
- Rejected because: least privilege is a stated architecture property (`tests/db/test_grants.py` header, ARCHITECTURE 5), and the drain already runs as `ct_jobs` (`adapters/db/outbox.py`, `composition.py:101-122`).

### Alternative D: Pact-scoped routes only (`/v1/pacts/{pact_id}/sessions/{session_id}/...`)

- Summary: reuse `require_member` and the existing enumeration for the reschedule routes.
- Pros: no new dependency or enumeration test.
- Cons: departs from BRIEF.md:274 and SPEC.md:322 (`/sessions/{id}`), which W7 and the mobile app target; a session's id alone then needs its pact id in the client.
- Rejected because: "addressable by id" is the task's own requirement and the spec's route shape is session-scoped; the cost is one dependency and one enumeration test.

### Alternative E: Create all week rows ahead (a "plan weeks" step at activation)

- Summary: when the pact activates, insert `length_weeks` week rows.
- Pros: the tick never creates a row; every week's `locks_at` is fixed at activation.
- Cons: a pact activation then writes N rows under the pact command (its one event must still describe them); a renew or a length change has no home; it touches `PactService.sign`, a file this slice does not own.
- Rejected because: lazy, idempotent creation (a keyed insert) needs no change to the pact commands and stores the same `locks_at`.

## Open Decisions for the User

Taken unattended on the recommendation shown; the plan carries each as a stated assumption, and David may override.

- **D-1. Reschedule in or out of this slice.** The task text names plan, view and change, E3-4 and AC-3.4, so it is in. Recommendation: in, as designed (request and respond, no tick step). Alternative: plan, view, lock and auto-plan only, and a later slice for E3-4 with a fifth table. Adds one table and four routes to the slice.
- **D-2. Which pushes this slice enqueues.** Recommendation: `plan_locked` to both members at lock, nothing for auto-plan itself (no catalogue trigger), nothing for reschedule (none in the catalogue), and no `plan_not_set` (W16, timed Sunday 12:00 and 18:00). This reads AC-3.3's "both partners are notified" as satisfied by `plan_locked`. A stricter reading wants a distinct message to the member who did not plan; that needs a new `Trigger` and copy in `domain/push_copy.py`, and the catalogue's own tests, which are outside this slice's file ownership.
- **D-3. How a plan is replaced.** A `PUT` replaces the member's whole week before lock. Recommendation: replace by deleting nothing: rewrite is `UPDATE` of the member's rows where counts match and `INSERT` of new ones, with surplus rows moved to a terminal `withdrawn` status that is not one of the session machine's states; or, simpler, allow `DELETE` on `planned_sessions` to `ct_api` only, with the CHECK that a deleted row has `status = 'planned'` (nothing downstream references a `planned` session before lock, and a locked week refuses a PUT). Recommendation: grant `DELETE` on `planned_sessions` to `ct_api` (a deliberate departure from "no DELETE" of the pact tables, justified because nothing references an unlocked planned row and `domain_events` keeps the history), and record it in the W6 decisions. The plan phase decides the mechanics; the invariant is that a locked week is never rewritten.
- **D-4. Sessions per day.** The spec does not say. Recommendation: at most one planned session per local day (it matches the single `scheduled_day` column, `auto_plan`'s per-weekday template, and a day-end deadline per session). A target of 6 fits (7 days). If David wants two a day, the rule and one test change; no setting.
- **D-5. What the lock does when a member's count differs from their target.** `PUT` enforces `count == target`, so the only way to differ is no plan at all or a shorter auto-plan. Recommendation: lock never creates sessions; auto-plan (a separate step, run first) is the only way a member with no plan gets sessions; at lock the step checks every current member has a `week_plans` row and, when one does not, runs that member's auto-plan inside the same beat before locking (the lock handler refuses `plan_incomplete` if it finds a member without a row, so a code path that skips auto-plan cannot lock a week). A recorded `shortfall` (see D-10) does not block the lock.
- **D-6. Paused and ended pacts.** Recommendation: the tick plans and locks only `active` pacts; a `paused` pact's weeks are not created and its PUT is refused `pact_not_active` (409); a week that was `planning` when a pause began stays `planning` and locks late if the pact resumes before its week ends. What a pause does to a week's target is a WP5 week-close rule, outside this slice (Potential Next Research).
- **D-7. A partner without a display name.** `render` raises on an empty name (`domain/push_copy.py:442-444`) and `display_name` is optional. Recommendation: a fixed neutral fallback word per language held with the copy's own constants, never an e-mail local part (personal data in a push body) and never a raw id. The word is a copy decision, so the plan flags it for David when the catalogue owner next reviews copy; until then the lock step uses the fallback and does not fail.
- **D-8. Pending reschedule requests that are never answered.** Recommendation: they never expire and keep counting toward the requester's quota for that week (as `check_reschedule`'s docstring defines), because no rule says otherwise; a partner who never answers limits the requester to one request, which is also the spec's limit. An expiry step would be new rule surface and a second tick step with its own AC-X3 test.
- **D-9. The conflict-column privilege.** Whether `ct_jobs` needs `SELECT (dedupe_key)` for `ON CONFLICT (dedupe_key)` is to be proven on the database; if it is not needed the grant is dropped. The slice amends W5 decision 6 either way (`ct_jobs` gains `INSERT`), recorded in the W6 decisions.
- **D-10. Week 1 with no history.** `auto_plan` invents no day, so a member who never plans in a pact's first week locks with zero sessions and a shortfall equal to their target; AC-3.1's "equal to their weekly target" cannot hold for that member. Recommendation: keep the domain rule, lock anyway, record `shortfall` in the `week_plans` row and the `plan_auto_set` event payload, and make the AC-3.1 test cover the case where a plan exists and the shortfall case separately, naming the gap. Alternative: auto-place on a default set of weekdays, a new rule David has not stated and the W2 decision deliberately left out. This is the one place where spec and rules disagree, so it is David's.
- **D-11. Whether an unplanned member's partner may see the week.** AC-3.1 says both plans are visible to both after lock. Recommendation: before lock a member sees only their own sessions and whether the partner has planned (a boolean), never the partner's slots; at lock both are visible. This keeps the "declared in advance" mechanic and costs no rule.

## Potential Next Research

- Week close and `pact_week` `locked -> succeeded | failed` (WP5, `domain/week_close.py`): the step that reads planned sessions and verified counts. Reference: `domain/week_close.py:1-60`. Reason: the planning tables 0005 creates are its input, and a pause's effect on a week's target is undecided.
- The `plan_not_set` reminders at Sunday 12:00 and 18:00 and the per-trigger quiet policy table (W16). Reference: BRIEF.md:339, `domain/quiet_hours.py:20-21`. Reason: the lock step's `plan_locked` is the only plan push here.
- The hosted tick job's database login and the `ct_jobs` password secret (an `infra/` and `scripts/` slice, David's). Reference: `infra/`, `docs/DEPLOY.md`. Reason: until then the planning steps do not run hosted, so no week locks there.
- The check-in slice's columns on `planned_sessions` (`started_at`, `ended_at`, `planned_minutes`, `is_rescue`, `reproof_count`) and a `LiveSessionProbe` implementation to replace `NoLiveSession` (`app/pact/commands.py:68-72`). Reference: SPEC.md:299, `design/ARCHITECTURE.md:210-221`. Reason: W7 owns them; this slice only leaves the table and the id read for them.
- Whether the tick job should run on a cron cadence rather than a 5-second loop once it does real work (`ARCHITECTURE 2.3`: "cron, every 5 min"; `jobs/tick.py` loops at `job_heartbeat_seconds`). Reason: a planning query every beat per pact is cheap now and may not be at scale; not a beta concern.
