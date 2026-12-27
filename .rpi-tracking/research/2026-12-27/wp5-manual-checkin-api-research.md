<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp5-manual-checkin-api | agent: research:wp5-manual-checkin-api -->
# Research: wp5-manual-checkin-api (cotraining-D8 manual check-in, pre-gate mode of WP5)

**Commit:** 6b410b8502a6fefa86f06187cf7c0ecbfd2c7e67
**Branch:** run/wp5-manual-checkin-api
**Repo:** cotraining (worktree C:/dev/af-wt/wp5-manual-checkin-api, an external repository; CLAUDE.md present, so its commands apply: `node scripts/check.mjs --full`)
**Date:** 2026-12-27

W7a slice. A planned session (addressable by id since W6) is started and ended by hand by its owner and submitted with no photo; only the partner approves or disputes it; the tick auto-approves after `verify_timeout_hours`, marks unstarted sessions missed at the day end, and closes weeks and the streak on those verdicts using the landed domain functions. No camera, media, push send or realtime (D6). Rescue (AC-5.6) is out. All `file:line` below are at the commit above, paths relative to `services/api/` unless stated.

## Scope and Success Criteria

- Scope in: owner start/end routes and partner approve/dispute routes on `/v1/sessions/{session_id}/...`; tick steps auto-approve, mark-missed, week-close (plus the two closure guards in Open Decisions 1 and 2); outbox enqueue for "partner to verify" and the verdict; a new alembic revision 0006 (schema does change, see Evidence); settings keys; contracts regeneration; DECISIONS section; AGENTS.md.
- Scope out: rescue and `rescue_deadlines` (AC-5.6), snaps/moments (W13 `wp5-verify-reproof`), push sending, mobile (`wp5-manual-checkin-mobile`), `apps/`, `infra/`, the platform repository.
- Assumptions (nobody to ask; each repeated in the result):
  1. `check_in_mode` is a column on `planned_sessions`, not a new table (Selected Approach 2).
  2. The manual Start passes `consent=True`: there is no camera, so no consent to withhold; the domain's `Start.consent` (planned_session.py:115-121) is the camera consent.
  3. The day end is `planning_rules.day_close_at` (next local midnight, planning_rules.py:203-205), which is what `day_ends_at` means in the machine; AC-5.5's "23:59" is that instant.
  4. A session becomes `due` at `slot_start_at`; there is no early start (the machine refuses `BecomeDue` before `due_at`, planned_session.py:281-285).
  5. The closure guards of Open Decisions 1 and 2 are included in the recommended scope.
- Success criteria for this research:
  - the planner can begin without re-reading the domain or the W6 code;
  - every gap the task leaves (due transition, schema, grants, week-close readiness, streak storage, notification copy for auto-approval, paused pacts) has a cited answer or a recorded decision.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp5-manual-checkin-api --term manual_checkin --term "manual check-in" --term check_in_mode --term auto_verdict --repo <worktree>` exited 1 with 124 hits, all dispositioned: related (not the same change): fb5aad7 (domain `auto_verdict`, `close_week`, streak; the functions this slice calls), 39036b6 (W6 planning API; its docs say "no check-in route or column is here", app/planning/commands.py AGENTS text, services/api/AGENTS.md Planning paragraph), 3c2f631 (push copy catalogue), 250e2cf (reliability, "counts a manual check-in"); unrelated: 98895c4/c846dd0, 8dbd90d, 1baa0d8 and every `.rpi-tracking` head-file and worktree-file hit (they are those slices' own research/plan/changes records). `git branch -a --list "*manual*"` and `git log --all --grep=manual-checkin` found nothing. Worktrees: C:/dev/cotraining (main), w7a-union (detached, same head), wp3-mobile-plan (mobile only); none holds this change. Searching `close_week|MemberTally|verdict_due|auto_verdict` outside `domain/` and `tests/domain` finds no caller: the domain functions are landed but unused.
- Task kind: new - STAGE-INPUT `taskKind: new`; no check-in route, column or tick step exists.
- Premise: N/A - new work, no behaviour to confirm. (The landed pieces the task relies on were nevertheless read: Evidence, Codebase.)

## Research Questions

1. Which domain functions already do the work, and what must the application layer supply?
2. How does a session go `planned -> due -> live`, given that the machine refuses `Start` from `planned`?
3. What schema change is needed (columns, table, grants), and does the non-superuser admin pattern apply?
4. How is the manual mode marked so W13 can reuse approve/dispute for sessions with snaps?
5. How are the tick steps written so each is idempotent (AC-X3) and race-free against member commands?
6. When may a week close, and where do the streak and forfeit entries live?
7. Which notifications are enqueued, and does the catalogue's copy fit?
8. What else must change (settings keys, grants matrix, tests that pin counts and the head, contracts, AGENTS.md)?

## Selected Approach

**Fold the landed pure machines into one `run_command` per member command and one per tick candidate, store the session's progress on new `planned_sessions` columns (revision 0006), mark the mode with `check_in_mode = 'manual'`, derive the streak by `next_streak` and store it on the closed week.**

**Rationale:** Every rule the task names already exists as pure code: the session machine covers start, end, approve, auto-approve, dispute, missed, owner-cannot-verify and the verify boundary (planned_session.py:108-170, 325-420); `verdict_due`/`auto_verdict` wrap `AutoApprove` (verdict.py:33-52); `close_week`, `week_outcome`, `members_short` and `next_streak` do the week (week_close.py:81-124; streak.py:37-44). W6 fixed the application pattern (one `run_command`, week row lock, refusal raised inside the handler becomes a no-op in the tick; planning/tick.py:102-143). The slice is wiring, persistence and tests, not new rules.

**Pattern reference:** `app/planning/commands.py` (`_locked_session` 365-380, `open_week` 85-108, `planning_event`) for member commands; `app/planning/tick.py` (`_candidates`, `_attempt`, handler raising `PlanningConflict` for "nothing to do", 102-143) for tick steps; `alembic/versions/0005_planning.py` (create, `_SCHEMA_CREATE_GRANT`/`_REVOKE`, 160-190) for the revision; `adapters/db/grants.py` + `tests/db/test_grants.py` for the matrix.

### Design in numbered decisions (for the plan to confirm)

1. **Modules.** New `app/checkin/` (`model.py`: codes and views; `commands.py`: `CheckInService` with `start`, `end`, `approve`, `dispute`; `tick.py`: `CheckInTick`), `http/checkin.py` (router), a small pure `domain/checkin.py` (constants `MANUAL`, the session-state builder from a record, tally builder from rows; no clock, no random: `tools/scan.py` guards `domain/`, CR001-CR003), `adapters/db/planning.py` and `app/ports.py` gain store methods and record fields. `PlanningTick` is left alone; `composition.build_planning_tick` is extended (or a sibling `build_checkin_tick`) and `jobs/tick.py:_plan` runs the new steps after lock (jobs/tick.py:34-47; `beat_loop` signature change touches `tests/test_tick.py`).
2. **Routes (all `require_session_member`, 404 body for outsiders, AC-X7):** `POST /v1/sessions/{id}/start` and `/end` (owner), `POST .../approve` and `.../dispute` (body `{reason}`, partner). A refusal is 409 with the domain `RefusalReason.value` or a `CheckInCode` as `detail`, as W6 does (`locked.reason.value`, planning/tick.py:233-292 (`_lock`)). `tests/http/test_session_membership.py` enumerates `SESSION_ROUTES` (test_session_membership.py:29-33): four routes are added there. An owner calling approve gets `owner_cannot_verify` (state_machine.py:36, planned_session.py:338-341); a partner calling start gets the existing `not_session_owner`.
3. **`due` transition without a tick step.** `RULES[(PLANNED, START)]` and `[(PLANNED, MARK_MISSED)]` are `_ILLEGAL` (planned_session.py:441, 447). The handlers apply `BecomeDue(at=now)` then `Start`/`MarkMissed` through `planned_session.decide`, discarding the intermediate state, and write one event (`session_started`, `session_missed`; AC-X2). A tick that listed `planned` sessions would otherwise lag a user up to one beat (5 minutes, jobs/tick.py:5) behind their own slot. No `session_became_due` event is written; DECISIONS records it (nothing consumes it before W16's `partner_due`/`slot_starting` triggers).
4. **How manual is marked (for DECISIONS and W13).** `planned_sessions.check_in_mode text NULL`, `'manual'` once started; plus `snap_count integer NOT NULL DEFAULT 0`. The approve/dispute/auto-approve code never reads the mode or the snap count (verdict.py:12-13 says the same of the domain), so W13 sets `check_in_mode` to its own value (widening the CHECK in its revision) and fills `snap_count`/`missed_count`; the same four routes serve both. Event payloads carry `mode`.
5. **Event and projection shape.** Event types are the domain's kinds (`session_started`, `session_submitted`, `session_verified`, `session_disputed`, `session_missed`; planned_session.py:80-87) and `week_closed` (pact_week.py:73-78), as pacts do (services/api/AGENTS.md, Pact commands). Payload: ids, instants, `mode`, `by` (null for auto), `reason` code for missed, never the dispute text (W3 decision 6, planning/commands.py:5-6). The dispute text is a column.
6. **Concurrency.** Take `lock_week` first (as `_locked_session`, commands.py:365-380), then re-read the session and decide. Member commands and all tick steps of one week serialise there. Each tick step lists candidates, then runs one `run_command` per candidate whose handler re-reads under the lock and raises `PlanningConflict` when nothing is left (no event, rollback; planning/tick.py:127-143).
7. **Auto-approve step.** Candidates: `submitted` sessions; handler checks `verdict_due(state, now, settings)` then `auto_verdict(..., reproof_limit=settings.reproof_limit)`; writes `verified`, `verdict_source='auto'`, `verified_by` NULL, event `session_verified` with `by: null`. A repeat finds status `verified` and the machine's `terminal_state` refusal; no event (AC-X3 test: run twice, compare tables, outbox and event count, as test_planning_tick.py:_state does).
8. **Missed step.** Candidates: `planned`/`due` sessions of locked weeks with `now >= day_close_at(scheduled_day, tz)`; `live` sessions are skipped, matching the machine (`(LIVE, MARK_MISSED)` -> `LIVE_SESSION`, planned_session.py:465; AC-5.5). Status `missed`, `missed_reason='day_ended'`, `missed_at`. A rescheduled session's `scheduled_day` is already moved (commands.py `move_session`), so the day is the current one.
9. **Week-close step.** Candidates: `locked` weeks of `active` pacts whose local week end has passed and whose every session is terminal (`verified`/`missed`). Handler: build `MemberTally` per current member from `week_plans.target` and counted `verified` sessions (rescued 0), then `close_week(state, tallies, now=..., week_end_at=..., rescue_deadlines=(), settings=...)`; on success set `pact_weeks.status` to the outcome, `closed_at`, `streak_after = next_streak(previous streak_after or 0, outcome)`, insert one `forfeit_entries` row per `members_short` member (UNIQUE `(pact_week_id, user_id)`; AC-5.8), event `week_closed` (week id, outcome, streak, short member ids). A second run: status no longer `locked`, `close_week` returns the machine's refusal, no event (week_close.py:117-124).
10. **Streak is a stored number on the closed week and replayable.** `fold_streak` over the pact's closed weeks equals the last `streak_after`; a test asserts that. No `streak_state` is served here (needs `StreakInputs`, streak.py:55-69).
11. **Notifications (D6: written, never sent).** `enqueue_push` on the command's `uow` (outbox.py:95-125): `verification_pending` to the partner at submit (`end`), `proof_approved`/`proof_disputed` to the owner at the partner's verdict; `dedupe_key` `<trigger>:<session_id>:<recipient_id>` (outbox.py:79-81), quiet policy `hold`, name via `PARTNER_FALLBACK` (planning/tick.py:61). Triggers exist in the catalogue (push_copy.py:235-279). Not enqueued: `session_missed` (its action is `rescue`, push_copy.py:310-311, and rescue is out), `week_closed` (not asked), and anything for auto-approval (Open Decision 3).
12. **Grants and the matrix.** `ct_api` today cannot update `planned_sessions.status` (0005_planning.py:124); revision 0006 grants it UPDATE on the new and status columns. `ct_jobs` gets UPDATE on the same, `SELECT (forfeit_text)` on `pacts`, UPDATE `(closed_at, streak_after)` on `pact_weeks`, SELECT/INSERT on `forfeit_entries`. `ct_readonly` reads every new column except `dispute_reason` and `forfeit_text`. `grants.py` `GRANTS` gets the same in the same slice (grants.py module docstring; `tests/db/test_grants.py`). `ct_erasure` unchanged.
13. **Revision 0006** (`down_revision "0005"`), expand only, frozen-history literals, `_SCHEMA_CREATE_GRANT`/`_REVOKE` around `ALTER TABLE forfeit_entries OWNER TO ct_owner` as 0005 does (0005_planning.py:160-185), no application import (`tests/test_alembic_revisions.py:33-44`). Adding columns to existing tables needs no owner change. Downgrade revokes the new grants and drops the columns and table. Pins to move: `"0005"` -> `"0006"` in test_identity_migration.py:203, test_migration.py:116, test_outbox_migration.py:90,131, test_pact_migration.py:126, test_planning_migration.py:97,219, test_migration_admin.py:113,138 and its docstring/param list (:6, :192-195, add `0006-without-schema-create`), and `test_layout.py:44` is ADRs, unaffected.
14. **Settings.** Two new keys, proposals: `reproof_limit: int = 1` (the machine takes it as a parameter because no key exists, DECISIONS line 141: "Callers pass 1 until a settings slice adds a key"; a bare `1` in new code would trip `LIT001`, scan.py header) and `dispute_reason_max_chars: int = 200` (the HTTP cap, as `plan_label_max_chars` caps a label). `tests/test_settings.py` `EXPECTED` gains both and the count goes 83 -> 85 (test_settings.py:118). New code must contain no numeric literal equal to a settings default (`LIT001`).
15. **Contracts.** Regenerate with `npm run generate -w @cotraining/contracts` (packages/contracts/AGENTS.md); `SessionResponse` gains `started_at`, `ended_at`, `check_in_mode`, `snap_count`, `verdict_source`, `dispute_reason` (visible to both members), and `WeekResponse` gains `closed_at` and `streak` (null until closed). `apps/` is not edited; `check.mjs` runs mobile typecheck, so added fields must be additive.
16. **Verification.** `node scripts/check.mjs --full` with the slice staged. Negative controls as the task states: (a) remove the `_verifier_refusal` effect by letting the owner pass as actor in the handler (the AC-5.1 test must fail); (b) delete the status guard / re-read in the auto-approve and missed steps, run each twice (the AC-X3 tests must fail); restore with `git checkout --`.

## Evidence

### Codebase

- cotraining-D8 amends the plan: "a planned session is started and ended by hand and submitted with no photo, the partner approves or disputes it, and auto_verdict, week close and the streak run on it" (platform delivery/cotraining/decisions/2026-12-21-1.md, decision line); WAVE-PLAN change 8 names this slice (delivery/cotraining/build/WAVE-PLAN.md:27).
- SPEC AC-5.1, 5.3, 5.5, 5.7, 5.8, X3 (delivery/cotraining/SPEC.md:176, 178, 180, 182, 183, 106). AC-4.15 (SPEC.md:172): one re-proof by a new Start until the end of the day; a second dispute or the day ending gives `missed`.
- `domain/planned_session.py:108-170` commands; `:325-335` `_end` (below `session_min_minutes` becomes `missed`, else `submitted`, `ended_at`); `:338-376` verifier refusal, `_approve`, `_auto_approve` (`by=None`); `:379-397` `_dispute` (`REASON_REQUIRED`; second dispute -> `DISPUTED_AGAIN`); `:400-420` `_expire_dispute`, `_mark_missed`; `:437-470` rule rows; `:515-528` `decide(..., reproof_limit)`.
- `domain/verdict.py:33-52` `verdict_due`, `auto_verdict`; `:55-60` `snap_counts_consistent` true for `0+0==0`.
- `domain/week_close.py:60-79` `validate_tallies` (target within 1..6, rescued <= `rescues_per_week`), `:81-86` `week_outcome`, `:89-91` `members_short`, `:99-124` `close_week` (non-locked state goes to the machine first: second close is `terminal_state`; `rescue_deadlines` may be empty).
- `domain/streak.py:37-44` `next_streak`, `:54-59` `fold_streak`.
- `domain/pact_week.py:66-71, 100-111, 124-130` week states, `Close(outcome)`, rules; `ck_pact_weeks_status` already allows `succeeded`/`failed` (0005_planning.py:59-61).
- `app/planning/tick.py:102-143, 224-292` candidates, `_attempt`, handler pattern, lock step enqueueing in the same transaction.
- `app/planning/commands.py:85-108` `open_week`; `:~345-380` `_visible_session`, `_locked_session`; `:382-480` reschedule pattern.
- `app/ports.py:498-551` `PactWeekRecord`, `PlannedSessionRecord` (no status-progress fields), `PlanningStore` (no session update method except `move_session`); `PlanningPact` has no `forfeit_text`.
- `adapters/db/planning.py:47-140` statements; `lock_week` is `FOR UPDATE`; `tests/fakes.py:306-420` `InMemoryPlanningStore`, `PlanningTables` (the fakes need the same new methods).
- `adapters/db/grants.py:224-262` planning matrix; `planned_sessions` API update is `{scheduled_day, slot_start_at, rescheduled_from}` only, JOBS is `_api()` (select/insert).
- `app/outbox.py:95-125` `enqueue_push`; `domain/push_copy.py:39-61` triggers, `:235-279` verification/approved/disputed copy, `:310-345` missed/week_closed copy.
- `jobs/tick.py:34-47, 66-88` the planning step runner and `beat_loop`; `composition.py:130-147` `build_planning_tick` (None without a database).
- `http/planning.py:103-167, 270-285` session routes and `session_response`; `http/deps.py:80-86` `require_session_member`.
- `settings.py:152-155` planning keys; DECISIONS line 141 (re-proof limit has no key) and the W6 decisions (docs/DECISIONS.md, "W6 decisions (slice wp3-planning-api, 2026-12-26)", items 1-14; item 1 says `succeeded`, `failed`, `closed_at`, `rescue_used` "are W7's").
- THREAT-MODEL T20 (delivery/cotraining/THREAT-MODEL.md:87): auto-approval lets a session with nothing proven pass; for the manual loop this is every auto-approved session. Testers are David and synthetic accounts (D8), so accepted here, recorded in DECISIONS.

### External

- None. No vendor behaviour is relied on; no network was used.

### Conventions Observed

- One `run_command` per command, exactly one event, a refusal raised inside the handler (services/api/AGENTS.md Planning, Pact commands; app/events.py:102-137).
- Projection writes only through `uow.<port>`; outbox only through `enqueue_push` (AGENTS.md Outbox).
- Each new command adds a fake test and a database twin as `ct_api`/`ct_jobs` (`tests/app/test_planning_commands.py`, `tests/db/test_planning_events.py`); each new route is in the membership enumeration test.
- Numbers only in `settings.py`; `tests/test_settings.py` pins key names and count.
- Revisions are expand-only literals with the schema-CREATE grant/revoke around owner changes; the grant matrix in `grants.py` is edited in the same slice.
- Worktree text is LF (CLAUDE.md note in memory: Windows main is CRLF); not an issue for this slice's tests.

## Alternatives Evaluated

### Alternative A: a tick step moves `planned -> due` (a `session_became_due` event)

- Summary: add a fifth step that records `due`; start then requires `due`.
- Pros: the machine's event sequence is complete; matches W16's later `partner_due`.
- Cons: a user who taps Start at slot time is refused until the next 5-minute beat; one more idempotency test and event type with no consumer.
- Rejected because: the manual loop's only user is waiting on the tap (planned_session.py:281-285 lets `BecomeDue` and `Start` be decided back to back), and W16 can add the step when a consumer exists.

### Alternative B: derive everything from `domain_events` (no new session columns)

- Summary: project status, `ended_at`, verdict from the event stream on read.
- Pros: no session columns, no grants.
- Cons: the tick would scan the event store (the platform lesson: never read it whole); `planned_sessions.status` already exists as the projection and the W6 code reads it; the dispute text may not live in payloads.
- Rejected because: the existing design is projection tables written in the command's transaction (events.py:1-11).

### Alternative C: put the check-in on a new `session_checkins` table

- Summary: one row per start/end/verdict, one-to-one with `planned_sessions`.
- Pros: planning tables untouched; W13 can add snaps beside it.
- Cons: every read joins; the machine state (`status`) would live in two places; a second table's grants.
- Rejected because: the session is one state machine with one status; columns on `planned_sessions` keep it so. Open to the planner if review prefers the split; the routes and rules do not change.

### Alternative D: `close_week` waits for rescue windows (`rescue_deadlines = missed_at + rescue_window_hours`)

- Summary: follow AC-5.6 now.
- Pros: no later behaviour change when rescue lands.
- Cons: delays every week's close and the streak by 24 hours for a rescue nobody can use before the rescue slice.
- Rejected because: rescue is out of scope; the parameter exists (week_close.py:99-107) and the rescue slice passes the deadlines (Open Decision 4).

### Alternative E: add the streak and forfeit as events only

- Summary: `week_closed` payload holds the streak and forfeit rows are not stored.
- Pros: no table.
- Cons: AC-5.8 asks for entries a user can later settle; nothing could read them, and a payload may not carry forfeit text.
- Rejected because: a `forfeit_entries` row with a unique `(pact_week_id, user_id)` is also the idempotency guard (AC-X3).

## Open Decisions for the User

1. **Closure guard: auto-end of a forgotten `live` session.** A manual session never ended blocks the week close (a `live` session is not terminal, and `(LIVE, MARK_MISSED)` is refused). Recommended: add an auto-end step that applies `End(at = started_at + session_max_hours)` (settings.py:78, an existing key; the machine already names "the auto-end worker", planned_session.py:124-128), idempotent, with its own test. Alternative: leave it out and accept that a forgotten session stalls its pact's week until fixed by hand. Included in the recommended scope.
2. **Closure guard: a `disputed` session.** After a dispute the owner may re-proof once (a second `start` is the machine's `_reproof`, `reproof_limit` 1) or the session stays `disputed` until the day end, when `ExpireDispute` makes it `missed` (AC-4.15). Recommended: expose re-proof through the same `/start` route and add an expire-dispute tick step (one more AC-X3 test). Alternative: no re-proof, expire only. Included in the recommended scope.
3. **Copy for an auto-approved session.** `proof_approved` says "{partner} approved your session" (push_copy.py:250-264), false for an auto verdict, and the catalogue has no auto trigger. Recommended: enqueue nothing for an auto-approval now; a W16 copy slice adds a trigger. Alternatives: enqueue `proof_approved` anyway (misleading), or add a catalogue trigger here (touches push_copy and its tests, not in the file list).
4. **Rescue and week close timing.** Recommended: close at the week end plus all sessions terminal, with `rescue_deadlines=()`; the rescue slice adds `rescue_deadline(missed_at)`. Consequence: a rescue slice landing later changes when weeks close.
5. **Paused or ended pacts.** W6 decision 13 left "what a pause does to a week's target" to week close. Recommended: close only weeks of `active` pacts (the existing `active_pacts()` source); a week locked when a pause began stays `locked` until the pact is active again. A product rule for David if he wants pause weeks excused or failed.
6. **Streak and `streak_state` on the read side.** Recommended: serve `closed_at` and `streak` on the week view only; `streak_state` and a pact-level streak (wp8 decision 2, mobile shell shows a placeholder) are the mobile slice's ask.
7. **Dispute text visibility.** Recommended: both members see `dispute_reason`; `ct_readonly` never does. 
8. **A verification push for a re-proof.** `dedupe_key` has one slot for the entity, so a second `verification_pending` for the same session is deduplicated away. Recommended: accept (one nudge per session); W16 owns richer nudges.

## Potential Next Research

- `wp5-verify-reproof` (W13): how snaps, `missed_count` and the `check_in_mode` widening join the same approve/dispute routes. Reference: Selected Approach item 4, verdict.py:55-60.
- Rescue (AC-5.6): `rescue_deadlines`, the `session_missed` push whose action is `rescue`. Reference: week_close.py:94-124.
- W16 triggers: `partner_due`, `slot_starting`, `day_ending` (a `session_became_due` event), `week_closed` push. Reference: push_copy.py:39-61.
- Slow-verifier reliability drop of AC-5.3 has no formula (reliability.py docstring); not modelled here.
