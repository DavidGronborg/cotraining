<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp5-manual-checkin-api | agent: implement:wp5-manual-checkin-api -->
<!-- skill: fabrik-data 1.0.1 | 960379dedae6 | workflow: wf-wave run wf-wave-wp5-manual-checkin-api | agent: implement:wp5-manual-checkin-api -->
# Changes: wp5-manual-checkin-api (cotraining-D8 manual check-in, pre-gate mode of WP5)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp5-manual-checkin-api-plan.md`
**Implementation date:** 2026-12-27
**Cadence:** run-to-handoff (unattended: nobody could be asked; the STAGE-INPUT `autonomy: pause` is read as the workflow's gate setting, not as a request to pause between phases)

Repository: the external repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp5-manual-checkin-api`, branch `run/wp5-manual-checkin-api`, base `6b410b8`. Its `CLAUDE.md` gives the commands (`uv sync --project services/api`, `npm ci`, `node scripts/check.mjs --full`). The `Agent` tool is not available to this role: every step ran in this context. Skill texts read in the platform: `rpi-implement` v1.0.4 `fc18a1a671ed`, `fabrik-data` v1.0.1 `960379dedae6` (its condition held: the schema changes), `rpi-conventions` v1.1.13 `67c025802547` (project copy and preloaded copy carry the same header); all three equal `SKILLS.lock.json`.

## Summary

The manual check-in of cotraining-D8 is in the API. A planned session of a locked week of an active pact is started (`POST /v1/sessions/{id}/start`) and ended (`/end`) by its owner and submitted with no photo, marked `check_in_mode = 'manual'`, `snap_count = 0`; only the partner approves (`/approve`) or disputes it with a reason (`/dispute`), each one `run_command` and one event, the owner refused `owner_cannot_verify` by the landed machine (AC-5.1). A disputed session gets one re-proof through `/start`; a second dispute misses it (AC-4.15). The tick gained five idempotent steps (`cotraining.app.checkin.tick.CheckInTick`): auto-end at `started_at + session_max_hours`, expire-dispute and mark-missed at the local day end (AC-5.5), auto-approve at `ended_at + verify_timeout_hours` marked `auto` (AC-5.3), and week close with `streak_after` (+1 or 0) and one forfeit entry per member short of target (AC-5.7, AC-5.8), each with an AC-X3 test that also replays a stale candidate. Pushes (`session_finished`, `proof_approved`, `proof_disputed`) go to the outbox in the command's transaction with a dedupe key; nothing is sent (D6). Revision 0006 (expand only, the non-superuser admin pattern around its one ownership change) adds the check-in columns, `closed_at`/`streak_after` and `forfeit_entries`; the grant matrix, the head pins, two settings keys (count 85), the contract and the docs (`docs/DECISIONS.md` W7 section, `services/api/AGENTS.md`) moved with it. The production pact service now asks the sessions whether a pact is live (AC-2.4).

## Changes

### Added

- `services/api/cotraining/domain/checkin.py` — pure helpers: `CheckInMode` (`manual`), `VerdictSource` (`partner`, `auto`), `decide_now` (`BecomeDue` then Start or MarkMissed on a planned session, one decision), `member_tallies`, `all_terminal`
- `services/api/cotraining/app/checkin/__init__.py` — package docstring
- `services/api/cotraining/app/checkin/model.py` — `CheckInCode` (`sessions_open`, `earlier_week_open`, `not_due`)
- `services/api/cotraining/app/checkin/commands.py` — `CheckInService` (start, end, approve, dispute), `session_state`, `apply_state`, `checkin_event`, `push`, `locked_session`, `PlanningLiveSessions`
- `services/api/cotraining/app/checkin/tick.py` — `CheckInTick`: `end_overdue`/`end_session`, `expire_disputes`/`expire_dispute`, `mark_missed`/`mark_missed_session`, `auto_approve`/`auto_approve_session`, `close_weeks`/`close_week`
- `services/api/cotraining/http/checkin.py` — the four routes (`startSession`, `endSession`, `approveSession`, `disputeSession`), each with `require_session_member`
- `services/api/alembic/versions/0006_checkin.py` — revision 0006 (columns, constraints, `forfeit_entries`, grants, guarded schema CREATE grant, reversible downgrade)
- `services/api/tests/domain/test_checkin.py` — the composite decision, tallies, terminal check
- `services/api/tests/app/checkin_support.py` — `CheckInWorld` on `PlanningWorld`, `locked_week`, `first_session`, `state`, `submitted`
- `services/api/tests/app/test_checkin_commands.py` — member commands on the fakes (AC-5.1, AC-4.15, AC-X2, the live probe)
- `services/api/tests/app/test_checkin_tick.py` — one AC-X3 test per step plus AC-5.3, AC-5.5, AC-5.7, AC-5.8 behaviour, the `fold_streak` replay and (rework 2) a streak of 1, 2, then 0 over three weeks
- `services/api/tests/http/test_checkin_routes.py` — statuses and bodies of the four routes
- `services/api/tests/db/test_checkin_migration.py` — 0006 ownership, defaults on a 0005 row, constraints, `ct_readonly` and `ct_jobs` limits, downgrade to 0005 and back
- `services/api/tests/db/test_checkin_events.py` — the database twin: one event per member command as `ct_api`, refusals write nothing, the five steps idempotent as `ct_jobs`

### Modified

- `services/api/cotraining/settings.py` — `reproof_limit` 1, `dispute_reason_max_chars` 200
- `services/api/tests/test_settings.py` — both keys in `EXPECTED`, count 83 -> 85
- `services/api/cotraining/app/ports.py` — `PlannedSessionRecord` check-in fields (defaulted), `PactWeekRecord.closed_at`/`streak_after`, `PlanningPact.forfeit_text`, `ForfeitEntryRecord`, eight `PlanningStore` methods, `LiveSessionProbe` docstring
- `services/api/cotraining/adapters/db/planning.py` — the new columns in the session, week and pact statements; `update_session_progress`, `open_sessions`, `locked_weeks`, `pact_weeks`, `close_week`, `insert_forfeit`, `forfeits`, `has_live_session`; docstring
- `services/api/cotraining/adapters/db/grants.py` — the 0006 matrix (`planned_sessions` update columns for `ct_api` and `ct_jobs`, `pact_weeks` close columns for `ct_jobs`, `pacts.forfeit_text` for `ct_jobs`, `forfeit_entries`, `ct_readonly` columns); docstring
- `services/api/cotraining/app/planning/model.py` — `SessionView` and `WeekView` check-in and close fields
- `services/api/cotraining/app/planning/commands.py` — `_session_view`, `_week_view` fill them; module docstring
- `services/api/cotraining/app/planning/tick.py` — `_lang`/`_partner_name` made public as `recipient_lang`/`partner_name` (two call sites)
- `services/api/cotraining/app/pact/commands.py` — `NoLiveSession` docstring (tests only since W7)
- `services/api/cotraining/app/outbox.py` — module docstring names the check-in triggers
- `services/api/cotraining/http/planning.py` — `SessionResponse`/`WeekResponse` fields and builders; module docstring
- `services/api/cotraining/http/fields.py` — `DisputeReason`
- `services/api/cotraining/http/__init__.py` — includes the check-in router; docstring
- `services/api/cotraining/composition.py` — `Container.checkin`, `PlanningLiveSessions` replaces `NoLiveSession`, `build_checkin_tick`
- `services/api/cotraining/jobs/tick.py` — `_check_in` (five steps, failure logged by class), `beat_loop`/`run_tick` `checkin` keyword, `main` wiring; docstring
- `services/api/tests/fakes.py` — `PlanningTables.forfeits`, the new `InMemoryPlanningStore` methods, `forfeit_text` on the planning pact
- `services/api/tests/http/conftest.py` — `container_for` gets `checkin`
- `services/api/tests/http/test_session_membership.py` — `SESSION_ROUTES` + 4
- `services/api/tests/http/test_planning_routes.py` — `test_no_check_in_route_exists_yet` becomes `test_the_check_in_routes_are_the_check_in_router_s` (see Deviations)
- `services/api/tests/test_tick.py` — `main` wiring with `checkin`, order planner -> check-in -> drain, a failed check-in step, a check-in-only `run_tick`, `build_checkin_tick` with and without a database
- `services/api/tests/test_composition.py` — the production graph wires `CheckInService` and `PlanningLiveSessions`
- `services/api/tests/db/test_migration_admin.py` — head `0006` (two pins), docstring, `CHECKIN_TABLES` in the owner and drop loops, `0006-without-schema-create`
- `services/api/tests/db/test_identity_migration.py`, `test_migration.py`, `test_outbox_migration.py`, `test_pact_migration.py`, `test_planning_migration.py` — head pins `0005` -> `0006`
- `services/api/tests/db/test_planning_migration.py` — `ct_jobs` forfeit-text refusal replaced (see Deviations)
- `services/api/AGENTS.md` — overview, app, jobs and migration paragraphs; Planning paragraph's last sentence; new **Check-in** paragraph
- `docs/DECISIONS.md` — new section `## W7 decisions (slice wp5-manual-checkin-api, 2026-12-27)` (14 items) before `## David's decisions`
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated (`npm run generate -w @cotraining/contracts`), never hand-edited

### Removed

- none

## Validation

### Phase 0: Install

- `uv sync --project services/api` and `npm ci` — pass (exit 0; npm printed deprecation warnings only)
- Baseline `node scripts/check.mjs` (`--fast`) — pass, exit 0, `check: all 18 steps ok (--fast)`, pytest `1458 passed, 175 skipped` (database tests skip without Postgres). Note: the run started on the untouched tree and Step 1.1's two settings lines were written while it ran, so its pytest step may have seen them; nothing else had changed.

### Phase 1: Settings, domain helpers and ports

- `uv run --directory services/api pytest tests/test_settings.py tests/domain/test_checkin.py` — pass
- `uv run --directory services/api python -m tools.scan` — pass (`scan: clean`)

### Phase 2: Revision 0006, grants and the stores

- `uv run --directory services/api mypy` — pass
- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db` (compose Postgres started for it, `docker compose -f infra/compose.yaml up -d --wait postgres`, and taken down with `down -v` before the full check) — first run failed `tests/db/test_planning_migration.py::test_ct_jobs_reads_only_what_the_tick_needs` (it pinned that `ct_jobs` cannot read `pacts.forfeit_text`, which 0006 grants by plan); after adjusting that one assertion (Deviations) — pass, including `test_grants.py` (catalog equals the matrix), `test_migration_admin.py` (head `0006`, `0006-without-schema-create` fails as asserted) and `test_checkin_migration.py`

### Phase 3: Views, service, tick, wiring

- `uv run --directory services/api pytest tests/app/test_checkin_commands.py tests/app/test_checkin_tick.py tests/app/test_planning_commands.py tests/app/test_planning_tick.py tests/test_tick.py tests/test_composition.py` — pass

### Phase 4: HTTP, database twin, contracts

- `uv run --directory services/api pytest tests/http tests/test_openapi_auth.py tests/test_openapi.py` — first run: two route tests failed with 401 (test bug: the access tokens were issued before the clock moved days ahead, so they had expired; fixed by issuing them after each clock move) and `test_no_check_in_route_exists_yet` failed (Deviations); then pass
- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest tests/db/test_checkin_events.py` — pass
- `npm run generate -w @cotraining/contracts` then `npm run check -w @cotraining/contracts` — pass (`contracts: committed client is current and type-checks`); both files contain the four operation ids

### Phase 6: Project-wide validation

- `uv run --directory services/api ruff check` — pass
- `uv run --directory services/api ruff format --check` — pass (183 files already formatted)
- `uv run --directory services/api mypy` — pass (175 source files)
- `uv run --directory services/api python -m tools.scan` — pass
- `COTRAINING_REQUIRE_DB=1 uv run --directory services/api pytest -o addopts=""` — pass, `1706 passed`
- `git add -A services/api packages/contracts docs/DECISIONS.md`, then `node scripts/check.mjs --full` — pass, exit 0: `check: all 20 steps ok (--full)` (postgres up, secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest `1706 passed` with `COTRAINING_REQUIRE_DB=1`, scan, contracts, mobile lint, mobile typecheck, mobile test `715 passed`, web lint, typecheck, test, build, compose smoke `GET /health -> 200`, then `down -v`; no compose container left)
- Negative control AC-5.1 (Step 6.2) — fails as required. Patch: in `CheckInService.approve` the actor became `session_state(session, pact).partner_id` instead of the caller (`git diff --stat`: 1 file, 1 insertion, 1 deletion, so the patch applied); `pytest tests/app/test_checkin_commands.py -k owner`: `1 failed, 1 passed` (`test_the_owner_can_never_approve_or_dispute_their_own_session`). Restored with `git checkout -- services/api/cotraining/app/checkin/commands.py`; `git diff --stat` empty; rerun `2 passed`
- Negative control AC-X3, auto-approve (Step 6.3) — fails as required. Patch: the `if isinstance(decision, Refused): raise PlanningConflict(...)` guard removed from `auto_approve_session`'s handler (`git diff --stat`: 2 deletions); `pytest tests/app/test_checkin_tick.py -k auto_approve_is_idempotent`: `1 failed` at `assert await world.checkin_tick.auto_approve_session(session.id) is False` (the stale replay wrote a second `session_verified`). Restored with `git checkout --`; `git diff --stat` empty; rerun `1 passed`
- Negative control AC-X3, mark-missed (Step 6.3) — fails as required. Same patch in `mark_missed_session`'s handler (2 deletions); `-k mark_missed_is_idempotent`: `1 failed` at the stale replay (`True is False`: a second `session_missed`). Restored with `git checkout --`; `git diff --stat` empty; rerun `1 passed`

### Manual verification (pending human)

- The two negative controls failed and were restored — How to verify: read the failing runs recorded above and run `git -C C:/dev/af-wt/wp5-manual-checkin-api status --short` and `git -C C:/dev/af-wt/wp5-manual-checkin-api diff` (no unstaged edit left) — Status: **pending human verification**
- The DECISIONS item on the manual mode is enough for W13 — How to verify: read W7 decision 1 in `docs/DECISIONS.md`: it names the column (`check_in_mode`), its value (`manual`), the CHECK to widen (`ck_planned_sessions_mode`), `snap_count`/`missed_count`, the untouched approve/dispute/auto-approve path and the four routes — Status: **pending human verification**
- Nothing outside `services/api/`, `packages/contracts/` and `docs/DECISIONS.md` changed — How to verify: `git -C C:/dev/af-wt/wp5-manual-checkin-api status --short` lists no path under `apps/` or `infra/` (only `.rpi-tracking/` besides the slice) — Status: **pending human verification**

## Rework 2

Work list: the review log `.rpi-tracking/reviews/2026-12-27/wp5-manual-checkin-api-review.md`, whose only open finding is F-M1 (RT7). Nothing else was changed.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT7) | `services/api/tests/app/test_checkin_tick.py` | Added `test_the_streak_grows_from_the_previous_week_and_resets_on_a_failure`: weeks one and two succeed (`streak_after` `[1, 2]`, the week view's `streak` 2, the `week_closed` payload's `streak` 2), and week three (auto-planned, nothing done) fails with `streak_after` 0, which `fold_streak` over the three outcomes also gives. No production code changed. |

Validation for this round:

- `uv run --directory services/api pytest -q tests/app/test_checkin_tick.py`: pass.
- Negative control (the review's): `tick.py`'s `next_streak(previous or 0, outcome)` patched to `next_streak(0, outcome)`. `git diff --stat` showed `tick.py | 2 +-`, so the patch applied. The new test failed `assert [1, 1] == [1, 2]`, and it was the only failure. Restored with `git checkout -- services/api/cotraining/app/checkin/tick.py`, which restores the staged slice version. `git diff --stat` of that file was then empty, and the rerun passed.
- `ruff check`: pass. `ruff format --check`: pass (183 files). `mypy`: pass (175 source files).
- The new test was staged with `git add`. Then `node scripts/check.mjs --full` passed with exit 0: `check: all 20 steps ok (--full)`, pytest `1707 passed` (one more than round 1), mobile `715 passed`, compose smoke ok, then `down -v`. Before the run, `docker ps` showed no `cotraining` compose project, so the fixed-name compose project could not disturb a sibling slice.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `uv sync`, `npm ci` |
| Step 0.2 | `[x]` | baseline `--fast` exit 0 (see Validation note) |
| Step 1.1 | `[x]` | `settings.py` |
| Step 1.2 | `[x]` | `tests/test_settings.py` |
| Step 1.3 | `[x]` | `domain/checkin.py` |
| Step 1.4 | `[x]` | `tests/domain/test_checkin.py` |
| Step 1.5 | `[x]` | `app/ports.py` |
| Step 2.1 | `[x]` | `alembic/versions/0006_checkin.py` |
| Step 2.2 | `[x]` | `adapters/db/grants.py` |
| Step 2.3 | `[x]` | head pins and `test_migration_admin.py` |
| Step 2.4 | `[x]` | `tests/db/test_checkin_migration.py` |
| Step 2.5 | `[x]` | `adapters/db/planning.py` |
| Step 2.6 | `[x]` | `tests/fakes.py` |
| Step 3.1 | `[x]` | planning `model.py`, `commands.py` |
| Step 3.2 | `[x]` | planning `tick.py` |
| Step 3.3 | `[x]` | `app/checkin/__init__.py`, `model.py` |
| Step 3.4 | `[x]` | `app/checkin/commands.py` |
| Step 3.5 | `[x]` | `app/checkin/tick.py` |
| Step 3.6 | `[x]` | `composition.py`, `jobs/tick.py` |
| Step 3.7 | `[x]` | `tests/app/checkin_support.py` |
| Step 3.8 | `[x]` | `tests/app/test_checkin_commands.py` |
| Step 3.9 | `[x]` | `tests/app/test_checkin_tick.py` |
| Step 3.10 | `[x]` | `tests/test_tick.py`, `tests/test_composition.py` (see Deviations: the `build_checkin_tick` tests sit in `test_tick.py`) |
| Step 4.1 | `[x]` | `http/fields.py` |
| Step 4.2 | `[x]` | `http/checkin.py`, `http/__init__.py`, `http/planning.py` |
| Step 4.3 | `[x]` | `tests/http/conftest.py`, `test_session_membership.py`, `test_checkin_routes.py` |
| Step 4.4 | `[x]` | `tests/db/test_checkin_events.py` |
| Step 4.5 | `[x]` | `packages/contracts` regenerated |
| Step 5.1 | `[x]` | `docs/DECISIONS.md` W7 section |
| Step 5.2 | `[x]` | `services/api/AGENTS.md` |
| Step 6.1 | `[x]` | package checks pass; `--full` exit 0 with the slice staged |
| Step 6.2 | `[x]` | AC-5.1 negative control |
| Step 6.3 | `[x]` | AC-X3 negative controls |
| Step 6.4 | `[x]` | ruff format applied once; no other minor fix needed |
| Step 6.5 | `[x]` | nothing beyond minor found: no domain function behaved otherwise than research cites |
| Step 3.9 (rework 2) | `[x]` | F-M1: the streak test at 2 (`tests/app/test_checkin_tick.py`) |
| Step 3.11 (added) | `[x]` | docstrings outside the plan's file list brought in line: `app/outbox.py`, `app/pact/commands.py` (see Deviations) |

## Additional or Deviating Changes

- `tests/db/test_planning_migration.py::test_ct_jobs_reads_only_what_the_tick_needs` asserted that `ct_jobs` cannot read `pacts.forfeit_text` (W6 decision 11). The plan grants exactly that in 0006 (AC-5.8 copies the forfeit text into the entry), so the assertion now refuses `pacts.created_by` instead, with a comment; the least-privilege intent of the test stays.
  - Reason: the plan's grant and a W6 pin contradict; the plan is the later, gated decision and W7 decision 14 records the amendment.
  - Trace: Step 2.1 / 2.2
- `tests/http/test_planning_routes.py::test_no_check_in_route_exists_yet` pinned that no `/start` or `/end` route exists. It now asserts the four check-in routes exist and are tagged `checkin` (the check-in router's, not the planning router's).
  - Reason: the W6 placeholder test is exactly what this slice changes; not in the plan's file list.
  - Trace: Step 4.2
- The `build_checkin_tick` tests (no database -> `None`, no engine; a URL -> a `CheckInTick` on one engine) went into `tests/test_tick.py` beside the existing `build_planning_tick` tests rather than `tests/test_composition.py`; `test_composition.py` instead gained a test that the production graph wires `CheckInService` and `PlanningLiveSessions`. No `Container(...)` is constructed in `test_composition.py`, so nothing else there changed.
  - Reason: mirror where W6 put the same tests.
  - Trace: Step 3.10
- No `CHECKIN_OFF` log line: `run_tick` still logs only `DRAIN_OFF` and `PLANNING_OFF` when off; the check-in steps are off exactly when the planning steps are (same database condition), and an extra line would have changed the W6 log expectations for nothing.
  - Reason: smallest change.
  - Trace: Step 3.6
- Docstrings that would have gone stale were updated outside the plan's file list: `cotraining/app/outbox.py` (names the check-in triggers) and `cotraining/app/pact/commands.py` (`NoLiveSession` is tests only since W7). Both are under `services/api/` (file ownership).
  - Reason: rule 7, docs ship with the code.
  - Trace: out-of-band (added Step 3.11)
- The partner's second dispute also enqueues `proof_disputed`, which the dedupe key `proof_disputed:<session>:<owner>` drops; the plan accepted the same for `session_finished` after a re-proof (Open Decision 8). Recorded in W7 decision 8.
  - Reason: the outbox key has one slot per cause; no new key shape was invented.
  - Trace: Step 3.4
- The stored `dispute_reason`/`disputed_at` are kept through a re-proof (they record why the re-proof happened) and overwritten by a second dispute. Recorded in W7 decision 6.
  - Reason: the plan was silent; keeping the last dispute is the least lossy reading.
  - Trace: Step 3.4
- `CheckInTick.close_week` refuses `plan_incomplete` when a current member of a locked week has no `week_plans` row (unreachable: the lock requires every plan), rather than inventing a target.
  - Reason: never pass a made-up target to `validate_tallies`.
  - Trace: Step 3.5
- fabrik-data (its condition held: the schema changes). Expand only: every added column is nullable or has a constant default (metadata-only on PostgreSQL 16, no table rewrite, no backfill: a 0005 row reads as never started, proven by `test_a_0005_row_gets_the_defaults`), one new table, no constraint disabled, no DELETE or UPDATE of data. Reversal: the downgrade to 0005, tested (`test_downgrade_to_0005_drops_the_check_in_and_keeps_the_rows`, and the full `downgrade base` in `test_migration.py` and `test_migration_admin.py`). Reconciliation: row counts of 0005's tables unchanged across downgrade and upgrade in that test. The migration ran only against the local compose Postgres on 127.0.0.1:4711; it is never auto-applied hosted (the hosted migrate job is David's). No maintenance window is needed. No personal data category is added: `dispute_reason` is partner free text like a session's `label`, kept from `ct_readonly` and from every event payload.
  - Trace: Step 2.1

## Blockers

None.

## Release Summary

45 files staged in the worktree (unchanged by rework 2, which only extended a test file that was already staged) (`git add`, nothing committed): 14 added, 31 modified (services/api, packages/contracts, docs/DECISIONS.md); nothing under `apps/` or `infra/`. The tracking files (`.rpi-tracking/`) are untracked and were not staged.

- **Migration 0006** is expand only and reversible (downgrade to 0005 tested). It needs no maintenance window and no backfill. It must be applied before the new API or tick image runs, because the planning statements now select `pacts.forfeit_text` and the new session columns. Hosted, the migrate job is David's to run. It was never applied anywhere but the local compose Postgres.
- **Behaviour change for existing code:** in production the pact service now asks the sessions whether a pact is live (`PlanningLiveSessions`), so a pause cannot be consented while a manual session is live (AC-2.4).
- **Hosted tick:** the check-in steps run only when the tick has `COTRAINING_DATABASE_URL` (`ct_jobs`). The hosted tick has no database login yet (W6 decision 14), so hosted sessions are not auto-approved or missed, and weeks do not close, until an `infra/` slice provides one.
- **Nothing is sent:** pushes are only queued in the outbox (D6).
- **For David:** W7 decision 12 (THREAT-MODEL T20 accepted for the manual loop). The settings proposals `reproof_limit` 1 and `dispute_reason_max_chars` 200. W7 decision 10's paused-pact rule.
- **Next gate:** `/rpi-review wp5-manual-checkin-api`, round 2. The review reads this log beside the plan. Rework 2 closed F-M1.
