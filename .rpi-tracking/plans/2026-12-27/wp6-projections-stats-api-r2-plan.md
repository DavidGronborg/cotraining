<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp6-projections-stats-api-r2 | agent: plan:wp6-projections-stats-api-r2 -->
# Implementation Plan: wp6-projections-stats-api-r2 (round 2: revision 0008, conflict markers, rescue in projections, stats and recap)

**Research:** `.rpi-tracking/research/2026-12-27/wp6-projections-stats-api-r2-research.md`
**Round 1 (reference, read only):** `.rpi-tracking/{research,plans,changes}/2026-12-27/wp6-projections-stats-api-*.md`
**Date:** 2026-12-27
**Worktree:** `C:/dev/af-wt/wp6-projections-stats-api-r2` (repo cotraining, branch `run/wp6-projections-stats-api-r2`, base main `40c4f6c`). Every path below is relative to it; every git command is `git -C C:/dev/af-wt/wp6-projections-stats-api-r2`. Commands come from the repository's `CLAUDE.md`.
**Task kind:** new - STAGE-INPUT `taskKind`; the slice adds persistence, replay and routes that main does not have
Recurrence verdict: DOWN - class "game stats silently disagree with the week close's rescue counting"; mechanism: stats tests drive the real rescue claim, approve and week close and assert the projected counts equal the close's own tally, live and after replay

Unattended (wf-wave): nobody could be asked. Each research open decision is taken as its recommendation and listed under Open Decisions. Round 1's plan finished every step (`[x]` 1.1 to 7.4 in its changes log). The only work round 1 left behind is what main's rescue landing broke, and that is this plan.

## Overview

Rename round 1's revision to `0008` after main's `0007_rescue`, resolve the four staged conflict markers keeping both sides, and make the mapper, projector, stats service and recap count rescued sessions the way main's week close does, with tests through the real rescue commands, replay and the regenerated contract.

## Objectives

### User Requirements

- "rename round 1's 0007_game_projections to 0008_game_projections with down_revision 0007_rescue (one linear head), and move test_migration_admin.py's head pin, revision range and table list" — Source: task (1)
- "resolve the conflict markers staged in services/api/AGENTS.md (3) and services/api/tests/db/test_migration_admin.py (1) keeping both main's and the slice's content; docs/DECISIONS.md is already keep-both" — Source: task (2)
- "projections, the forfeit ledger, stats and the weekly recap must count rescued sessions the way main's week close does (verified plus rescued; forfeit entries per AC-5.8), fed from the rescue events wp5-rescue-api emits, and replay must reproduce them" — Source: task (3)
- "regenerate packages/contracts from the combined API (do not hand-merge the generated files) and keep any new response field optional in the client type" — Source: task (4)
- "finish anything round 1's plan left undone and write the changes log" — Source: task (5)
- "Projection updates idempotent (AC-X3)" — Source: task
- File ownership: `services/api/`, `packages/contracts` (generated), the slice's own DECISIONS section; never `apps/` or `infra/` — Source: task
- Bounds (D6): synthetic only, no secrets, no cloud, no git remote, no push, no network I/O — Source: task
- Verification: `node scripts/check.mjs --full` exits 0 with the slice staged; three negative controls (replay drops an event; non-member reads stats; rescue dropped from the feed), restored with `git checkout --` — Source: task

### Derived Objectives

- A verified rescue row maps to `SessionVerifiedFact(is_rescue=True)` — Derived from: research §Selected Approach 2
- A rescue row's `session_missed` maps to no fact, so the rescuer's reliability is untouched (W3 item 5, `reliability.py:11-13`) — Derived from: research §Selected Approach 3
- `WeekClosedFact.rescue_count` = the week's planned sessions with status `rescued` — Derived from: research §Selected Approach 4, Open Decision 1
- `streak_state` reads open rescue rows and open rescue windows as owed, and `rescue_used_this_week` from a verified rescue in the current week (AC-6.7) — Derived from: research §Selected Approach 5, Open Decision 2
- The recap gains an optional `rescued` count per member and counts rescue rows' XP in its week — Derived from: research §Selected Approach 6, Open Decision 3
- The forfeit ledger stays main's close's output; tests prove a rescue-saved week writes none and replay leaves the ledger alone — Derived from: research §Selected Approach 7
- No new settings key, so `tests/test_settings.py`'s key count does not move — Derived from: research §Selected Approach (rescue values come from existing `Settings`, Assumption 2)

## Root Cause and Fix

N/A - new work (task kind new); round 2 integrates a landed sibling, it does not fix a defect.

## Context

### Files this plan touches

Revision and migration tests:

- `services/api/alembic/versions/0007_game_projections.py` — rename (git mv) to `services/api/alembic/versions/0008_game_projections.py` and modify
- `services/api/alembic/versions/0007_rescue.py` — read-only reference (`revision`, `down_revision`, downgrade refusal)
- `services/api/tests/db/test_migration_admin.py` — modify (marker, head pins, STRIPPED id, comments)
- `services/api/tests/db/test_stats_migration.py` — modify (0006 to 0007 seeds and downgrade target, 0007 to 0008 head pins)
- `services/api/tests/db/test_checkin_migration.py`, `test_identity_migration.py`, `test_migration.py`, `test_outbox_migration.py`, `test_pact_migration.py`, `test_planning_migration.py`, `test_rescue_migration.py` — modify (head pin `"0007"` to `"0008"` only)
- `services/api/cotraining/adapters/db/grants.py`, `services/api/cotraining/adapters/db/stats.py`, `services/api/tests/db/test_stats_events.py` — modify (docstring/comment "revision 0007" for the game projections becomes 0008)

Rescue integration:

- `services/api/cotraining/app/stats/mapper.py` — modify (`is_rescue`, rescue miss, `Needs.WEEK`, `rescue_count` argument, docstring)
- `services/api/cotraining/app/stats/projector.py` — modify (`fact_for` reads the week's sessions)
- `services/api/cotraining/app/stats/service.py` — modify (`_owed`, `rescue_used_this_week`, recap)
- `services/api/cotraining/app/stats/model.py` — modify (`MemberRecapView.rescued`)
- `services/api/cotraining/http/stats.py` — modify (`MemberRecapResponse.rescued`)
- `services/api/cotraining/app/checkin/rescue.py` — read-only reference (`week_rescue_counts`, `rescue.py:141-168`)
- `services/api/cotraining/app/checkin/tick.py` — read-only reference (`close_week`, `tick.py:378-452`)
- `services/api/cotraining/app/checkin/commands.py` — read-only reference (rescue claim and approve)
- `services/api/cotraining/domain/xp.py`, `reliability.py`, `badges.py`, `streak.py` — read-only reference (the folds, not edited)
- `services/api/cotraining/app/ports.py` — read-only reference (`PlanningStore.sessions`, `rescue_sessions`, `session`; `PlannedSessionRecord.rescue_of`)
- `services/api/tests/fakes.py` — modify only if the fake planning store lacks a read the projector now calls (research: "only if the stats fake needs a handle")

Tests:

- `services/api/tests/app/stats_support.py` — modify (a rescue helper: miss, claim, verify, advance past the rescue window)
- `services/api/tests/app/test_stats_mapper.py` — modify (rescue cases)
- `services/api/tests/app/test_stats_projection.py` — modify (replace `test_rescued_is_not_reachable_before_rescue` at `:297`; rescue cases; replay with rescue)
- `services/api/tests/app/test_stats_service.py` — modify (recap `rescued`, perfect week vs rescued week)
- `services/api/tests/http/test_stats_routes.py` — modify (recap body carries `rescued`)
- `services/api/tests/test_openapi.py` — modify (pin `MemberRecapResponse.rescued` optional, as `:33-42` pins `WeekResponse.rescues`)

Docs and contract:

- `services/api/AGENTS.md` — modify (3 markers; stats bullet's rescue sentence)
- `docs/DECISIONS.md` — modify the slice's own section only (`## W7 decisions (slice wp6-projections-stats-api, 2026-12-27)`, line 576 on)
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated, never hand-edited
- `.rpi-tracking/changes/2026-12-27/wp6-projections-stats-api-r2-changes.md` — add (the implement phase's log)

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` (repository) — commands, boundaries, migration rules, the stats and rescue conventions
- `docs/DECISIONS.md` W7 sections wp5-manual-checkin-api, wp5-rescue-api (items 1, 3, 7, 8, 9, 12, 14) and wp0-hosted-jobs-db — rescue shape, close wait, revision ordering, optional contract fields
- Revision files import nothing from `cotraining`; literal role names; guarded CREATE grant only where ownership changes (`0007_rescue.py:21-25`)
- The mapper stays pure: rows passed in, no clock (`mapper.py:19`)
- Payloads carry ids, counts and instants only; refusals are typed exceptions

### External dependencies

- None new. Python 3.12, FastAPI, SQLAlchemy, Alembic and PostgreSQL 16 as pinned; Node workspaces for the contract (`npm ci`).

## Adjacent Code

- `app/checkin/tick.py:401-413` — the close's own `verified` and `week_rescue_counts` tally; the projection must equal it. Not changed (rescue slice's file, landed and reviewed).
- `app/checkin/commands.py:228-247,428-447,498-537` — rescue claim and approve write `rescue_claimed` and one `session_verified` with `rescued_session_id`; the original's flip writes no event. Not changed: the row join reads `rescue_of` and status instead (research Alternative A rejected).
- `domain/xp.py:110-125,149`, `domain/reliability.py:51-57`, `domain/badges.py:85-86` — already read `is_rescue` and `rescue_count`. Not changed: the mapper feeds them (Alternative C rejected).
- `adapters/db/stats.py:367-369` — replay clears only the three projection tables; `forfeit_entries` rows stay. Not changed; a test pins it.
- `adapters/db/planning.py:130` — `rescue_sessions` SQL. Read only.
- `tests/test_openapi.py:33-42` — the optional-field pin for `WeekResponse.rescues`; the new `rescued` field gets a sibling pin.

## Simplest Version Considered

Rename the revision, resolve the markers, flip the two marked lines (`is_rescue = session.rescue_of is not None`, `rescue_count` from the week's rescued sessions) and fix the one failing test. That leaves three wrong numbers: a rescue row's miss would lower the rescuer's reliability (AC-5.6, W3 item 5), `streak_state` would never show `rescued` or count an open rescue window as owed (AC-6.7), and the recap would show a rescued session nowhere. So the plan adds the rescue-miss drop, the service's two inputs and the recap's optional `rescued` field, each pinned by a test through the real rescue commands. Nothing beyond that: no payload change, no new column, no new setting.

## Implementation Checklist

### [ ] Phase 1: Revision 0008 and the conflict markers

<!-- parallelizable: false -->

- [ ] Step 1.1: Install, then `git mv services/api/alembic/versions/0007_game_projections.py services/api/alembic/versions/0008_game_projections.py`; set `Revision ID: 0008`, `Revises: 0007`, `revision = "0008"`, `down_revision = "0007"`, and change docstring prose "0001 to 0007" / "revision 0007" that names this revision to 0008. Tables, grants and the guarded CREATE grant unchanged.
  - Why: task (1); research §Selected Approach 1; `0007_rescue.py:30-31`
  - Success: `uv run --directory services/api alembic heads` prints one head, `0008`
  - Validation: `uv sync --project services/api && npm ci && uv run --directory services/api alembic heads`
- [ ] Step 1.2: Resolve the marker in `services/api/tests/db/test_migration_admin.py:6-12` keeping both: the docstring says revisions 0001 to 0006 and 0008 grant the CREATE, "0007, W7's rescue, changes no ownership and needs no such grant", "0008 W7's game projections". Move the head asserts at `:120` and `:147` to `("0008",)`; change the STRIPPED case at `:215-218` to `"0008_game_projections.py"`, `id="0008-without-schema-create"`; change the comment at `:254` to "0001 to 0008". Keep `STATS_TABLES` beside `CHECKIN_TABLES`.
  - Why: task (1), (2); research §Evidence Conflicts, §Selected Approach 8
  - Success: `grep -c "<<<<<<<\|>>>>>>>\|=======" services/api/tests/db/test_migration_admin.py` prints 0; the file collects
  - Validation: `uv run --directory services/api pytest tests/db/test_migration_admin.py --collect-only -q`
- [ ] Step 1.3: Resolve the three markers in `services/api/AGENTS.md` keeping both: `:5-9` one overview paragraph naming main's rescue route and week close and the slice's stats routes (main's text, then the slice's "and the game projections (...)" clause); `:54-58` one Migrations paragraph reading "revisions 0001 to 0006 and 0008 grant `ct_owner` CREATE on `public` only for their ownership changes (0007 changes no ownership and grants none)"; `:101-105` both Conventions bullets, Rescue first, then Stats and projections.
  - Why: task (2); research §Selected Approach 8
  - Success: no marker line left; both bullets present once
  - Validation: `grep -cE "^(<<<<<<<|=======|>>>>>>>)" services/api/AGENTS.md` prints 0; `grep -c "^- \*\*Rescue\*\*\|^- \*\*Stats and projections\*\*" services/api/AGENTS.md` prints 2
- [ ] Step 1.4: Move every "upgrade head" pin `"0007"` to `"0008"`: `tests/db/test_checkin_migration.py:44,160`, `test_identity_migration.py:203`, `test_migration.py:116`, `test_outbox_migration.py:90,131`, `test_pact_migration.py:126`, `test_planning_migration.py:97,221`, `test_rescue_migration.py:44,88,111` (`:88` reads the version after a refused downgrade rolled back, so it is the head). Keep `test_rescue_migration.py:50,87,94,95` (downgrade targets `"0006"`) and rename the test at `:42` to `test_head_is_0008_and_...` only if its name states the head (it does: rename it). One-line edits each.
  - Why: research §Evidence head pins; Risk "two heads until the rename"
  - Success: `git grep -n '== "0007"' -- services/api/tests/db` lists only lines that deliberately stop at 0007 (none expected outside `test_stats_migration.py` after step 1.5)
  - Validation: `git grep -n '"0007"' -- services/api/tests/db`
- [ ] Step 1.5: In `tests/db/test_stats_migration.py` (`:26-27,47,56-57,88,117,138-142,156`): seeds and downgrade target `"0006"` become `"0007"`, head pins `"0007"` become `"0008"`, test names and docstrings that say 0006/0007 follow. No rescue row is seeded, so 0007's downgrade refusal is not reached.
  - Why: research §Selected Approach 1, Risk "downgrade through 0007"
  - Success: the file names 0007 only as the pre-revision state and 0008 as head
  - Validation: `git grep -n "000[678]" -- services/api/tests/db/test_stats_migration.py`
- [ ] Step 1.6: Change the docstring/comment "revision 0007" that names the game projections to "revision 0008" at `cotraining/adapters/db/grants.py:32,318,354`, `cotraining/adapters/db/stats.py:7`, `tests/db/test_stats_events.py:4`. Leave every "0007" that names rescue (`ports.py:542`, `planning.py:130`, `tests/db/support.py:139`).
  - Why: task (1); docs ship with the code
  - Success: `git grep -n "0007" -- services/api/cotraining services/api/tests/db/test_stats_events.py` shows only rescue references
  - Validation: that grep
- [ ] Step 1.7: Run the revision and migration tests against a local Postgres (compose `infra/compose.yaml` or a private localhost container, `COTRAINING_REQUIRE_DB=1`).
  - Why: research Risk "two heads"; fabrik-data reversibility
  - Success: pass, including `test_migration_admin.py`'s non-superuser upgrade/downgrade base and the `0008-without-schema-create` case
  - Validation: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/test_alembic_revisions.py tests/db -k "migration or grants"`

### [ ] Phase 2: Rescue in the mapper and the projector

<!-- parallelizable: false -->

- [ ] Step 2.1: In `cotraining/app/stats/mapper.py`: add `Needs.WEEK = "week"` and map `week_closed` to it (`:54`); give `map_event` a keyword `rescued: int | None = None`; at `:97` set `is_rescue=session.rescue_of is not None`; in the `session_missed` branch (`:104-114`) return `None` when `session.rescue_of is not None`; at `:125` set `rescue_count=rescued` and return `None` when `rescued is None` (the week row is gone, as round 1 does for a missing session). Replace the docstring's "Rescue is not modelled yet" paragraph (`:16-17`) with the three rescue rules and the stability assumption (a closed week's statuses and a terminal rescue row do not change). Remove both `# rescue: wp5-rescue-api` markers.
  - Why: task (3); research §Selected Approach 2-4; Risk "hook failure blocks commands"
  - Success: `grep -c "rescue: wp5-rescue-api" cotraining/app/stats/mapper.py` prints 0; mypy passes
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 2.2: In `cotraining/app/stats/projector.py` `fact_for` (`:55-67`): for `Needs.WEEK`, read the payload's `week_id` (`tick.py:442`), `sessions = await uow.planning.sessions(UUID(week_id))` (planned only, never a rescue row), `rescued = sum(1 for s in sessions if s.status == SessionStatus.RESCUED.value)`, and pass it to `map_event`; a missing or malformed `week_id` passes `rescued=None` (maps to `None`). Use the same status constant `rescue.py` uses (`_RESCUED`'s source enum), not a string literal. If `tests/fakes.py`'s planning fake lacks `sessions` for a closed week, add it there in one block.
  - Why: research §Selected Approach 4, Alternative B rejected; open decision 1
  - Success: a `week_closed` fact for a week with one rescued session carries `rescue_count == 1`
  - Validation: step 3.2's test
- [ ] Step 2.3: Run the fake-backed suites to see what the mapping change moves before writing new tests.
  - Why: characterisation; research §Evidence baseline (one known failure)
  - Success: only `test_rescued_is_not_reachable_before_rescue` fails, as at the baseline
  - Validation: `uv run --directory services/api pytest tests/app tests/http tests/test_composition.py tests/test_openapi.py`

### [ ] Phase 3: Rescue in the stats service and the recap

<!-- parallelizable: false -->

- [ ] Step 3.1: In `cotraining/app/stats/service.py` `_owed` (`:126-149`): the current week is the latest `locked` week whose local end is not past, or whose rescue deadlines (from `week_rescue_counts(sessions, rescues, settings)`) are not all past. Owed = the week end once per current member's planned session in `_OWED`, plus the week end once per rescue row (`store.rescue_sessions(week.id)`) in `_OWED`, plus each open rescue deadline from `week_rescue_counts` not yet past. Return the current week too (or a small named tuple) so `pact_stats` can read it. Import `week_rescue_counts` from `cotraining.app.checkin.rescue` (an `app` to `app` import; `rescue.py` imports neither `stats` nor `service`, so no cycle).
  - Why: research §Selected Approach 5; AC-6.7 "a session or rescue is still owed and the week or the rescue window ends"; open decision 2
  - Success: a pact with an unrescued miss and a rescue left reads `at_risk` within `streak_risk_hours` of that miss's rescue deadline
  - Validation: step 4.3's test
- [ ] Step 3.2: In `pact_stats` (`:173-183`): `rescue_used_this_week` = the current week (step 3.1) has a planned session with status `rescued`; remove the `# rescue: wp5-rescue-api` marker at `:178`.
  - Why: research §Selected Approach 5; `streak.py:88-96`
  - Success: after a rescue is verified in the current week, `streak_state == "rescued"` for both members
  - Validation: step 4.3's test
- [ ] Step 3.3: In `week_recap` (`:203-235`): read `rescues = await store.rescue_sessions(week.id)`; per member `rescued` = their planned sessions with status `rescued`; `missed` and `verified` unchanged (a rescued session leaves `missed`; a verified rescue row counts for nobody's `verified`, `tick.py:401-405`); the XP subject set (`:217`) gains `{str(r.id) for r in rescues}`. Add `rescued: int` to `MemberRecapView` (`model.py:82-89`) and update its docstring.
  - Why: research §Selected Approach 6; open decision 3
  - Success: a recap of a rescued week shows the missed member `missed 0, rescued 1` and the rescue XP in the week's XP
  - Validation: step 4.4's test
- [ ] Step 3.4: In `cotraining/http/stats.py` add `rescued: int = Field(default_factory=int)` (or the exact pattern `WeekResponse.rescues` uses: no literal schema default, not in `required`) to `MemberRecapResponse` (`:89-95`) and pass `rescued=m.rescued` in `_recap` (`:155-160`); one docstring line on the route. Add a pin in `tests/test_openapi.py` beside `:33-42`: `rescued` is a property of `MemberRecapResponse`, not required, no `default`.
  - Why: task (4); DECISIONS wp5-rescue-api item 14
  - Success: the pin passes; the generated type is `rescued?: number`
  - Validation: `uv run --directory services/api pytest tests/test_openapi.py`

### [ ] Phase 4: Rescue tests through the real commands

<!-- parallelizable: false -->

- [ ] Step 4.1: In `tests/app/stats_support.py` add one helper (e.g. `rescued_week(world, pair)`) built from the real `CheckInService` and `CheckInTick`: lock a week, mark one member's session missed, the partner claims the rescue (`CheckInService.rescue`), starts, ends, the missed member approves (and a variant where the tick auto-approves), the clock moves past `rescue_window_hours` and the week end, `close_week`. Move round 1's helpers that close a week holding a miss past the rescue window too (DECISIONS wp5-rescue-api item 8). Synthetic ids and names only.
  - Why: research Risk "rescue week-close wait"; task (3) "fed from the rescue events wp5-rescue-api emits"
  - Success: the helper returns a closed, succeeded week with one rescued session
  - Validation: step 4.3
- [ ] Step 4.2: In `tests/app/test_stats_mapper.py` add: a verified rescue row gives `is_rescue=True`; a rescue row's miss gives `None`; a planned miss still gives a fact; `week_closed` with `rescued=1` gives `rescue_count=1`; `week_closed` with `rescued=None` gives `None`.
  - Why: research §Selected Approach 2-4
  - Success: five new cases pass
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_mapper.py`
- [ ] Step 4.3: In `tests/app/test_stats_projection.py` replace `test_rescued_is_not_reachable_before_rescue` (`:297`) with `test_streak_reads_rescued_after_a_verified_rescue` (both members, and from a replay), and add: (a) `test_rescued_week_projects_like_the_close` — the `week_closed` fact's `rescue_count` equals the close's rescued tally, no perfect-week XP entry, a `xp_rescue_session` entry for the rescuer, `first_rescue` awarded, the rescuer's reliability unchanged by the rescue; (b) `test_a_missed_rescue_row_writes_no_fact` — the rescuer's reliability is the same as without the claim, the original's miss still counts; (c) `test_open_rescue_window_is_at_risk` — an unrescued miss with the rescue left reads `at_risk` inside `streak_risk_hours` of its deadline and not before; (d) `test_replay_equals_live_with_a_rescue` — snapshot, replay the event log, compare all three tables equal; (e) running the approve and the close twice leaves identical rows (AC-X3).
  - Why: task (3), AC-X3, AC-6.6, AC-6.7; negative control 3 needs a test with a rescued session
  - Success: all pass
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_projection.py`
- [ ] Step 4.4: In `tests/app/test_stats_service.py` add a recap of a rescued week (`missed 0, rescued 1` for the missed member, `verified` not counting the rescue row for the rescuer, the rescue's XP in the week's XP, no forfeit entry for the week, AC-5.8) and a week short despite a rescue (one forfeit entry for the short member, the creditor can settle it). In `tests/http/test_stats_routes.py` assert the recap body's members carry `rescued`.
  - Why: research §Selected Approach 6-7; AC-5.8
  - Success: pass
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_service.py tests/http/test_stats_routes.py`
- [ ] Step 4.5: In `tests/db/test_stats_events.py` add the database twin: a rescue claimed and approved as `ct_api`, the close as `ct_jobs`, the `week_closed` fact row's `rescue_count = 1` and the rescue row's fact `is_rescue = true`; `replay_projections` as the owner login gives identical rows in the three tables and leaves `forfeit_entries` row count unchanged. Clean rescue rows with `tests/db/support.delete_rescue_rows` where a downgrade follows.
  - Why: research §Selected Approach 7; Risk "downgrade through 0007"
  - Success: pass with `COTRAINING_REQUIRE_DB=1`
  - Validation: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_stats_events.py`

### [ ] Phase 5: Docs and contract

<!-- parallelizable: false -->

- [ ] Step 5.1: In `services/api/AGENTS.md`'s Stats and projections bullet replace "Rescue is not modelled: ... `# rescue: wp5-rescue-api`" with the rules: a verified rescue row is `is_rescue`, a rescue row's miss maps to nothing, `rescue_count` is the week's rescued planned sessions (the close's tally), `streak_state` counts open rescue rows and windows as owed, the recap's `rescued`; name revision 0008.
  - Why: docs ship with the code (CLAUDE.md rule 7)
  - Success: `grep -c "rescue: wp5-rescue-api" services/api/AGENTS.md` prints 0
  - Validation: that grep
- [ ] Step 5.2: In `docs/DECISIONS.md`, only inside `## W7 decisions (slice wp6-projections-stats-api, 2026-12-27)` (`:576` on): item 2's "Revision 0007" becomes "Revision 0008 (after wp5-rescue-api's 0007, as its item 12 asks)"; add numbered round-2 decisions for open decisions 1-3 below and the rescue-miss drop, with research Alternatives A to D rejected in one line each. No other section edited.
  - Why: task file ownership; research §Open Decisions
  - Success: `git diff --cached 40c4f6c -- docs/DECISIONS.md` touches only lines inside the slice's section
  - Validation: `git -C C:/dev/af-wt/wp6-projections-stats-api-r2 diff 40c4f6c -- docs/DECISIONS.md`
- [ ] Step 5.3: Regenerate the contract from the combined API; never hand-edit the two files.
  - Why: task (4); research §Selected Approach 9
  - Success: `schema.d.ts` carries `rescued?: number` in the recap member, main's `rescues?:` and the four stats operations; the check reports the client current
  - Validation: `npm run generate -w @cotraining/contracts && npm run check -w @cotraining/contracts`

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Stage the slice (`git -C C:/dev/af-wt/wp6-projections-stats-api-r2 add -A services packages docs .rpi-tracking`; staging only, never a commit) and run `node scripts/check.mjs --full`.
  - Success: exit 0, every step ok (alembic upgrade head and downgrade base included)
- [ ] Step 6.2: Negative controls, each on the staged tree, recorded with its failing output in the changes log, each restored with `git checkout -- <file>` and `git diff --stat` empty after: (a) in `test_stats_projection.py` feed the replay `journal[:-1]` (a mapped event; round 1 found `[1:]` drops an unmapped one) and see the replay-equals-live tests fail, including the rescue one; (b) remove `dependencies=[Depends(require_member)]` from `getPactStats` in `http/stats.py` and see the membership enumeration test fail (and, with the service re-check removed too, the non-member stats tests); (c) drop the rescue from the feed (in `mapper.py` set `is_rescue=False` and skip the rescue row's verified event, or pass `rescued=0`) and see `test_rescued_week_projects_like_the_close` and `test_streak_reads_rescued_after_a_verified_rescue` fail.
- [ ] Step 6.3: Fix minor issues inline (ruff, format, mypy, `python -m tools.scan` literals).
- [ ] Step 6.4: For anything beyond minor: stop, document in the changes log, hand back to Review.
- [ ] Step 6.5: Write `.rpi-tracking/changes/2026-12-27/wp6-projections-stats-api-r2-changes.md` with every step's mark in `## Plan step status`, the migration reversal note (fabrik-data), and confirm `git diff --cached 40c4f6c --stat` lists only `services/api/`, `packages/contracts/`, `docs/DECISIONS.md` and `.rpi-tracking/`.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- One alembic head, `0008` — Command: `uv run --directory services/api alembic heads` — Traces to: task (1)
- No conflict marker in the tree — Command: `git -C C:/dev/af-wt/wp6-projections-stats-api-r2 grep -nE "^(<<<<<<<|>>>>>>>)" -- services docs packages` prints nothing — Traces to: task (2)
- No rescue placeholder left — Command: `git grep -n "rescue: wp5-rescue-api" -- services/api` prints nothing — Traces to: task (3), research §Conventions
- Rescue counted as the close counts it, live and on replay — Command: `uv run --directory services/api pytest tests/app/test_stats_projection.py tests/app/test_stats_mapper.py tests/app/test_stats_service.py` — Traces to: task (3), AC-5.7, AC-6.6, AC-6.7
- Database twin with rescue and replay — Command: `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_stats_events.py tests/db/test_stats_migration.py tests/db/test_migration_admin.py tests/db/test_rescue_migration.py` — Traces to: task (1), (3)
- New field optional in the contract; client current — Command: `uv run --directory services/api pytest tests/test_openapi.py && npm run check -w @cotraining/contracts` — Traces to: task (4)
- The whole chain green with the slice staged — Command: `node scripts/check.mjs --full` exits 0 — Traces to: task Verification
- The three negative controls fail as described, then restore clean — Command: step 6.2's edits, the named pytest files, `git diff --stat` empty after — Traces to: task Verification

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The recorded negative-control outputs are real and the tree was restored — How to verify: read the changes log's outputs; `git -C C:/dev/af-wt/wp6-projections-stats-api-r2 diff` (unstaged) is empty — Traces to: task Verification
- No edit under `apps/` or `infra/`, no remote, no push — How to verify: `git -C C:/dev/af-wt/wp6-projections-stats-api-r2 diff --cached 40c4f6c --stat` and `git -C ... remote -v` — Traces to: task file ownership, D6
- The DECISIONS edit stays inside the slice's own section — How to verify: read `git diff 40c4f6c -- docs/DECISIONS.md` — Traces to: task file ownership

## Testing

Characterisation first: step 2.3 runs the fake-backed suites after the mapping change and before any new test, and must show only the one known failure (`test_rescued_is_not_reachable_before_rescue`), which step 4.3 replaces. Round 1's tests are the preserved-behaviour net: every round 1 stats test stays green, and the rescue slice's own suites (`tests/app/test_rescue_properties.py`, `tests/db/test_rescue_migration.py`, the check-in tests) stay green untouched. New tests drive the real rescue claim, approve, auto-approve and week close (no hand-built rescue facts), on the fakes and on PostgreSQL as `ct_api`, `ct_jobs` and the owner login. Negative controls: step 6.2 (a), (b), (c).

Why it was not caught: N/A - new work; round 1 predates main's rescue and marked the seam instead.

## Falsifiable Verification

- The schema has one linear head after the rename. Fails when: `alembic heads` prints two ids, or `check.mjs --full`'s upgrade head step errors with "Multiple head revisions".
- A rescued week's `week_closed` fact carries the close's rescued count, so no perfect-week XP is given. Fails when: `test_rescued_week_projects_like_the_close` reports `rescue_count == 0` or finds a perfect-week XP entry.
- A rescue row's miss does not lower the rescuer's reliability. Fails when: `test_a_missed_rescue_row_writes_no_fact` sees a `session_missed` fact owned by the rescuer or a lower reliability.
- Replay reproduces the rescue projections. Fails when: `test_replay_equals_live_with_a_rescue` or the database twin shows a row difference; and control (a) must make it fail.
- A non-member cannot read a pact's stats. Fails when: control (b) leaves every membership test green.
- Dropping rescue from the feed is visible. Fails when: control (c) leaves the rescued-session stats tests green.
- `streak_state` reads `rescued` after a verified rescue and `at_risk` near an open rescue deadline. Fails when: either test reads `building`.
- The recap's `rescued` is optional in the client. Fails when: `test_openapi.py`'s new pin finds `rescued` in `required` or a `default`, or `schema.d.ts` types it `rescued: number`.
- Projection updates are idempotent with rescue. Fails when: a repeated approve or close changes row counts in the three tables.

## Bug Class and Guard

N/A - new work (task kind new); no defect class is being fixed.

## Risks

- Week close now waits for the rescue window, so round 1 tests that close a week with a miss stall (`close_weeks() == 0`) — Mitigation: step 4.1 moves the clock past `rescue_window_hours` in the shared helper; step 2.3 shows exactly which tests move.
- `downgrade 0006` through 0007 refuses when a rescue row exists — Mitigation: `test_stats_migration.py` downgrades to 0007 only; the database twin deletes rescue rows with `tests/db/support.delete_rescue_rows` before any downgrade.
- The projector's new week read raising inside `run_command` would roll back a check-in — Mitigation: a missing week id or row maps to `None` (step 2.1-2.2), as round 1 does for a missing session.
- Replay reads rows after the fact; a status that changed after close would skew replay — Mitigation: research Assumption 1 (closed weeks and terminal rescue rows are stable, `tick.py:393-395`); test (d) and the database twin compare replay and live.
- Hand-merging generated contracts loses one side — Mitigation: step 5.3 regenerates only; `npm run check` compares.
- Sibling slices or Jarvis notes in other checkouts — Mitigation: all work in the worktree; no commit, no push; the main session lands the slice.
- A shared compose Postgres used by another wave slice — Mitigation: use a private localhost container on its own port for `tests/db` runs, as round 1 did (127.0.0.1:4796), and remove it afterwards; `check.mjs --full` runs last.

## Open Decisions (resolve before implementing)

Taken unattended, each as research recommended; the plan follows them and a test pins each. David can overturn any at the plan gate.

- `rescue_count` meaning — Recommended: the week's planned sessions with status `rescued` (the close's own tally), not rescue rows of any status (research Alternative B). Impact if deferred: none; pinned by `test_rescued_week_projects_like_the_close`.
- Streak risk with rescue (AC-6.7) — Recommended: owed = open planned sessions + open rescue rows + an unrescued miss whose rescue window is still open (deadline from `week_rescue_counts`); `rescue_used_this_week` = a verified rescue (original `rescued`) in the current week. Impact if deferred: `streak_state` never reads `rescued` and misses rescue-window risk.
- The recap's `rescued` count and rescue-row XP in the week — Recommended: yes, as an optional response field (no schema default, not required). Impact if deferred: a rescued session shows nowhere in the recap.
- A rescue row's miss — Recommended: maps to no fact (no domain change). Impact if deferred: the rescuer's reliability falls for a rescue, against W3 item 5 and AC-5.6.
- Round 1's six decisions — Recommended: unchanged (settle in scope, replay by owner/admin login, user badges across pacts, `pact_completed` mapped but not wired in the tick, recap contents, settings via `uow.stats`). Impact if deferred: none.

## Out of Scope

- `apps/` and `infra/` — Reason: task file ownership.
- The rescue rules, claim, approve and week close (`app/checkin/*`, `domain/rescue.py`, `domain/week_close.py`) — Reason: landed and reviewed in wp5-rescue-api; this slice reads them.
- The pure folds (`domain/xp.py`, `reliability.py`, `badges.py`, `streak.py`, `game_facts.py`) — Reason: they already read `is_rescue` and `rescue_count` (research Alternative C rejected).
- Writing forfeit entries from the projector — Reason: main's close writes them (AC-5.8); the slice only reads and settles.
- Money, `currency`/`amount_minor` reads, snaps, the recap card image (AC-6.5) — Reason: E6-4 and SPEC WP6 put them in later slices.
- Hosted replay, the hosted `ct_jobs` login, wiring `complete_due` into the tick — Reason: research Potential Next Research; no cloud (D6).
- New settings keys — Reason: none needed; `tests/test_settings.py` count unchanged.
