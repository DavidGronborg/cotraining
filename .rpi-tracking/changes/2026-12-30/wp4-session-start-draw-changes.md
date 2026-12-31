<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: implement:wp4-session-start-draw -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: implement:wp4-session-start-draw -->
# Changes: wp4-session-start-draw (pure moment draw at Start, stored server-side)

**Related plan:** `.rpi-tracking/plans/2026-12-30/wp4-session-start-draw-plan.md`
**Implementation date:** 2026-12-30
**Cadence:** run-to-handoff (unattended; STAGE-INPUT autonomy `pause` is the workflow's gate setting, no per-phase pause was asked of this stage)

Repository: external `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp4-session-start-draw`, branch `run/wp4-session-start-draw`, base `ea24027`. Rules and commands from the worktree's `CLAUDE.md`, `AGENTS.md` and `services/api/AGENTS.md`. Nothing committed; the slice's source files are staged (`git add -A -- services packages docs`) for the secret scan of the staged diff, as the task's verification asks.

## Summary

`POST /v1/sessions/{session_id}/start` now takes an optional `{"planned_minutes": n}`. With it, `CheckInService.start` checks the length against the settings' session bounds, draws the session's 2-3 snap moments with the landed pure `draw_moments` over the injected `RandomSource` (production: the new `SystemRandom` over `secrets`), inserts them through a new write-only `SnapMomentStore` port into a new `snap_moments` table (revision 0015, `down_revision` 0010), stores `planned_minutes` on the session and marks it `camera`, all inside the Start's one transaction and before its unchanged `session_started` event. `ct_api` holds only INSERT on `snap_moments`, so the API cannot read a moment back; `ct_jobs` reads it (the moment job, later) and `ct_readonly` reads every column but `fire_at`. The response, the event and the logs carry no instant and no count. A body-less Start, and every re-proof, is the manual Start of cotraining-D8 with no change. Nothing schedules, pushes, captures or opens a channel (D6). The slice adds its W12a DECISIONS section and one AGENTS.md sentence; `node scripts/check.mjs` exits 0 with the slice staged.

## Changes

### Added

- `services/api/alembic/versions/0015_snap_moments.py` — revision 0015 on 0010: `planned_sessions.planned_minutes` (+ CHECK > 0), `ck_planned_sessions_mode` widened to `('manual','camera')`, `snap_moments` with the SPEC's columns and CHECKs and `UNIQUE (planned_session_id, seq)`, literal grants (ct_api INSERT only; ct_jobs SELECT; ct_readonly every column but `fire_at`; planned_minutes UPDATE for ct_api/ct_jobs, SELECT for ct_readonly), the guarded schema-create grant on its own `op.execute` line, and a downgrade with its written recovery path (camera sessions relabelled manual, moments lost; synthetic before the gate).
- `services/api/cotraining/adapters/system_random.py` — `SystemRandom`, the production CSPRNG `RandomSource` over `secrets.randbelow`.
- `services/api/cotraining/adapters/db/snap_moments.py` — `SqlSnapMomentStore.insert_moments`: a plain INSERT (no RETURNING, no ON CONFLICT) per moment, `fire_at` revealed only at the bind site.
- `services/api/tests/test_system_random.py` — range, refusal of a non-positive bound, `RandomSource` fit, and the built graph wires `SystemRandom` (never seeded).
- `services/api/tests/app/test_snap_moment_draw.py` — draw at Start on the fakes: count, seq, margins, gap, UTC; same instants as `draw_moments` on the same seed; body-less Start characterised; out-of-range (both edges, 0, -5, 10**12) and `session_too_short` refusals write nothing; re-proof draws nothing; one event without instant or count; a second Start draws nothing; a failure after the insert rolls the moments back; manual end-to-end; a drawn session ends and keeps `planned_minutes`.
- `services/api/tests/http/test_start_draw_routes.py` — drawn Start answers the manual response's keys and no instant text; body-less Start stays manual; every response schema enumerated (through `$ref`) for `fire_at`/`moments`/`snap_moments`/`moment_count`/`moments_left`; the request body is optional and names `planned_minutes`; no route path contains `moment`; DEBUG `caplog` over a drawn Start holds no instant; unknown field 422; out-of-range 409; non-integer 422.
- `services/api/tests/db/test_snap_moments_migration.py` — owner and head via `HEAD_REVISION`; constraints; ct_api INSERT but no SELECT/UPDATE/DELETE (42501); ct_readonly no `fire_at`, the other columns readable; ct_jobs reads `fire_at`; ct_erasure nothing; downgrade to 0010 relabels camera, restores 0006's CHECK, drops table and column; re-upgrade.
- `services/api/tests/db/test_snap_moments_store.py` — the SQL store inserts as ct_api and cannot read back; empty draw inserts nothing; a drawn Start through `CheckInService` on compose Postgres writes the seeded draw's rows (read as ct_jobs), `planned_minutes` and one event, and the tick's auto-end as ct_jobs round-trips `planned_minutes`; a refused and a manual Start write no moment.

### Modified

- `services/api/cotraining/app/ports.py` — `PlannedSessionRecord.planned_minutes`; `NewSnapMoment` (fire_at as `SecretInstant`); write-only `SnapMomentStore`; `UnitOfWork.snap_moments`.
- `services/api/cotraining/app/events.py` — `_HandlerView.snap_moments` forwards the port (see Additional or Deviating Changes).
- `services/api/cotraining/adapters/db/uow.py` — `snap_moments` property; docstring.
- `services/api/cotraining/adapters/db/planning.py` — `planned_minutes` in the session select lists, the row mapper, `_UPDATE_SESSION_PROGRESS` and its params; docstring.
- `services/api/cotraining/adapters/db/grants.py` — `planned_minutes` in `_CHECKIN_UPDATE` and the `planned_sessions` readonly list; `snap_moments` entry; docstring sentence naming `fire_at` as the column no API or readonly grant reaches.
- `services/api/cotraining/app/erasure/model.py` — `PERSONAL_DATA_MAP["snap_moments"]` (`delivery`, `status`, `missed_reason` as not personal).
- `services/api/cotraining/app/checkin/commands.py` — `CheckInService(random=)`; `_draw` (range check, `draw_moments`, `SessionTooShort` → `session_too_short`); `start(..., planned_minutes=None)` with the drawn branch; module and method docstrings.
- `services/api/cotraining/app/planning/model.py` — `PlanningCode.PLANNED_MINUTES_OUT_OF_RANGE`, `SESSION_TOO_SHORT`.
- `services/api/cotraining/domain/checkin.py` — `CheckInMode.CAMERA`.
- `services/api/cotraining/http/checkin.py` — optional `StartBody` (`extra="forbid"`, `planned_minutes: int`) on `/start`; docstrings.
- `services/api/cotraining/composition.py` — `random=SystemRandom()` into `CheckInService`, with the T7 comment.
- `services/api/tests/fakes.py` — `InMemorySnapMomentStore` (unique key, seq ≥ 1, id; shallow snapshot because `SecretInstant` refuses deepcopy; test-only `of`/`drawn`); `FakeUnitOfWork(snap_moments=)` with snapshot/rollback; the in-memory `update_session_progress` copies `planned_minutes`.
- `services/api/tests/app/checkin_support.py` — `CheckInWorld.snap_store`, `random = SeededRandom(DRAW_SEED)`, `uow()` passing the shared moment store; `random=` wiring.
- `services/api/tests/http/conftest.py` — `random=SeededRandom(DRAW_SEED)` in `_checkin`.
- `services/api/tests/db/test_checkin_events.py` — `random=SeededRandom(DRAW_SEED)` in `CheckInRig`; `DRAW_SEED` constant; import order (ruff).
- `services/api/tests/db/test_checkin_migration.py` — the mode-CHECK refusal probes `'video'` instead of `'camera'` (see Additional or Deviating Changes).
- `services/api/tests/db/support.py` — `HEAD_REVISION = "0015"`.
- `services/api/tests/db/test_migration_admin.py` — `0015-without-schema-create` in `STRIPPED`; docstring names 0015.
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated with `npm run generate -w @cotraining/contracts`: `StartBody` and the optional request body of `startSession` (plus its description).
- `docs/DECISIONS.md` — `## W12a decisions (slice wp4-session-start-draw, 2026-12-30)`, items 1-11, before `## David's decisions`.
- `services/api/AGENTS.md` — one overview sentence on the draw at Start and `snap_moments`.

### Removed

- None.

## Validation

### Phase 1: Schema (revision 0015) and grants mirror

- `uv run --frozen pytest tests/test_alembic_revisions.py tests/db/test_migration.py tests/db/test_grants.py tests/db/test_erasure_coverage.py tests/db/test_checkin_events.py tests/db/test_planning_store.py` — pass (compose Postgres on 4711, not skipped)
- `uv run --frozen pytest tests/db/test_migration_admin.py` — pass (13, including `0015-without-schema-create`)

### Phase 2: Ports, random source and stores

- `uv run --frozen mypy` — pass (258 files)
- `uv run --frozen python -m tools.scan` — pass ("scan: clean")
- `uv run --frozen pytest -q --ignore=tests/db` (characterisation before the new tests: existing app, http and unit suites with only the constructor wiring changed) — pass

### Phase 3: The draw at Start

- `uv run --frozen pytest tests/app/test_snap_moment_draw.py` — pass (15) after two fixes to the new test's own assumptions (the event payload's pre-slice keys include `pact_id`/`user_id`; the stored status of a due session is `planned`) and one fake fix (`update_session_progress` did not copy `planned_minutes`).

### Phase 4: HTTP and contract

- `uv run --frozen pytest tests/http/test_start_draw_routes.py tests/test_system_random.py` — pass (19)
- Step 4.2: no HTTP sanity bound was needed — `planned_minutes=10**12` answers 409 `planned_minutes_out_of_range` (the domain range check runs before `timedelta`); `cotraining/http/fields.py` untouched.
- `npm ci` (install per CLAUDE.md; no lockfile change), `npm run generate -w @cotraining/contracts` — wrote both files; `contracts` step of the check — pass.

### Phase 5: Tests

- `uv run --frozen pytest tests/db/test_snap_moments_migration.py tests/db/test_checkin_migration.py` — pass (13)
- `uv run --frozen pytest tests/db/test_snap_moments_store.py` — pass (4)
- Negative controls, each run once and restored (restore checked by grep of the restored line):
  - `fire_at: datetime | None = None` added to `SessionResponse` → `test_no_response_schema_carries_a_moment_field` FAILED; restored with `git checkout -- cotraining/http/planning.py`.
  - composition wired `random.Random(1)` instead of `SystemRandom()` → `test_the_graph_wires_the_csprng_into_the_check_in` FAILED; restored from a scratch copy (`random=SystemRandom()` back).
  - `GRANT SELECT (fire_at) ON snap_moments TO ct_api` added to 0015 → `test_grants.py::test_grant_matrix_matches_database` and `test_snap_moments_migration.py::test_ct_api_inserts_moments_but_never_reads_them` FAILED; restored from a scratch copy (0 occurrences after).

### Phase 6: Docs

- Manual: W12a section present with items 1-11; AGENTS.md sentence present.

### Phase 7: Project-wide validation

- `uv run --frozen ruff format` / `ruff check` — pass after formatting four new test files and fixing one import order and one S608 in a new test.
- `node scripts/check.mjs` (slice staged), run 1 — exit 1: every step ok except `mobile test` (`components/PactBand.test.tsx` StreakChip case: jest 5000 ms timeout). `apps/` is untouched by the slice; the suite alone passes (`npm test -w @cotraining/mobile -- components/PactBand.test.tsx`: 42 passed in 2.2 s). Read as a load timeout from parallel runs on the machine.
- `node scripts/check.mjs` (slice staged), run 2 — **exit 0**: all 18 steps ok (`--fast`); pytest 2182 passed, none skipped (DB tests ran against compose Postgres); mobile 1433 passed; web ok.
- No SQLSTATE XX000 or lock error from concurrent DB runs was seen.
- Bounds: `git status --short -- apps scripts/spikes infra package-lock.json` prints nothing.

### Manual verification (pending human)

- D8 reading: a body-less Start as the manual path (no moments) and `camera` as the drawn mode match cotraining-D8 and the W13 plan — How to verify: David reads `docs/DECISIONS.md` W12a items 2-3 (and 6, re-proof) against cotraining-D8 — Status: **pending human verification**
- The DECISIONS section is complete and names every follow-up — How to verify: read `docs/DECISIONS.md` W12a item 11 — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `alembic/versions/0015_snap_moments.py` |
| Step 1.2 | `[x]` | `tests/db/support.py` HEAD_REVISION 0015 |
| Step 1.3 | `[x]` | `tests/db/test_migration_admin.py` STRIPPED + docstring |
| Step 1.4 | `[x]` | `adapters/db/grants.py` |
| Step 1.5 | `[x]` | `app/erasure/model.py`; no `NOT_A_USER_ID` entry needed (coverage passed) |
| Step 2.1 | `[x]` | `app/ports.py` |
| Step 2.2 | `[x]` | `adapters/system_random.py` |
| Step 2.3 | `[x]` | `adapters/db/snap_moments.py`, `adapters/db/uow.py` (executemany, see deviations) |
| Step 2.4 | `[x]` | `adapters/db/planning.py` |
| Step 2.5 | `[x]` | `tests/fakes.py` |
| Step 3.1 | `[x]` | `domain/checkin.py`, `app/planning/model.py` |
| Step 3.2 | `[x]` | `app/checkin/commands.py` |
| Step 3.3 | `[x]` | four `CheckInService(` sites, each with `random=` |
| Step 4.1 | `[x]` | `http/checkin.py` |
| Step 4.2 | `[x]` | not needed; `fields.py` untouched (409 for 10**12) |
| Step 4.3 | `[x]` | contracts regenerated |
| Step 5.1 | `[x]` | `tests/test_system_random.py` |
| Step 5.2 | `[x]` | `tests/app/test_snap_moment_draw.py` |
| Step 5.3 | `[x]` | `tests/http/test_start_draw_routes.py` |
| Step 5.4 | `[x]` | `tests/db/test_snap_moments_migration.py`, `tests/db/test_snap_moments_store.py` |
| Step 6.1 | `[x]` | `docs/DECISIONS.md` W12a |
| Step 6.2 | `[x]` | `services/api/AGENTS.md` |
| Step 7.1 | `[x]` | `node scripts/check.mjs` exit 0 (run 2) |
| Step 7.2 | `[x]` | ruff format/check fixes in new tests; mypy ignores in two new tests |
| Step 7.3 | `[x]` | nothing beyond minor arose |
| Step 2.6 (added) | `[x]` | `app/events.py` `_HandlerView.snap_moments` |
| Step 5.5 (added) | `[x]` | `tests/db/test_checkin_migration.py` mode-CHECK probe value |

## Additional or Deviating Changes

- `services/api/cotraining/app/events.py`: `_HandlerView` gained a `snap_moments` property forwarding the unit's port.
  - Reason: a handler sees the unit of work through `_HandlerView`, which forwards each projection port by name; without it `uow.snap_moments` in the Start handler raises `AttributeError`. The plan's file list missed this file.
  - Trace: Step 2.1 / 3.2.
- `services/api/tests/db/test_checkin_migration.py`: `test_the_constraints_hold` probed `check_in_mode = 'camera'` as a refused value; it now probes `'video'`, with a comment.
  - Reason: revision 0015 accepts `camera` by design (Step 1.1); the assertion's intent (any value outside the CHECK's list is refused) is kept. The plan said existing check-in tests pass unchanged; this one is a schema test of the CHECK the plan widens, not of the manual path.
  - Trace: Step 1.1.
- `SqlSnapMomentStore.insert_moments` runs one INSERT statement with a list of parameter sets (SQLAlchemy executemany) rather than one multi-row `VALUES` statement.
  - Reason: same rows, same privileges (plain INSERT, no RETURNING), simpler typed binds; an empty draw executes nothing.
  - Trace: Step 2.3.
- `tests/fakes.py` `InMemoryPlanningStore.update_session_progress` copies `planned_minutes`.
  - Reason: the fake mirrors `_UPDATE_SESSION_PROGRESS`, which now writes the column; without it the drawn Start's `planned_minutes` was lost in the fake.
  - Trace: Step 2.4 / 2.5.
- `tests/app/checkin_support.py` overrides `CheckInWorld.uow()` to pass the shared `snap_store`.
  - Reason: `PlanningWorld.uow()` builds each `FakeUnitOfWork` with the world's shared stores; the moments need the same sharing to be visible across units. `StatsWorld` and `TrustWorld` keep their own `uow()` and get a fresh moment store per unit, which no existing test reads.
  - Trace: Step 2.5 / 3.3.
- The ct_readonly column list on `snap_moments` and the migration's CHECKs are named constraints (`ck_snap_moments_*`, `uq_snap_moments_session_seq`) rather than inline anonymous ones.
  - Reason: the constraint tests match on names, as 0006's tests do.
  - Trace: Step 1.1.

## Blockers

- None. Every plan step is done and `node scripts/check.mjs` exits 0 with the slice staged. Open for a human only: the two manual verifications under Validation (the D8 reading of a body-less Start as the manual path, and the W12a DECISIONS follow-up list).

## Release Summary

30 files staged (10 added, 20 modified; 1455 insertions, 30 deletions), no new dependency (`secrets` is the standard library; `npm ci` installed the existing lockfile). One migration, revision 0015 on 0010, expand only, reversible with a written recovery path (camera sessions relabelled manual, moments dropped; synthetic-only data before the WP4 gate); never auto-applied — locally it ran only against the compose Postgres on 127.0.0.1:4711 through the tests' throwaway `ct_test_<hex>` databases. At landing: re-point `down_revision` to whichever of 0011-0014 lands before it and keep `HEAD_REVISION` at the highest; if another slice also adds `planned_sessions.planned_minutes` or touches `ck_planned_sessions_mode`, the later slice drops the duplicate and restates the full mode list (DECISIONS W12a item 10). Contracts regenerate at landing if a sibling slice also changed the schema. No deploy, push, az, gh or eas call; `apps/`, `scripts/spikes/` and `infra/` untouched. The mobile client still calls Start with no body, so production behaviour for every existing client is the manual Start.
