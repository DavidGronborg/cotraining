<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-report-block-admin-r2 | agent: research:wp9-report-block-admin-r2 -->
# Research: wp9-report-block-admin-r2 (rework round 2 of reports, blocks, admin claim, legal_holds)

**Commit:** 09966081dc4bbc1d09c171593acfd3a3f0854799 (main; the slice is staged, uncommitted, on top of it)
**Branch:** run/wp9-report-block-admin-r2
**Repo:** cotraining (worktree C:/dev/af-wt/wp9-report-block-admin-r2; external repository C:/dev/cotraining, its CLAUDE.md governs: `node scripts/check.mjs`)
**Date:** 2026-12-28

Rework round 2 of the CoTraining slice wp9-report-block-admin (cotraining-D9 pulled AC-9.1 forward; D6 bounds hold). The latest review (`.rpi-tracking/reviews/2026-12-28/wp9-report-block-admin-review.md`, round 2) is Needs Rework with two Majors (F-M3 renew re-forms a blocked pair, F-M4 a block ends one pact only) and Minors F-m12 to F-m21. This research reads the staged code, confirms each cause with a citation, and selects one fix per item so the planner need not re-investigate. No code is written.

## Scope and Success Criteria

- Scope in: the four Majors named by the task, mapped to the review (task items 1 and 2 are F-M3 and F-M4; items 3 and 4 are round-1 F-M1 and F-M2, already fixed in the staged tree, see Evidence "Already met"), and the listed Minors. File ownership as round 1 (services/api trust and pact code and tests, migration 0009, apps/mobile admin, pact profile, report UI, session store, the slice's DECISIONS section). Migration stays 0009 (0010 is the erasure slice's).
- Scope out (named follow-ups): admin queue paging (RT6/RT42), `getReport`'s caller, the Google admin path in screen tests as a *behaviour* change (only the test is in), the erasure slice reading `legal_hold` through a port (F-m20: name it, do not build it), `scripts/spikes/`, `infra/`, any camera, media, push, realtime, deploy, az, gh, eas or remote.
- Assumptions:
  - The task's list was written from an older review: its items 3 and 4 are the round-1 Majors that the staged tree fixes. "Fix every major and keep every earlier fix" is read as: fix F-M3 and F-M4, keep F-M1 and F-M2 (and harden their tests).
  - "week_recap guards pact_ended sessions" is read as: the guard exists (`stats/service.py:277-285`); the round adds a test that a session in a *second* pact ended by the pair-level block is also not counted, no new production code expected. If the author meant a closed-week guard, that is the named follow-up "recapping an ended pact's open week" (DECISIONS follow-ups), and stays one.
  - The shared compose Postgres may be used by sibling slices: SQLSTATE XX000 on `ct_owner` is a concurrent run; wait and rerun, and note it.
- Success criteria for this research:
  - The planner can begin without re-investigating: every fix names the file, the seam and the test.
  - One approach is selected per defect, with the lock order argued where a race is fixed.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp9-report-block-admin-r2 --repo C:/dev/af-wt/wp9-report-block-admin-r2` with the terms `lock_open_weeks` and `shared_pacts` (names this round would add): 0 hits. A run with `blocked_between` and the phrase "rework round 2" hit 17 pickaxe and 37 head-file hits, all dispositioned unrelated or related: the phrase hits are other slices' changes logs ("rework round 2" is generic), and `blocked_between` is round 1 of this same slice (the staged tree). `git branch -a` shows `run/wp9-report-block-admin` (round 1, unlanded, this slice's parent) and `run/wp9-report-block-admin-r2` (this worktree). No same-change hit.
- Task kind: change - STAGE-INPUT `taskKind`: the task hardens an existing feature (the staged W10 trust slice).
- Premise: CONFIRMED - for the two open Majors, with citations below: renew copies members with no block check (`services/api/cotraining/app/pact/commands.py:487-490`; the only `blocked_between` call is `:298`); block ends the route pact only (`:416-455`, one `lock_pact` through `_member_pact` at `:169`, one `update_pact` at `:426`). For the Minors: place_hold has no status check (`app/trust/commands.py:261-293`); a lost duplicate with the first report closed answers 404 (`:170-175`); the unique index ignores `reason` (`alembic/versions/0009_reports_blocks.py:78`, `adapters/db/trust.py:33`); `adminErrorKind` maps every 404 to signed-out (`apps/mobile/lib/api/admin.ts:105-111`). NOTE for the planner: the task's item 3 (admin token not cleared on member sign-out) is already satisfied at this commit (`apps/mobile/lib/auth/session.ts:330-336`, tests `session.test.ts:365-396`) and item 4 is satisfied for the profile report (`app/trust/commands.py:82-85`); only the session report after a block is open (F-m19, see below). These two task claims are contradicted by the code in the helpful direction (already fixed), they are not premises the new work rests on, so this does not block.

## Research Questions

1. Where do pacts form or keep running for a pair, so a pair-level block covers all of them? (F-M3, F-M4)
2. How can a block end every shared running pact in one transaction, with one event, without a lock-order deadlock?
3. How can a Start racing a block never leave a live session? (F-m12)
4. How does "block then report" resolve for a profile and a session, including the pact the block ended? (task item 4, F-m19)
5. What is the smallest fix for: place_hold on a closed report, a duplicate losing its race, a second report with a different reason? (F-m13, F-m14, F-m21)
6. How can the mobile client keep a gone report (404 on a command) apart from signed-out, given the server's shared 404? (RT24 follow-through, task)
7. Which tests and negative controls does each fix need, including at least one mobile test? (F-m15 to F-m18)

## Selected Approach

One change set, nine fixes, no schema change beyond editing the not-yet-released migration 0009 (one index), no contract change.

**A. A block is pair-level (F-M4).** `PactService.block` collects the shared pacts, ends each, writes the one `blocks` row, ends every live session of each, and writes one `user_blocked` event whose payload gains `pact_ids` (all ended pact ids, route pact first); `pact_id` stays the route pact. Shared pact = a pact in `uow.pacts.list_pacts_for(user_id)` (current membership) whose status is pending, active or paused and in which `find_membership(pact.id, partner)` is current. No new store method for the pact set. The domain `Leave` is decided per pact (`_decide`, `:174-181`; `Leave` is allowed from pending, active and paused, terminal from completed and ended, `domain/pact.py:387-415`), so a completed unrenewed pact is not ended (history, and renew now refuses it, B below). Record in DECISIONS: a block is pair-level; completed pacts stay as history.

**B. Renew refuses a blocked pair (F-M3).** In `renew`, after the ended check and before any write, if `uow.trust.blocked_between` is true for the two current members, raise `PactConflict(PactHandlerCode.PARTNER_LEFT.value)` (the code an ended pact already answers, `:471-472`; discloses nothing, as `accept_invite` answers a bad code, `:298-299`). Pair loop over `_current(members)`, same shape as `:297-299`.

**C. A Start racing a block cannot leave a live session (F-m12).** Add `PlanningStore.lock_open_weeks(pact_id)` (`SELECT ... FROM pact_weeks WHERE pact_id = :id AND status = 'locked' ORDER BY id FOR UPDATE`) and call it in `block` for each pact being ended, before `live_sessions_of`. Argument: `locked_session` locks the week first and *then* reads the pact (`checkin/commands.py:268-270`), so a Start that gets the week lock first commits its live session before the block reads live sessions (READ COMMITTED), and the block ends it; a block that gets the week lock first commits the pact as ended before the Start re-reads it, and `require_open` refuses (`:253-256`). Lock order is pact then weeks (by id) for a block; Start takes a week and never a pact, tick takes one week at a time (`checkin/tick.py:377`), `_due` takes a pact only (`pact/commands.py:502`): no cycle. `ct_api` holds `UPDATE (locked_at, status)` on `pact_weeks` (`alembic/versions/0005_planning.py:120`), so `FOR UPDATE` is permitted, as `lock_week` already relies on. To keep two crossed blocks (A blocks B in P1 while B blocks A in P2) from deadlocking on the pact rows, lock the candidate pacts in id order first (read the candidates unlocked, `lock_pact` each in sorted order, then run `_member_pact`'s checks), and re-check membership under the lock.

**D. Block then report, session path (task item 4, F-m19).** The profile path already resolves through the blocker's `blocks` row (`app/trust/commands.py:82-85`). For a session, extend `_session_pact` (`:88-107`): a reporter who is no longer a current member is accepted when the reporter blocked the session's owner (`uow.trust.find_block(reporter, session.user_id)`) and the reporter has a membership row, current or left, in the session's pact (`uow.pacts.members(pact.id)`, which returns left rows too, `adapters/db/pacts.py:236-238`). The week-lock and `started_at` rules stay. Because the block is pair-level (A), this also covers the second pact. Record the rule in DECISIONS (new 17): a member who blocked a person may still report that person's profile and any checked-in session from a pact they shared; the blocked person is still a current member of the ended pact and reports through the ordinary path.

**E. Report hardening (F-m13, F-m14, F-m21).**
- place_hold on a closed report is allowed and documented: a hold exists to preserve evidence and a legal request can arrive after the review closes (`legal_holds` is keyed by target, DECISIONS 11, not by report status). Docstring on `place_hold` and a service test that places and releases a hold on a closed report. (Alternative F, refuse, is recorded below.)
- A duplicate that loses its race and finds no open report (it closed in between) re-runs the command once, so the caller gets a fresh receipt, not 404 (`:170-175`). If the second pass is a duplicate again the open one is found and its receipt answered. The comment "the caller may report again" then becomes true by construction.
- A second report on the same open target with a *different* reason is recorded: widen `ux_reports_open_target` to `(reporter_id, target_kind, target_id, reason) WHERE status = 'open'` in 0009 (the migration is unreleased, expand-only and still head), change `_INSERT_REPORT`'s `ON CONFLICT` target to match (`adapters/db/trust.py:33`), make `find_open_report` take the reason (`ports.py:918`, `adapters/db/trust.py:173`, `tests/fakes.py:637-644`), and update `test_reports_migration.py:102` and the decision-3 text. The same reason on the same open target stays the idempotent receipt. The hold stays keyed by target (decision 11), so two reports share one hold, already tested.

**F. Mobile: a gone report is not signed-out (RT24).** The server answers the same 404 body for a missing claim and a gone report (`http/deps.py:96-112`, `http/admin.py:76`; ARCHITECTURE 6 forbids telling them apart), so the client cannot tell from one response. The split is by where the 404 arrives: a 404 on the queue read (`listReports`) is `signed-out`; a 404 on a command (close, hold, release) is `gone`. `adminErrorKind(err, source)` gains the source (`'queue' | 'command'`) and a `gone` kind; the row shows the existing command-error line for `gone` and does not clear the token, and `useAdminCommand` already reads the queue again on settle (`features/admin/queries.ts:67-72`), so a lost claim surfaces as a 404 on that read and signs out one request later, while a gone report simply leaves the list. No server change, no new copy (the closed copy vocabulary has `admin.commandError`). Update `admin.ts` header and the decision-13 sentence "any 404 from an admin call clears it".

**G. Mobile and test hygiene (F-m15 to F-m18, RT-minor).** Screen tests: render and press the Google admin sign-in path (mock `googleAvailability` as `ready` and `useGoogleSignIn` `ready: true` for that case, `AdminReportsScreen.test.tsx:31-34`); press the disabled Close and assert `closeReport` is not called (`:153`); split the command-404 case into "gone report keeps the token and reads the queue again" and "claim lost: the queue read answers 404, the token is null and the sign-in shows" (this replaces the title claim of RT37 truthfully). `session.test.ts`: an `afterEach` that clears `useAdminSession` (the file has none; the manual clear at `:395` is skipped when a test fails). The screen test already clears in `afterEach` (`:75-77`). Existing tests for Block on a paused pact, the partner-who-left absence, the command-error line and the 409 path exist (changes log Rework 2, F-m6, F-m8, F-m9, F-m3); keep them, do not duplicate.

**H. week_recap.** No production change expected (guard at `stats/service.py:277-285`, test and control a2 exist). Add one test that a session ended by the block in a second ended pact is excluded from `missed` (reuse the pair-level setup from A). See Assumptions.

**Rationale:** Every defect found has the same root the review names: a block was built as a Leave of one pact and each path that forms or keeps a pact for the pair must consult the pair (`failure analysis`, review). A fixes the keep-running path, B the form path, C closes the one window A leaves open, D and E finish block-then-report and the race Minors. F uses information the client has (which call failed) rather than inventing a server signal the architecture rules out. Every change is inside the files round 1 owns.

**Pattern reference:** pair loop over current members and `InviteNotFound`-style non-disclosing refusal: `services/api/cotraining/app/pact/commands.py:297-299`; per-session end through `decide_session(... EndForPact ...)`: `:435-447`; `lock_*` plus `FOR UPDATE` text SQL: `services/api/cotraining/adapters/db/planning.py:74`, `:197-206`.

**Implementation impact (preview, not a plan):**

- `services/api/cotraining/app/pact/commands.py` (block over shared pacts, renew guard, lock order, module and method docstrings)
- `services/api/cotraining/app/ports.py`, `adapters/db/planning.py`, `tests/fakes.py` (`PlanningStore.lock_open_weeks`; `find_open_report` with reason)
- `services/api/cotraining/app/trust/commands.py` (`_session_pact`, duplicate retry, place_hold docstring, module doc)
- `services/api/cotraining/adapters/db/trust.py`, `alembic/versions/0009_reports_blocks.py`, `tests/db/test_reports_migration.py`, `tests/db/test_trust_store.py` (index with reason)
- Tests: `tests/app/test_pact_commands.py` (renew after block, two-pact block, crossed blocks, lock order spy), `tests/app/test_trust_commands.py` (session report after block, closed-report hold, duplicate retry, different reason), `tests/app/test_stats_service.py` (second pact), `tests/http/test_report_routes.py` or `test_pact_routes.py` (the HTTP round trip for the session report and the two-pact block), `tests/db/test_trust_events.py` (payload `pact_ids`), `tests/db/test_planning_store.py` (`lock_open_weeks` locks)
- `apps/mobile/lib/api/admin.ts`, `admin.test.ts`, `features/admin/AdminReportsScreen.tsx`, `AdminReportsScreen.test.tsx`, `lib/auth/session.test.ts`
- `services/api/AGENTS.md`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` (decisions 3, 5, 7, 13 amended; new 17 block is pair-level, 18 renew refused for a blocked pair, 19 block then report for sessions, 20 place_hold on a closed report and duplicate/reason rules; heading "Rework round 2"), `.rpi-tracking/changes/...` (changes log with the negative controls)

## Evidence

### Codebase

All citations at commit 09966081 plus the staged slice, worktree C:/dev/af-wt/wp9-report-block-admin-r2.

- `services/api/cotraining/app/pact/commands.py:487-490` - `renew` inserts a `PactMemberRecord` for every `_current(members)` of the completed pact; no `blocked_between` call. `:297-299` is the only caller of `blocked_between` in the pact service.
- `services/api/cotraining/app/pact/commands.py:408-457` - `block`: `_member_pact` locks the route pact (`:419`, defined `:161-172`), `Leave` decided once (`:425`), one `update_pact` (`:426`), one `update_member` (`:428`), one `insert_block` with the route `pact_id` (`:429-433`), `live_sessions_of(pact_id)` for that pact only (`:435`), one event (`:448-454`).
- `services/api/cotraining/domain/pact.py:387-415` - `Leave` allowed from pending, active, paused; terminal from completed and ended.
- `services/api/cotraining/adapters/db/pacts.py:248-250`, `:97-101` - `list_pacts_for` returns pacts of current memberships (`left_at IS NULL`), ordered by `created_at, id`; `:236-238` `members` returns every row, left ones included; `:240-243` `find_membership` current only.
- `services/api/cotraining/adapters/db/trust.py:78-81` - `blocked_between` checks both directions; `:83-86` `find_block` one direction; `:68-71` `_INSERT_BLOCK ON CONFLICT (blocker_id, blocked_id) DO NOTHING`.
- `services/api/cotraining/app/checkin/commands.py:261-273` - `locked_session` reads the session, locks the week, then re-reads the session and the pact (`:268-270`); `:253-256` `require_open` refuses a non-active pact; `:306` `_member_session` calls it. So a Start's pact read is after its week lock.
- `services/api/cotraining/adapters/db/planning.py:197-206` - `_LIVE_OF` locks live session rows only (`FOR UPDATE OF s`); a session not yet live is not locked, which is the F-m12 window. `alembic/versions/0005_planning.py:119-120` - `ct_api` has `SELECT, INSERT` and `UPDATE (locked_at, status)` on `pact_weeks`.
- `services/api/cotraining/app/checkin/tick.py:377` - tick locks one week at a time; `pact/commands.py:502` - `_due` locks a pact only; no path locks a pact while holding a week.
- `services/api/cotraining/app/trust/commands.py:70-85` - `_profile_pact`: current membership of the target, else the reporter's `find_block` row. `:88-107` - `_session_pact`: `pact.member(reporter_id) is None` refuses, and `PlanningStore.pact` lists current members only, so a blocker (whose `left_at` the block set) gets 404 (F-m19).
- `services/api/cotraining/app/trust/commands.py:142-176` - file: `find_open_report` then `insert_report` (`False` on conflict); `:170-175` on `_Duplicate` re-reads the open report and raises `ReportTargetNotFound` when none.
- `services/api/alembic/versions/0009_reports_blocks.py:78-79` and `adapters/db/trust.py:33-34` - the open-report uniqueness and its `ON CONFLICT` target are `(reporter_id, target_kind, target_id) WHERE status = 'open'`; `reason` is not part of it. `tests/db/test_reports_migration.py:102` asserts the index name on a violation.
- `services/api/cotraining/app/trust/commands.py:261-293` - `place_hold` locks the report, never reads `status`; the hold is keyed by `report.target_id` (`:271-278`).
- `services/api/cotraining/http/deps.py:96-112` and `http/admin.py:76,98,114,132,150` - every admin refusal and `ReportNotFound` is the same 404 with `NOT_FOUND`.
- `apps/mobile/lib/api/admin.ts:105-111` - `adminErrorKind`: `err.status === 404` is `signed-out` for every caller; header comment `:1-8` already says the app cannot tell the two apart.
- `apps/mobile/features/admin/AdminReportsScreen.tsx:128-135,188,196-199` - the row signs out on a command 404, the queue on a list 404; `features/admin/queries.ts:67-72` reads the queue again on every settle.
- `apps/mobile/features/admin/AdminReportsScreen.test.tsx:31-34` - Google mocked `not-configured` and `ready: false` for every case; `:75-77` `afterEach` clears the admin store; `:183-190` the command-404 case asserts only the sign-in view; `:148-160` the disabled Close is asserted by `accessibilityState` but never pressed.
- `apps/mobile/lib/auth/session.test.ts:365-396` - the F-M1 cases; no `afterEach` in the file (only a manual `clear()` at `:395`).
- `services/api/cotraining/app/stats/service.py:277-285` - `missed` excludes `pact_ended`; `tests/app/test_stats_service.py` holds `test_the_recap_does_not_count_a_session_a_block_ended_as_missed`.
- `services/api/tests/app/test_pact_commands.py:443-516` - the block tests, including the exact payload pin `{"pact_id", "user_id", "blocked_id", "ended_session_ids"}` at `:452-457`; adding `pact_ids` changes that pin and `tests/db/test_trust_events.py:180`.

#### Already met (keep, do not redo)

- Task item 3 / F-M1: `apps/mobile/lib/auth/session.ts:330-336` subscribes and clears `useAdminSession` on every step out of `signed-in`; changes log `## Rework 2` records control m1.
- Task item 4 / F-M2, profile path: `app/trust/commands.py:82-85`; tests `test_block_then_report_files_on_the_pact_the_block_ended`, `test_block_then_report_round_trip`; DECISIONS 14.
- Admin command-error line and 409 path, Block on a paused pact, partner-who-left absence: tests exist (changes log Rework 2, F-m6, F-m8, F-m9).

### External

None needed. The work is internal; no SDK or service behaviour is claimed.

### Conventions Observed

- Non-disclosing refusals reuse an existing code: `InviteNotFound` for a blocked pair (`pact/commands.py:298-299`), the shared admin 404 (`http/deps.py:96-112`).
- One command, one event, a payload of ids and codes only (`app/trust/commands.py:60-67`, `pact/commands.py:448-454`).
- Text SQL with `ON CONFLICT ... DO NOTHING RETURNING` and a boolean result, never a unique-violation catch (`adapters/db/trust.py:30-34,68-71`).
- Fakes in `tests/fakes.py` mirror each store method; a new port method needs its fake in the same change (`tests/fakes.py:603-612,637-644`).
- Negative control: patch one line, run the named tests, restore from saved bytes and check the sha256 (changes log Rework 2 `### Rework 2 validation`).
- A source-text test folds `\r\n` first (worktree LF versus main CRLF) - not touched here, noted for any new text test.

## Alternatives Evaluated

### Alternative A: Block per pact (record a decision instead of fixing)

- Summary: keep `block` as is and write that a block is per pact (review F-M4 option b), with a test that the other pact survives.
- Pros: no code; smallest diff.
- Cons: contradicts W10 decision 7 and the pair-level `blocks` row and `blocked_between` (`adapters/db/trust.py:78-81`); B keeps seeing A's sessions and pushes in the other pact; the task says "a block is pair-level".
- Rejected because: the task states the rule and the review says option (a) matches decision 7.

### Alternative B: Lock the weeks in Start (a pact lock in `locked_session`) instead of `lock_open_weeks` in block

- Summary: make every session command take the pact lock after the week lock.
- Pros: the pact row is the single serialisation point.
- Cons: week-then-pact order against block's pact-then-week would deadlock if block ever takes a week; adds a lock to every check-in command (`checkin/commands.py:261-273`) for a narrow window; touches code outside the slice's files.
- Rejected because: C touches only the block path and keeps one direction of lock order.

### Alternative C: Refuse a Start on a blocked pair in `CheckInService.start`

- Summary: check `blocked_between` for the session's pact members in Start.
- Pros: cheap.
- Cons: it checks the same pact state `require_open` already checks, after the same unlocked read; it does not close the window and adds a block query to every Start.
- Rejected because: the race is a lock-order problem, not a missing check.

### Alternative D: Update the first report's reason on a second report

- Summary: a second report with a new reason rewrites the open report.
- Pros: one row per target.
- Cons: needs an `UPDATE (reason)` grant on `reports` (`ct_api` updates close columns only, DECISIONS 12), changes a filed record, and loses the first reason.
- Rejected because: it breaks the append-only intent of a report and widens grants.

### Alternative E: Server tells a gone report apart from a missing claim

- Summary: give the 404 a different body per cause.
- Pros: the client could read it directly.
- Cons: ARCHITECTURE 6 and `tests/test_openapi_auth.py` (HIDDEN_PREFIX) require one shared 404 so the admin surface is not revealed.
- Rejected because: it breaks the hidden-surface rule; F gets the same result from which call failed.

### Alternative F: place_hold refuses a closed report (409 `report_closed`)

- Summary: reuse `TrustCode.REPORT_CLOSED` for a hold on a closed report.
- Pros: one more refusal, one test, matches `close`.
- Cons: a legal request after the review would need a new report; the hold is keyed by target, not by report (DECISIONS 11).
- Rejected because: the review accepts "document why not"; allowing is the safer default for evidence. David may overturn it (Open Decisions).

### Alternative G: A duplicate that lost to a closed report answers the closed report's receipt

- Summary: return the closed report's id.
- Pros: no second pass.
- Cons: the caller's report is silently not filed, which is the opposite of what the caller asked; needs a new store query.
- Rejected because: re-running the command files the report the caller asked for.

## Open Decisions for the User

- place_hold on a closed report - allow and document (recommended, E) or refuse with 409 `report_closed` (Alternative F). Low stakes; the planner takes the recommendation.
- Second report with a different reason - recorded as its own row by widening the open-report index in 0009 (recommended) or kept as the first receipt with a decision saying the reason is dropped. Needs a 0009 edit; 0009 is unreleased and unlanded, so no data exists. Recommendation: record it.
- Completed (unrenewed) pacts of a blocked pair are left as history and renew is refused, not ended - confirm (recommended) or end them too.
- Gone-report copy reuses `admin.commandError` (recommended, closed copy vocabulary) or gets its own line.
- Whether a user may hold more than one running pact (W5 decision 9) stays open for David; this round makes the block safe whichever way he decides.

## Potential Next Research

- Admin queue paging and a rate limit on admin sign-in (RT6/RT42/RT35) - Reason: scale and abuse before real users. Reference: review Follow-Up Work.
- The erasure slice reading `legal_holds` through a port (wp9-erasure-export-retention-r2) - Reason: until it reads the hold, "On hold" freezes nothing (F-m20, RT3). Reference: `app/trust/commands.py:261`, `adapters/db/grants.py:401`.
- Recapping an ended pact's open week - Reason: the follow-up named in DECISIONS (W10 follow-ups). Reference: `app/stats/service.py:248`.
- Revoking an admin by allow-list removal (RT7, RT34) - Reason: today only token expiry revokes; worth one decision line. Reference: `http/deps.py:96-112`.
