<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: research:wp6-projections-stats-api -->
# Research: wp6-projections-stats-api (projection tables, replay, forfeit ledger, stats and recap reads)

**Commit:** 58b2d7a0a2070f2e4c952cab7da8329986d75cc6
**Branch:** run/wp6-projections-stats-api
**Repo:** cotraining (worktree C:/dev/af-wt/wp6-projections-stats-api)
**Date:** 2026-12-27

CoTraining BUILD wave W7c (cotraining-D6, cotraining-D8). WAVE-PLAN W15 `wp6-projections-replay-ledger` is brought forward on the manual path: projection tables fed by the landed pure folds (`domain.xp`, `reliability`, `badges`, `streak`, `game_facts`), a replay that rebuilds them from `domain_events`, the amount-ready forfeit ledger, and member-only stats and weekly recap reads. No snaps exist before the gate, so none appear. The sibling slice `wp5-rescue-api` edits `services/api` in parallel. Evidence is at the commit above; read-only investigation, nothing was run against a database.

## Scope and Success Criteria

- Scope in: new migration `0007`; `game_facts`, `xp_entries`, `badge_awards` tables; a projection hook in `run_command`; a replay function; ledger columns on `forfeit_entries`, a ledger read and a creditor-only settle; `GET .../stats` and `GET .../weeks/{week_start}/recap`; grants and `grants.py`; fakes; tests; `AGENTS.md`; regenerated `packages/contracts`; a `W7 decisions (slice wp6-projections-stats-api, 2026-12-27)` section in `docs/DECISIONS.md`.
- Scope out: `apps/`, `infra/`, rescue (AC-5.6), snaps and the recap card image (AC-6.5, W15 `wp6-mobile-recap`), any amount or money code, the slow-verifier penalty (W3 decision 6), wiring `complete_due` into the tick, the hosted `ct_jobs` login.
- Assumptions: (1) a session's terminal fields (`slot_start_at`, `started_at`, `ended_at`, `verified_at`, `verified_by`, `snap_count`) do not change after `verified` or `missed`, so a mapper that joins an event with the session row gives the same fact live and on replay (rescue, a later slice, may revisit a missed session). (2) AC-6.6 "replaying `domain_events`" means events joined with the retained session, week and pact rows, as `game_facts.py:3-6` prescribes. (3) Both pre-gate readers are David and synthetic accounts, so no backfill of old events is needed beyond what replay does.
- Success criteria for this research:
  - the planner can write the revision, the hook, the mapper, the stores and the routes without re-investigating the grants, the event payloads or the fakes;
  - the selected approach is supported by cited evidence and names the points where `wp5-rescue-api` will collide.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp6-projections-stats-api --term pact_stats --term projection_replay --term wp6-projections` (from the platform, `--repo` the worktree) exited 1 with 47 hits, all for the term `pact_stats`: commits 250e2cf (`dom-game-projections`) and fb5aad7 (`dom-week-close-streak-verdict`) and their `.rpi-tracking` plans, research and reviews in main and in other worktrees. All are related: they landed the pure folds this slice wires up, and neither adds a table, replay or route. Terms `projection_replay` and `wp6-projections` had no hit; `git branch -a` shows no `*wp6*` branch other than this one. The sibling `wp5-rescue-api` worktree is a different change.
- Task kind: new - STAGE-INPUT `taskKind`; persistence, replay and routes for the folds do not exist.
- Premise: N/A - new work, no behaviour to confirm. The facts the design leans on are cited below under Evidence.

## Research Questions

1. How do the landed folds take their input, and what can an event alone give them?
2. Where does a projection write belong so it is idempotent, atomic with its event and safe under concurrent commands?
3. Which grants, tables and revision shape does the non-superuser admin pattern need?
4. How does replay rebuild identical rows, and what proves it?
5. What does the ledger already have, and what is amount-ready and creditor-only settle?
6. What do the stats and recap reads return, and what routes and guards apply?
7. Where will `wp5-rescue-api` collide?

## Selected Approach

**Fact ledger written in the command's transaction by one hook in `run_command`, derived rows rebuilt per pact, stats computed at read.**

Tables, new revision `0007` (expand only):

- `game_facts`: one row per mapped event, primary key = the event's `seq` (so a repeated application is `ON CONFLICT DO NOTHING`, AC-X3), columns for the four fact kinds (`kind`, `pact_id`, `session_id`, `owner_id`, `verifier_id`, `week_start`, `is_rescue`, `due_at`, `started_at`, `submitted_at`, `at`, `snap_count`, `succeeded`, `rescue_count`, `length_weeks`), CHECKs per kind.
- `xp_entries`: one row per `XpEntry` of `fold_xp` (pact_id, kind, subject_id, xp, earned_by). No total, level or counter column.
- `badge_awards`: one row per `BadgeAward` (badge, owner_kind, owner_id, at, seq).
- `forfeit_entries` gains nullable `currency`, `amount_minor`, `settled_at`, `settled_by` (E6-4, AC-6.4). No code reads currency or amount.

`pact_stats` is a read model, not a table: XP total and level come from the entries (`level_for`), streak count from `fold_streak` over the closed-week facts, `streak_state` from `streak_state(StreakInputs, now=clock.now())`, reliability per member from `reliability(facts, user, now)`, badges from `badge_awards`. This is what makes AC-6.6 ("no mutable counter columns for streak, XP, level, reliability or badges") true by construction, and keeps the time-dependent values (`streak_state`, reliability's rolling window) out of storage.

Feed: in `run_command`, after `seq = await uow.append(...)` and before `commit` (`app/events.py:123-124`), call `uow.stats.apply(event, seq, occurred_at)`. A new module `cotraining/app/stats/` holds the mapper (`event -> GameFact`, joining the session, week and pact rows through the existing stores), and `rebuild_pact`: take `pg_advisory_xact_lock(hashtext(pact_id))`, insert the fact, read the pact's facts, run `fold_xp` and `fold_badges`, delete and insert the pact's `xp_entries` and `badge_awards` (and, for user-owned badges, the awards of the users the fact touches, folded over the facts where they are owner or verifier). Mapped events: `session_verified`, `session_missed`, `week_closed`, `pact_completed`; every other type is a no-op. A projection error rolls the command back, which is AC-X2's atomicity.

Replay: `replay_projections(...)` empties the three tables, reads `domain_events` in `seq` order, maps each relevant event through the same mapper and rebuilds every pact. Live and replay share one mapper and one `rebuild_pact`, so equality is a test, not a hope. It runs as the table owner or admin (see Open Decisions 2); the app roles gain no read on `domain_events`.

Reads (member-only, `require_member`): `GET /v1/pacts/{pact_id}/stats`, `GET /v1/pacts/{pact_id}/weeks/{week_start}/recap`, `GET /v1/pacts/{pact_id}/forfeits`; and `POST /v1/pacts/{pact_id}/forfeits/{entry_id}/settle`, creditor only, one `forfeit_settled` event.

**Rationale:** The folds are order- and duplicate-independent over `resolved(events)` (`game_facts.py:113-137`), so a stored fact set is rebuildable in any order and the hook can be incremental. `domain_events.seq` has gaps and is not commit order (`docs/DECISIONS.md:169`), which rules out a cursor-based projector that reads past the last seq. A hook inside the command's transaction needs no cursor and no read of `domain_events` by `ct_api` or `ct_jobs`, whose only grant there is `SELECT (seq)` (`grants.py:71-85`, `:86-97`). The Postgres row lock `FOR UPDATE` cannot serialise rebuilds, because `ct_jobs` holds no UPDATE on `pacts` (`grants.py:157-166`); an advisory transaction lock needs no table privilege.

**Pattern reference:** one-event-per-command and projection ports forwarded by the unit of work: `app/events.py:42-123`, `adapters/db/uow.py:52-81`; store protocol plus SQL adapter plus in-memory fake: `app/ports.py:465-727`, `adapters/db/planning.py`, `tests/fakes.py:762-830`; expand-only revision with guarded schema CREATE: `alembic/versions/0006_checkin.py:57-202`.

**Implementation impact (preview, not a plan):**

- `services/api/alembic/versions/0007_game_projections.py` (new); head pin `0006` -> `0007` in `tests/db/test_migration.py:116`, `test_checkin_migration.py:44,160`, `test_planning_migration.py:97,221`, `test_identity_migration.py:203`, `test_migration_admin.py` (head literal at both `0006` asserts, `CHECKIN_TABLES` list, a `0007-without-schema-create` STRIPPED case, the "0001 to 0006" docstring text); also `test_outbox_migration.py`, `test_pact_migration.py` where they name 0006.
- `cotraining/adapters/db/grants.py` (new entries; the module docstring); `tests/db/test_grants.py` compares it with the head.
- `cotraining/app/ports.py` (`StatsStore`, `UnitOfWork.stats`), `app/events.py` (hook; `_HandlerView` unchanged), `adapters/db/uow.py` (`stats` property), `adapters/db/stats.py` (new SQL store), `app/stats/` (new: mapper, rebuild, replay, `StatsService` reads and settle), `tests/fakes.py` (`InMemoryStatsStore`, `FakeUnitOfWork.stats`, snapshot and rollback), `composition.py` (`Container.stats`), `http/stats.py` (new router), `http/__init__.py` (include), `settings.py` only if a key is needed (none expected; the count stays 85 at `tests/test_settings.py:121`).
- Tests: domain-free fakes tests per mapped event; `tests/db/` twins (one event per command, replay equals live, advisory-lock concurrency, grants); membership enumeration `tests/http/test_pact_membership.py:43-45` list gains the new `{pact_id}` routes; `tests/test_openapi_auth.py` needs nothing if the router uses `current_user`.
- `packages/contracts` regenerated with `npm run generate -w @cotraining/contracts`; `services/api/AGENTS.md`; `docs/DECISIONS.md` section.

## Evidence

### Codebase

- `domain/game_facts.py:1-26,39-137` - the four fact types (`SessionVerifiedFact`, `SessionMissedFact`, `WeekClosedFact`, `PactCompletedFact`), each with `seq` and `at`; `resolved` keeps one fact per subject, the later by `(at, seq)`. The docstring says an `app` mapper joins stored events with session and pact state; D8: no fold reads `snap_count`.
- `domain/xp.py:136-189` `fold_xp(events, settings) -> Mapping[str, PactXp]` with per-entry `XpEntry(kind, subject_id, xp, earned_by)`; `level_for` at `:90-107`. `domain/badges.py:68-114` `fold_badges` returns `frozenset[BadgeAward]`; user badges (`first_verified_session`, `verifications_given_50`) span pacts. `domain/reliability.py:39-60` takes `as_of`. `domain/streak.py:42-56,59-104` `next_streak`, `fold_streak`, `StreakInputs`, `streak_state(inputs, now=, settings=)`.
- `domain/week_close.py:56-124`, `app/checkin/tick.py:344-431` - week close writes `pact_weeks.closed_at` and `streak_after`, one `forfeit_entries` row per member short (creditor = other member, pact's `forfeit_text` copied), and the `week_closed` event with `week_id`, `week_start`, `outcome`, `streak`, `short` (`tick.py:415-423`). `rescue_deadlines=()` and rescue is "not modelled yet" (`tick.py:34-35,403`).
- `app/checkin/commands.py:96-109` `checkin_event` payload: `pact_id`, `session_id`, `owner_id`, `mode`, plus per command `by` and `source` (approve, `:318-324`), `reason` (missed, `:292-297,330-335`), `ended_at`. The event row carries `pact_id` and `occurred_at`. The payloads do not carry `due_at`, `started_at`, `submitted_at` or `verified_at`; the session row does (`app/ports.py:~455-480` `PlannedSessionRecord`).
- `session_missed` is written at five sites: end below minimum (`commands.py:292`), dispute second time (`:330`), auto-end below minimum (`tick.py:140`), expire-dispute (`:178`), mark-missed (`:213`). `session_verified` at approve (`commands.py:318`) and auto-approve (`tick.py:278`, `by=None`).
- `app/pact/commands.py:76-81,440-470` - pact events built by `_event(kind, pact_id, actor)`; `pact_completed` carries no `length_weeks` (`pact_created` does, `:216`); the tick does not call `complete_due` (`services/api/AGENTS.md`, W4 pact-api decision 9). `ct_jobs` cannot read `pacts.length_weeks` today (`grants.py:157-166`).
- `app/events.py:94-123` `run_command`: handler, `uow.append`, `uow.commit`; `_HandlerView` forwards `identity`, `pacts`, `outbox`, `planning` only (`:47-70`). `app/ports.py:38-82` `UnitOfWork` protocol; `adapters/db/uow.py:52-81` property per store.
- `adapters/db/grants.py:71-97` `domain_events`: `ct_api`/`ct_jobs` INSERT five columns and `SELECT (seq)`; `ct_erasure` SELECT `seq, pact_id, actor_id, payload`; `ct_readonly` table SELECT. `:229-312` `pact_weeks`, `planned_sessions` (ct_jobs `_api` = SELECT and INSERT table-wide, UPDATE on check-in columns), `forfeit_entries` (`:314-321`): `JOBS: _api()` only, no role updates it, `ct_api` has no access, `ct_readonly` lacks `forfeit_text`. The grants test compares this mapping with the database at head (`AGENTS.md` Conventions, "Migrations").
- `alembic/versions/0006_checkin.py:57-202` - `forfeit_entries` columns (`id, pact_id, pact_week_id, user_id, creditor_id, forfeit_text, created_at`, UNIQUE `(pact_week_id, user_id)`); revisions import nothing from `cotraining`; the guarded `GRANT CREATE ON SCHEMA public TO ct_owner` around `ALTER TABLE ... OWNER TO ct_owner` runs only for a non-superuser (`:160-176,179-188`); `TABLES` tuple, `_GRANTS`, `_REVOKES`, downgrade drops the new table. `tests/db/test_migration_admin.py:62-66,125,129,146-173,178-243` pins head `0006`, lists `CHECKIN_TABLES`, and has one `STRIPPED` case per revision.
- `tests/test_settings.py:121` pins 85 keys. `tests/http/test_pact_membership.py:43-45` enumerates `{pact_id}` routes; `http/deps.py:64-89` `require_member`, `require_session_member`; `http/checkin.py:28-45` router shape (prefix `/v1`, `current_user` dependency, 401/503 responses, `_answer` mapping `PlanningNotFound` to 404 and `PlanningConflict` to 409).
- `tests/fakes.py:762-830` `FakeUnitOfWork` holds in-memory stores, snapshots them on enter and restores on rollback; every new store needs the same. `composition.py:73-199` builds `Container` (a `stats` service is added; `build_checkin_tick` is unchanged).
- Prior decisions the design keeps: W3 `dom-game-projections` 11-14 (badge owners, `resolved`, facts not events), W7 decisions 10 and 14 (week close, grants), W2 decision 9 (`seq` not commit order), W7 decision 12 (T20 accepted, manual loop).

### External

- None. No external service or documentation was needed; the slice is pure Python, PostgreSQL 16 SQL and FastAPI already pinned in `uv.lock`.

### Conventions Observed

- One command, one event, projection writes through the unit of work's ports - `app/events.py:1-12`, `adapters/db/uow.py:1-12`.
- Expand-only revisions with literal role names and grants, `TABLES` owned by `ct_owner`, guarded schema CREATE, `downgrade` revoking and dropping - `0006_checkin.py:57-202`.
- Store = Protocol in `ports.py` + SQL `text()` adapter + in-memory fake with snapshot - `ports.py:465-727`, `adapters/db/planning.py:1-90`, `tests/fakes.py`.
- A refusal is a typed exception mapped to 404 (one body) or 409 (code as `detail`) in the router - `http/checkin.py:62-69`.
- Payloads carry ids, counts and instants only; never free text - `AGENTS.md` Conventions, "Check-in".
- A new route either depends on `current_user` or joins the public list; every `{pact_id}` route depends on `require_member` and the membership test enumerates them.
- Tests: fake test per command (`tests/app/`) and a `ct_api`/`ct_jobs` database twin (`tests/db/`), synthetic names only.
- Domain purity and the literal scan: no numeric literal equal to a settings default under `cotraining/` (`tools/scan.py`); folds and mappers stay free of clock reads (the mapper takes `now` and rows as arguments; only the read service reads the injected clock).

## Alternatives Evaluated

### Alternative A: tick-driven projector with a seq cursor

- Summary: a `ct_jobs` tick step reads `domain_events` past a stored cursor, maps and applies.
- Pros: no change to `run_command`; no change to the five command sites.
- Cons: `seq` is not commit order, so a lower seq committing late is skipped (`docs/DECISIONS.md:169`); needs a new SELECT grant on `domain_events` for `ct_jobs`, widening W2 decision 3; stats lag a beat; the hosted tick has no database login (W7 decision 14).
- Rejected because: the skip hazard is a correctness bug, and AC-X2 wants projection updates in the command's transaction.

### Alternative B: per-site fact insert in each handler

- Summary: each of the nine `session_*`, `week_closed` and `pact_completed` sites calls a store method.
- Pros: explicit, no central hook.
- Cons: edits `checkin/commands.py`, `checkin/tick.py` and `pact/commands.py`, the files `wp5-rescue-api` also changes; a forgotten site silently drops a fact; the replay needs the mapper anyway.
- Rejected because: one hook and one mapper keep the collision surface to `events.py`, and replay equals live by construction.

### Alternative C: facts only, fold everything at read

- Summary: store `game_facts`, compute XP, level, badges, streak and reliability per request.
- Pros: the smallest schema; trivially replayable.
- Cons: the task asks for projection tables; the badge and XP folds rerun per read; "drop every projection table" (AC-6.6) has less to drop.
- Rejected because: `xp_entries` and `badge_awards` are cheap to keep and are what a later recap or leaderboard queries; the choice is reversible (the folds are pure).

### Alternative D: a `pact_stats` table with count columns

- Summary: one row per pact with `streak`, `xp`, `level`.
- Rejected because: AC-6.6 forbids mutable counter columns for those values, and `streak_state` and reliability depend on `now`.

## Open Decisions for the User

1. Settle in scope? - AC-6.4 says only the creditor can settle, which needs a settle command and a `forfeit_settled` event. The task names the ledger but not settle. Recommendation: include it (a mark on a text forfeit, no money, amount columns unread, so no AC-X12 stop); if David wants none, drop the `POST` route, `settled_*` columns and the creditor test, and the ledger stays columns only.
2. Who runs replay? - Options: the table owner or admin login (recommended: no standing app role reads the event payloads), or a new `SELECT` grant on `domain_events` for `ct_jobs`. Recommendation: owner or admin, as a library function and a documented command, not a fifth image entrypoint.
3. User-owned badges across pacts - `first_verified_session` and `verifications_given_50` belong to a user, so a rebuild folds the facts where the user is owner or verifier, not only the pact's. Recommendation: do this (the alternative awards `first_verified_session` once per pact). Costs one extra indexed query per rebuild.
4. `streak_state` inputs - `owed_deadlines` needs a rule before rescue exists. Proposal: for the pact's current locked week (the latest locked week whose local end is not past), each session of a current member in `planned`, `due`, `live` or `disputed` owes until the week's local end; `verified_since_close` is any verified fact after the last closed week's `closed_at`; `rescue_used_this_week` is false until the rescue slice. Confirm or give the rule.
5. `pact_completed` - the mapper handles it, but nothing calls `complete_due` in the tick, so no completed-pact XP or badge arises today. Recommendation: leave the tick alone (W4 decision 9) and say so; wiring it needs `ct_jobs` UPDATE on `pacts` and is its own slice.
6. Recap contents - proposal: per member `target`, `verified`, `missed`, `reliability` at the week's end; the week's `status`, `closed_at`, `streak_after`; XP earned in the week from `xp_entries` whose subject session falls in the week; the week's forfeit entries. No snap field, `best_snap` absent until the camera loop (AC-6.5). Confirm.

## Potential Next Research

- Rescue wiring into the mapper (`is_rescue`, `rescue_count`) - Reason: `wp5-rescue-api` adds the columns; this slice leaves `is_rescue=False`, `rescue_count=0` behind two named lines in the mapper. Reference: `game_facts.py:44-70`, `tick.py:34-35`.
- Enriching event payloads with the fact instants so replay needs no join - Reason: AC-6.6 read strictly. Reference: `app/checkin/commands.py:96-109`.
- Amount and currency semantics and settlement flows - Reason: WP11, after counsel (SPEC A1). Reference: `SPEC.md:376`.
- Wiring `complete_due` and `expire_pauses` into the tick - Reason: pact completion XP and badge. Reference: `app/pact/commands.py:464`.
- Hosted tick login (`ct_jobs`) so the hook runs hosted - Reason: W7 decision 14.

## Risks and coordination with `wp5-rescue-api` (for the planner)

- **Revision id.** Both slices add the next revision after `0006`; `down_revision` and every head pin collide. Take `0007` here; the second slice to land renumbers (`0008`, head pins and `test_migration_admin.py` again). Put this slice's pins in as few lines as possible.
- **`tests/test_settings.py` count** and `tests/db/test_migration_admin.py` lists are the usual conflict lines; keep this slice's edits to single appended lines.
- **`docs/DECISIONS.md` and `AGENTS.md`** each gain a section; append at the end of the W7 block, never reflow.
- **Mapper lines for rescue** (`is_rescue`, `rescue_count`, and whether a rescued `missed` session still counts missed per W3 decision 5) are marked with one comment each so the rescue slice edits two lines.
- **Hook failure blocks commands.** A bug in `rebuild_pact` rolls back every check-in; the fake and database tests must exercise all four mapped events through the real commands, not only the mapper.
- **Test doubles of `UnitOfWork`** (`tests/app/test_events.py`, `tests/db/test_uow.py`) that do not implement `stats` break under the hook; the plan lists them and either adds the attribute or lets `run_command` tolerate a unit without one (prefer adding it to `FakeUnitOfWork` only).
- **Negative controls to script** (restore with `git checkout --`): drop one event from the replay input, and the replay-equals-live test fails; let `require_member` pass a non-member on `/stats`, and the non-member test fails. Add one more: skip `pg_advisory_xact_lock`, and a concurrent-rebuild test duplicates entries or fails the primary key.
- **Verification** is `node scripts/check.mjs --full` (database tests need compose Postgres with `COTRAINING_REQUIRE_DB=1`; install with `uv sync --project services/api` and `npm ci` first, per `CLAUDE.md:33-37`). `check.mjs` also regenerates and compares the contract.
