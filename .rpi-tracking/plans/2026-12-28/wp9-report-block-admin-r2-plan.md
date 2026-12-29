<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-report-block-admin-r2 | agent: plan:wp9-report-block-admin-r2 -->
# Implementation Plan: wp9-report-block-admin-r2 (rework round 2: a block is pair-level, renew and Start respect it, report hardening)

**Research:** `.rpi-tracking/research/2026-12-28/wp9-report-block-admin-r2-research.md`
**Date:** 2026-12-28
**Task kind:** change - hardens the staged W10 trust slice (STAGE-INPUT `taskKind`); the latest review is Needs Rework on F-M3 and F-M4.
Recurrence verdict: DOWN - the class "a pair-level block consulted on one pact path only" goes down because every path that forms or keeps a pact for the pair (accept, renew, block, Start) is swept in one change and each path gets a service test with a recorded negative control.

Repository: the external repo `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp9-report-block-admin-r2` (branch `run/wp9-report-block-admin-r2`). Its `CLAUDE.md` governs: the one verification command is `node scripts/check.mjs`. All paths below are relative to that worktree. Start gates (research `### Start Gates`): Already shipped NO, Task kind change, Premise CONFIRMED; nothing blocks.

## Overview

Fix review majors F-M3 (renew re-forms a blocked pair) and F-M4 (a block ends one pact only), close the Start-versus-block race (F-m12), make block-then-report work for sessions (F-m19), harden report filing and holds (F-m13, F-m14, F-m21), split a gone report from signed-out on mobile, add the requested tests, and record the round as "Rework round 2" in the slice's DECISIONS section, keeping every round-1 fix.

## Objectives

### User Requirements

- "fix every major of the latest review and keep every earlier fix" — Source: task. Read (research Assumptions) as: fix F-M3 and F-M4; keep F-M1 and F-M2, already fixed in the staged tree.
- "(1) renew must not put a blocked pair back together: check blocked_between before copying members (W10 decision 7)" — Source: task; review F-M3.
- "(2) a block is pair-level: end every pending, active or paused pact the pair shares, not only the one in the route" — Source: task; review F-M4.
- "(3) clear the in-memory admin token on member sign-out" — Source: task. Already met (`apps/mobile/lib/auth/session.ts:330-336`, research "Already met"); keep it and harden its test hygiene (F-m18).
- "(4) block then report must work: a profile (and session) report of a member of a pact the reporter shared, including one ended by the block, resolves; record the rule in DECISIONS" — Source: task; profile path already met (`app/trust/commands.py:82-85`), session path is F-m19.
- "a Start racing a block cannot leave a live session" — Source: task minors; review F-m12.
- "place_hold refuses a closed report or documents why not, with a test" — Source: task; F-m13.
- "a duplicate report that loses its race answers the receipt, not 404" — Source: task; F-m14.
- "a second report with a different reason is recorded, not dropped" — Source: task; F-m21.
- "adminErrorKind keeps a gone report (404 on a command) apart from signed-out" — Source: task; RT24 follow-through.
- "week_recap guards pact_ended sessions" — Source: task. Guard exists (`stats/service.py:277-285`); add the second-pact test (research §H).
- "tests for Block on a paused pact with a partner, the partner-who-left block-open absence, the admin command-error line and 409 path, the disabled Close, admin store cleared in afterEach" — Source: task. The first three exist (research "Already met"); add the disabled-Close press (F-m17), the session.test.ts afterEach (F-m18), and the Google admin path and token-null asserts in the screen test (F-m15, F-m16).
- "Record the round in the slice's DECISIONS section as rework round 2" — Source: task.
- "Before review, give a negative control for each new test (including at least one mobile test) in the changes log" — Source: task.
- "Migration stays 0009; 0010 belongs to the erasure slice. Do not edit scripts/spikes/ or infra/." — Source: task.
- D6 bounds: no camera, media, push or realtime I/O; synthetic data only; no secrets; no deploy, az, gh, eas or git remote — Source: task.

### Derived Objectives

- One `user_blocked` event per block, payload gains `pact_ids` (route pact first); `pact_id` stays the route pact — Derived from: research §Selected Approach A; convention "one command, one event".
- Lock the candidate pacts in id order so two crossed blocks cannot deadlock — Derived from: research §Selected Approach C.
- A new port method has its fake in the same change — Derived from: research §Conventions Observed (`tests/fakes.py`).
- Name the follow-ups (admin paging, `getReport` caller, Google admin path behaviour, erasure reading `legal_hold` through a port) in DECISIONS — Derived from: task "Leave as named follow-ups"; review F-m20.

## Root Cause and Fix

N/A - task kind is change (hardening a staged, unlanded feature). The shared cause the review names, a block built as a Leave of one pact, is addressed by Phases 1 and 2.

## Context

### Files this plan touches

- `services/api/cotraining/app/pact/commands.py` — modify: `block` over every shared running pact, id-ordered locks, `renew` block guard, docstrings.
- `services/api/cotraining/app/ports.py` — modify: `PlanningStore.lock_open_weeks`; `TrustStore.find_open_report` gains `reason`.
- `services/api/cotraining/adapters/db/planning.py` — modify: `lock_open_weeks` SQL.
- `services/api/cotraining/adapters/db/trust.py` — modify: `_INSERT_REPORT` `ON CONFLICT` target and `find_open_report` with reason.
- `services/api/alembic/versions/0009_reports_blocks.py` — modify: `ux_reports_open_target` gains `reason` (migration stays 0009).
- `services/api/cotraining/app/trust/commands.py` — modify: `_session_pact` block path, duplicate retry, `find_open_report` call with reason, `place_hold` docstring, module docstring.
- `services/api/tests/fakes.py` — modify: fake `lock_open_weeks` (records calls), fake `find_open_report` with reason.
- `services/api/tests/app/test_pact_commands.py` — modify: renew-after-block, two-pact block, completed pact untouched, crossed blocks lock order, Start-race lock call, payload pin with `pact_ids`.
- `services/api/tests/app/test_trust_commands.py` — modify: session report after block, hold on a closed report, duplicate loses to a closed report, different reason recorded.
- `services/api/tests/app/test_stats_service.py` — modify: second-pact recap test.
- `services/api/tests/app/pact_support.py`, `trust_support.py`, `stats_support.py`, `planning_support.py` — modify only if a helper for a two-pact pair is needed (read first).
- `services/api/tests/db/test_planning_store.py` — modify: `lock_open_weeks` returns and locks the locked weeks.
- `services/api/tests/db/test_trust_store.py` — modify: two open reports with different reasons coexist; same reason conflicts.
- `services/api/tests/db/test_reports_migration.py` — modify: index definition with reason (`:102`).
- `services/api/tests/db/test_trust_events.py` — modify: payload pin with `pact_ids` (`:180`).
- `services/api/tests/http/test_report_routes.py` — modify: session report after block round trip.
- `services/api/tests/http/test_pact_routes.py` — modify: two-pact block round trip and renew-after-block 409.
- `apps/mobile/lib/api/admin.ts` — modify: `adminErrorKind(err, source)` with `gone`; header comment.
- `apps/mobile/lib/api/admin.test.ts` — modify: queue 404 vs command 404.
- `apps/mobile/features/admin/AdminReportsScreen.tsx` — modify: pass the source; `gone` shows the command-error line and keeps the token.
- `apps/mobile/features/admin/AdminReportsScreen.test.tsx` — modify: Google admin path, disabled Close press, gone vs claim-lost cases.
- `apps/mobile/lib/auth/session.test.ts` — modify: `afterEach` clearing `useAdminSession`.
- `services/api/AGENTS.md`, `apps/mobile/AGENTS.md` — modify: the block and admin-404 rules where they state them.
- `docs/DECISIONS.md` — modify: W10 section only; amend 3, 5, 7, 13; add 17 to 20 under "Rework round 2"; follow-ups.
- `.rpi-tracking/changes/2026-12-28/wp9-report-block-admin-r2-changes.md` — add (Implement's log, with negative controls).
- Read-only: `services/api/cotraining/app/checkin/commands.py`, `app/checkin/tick.py`, `domain/pact.py`, `adapters/db/pacts.py`, `app/stats/service.py`, `http/deps.py`, `http/admin.py`, `features/admin/queries.ts`, `lib/auth/session.ts`, `.rpi-tracking/reviews/2026-12-28/wp9-report-block-admin-review.md`.

### Standards to follow

- `CLAUDE.md` (repo) — verification `node scripts/check.mjs`; no secrets; domain logic pure; numbers in `cotraining.settings`.
- `services/api/AGENTS.md` — text SQL with `ON CONFLICT ... DO NOTHING RETURNING`, fakes mirror store methods, non-disclosing refusals.
- `apps/mobile/AGENTS.md` — closed copy vocabulary (reuse `admin.commandError`), tokens not raw values, jest-expo + RNTL.
- `docs/DECISIONS.md` W10 section — numbering continues at 17.
- Negative controls as in the changes log `### Rework 2 validation`: patch one line, run the named tests, restore from saved bytes, check sha256 (and `git diff` shows no residue).
- Source-text tests fold `\r\n` first (none planned).

### External dependencies

- Compose Postgres from `infra/compose.yaml` for DB tests (shared with sibling slices; SQLSTATE XX000 on `ct_owner` = concurrent run: wait, rerun, note it).
- No new library, SDK or service.

## Adjacent Code

- `services/api/cotraining/app/pact/commands.py:297-299` — `accept_invite`'s `blocked_between` check: the form path already guarded; unchanged, mirrored by renew.
- `services/api/cotraining/app/pact/commands.py:403-406` — `leave`: same `Leave` decision on one pact; a leave is per pact by design, unchanged.
- `services/api/cotraining/app/pact/commands.py:502` (`_due`) — locks a pact only; no week lock, so the new pact-then-week order has no cycle; unchanged.
- `services/api/cotraining/app/checkin/commands.py:261-273` — `locked_session` locks week then reads pact; the reason `lock_open_weeks` closes F-m12; unchanged (research Alternative B rejected).
- `services/api/cotraining/app/checkin/tick.py:377` — locks one week at a time, no pact; unchanged.
- `services/api/cotraining/app/trust/commands.py:70-85` — `_profile_pact`: already resolves through the reporter's `find_block`; unchanged, the session path mirrors it.
- `services/api/cotraining/app/stats/service.py:277-285` — `missed` excludes `pact_ended`; unchanged, gets a test.
- `apps/mobile/features/admin/queries.ts:67-72` — re-reads the queue on settle; unchanged, it is what turns a lost claim into a queue 404.
- `apps/mobile/lib/auth/session.ts:330-336` — clears the admin store on sign-out (F-M1); unchanged.
- `services/api/cotraining/http/deps.py:96-112`, `http/admin.py` — one shared admin 404; unchanged (ARCHITECTURE 6).

## Simplest Version Considered

The smallest change meeting the two Majors: a `blocked_between` check in `renew` and a loop in `block` over the pair's other running pacts. That alone leaves the Start race (F-m12) wider (more pacts ended without their weeks locked) and a crossed-block deadlock possible, so this plan adds id-ordered pact locks and `lock_open_weeks`. The Minors the task names are each one small seam (a `_session_pact` branch, a bounded retry, an index column, a docstring, an extra argument to `adminErrorKind`); declining any would leave a task item open. Nothing beyond the task's list is added.

## Implementation Checklist

### [ ] Phase 1: Store seams (ports, adapters, fakes, migration 0009)

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `async def lock_open_weeks(self, pact_id: UUID) -> Sequence[PactWeekRecord]` to `PlanningStore` in `services/api/cotraining/app/ports.py` (beside `lock_week`, ~`:622`), docstring "row-lock every locked week of the pact, in id order (block versus Start, W10 decision 17)".
  - Why: research §Selected Approach C (F-m12).
  - Success: mypy sees the method on the protocol.
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 1.2: Implement it in `services/api/cotraining/adapters/db/planning.py` with text SQL `SELECT <week columns> FROM pact_weeks WHERE pact_id = :id AND status = 'locked' ORDER BY id FOR UPDATE`, mirroring `lock_week` (`:74`) and `_LIVE_OF` (`:197-206`).
  - Why: research §Selected Approach C; `ct_api` holds `UPDATE (locked_at, status)` on `pact_weeks` (`0005_planning.py:120`), so `FOR UPDATE` is permitted.
  - Success: Step 3.6's DB test passes.
  - Validation: `uv run --directory services/api pytest tests/db/test_planning_store.py`
- [ ] Step 1.3: Add the fake in `services/api/tests/fakes.py` (`FakePlanningStore`, near `live_sessions_of` `:603`): returns the pact's locked weeks sorted by id and appends `("lock_open_weeks", pact_id)` to a call list the tests can read (use the fake's existing call log if it has one; read first).
  - Why: research §Conventions Observed (fakes mirror store methods).
  - Success: mypy and the service tests import it.
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 1.4: Widen `ux_reports_open_target` in `services/api/alembic/versions/0009_reports_blocks.py:78-79` to `(reporter_id, target_kind, target_id, reason) WHERE status = 'open'`; keep the index name; downgrade unchanged in shape.
  - Why: research §Selected Approach E (F-m21); 0009 is unreleased and still head.
  - Success: migration up/down tests pass.
  - Validation: `uv run --directory services/api pytest tests/db/test_reports_migration.py tests/db/test_migration.py`
- [ ] Step 1.5: In `services/api/cotraining/adapters/db/trust.py`, change `_INSERT_REPORT`'s `ON CONFLICT (reporter_id, target_kind, target_id) WHERE status = 'open'` (`:33-34`) to include `reason`, and `find_open_report` (`:173`) to take `reason: str` and filter on it; update the port signature (`ports.py:918`) and the fake (`tests/fakes.py:644`).
  - Why: research §Selected Approach E.
  - Success: mypy clean; Step 3.7's store test passes.
  - Validation: `uv run --directory services/api pytest tests/db/test_trust_store.py`

### [ ] Phase 2: Pact service (block pair-level, renew guard, lock order)

<!-- parallelizable: false -->

- [ ] Step 2.1: Rewrite the handler of `PactService.block` (`services/api/cotraining/app/pact/commands.py:408-457`):
  1. Read `uow.pacts.list_pacts_for(user_id)` unlocked; candidates = those with status pending, active or paused, plus the route `pact_id` whatever its status.
  2. `lock_pact` each candidate in ascending `id` order (route pact included, so its existing `_member_pact` checks run on the locked row: re-check `find_membership(pact_id, user_id)` under the lock and raise `PactNotFound` as today).
  3. The partner comes from the route pact's current members (`NO_PARTNER` as today); the route pact's `Leave` is decided with `_decide` exactly as today (so a completed or ended route pact still answers the domain refusal).
  4. Each other locked candidate is ended when, under its lock, its status is still pending, active or paused and both `find_membership(p, user_id)` and `find_membership(p, partner)` are current: read `uow.planning.pact(p)` first, then decide `Leave(member_id=str(user_id))`, `update_pact`, set the blocker's `left_at`.
  5. One `insert_block` with the route `pact_id` (unchanged).
  6. For each ended pact, in the same id order: `uow.planning.lock_open_weeks(p)`, then `live_sessions_of(p)` and `EndForPact` as today (`:435-447`).
  7. One `user_blocked` event: `pact_id` = route pact, payload adds `pact_ids` = all ended pact ids as strings, route pact first then id order; `ended_session_ids` covers all pacts.
  Update the docstring: a block is pair-level; completed pacts stay as history.
  - Why: task item (2); review F-M4 option (a); research §Selected Approach A and C.
  - Success: Steps 3.1 to 3.4 pass.
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py`
- [ ] Step 2.2: In `PactService.renew` (`commands.py:465-495`), after the `ENDED` check and before `_decide`, loop over pairs of `_current(members)` and raise `PactConflict(PactHandlerCode.PARTNER_LEFT.value)` when `await uow.trust.blocked_between(a, b)`; same shape as `:297-299`. Add a one-line comment naming W10 decision 18.
  - Why: task item (1); review F-M3; research §Selected Approach B.
  - Success: Step 3.1 passes; no new pact row or `pact_renewed` event after a block.
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py -k renew`
- [ ] Step 2.3: Update the module docstring of `commands.py` (`:13`, "a blocked pair cannot form a pact") to name both form paths (accept, renew) and the pair-level block.
  - Why: review F-M3 (the docstring claimed what the code did not do).
  - Success: docstring states accept, renew and block are pair-level.
  - Validation: (manual verification) read in review.

### [ ] Phase 3: API tests for Phase 1 and 2

<!-- parallelizable: false -->

- [ ] Step 3.1: In `services/api/tests/app/test_pact_commands.py` add `test_renew_refuses_a_pair_one_of_whom_blocked_the_other`: pair holds completed P0 and active P1; A blocks B in P1; B renews P0 -> `PactConflict` `partner_left`; no new pact; P0 still completed. Also the reverse direction (B blocked A, A renews).
  - Why: task item (1); F-M3.
  - Success: passes; fails with the guard removed (control c1).
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py -k renew_refuses`
- [ ] Step 3.2: Add `test_a_block_ends_every_running_pact_the_pair_shares`: pair shares active P1, paused P2, pending P3 and completed P0, and A shares active P4 with a third member C; A blocks B in P1 -> P1, P2, P3 ended with A's `left_at` set; P0 completed untouched; P4 active; live sessions in P1 and P2 ended `missed`/`pact_ended`; exactly one `user_blocked` event with `pact_ids` = [P1, then P2 and P3 in id order].
  - Why: task item (2); F-M4; research §A.
  - Success: passes; fails when the loop is limited to the route pact (control c2).
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py -k every_running_pact`
- [ ] Step 3.3: Update the payload pin at `test_pact_commands.py:452-457` to `{"pact_id", "user_id", "blocked_id", "ended_session_ids", "pact_ids"}` with `pact_ids == [str(route)]` for the single-pact case.
  - Why: research Evidence `:452-457`.
  - Success: passes.
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py -k block`
- [ ] Step 3.4: Add `test_a_block_locks_pacts_in_id_order_and_open_weeks_before_reading_live_sessions`: with the fake's call log, assert `lock_pact` calls are ascending by id regardless of which pact is in the route, and for each ended pact `lock_open_weeks` precedes `live_sessions_of`.
  - Why: research §C (F-m12 and crossed blocks).
  - Success: passes; fails when `lock_open_weeks` is removed (control c3).
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py -k locks_pacts`
- [ ] Step 3.5: In `services/api/tests/http/test_pact_routes.py` add a round trip: two shared pacts, `POST /v1/pacts/{p1}/block` 204/200 as today, then `GET` of P2 shows ended; and `POST /v1/pacts/{p0}/renew` by B answers 409 with code `partner_left`.
  - Why: task items (1) and (2) at the HTTP edge.
  - Success: passes.
  - Validation: `uv run --directory services/api pytest tests/http/test_pact_routes.py -k block`
- [ ] Step 3.6: In `services/api/tests/db/test_planning_store.py` add `test_lock_open_weeks_returns_only_locked_weeks_in_id_order` (a pact with a planning week and two locked weeks), run as `ct_api`.
  - Why: research §C; proves the grant permits `FOR UPDATE`.
  - Success: passes against compose Postgres.
  - Validation: `uv run --directory services/api pytest tests/db/test_planning_store.py -k lock_open_weeks`
- [ ] Step 3.7: Update `services/api/tests/db/test_trust_events.py:180` for `pact_ids`; in `tests/db/test_trust_store.py` add `test_two_open_reports_with_different_reasons_coexist_and_the_same_reason_conflicts`; update `tests/db/test_reports_migration.py:102` to assert the index includes `reason`.
  - Why: research §E and Evidence.
  - Success: all three pass.
  - Validation: `uv run --directory services/api pytest tests/db/test_trust_events.py tests/db/test_trust_store.py tests/db/test_reports_migration.py`
- [ ] Step 3.8: In `services/api/tests/app/test_stats_service.py` add `test_the_recap_does_not_count_a_session_ended_in_a_second_blocked_pact_as_missed` (pair-level setup from 3.2; recap of P2's week).
  - Why: task "week_recap guards pact_ended sessions"; research §H.
  - Success: passes with no production change; fails when `stats/service.py:277-285`'s exclusion is removed (control c4).
  - Validation: `uv run --directory services/api pytest tests/app/test_stats_service.py -k second_blocked_pact`

### [ ] Phase 4: Report service (session report after block, duplicate retry, reason, hold)

<!-- parallelizable: false -->

- [ ] Step 4.1: Extend `_session_pact` (`services/api/cotraining/app/trust/commands.py:88-107`): when `pact.member(reporter_id) is None`, accept the reporter only if `await uow.trust.find_block(reporter_id, session.user_id)` is not None and the reporter has a row (current or left) in `await uow.pacts.members(pact.id)`; every other rule (not own session, week not planning, `started_at` set) stays. Docstring names W10 decision 19.
  - Why: task item (4); F-m19; research §D.
  - Success: Step 4.5 passes.
  - Validation: `uv run --directory services/api pytest tests/app/test_trust_commands.py -k session`
- [ ] Step 4.2: In `ReportService.file` (`:142-176`) pass `reason.value` to both `find_open_report` calls; replace the `except _Duplicate` block with a bounded second pass: on `_Duplicate`, re-read the open report with the reason; if found, return its receipt; if none (closed in between), run the command once more with the same `report_id` and return its receipt; a second `_Duplicate` re-reads once more and returns the found receipt, or raises `ReportTargetNotFound` only if still none (cannot loop).
  - Why: task "a duplicate report that loses its race answers the receipt, not 404"; F-m14; research §E.
  - Success: Step 4.6 passes.
  - Validation: `uv run --directory services/api pytest tests/app/test_trust_commands.py -k duplicate`
- [ ] Step 4.3: Add to `place_hold`'s docstring (`:261`): a hold may be placed from a closed report, because the hold preserves evidence keyed by target (decision 11) and a legal request can arrive after review closes (W10 decision 20). No code change.
  - Why: task "place_hold refuses a closed report or documents why not, with a test"; F-m13; research §E (Alternative F recorded).
  - Success: docstring present; Step 4.7 test pins the behaviour.
  - Validation: (manual verification) read in review.
- [ ] Step 4.4: Update the trust module docstring to state the session block-then-report rule and the reason in the open-report uniqueness.
  - Why: keep docs with code (CLAUDE.md rule 7).
  - Success: docstring matches decisions 3 and 19.
  - Validation: (manual verification).
- [ ] Step 4.5: In `services/api/tests/app/test_trust_commands.py` add `test_block_then_report_a_session_from_the_pact_the_block_ended` (A blocks B, A reports B's checked-in session in that pact -> receipt with `pact_id` = that pact) and `test_block_then_report_a_session_from_a_second_pact_the_block_ended`; plus `test_a_left_member_without_a_block_still_cannot_report_a_session` (404). In `tests/http/test_report_routes.py` add the HTTP round trip for the first.
  - Why: task item (4); F-m19.
  - Success: pass; the first fails with the block branch removed (control c5).
  - Validation: `uv run --directory services/api pytest tests/app/test_trust_commands.py tests/http/test_report_routes.py -k "block_then_report or left_member"`
- [ ] Step 4.6: Add `test_a_duplicate_that_loses_to_a_closed_report_files_a_new_report` (fake whose `insert_report` returns False once and whose open report closes in between; expect a receipt and one new open row) and `test_a_second_report_with_a_different_reason_is_recorded` (two receipts, two rows, two `report_filed` events; same reason again returns the first receipt).
  - Why: F-m14, F-m21.
  - Success: pass; controls c6 (restore the 404 raise) and c7 (drop `reason` from the fake/adapter lookup) fail them.
  - Validation: `uv run --directory services/api pytest tests/app/test_trust_commands.py -k "loses_to_a_closed or different_reason"`
- [ ] Step 4.7: Add `test_a_hold_can_be_placed_and_released_on_a_closed_report`.
  - Why: F-m13 "with a test".
  - Success: passes; a control that adds a status refusal to `place_hold` fails it (c8).
  - Validation: `uv run --directory services/api pytest tests/app/test_trust_commands.py -k closed_report`

### [ ] Phase 5: Mobile (gone vs signed-out, test hygiene)

<!-- parallelizable: false -->

- [ ] Step 5.1: In `apps/mobile/lib/api/admin.ts` change `adminErrorKind(err: unknown, source: 'queue' | 'command' = 'queue')`; add `'gone'` to `AdminErrorKind`; a 404 is `signed-out` for `queue` and `gone` for `command`. Update the header comment (`:1-8`): a command 404 is a gone report; a lost claim shows on the queue re-read.
  - Why: task "adminErrorKind keeps a gone report apart from signed-out"; research §F (server 404 stays shared, Alternative E rejected).
  - Success: typecheck clean; Step 5.3 passes.
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 5.2: In `apps/mobile/features/admin/AdminReportsScreen.tsx` call `adminErrorKind(command.error, 'command')` (`:131`) and `adminErrorKind(query.error, 'queue')` (`:196`); for `gone` show the existing `admin.commandError` line and do not clear the admin token (only `signed-out` clears it). No new copy.
  - Why: research §F; closed copy vocabulary.
  - Success: Step 5.4 passes.
  - Validation: `npm test -w @cotraining/mobile -- AdminReportsScreen`
- [ ] Step 5.3: In `apps/mobile/lib/api/admin.test.ts` (`:80-86`) assert a 404 is `signed-out` from the queue and `gone` from a command; 409, network, 500 and non-error unchanged.
  - Why: research §F.
  - Success: passes; control m3 (map command 404 to `signed-out`) fails it.
  - Validation: `npm test -w @cotraining/mobile -- admin.test`
- [ ] Step 5.4: In `apps/mobile/features/admin/AdminReportsScreen.test.tsx`: (a) split the command-404 case (`:183-190`) into "a gone report keeps the token, shows the command-error line and reads the queue again" and "claim lost: the queue re-read answers 404, the admin token is null and the sign-in shows" (assert `useAdminSession.getState()` token null, F-m16); (b) press the disabled Close (`:148-160`) and assert `closeReport` was not called (F-m17); (c) a case that mocks `googleAvailability` as ready and `useGoogleSignIn` `ready: true`, renders the Google admin button, presses it and asserts the admin sign-in call (F-m15; test only, the behaviour is a named follow-up).
  - Why: task tests; review F-m15, F-m16, F-m17.
  - Success: all pass; control m4 (Close's `disabled` guard removed in the press handler) fails (b); control m3 also fails (a).
  - Validation: `npm test -w @cotraining/mobile -- AdminReportsScreen`
- [ ] Step 5.5: In `apps/mobile/lib/auth/session.test.ts` add `afterEach(() => useAdminSession.getState().clear())` (use the store's actual clear action; read `admin-session.ts`) and drop the manual clear at `:395`.
  - Why: task "admin store cleared in afterEach"; F-m18.
  - Success: suite passes; the F-M1 cases still pass.
  - Validation: `npm test -w @cotraining/mobile -- session.test`

### [ ] Phase 6: Docs and DECISIONS

<!-- parallelizable: false -->

- [ ] Step 6.1: In `docs/DECISIONS.md`, W10 section only: amend 3 (second report with a different reason is its own row; same reason is the receipt; session report after block, see 19), 5 (one event, `pact_ids`), 7 (renew also refused), 13 (a 404 on a command is a gone report, a 404 on the queue signs out); add a "Rework round 2" heading with 17 (a block is pair-level: every pending, active or paused shared pact ends; completed pacts stay as history; pacts locked in id order then each pact's locked weeks, so a racing Start's session is ended or refused), 18 (renew refused for a blocked pair, `partner_left`, non-disclosing), 19 (block then report: profile and checked-in session from a pact they shared, including one the block ended), 20 (hold on a closed report allowed and why; a duplicate that lost to a closed report files anew). Extend the follow-ups line: admin queue paging, `getReport`'s caller, the Google admin path behaviour, erasure reading `legal_hold` through a port (wp9-erasure-export-retention-r2), and David's open W5 decision 9.
  - Why: task "Record the round … as rework round 2", "record the rule in DECISIONS", "Leave as named follow-ups"; F-m20.
  - Success: section reads as above; no other slice's section changed (`git diff docs/DECISIONS.md` only inside W10).
  - Validation: `git -C C:/dev/af-wt/wp9-report-block-admin-r2 diff -U0 docs/DECISIONS.md`
- [ ] Step 6.2: Update `services/api/AGENTS.md` and `apps/mobile/AGENTS.md` where they state the block, renew, or admin-404 rule (grep `block`, `404`, `adminErrorKind`).
  - Why: CLAUDE.md "docs ship with the code".
  - Success: no stale statement remains.
  - Validation: `grep -n "block\|adminErrorKind\|any 404" services/api/AGENTS.md apps/mobile/AGENTS.md`

### [ ] Phase 7: Validation and negative controls

<!-- parallelizable: false -->

- [ ] Step 7.1: Run each negative control c1 to c8 and m3, m4 (at least one mobile): save the file's bytes, patch one line, run the named test, record the failing output line, restore from the saved bytes, check sha256 equals the saved one and `git diff --stat` matches before. Record each in `.rpi-tracking/changes/2026-12-28/wp9-report-block-admin-r2-changes.md` under a validation heading.
  - Why: task "negative control for each new test … in the changes log".
  - Success: every control fails its test and is restored byte-identical.
  - Validation: (manual verification, recorded in the changes log).
- [ ] Step 7.2: Run project-wide validation with the slice staged.
  - Commands: `node scripts/check.mjs` (from the worktree). On SQLSTATE XX000 on `ct_owner`, wait, rerun and note it.
- [ ] Step 7.3: Fix minor issues inline (ruff, format, mypy, tsc, lint).
- [ ] Step 7.4: For anything beyond minor: stop, document in the changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole check is green with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification.
- Renew after a block is refused in both directions — Command: `uv run --directory services/api pytest tests/app/test_pact_commands.py -k renew_refuses` — Traces to: task item (1), F-M3.
- A block ends every running shared pact and only those — Command: `uv run --directory services/api pytest tests/app/test_pact_commands.py -k every_running_pact` — Traces to: task item (2), F-M4.
- Lock order and week locks — Command: `uv run --directory services/api pytest tests/app/test_pact_commands.py tests/db/test_planning_store.py -k "locks_pacts or lock_open_weeks"` — Traces to: F-m12.
- Session report after block resolves — Command: `uv run --directory services/api pytest tests/app/test_trust_commands.py tests/http/test_report_routes.py -k block_then_report` — Traces to: task item (4), F-m19.
- Duplicate, reason and hold behaviour — Command: `uv run --directory services/api pytest tests/app/test_trust_commands.py tests/db/test_trust_store.py tests/db/test_reports_migration.py` — Traces to: F-m13, F-m14, F-m21.
- Mobile gone vs signed-out and test hygiene — Command: `npm test -w @cotraining/mobile -- admin AdminReportsScreen session` — Traces to: task, F-m15 to F-m18.
- Round-1 fixes kept — Command: `uv run --directory services/api pytest -k "block_then_report or recap" && npm test -w @cotraining/mobile -- session.test` — Traces to: task "keep every earlier fix".

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Every negative control is recorded with its failing line and a matching restore sha256 — How to verify: read the changes log validation section — Traces to: task.
- DECISIONS W10 carries "Rework round 2" with 17 to 20 and the follow-ups, and no other section changed — How to verify: read `git diff docs/DECISIONS.md` — Traces to: task.
- No file under `scripts/spikes/` or `infra/` changed, and no migration 0010 exists from this slice — How to verify: `git -C <wt> status --porcelain` — Traces to: task File ownership.

## Testing

Characterisation first: the existing block, renew, report and admin tests run green before any change (they are the round-1 behaviour to preserve: F-M1 session clear, F-M2 profile report after block, F-m1 recap, the paused-pact block, partner-who-left absence, command-error line and 409 path). Then each new behaviour gets a service test with the fakes, a DB test where SQL changes (`lock_open_weeks`, the widened index), an HTTP round trip for the two Majors and the session report, and mobile unit and screen tests for `adminErrorKind` and the screen. Negative controls: c1 renew guard removed; c2 block loop limited to the route pact; c3 `lock_open_weeks` call removed; c4 recap exclusion removed; c5 `_session_pact` block branch removed; c6 duplicate path restored to raise 404; c7 reason dropped from the open-report lookup; c8 `place_hold` refuses a closed report; m3 command 404 mapped to `signed-out`; m4 the disabled Close's press guard removed. Each is one line, run, recorded, restored byte-identical.

Why it was not caught: N/A - task kind is change; the review caught it, and the round-1 tests covered only the route pact.

## Falsifiable Verification

- After A blocks B, neither can renew a completed pact they share. Fails when: `test_renew_refuses_a_pair_one_of_whom_blocked_the_other` passes with control c1 applied, or B's renew returns a new pending pact.
- A block ends every pending, active or paused pact the pair shares and no other pact. Fails when: P2 or P3 is still running after the block, or P0 (completed) or P4 (with C) changes status.
- The block takes pact locks in id order and each ended pact's locked weeks before reading its live sessions. Fails when: the fake's call log shows a descending `lock_pact` pair or `live_sessions_of` before `lock_open_weeks`.
- `lock_open_weeks` works under `ct_api` grants. Fails when: the DB test raises `InsufficientPrivilege` or returns a planning week.
- A blocker can report a checked-in session of the person they blocked from a pact they shared. Fails when: the service or route answers 404 for that session.
- A duplicate that loses to a closed report gets a receipt. Fails when: the test raises `ReportTargetNotFound`.
- Two reasons on one open target are two rows. Fails when: the second `file` returns the first receipt or the store test sees one row.
- A hold can be placed on a closed report. Fails when: `place_hold` raises `TrustConflict` on a closed report.
- On mobile, a command 404 does not sign the admin out; a queue 404 does. Fails when: after a command 404 the admin token is null, or after a queue 404 it is not.
- The whole repo check passes. Fails when: `node scripts/check.mjs` exits non-zero.

## Bug Class and Guard

N/A - task kind is change; the review's shared root (a block treated as one pact's Leave) is handled by sweeping every form/keep path, and the tests above are the guard for each path.

## Risks

- Lock-order deadlock between two crossed blocks or a block and a Start — Mitigation: pacts in id order, weeks after pacts, Start/tick never take a pact while holding a week (research §C); test 3.4.
- Widening `ux_reports_open_target` lets one reporter file up to three open reports per target (one per reason) — Mitigation: the reason set is closed (3 values); recorded in decision 3.
- The duplicate retry could loop — Mitigation: at most two passes, then 404 (Step 4.2).
- Changing the `user_blocked` payload breaks a consumer — Mitigation: additive key; pins updated in `test_pact_commands.py` and `test_trust_events.py`; no projection maps the event (decision 5).
- Shared compose Postgres with sibling slices — Mitigation: XX000 on `ct_owner` = concurrent run; wait, rerun, note it.
- Editing 0009 after it ran on a developer database — Mitigation: 0009 is unreleased and unlanded; `alembic downgrade`/`upgrade` in the migration tests cover it.

## Open Decisions (resolve before implementing)

- place_hold on a closed report: allow and document, or refuse with 409 `report_closed` — Recommended: allow and document (research §E, Alternative F). Taken unattended. Impact if deferred: none; reversing is one guard plus a test.
- Second report with a different reason: own row via the widened 0009 index, or keep the first receipt and document the drop — Recommended: own row (the task says "recorded, not dropped"). Taken unattended. Impact if deferred: F-m21 stays open.
- Completed (unrenewed) pacts of a blocked pair: left as history with renew refused, or ended too — Recommended: left as history (Leave is terminal from completed, `domain/pact.py:387-415`). Taken unattended. Impact if deferred: none.
- Gone-report copy: reuse `admin.commandError` or a new line — Recommended: reuse (closed copy vocabulary). Taken unattended. Impact if deferred: none.
- Whether a user may hold more than one running pact (W5 decision 9) — Recommended: leave open for David; this round makes the block safe either way. Impact if deferred: none for this slice.

## Out of Scope

- Admin queue paging — Reason: named follow-up (task; review F-m5, documented deviation W10 decision 10).
- `getReport`'s caller — Reason: named follow-up (task).
- The Google admin path as a behaviour change — Reason: named follow-up (task); only its screen test is added.
- Erasure reading `legal_hold` through a port — Reason: sibling slice wp9-erasure-export-retention-r2 owns it and migration 0010 (task; review F-m20).
- Recapping an ended pact's open week — Reason: existing named follow-up in DECISIONS; research Assumptions.
- A server-side distinction between a gone report and a missing claim — Reason: ARCHITECTURE 6 requires one shared 404 (research Alternative E).
- Unblocking, revoking an admin by allow-list removal, admin sign-in rate limit — Reason: not in the task; review follow-ups.
- `scripts/spikes/`, `infra/`, any camera, media, push, realtime, deploy, az, gh, eas or git remote call — Reason: task bounds (D6).
