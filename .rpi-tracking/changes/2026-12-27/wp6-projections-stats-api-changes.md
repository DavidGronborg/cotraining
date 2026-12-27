<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: implement:wp6-projections-stats-api -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: implement:wp6-projections-stats-api -->
# Changes: wp6-projections-stats-api (projection tables, replay, forfeit ledger, stats and recap reads)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp6-projections-stats-api-plan.md`
**Research:** `.rpi-tracking/research/2026-12-27/wp6-projections-stats-api-research.md`
**Implementation date:** 2026-12-27
**Cadence:** run-to-handoff (unattended, wf-wave; no pause requested)
**Worktree:** `C:/dev/af-wt/wp6-projections-stats-api` (repo cotraining, branch `run/wp6-projections-stats-api`, HEAD `58b2d7a`, unchanged: nothing committed). Rules read: `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`, `docs/DECISIONS.md`. Verification command from the repository's `CLAUDE.md` and the task: `node scripts/check.mjs --full`.

## Summary

Revision `0007` adds `game_facts`, `xp_entries`, `badge_awards` and four nullable ledger columns on `forfeit_entries` (`currency`, `amount_minor`, `settled_at`, `settled_by`), with their grants and the non-superuser admin pattern. `run_command` now calls one projection hook (`cotraining.app.stats.projector.project`) after it appends the command's event and before it commits. The hook maps `session_verified`, `session_missed`, `week_closed` and `pact_completed` through one mapper into the landed `domain.game_facts` types. It stores the fact, keyed by the event's `seq` so a repeat writes nothing (AC-X3), and rebuilds the pact's XP entries and pact badges, and each named user's user badges, with the landed pure folds under advisory transaction locks. `replay_projections` rebuilds the three tables from `domain_events`, running as the owner login, through the same mapper and rebuild. Tests show the replay gives identical rows on the fakes and on PostgreSQL. `StatsService` serves member-only reads computed when read (no counter columns, AC-6.6): `GET /v1/pacts/{pact_id}/stats` (XP, level, streak, `streak_state`, milestone, badges, reliability), `GET .../weeks/{week_start}/recap` (no snap field), `GET .../forfeits` (no amount or currency), and the creditor-only `POST .../forfeits/{entry_id}/settle` (one `forfeit_settled` event). The contract is regenerated, and `services/api/AGENTS.md` and a new DECISIONS section document the work. `node scripts/check.mjs --full` exits 0 with the slice staged, and the three negative controls failed as expected and were restored.

## Changes

### Added

- `services/api/alembic/versions/0007_game_projections.py`: revision 0007 (down 0006). Expand only: three tables owned by `ct_owner`, the ledger columns plus `ck_forfeit_entries_settled`, literal grants, the guarded `GRANT CREATE ON SCHEMA public TO ct_owner`, and a downgrade that revokes and drops.
- `services/api/cotraining/app/stats/__init__.py`: package docstring. It imports nothing, so `app.events` can import the hook without a cycle.
- `services/api/cotraining/app/stats/mapper.py`: `StoredEvent`, `MAPPED`, `map_event` (pure). Rescue lines are marked `# rescue: wp5-rescue-api`.
- `services/api/cotraining/app/stats/projector.py`: `project` (the hook), `apply_event`, `fact_for`, `rebuild_pact`, `rebuild_user`, `users_of`.
- `services/api/cotraining/app/stats/replay.py`: `replay_projections`, `ReplayCounts`.
- `services/api/cotraining/app/stats/model.py`: views (`PactStatsView`, `WeekRecapView`, `ForfeitView`, ...) and refusals (`StatsNotFound`, `StatsConflict`, `StatsCode`).
- `services/api/cotraining/app/stats/service.py`: `StatsService`: `pact_stats`, `week_recap`, `forfeits`, `settle`.
- `services/api/cotraining/adapters/db/stats.py`: `SqlStatsStore` (`text()` SQL, `pg_advisory_xact_lock(hashtext(...))`, `ON CONFLICT (seq) DO NOTHING RETURNING seq`, replace by DELETE plus multi-row INSERT, a race-safe settle) and `read_events_for_replay` (paged by `seq`, owner login).
- `services/api/cotraining/http/stats.py`: router with `getPactStats`, `getWeekRecap`, `listForfeits`, `settleForfeit`. Every route depends on `current_user` and `require_member`, and refusals map to 404 or 409.
- `services/api/tests/app/stats_support.py`: `StatsWorld` (shared stats store and event log), `mixed_week`, `perfect_weeks`, `lock_next`, `verify_week`, `close`.
- `services/api/tests/app/test_stats_mapper.py`: 7 mapper cases.
- `services/api/tests/app/test_stats_projection.py`: hook through the real commands and tick; idempotence; rollback; replay equals live (in any order); one test per `streak_state`, checked for both members and from a replay.
- `services/api/tests/app/test_stats_service.py`: stats values, recap, ledger without amount, creditor-only settle, not-found cases, non-member.
- `services/api/tests/http/test_stats_routes.py`: member 200, non-member 404, recap 404, settle 409/404.
- `services/api/tests/db/test_stats_migration.py`: 0007 up, down and up; a 0006 row reads null; no counter column; constraints; role checks (ct_api settles but never reads or writes the amount).
- `services/api/tests/db/test_stats_events.py`: one event and its fact per mapped command (as ct_api and ct_jobs); replay as the owner equals live; app roles cannot replay; settle as ct_api; two concurrent rebuilds serialise.

### Modified

- `services/api/cotraining/app/events.py`: one import and one call, `await project(uow, event, seq, occurred_at)`, between `append` and `commit`. `_HandlerView` gains a `stats` property (see Deviations). Docstring updated.
- `services/api/cotraining/app/ports.py`: `UnitOfWork.stats`, plus `ForfeitRecord` and `StatsStore` appended at the end of the file. Domain types are imported under `TYPE_CHECKING`.
- `services/api/cotraining/adapters/db/uow.py`: `SqlUnitOfWork(engine, settings=DEFAULTS)` and a `stats` property.
- `services/api/cotraining/adapters/db/grants.py`: `forfeit_entries` gains a `ct_api` entry and `ct_readonly` columns; new `game_facts`, `xp_entries` and `badge_awards` entries; docstring.
- `services/api/cotraining/composition.py`: `Container.stats`. Every `SqlUnitOfWork(engine)` becomes `SqlUnitOfWork(engine, settings)` (7 lines).
- `services/api/cotraining/http/__init__.py`: includes `stats.router`; docstring line.
- `services/api/tests/fakes.py`: adds `StatsTables`, `InMemoryStatsStore` and `InMemoryEventLog`. `FakeUnitOfWork` takes `stats` and `event_log`, snapshots and restores stats, draws `seq` from the event log, and records committed `StoredEvent`s.
- `services/api/tests/http/conftest.py`: `_stats(world)` and `Container(stats=...)`.
- `services/api/tests/http/test_pact_membership.py`: `MEMBER_ROUTES` gains the four routes in one appended block.
- `services/api/tests/test_composition.py`: asserts `container.stats` is a `StatsService`.
- `services/api/tests/db/test_migration.py`, `test_checkin_migration.py`, `test_identity_migration.py`, `test_outbox_migration.py`, `test_pact_migration.py`, `test_planning_migration.py`: head pin `"0006"` becomes `"0007"`, one line each (11 lines in all, with `test_migration_admin.py`).
- `services/api/tests/db/test_migration_admin.py`: head pins, `STATS_TABLES` added beside `CHECKIN_TABLES`, a `0007-without-schema-create` STRIPPED case, "0001 to 0007" in the docstring and comment.
- `services/api/AGENTS.md`: Overview names the routes; Boundaries names `stats`/`SqlStatsStore`; Migrations "0001 to 0007"; new Conventions bullet "Stats and projections".
- `docs/DECISIONS.md`: new section `## W7 decisions (slice wp6-projections-stats-api, 2026-12-27)` (12 decisions, rejected alternatives A to D) after the wp5-manual-checkin-api section, before `## David's decisions`.
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts`: regenerated (`npm run generate -w @cotraining/contracts`); they add the four operations.

### Removed

- None.

## Validation

### Characterisation (before Phase 2)

- `uv run --directory services/api pytest tests/app tests/http` on the base: pass.
- `pytest tests/db` on the base (private Postgres 16.16 container on 127.0.0.1:4796, `COTRAINING_TEST_DB_PORT=4796 COTRAINING_REQUIRE_DB=1`): pass. A private container kept the shared compose project `cotraining` free for the sibling slice; it was removed afterwards.

### Phase 1: Schema and grants

- `pytest tests/test_alembic_revisions.py tests/db -k "migration or grants"`: pass (96).
- `pytest tests/db/test_stats_migration.py tests/db/test_grants.py`: pass.
- `ruff check` / `ruff format --check`: pass after wrapping one long SQL line.

### Phase 2: Ports, mapper, projector, fake

- `uv run mypy`: pass (190 source files).
- `pytest tests/app tests/http` with the hook wired: pass, the existing command tests unchanged (preserved-behaviour net).
- `pytest tests/db`, all, with the hook running as ct_api and ct_jobs: pass.

### Phase 3: SQL store, unit of work, service, routes

- `pytest tests/app tests/http tests/test_composition.py tests/test_openapi.py tests/test_openapi_auth.py`: pass.
- `uv run python -m tools.scan`: clean.

### Phase 4: Fake-backed tests

- `pytest tests/app/test_stats_mapper.py tests/app/test_stats_projection.py tests/app/test_stats_service.py tests/http`: pass.

### Phase 5: Database twins

- `COTRAINING_REQUIRE_DB=1 pytest tests/db/test_stats_events.py`: pass (5).

### Phase 6: Docs and contract

- `grep -n "wp6-projections-stats-api" docs/DECISIONS.md`: one section heading at line 501.
- `npm run generate -w @cotraining/contracts && npm run check -w @cotraining/contracts`: pass ("committed client is current and type-checks"); `getPactStats`, `getWeekRecap`, `listForfeits` and `settleForfeit` are in `openapi.json`.

### Phase 7: Project-wide validation

- `uv sync --project services/api`: pass. `npm ci`: pass.
- Full `pytest` against Postgres (`COTRAINING_REQUIRE_DB=1`): 1758 passed.
- `node scripts/check.mjs --full` with the slice staged (`git add -A services packages docs`; staging only, no commit): **exit 0**, "all 20 steps ok (--full)". The steps were postgres up, secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (1758 passed), scan, contracts, mobile lint, typecheck and test (715 passed), web lint, typecheck, test and build, and the compose smoke (`/health` 200, then `down -v`).
- Negative controls, each restored with `git checkout -- <file>` from the index (the new files were staged first so that `git checkout --` restores them), with `git diff --stat` empty after each:
  - (a) Replay drops one event. `test_stats_projection.py`'s two `journal = list(world.event_log.rows)` became `...[:-1]`: `FAILED test_replay_equals_live_for_a_mixed_week` and `FAILED test_replay_equals_live_over_two_pacts_and_three_weeks` (2 failed). On the database, `replay_projections(uow, events[:-1])` in `test_stats_events.py`: `FAILED test_replay_as_the_owner_equals_live` (`assert 5 == 6`, facts). Note: the plan's literal `events[1:]` drops `user_signed_up`, which no fold reads, so the tests stayed green (2 passed). The control has to drop a mapped event, and `[:-1]` drops `week_closed` or `pact_completed`.
  - (b) Non-member reads the stats. Removing `dependencies=[Depends(require_member)]` from `getPactStats`: `FAILED test_route_answers_404_to_a_non_member[GET /v1/pacts/{pact_id}/stats]` and `FAILED test_enumeration_flags_a_route_without_the_member_check`. Removing the service's re-check as well: `test_stats_routes.py::test_a_non_member_gets_404_on_the_stats` and `test_stats_service.py::test_a_non_member_reads_nothing` fail too (4 failed). With only the route dependency gone, the behavioural 404 still holds because the service re-checks membership: defence in depth. The structural test is the one that catches it.
  - (c) Removing `await stats.lock_pact(fact.pact_id)` from `apply_event`: `FAILED test_two_rebuilds_of_one_pact_serialise` with `UniqueViolationError: duplicate key value violates unique constraint "pk_xp_entries"`.

### Migration: reversal and reconciliation (fabrik-data)

- Reversal: `downgrade 0006` revokes the three new grants, drops `badge_awards`, `xp_entries` and `game_facts`, and drops `ck_forfeit_entries_settled` and the four columns. `test_stats_migration.py::test_downgrade_to_0006_drops_them_and_keeps_the_rows` proves the forfeit row survives and that the upgrade runs again. The full-path `downgrade base` passes as a non-superuser (`test_migration_admin.py`).
- Data: expand only. There is no backfill. The projection tables start empty and the replay fills them from `domain_events`. Reconciliation is the replay-equals-live comparison of all three tables, row by row (`test_stats_events.py`).
- Run only against localhost: the private container on 127.0.0.1:4796 and the compose Postgres on 127.0.0.1:4711. No hosted database was touched, and no migration window is needed (nothing hosted applies it here).

### Manual verification (pending human)

- The three negative controls failed as described and were restored. How to verify: read the outputs above; `git -C C:/dev/af-wt/wp6-projections-stats-api diff` (unstaged) is empty. Status: **pending human verification**.
- No edit under `apps/` or `infra/`, no remote, no push. How to verify: `git -C C:/dev/af-wt/wp6-projections-stats-api diff --cached --stat` lists only `services/api/`, `packages/contracts/` and `docs/DECISIONS.md`. Status: **pending human verification**.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `alembic/versions/0007_game_projections.py`; `xp_entries` keyed by `(pact_id, kind, subject_id)`, not bigserial (see Deviations) |
| Step 1.2 | `[x]` | `adapters/db/grants.py` |
| Step 1.3 | `[x]` | 11 head pins; `test_migration_admin.py` table list, STRIPPED case, docstrings; `services/api/AGENTS.md` "0001 to 0007" |
| Step 1.4 | `[x]` | `tests/db/test_stats_migration.py` |
| Step 2.1 | `[x]` | `app/ports.py` (`StatsStore` with `settings`, `lock_user`, `clear`; see Deviations) |
| Step 2.2 | `[x]` | `app/stats/mapper.py` |
| Step 2.3 | `[x]` | `app/stats/projector.py`; hook in `app/events.py`; settings carried by `uow.stats` |
| Step 2.4 | `[x]` | `app/stats/replay.py`; reader in `adapters/db/stats.py` |
| Step 2.5 | `[x]` | `tests/fakes.py` (`InMemoryStatsStore`, `InMemoryEventLog`, `FakeUnitOfWork.stats`) |
| Step 3.1 | `[x]` | `adapters/db/stats.py` |
| Step 3.2 | `[x]` | `adapters/db/uow.py`; `tests/db/test_uow.py` has no own unit double, so it is unchanged |
| Step 3.3 | `[x]` | `app/stats/service.py`, `app/stats/model.py` |
| Step 3.4 | `[x]` | `composition.py`, `tests/test_composition.py` |
| Step 3.5 | `[x]` | `http/stats.py`, `http/__init__.py` |
| Step 4.1 | `[x]` | `tests/app/stats_support.py`, `tests/app/test_stats_mapper.py` |
| Step 4.2 | `[x]` | `tests/app/test_stats_projection.py` |
| Step 4.3 | `[x]` | `tests/app/test_stats_service.py`, `tests/http/test_stats_routes.py`, `test_pact_membership.py` |
| Step 5.1 | `[x]` | `tests/db/test_stats_events.py` |
| Step 5.2 | `[x]` | `tests/db/test_stats_events.py` (replay as owner; concurrency) |
| Step 6.1 | `[x]` | `services/api/AGENTS.md` |
| Step 6.2 | `[x]` | `docs/DECISIONS.md` |
| Step 6.3 | `[x]` | `packages/contracts/openapi.json`, `src/schema.d.ts` |
| Step 7.1 | `[x]` | `node scripts/check.mjs --full` exit 0, slice staged |
| Step 7.2 | `[x]` | three negative controls recorded above; (a) uses `[:-1]` (see Deviations) |
| Step 7.3 | `[x]` | ruff long lines, format, `noqa: S608` placement |
| Step 7.4 | `[x]` | nothing beyond minor; no blocker |

## Additional or Deviating Changes

- **`xp_entries` keyed by `(pact_id, kind, subject_id)` instead of a `bigserial` id with UNIQUE `(pact_id, kind, subject_id, earned_by)`.**
  - Reason: the fold's own key is `(pact, kind, subject)`. A UNIQUE that includes the nullable `earned_by` would not stop duplicate perfect-week or pact-completed rows, and so would hide the concurrency control. No sequence also means no sequence grant.
  - Trace: Step 1.1.
- **The xp entry's value column is named `xp`.** The plan's Step 1.4 counter list also named `xp`, which would have forbidden the plan's own Step 1.1 column. The counter test forbids `streak`, `streak_count`, `xp_total`, `total_xp`, `level`, `reliability`, `badges` and `*_total`.
  - Reason: internal contradiction in the plan; an entry's amount is not a counter.
  - Trace: Steps 1.1 and 1.4.
- **`game_facts.pact_id`, `xp_entries.pact_id` reference `pacts (id)`; `game_facts.seq` has no foreign key to `domain_events`.**
  - Reason: pacts are never deleted. A key into the append-only event table adds nothing, because the replay keeps them consistent.
  - Trace: Step 1.1.
- **`ct_api` gets column-level SELECT on `forfeit_entries` (everything but `currency` and `amount_minor`) rather than table-wide.**
  - Reason: AC-6.4 says "no code reads them", and the grant enforces it; the migration test proves the refusal.
  - Trace: Step 1.1.
- **`StatsStore` gains `settings`, `lock_user` and `clear`; `facts_for_users(user_ids)` became `facts_for_user(user_id)`.**
  - Reason: the plan's preferred option was "`uow.stats` carries `Settings`". User-owned badges span pacts, so a user rebuild needs its own lock; pact locks alone would not serialise two pacts rebuilding one user's badges. Locks are taken pact first, then users in id order, so they cannot deadlock. `clear` is the replay's first step.
  - Trace: Steps 2.1, 2.3.
- **The pact lock is taken in `apply_event` before `insert_fact`, not inside `rebuild_pact`.**
  - Reason: locking before the insert serialises the whole read, fold and replace. The negative control (c) removed that line instead.
  - Trace: Steps 2.3, 7.2.
- **`_HandlerView` forwards `stats`.**
  - Reason: the settle is a `run_command` handler that writes `settled_at` and `settled_by` through `uow.stats`. The plan said handlers never touch `stats`, but the settle (also in the plan) needs it. Facts are still written only by `run_command`'s hook. This is one property, with a comment.
  - Trace: Step 3.3.
- **`SqlUnitOfWork(engine, settings=DEFAULTS)`, and composition passes `settings` on 7 lines.**
  - Reason: the hook folds with the container's `Settings`. The default keeps the 45 test call sites unchanged. Expect a rebase touch on `composition.py` with `wp5-rescue-api`.
  - Trace: Step 3.2.
- **`FakeUnitOfWork` takes a shared `InMemoryEventLog` that issues `seq` across units and records committed events.**
  - Reason: the fake restarted `seq` at 1 per unit, which would have made every fact collide on the `game_facts` key. With no log given, each unit still starts at 1, so `test_events.py`'s `seq == 1` holds.
  - Trace: Step 2.5.
- **`read_events_for_replay` returns a list read in pages of 1000 by `seq`, not a server-side stream.**
  - Reason: the replay runs other statements on the same connection while it maps events. The page size is not a rule, and the scan stays clean.
  - Trace: Step 3.1.
- **Reliability per member is folded over the facts the member owns in any pact, not only this pact.**
  - Reason: AC-6.2 makes reliability a user's score, shown on profile and invites. DECISIONS item 3 records this.
  - Trace: Step 3.3.
- **The `forfeit_settled` payload carries `pact_id`, `user_id` (the actor, from `planning_event`), `entry_id` and `week_id`, not `by`.**
  - Reason: the repository's event helper names the actor `user_id`.
  - Trace: Step 3.3.
- **Negative control (a) drops the last event (`[:-1]`) instead of the first (`[1:]`).**
  - Reason: the first event is a sign-up, which maps to nothing, so dropping it proved nothing; this is recorded above.
  - Trace: Step 7.2.
- **`services/api/AGENTS.md` also changed "revisions 0001 to 0006" to "0001 to 0007" in the Migrations paragraph.**
  - Reason: docs ship with the code.
  - Trace: Step 1.3.
- **No `delivery/<slug>/STATUS.json` was written.**
  - Reason: the slice runs in the external repository, which has no `delivery/` directory, and the platform must not be edited. The `build` stage is reported through `fabrikken_emit_event` instead.
  - Trace: out-of-band.
- **Conformance rerun (round 1): no code change.**
  - Reason: the only rerun cause was `diff`: "wf-snapshot: since.head must be a full object id". The stage baseline (`since.head`, `since.ts`) came in empty, so no diff could be taken. That is the workflow's snapshot, not the slice. The worktree HEAD is the full id `58b2d7a0a2070f2e4c952cab7da8329986d75cc6` (base main 58b2d7a, nothing committed). The slice is staged and the unstaged diff is empty. All 26 plan steps are still `[x]`. Nothing was rerun or edited except this entry.
  - Trace: out-of-band (rerunCauses).

## Blockers

None.

## Release Summary

- Files: 17 added (1 revision, 7 package or module files, 9 test files) and 20 modified (code, tests, docs, contract). Nothing is committed; the slice is staged in the worktree.
- Deploy notes: revision 0007 is expand only. Run `alembic upgrade head` as the admin login. Then fill the projection tables once with `replay_projections`, run in one `SqlUnitOfWork` on an owner or admin engine (`read_events_for_replay(uow.connection)`, then `uow.commit()`). Until that replay, stats read only from events projected after the upgrade. There is no hosted run here (D6). A hosted replay, and the hosted `ct_jobs` login the hook needs in the tick, are ops decisions for later.
- Coordination: `wp5-rescue-api` also takes the revision after 0006. Whichever slice lands second renumbers its revision, the 11 head pins and `test_migration_admin.py`. Expect conflicts in `composition.py`, `ports.py` (`UnitOfWork`), `events.py`, `tests/fakes.py` and `docs/DECISIONS.md`. The rescue fields sit on lines marked `# rescue: wp5-rescue-api` in `app/stats/mapper.py` and `app/stats/service.py`.
- Decisions for David (DECISIONS items 4 and 9): the `streak_state` inputs rule before rescue, and the settle being in scope (a mark on a text forfeit that moves no money).
