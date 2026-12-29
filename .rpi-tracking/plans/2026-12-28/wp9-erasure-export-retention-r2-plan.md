<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-report-block-admin-r2 | agent: plan:wp9-erasure-export-retention-r2 -->
# Implementation Plan: wp9-erasure-export-retention-r2 (rework round 2: erasure, export and retention)

**Research:** `.rpi-tracking/research/2026-12-28/wp9-erasure-export-retention-r2-research.md`
**Date:** 2026-12-28
**Task kind:** change - rework round 2 of a staged, unmerged slice: fixes F-M1 to F-M6 and the small minors of the round-1 review
Recurrence verdict: DOWN - the class "erasure leaves personal data or writes behind" goes down through one central access check, a completion guard, a fair rotation key and a catalog-based coverage guard that each fail a test when bypassed

Run notes (unattended): nobody could be asked; every assumption is logged under Open Decisions with a recommendation and is acted on as recommended. The worktree is an external repository (`C:/dev/cotraining`); its `CLAUDE.md` gives the commands. The Agent tool is not available to this role: the design check the skill delegates was done in this context. Round 1's work (staged in the worktree) is kept; this round edits it in place. Round 1's tracking files (`wp9-erasure-export-retention-*.md`, `.jsonl`) are read-only.

## Overview

Fix the six majors of the round-1 review (erasure access, pact leave ordering, export file and row consistency, export bounds and the off-loop zip, fair erasure batch order, coverage of uuid user columns without a foreign key), the small minors F-m4, F-m6 and F-m9, and record the round in DECISIONS, keeping migration 0010 and round 1's design.

## Objectives

### User Requirements

- "fix every major of the round-1 review, F-M1 to F-M6, and the minors where small, keeping round 1's work" — Source: task (STAGE-INPUT)
- "F-M1 refuse writes for a user whose erasure is requested (or delay completion past the access-token life), with a test and negative control" — Source: task
- "F-M2 completion leaves every non-terminal pact (and erases blobs) before it anonymises, or refuses to complete while one is open, tested with a failed leave" — Source: task
- "F-M3 never delete export rows whose files the tick cannot delete (no sink configured: keep rows or skip completion; file deletion tolerates one failed key)" — Source: task
- "F-M4 reuse a ready unexpired export or cap per user via a settings key, and build the zip off the event loop" — Source: task
- "F-M5 open requests before held ones so held requests cannot starve the batch, with a test of more held than the batch size" — Source: task
- "F-M6 the coverage guard also catches uuid user columns without a foreign key (name pattern or explicit allow-list), with a negative control" — Source: task
- "legal_hold ... keep reading it through your port with the stub wired, and name the wiring as a follow-up in the changes log. Migration stays 0010." — Source: task
- "Record the round in the slice's DECISIONS section as rework round 2. No mobile UI." — Source: task
- "your plan must list every file the round writes, including tests/db files" — Source: task; research §Files the round writes
- "node scripts/check.mjs exits 0 with the slice staged; negative controls listed in the changes log" — Source: task (Verification)

### Derived Objectives

- One access check in `current_user` covers every authenticated route, so F-m6 (a second erasure or an export after the request) is fixed with F-M1 — Derived from: research §Selected Approach 1
- A settle delay keeps an in-flight call from landing on an erased row — Derived from: research §Selected Approach 1
- Export files are deleted before their rows (F-m9) — Derived from: research §Selected Approach 3
- Blocked requests rotate (`checked_at`), so the F-M2 guard does not introduce a new starvation — Derived from: research §Selected Approach 5, Alternative D
- Retention pages past held rows (F-m4) — Derived from: research §Selected Approach 5 (F-m4)
- F-m1, F-m2 and F-m8 become stated limits in DECISIONS (text only) — Derived from: research §Scope

## Root Cause and Fix

N/A - change: a rework round on an unmerged slice; each major's cause is in the round-1 review and research §Start Gates (Premise).

## Context

### Files this plan touches

All paths are relative to the worktree `C:/dev/af-wt/wp9-erasure-export-retention-r2`. "modify" means the round writes it; "modify if needed" means the step names the condition; "read-only" means the round reads it and must not write it.

Source:

- `services/api/alembic/versions/0010_erasure_export_retention.py` — modify (`erasure_requests.checked_at`; `ct_erasure` SELECT (status) on `pacts`, SELECT (left_at) on `pact_members`, UPDATE (checked_at) on `erasure_requests`; matching revokes and downgrade)
- `services/api/cotraining/adapters/db/grants.py` — modify (the matrix for the 0010 grants)
- `services/api/cotraining/adapters/db/erasure.py` — modify (`_PENDING` order and settle filter, `mark_checked`, `open_pacts`, `export_keys`, `erase_user(exports_deleted=...)`)
- `services/api/cotraining/adapters/db/export.py` — modify (`lock_user`, `ready_export`)
- `services/api/cotraining/adapters/db/retention.py` — modify (`due(..., offset)`)
- `services/api/cotraining/adapters/db/identity.py` — modify if needed (only if `access_open` needs a store method that `get_user` does not already give)
- `services/api/cotraining/app/ports.py` — modify (`ErasureStore`, `ExportStore`, `RetentionStore` signatures; `ErasureResult.exports_kept`)
- `services/api/cotraining/app/erasure/commands.py` — modify (leave pacts and erase blobs before the request commits)
- `services/api/cotraining/app/erasure/tick.py` — modify (completion guard, `ErasureCounts.blocked` and `exports_kept`, files before rows, per-key tolerance, `checked_at` marking, settle cut-off)
- `services/api/cotraining/app/erasure/model.py` — modify (`NOT_A_USER_ID`; `domain_events.actor_id` in `PERSONAL_DATA_MAP`; comment on `data_exports` handling)
- `services/api/cotraining/app/erasure/__init__.py` — modify if needed (only if it re-exports a renamed or new name)
- `services/api/cotraining/app/export/service.py` — modify (user-row lock, reuse window, `asyncio.to_thread(build_export, ...)`)
- `services/api/cotraining/app/export/builder.py` — read-only (`build_export` is pure; called from a thread)
- `services/api/cotraining/app/retention/tick.py` — modify (page past held rows up to `retention_max_pages`)
- `services/api/cotraining/app/identity/commands.py` — modify (`IdentityService.access_open(user_id)`)
- `services/api/cotraining/http/deps.py` — modify (`current_user` async, asks `access_open`, 401 with the existing body)
- `services/api/cotraining/http/me.py` — read-only (router-level `current_user`; export and erasure routes)
- `services/api/cotraining/http/auth.py` — read-only (public sign-in and refresh, which refuse the user themselves)
- `services/api/cotraining/settings.py` — modify (`erasure_settle_seconds` 60, `export_reuse_minutes` 60, `retention_max_pages` 5, each "(proposal)")
- `services/api/cotraining/composition.py` — modify if needed (only if `ErasureTick`, `ExportService` or `RetentionTick` take the new settings through their constructors)
- `services/api/cotraining/jobs/tick.py` — modify (log line gains `blocked` and `exports_kept`)
- `services/api/cotraining/adapters/legal_hold.py` — read-only (`NoLegalHoldYet` stays wired)
- `services/api/cotraining/domain/pact.py`, `services/api/cotraining/adapters/db/pacts.py`, `services/api/cotraining/app/pact/commands.py` — read-only (leave semantics, `list_pacts_for`)

Tests:

- `services/api/tests/fakes.py` — modify (`InMemoryErasureStore`, export and retention fakes follow the new ports)
- `services/api/tests/app/erasure_support.py` — modify (world helpers: pacts in progress, a raising sink, a failing leave)
- `services/api/tests/app/test_erasure_commands.py` — modify (failed leave, leave before request)
- `services/api/tests/app/test_erasure_tick.py` — modify (blocked guard, no-sink, one failed key, file-before-row order, held starvation, blocked rotation, settle filter)
- `services/api/tests/app/test_export_service.py` — modify (reuse, window, expiry, off-loop build)
- `services/api/tests/app/test_retention_tick.py` — modify (held rows beyond the batch; F-m5 rename is out of scope)
- `services/api/tests/http/test_erasure_access.py` — add (401 on every route after the request; route enumeration; negative control)
- `services/api/tests/http/test_erasure_routes.py` — modify (round-1 cases that call a route after `DELETE /v1/me` now expect 401)
- `services/api/tests/http/test_export_routes.py` — modify (export after the request answers 401; reuse returns the same id)
- `services/api/tests/http/conftest.py` — modify if needed (only if the fake container lacks what `access_open` reads)
- `services/api/tests/test_settings.py` — modify (the three new keys and their bounds)
- `services/api/tests/test_tick.py` — modify (the log line)
- `services/api/tests/test_legal_hold_seam.py` — read-only (stays as round 1 wrote it)
- `services/api/tests/http/test_pact_membership.py` — read-only (the route-enumeration pattern for Step 6.1)
- `services/api/tests/db/test_erasure_store.py` — modify (`pending_requests` order and settle filter, `mark_checked`, `open_pacts`, `export_keys`, `erase_user` with kept rows, `ct_erasure` still cannot UPDATE `pacts.status`)
- `services/api/tests/db/test_export_store.py` — modify (`ready_export`, `lock_user`, two concurrent requests yield one row)
- `services/api/tests/db/test_retention_store.py` — modify (`due` honours `offset`)
- `services/api/tests/db/test_erasure_coverage.py` — modify (third catalog query, `NOT_A_USER_ID`, two negative controls, no-overlap test)
- `services/api/tests/db/test_erasure_migration.py` — modify (`checked_at`, the new grants, downgrade)
- `services/api/tests/db/test_grants.py` — modify (the matrix)
- `services/api/tests/db/test_migration.py` — modify if needed (only if it enumerates the columns of `erasure_requests`)
- `services/api/tests/db/support.py` — modify if needed (only if a helper is needed for the concurrent-lock test)

Docs, contracts and tracking:

- `docs/DECISIONS.md` — modify (the "W10 decisions" section, line 762: item "Rework round 2")
- `services/api/AGENTS.md` — modify (the access rule in `current_user`; the settle delay; the uuid coverage rule and `NOT_A_USER_ID`)
- `packages/contracts/openapi.json`, `packages/contracts/src/schema.d.ts` — modify if needed (only if `npm run check -w @cotraining/contracts` reports drift after the `current_user` change; none is planned)
- `.rpi-tracking/plans/2026-12-28/wp9-erasure-export-retention-r2-plan.md` — this file (read-only after the gate)
- `.rpi-tracking/changes/2026-12-28/wp9-erasure-export-retention-r2-changes.md` — add (the implementer's log)
- `.rpi-tracking/research/2026-12-28/wp9-erasure-export-retention-r2-research.md` — read-only
- `.rpi-tracking/reviews/2026-12-28/wp9-erasure-export-retention-review.md` — read-only (round 1's work list)

Not touched: `apps/`, `scripts/spikes/`, `infra/` (round 1 did not touch it).

### Standards to follow

- `CLAUDE.md` (worktree) — commands; `node scripts/check.mjs` is the slice's verification
- `services/api/AGENTS.md` — ports and fakes, one command one event, grants as literals mirrored in `grants.py`, every number in `settings.py`
- `infra/AGENTS.md` — compose Postgres ports for the DB tests (read-only)
- `docs/DECISIONS.md` W10 section — round 1's decisions this round keeps (two-phase erasure, `NoLegalHoldYet`, bookkeeping writes no event)
- Expand-contract does not apply: 0010 is unmerged and edited in place, as the task says ("Migration stays 0010")

### External dependencies

- None new. Python 3.12 via `uv sync --project services/api`; Node workspaces via `npm ci`; compose Postgres for `tests/db` (shared with other slices: SQLSTATE XX000 on `ct_owner` is a concurrent run, wait and rerun, note it).

## Adjacent Code

- `services/api/cotraining/app/identity/commands.py:184,364` — sign-in and refresh already refuse a user with `erasure_requested_at`; unchanged, `access_open` uses the same field
- `services/api/cotraining/http/deps.py:70-74` (`require_member`) — a second dependency that reads the database; unchanged, it runs after `current_user` and FastAPI caches `current_user` per request, so the access read happens once
- `services/api/cotraining/http/auth.py` (sign-in, refresh) — public routes without `current_user`; unchanged, they refuse the user themselves
- `services/api/cotraining/app/retention/tick.py:155-162,178-181` — the export step deletes the file first and skips without a sink; F-M3 copies this pattern, the step itself only gains paging
- `services/api/cotraining/adapters/db/pacts.py:97-101` — `list_pacts_for` (left_at IS NULL); unchanged, `_leave_pacts` keeps using it
- `services/api/cotraining/adapters/legal_hold.py` — `NoLegalHoldYet`; unchanged, the real adapter is a follow-up (sibling 0009)

## Simplest Version Considered

The smallest change per major: delay completion by `access_token_minutes` (F-M1), refuse completion while a pact is open (F-M2), skip row deletion without a sink (F-M3), reuse an export in a window (F-M4), `ORDER BY status = 'held'` (F-M5), a name pattern (F-M6). This plan adds three things beyond it, each from research: the central `current_user` check instead of the delay (the delay leaves seven write paths open for 15 minutes, Alternative A); leaving pacts before the request commits as well as the guard (the guard alone would block forever on a pact the user cannot leave once access is cut); the `checked_at` rotation key (sorting alone lets blocked open requests starve newer ones, Alternative D). The catalog rule replaces a name pattern because it needs no naming guess (Alternative E).

## Implementation Checklist

### [ ] Phase 0: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 0.1: Install and record the baseline at the worktree root
  - Why: task ("install what CLAUDE.md says"); characterisation before change
  - Commands: `uv sync --project services/api`; `npm ci`; `uv run --directory services/api pytest -q`
  - Success: the install succeeds; the pytest pass/fail count of round 1's staged tree is recorded in the changes log (a red baseline test is noted, not fixed unless a step below covers it)
  - Validation: the commands above

### [ ] Phase 1: Migration, grants and ports

<!-- parallelizable: false -->

- [ ] Step 1.1: Edit `services/api/alembic/versions/0010_erasure_export_retention.py`: add `checked_at timestamptz NULL` to `erasure_requests`; grant `ct_erasure` `SELECT (status)` on `pacts`, `SELECT (left_at)` on `pact_members`, and `UPDATE (checked_at)` on `erasure_requests` next to `(completed_at, status)` (`:131-139`); add the matching revokes in `downgrade`
  - Why: research §Selected Approach 2 (completion guard), 5 (rotation key)
  - Success: upgrade then downgrade then upgrade runs clean on a fresh database
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_migration.py -q` (after Step 6.6)
- [ ] Step 1.2: Mirror the three grants in the matrix in `services/api/cotraining/adapters/db/grants.py` (`ct_erasure` entries, `:187-217`)
  - Why: research §Conventions Observed (grants as literals mirrored in `GRANTS`)
  - Success: `tests/db/test_grants.py` compares the catalog to the matrix and passes
  - Validation: `uv run --directory services/api pytest tests/db/test_grants.py -q`
- [ ] Step 1.3: Change the ports in `services/api/cotraining/app/ports.py`: `ErasureStore.pending_requests(limit, settled_before)`, new `mark_checked(request_id, at)`, `open_pacts(user_id) -> Sequence[UUID]`, `export_keys(user_id) -> Sequence[str]`, `erase_user(user_id, tombstone_id, at, exports_deleted: Sequence[str])`; `ErasureResult.sink_keys` replaced by `exports_kept: int`; `ExportStore.lock_user(user_id)` and `ready_export(user_id, since, now) -> ExportRecord | None`; `RetentionStore.due(kind, before, limit, offset)`
  - Why: research §Selected Approach 1, 2, 3, 4, 5 (F-m4)
  - Success: `mypy` names every caller and adapter that does not yet match (fixed in Phases 2-4)
  - Validation: `uv run --directory services/api mypy` (green only after Phase 4)
- [ ] Step 1.4: Add `erasure_settle_seconds: int = 60`, `export_reuse_minutes: int = 60`, `retention_max_pages: int = 5` to `services/api/cotraining/settings.py`, each with a "(proposal)" comment and the bounds the existing keys use (`>= 0` for the first two, `>= 1` for the third)
  - Why: research §Selected Approach 1, 4, 5 (F-m4); Conventions (every number in settings)
  - Success: `Settings()` exposes the keys with those defaults
  - Validation: `uv run --directory services/api pytest tests/test_settings.py -q` (after Step 6.9)

### [ ] Phase 2: Postgres adapters

<!-- parallelizable: false -->

- [ ] Step 2.1: In `services/api/cotraining/adapters/db/erasure.py` rewrite `_PENDING` (`:62-68`) to `WHERE status IN ('open','held') AND requested_at <= :settled_before ORDER BY (status = 'held'), checked_at NULLS FIRST, requested_at, id LIMIT :limit`, and add `mark_checked` (`UPDATE erasure_requests SET checked_at = :at WHERE id = :id`)
  - Why: F-M5, F-M1 settle (research §Selected Approach 1, 5)
  - Success: open requests come before held, the least recently checked first; a request younger than the settle cut-off is not returned
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_store.py -q`
- [ ] Step 2.2: Add `open_pacts(user_id)` to `adapters/db/erasure.py`: pact ids of the user's memberships with `left_at IS NULL` in a pact whose `status NOT IN ('completed','ended')` (use the status names the domain uses, `domain/pact.py`)
  - Why: F-M2 completion guard (research §Selected Approach 2)
  - Success: returns the pact for an active membership, nothing for a left or terminal one, as `ct_erasure`
  - Validation: as Step 2.1
- [ ] Step 2.3: Add `export_keys(user_id)` and change `erase_user` in `adapters/db/erasure.py` (`:116-123,148-158`): `DELETE FROM data_exports WHERE user_id = :user_id AND sink_key = ANY(:keys)` with the deleted keys only; return `exports_kept` = the rows left for the user
  - Why: F-M3, F-m9 (research §Selected Approach 3)
  - Success: `erase_user(..., exports_deleted=[])` keeps every export row; with one key, deletes exactly that row
  - Validation: as Step 2.1
- [ ] Step 2.4: Add `lock_user(user_id)` (`SELECT id FROM users WHERE id = :u FOR UPDATE`) and `ready_export(user_id, since, now)` (newest `status = 'ready'` row with `created_at >= :since AND expires_at > :now`) to `services/api/cotraining/adapters/db/export.py`
  - Why: F-M4 (research §Selected Approach 4)
  - Success: as `ct_api`, the lock works with the existing column UPDATE grant on `users`; `ready_export` skips expired and old rows
  - Validation: `uv run --directory services/api pytest tests/db/test_export_store.py -q`
- [ ] Step 2.5: Add `offset` to the `_DUE` statements in `services/api/cotraining/adapters/db/retention.py` (`:30-48`): `... ORDER BY expiry, id LIMIT :limit OFFSET :offset`
  - Why: F-m4 (research §Selected Approach 5, F-m4)
  - Success: `due(kind, before, 2, 2)` returns the third and fourth rows
  - Validation: `uv run --directory services/api pytest tests/db/test_retention_store.py -q`

### [ ] Phase 3: Application services

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `IdentityService.access_open(user_id) -> bool` to `services/api/cotraining/app/identity/commands.py`: one `get_user`; `False` when `erasure_requested_at` is set; `True` for a missing user (unchanged behaviour: the command answers 404 as today)
  - Why: F-M1 (research §Selected Approach 1)
  - Success: unit-level behaviour covered by the HTTP tests of Step 6.1
  - Validation: `uv run --directory services/api pytest tests/http -q`
- [ ] Step 3.2: Reorder `request_erasure` in `services/api/cotraining/app/erasure/commands.py` (`:76-105`): run `_leave_pacts` (tolerating only `PactConflict` and `PactNotFound`, as now) and `erase_user_blobs` first, then commit the request; any other exception propagates before a request row exists. Keep the `_AlreadyRequested` path idempotent
  - Why: F-M2 (research §Selected Approach 2); user requirement "tested with a failed leave"
  - Success: a leave that raises leaves no request row and no revoked refresh token; a repeat call completes
  - Validation: `uv run --directory services/api pytest tests/app/test_erasure_commands.py -q`
- [ ] Step 3.3: In `services/api/cotraining/app/erasure/tick.py`: pass `settled_before = now - erasure_settle_seconds` to `pending_requests`; in `_complete`'s claiming unit call `open_pacts` and, when non-empty, raise a `_Blocked` that writes nothing; mark every request not completed this beat (held, blocked) with `mark_checked(now)` in its own small unit, as `_mark_held` (`:87-90`) does; `ErasureCounts` gains `blocked` and `exports_kept`
  - Why: F-M1 settle, F-M2 guard, F-M5 rotation (research §Selected Approach 1, 2, 5)
  - Success: a member of an active pact is not anonymised and counts `blocked`; a held or blocked request moves to the back of its group
  - Validation: `uv run --directory services/api pytest tests/app/test_erasure_tick.py -q`
- [ ] Step 3.4: In `app/erasure/tick.py`, before the commit of `_complete`: when a sink is configured, list `export_keys(user_id)`, delete each through the sink in its own `try/except` (count and log the failure by exception class, no message text), and pass the deleted keys to `erase_user(..., exports_deleted=keys)`; without a sink pass `[]`. Remove the post-commit file loop (`:97-101`)
  - Why: F-M3, F-m9 (research §Selected Approach 3)
  - Success: no sink keeps every row; one raising key of three keeps exactly that row; files go before rows
  - Validation: as Step 3.3
- [ ] Step 3.5: In `services/api/cotraining/app/export/service.py` (`:61-93`): inside the handler call `lock_user(user_id)`, then `ready_export(user_id, since=now - export_reuse_minutes, now)`; when it returns a row, return it with no event, no file and no insert; otherwise build with `await asyncio.to_thread(build_export, data, now)` and continue as today. With `export_reuse_minutes = 0` the lookup is skipped
  - Why: F-M4 (research §Selected Approach 4); user requirement "reuse a ready unexpired export ... build the zip off the event loop"
  - Success: a second request in the window returns the same `export_id` and `sink.put` runs once; the build runs on a thread that is not the loop's
  - Validation: `uv run --directory services/api pytest tests/app/test_export_service.py -q`
- [ ] Step 3.6: In `services/api/cotraining/app/retention/tick.py` `_step`: call `due(kind, before, limit, offset)` in a loop, growing `offset` by the rows seen, until `retention_batch` free rows are collected, a page comes back short, or `retention_max_pages` pages were read; then remove as today
  - Why: F-m4 (research §Selected Approach 5, F-m4)
  - Success: more held rows than `retention_batch` ahead of a free row no longer stop the free one from being pruned
  - Validation: `uv run --directory services/api pytest tests/app/test_retention_tick.py -q`
- [ ] Step 3.7: In `services/api/cotraining/app/erasure/model.py`: add `("domain_events","actor_id")` to `PERSONAL_DATA_MAP` as `Handling.EVENTS`; add `NOT_A_USER_ID: Mapping[tuple[str,str], str]` with `domain_events.pact_id`, `refresh_tokens.family_id`, `game_facts.session_id` and a reason each; comment that `data_exports` rows are deleted with their file, else kept until retention expires them
  - Why: F-M6, F-M3 (research §Selected Approach 3, 6)
  - Success: the coverage test of Step 6.5 passes with exactly these entries (confirm the list against the catalog; a further column found is classified here, and named in the changes log)
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_coverage.py -q`

### [ ] Phase 4: HTTP and wiring

<!-- parallelizable: false -->

- [ ] Step 4.1: Make `current_user` in `services/api/cotraining/http/deps.py` (`:50-62`) `async`; after the token verifies, `if not await container.identity.access_open(user_id): raise _UNAUTHORIZED`. The 401 body stays the existing one
  - Why: F-M1, F-m6 (research §Selected Approach 1, decision A1)
  - Success: every route under a router with `Depends(current_user)` answers 401 for a user whose erasure is requested
  - Validation: `uv run --directory services/api pytest tests/http -q`
- [ ] Step 4.2: Pass the new settings to `ErasureTick`, `ExportService` and `RetentionTick` in `services/api/cotraining/composition.py` if their constructors take them (otherwise the services read them from the settings object they already hold)
  - Why: Step 1.4 keys reach the code
  - Success: the services built by `composition` use the configured values
  - Validation: `uv run --directory services/api pytest tests/test_tick.py -q`
- [ ] Step 4.3: Add `blocked` and `exports_kept` to the erasure log line in `services/api/cotraining/jobs/tick.py`
  - Why: research §Open Decisions (the blocked count is shown in the tick log)
  - Success: the log line names both counts
  - Validation: as Step 4.2 (after Step 6.10)
- [ ] Step 4.4: Update `services/api/cotraining/adapters/db/identity.py`, `services/api/cotraining/app/erasure/__init__.py` and `services/api/tests/http/conftest.py` only if `mypy` or the tests show they must follow a changed name or signature; note each one touched in the changes log
  - Why: research §Files the round writes (conditional files)
  - Success: `mypy` reports no error
  - Validation: `uv run --directory services/api mypy`

### [ ] Phase 5: Fakes

<!-- parallelizable: false -->

- [ ] Step 5.1: Update `services/api/tests/fakes.py` (`InMemoryErasureStore` `:1226-1318`, the export and retention fakes) to the new ports with the same semantics as SQL: settle filter and fair order, `mark_checked`, `open_pacts`, `export_keys`, keyed row delete, `lock_user` (no-op), `ready_export`, `due` with `offset`
  - Why: research §Conventions Observed (a store port has a fake)
  - Success: app tests run on the fakes with the same outcomes as the DB tests
  - Validation: `uv run --directory services/api pytest tests/app -q`
- [ ] Step 5.2: Extend `services/api/tests/app/erasure_support.py` with: a member in an active pact, a sink whose `delete` raises on a chosen key and records the row count at call time, a pact service whose `leave` raises a non-conflict error once
  - Why: the tests of Phase 6 need them
  - Success: the helpers are used by Steps 6.2 and 6.3
  - Validation: as Step 5.1

### [ ] Phase 6: Tests and negative controls

<!-- parallelizable: false -->

- [ ] Step 6.1: Add `services/api/tests/http/test_erasure_access.py`: after `DELETE /v1/me`, the still-valid token gets 401 on `GET /v1/me`, `PATCH /v1/me`, `POST /v1/me/devices`, `POST /v1/pacts`, `POST /v1/me/export` and a second `DELETE /v1/me`, and the user row keeps its pre-request profile; a route-enumeration test (pattern: `tests/http/test_pact_membership.py:122-142`) fails when a non-public route lacks `current_user`. Adjust round-1 cases in `services/api/tests/http/test_erasure_routes.py` and `services/api/tests/http/test_export_routes.py` that call a route after the request to expect 401
  - Why: F-M1, F-m6; user requirement "with a test and negative control"
  - Success: the tests pass; negative control: make `access_open` return `True` and the `PATCH /v1/me` test fails; record the failing output in the changes log, then restore with `git checkout --` or by re-editing
  - Validation: `uv run --directory services/api pytest tests/http -q`
- [ ] Step 6.2: In `services/api/tests/app/test_erasure_commands.py`: a leave that raises a non-conflict error leaves no request row and no revoked refresh token; a repeat call completes the leave, erases blobs once and records the request
  - Why: F-M2; user requirement "tested with a failed leave"
  - Success: the tests pass
  - Validation: `uv run --directory services/api pytest tests/app/test_erasure_commands.py -q`
- [ ] Step 6.3: In `services/api/tests/app/test_erasure_tick.py`: (a) a member of an active pact is not anonymised and counts `blocked`, and completes after the pact ends; (b) no sink: request done, every export row kept; (c) a sink raising on key 1 of 3: keys 2 and 3 deleted, row 1 kept, request done; (d) file before row (row count at `delete` time); (e) `erasure_batch` = 2, five held requests older than one open: the open one completes in the first beat; (f) three blocked open requests ahead of a fourth: the fourth completes within two beats; (g) a request younger than `erasure_settle_seconds` is not taken
  - Why: F-M2, F-M3, F-m9, F-M5 (user requirement "a test of more held than the batch size"), F-M1 settle
  - Success: the tests pass. Negative controls, each recorded and restored: remove the `open_pacts` guard call, (a) fails; restore the unconditional row delete, (b) fails; sort by `requested_at` only, (e) fails
  - Validation: `uv run --directory services/api pytest tests/app/test_erasure_tick.py -q`
- [ ] Step 6.4: In `services/api/tests/app/test_export_service.py`: a second request in the window returns the same `export_id` and `put` runs once; after the window a new export is built; an expired export is not reused; with `export_reuse_minutes = 0` each request builds; the build runs off the loop (a patched `build_export` records `threading.get_ident()` and it differs from the loop thread's)
  - Why: F-M4
  - Success: the tests pass; negative control: remove the `ready_export` lookup and the same-id test fails (recorded, restored)
  - Validation: `uv run --directory services/api pytest tests/app/test_export_service.py -q`
- [ ] Step 6.5: In `services/api/tests/db/test_erasure_coverage.py` (`:17-31,44-49`): add the third catalog query (every `public` column of type `uuid`, not named `id`, with no `pg_constraint` `contype = 'f'` on it), joined to the FK and text sets; every hit must be in `PERSONAL_DATA_MAP` or `NOT_A_USER_ID`; add a test that the two do not overlap and name no missing column; negative controls as tests: (a) drop `("game_facts","verifier_id")` from a copy of the map and the guard reports exactly it; (b) `CREATE TABLE zz_probe (who uuid)` in the migrated test database and the guard reports `("zz_probe","who")`
  - Why: F-M6; user requirement "with a negative control"
  - Success: the tests pass, including both control tests
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_coverage.py -q`
- [ ] Step 6.6: In `services/api/tests/db/test_erasure_migration.py`: `checked_at` exists after upgrade and is gone after downgrade; `ct_erasure` holds SELECT on `pacts.status` and `pact_members.left_at` and UPDATE on `erasure_requests.checked_at`, and still cannot UPDATE `pacts.status`. Update `services/api/tests/db/test_grants.py` for the matrix, and `services/api/tests/db/test_migration.py` only if it lists `erasure_requests` columns
  - Why: Step 1.1, 1.2
  - Success: the tests pass
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_migration.py tests/db/test_grants.py tests/db/test_migration.py -q`
- [ ] Step 6.7: In `services/api/tests/db/test_erasure_store.py` (as `ct_erasure`): `pending_requests` order (open before held, `checked_at NULLS FIRST`) and settle filter; `mark_checked`; `open_pacts` for an active, a left and a terminal membership; `export_keys`; `erase_user(exports_deleted=[])` keeps the row and with one key deletes only it
  - Why: Steps 2.1-2.3
  - Success: the tests pass
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_store.py -q`
- [ ] Step 6.8: In `services/api/tests/db/test_export_store.py` (as `ct_api`): `ready_export` returns the newest ready unexpired row in the window and nothing otherwise; two concurrent `request_export` units for one user yield one row (use `services/api/tests/db/support.py` only if a two-connection helper is needed). In `services/api/tests/db/test_retention_store.py`: `due` honours `offset`
  - Why: Steps 2.4, 2.5
  - Success: the tests pass
  - Validation: `uv run --directory services/api pytest tests/db/test_export_store.py tests/db/test_retention_store.py -q`
- [ ] Step 6.9: In `services/api/tests/app/test_retention_tick.py`: more held rows than `retention_batch` ahead of a free row: the free row is pruned; negative control: one page only (`retention_max_pages = 1`) and it is not. In `services/api/tests/test_settings.py`: the three new keys, defaults and bounds
  - Why: F-m4, Step 1.4
  - Success: the tests pass
  - Validation: `uv run --directory services/api pytest tests/app/test_retention_tick.py tests/test_settings.py -q`
- [ ] Step 6.10: In `services/api/tests/test_tick.py`: the log line carries `blocked` and `exports_kept`
  - Why: Step 4.3
  - Success: the test passes
  - Validation: `uv run --directory services/api pytest tests/test_tick.py -q`

### [ ] Phase 7: Docs and records

<!-- parallelizable: false -->

- [ ] Step 7.1: Add item "Rework round 2" to the "W10 decisions" section of `docs/DECISIONS.md` (line 762): the six fixes and their decisions (A1 total access cut, A2 blocked requests wait, A3 reuse window, settle delay); the stated limits F-m1 (tombstone timestamps link to a nameless pseudonym only), F-m2 (partner pushes matched by display-name substring), F-m8 (payload scrub removes whole top-level keys: name the event types it hits, from round 1's map); the integration note that sibling 0009's `reports.target_id` and `holds.subject_id` must be classified in `PERSONAL_DATA_MAP` at the merge
  - Why: user requirement "Record the round in the slice's DECISIONS section as rework round 2"; research §Scope, §Selected Approach 6
  - Success: the item exists under the W10 heading
  - Validation: `(manual verification)` read the section
- [ ] Step 7.2: Update `services/api/AGENTS.md`: `current_user` refuses a user whose erasure is requested; a new uuid column without a foreign key goes in `PERSONAL_DATA_MAP` or `NOT_A_USER_ID`; the settle delay
  - Why: docs ship with the code (AGENTS.md rule)
  - Success: the rules are stated where round 1's erasure section is
  - Validation: `(manual verification)`
- [ ] Step 7.3: Write `.rpi-tracking/changes/2026-12-28/wp9-erasure-export-retention-r2-changes.md`: the step status, every file written (checked against this plan's list), every negative control with its failing output, any XX000 rerun, and the follow-ups: wiring the real `LegalHold` adapter over 0009's `holds` (`tests/test_legal_hold_seam.py`), classifying 0009's uuid columns, F-m3, F-m5, F-m7
  - Why: user requirement "name the wiring as a follow-up in the changes log"; "negative controls listed in the changes log"
  - Success: the log exists with those sections
  - Validation: `(manual verification)`

### [ ] Phase 8: Validation

<!-- parallelizable: false -->

- [ ] Step 8.1: Run project-wide validation with the slice staged (`git -C <worktree> add -A` of the round's files only; no commit)
  - Commands: `uv run --directory services/api ruff check`; `uv run --directory services/api ruff format --check`; `uv run --directory services/api mypy`; `uv run --directory services/api pytest`; `npm run check -w @cotraining/contracts`; `node scripts/check.mjs`
  - Success: `node scripts/check.mjs` exits 0. If the contracts check reports drift, run `npm run generate -w @cotraining/contracts` and say so in the changes log
- [ ] Step 8.2: Compare `git -C <worktree> status --short` with "Files this plan touches"; a written file missing from the list is a stop, not a fix-in-place
- [ ] Step 8.3: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 8.4: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The slice's verification passes — Command: `node scripts/check.mjs` (worktree root) — Traces to: task Verification
- A user whose erasure is requested gets 401 on every authenticated route — Command: `uv run --directory services/api pytest tests/http/test_erasure_access.py -q` — Traces to: F-M1, F-m6
- A failed leave leaves no request; completion is blocked while a pact is open — Command: `uv run --directory services/api pytest tests/app/test_erasure_commands.py tests/app/test_erasure_tick.py -q` — Traces to: F-M2
- No export row is deleted without its file — Command: `uv run --directory services/api pytest tests/app/test_erasure_tick.py tests/db/test_erasure_store.py -q` — Traces to: F-M3, F-m9
- Exports are reused in the window and built off the loop — Command: `uv run --directory services/api pytest tests/app/test_export_service.py tests/db/test_export_store.py -q` — Traces to: F-M4
- More held requests than the batch size do not starve an open one — Command: `uv run --directory services/api pytest tests/app/test_erasure_tick.py -q` — Traces to: F-M5
- The coverage guard reports a uuid column without a foreign key — Command: `uv run --directory services/api pytest tests/db/test_erasure_coverage.py -q` — Traces to: F-M6
- Retention prunes past held rows — Command: `uv run --directory services/api pytest tests/app/test_retention_tick.py tests/db/test_retention_store.py -q` — Traces to: F-m4

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Each negative control failed before restore, with its output in the changes log — How to verify: read the changes log's negative-control section — Traces to: task Verification
- DECISIONS records rework round 2 and the stated limits — How to verify: read `docs/DECISIONS.md` W10 section — Traces to: task
- Every file the round wrote is in this plan's list — How to verify: `git -C <worktree> status --short` against "Files this plan touches" — Traces to: task (round 1's tooling stop)

## Testing

Characterisation first: Step 0.1 records round 1's pytest result before any edit, so a change in an untouched test is visible. Unit tests on the fakes (`tests/app`), HTTP tests on the fake container (`tests/http`), DB tests against the compose Postgres with the real roles (`tests/db`). Negative controls, each recorded with its failing output and restored: `access_open` forced `True` (F-M1); the `open_pacts` guard removed (F-M2); the unconditional row delete restored (F-M3); the reuse lookup removed (F-M4); `requested_at`-only order (F-M5); a dropped map entry and a probe table (F-M6, as permanent tests); one retention page (F-m4). Restore with `git checkout -- <file>` only when the file has no other unstaged edit of this round; otherwise re-edit by hand. DB tests share the compose Postgres with other slices: SQLSTATE XX000 on `ct_owner` is a concurrent run, wait and rerun, and note it.

Why it was not caught: N/A - change: round 1's tests covered single-request paths only; the review found the gaps this round tests

## Falsifiable Verification

- After `DELETE /v1/me` the old token writes nothing. Fails when: `PATCH /v1/me` after the request answers 2xx, or the user row's profile changes
- No erasure request exists unless its pacts were left. Fails when: a test with a raising `leave` finds an `erasure_requests` row
- No member of an active pact is anonymised. Fails when: `test_erasure_tick` finds the user's `erased_at` set while a membership with `left_at IS NULL` in a non-terminal pact exists
- No export row is deleted whose file was not. Fails when: the no-sink or failed-key test finds fewer `data_exports` rows than undeleted files
- Two export requests inside the window make one file. Fails when: `sink.put` is called twice or two `export_id`s are returned
- The zip is built off the event loop. Fails when: the recorded thread id of `build_export` equals the loop thread's
- An open request completes despite more held requests than the batch size. Fails when: test (e) of Step 6.3 finds the open request still `open` after one beat
- A uuid column with no foreign key and no classification fails the guard. Fails when: the `zz_probe` test passes without `("zz_probe","who")` in the report
- `node scripts/check.mjs` exits 0. Fails when: it exits non-zero

## Bug Class and Guard

N/A - change: a rework of a new feature; the guards it adds (the route-enumeration test, the coverage rule) are part of the change, not a recurrence guard decision

## Risks

- A request stays blocked while a pact the user cannot leave (access cut) stays open — Mitigation: the leave runs before the request commits, so only a pact joined in the in-flight window can block; the partner's leave or the pact's end releases it; the `blocked` count is logged (Open Decision 3)
- `current_user` now reads the database on every authenticated call — Mitigation: one primary-key read, cached per request by FastAPI; noted in the changes log
- Changing `current_user` to `async` changes the OpenAPI output — Mitigation: the contracts check in Step 8.1; regenerate only if it reports drift
- The coverage rule finds more columns than the six research listed — Mitigation: Step 3.7 classifies each and names it in the changes log
- Sibling 0009's uuid columns fail the coverage test at the merge — Mitigation: stated in DECISIONS and the changes log as the integrator's step (the guard working)
- Concurrent DB test runs from other slices (XX000) — Mitigation: wait and rerun, note it
- A negative-control restore overwrites other work — Mitigation: restore by hand or `git checkout --` only on a file without other unstaged round edits

## Open Decisions (resolve before implementing)

- Access after an erasure request is total, reads included (A1) — Recommended: 401 on every authenticated route (one check, matches "cuts the user's access"); acted on. Impact if deferred: David may prefer reads open until completion so the app can show "deletion pending"; that is a method check in `current_user` later
- Reuse window `export_reuse_minutes` = 60 (A3; reuse chosen over a cap, Alternative C, because a cap changes the contract) — Recommended: keep 60; acted on. Impact if deferred: none; 0 gives a fresh zip every time
- A request blocked by an open pact waits without a time limit (A2) — Recommended: leave it, log `blocked`; acted on. Impact if deferred: no alarm at `due_at`; a notifier is a follow-up
- Settle delay `erasure_settle_seconds` = 60 — Recommended: keep; acted on. Impact if deferred: none
- F-M6 uses a catalog rule plus the explicit allow-list `NOT_A_USER_ID` rather than a name pattern (the task allows either) — Recommended: catalog rule; acted on. Impact if deferred: none
- Wiring the real `LegalHold` adapter — Recommended: the integrator's step when wp9-report-block-admin-r2 (0009) lands; named as a follow-up in the changes log. Impact if deferred: `NoLegalHoldYet` stays wired; holds are not honoured until then

## Out of Scope

- `apps/` and any mobile UI — Reason: task ("No mobile UI"; "Do not edit apps/")
- `scripts/spikes/`, `infra/` — Reason: task file ownership; round 1 did not touch `infra/`
- The real `LegalHold` adapter and 0009 — Reason: sibling slice in this wave; follow-up in the changes log
- F-m3 (hold check inside the claiming unit) — Reason: meaningful only once a real adapter exists
- F-m5 (rename a test) — Reason: cosmetic, deferred
- F-m7 (sink sweep of keys with no row) — Reason: belongs with the blob-sink adapter (WP4, D6)
- F-m2 subject-id matching of partner pushes — Reason: needs an outbox payload change in W5's trigger code; documented as a limit instead
- Any deploy, az, gh or eas call, git remote, commit or push — Reason: D6 bounds; the main session owns commits
