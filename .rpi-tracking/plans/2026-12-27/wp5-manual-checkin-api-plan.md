<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp5-manual-checkin-api | agent: plan:wp5-manual-checkin-api -->
# Implementation Plan: wp5-manual-checkin-api (cotraining-D8 manual check-in, pre-gate mode of WP5)

**Research:** `.rpi-tracking/research/2026-12-27/wp5-manual-checkin-api-research.md`
**Date:** 2026-12-27
**Task kind:** new - STAGE-INPUT `taskKind: new`; research Start Gates: no check-in route, column or tick step exists (already-shipped NO, premise N/A)
Recurrence verdict: DOWN - tick steps that repeat a transition on a stale candidate: every check-in step's AC-X3 test replays a stale, already-handled candidate against the handler's re-read-under-lock refusal guard, and the negative control shows that guard is the one that holds

Repository: the external repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp5-manual-checkin-api`, branch `run/wp5-manual-checkin-api`, base `6b410b8`. Its `CLAUDE.md` holds the commands; the verification command `node scripts/check.mjs --full` comes from there and from the task. All paths below are relative to the worktree; `services/api/` paths name the Python package `cotraining` under `services/api/cotraining/` (the research writes `app/...` for `services/api/cotraining/app/...`).

Unattended run: nobody could be asked. Every choice the research left open is decided below on the research's recommendation, listed under Open Decisions with that recommendation, and repeated in the result's `assumptions`. The `Agent` tool is not available to this role: the plan was written in this context from the research and a direct read of the cited code.

## Overview

Add the manual check-in loop to the API: owner start/end and partner approve/dispute routes on `/v1/sessions/{session_id}`, five idempotent tick steps (auto-end, expire-dispute, mark-missed, auto-approve, week-close with streak and forfeit entries), revision 0006, the outbox pushes, settings keys, regenerated contracts and the W7 DECISIONS section.

## Objectives

### User Requirements

- A planned session (addressable by id from the planning API) is started and ended by hand by its owner and submitted with no photo (snap_count 0, no drawn moments, marked manual) — Source: task; cotraining-D8 (`delivery/cotraining/decisions/2026-12-21-1.md`)
- Only the partner may approve or dispute it, never the owner; each writes one event; a dispute needs a reason (AC-5.1) — Source: task; SPEC AC-5.1
- After `verify_timeout_hours` from the end a submitted session is approved automatically and marked auto (AC-5.3) — Source: task; SPEC AC-5.3
- A planned session with no start by 23:59 on its day becomes missed (AC-5.5, idempotent) — Source: task; SPEC AC-5.5
- Week close and the streak run on these verdicts using the landed domain functions: a week succeeds only if every member's verified count meets target; streak +1 or 0; one forfeit entry per member who missed (AC-5.7, AC-5.8) — Source: task; SPEC AC-5.7, AC-5.8
- Tick steps idempotent per AC-X3, one test each — Source: task; SPEC AC-X3
- Notifications (partner to verify, verdict) go to the landed outbox in the same transaction with a dedupe key; nothing is sent (D6) — Source: task
- A new alembic revision after the current head only if the schema changes, following the non-superuser admin pattern, with `services/api/tests/db/test_migration_admin.py`'s head pin moved — Source: task (the schema does change: research §Selected Approach 13)
- Regenerate `packages/contracts` for the new routes — Source: task
- Record in DECISIONS how the manual mode is marked so W13's `wp5-verify-reproof` can extend the same approve/dispute path to sessions with snaps — Source: task
- Rescue (AC-5.6) out of scope; do not edit `apps/` or `infra/`; synthetic data only, no secrets, no cloud call, no remote, no push, camera, media, realtime or network I/O — Source: task (Bounds, File ownership)
- `node scripts/check.mjs --full` exits 0 with the slice staged; negative controls for AC-5.1 and AC-X3, restored with `git checkout --` — Source: task (Verification)

### Derived Objectives

- `planned -> live` in one command and one event (`BecomeDue` then `Start` decided back to back, only the `session_started` event written), so a Start at slot time is never a beat late — Derived from: research §Selected Approach 3, Alternative A
- The week can always close: forgotten `live` sessions auto-end at `started_at + session_max_hours`, and a `disputed` session either re-proves once through the same `/start` route or expires at the day end — Derived from: research Open Decisions 1 and 2 (included in the recommended scope), AC-4.15
- The landed `LiveSessionProbe` answers truthfully now that live sessions exist, so a pause is never consented during a live manual session (AC-2.4) — Derived from: `cotraining/app/pact/commands.py:68-72` (`NoLiveSession`: "until sessions exist (W6, W8)") and composition.py:93-96; this slice makes `live` sessions exist
- The grant matrix (`adapters/db/grants.py`) and revision 0006 grant the same privileges — Derived from: research §Selected Approach 12; grants.py module docstring; `tests/db/test_grants.py`
- `reproof_limit` becomes a settings key, removing the "callers pass 1" stopgap — Derived from: research §Selected Approach 14; DECISIONS line 141; `domain/planned_session.py:515-528`

## Root Cause and Fix

N/A - new work (task kind `new`): there is no defect; the landed domain functions have no caller yet (research Start Gates).

## Context

### Files this plan touches

Added:

- `services/api/cotraining/domain/checkin.py` — add: pure helpers (mode and verdict-source values, the planned-to-due composite decision, tallies, terminal check)
- `services/api/cotraining/app/checkin/__init__.py` — add: package docstring
- `services/api/cotraining/app/checkin/model.py` — add: `CheckInCode` refusals of the tick
- `services/api/cotraining/app/checkin/commands.py` — add: `CheckInService` (start, end, approve, dispute), `session_state`, `PlanningLiveSessions`
- `services/api/cotraining/app/checkin/tick.py` — add: `CheckInTick` (five steps)
- `services/api/cotraining/http/checkin.py` — add: the four routes
- `services/api/alembic/versions/0006_checkin.py` — add: revision 0006
- `services/api/tests/domain/test_checkin.py` — add
- `services/api/tests/app/checkin_support.py` — add: `CheckInWorld` on `PlanningWorld`
- `services/api/tests/app/test_checkin_commands.py` — add
- `services/api/tests/app/test_checkin_tick.py` — add
- `services/api/tests/http/test_checkin_routes.py` — add
- `services/api/tests/db/test_checkin_migration.py` — add
- `services/api/tests/db/test_checkin_events.py` — add

Modified:

- `services/api/cotraining/settings.py` — modify: two keys
- `services/api/tests/test_settings.py` — modify: `EXPECTED` and the count 83 -> 85
- `services/api/cotraining/app/ports.py` — modify: record fields, `ForfeitEntryRecord`, `PlanningStore` methods, `PlanningPact.forfeit_text`
- `services/api/cotraining/adapters/db/planning.py` — modify: columns and statements
- `services/api/cotraining/adapters/db/grants.py` — modify: matrix and docstring
- `services/api/cotraining/app/planning/model.py` — modify: `SessionView`, `WeekView` fields
- `services/api/cotraining/app/planning/commands.py` — modify: `_session_view`, `_week_view` fill the new fields; module docstring
- `services/api/cotraining/app/planning/tick.py` — modify: `_lang`/`_partner_name` become public `recipient_lang`/`partner_name` (two call sites)
- `services/api/cotraining/http/planning.py` — modify: `SessionResponse`, `WeekResponse`, `session_response`, `week_response`, module docstring
- `services/api/cotraining/http/fields.py` — modify: `DisputeReason`
- `services/api/cotraining/http/__init__.py` — modify: include the check-in router
- `services/api/cotraining/composition.py` — modify: `Container.checkin`, `PlanningLiveSessions`, `build_checkin_tick`
- `services/api/cotraining/jobs/tick.py` — modify: run the check-in steps each beat
- `services/api/tests/fakes.py` — modify: `PlanningTables.forfeits`, new `InMemoryPlanningStore` methods
- `services/api/tests/http/conftest.py` — modify: `container_for` gets `checkin`
- `services/api/tests/http/test_session_membership.py` — modify: `SESSION_ROUTES` + 4
- `services/api/tests/test_tick.py` — modify: the check-in steps in the loop, `main` wiring
- `services/api/tests/test_composition.py` — modify: `build_checkin_tick` is `None` without a database (and any `Container(...)` construction gains `checkin`)
- `services/api/tests/db/test_migration_admin.py` — modify: head pin `0005` -> `0006` (:113, :138), docstring (:6), `0006-without-schema-create` in `STRIPPED`, `CHECKIN_TABLES` in the owner and drop loops
- `services/api/tests/db/test_identity_migration.py:203`, `test_migration.py:116`, `test_outbox_migration.py:90,131`, `test_pact_migration.py:126`, `test_planning_migration.py:97,219` — modify: head pin `0005` -> `0006`
- `services/api/AGENTS.md` — modify: app, jobs paragraphs, Planning paragraph's last sentence, new Check-in paragraph
- `docs/DECISIONS.md` — modify: new section `## W7 decisions (slice wp5-manual-checkin-api, 2026-12-27)` before `## David's decisions`
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — regenerated, never hand-edited

Read-only references:

- `services/api/cotraining/domain/planned_session.py`, `verdict.py`, `week_close.py`, `streak.py`, `pact_week.py`, `planning.py` (`week_bounds`), `planning_rules.py` (`day_close_at`), `push_copy.py`, `state_machine.py`
- `services/api/cotraining/app/events.py` (`run_command`, `NewEvent`, `JsonValue`), `app/outbox.py` (`enqueue_push`, `dedupe_key`), `app/pact/commands.py` (`NoLiveSession`, kept for tests)
- `services/api/alembic/versions/0005_planning.py` (pattern), `0001_domain_events.py:155-176` (admin role grants WITH SET, INHERIT)
- `services/api/tests/app/planning_support.py`, `tests/app/test_planning_tick.py` (`_state`), `tests/db/test_planning_events.py` (`PlanningRig`), `tests/db/support.py`, `tools/scan.py`, `tools/scan_allowlist.py`
- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`, `packages/contracts/AGENTS.md`, `docs/DECISIONS.md` W6 sections

### Standards to follow

- `CLAUDE.md` (worktree) — commands, D6 bounds, synthetic data (`user-synthetic-*`, `example.test`), no secrets, AC-X12 stops
- `services/api/AGENTS.md` — one `run_command` per command with exactly one event (AC-X2); a refusal raised inside the handler; projection writes only through `uow.<port>`; outbox only through `enqueue_push`; a new command adds a fake test and a database twin; every `{session_id}` route depends on `require_session_member` (AC-X7); request strings use a `cotraining.http.fields` type
- `tools/scan.py` — no clock or random under `domain/` (CR001-CR003, AC-X4); no numeric literal equal to a settings default outside `settings.py` (LIT001, AC-X1); 0 and 1 are allowed values
- Revision rules — expand only, frozen-history literals, no `cotraining` import (`tests/test_alembic_revisions.py`), the guarded `_SCHEMA_CREATE_GRANT`/`_REVOKE` around every `OWNER TO ct_owner`, `grants.py` edited in the same slice
- `packages/contracts/AGENTS.md` — regenerate with the one command, commit both generated files
- Worktree text is LF; tests that parse source text fold `\r\n` first

### External dependencies

- None new. Python 3.12 via `uv`, Node 22.13+, Docker Compose for `--full` (CLAUDE.md). No vendor behaviour, no network.

## Adjacent Code

- `services/api/cotraining/app/pact/commands.py:68-72, 366-368` — `NoLiveSession` and `consent_pause` read whether a pact is live. Changes in composition only: production wires `PlanningLiveSessions` (live sessions now exist, AC-2.4); `NoLiveSession` stays for the HTTP test container.
- `services/api/cotraining/app/planning/commands.py` `_locked_session`, `request_reschedule`, `respond_reschedule` — read `planned_sessions.status`; unchanged: they already refuse anything not `planned` (`session_not_planned`), so a started session cannot be moved.
- `services/api/cotraining/app/planning/tick.py` `_lock`/`_auto_plan` — write `pact_weeks.status` through `set_week_status`; unchanged apart from the helper rename. Week close uses a new `close_week` store method, so `set_week_status`'s `locked_at` write is never reused for a close.
- `services/api/cotraining/adapters/db/planning.py` `_PACT`/`_ACTIVE` — gain `forfeit_text`, which both `ct_api` (table SELECT) and `ct_jobs` (new column grant in 0006) must read; the planning tick runs these statements as `ct_jobs`, so the grant is required, not optional.
- `services/api/cotraining/domain/verdict.py`, `week_close.py`, `streak.py` — called, never edited: they already treat a zero-snap manual session like any other (their docstrings).
- `services/api/alembic/versions/0005_planning.py` — frozen history; its docstring's "W7's" notes stay as written.
- `apps/mobile` — does not reference `SessionResponse`/`WeekResponse` (grep), and every added response field is additive, so mobile typecheck is unaffected; not edited.

## Simplest Version Considered

The smallest change meeting the task: three member commands (start from `due`, end, approve/dispute) plus two tick steps (auto-approve, mark-missed) and a week-close step. That version stalls a pact's week forever when an owner forgets to end a session (a `live` session is never terminal and `(LIVE, MARK_MISSED)` is refused) or when a dispute is never re-proven, and it needs a separate `planned -> due` step that lags a user's Start by up to one beat. This plan adds: the composite `planned -> due -> live` decision (no lag, one event), an auto-end step and an expire-dispute step with re-proof through the same `/start` route (research Open Decisions 1 and 2), and the real live-session probe (AC-2.4). Each addition is either a correctness requirement of week close or one small adapter for an already-declared port.

## Implementation Checklist

### [ ] Phase 0: Install

<!-- parallelizable: false -->

- [ ] Step 0.1: Install the toolchain in the fresh worktree, from its root
  - Why: task ("The worktree is fresh: install what CLAUDE.md says"); CLAUDE.md Commands
  - Success: both commands exit 0
  - Validation: `uv sync --project services/api` and `npm ci`
- [ ] Step 0.2: Record the baseline
  - Why: a red after the change must be attributable (characterisation before change, rule 2)
  - Success: `node scripts/check.mjs` result on the untouched tree is written into the changes log (exit code and failing step, if any)
  - Validation: `node scripts/check.mjs`

### [ ] Phase 1: Settings, domain helpers and ports

<!-- parallelizable: false -->

- [ ] Step 1.1: Add two settings keys under a new comment block `# --- Check-in (W7, wp5-manual-checkin-api): see docs/DECISIONS.md W7 (wp5); proposals ---` after the planning keys in `services/api/cotraining/settings.py:152-155`: `reproof_limit: int = 1  # AC-4.15: re-proofs a disputed session gets (W7 decision 9)` and `dispute_reason_max_chars: int = 200  # W7 decision 9: a dispute reason's length cap (proposal)`
  - Why: research §Selected Approach 14; DECISIONS line 141
  - Success: `Settings().reproof_limit == 1`, `Settings().dispute_reason_max_chars == 200`
  - Validation: `uv run --directory services/api pytest tests/test_settings.py` (after Step 1.2)
- [ ] Step 1.2: In `services/api/tests/test_settings.py` add both keys to `EXPECTED` under `# Check-in (W7, wp5-manual-checkin-api)` and change the count comment and assertion to `+ 2 check-in keys` / `85`
  - Why: research §Selected Approach 14; test_settings.py:118
  - Success: the settings tests pass
  - Validation: `uv run --directory services/api pytest tests/test_settings.py`
- [ ] Step 1.3: Create `services/api/cotraining/domain/checkin.py` (pure: no clock, no random, no I/O, no literal equal to a settings default), with:
  - `class CheckInMode(StrEnum): MANUAL = "manual"` (W13 adds its own value) and `class VerdictSource(StrEnum): PARTNER = "partner"; AUTO = "auto"`;
  - `decide_now(state: PlannedSessionState, command: SessionCommand, settings: Settings, *, reproof_limit: int) -> SessionDecision`: when `state.status is SessionStatus.PLANNED` and `command.kind` is `START` or `MARK_MISSED`, first `planned_session.decide(state, BecomeDue(at=command.at), ...)`; a refusal is returned as is (a Start before the slot is `too_early`); otherwise decide `command` on the due state and return that decision (its state and only its own events). Every other case is a plain `planned_session.decide`;
  - `member_tallies(targets: Mapping[str, int], verified_by_member: Mapping[str, int]) -> tuple[MemberTally, ...]` (ordered by member id, `rescued=0`);
  - `all_terminal(statuses: Iterable[SessionStatus]) -> bool` over `planned_session.TERMINAL`;
  - module docstring: the manual mode is a value of `check_in_mode`; nothing here or in `verdict`/`week_close` reads the mode or a snap count (cotraining-D8, W13)
  - Why: research §Selected Approach 1, 3, 4, 9
  - Success: module imports; `python -m tools.scan` reports nothing for it
  - Validation: `uv run --directory services/api python -m tools.scan`
- [ ] Step 1.4: Add `services/api/tests/domain/test_checkin.py`: a `planned` session started at `due_at` goes to `live` with exactly one `SessionStarted` event; started one second before `due_at` is refused `too_early`; `MarkMissed` at `day_ends_at` on a `planned` state gives `missed`/`day_ended` with one event; on a `live` state it is refused `live_session`; `member_tallies` and `all_terminal` cases (a `disputed` or `submitted` status is not terminal)
  - Why: research §Selected Approach 3, 8; AC-5.5
  - Success: the tests pass
  - Validation: `uv run --directory services/api pytest tests/domain/test_checkin.py`
- [ ] Step 1.5: Extend `services/api/cotraining/app/ports.py`:
  - `PlannedSessionRecord` gains, all defaulted so existing constructors stay valid: `started_at: datetime | None = None`, `ended_at`, `missed_at`, `missed_reason: str | None = None`, `reproof_count: int = 0`, `check_in_mode: str | None = None`, `snap_count: int = 0`, `verdict_source: str | None = None`, `verified_by: UUID | None = None`, `verified_at: datetime | None = None`, `dispute_reason: str | None = None`, `disputed_at: datetime | None = None`;
  - `PactWeekRecord` gains `closed_at: datetime | None = None`, `streak_after: int | None = None`;
  - `PlanningPact` gains `forfeit_text: str | None = None` (last field, defaulted);
  - new `ForfeitEntryRecord(id, pact_id, pact_week_id, user_id, creditor_id: UUID | None, forfeit_text: str | None, created_at)`;
  - `PlanningStore` gains: `update_session_progress(session: PlannedSessionRecord) -> None` (writes the status and the twelve check-in columns by id); `open_sessions(statuses: Sequence[str]) -> Sequence[PlannedSessionRecord]` (sessions in those statuses of `locked` weeks of `active` pacts, by start then id); `locked_weeks() -> Sequence[PactWeekRecord]` (`locked` weeks of `active` pacts, by week start then id); `pact_weeks(pact_id) -> Sequence[PactWeekRecord]` (by week start); `close_week(week_id, status, closed_at, streak_after) -> None`; `insert_forfeit(entry: ForfeitEntryRecord) -> None`; `forfeits(week_id) -> Sequence[ForfeitEntryRecord]`; `has_live_session(pact_id) -> bool`
  - Why: research §Selected Approach 1, 4, 9, 10, 12; Derived Objective (live probe)
  - Success: `mypy` passes once Phase 2 implements both stores
  - Validation: `uv run --directory services/api mypy` (after Phase 2)

### [ ] Phase 2: Revision 0006, grants and the SQL and fake stores

<!-- parallelizable: false -->

- [ ] Step 2.1: Create `services/api/alembic/versions/0006_checkin.py` (`revision "0006"`, `down_revision "0005"`, literals only, no `cotraining` import), docstring in 0005's shape. Upgrade:
  - `ALTER TABLE planned_sessions ADD COLUMN` `started_at timestamptz NULL`, `ended_at timestamptz NULL`, `missed_at timestamptz NULL`, `missed_reason text NULL`, `reproof_count integer NOT NULL DEFAULT 0`, `check_in_mode text NULL`, `snap_count integer NOT NULL DEFAULT 0`, `verdict_source text NULL`, `verified_by uuid NULL REFERENCES users (id)`, `verified_at timestamptz NULL`, `dispute_reason text NULL`, `disputed_at timestamptz NULL`; constraints `ck_planned_sessions_mode CHECK (check_in_mode IN ('manual'))`, `ck_planned_sessions_counts CHECK (snap_count >= 0 AND reproof_count >= 0)`, `ck_planned_sessions_missed_reason CHECK (missed_reason IN ('below_minimum', 'day_ended', 'disputed_again', 'dispute_expired'))`, `ck_planned_sessions_verdict CHECK (verdict_source IN ('partner', 'auto') AND ((verdict_source IS NULL) = (verified_at IS NULL)) AND (verified_by IS NULL OR verdict_source = 'partner'))` written NULL-safe (`verdict_source IS NULL OR verdict_source IN (...)`), `ck_planned_sessions_missed CHECK ((missed_at IS NULL) = (missed_reason IS NULL))`;
  - `ALTER TABLE pact_weeks ADD COLUMN closed_at timestamptz NULL, ADD COLUMN streak_after integer NULL`, `ck_pact_weeks_closed CHECK ((status IN ('succeeded', 'failed')) = (closed_at IS NOT NULL) AND (closed_at IS NULL) = (streak_after IS NULL) AND (streak_after IS NULL OR streak_after >= 0))` (existing rows are `planning`/`locked` with NULLs, so it holds);
  - `CREATE TABLE forfeit_entries (id uuid PRIMARY KEY, pact_id uuid NOT NULL REFERENCES pacts (id), pact_week_id uuid NOT NULL REFERENCES pact_weeks (id), user_id uuid NOT NULL REFERENCES users (id), creditor_id uuid NULL REFERENCES users (id), forfeit_text text NULL, created_at timestamptz NOT NULL, CONSTRAINT uq_forfeit_entries_week_member UNIQUE (pact_week_id, user_id))`;
  - `_SCHEMA_CREATE_GRANT`, `ALTER TABLE forfeit_entries OWNER TO ct_owner`, `REVOKE ALL ON forfeit_entries FROM PUBLIC`, `_SCHEMA_CREATE_REVOKE` (literals copied from 0005:160-185; the column additions need no owner change: the admin holds `ct_owner` WITH INHERIT from 0001:155-176);
  - grants: `GRANT UPDATE (check_in_mode, disputed_at, dispute_reason, ended_at, missed_at, missed_reason, reproof_count, snap_count, started_at, status, verdict_source, verified_at, verified_by) ON planned_sessions TO ct_api` and the same `TO ct_jobs`; `GRANT UPDATE (closed_at, streak_after) ON pact_weeks TO ct_jobs`; `GRANT SELECT (forfeit_text) ON pacts TO ct_jobs`; `GRANT SELECT, INSERT ON forfeit_entries TO ct_jobs`; `ct_readonly`: `GRANT SELECT (` the eleven new session columns except `dispute_reason` `) ON planned_sessions`, `GRANT SELECT (closed_at, streak_after) ON pact_weeks`, `GRANT SELECT (created_at, creditor_id, id, pact_id, pact_week_id, user_id) ON forfeit_entries`.
  - Downgrade: revoke the column grants on `planned_sessions`, `pact_weeks` and `pacts` (and readonly's), `DROP TABLE IF EXISTS forfeit_entries`, drop the constraints and the added columns, leaving 0005's schema.
  - Why: research §Selected Approach 4, 9, 12, 13; task (non-superuser admin pattern)
  - Success: `upgrade head` and `downgrade 0005` run on a fresh database
  - Validation: `uv run --directory services/api pytest tests/db/test_checkin_migration.py tests/db/test_migration_admin.py` (after Steps 2.3, 2.6)
- [ ] Step 2.2: Update `services/api/cotraining/adapters/db/grants.py`: `planned_sessions` API `_api(update={...existing, +13 columns}, delete=True)`, JOBS `_api(update={the 13 columns})`, READONLY + 11 columns; `pact_weeks` JOBS `update={"status", "locked_at", "closed_at", "streak_after"}`, READONLY + `closed_at`, `streak_after`; `pacts` JOBS SELECT + `forfeit_text`; new `"forfeit_entries": {JOBS: _api(), READONLY: _readonly("id", "pact_id", "pact_week_id", "user_id", "creditor_id", "created_at")}`; one docstring sentence for revision 0006
  - Why: research §Selected Approach 12; grants.py docstring ("a migration that adds a table adds its entry here in the same slice")
  - Success: the catalog equals the matrix after `upgrade head`
  - Validation: `uv run --directory services/api pytest tests/db/test_grants.py`
- [ ] Step 2.3: Move the head pins `"0005"` -> `"0006"` in `tests/db/test_identity_migration.py:203`, `test_migration.py:116`, `test_outbox_migration.py:90,131`, `test_pact_migration.py:126`, `test_planning_migration.py:97,219`, `test_migration_admin.py:113,138`; in `test_migration_admin.py` add `CHECKIN_TABLES = ("forfeit_entries",)` to the owner and drop loops, extend the docstring (:6, "revisions 0001 to 0006 ... 0006 W7's check-in"), and add `pytest.param("0006_checkin.py", "    op.execute(_SCHEMA_CREATE_GRANT)\n", "permission denied for schema public", id="0006-without-schema-create")` to `STRIPPED`
  - Why: task ("with services/api/tests/db/test_migration_admin.py's head pin moved"); research §Selected Approach 13
  - Success: the migration suites pass; the new stripped case fails its upgrade as asserted
  - Validation: `uv run --directory services/api pytest tests/db -k migration`
- [ ] Step 2.4: Add `services/api/tests/db/test_checkin_migration.py`: after `upgrade` `forfeit_entries` is owned by `ct_owner`; the new columns default (`snap_count` 0, `reproof_count` 0) on a 0005-era row; `uq_forfeit_entries_week_member` refuses a second row; `ck_pact_weeks_closed` refuses `succeeded` without `closed_at`; `ct_readonly` gets `INSUFFICIENT_PRIVILEGE` on `planned_sessions.dispute_reason` and `forfeit_entries.forfeit_text`; `downgrade 0005` drops the table and columns and leaves 0005's rows, and `upgrade` again reaches `0006`
  - Why: research §Selected Approach 13; pattern `tests/db/test_planning_migration.py`
  - Success: the tests pass
  - Validation: `uv run --directory services/api pytest tests/db/test_checkin_migration.py`
- [ ] Step 2.5: Implement the new `PlanningStore` methods and columns in `services/api/cotraining/adapters/db/planning.py`: `_SESSION_COLUMNS` + the twelve columns (insert keeps working through the defaults); `_session` and `_week` map them; `_WEEK_COLUMNS` + `closed_at, streak_after`; `_PACT`/`_ACTIVE` select `forfeit_text`; statements `_UPDATE_SESSION_PROGRESS` (`UPDATE planned_sessions SET status = :status, started_at = ..., ... WHERE id = :id`), `_OPEN_SESSIONS` (join `pact_weeks` and `pacts`, `w.status = 'locked' AND p.status = 'active' AND s.status = ANY(:statuses)`), `_LOCKED_WEEKS`, `_PACT_WEEKS`, `_CLOSE_WEEK` (`SET status, closed_at, streak_after`), `_INSERT_FORFEIT`, `_FORFEITS`, `_HAS_LIVE` (`SELECT EXISTS (... s.status = 'live' AND w.pact_id = :pact_id)`), all bound parameters with types as the file does; module docstring sentence for 0006
  - Why: research §Selected Approach 1, 9, 12; adapter pattern of the same file
  - Success: `mypy` passes; Step 4.6's database twin passes
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 2.6: Mirror them in `services/api/tests/fakes.py`: `PlanningTables.forfeits: dict[tuple[uuid.UUID, uuid.UUID], ForfeitEntryRecord]` (key `(pact_week_id, user_id)`, a duplicate raises `ConstraintViolation`), `InMemoryPlanningStore` methods with the same filters and orders, `_planning_pact` fills `forfeit_text` from the pact record
  - Why: AGENTS.md convention (each command has a fake test); research Evidence `tests/fakes.py:306-420`
  - Success: `mypy` passes over `tests/`
  - Validation: `uv run --directory services/api mypy`

### [ ] Phase 3: Views, the check-in service, the tick steps and wiring

<!-- parallelizable: false -->

- [ ] Step 3.1: Extend `SessionView` (`services/api/cotraining/app/planning/model.py`) with `started_at`, `ended_at`, `check_in_mode`, `snap_count`, `verdict_source`, `verified_at`, `missed_reason`, `dispute_reason`, `reproof_count`, and `WeekView` with `closed_at` and `streak` (`int | None`); fill them in `_session_view` and `_week_view` (`services/api/cotraining/app/planning/commands.py:127-215`; a week without a row has `None`). Both members see `dispute_reason` (visibility rules unchanged). Update the commands module docstring's last-paragraph note to point at `cotraining.app.checkin`
  - Why: research §Selected Approach 15, Open Decisions 6 and 7
  - Success: existing planning tests still pass
  - Validation: `uv run --directory services/api pytest tests/app/test_planning_commands.py tests/http/test_planning_routes.py`
- [ ] Step 3.2: In `services/api/cotraining/app/planning/tick.py` rename `_lang` -> `recipient_lang` and `_partner_name` -> `partner_name` (definitions and the two call sites in `_lock`), so the check-in push uses the same fallback (W6 decision 10)
  - Why: research §Selected Approach 11 (`PARTNER_FALLBACK`); no duplicated copy logic
  - Success: `test_planning_tick.py` passes unchanged
  - Validation: `uv run --directory services/api pytest tests/app/test_planning_tick.py`
- [ ] Step 3.3: Create `services/api/cotraining/app/checkin/__init__.py` (docstring) and `model.py` with `class CheckInCode(enum.StrEnum)`: `SESSIONS_OPEN = "sessions_open"` (week close: a session is not terminal), `EARLIER_WEEK_OPEN = "earlier_week_open"` (week close: an earlier week is still `locked`), `NOT_DUE = "not_due"` (tick: nothing to do for this candidate yet). Refusals reuse `PlanningConflict`/`PlanningNotFound` from `cotraining.app.planning.model`, so the HTTP mapping is W6's
  - Why: research §Selected Approach 2, 6
  - Success: module imports
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 3.4: Create `services/api/cotraining/app/checkin/commands.py`:
  - `session_state(record, pact) -> PlannedSessionState`: `owner_id`/`partner_id` as strings (the partner is the other current member; `""` when there is none), `due_at = record.slot_start_at`, `day_ends_at = day_close_at(record.scheduled_day, zone(pact))`, the progress fields from the record (`missed_reason` as `SessionMissedReason` or `None`);
  - `apply_state(record, state, **extra) -> PlannedSessionRecord` (`dataclasses.replace` with the state's status, `started_at`, `ended_at`, `missed_at`, `missed_reason`, `reproof_count` and the extra columns);
  - `checkin_event(kind, pact_id, actor_id, session, **payload)` on top of `planning_event`: payload carries `session_id`, `mode` and instants, never the label, tags or the dispute text;
  - `CheckInService(uow_factory, clock, ids, settings, planning: PlanningService)` with `start`, `end`, `approve`, `dispute(user_id, session_id, reason)`. Each is one `run_command`: `_locked_session` pattern (visible session, `lock_week`, re-read; `commands.py:365-380`), the pact must be `active` (`pact_not_active`), the week `locked` (`week_not_locked`); `start`/`end` require the caller to be the owner (`not_session_owner`); approve/dispute pass the caller as `actor_id` to the domain, which alone refuses the owner (`owner_cannot_verify`) and a non-partner; decide with `decide_now(..., reproof_limit=settings.reproof_limit)`; a `Refused` raises `PlanningConflict(decision.reason.value)` — that single check is the AC-5.1 guard. `start` passes `Start(consent=True, at=now)` and on success sets `check_in_mode = CheckInMode.MANUAL`, `snap_count = 0`; from `disputed` it is the re-proof. `end` uses `End(at=min(now, started_at + session_max_hours))`. `approve` sets `verdict_source = partner`, `verified_by`, `verified_at = now`; `dispute` stores `dispute_reason` (stripped) and `disputed_at`. One event each: `session_started` (`reproof` bool), `session_submitted` or `session_missed` (`below_minimum`), `session_verified` (`by`, `source`), `session_disputed` or `session_missed` (`disputed_again`). Each returns `await planning.session(user_id, session_id)`;
  - pushes in the same handler through `enqueue_push` (variant 0, `QuietPolicy.hold`, `due_at=now`, name by `partner_name`, language by `recipient_lang`): on submit `Trigger.session_finished` to the partner (Open Decision 3), on approve `proof_approved` to the owner, on dispute (both outcomes) `proof_disputed` to the owner; entity id = session id, so the key is `<trigger>:<session_id>:<recipient_id>`;
  - `PlanningLiveSessions(uow_factory)`: `is_live(pact_id)` opens a unit and returns `uow.planning.has_live_session(pact_id)`
  - Why: research §Selected Approach 2-7, 11; AC-5.1; AC-2.4 (derived)
  - Success: Step 3.8's tests pass
  - Validation: `uv run --directory services/api pytest tests/app/test_checkin_commands.py`
- [ ] Step 3.5: Create `services/api/cotraining/app/checkin/tick.py` with `CheckInTick(uow_factory, clock, ids, settings)`. Each step lists candidates in a read unit, then runs one `run_command` per candidate through a public per-candidate method that re-reads under `lock_week` and raises `PlanningConflict` when nothing is left (`_attempt` pattern, planning/tick.py:127-143). The handler's only idempotency guard is `if isinstance(decision, Refused): raise PlanningConflict(decision.reason.value)`; it writes `apply_state(record, decision.state, ...)` and an event built from the command and record (not from `decision.events`), so removing that guard makes a stale replay write a second event:
  - `end_overdue()` / `end_session(id)`: `live`, `now >= started_at + session_max_hours`; `End(at=started_at + session_max_hours)`; event `session_submitted` (`auto_ended: true`) or `session_missed`; push `session_finished` to the partner on submit;
  - `expire_disputes()` / `expire_dispute(id)`: `disputed`, `now >= day_close_at(scheduled_day)`; `ExpireDispute(at=now)`; event `session_missed` (`dispute_expired`);
  - `mark_missed()` / `mark_missed_session(id)`: `planned`/`due`, `now >= day_close_at`; `decide_now(MarkMissed(at=now))`; event `session_missed` (`day_ended`); no push (Out of Scope: rescue offer);
  - `auto_approve()` / `auto_approve_session(id)`: `submitted` with `verdict_due`; `auto_verdict(..., reproof_limit=settings.reproof_limit)`; `verdict_source = auto`, `verified_by = None`, `verified_at = now`; event `session_verified` (`by: null`, `source: "auto"`); no push (Open Decision 4);
  - `close_weeks()` / `close_week(week_id)`: `locked_weeks()` with `now >= week_bounds(week_start, tz)[1]`; the handler locks the week, refuses `sessions_open` unless `all_terminal`, `earlier_week_open` if an earlier week of the pact is `locked`, builds tallies from `week_plans.target` and the count of `verified` sessions per current member, calls `close_week(state, tallies, now=now, week_end_at=..., rescue_deadlines=(), settings=...)`, writes `store.close_week(id, status, now, next_streak(previous streak_after or 0, outcome))` and one `insert_forfeit` per `members_short` (creditor = the other current member, `forfeit_text` = `pact.forfeit_text`); event `week_closed` (`week_id`, `week_start`, `outcome`, `streak`, `short` member ids, no forfeit text); no push;
  - no aggregate method: `jobs/tick.py` calls the five steps in this order: end, expire, missed, auto-approve, close
  - Why: research §Selected Approach 6-10, Open Decisions 1, 2, 4, 5; AC-5.3, AC-5.5, AC-5.7, AC-5.8, AC-X3
  - Success: Step 3.9's tests pass
  - Validation: `uv run --directory services/api pytest tests/app/test_checkin_tick.py`
- [ ] Step 3.6: Wire `services/api/cotraining/composition.py`: `Container` gains `checkin: CheckInService`; `build_container` builds it on the same engine, clock, ids, with `planning=planning`, and passes `live_sessions=PlanningLiveSessions(lambda: SqlUnitOfWork(engine))` to `PactService` (replacing `NoLiveSession()` and its comment); add `build_checkin_tick(settings) -> CheckInTick | None`, `None` without `COTRAINING_DATABASE_URL`, as `build_planning_tick` does. In `services/api/cotraining/jobs/tick.py` add `checkin: CheckInTick | None = None` (keyword) to `beat_loop` and `run_tick`, a `_check_in(checkin, log)` that runs the five steps (a failed step logs `tick: check-in failed: <Class>` and the others still run; success logs `tick: check-in ended=.. expired=.. missed=.. approved=.. closed=..`), run after `_plan` and before `_drain`; idle only when drainer, planner and checkin are all `None`; `main` passes `checkin=build_checkin_tick(DEFAULTS)`; module docstring paragraph for W7
  - Why: research §Selected Approach 1; jobs/tick.py:34-47; composition.py:130-147
  - Success: `tests/test_tick.py` and `tests/test_composition.py` pass after Step 3.10
  - Validation: `uv run --directory services/api pytest tests/test_tick.py tests/test_composition.py`
- [ ] Step 3.7: Add `services/api/tests/app/checkin_support.py`: `CheckInWorld(PlanningWorld)` adding `checkin` (`CheckInService`) and `checkin_tick` (`CheckInTick`), and helpers `locked_week(world, pair)` (reusing `planning_support.locked`), `first_session(world, user)`, `state(world)` (deep copies of the planning and outbox tables plus the event count, as `test_planning_tick.py:44-49`)
  - Why: pattern `tests/app/planning_support.py`
  - Success: imported by Steps 3.8, 3.9, 3.11
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 3.8: Add `services/api/tests/app/test_checkin_commands.py` (fakes): start at slot time gives `live`, `check_in_mode == "manual"`, `snap_count == 0`, one `session_started`; start before the slot is 409 `too_early`; start by the partner is `not_session_owner`; start on a `planning` week is 404 for the partner and `week_not_locked` for the owner; end after `session_min_minutes` is `submitted` with one event and one `session_finished` row for the partner with key `session_finished:<session>:<partner>`; end below the minimum is `missed`/`below_minimum`; end later than `session_max_hours` stores `ended_at = started_at + session_max_hours`; **AC-5.1**: the owner's approve and dispute are 409 `owner_cannot_verify` with no event, no row change and no outbox row; the partner's approve writes exactly one `session_verified` (`by` = partner, `verdict_source == "partner"`) and one `proof_approved`; a dispute with `""` or `"   "` is `reason_required`; a dispute with a reason writes exactly one `session_disputed` whose payload has no reason text, stores the text, and one `proof_disputed`; a re-proof start from `disputed` is `live` with `reproof_count == 1`; a second dispute is `missed`/`disputed_again`; approve after `ended_at + verify_timeout_hours` is `window_closed`; `PlanningLiveSessions.is_live` is true while a session is `live` and false after it ends
  - Why: AC-5.1, AC-4.15, AC-X2; research §Selected Approach 2-5, 11
  - Success: the tests pass
  - Validation: `uv run --directory services/api pytest tests/app/test_checkin_commands.py`
- [ ] Step 3.9: Add `services/api/tests/app/test_checkin_tick.py` (fakes). One AC-X3 test per step, each of the same shape: reach the step's precondition, run the step (count 1), take `state(world)`, run the step again (count 0) and call the per-candidate method once more with the same id (the stale-candidate replay: returns `False`), then assert `state(world)` equals the snapshot (tables, outbox, event count): `test_end_overdue_is_idempotent`, `test_expire_disputes_is_idempotent`, `test_mark_missed_is_idempotent`, `test_auto_approve_is_idempotent`, `test_close_weeks_is_idempotent`. Behaviour tests: auto-approve does nothing at `ended_at + verify_timeout_hours - 1s` and approves at the boundary, `verdict_source == "auto"`, `verified_by is None`, payload `by` null, no outbox row (AC-5.3); mark-missed leaves a `live` session `live` at the day end and marks a `planned` one `missed`/`day_ended` at the next local midnight in the pact zone, not before (AC-5.5); a week does not close while a session is `submitted` (`sessions_open`), before its local week end, or while an earlier week is `locked`; a week where both members meet target closes `succeeded` with `streak_after` previous+1 and no forfeit; a week where one member is short closes `failed`, `streak_after == 0`, exactly one forfeit entry for that member with the pact's forfeit text and the partner as creditor (AC-5.7, AC-5.8); `fold_streak` over the closed weeks' outcomes equals the last `streak_after` (research §Selected Approach 10); paused pacts are skipped (Open Decision 5)
  - Why: AC-X3 (one test each), AC-5.3, AC-5.5, AC-5.7, AC-5.8
  - Success: the tests pass
  - Validation: `uv run --directory services/api pytest tests/app/test_checkin_tick.py`
- [ ] Step 3.10: Update `services/api/tests/test_tick.py`: a `_CheckIn` fake whose five steps record calls; each beat runs them after the planner and before the drain; a failed check-in step logs only the class name and the others still run; `main` wires `(None, None)` and `checkin=None` without a database (the `fake_run_tick` signature gains `checkin` keyword); `run_tick` with only a check-in tick runs the beat loop. Update `services/api/tests/test_composition.py`: `build_checkin_tick()` is `None` without `COTRAINING_DATABASE_URL`, and any `Container(...)` built in the file gains `checkin`
  - Why: research §Selected Approach 1; tests/test_tick.py:60-262
  - Success: both files pass
  - Validation: `uv run --directory services/api pytest tests/test_tick.py tests/test_composition.py`

### [ ] Phase 4: HTTP routes, database twin and contracts

<!-- parallelizable: false -->

- [ ] Step 4.1: Add `DisputeReason = Annotated[str, Field(max_length=DEFAULTS.dispute_reason_max_chars)]` to `services/api/cotraining/http/fields.py` (no `min_length`, so a blank reason reaches the domain's `reason_required` 409)
  - Why: AGENTS.md Request caps; research §Selected Approach 14; AC-5.1 (a dispute needs a reason)
  - Success: a 201-character reason is 422; `""` reaches the handler
  - Validation: `uv run --directory services/api pytest tests/http/test_checkin_routes.py` (after Step 4.3)
- [ ] Step 4.2: Create `services/api/cotraining/http/checkin.py`: router `prefix="/v1"`, `tags=["checkin"]`, `dependencies=[Depends(current_user)]`, 401/503 responses as `http/planning.py:40-56`; `POST /sessions/{session_id}/start` (`startSession`), `/end` (`endSession`), `/approve` (`approveSession`), `/dispute` (`disputeSession`, body `DisputeBody(reason: DisputeReason)`, `extra="forbid"` as the planning bodies do), each with `dependencies=[Depends(require_session_member)]`, `response_model=SessionResponse`, 404 on `PlanningNotFound`, 409 with the code on `PlanningConflict`, returning `session_response(view)`. Include it in `services/api/cotraining/http/__init__.py` after the planning router. Add the new fields to `SessionResponse`/`WeekResponse` and their builders in `services/api/cotraining/http/planning.py` and replace its docstring's "whose start and end routes are W7's: none is here" with a pointer to `cotraining.http.checkin`
  - Why: research §Selected Approach 2, 15; AC-X7, AC-X8
  - Success: the schema lists the four operations with `bearerAuth`
  - Validation: `uv run --directory services/api pytest tests/test_openapi_auth.py`
- [ ] Step 4.3: `services/api/tests/http/conftest.py` `container_for` gains `checkin=_checkin(world)` (the world's `CheckInService`, else one on its fakes with `planning=_planning(world)`); `services/api/tests/http/test_session_membership.py` `SESSION_ROUTES` gains the four routes; add `services/api/tests/http/test_checkin_routes.py`: owner start/end 200 with `status`, `check_in_mode`, `snap_count` in the body; owner approve 409 `owner_cannot_verify`; partner approve 200 `verified`; partner dispute without `reason` 422, with `""` 409 `reason_required`, with a reason 200 `disputed` and `dispute_reason` visible to both members; an outsider gets the 404 body on all four (also covered by the enumeration test)
  - Why: AC-5.1, AC-X7; research §Selected Approach 2
  - Success: the tests pass
  - Validation: `uv run --directory services/api pytest tests/http`
- [ ] Step 4.4: Add `services/api/tests/db/test_checkin_events.py` (database twin on `PlanningRig` from `tests/db/test_planning_events.py`): as `ct_api` each member command (start, end, approve, dispute) writes exactly one `domain_events` row and its projection change in the same transaction, a refusal (owner approve) writes nothing; as `ct_jobs` each of the five steps runs twice with the second run changing no row and adding no event, and the outbox `session_finished` insert from auto-end is deduplicated by its key; `has_live_session` as `ct_api`
  - Why: AGENTS.md (each new command adds a database twin); AC-X2, AC-X3; research §Selected Approach 12 (the grants are exercised by the roles that use them)
  - Success: the tests pass against the compose Postgres
  - Validation: `uv run --directory services/api pytest tests/db/test_checkin_events.py tests/db/test_grants.py`
- [ ] Step 4.5: Regenerate the contract
  - Why: task; AC-X6; packages/contracts/AGENTS.md
  - Success: `openapi.json` and `src/schema.d.ts` contain `startSession`, `endSession`, `approveSession`, `disputeSession` and the new `SessionResponse`/`WeekResponse` fields; the stale check passes
  - Validation: `npm run generate -w @cotraining/contracts` then `npm run check -w @cotraining/contracts`

### [ ] Phase 5: Docs

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `## W7 decisions (slice wp5-manual-checkin-api, 2026-12-27)` to `docs/DECISIONS.md` before `## David's decisions`, in the W6 sections' style ("Taken unattended on the plan's recommendation; David may override any of them"). Numbered items: (1) how manual is marked: `planned_sessions.check_in_mode = 'manual'` set at the first Start with `snap_count = 0`; approve, dispute, auto-approve and week close never read the mode or the snap count, so W13's `wp5-verify-reproof` adds its own `check_in_mode` value (widening `ck_planned_sessions_mode` in its revision), fills `snap_count` and a `missed_count`, and reuses the same four routes and the same `CheckInService` approve/dispute path; event payloads carry `mode`; (2) revision 0006 (columns, `forfeit_entries`, constraints, grants, the guarded schema CREATE grant around the one owner change); (3) `planned -> due -> live` in one command and one `session_started` event, no `session_became_due` event before W16; (4) the manual Start passes camera consent `true` (no camera); (5) auto-end at `started_at + session_max_hours` and the owner's end capped there; (6) re-proof through `/start`, expire-dispute at the day end (AC-4.15); (7) the day end is `day_close_at` (next local midnight), AC-5.5's "23:59"; (8) pushes: `session_finished` to the partner at submit, `proof_approved`/`proof_disputed` to the owner, none for auto-approval, a miss or a week close; one `session_finished` per session (dedupe); (9) settings `reproof_limit` 1 and `dispute_reason_max_chars` 200, `tests/test_settings.py` counts 85; (10) week close: active pacts only, at the local week end once every session is terminal and no earlier week is open, `rescue_deadlines=()` until the rescue slice; streak stored as `pact_weeks.streak_after`, replayable by `fold_streak`; one forfeit entry per short member with the pact's forfeit text copied (AC-5.8; AC-6.4's "one per failed week" read as one per member and week); (11) dispute text visible to both members, never to `ct_readonly`, never in a payload; (12) THREAT-MODEL T20 accepted for the manual loop: every auto-approved manual session passes with nothing proven, acceptable while testers are David and synthetic accounts (D8); (13) the live-session probe now reads `planned_sessions` (AC-2.4)
  - Why: task ("Record in DECISIONS how the manual mode is marked ..."); research §Selected Approach 3-14, Evidence T20
  - Success: the section exists with item 1 naming `check_in_mode`, `snap_count` and W13
  - Validation: `grep -n "W7 decisions (slice wp5-manual-checkin-api, 2026-12-27)" docs/DECISIONS.md`
- [ ] Step 5.2: Update `services/api/AGENTS.md`: the `cotraining.app` paragraph (`cotraining.app.checkin`, `PlanningLiveSessions` replaces `NoLiveSession` in production), the `cotraining.jobs.tick` paragraph (the check-in steps each beat), the Planning paragraph's last sentence (point to check-in), and a new **Check-in** paragraph (W7 decisions 1 to 13): the four routes, one event per command, the AC-5.1 rule living in the domain, the five tick steps and their stale-candidate guard, the mode marking, and "a new check-in command adds a fake test (`tests/app/test_checkin_commands.py` or `test_checkin_tick.py`) and a database twin (`tests/db/test_checkin_events.py`)"
  - Why: rule 7 (docs ship with the code); task (AGENTS.md in file ownership)
  - Success: the paragraph exists
  - Validation: `grep -n "Check-in" services/api/AGENTS.md`

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Run the package checks, then the full check with the slice staged
  - Commands: `uv run --directory services/api ruff check`, `uv run --directory services/api ruff format --check`, `uv run --directory services/api mypy`, `uv run --directory services/api pytest`, `uv run --directory services/api python -m tools.scan`, `npm run check -w @cotraining/contracts`, then `git -C C:/dev/af-wt/wp5-manual-checkin-api add -A services/api packages/contracts docs/DECISIONS.md` and `node scripts/check.mjs --full`
  - Success: every command exits 0; `--full` brings the six services up healthy and down again
- [ ] Step 6.2: Negative control for AC-5.1: in `services/api/cotraining/app/checkin/commands.py` make `approve` pass `actor_id=state.partner_id` instead of the caller's id (the owner now passes the verifier check); run `uv run --directory services/api pytest tests/app/test_checkin_commands.py -k owner` and see the owner-approve test fail; restore with `git -C C:/dev/af-wt/wp5-manual-checkin-api checkout -- services/api/cotraining/app/checkin/commands.py` and rerun to green. Confirm with `git diff --stat` that the patch applied before the run and is gone after (the control must not silently no-op)
  - Success: one failing run recorded in the changes log, then green
- [ ] Step 6.3: Negative control for AC-X3: in `services/api/cotraining/app/checkin/tick.py` delete the `if isinstance(decision, Refused): raise PlanningConflict(...)` guard of the auto-approve handler, run `pytest tests/app/test_checkin_tick.py -k auto_approve_is_idempotent` and see it fail (the stale replay writes a second `session_verified`); restore with `git checkout --`; repeat for the mark-missed handler with `-k mark_missed_is_idempotent`. The file is new and untracked until staged: stage it in Step 6.1 first so `git checkout --` restores the staged copy, and check `git diff` before and after each run
  - Success: two failing runs recorded, each followed by a green rerun after the restore
- [ ] Step 6.4: Fix minor issues inline (lint, format, obvious type errors) and rerun Step 6.1
- [ ] Step 6.5: For anything beyond minor (a domain function that does not behave as research cites, a grant the catalog refuses, a red step that is red on `main` too): stop, record it in the changes log, and hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole check is green with the slice staged — Command: `node scripts/check.mjs --full` — Traces to: task Verification
- Only the partner verifies; one event per verdict; a dispute needs a reason — Command: `uv run --directory services/api pytest tests/app/test_checkin_commands.py tests/http/test_checkin_routes.py` — Traces to: AC-5.1
- Each of the five tick steps is idempotent, including a stale-candidate replay — Command: `uv run --directory services/api pytest tests/app/test_checkin_tick.py -k idempotent tests/db/test_checkin_events.py` — Traces to: AC-X3
- Auto-approval at `ended_at + verify_timeout_hours`, marked `auto` — Command: `uv run --directory services/api pytest tests/app/test_checkin_tick.py -k auto_approve` — Traces to: AC-5.3
- A session never started is `missed` at the local day end; a live one continues — Command: `uv run --directory services/api pytest tests/app/test_checkin_tick.py -k missed` — Traces to: AC-5.5
- Week close, streak and forfeit entries — Command: `uv run --directory services/api pytest tests/app/test_checkin_tick.py -k "close or streak or forfeit"` — Traces to: AC-5.7, AC-5.8
- Revision 0006 runs as the non-superuser admin and its schema CREATE grant is load-bearing — Command: `uv run --directory services/api pytest tests/db/test_migration_admin.py tests/db/test_checkin_migration.py tests/db/test_grants.py` — Traces to: task (admin pattern, head pin)
- Settings keys pinned — Command: `uv run --directory services/api pytest tests/test_settings.py` — Traces to: research §Selected Approach 14
- Contract current — Command: `npm run check -w @cotraining/contracts` — Traces to: task; AC-X6
- Every session route is membership-guarded — Command: `uv run --directory services/api pytest tests/http/test_session_membership.py` — Traces to: AC-X7
- No clock, random or settings literal in new code — Command: `uv run --directory services/api python -m tools.scan` — Traces to: AC-X1, AC-X4

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The two negative controls failed and were restored — How to verify: read the changes log's recorded failing runs and `git -C C:/dev/af-wt/wp5-manual-checkin-api status` showing no leftover edit — Traces to: task Verification
- The DECISIONS item on the manual mode is enough for W13 — How to verify: read W7 decision 1 and check it names the column, its value, the CHECK to widen, the untouched approve/dispute path and the routes — Traces to: task
- Nothing outside `services/api/`, `packages/contracts/` and `docs/DECISIONS.md` changed — How to verify: `git -C C:/dev/af-wt/wp5-manual-checkin-api status --short` lists no path under `apps/` or `infra/` — Traces to: task File ownership

## Testing

Characterisation first: Step 0.2 records the untouched tree's `node scripts/check.mjs` result, and the existing planning, pact, tick and migration suites must stay green through every phase (they pin the behaviour this slice must preserve: plan, lock, reschedule, visibility, the grant matrix of 0001-0005). New suites: `tests/domain/test_checkin.py` (pure composite decision), `tests/app/test_checkin_commands.py` and `tests/app/test_checkin_tick.py` (fakes; one AC-X3 test per step, each with a stale-candidate replay), `tests/http/test_checkin_routes.py` plus the enumeration in `test_session_membership.py`, and the database twins `tests/db/test_checkin_events.py` (as `ct_api` and `ct_jobs`) and `tests/db/test_checkin_migration.py`, with `test_grants.py` comparing the catalog to the matrix and `test_migration_admin.py` running every revision as a non-superuser admin. Negative controls: the owner-approve control (AC-5.1), the auto-approve and mark-missed guard removals (AC-X3), and the existing `STRIPPED` mechanism extended with `0006-without-schema-create`. All data synthetic (`user-synthetic-a`/`-b`, `example.test`).

Why it was not caught: N/A - new feature, there is no escaped defect.

## Falsifiable Verification

- The owner can never approve or dispute their own session. Fails when: `pytest tests/app/test_checkin_commands.py -k owner` passes while the Step 6.2 patch is applied, or the owner's `POST /v1/sessions/{id}/approve` answers 200
- Each member command writes exactly one event. Fails when: `tests/db/test_checkin_events.py` counts other than one new `domain_events` row for start, end, approve or dispute
- Each tick step is idempotent. Fails when: any `*_is_idempotent` test shows a changed table snapshot, outbox snapshot or event count after the second run or the stale replay, or still passes with the Step 6.3 guard removed
- A submitted session is approved automatically and marked auto. Fails when: at `ended_at + verify_timeout_hours` the session is not `verified` with `verdict_source == "auto"`, or it is verified one second earlier
- An unstarted session becomes missed at its local day end and a live one does not. Fails when: a `planned` session is not `missed`/`day_ended` at `day_close_at`, is missed before it, or a `live` session changes status
- A week succeeds only if every member meets target, and the streak and forfeits follow. Fails when: a week with one short member closes `succeeded`, `streak_after` is not previous+1 / 0, or the forfeit entry count differs from the number of short members
- The manual mode is marked on the row. Fails when: a started session's `check_in_mode` is not `manual` or `snap_count` is not 0 in the response body
- Revision 0006 works for the hosted admin. Fails when: `test_migration_admin.py` fails at head, or the `0006-without-schema-create` case upgrades without the expected `permission denied for schema public`
- The contract matches the API. Fails when: `npm run check -w @cotraining/contracts` exits 1

## Bug Class and Guard

N/A - new work (task kind `new`): no defect class is being fixed.

## Risks

- `ALTER TABLE` on `ct_owner`-owned tables as the hosted admin fails if the admin lacks INHERIT on `ct_owner` — Mitigation: 0001 grants every role to a non-superuser admin WITH SET and INHERIT (0001:155-176); `test_migration_admin.py` runs 0006 as such an admin and fails loudly otherwise.
- Adding `forfeit_text` to `_PACT`/`_ACTIVE` breaks the W6 planning tick as `ct_jobs` until 0006's column grant is present — Mitigation: grant and statement land in the same slice; `tests/db/test_planning_events.py::test_tick_steps_as_ct_jobs_are_idempotent` exercises it.
- A stale-candidate guard that never runs would make the AC-X3 negative control a silent no-op — Mitigation: every idempotency test replays the per-candidate method directly, and Step 6.3 checks the patch applied before the run.
- Week close could stall on a session that never becomes terminal — Mitigation: auto-end, expire-dispute and mark-missed cover `live`, `disputed`, `planned`/`due`; `submitted` always reaches auto-approve; a test asserts a full week reaches `closed`.
- Container gains a required field and breaks test or production construction sites — Mitigation: only `composition.build_container` and `tests/http/conftest.py` construct it (grep); both are updated in this plan.
- The fixed-port test chain or Docker unavailable for `--full` — Mitigation: run once, record; a red that is red on `main` too is reported, not fixed here.
- THREAT-MODEL T20 (auto-approval passes unproven sessions) — Mitigation: accepted for the D8 tester population and recorded in DECISIONS; the camera loop (W13) restores proof.

## Open Decisions (resolve before implementing)

All decided unattended on the research's recommendation; David may override any of them at the plan gate.

- Auto-end of a forgotten `live` session (research OD1) — Recommended: include an auto-end step at `started_at + session_max_hours`, and cap the owner's end there. Impact if deferred: a forgotten session stalls its pact's week close indefinitely.
- Disputed sessions (research OD2) — Recommended: re-proof once through `/start` (`reproof_limit` key) and an expire-dispute step at the day end (AC-4.15). Impact if deferred: a disputed session blocks week close.
- Push at submit (deviation from research §Selected Approach 11, which named `verification_pending`) — Recommended: `session_finished` to the partner at submit ("Session done for {partner}. Take a look. Verify.", catalogue comment "Partner, replaces Proof submitted"); `verification_pending`'s copy is a reminder ("still waiting") and fits W16's nudges. Impact if deferred: none; a copy choice, no rule changes.
- Copy for auto-approval (research OD3) — Recommended: enqueue nothing; a W16 copy slice adds a trigger. Impact if deferred: the owner learns of an auto-approval only in the app.
- Rescue and week close timing (research OD4) — Recommended: `rescue_deadlines=()`; the rescue slice passes `rescue_deadline(missed_at)`. Impact if deferred: when rescue lands, weeks close up to `rescue_window_hours` later.
- Paused or ended pacts (research OD5) — Recommended: the tick handles `active` pacts only and member commands refuse `pact_not_active`; a paused pact's week stays `locked` until it is active again. Impact if deferred: a product rule for David (excuse or fail pause weeks).
- Streak on the read side (research OD6) — Recommended: `closed_at` and `streak` on the week view only; `streak_state` is the mobile slice's ask. Impact if deferred: none for this slice.
- Dispute text visibility (research OD7) — Recommended: both members see it; `ct_readonly` never; never in an event payload. Impact if deferred: none.
- A second `session_finished` after a re-proof (research OD8) — Recommended: accept the dedupe (one per session). Impact if deferred: the partner gets no second nudge for a re-proof.
- Forfeit ledger columns — Recommended: no amount, currency or settlement columns here; WP6 (AC-6.4, E6-4) adds them expand-only. Impact if deferred: none; no code reads them in the MVP.
- Live-session probe (derived, not in research) — Recommended: wire `PlanningLiveSessions` in production now that live sessions exist (AC-2.4). Impact if deferred: a pause can be consented during a live manual session.

## Out of Scope

- Rescue (AC-5.6), `rescue_deadlines`, the `session_missed` push with its rescue offer (AC-5.5's notification) — Reason: task ("Rescue (AC-5.6) is out of scope"); the push's action is `rescue`
- The slow verifier's reliability drop (AC-5.3, second clause) — Reason: no formula exists (`domain/reliability.py` docstring); a game-projection slice
- Snaps, moments, `missed_count`, media, camera consent — Reason: W13 `wp5-verify-reproof`; D6 bounds
- `streak_state` and a pact-level streak view — Reason: research OD6; the mobile slice asks for it
- Forfeit listing or settling routes, amount and currency columns — Reason: WP6 (AC-6.4, E6-4)
- Any push send, realtime or network I/O — Reason: D6; no `PushSender` before the WP4 gate
- `apps/`, `infra/`, the platform repository — Reason: task File ownership
- W16 triggers (`partner_due`, `slot_starting`, `day_ending`) and a `session_became_due` event — Reason: no consumer before W16 (research Alternative A)
