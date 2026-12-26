<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp3-planning-api | agent: implement:wp3-planning-api -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp3-planning-api | agent: implement:wp3-planning-api -->
# Changes: wp3-planning-api (CoTraining W6: the planning API)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp3-planning-api-plan.md`
**Research:** `.rpi-tracking/research/2026-12-26/wp3-planning-api-research.md`
**Implementation date:** 2026-12-26
**Cadence:** run-to-handoff (unattended: no pause-per-phase was asked for)
**Repository:** external `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp3-planning-api`, branch `run/wp3-planning-api`, base `main` 4f58fa1. Its rules (`CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`, `docs/DECISIONS.md`) were read first; every command below ran from the worktree root. Nothing in the AgentFabrikken platform repository was edited.

Unattended run: nobody could be asked, so the plan's open decisions were taken on their recommendations (they are the W6 decisions in `docs/DECISIONS.md`), and the `Agent` tool is not available to this role, so all work ran in this context. fabrik-data ran because the slice changes the schema (revision 0005): its migration notes are under "Migration (fabrik-data)" below, because its usual deliverables (`ARCHITECTURE.md` ERD, `delivery/<slug>/MIGRATION-PLAN.md`) live in the platform repository, which this stage must not edit.

## Summary

The WP3 planning backend: revision 0005 with four planning tables (`pact_weeks`, `week_plans`, `planned_sessions`, `reschedule_requests`) and their grants, including the `ct_jobs` grants the tick needs; a pure `cotraining.domain.planning` (plan validation, the planning window, a pact's weeks and the tick's due weeks); `cotraining.app.planning` with `PlanningService` (plan, view, a session by id, reschedule request and answer) and `PlanningTick` (the auto-plan and plan-lock steps, both idempotent per AC-X3, the lock enqueuing `plan_locked` to both members in its own transaction through the landed outbox, nothing sent); `SqlPlanningStore`; six `/v1` routes with `require_session_member`; the tick's beat loop (auto-plan, lock, drain) wired through `composition.build_planning_tick`, which stays off without `COTRAINING_DATABASE_URL`; three settings keys (83); `services/api/AGENTS.md`, the `W6 decisions (slice wp3-planning-api, 2026-12-26)` section and the regenerated contract. A planned session is addressable by id (`GET /v1/sessions/{session_id}`) for cotraining-D8's manual check-in; no check-in route or column is built. `node scripts/check.mjs --full` exits 0 with the slice staged (`all 20 steps ok`) on its second run; the first run failed one load-dependent mobile screen test outside this slice, green alone and on the rerun (Validation, Phase 10). The three negative controls failed as expected and were restored.

## Changes

### Added

- `services/api/alembic/versions/0005_planning.py` — revision 0005: the four tables with their CHECKs, keys and index, literal grants, the guarded schema-CREATE grant around the owner changes (0001 to 0004's non-superuser admin pattern), and a downgrade that revokes the `ct_jobs` grants on older tables and drops the four tables
- `services/api/cotraining/domain/planning.py` — pure: `SlotInput`, `PlanRefusal`, `validate_plan`, `planning_open`, `week_bounds`, `week_in_pact`, `current_week_start`, `due_week_starts`, `scheduled_day`
- `services/api/cotraining/app/planning/__init__.py` — the package docstring (as `app/pact/__init__.py`)
- `services/api/cotraining/app/planning/model.py` — `PlanningCode`, `PlanningConflict`, `PlanningNotFound`, `WeekView`, `MemberPlanView`, `SessionView`, `RescheduleView`
- `services/api/cotraining/app/planning/commands.py` — `PlanningService` (`week`, `current_week`, `session`, `can_see_session`, `put_plan`, `request_reschedule`, `respond_reschedule`) and the shared `open_week`, `planning_event`, `zone`
- `services/api/cotraining/app/planning/tick.py` — `PlanningTick` (`auto_plan_due`, `lock_due`) and `PARTNER_FALLBACK`
- `services/api/cotraining/adapters/db/planning.py` — `SqlPlanningStore` on the unit's connection (`lock_week` is `SELECT ... FOR UPDATE` on `pact_weeks`)
- `services/api/cotraining/http/planning.py` — the six routes and their request and response models
- `services/api/tests/domain/test_planning.py` — the pure rules in Europe/Copenhagen on both 2026 DST weeks and in Asia/Kolkata (rule zones)
- `services/api/tests/app/planning_support.py` — `PlanningWorld` (on `PactWorld`), `Pair`, `slots`, `planned`, `locked`
- `services/api/tests/app/test_planning_commands.py` — 32 cases: plan, replace, every plan refusal, view before and after lock, current week, a session by id, reschedule request, quota, answer, late approval, rules
- `services/api/tests/app/test_planning_tick.py` — 17 cases: the two AC-X3 tests, the AC-3.1 test, AC-3.2 (two zones by three weeks), the late tick, D-5, D-6, D-7, D-10, AC-3.3 outbox rows
- `services/api/tests/http/test_planning_routes.py` — bodies, 409 codes, 422 caps, no check-in route
- `services/api/tests/http/test_session_membership.py` — the `{session_id}` enumeration, its 404 parity and its negative control
- `services/api/tests/db/test_planning_migration.py` — 0005's tables, owner, constraints, role reach and downgrade to 0004
- `services/api/tests/db/test_planning_store.py` — `SqlPlanningStore` as `ct_api` and `ct_jobs`
- `services/api/tests/db/test_planning_events.py` — one event per command on the database, the tick steps' AC-X3 twins as `ct_jobs`, the dedupe key as `ct_jobs`, and the D-9 probe

### Modified

- `services/api/cotraining/adapters/db/grants.py` — entries for the four tables; `ct_jobs` column SELECTs on `pacts`, `pact_members`, `users`; `ct_jobs` INSERT and `SELECT (dedupe_key)` on `notification_outbox`; docstring
- `services/api/cotraining/adapters/db/uow.py` — `SqlUnitOfWork.planning`
- `services/api/cotraining/adapters/db/config.py` — `database_configured()` (presence of `COTRAINING_DATABASE_URL` only)
- `services/api/cotraining/app/ports.py` — `UnitOfWork.planning`; `PlanningStore` and its records (`PlanningPact`, `PlanningMember`, `PactWeekRecord`, `WeekPlanRecord`, `PlannedSessionRecord`, `RescheduleRecord`); `PushRecipient`
- `services/api/cotraining/app/events.py` — `_HandlerView.planning`
- `services/api/cotraining/app/outbox.py` — `enqueue_push(recipient: PushRecipient)` (was `UserRecord`) and the module docstring now names `plan_locked` as the first enqueuer
- `services/api/cotraining/composition.py` — `Container.planning`; `build_planning_tick`
- `services/api/cotraining/jobs/tick.py` — `beat_loop` (auto-plan, lock, drain, heartbeat) replaces `drain_loop`; `run_tick(settings, drainer, planner)`; `PLANNING_OFF`; `main` passes `build_planning_tick(DEFAULTS)`
- `services/api/cotraining/http/__init__.py` — includes the planning router; docstring
- `services/api/cotraining/http/deps.py` — `require_session_member`, `SessionMember`
- `services/api/cotraining/http/fields.py` — `SlotLabel`, `SlotTag`
- `services/api/cotraining/settings.py` — `plan_label_max_chars` 80, `plan_tags_max` 5, `plan_tag_max_chars` 32
- `services/api/tests/fakes.py` — `InMemoryPlanningStore`, `PlanningTables`; `FakeUnitOfWork.planning` with snapshot and restore
- `services/api/tests/test_settings.py` — three `EXPECTED` rows; count 80 to 83 and its comment
- `services/api/tests/test_tick.py` — the new signatures (`beat_loop`, `run_tick(settings, drainer, planner)`, `main`), the planner-only beat, a failed planning step, run_tick with a planner, `build_planning_tick` with and without a database URL
- `services/api/tests/test_composition.py` — `Container.planning` is a `PlanningService`
- `services/api/tests/http/conftest.py` — `container_for` wires `planning`
- `services/api/tests/http/test_pact_membership.py` — `MEMBER_ROUTES` gains the three week routes
- `services/api/tests/db/test_migration_admin.py` — head pin `0005` (two places), `PLANNING_TABLES` used in the owner and drop checks, the `0005-without-schema-create` case, "0001 to 0005" comments
- `services/api/tests/db/test_migration.py`, `test_identity_migration.py`, `test_pact_migration.py`, `test_outbox_migration.py` — head pin `0005`
- `services/api/tests/db/test_outbox_migration.py` — the two `ct_jobs` refusals that 0005 lifts (INSERT, `SELECT dedupe_key`) moved to `test_at_0004_ct_jobs_neither_inserts_nor_reads_the_key`, which upgrades to 0004 only
- `services/api/AGENTS.md` — overview, boundaries (`app.planning`, `require_session_member`, the tick's beat loop, `SqlPlanningStore`, "0001 to 0005"), and a "Planning" convention bullet
- `docs/DECISIONS.md` — new section `## W6 decisions (slice wp3-planning-api, 2026-12-26)`, 14 decisions, before `## David's decisions`
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated by `npm run generate -w @cotraining/contracts`, never hand-edited

### Removed

- None.

## Validation

### Phase 0: Install and characterise

- `uv sync --project services/api` — pass
- `npm ci` — pass
- `node scripts/check.mjs --fast` on the untouched tree — pass: `check: all 18 steps ok (--fast)`; pytest `1349 passed, 153 skipped` (the 153 database tests skip without Postgres); mobile `51 suites, 670 tests passed`
- Database baseline on a private loopback Postgres (see "Additional or Deviating Changes"): `COTRAINING_TEST_DB_PORT=4791 COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db -q` — pass, 153 tests

### Phase 1: Schema (revision 0005) and grants

- Red: `pytest tests/db/test_planning_migration.py tests/db/test_migration_admin.py tests/db/test_migration.py tests/db/test_outbox_migration.py` — 14 failed (no revision 0005: the nine new migration tests, the admin full run and its `0005-without-schema-create` case, the moved head pins)
- Green after 0005 and `grants.py`: `pytest tests/db -q` (private Postgres, `COTRAINING_REQUIRE_DB=1`) — pass, 164 tests, `tests/db/test_grants.py` included (declared matrix equals the catalogs)

### Phase 2: Settings keys

- Red: `pytest tests/test_settings.py` — 3 failed (`plan_label_max_chars`, `plan_tag_max_chars`, `plan_tags_max` missing) and the count
- Green: `pytest tests/test_settings.py` — 16 passed; `python -m tools.scan` — clean

### Phase 3: Domain additions

- Red: `pytest tests/domain/test_planning.py` — collection error (module `cotraining.domain.planning` missing)
- Green: `pytest tests/domain -q` — pass; `python -m tools.scan` — clean; `ruff check` — clean

### Phase 4: Ports, fakes and the database store

- `mypy` before the SQL store — 20 errors, all "`SqlUnitOfWork` is missing protocol member `planning`" (the expected red of the port change)
- Red: `pytest tests/db/test_planning_store.py` — 6 failed (`SqlUnitOfWork` has no `planning`)
- Green: `pytest tests/db -q` — pass, 170 tests; `mypy` — no issues; `ruff check` — clean

### Phase 5: Planning service

- Red: `pytest tests/app/test_planning_commands.py` — collection error (`cotraining.app.planning` missing)
- Green (with Phase 6, the reschedule cases lock a week through the tick): `pytest tests/app/test_planning_commands.py tests/app/test_planning_tick.py -q` — 49 passed (32 + 17)

### Phase 6: Tick steps

- Red: `pytest tests/app/test_planning_tick.py` — collection error (`cotraining.app.planning.tick` missing)
- Green: as Phase 5; `mypy`, `ruff check`, `tools.scan` — clean

### Phase 7: HTTP routes

- Red: `pytest tests/http -q` — collection error (`require_session_member` missing)
- Green: `pytest tests/http tests/test_openapi_auth.py tests/test_openapi.py tests/test_composition.py -q` — pass (`test_openapi_auth.py` unchanged: every new route answers 401 before the body)

### Phase 8: Composition, tick wiring and database twins

- Red: `pytest tests/test_tick.py` — 11 failed (`beat_loop`, the three-argument `run_tick`, `PLANNING_OFF`, `build_planning_tick` missing)
- Green: `pytest tests/test_tick.py tests/test_entrypoints.py tests/test_composition.py -q` — 27 passed (`tests/test_entrypoints.py` unchanged, as a regression); one pinned line list (`test_with_a_drainer_run_tick_runs_the_drain_loop`) gained `tick.PLANNING_OFF` first, since a drainer-only tick now also says its planning is off
- `pytest tests/db/test_planning_events.py` (private Postgres) — 5 passed. D-9 outcome: with `SELECT (dedupe_key)` revoked from `ct_jobs` in the test's own database, its `INSERT ... ON CONFLICT (dedupe_key)` is refused with SQLSTATE 42501, so the grant is needed and stays (`test_the_conflict_column_needs_select_for_ct_jobs`)

### Phase 9: Docs and the generated contract

- `npm run generate -w @cotraining/contracts` — pass; `npm run check -w @cotraining/contracts` — `committed client is current and type-checks`; `openapi.json` holds the six paths
- `grep -n "^## W6 decisions (slice wp3-planning-api, 2026-12-26)$" docs/DECISIONS.md` — line 447

### Phase 10: Project-wide validation

- Staged: `git -C C:/dev/af-wt/wp3-planning-api add services/api packages/contracts docs/DECISIONS.md` (44 files; not committed)
- `uv run --directory services/api ruff format --check` — pass (169 files)
- `uv run --directory services/api ruff check` — pass
- `uv run --directory services/api mypy` — pass (162 source files)
- `uv run --directory services/api python -m tools.scan` — clean
- `COTRAINING_TEST_DB_PORT=4791 COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest -o addopts="" -q` — `1633 passed` (baseline 1349 + 153 database tests; 131 new)
- `node scripts/check.mjs --full` (run 1) — fail, 1 of 20 steps: `mobile test`, one case, `apps/mobile/features/pact/InviteEntryScreen.test.tsx` "shows a skeleton while the pact is loading, and an error with Retry when it cannot load" (`Unable to find an element with accessibility label: Indlæser`, the file taking 14.9 s; every other step green, pytest `1633 passed`). No file of this slice is under `apps/`, and the contract change is additive. Rerun alone: `npm test -w @cotraining/mobile` — `670 passed`; that file alone — `15 passed`. A load-dependent wait, the class the repo already records (wp8-shared-components review RT27, wp2-mobile-invite-terms-today review RT12); this test's case is not on record yet: a first case, for a fix slice under `apps/mobile` if it recurs.
- `node scripts/check.mjs --full` (run 2, the slice still staged, nothing changed between runs) — **pass**: `check: all 20 steps ok (--full)`, exit 0 (pytest `1633 passed` with `COTRAINING_REQUIRE_DB=1`, mobile `670 passed`, compose smoke: six services healthy, `GET /health` 200, then `down -v`)

Negative controls (scripted, each patch refused if it would change nothing; restore with `git checkout --` from the staged index, each restore checked with `git diff --stat`, empty after every one):

- **AC-X3, plan-lock** — removed the `status = planning` candidate filter in `lock_due`, let `decide_lock`'s `ALREADY_LOCKED` through and ignored the week machine's refusal: `pytest tests/app/test_planning_tick.py -k plan_lock_step_is_idempotent` — **failed**, `assert 1 == 0` on the second `lock_due()` (the second run locked again). Restored: `1 passed`.
- **AC-3.1** — the auto-plan inserted one session fewer than it recorded (`plan.slots[:-1]`) and the lock's `plan_mismatch` check was removed: `-k each_members_sessions_equal_their_target` — **failed**, `assert 1 == 2` (B locked with 1 session against a weekly target of 2). Restored: `1 passed`.
- **AC-X3, auto-plan** (the plan's extra control) — removed the `already_planned` re-check and the `planned` candidate filter, and let a repeated auto-plan overwrite the marker: `-k "auto_plan_step_is_idempotent or auto_plan_with_no_history"` — **both failed**: `assert 4 == 1` (repeat auto-plans of members who had planned, which also overwrote A's first-week marker so that week never locked) and `assert 2 == 1` (a second `plan_auto_set` for an empty auto-plan). Restored: `17 passed`.

### Manual verification (pending human)

- The W6 decisions read correctly, and the D-7 fallback words "din makker" / "your partner" are acceptable copy — How to verify: David reads `docs/DECISIONS.md` "W6 decisions (slice wp3-planning-api, 2026-12-26)", decisions 8 and 10 in particular — Status: **pending human verification**
- The hosted tick does not lock any week until an `infra/` slice gives it the `ct_jobs` login and `COTRAINING_DATABASE_URL` — How to verify: David reads W6 decision 14 and schedules the infra slice — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `uv sync`, `npm ci` |
| Step 0.2 | `[x]` | baseline green, counts above |
| Step 1.1 | `[x]` | `tests/db/test_planning_migration.py`; five head-pin files; `test_migration_admin.py` table list, case and comments; red recorded |
| Step 1.2 | `[x]` | `alembic/versions/0005_planning.py`; column names checked against 0002, 0003 and `adapters/db/outbox.py` (no difference from research) |
| Step 1.3 | `[x]` | `adapters/db/grants.py`; `test_grants.py` green unchanged |
| Step 2.1 | `[x]` | `tests/test_settings.py`, red recorded |
| Step 2.2 | `[x]` | `cotraining/settings.py`; no literal collision |
| Step 3.1 | `[x]` | `tests/domain/test_planning.py`, red recorded |
| Step 3.2 | `[x]` | `cotraining/domain/planning.py` (names differ slightly: see deviations) |
| Step 4.1 | `[x]` | `app/ports.py`, `app/events.py` (store method set differs: see deviations) |
| Step 4.2 | `[x]` | `tests/fakes.py`; rollback proven by `test_a_handler_that_fails_leaves_no_planning_row` |
| Step 4.3 | `[x]` | `tests/db/test_planning_store.py`, red recorded |
| Step 4.4 | `[x]` | `adapters/db/planning.py`, `adapters/db/uow.py` |
| Step 5.1 | `[x]` | `tests/app/planning_support.py`, `tests/app/test_planning_commands.py`, red recorded |
| Step 5.2 | `[x]` | `app/planning/model.py`, `commands.py`, `__init__.py` |
| Step 6.1 | `[x]` | `tests/app/test_planning_tick.py`, red recorded |
| Step 6.2 | `[x]` | `app/planning/tick.py` |
| Step 6.3 | `[x]` | `PARTNER_FALLBACK` in `app/planning/tick.py`; flagged as W6 decision 10 |
| Step 7.1 | `[x]` | `tests/http/test_planning_routes.py`, `test_session_membership.py`, `MEMBER_ROUTES`; red recorded |
| Step 7.2 | `[x]` | `http/fields.py`, `http/deps.py`, `http/planning.py`, `http/__init__.py`, `composition.py` (`Container.planning`) |
| Step 8.1 | `[x]` | `tests/test_tick.py`, `tests/test_composition.py`; red recorded |
| Step 8.2 | `[x]` | `composition.build_planning_tick`, `adapters/db/config.database_configured`, `jobs/tick.py` |
| Step 8.3 | `[x]` | `tests/db/test_planning_events.py`; D-9 outcome: the grant is needed |
| Step 9.1 | `[x]` | `services/api/AGENTS.md`; `app/outbox.py` docstring |
| Step 9.2 | `[x]` | `docs/DECISIONS.md` W6 section |
| Step 9.3 | `[x]` | `packages/contracts` regenerated, stale check green |
| Step 10.1 | `[x]` | see Phase 10 |
| Step 10.2 | `[x]` | negative control 1 red, restored |
| Step 10.3 | `[x]` | negative control 2 red, restored; the auto-plan control red, restored |
| Step 10.4 | `[x]` | minor lint and type fixes inline (line lengths, two unused `type: ignore`, a test helper's keyword typing) |
| Step 10.5 | `[x]` | nothing beyond minor arose |

## Additional or Deviating Changes

- **Week rows are created inside the command that first needs them, not by an event-less tick step.**
  - Reason: the plan's `ensure_due_weeks()` wrote rows with no event, an exception to "every state change runs through `run_command`". Creating the row inside `put_plan`, the auto-plan or the lock command (insert on conflict do nothing, then lock) needs no exception: it commits with that command's event or rolls back with its refusal. Reads never create a row. Recorded as W6 decision 3.
  - Trace: Step 6.2 (`ensure_due_weeks`), Step 4.1 (`ensure_week`).
- **Commands lock the week's row, not the pact's (`PlanningStore.lock_week`, not `lock_pact`).**
  - Reason: `SELECT ... FOR UPDATE` needs an UPDATE privilege on the table; `ct_jobs` has none on `pacts` (and should not), so the tick could not lock a pact row. Probed on the private PostgreSQL 16 as `ct_jobs`: `SELECT id FROM pacts FOR UPDATE` refused, `SELECT id FROM pact_weeks FOR UPDATE` allowed. Plan, auto-plan and lock of one week serialise on its `pact_weeks` row. W6 decision 11.
  - Trace: Steps 4.1, 4.4, 5.2, 6.2.
- **Store method set**: `pact`, `active_pacts`, `ensure_week`, `lock_week`, `week`, `get_week`, `set_week_status`, `week_plans`, `insert_week_plan`, `update_week_plan`, `sessions`, `insert_session`, `delete_sessions`, `session`, `move_session`, `reschedules`, `insert_reschedule`, `answer_reschedule`. The plan's `due_weeks(now)`, `members_without_plan`, `previous_week` and `reschedules_counted` were folded into `active_pacts` plus the pure `due_week_starts`, `week_plans`, `week(pact_id, week_start - 1 week)` and a count over `reschedules`; `lock_pact` became `lock_week` (above). The Step 4.3 case "`due_weeks` returns only planning weeks of active pacts" is `test_active_pacts_lists_only_active_ones` plus the tick's status filter (tested at fake level).
  - Trace: Steps 4.1, 4.3.
- **Domain names**: `planning_window` is `planning_open`; added `week_bounds`, `week_in_pact` and `current_week_start` (the PUT's and GET's "is this a week of the pact" and the current-week read). `validate_plan` keeps the plan's signature.
  - Trace: Step 3.2.
- **`enqueue_push` takes a `PushRecipient` protocol** (`id`, `timezone`) instead of a `UserRecord`.
  - Reason: the tick reads members as `ct_jobs`, which may not read `users.email`; building a `UserRecord` with a made-up e-mail and `created_at` would be a false record. `UserRecord` still satisfies the protocol, so no caller changed. The plan named only a docstring change in `app/outbox.py`; this is one type annotation more.
  - Trace: Step 6.2, Adjacent Code.
- **`plan_locked`'s due instant is the lock instant `now`, not `week.locks_at`.** They are equal on an on-time tick; on a late tick (for example Monday 09:00) quiet hours are then judged at the time the lock really happened.
  - Trace: Step 6.2.
- **Reschedule refinements**: one open request per session (`reschedule_pending`); a new start on a day the member already trains is refused `two_on_one_day` at request and at approval (D-4's constraint would otherwise fail the approval); `rescheduled_from` keeps the first original start; only the session's owner requests (`not_session_owner`) and only the partner answers (`not_partner`). W6 decisions 7 and 12.
  - Trace: Step 5.2.
- **Visibility of a session by id**: the partner's session of an unlocked week answers 404 like a missing one (D-11 applied to `GET /v1/sessions/{session_id}`), through `PlanningService.can_see_session`, which `require_session_member` calls (the plan named `session_pact`).
  - Trace: Step 7.2.
- **No separate `(pact_week_id, user_id)` index on `planned_sessions`**: the unique index `(pact_week_id, user_id, scheduled_day)` already serves that prefix.
  - Trace: Step 1.2.
- **`tests/db/test_outbox_migration.py` changed beyond its head pin**: two of its `ct_jobs` refusals (INSERT, `SELECT dedupe_key`) are exactly the grants 0005 adds, so they moved to a new case that upgrades to 0004 only; at head, `tests/db/test_planning_migration.py` and `test_grants.py` cover the new state.
  - Trace: Step 1.1 (head pins), D-9.
- **`tests/test_tick.py`**: `drain_loop` was renamed `beat_loop` (keyword `drainer`, `planner`), so its two direct calls changed with it; the `run_tick` line list of the drainer-only case gained `PLANNING_OFF`.
  - Trace: Step 8.1.
- **Added test cases beyond the plan's list**: `test_auto_plan_does_not_run_before_the_lock`, `test_a_session_no_longer_planned_is_not_rescheduled`, `test_a_pending_pact_has_no_current_week`, `test_no_check_in_route_exists_yet`, `test_the_partner_does_not_see_a_session_before_the_lock`, `test_a_database_url_builds_a_planner_on_its_engine`, and the auto-plan negative control (Step 10.3 already named it).
  - Trace: Steps 5.1, 6.1, 7.1, 8.1.
- **Outbox convention**: `services/api/AGENTS.md` asks a new enqueuing trigger for a fake test in `tests/app/test_outbox.py` and a database twin as `ct_api` in `tests/db/test_outbox_store.py`. `plan_locked` is enqueued by the tick as `ct_jobs`, so its fake test is `tests/app/test_planning_tick.py::test_plan_locked_is_queued_for_both_with_its_dedupe_key` and its twin `tests/db/test_planning_events.py` (`test_tick_steps_as_ct_jobs_are_idempotent`, `test_ct_jobs_enqueues_once_per_key`); the new "Planning" bullet in `AGENTS.md` names them.
  - Trace: Step 8.3.
- **A private Postgres for iteration**: the database tests were iterated against a throwaway `postgres:16.16` container `ct-wp3-planning-pg` on `127.0.0.1:4791` (`COTRAINING_TEST_DB_PORT=4791`, the repository placeholder password), not the compose project `cotraining` on 4711, so this slice never held the project name or port that its W6 siblings' `check.mjs --full` need. Loopback only, synthetic data only; removed at the end of the stage (see Release Summary). `check.mjs --full` itself used the compose project as designed.
  - Trace: Steps 1.1, 4.3, 8.3 (validation commands).

## Migration (fabrik-data)

- **Shape**: expand only. Four new tables and grants; no column of 0001 to 0004 changes; no backfill (no existing data maps to a plan). Data model: `pacts 1 --< pact_weeks 1 --< week_plans >-- 1 users`, `pact_weeks 1 --< planned_sessions >-- 1 users`, `planned_sessions 1 --< reschedule_requests >-- users (requested_by, responded_by)`. Business rules enforced by constraints, not only code: a week starts on a Monday (`ck_pact_weeks_monday`), one week row per pact and Monday (`uq_pact_weeks_pact_week`), `locked_at` set exactly when not `planning` (`ck_pact_weeks_locked`), one plan per member and week (PK), `0 <= placed <= target` (`ck_week_plans_placed`), one session per member and local day (`uq_planned_sessions_day`), known statuses (CHECKs), an answer names who and when (`ck_reschedule_requests_answered`).
- **Reversal**: `alembic downgrade 0004` revokes `ct_jobs`'s column grants on `pacts`, `pact_members`, `users` and `notification_outbox` and drops the four tables; proven by `test_downgrade_to_0004_drops_the_planning_tables_and_the_jobs_grants` (0004's rows untouched, re-upgrade to 0005) and by `test_migration_admin.py`'s full `downgrade base` as the non-superuser admin. A downgrade loses the planning rows; before any hosted apply that is only synthetic beta data.
- **Window**: none needed (new tables only, no lock on existing tables beyond the grant statements). Never auto-applied: the hosted `alembic upgrade head` is David's, as for 0001 to 0004.
- **Reconciliation**: nothing to reconcile on apply (no data moves). After apply: `SELECT version_num FROM alembic_version` = `0005`; the four tables owned by `ct_owner`; `has_schema_privilege('ct_owner', 'public', 'CREATE')` false (the admin test asserts all three). Ongoing quality gates the constraints already hold: no orphan keys (FKs), no duplicate natural keys (the unique keys), no null in required fields (NOT NULL).
- **Personal data, for fabrik-privacy**: `planned_sessions.label` and `tags` are free text a member types (the BRIEF's `type_text`, BRIEF:241, so not a new category under AC-X12); `planned_sessions.slot_start_at` and `scheduled_day` say when a named person trains. `ct_readonly` cannot read `label` or `tags`; events never carry them. `plan_locked` push bodies carry the partner's display name, as W5 decision 10 already recorded for the outbox. Erasure of planning rows (`ct_erasure`) is not built: the erasure slice adds it.

## Blockers

None.

## Release Summary

44 files staged (17 added, 27 modified; about 6,200 lines added, 74 removed), not committed: the main session owns the commit. Operator notes:

- **Migration 0005** must be applied before an API built from this slice serves the planning routes (`alembic upgrade head`; hosted it is David's, never automatic). It is expand only and reversible (`alembic downgrade 0004`).
- **The tick plans only with a database.** Without `COTRAINING_DATABASE_URL` the tick logs `tick: planning steps off: no database configured` and stays the idle heartbeat (compose and hosted today). Hosted, no week locks and nobody is auto-planned until an `infra/` slice gives the tick job the `ct_jobs` login and `COTRAINING_DATABASE_URL` (David's; W6 decision 14).
- **Nothing is sent.** The lock queues `plan_locked` for both members; no `PushSender` exists before the WP4 gate (D6).
- **David's decisions to confirm**: W6 decision 8 (week 1 without history locks with a shortfall, so AC-3.1 holds except for that case) and decision 10 (the fallback words "din makker" / "your partner").
- **For W7's `wp5-manual-checkin-api`**: start and end a session by `GET /v1/sessions/{session_id}`'s id; add its columns in a revision after 0005 and extend `SessionView`; it overlaps this slice at `planned_sessions` readers, so the two serialise.
- The throwaway container `ct-wp3-planning-pg` (loopback 4791) was removed at the end of the stage.
