<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: research:wp5-rescue-api -->
# Research: wp5-rescue-api (rescue on the manual path, AC-5.6 to AC-5.8)

**Commit:** 58b2d7a0a2070f2e4c952cab7da8329986d75cc6
**Branch:** run/wp5-rescue-api
**Repo:** cotraining (worktree C:/dev/af-wt/wp5-rescue-api)
**Date:** 2026-12-27

W7c slice of the CoTraining BUILD (pipeline `cotraining`, decisions D6, D8). When a planned session becomes `missed` the partner gets a rescue offer (outbox only); a rescue is its own manual session, limited per week and per window; week close waits for rescue windows and counts verified plus rescued; AC-5.7 property tests at integration level; AC-5.8 forfeit entries. Paths are relative to the worktree (`services/api/` = `S/`). Build commands come from the repo's CLAUDE.md (`node scripts/check.mjs --full`); platform spec files (`delivery/cotraining/SPEC.md`, `BRIEF.md`, `decisions/2026-12-21-1.md`) were read only. Research run in unattended mode, nothing was installed or run (research writes no code).

## Scope and Success Criteria

- Scope in: the rescue offer on every route into `missed`; the rescue claim (new command, route, event); the rescue session's life through the existing start/end/approve/dispute/tick paths; week close with rescue deadlines and the rescued tally; one alembic revision; AC-5.7 integration properties; AGENTS.md and the DECISIONS section; regenerated contract. Scope out: `apps/`, `infra/`, camera snaps (W13), `rescue_expiring` nudges (W16: its trigger exists in `domain/push_copy.py:56` but is a timed nudge), XP/badges for rescues (game projections read `is_rescue` facts, `domain/game_facts.py:47`; mapping is the projection slice).
- Assumptions: (1) the rescuer is the missed member's partner: BRIEF.md:14 and :50 ("the partner logs one extra verified session within 24 hours"), SPEC.md:349 ("Rescue (partner)"), and the missed member's slot is what counts as rescued (`domain/week_close.py:23-24` "a slot counts once"). (2) no new settings key: `rescues_per_week` 1 and `rescue_window_hours` 24 exist (`S/cotraining/settings.py:59-60`), so `tests/test_settings.py:121` stays 85. (3) The pact has two members (F4); code stays member-count agnostic where cheap.
- Success criteria: the planner can begin without re-investigating the data model, the call sites of `missed`, or the week-close change; the selected approach is cited.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp5-rescue-api --repo C:/dev/af-wt/wp5-rescue-api --term rescue_of --term wp5-rescue-api --term rescue_sessions` exit 0, 0 hits in commits, pickaxe, branches, head files, worktrees (8) and tracking. No `*rescue*` branch beyond this one. Related, not the same change: `tick.py:25-26` states rescue is "a later slice"; DECISIONS W7 decision 8 and 10 defer it.
- Task kind: new - STAGE-INPUT `taskKind` is `new` (nothing implements the rescue claim; the domain pieces `Rescue`, `rescue_deadline`, `rescue_available`, `week_close` exist and are unused by the app layer).
- Premise: N/A - new work; the facts the task builds on were nevertheless checked and are cited under Evidence (main at 58b2d7a, revision head 0006, `rescue_deadlines=()` at `S/cotraining/app/checkin/tick.py:393`).

## Research Questions

1. Where does a session become `missed`, so every site can offer a rescue?
2. How is a rescue session represented so start/end/approve/dispute, the tick steps and AC-X3 idempotence reuse the manual path unchanged?
3. How is "at most `rescues_per_week` per pact per week, within `rescue_window_hours`" enforced and by which actor?
4. How does week close wait for the rescue window and count verified plus rescued?
5. What schema change, grants and test pins does that need?
6. How are the AC-5.7 properties tested at integration level with the repo's fakes and Hypothesis?

## Selected Approach

**A rescue is a `planned_sessions` row owned by the rescuer with a new nullable column `rescue_of` (the missed session's id); one claim command creates it `due`; the original flips `missed -> rescued` in the same command that verifies the rescue; week close reads both.** Revision `0007_rescue.py`, expand only (one column, one partial unique index replacing a constraint, grants).

**Rationale:** Every check-in route and tick step addresses a session by id through `locked_session` and `require_open` (`S/cotraining/app/checkin/commands.py:~197-207`, `tick.py:149-155`), so a rescue stored as a session row gets start, end, dispute, auto-end, mark-missed, auto-approve and AC-X3 idempotence with no new code path, which is exactly SPEC.md:181 ("a rescue is a session with its own Start") and SPEC.md:325 ("creates a rescue session in `due` which is started like any other"). The landed domain already has the counting model: `MemberTally(verified, rescued)` ("classifies it as verified or rescued, never both", `domain/week_close.py:23-31`), `rescue_available` (`:34-38`), `week_close_ready_at` (`:75-77`), `rescue_deadline` (`domain/planning_rules.py:213-215`) and the machine's `missed -> rescued` with the window check (`domain/planned_session.py:418-427`, table row `:502`).

**Pattern reference:** the W7 check-in slice: `CheckInService` commands as one `run_command` each with one event (`commands.py:1-27`), `CheckInTick` per-candidate handlers that raise `PlanningConflict` for a no-op (`tick.py:1-20`, `_attempt` `:97-105`), and `checkin_support.CheckInWorld` for tests.

**Design (preview for the planner):**

1. **Schema, revision 0007 (head pin moves 0006 -> 0007).** `ALTER TABLE planned_sessions ADD COLUMN rescue_of uuid NULL REFERENCES planned_sessions (id)`; `CHECK (rescue_of IS NULL OR rescue_of <> id)`; unique index on `(rescue_of) WHERE rescue_of IS NOT NULL` (one rescue per missed session). The 0005 constraint `uq_planned_sessions_day UNIQUE (pact_week_id, user_id, scheduled_day)` (`alembic/versions/0005_planning.py:91`) would refuse a rescue on a day the rescuer already has a planned session, so drop it and recreate as a unique index with the same name `uq_planned_sessions_day ... WHERE rescue_of IS NULL`; the same name keeps `tests/db/test_planning_migration.py:122` (`match="uq_planned_sessions_day"`) valid. Grants (literal, frozen-history style as 0006): `ct_readonly` SELECT (rescue_of) on planned_sessions; `ct_api` and `ct_jobs` already hold table-level INSERT (`0005_planning.py` grants lines ~123 and ~131), so the new column is insertable with no new grant. Downgrade: drop index, restore the constraint, drop the column; because rescue rows can share a day with a planned row, the downgrade first needs a written recovery path (delete rescue rows after exporting, or refuse), as constraint 6 of CLAUDE.md asks. Non-superuser admin pattern: no new table and no ownership change, so no `GRANT CREATE ON SCHEMA` block is needed; `tests/db/test_migration_admin.py` head pin at lines 115 and 141 moves to `0007` and the comment at :6-7 and :241 gains 0007; keep its parametrised case list (`:202-205` style) and add `0007` only if the revision does an ownership change (it does not). `adapters/db/grants.py` ("planned_sessions" entry at `:271`) and `tests/db/test_grants.py` change with it. `tests/db/test_checkin_migration.py:44` asserts head `"0006"` and will need the new head or a relative check.
2. **Ports and stores.** `PlannedSessionRecord` gains `rescue_of: UUID | None = None` (`app/ports.py:526-555`). **`PlanningStore.sessions(week_id, user_id)` must exclude rescue rows** (`rescue_of IS NULL`): planning code counts and copies it as the member's plan: `app/planning/tick.py:178` (auto-plan copies last week's slots), `:251` (lock compares count with `plan.placed`), `app/planning/commands.py:226` (week view), `:412` and `:486` (day-taken checks). New methods: `rescue_sessions(week_id)` (rescue rows of the week, any status) and the claim reads them. `session(id)` and `open_sessions(statuses)` keep returning rescue rows (the tick must reach them: `adapters/db/planning.py:521` and `_OPEN_SESSIONS` `:185-192`; `_SESSION_COLUMNS`/`_SESSION_INSERT_COLUMNS` `:112-123` get `rescue_of`; the fake `tests/fakes.py:319-475` follows, including its `uq_planned_sessions_day` rule at `:439` and `:472`, which becomes "non-rescue rows only").
3. **Rescue offer (AC-5.5, D6).** Enqueue `Trigger.session_missed` (`domain/push_copy.py:55,310-330`, action `rescue`, copy already written) through `push(...)` (`commands.py:~158-184`, dedupe key `<trigger>:<session_id>:<recipient_id>`) to the missed member's partner, at every site that writes `SESSION_MISSED`: tick `end_session` below minimum (`tick.py:177-185`), `expire_dispute` (`:221-229`), `mark_missed_session` (`:262-270`), and the member commands' End below minimum and a second Dispute (`disputed_again`) in `commands.py`. Skip the offer for a rescue row itself (`rescue_of` set) and when the week's rescue allowance is already used. The key dedupe makes a repeated step a no-op (AC-X3). Only the partner is sent it, because the action is the partner's; SPEC.md:349 and the comment at `push_copy.py:55` say "Both", see Open Decisions.
4. **Claim command `CheckInService.rescue(user_id, missed_session_id)`** (new module `app/checkin/rescue.py` beside the existing ones; route `POST /v1/sessions/{session_id}/rescue` in `http/checkin.py`, or SPEC.md:276/325's `POST /pacts/{id}/rescues` with the missed session id in the body; the first reuses `require_session_member` 404 behaviour at `http/checkin.py:62-67`, see Open Decisions). One `run_command`, one event `rescue_claimed` (payload ids and instants only). Handler under the week row lock: session must be `missed` and not a rescue row; caller must be a current member and not the owner (`owner_cannot_rescue` code, new `CheckInCode`); no rescue row yet for it; `rescue_available(len(rescue_rows_of_week), settings)` else `RefusalReason.NO_RESCUE_AVAILABLE` (`domain/state_machine.py:41`); `now < rescue_deadline(missed_at)` else `WINDOW_CLOSED`; it also runs `planned_session.decide(missed_state, Rescue(at=now, rescue_available=True))` as a dry run so the machine remains the single owner of the window rule, discarding the state (the original is only written when the rescue verifies). Inserts the rescue row: owner = rescuer, `status` `due`, `scheduled_day` = local day of now, `slot_start_at` = now, `label` fixed synthetic text, `tags` empty, `rescue_of` = missed id, same `pact_week_id` as the missed session. The week must still be `locked` and the pact active (`require_open`, `commands.py:~188-195`), which holds because week close waits (below).
5. **Rescue lifecycle** uses the landed paths unchanged: the rescuer starts and ends it, the missed member (its partner) approves or disputes, auto-approve verifies it at `verify_timeout_hours`. `session_state` builds the partner from the pact (`commands.py:~90-110`), so verification roles are already correct. A rescue row not started by its day end is missed by `mark_missed` like any session (reason `day_ended`), with no further offer. In the verify handlers (`CheckInService.approve` and `CheckInTick.auto_approve_session`), when `session.rescue_of` is set, also load the original under the same week lock and apply `Rescue(at=rescue.created_at, rescue_available=True)` through the machine, then `update_session_progress(original -> rescued)`; the event stays the one `session_verified`, with a `rescued_session_id` payload field (AC-X2 one event per command). Passing the claim instant keeps the window rule exact even when the verification lands after the window.
6. **Week close** (`app/checkin/tick.py:340-431`). In `close_week`: `sessions = store.sessions(week.id) + store.rescue_sessions(week.id)` for `all_terminal` (a pending rescue row blocks close with `sessions_open`); tally `verified` = own sessions with status `verified` and `rescue_of IS NULL`, `rescued` = own sessions with status `rescued` (a rescue row verified counts for nobody's verified: `domain/reliability.py:11` says rescue sessions count for nobody); extend `domain/checkin.member_tallies` (`:77-90`, currently `rescued=0`) with a `rescued_by_member` argument. `rescue_deadlines` = `rescue_deadline(missed_at)` for each original that is `missed`, has no rescue row, while `rescue_available(len(rescue_rows), settings)` holds; passing them to `week_close.close_week` yields `too_early` until the last window ends (`domain/week_close.py:104-113`; `_attempt` turns the refusal into a no-op). `close_weeks` candidate listing (`tick.py:340-358`) needs no change. After a close, a leftover `missed` original is final.
7. **Forfeits and streak (AC-5.8, AC-5.7)** already exist (`tick.py:408-428`, `domain/streak.next_streak`) and now see the rescued tally. A member short after rescue gets one forfeit entry per week and member (UNIQUE `uq_forfeit_entries_week_member`, `0006_checkin.py:~113`).
8. **Reads.** `SessionView` (`app/planning/model.py:60-90`) gains `rescue_of`; the week view keeps listing only planned sessions (rescue rows reachable by id and, if wanted, a `rescues` list). Contract regenerated with `npm run generate -w packages/contracts` (`packages/contracts/package.json:13`), checked by `check-stale.mjs`.

## Evidence

### Codebase

- `S/cotraining/app/checkin/tick.py:25-26` - "Rescue is not modelled yet (`rescue_deadlines` is empty, AC-5.6 is a later slice)"; `:393` passes `rescue_deadlines=()`; `:372-390` tally uses only `verified`.
- `S/cotraining/domain/week_close.py:23-38, 41-71, 75-113` - `MemberTally`, `rescue_available(rescues_used)`, `validate_tallies` (raises `ValueError` if rescued > `rescues_per_week`), `week_outcome`, `members_short`, `close_week` (locked week, `too_early` before the later of week end and last rescue deadline).
- `S/cotraining/domain/planned_session.py:165-170, 418-427, 502` - `Rescue` command (`rescue_available`, window `missed_at + rescue_window_hours`), `missed -> rescued`; rescue accepts any missed reason (DECISIONS W2 item 10, `docs/DECISIONS.md:149`).
- `S/cotraining/domain/planning_rules.py:213-222` - `rescue_deadline`, `week_close_at`.
- `S/cotraining/domain/checkin.py:77-93` - `member_tallies` with `rescued=0`; `all_terminal`.
- `S/alembic/versions/0006_checkin.py` - head; the 0006 pattern (expand `_EXPAND`, literal grants, guarded schema CREATE only for ownership change, downgrade).
- `S/alembic/versions/0005_planning.py:80-93` - `planned_sessions` columns and `uq_planned_sessions_day UNIQUE (pact_week_id, user_id, scheduled_day)`; status CHECK already lists `rescued`.
- `S/cotraining/app/ports.py:526-555, 587-679` - `PlannedSessionRecord`, `PlanningStore` protocol.
- `S/cotraining/adapters/db/planning.py:112-195` - SQL column lists and `_OPEN_SESSIONS`; `tests/fakes.py:319-475` in-memory store and unique rule.
- `S/cotraining/app/planning/tick.py:178, 251` and `app/planning/commands.py:226, 412, 486` - callers of `sessions()` that must not see rescue rows.
- `S/cotraining/domain/push_copy.py:55-56, 310-345` - `session_missed` (action rescue) and `rescue_expiring` copy exist; recipient comment says Both.
- `docs/DECISIONS.md:482-495` - W7 decisions 8 (no push for a miss "its action is the rescue, which is not here") and 10 (week close; "`rescue_deadlines` empty until the rescue slice passes `rescue_deadline(missed_at)`"); `:189-190` (D8 manual session counts like any other; no new key; hypothesis dev dependency, `derandomize=True`, `max_examples=200`).
- `S/tests/domain/test_week_close_properties.py:14-16, 60` - Hypothesis profile and the domain-level properties already written (week success, `rescue_available`, streak, idempotence at pure level); AC-5.7 integration properties are new.
- `S/tests/app/checkin_support.py`, `planning_support.py` - `CheckInWorld` on fakes, `locked_week`, `submitted`, `state()` for AC-X3 comparisons; `S/pyproject.toml:53-54` `asyncio_mode = "auto"`, so a Hypothesis test drives the world with `asyncio.run` inside a sync `@given` function (decorating an async test does not work).
- `S/tests/db/test_migration_admin.py:115, 141, 202-205, 241` and `S/tests/db/test_checkin_migration.py:44` - head pins to move; `S/tests/test_settings.py:121` count 85 (unchanged).
- Sibling worktrees (`wp6-projections-stats-api`, `wp0-hosted-jobs-db`): `alembic/versions` end at 0006 today, no 0007 yet; `git worktree list` shows them at 58b2d7a.

### External

- None: no library or URL was needed.

### Conventions Observed

- One event per command, payload ids and instants only, no free text: `commands.py:1-27`, DECISIONS W7 item 11.
- A refusal inside a handler raises `PlanningConflict` and the command rolls back; the tick treats it as a no-op: `tick.py:1-20`.
- Pushes in the command's transaction via `enqueue_push`, quiet policy `hold`, variant 0, never sent (D6): W7 item 8.
- Frozen-history revisions with literal role names and grants, tests compare to `adapters/db/grants.py`: `0006_checkin.py` docstring.
- Synthetic names in fixtures (`user-synthetic-a`, `example.test`): `checkin_support.py:1-8`.

## Alternatives Evaluated

### Alternative A: a separate `rescues` table

- Summary: new table with its own session-like columns and its own routes.
- Pros: no change to `uq_planned_sessions_day`, `sessions()` stays untouched.
- Cons: duplicates every status column and every handler (start/end/approve/dispute, mark-missed, auto-end, auto-approve, AC-X3), a new grant matrix and ownership change (guarded admin block), and the existing routes `/v1/sessions/{id}/*` would not reach it.
- Rejected because: SPEC.md:181 and :325 say a rescue is a session "started like any other"; reuse is cheaper and keeps one state machine.

### Alternative B: a rescue is just a normal planned session of the rescuer with an `is_rescue` flag, no link

- Summary: the spec's own table (`planned_sessions.is_rescue`, SPEC.md:299).
- Pros: matches SPEC's wording; game facts take `is_rescue`.
- Cons: no way to know which missed session it rescues, so the `missed -> rescued` flip and per-member rescued count cannot be derived; a bool does not enforce one rescue per missed session.
- Rejected because: the week close needs the beneficiary. `rescue_of` implies `is_rescue` (a fact mapper can set `is_rescue = rescue_of IS NOT NULL`).

### Alternative C: flip the original to `rescued` at claim time

- Summary: apply `Rescue` at the claim, count rescued from the original's status.
- Pros: the window check and the status change happen at one instant; no change to the verify handlers.
- Cons: a rescue that is then missed or disputed away leaves the original `rescued` with no credit, a false status that the tally and reliability would trust; a repair path would need a new transition the machine lacks (`rescued` is terminal, `planned_session.py:503-511`).
- Rejected because: it breaks the landed terminal rule on failure. Selected design flips at verification with the claim instant.

### Alternative D: derive `rescued` only from verified rescue rows, never flip the original

- Summary: tally `rescued` by joining verified rescue rows to their original's owner.
- Pros: no second write in the verify handlers.
- Cons: the machine's `missed -> rescued` stays unused; the status the member sees ("rescued") never appears; two sources of truth.
- Rejected because: the selected approach is a small, local addition and keeps statuses honest. It is the fallback if review finds the second write risky.

## Open Decisions for the User

(All taken unattended on the recommendation; David may override. The planner records them in the W7 decisions section.)

- **Rescue allowance and a failed rescue** - A claim consumes the week's allowance whatever happens to the rescue session (count rescue rows, any status), which is the safest reading of "at most one rescue per week" (THREAT-MODEL.md:88 T21: replay or concurrent starts could add counted sessions). Alternative: release it when the rescue row ends `missed` while the window is open. Recommend: consume.
- **Who gets the offer** - SPEC.md:349 and `push_copy.py:55` say "Both"; the task and the action (rescue) say the partner. Recommend: partner only; the missed member's own copy has no action they can take.
- **Route shape** - `POST /v1/sessions/{missed_session_id}/rescue` (reuses `require_session_member`, one path param) versus `POST /v1/pacts/{id}/rescues` (SPEC.md:276, :325, body carries the missed session id). Recommend the first, noting it as a deviation, because the 404 rule (AC-X7) already guards it; the contract names it `rescueSession`.
- **Rescue day edge** - A rescue claimed in the last seconds of the local day cannot be started (the Start day-end bound, DECISIONS item 10, refuses `window_closed`), and `mark_missed` then misses the rescue row. Recommend: accept, record as a known edge; alternative: put the rescue's `scheduled_day` on the next local day when under `session_min_minutes` remain. A rescue also never flips a week closed: week close waits for it, a rescue row left `due` is made `missed` at its day end and then the week closes.
- **Rescue after the window but verified later** - Selected: the window binds the claim, not the verify; a rescue claimed at hour 23 and verified at hour 40 counts. Recommend as stated; it matches "each within `rescue_window_hours`" (AC-5.6).
- **Revision number collision** - 0007 is taken by whichever W7 slice lands first; no sibling worktree has one yet. Recommend: ship 0007; the later slice renumbers.
- **Downgrade recovery** - dropping `rescue_of` loses the link and re-adding the constraint fails if a rescue shares a day with a planned row. Recommend: downgrade deletes rescue rows first and says so in its docstring (a written recovery path, CLAUDE.md rule 6); no production data exists yet (D6 hosting has no tick database login, W7 item 14).

## Potential Next Research

- `rescue_expiring` nudge 4 h before expiry and the `week_closed` push - Reason: timed nudges belong to W16. Reference: SPEC.md:350, `domain/push_copy.py:56`.
- Game projections for a rescue (XP 20, badge `first_rescue`, reliability counts nobody, `streak_state` `rescued` and `at_risk` with a rescue window) - Reason: need the `rescue_of` fact mapped to `is_rescue`. Reference: `domain/game_facts.py:33-85`, `domain/badges.py:85`, `domain/reliability.py:51`.
- Mobile rescue screens (`apps/mobile`) - Reason: out of this slice's file ownership. Reference: contract `rescueSession`.

## AC-5.7 integration property plan (for the planner)

New file `S/tests/app/test_rescue_properties.py` on `CheckInWorld` (extended with rescue helpers), Hypothesis profile as `test_week_close_properties.py:60`, each example runs the real services with `asyncio.run` and a fresh world. A generated script per example: per member, per planned session one of {verify, miss, leave open}, optional rescue claim by the partner on the first missed session at a generated offset, optional second claim, then a tick beat at generated instants. Invariants after every example:

1. **Week success rule**: the closed week's status is `succeeded` iff, for each member, count of own `verified` (non-rescue) + count of own `rescued` sessions >= target; read from the fake tables, independent of `week_outcome`.
2. **At most one rescue per week** (`rescues_per_week`): count of rescue rows in the week never exceeds the setting; the second claim is refused with `no_rescue_available`.
3. **Idempotence**: after each tick step, run it again and replay the stale candidate through its per-candidate method; planning and outbox tables and event count equal (`state()` helper `checkin_support.py:84-90`), for `end_overdue`, `expire_disputes`, `mark_missed`, `auto_approve`, `close_weeks` and the new offer.
4. **Streak**: `streak_after` = previous + 1 on success and 0 on failure (`fold_streak`, `domain/streak.py`).
5. **Forfeits (AC-5.8)**: exactly one entry per member short of target of a failed week, none on a success, carrying the pact's forfeit text.
6. **Week close waits for the window**: no close before the later of week end and the last open rescue deadline; closes right after.

Example-based tests beside them: rescue after Sunday 23:59 counts for its week; claim outside the window refused; owner cannot rescue own miss; non-member 404; one rescue per missed session; offer in the outbox once per miss and none for a rescue row; HTTP and DB-store tests for the new route and column.

**Negative controls** (task): in `rescue_available` allow `<=` so two rescues pass and the at-most-one property fails; make `close_weeks` ignore `rescue_deadlines` (pass `()`) so the wait test fails; restore each with `git checkout --`. Both patches must be verified to apply (a silent no-op patch proves nothing).

**Verification:** `node scripts/check.mjs --full` exits 0 with the slice staged (CLAUDE.md). Install first: `uv sync --project services/api` and `npm ci`.
