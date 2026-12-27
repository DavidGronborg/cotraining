<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: plan:wp6-projections-stats-api -->
# Implementation Plan: wp6-projections-stats-api (projection tables, replay, forfeit ledger, stats and recap reads)

**Research:** `.rpi-tracking/research/2026-12-27/wp6-projections-stats-api-research.md`
**Date:** 2026-12-27
**Task kind:** new - persistence, replay and read routes for the landed pure folds do not exist (STAGE-INPUT `taskKind`, research §Start Gates)
Recurrence verdict: DOWN - stats that drift from the event log go down, because live projection and replay share one mapper and one rebuild, and a replay-equals-live test fails on any divergence

Worktree: `C:/dev/af-wt/wp6-projections-stats-api` (repo cotraining, branch `run/wp6-projections-stats-api`, base `58b2d7a`). All paths below are relative to it; `services/api/` is abbreviated `api/`. Rules: `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`, `docs/DECISIONS.md`. Planned unattended: research open decisions 1 to 6 are resolved by the research's recommendations and logged under Open Decisions; af-gate is the human gate on this plan.

## Overview

Add revision `0007` with `game_facts`, `xp_entries`, `badge_awards` and amount-ready ledger columns on `forfeit_entries`, feed them from one hook in `run_command` through one mapper and one per-pact rebuild, add a replay that rebuilds them from `domain_events`, and serve member-only stats, weekly recap, forfeit ledger reads and a creditor-only settle.

## Objectives

### User Requirements

- "projection tables fed from the domain events by the landed pure projection functions" — Source: STAGE-INPUT task
- "a replay that rebuilds them from the event store and yields identical rows" — Source: STAGE-INPUT task; SPEC AC-6.6
- "the amount-ready forfeit ledger" — Source: STAGE-INPUT task; SPEC E6-4, AC-6.4 (nullable currency and amount, no code reads them; only the creditor settles)
- "the stats and weekly recap read endpoints (pact members only; no snaps, since none exist pre-gate)" — Source: STAGE-INPUT task; SPEC AC-6.7, AC-6.5 (snap part deferred)
- "Projection updates idempotent (AC-X3)" — Source: STAGE-INPUT task
- "A new alembic revision following the non-superuser admin pattern, with test_migration_admin.py's head pin and table list moved" — Source: STAGE-INPUT task
- "Regenerate packages/contracts" — Source: STAGE-INPUT task
- "keep your changes in new modules where you can and expect a rebase on its revision and DECISIONS section" — Source: STAGE-INPUT task (sibling `wp5-rescue-api`)
- File ownership: `services/api/`, `packages/contracts` (generated), a new `W7 decisions (slice wp6-projections-stats-api, 2026-12-27)` section in `docs/DECISIONS.md`; never `apps/` or `infra/` — Source: STAGE-INPUT task
- D6 bounds: synthetic only, no secrets, no cloud, no git remote, no push, no camera, media, realtime or network I/O — Source: STAGE-INPUT task
- Verification: `node scripts/check.mjs --full` exits 0 with the slice staged; negative controls: drop one event from the replay, non-member reads stats; restore with `git checkout --` — Source: STAGE-INPUT task

### Derived Objectives

- One event per command still holds, and a projection error rolls the command back (AC-X2) — Derived from: research §Selected Approach "Feed"
- No mutable counter column for streak, XP, level, reliability or badges; `pact_stats` is a read model computed at read with the injected clock — Derived from: AC-6.6, research Alternative D
- Concurrent rebuilds of one pact serialise through `pg_advisory_xact_lock`, since `ct_jobs` cannot `FOR UPDATE` on `pacts` — Derived from: research §Rationale, `grants.py:157-166`
- Rescue fields (`is_rescue`, `rescue_count`) sit behind one marked line each so `wp5-rescue-api` edits two lines — Derived from: research §Risks
- No new settings key; `tests/test_settings.py` stays at 85 — Derived from: research §Implementation impact

## Root Cause and Fix

N/A - new work, no defect.

## Context

### Files this plan touches

- `services/api/alembic/versions/0007_game_projections.py` — add (revision `0007`, `down_revision = "0006"`)
- `services/api/cotraining/adapters/db/grants.py` — modify (entries for the three new tables, new `forfeit_entries` columns and grants; docstring)
- `services/api/cotraining/app/ports.py` — modify (add `StatsStore` protocol, `GameFactRow`-level record types if needed, `UnitOfWork.stats`)
- `services/api/cotraining/app/events.py` — modify (one hook call between `uow.append` and `uow.commit`, `:123-124`)
- `services/api/cotraining/app/stats/__init__.py` — add
- `services/api/cotraining/app/stats/mapper.py` — add (event + rows -> `GameFact | None`)
- `services/api/cotraining/app/stats/projector.py` — add (`apply_event`, `rebuild_pact`)
- `services/api/cotraining/app/stats/replay.py` — add (`replay_projections`)
- `services/api/cotraining/app/stats/service.py` — add (`StatsService`: stats, recap, ledger reads, settle command)
- `services/api/cotraining/adapters/db/stats.py` — add (SQL `StatsStore`, replay event reader)
- `services/api/cotraining/adapters/db/uow.py` — modify (`stats` property)
- `services/api/cotraining/composition.py` — modify (`Container.stats`)
- `services/api/cotraining/http/stats.py` — add (router: stats, recap, forfeits, settle)
- `services/api/cotraining/http/__init__.py` — modify (`include_router(stats.router)`, docstring line)
- `services/api/tests/fakes.py` — modify (`InMemoryStatsStore`, `FakeUnitOfWork.stats` with snapshot and rollback)
- `services/api/tests/app/stats_support.py` — add (synthetic pact, sessions and events builders)
- `services/api/tests/app/test_stats_mapper.py` — add
- `services/api/tests/app/test_stats_projection.py` — add (through real commands and tick: idempotence, replay equals live, streak states)
- `services/api/tests/app/test_stats_service.py` — add (stats, recap, ledger, settle)
- `services/api/tests/http/test_stats_routes.py` — add (members only, 404 non-member, settle refusals)
- `services/api/tests/http/test_pact_membership.py` — modify (`MEMBER_ROUTES` gains the four routes)
- `services/api/tests/db/test_stats_migration.py` — add (0007 up/down, columns, no counter columns)
- `services/api/tests/db/test_stats_events.py` — add (one event per command, replay equals live, advisory-lock concurrency, settle as `ct_api`)
- `services/api/tests/db/test_migration_admin.py` — modify (head `0006` -> `0007` at `:115`, `:141`; table list; a `0007-without-schema-create` STRIPPED case after `:205`; docstring "0001 to 0006" at `:6`, `:241`)
- `services/api/tests/db/test_migration.py:116`, `test_checkin_migration.py:44,160`, `test_identity_migration.py:203`, `test_outbox_migration.py:90,131`, `test_pact_migration.py:126`, `test_planning_migration.py:97,221` — modify (head pin `"0006"` -> `"0007"` only)
- `services/api/tests/test_composition.py` — modify (assert `container.stats` is a `StatsService`)
- `services/api/AGENTS.md` — modify (Conventions: a "Stats and projections" paragraph)
- `packages/contracts/openapi.json` and the generated TS client under `packages/contracts/` — regenerate
- `docs/DECISIONS.md` — modify (new section after `## W7 decisions (slice wp5-manual-checkin-api, 2026-12-27)`, before `## David's decisions` at `:501`)
- Read only: `api/cotraining/domain/{game_facts,xp,badges,reliability,streak,week_close}.py`, `api/cotraining/app/checkin/{commands,tick}.py`, `api/cotraining/app/pact/commands.py`, `api/alembic/versions/0006_checkin.py`, `api/cotraining/http/{checkin,deps,planning}.py`, `api/tests/db/{conftest,support}.py`, `api/tests/db/test_grants.py`, `api/tests/test_settings.py`, `api/tools/scan.py`

### Standards to follow

- `services/api/AGENTS.md` Conventions — one command one event; store = Protocol + SQL `text()` adapter + in-memory fake with snapshot; payloads carry ids, counts and instants only; refusals typed and mapped to 404/409.
- `0006_checkin.py:57-202` — expand-only revision, literal role names, `TABLES` owned by `ct_owner`, the guarded `GRANT CREATE ON SCHEMA public TO ct_owner` only for a non-superuser, downgrade revokes and drops, imports nothing from `cotraining`.
- `tools/scan.py` — no clock or random read outside the injected clock (AC-X4), no numeric literal equal to a settings default under `cotraining/` (AC-X1).
- `AGENTS.md` AC-X12 stop list — no money: `currency` and `amount_minor` are written by nothing and read by nothing.
- Synthetic names only (`user-synthetic-a`, `pact-demo-1`), AC-X10.

### External dependencies

- None new. PostgreSQL 16 (compose, port 4711), FastAPI, SQLAlchemy async and alembic already pinned in `services/api/uv.lock` (research §External).

## Adjacent Code

- `api/cotraining/app/events.py:47-70` `_HandlerView` — forwards `identity`, `pacts`, `outbox`, `planning`; unchanged: handlers never touch `stats`, only `run_command` does.
- `api/cotraining/app/checkin/commands.py:292,318,330` and `tick.py:140,178,213,278,415-423` — the nine sites that write the mapped events; unchanged (Alternative B rejected), the hook sees their events.
- `api/cotraining/app/pact/commands.py:440-470` `pact_completed` — unchanged; nothing calls `complete_due` from the tick (W4 decision 9), so the mapped branch is exercised by the fake and by a direct command call only.
- `api/cotraining/app/checkin/tick.py:344-431` week close writes `forfeit_entries`; unchanged: it keeps inserting rows; the new columns are nullable and defaulted null.
- `api/tests/app/test_events.py:33-58` and `tests/db/test_uow.py` — use `tests.fakes.FakeUnitOfWork` and the real SQL unit; both gain `stats` through steps 2.3 and 3.2, so neither test changes. If `test_uow.py` defines its own unit double, add `stats` to it (step 3.2).
- `api/cotraining/http/planning.py:` `/pacts/{pact_id}/weeks/{week_start}` — the recap route has one more segment (`/recap`), so no path shadowing.

## Simplest Version Considered

The smallest change meeting the requirements is Alternative C: store only `game_facts`, fold XP, badges, streak and reliability on every read, and replay = re-insert the facts. This plan adds `xp_entries` and `badge_awards` because the task asks for projection tables, a later recap or leaderboard queries them, and AC-6.6's "drop every projection table" then has real derived rows to compare; the cost is one per-pact rebuild in the command's transaction. It adds settle because AC-6.4 requires creditor-only settlement and it moves no money (research Open Decision 1).

## Implementation Checklist

### [ ] Phase 1: Schema and grants

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `api/alembic/versions/0007_game_projections.py` (`revision = "0007"`, `down_revision = "0006"`), copying `0006_checkin.py`'s structure: `game_facts` (PK `seq bigint` = the event's seq, `kind text` CHECK in `session_verified|session_missed|week_closed|pact_completed`, `pact_id uuid NOT NULL`, nullable `session_id`, `owner_id`, `verifier_id`, `week_start date`, `due_at`, `started_at`, `submitted_at`, `at timestamptz NOT NULL`, `snap_count int`, `succeeded bool`, `rescue_count int`, `length_weeks int`, `is_rescue bool`, one CHECK per kind on its required columns; index on `pact_id`, on `owner_id`, on `verifier_id`); `xp_entries` (`id bigserial` PK, `pact_id`, `kind`, `subject_id text`, `xp int`, `earned_by text`, UNIQUE `(pact_id, kind, subject_id, earned_by)`); `badge_awards` (`badge text`, `owner_kind text`, `owner_id text`, `at timestamptz`, `seq bigint`, PK `(badge, owner_kind, owner_id)`); `ALTER TABLE forfeit_entries ADD COLUMN currency char(3) NULL, amount_minor bigint NULL, settled_at timestamptz NULL, settled_by uuid NULL` plus CHECK `(settled_at IS NULL) = (settled_by IS NULL)`. No counter column anywhere. Grants (literal roles): `ct_api` and `ct_jobs` SELECT, INSERT on `game_facts`; SELECT, INSERT, DELETE on `xp_entries` and `badge_awards` (and USAGE on the `xp_entries` sequence); `ct_api` SELECT on `forfeit_entries` and UPDATE `(settled_at, settled_by)`; `ct_readonly` SELECT on the three tables and on the four new `forfeit_entries` columns. Downgrade revokes, drops the columns and the three tables. Guarded schema CREATE exactly as `0006:160-188`.
  - Why: research §Selected Approach "Tables"; task "non-superuser admin pattern"; AC-6.4, AC-6.6
  - Success: `alembic upgrade head` then `downgrade 0006` then `upgrade head` succeeds on compose Postgres; `test_alembic_revisions.py` passes
  - Validation: `uv run --directory services/api pytest tests/test_alembic_revisions.py`
- [ ] Step 1.2: Mirror step 1.1's grants in `api/cotraining/adapters/db/grants.py` (new table entries; `forfeit_entries` gains the `ct_api` SELECT and column UPDATE and the `ct_readonly` columns), and add one docstring line naming revision 0007.
  - Why: `tests/db/test_grants.py` compares this mapping with the database at head (research Evidence `grants.py`)
  - Success: `tests/db/test_grants.py` passes at head
  - Validation: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_grants.py` (compose Postgres up)
- [ ] Step 1.3: Move the head pin `"0006"` -> `"0007"` at `tests/db/test_migration.py:116`, `test_checkin_migration.py:44,160`, `test_identity_migration.py:203`, `test_outbox_migration.py:90,131`, `test_pact_migration.py:126`, `test_planning_migration.py:97,221`; in `test_migration_admin.py` move `:115`, `:141`, add the three tables in one appended line beside `CHECKIN_TABLES`, add one `pytest.param("0007_game_projections.py", id="0007-without-schema-create")` STRIPPED case after `:205`, and change "0001 to 0006" to "0001 to 0007" at `:6` and `:241`. One-line edits only (sibling rebase).
  - Why: task "head pin and table list moved"; research §Risks "Revision id"
  - Success: `grep -rn '"0006"' services/api/tests/db` shows only lines that test revision 0006 itself (downgrade targets), no head assert
  - Validation: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db -k migration`
- [ ] Step 1.4: Add `api/tests/db/test_stats_migration.py`: upgrade to 0007 adds the tables and columns; a `forfeit_entries` row written at 0006 reads null currency, amount, settled; no column named `streak`, `xp`, `level`, `reliability`, `badge_count` or `*_total` on any of the three tables (AC-6.6 by schema); downgrade to 0006 removes them.
  - Why: AC-6.4, AC-6.6; convention one migration test per revision
  - Success: the test passes; it fails if a counter column is added
  - Validation: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_stats_migration.py`

### [ ] Phase 2: Ports, mapper, projector, fake

<!-- parallelizable: false -->

- [ ] Step 2.1: In `api/cotraining/app/ports.py` add `StatsStore` (Protocol): `insert_fact(fact) -> bool` (`ON CONFLICT (seq) DO NOTHING`, returns whether inserted), `facts_for_pact(pact_id)`, `facts_for_users(user_ids)` (owner or verifier), `lock_pact(pact_id)`, `replace_xp(pact_id, entries)`, `replace_pact_badges(pact_id, awards)`, `replace_user_badges(user_id, awards)`, `xp_entries(pact_id)`, `badges(owner_kind, owner_ids)`, `forfeits(pact_id)`, `forfeit(entry_id)`, `settle_forfeit(entry_id, by, at) -> bool`, plus the record dataclass `ForfeitRecord` (no `currency`/`amount_minor` attribute: no code reads them, AC-6.4). Add `stats: StatsStore` to the `UnitOfWork` protocol (`ports.py:38-82`). Facts are stored and returned as the domain `game_facts` types.
  - Why: research §Pattern reference (store protocol); §Implementation impact
  - Success: `mypy` strict passes
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 2.2: Add `api/cotraining/app/stats/mapper.py` with a pure `map_event(event_type, payload, occurred_at, seq, session, pact) -> GameFact | None`: `session_verified` -> `SessionVerifiedFact` (`verifier_id` = payload `by`, `due_at` = session `slot_start_at`, `started_at`, `submitted_at` = session `ended_at`, `verified_at` = `occurred_at`, `snap_count` from the row); `session_missed` -> `SessionMissedFact` (`due_at` = `slot_start_at`, `missed_at` = `occurred_at`); `week_closed` -> `WeekClosedFact` (`week_start`, `succeeded` = payload `outcome` is the success value, `at` = `occurred_at`); `pact_completed` -> `PactCompletedFact` (`length_weeks` from the pact row); any other type -> `None`. `is_rescue=False  # rescue: wp5-rescue-api` and `rescue_count=0  # rescue: wp5-rescue-api`, one marked line each. Where a session timestamp the fact needs is null on the row (for example a manual check-in without `started_at`), use `occurred_at` and say so in a docstring line. No clock read.
  - Why: research §Selected Approach "Feed", Evidence `game_facts.py`, `commands.py:96-109`; §Risks "Mapper lines for rescue"; Assumption 1
  - Success: `test_stats_mapper.py` (step 4.1) passes for each mapped type and for an unmapped one
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_mapper.py`
- [ ] Step 2.3: Add `api/cotraining/app/stats/projector.py`: `apply_event(uow, event, seq, occurred_at)` looks the event type up; for an unmapped type return; else load the session row (planning store) and pact row (pact store) it needs, `map_event`, `uow.stats.insert_fact`; if newly inserted, `rebuild_pact(uow.stats, pact_id, settings)`. `rebuild_pact`: `lock_pact` (advisory xact lock), `facts_for_pact`, `fold_xp` -> `replace_xp`; `fold_badges` over the pact facts -> `replace_pact_badges` for pact-owned badges; for each user the fact touches (owner, verifier), `facts_for_users([user])` -> `fold_badges` -> `replace_user_badges` (research Open Decision 3). Wire it in `api/cotraining/app/events.py` between `seq = await uow.append(event, occurred_at)` and `await uow.commit()` as one call `await project(uow, event, seq, occurred_at)`; `project` is injected so `events.py` gains one import and one line. `fold_xp`/`fold_badges` need `Settings`: pass the settings through `run_command`'s existing caller-free path by having `apply_event` take settings from a module-level default the composition sets, or (preferred) let `UnitOfWork.stats` carry its `Settings` so `run_command`'s signature does not change. Choose the latter.
  - Why: research §Selected Approach "Feed", §Rationale (advisory lock, idempotent by PK); AC-X2, AC-X3
  - Success: an exception inside `apply_event` rolls the command back (fake test); a second `apply_event` of the same seq changes no row
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_projection.py tests/app/test_events.py`
- [ ] Step 2.4: Add `api/cotraining/app/stats/replay.py`: `replay_projections(conn_or_store, events, settings)` empties `game_facts`, `xp_entries`, `badge_awards`, maps every event of `events` (an iterable of `(seq, type, payload, occurred_at)` in `seq` order) with the same `map_event`, inserts the facts and calls the same `rebuild_pact` per touched pact, and the same user-badge rebuild per touched user. The SQL event reader lives in `adapters/db/stats.py` and runs as the owner/admin login (research Open Decision 2); no app role gains a read on `domain_events`.
  - Why: AC-6.6; research §Selected Approach "Replay"
  - Success: the replay-equals-live tests (steps 4.2, 5.2) pass
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_projection.py -k replay`
- [ ] Step 2.5: Add `InMemoryStatsStore` to `api/tests/fakes.py` (same methods, `insert_fact` idempotent by seq, `lock_pact` a no-op) and `FakeUnitOfWork.stats`, included in the snapshot on `__aenter__` (`:813`) and restored on `rollback` (`:846`), as the other stores are.
  - Why: research Evidence `tests/fakes.py:762-830`; §Risks "Test doubles"
  - Success: existing `tests/app` suites still pass unchanged
  - Validation: `uv run --directory services/api pytest tests/app`

### [ ] Phase 3: SQL store, unit of work, service, routes

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `api/cotraining/adapters/db/stats.py` implementing `StatsStore` with `text()` SQL (`INSERT ... ON CONFLICT (seq) DO NOTHING RETURNING seq`; `SELECT pg_advisory_xact_lock(hashtext(:pact_id))`; `DELETE` + multi-row `INSERT` for the replace methods; `UPDATE forfeit_entries SET settled_at, settled_by WHERE id = :id AND settled_at IS NULL`), and `read_events_for_replay(conn)` streaming `domain_events` in `seq` order for the owner login.
  - Why: research §Pattern reference `adapters/db/planning.py`
  - Success: `tests/db/test_stats_events.py` passes
  - Validation: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_stats_events.py`
- [ ] Step 3.2: Add the `stats` property to `api/cotraining/adapters/db/uow.py` (as `planning`, `:52-81`), constructed with the unit's `Settings`; add `stats` to any unit double in `tests/db/test_uow.py`.
  - Why: research Evidence `uow.py:52-81`
  - Success: `tests/db/test_uow.py` passes
  - Validation: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_uow.py`
- [ ] Step 3.3: Add `api/cotraining/app/stats/service.py` `StatsService(uow_factory, clock, settings)`: `pact_stats(user, pact_id)` returns XP total and `level_for` from `xp_entries`, `streak` = `fold_streak` over closed-week facts, `streak_state` from `StreakInputs` built per research Open Decision 4 and `streak_state(..., now=clock.now(), settings=)`, `milestone` when the count is in `streak_milestones`, per-member `reliability(facts, user, as_of=now)`, badges; `week_recap(user, pact_id, week_start)` per research Open Decision 6 (per member target, verified, missed, reliability at week end; week status, `closed_at`, `streak_after`; XP earned in the week; the week's forfeit entries; no snap field); `forfeits(user, pact_id)` (id, week_start, user_id, creditor_id, forfeit_text, created_at, settled_at, settled_by; never currency or amount); `settle(user, pact_id, entry_id)` as a `run_command` writing one `forfeit_settled` event (payload `pact_id`, `entry_id`, `by`), refusing `ForfeitNotFound` (unknown or another pact's entry) and `ForfeitConflict("not_creditor" | "already_settled")`. Membership is checked by the router (`require_member`); the service re-checks membership for settle.
  - Why: AC-6.4, AC-6.7, AC-6.5 (snap part out); research §Selected Approach "Reads"
  - Success: `tests/app/test_stats_service.py` passes
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_service.py`
- [ ] Step 3.4: Add `Container.stats` in `api/cotraining/composition.py` and assert it in `tests/test_composition.py` (one line beside `:190`).
  - Why: research Evidence `composition.py:73-199`
  - Success: `tests/test_composition.py` passes
  - Validation: `uv run --directory services/api pytest tests/test_composition.py`
- [ ] Step 3.5: Add `api/cotraining/http/stats.py` (prefix `/v1`, `current_user`, 401/503 responses as `http/checkin.py:28-45`): `GET /pacts/{pact_id}/stats` (`getPactStats`), `GET /pacts/{pact_id}/weeks/{week_start}/recap` (`getWeekRecap`), `GET /pacts/{pact_id}/forfeits` (`listForfeits`), `POST /pacts/{pact_id}/forfeits/{entry_id}/settle` (`settleForfeit`); each depends on `require_member`; refusals map to 404 (one body) and 409 (code as `detail`). Response models carry no snap and no amount field. Include the router in `http/__init__.py` after `checkin` and add one docstring line.
  - Why: task "stats and weekly recap read endpoints (pact members only)"; research §Conventions Observed
  - Success: `tests/http/test_stats_routes.py` and `test_pact_membership.py` pass
  - Validation: `uv run --directory services/api pytest tests/http`

### [ ] Phase 4: Fake-backed tests

<!-- parallelizable: false -->

- [ ] Step 4.1: Add `tests/app/stats_support.py` and `tests/app/test_stats_mapper.py`: one case per mapped type, one unmapped type -> `None`, the null-timestamp fallback, `is_rescue` false.
  - Why: research §Risks "Hook failure blocks commands"
  - Success: passes
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_mapper.py`
- [ ] Step 4.2: Add `tests/app/test_stats_projection.py`, driving the real `CheckInService` commands and `CheckInTick` steps (approve, auto-approve, end below minimum, dispute twice, mark missed, close week) and a direct `pact_completed`: rows appear in the fake tables; applying the same event twice and running a tick step twice leave identical rows and event count (AC-X3); a raising projector rolls back the command and its event (AC-X2); **replay equals live**: snapshot the three tables, replay the fake's recorded events, compare equal. One test per `streak_state` (`building`, `at_risk`, `rescued` unreachable until rescue so asserted absent, `lost`) and a `milestone`, frozen clock, replayed from events, the same answer for both members (AC-6.7).
  - Why: AC-6.6, AC-6.7, AC-X2, AC-X3; task negative control 1
  - Success: passes; removing one event from the replay input makes the replay-equals-live test fail
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_projection.py`
- [ ] Step 4.3: Add `tests/app/test_stats_service.py` (stats values, recap contents, ledger hides amount, settle by creditor writes one event, non-creditor 409 `not_creditor`, second settle 409 `already_settled`, other pact's entry 404) and `tests/http/test_stats_routes.py` (member 200, **non-member 404 on stats**, recap, forfeits, settle); add the four routes to `MEMBER_ROUTES` in `tests/http/test_pact_membership.py:33` in one appended block.
  - Why: AC-6.4, AC-X7; task negative control 2
  - Success: passes; letting `require_member` pass a non-member on `/stats` makes the non-member test fail
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_service.py tests/http`

### [ ] Phase 5: Database twins

<!-- parallelizable: false -->

- [ ] Step 5.1: In `tests/db/test_stats_events.py`, as `ct_api` and `ct_jobs` (support in `tests/db/support.py`): each mapped command writes exactly one `domain_events` row and its fact row in the same transaction; settle as `ct_api` writes one event and sets `settled_*`; `ct_api` cannot UPDATE `currency` or `amount_minor`.
  - Why: AC-X2, AC-6.4; research §Conventions "database twin"
  - Success: passes
  - Validation: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_stats_events.py`
- [ ] Step 5.2: In the same file: seed a synthetic pact through commands, read the three tables, run `replay_projections` as the owner login, read again, assert identical rows (AC-6.6); two concurrent sessions rebuilding one pact (two commands committing in parallel) leave the rows a sequential run gives (advisory lock).
  - Why: AC-6.6; research §Risks negative control 3
  - Success: passes; removing the `lock_pact` call makes the concurrency test fail (duplicate key or extra rows)
  - Validation: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_stats_events.py`

### [ ] Phase 6: Docs and contract

<!-- parallelizable: false -->

- [ ] Step 6.1: Add a "Stats and projections" paragraph to `services/api/AGENTS.md` Conventions (the hook, one mapper, rebuild per pact under advisory lock, replay as owner, no counter columns, no code reads `currency`/`amount_minor`, rescue lines marked).
  - Why: CLAUDE.md non-negotiable 7 (docs ship with code)
  - Success: the paragraph exists and names `app/stats/`
  - Validation: `(manual verification)`
- [ ] Step 6.2: Append `## W7 decisions (slice wp6-projections-stats-api, 2026-12-27)` to `docs/DECISIONS.md` directly after the `wp5-manual-checkin-api` section, before `## David's decisions`, recording the six decisions under Open Decisions below and the rejected alternatives A to D in one line each.
  - Why: task file ownership
  - Success: `grep -n "W7 decisions (slice wp6-projections-stats-api" docs/DECISIONS.md` finds one line
  - Validation: `grep -n "wp6-projections-stats-api" docs/DECISIONS.md`
- [ ] Step 6.3: Regenerate the contract.
  - Why: task "Regenerate packages/contracts"; AC-X6
  - Success: `npm run check -w @cotraining/contracts` exits 0 and the schema lists the four new operations
  - Validation: `npm run generate -w @cotraining/contracts && npm run check -w @cotraining/contracts`

### [ ] Phase 7: Validation

<!-- parallelizable: false -->

- [ ] Step 7.1: Install and run project-wide validation with the slice staged (`git -C C:/dev/af-wt/wp6-projections-stats-api add -A` is staging only, never a commit)
  - Commands: `uv sync --project services/api`, `npm ci`, `node scripts/check.mjs --full` (sets `COTRAINING_REQUIRE_DB=1`, brings compose Postgres up and down on ports 4710-4714)
- [ ] Step 7.2: Negative controls, each restored with `git checkout -- <file>` and the check rerun green: (a) in the replay test feed `events[1:]` -> the replay-equals-live tests fail; (b) make `require_member` return without checking for `/stats` -> the non-member stats test fails; (c) remove the `lock_pact` call in `rebuild_pact` -> the concurrency test fails. Record each failing output in the changes log.
- [ ] Step 7.3: Fix minor issues inline (ruff, format, mypy, scan literals)
- [ ] Step 7.4: For anything beyond minor: stop, document, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- Full check green with the slice staged — Command: `node scripts/check.mjs --full` — Traces to: task Verification
- Replay equals live, fake and database — Command: `uv run --directory services/api pytest tests/app/test_stats_projection.py tests/db/test_stats_events.py` (with `COTRAINING_REQUIRE_DB=1`) — Traces to: AC-6.6
- Idempotent projection (same event or tick step twice leaves rows and event count) — Command: `uv run --directory services/api pytest tests/app/test_stats_projection.py -k idempot` — Traces to: AC-X3
- Non-members get 404 on all four routes — Command: `uv run --directory services/api pytest tests/http/test_pact_membership.py tests/http/test_stats_routes.py` — Traces to: task "pact members only", AC-X7
- Only the creditor settles; ledger exposes no amount — Command: `uv run --directory services/api pytest tests/app/test_stats_service.py` — Traces to: AC-6.4
- Head is 0007 and the admin path works for a non-superuser — Command: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_migration_admin.py` — Traces to: task revision requirement
- Settings count unchanged — Command: `uv run --directory services/api pytest tests/test_settings.py` — Traces to: research §Implementation impact
- Contract regenerated and current — Command: `npm run check -w @cotraining/contracts` — Traces to: task

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The three negative controls failed as described and were restored — How to verify: read the changes log's recorded outputs and `git -C <worktree> status` shows no leftover edit — Traces to: task negative controls
- No edit under `apps/` or `infra/`, no remote, no push — How to verify: `git -C <worktree> diff --stat main` lists only owned paths — Traces to: task file ownership, D6

## Testing

Characterisation first: before Phase 2 edits `events.py`, run `uv run --directory services/api pytest tests/app tests/http` green on the base and keep it green after each phase; the existing command tests (`test_checkin_commands.py`, `test_checkin_tick.py`, `test_pact_commands.py`, `test_events.py`) are the preserved-behaviour net for the hook, which must change no response and no event count. New suites: `tests/app/test_stats_mapper.py`, `test_stats_projection.py`, `test_stats_service.py`, `tests/http/test_stats_routes.py`, `tests/db/test_stats_migration.py`, `test_stats_events.py`. Negative controls: step 7.2 (a), (b), (c).

Why it was not caught: N/A - new work, no defect.

## Falsifiable Verification

- Live projection and replay give identical rows. Fails when: `test_stats_projection.py` or `test_stats_events.py` replay test reports differing `xp_entries`/`badge_awards`/`game_facts` rows, as it must when one event is dropped.
- Applying an event twice changes nothing. Fails when: the idempotence test shows a second `xp_entries` row or a changed event count.
- A projection error rolls back the command. Fails when: after a raising projector, the fake or database still holds the command's event or state change.
- Only members read stats, recap and ledger. Fails when: a non-member request to any of the four routes returns anything but 404.
- Only the creditor settles, once. Fails when: a non-creditor settle returns 200, or a second settle writes a second `forfeit_settled` event.
- No counter column exists. Fails when: `test_stats_migration.py` finds a `streak`, `xp`, `level`, `reliability` or `*_total` column.
- Concurrent rebuilds serialise. Fails when: the concurrency test sees a duplicate-key error or more rows than the sequential run.

## Bug Class and Guard

N/A - new work, not a bug fix.

## Risks

- Hook bug blocks every check-in — Mitigation: Phase 4 drives every mapped event through the real commands and tick; characterisation suites stay green after each phase.
- Revision collision with `wp5-rescue-api` (both want `0007`) — Mitigation: take `0007`; every pin is a one-line edit; the second to land renumbers (Out of Scope here, noted in DECISIONS).
- `ct_jobs` lacks a privilege the hook needs in the tick (pact row for `length_weeks`, `game_facts` for cross-pact badges) — Mitigation: the tick never emits `pact_completed` today; grant `ct_jobs` SELECT on the new tables; `test_checkin_events.py` runs tick steps as `ct_jobs` and will fail loudly if a grant is missing.
- A session timestamp is null at a terminal state — Mitigation: mapper falls back to `occurred_at`, identical live and on replay.
- Rescue later mutates a missed session (Assumption 1 breaks) — Mitigation: the marked lines and a DECISIONS note; the rescue slice owns revisiting.
- Literal scan trips on milestone or threshold numbers — Mitigation: read every threshold from `Settings`; none duplicated in code.

## Open Decisions (resolve before implementing)

Resolved unattended by the research's recommendations; af-gate may override any.

- Settle in scope — Recommended: include (creditor-only `POST .../settle`, `forfeit_settled` event, `settled_at`/`settled_by`; a mark on a text forfeit, no money, so no AC-X12 stop). Impact if deferred: drop step 3.3's settle, the route and the settle tests; AC-6.4's creditor clause stays open.
- Who runs replay — Recommended: the owner/admin login, as a library function `replay_projections` and a documented command in `services/api/AGENTS.md`, no new entrypoint and no new `domain_events` grant. Impact if deferred: none on this slice; a hosted replay waits for an ops decision.
- User-owned badges across pacts — Recommended: rebuild a touched user's badges over facts where the user is owner or verifier, across pacts. Impact if deferred: `first_verified_session` would be awarded per pact.
- `streak_state` inputs — Recommended: for the current locked week (latest locked week whose local end is not past), each current member's session in `planned`, `due`, `live` or `disputed` owes until the week's local end; `verified_since_close` = any verified fact after the last closed week's `closed_at`; `rescue_used_this_week` = false until rescue. Impact if deferred: `at_risk` has no rule.
- `pact_completed` wiring — Recommended: map it, leave the tick alone (W4 decision 9). Impact if deferred: no completed-pact XP or badge until a later slice wires `complete_due`.
- Recap contents — Recommended: per member target, verified, missed, reliability at week end; week status, `closed_at`, `streak_after`; XP earned in the week; the week's forfeits; no snap field. Impact if deferred: recap shape changes later, contract regenerated again.
- Settle refusal codes — Recommended: 409 `not_creditor`, 409 `already_settled`, 404 for an unknown or other pact's entry (existing 404/409 convention). Impact if deferred: none.

## Out of Scope

- `apps/`, `infra/` — Reason: task file ownership.
- Rescue (AC-5.6), `is_rescue`/`rescue_count` beyond the marked lines — Reason: `wp5-rescue-api` owns it.
- Snaps, best snap and the recap card image (AC-6.5) — Reason: none exist pre-gate (D6); W15 `wp6-mobile-recap`.
- Any read or write of `currency`/`amount_minor`, any money flow — Reason: E6-4, AC-X12, WP11 after counsel.
- Wiring `complete_due` or `expire_pauses` into the tick — Reason: W4 decision 9; needs `ct_jobs` UPDATE on `pacts`.
- Hosted `ct_jobs` login, any cloud run of replay — Reason: W7 decision 14; D6 no cloud.
- Renumbering after the sibling lands — Reason: done at rebase by whichever slice lands second.
- Commit, push, merge — Reason: the main session and David own them.
