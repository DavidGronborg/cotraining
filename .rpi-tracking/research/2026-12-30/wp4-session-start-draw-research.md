<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp6-projections-replay-ledger | agent: research:wp4-session-start-draw -->
# Research: wp4-session-start-draw (pure moment draw at Start, stored server-side)

**Commit:** ea24027a1d2db131fb7b5aa926c95891bb849308
**Branch:** run/wp4-session-start-draw
**Repo:** cotraining (worktree C:/dev/af-wt/wp4-session-start-draw)
**Date:** 2026-12-30

CoTraining BUILD wave W12a, slice `wp4-session-start-draw` (WP4, E4-4, AC-4.5, AC-4.6). cotraining-D10 pulled it forward before the WP4 gate, and cotraining-D6 and D7 allow the AC-4.6 draw pure and synthetic. At session Start the API draws the session's 2 to 3 snap moments with the landed `cotraining.domain.moment_draw.draw_moments`, stores them where the user cannot read them, and exposes nothing about them. Nothing captures, schedules, pushes or opens a channel (D6). The manual check-in path stays as it is.

Reading notes. `CLAUDE.md` and `services/api/AGENTS.md` were read (the AGENTS file in part: its overview paragraph). The spec is the platform's `delivery/cotraining/SPEC.md` (AC-4.5 at :159, AC-4.6 at :160, `snap_moments` at :300); `design/ARCHITECTURE.md` (:121-127, :184, :226, :274, :281-284, :339) and `design/PATTERNS.md:47` are the accepted architecture. `docs/DECISIONS.md` was read for dom-moment-draw (:108-118) and wp5-manual-checkin-api (:482-499). The repository has a CLAUDE.md, so its commands are used: `node scripts/check.mjs`.

## Scope and Success Criteria

- Scope in: a migration (revision 0015) creating `snap_moments` (SPEC:300) and adding `planned_sessions.planned_minutes`; column grants that keep `fire_at` unreadable by `ct_api` and by `ct_readonly`; a store port and its SQL and in-memory adapters; a production `RandomSource` (CSPRNG); the draw inside the existing Start command; an optional request body on `POST /v1/sessions/{session_id}/start` carrying `planned_minutes` (AC-4.5); the regenerated contract; erasure-map entries for the new columns; tests including `tests/db`; a DECISIONS section.
- Scope out (named follow-ups behind the gate, D6): the `Scheduler` port and its two adapters (`QueueDelayScheduler`, `PgScheduler`) that WAVE-PLAN row 111 lists, the moment job (`cotraining/jobs/moment.py`, currently a stub), push at a moment, capture, the realtime channel, the consent acknowledgement field of AC-4.5/AC-9.5, the "a second `live` session for the same user is refused" rule of AC-4.5 (not in this slice's task), mobile (`apps/` is not edited). The slice adds no setting, no event type and no dependency.
- Assumptions (nobody could be asked; each is also under Open Decisions):
  1. The draw runs only when Start carries `planned_minutes`; a body-less Start is the manual path, unchanged.
  2. A drawn Start records `check_in_mode = 'camera'` (the value D8 decision 1 and the 0006 docstring reserve for W13); `snap_count` stays 0 because it counts captured snaps (W13 fills it).
  3. A re-proof Start (disputed to live) draws nothing; the moments stay as first drawn.
  4. Moment rows carry no domain event: the one `session_started` event per Start is unchanged (AC-X2; PATTERNS:47).
  5. Only `ct_api` inserts and only `ct_jobs` reads `fire_at`; the moment job's own UPDATE grants belong to its slice.
- Success criteria for this research:
  - The planner can start without re-investigating the schema, grants, store, composition, contract or test touch points.
  - The selected approach is supported by cited evidence and keeps the no-body Start byte for byte as it behaves today.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp4-session-start-draw --term snap_moments --term PgScheduler --term wp4-session-start-draw --repo C:/dev/af-wt/wp4-session-start-draw` exited 0 with 179 hits: 0 commits, 0 branches, 9 pickaxe and 10 head-file hits (the baseline `grants.py` docstring and `moment_draw.py`), and 160 worktree-file hits that are all `.rpi-tracking` research, plan and review text of the earlier slices (dom-moment-draw, wp2-event-store-roles, wp0-skeleton), which name this slice as future work. All unrelated or related-only. A follow-up grep for `draw_moments` and `snap_moments` in `services/api/cotraining` and `services/api/alembic` over all 16 worktrees found only `grants.py` and `moment_draw.py`, the same as this tree; no worktree has a revision 0011 to 0016 file; no other branch implements the change.
- Task kind: change - STAGE-INPUT `taskKind` is `change`.
- Premise: CONFIRMED - (1) Start today takes no request body, draws nothing and writes `check_in_mode = manual`, `snap_count = 0`: `services/api/cotraining/http/checkin.py:73-84` (route with only `session_id`), `services/api/cotraining/app/checkin/commands.py:315-336`. (2) The pure draw exists with the signature `draw_moments(source, started_at, planned_minutes, settings)`: `services/api/cotraining/domain/moment_draw.py:57-60`, refusal `SessionTooShort` at :27. (3) No `snap_moments` table and no `planned_minutes` column exist: `grep snap_moments services/api/alembic/versions/*.py` returned nothing, and `grep planned_minutes` over `cotraining` and `alembic` returned nothing; 0006's docstring and DECISIONS:490 (W7 check-in decision 2) say `planned_minutes` was left out "because nothing reads them before the rescue and camera slices". (4) There is no production random source: the only `RandomSource` implementation is `SeededRandom` in `tests/fakes.py:89-96`, whose docstring says composition must never wire it (T7); the protocol is `cotraining/app/ports.py:34-39`. (5) The head revision is 0010: `tests/db/support.py` `HEAD_REVISION = "0010"` and `alembic/versions/0010_erasure_export_retention.py:106-109` (`revision = "0010"`, `down_revision = "0009"`); the task's 0015 on 0010 is therefore a gap that the landing order closes.

## Research Questions

1. Where does the draw run, what does it need, and how does Start tell a drawn start from the manual one?
2. What is the storage: table, columns, grants, and what may each role read?
3. What may the client know, and which events and logs may carry what?
4. What else must change when a table, a column and an optional body are added (erasure map, export, grants matrix, contract, fakes, constructors)?
5. What happens on the edge cases: too short a session, re-proof, rescue rows, retries?
6. What are the parallel-slice collision points and the migration numbering?

## Selected Approach

**Draw inside the Start transaction, driven by an optional `planned_minutes` in the Start body; store the moments in a new column-privileged `snap_moments` table (revision 0015); expose nothing.**

**Rationale:** AC-4.5 puts `planned_minutes` in the Start request and AC-4.6 draws "at Start" (SPEC:159-160), while the machine and the one-event rule already live in `CheckInService.start` (commands.py:315-352: one `run_command`, one event, week row lock). Drawing there keeps the `snap_moments` insert in the same transaction as the `live` transition, so a session is never live without its moments, a retried Start cannot draw twice (the machine refuses a second Start), and the SQL stays one INSERT. An optional body keeps the manual path unchanged for every existing client (D8; the mobile client calls Start with no body, `apps/mobile/lib/api/checkin.ts`). ARCHITECTURE:226 and :281-284 fix the storage shape: `fire_at` insert-only for `ct_api`, SELECT for `ct_jobs`, not readable by `ct_readonly`.

**Pattern reference:** the 0006 check-in revision and its tests (`alembic/versions/0006_checkin.py`, `tests/db/test_checkin_migration.py`, `tests/db/test_checkin_events.py`) for the migration shape; `CheckInService.start` (commands.py:315-352) for the command; `SecretInstant.reveal()` (`domain/snap_moment.py:44-82`) for the secrecy convention; `grants.py` `_api/_readonly` helpers (:78-120) and the `GRANTS` matrix (planned_sessions at :351-386) for the grants.

**Implementation impact (preview, not a plan). Every path below is a candidate for the plan's file list:**

- `services/api/alembic/versions/0015_snap_moments.py` (new): revision `0015`, `down_revision = "0010"`; creates `snap_moments`; adds `planned_sessions.planned_minutes`; widens `ck_planned_sessions_mode` to `('manual','camera')`; grants as literals; guarded `GRANT CREATE ON SCHEMA public TO ct_owner` around the ownership change (the pattern of 0001-0010); downgrade reverses it (see Open Decisions on the mode CHECK and rows).
- `services/api/tests/db/support.py`: `HEAD_REVISION = "0015"` (the one line).
- `services/api/tests/db/test_migration_admin.py`: add the `0015-without-schema-create` case to `STRIPPED` (:200-237) and the docstring/head text.
- `services/api/tests/db/test_snap_moments_migration.py` (new): upgrade, downgrade and re-upgrade, constraints, grants per role (`ct_api` cannot SELECT `fire_at`; `ct_readonly` cannot; `ct_jobs` can).
- `services/api/tests/db/test_snap_moments_store.py` (new): the SQL store as `ct_api` against compose Postgres; plus a Start-through-HTTP-free command test that proves one draw per Start and the stored rows are invisible to `ct_api`.
- `services/api/cotraining/adapters/db/grants.py`: `snap_moments` entry in `GRANTS`; `planned_minutes` in `_CHECKIN_UPDATE` (:86-103) and in the `planned_sessions` `ct_readonly` list (:351-386); docstring sentence.
- `services/api/tests/db/test_grants.py`: only if it enumerates tables or columns by hand (verify at plan time; it compares the catalogs with `GRANTS`).
- `services/api/cotraining/app/erasure/model.py`: `PERSONAL_DATA_MAP["snap_moments"]` for `status`, `delivery`, `missed_reason` (text, `_N`); `planned_minutes` is an integer and needs no entry; `planned_session_id` has a foreign key to `planned_sessions` and is not a user key. `tests/db/test_erasure_coverage.py` fails until this is done.
- `services/api/cotraining/app/ports.py`: `SnapMomentRecord` is not needed for reads; add `SnapMomentStore` protocol with `insert_moments(session_id, seq/fire_at tuple)` (write-only), `UnitOfWork.snap_moments`, and `planned_minutes: int | None = None` on `PlannedSessionRecord` (:553-584).
- `services/api/cotraining/adapters/db/snap_moments.py` (new) and `services/api/cotraining/adapters/db/uow.py` (the `snap_moments` property, as `planning` at :77-78); `services/api/cotraining/adapters/db/planning.py` (the `planned_minutes` column in the select lists at :127, :196, :208, the row mapper at :309-310, `_UPDATE_SESSION_PROGRESS` at :175-186 and `update_session_progress` at :534-553).
- `services/api/cotraining/adapters/system_random.py` (new): `SystemRandom` over `secrets.randbelow` (CSPRNG per TECH-SPEC:66).
- `services/api/cotraining/app/checkin/commands.py`: `CheckInService` takes `random: RandomSource`; `start(user_id, session_id, planned_minutes: int | None = None)`; the draw and the insert; `planned_minutes` range check; `SessionTooShort` becomes a `PlanningConflict`. `services/api/cotraining/app/planning/model.py`: two new `PlanningCode` values (`planned_minutes_out_of_range`, `session_too_short`). `services/api/cotraining/domain/checkin.py`: `CheckInMode.CAMERA = "camera"`.
- `services/api/cotraining/http/checkin.py` and `services/api/cotraining/http/fields.py`: the optional `StartBody { planned_minutes }` (`extra="forbid"`; the field is an int with only a hard sanity bound in the HTTP layer, the real range is the settings' and is a domain refusal, as `DisputeReason` is). `services/api/cotraining/composition.py` (:146-152): wire `SystemRandom`. `packages/contracts/openapi.json` and `packages/contracts/src/schema.d.ts`: regenerated with `npm run generate -w @cotraining/contracts`, never by hand.
- Test constructors of `CheckInService` that gain the new `random=` keyword: `services/api/tests/app/checkin_support.py:27-34`, `services/api/tests/http/conftest.py`, `services/api/tests/db/test_checkin_events.py`; `services/api/tests/fakes.py`: an in-memory `InMemorySnapMomentStore` on `FakeUnitOfWork` (with snapshot/restore like the other stores, :1104-1255).
- New tests: `services/api/tests/app/test_snap_moment_draw.py` (draw at Start: count, margins, gap from the stored rows with `SeededRandom`; refusal; re-proof; body-less start unchanged; rollback leaves no rows), `services/api/tests/http/test_start_draw_routes.py` (the response and the OpenAPI schema carry no moment field; a log-capture test that no record carries an instant), `services/api/tests/test_system_random.py`.
- `docs/DECISIONS.md`: a new section `## W12a decisions (slice wp4-session-start-draw, 2026-12-30)`; `services/api/AGENTS.md` overview sentence (docs ship with the code).

## Evidence

### Codebase

- `services/api/cotraining/domain/moment_draw.py:57-98` - `draw_moments(source, started_at, planned_minutes, settings) -> tuple[datetime, ...]`: UTC instants at one-second granularity; margins and gap inclusive; count drawn from `[min, max]` then clamped to what fits; `SessionTooShort(fits, minimum)` raised before any random call (:27-37, :78-80); `planned_minutes <= 0` raises `ValueError` (:67-68). Its tests prove the 10 000-draw property (DECISIONS:108-118 items 2-9).
- `services/api/cotraining/domain/snap_moment.py:44-82,115-122` - `SecretInstant` (repr redacted; copy, deepcopy, pickle raise) holds `fire_at`; `SnapMomentState(moment_id, session_id, status=SCHEDULED, fire_at, ...)`. The store reads it only through `reveal()`.
- `services/api/cotraining/app/checkin/commands.py:315-352` - Start: `_member_session` (locked week), owner check, `decide_now(..., Start(consent=True, at=now), ...)`, `apply_state(... check_in_mode=CheckInMode.MANUAL.value)` with `snap_count=0`, `update_session_progress`, one `session_started` event with `reproof` and `started_at`. `reproof = session.status == DISPUTED` (:326). The draw instant is `now` (the server clock; `started_at` is server-stamped, AC-4.5).
- `services/api/cotraining/http/checkin.py:73-84` - the route has no body; `_answer` maps `PlanningConflict` to 409 with the code as `detail` and `PlanningNotFound` to 404.
- `services/api/cotraining/app/checkin/commands.py:21-24` and `docs/DECISIONS.md:490` - W7 check-in decision 1: manual = `check_in_mode 'manual'`, `snap_count 0`, no moment; "W13 widens `ck_planned_sessions_mode` with its own value (for example `'camera'`), adds `missed_count` and fills `snap_count`". Approve, dispute, auto-approve and week close never read the mode or snap count.
- `services/api/alembic/versions/0006_checkin.py:66-67` - `ck_planned_sessions_mode CHECK (check_in_mode IS NULL OR check_in_mode IN ('manual'))`; its downgrade drops the constraint (:147-148).
- `services/api/cotraining/adapters/db/grants.py:68-120,351-386` - the `GRANTS` matrix; module docstring (:8-9): no `ALTER DEFAULT PRIVILEGES` precisely because `snap_moments.fire_at` must stay unreadable; `planned_sessions` `ct_readonly` is an explicit column list. `_CHECKIN_UPDATE` (:86-103) is the set `ct_api` and `ct_jobs` may update on a session.
- `services/api/cotraining/app/erasure/model.py:48-60,135-141` - `PERSONAL_DATA_MAP` and `NOT_A_USER_ID`; `tests/db/test_erasure_coverage.py:1-14` fails on any text, jsonb or user-key column not named there.
- `services/api/tests/fakes.py:89-96` and `services/api/cotraining/composition.py:8,204,223,241` - `SeededRandom` is test-only; composition comments state "never a seeded random source (T7)". `cotraining/app/ports.py:34-39` declares `RandomSource.randbelow`.
- `services/api/tests/db/support.py:44` (`HEAD_REVISION = "0010"`, "the next revision edits this one line"); `services/api/tests/db/test_migration_admin.py:200-237` (the `STRIPPED` list, one per revision with a guarded schema grant).
- SPEC (platform) `delivery/cotraining/SPEC.md:159-160` AC-4.5 and AC-4.6; `:300` the `snap_moments` columns: `planned_session_id`, `seq`, `fire_at`, `triggered_at`, `window_ends_at`, `delivery` (`foreground_auto`|`prompt`), `status` (`scheduled`, `triggered`, `captured`, `missed`), `missed_reason` (`window_expired`, `not_reached`, `capture_failed`).
- `design/ARCHITECTURE.md:226,281-284` (platform) - `fire_at` "INSERT-only for ct_api; SELECT for ct_jobs only"; `ct_readonly` "SELECT on everything except `fire_at`". `design/PATTERNS.md:47`: `fire_at` is written once at Start; "No API serialiser, event payload, log line, metric label, push or socket frame contains it, nor the number of moments drawn or left, before the session ends. A test enumerates every response schema and log call site for these fields." `design/TECH-SPEC.md:66`: "pure function, CSPRNG", queue messages follow in the moment-job slice.
- Decision records (platform) `delivery/cotraining/decisions/2026-12-30-1.md` (D10: "wp4-session-start-draw the pure moment draw"; anything needing media, push or realtime I/O is built against a port with a stub or left as a follow-up) and `2026-12-17-2.md` (D6: the AC-4.6 draw built before C1-C4 close, pure and synthetic only).

### External

- None. No external source was needed; the Python standard library `secrets.randbelow` is the CSPRNG (standard library, no dependency).

### Conventions Observed

- One command, one `run_command`, one event, week lock first: `commands.py:315-352` and the whole check-in service.
- Revisions: literal grants (frozen history), guarded `GRANT CREATE ON SCHEMA public TO ct_owner`, expand only, a downgrade with a recovery path; `grants.py` mirrors the head and `test_grants.py` compares the catalogs (`0010_erasure_export_retention.py:47-53`).
- Secrets by type and by grant, not by convention only: `SecretInstant` plus a column privilege.
- A refusal is a 409 with a stable code as `detail`; a validation range owned by `Settings` is a domain refusal, not an HTTP bound (`DisputeReason` pattern, DECISIONS:497 item 9).
- In-memory stores with `snapshot`/`restore` back `FakeUnitOfWork` (`tests/fakes.py:1104-1255`).
- Head assertions use `HEAD_REVISION`, never a literal (task text; `tests/db/support.py:44`).

## Alternatives Evaluated

### Alternative A: draw in a separate route or a separate command after Start

- Summary: Start stays untouched; a new `POST .../draw` or a second step draws.
- Pros: no change to the Start contract.
- Cons: AC-4.6 says "at Start"; a live session without moments between the two calls; a second route enlarges the contract and the "no request can add one" rule (AC-4.6) would need a guard against a caller who never calls it, or twice.
- Rejected because: the spec places the draw at Start (SPEC:160) and the one-event, one-transaction pattern (commands.py:315-352) gives atomicity for free.

### Alternative B: draw on every Start, with a manual session ignoring its moments

- Summary: no body, no mode change; every Start draws, using a default length.
- Pros: no contract change.
- Cons: there is no length to draw from (`planned_minutes` is in no column; the manual Start has none, DECISIONS:490); a default would invent a number; every manual session would carry unused, secret rows; contradicts W7 check-in decision 1 ("no moment drawn").
- Rejected because: AC-4.5 says the request carries `planned_minutes`, and D8's manual path is defined as having no moments.

### Alternative C: keep `check_in_mode = 'manual'` for a drawn Start

- Summary: reuse the one allowed mode value, so no CHECK change.
- Pros: smaller migration.
- Cons: the event log (`mode` is on every check-in event payload, commands.py:157-160) could no longer tell the two loops apart, which is the reason decision 1 gave for the field; a drawn session labelled `manual` contradicts decision 1.
- Rejected because: the migration is needed anyway (new table), widening the CHECK is a one-line, reversible expand, and W13 already reserved the idea. This is an open decision for David (below); the plan carries the recommended option.

### Alternative D: schedule the moments now (the `Scheduler` port, `PgScheduler`)

- Summary: also build the port and the Postgres scheduler from WAVE-PLAN row 111.
- Pros: completes E4-4 in one slice.
- Cons: the task and D10 forbid scheduling a push or opening a channel; a scheduler loop is moment-job I/O; the port without a consumer is dead code.
- Rejected because: out of scope by the task text; named as a follow-up.

### Alternative E: store the draw as an event payload only (no table)

- Summary: write a `moments_drawn` event holding the instants and have the moment job read it.
- Pros: no migration.
- Cons: `fire_at` in an event payload breaks PATTERNS:47 (payloads are readable by `ct_readonly`, exported by `ct_export_events` and by the actor's data export, `0010...py:80-95`); events need a column-level privilege that does not exist.
- Rejected because: secrecy needs a column privilege, which only a table can give.

## Open Decisions for the User

None blocks the plan. Each has a recommended option the plan takes unless David overrides it (any D-level item may be overridden; the slice's own DECISIONS section records them):

1. **How a drawn Start is marked** - recommended: widen `ck_planned_sessions_mode` to `('manual','camera')` and write `camera` on a drawn Start (VERIFY against D8 and W13's `wp5-verify-reproof`, which also widens this constraint: the landing order must merge the two widenings; the later revision restates the full list). Option: keep `manual` and ignore moments (Alternative C).
2. **A drawn Start's `snap_count`** - recommended: stays 0 (it counts captured snaps and is shown to clients; a drawn count would reveal the number of moments, PATTERNS:47). Option: set it to the drawn count (rejected: leak).
3. **No domain event for the draw** - recommended: `session_started` unchanged. The task says "records them server-side (event and storage ...)": AC-X2 allows one event per state change, an event payload with times breaks PATTERNS:47, and a count-only event also leaks the count to the actor's own export. Option: a new internal event type without payload (no value).
4. **Re-proof Start and rescue rows** - recommended: a re-proof (disputed to live) keeps the first draw and draws nothing; a rescue session started with `planned_minutes` draws like any other. Option: redraw on re-proof (would need a unique-key change; belongs to W13's `wp5-verify-reproof`).
5. **Where `planned_minutes` is validated** - recommended: the domain refuses a value outside `session_min_minutes` to `session_max_hours * 60` with `planned_minutes_out_of_range` (409) and `SessionTooShort` with `session_too_short` (409; the draw's message carries counts only and is not echoed). VERIFY: SPEC AC-4.5 gives the range; DECISIONS:113 item 3 shows the 15-minute minimum fits exactly two moments with the defaults, so `session_too_short` is not reachable with default settings and a request in range; it is still mapped.
6. **Migration numbering and landing** - the tree's head is 0010 and the slice's revision is 0015 with `down_revision = "0010"`, `HEAD_REVISION = "0015"`; parallel slices reserve 0011-0014 and 0016, and the landing order re-points `down_revision` (the plan says so in its landing note). `planned_minutes` is added by this revision; if `wp5-miss-rescue-weekclose` or W13 add it too, the landing slice drops the duplicate.
7. **Consent acknowledgement and the "second live session" rule of AC-4.5** - recommended: out of this slice (named follow-ups); the Start keeps `consent=True` as in manual mode (commands.py:331 comment) until the camera loop.
8. **Draw failure order** - recommended: validate and draw before `update_session_progress`, so a refusal rolls back the whole Start and the session stays `due`; nothing is written on a refusal (the `run_command` handler raises inside the transaction, commands.py:11-14 docstring).

## Potential Next Research

- The `Scheduler` port, `QueueDelayScheduler`, `PgScheduler` and the moment job reading `fire_at` as `ct_jobs` (TECH-SPEC:66-68; ARCH-EVALUATION:83-104) - Reason: named follow-up behind the gate (D6); S-2 spike evidence decides the always-on versus delayed-queue shape. Reference: WAVE-PLAN row 111.
- `snap_moments` UPDATE grants and the state-machine persistence (trigger, capture, window expiry) - Reason: the moment job slice owns them. Reference: `domain/snap_moment.py:259-282`.
- Export and erasure of moments - Reason: `fire_at` is secret until triggered; whether the data export lists moments after the session ends (ARCH :284) is an `wp9` follow-up. Reference: `0010...py:80-95`.
- Folding `moment_draw._require_aware` into `zone_time.require_aware` (dom-moment-draw decision 10) - Reason: still open; not this slice's.

## Plan notes for the planner (not a plan)

- Verification: `node scripts/check.mjs` exits 0 with the slice staged; DB tests need the compose Postgres on port 4711. A SQLSTATE `XX000` on `ct_owner` or a lock error is a concurrent run by a parallel slice or another session: wait a minute and rerun, and note it.
- Shared-file collisions with parallel slices (expect rebase conflicts at landing; each is an append): `grants.py`, `erasure/model.py`, `ports.py`, `tests/fakes.py`, `tests/db/support.py`, `tests/db/test_migration_admin.py`, `composition.py`, `docs/DECISIONS.md`, `services/api/AGENTS.md`, `packages/contracts/openapi.json` and `schema.d.ts`. The landing order re-points `down_revision`; the contracts files are regenerated, not merged.
- No new dependency is needed (`secrets` is in the standard library). `apps/`, `scripts/spikes/` and `infra/` are not touched.
