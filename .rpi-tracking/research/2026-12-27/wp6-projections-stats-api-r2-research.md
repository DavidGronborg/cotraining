<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp6-projections-stats-api-r2 | agent: research:wp6-projections-stats-api-r2 -->
# Research: wp6-projections-stats-api-r2 (round 2: renumber to 0008, merge with rescue, count rescued sessions)

**Commit:** 40c4f6c9d6f2a44547f1c0fa1fceffe6b0e02f84
**Branch:** run/wp6-projections-stats-api-r2
**Repo:** cotraining (worktree C:/dev/af-wt/wp6-projections-stats-api-r2)
**Date:** 2026-12-27

CoTraining BUILD wave W7f (cotraining-D6, cotraining-D8). Round 1 (`wp6-projections-stats-api`, research, plan and changes log under `.rpi-tracking/*/2026-12-27/wp6-projections-stats-api-*`) is staged whole on a tree cut from main `40c4f6c`, which now holds `wp5-rescue-api-r2` (`ec209be`: revision `0007_rescue`, `planned_sessions.rescue_of`, rescue week close, `WeekResponse.rescues` optional). This research covers only what changed since round 1: the revision number, the three conflict-marker files, and how rescue must reach the projections, the stats and the recap. Round 1's research stays the reference for everything else. Read-only investigation; the only command that ran code was the pytest baseline below.

## Scope and Success Criteria

- Scope in: revision `0007_game_projections` becomes `0008_game_projections` (`down_revision` `0007`) and every head pin and revision range that names the head; the conflict markers in `services/api/AGENTS.md` (3) and `services/api/tests/db/test_migration_admin.py` (1); rescue in the mapper, the projector feed, the stats `StreakInputs`, the recap and the tests; regenerated `packages/contracts`; the slice's own DECISIONS section.
- Scope out: `apps/`, `infra/`, the rescue rules themselves (landed, not edited), the forfeit ledger rows (week close writes them), money, snaps, the recap card image.
- Assumptions: (1) a rescue row's terminal fields and a week's session statuses do not change once the week is closed, so a mapper that joins the event with rows gives the same fact live and on replay (the same assumption as round 1, now also for `status = rescued`; see Evidence, week close). (2) The pact's `rescues_per_week` and windows come from `Settings`, not the mapper. (3) Nobody can be asked; open decisions carry a recommendation and the plan follows it.
- Success criteria for this research:
  - the planner can rename the revision, resolve the markers and write the rescue wiring without re-investigating `rescue.py`, `tick.py` or the folds;
  - each rescue rule is tied to an AC and a cited line, and the places where a wrong mapping would silently skew stats are named.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp6-projections-stats-api-r2 --repo <worktree> --term pact_stats --term replay_projections --term 0008_game_projections` exited 2 (`git grep in C:/dev/af-wt/wp5-rescue-api exited 128: not a git repository`: that worktree is listed `prunable`), so the search was repeated by hand per the skill: `git log --all -i -F --grep` and `-S` for the three terms found only 250e2cf and fb5aad7 for `pact_stats` (the pure folds, related, not this change); `replay_projections` and `0008_game_projections` had no hit. `git branch -a --list "*wp6*"` shows `run/wp6-projections-stats-api` (round 1, same change, unmerged) and this branch. `git worktree list` shows `C:/dev/af-wt/wp6-projections-stats-api` (round 1's worktree, HEAD 58b2d7a, never landed) and this one. Round 1 is this change's earlier round, which the task names; nothing of it is on main.
- Task kind: new - STAGE-INPUT `taskKind`; the slice adds persistence, replay and routes that do not exist on main (`git ls-tree 40c4f6c services/api/cotraining/app` has no `stats`).
- Premise: N/A - new work. The claims about main that round 2 leans on (rescue shape, week close) are confirmed under Evidence with file:line at `40c4f6c`.

## Research Questions

1. What is main's rescue, and which events, rows and counts does it produce that the projections must read?
2. How must each of the four mapped facts change (`is_rescue`, `rescue_count`, a rescue row's miss) so every fold gives the right number?
3. How does week close count rescued sessions, and when can a replay still read the same rows?
4. What does each of `streak_state`'s two rescue inputs mean now, and what must the recap show?
5. What does the renumber to 0008 touch, and what are the conflict markers?
6. What contract change does the combined API need, and does a new field break a mobile fixture?
7. What is the state of the staged slice on main today (what fails)?

## Selected Approach

**Keep round 1's design unchanged and add rescue as row joins in the mapper, the stats service and the recap, behind the lines round 1 marked `# rescue: wp5-rescue-api`; renumber the revision to 0008.**

Concretely:

1. **Revision.** Rename `0007_game_projections.py` to `0008_game_projections.py`; `revision = "0008"`, `down_revision = "0007"` (main's `0007_rescue.py:30-31`). Expand-only stays; no change to the tables. Move every head literal that means "upgrade head" from `"0007"` to `"0008"`; keep a literal `"0007"` only where a test deliberately stops at the rescue revision (list under Evidence). `test_stats_migration.py` seeds and downgrades to `"0006"` and must seed and downgrade to `"0007"` instead (the downgrade of 0007 refuses while a rescue row exists, which a seed there has none).
2. **`is_rescue`.** The mapper sets `is_rescue = session.rescue_of is not None` from the session row it already joins (`PlannedSessionRecord.rescue_of`). Round 1 fed `fold_xp`, `reliability` and `fold_badges`, which already read `is_rescue` (`xp.py:110`, `reliability.py:51`, `badges.py:85`), so a verified rescue row earns session XP plus `xp_rescue_session`, no fast-proof bonus, counts for nobody's reliability, and can earn `first_rescue`.
3. **A rescue row's miss maps to no fact.** `session_missed` for a row with `rescue_of` set returns `None`: `SessionMissedFact` has no rescue flag and `reliability` counts any missed fact against its owner (`reliability.py:55-57`), while the rule is that rescue sessions "count for nobody" (`reliability.py:11-12`; DECISIONS W3 item 5). The original of a rescued miss keeps its own `session_missed` fact: the rescued partner's miss still lowers that partner's score (`reliability.py:11-13`).
4. **`rescue_count`.** `week_closed` gains `Needs.WEEK`: the projector reads the week's sessions through the planning port and sets `rescue_count` = the number of the week's planned sessions with status `rescued`, which equals the sum of `rescued` the close itself tallied (`tick.py:406-407`, `rescue.py:158-163`). It reads the `week_id` the event already carries (`tick.py:442`). So `fold_xp` gives a perfect-week entry only for a succeeded week with no rescued session (`xp.py:149`).
5. **`streak_state` inputs (round 1 decision 4, now with rescue).** The current week is the latest locked week whose local end is not past, or whose close is still waiting for an open rescue window. `owed_deadlines` = the week end once per current member's planned session still in `planned`, `due`, `live` or `disputed` (round 1), plus the week end once per open rescue row (its status in the same set), plus `week_rescue_counts(...)`'s open rescue deadlines (a missed session with no rescue row while the week has one left; `rescue.py:164-168`), which is AC-6.7's "the rescue window ends". `rescue_used_this_week` = the current week has a verified rescue row (an original now `rescued`). `verified_since_close` is unchanged.
6. **Recap.** `MemberRecapView` gains `rescued` (the member's planned sessions with status `rescued`), and the XP subject set gains the week's rescue row ids, so a rescue's XP shows in its week. `missed` stays "status missed" of the member's planned sessions, so a rescued session leaves `missed` and enters `rescued`; `verified` stays own planned sessions only (a verified rescue row counts for nobody's verified, `tick.py:401-405`). The new response field is `Field(default_factory=int)`-style, never a literal default, so the generated client types it optional (W7 decision 14).
7. **Forfeits.** Nothing to project: main's close writes one `forfeit_entries` row per member short, counting verified plus rescued (`tick.py:436-452`, `week_close.members_short`), and a week saved by a rescue writes none (AC-5.8). The slice's tests assert that through the real close, and that replay (which clears only the three projection tables, `adapters/db/stats.py:367-369`) leaves the ledger alone.
8. **Markers.** Keep both sides: `services/api/AGENTS.md` overview, Migrations paragraph and the Conventions bullets (the rescue bullet and the stats bullet both stay, rescue first), and `test_migration_admin.py`'s docstring sentence naming 0007 as W7's rescue (no ownership change) and 0008 as W7's game projections (its CREATE grant). Revisions that take the CREATE grant: round 1's `0008` does (round 1's `STRIPPED` case, renamed `0008-without-schema-create`); 0007 does not.
9. **Contract.** After the code is in place, regenerate (`npm run generate -w @cotraining/contracts`) from the combined API and let `scripts/check.mjs` compare; never merge the two generated files by hand. The merge base already carries main's `rescues?:` and the slice's four operations (the staged diff of `packages/` adds 1004 lines, no deletion).

**Rationale:** Round 1's mapper joins the session row precisely so rescue could change two marked lines; main's rescue is a `planned_sessions` row, so the join is `rescue_of`, with no payload change and no new column on the projection tables (`game_facts.is_rescue` and `rescue_count` already exist, `adapters/db/stats.py:55-76`). Week close waits for every rescue window and every rescue row to be terminal before it closes (`tick.py:393-395`, `tick.py:406-413`), so the rows a replay reads at the close event are the rows live saw. The rescue row's own miss must be dropped or the rescuer's reliability falls for an extra session, which AC-5.6 and W3 forbid.

**Pattern reference:** `app/stats/mapper.py:62-125` (the join and the two marked lines), `app/checkin/rescue.py:155-168` (`week_rescue_counts`), `app/checkin/tick.py:401-413` (verified, rescued, deadlines), `alembic/versions/0007_rescue.py:30-34` (revision header).

**Implementation impact (preview, not a plan):**

- `services/api/alembic/versions/0007_game_projections.py` renamed to `0008_game_projections.py` (id, `down_revision`, docstring, "0001 to 0007" prose).
- `services/api/cotraining/app/stats/mapper.py` (rescue flag, rescue miss, `Needs.WEEK`, `rescue_count` argument), `projector.py` (`fact_for` reads the week's sessions), `service.py` (inputs, recap), `model.py` (`MemberRecapView.rescued`), `http/stats.py` (response model), `tests/fakes.py` only if the stats fake needs a handle.
- Tests: `tests/app/test_stats_mapper.py`, `test_stats_projection.py` (replace `test_rescued_is_not_reachable_before_rescue`; new rescue cases with the real rescue commands and tick), `test_stats_service.py`, `tests/http/test_stats_routes.py`, `tests/db/test_stats_events.py` (rescue through the database, replay equals live), `test_stats_migration.py`, `test_migration_admin.py`, and the head pins in `test_checkin_migration.py`, `test_identity_migration.py`, `test_migration.py`, `test_outbox_migration.py`, `test_pact_migration.py`, `test_planning_migration.py`, `test_rescue_migration.py`.
- `services/api/AGENTS.md`, the slice's DECISIONS section (renumber text, the rescue decisions), regenerated `packages/contracts`.

## Evidence

### Codebase

- `alembic/versions/0007_rescue.py:30-34,36-60` - main's 0007: `revision = "0007"`, `down_revision = "0006"`, adds `planned_sessions.rescue_of`, `ck_planned_sessions_rescue_self`, unique index per missed session, and a partial `uq_planned_sessions_day`; `:63-72` its downgrade refuses while any rescue row exists. `ls services/api/alembic/versions` at this tree lists both `0007_game_projections.py` and `0007_rescue.py`: two heads until the rename.
- `app/checkin/rescue.py:1-19,53-56,155-168` - a rescue is a `planned_sessions` row owned by the partner with `rescue_of`, due at the claim; the original flips `missed -> rescued` only when the rescue row is verified; `week_rescue_counts(sessions, rescues, settings)` returns the rescued count per member and the open rescue deadlines.
- `app/checkin/commands.py:228-247` `apply_rescue` and `:428-447` approve - one `session_verified` event for the rescue row, carrying `rescued_session_id`; the original's flip writes no event of its own (DECISIONS wp5-rescue-api item 7). `:498-537` the claim writes `rescue_claimed` (not mapped; ids and instants only), `session_id` = the new row, `rescue_of`, `owner_id` = the rescuer, `missed_owner_id`.
- `app/checkin/tick.py:330-352` - auto-approve of a rescue row also calls `apply_rescue` and carries `rescued_session_id`. `:378-413` `close_week`: `sessions` (planned only), `rescues = store.rescue_sessions(week.id)`, the close needs every session and rescue row terminal (`:393-395`), then `verified` counts own planned sessions `verified`, `rescued, deadlines = week_rescue_counts(...)`, `rescue_tallies`. `:436-452` one forfeit entry per member short; `:440-448` the `week_closed` payload: `week_id`, `week_start`, `outcome`, `streak`, `short`.
- `domain/rescue.py:28-50`, `domain/week_close.py:39-57,80-82` - `MemberTally(verified, rescued)`; a week succeeds only if each member's verified plus rescued meets target; at most `rescues_per_week` rescues.
- `app/stats/mapper.py:16-17,97,125` - the two lines round 1 marked: `is_rescue=False` and `rescue_count=0`. `app/stats/service.py:178` - `rescue_used_this_week=False`; `:114-150` `_owed`/`_OWED` (round 1: current week = latest locked week whose local end is not past; planned sessions only, via `store.sessions`, which never returns a rescue row, DECISIONS wp5-rescue-api item 1). `:199-210` the recap counts `verified` and `missed` over `store.sessions(week.id)` only and builds the XP subject set from those ids.
- `domain/xp.py:110-125,149` - `is_rescue` earns `xp_rescue_session` and no fast-proof bonus; a perfect week needs `succeeded` and `rescue_count == 0`. `domain/reliability.py:11-13,51-57` - a rescue verified fact `continue`s; any missed fact counts against its owner. `domain/badges.py:85-86` - `first_rescue` per pact. `domain/streak.py:56-68,88-96` - `StreakInputs.owed_deadlines` ("each session or rescue still owed in the current week") and `rescue_used_this_week -> RESCUED`.
- SPEC (platform record): AC-5.6 (rescue within the window, week close waits), AC-5.7 (verified plus rescued), AC-5.8 (one forfeit entry per member who missed, `SPEC.md:183`), AC-6.4 (creditor settles; amount columns unread, `:190`), AC-6.6 (drop and replay reproduces identical stats, no counter columns, `:192`), AC-6.7 (`at_risk`: "a session or rescue is still owed and the week or the rescue window ends within `streak_risk_hours`", `:193`), AC-X3 (idempotent, `:106`).
- Head pins to move (grep of `tests/` at this tree): `tests/db/test_checkin_migration.py:44,160`; `test_identity_migration.py:203`; `test_migration.py:116`; `test_outbox_migration.py:90,131`; `test_pact_migration.py:126`; `test_planning_migration.py:97,221`; `test_migration_admin.py:6,9,11,120,147,218,254` (docstring, two head asserts, the `0007-without-schema-create` STRIPPED id, a comment "0001 to 0007"); `test_rescue_migration.py:44,88,111` (check each: `:44` and `:111` read the version after `upgrade head` and become `"0008"`; `:88` follows a refused downgrade inside one transaction, so it also reads the head, `"0008"`; `:50,87,94,95` downgrade to `"0006"` through 0008 and 0007 and stay); `test_stats_migration.py:26-27,47,56-57,88,117,138-142,156` (round 1's `0006` seeds and pins; its downgrade target becomes `"0007"`, its head pins `"0008"`).
- Conflicts: `services/api/AGENTS.md:5-9` (overview paragraph, both sides long: main's names the rescue route and week close, the slice's names the stats routes), `:54-58` (Migrations: main says "0001 to 0006 grant CREATE ... (0007 changes no ownership and grants none)", the slice says "0001 to 0007 grant"; the merge is "0001 to 0006 and 0008 grant ..., 0007 changes no ownership"), `:101-105` (two Conventions bullets, both kept). `tests/db/test_migration_admin.py:8-12` (docstring: main "0007, W7's rescue, changes no ownership"; the slice "0007 W7's game projections"). `docs/DECISIONS.md` has no marker; it keeps both sections.
- Baseline today: `uv run pytest tests/app tests/http tests/test_composition.py tests/test_openapi.py` on the staged tree fails exactly one test, `tests/app/test_stats_projection.py::test_rescued_is_not_reachable_before_rescue` (`mixed_week_after_lock`, `close_weeks() == 0`, expected 1: the close now waits out the rescue window, `tick.py:410-413`). Everything else on those paths passes with the hook against main's fakes, so the merge itself is mechanically clean; `tests/db` was not run (the markers in `test_migration_admin.py` would stop its collection, and no database was started).
- Contract: `packages/contracts/openapi.json` and `src/schema.d.ts` carry the slice's four operations (`git diff --cached 40c4f6c --stat -- packages`: 578 and 426 insertions, no deletion), and main's `rescues?:`; both are generated, so a regeneration after the code change is the only edit.

### External

- None. No external service or documentation was used (pure Python, PostgreSQL 16 SQL and FastAPI already pinned).

### Conventions Observed

- Marked lines for the sibling's seam, edited by the sibling's round - `app/stats/mapper.py:97,125`, `app/stats/service.py:178`.
- A new response field is optional in the contract: `default_factory` or `None`, never a literal default - DECISIONS wp5-rescue-api item 14; `tests/test_openapi.py` pins `WeekResponse.rescues`.
- Revision files import nothing from `cotraining`; literal role names; the guarded `GRANT CREATE ON SCHEMA public` only where ownership changes - `0007_rescue.py:21-25`, `0006_checkin.py`.
- A refusal is a typed exception; payloads carry ids, counts and instants only - `app/checkin/rescue.py:85-110`.
- The mapper is pure, joins rows passed as arguments and reads no clock - `app/stats/mapper.py:19-20`.

## Alternatives Evaluated

### Alternative A: carry rescue facts in the event payloads

- Summary: add `is_rescue` and `rescue_count` to `session_verified` and `week_closed` payloads so replay needs no join.
- Pros: replay reads only events.
- Cons: edits `checkin/commands.py` and `checkin/tick.py` (the rescue slice's files, landed and reviewed); events already written lack the fields, so replay of old rows still needs the join; `session_verified` already carries `rescued_session_id` only.
- Rejected because: the row join reproduces the same values for old and new events (`rescue_of` and statuses are stable once terminal), and the task's file ownership names the stats modules, not the check-in commands.

### Alternative B: `rescue_count` = number of rescue rows of the week, any status

- Summary: count `rescue_sessions(week_id)`, as the claim's allowance does (DECISIONS wp5-rescue-api item 3).
- Pros: one query, matches "a rescue was claimed".
- Cons: a succeeded week whose claimed rescue row was missed (the target met without the rescued session) would lose its perfect-week XP although no rescue counted toward the success.
- Rejected because: AC-5.7 and the close tally by rescued sessions; the XP rule is "a succeeded week with zero rescues" (`xp.py:14,149`), and the rescued count is the number the close itself used.

### Alternative C: map the rescue row's miss and let the fold ignore it

- Summary: emit a `SessionMissedFact` for a rescue row and add a rescue flag to the fact.
- Pros: the fact stream is a complete record.
- Cons: edits `domain/game_facts.py` and `reliability.py`, the landed pure folds; every fold would need the flag.
- Rejected because: dropping the fact at the mapper gives the rule with no domain change, and the replay shares the mapper (`mapper.py:19-20`).

### Alternative D: make the stats read compute rescue from `domain_events` only

- Summary: derive counts from the `rescue_claimed` events at read time.
- Pros: no planning-port read in the mapper.
- Cons: `ct_api` has no read of event payloads (`grants.py:71-97`); the claim event does not say whether the rescue row was verified or missed.
- Rejected because: the planning rows are readable by the roles that run the hook and give the final status.

## Open Decisions for the User

1. `rescue_count` meaning - options: rescued planned sessions of the week (recommended; equals what the close tallied) or rescue rows of any status. See Alternative B. The plan follows the recommendation and a test pins it.
2. Streak risk with rescue - AC-6.7 reads "a session or rescue is still owed and the week or the rescue window ends within `streak_risk_hours`". Recommendation: owed = open planned sessions, open rescue rows and an unrescued miss whose rescue window is still open (so a miss with a rescue left makes the streak `at_risk` as its window nears its end); `rescue_used_this_week` = a verified rescue in the current week. Confirm or name another rule.
3. The recap's `rescued` count and the XP subject set including rescue rows - recommendation: yes, optional field. No snap field either way (AC-6.5 is out).
4. Round 1's open decisions stay as round 1 took them: settle in scope (decision 1), replay by the owner or admin login (2), user badges across pacts (3), `pact_completed` mapped but not wired in the tick (5), recap contents (6). Nothing in round 2 changes them.

## Potential Next Research

- Hosted replay and the hosted `ct_jobs` login so the hook runs in the tick - Reason: W7 decision 14 and wp0-hosted-jobs-db; unchanged from round 1. Reference: round 1 research, Potential Next Research.
- Wiring `complete_due` into the tick - Reason: no completed-pact XP or badge arises until then. Reference: `app/pact/commands.py:464`.
- A shared recap card with the rescue count (AC-6.5, `wp6-mobile-recap`) - Reason: the optional `rescued` field is the data it will read. Reference: `SPEC.md` WP6.

## Risks (for the planner)

- **Two heads until the rename.** `alembic heads` returns two ids at this tree; rename first, then run the revision tests.
- **Rescue week-close wait.** Round 1's tests that close a week with a miss at the week end need the clock moved past `rescue_window_hours` (main's own tests did the same, DECISIONS wp5-rescue-api item 8); `test_rescued_is_not_reachable_before_rescue` is the one failing now, and its name and premise are the thing to replace.
- **`downgrade` through 0007.** `downgrade 0006` from 0008 runs 0008's downgrade, then 0007's, which refuses while rescue rows exist; round 1's down-and-up test seeds no rescue row, so it stays valid, and `tests/db/support.delete_rescue_rows` exists for a rescue case.
- **Hook failure blocks commands.** A bug in the new join (a missing week row) must not roll back a check-in: the mapper returns `None` for a missing row, as round 1 does for a missing session.
- **Negative controls to script** (restore with `git checkout --` after staging): drop one event from the replay and the replay-equals-live test fails; let a non-member read a pact's stats and its test fails; drop the rescue events from the projection feed (the `session_verified` of a rescue row, or the mapper's rescue flag) and a stats test with a rescued session fails.
- **Verification** is `node scripts/check.mjs --full` (alembic upgrade head and downgrade base included, Postgres through compose, `uv sync --project services/api` and `npm ci` first, `CLAUDE.md`).
