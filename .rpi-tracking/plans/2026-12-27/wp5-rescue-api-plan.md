<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: plan:wp5-rescue-api -->
# Implementation Plan: wp5-rescue-api (rescue on the manual path, AC-5.6 to AC-5.8)

**Research:** `.rpi-tracking/research/2026-12-27/wp5-rescue-api-research.md`
**Date:** 2026-12-27
**Task kind:** new - nothing implements the rescue claim; the domain pieces (`Rescue`, `rescue_deadline`, `rescue_available`, `week_close`) exist and the app layer does not use them (STAGE-INPUT `taskKind`, research §Start Gates)
Recurrence verdict: DOWN - the class "a week-close or rescue rule that holds in the pure domain but breaks in the wired services" goes down because AC-5.7 integration property tests over random event sequences replay every command and tick step through the real services, twice, on every check run

Repository: CoTraining worktree `C:/dev/af-wt/wp5-rescue-api` (branch `run/wp5-rescue-api`, base 58b2d7a). Every path below is relative to it; `S/` is `services/api/`. Commands come from the repo's `CLAUDE.md` (`uv sync --project services/api`, `npm ci`, `node scripts/check.mjs --full`). The platform record (`delivery/cotraining/SPEC.md`, decisions, THREAT-MODEL) is read only. Run unattended: every open decision below is taken on its recommendation and recorded in the slice's DECISIONS section; David may override any of them. No Agent tool was available to this planner; all investigation was done in this context.

Planner checks of the research (re-read at 58b2d7a): `S/cotraining/app/checkin/tick.py:372-395` (tally of `verified` only, `rescue_deadlines=()`), `S/cotraining/app/checkin/commands.py:290-428` (the two member sites that write `session_missed`), `S/cotraining/domain/planned_session.py:418-427` (`_rescue`), `S/cotraining/domain/week_close.py:34-38, 41-62, 98-124`, `S/alembic/versions/0005_planning.py:80-94` and `0006_checkin.py:1-34, 184-202` all match the research. One correction: the head pin `"0006"` sits in **nine** test files, not two (see §Context), all of which move to `"0007"`.

## Overview

Add the partner's rescue of a missed session on the manual check-in path (AC-5.6): an outbox offer at every miss, a claim that creates a rescue session (`planned_sessions.rescue_of`, revision 0007) which then runs through the landed start, end, approve, dispute and tick paths, a week close that waits for open rescue windows and counts verified plus rescued per member, and AC-5.7 integration property tests over random event sequences.

## Objectives

### User Requirements

- "when a planned session becomes missed the partner gets a rescue offer (outbox, nothing sent, D6)" — Source: STAGE-INPUT task
- "at most rescues_per_week rescues per pact per week, each within rescue_window_hours" — Source: STAGE-INPUT task; SPEC AC-5.6
- "a rescue is its own manual session (start, end, submit, partner verify, as wp5-manual-checkin-api built it)" — Source: STAGE-INPUT task; cotraining-D8
- "a rescue landing after Sunday 23:59 still counts for its week, and week close waits for the rescue window" — Source: STAGE-INPUT task
- "Extend week close so a week succeeds only if every member's verified plus rescued count meets target" — Source: STAGE-INPUT task; AC-5.7
- "add the AC-5.7 property-based tests over random event sequences at the integration level (week success rule, at most one rescue per week, every job step idempotent when run twice, streak +1 or 0, forfeit entries AC-5.8)" — Source: STAGE-INPUT task
- "Tick steps idempotent per AC-X3" — Source: STAGE-INPUT task
- "A new alembic revision only if the schema changes, following the non-superuser admin pattern, with test_migration_admin.py's head pin moved" — Source: STAGE-INPUT task
- "Regenerate packages/contracts" — Source: STAGE-INPUT task
- File ownership: `services/api/`, `packages/contracts` (generated), a new `W7 decisions (slice wp5-rescue-api, 2026-12-27)` section in `docs/DECISIONS.md`; never `apps/` or `infra/` — Source: STAGE-INPUT task
- Bounds (D6): synthetic only (`example.test`), no secrets, no cloud, no git remote, no push, camera, media, realtime or network I/O — Source: STAGE-INPUT task
- Verification: `node scripts/check.mjs --full` exits 0 with the slice staged; negative controls (two rescues in one week fail the property test; week close before the window ends fails its test), restored with `git checkout --` — Source: STAGE-INPUT task

### Derived Objectives

- A rescue is a `planned_sessions` row with `rescue_of` = the missed session's id, so every landed route and tick step reaches it by id unchanged — Derived from: research §Selected Approach, SPEC.md:181 and :325
- `PlanningStore.sessions()` excludes rescue rows, so planning (auto-plan copy, lock count, week view, day-taken checks) never counts a rescue as a planned slot — Derived from: research §Design 2
- The original flips `missed -> rescued` through the landed machine in the same command that verifies its rescue, judged at the claim instant — Derived from: research §Design 5, §Alternatives C
- The claim consumes the week's allowance whatever then happens to the rescue session — Derived from: research §Open Decisions (consume), THREAT-MODEL T21
- The `rescue_of` response field is optional in the contract, so mobile fixtures that build a session without it (apps/ is not this slice's) still typecheck — Derived from: W7a union review F-C1 (58b2d7a commit subject: wp3-mobile-plan fixtures lacked the wp5 contract's check-in fields)
- No new settings key: `rescues_per_week` 1 and `rescue_window_hours` 24 exist (`S/cotraining/settings.py:59-60`); `S/tests/test_settings.py` stays at 85 — Derived from: research §Scope assumption 2

## Root Cause and Fix

N/A - new work (task kind `new`): AC-5.6 was deferred by W7 decision 10 (`tick.py:25-26`), not broken.

## Context

### Files this plan touches

Schema and store:

- `S/alembic/versions/0007_rescue.py` — add: revision 0007 (column `rescue_of`, CHECK, partial unique indexes, `ct_readonly` column grant, guarded downgrade)
- `S/cotraining/adapters/db/grants.py` — modify: `planned_sessions` READONLY list gains `rescue_of` (`:271` block)
- `S/cotraining/app/ports.py` — modify: `PlannedSessionRecord.rescue_of` (`:526-555`), `PlanningStore.sessions` docstring and new `rescue_sessions` (`:621-627`)
- `S/cotraining/adapters/db/planning.py` — modify: `_SESSION_COLUMNS`, `_SESSION_INSERT_COLUMNS`, `_INSERT_SESSION` params (`:112-145`), `_SESSIONS` (`:125-128`, `rescue_of IS NULL`), `_OPEN_SESSIONS` (`:180-192`, add `s.rescue_of`), `_session()` row mapper (`:~270-300`), new `_RESCUE_SESSIONS` + `rescue_sessions()`
- `S/tests/fakes.py` — modify: `InMemoryPlanningStore.sessions` (`:420-430`, skip rescue rows), new `rescue_sessions`, `uq_planned_sessions_day` rule at `:436-439` and `:466-472` (non-rescue rows only), new `uq_planned_sessions_rescue` rule in `insert_session`

Domain (new module):

- `S/cotraining/domain/rescue.py` — add: `rescue_tallies`, `open_rescue_deadlines`
- `S/tests/domain/test_rescue.py` — add: unit tests of the module

App:

- `S/cotraining/app/checkin/rescue.py` — add: the rescue rules over records (no import of `commands.py`): `RESCUE_CLAIMED`, `rescue_left`, `offer_recipient`, `claim_refusal`, `rescue_record`, `rescued_state`, `week_rescue_counts`
- `S/cotraining/app/checkin/model.py` — modify: `CheckInCode` gains `OWNER_CANNOT_RESCUE`, `ALREADY_RESCUED`, `NOT_RESCUABLE`
- `S/cotraining/app/checkin/commands.py` — modify: new `CheckInService.rescue`, new helper `offer_rescue` beside `push`, new helper `apply_rescue` (flip the original), the offer in `end` (`:329-335`) and `dispute` (`:417-424`), the flip in `approve` (`:342-386`), module docstring
- `S/cotraining/app/checkin/tick.py` — modify: the offer in `end_session` (`:184-191`), `expire_dispute` (`:239-247`), `mark_missed_session` (`:278-286`); the flip in `auto_approve_session` (`:304-334`); `close_week` (`:356-431`) with rescue rows, rescued tally and deadlines; module docstring (`:21-26`)
- `S/cotraining/app/planning/model.py` — modify: `SessionView.rescue_of` (`:60-90`)
- `S/cotraining/app/planning/commands.py` — modify: the `SessionView(...)` builder at `:132` passes `rescue_of`

HTTP and contract:

- `S/cotraining/http/planning.py` — modify: `SessionResponse.rescue_of: UUID | None = None` (`:104-126`), `session_response` (`:167`)
- `S/cotraining/http/checkin.py` — modify: route `POST /v1/sessions/{session_id}/rescue` (`rescueSession`), module docstring
- `packages/contracts/openapi.json` and the generated TypeScript client under `packages/contracts/` — regenerate (never hand-edit) with `npm run generate -w @cotraining/contracts`

Tests:

- `S/tests/app/rescue_support.py` — add: helpers (`locked_week_days`, `missed`, `claim`, `rescued_verified`, `beat`, table readers)
- `S/tests/app/test_rescue_commands.py` — add: example-based command tests
- `S/tests/app/test_rescue_tick.py` — add: offer and week-close example tests, AC-X3 reruns
- `S/tests/app/test_rescue_properties.py` — add: AC-5.7 integration properties (Hypothesis)
- `S/tests/http/test_rescue_routes.py` — add: route tests (200, 404 one body, 409 codes, 401)
- `S/tests/db/test_rescue_migration.py` — add: 0007 upgrade/downgrade, constraints, grants, guarded downgrade
- `S/tests/db/test_planning_store.py` — modify: `sessions()` excludes rescue rows, `rescue_sessions()`, `open_sessions()` includes them, `rescue_of` round trip
- `S/tests/db/test_checkin_events.py` — modify: one claim and one rescued verify as `ct_api`, one rescued auto-approve and the waiting week close as `ct_jobs` (the logins production uses)
- Head pin `"0006"` -> `"0007"`: `S/tests/db/test_migration_admin.py:6-7, 115, 141, 241`; `S/tests/db/test_checkin_migration.py:44, 160`; `S/tests/db/test_identity_migration.py:203`; `S/tests/db/test_migration.py:116`; `S/tests/db/test_outbox_migration.py:90, 131`; `S/tests/db/test_pact_migration.py:126`; `S/tests/db/test_planning_migration.py:97, 221`
- `S/tests/db/test_planning_migration.py:122` — read-only reference: `match="uq_planned_sessions_day"` must keep passing (same index name)
- `S/tests/db/test_grants.py` — read-only reference: compares `grants.py` with the database; no edit expected
- `S/tests/http/test_session_membership.py`, `S/tests/test_openapi_auth.py` — read-only reference: enumerate `{session_id}` routes and the public list from the schema; the new route must pass both unchanged
- `S/tests/test_settings.py:121` — read-only reference: stays 85

Docs:

- `S/AGENTS.md` — modify: Overview (the rescue route), the Check-in section (rescue rules), Commands paragraph's "revisions 0001 to 0006" -> "0001 to 0007" where it lists the admin pattern
- `docs/DECISIONS.md` — modify: new section `## W7 decisions (slice wp5-rescue-api, 2026-12-27)` inserted directly before `## David's decisions`

Read-only references: `S/cotraining/domain/planned_session.py`, `S/cotraining/domain/week_close.py`, `S/cotraining/domain/planning_rules.py:213-222`, `S/cotraining/domain/checkin.py`, `S/cotraining/domain/push_copy.py:55, 310-330`, `S/cotraining/jobs/tick.py:60-72`, `S/tests/app/checkin_support.py`, `S/tests/app/planning_support.py`, `S/tests/domain/test_week_close_properties.py:60` (the Hypothesis profile), `S/alembic/versions/0006_checkin.py` (the pattern).

### Standards to follow

- `CLAUDE.md` (repo root) and root `AGENTS.md` — synthetic data, D6 bounds, AC-X12 stop list (this slice changes none of the four pact rules: it implements AC-5.6 as specified)
- `S/AGENTS.md` — module boundaries (`domain` pure, `app` reaches rows only through `uow.planning`, SQLAlchemy only under `adapters`), one event per command (AC-X2), every `{session_id}` route depends on `require_session_member` (AC-X7) and `current_user` (AC-X8), migrations expand-contract with frozen-history literal grants
- `docs/DECISIONS.md` W7 wp5-manual-checkin-api section (items 3, 8, 10, 11, 14) — `decide_now`, outbox-only pushes, week close, no free text in payloads, grants
- CLAUDE.md rule "a test that parses source text folds `\r\n` first" (the admin test's `_strip` already does)

### External dependencies

- Hypothesis `>=6.177.1` (`S/pyproject.toml:24`, already a dev dependency) — profile `max_examples=200, deadline=None, derandomize=True` as `S/tests/domain/test_week_close_properties.py:60`
- PostgreSQL 16 via `infra/compose.yaml` for `tests/db` (`check.mjs --full` sets `COTRAINING_REQUIRE_DB=1`); Docker must be running

## Adjacent Code

- `S/cotraining/app/planning/tick.py:178` (auto-plan copies last week's slots) and `:251` (lock compares count with `plan.placed`) — read `sessions()`; they do not change, because `sessions()` now excludes rescue rows
- `S/cotraining/app/planning/commands.py:226` (week view), `:412` and `:486` (day-taken checks) — same: unchanged, protected by the `sessions()` filter; the day-unique index excludes rescue rows so a reschedule onto a rescue's day is not refused
- `S/cotraining/adapters/db/planning.py:146-148` `_DELETE_SESSIONS` (replan of a `planning` week) — unchanged: rescue rows exist only in `locked` weeks (the claim requires `require_open`), so a replan never meets one; the FK `rescue_of` has no `ON DELETE`, which would refuse such a delete loudly rather than orphan it
- `S/cotraining/adapters/db/planning.py` `has_live_session` and `PlanningLiveSessions` (`commands.py:431-440`) — unchanged: a live rescue row makes the pact live, which is right (AC-2.4)
- `S/cotraining/jobs/tick.py:60-72` beat order (ended, expired, missed, approved, closed) — unchanged: mark-missed runs before week close in the same beat, so a Sunday session missed at the week end has its deadline in place before close is tried; no new tick step (the offer is enqueued inside the existing steps)
- `S/cotraining/domain/checkin.py:76-90` `member_tallies` (rescued 0) — unchanged; `tick.close_week` switches to `domain/rescue.rescue_tallies`. `member_tallies` stays for its existing tests (deleting it is out of scope)
- `S/cotraining/domain/game_facts.py:47` and `domain/reliability.py:11` (`is_rescue`, rescues count for nobody) — read only; mapping `rescue_of` to `is_rescue` is the projection slice's

## Simplest Version Considered

The smallest change meeting the requirements: a `rescue_of` column, a claim command, and a week close that counts `rescued` originals and passes `rescue_deadline(missed_at)` for each open missed session. This plan adds to it: (1) the outbox offer at all five miss sites, because the task requires it; (2) excluding rescue rows from `sessions()`, without which auto-plan would copy a rescue as next week's slot and the lock count would disagree with `placed` (research §Design 2); (3) flipping the original at verification, not at claim, because a failed rescue would otherwise leave a terminal `rescued` with no credit (research §Alternatives C); (4) a guarded downgrade, because CLAUDE.md rule 6 asks for a written recovery path; (5) the integration properties, which the task requires. Nothing else: no new settings key, no new tick step, no new container service, no projection, no nudge.

## Implementation Checklist

### [ ] Phase 0: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 0.1: Install from the repo root: `uv sync --project services/api` then `npm ci`; start Docker
  - Why: CLAUDE.md §Commands; STAGE-INPUT "Install what CLAUDE.md says before running checks"
  - Success: both exit 0
  - Validation: `uv run --directory services/api python -c "import hypothesis"` exits 0
- [ ] Step 0.2: Record the baseline: `uv run --directory services/api pytest -q` on the untouched tree, and note the pass count in the changes log
  - Why: characterisation before behaviour changes (platform CLAUDE.md rule 2); existing check-in behaviour must be preserved
  - Success: exit 0 (db tests may skip when Postgres is down; note the skip count)
  - Validation: `uv run --directory services/api pytest -q`

### [ ] Phase 1: Schema, store and fakes

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `S/alembic/versions/0007_rescue.py` (revision `"0007"`, `down_revision` `"0006"`), docstring in 0006's style (expand only; what each statement does; no ownership change so no `_SCHEMA_CREATE_GRANT`; frozen-history literals; the downgrade's recovery path). `TABLES: tuple[str, ...] = ()`. `_EXPAND`, in order:
  1. `ALTER TABLE planned_sessions ADD COLUMN rescue_of uuid NULL REFERENCES planned_sessions (id)`
  2. `ALTER TABLE planned_sessions ADD CONSTRAINT ck_planned_sessions_rescue_self CHECK (rescue_of IS NULL OR rescue_of <> id)`
  3. `CREATE UNIQUE INDEX uq_planned_sessions_rescue ON planned_sessions (rescue_of) WHERE rescue_of IS NOT NULL`
  4. `ALTER TABLE planned_sessions DROP CONSTRAINT uq_planned_sessions_day`
  5. `CREATE UNIQUE INDEX uq_planned_sessions_day ON planned_sessions (pact_week_id, user_id, scheduled_day) WHERE rescue_of IS NULL`
  `_GRANTS`: `GRANT SELECT (rescue_of) ON planned_sessions TO ct_readonly` (ct_api and ct_jobs hold table-level SELECT and INSERT from 0005; the original's flip updates `status`, already granted by 0006). `_REVOKES`: `REVOKE SELECT (rescue_of) ON planned_sessions FROM ct_readonly`. `downgrade()`: first a guard `DO $$ BEGIN IF EXISTS (SELECT 1 FROM planned_sessions WHERE rescue_of IS NOT NULL) THEN RAISE EXCEPTION 'rescue sessions exist: export and delete them before downgrading 0007'; END IF; END $$`, then revokes, `DROP INDEX uq_planned_sessions_day`, `ALTER TABLE planned_sessions ADD CONSTRAINT uq_planned_sessions_day UNIQUE (pact_week_id, user_id, scheduled_day)`, `DROP INDEX uq_planned_sessions_rescue`, drop the CHECK, drop the column
  - Why: research §Design 1; task "new alembic revision ... non-superuser admin pattern"; Open Decision OD-7 (refuse, not delete)
  - Success: `alembic upgrade head` then `downgrade base` on a fresh database both exit 0; `0005`'s `match="uq_planned_sessions_day"` test still passes
  - Validation: `uv run --directory services/api pytest tests/db/test_rescue_migration.py tests/db/test_planning_migration.py -rs` (after Step 6.6)
- [ ] Step 1.2: In `S/cotraining/adapters/db/grants.py`, add `"rescue_of"` to the `planned_sessions` READONLY `_readonly(...)` list (`:271` block)
  - Why: research §Design 1 (grants.py mirrors the head; `test_grants.py` compares)
  - Success: `tests/db/test_grants.py` passes against a 0007 database
  - Validation: `uv run --directory services/api pytest tests/db/test_grants.py -rs`
- [ ] Step 1.3: Move every head pin `"0006"` to `"0007"`: `test_migration_admin.py:115, 141` (and the docstring at `:6-7` and the comment at `:241` gain 0007 as "0007 W7's rescue, no ownership change"); `test_checkin_migration.py:44, 160`; `test_identity_migration.py:203`; `test_migration.py:116`; `test_outbox_migration.py:90, 131`; `test_pact_migration.py:126`; `test_planning_migration.py:97, 221`. Do not add a `0007-without-schema-create` case to `test_migration_admin.py:202-205`: 0007 has no `_SCHEMA_CREATE_GRANT` line to strip, and `_strip` refuses a strip that changes nothing
  - Why: task "with test_migration_admin.py's head pin moved"; planner check (nine files pin the head)
  - Success: `grep -rn '"0006"\|("0006",)' services/api/tests` prints nothing
  - Validation: `grep -rn '"0006"' services/api/tests` (expect no output)
- [ ] Step 1.4: In `S/cotraining/app/ports.py`, add `rescue_of: UUID | None = None` as the last field of `PlannedSessionRecord` (docstring: "the missed session this row rescues (revision 0007, W7c); `None` for a planned session"); change `PlanningStore.sessions` docstring to "The week's planned sessions, never a rescue row"; add `async def rescue_sessions(self, week_id: UUID) -> Sequence[PlannedSessionRecord]: """The week's rescue rows, any status, by start, then id."""`
  - Why: research §Design 2
  - Success: mypy strict passes after Steps 1.5-1.6
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 1.5: In `S/cotraining/adapters/db/planning.py`: add `rescue_of` to `_SESSION_COLUMNS` and `_SESSION_INSERT_COLUMNS` (and `:rescue_of` with `bindparam("rescue_of", type_=Uuid())` in `_INSERT_SESSION`, plus the `insert_session` params dict); add `AND rescue_of IS NULL` to `_SESSIONS`; add `s.rescue_of` to `_OPEN_SESSIONS`'s select list; map `rescue_of=row["rescue_of"]` in `_session()`; add `_RESCUE_SESSIONS = SELECT {cols} FROM planned_sessions WHERE pact_week_id = :week_id AND rescue_of IS NOT NULL ORDER BY slot_start_at, id` and `rescue_sessions()`
  - Why: research §Design 2, `planning.py:112-195, 521`
  - Success: store tests (Step 6.7) pass against Postgres
  - Validation: `uv run --directory services/api pytest tests/db/test_planning_store.py -rs`
- [ ] Step 1.6: In `S/tests/fakes.py` `InMemoryPlanningStore`: `sessions()` skips rows with `rescue_of is not None`; add `rescue_sessions()` (rows with `rescue_of` set for the week, sorted by `(slot_start_at, id)`); the `uq_planned_sessions_day` checks at `:436-439` and `:466-472` compare only rows where both are non-rescue; `insert_session` raises `ConstraintViolation("uq_planned_sessions_rescue")` when another row has the same non-null `rescue_of`
  - Why: research §Design 2 (the fake follows the database)
  - Success: existing app tests still pass unchanged
  - Validation: `uv run --directory services/api pytest tests/app -q`

### [ ] Phase 2: Domain module

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `S/cotraining/domain/rescue.py` (pure; docstring cites AC-5.6, AC-5.7): `rescue_tallies(targets: Mapping[str, int], verified_by_member: Mapping[str, int], rescued_by_member: Mapping[str, int]) -> tuple[MemberTally, ...]` (ordered by member id, as `checkin.member_tallies`), and `open_rescue_deadlines(missed_at: Iterable[datetime], rescues_used: int, settings: Settings) -> tuple[datetime, ...]` returning `()` when `not week_close.rescue_available(rescues_used, settings)`, else `rescue_deadline(m, settings)` for each (check `planning_rules.rescue_deadline`'s exact signature at `:213-215` and match it)
  - Why: task "domain additions as new modules"; research §Design 6
  - Success: module imports only `cotraining.domain.*`, `cotraining.settings` and the standard library; `tools.scan` passes
  - Validation: `uv run --directory services/api python -m tools.scan`
- [ ] Step 2.2: Add `S/tests/domain/test_rescue.py`: tallies order and counts; deadlines empty when `rescues_used >= rescues_per_week`; one deadline per missed instant otherwise, each `missed_at + rescue_window_hours`
  - Why: testable domain step
  - Success: tests pass
  - Validation: `uv run --directory services/api pytest tests/domain/test_rescue.py -q`

### [ ] Phase 3: App layer

<!-- parallelizable: false -->

- [ ] Step 3.1: In `S/cotraining/app/checkin/model.py`, add to `CheckInCode`: `OWNER_CANNOT_RESCUE = "owner_cannot_rescue"` (claim: the caller owns the missed session), `ALREADY_RESCUED = "already_rescued"` (claim: this missed session has a rescue row), `NOT_RESCUABLE = "not_rescuable"` (claim: the session is not `missed`, or is itself a rescue row); update the docstring
  - Why: research §Design 4 (new codes beside the machine's `no_rescue_available` and `window_closed`)
  - Success: mypy passes
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 3.2: Add `S/cotraining/app/checkin/rescue.py` (imports ports, domain, settings, `cotraining.app.planning.commands.zone` and `cotraining.app.planning.model`; never `cotraining.app.checkin.commands`, which imports it). Contents:
  - `RESCUE_CLAIMED = "rescue_claimed"` (the claim's event type)
  - `async def rescue_left(store, week_id, settings) -> bool`: `rescue_available(len(await store.rescue_sessions(week_id)), settings)`
  - `def offer_recipient(pact, session, *, left: bool) -> PlanningMember | None`: `None` when `session.rescue_of is not None` or `not left`, else the other current member
  - `def claim_refusal(missed: PlannedSessionRecord, caller_id: UUID, state: PlannedSessionState, *, rescued: bool, used: int, now, settings, reproof_limit) -> str | None`, in this order: caller is owner -> `owner_cannot_rescue`; `missed.status != "missed"` or `missed.rescue_of is not None` -> `not_rescuable`; `rescued` -> `already_rescued`; then `planned_session.decide(state, Rescue(at=now, rescue_available=rescue_available(used, settings)), settings, reproof_limit=...)` and, on `Refused`, its reason value (`no_rescue_available` or `window_closed`); the decided state is discarded (the machine stays the one owner of the window rule)
  - `def rescue_record(ids, missed, caller_id, now, tz) -> PlannedSessionRecord`: `id=ids.new_id()`, `pact_week_id=missed.pact_week_id`, `user_id=caller_id`, `scheduled_day=now.astimezone(tz).date()`, `slot_start_at=now`, `label=""`, `tags=()`, `status="due"`, `created_at=now`, `rescue_of=missed.id`
  - `def rescued_state(original_state, claimed_at, settings, reproof_limit) -> PlannedSessionState`: `planned_session.decide(original_state, Rescue(at=claimed_at, rescue_available=True), ...)`; on `Refused` raise `PlanningConflict(reason)` (cannot happen after a valid claim: same rule, same instant)
  - `def week_rescue_counts(sessions, rescues, settings) -> tuple[dict[str, int], tuple[datetime, ...]]`: `rescued` per owner = planned sessions with status `rescued`; deadlines = `open_rescue_deadlines([s.missed_at for s in sessions if s.status == "missed" and s.id not in {r.rescue_of for r in rescues} and s.missed_at is not None], len(rescues), settings)`
  - Why: research §Design 3-6; task "rescue under app/"; the import direction avoids a cycle (`commands.py` and `tick.py` import `rescue.py`)
  - Success: ruff, mypy pass; no import cycle (`python -c "import cotraining.app.checkin.tick"` exits 0)
  - Validation: `uv run --directory services/api python -c "import cotraining.app.checkin.tick"`
- [ ] Step 3.3: In `S/cotraining/app/checkin/commands.py`, add beside `push`: `async def offer_rescue(uow, ids, settings, now, *, store, pact, session) -> None` = `push(..., trigger=Trigger.session_missed, session=session, recipient=offer_recipient(pact, session, left=await rescue_left(store, session.pact_week_id, settings)), about=pact.member(session.user_id))`; and `async def apply_rescue(store, settings, pact, rescue) -> PlannedSessionRecord | None`: when `rescue.rescue_of` is set, read the original with `store.session(...)`, compute `rescued_state(session_state(original, pact), rescue.created_at, ...)`, write `apply_state(original, state)` with `update_session_progress`, return the original; else `None`
  - Why: research §Design 3 and 5; one helper shared by the member commands and the tick
  - Success: mypy passes
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 3.4: In `commands.py`, call `offer_rescue` on the two member paths that write `session_missed`: `end` before the `SESSION_MISSED` return (`:329`) and `dispute` inside `if decision.state.status is SessionStatus.MISSED` (`:417`)
  - Why: task "when a planned session becomes missed the partner gets a rescue offer"; research §Design 3
  - Success: Step 6.2's offer tests pass
  - Validation: `uv run --directory services/api pytest tests/app/test_rescue_commands.py -q`
- [ ] Step 3.5: In `commands.py` `approve` (`:357-383`), after `update_session_progress(updated)`, call `original = await apply_rescue(store, self._settings, pact, updated)`; when not `None`, add `rescued_session_id=str(original.id)` to the `session_verified` payload (one event, AC-X2)
  - Why: research §Design 5; Open Decision OD-5 (window binds the claim)
  - Success: an approved rescue leaves the original `rescued`; one event written
  - Validation: `uv run --directory services/api pytest tests/app/test_rescue_commands.py -q`
- [ ] Step 3.6: Add `CheckInService.rescue(self, user_id, session_id) -> SessionView` in `commands.py` (docstring: AC-5.6; the partner's claim; the allowance is consumed by the claim): handler = `session, pact = await self._member_session(store, user_id, session_id)` (404 rules, locked week, active pact); `rescues = await store.rescue_sessions(session.pact_week_id)`; `code = claim_refusal(session, user_id, session_state(session, pact), rescued=any(r.rescue_of == session.id for r in rescues), used=len(rescues), now=now, ...)`; raise `PlanningConflict(code)` if set; `record = rescue_record(self._ids, session, user_id, now, zone(pact))`; `await store.insert_session(record)`; event `planning_event(RESCUE_CLAIMED, pact.id, user_id, session_id=str(record.id), rescue_of=str(session.id), owner_id=str(user_id), missed_owner_id=str(session.user_id), claimed_at=now.isoformat())`; return `(record.id, event)`; then `rescue_id, _ = await run_command(...)` and `return await self._planning.session(user_id, rescue_id)`
  - Why: research §Design 4; task "at most rescues_per_week ... each within rescue_window_hours"
  - Success: Step 6.2's claim tests pass (200 path, every refusal, one event, no write on refusal)
  - Validation: `uv run --directory services/api pytest tests/app/test_rescue_commands.py -q`
- [ ] Step 3.7: In `S/cotraining/app/checkin/tick.py`, call `offer_rescue` in `end_session` (before the `SESSION_MISSED` return, `:184`), `expire_dispute` (`:239-240`) and `mark_missed_session` (`:278-279`)
  - Why: task requirement (offer at every miss); research §Design 3
  - Success: Step 6.3's offer tests pass, including a second run that adds nothing (dedupe key, AC-X3)
  - Validation: `uv run --directory services/api pytest tests/app/test_rescue_tick.py -q`
- [ ] Step 3.8: In `tick.py` `auto_approve_session` (`:317-332`), call `apply_rescue` after `update_session_progress` and add `rescued_session_id` to the payload when it returns a row
  - Why: research §Design 5 (auto-approve verifies a rescue too)
  - Success: an auto-approved rescue leaves the original `rescued`
  - Validation: `uv run --directory services/api pytest tests/app/test_rescue_tick.py -q`
- [ ] Step 3.9: In `tick.py` `close_week` (`:372-395`): `rescues = await store.rescue_sessions(week.id)`; `all_terminal` over `sessions` plus `rescues` (a pending rescue row answers `sessions_open`); keep the `verified` dict over `sessions` (rescue rows are not in it, so a verified rescue counts for nobody's verified); `rescued, deadlines = week_rescue_counts(sessions, rescues, self._settings)`; `tallies = rescue_tallies(targets, verified, rescued)`; pass `rescue_deadlines=deadlines`. Update the module docstring (`:21-26`): verified plus rescued, close waits for open rescue windows; and the class docstring
  - Why: task "Extend week close ... verified plus rescued"; "week close waits for the rescue window"; research §Design 6
  - Success: Step 6.3's week-close tests pass; existing `test_checkin_tick.py` passes unchanged
  - Validation: `uv run --directory services/api pytest tests/app/test_checkin_tick.py tests/app/test_rescue_tick.py -q`
- [ ] Step 3.10: In `S/cotraining/app/planning/model.py` add `rescue_of: UUID | None = None` to `SessionView`; in `S/cotraining/app/planning/commands.py:132` pass `rescue_of=record.rescue_of`
  - Why: research §Design 8 (reads)
  - Success: `GET /v1/sessions/{id}` of a rescue row shows `rescue_of`
  - Validation: `uv run --directory services/api pytest tests/http/test_rescue_routes.py -q` (after Step 6.5)

### [ ] Phase 4: HTTP route and contract

<!-- parallelizable: false -->

- [ ] Step 4.1: In `S/cotraining/http/planning.py`, add `rescue_of: UUID | None = None` to `SessionResponse` with a comment ("the missed session this rescue session rescues, W7c; absent or null for a planned session") and map it in `session_response`
  - Why: research §Design 8; Open Decision OD-8 (optional field keeps apps/ fixtures valid)
  - Success: `openapi.json` lists `rescue_of` as not required
  - Validation: `npm run check -w @cotraining/contracts` (after Step 4.3)
- [ ] Step 4.2: In `S/cotraining/http/checkin.py`, add `@router.post("/sessions/{session_id}/rescue", response_model=SessionResponse, operation_id="rescueSession", dependencies=[Depends(require_session_member)], responses=_COMMAND_RESPONSES)` -> `await _answer(container.checkin.rescue(user_id, session_id))`; `session_id` is the missed session's id and the answer is the new rescue session; extend the module docstring
  - Why: research §Design 4; Open Decision OD-3 (route shape)
  - Success: `test_session_membership.py` and `test_openapi_auth.py` pass with no edit
  - Validation: `uv run --directory services/api pytest tests/http -q`
- [ ] Step 4.3: Regenerate the contract: `npm run generate -w @cotraining/contracts`; never hand-edit
  - Why: task "Regenerate packages/contracts"; AC-X6
  - Success: `npm run check -w @cotraining/contracts` exits 0; `git diff --stat packages/contracts` shows only generated files
  - Validation: `npm run check -w @cotraining/contracts`

### [ ] Phase 5: Docs

<!-- parallelizable: false -->

- [ ] Step 5.1: Update `S/AGENTS.md`: Overview adds "and the rescue (W7c, `wp5-rescue-api`: `/v1/sessions/{session_id}/rescue`)"; the Check-in section states the rescue rules (a rescue is a `planned_sessions` row with `rescue_of`; `sessions()` never returns it, `rescue_sessions()` does; the claim consumes the allowance; the original flips at the rescue's verification, judged at the claim instant; week close counts verified plus rescued and waits for open rescue windows; the offer at every miss); the Commands paragraph's revision range becomes 0001 to 0007 where it describes the admin pattern, noting 0007 has no ownership change
  - Why: platform CLAUDE.md rule 7 (docs ship with the code); task file ownership
  - Success: `grep -n "rescue" services/api/AGENTS.md` shows the new text
  - Validation: `grep -n "wp5-rescue-api" services/api/AGENTS.md`
- [ ] Step 5.2: Insert `## W7 decisions (slice wp5-rescue-api, 2026-12-27)` into `docs/DECISIONS.md` directly before `## David's decisions`. Opening line: taken unattended on the plan's recommendation; David may override; synthetic only, no cloud, remote, camera, media, push or realtime I/O (D6). Numbered decisions: (1) a rescue is a `planned_sessions` row with `rescue_of` (revision 0007; no `is_rescue` column: `rescue_of IS NOT NULL` is it, amending W6 decision 1's column list); (2) the rescuer is the missed member's partner, and the rescued slot counts for the missed member; (3) the claim consumes the week's allowance whatever happens to the rescue session (OD-1); (4) the offer goes to the partner only, at every miss except of a rescue row and once the allowance is used (OD-2); (5) route `POST /v1/sessions/{session_id}/rescue`, a deviation from SPEC.md:276's `/pacts/{id}/rescues` (OD-3); (6) the rescue's day is the local day of the claim, starting at once; a claim in the day's last minutes cannot be finished, accepted (OD-4); (7) the window binds the claim, not the verification; the original flips `missed -> rescued` in the verifying command, judged at the claim instant, with one `session_verified` event carrying `rescued_session_id` (the machine's `session_rescued` event is not written separately, AC-X2) (OD-5); (8) week close counts own verified (never a rescue row) plus own rescued, waits for every open rescue window while the allowance is unused, and a pending rescue row holds it `sessions_open`; this closes W7 decision 10's "empty until the rescue slice"; (9) revision 0007, expand only, no ownership change, `ct_readonly` reads `rescue_of`; the downgrade refuses while rescue rows exist (OD-7); (10) `rescue_of` is optional in the contract (OD-8); (11) no new settings key (`test_settings.py` stays 85); (12) revision-number collision: 0007 is this slice's; a later W7 slice renumbers (OD-6)
  - Why: task file ownership ("a new W7 decisions section"); research §Open Decisions
  - Success: the heading exists once
  - Validation: `grep -c "^## W7 decisions (slice wp5-rescue-api, 2026-12-27)" docs/DECISIONS.md` prints 1

### [ ] Phase 6: Tests

<!-- parallelizable: false -->

- [ ] Step 6.1: Add `S/tests/app/rescue_support.py` on `CheckInWorld` (synthetic names only, `user-synthetic-a`/`-b`, `example.test`): `locked_week_days(world, pair, a_days, b_days, hour_a=7, hour_b=18, week=FIRST)` (both plan with `planning_support.slots`, then lock as `planning_support.locked` does); `missed_by_day_end(world, pair, session)` (clock to the day end, `checkin_tick.mark_missed()`); `beat(world)` (the five check-in steps in `jobs/tick.py`'s order); `rescue_rows(world)`, `offers(world)` (outbox rows with kind `session_missed`); `verify_rescue(world, pair, rescue)` (start at `slot_start_at`, end after `session_min_minutes`, partner approve)
  - Why: research §AC-5.7 integration property plan; pattern `checkin_support.py`
  - Success: imported by Steps 6.2-6.4
  - Validation: `uv run --directory services/api pytest tests/app -q`
- [ ] Step 6.2: Add `S/tests/app/test_rescue_commands.py`: claim creates a `due` rescue row owned by the partner, `rescue_of` set, same week, one `rescue_claimed` event with ids and instants only (no label); owner claiming own miss -> `owner_cannot_rescue`; non-member -> `PlanningNotFound`; session not missed and a rescue row -> `not_rescuable`; second claim on the same miss -> `already_rescued`; claim on a second miss in the week -> `no_rescue_available`; claim at `missed_at + rescue_window_hours` -> `window_closed` and one second before -> ok; every refusal writes nothing (`state()` equal); rescue row runs start/end/approve and the original becomes `rescued` with `rescued_session_id` in the payload; rescue disputed twice -> rescue `missed`, original stays `missed`, no new offer, allowance still used; the member `end` below minimum and the second `dispute` each enqueue one `session_missed` offer to the partner; claimed at hour 23 of the window and verified at hour 40 counts
  - Why: task requirements; research §Example-based tests
  - Success: all pass
  - Validation: `uv run --directory services/api pytest tests/app/test_rescue_commands.py -q`
- [ ] Step 6.3: Add `S/tests/app/test_rescue_tick.py`: offer from `mark_missed`, `expire_dispute` and auto-end below minimum, once each, none for a rescue row and none once the allowance is used; every step run twice and each per-candidate method replayed with the stale id leaves `state()` equal (AC-X3); **week close waits**: A plans Sunday (day 6) 07:00, it is missed at the week end (Monday 00:00 local), a beat at the week end plus one minute does not close the week (`too_early`), a beat at `missed_at + rescue_window_hours` plus one minute closes it; **rescue after Sunday 23:59 counts**: the partner claims on Monday, verifies it, the week closes `succeeded` with A's verified plus rescued meeting target, `streak_after` +1, no forfeit; a pending rescue row holds the close (`sessions_open`); a verified rescue is not counted as the rescuer's verified; auto-approved rescue flips the original
  - Why: task "a rescue landing after Sunday 23:59 still counts ... week close waits"; negative control 2's target test
  - Success: all pass
  - Validation: `uv run --directory services/api pytest tests/app/test_rescue_tick.py -q`
- [ ] Step 6.4: Add `S/tests/app/test_rescue_properties.py` (Hypothesis, `PROFILE = hsettings(max_examples=200, deadline=None, derandomize=True)`; each example a sync `@given` function running `asyncio.run(scenario(...))` on a fresh `CheckInWorld`, because `asyncio_mode = "auto"` does not drive an async `@given`). The generator draws: an outcome per planned session from {`partner_verify`, `auto_verify`, `miss_day_end`, `miss_below_min`, `dispute_twice`}; up to two rescue attempts, each `(target index among missed sessions, offset minutes in [0, 2 * rescue_window_hours * 60])`; an outcome for each successful rescue from {`partner_verify`, `auto_verify`, `miss_day_end`, `dispute_twice`}. The scenario runs a timeline sorted by instant (session actions at their slots, a `beat` at each local day end, claims at `missed_at + offset`, beats through the week end plus `rescue_window_hours` plus `verify_timeout_hours` plus one hour). After **every** beat it runs the beat again and asserts `state()` unchanged (AC-X3, every job step idempotent when run twice), and after every claim it repeats the claim and asserts a refusal and `state()` unchanged. Invariants at the end, read from the fake tables, never from `week_outcome`: (1) the week is `succeeded` iff for every member own non-rescue `verified` plus own `rescued` >= target; (2) rescue rows in the week <= `rescues_per_week`, and a second claim in the week was refused `no_rescue_available`; (3) the week closed, and not before the later of the week end and the last open rescue deadline (record the close instant); (4) `streak_after` == previous + 1 on success, 0 on failure; (5) forfeit entries: exactly one per member short of target on failure, none on success, each with the pact's forfeit text and the other member as creditor (AC-5.8); (6) every original `rescued` has exactly one `verified` rescue row. Use `hypothesis.event(...)` to label paths and one `@example` each for "rescue succeeds after Sunday", "second claim refused" and "no rescue". If the file runs over 60 s on the dev machine, lower `max_examples` to 100 for the scenario test only and record the measured time and the change in the DECISIONS section
  - Why: task "AC-5.7 property-based tests over random event sequences at the integration level"; research §AC-5.7 integration property plan
  - Success: passes; `pytest --hypothesis-show-statistics` shows the success, refusal and no-rescue paths each hit
  - Validation: `uv run --directory services/api pytest tests/app/test_rescue_properties.py -q --hypothesis-show-statistics`
- [ ] Step 6.5: Add `S/tests/http/test_rescue_routes.py` on `app_for(world)`: partner's `POST /v1/sessions/{missed}/rescue` -> 200 with the rescue session (`rescue_of` = missed id, `status` `due`); owner -> 409 `owner_cannot_rescue`; second -> 409 `already_rescued`; non-member and unknown id -> 404 with the one body; no token -> 401; `GET /v1/sessions/{rescue}` shows `rescue_of`
  - Why: AC-X7, AC-X8; research §Example-based tests
  - Success: all pass
  - Validation: `uv run --directory services/api pytest tests/http/test_rescue_routes.py -q`
- [ ] Step 6.6: Add `S/tests/db/test_rescue_migration.py` (pattern `test_checkin_migration.py`): head `0007`; a pre-0007 row reads `rescue_of` NULL; `ck_planned_sessions_rescue_self` refuses `rescue_of = id`; `uq_planned_sessions_rescue` refuses a second rescue of one session; a rescue row may share `(pact_week_id, user_id, scheduled_day)` with a planned row and two planned rows still may not; `ct_readonly` can select `rescue_of`; downgrade to `0006` with a rescue row raises and leaves the database at 0007; downgrade with none restores the `uq_planned_sessions_day` constraint and drops the column
  - Why: task (revision) and CLAUDE.md rule 6 (reversible, written recovery path)
  - Success: passes with Postgres (`COTRAINING_REQUIRE_DB=1`)
  - Validation: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_rescue_migration.py -rs`
- [ ] Step 6.7: Extend `S/tests/db/test_planning_store.py` (`rescue_of` round trip; `sessions()` excludes and `rescue_sessions()` returns a rescue row; `open_sessions()` includes it) and `S/tests/db/test_checkin_events.py` (a claim and a rescued verify as `ct_api`, a rescued auto-approve and the waiting then closing week close as `ct_jobs`, each one event)
  - Why: the grants are exercised by the production logins (pattern `test_checkin_events.py:4`)
  - Success: pass with Postgres
  - Validation: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_planning_store.py tests/db/test_checkin_events.py -rs`

### [ ] Phase 7: Validation and negative controls

<!-- parallelizable: false -->

- [ ] Step 7.1: Run the package checks: `uv run --directory services/api ruff check`, `ruff format --check`, `mypy`, `python -m tools.scan`, `pytest`
  - Why: CLAUDE.md §Commands
  - Success: each exits 0
  - Validation: the five commands
- [ ] Step 7.2: Negative control 1 (two rescues in one week): in `S/cotraining/domain/week_close.py:38` change `rescues_used < settings.rescues_per_week` to `rescues_used <= settings.rescues_per_week`; confirm with `git diff --stat` that the patch applied (one line changed); run `pytest tests/app/test_rescue_properties.py -q` and see it fail on invariant (2); restore with `git checkout -- services/api/cotraining/domain/week_close.py` and confirm `git diff --stat` shows the file clean
  - Why: task negative control; memory "verify the verification step" (a no-op patch proves nothing)
  - Success: fails patched, passes restored; both outputs quoted in the changes log
  - Validation: `uv run --directory services/api pytest tests/app/test_rescue_properties.py -q`
- [ ] Step 7.3: Negative control 2 (close before the window ends): in `S/cotraining/app/checkin/tick.py` `close_week` replace `rescue_deadlines=deadlines` with `rescue_deadlines=()`; confirm the patch applied; run `pytest tests/app/test_rescue_tick.py -q -k wait` and see the wait test fail; restore with `git checkout -- services/api/cotraining/app/checkin/tick.py`. Because `tick.py` is itself edited by this slice, take a copy of the slice's version before patching (or stage the slice first and restore with `git checkout -- <file>`, which restores the staged version)
  - Why: task negative control; `git checkout --` restores the index, so the slice must be staged first or the restore would drop the slice's own edits
  - Success: fails patched, passes restored; outputs in the changes log
  - Validation: `uv run --directory services/api pytest tests/app/test_rescue_tick.py -q`
- [ ] Step 7.4: Stage the slice (`git -C C:/dev/af-wt/wp5-rescue-api add -A services/api packages/contracts docs/DECISIONS.md`) and run `node scripts/check.mjs --full` from the repo root (Docker running)
  - Why: task verification
  - Success: exit 0 (secret scan, infra verify, ruff, mypy, pytest with the database, scan, contracts, mobile lint/typecheck/test, compose smoke)
  - Validation: `node scripts/check.mjs --full`
- [ ] Step 7.5: Fix minor issues inline (lint, formatting, obvious type errors) and rerun Step 7.4
- [ ] Step 7.6: For anything beyond minor (a failing invariant that needs a design change, the mobile typecheck failing on the contract, a check step that cannot run on this machine such as the Bicep CLI): stop, document it in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The full check passes with the slice staged — Command: `node scripts/check.mjs --full` — Traces to: task Verification
- AC-5.7 integration properties pass over 200 derandomized examples — Command: `uv run --directory services/api pytest tests/app/test_rescue_properties.py -q --hypothesis-show-statistics` — Traces to: task (AC-5.7)
- Negative control 1 fails the property test, restored it passes — Command: Step 7.2 — Traces to: task negative controls
- Negative control 2 fails the wait test, restored it passes — Command: Step 7.3 — Traces to: task negative controls
- Revision 0007 upgrades, refuses a downgrade with rescue rows, downgrades without — Command: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_rescue_migration.py tests/db/test_migration_admin.py -rs` — Traces to: task (revision, admin pattern)
- No head pin left at 0006 — Command: `grep -rn '"0006"' services/api/tests` prints nothing — Traces to: task (head pin moved)
- Contract regenerated and not stale — Command: `npm run check -w @cotraining/contracts` — Traces to: task (regenerate packages/contracts)
- Settings count unchanged — Command: `uv run --directory services/api pytest tests/test_settings.py -q` — Traces to: research §Scope assumption 2
- No file outside ownership changed — Command: `git -C C:/dev/af-wt/wp5-rescue-api status --short -- apps infra` prints nothing — Traces to: task file ownership

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The DECISIONS section's twelve decisions match what was built — How to verify: read `docs/DECISIONS.md` W7 wp5-rescue-api section beside the diff — Traces to: task (DECISIONS section)
- The offer copy is the landed `session_missed` copy and reaches only the partner — How to verify: read an outbox row in `test_rescue_tick.py` output or a `ct_readonly` query on a local database — Traces to: task (offer, D6)
- David accepts the route deviation and the partner-only offer — How to verify: David reads decisions 4 and 5 at the plan or review gate — Traces to: research §Open Decisions

## Testing

Characterisation first: Step 0.2 records the existing suite's pass count; every existing check-in test (`test_checkin_commands.py`, `test_checkin_tick.py`, `test_checkin_routes.py`, `test_checkin_events.py`) must pass unchanged after Phase 3, which proves the manual path, auto-approve, missed and week close without a rescue are preserved (the only expected change in their output is the new `session_missed` outbox rows; any existing test that counts outbox rows at a miss is updated with the reason recorded in the changes log). New tests: domain unit tests (Step 2.2), app example tests for the claim and the tick (Steps 6.2, 6.3), integration properties with Hypothesis over random event sequences on the fakes (Step 6.4), HTTP route tests (Step 6.5), database tests for 0007, the store and the production logins (Steps 6.6, 6.7). Negative controls: Steps 7.2 and 7.3, each confirmed applied before running and restored with `git checkout --` after staging.

Why it was not caught: N/A - new work, not a defect

## Falsifiable Verification

- At most `rescues_per_week` rescue rows exist per week. Fails when: `test_rescue_properties.py` invariant (2) reports a week with two rescue rows, or negative control 1 passes instead of failing
- Week close waits for the last open rescue window. Fails when: the wait test sees `week.status != "locked"` at week end plus one minute with a Sunday miss, or negative control 2 passes instead of failing
- A rescue claimed and verified after Sunday 23:59 counts for its week. Fails when: `test_rescue_tick.py` "after Sunday" closes the week `failed` or writes a forfeit for A
- The week succeeds only if every member's verified plus rescued meets target. Fails when: invariant (1) finds a `succeeded` week with a member short, or a `failed` week with every member at target
- Every tick step is idempotent when run twice. Fails when: any `state()` comparison after a repeated beat or a replayed stale candidate differs (an extra event, outbox row or row change)
- Streak is +1 or 0. Fails when: invariant (4) finds `streak_after` other than previous + 1 on success or 0 on failure
- Forfeits follow AC-5.8. Fails when: invariant (5) finds a forfeit on a succeeded week, two for one member, or none for a short member
- Planning never sees a rescue row. Fails when: `test_planning_store.py` finds a rescue row in `sessions()`, or a week with a rescue row auto-plans an extra slot in the next week
- The contract carries the route and keeps apps/ valid. Fails when: `npm run check -w @cotraining/contracts` or `check.mjs`'s mobile typecheck exits non-zero
- The downgrade never silently deletes rescue rows. Fails when: `test_rescue_migration.py` reaches `0006` with a rescue row present

## Bug Class and Guard

N/A - new work (task kind `new`), not a defect fix; the recurrence verdict's mechanism is the AC-5.7 integration property suite.

## Risks

- Property test runtime (200 examples, each a full simulated week with many commands) slows `check.mjs` — Mitigation: fresh in-memory world per example, no database; measure; lower `max_examples` for the scenario test only above 60 s and record it (Step 6.4)
- The original's flip at verification refuses and blocks the rescue's verification forever, holding the week open — Mitigation: the claim and the flip apply the same machine rule at the same instant (`created_at` = the claim's `now`); a test claims one second before the window end and verifies a day later
- A sibling W7 slice (`wp0-hosted-jobs-db`, `wp6-projections-stats-api`) also adds revision 0007 or edits `docs/DECISIONS.md` and the nine migration tests — Mitigation: none has a 0007 today (checked); `editedFiles` lists every shared file so `/wf-wave` serialises; the later slice renumbers (OD-6)
- Adding `session_missed` outbox rows at every miss changes the outbox counts existing tests assert — Mitigation: Step 0.2 baseline; update only counts, with the reason logged
- `git checkout --` in a negative control drops the slice's own edits to `tick.py` — Mitigation: stage first (Step 7.3); `git checkout --` restores from the index
- The mobile typecheck fails because a generated type gains a required member — Mitigation: `rescue_of` defaults to `None`, so it is optional in the schema (OD-8); Step 7.4 runs the mobile checks
- `check.mjs --full` needs Docker and the Bicep CLI — Mitigation: start Docker in Step 0.1; a missing Bicep CLI is an environment blocker reported under Step 7.6, never skipped

## Open Decisions (resolve before implementing)

All taken unattended on the recommendation (rpi-conventions "Running unattended"); each is recorded in the DECISIONS section, and David may override any at the plan gate.

- OD-1 A failed rescue and the allowance — Recommended: the claim consumes the week's allowance whatever happens to the rescue session (count rescue rows of any status; THREAT-MODEL T21). Impact if deferred: a release rule would need a second deadline per week and more property cases
- OD-2 Who gets the offer — Recommended: the partner only; the missed member's copy has no action (SPEC.md:349 and `push_copy.py:55` say "Both"). Impact if deferred: adding the owner later is one more `push` call with its own dedupe key
- OD-3 Route shape — Recommended: `POST /v1/sessions/{session_id}/rescue` (`rescueSession`), reusing `require_session_member`'s 404 (AC-X7); a recorded deviation from SPEC.md:276 and :325's `POST /pacts/{id}/rescues`. Impact if deferred: the mobile slice binds to whichever lands
- OD-4 Rescue day edge — Recommended: the rescue's day is the local day of the claim and it starts at once; a claim in the day's last `session_min_minutes` cannot be finished and is missed at the day end; accepted and documented. Impact if deferred: a next-day rule can be added without a schema change
- OD-5 Window binds the claim, not the verification — Recommended: as stated; a rescue claimed inside the window and verified after it counts (AC-5.6 "each within rescue_window_hours"). Impact if deferred: none for the schema
- OD-6 Revision number — Recommended: ship 0007; whichever W7 slice lands later renumbers. Impact if deferred: a merge-time collision
- OD-7 Downgrade recovery path — Recommended: the downgrade refuses while rescue rows exist (export and delete them by hand first), rather than the research's "delete rescue rows first": a downgrade that deletes data is a destructive operation that needs a human (platform CLAUDE.md rule 8). Impact if deferred: none; no hosted data exists (W7 decision 14)
- OD-8 `rescue_of` in the contract — Recommended: optional (`= None`), unlike the W7 check-in fields, so apps/ fixtures built without it still typecheck (the W7a F-C1 failure mode). Impact if deferred: a required field would break the mobile typecheck of a slice that is not allowed to fix it

## Out of Scope

- `apps/` and `infra/` (mobile rescue screens, hosted wiring) — Reason: STAGE-INPUT file ownership
- `rescue_expiring` nudge 4 h before expiry and the `week_closed` push — Reason: timed nudges are W16 (research §Potential Next Research)
- XP, badges, reliability and `streak_state` for rescues (`is_rescue` facts) — Reason: the projection slice maps `rescue_of` (research §Potential Next Research)
- Camera snaps and dual capture on a rescue session — Reason: W13, D6 bounds
- Releasing the allowance after a failed rescue — Reason: OD-1
- New settings keys — Reason: `rescues_per_week` and `rescue_window_hours` exist
- Removing `domain/checkin.member_tallies` — Reason: still referenced by its tests; not needed for the change
- Any git commit, push, remote, tag or deploy — Reason: the main session owns commits; the repo has no remote and deploys are David's
