<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp3-planning-api | agent: plan:wp3-planning-api -->
# Implementation Plan: wp3-planning-api (CoTraining W6: the planning API)

**Research:** `.rpi-tracking/research/2026-12-26/wp3-planning-api-research.md`
**Date:** 2026-12-26
**Task kind:** new - no planning table, handler or tick step exists (research §Start Gates)
Recurrence verdict: DOWN - the class "a time-based tick step that repeats its effect on a second run" goes down because each step stores a per-entity marker row (`pact_weeks.status`, `week_plans` primary key), re-checks it under the pact row lock, and two named AC-X3 tests with recorded negative controls fail when the guard is removed

Repository: the external repository `C:/dev/cotraining`, worked in the worktree `C:/dev/af-wt/wp3-planning-api` on `run/wp3-planning-api`, cut from `main` 4f58fa1. Its rules are `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` and `docs/DECISIONS.md`; every command below runs from the worktree root, and every `file:line` is in `services/api/` unless a path says otherwise. The worktree is fresh: run `uv sync --project services/api` and `npm ci` before any check (CLAUDE.md "Commands"). Nothing in the platform repository is edited.

Unattended run (rpi-conventions "Running unattended"): nobody could be asked, so each open decision below was taken on its recommendation and is listed under Open Decisions for David at the plan gate. The `Agent` tool is not available to this role; all planning work was done in this context.

## Overview

Add the WP3 planning backend: revision 0005 with four planning tables, a pure `domain/planning.py`, a `PlanningService` with plan, view, session-by-id and reschedule commands, two idempotent tick steps (auto-plan, then plan-lock, which enqueues `plan_locked` to both members in the lock's transaction), six `/v1` routes, composition and tick wiring, settings keys, tests, docs and the regenerated contract.

## Objectives

### User Requirements

- "the handlers to plan, view and change a member's sessions for the coming week against the pact's weekly target, using the landed domain time rules (zone_time) and state machines" — Source: STAGE-INPUT `task`
- "the tick job's plan-lock step (at lock each member's planned sessions equal their weekly target and both plans become visible to both, AC-3.1) and auto-plan step for a member who did not plan, both idempotent per AC-X3 (running a step twice yields the same state and the same event count, one test per step)" — Source: STAGE-INPUT `task`
- "Where a planning event causes a notification, write it to the landed outbox in the same transaction with a dedupe key, using the push copy catalogue; nothing is sent (D6)." — Source: STAGE-INPUT `task`
- "a planned session must be addressable by id, but build no check-in route here" — Source: STAGE-INPUT `task` (cotraining-D8)
- "A new alembic revision after 0004 only if the schema changes, following the non-superuser admin pattern of 0001 to 0004 (guarded schema CREATE grant around owner changes), with services/api/tests/db/test_migration_admin.py's head pin and table list moved to it." — Source: STAGE-INPUT `task`
- "Regenerate packages/contracts for new routes." — Source: STAGE-INPUT `task`
- "a new `W6 decisions (slice wp3-planning-api, 2026-12-26)` section in docs/DECISIONS.md. Do not edit apps/ or infra/." — Source: STAGE-INPUT `task`
- "synthetic only (example.test names), no secrets, no cloud call, no git remote, no push, camera, realtime or network I/O" — Source: STAGE-INPUT `task` (Bounds, D6)
- "`node scripts/check.mjs --full` exits 0 with this slice's files staged; negative controls: run the plan-lock step twice with its idempotency guard removed and see the AC-X3 test fail; lock a week where a member's planned sessions differ from the target and see the AC-3.1 test fail; restore with git checkout --." — Source: STAGE-INPUT `task` (Verification)
- AC-3.1 to AC-3.4 and AC-X3 — Source: `delivery/cotraining/SPEC.md` §3.5 and §3.1 (platform, read-only)

### Derived Objectives

- The schema changes (no planning table exists), so revision 0005 is required — Derived from: research §Selected Approach "Rationale" and Design 1.
- `ct_jobs` gains INSERT on `notification_outbox`, amending W5 decision 6, which itself said "the slice that enqueues from the tick adds it in its own revision" (`docs/DECISIONS.md:311`) — Derived from: research Design 1, D-9.
- A `week_plans` marker row per member and week makes "this member was handled" a stored fact, so an empty auto-plan is still idempotent — Derived from: research Design 4, Alternative A.
- Five more test files besides `test_migration_admin.py` pin head `"0004"` and move to `"0005"` — Derived from: research Design 1 ("Head moves"), confirmed by `grep '"0004"' tests`.
- The tick's planning steps run only when `COTRAINING_DATABASE_URL` is set; otherwise the tick stays the idle heartbeat (compose's tick service has no database URL, `infra/compose.yaml:42-45`) — Derived from: research A3, Design 9.

## Root Cause and Fix

N/A - new work, not a bug: there is no defect to remove (research §Start Gates, task kind new).

## Context

### Files this plan touches

Add:

- `services/api/alembic/versions/0005_planning.py` — add: the four tables, CHECKs, indexes, grants, guarded schema-CREATE grant
- `services/api/cotraining/domain/planning.py` — add: pure plan validation, week window, tick candidate weeks
- `services/api/cotraining/app/planning/__init__.py` — add: exports
- `services/api/cotraining/app/planning/model.py` — add: views, refusal codes (`PlanningConflict`, `PlanningNotFound`), slot input
- `services/api/cotraining/app/planning/commands.py` — add: `PlanningService`
- `services/api/cotraining/app/planning/tick.py` — add: `PlanningTick` (auto-plan and lock steps)
- `services/api/cotraining/adapters/db/planning.py` — add: `SqlPlanningStore`
- `services/api/cotraining/http/planning.py` — add: the six routes
- `services/api/tests/domain/test_planning.py` — add
- `services/api/tests/app/planning_support.py` — add: fixtures (two synthetic members, an active pact in Europe/Copenhagen and one in a non-whole-hour zone from `tests/domain/zones.py`)
- `services/api/tests/app/test_planning_commands.py` — add
- `services/api/tests/app/test_planning_tick.py` — add: the two AC-X3 tests, AC-3.1, AC-3.2, AC-3.3
- `services/api/tests/http/test_planning_routes.py` — add
- `services/api/tests/http/test_session_membership.py` — add: the `{session_id}` enumeration
- `services/api/tests/db/test_planning_migration.py` — add
- `services/api/tests/db/test_planning_store.py` — add
- `services/api/tests/db/test_planning_events.py` — add: one event per command on the database, as `ct_api` and `ct_jobs`

Modify:

- `services/api/cotraining/adapters/db/grants.py` — the four tables' grants; `ct_jobs` INSERT and `SELECT (dedupe_key)` on `notification_outbox`; `ct_jobs` column SELECTs on `pacts`, `pact_members`, `users`
- `services/api/cotraining/adapters/db/uow.py` — `planning` on `SqlUnitOfWork`
- `services/api/cotraining/app/ports.py` — `PlanningStore` protocol, its records, `UnitOfWork.planning`
- `services/api/cotraining/app/events.py` — `_HandlerView.planning`
- `services/api/cotraining/http/deps.py` — `require_session_member`
- `services/api/cotraining/http/fields.py` — `SlotLabel`, `SlotTag` annotated types from settings
- `services/api/cotraining/http/__init__.py` — `include_router(planning.router)`
- `services/api/cotraining/composition.py` — `Container.planning`, `build_planning_tick`
- `services/api/cotraining/jobs/tick.py` — `run_tick(settings, drainer, planner)`, the beat loop runs auto-plan, lock, drain
- `services/api/cotraining/settings.py` — three planning keys
- `services/api/tests/fakes.py` — `InMemoryPlanningStore`, `FakeUnitOfWork.planning` with snapshot and restore
- `services/api/tests/test_settings.py` — `EXPECTED` rows, count 80 to 83 and its comment
- `services/api/tests/test_tick.py` — the new `run_tick` signature, the planner-only and no-planner cases
- `services/api/tests/test_composition.py` — `build_planning_tick` without a database URL creates no engine
- `services/api/tests/http/test_pact_membership.py` — `MEMBER_ROUTES` gains the three `{pact_id}` planning routes
- `services/api/tests/db/test_migration_admin.py` — head pin `:112,131` to `"0005"`, `PLANNING_TABLES` beside `OUTBOX_TABLES` (`:46`) used at `:116,135`, the without-schema-create case (`:173-176`) gains `0005_planning.py`, the "0001 to 0004" comment (`:212`) to 0005
- `services/api/tests/db/test_migration.py:116`, `services/api/tests/db/test_identity_migration.py:203`, `services/api/tests/db/test_outbox_migration.py:90,131`, `services/api/tests/db/test_pact_migration.py:126` — head pin to `"0005"`
- `services/api/AGENTS.md` — the planning module, its tick steps, routes and the `ct_jobs` change
- `docs/DECISIONS.md` — new section `## W6 decisions (slice wp3-planning-api, 2026-12-26)` after the last W5 section (`:431`) and before `## David's decisions` (`:447`)
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated, never hand-edited

Read-only reference:

- `cotraining/domain/planning_rules.py` (`plan_lock_at` :45, `decide_lock` :59, `slot_template` :98, `auto_plan` :111, `check_reschedule` :157, `resolve_reschedule` :182, `day_close_at` :203)
- `cotraining/domain/zone_time.py` (`local_to_utc` :40, `local_date` :46, `week_start_date` :61, `week_start` :67, `week_end` :72)
- `cotraining/domain/pact_week.py` (`PactWeekState` :59, `Lock` :67, `_lock` :108, `decide` :153), `cotraining/domain/planned_session.py` (states)
- `cotraining/domain/push_copy.py` (`Trigger.plan_locked` :43, `render` :425-445)
- `cotraining/app/outbox.py` (`dedupe_key` :77, `enqueue_push` :93-129)
- `cotraining/app/pact/commands.py` (`_member_pact` :152-163, activation :322-329, `_due` :433-449), `cotraining/app/pact/model.py` (`PactConflict`)
- `cotraining/adapters/db/outbox.py:33-36`, `alembic/versions/0004_notification_outbox.py:77-107`
- `tests/fakes.py:201-295,301-365,484-566`, `tests/domain/zones.py`

### Standards to follow

- `services/api/AGENTS.md` "Conventions" — one command, one event, in the command's transaction, proven at fake level and on the database; test-first (each new test is seen red before the code that makes it green); grants declared in `grants.py` and as literals in the revision; request strings carry a `max_length` from `cotraining.http.fields`; regenerate the contract after a route change.
- `AGENTS.md` (root) — synthetic names only (`user-synthetic-a`, `@example.test`), AC-X12 stop list (none of money, new personal-data category, the four pact rules, camera is touched here).
- AC-X1 — numbers only in `cotraining.settings`; `python -m tools.scan` fails a literal equal to a default elsewhere.
- AC-X4 — domain code takes time from an injected clock; `tools.scan` guards it.
- AC-X5 — deadlines computed in the pact's IANA zone, stored as UTC; tests in Europe/Copenhagen across both DST changes and a non-whole-hour zone.
- Event payloads carry ids, field names and numbers, never free text or names (`docs/DECISIONS.md` W3 decision 6): a slot's `label` and `tags` stay out of events.
- A revision imports nothing from `cotraining` (`tests/test_alembic_revisions.py`) and is expand only.
- LF line endings; `ruff format`, `ruff check`, `mypy --strict` clean.

### External dependencies

- PostgreSQL 16 (compose `postgres` service) — the one behaviour leaned on, that `INSERT ... ON CONFLICT (dedupe_key)` needs `SELECT` on the conflict column, is unverified (research §External) and is proven by a database test as `ct_jobs` (Step 8.3).
- FastAPI, Pydantic, SQLAlchemy async, Alembic — the versions already locked in `services/api/uv.lock`; no new dependency.

## Adjacent Code

- `cotraining/app/pact/commands.py:322-329` — activation writes `pacts.starts_on` and `ends_at`, which the planning reads to bound a pact's weeks; unchanged (Alternative E rejected: week rows are created lazily).
- `cotraining/app/pact/commands.py:152-163` — `_member_pact` locks the pact row; the planning store gets its own `lock_pact` reading the same row, so plan and lock serialise per pact; the pact code does not change.
- `cotraining/app/outbox.py:93-129` — `enqueue_push` is called as is; its "No trigger enqueues yet" docstring (`:1-30`) is updated to say the plan-lock step is the first enqueuer, in the same slice (docs ship with the code). That docstring edit is the only change to `app/outbox.py`.
- `cotraining/adapters/db/outbox.py:33-36` — the insert's `ON CONFLICT (dedupe_key)` is why `ct_jobs` needs `SELECT (dedupe_key)`; unchanged.
- `cotraining/app/outbox.py` `OutboxDrainer` — would send the queued `plan_locked` rows, but `build_outbox_drainer(None)` returns `None` in production (no `PushSender`, D6), so nothing is sent; unchanged.
- `cotraining/app/pact/commands.py:68-72` `NoLiveSession` — stays: no session reaches `live` in this slice (W7/W8).
- `cotraining/domain/push_copy.py` — read only; no trigger is added (D-2).
- `infra/compose.yaml:42-45` — the tick service has no `COTRAINING_DATABASE_URL`, so the compose smoke keeps an idle tick; not edited (outside ownership).

## Simplest Version Considered

The smallest change that meets AC-3.1 to AC-3.3 and AC-X3 is three tables (`pact_weeks`, `planned_sessions`, and the `week_plans` marker), a PUT and GET for a week, and the two tick steps with `plan_locked` enqueued at lock. This plan adds to it: (1) reschedule request and respond with a `reschedule_requests` table, because the task names "change a member's sessions" and AC-3.4 is in WP3's acceptance set (research D-1); (2) `GET /v1/sessions/{session_id}` and `require_session_member`, because the task requires a planned session addressable by id for D8's check-in; (3) `ct_jobs` grants rather than running the tick as `ct_api`, because least privilege is a stated architecture property (research Alternative C). Nothing else is added: no expiry step for pending reschedules (D-8), no new push trigger (D-2), no check-in columns (W7's revision).

## Implementation Checklist

### [ ] Phase 0: Install and characterise

<!-- parallelizable: false -->

- [ ] Step 0.1: Install the toolchain in the fresh worktree: `uv sync --project services/api` and `npm ci` at the worktree root
  - Why: CLAUDE.md "Commands"; STAGE-INPUT `task` ("install what CLAUDE.md says before running checks")
  - Success: both exit 0
  - Validation: `uv sync --project services/api && npm ci`
- [ ] Step 0.2: Record the baseline: run `node scripts/check.mjs --fast` on the untouched tree and record the step count and pytest pass count in the changes log, so a later red is attributable
  - Why: repo convention (characterisation before change, root CLAUDE.md non-negotiable 2)
  - Success: exit 0 recorded with counts; a red baseline stops the slice and is reported, not fixed here
  - Validation: `node scripts/check.mjs --fast`

### [ ] Phase 1: Schema (revision 0005) and grants

<!-- parallelizable: false -->

- [ ] Step 1.1: Write red first: `tests/db/test_planning_migration.py` (template `tests/db/test_outbox_migration.py`) asserting the four tables exist after `upgrade head`, owned by `ct_owner`, with the CHECKs below, and that `downgrade 0004` drops exactly them and leaves 0001 to 0004 intact; and move the head pin to `"0005"` in `tests/db/test_migration.py:116`, `test_identity_migration.py:203`, `test_outbox_migration.py:90,131`, `test_pact_migration.py:126`, `test_migration_admin.py:112,131`; add `PLANNING_TABLES = ("pact_weeks", "week_plans", "planned_sessions", "reschedule_requests")` beside `OUTBOX_TABLES` (`test_migration_admin.py:46`) and use it at `:116,135`; add `0005_planning.py` to the without-schema-create case (`:173-176`); update the comment at `:212` to "0001 to 0005"
  - Why: user requirement (head pin and table list moved); research Design 1 "Head moves"
  - Success: the new and moved tests fail (no revision 0005 yet), recorded red in the changes log
  - Validation: `node scripts/check.mjs --full` is the database runner; for the red look alone `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db -q` with the compose postgres up (`docker compose -f infra/compose.yaml up -d --wait postgres`)
- [ ] Step 1.2: Add `services/api/alembic/versions/0005_planning.py` (`revision = "0005"`, `down_revision = "0004"`), literal SQL only, importing nothing from `cotraining`, mirroring `0004_notification_outbox.py:77-107` (create tables; guarded `GRANT CREATE ON SCHEMA public TO ct_owner`; `ALTER TABLE ... OWNER TO ct_owner` for each; revoke the schema grant; grants). Tables:
  - `pact_weeks`: `id uuid PK`, `pact_id uuid NOT NULL REFERENCES pacts(id)`, `week_start date NOT NULL`, `status text NOT NULL CHECK (status IN ('planning','locked','succeeded','failed'))` (the `WeekStatus` values; read them from `domain/pact_week.py:31` and write them as literals), `locks_at timestamptz NOT NULL`, `locked_at timestamptz NULL`, `created_at timestamptz NOT NULL`, `UNIQUE (pact_id, week_start)`, `CHECK (extract(isodow from week_start) = 1)`
  - `week_plans`: `pact_week_id uuid REFERENCES pact_weeks(id)`, `user_id uuid REFERENCES users(id)`, `source text CHECK (source IN ('member','auto'))`, `target int NOT NULL`, `placed int NOT NULL CHECK (placed >= 0)`, `planned_at timestamptz NOT NULL`, `PRIMARY KEY (pact_week_id, user_id)`
  - `planned_sessions`: `id uuid PK`, `pact_week_id uuid NOT NULL REFERENCES pact_weeks(id)`, `user_id uuid NOT NULL REFERENCES users(id)`, `scheduled_day date NOT NULL`, `slot_start_at timestamptz NOT NULL`, `label text NOT NULL`, `tags text[] NOT NULL DEFAULT '{}'`, `status text NOT NULL CHECK (status IN (<the eight SessionStatus values from domain/planned_session.py>))`, `rescheduled_from timestamptz NULL`, `created_at timestamptz NOT NULL`, `UNIQUE (pact_week_id, user_id, scheduled_day)` (D-4), index `(pact_week_id, user_id)`
  - `reschedule_requests`: `id uuid PK`, `planned_session_id uuid NOT NULL REFERENCES planned_sessions(id)`, `requested_by uuid NOT NULL REFERENCES users(id)`, `new_start_at timestamptz NOT NULL`, `status text NOT NULL CHECK (status IN ('pending','approved','declined'))`, `requested_at timestamptz NOT NULL`, `responded_by uuid NULL`, `responded_at timestamptz NULL`, index `(planned_session_id)`
  - Grants: `ct_api` SELECT and INSERT on all four; UPDATE only on `pact_weeks (status, locked_at)`, `week_plans (source, target, placed, planned_at)`, `planned_sessions (scheduled_day, slot_start_at, rescheduled_from)`, `reschedule_requests (status, responded_by, responded_at)`; DELETE only on `planned_sessions` (D-3). `ct_jobs` SELECT and INSERT on `pact_weeks`, `week_plans`, `planned_sessions`; UPDATE on `pact_weeks (status, locked_at)`; SELECT on `reschedule_requests` none (the tick does not read it); column SELECT on `pacts (id, status, timezone, starts_on, ends_at)`, `pact_members (pact_id, user_id, weekly_target, left_at)`, `users (id, display_name, timezone, locale)`; INSERT on `notification_outbox (<the columns `adapters/db/outbox.py` inserts>)` and `SELECT (dedupe_key, id)` there (`id` for `RETURNING id`, `dedupe_key` for the conflict target; D-9). `ct_readonly` column SELECT on every new column except `planned_sessions.label` and `planned_sessions.tags`. `ct_erasure` nothing (W5 decision 10 pattern). `downgrade` revokes the `ct_jobs` grants on the pre-existing tables it added (pacts, pact_members, users, notification_outbox) and drops the four tables in reverse order
  - Why: research Design 1; user requirement (non-superuser admin pattern); D-3, D-4, D-9
  - Success: Step 1.1's migration tests pass; `downgrade` then `upgrade` round-trips
  - Validation: as Step 1.1
  - Note: confirm the exact column names in `pacts`, `pact_members`, `users` and the outbox insert against `alembic/versions/0002_identity.py`, `0003_pacts.py` and `adapters/db/outbox.py` before writing the literals; a name that differs from research is used as found and noted in the changes log
- [ ] Step 1.3: Declare the same grants in `cotraining/adapters/db/grants.py` (entries for the four new tables, the `ct_jobs` additions under `pacts`, `pact_members`, `users`, `notification_outbox`)
  - Why: `services/api/AGENTS.md` grants convention; `tests/db/test_grants.py` compares declared and actual grants
  - Success: `tests/db/test_grants.py` passes unchanged against head 0005
  - Validation: as Step 1.1

### [ ] Phase 2: Settings keys

<!-- parallelizable: false -->

- [ ] Step 2.1: Write red first in `tests/test_settings.py`: three `EXPECTED` rows `"plan_label_max_chars": (int, 80)`, `"plan_tags_max": (int, 5)`, `"plan_tag_max_chars": (int, 32)`, the count at `:114` to `83` and the comment at `:112-113` gaining `+ 3 planning keys`
  - Why: research Design 10 (AC-X1: caps are settings); task "settings keys with the test_settings.py key count"
  - Success: the test fails before Step 2.2
  - Validation: `uv run --directory services/api pytest tests/test_settings.py -q`
- [ ] Step 2.2: Add the three keys to `cotraining/settings.py` after the pact block, each with a `# proposal` comment in the file's idiom (no BRIEF number exists for them)
  - Why: as 2.1
  - Success: `tests/test_settings.py` passes; `python -m tools.scan` reports no literal collision (if a default collides with an existing literal, pick the next free value and note it)
  - Validation: `uv run --directory services/api pytest tests/test_settings.py -q && uv run --directory services/api python -m tools.scan`

### [ ] Phase 3: Domain additions (pure)

<!-- parallelizable: false -->

- [ ] Step 3.1: Write red first `tests/domain/test_planning.py`: `validate_plan` accepts exactly `target` slots, one per local day, each `now < start` and inside `[week_start, week_end)` of the pact zone, and refuses with a stable reason for each of `count_mismatch`, `start_in_past`, `outside_week`, `two_on_one_day`; `planning_window` says which week a PUT may target (open while `now < plan_lock_at`); `due_week_starts(now, starts_on, ends_at, tz, settings)` returns the current and next local Mondays inside the pact whose `plan_lock_at <= now`. Cases in Europe/Copenhagen on both DST weeks (2026-03-29, 2026-10-25) and in the non-whole-hour zone from `tests/domain/zones.py`
  - Why: research Design 2 and 5; AC-X5; D-4
  - Success: tests fail (module missing)
  - Validation: `uv run --directory services/api pytest tests/domain/test_planning.py -q`
- [ ] Step 3.2: Add `cotraining/domain/planning.py` using only `zone_time`, `planning_rules` and `Settings`: `SlotInput` (start_at, label, tags), `PlanRefusal` enum, `validate_plan(slots, now, week_start_day, target, tz, settings) -> PlanRefusal | None`, `planning_window(now, week_start_day, tz, settings) -> bool`, `due_week_starts(...) -> tuple[date, ...]`, `scheduled_day(start_at, tz) -> date` (via `local_date`)
  - Why: as 3.1; the task's "domain additions as new modules"
  - Success: Step 3.1 passes; `tools.scan` clean (no clock, no literal)
  - Validation: `uv run --directory services/api pytest tests/domain -q && uv run --directory services/api python -m tools.scan`

### [ ] Phase 4: Ports, fakes and the database store

<!-- parallelizable: false -->

- [ ] Step 4.1: In `cotraining/app/ports.py` add records `PactWeekRecord`, `WeekPlanRecord`, `PlannedSessionRecord`, `RescheduleRecord`, `PlanningPact` (id, status, timezone, starts_on, ends_at, members as (user_id, weekly_target, display_name, locale, timezone) of current members) and the `PlanningStore` protocol: `lock_pact`, `ensure_week` (insert ... on conflict do nothing, then read), `week`, `week_by_id`, `week_plan`, `put_week_plan`, `sessions(week_id, user_id | None)`, `replace_sessions(week_id, user_id, sessions)`, `insert_sessions`, `session`, `update_session_start`, `due_weeks(now)` (active pacts' candidate rows: status `planning`), `members_without_plan(week_id)`, `previous_week(pact_id, week_start)`, `reschedules_counted(user_id, week_id)`, `insert_reschedule`, `reschedule`, `set_reschedule_status`; add `planning: PlanningStore` to `UnitOfWork` (`:38-80`); in `cotraining/app/events.py` add `planning` to `_HandlerView` (`:41-62`)
  - Why: research Design 11; pattern `OutboxStore`, `PactStore`
  - Success: `mypy` passes on the protocol; nothing else changes behaviour
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 4.2: In `tests/fakes.py` add `InMemoryPlanningStore` with `snapshot` and `restore` (as `InMemoryPactStore` `:201-295`), reading pact and member data from the fake pact and identity stores it is given, and wire `FakeUnitOfWork.planning` into `__aenter__`, `commit`, `rollback` (`:484-566`)
  - Why: research Design 11; a rolled-back command must leave nothing
  - Success: a test in `tests/app/test_planning_commands.py` (Step 5.1) that raises inside a handler sees no planning row and no event
  - Validation: `uv run --directory services/api pytest tests/app -q`
- [ ] Step 4.3: Write red first `tests/db/test_planning_store.py` (template `tests/db/test_outbox_store.py`), as `ct_api` and as `ct_jobs`: `ensure_week` twice yields one row; `replace_sessions` as `ct_api` deletes and inserts; `ct_jobs` cannot DELETE `planned_sessions` (SQLSTATE 42501); `ct_readonly` cannot read `planned_sessions.label` (42501); `due_weeks` returns only `planning` weeks of `active` pacts
  - Why: research Design 1 grants and 11; D-3
  - Success: red before 4.4
  - Validation: as Step 1.1
- [ ] Step 4.4: Add `cotraining/adapters/db/planning.py` `SqlPlanningStore` on the unit's connection, SQLAlchemy Core text or table objects in the style of `adapters/db/pacts.py`; `lock_pact` is `SELECT ... FOR UPDATE` on `pacts`; add `planning` to `SqlUnitOfWork` in `adapters/db/uow.py` (`:46-63`)
  - Why: as 4.3
  - Success: Step 4.3 passes
  - Validation: as Step 1.1

### [ ] Phase 5: Planning service (member commands and reads)

<!-- parallelizable: false -->

- [ ] Step 5.1: Write red first `tests/app/test_planning_commands.py` with `tests/app/planning_support.py` (two synthetic members `user-synthetic-a@example.test`, `user-synthetic-b@example.test`, targets 3 and 2, an active pact). Cases, each counting events (exactly one per successful command, zero on a refusal):
  - `put_plan` before lock writes `week_plans(source=member)` and `target` sessions, event `week_planned` whose payload holds ids and counts and no `label`; a second `put_plan` replaces the sessions and writes one more event; a count other than the target is `count_mismatch` (409); after `locks_at` it is `too_late`; a week outside the pact is `week_outside_pact`; a non-active pact is `pact_not_active`
  - `week` before lock shows the caller's own sessions and `partner_planned: bool` only (D-11); after lock both members' sessions
  - `session(id)` returns the session to either member and `PlanningNotFound` to a third user and for an unknown id (same error)
  - `request_reschedule` on a locked week's `planned` session: allowed once (`reschedules_per_user_per_week`), then `quota_exhausted`; `slot_started`, `new_in_past`, `new_outside_week` each from `check_reschedule`; a session in an unlocked week is `week_not_locked` (D-12); a session not in `planned` status is `session_not_planned`; only the session's owner may request
  - `respond_reschedule`: only the partner; approve before `min(slot_start, new_start)` moves `slot_start_at`, keeps `rescheduled_from`, recomputes `scheduled_day`; after it is `window_closed` and the original stands (AC-3.4); decline frees the quota; responding twice is `already_answered`
  - Why: research Design 3, 7; AC-3.4; user requirement "plan, view and change"
  - Success: red before 5.2, recorded
  - Validation: `uv run --directory services/api pytest tests/app/test_planning_commands.py -q`
- [ ] Step 5.2: Add `cotraining/app/planning/model.py` (`PlanningConflict(code)` and `PlanningNotFound` mirroring `app/pact/model.py` `PactConflict`; `WeekView`, `SessionView` with at least `id`, `pact_id`, `user_id`, `scheduled_day`, `slot_start_at`, `status`, `label`, `tags`, `rescheduled_from` so W7 can extend it; `RescheduleView`) and `cotraining/app/planning/commands.py` `PlanningService(uow_factory, clock, ids, settings)`: `current_week`, `week`, `put_plan`, `session`, `request_reschedule`, `respond_reschedule`. Each command is one `run_command`, locks the pact row first, re-checks membership, calls `domain/planning.py` and `planning_rules`, and raises a `PlanningConflict` inside the handler so nothing is written. Event kinds `week_planned`, `reschedule_requested`, `reschedule_approved`, `reschedule_declined`; payloads ids, counts and instants only. No push is enqueued by these commands (D-2). Export from `app/planning/__init__.py`
  - Why: as 5.1; pattern `app/pact/commands.py:140-170`
  - Success: Step 5.1 passes
  - Validation: `uv run --directory services/api pytest tests/app -q && uv run --directory services/api mypy`

### [ ] Phase 6: Tick steps (auto-plan and plan-lock)

<!-- parallelizable: false -->

- [ ] Step 6.1: Write red first `tests/app/test_planning_tick.py`, frozen clock, fake unit of work:
  - `test_auto_plan_step_is_idempotent` (AC-X3): member B with a locked previous week of two sessions and no plan for the due week; run `auto_plan_due()` twice; after the first run B has `week_plans(source=auto, placed=2)` and two sessions on last week's weekdays and local times, one `plan_auto_set` event; after the second run the same rows (compare a snapshot of the planning store) and the same event count
  - `test_auto_plan_with_no_history_records_the_shortfall`: week 1, no previous week, so `placed=0`, shortfall = target in the event payload, and a second run adds nothing (D-10)
  - `test_plan_lock_step_is_idempotent` (AC-X3): run `lock_due()` twice at `locks_at`; one `week_locked` event, status `locked`, `locked_at` set, two outbox rows; after the second run the same state, the same event count and still two outbox rows
  - `test_at_lock_each_members_sessions_equal_their_target_and_both_see_both` (AC-3.1): A planned 3 by `put_plan`, B auto-planned 2 from history; after one tick beat (`auto_plan_due` then `lock_due`) each member's session count equals their `weekly_target`, and `week()` for A shows B's sessions and for B shows A's
  - `test_lock_refuses_a_week_with_a_member_without_a_plan`: call `lock_due()` alone with B unplanned; the week stays `planning`, no event (`plan_incomplete`) (D-5)
  - `test_lock_refuses_a_member_whose_sessions_differ_from_the_plan`: a `week_plans` row whose `placed` differs from the session count, or a member plan with `placed != target`, is refused `plan_mismatch` (D-5)
  - `test_plan_locks_at_sunday_20_in_the_pact_zone` (AC-3.2): Europe/Copenhagen on the weeks starting 2026-03-30 and 2026-10-26 (locks on the DST Sundays 2026-03-29 and 2026-10-25) and the non-whole-hour zone: one second before `plan_lock_at` nothing locks; at it the week locks; a second run is a no-op
  - `test_a_late_tick_still_locks_the_current_week`: the tick down across Sunday 20:00, run on Monday 09:00, locks it
  - `test_plan_locked_is_queued_for_both_with_its_dedupe_key` (AC-3.3, D6): two outbox rows, kind `plan_locked`, `dedupe_key == dedupe_key(Trigger.plan_locked, week_id, member_id)`, body rendered with the partner's display name, a partner with `display_name None` gets the fallback (D-7); nothing is sent (the fake `PushSender` is never constructed)
  - `test_paused_and_ended_pacts_are_not_planned` (D-6)
  - Why: AC-X3, AC-3.1, AC-3.2, AC-3.3; research Design 4, 5, 6
  - Success: red before 6.2, recorded
  - Validation: `uv run --directory services/api pytest tests/app/test_planning_tick.py -q`
- [ ] Step 6.2: Add `cotraining/app/planning/tick.py` `PlanningTick(uow_factory, clock, ids, settings)`:
  - `ensure_due_weeks()` inside each step: for every active pact and each date in `due_week_starts`, `ensure_week` with `locks_at = plan_lock_at(week_start, tz, settings)`. Creating a week row is not a domain state change and writes no event (recorded as W6 decision; the row's state is `planning`, the machine's initial state)
  - `auto_plan_due() -> int`: for each due week and each current member with no `week_plans` row, one `run_command` that locks the pact, re-reads `week_plan` and raises `PlanningConflict("already_planned")` if a row exists or `("week_not_planning")` if the week is not `planning`, builds `slot_template`s from the member's sessions in `previous_week`, calls `auto_plan(...)`, inserts the `week_plans(source=auto)` row and the sessions, event `plan_auto_set` (payload week id, user id, placed, shortfall); a caught conflict counts as a no-op (`app/pact/commands.py:433-449`)
  - `lock_due() -> int`: for each `planning` due week, one `run_command` that locks the pact, re-reads the week, calls `decide_lock(now, locks_at, status == locked)` and raises unless `LOCK`, checks every current member has a `week_plans` row (`plan_incomplete`) and each row's `placed` equals its session count and, for `source=member`, equals `target` (`plan_mismatch`), calls `pact_week.decide(state, Lock(at=now))` and raises on `Refused`, updates `status`, `locked_at`, then `enqueue_push(..., trigger=Trigger.plan_locked, entity_id=week.id, recipient=member, lang=member.locale, variant_index=0, partner_first_name=<partner display_name or the fallback>, due_at=week.locks_at, policy=QuietPolicy.hold, now=now, settings=settings)` for both members, event `week_locked`
  - Why: as 6.1; research Design 3-6
  - Success: Step 6.1 passes
  - Validation: `uv run --directory services/api pytest tests/app -q && uv run --directory services/api mypy`
- [ ] Step 6.3: The display-name fallback (D-7): a per-language constant next to the copy, used only by the lock step; since `domain/push_copy.py` is in this slice's `services/api/` ownership but is the catalogue, put the fallback in `cotraining/app/planning/tick.py` as a mapping `Lang -> str` with the words `"din makker"` (da) and `"your partner"` (en), and flag the wording for David in the W6 decisions
  - Why: research D-7; `render` raises on an empty name (`domain/push_copy.py:442-444`)
  - Success: the D-7 case in 6.1 passes
  - Validation: as 6.2

### [ ] Phase 7: HTTP routes

<!-- parallelizable: false -->

- [ ] Step 7.1: Write red first `tests/http/test_planning_routes.py` (template `tests/http/test_pact_routes.py`): 200 bodies for the three reads, 200 for PUT, 409 with each stable `detail` code, 422 for a label over `plan_label_max_chars`, more than `plan_tags_max` tags, a tag over `plan_tag_max_chars`, more slots than `weekly_target_range.max`; and `tests/http/test_session_membership.py` enumerating every route with `{session_id}` and asserting a missing session and a non-member get the same 404 body, before the body is read, plus a self-test that a route without the check is flagged (as `test_pact_membership.py:133`); add the three `{pact_id}` planning routes to `MEMBER_ROUTES` in `tests/http/test_pact_membership.py:33`
  - Why: research Design 8; AC-X7 (no existence leak), AC-X8 (every route authenticated)
  - Success: red before 7.2
  - Validation: `uv run --directory services/api pytest tests/http -q`
- [ ] Step 7.2: Add `SlotLabel` and `SlotTag` to `cotraining/http/fields.py` from the new settings; add `require_session_member` to `cotraining/http/deps.py` beside `require_member` (`:65-69`), resolving the session's pact through `PlanningService.session_pact` and raising the one 404 body; add `cotraining/http/planning.py` with `router` dependent on `current_user`: `GET /v1/pacts/{pact_id}/weeks/current`, `GET /v1/pacts/{pact_id}/weeks/{week_start}`, `PUT /v1/pacts/{pact_id}/weeks/{week_start}/plan` (with `require_member`), `GET /v1/sessions/{session_id}`, `POST /v1/sessions/{session_id}/reschedule`, `POST /v1/sessions/{session_id}/reschedule/respond` (with `require_session_member`); map `PlanningConflict` to 409 and `PlanningNotFound` to 404 as `http/pacts.py` does; `include_router(planning.router)` in `http/__init__.py:49-52`. No check-in route (D8)
  - Why: as 7.1; user requirement "addressable by id, but build no check-in route here"
  - Success: Step 7.1 passes; `tests/test_openapi_auth.py` passes unchanged (401 before the body)
  - Validation: `uv run --directory services/api pytest tests/http tests/test_openapi_auth.py tests/test_openapi.py -q`

### [ ] Phase 8: Composition, tick wiring and database twins

<!-- parallelizable: false -->

- [ ] Step 8.1: Write red first: in `tests/test_tick.py` the new `run_tick(settings, drainer, planner)` signature (`:65`, `:159`), a case where only a planner is present (the loop runs `auto_plan_due` then `lock_due` each beat and logs counts only), a case where a planner step raises (logged by class name, the loop goes on), and the unchanged idle heartbeat with neither; move `fake_run_tick` (`tests/test_tick.py:73`) to the new arity (`tests/test_entrypoints.py` does not reference `run_tick`, checked by grep, and is not edited); in `tests/test_composition.py` `build_planning_tick` with `COTRAINING_DATABASE_URL` unset returns `None` and creates no engine, and `Container` has `planning`
  - Why: research Design 9; A3
  - Success: red before 8.2
  - Validation: `uv run --directory services/api pytest tests/test_tick.py tests/test_entrypoints.py tests/test_composition.py -q` (test_entrypoints run unchanged as a regression)
- [ ] Step 8.2: In `cotraining/composition.py` add `planning: PlanningService` to `Container` (`:48-54`), built beside `pacts` (`:88-96`) on the same engine, clock and ids; add `build_planning_tick(settings) -> PlanningTick | None` beside `build_outbox_drainer` (`:101-122`), returning `None` without reading anything but the presence of `COTRAINING_DATABASE_URL`, else a `PlanningTick` on `SqlUnitOfWork(create_engine_from_env())` with `SystemClock` and `Uuid7Ids`. In `cotraining/jobs/tick.py` generalise `drain_loop` into a beat loop taking an optional drainer and an optional planner (auto-plan, lock, drain, heartbeat, sleep), each step's failure logged by exception class name only; `run_tick(settings, drainer, planner)` is the idle heartbeat when both are `None`; `main` passes `build_outbox_drainer(None)` and `build_planning_tick(DEFAULTS)`
  - Why: as 8.1
  - Success: Step 8.1 passes; the compose smoke's tick stays healthy (no database URL there)
  - Validation: as 8.1
- [ ] Step 8.3: Write `tests/db/test_planning_events.py` (template `tests/db/test_pact_events.py`): on the database, each `PlanningService` command as `ct_api` writes exactly one `domain_events` row in its transaction and a refusal writes none; `PlanningTick` as `ct_jobs` runs `auto_plan_due` and `lock_due` twice each with the same state and event count (the AC-X3 database twins) and inserts two `notification_outbox` rows as `ct_jobs`; a second `enqueue_push` with the same key returns false as `ct_jobs` (proves D-9's `SELECT (dedupe_key)`); then remove `dedupe_key` from the `ct_jobs` SELECT grant in a scratch transaction and record whether the insert is refused, dropping the grant from 0005 and `grants.py` if it is not needed
  - Why: services/api/AGENTS.md "proven twice"; research D-9
  - Success: passes on the compose postgres; the D-9 outcome is written in the changes log and the W6 decisions
  - Validation: as Step 1.1

### [ ] Phase 9: Docs and the generated contract

<!-- parallelizable: false -->

- [ ] Step 9.1: Update `services/api/AGENTS.md`: the `app/planning` module, the two tick steps and their order, the six routes, `require_session_member`, the `ct_jobs` grants, the planning steps' dependence on `COTRAINING_DATABASE_URL`; update the `app/outbox.py` module docstring ("No trigger enqueues yet") to name the plan-lock step as the first enqueuer
  - Why: root CLAUDE.md non-negotiable 7 (docs ship with the code)
  - Success: the text names every new module and route
  - Validation: (manual verification)
- [ ] Step 9.2: Add `## W6 decisions (slice wp3-planning-api, 2026-12-26)` to `docs/DECISIONS.md` between `:431`'s section and `## David's decisions` (`:447`), one numbered decision per item: revision 0005 and its tables (and why `week_plans` exists); the grants, including `DELETE` on `planned_sessions` for `ct_api` (D-3) and the amendment of W5 decision 6 (`ct_jobs` INSERT on the outbox, D-9 outcome); week rows created lazily with no event; `label` as the column for the BRIEF's `type_text` (it is `PlacedSlot.label` in the domain); D-2, D-4 to D-8, D-10 to D-12 as taken; the hosted tick has no database login, so no week locks hosted until an `infra/` slice gives `ct_jobs` one (David's)
  - Why: user requirement (the named section)
  - Success: the section exists with that exact heading
  - Validation: `grep -n "^## W6 decisions (slice wp3-planning-api, 2026-12-26)$" docs/DECISIONS.md`
- [ ] Step 9.3: Regenerate the contract: `npm run generate -w @cotraining/contracts`, then `npm run check -w @cotraining/contracts`
  - Why: user requirement; CLAUDE.md AC-X6
  - Success: `packages/contracts/openapi.json` and `packages/contracts/src/schema.d.ts` contain the six paths; the stale check exits 0
  - Validation: `npm run check -w @cotraining/contracts`

### [ ] Phase 10: Validation

<!-- parallelizable: false -->

- [ ] Step 10.1: Run project-wide validation with this slice's files staged (`git -C C:/dev/af-wt/wp3-planning-api add -A services/api packages/contracts docs/DECISIONS.md`; staging is not committing, which stays the main session's)
  - Commands: `uv run --directory services/api ruff format --check`, `uv run --directory services/api ruff check`, `uv run --directory services/api mypy`, `uv run --directory services/api python -m tools.scan`, `node scripts/secret-scan.mjs`, then `node scripts/check.mjs --full` (requires Docker and the Bicep CLI; it refuses if a `cotraining` compose project is already running)
  - Success: `node scripts/check.mjs --full` prints `check: all <n> steps ok (--full)` and exits 0
- [ ] Step 10.2: Negative control 1 (AC-X3, plan-lock): in `cotraining/app/planning/tick.py` remove the `status = planning` re-check and the `decide_lock` refusal (let `ALREADY_LOCKED` proceed and the `Refused` be ignored), run `uv run --directory services/api pytest tests/app/test_planning_tick.py -q -k plan_lock_step_is_idempotent`, see it fail on the event count or outbox count, record the red output, then `git -C C:/dev/af-wt/wp3-planning-api checkout -- services/api/cotraining/app/planning/tick.py` (unstaged copy; re-stage after) and see it green
- [ ] Step 10.3: Negative control 2 (AC-3.1): make member B's auto-plan place fewer sessions than the target (truncate the inserted sessions to one in `auto_plan_due` and skip the `plan_mismatch` check), run `-k each_members_sessions_equal_their_target`, see it fail, record, restore with `git checkout --` as above; also run the auto-plan AC-X3 control (remove the `week_plan` re-check and the `members_without_plan` filter, see `test_auto_plan_step_is_idempotent` fail) and restore
  - Verify each restore: `git -C C:/dev/af-wt/wp3-planning-api diff --stat` shows no unstaged change after it (a no-op patch or a wrong restore is the known trap)
- [ ] Step 10.4: Fix minor issues inline (lint, formatting, obvious type errors) and rerun 10.1
- [ ] Step 10.5: For anything beyond minor (a red baseline, a grant PostgreSQL refuses differently from the research, a test that cannot be made green without a rule change): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The full check is green with the slice staged — Command: `node scripts/check.mjs --full` — Traces to: user requirement (Verification)
- Head is 0005 and the planning tables are created and owned by `ct_owner` without a superuser — Command: `node scripts/check.mjs --full` (runs `tests/db/test_migration_admin.py`, `test_planning_migration.py`) — Traces to: user requirement (revision pattern)
- Each step is idempotent: two runs, same state, same event count — Command: `uv run --directory services/api pytest tests/app/test_planning_tick.py -q -k idempotent` and the database twins in `tests/db/test_planning_events.py` — Traces to: AC-X3
- At lock, each member's sessions equal their target and both see both — Command: `uv run --directory services/api pytest tests/app/test_planning_tick.py -q -k each_members_sessions_equal_their_target` — Traces to: AC-3.1
- Lock at Sunday 20:00 local in a non-UTC zone and across both DST changes — Command: `... -k plan_locks_at_sunday_20` — Traces to: AC-3.2
- Auto-plan on last week's days, and `plan_locked` queued for both with a dedupe key in the lock's transaction, nothing sent — Command: `... -k "auto_plan or plan_locked_is_queued"` — Traces to: AC-3.3, D6
- Reschedule quota, before-start and partner approval rules — Command: `uv run --directory services/api pytest tests/app/test_planning_commands.py -q -k reschedule` — Traces to: AC-3.4
- One event per command at fake level and on the database — Command: `node scripts/check.mjs --full` — Traces to: AC-X2
- No literal or clock outside settings — Command: `uv run --directory services/api python -m tools.scan` — Traces to: AC-X1, AC-X4
- The contract is current — Command: `npm run check -w @cotraining/contracts` — Traces to: user requirement (regenerate)
- Both negative controls fail as expected and are restored — Command: Steps 10.2 and 10.3, red output recorded in the changes log — Traces to: user requirement (negative controls)

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The W6 decisions read correctly and the D-7 fallback words are acceptable copy — How to verify: David reads `docs/DECISIONS.md` "W6 decisions (slice wp3-planning-api, 2026-12-26)" — Traces to: research D-7
- The hosted tick does not lock any week until an `infra/` slice gives it a `ct_jobs` login — How to verify: David reads the W6 decision and schedules the infra slice — Traces to: research A3

## Testing

Characterisation first: Step 0.2 records the green baseline of the untouched tree (step and test counts), so any red later belongs to this slice. The behaviour to preserve is the W0 idle tick (no drainer, no planner: the heartbeat exactly as now, `tests/test_tick.py`), the W5 outbox grants for `ct_api` (unchanged rows in `tests/db/test_grants.py`), and every existing migration test at the new head. Every new test is written red first and its red seen and recorded (repo test-first convention). Suites: `tests/domain/test_planning.py` (pure rules, DST and non-whole-hour zones), `tests/app/test_planning_commands.py` and `tests/app/test_planning_tick.py` (fake unit of work, frozen clock), `tests/http/test_planning_routes.py` and `tests/http/test_session_membership.py` (routes, 404 parity, caps), `tests/db/test_planning_*.py` (as `ct_api`, `ct_jobs`, `ct_readonly`, on the compose postgres; run by `--full`), plus the moved pins. Negative controls: the plan-lock idempotency guard removed (AC-X3 test red), the auto-plan marker check removed (AC-X3 test red), a member's sessions differing from the target at lock (AC-3.1 test red), each restored with `git checkout --` and its restore checked with `git diff --stat`.

Why it was not caught: N/A - new work, no earlier defect

## Falsifiable Verification

- Running the plan-lock step twice leaves one `week_locked` event, status `locked` and two outbox rows. Fails when: `test_plan_lock_step_is_idempotent` reports an event count of 2 or four outbox rows after the second run
- Running the auto-plan step twice leaves one `plan_auto_set` event per member and the same session rows, also when it placed nothing. Fails when: `test_auto_plan_step_is_idempotent` or `test_auto_plan_with_no_history_records_the_shortfall` reports a second event or a changed store snapshot
- At lock every member who planned or had a full previous week has exactly `weekly_target` sessions, and each member's `week()` shows the partner's sessions. Fails when: the AC-3.1 test asserts `len(sessions) == target` and gets another number, or the partner list is empty after lock
- A week locks at Sunday 20:00 in the pact's zone, not before. Fails when: the AC-3.2 test finds the week `locked` one second before `plan_lock_at` or still `planning` at it, on either DST week or in the non-whole-hour zone
- `plan_locked` is written for both members in the lock's transaction and never sent. Fails when: the outbox holds fewer than two `plan_locked` rows after lock, a row survives a rolled-back lock, or any `PushSender.send` is called in the suite
- A reschedule beyond the quota, after the slot started, or approved too late does not move the start. Fails when: a `tests/app/test_planning_commands.py` reschedule case returns 200 or `slot_start_at` differs from `resolve_reschedule(...)`
- A non-member cannot learn that a session exists. Fails when: `tests/http/test_session_membership.py` sees a 404 body for a non-member differing from the body for a random id, or any non-404 status
- The schema is installed by the non-superuser admin path. Fails when: `tests/db/test_migration_admin.py` reports a head other than `0005` or a planning table owned by another role
- The tick stays idle in compose and hosted. Fails when: `tests/test_composition.py` sees `build_planning_tick` create an engine without `COTRAINING_DATABASE_URL`, or the compose smoke's tick is unhealthy

## Bug Class and Guard

N/A - new work, not a bug fix: there is no defect class to count; the idempotency guard this slice adds is the AC-X3 test per step, required by the spec.

## Risks

- `ON CONFLICT` privilege behaves differently from the research's memory — Mitigation: Step 8.3 proves it on the database and the grant follows the result (D-9).
- Column names in 0002 and 0003 differ from research's list, breaking literal grants — Mitigation: Step 1.2's note: read the revisions first; `tests/db/test_grants.py` compares declared with actual.
- Moving head pins in five files the task did not name — Mitigation: they are in `services/api/` (owned); without the move `--full` fails; listed in Files.
- The `run_tick` signature change breaks `tests/test_tick.py`'s pins — Mitigation: Step 8.1 moves them first, red then green; `tests/test_entrypoints.py` runs unchanged as a regression.
- A planning query per beat on the 5-second tick — Mitigation: beta scale is two synthetic users; `due_weeks` reads only `planning` weeks of `active` pacts; cadence is Potential Next Research.
- AC-3.1 cannot hold for a first-week member who never plans (`auto_plan` invents no day) — Mitigation: D-10, raised to David at the plan gate; the shortfall is recorded, not hidden.
- Negative-control patch silently no-ops, or the restore restores the wrong content — Mitigation: Steps 10.2-10.3 require seeing the red and checking `git diff --stat` after restore.
- `--full` refuses because another `cotraining` compose project runs (the W6 sibling slices share the project name) — Mitigation: wait for it to finish; never `down -v` a stack this run did not start; record the wait in the changes log.
- `wp5-manual-checkin-api` (W7, or W6 beside this per change 8) will add columns to `planned_sessions` and extend `SessionView` — Mitigation: its revision follows 0005; this slice adds no check-in column or route, so their file sets overlap only at `planned_sessions` readers and must serialise (`editedFiles` lists them).

## Open Decisions (resolve before implementing)

All were taken unattended on the recommendation; David may override any at the plan gate.

- D-10. A pact's first week with a member who never plans locks with zero sessions and a recorded shortfall, so AC-3.1's "equal to their weekly target" does not hold for that member — Recommended: keep the W2 `auto_plan` rule (no invented day), lock anyway, record the shortfall in `week_plans` and the `plan_auto_set` payload, test the shortfall case separately. This is the one place where spec and rules disagree, so it is David's. Impact if deferred: a later rule change (default weekdays) is a domain module plus one test; no schema change.
- D-2. Which pushes this slice enqueues — Recommended: `plan_locked` to both at lock only; nothing for auto-plan or reschedule (no catalogue trigger), no `plan_not_set` (W16). Reads AC-3.3's "both partners are notified" as met by `plan_locked`. Impact if deferred: a new trigger later is a catalogue change and one enqueue call.
- D-1. Reschedule in scope — Recommended: in (request and respond, no tick step). Impact if deferred: one table and two routes move to a later slice.
- D-3. How a plan is replaced before lock — Recommended: `DELETE` the member's `planned` rows of an unlocked week and insert the new ones, granting `DELETE` on `planned_sessions` to `ct_api` only; a locked week refuses PUT. Impact if deferred: none; the alternative (a `withdrawn` status) is a CHECK value and one column grant.
- D-4. Sessions per day — Recommended: at most one per local day (UNIQUE `(pact_week_id, user_id, scheduled_day)`). Impact if deferred: dropping it is one constraint and one test.
- D-5. Lock with a member's count differing from the target — Recommended: lock never creates sessions; it refuses `plan_incomplete` without a `week_plans` row and `plan_mismatch` when counts disagree; a recorded auto shortfall does not block. Impact if deferred: none.
- D-6. Paused and ended pacts — Recommended: only `active` pacts are planned and locked; a PUT on another is `pact_not_active`. Impact if deferred: a pause's effect on a week's target is WP5's.
- D-7. Partner with no display name — Recommended: the fallback words "din makker" (da) and "your partner" (en), never an e-mail part or id; the wording is copy, flagged for David. Impact if deferred: copy change only.
- D-8. Unanswered reschedule requests — Recommended: never expire; they count toward the quota. Impact if deferred: an expiry step later needs its own AC-X3 test.
- D-9. `ct_jobs` `SELECT (dedupe_key)` on the outbox — Recommended: grant it, prove it on the database, drop it if not needed; W5 decision 6 is amended either way. Impact if deferred: none.
- D-11. Visibility before lock — Recommended: a member sees their own sessions and a `partner_planned` boolean before lock; both plans after. Impact if deferred: none.
- D-12. Reschedule only on a locked week's session (planner's addition) — Recommended: before lock a member changes their week by PUT; a reschedule request on an unlocked week is `week_not_locked`, which also keeps D-3's DELETE from ever meeting a `reschedule_requests` row. Impact if deferred: none.
- A1. Route shapes under `/v1` per BRIEF.md:273-274 and SPEC.md:322 — Recommended: as listed in Step 7.2.
- A3. The hosted tick gets no database login here — Recommended: planning steps run only with `COTRAINING_DATABASE_URL`; the `infra/` slice is David's.
- A4. `pact_members.weekly_target` is final once the pact is active — Recommended: read it at plan and lock; `week_plans.target` stores the value used.

## Out of Scope

- Any check-in route, and the check-in columns `started_at`, `ended_at`, `planned_minutes`, `is_rescue`, `reproof_count` — Reason: cotraining-D8, slice `wp5-manual-checkin-api` (W7).
- `plan_not_set` reminders at Sunday 12:00 and 18:00, and new push triggers — Reason: W16 `wp7-triggers-nudges` (`domain/push_copy.py:8-9`); D-2.
- Any push sender, camera, realtime or network I/O, any cloud call, any git remote or push — Reason: D6 bounds.
- `apps/` and `infra/`, including the hosted tick's database login — Reason: outside file ownership; the infra slice is David's.
- Week close, streak, rescue, and the session transitions `due`, `live`, `missed` — Reason: WP5 and W7.
- An expiry step for unanswered reschedules — Reason: D-8.
- The tick's cadence (5-second loop versus cron) — Reason: research Potential Next Research; not a beta concern.
- Any edit in the AgentFabrikken platform repository — Reason: STAGE-INPUT `task`.
