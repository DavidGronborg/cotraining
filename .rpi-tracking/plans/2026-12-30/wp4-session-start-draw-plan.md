<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: plan:wp4-session-start-draw -->
# Implementation Plan: wp4-session-start-draw (pure moment draw at Start, stored server-side)

**Research:** `.rpi-tracking/research/2026-12-30/wp4-session-start-draw-research.md`
**Date:** 2026-12-30
**Task kind:** change - STAGE-INPUT `taskKind` is `change`; research Start Gates record the same
Recurrence verdict: DOWN - the class "a snap moment's time reaches the client or a reader before it triggers" goes down because the column privilege on `snap_moments.fire_at`, the write-only store port and the response and log enumeration test refuse it mechanically

Repository: external, `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp4-session-start-draw`, branch `run/wp4-session-start-draw`, base `ea24027`. Rules: the worktree's `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`. Verification: `node scripts/check.mjs` (from CLAUDE.md). All paths below are relative to the worktree. Start gates (research §Start Gates): already shipped NO, premise CONFIRMED; nothing blocks.

## Overview

At `POST /v1/sessions/{session_id}/start` with an optional `{ "planned_minutes": n }` body, the API stores `planned_minutes`, draws the session's 2-3 snap moments with the landed pure `draw_moments` over a CSPRNG, inserts them into a new `snap_moments` table (revision 0015) whose `fire_at` `ct_api` can insert but not read, and exposes nothing about them; a body-less Start stays the manual path, byte for byte.

## Objectives

### User Requirements

- "at session Start, the API draws the session's 2-3 snap moments with the landed pure dom-moment-draw function" — Source: task text; SPEC AC-4.6 (SPEC:160)
- "records them server-side (event and storage the user cannot read in advance, as the spec says) and exposes what the spec allows the client to know" — Source: task text; SPEC AC-4.6 "No route, field or log line exposes a moment's time"; PATTERNS:47; ARCHITECTURE:226, :281-284
- "Nothing captures, schedules a push or opens a channel" — Source: task text, cotraining-D6/D10
- "The manual check-in path must keep working unchanged (... mark VERIFY)" — Source: task text, cotraining-D8
- "Add the slice's own DECISIONS section" — Source: task text
- "if a migration is needed, it is revision 0015 with down_revision 0010 ... HEAD_REVISION becomes 0015 ... Head assertions in tests use HEAD_REVISION" — Source: task text
- "The plan must list every file it writes, tests and tests/db included. No new dependency" — Source: task text
- "Do not edit apps/, scripts/spikes/ or infra/"; synthetic only; no deploy/az/gh/eas/remote — Source: task text (D6)
- "node scripts/check.mjs exits 0 with the slice staged" — Source: task text

### Derived Objectives

- The Start request carries `planned_minutes` (AC-4.5), stored on `planned_sessions.planned_minutes` (SPEC:299) — Derived from: research §Selected Approach
- A production `RandomSource` over `secrets` (CSPRNG, TECH-SPEC:66); composition never wires `SeededRandom` (T7) — Derived from: research §Evidence (`tests/fakes.py:89-96`, `composition.py`)
- The draw happens inside the one Start transaction, before `update_session_progress`, so a refusal writes nothing — Derived from: research Open Decision 8
- Grants matrix, erasure map and generated contracts follow the schema change — Derived from: research §Conventions Observed, `tests/db/test_grants.py`, `tests/db/test_erasure_coverage.py`, `contracts` check step

## Root Cause and Fix

N/A - change: a new capability (the AC-4.6 draw at Start), not a defect fix.

## Context

### Files this plan touches

Add:

- `services/api/alembic/versions/0015_snap_moments.py` — add: revision 0015 (`down_revision = "0010"`)
- `services/api/cotraining/adapters/system_random.py` — add: `SystemRandom` (CSPRNG)
- `services/api/cotraining/adapters/db/snap_moments.py` — add: `SqlSnapMomentStore` (insert only)
- `services/api/tests/test_system_random.py` — add: unit test of `SystemRandom`
- `services/api/tests/app/test_snap_moment_draw.py` — add: command tests of the draw at Start (in-memory)
- `services/api/tests/http/test_start_draw_routes.py` — add: route, schema enumeration and log tests
- `services/api/tests/db/test_snap_moments_migration.py` — add: migration, constraints, grants per role
- `services/api/tests/db/test_snap_moments_store.py` — add: SQL store and Start-through-command against compose Postgres

Modify:

- `services/api/tests/db/support.py` — modify: `HEAD_REVISION = "0015"` (one line)
- `services/api/tests/db/test_migration_admin.py` — modify: `0015-without-schema-create` case in `STRIPPED`
- `services/api/tests/db/test_checkin_events.py` — modify: `CheckInService(..., random=...)` constructor
- `services/api/tests/app/checkin_support.py` — modify: `CheckInService(..., random=...)` constructor
- `services/api/tests/http/conftest.py` — modify: `CheckInService(..., random=...)` constructor
- `services/api/tests/fakes.py` — modify: `InMemorySnapMomentStore`, `FakeUnitOfWork.snap_moments`, snapshot/restore
- `services/api/cotraining/app/ports.py` — modify: `SnapMomentStore` protocol, `UnitOfWork.snap_moments`, `PlannedSessionRecord.planned_minutes`
- `services/api/cotraining/adapters/db/uow.py` — modify: `snap_moments` property
- `services/api/cotraining/adapters/db/planning.py` — modify: `planned_minutes` in the session select lists, row mapper, `_UPDATE_SESSION_PROGRESS` and its bind params
- `services/api/cotraining/adapters/db/grants.py` — modify: `snap_moments` in `GRANTS`; `planned_minutes` in `_CHECKIN_UPDATE` and the `planned_sessions` `ct_readonly` list; docstring
- `services/api/cotraining/app/erasure/model.py` — modify: `PERSONAL_DATA_MAP["snap_moments"]`
- `services/api/cotraining/app/checkin/commands.py` — modify: `CheckInService.__init__(random=)`, `start(..., planned_minutes=None)`, the draw and the insert
- `services/api/cotraining/app/planning/model.py` — modify: `PlanningCode.PLANNED_MINUTES_OUT_OF_RANGE`, `PlanningCode.SESSION_TOO_SHORT`
- `services/api/cotraining/domain/checkin.py` — modify: `CheckInMode.CAMERA = "camera"`
- `services/api/cotraining/http/checkin.py` — modify: optional `StartBody` on the start route; docstring
- `services/api/cotraining/http/fields.py` — modify only if the HTTP sanity bound needs a named field type there (see Step 4.2)
- `services/api/cotraining/composition.py` — modify: wire `SystemRandom()` into `CheckInService`
- `packages/contracts/openapi.json` — regenerated: `npm run generate -w @cotraining/contracts`
- `packages/contracts/src/schema.d.ts` — regenerated: same command
- `docs/DECISIONS.md` — modify: `## W12a decisions (slice wp4-session-start-draw, 2026-12-30)`
- `services/api/AGENTS.md` — modify: one overview sentence on `snap_moments` and the draw at Start

Read-only reference:

- `services/api/cotraining/domain/moment_draw.py` (`draw_moments`, `SessionTooShort`), `services/api/cotraining/domain/snap_moment.py` (`SecretInstant`), `services/api/alembic/versions/0006_checkin.py` and `0010_erasure_export_retention.py` (shape, guarded schema grant), `services/api/tests/db/test_checkin_migration.py`, `services/api/tests/db/test_grants.py`, `services/api/tests/db/test_erasure_coverage.py`, `services/api/tools/scan.py` (CR001/CR002 apply to the domain roots only), `services/api/cotraining/settings.py`, `services/api/cotraining/adapters/db/export.py`, `services/api/cotraining/http/planning.py` (`SessionResponse`), platform `delivery/cotraining/SPEC.md:159-160,299-300`, `design/ARCHITECTURE.md:226,281-284`, `design/PATTERNS.md:47`, decisions `2026-12-30-1.md`, `2026-12-17-2.md`.

Not touched: `apps/`, `scripts/spikes/`, `infra/`, `services/api/cotraining/jobs/moment.py`, `services/api/cotraining/adapters/db/export.py`.

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md` — whole slice: commands, layering (domain pure; adapters do I/O), docs ship with the code.
- Revisions are frozen history: literal role names and grants, no `cotraining` import (`tests/test_alembic_revisions.py`), guarded `GRANT CREATE ON SCHEMA public TO ct_owner` (0001-0010 pattern), expand only, a working downgrade.
- One command, one `run_command`, one event (AC-X2); the week lock first (`commands.py:315-352`).
- A range owned by `Settings` is a domain refusal (409 with a stable code), not an HTTP bound (DECISIONS:497 item 9).
- The literal scan (AC-X1, `tools/scan.py`): no settings default as a literal in code; use the `Settings` fields.
- Contracts are regenerated, never edited by hand.

### External dependencies

- Python standard library `secrets` (`secrets.randbelow`) — no new dependency (research §External).

## Adjacent Code

- `services/api/cotraining/app/checkin/commands.py:315-352` (`start`) — changes: the draw goes here, between the decision and `update_session_progress`.
- `services/api/cotraining/app/checkin/commands.py` `end`, approve, dispute and `tick.py` auto-miss/auto-approve — read and write the same session row through `update_session_progress`; they do not change, but they now round-trip `planned_minutes` through the record (`replace` keeps it), which the store tests prove.
- `services/api/cotraining/adapters/db/export.py:61,75` — reads `planned_sessions` with an explicit column list; does not change in this slice (`planned_minutes` in the export and moments in the export are the wp9 follow-up, research §Potential Next Research). `fire_at` is never exported.
- `services/api/cotraining/adapters/db/erasure.py:131-132` — clears session free text; `snap_moments` has no free text and no user key, so erasure SQL does not change; only the map entry is added.
- `services/api/cotraining/app/planning/commands.py:147` — maps `check_in_mode` into `SessionView`; unchanged (`camera` flows through as a string).
- `services/api/cotraining/jobs/moment.py` — the stub moment job; unchanged (named follow-up).
- `services/api/cotraining/http/planning.py:104-129` (`SessionResponse`) — unchanged: no moment field, no count, no `planned_minutes` added.

## Simplest Version Considered

The smallest change meeting AC-4.6 at Start: draw inside `CheckInService.start` and insert rows into a new table, with `planned_minutes` taken from an optional body. This plan adds to it only what the spec and the repository's own checks force: the column privilege on `fire_at` (ARCHITECTURE:226, PATTERNS:47), a production CSPRNG (no production `RandomSource` exists), the `planned_minutes` column (SPEC:299; the draw needs the end), the `camera` mode value so the event log can tell the loops apart (research Open Decision 1), and the grants-matrix, erasure-map and contract updates that `test_grants.py`, `test_erasure_coverage.py` and the `contracts` step fail without. It does not add the `Scheduler` port, queue messages, consent acknowledgement or the second-live-session refusal.

## Implementation Checklist

### [ ] Phase 1: Schema (revision 0015) and grants mirror

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `services/api/alembic/versions/0015_snap_moments.py`, `revision = "0015"`, `down_revision = "0010"`, modelled on `0006_checkin.py`/`0010_erasure_export_retention.py`. Upgrade, as `ct_owner` with the guarded `_SCHEMA_CREATE_GRANT` executed as its own `op.execute(_SCHEMA_CREATE_GRANT)` line (so `test_migration_admin.py`'s stripping works):
  - `ALTER TABLE planned_sessions ADD COLUMN planned_minutes integer NULL` with `CHECK (planned_minutes IS NULL OR planned_minutes > 0)`;
  - drop and recreate `ck_planned_sessions_mode` as `check_in_mode IS NULL OR check_in_mode IN ('manual','camera')`;
  - `CREATE TABLE snap_moments (id uuid PRIMARY KEY, planned_session_id uuid NOT NULL REFERENCES planned_sessions(id), seq smallint NOT NULL CHECK (seq >= 1), fire_at timestamptz NOT NULL, triggered_at timestamptz NULL, window_ends_at timestamptz NULL, delivery text NULL CHECK (delivery IN ('foreground_auto','prompt')), status text NOT NULL DEFAULT 'scheduled' CHECK (status IN ('scheduled','triggered','captured','missed')), missed_reason text NULL CHECK (missed_reason IN ('window_expired','not_reached','capture_failed')), created_at timestamptz NOT NULL, UNIQUE (planned_session_id, seq))`; no index on `(status, fire_at)` (the moment job's slice owns its access path);
  - grants as literals: `ct_api`: `INSERT` only (no SELECT of any column; a plain INSERT, the FK and the unique key need none); `ct_jobs`: `SELECT` on the table (fire_at included); `ct_readonly`: `SELECT` on every column except `fire_at`; `ct_erasure`: none.
  - Downgrade: revoke, drop `snap_moments`, restore `ck_planned_sessions_mode` to `('manual')` after `UPDATE planned_sessions SET check_in_mode = 'manual' WHERE check_in_mode = 'camera'` (recovery path written in the docstring: camera-started sessions become manual-labelled; their moments are lost, which is synthetic-only data before the gate), drop `planned_minutes`.
  - Why: research §Selected Approach, §Implementation impact; SPEC:299-300; ARCHITECTURE:226, :281-284; task migration rule.
  - Success: `alembic upgrade head` then `downgrade 0010` then `upgrade head` run clean on compose Postgres; the file imports nothing from `cotraining`.
  - Validation: `uv run --frozen pytest tests/test_alembic_revisions.py tests/db/test_migration.py` (in `services/api`)
- [ ] Step 1.2: Set `HEAD_REVISION = "0015"` in `services/api/tests/db/support.py:44`.
  - Why: task migration rule.
  - Success: no test asserts a literal head; `grep -rn '"0010"' services/api/tests` shows only revision-specific tests (e.g. downgrade targets).
  - Validation: `uv run --frozen pytest tests/db/test_migration.py`
- [ ] Step 1.3: Add the `pytest.param("0015_snap_moments.py", "    op.execute(_SCHEMA_CREATE_GRANT)\n", "permission denied for schema public", id="0015-without-schema-create")` entry to `STRIPPED` in `services/api/tests/db/test_migration_admin.py` (after the 0010 entry, :231-236) and update any head text in its docstring.
  - Why: research §Implementation impact (one case per revision with a guarded schema grant).
  - Success: the new case fails the stripped migration and passes otherwise.
  - Validation: `uv run --frozen pytest tests/db/test_migration_admin.py`
- [ ] Step 1.4: In `services/api/cotraining/adapters/db/grants.py`: add `"planned_minutes"` to `_CHECKIN_UPDATE` (:86-103; ct_api writes it at Start and ct_jobs round-trips it through `update_session_progress`), add `"planned_minutes"` to the `planned_sessions` `READONLY` list (:366-385), add a `"snap_moments"` entry matching Step 1.1 exactly (`API`: `RoleGrant(table_privileges=frozenset({"INSERT"}))`; `JOBS`: `table_privileges={"SELECT"}`; `READONLY`: `_readonly("id","planned_session_id","seq","triggered_at","window_ends_at","delivery","status","missed_reason","created_at")`), and one docstring sentence naming `fire_at` as the column no API or readonly grant reaches. Mirror the `_CHECKIN_UPDATE` change in the revision's literal grants (`GRANT UPDATE (planned_minutes) ON planned_sessions TO ct_api, ct_jobs`; `GRANT SELECT (planned_minutes) ON planned_sessions TO ct_readonly`).
  - Why: research §Evidence grants.py; `test_grants.py::test_grant_matrix_matches_database`.
  - Success: the matrix equals the catalogs.
  - Validation: `uv run --frozen pytest tests/db/test_grants.py`
- [ ] Step 1.5: In `services/api/cotraining/app/erasure/model.py` add `PERSONAL_DATA_MAP["snap_moments"]` with `delivery`, `status`, `missed_reason` as `_N` (no personal data; text columns must be named); `planned_session_id` is a foreign key to a session, not a user key, so no `NOT_A_USER_ID` entry unless `test_erasure_coverage.py` asks for one (follow its failure message).
  - Why: research §Evidence erasure model; `tests/db/test_erasure_coverage.py:1-14`.
  - Success: erasure coverage passes.
  - Validation: `uv run --frozen pytest tests/db/test_erasure_coverage.py`

### [ ] Phase 2: Ports, random source and stores

<!-- parallelizable: false -->

- [ ] Step 2.1: In `services/api/cotraining/app/ports.py`: add `planned_minutes: int | None = None` to `PlannedSessionRecord` (:553-584, last defaulted field); add `class SnapMomentStore(Protocol)` with one method `async def insert_moments(self, session_id: UUID, moments: Sequence[NewSnapMoment]) -> None` where `NewSnapMoment` is a frozen dataclass `(id: UUID, seq: int, fire_at: SecretInstant, created_at: datetime)`; the port has no read method (write-only, ARCHITECTURE:226); add `UnitOfWork.snap_moments` property.
  - Why: research §Implementation impact ports.py; `SecretInstant` convention (`domain/snap_moment.py:44-82`).
  - Success: `mypy` passes; no port method returns a `fire_at`.
  - Validation: `uv run --frozen mypy`
- [ ] Step 2.2: Add `services/api/cotraining/adapters/system_random.py`: `class SystemRandom` with `randbelow(self, n: int) -> int: return secrets.randbelow(n)`; module docstring: the production CSPRNG (TECH-SPEC:66), the only place composition gets randomness for the draw. It lives under `adapters/`, outside the scan's domain roots (CR001 bans `secrets` in the domain only).
  - Why: research Premise (4); T7.
  - Success: `python -m tools.scan` stays clean; it satisfies `RandomSource` (mypy).
  - Validation: `uv run --frozen python -m tools.scan`
- [ ] Step 2.3: Add `services/api/cotraining/adapters/db/snap_moments.py`: `SqlSnapMomentStore(conn)` with `insert_moments` executing one multi-row `INSERT INTO snap_moments (id, planned_session_id, seq, fire_at, status, created_at) VALUES ...` with typed `bindparam`s (as `planning.py:175-186`), `fire_at` from `moment.fire_at.reveal()` at the bind site only; no `RETURNING`, no SELECT. Add the `snap_moments` property to `services/api/cotraining/adapters/db/uow.py` (as `planning` at :77-78).
  - Why: research §Implementation impact adapters.
  - Success: Step 5.4's DB test inserts as `ct_api`.
  - Validation: `uv run --frozen pytest tests/db/test_snap_moments_store.py` (after Phase 5)
- [ ] Step 2.4: In `services/api/cotraining/adapters/db/planning.py`: add `planned_minutes` to the session select lists (:127, :196, :208), the row mapper (:309-310), `_UPDATE_SESSION_PROGRESS` (:175-186) with `bindparam("planned_minutes", type_=Integer())`, and the params dict of `update_session_progress` (:534-553).
  - Why: research §Implementation impact planning.py; SPEC:299.
  - Success: existing planning and check-in DB tests pass unchanged (null round-trips).
  - Validation: `uv run --frozen pytest tests/db/test_planning_store.py tests/db/test_checkin_events.py`
- [ ] Step 2.5: In `services/api/tests/fakes.py`: add `InMemorySnapMomentStore` (a list of rows; `insert_moments` refuses a duplicate `(session_id, seq)` like the unique key; test-only accessor `drawn(session_id)` returning the revealed instants for assertions; `snapshot`/`restore` like the other stores, :1104-1255), a `snap_moments` parameter and property on `FakeUnitOfWork`, included in its snapshot/rollback.
  - Why: research §Conventions Observed (in-memory stores back `FakeUnitOfWork`).
  - Success: a rolled-back unit leaves no moment rows (Step 5.2 test).
  - Validation: `uv run --frozen pytest tests/app`

### [ ] Phase 3: The draw at Start

<!-- parallelizable: false -->

- [ ] Step 3.1: In `services/api/cotraining/domain/checkin.py` add `CheckInMode.CAMERA = "camera"`; in `services/api/cotraining/app/planning/model.py` add `PlanningCode.PLANNED_MINUTES_OUT_OF_RANGE = "planned_minutes_out_of_range"` and `PlanningCode.SESSION_TOO_SHORT = "session_too_short"`.
  - Why: research Open Decisions 1 and 5.
  - Success: mypy passes.
  - Validation: `uv run --frozen mypy`
- [ ] Step 3.2: In `services/api/cotraining/app/checkin/commands.py`: `CheckInService.__init__` takes a required keyword `random: RandomSource`; `start(self, user_id, session_id, planned_minutes: int | None = None)`. Inside the handler, after `_refuse_if(decision)` and before `update_session_progress`:
  - `planned_minutes is None` or `reproof` is true → exactly today's code path: `check_in_mode=MANUAL`, `snap_count=0`, no draw, no insert (a re-proof with a body draws nothing and keeps the stored `planned_minutes`);
  - otherwise refuse with `PLANNED_MINUTES_OUT_OF_RANGE` unless `settings.session_min_minutes <= planned_minutes <= settings.session_max_hours * 60`; call `draw_moments(self._random, now, planned_minutes, self._settings)`; map `SessionTooShort` to `PlanningConflict(SESSION_TOO_SHORT)` without echoing its message; build `NewSnapMoment(id=self._ids.new(), seq=i+1, fire_at=SecretInstant(t), created_at=now)` per instant; `updated = replace(apply_state(session, decision.state, check_in_mode=CheckInMode.CAMERA.value), snap_count=0, planned_minutes=planned_minutes)`; `await uow.snap_moments.insert_moments(session.id, moments)`.
  - The `session_started` event is built exactly as today (payload `reproof`, `started_at`, and `mode` from `checkin_event`); no count, no instant, no new event type; no log call in the draw branch.
  - Update the method and module docstrings (manual vs drawn Start).
  - Why: research §Selected Approach; Open Decisions 1-5, 8; AC-4.5, AC-4.6; AC-X2.
  - Success: Step 5.2 tests pass; existing `tests/app/test_checkin_commands.py` passes unchanged except constructor wiring.
  - Validation: `uv run --frozen pytest tests/app/test_checkin_commands.py tests/app/test_snap_moment_draw.py`
- [ ] Step 3.3: Pass `random=` in every `CheckInService` constructor: `services/api/cotraining/composition.py:146-152` (`random=SystemRandom()`, comment: never a seeded source, T7), `services/api/tests/app/checkin_support.py:29-35`, `services/api/tests/http/conftest.py:52`, `services/api/tests/db/test_checkin_events.py:52` (each `SeededRandom(<fixed seed>)` from `tests/fakes.py`; `CheckInWorld` exposes it as `self.random`).
  - Why: research §Implementation impact (constructors).
  - Success: `grep -rn "CheckInService(" services/api` shows four sites, each with `random=`; `tests/test_composition.py` passes.
  - Validation: `uv run --frozen pytest tests/test_composition.py tests/app tests/http`

### [ ] Phase 4: HTTP and contract

<!-- parallelizable: false -->

- [ ] Step 4.1: In `services/api/cotraining/http/checkin.py` add `class StartBody(BaseModel)` with `model_config = ConfigDict(extra="forbid")` and `planned_minutes: int`; the route takes `body: StartBody | None = None` and calls `container.checkin.start(user_id, session_id, body.planned_minutes if body else None)`. Response model unchanged. Docstring: the body draws the moments; no body is the manual start.
  - Why: AC-4.5 (the request carries `planned_minutes`); research Alternative B rejected; D8 manual path unchanged.
  - Success: a body-less POST returns the same response as before (existing `tests/http/test_checkin_routes.py` passes untouched); an unknown field is 422.
  - Validation: `uv run --frozen pytest tests/http/test_checkin_routes.py tests/http/test_start_draw_routes.py`
- [ ] Step 4.2: Only if pydantic needs a sanity bound for the int (to keep a huge integer from reaching `timedelta`), add `Field(ge=1, le=<derived, not a literal>)` via an existing pattern in `services/api/cotraining/http/fields.py`; otherwise leave `fields.py` untouched. The real range stays the domain's (Step 3.2). Record which in the changes log.
  - Why: research §Implementation impact http (hard sanity bound only); literal scan AC-X1.
  - Success: `python -m tools.scan` clean; `planned_minutes=10**12` gets 409 or 422, never 500.
  - Validation: `uv run --frozen pytest tests/http/test_start_draw_routes.py`
- [ ] Step 4.3: Regenerate `packages/contracts/openapi.json` and `packages/contracts/src/schema.d.ts` with `npm run generate -w @cotraining/contracts` (repo root), never by hand.
  - Why: the `contracts` step of `scripts/check.mjs` (`check-stale.mjs`).
  - Success: the diff adds only `StartBody` and the optional request body on `startSession`; `node packages/contracts/scripts/check-stale.mjs` exits 0.
  - Validation: `node packages/contracts/scripts/check-stale.mjs`

### [ ] Phase 5: Tests

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `services/api/tests/test_system_random.py`: `SystemRandom().randbelow(n)` stays in `[0, n)` over many calls for several `n`; it is a `RandomSource` (structural check); `composition` wires `SystemRandom`, not `SeededRandom` (inspect the built container's `checkin._random` type).
  - Why: T7; Step 2.2, 3.3.
  - Success: passes; fails if composition wires `SeededRandom`.
  - Validation: `uv run --frozen pytest tests/test_system_random.py`
- [ ] Step 5.2: Add `services/api/tests/app/test_snap_moment_draw.py` (in-memory `CheckInWorld`, `SeededRandom`): (a) a Start with `planned_minutes` in range stores 2-3 moments, seq 1..n, each within the margins of `started_at`/`started_at + planned_minutes` and at least `snap_min_gap_minutes` apart, mode `camera`, `snap_count` 0, `planned_minutes` stored; (b) the same seed draws the same instants as `draw_moments` called directly (the service uses the injected source); (c) a body-less Start: mode `manual`, no moment rows, event equal to the pre-slice shape (characterisation: assert the payload keys and values the existing tests assert); (d) `planned_minutes` below `session_min_minutes` or above `session_max_hours*60` → `PlanningConflict("planned_minutes_out_of_range")`, session still `due`, no rows, no event; (e) a settings override where the minimum cannot fit (e.g. huge `snap_edge_margin_minutes` via `Settings` copy) → `session_too_short`, nothing written; (f) re-proof of a disputed drawn session with a body draws nothing and the first moments stay; (g) one event per Start and its payload holds no instant and no count; (h) a second Start is refused by the machine and draws nothing.
  - Why: AC-4.6, AC-X2; research Open Decisions 1-5, 8.
  - Success: all cases pass.
  - Validation: `uv run --frozen pytest tests/app/test_snap_moment_draw.py`
- [ ] Step 5.3: Add `services/api/tests/http/test_start_draw_routes.py`: (a) POST with `{"planned_minutes": n}` → 200, response keys exactly the pre-slice `SessionResponse` keys, no value equals any stored instant's ISO text; (b) enumeration: walk every response schema in `app.openapi()` (recursively through `$ref`) and assert no property name in `{"fire_at", "moments", "snap_moments", "moment_count", "moments_left"}`; (c) `caplog` at DEBUG over a drawn Start: no record's message or args contains any drawn instant's ISO text or `fire_at`; (d) extra field → 422; out-of-range → 409 `planned_minutes_out_of_range`; (e) no route path contains `moment` (no request can add, change or remove one, AC-4.6).
  - Why: AC-4.6 "test enumerates responses"; PATTERNS:47.
  - Success: passes; (b) fails if a schema gains `fire_at`.
  - Validation: `uv run --frozen pytest tests/http/test_start_draw_routes.py`
- [ ] Step 5.4: Add `services/api/tests/db/test_snap_moments_migration.py` (pattern `tests/db/test_checkin_migration.py`): upgrade/downgrade 0010/re-upgrade using `HEAD_REVISION`; constraints (`seq >= 1`, unique `(planned_session_id, seq)`, status/delivery/missed_reason CHECKs, FK, `ck_planned_sessions_mode` accepts `camera` and refuses other values, `planned_minutes > 0`); grants: `ct_api` can INSERT but `SELECT fire_at FROM snap_moments` is `42501`; `ct_readonly` `SELECT fire_at` is `42501` and other columns are readable; `ct_jobs` can `SELECT fire_at`; `ct_erasure` has nothing. Add `services/api/tests/db/test_snap_moments_store.py`: `SqlSnapMomentStore.insert_moments` as `ct_api` inside `SqlUnitOfWork`; a drawn Start through `CheckInService` against compose Postgres writes n rows (read back as `ct_jobs`) and `planned_minutes`; a refused Start writes none; a body-less Start writes none and mode stays `manual`. Synthetic UUIDs and names only.
  - Why: ARCHITECTURE:226, :281-284; task (tests/db included).
  - Success: passes against compose Postgres on 4711; skips without it unless `COTRAINING_REQUIRE_DB=1`.
  - Validation: `uv run --frozen pytest tests/db/test_snap_moments_migration.py tests/db/test_snap_moments_store.py`

### [ ] Phase 6: Docs

<!-- parallelizable: false -->

- [ ] Step 6.1: Add `## W12a decisions (slice wp4-session-start-draw, 2026-12-30)` to `docs/DECISIONS.md` before `## David's decisions` (:899), numbered items: (1) draw at Start in the Start transaction, driven by optional `planned_minutes`; (2) body-less Start = manual, unchanged (VERIFY against D8); (3) `camera` mode value (VERIFY against D8 and `wp5-verify-reproof`'s widening; the later revision restates the full list); (4) `snap_count` stays 0; (5) no draw event, `session_started` unchanged; (6) re-proof draws nothing; (7) range and too-short refusals as 409 codes; (8) `fire_at` grants (ct_api insert-only, ct_jobs select, ct_readonly not); (9) `SystemRandom` over `secrets`; (10) revision 0015 on 0010, landing re-points `down_revision`, duplicate `planned_minutes` dropped by whichever slice lands later; (11) named follow-ups behind the gate: Scheduler port and adapters, moment job, push, capture, realtime, consent acknowledgement, second-live refusal, export of moments.
  - Why: task "Add the slice's own DECISIONS section"; research Open Decisions.
  - Success: section present with each item.
  - Validation: `(manual verification)` — read the section
- [ ] Step 6.2: Add one sentence to the overview of `services/api/AGENTS.md`: `snap_moments` holds the moments drawn at Start; `fire_at` is readable by `ct_jobs` only; nothing in the API reads it.
  - Why: docs ship with the code (CLAUDE.md).
  - Success: sentence present.
  - Validation: `(manual verification)`

### [ ] Phase 7: Validation

<!-- parallelizable: false -->

- [ ] Step 7.1: Run project-wide validation with the slice staged (`git -C <worktree> add -A` of the slice files only is the main session's to commit; staging for the secret scan is allowed): with compose Postgres up on 4711, `node scripts/check.mjs`.
  - Commands: `node scripts/check.mjs` (repo root); DB tests individually `uv run --frozen pytest tests/db` in `services/api` to confirm they ran rather than skipped. A SQLSTATE `XX000` on `ct_owner` or a lock error is a concurrent run: wait a minute, rerun, note it in the changes log.
- [ ] Step 7.2: Fix minor issues inline (ruff format, lint, mypy, a stale contract).
- [ ] Step 7.3: For anything beyond minor (a grant the catalog refuses, the manual path's characterisation changing): stop, document, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole check is green with the slice staged — Command: `node scripts/check.mjs` — Traces to: task verification
- Migration round-trips and head is 0015 via `HEAD_REVISION` — Command: `uv run --frozen pytest tests/db/test_migration.py tests/db/test_migration_admin.py tests/db/test_snap_moments_migration.py` — Traces to: task migration rule
- `fire_at` unreadable by `ct_api` and `ct_readonly`, readable by `ct_jobs` — Command: `uv run --frozen pytest tests/db/test_snap_moments_migration.py tests/db/test_grants.py` — Traces to: ARCHITECTURE:226, :281-284
- Draw at Start: count, margins, gap, refusals, re-proof, atomicity — Command: `uv run --frozen pytest tests/app/test_snap_moment_draw.py tests/db/test_snap_moments_store.py` — Traces to: AC-4.6
- Manual path unchanged — Command: `uv run --frozen pytest tests/app/test_checkin_commands.py tests/http/test_checkin_routes.py tests/db/test_checkin_events.py` — Traces to: D8, task
- No response schema or log line carries a moment — Command: `uv run --frozen pytest tests/http/test_start_draw_routes.py` — Traces to: AC-4.6, PATTERNS:47
- Production random is a CSPRNG — Command: `uv run --frozen pytest tests/test_system_random.py` — Traces to: TECH-SPEC:66, T7
- Contracts current — Command: `node packages/contracts/scripts/check-stale.mjs` — Traces to: check.mjs contracts step
- Bounds held — Command: `git -C C:/dev/af-wt/wp4-session-start-draw status --short -- apps scripts/spikes infra` prints nothing — Traces to: task bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- D8 reading: a body-less Start as the manual path and `camera` as the drawn mode match D8 and the W13 plan — How to verify: David reads DECISIONS W12a items 2-3 against cotraining-D8 — Traces to: task "mark VERIFY"
- The DECISIONS section is complete and names every follow-up — How to verify: read `docs/DECISIONS.md` W12a — Traces to: task

## Testing

Characterisation first: before changing `commands.py`, run `tests/app/test_checkin_commands.py`, `tests/http/test_checkin_routes.py` and `tests/db/test_checkin_events.py` on the base and keep them passing with no assertion edits (only the constructor wiring in the support files); Step 5.2(c) pins the body-less Start's event payload and record fields. Then the new suites: unit (`test_system_random.py`), app (`test_snap_moment_draw.py`, in-memory, `SeededRandom`), HTTP (`test_start_draw_routes.py`, schema enumeration and `caplog`), DB (`test_snap_moments_migration.py`, `test_snap_moments_store.py` on compose Postgres), plus the existing `test_grants.py`, `test_erasure_coverage.py`, `test_migration_admin.py`, `test_alembic_revisions.py`. Negative controls (run once, recorded in the changes log, then reverted with `git checkout --`): grant `SELECT (fire_at)` to `ct_api` in a scratch copy of the revision and see the grants test fail; add `fire_at` to `SessionResponse` and see the enumeration test fail; wire `SeededRandom` in composition and see `test_system_random.py` fail.

Why it was not caught: N/A - change, not a defect

## Falsifiable Verification

- A drawn Start stores 2-3 moments inside the margins and gaps. Fails when: `test_snap_moment_draw.py` case (a) reports a count outside `[snaps_per_session_min, snaps_per_session_max]`, a moment closer than `snap_edge_margin_minutes` to an end, or two closer than `snap_min_gap_minutes`.
- A body-less Start behaves as before. Fails when: any existing check-in test needs an assertion edit, or case (c) finds a moment row or mode other than `manual`.
- `ct_api` cannot read `fire_at`. Fails when: `SELECT fire_at FROM snap_moments` as `ct_api` returns rows instead of SQLSTATE `42501`.
- `ct_readonly` cannot read `fire_at`; `ct_jobs` can. Fails when: the readonly select succeeds or the jobs select raises.
- No response or log exposes a moment. Fails when: the enumeration test finds `fire_at`/`moments` in any response schema, or `caplog` holds a drawn instant's text.
- A refused Start writes nothing. Fails when: after a `planned_minutes_out_of_range` or `session_too_short` refusal the session is not `due`, or a moment row or event exists.
- Production randomness is a CSPRNG. Fails when: the built container's check-in service holds a `SeededRandom`.
- The migration is reversible. Fails when: `downgrade 0010` then `upgrade head` errors on compose Postgres.
- The tree passes the repository check. Fails when: `node scripts/check.mjs` exits non-zero.

## Bug Class and Guard

N/A - change, not a defect fix; the secrecy guard (column privilege plus enumeration test) is part of the AC-4.6 requirement itself.

## Risks

- Parallel slices touch the same files (`grants.py`, `erasure/model.py`, `ports.py`, `fakes.py`, `support.py`, `test_migration_admin.py`, `composition.py`, `DECISIONS.md`, `AGENTS.md`, contracts) — Mitigation: append-only edits; landing re-points `down_revision` and regenerates contracts; noted in DECISIONS item 10.
- `wp5-verify-reproof` (W13) also widens `ck_planned_sessions_mode` — Mitigation: the later revision restates the full value list; flagged VERIFY.
- Another slice also adds `planned_sessions.planned_minutes` — Mitigation: the later-landing slice drops its duplicate ADD COLUMN (DECISIONS item 10).
- Concurrent DB test runs on the shared compose Postgres (`XX000` on `ct_owner`, lock errors) — Mitigation: wait a minute and rerun; note it.
- An int too large for `timedelta` gives a 500 — Mitigation: domain range check runs before the draw; Step 4.2 test sends `10**12`.
- `ct_api` lacking SELECT on the new table breaks an ORM-style insert that reads back — Mitigation: plain INSERT without `RETURNING` (Step 2.3); the store test runs as `ct_api`.
- The literal scan flags a settings default in new code — Mitigation: use `Settings` fields only; derive bounds.

## Open Decisions (resolve before implementing)

None blocks; each takes the recommendation (research §Open Decisions) and is recorded in the W12a DECISIONS section for David to override at the plan gate.

- Mark of a drawn Start — Recommended: widen `ck_planned_sessions_mode` to `('manual','camera')` and write `camera` (VERIFY against D8 and W13). Impact if deferred: the event log cannot tell manual from drawn sessions.
- Manual path — Recommended: a body-less Start is the manual path with no moments (VERIFY against D8). Impact if deferred: none; it is today's behaviour.
- `snap_count` on a drawn Start — Recommended: stays 0 (counts captures; a drawn count would leak the number of moments). Impact if deferred: none.
- Draw event — Recommended: no new event; `session_started` unchanged (AC-X2, PATTERNS:47; the task's "event" is read as the existing Start event plus the server-only table). Impact if deferred: none; a later slice can add an internal event if the moment job needs one.
- Re-proof — Recommended: draws nothing, keeps the first moments. Impact if deferred: W13's `wp5-verify-reproof` may revisit.
- `planned_minutes` range — Recommended: domain 409 `planned_minutes_out_of_range`; `SessionTooShort` → 409 `session_too_short`. Impact if deferred: none.
- `ct_api` reads nothing of `snap_moments` — Recommended: INSERT only, so the API cannot even count moments. Impact if deferred: none.

## Out of Scope

- `Scheduler` port, `QueueDelayScheduler`, `PgScheduler` (WAVE-PLAN row 111) — Reason: the task and D6/D10 forbid scheduling; named follow-up behind the gate.
- The moment job (`cotraining/jobs/moment.py`), push at a moment, capture, realtime channel — Reason: D6, task bounds.
- `snap_moments` UPDATE grants and moment state persistence — Reason: the moment job's slice owns them.
- Consent acknowledgement (AC-4.5, AC-9.5) and "a second live session for the same user is refused" — Reason: not in this slice's task; named follow-ups.
- Moments and `planned_minutes` in the data export; `planned_minutes` in `SessionResponse` — Reason: wp9 follow-up; the response stays unchanged.
- Mobile client changes (`apps/`), `scripts/spikes/`, `infra/` — Reason: task bounds.
- Folding `moment_draw._require_aware` into `zone_time.require_aware` — Reason: dom-moment-draw decision 10, not this slice.
