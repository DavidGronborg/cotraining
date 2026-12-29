<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-report-block-admin-r3 | agent: plan:wp9-erasure-export-retention-r3 -->
# Implementation Plan: wp9-erasure-export-retention-r3 (rework round 3: pact renewal, concurrent deletion, failed export deletes, bookkeeping guard, coverage probes)

**Research:** `.rpi-tracking/research/2026-12-29/wp9-erasure-export-retention-r3-research.md`
**Date:** 2026-12-29
**Task kind:** change - rework round 3 of an existing slice (STAGE-INPUT `taskKind`); it hardens erasure, export and retention against the round-2 review's findings
Recurrence verdict: DOWN - the class "a waiting state with no exit" (blocked erasure requests, starved retention batches, a beat ended by its own bookkeeping) goes down because each waiting path gets an entry refusal or a rotation marker and a test with a negative control that fails when the exit is removed

Run notes (unattended): rpi-plan v1.1.0 9902e1db174e and rpi-conventions v1.1.13 67c025802547 read from the platform; both equal `SKILLS.lock.json`. Worktree `C:/dev/af-wt/wp9-erasure-export-retention-r3` of the external repository `C:/dev/cotraining`; its `CLAUDE.md` gives the commands (`node scripts/check.mjs`, `uv sync --project services/api`, `npm ci`). No Agent tool: the plan was written in this context. Research's start gates: already shipped NO, task kind change, premise CONFIRMED; none blocks. I re-read the cited code at `app/pact/commands.py:395-428`, `app/erasure/commands.py:70-123`, `app/erasure/tick.py:10-40,95-140`, `adapters/db/erasure.py:60-90,175-190`, `adapters/db/pacts.py:225-234`, `adapters/db/retention.py:40-75`, `app/retention/tick.py:100-150`, `alembic/versions/0010_erasure_export_retention.py:78-95,140-160`, `adapters/db/grants.py:36-44,480-495`, `tests/db/test_erasure_coverage.py:40-200`, `tests/fakes.py:1270-1340,1455-1505`, `tests/app/test_erasure_tick.py:383-397`, `tests/db/test_erasure_store.py:405-428`: the citations hold.

Merge confirmation (task): `services/api/AGENTS.md` line 5 (Overview) is main 87bda29's text whole, ending "proven by `tests/http/test_spike_s2_uvicorn.py`.", with this slice's sentence "Since W10 (`wp9-erasure-export-retention`) it serves account deletion ... (see "Erasure, export and retention" below)." appended. Confirmed; step 7.3 re-checks that no conflict marker remains.

## Overview

Fix round 2's review of slice wp9-erasure-export-retention (F-M3, F-m8 to F-m11) in the CoTraining API, keeping every round 1 and round 2 fix, with a test and a negative control for each.

## Objectives

### User Requirements

- "Major: pact renewal must not copy a user whose erasure is requested or complete into a new pending pact (refuse or skip that member, as the design reads), and open_pacts must not block completion on a pact the user cannot sign or leave; correct DECISIONS A2's premise; test it with a negative control." — Source: STAGE-INPUT `task`; review F-M3 (RT23, RT24, RT39)
- "two concurrent deletion calls answer the open request id, not 500" — Source: task; review F-m8 (RT27)
- "permanently failing export deletes cannot fill the retention batch for good (record attempts, order or skip as the erasure tick does)" — Source: task; review F-m9 (RT35, RT34)
- "the erasure tick's failure-handler bookkeeping write is guarded so the beat goes on, as the docstring says" — Source: task; review F-m10 (RT38, RT37)
- "the widened free-text guard's citext and text-array branches each get a probe in the negative control" — Source: task; review F-m11 (RT32)
- "Keep legal_hold read through the port with the stub wired; the sibling slice wp9-report-block-admin-r3 adds the column (migration 0009); name the wiring as a follow-up. Migration stays 0010." — Source: task
- "Record the round in the slice's DECISIONS section as rework round 3. No mobile UI." — Source: task
- "Your plan must list every file the round writes, including tests/db files." — Source: task
- "services/api/AGENTS.md ... resolved by keeping main's text and appending this slice's 'Since W10' sentence: confirm it." — Source: task (confirmed above)
- "Verification: node scripts/check.mjs exits 0 with the slice staged; negative controls in the changes log." — Source: task

### Derived Objectives

- Renewal refuses (not skips) with the existing `partner_left` conflict when any current member's `erasure_requested_at` is set — Derived from: research §Selected Approach (a)
- `open_pacts` counts only `active` and `paused` memberships (excludes `pending`) — Derived from: research §Selected Approach (b)
- A port exception `ErasureRequestTaken` mirrors `PactMemberTaken` — Derived from: research §Selected Approach (c)
- `data_exports.delete_attempted_at` in 0010 (edited in place), ordered `NULLS FIRST` — Derived from: research §Selected Approach (d)
- Every earlier fix is kept: the round-1 and round-2 tests stay green except the two that asserted "pending blocks", which flip by design (step 2.x) — Derived from: task "keep every earlier fix"

## Root Cause and Fix

N/A - change: a rework round on findings of a feature not yet merged; the review's causes are recorded per finding in research §Start Gates (Premise).

## Context

### Files this plan touches

All paths relative to the worktree `C:/dev/af-wt/wp9-erasure-export-retention-r3`.

Modify (source):

- `services/api/cotraining/app/pact/commands.py` — modify: `renew` refuses when a current member's erasure is requested (F-M3)
- `services/api/cotraining/app/erasure/commands.py` — modify: catch `ErasureRequestTaken`, re-read the open request (F-m8); docstring
- `services/api/cotraining/app/erasure/tick.py` — modify: guarded bookkeeping write in the failure handler (F-m10); module docstring lines 13-15 (F-M3 premise) and 33-36
- `services/api/cotraining/app/ports.py` — modify: add `ErasureRequestTaken`; `ErasureStore.insert_request` and `open_pacts` docstrings; `RetentionStore.mark_delete_failed`
- `services/api/cotraining/adapters/db/erasure.py` — modify: `_OPEN_PACTS` excludes `pending` and its comment; `insert_request` maps the unique violation
- `services/api/cotraining/adapters/db/retention.py` — modify: `_DUE[DATA_EXPORT]` order; `mark_delete_failed`
- `services/api/cotraining/app/retention/tick.py` — modify: mark failed export rows; `_delete_files` docstring
- `services/api/alembic/versions/0010_erasure_export_retention.py` — modify in place: `delete_attempted_at` column, `ct_jobs` UPDATE grant, module docstring
- `services/api/cotraining/adapters/db/grants.py` — modify: `data_exports` `JOBS` column UPDATE set; docstring line 42-43

Modify (tests and fakes):

- `services/api/tests/fakes.py` — modify: fake `open_pacts` tuple; fake `insert_request` raises `ErasureRequestTaken`; `RetentionRow.attempted_at`, `InMemoryRetentionUnit.due` order and `mark_delete_failed`
- `services/api/tests/app/test_pact_commands.py` — modify: renewal refused with an erasure-requested member
- `services/api/tests/app/test_erasure_commands.py` — modify: two concurrent deletions answer one id
- `services/api/tests/app/test_erasure_tick.py` — modify: renewal after the request and after the completion; the pending test flipped; guarded bookkeeping
- `services/api/tests/app/test_retention_tick.py` — modify: failed rows rotate behind fresh ones
- `services/api/tests/db/test_erasure_store.py` — modify: `open_pacts` pending no longer blocks, active and paused still do; `insert_request` raises `ErasureRequestTaken` in SQL
- `services/api/tests/db/test_retention_store.py` — modify: order by `delete_attempted_at`, `mark_delete_failed` as `ct_jobs`
- `services/api/tests/db/test_erasure_coverage.py` — modify: `_schema_columns` takes an optional connection; text-array and citext probes

Modify (docs):

- `docs/DECISIONS.md` — modify: item 14 A2's premise sentence; new item 16 "Rework round 3"
- `services/api/AGENTS.md` — modify: "Erasure, export and retention" bullet (open-pact rule, renewal refusal, retry marker); "Pact commands" bullet names the renewal refusal

Add (tracking, by later phases):

- `.rpi-tracking/changes/2026-12-29/wp9-erasure-export-retention-r3-changes.md` — add (implement): step status, negative controls with failing output
- `.rpi-tracking/plans/2026-12-29/wp9-erasure-export-retention-r3-plan.md` — this file

Read-only references (verified by the run, not edited):

- `services/api/tests/db/test_grants.py` — driven by the matrix in `grants.py`; no edit expected (if it lists `data_exports` columns literally, step 4.3 edits it and the changes log records the deviation)
- `services/api/tests/db/test_erasure_migration.py` — names the two new tables only; no edit expected (same rule)
- `services/api/tests/db/test_migration.py`, `services/api/tests/db/support.py` — `HEAD_REVISION` stays 0010; no edit
- `services/api/cotraining/adapters/db/identity.py:177` — `_is_unique_violation`, imported as `adapters/db/pacts.py:19` does
- `services/api/cotraining/app/pact/model.py:16` — `PARTNER_LEFT`
- `services/api/tests/app/erasure_support.py`, `services/api/tests/app/pact_support.py` — the worlds the app tests use; no edit expected
- `services/api/cotraining/http/deps.py`, `services/api/cotraining/composition.py`, `services/api/cotraining/adapters/legal_hold.py`, `services/api/tests/test_legal_hold_seam.py` — unchanged: `NoLegalHoldYet` stays wired
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — unchanged: `partner_left` is an existing code; the contracts check proves it
- `.rpi-tracking/reviews/2026-12-28/wp9-erasure-export-retention-r2-review.md`, `.rpi-tracking/reviews/2026-12-28/wp9-erasure-export-retention-review.md` — the work list

### Standards to follow

- `CLAUDE.md` (worktree) — commands, synthetic data only, D6 bounds, AC-X12 stop list
- `AGENTS.md` (root) and `services/api/AGENTS.md` — one command one event; port exceptions for constraint outcomes; exceptions logged by class only; projection lock first; the coverage rule for new columns
- `docs/DECISIONS.md` items 14 and 15 — migration 0010 edited in place while unmerged; bookkeeping writes no event (W10 decision 6)
- rpi-conventions — the changes log records each negative control with its failing output

### External dependencies

- PostgreSQL in `infra/compose.yaml` (port 4711), shared with sibling slices: a SQLSTATE XX000 on `ct_owner` is a concurrent run; wait, rerun, note it in the changes log
- PostgreSQL `citext` contrib extension (trusted since PostgreSQL 13): whether the test role may create it is settled at run time; the probe skips with its reason when it cannot

## Adjacent Code

- `services/api/cotraining/app/erasure/commands.py:113-123` (`_leave_pacts`) — skips terminal pacts; unchanged: a completed pact must not be left (leave refuses terminal), the renewal refusal closes the path instead
- `services/api/cotraining/app/pact/commands.py:280-300` (invite accept, catches `PactMemberTaken`) — the pattern for (c); unchanged. An invite accepted in flight leaves a pending membership, which after (b) no longer blocks either; the erased pseudonym can never sign, so that pact can never activate
- `services/api/cotraining/adapters/db/erasure.py:71-75` (`_PENDING`, `checked_at NULLS FIRST`) — the rotation pattern (d) mirrors; unchanged
- `services/api/cotraining/app/erasure/tick.py:134-140` (`_mark_waiting`) — its own unit; unchanged, only its call in the failure handler is guarded
- `services/api/cotraining/http/` pact routes — map `PactConflict` to 409 with the code; unchanged (the existing `partner_left` mapping covers the refusal)
- `services/api/cotraining/adapters/db/identity.py:31,135` (`get_user` reads `erasure_requested_at`) — what the renewal check reads; unchanged. `erase_user` (`adapters/db/erasure.py:151`) never clears `erasure_requested_at`, so the check also holds after completion

## Simplest Version Considered

The smallest change: one `if` in `renew`, one status in `_OPEN_PACTS`, one `except` in `request_erasure`, one `try` in the failure handler, two probe columns. Added to it, and why: the retry marker column (F-m9 cannot be met without some per-row memory across beats; paging alone, research Alternative D, still starves after 2500 stuck rows); the citext probe in its own rolled-back transaction (the extension may be absent); the SQL tests of each store change (the fakes alone would not prove the SQL); DECISIONS item 16 and AGENTS.md (docs ship with the code).

## Implementation Checklist

### [ ] Phase 0: Install and characterise

<!-- parallelizable: false -->

- [ ] Step 0.1: Install per `CLAUDE.md`: `uv sync --project services/api` and `npm ci` at the worktree root
  - Why: task "install what CLAUDE.md says"
  - Success: both exit 0
  - Validation: `uv sync --project services/api && npm ci`
- [ ] Step 0.2: Characterise: run the slice's app, HTTP and DB tests before any edit and record the counts in the changes log
  - Why: task "keep every earlier fix"; CLAUDE.md non-negotiable 2 (characterisation first)
  - Success: all pass (the review's re-run had 95 app/HTTP passes); the counts are logged
  - Validation: `uv run --directory services/api pytest tests/app tests/http tests/db/test_erasure_store.py tests/db/test_retention_store.py tests/db/test_erasure_coverage.py tests/db/test_export_store.py tests/test_tick.py -p no:cacheprovider`

### [ ] Phase 1: F-M3, the renewal refuses an erasing member

<!-- parallelizable: false -->

- [ ] Step 1.1: In `PactService.renew` at `services/api/cotraining/app/pact/commands.py:407-409`, after the `ENDED` refusal and before `_decide`, read each member of `_current(members)` with `await uow.identity.get_user(member.user_id)`; when any returns a user whose `erasure_requested_at` is not `None`, raise `PactConflict(PactHandlerCode.PARTNER_LEFT.value)`. Extend the docstring: "A member whose deletion is requested or done has left: the renewal is refused with `partner_left`, so no new pending pact holds them (W10 rework round 3, F-M3)."
  - Why: research §Selected Approach (a); review F-M3 recommended action (refuse chosen, Open Decision 1)
  - Success: nothing is written on refusal (the check sits before `update_pact`); the handler's identity read uses the unit already open
  - Validation: step 1.2's test
- [ ] Step 1.2: Add `test_renew_is_refused_when_a_member_has_requested_deletion` to `services/api/tests/app/test_pact_commands.py` near line 356: complete a pact as `test_complete_then_renew_makes_one_new_pending_pact` does, set `erasure_requested_at` on member a's user row in the fake identity store (`dataclasses.replace` on `world.store.tables.users[a]`), then assert `world.pacts.renew(b, pact.id)` is refused with `PactConflict` `"partner_left"` through the file's `_refused` helper, and that the pact count and the event log are unchanged
  - Why: review F-M3 "test both orders"; user requirement (negative control)
  - Success: the test passes; with the step 1.1 check removed, it fails (negative control N1, logged)
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py -p no:cacheprovider`
- [ ] Step 1.3: Add two tests to `services/api/tests/app/test_erasure_tick.py` on `ErasureWorld`:
  - `test_a_renewal_after_the_request_is_refused_and_the_request_completes`: a and c in a completed pact; a requests deletion; c's `renew` is refused `partner_left`; `settle()`; `complete_due()` gives `done == 1`, `blocked == 0`
  - `test_a_renewal_after_the_completion_is_refused_and_adds_no_pseudonym`: a requests, the tick completes it, c's `renew` is refused `partner_left`, and no pact membership row for a's id other than the original exists
  - Why: review F-M3 "Test both orders ... Negative control: drop the new filter, and both tests fail"
  - Success: both pass; with step 1.1's check removed, both fail (N1 covers all three tests, logged)
  - Validation: `uv run --directory services/api pytest tests/app/test_erasure_tick.py -p no:cacheprovider`

### [ ] Phase 2: F-M3, a pending pact no longer blocks completion

<!-- parallelizable: false -->

- [ ] Step 2.1: Change `_OPEN_PACTS` at `services/api/cotraining/adapters/db/erasure.py:80-84` to `p.status NOT IN ('pending', 'completed', 'ended')`, and its comment: "The pacts the user still sits in that are active or paused: completion waits while one exists (F-M2). A pending pact cannot block: after the request nobody can sign it for the user, so it can never activate, and the partner can leave it (rework round 3, F-M3)."
  - Why: research §Selected Approach (b); task "open_pacts must not block completion on a pact the user cannot sign or leave"
  - Success: the SQL lists only `active` and `paused` memberships with `left_at` unset
  - Validation: step 2.4
- [ ] Step 2.2: Change the fake `open_pacts` filter at `services/api/tests/fakes.py:1327-1334` to `not in ("pending", "completed", "ended")`; update the `ErasureStore.open_pacts` docstring in `services/api/cotraining/app/ports.py:943` to name active and paused only
  - Why: the fake must sort and filter as the SQL (round 2 F-m7 convention)
  - Success: fake and SQL agree
  - Validation: step 2.3
- [ ] Step 2.3: Replace `test_a_pending_pact_blocks_and_a_completed_one_does_not` at `services/api/tests/app/test_erasure_tick.py:383-397` with `test_a_pending_pact_does_not_block_and_an_active_one_does`: a pending membership for the requester added after the request (simulating the renewal race; insert through `world.pact_store` directly) leaves `complete_due()` at `done == 1`; a second world with the requester in an `active` pact whose leave is refused (`fail_leave_once` or a direct `active` membership after the request) stays `blocked == 1`
  - Why: research §Selected Approach (b) "Negative control: restore the old list"; the round-2 F-m6 test asserted the old premise
  - Success: passes; with the old status list restored in the fake, the pending case fails (negative control N2, logged)
  - Validation: `uv run --directory services/api pytest tests/app/test_erasure_tick.py -p no:cacheprovider`
- [ ] Step 2.4: In `test_open_pacts_names_only_an_active_membership` at `services/api/tests/db/test_erasure_store.py:405-428`, change the loop to `(("pending", []), ("paused", [s.pact_id]), ("completed", []))` and its comment to "rework round 3 (F-M3): a pending pact does not block, a paused one does, a completed one does not"
  - Why: research §Selected Approach (b); the SQL must be proven, not only the fake
  - Success: passes against compose Postgres; with the old `_OPEN_PACTS` list restored, the pending expectation fails (N2's SQL half, logged)
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_store.py -p no:cacheprovider`
- [ ] Step 2.5: Correct the premise in the erasure tick docstring at `services/api/cotraining/app/erasure/tick.py:12-15`: "While the user still sits in an active or paused pact (the request's leave runs first; a renewal of a completed pact refuses a member whose deletion is requested, and a pending pact cannot block) the unit writes nothing ..."
  - Why: review F-M3 "Correct the A2 sentence and the tick docstring"
  - Success: no "only a pact joined in flight" text remains in `app/erasure/`
  - Validation: `grep -rn "joined in flight" services/api/cotraining docs/DECISIONS.md` prints only item 14's corrected history line, if any

### [ ] Phase 3: F-m8, concurrent deletion answers the open request

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `class ErasureRequestTaken(Exception)` to `services/api/cotraining/app/ports.py` beside `ErasureStore` (docstring: "The user's open request was inserted by a concurrent call first (review of round 2, F-m8); the command is rolled back and the open request answered."), and document it on `ErasureStore.insert_request` (`:915`)
  - Why: research §Selected Approach (c); convention `PactMemberTaken` (`ports.py:299`)
  - Success: mypy strict passes
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 3.2: In `SqlErasureStore.insert_request` at `services/api/cotraining/adapters/db/erasure.py:179-190`, wrap the execute in `try`/`except IntegrityError as err:` and raise `ErasureRequestTaken(...) from None` when `_is_unique_violation(err)` (import from `cotraining.adapters.db.identity`, as `adapters/db/pacts.py:19` does), else re-raise
  - Why: research §Selected Approach (c); `adapters/db/pacts.py:229-234`
  - Success: a second open insert for one user raises the port exception, not `IntegrityError`
  - Validation: step 3.5
- [ ] Step 3.3: In `ErasureService.request_erasure` at `services/api/cotraining/app/erasure/commands.py:109-113`, add `except ErasureRequestTaken:` beside `_AlreadyRequested`: open a fresh unit, read `open_request(user_id)`, answer its id; if none is found, re-raise. Update the method docstring: "a concurrent second call answers the open request's id (F-m8)"
  - Why: research §Selected Approach (c); review F-m8
  - Success: the second of two racing calls returns the first call's id
  - Validation: step 3.4
- [ ] Step 3.4: In `services/api/tests/fakes.py:1277-1280`, make the fake `insert_request` raise `ErasureRequestTaken` instead of `ConstraintViolation`. Add `test_two_concurrent_requests_answer_the_open_request_id` to `services/api/tests/app/test_erasure_commands.py` after line 97: first request; then patch `world.erasure_store.open_request` to answer `None` once (the race: the second call's read before the first commits); the second `request_erasure` returns the first id; one `user_erasure_requested` event exists and one request row
  - Why: review F-m8 "a two-call test with the fake raising on the second insert covers it"
  - Success: passes; with the step 3.3 `except` removed, the test fails with `ErasureRequestTaken` (negative control N3, logged)
  - Validation: `uv run --directory services/api pytest tests/app/test_erasure_commands.py -p no:cacheprovider`
- [ ] Step 3.5: Add `test_a_second_open_request_raises_erasure_request_taken` to `services/api/tests/db/test_erasure_store.py`: insert one open request through the SQL store as `ct_api`, commit; in a second unit, insert another open request for the same user and assert `ErasureRequestTaken`
  - Why: the SQL mapping must be proven against `ux_erasure_requests_open` (`0010...py:80-81`)
  - Success: passes against compose Postgres
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_store.py -p no:cacheprovider`

### [ ] Phase 4: F-m9, failing export deletes rotate behind fresh ones

<!-- parallelizable: false -->

- [ ] Step 4.1: In `services/api/alembic/versions/0010_erasure_export_retention.py`, add `delete_attempted_at timestamptz` (nullable) to `CREATE TABLE data_exports` (`:83-92`); change `"GRANT UPDATE (status) ON data_exports TO ct_jobs"` (`:155`) to `"GRANT UPDATE (status, delete_attempted_at) ON data_exports TO ct_jobs"`; add one docstring line naming the column (rework round 3, F-m9). The downgrade drops the table: no change. Migration number and `down_revision` stay
  - Why: research §Selected Approach (d); DECISIONS item 14 (0010 edited in place while unmerged); task "Migration stays 0010"
  - Success: upgrade and downgrade still run (the migration tests)
  - Validation: step 4.6
- [ ] Step 4.2: In `services/api/cotraining/adapters/db/grants.py:487-494`, set the `data_exports` `JOBS` entry's `column_privileges={"UPDATE": frozenset({"status", "delete_attempted_at"})}`; in the docstring (`:42-43`) change "marks an export expired" to "marks an export expired or its failed delete attempt"
  - Why: the grants test compares the database to this matrix
  - Success: `tests/db/test_grants.py` passes unchanged
  - Validation: `uv run --directory services/api pytest tests/db/test_grants.py -p no:cacheprovider`
- [ ] Step 4.3: Run `tests/db/test_erasure_migration.py`, `tests/db/test_migration.py` and `tests/db/test_grants.py`; only if one lists `data_exports` columns or the `ct_jobs` update set literally and fails, edit that literal and record the file in the changes log as a deviation
  - Why: task "list every file the round writes, including tests/db files"; research names them conditional
  - Success: all three pass
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_migration.py tests/db/test_migration.py tests/db/test_grants.py -p no:cacheprovider`
- [ ] Step 4.4: In `services/api/cotraining/adapters/db/retention.py`: order `_DUE[DATA_EXPORT]` (`:54-58`) `ORDER BY delete_attempted_at NULLS FIRST, expires_at, id` with a comment ("a row whose delete failed goes behind every untried one, and failed rows rotate by their last attempt, so stuck files cannot fill the batch for good: review of round 2, F-m9, as the erasure tick's `checked_at`"); add `SqlRetentionUnit.mark_delete_failed(ids: Sequence[UUID], at: datetime) -> None` running `UPDATE data_exports SET delete_attempted_at = :at WHERE id = ANY(:ids)` (using `_ids`-style bind params plus `at` as `_TS`/timestamptz). In `services/api/cotraining/app/ports.py`, add `mark_delete_failed` to `RetentionStore` (`:1010-1035`) with the docstring "Record a failed file delete on these export rows (bookkeeping, no event), so they sort behind untried rows"
  - Why: research §Selected Approach (d)
  - Success: mypy passes; SQL proven in step 4.7
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 4.5: In `RetentionTick._step` at `services/api/cotraining/app/retention/tick.py:133-152`, for `DATA_EXPORT` with a sink, after `_delete_files` compute the failed ids (`free` before minus the rows returned) and, when any, `await unit.mark_delete_failed(failed_ids, now)` before `remove` and `commit`; with no sink, mark nothing (no delete was attempted). Extend `_delete_files`'s docstring with "the step marks the failed rows' `delete_attempted_at`, so they move behind fresh rows (F-m9)"
  - Why: research §Selected Approach (d)
  - Success: one transaction per step still; nothing writes an event
  - Validation: step 4.6
- [ ] Step 4.6: In `services/api/tests/fakes.py`: add `attempted_at: datetime | None = None` to `RetentionRow` (`:1457`); sort `InMemoryRetentionUnit.due` by `(r.attempted_at is not None, r.attempted_at or datetime.min UTC, r.at, r.candidate.id)`; add `mark_delete_failed` staging the marks into the pending list and applying them on `commit` (as `remove` does). Add `test_failed_export_deletes_rotate_behind_a_fresh_export` to `services/api/tests/app/test_retention_tick.py` after line 228: with `retention_batch` = 2 and a sink failing on two keys, beat 1 tries the two failing rows; a third, fresh due export is expired on beat 2 while the two failing rows stay `ready`
  - Why: review F-m9; research §Selected Approach (d)
  - Success: passes; with the `mark_delete_failed` call removed from step 4.5, the fresh export is never expired and the test fails (negative control N4, logged)
  - Validation: `uv run --directory services/api pytest tests/app/test_retention_tick.py -p no:cacheprovider`
- [ ] Step 4.7: Add `test_a_failed_export_delete_sorts_behind_untried_rows` to `services/api/tests/db/test_retention_store.py` near line 173: insert three due `ready` exports (synthetic), call `mark_delete_failed([oldest], at)` as `ct_jobs` and commit; `due(DATA_EXPORT, ...)` answers the two untried rows first and the marked one last
  - Why: the SQL order and the `ct_jobs` column grant must be proven
  - Success: passes against compose Postgres (a permission error would show a missing grant)
  - Validation: `uv run --directory services/api pytest tests/db/test_retention_store.py -p no:cacheprovider`

### [ ] Phase 5: F-m10, the failure handler's bookkeeping is guarded

<!-- parallelizable: false -->

- [ ] Step 5.1: In `ErasureTick.complete_due` at `services/api/cotraining/app/erasure/tick.py:116-119`, wrap the handler's `await self._mark_waiting(request.id, now, held=False)` in `try`/`except Exception as mark_exc: failures.append(type(mark_exc).__name__)` (class name only, as the tick's logging rule), then `continue`. Extend the docstring paragraph at `:33-36` with "and if that bookkeeping write fails too, its class is counted as well and the beat goes on (F-m10)"
  - Why: review F-m10; research §Selected Approach (e)
  - Success: a raising `mark_checked` no longer ends the beat
  - Validation: step 5.2
- [ ] Step 5.2: Add `test_a_failing_bookkeeping_write_does_not_stop_the_requests_behind` to `services/api/tests/app/test_erasure_tick.py`: two requests (x older, y), x held through `world.hold`; patch `world.erasure_store.mark_checked` to raise `RuntimeError` for x's id only; `settle()`; `complete_due()` gives `done == 1` (y), `failures == ["RuntimeError", "RuntimeError"]` (the held branch's write, then the guarded retry)
  - Why: review F-m10 "Guard it (record the class, continue)"
  - Success: passes; with the guard removed, the beat raises and the test fails (negative control N5, logged)
  - Validation: `uv run --directory services/api pytest tests/app/test_erasure_tick.py -p no:cacheprovider`

### [ ] Phase 6: F-m11, the coverage probes

<!-- parallelizable: false -->

- [ ] Step 6.1: In `services/api/tests/db/test_erasure_coverage.py:60-69`, give `_schema_columns` an optional `conn: AsyncConnection | None = None`: with a connection it runs the three queries on it, without one it opens its own engine as today
  - Why: an uncommitted probe table is visible only on its own connection (research §Selected Approach (f))
  - Success: the existing tests pass unchanged
  - Validation: step 6.4
- [ ] Step 6.2: Extend probe (c) at `:174-196`: add `flags char(1)[]` (the `_bpchar` array) and `words text[]` (the `_text` array) to `zz_probe_text`, and add both to the expected list in sorted order; rename the comment to name the text-array branch
  - Why: review F-m11; task "the citext and text-array branches each get a probe"
  - Success: the probe passes
  - Validation: step 6.4
- [ ] Step 6.3: Add `test_a_new_citext_column_is_reported`: in one `engine.connect()` transaction, `CREATE EXTENSION IF NOT EXISTS citext`; on a permission or availability error, roll back and `pytest.skip` with the reason (research assumption 4); otherwise `CREATE TABLE zz_probe_citext (id uuid PRIMARY KEY, nick citext, nicks citext[])`, call `_schema_columns(migrated_db, conn)` and assert the missing list is exactly `[("zz_probe_citext", "nick"), ("zz_probe_citext", "nicks")]`; roll the transaction back, so neither the extension nor the table outlives the test
  - Why: review F-m11 ("citext where the extension exists")
  - Success: passes, or skips with a stated reason (logged; a skip leaves the `citext` branch unprobed and the changes log says so)
  - Validation: step 6.4
- [ ] Step 6.4: Negative control N6, recorded in the changes log: (i) remove `'_bpchar'` from the array list in `_TEXT_COLUMNS` (`:55`): probe (c) fails on `flags`; (ii) remove `'_text'`: it fails on `words`; (iii) remove `OR udt_name = 'citext'`: the citext probe fails on `nick`; (iv) remove `'_citext'`: it fails on `nicks`. Restore each with `git -C <worktree> checkout -- services/api/tests/db/test_erasure_coverage.py` only after staging the final version, or by re-applying the exact text; verify the restore with `git diff`
  - Why: task "each get a probe in the negative control"; memory note on verifying the restore
  - Success: each of the four removals fails exactly its probe; the restored file passes
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_coverage.py -p no:cacheprovider`

### [ ] Phase 7: Docs

<!-- parallelizable: false -->

- [ ] Step 7.1: In `docs/DECISIONS.md:802` (item 14, A2), replace "Only a pact joined in flight can block, and the partner's leave or the pact's end releases it." with "A pending pact does not block (rework round 3): after the request nobody can sign it for the user, and a renewal refuses a member whose deletion is requested; an active or paused pact whose leave was refused blocks until the partner's leave or the pact's end releases it." Leave item 15's text as history
  - Why: task "correct DECISIONS A2's premise"; review F-M3
  - Success: the A2 premise matches the code
  - Validation: `(manual verification)` read the sentence against `adapters/db/erasure.py` `_OPEN_PACTS`
- [ ] Step 7.2: Add item 16 after item 15 (before `## David's decisions`, `:820`): "**Rework round 3** (slice wp9-erasure-export-retention-r3, 2026-12-29; the round-2 review's major F-M3 and minors F-m8 to F-m11; taken unattended on the plan's recommendations, David may override any)", with sub-bullets: renewal refused with `partner_left` when a member's deletion is requested or done (refuse, not skip; no contract change); `open_pacts` counts active and paused only, a pending pact with the erased pseudonym stays for the partner to leave (no notifier: follow-up); concurrent deletion answers the open id (`ErasureRequestTaken`); `data_exports.delete_attempted_at` in 0010 in place, `ct_jobs` UPDATE on it, failed rows rotate behind untried ones; the failure handler's bookkeeping guarded; the coverage probes for text arrays and citext (and whether citext skipped); the named follow-up: wire the real `LegalHold` adapter over sibling `wp9-report-block-admin-r3`'s 0009, classify `reports.target_id` and `holds.subject_id` in `PERSONAL_DATA_MAP`, re-point 0010's `down_revision` to 0009 and set `HEAD_REVISION` in `tests/db/support.py`, done by whichever slice lands second; AC-X12: none applies (no money, no new category of personal data, the four pact rules unchanged: renewal is not one of them, no camera)
  - Why: task "Record the round in the slice's DECISIONS section as rework round 3"; "name the wiring as a follow-up"
  - Success: item 16 exists inside "W10 decisions (slice wp9-erasure-export-retention, 2026-12-28)"
  - Validation: `grep -n "Rework round 3" docs/DECISIONS.md`
- [ ] Step 7.3: In `services/api/AGENTS.md` "Erasure, export and retention" (line 99): change "while the user still sits in a pact that has not ended" to "while the user still sits in an active or paused pact (a pending one never blocks)"; add "a request that loses a race with a concurrent one answers the open request's id"; in the retention part add "a failed delete marks the row's `delete_attempted_at`, so it sorts behind untried rows"; in "Pact commands" (line 92) add "`renew` refuses with `partner_left` when a member's deletion is requested (W10 rework round 3)". Leave line 5 (Overview) as resolved, and confirm `grep -n "<<<<<<<\|>>>>>>>\|=======" services/api/AGENTS.md docs/DECISIONS.md` prints nothing
  - Why: CLAUDE.md non-negotiable 7 (docs ship with the code); task "confirm it"
  - Success: AGENTS.md states the new rules; no conflict marker
  - Validation: the grep above

### [ ] Phase 8: Validation

<!-- parallelizable: false -->

- [ ] Step 8.1: Run project-wide validation with the slice staged (`git -C <worktree> add` of the files above; never commit)
  - Commands: `uv run --directory services/api ruff check`, `uv run --directory services/api ruff format --check`, `uv run --directory services/api mypy`, `uv run --directory services/api pytest -p no:cacheprovider`, `npm run check -w @cotraining/contracts`, then `node scripts/check.mjs` (must exit 0). A SQLSTATE XX000 on `ct_owner` is a concurrent run from a sibling slice: wait, rerun, note it in the changes log
- [ ] Step 8.2: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 8.3: Write the changes log `.rpi-tracking/changes/2026-12-29/wp9-erasure-export-retention-r3-changes.md` with `## Plan step status` and the negative controls N1 to N6, each with its failing output and its restore
- [ ] Step 8.4: For anything beyond minor: stop, document in the changes log, hand back to Review
- [ ] Step 8.5: Confirm scope: `git -C <worktree> status --short` shows no path under `apps/`, `scripts/spikes/`, `infra/` or `packages/contracts/` changed by this round, and every changed path is in "Files this plan touches"

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The verification entry point passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification
- A renewal with an erasure-requested member is refused, before and after completion — Command: `uv run --directory services/api pytest tests/app/test_pact_commands.py tests/app/test_erasure_tick.py -p no:cacheprovider` — Traces to: F-M3
- A pending pact does not block completion; active and paused do, in SQL and in the fake — Command: `uv run --directory services/api pytest tests/db/test_erasure_store.py tests/app/test_erasure_tick.py -p no:cacheprovider` — Traces to: F-M3
- Two racing deletion calls answer one id — Command: `uv run --directory services/api pytest tests/app/test_erasure_commands.py tests/db/test_erasure_store.py -p no:cacheprovider` — Traces to: F-m8
- Failed export deletes rotate behind fresh exports — Command: `uv run --directory services/api pytest tests/app/test_retention_tick.py tests/db/test_retention_store.py tests/db/test_grants.py -p no:cacheprovider` — Traces to: F-m9
- A failing bookkeeping write does not end the beat — Command: `uv run --directory services/api pytest tests/app/test_erasure_tick.py -p no:cacheprovider` — Traces to: F-m10
- The text-array and citext probes report their columns — Command: `uv run --directory services/api pytest tests/db/test_erasure_coverage.py -p no:cacheprovider` — Traces to: F-m11
- The contract did not change — Command: `npm run check -w @cotraining/contracts` — Traces to: research (no contract change)
- The legal-hold seam still holds — Command: `uv run --directory services/api pytest tests/test_legal_hold_seam.py -p no:cacheprovider` — Traces to: task "Keep legal_hold read through the port with the stub wired"

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Each negative control N1 to N6 failed before its restore — How to verify: read the changes log's failing output per control — Traces to: task "negative controls in the changes log"
- DECISIONS A2 and item 16 read true against the code — How to verify: read `docs/DECISIONS.md` items 14 and 16 beside `adapters/db/erasure.py` and `app/pact/commands.py` — Traces to: task
- Every file the round wrote is in this plan's list — How to verify: `git -C <worktree> status --short` against "Files this plan touches" — Traces to: task
- Refusing (not skipping) the renewal is what David wants — How to verify: David reads Open Decision 1 and item 16 — Traces to: review F-M3 "David may override"

## Testing

Characterisation first (step 0.2): the slice's app, HTTP and DB tests run green before any edit, and the counts are logged. Then each finding gets a test that fails without its fix:

- N1 (F-M3 renewal): remove the step 1.1 check; `test_renew_is_refused_when_a_member_has_requested_deletion` and the two order tests in `test_erasure_tick.py` fail.
- N2 (F-M3 open pacts): restore `('completed', 'ended')` in the fake and in `_OPEN_PACTS`; the pending cases in `test_erasure_tick.py` and `test_erasure_store.py` fail.
- N3 (F-m8): remove the `except ErasureRequestTaken` branch; the two-call test fails with `ErasureRequestTaken`.
- N4 (F-m9): remove the `mark_delete_failed` call; the rotation test fails (the fresh export stays `ready`).
- N5 (F-m10): remove the guard; the bookkeeping test raises.
- N6 (F-m11): four removals from `_TEXT_COLUMNS`, each failing exactly its probe.

Suites: `tests/app`, `tests/http`, `tests/db` (compose Postgres on 4711), the whole pytest run inside `node scripts/check.mjs`. Two tests change their expectation by design: round 2's "a pending pact blocks" (fake and SQL), now "does not block"; the changes log names both.

Why it was not caught: N/A - change; the round-2 tests encoded the A2 premise the review refuted

## Falsifiable Verification

- A partner cannot renew a completed pact with a member whose deletion is requested. Fails when: `renew` returns a `PactView` in the new tests, or a `pact_renewed` event appears after the request
- A pending pact never blocks an erasure completion. Fails when: `complete_due()` reports `blocked == 1` with the requester only in a pending pact, or `open_pacts` answers a pending pact's id in SQL
- An active or paused pact still blocks. Fails when: `open_pacts` answers `[]` for an active or paused membership with `left_at` unset
- The second of two racing deletion calls answers the first call's id. Fails when: the two-call test raises, returns a different id, or two request rows exist
- A failing export file cannot starve later exports. Fails when: after two beats with batch 2 and two failing keys, the fresh due export is still `ready`
- A failing bookkeeping write never ends the beat. Fails when: `complete_due()` raises, or y is not `done`
- Each text-type branch of the guard has a probe. Fails when: removing any one of `_bpchar`, `_text`, `citext`, `_citext` from `_TEXT_COLUMNS` leaves every test green (the citext pair only where the probe did not skip)
- The slice still verifies whole. Fails when: `node scripts/check.mjs` exits non-zero for a reason other than a logged concurrent-run XX000

## Bug Class and Guard

N/A - change: a rework round inside one unmerged slice, not a bug fix in shipped code; each finding gets its own test and negative control above.

## Risks

- The test role may not create `citext` — Mitigation: the probe skips with its reason; the changes log says the citext branch is then unprobed, and item 16 states it
- The compose Postgres is shared with the sibling slice — Mitigation: XX000 on `ct_owner` means wait and rerun; logged
- Excluding `pending` leaves an erased pseudonym in a partner's pending pact — Mitigation: it can never activate (no one signs for the user), the partner can leave it; stated in item 16 with a notifier as follow-up
- The renewal read adds one identity read per member per renewal — Mitigation: two members, renewal is rare
- A merge with sibling 0009 — Mitigation: 0010's `down_revision` stays 0008; the follow-up in item 16 names the re-point and the seam test fails until the wiring lands (by design, RT11)
- A negative control's restore could silently no-op — Mitigation: verify each restore with `git diff` and a green rerun (step 6.4)

## Open Decisions (resolve before implementing)

- Renewal with an erasing member: refuse with `partner_left` or skip the member — Recommended: refuse (research §Selected Approach (a): no contract change, matches the `ENDED` refusal, keeps "same members"). Taken unattended; recorded in item 16. Impact if deferred: none for implementation; David may overturn later by swapping the check for a filter
- A pending pact no longer blocks completion versus keeping it blocking with a lock and a post-commit sweep — Recommended: no longer blocks (research Alternative B rejected). Impact if deferred: none; recorded in item 16
- Retry marker column in 0010 versus paging past failed rows only — Recommended: the marker (research Alternative D rejected: it still starves past `retention_max_pages`). Impact if deferred: none; it is a schema change in an unmerged migration (flag `schemaChange`)

## Out of Scope

- `apps/`, `scripts/spikes/`, `infra/`, any mobile UI — Reason: task file ownership and "No mobile UI"
- The real `LegalHold` adapter and 0009's columns in the coverage map — Reason: the sibling slice owns 0009; named follow-up in item 16
- RT26 (named-push subject id), RT19, RT25, RT28, RT29, RT30, RT31, RT33, RT42 — Reason: stated limits or notes the review confirmed; RT26 needs an outbox payload change
- A deadline alarm or partner notifier for a blocked request or a pending pact with an erased member — Reason: needs a notifier (follow-up)
- Round 1's F-m3 (hold inside the claiming unit), F-m5, F-m7 — Reason: named follow-ups from earlier rounds, unchanged by this review
- Any deploy, `az`, `gh`, `eas` call, git remote, commit or push — Reason: D6 bounds; the main session owns commits; client repo merges are David's (A10)
