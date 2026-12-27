<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp6-projections-stats-api-r2 | agent: implement:wp6-projections-stats-api-r2 -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp6-projections-stats-api-r2 | agent: implement:wp6-projections-stats-api-r2 -->
# Changes: wp6-projections-stats-api-r2 (round 2: revision 0008, conflict markers, rescue in projections, stats and recap)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp6-projections-stats-api-r2-plan.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp6-projections-stats-api-r2-research.md`
**Round 1 log (reference):** `.rpi-tracking/changes/2026-12-27/wp6-projections-stats-api-changes.md`
**Implementation date:** 2026-12-27
**Cadence:** run-to-handoff (unattended, wf-wave; nobody could be asked)
**Worktree:** `C:/dev/af-wt/wp6-projections-stats-api-r2` (repo cotraining, branch `run/wp6-projections-stats-api-r2`, base main `40c4f6c`). Everything is staged; nothing is committed or pushed. Commands are from the repository's `CLAUDE.md`. This agent had no Agent tool, so all work ran in its own context.

## Summary

Round 2 makes round 1's staged slice fit main after `wp5-rescue-api-r2` (`ec209be`). The revision is renamed to `0008_game_projections` with `down_revision = "0007"`, which leaves one linear head, and every head pin moves to it. The four conflict markers in `services/api/AGENTS.md` and `tests/db/test_migration_admin.py` are resolved keeping both sides. Rescue now reaches the projections the way main's week close counts it:

- A verified rescue row maps to `is_rescue`. A rescue row's own miss maps to no fact.
- `week_closed` carries the week's rescued planned sessions as `rescue_count`.
- `streak_state` reads open rescue rows and open rescue windows as owed. It reads `rescued` after a verified rescue.
- The recap gains an optional `rescued` count per member, and its XP includes rescue rows.

All of it is driven by tests through the real claim, approve, auto-approve and week close, on the fakes and on PostgreSQL. Replay reproduces it. The forfeit ledger stays the close's output. The contract was regenerated, never hand-merged; the one new field is `rescued?: number`.

**Rework round (review `.rpi-tracking/reviews/2026-12-27/wp6-projections-stats-api-r2-review.md`, 3 major, 2 minor).** `streak_state` now reads every live week, not the newest locked one, so the last hours' `at_risk` and a rescue window past the week end survive the next week's Sunday lock (F-M1). Three tests lock the next week first, as production does, and fail on the old loop (F-M2). The 0008 downgrade refuses while a forfeit entry is settled, and DECISIONS item 18 writes the recovery path (F-M3). `ct_jobs` keeps only 0006's seven `forfeit_entries` columns (F-m1). The replay page comment no longer claims a memory bound (F-m2). The API surface is unchanged and the regenerated contract is byte-identical.

## Changes

### Added

- `services/api/alembic/versions/0008_game_projections.py`: round 1's `0007_game_projections.py` renamed (`git mv`). Header `Revision ID: 0008` / `Revises: 0007`, `revision = "0008"`, `down_revision = "0007"`. The docstring now names 0007 as the prior schema and says 0007 changes no ownership. Tables, grants and the guarded CREATE grant are unchanged.
- `.rpi-tracking/changes/2026-12-27/wp6-projections-stats-api-r2-changes.md`: this log.

### Modified

- `services/api/cotraining/app/stats/mapper.py`:
  - `Needs.WEEK`, and `week_closed` maps to it.
  - `map_event(..., rescued=)`.
  - `is_rescue=session.rescue_of is not None`.
  - A rescue row's `session_missed` maps to `None`.
  - `rescue_count=rescued`, and `None` when no week rows were passed.
  - The docstring states the three rescue rules and the stability assumption. Both `# rescue: wp5-rescue-api` markers are removed.
- `services/api/cotraining/app/stats/projector.py`: `fact_for` handles `Needs.WEEK`. It reads the payload's `week_id`, counts `uow.planning.sessions(week_id)` with status `SessionStatus.RESCUED`, and passes the count to `map_event`. A missing or malformed `week_id` maps to `None`.
- `services/api/cotraining/app/stats/service.py`:
  - `_owed` returns `_CurrentWeek(owed, rescue_used)`.
  - The current week is the latest locked week whose end has not passed, or that has an open rescue deadline (`week_rescue_counts`).
  - Owed is the week end per member's planned session or rescue row in `_OWED`, plus each open rescue deadline.
  - `rescue_used_this_week` is true when a planned session of the week is `rescued`.
  - `week_recap` reads `rescue_sessions`, counts `rescued` per member, and adds rescue row ids to the XP subjects.
  - The docstring is updated and the marker removed.
- `services/api/cotraining/app/stats/model.py`: `MemberRecapView.rescued: int`, docstring.
- `services/api/cotraining/http/stats.py`: `MemberRecapResponse.rescued: int = Field(default_factory=int)`, so the schema has no default and the field is not required. `_recap` passes it, and the recap route's docstring mentions it.
- `services/api/cotraining/adapters/db/grants.py`, `services/api/cotraining/adapters/db/stats.py`: comments and docstrings say "revision 0008" for the game projections. Rescue's 0007 references are left alone.
- `services/api/AGENTS.md`: three markers resolved keeping both sides. The overview keeps main's paragraph and adds the slice's stats routes. Migrations now reads "revisions 0001 to 0006 and 0008 grant ... (0007 changes no ownership and grants none)". Conventions keeps both bullets, Rescue first, then Stats and projections. The Stats bullet's "Rescue is not modelled" sentence is replaced with the round 2 rules and revision 0008.
- `docs/DECISIONS.md` (only inside `## W7 decisions (slice wp6-projections-stats-api, 2026-12-27)`): item 2 becomes revision 0008. Items 4 and 11 note what round 2 replaced. A round 2 paragraph and items 13 to 16 are added, with research alternatives A to D rejected in one line each.
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts`: regenerated with `npm run generate -w @cotraining/contracts`. The diff over round 1's staged files is `rescued` on `MemberRecapResponse` (`rescued?: number`) and the recap description. Main's `rescues?:` and the four stats operations are present.
- `services/api/tests/db/test_migration_admin.py`:
  - Marker resolved keeping both. The docstring says "0001 to 0006 and 0008 grant the second", "0007, W7's rescue, changes no ownership ...; 0008 is W7's game projections".
  - Head asserts are `("0008",)`.
  - The STRIPPED case is `0008_game_projections.py` / `0008-without-schema-create`, and the comment reads "0001 to 0008". `STATS_TABLES` is kept beside `CHECKIN_TABLES`.
- `services/api/tests/db/test_checkin_migration.py`, `test_identity_migration.py`, `test_migration.py`, `test_outbox_migration.py`, `test_pact_migration.py`, `test_planning_migration.py`, `test_rescue_migration.py`: the "upgrade head" pins move `"0007"` to `"0008"`. `test_rescue_migration.py` renames `test_head_is_0007_...` to `test_head_is_0008_...` and keeps its `"0006"` downgrade targets.
- `services/api/tests/db/test_stats_migration.py`: seed and downgrade target move `0006` to `0007` (`_seed_0007`, `test_a_0007_forfeit_...`, `test_downgrade_to_0007_...`), and head pins move to `0008`.
- `services/api/tests/db/test_stats_events.py`:
  - Docstring: revision 0008 and the rescue twin.
  - `_week` moves the clock past `rescue_window_hours` before its close, because the close now waits.
  - `_closed` carries a `week_id`.
  - New `_rescued_week` and `test_a_rescued_week_projects_its_rescue_and_replays`. The claim and approve run as `ct_api` and the close as `ct_jobs`. The test checks `rescue_count = 1`, `is_rescue = true`, `first_rescue`, no perfect week and no forfeit. It checks that a replay as the owner gives identical rows and leaves `forfeit_entries` unchanged, and that the recap counts `rescued`.
- `services/api/tests/app/stats_support.py`: `close` waits for the last open rescue deadline (`rescue_wait`). New helpers: `Rescued`, `verify_all_but`, `rescued_week(auto=)` (Sunday missed at week end, Monday claim, approve or auto-approve, close succeeded) and `monday_rescued` (mid-week verified rescue).
- `services/api/tests/app/test_stats_mapper.py`: the closed-week case passes `rescued=0`. Five new cases: a verified rescue row is a rescue, a rescue row's miss maps to nothing, a planned miss still maps, `rescued=1` gives `rescue_count=1`, and `rescued=None` gives `None`.
- `services/api/tests/app/test_stats_projection.py`: `test_rescued_is_not_reachable_before_rescue` and its helper `mixed_week_after_lock` are replaced by these tests:
  - `test_streak_reads_rescued_after_a_verified_rescue` (both members and a replay, through `_state`)
  - `test_a_rescue_row_left_unverified_is_not_rescued_yet`
  - `test_rescued_week_projects_like_the_close[approved|auto-approved]`
  - `test_a_missed_rescue_row_writes_no_fact`
  - `test_open_rescue_window_is_at_risk`
  - `test_replay_equals_live_with_a_rescue` (in order and reversed)
  - `test_a_rescue_applied_twice_changes_nothing_idempotent`
- `services/api/tests/app/test_stats_service.py`: the existing recap test also asserts `rescued` (0, 0). New: `test_the_recap_of_a_rescued_week` (A `2/0/1`, B `2/0/0`, XP includes the rescue, no forfeit) and `test_a_week_short_despite_a_rescue_owes_one_forfeit` (one entry B owes A; only A settles it).
- `services/api/tests/http/test_stats_routes.py`: the recap body's members carry `rescued`.
- `services/api/tests/test_openapi.py`: `test_recap_rescued_is_optional_in_the_contract` checks that `rescued` is a property, is not required and has no `default`.

### Removed

- `services/api/alembic/versions/0007_game_projections.py`: renamed to `0008_game_projections.py`. In the staged diff it shows only as the added 0008 file.

### Rework round (review findings)

- `services/api/cotraining/app/stats/service.py`: `_owed` walks the locked weeks oldest first and reads every live week (end not passed, or an open rescue deadline). It merges their owed deadlines and sets `rescue_used` when a planned session of any live week is `rescued`. The module docstring and `_owed`'s docstring state the rule (F-M1).
- `services/api/tests/app/test_stats_projection.py`: imports `verify_all_but`. Three new tests under "two live weeks" (F-M2):
  - `test_at_risk_in_the_last_hours_after_the_next_week_locked`
  - `test_open_rescue_window_past_the_week_end_is_at_risk_after_the_next_lock`
  - `test_rescued_still_reads_after_the_next_week_locked`
- `services/api/alembic/versions/0008_game_projections.py` (F-M3, F-m1):
  - `_REFUSE_WITH_SETTLED` runs first in `downgrade`. It raises `settled forfeit entries exist` while any entry has `settled_at`, `currency` or `amount_minor`.
  - `_GRANTS` revokes `ct_jobs`'s table-wide SELECT and INSERT on `forfeit_entries` and grants both on 0006's seven columns. `_REVOKES` reverses this and gives the table-wide grant back.
  - The docstring names the guard, the recovery path (DECISIONS item 18) and the `ct_jobs` scope.
- `services/api/cotraining/adapters/db/grants.py`: `forfeit_entries` `JOBS` is a column grant (SELECT and INSERT on the seven 0006 columns) instead of `_api()`. The module docstring says so (F-m1).
- `services/api/tests/db/test_stats_migration.py`: `test_the_downgrade_refuses_while_an_entry_is_settled` (F-M3). `test_ct_api_settles_but_never_reads_or_writes_the_amount` also checks that `ct_jobs` reads `forfeit_text` and is refused each of the four 0008 columns (F-m1). Imports `DBAPIError`.
- `services/api/cotraining/adapters/db/stats.py`: the `_REPLAY_PAGE` comment says the page bounds one query's result, not memory. `read_events_for_replay`'s docstring says the events come back as one list (F-m2).
- `services/api/AGENTS.md` (Stats bullet): the live-week rule, the `lock_next` test convention, the downgrade guard and the `ct_jobs` scope.
- `docs/DECISIONS.md` (only the slice's own section): item 15 is marked replaced by item 17. New items 17 (two live weeks), 18 (downgrade guard and recovery path) and 19 (`ct_jobs` column scope).
- `packages/contracts`: regenerated (`npm run generate -w @cotraining/contracts`); no byte changed, since the API surface did not change.

## Validation

### Phase 1: Revision 0008 and the conflict markers

- `uv sync --project services/api && npm ci`: pass.
- `uv run --directory services/api alembic heads`: pass (`0008 (head)`, one head).
- `grep -nE "^(<<<<<<<|=======|>>>>>>>)" services/api/AGENTS.md services/api/tests/db/test_migration_admin.py`: no output. The count of `- **Rescue**` / `- **Stats and projections**` bullets is 2.
- `grep '"0007"' services/api/tests/db`: no head pin left. The remaining 0007 mentions name rescue (`test_planning_store.py:251`, `test_rescue_migration.py:1`) or the pre-revision state (`test_stats_migration.py`).
- `COTRAINING_TEST_DB_PORT=4796 COTRAINING_REQUIRE_DB=1 uv run pytest tests/test_alembic_revisions.py tests/db`: the first run had 5 failures, all in `test_stats_events.py`. Round 1's `_week` closed a week with misses at the week end, and the close now waits out the rescue window. Round 1's `_closed` lacked `week_id`. Both are fixed (see Additional or Deviating Changes). After that, `tests/db/test_stats_events.py tests/db/test_stats_migration.py tests/db/test_migration_admin.py tests/db/test_rescue_migration.py` gave 28 passed, including `0008-without-schema-create` and the admin's upgrade head / downgrade base.
- Database: a private `postgres:16.16` container on `127.0.0.1:4796` (localhost only, synthetic data). It was removed after the run.

### Phase 2: Rescue in the mapper and the projector

- `uv run --directory services/api mypy`: pass (199 files).
- Characterisation, step 2.3: `uv run pytest tests/app tests/http tests/test_composition.py tests/test_openapi.py`. After the mapping change and before any new test, the only failures were `test_a_closed_week_maps_its_outcome`, an expected signature change fixed by passing `rescued=0`, and `test_rescued_is_not_reachable_before_rescue`, the known baseline failure (`close_weeks() == 0`).

### Phase 3: Rescue in the stats service and the recap

- `uv run pytest tests/test_openapi.py`: pass (5).
- `uv run mypy`: pass.

### Phase 4: Rescue tests through the real commands

- `uv run pytest tests/app/test_stats_projection.py`: 23 passed.
- `uv run pytest tests/app/test_stats_service.py tests/http/test_stats_routes.py tests/app/test_stats_mapper.py`: 25 passed.
- `COTRAINING_TEST_DB_PORT=4796 COTRAINING_REQUIRE_DB=1 uv run pytest` (the whole API suite on the private Postgres): pass.

### Phase 5: Docs and contract

- `git grep -n "rescue: wp5-rescue-api" -- services/api`: no output.
- `git diff 40c4f6c -- docs/DECISIONS.md`: every added line is inside the slice's own section. No other section is touched.
- `npm run generate -w @cotraining/contracts && npm run check -w @cotraining/contracts`: pass ("committed client is current and type-checks"). `schema.d.ts` has `rescued?: number` (line 1010) and `rescues?:` (line 1388).

### Phase 6: Project-wide validation

- `uv run ruff check`, `uv run ruff format --check`, `uv run mypy`, `uv run python -m tools.scan`: pass. Ruff format reflowed 2 test files and `--fix` sorted one import block, both in the slice's tests.
- `node scripts/check.mjs --full` with the slice staged:
  - Run 1: fail, pytest only. There were 4 failures and 42 setup errors in `tests/db`, all `setting the password of role ct_owner failed (SQLSTATE XX000)` or `duplicate key value violates unique constraint "pg_authid_rolname_index"` on `ct_owner`. Those are cluster-global role writes colliding on the shared compose Postgres. The same suite had just passed whole on the private container. I read this as another writer on `127.0.0.1:4711` (a parallel wave slice), not as this slice.
  - Run 2: pytest **1824 passed** (alembic upgrade head and downgrade base included), and every other step was ok. One step failed: `mobile test`. Two jest cases hit the default 5000 ms timeout on cold start (`components/streak-motion.test.tsx` and `components/PactBand.test.tsx`, first case of each). The slice does not touch `apps/`. Run alone, `npm test -w @cotraining/mobile` gave **59 suites, 844 passed**.
  - Run 3, after this log was written and staged: see the last line of this section.
- Negative controls, each on the staged tree and restored with `git checkout -- <file>`. `git diff --stat` was empty after each.
  - (a) Replay fed `journal[:-1]` in `tests/app/test_stats_projection.py`. Three failures: `test_replay_equals_live_for_a_mixed_week`, `test_replay_equals_live_over_two_pacts_and_three_weeks` and `test_replay_equals_live_with_a_rescue`.
  - (b) `dependencies=[Depends(require_member)]` removed from `getPactStats`. Two failures: `test_pact_membership.py::test_route_answers_404_to_a_non_member[GET /v1/pacts/{pact_id}/stats]` and `test_enumeration_flags_a_route_without_the_member_check`. With the service's membership re-check (`_member_pact`) also removed, two more failed: `test_stats_routes.py::test_a_non_member_gets_404_on_the_stats` and `test_stats_service.py::test_a_non_member_reads_nothing`.
  - (c) Rescue dropped from the feed: the mapper skips a rescue row's `session_verified` and sets `rescue_count=0`. Five failures: `test_stats_mapper.py::test_a_verified_rescue_row_is_a_rescue`, `test_a_closed_week_carries_its_rescued_count`, `test_stats_projection.py::test_rescued_week_projects_like_the_close[approved]` and `[auto-approved]`, and `test_stats_service.py::test_the_recap_of_a_rescued_week`.
- `node scripts/check.mjs --full` (run 3, final, this log staged): **pass, exit 0, "all 20 steps ok (--full)"**. Pytest 1824 passed (alembic upgrade head and downgrade base included), mobile test 59 suites and 844 passed, contracts ok, and the compose smoke `GET /health -> 200`.

### Rework round

- `uv run pytest tests/app/test_stats_projection.py`: pass (26, the 23 before plus the three new).
- Negative control F-M1/F-M2: I copied the staged (pre-rework) `service.py` over the working copy and ran `tests/app/test_stats_projection.py`. Three tests failed, exactly the three new ones: `test_at_risk_in_the_last_hours_after_the_next_week_locked`, `test_open_rescue_window_past_the_week_end_is_at_risk_after_the_next_lock` and `test_rescued_still_reads_after_the_next_week_locked`. I restored the fixed copy from the scratchpad. `git checkout --` would have restored the staged, unfixed file, so it was not usable for this control.
- A private `postgres:16.16` container on `127.0.0.1:4796` (localhost only, synthetic data, removed after) ran these:
  - `COTRAINING_TEST_DB_PORT=4796 COTRAINING_REQUIRE_DB=1 uv run pytest tests/db`: pass (exit 0).
  - The whole API suite, same environment: pass (exit 0).
- Negative control F-M3: I replaced `op.execute(_REFUSE_WITH_SETTLED)` with `pass` and ran `tests/db/test_stats_migration.py`. `test_the_downgrade_refuses_while_an_entry_is_settled` failed ("DID NOT RAISE DBAPIError"). Restored from the scratchpad copy; `grep` confirmed the guard is back.
- Negative control F-m1: I dropped the `REVOKE SELECT, INSERT ON forfeit_entries FROM ct_jobs` from `_GRANTS`. Two tests failed: `test_stats_migration.py::test_ct_api_settles_but_never_reads_or_writes_the_amount` and `test_grants.py::test_grant_matrix_matches_database`. Restored the same way.
- `uv run ruff check`, `uv run ruff format --check`, `uv run mypy`: pass (two E501 lines fixed, one test reflowed).
- `npm run generate -w @cotraining/contracts`: no diff in `packages/contracts`.
- `node scripts/check.mjs --full` with the rework staged: **pass, exit 0, "all 20 steps ok (--full)"** on the first run: pytest 1828 passed (alembic upgrade head and downgrade base included), mobile test 59 suites and 844 passed, contracts ok, compose smoke `GET /health -> 200`.

### Migration reversal note (fabrik-data)

- 0008 is expand only: three new tables, four nullable columns and one constraint on `forfeit_entries`, and their grants. Its downgrade revokes the grants and drops the tables, columns and constraint. That drops projection rows, which the replay rebuilds from `domain_events`, and the amount-ready and settle columns, which hold nothing before WP11 except the settle mark. 0007's schema is left as it was. `tests/db/test_stats_migration.py::test_downgrade_to_0007_drops_them_and_keeps_the_rows` and `test_migration_admin.py`'s downgrade base prove it.
- Rework round: 0008's downgrade refuses while a forfeit entry is settled or carries an amount (`settled forfeit entries exist`). The settle mark is user state the replay never rebuilds. The recovery path is written in DECISIONS item 18: export and restore, or rebuild from the `forfeit_settled` events. A downgrade of an empty or unsettled ledger is unchanged.
- `downgrade base` through 0007 refuses while rescue rows exist (0007's own recovery path). `tests/db` runs the rescue twin on a throwaway database (`fresh_db`), so no rescue row survives into a downgrade.
- Migrations and database commands ran only against `127.0.0.1` (4796 private, 4711 compose). Nothing is auto-applied anywhere, and no hosted database was touched. No maintenance window is needed: the change is expand only and has no backfill.

### Manual verification (pending human)

- The recorded negative-control outputs are real and the tree was restored. How to verify: read the outputs above, then check that `git -C C:/dev/af-wt/wp6-projections-stats-api-r2 diff` (unstaged) is empty. Status: **pending human verification**.
- No edit under `apps/` or `infra/`, no push. How to verify: `git -C C:/dev/af-wt/wp6-projections-stats-api-r2 diff --cached 40c4f6c --stat` lists only `services/api/`, `packages/contracts/`, `docs/DECISIONS.md` and `.rpi-tracking/`. `git -C ... remote -v` shows that an `origin` (github DavidGronborg/cotraining) now exists, although CLAUDE.md says there is none; this agent fetched and pushed nothing. Status: **pending human verification**.
- The DECISIONS edit stays inside the slice's own section. How to verify: read `git diff 40c4f6c -- docs/DECISIONS.md`. Status: **pending human verification**.

## Rework 2

Work list: the review log's open findings (F-M1, F-M2, F-M3, F-m1, F-m2). The NOTE rows RT7 to RT15 ask for no change and are left as they are.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1, RT2) | `services/api/cotraining/app/stats/service.py`, `services/api/AGENTS.md`, `docs/DECISIONS.md` (items 15, 17) | `streak_state` reads every live week and merges their owed deadlines. `rescue_used_this_week` reads any live week. The rule is recorded as item 17. |
| F-M2 (RT3) | `services/api/tests/app/test_stats_projection.py` | Three tests lock the next week at its instant before they read the state. All three fail on the old loop (negative control recorded). |
| F-M3 (RT4) | `services/api/alembic/versions/0008_game_projections.py`, `services/api/tests/db/test_stats_migration.py`, `docs/DECISIONS.md` (item 18) | The downgrade guard mirrors 0007's. Recovery path written. The downgrade test with a settled entry fails without the guard. |
| F-m1 (RT5) | `services/api/alembic/versions/0008_game_projections.py`, `services/api/cotraining/adapters/db/grants.py`, `services/api/tests/db/test_stats_migration.py`, `docs/DECISIONS.md` (item 19) | `ct_jobs` holds SELECT and INSERT on 0006's seven columns only, and the downgrade restores the table-wide grant. |
| F-m2 (RT6) | `services/api/cotraining/adapters/db/stats.py` | Fixed the comment and docstring rather than streaming: `replay_projections` takes the events whole. |

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `git mv` to `0008_game_projections.py`; id, down_revision, docstring; `alembic heads` = `0008` |
| Step 1.2 | `[x]` | `tests/db/test_migration_admin.py` marker, head pins, STRIPPED id, comment |
| Step 1.3 | `[x]` | `services/api/AGENTS.md` 3 markers, both sides kept |
| Step 1.4 | `[x]` | head pins in 7 migration test files; `test_head_is_0008_...` renamed |
| Step 1.5 | `[x]` | `tests/db/test_stats_migration.py` 0006 to 0007 (seed, downgrade), 0007 to 0008 (head) |
| Step 1.6 | `[x]` | `grants.py:32,318,354`, `adapters/db/stats.py:7`, `test_stats_events.py:4` |
| Step 1.7 | `[x]` | revision and migration tests on a private localhost Postgres; see Validation Phase 1 |
| Step 2.1 | `[x]` | `app/stats/mapper.py` |
| Step 2.2 | `[x]` | `app/stats/projector.py`; `tests/fakes.py` needed no change (its `sessions` already skips rescue rows) |
| Step 2.3 | `[x]` | characterisation: only the expected signature case and the known baseline failure |
| Step 3.1 | `[x]` | `service.py` `_owed` returns `_CurrentWeek` |
| Step 3.2 | `[x]` | `rescue_used_this_week` from the current week's `rescued` sessions |
| Step 3.3 | `[x]` | `week_recap` `rescued` and rescue-row XP; `MemberRecapView.rescued` |
| Step 3.4 | `[x]` | `MemberRecapResponse.rescued`; `tests/test_openapi.py` pin |
| Step 4.1 | `[x]` | `tests/app/stats_support.py` (`rescued_week`, `monday_rescued`, `close` waits) |
| Step 4.2 | `[x]` | five mapper cases |
| Step 4.3 | `[x]` | projection tests (a) to (e) plus the replaced streak test |
| Step 4.4 | `[x]` | service recap tests; route body `rescued` |
| Step 4.5 | `[x]` | database twin in `tests/db/test_stats_events.py` |
| Step 5.1 | `[x]` | AGENTS.md Stats bullet |
| Step 5.2 | `[x]` | DECISIONS slice section: item 2, notes on 4 and 11, items 13 to 16 |
| Step 5.3 | `[x]` | contracts regenerated and checked |
| Step 6.1 | `[x]` | staged; `check.mjs --full`, see Validation Phase 6 |
| Step 6.2 | `[x]` | three negative controls recorded and restored |
| Step 6.3 | `[x]` | ruff format and an import sort in the slice's tests |
| Step 6.4 | `[x]` | nothing beyond minor in the slice; the two infrastructure causes are recorded under Additional or Deviating Changes |
| Step 6.5 | `[x]` | this log |
| Step 4.5a (added) | `[x]` | round 1's `_week` and `_closed` in `test_stats_events.py` adapted to the rescue close; see Additional or Deviating Changes |
| Rework F-M1 (added) | `[x]` | `app/stats/service.py` `_owed`, every live week |
| Rework F-M2 (added) | `[x]` | three "after the next week locked" tests in `tests/app/test_stats_projection.py` |
| Rework F-M3 (added) | `[x]` | 0008 downgrade guard, DECISIONS item 18, downgrade test |
| Rework F-m1 (added) | `[x]` | `ct_jobs` column scope in 0008 and `grants.py`, DECISIONS item 19 |
| Rework F-m2 (added) | `[x]` | replay comment and docstring in `adapters/db/stats.py` |

## Additional or Deviating Changes

- `tests/db/test_stats_events.py`: round 1's `_week` now moves the clock to `week_end + rescue_window_hours` before `close_week`, and round 1's `_closed` event carries a `week_id`.
  - Reason: main's close waits out the rescue window of the misses it marks at the week end (DECISIONS wp5-rescue-api item 8). `week_closed` now needs `week_id` to read the rescued count; a payload without one maps to `None`. Round 1's DB tests had not run in round 2 research, so the plan named only the fake-backed failure.
  - Trace: Step 4.1 ("move round 1's helpers that close a week holding a miss past the rescue window too"), applied to the database helper as well.
- `projector.fact_for`: a `week_id` naming no week row reads zero sessions and gives `rescue_count = 0`, not `None`. Only a missing or malformed `week_id` gives `None`.
  - Reason: `PlanningStore` has no cheap week-by-id read in the projector's unit. The live hook only sees real weeks, and the hand-built event in the advisory-lock test relies on mapping.
  - Trace: Step 2.2.
- The rescue deadline in `owed_deadlines` is the rescue deadline itself, not "the earlier of the week end and that item's rescue window" (`StreakInputs` docstring). A rescue row is owed until the week end.
  - Reason: main's close waits for a rescue window that can run past the week's end (a Sunday miss), so the window, not the week end, is when that rescue stops being possible. The plan's step 3.1 says the same. Rescue rows still use the week end, as the plan says, so a rescue row claimed after Sunday never reads `at_risk`.
  - Trace: Step 3.1; DECISIONS item 15 states the rule as a proposal.
- Negative control (c) did not fail `test_streak_reads_rescued_after_a_verified_rescue`, contrary to plan step 6.2(c).
  - Reason: `rescue_used_this_week` reads the planning rows (a planned session now `rescued`), as plan step 3.2 specifies, not the fact feed. Dropping rescue from the mapper does not change it. Five rescue tests on the feed did fail.
  - Trace: Step 6.2.
- `MemberRecapView.rescued` is required on the app dataclass. Only the HTTP model is optional.
  - Reason: only the contract needs optionality (fixture literals), and the service always sets it.
  - Trace: Steps 3.3 and 3.4.

- Rework: `rescue_used_this_week` is true when a planned session of any live week is `rescued`, not only the earliest live week.
  - Reason: the review asked for a decision. While a Sunday miss's window is open, the first hours of the next week are already live, and a rescue there should read `rescued` without waiting. `at_risk` still outranks `rescued`. Recorded as DECISIONS item 17, a proposal.
  - Trace: F-M1.
- Rework: the F-M1 and F-M3 negative controls were restored from scratchpad copies, not with `git checkout --`.
  - Reason: the fixed files were unstaged at the time of the controls, so `git checkout --` would have restored the pre-rework staged version.
  - Trace: F-M2, F-M3 controls.

## Blockers

None. Every plan step and rework row is `[x]`; no step is `[?]`. The two check failures recorded under Release Summary were infrastructure causes outside the slice, and the third run passed.

## Release Summary

44 paths staged against `40c4f6c`: round 1's whole slice plus round 2's edits. They cover `services/api/`, `packages/contracts/` (generated), the slice's section of `docs/DECISIONS.md`, and `.rpi-tracking/`. Nothing under `apps/` or `infra/`.

Deploy notes:

- Revision `0008_game_projections` follows rescue's `0007` on one linear head. It is expand only, reversible, and needs no backfill; the replay fills the projections from `domain_events` as the owner or admin login. No window is needed, and nothing is auto-applied.
- The contract gains `MemberRecapResponse.rescued?: number`. The mobile app needs no change.
- No settings key was added.
- Rework round: 0008 now refuses its downgrade while a forfeit entry is settled. Before downgrading a database whose ledger has settles, follow DECISIONS item 18. `ct_jobs` loses table-wide access to `forfeit_entries` but keeps the seven columns the week close uses. The API surface and the contract are unchanged.
- `check.mjs --full` passed on its third run. The first two failed for causes outside the slice: the shared compose Postgres on 4711 collided with another writer, then two mobile jest cases timed out under load (they pass alone). If either recurs on land, rerun the check on an idle machine.
- An `origin` remote exists in this repository. Pushing stays David's.
