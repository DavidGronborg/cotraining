<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-erasure-export-retention-r4 | agent: plan:wp9-erasure-export-retention-r4 -->
# Implementation Plan: wp9-erasure-export-retention, round 4 (integration beside wp9-report-block-admin)

**Research:** `.rpi-tracking/research/2026-12-29/wp9-erasure-export-retention-r4-research.md`
**Date:** 2026-12-29
**Task kind:** change - an integration and hardening round of an existing slice (STAGE-INPUT `taskKind`)
Recurrence verdict: DOWN - the class "a parallel slice's joining step left unowned and unwired after a merge" goes down because the legal-hold seam test becomes a wiring test that fails on any stub, the erasure coverage guard pins every 0009 column in `PERSONAL_DATA_MAP`, and the 0009 migration test asserts the exact hold grants instead of a blanket refusal

Run notes (unattended): the platform's `rpi-plan` 1.1.0 | 9902e1db174e and `rpi-conventions` 1.1.13 | 67c025802547 were read and equal `SKILLS.lock.json`. No Agent tool: the plan was written in this context. Commands come from the worktree's `CLAUDE.md` (external repository `C:/dev/cotraining`). Start gates (research `### Start Gates`): Already shipped NO, Task kind change, Premise CONFIRMED; nothing blocks. Paths are under `services/api/` unless they start with `docs/` or `.rpi-tracking/`.

## Overview

Resolve the 20 conflicted files of this slice against main's wp9-report-block-admin, re-point revision 0010 to 0009, replace `NoLegalHoldYet` with a read-only SQL `LegalHold` over `legal_holds`, grant `ct_erasure` and `ct_jobs` three `legal_holds` columns in 0010, classify every 0009 column in `PERSONAL_DATA_MAP`, and update DECISIONS, STORE-METADATA and RUNBOOK (union review F-C1, F-M1, F-m1, F-m2).

## Objectives

### User Requirements

- "Re-point alembic/versions/0010_erasure_export_retention.py down_revision from 0008 to 0009 and fix its docstring; tests/db/support.py HEAD_REVISION stays 0010; the seam test and the coverage guard must pass on the merged tree." — Source: STAGE-INPUT task item 1; union review F-C1
- "Replace the NoLegalHoldYet stub with a real LegalHold adapter over the legal_holds table from 0009, wired in composition and the fakes; erasure and retention skip a held subject." — Source: task item 2
- "In 0010 grant ct_erasure and ct_jobs exactly what they need on the 0009 tables (reports, blocks, legal_holds), least privilege, reversible in downgrade (F-M1)." — Source: task item 3
- "Decide and implement erasure handling of reports.reporter_id and target_id, blocks.blocker_id and blocked_id, legal_holds.subject_id, placed_by and released_by; add them to PERSONAL_DATA_MAP; say how user_held and held_subjects read the report_target kind. Mark each choice VERIFY for David ... Amend the report-block section's decision 12 ... to point at this round." — Source: task item 4
- "Update docs/STORE-METADATA.md (around lines 155 and 182 ...) per union F-m1, and RUNBOOK open items: the hosted erasure login (Key Vault secret, main.bicep, verify.mjs) and the overdue= weekly check (F-m2), as named open items only. Do not edit infra/." — Source: task item 5
- "Record round 4 in this slice's DECISIONS section." — Source: task item 6
- Every one of the 20 conflicted files is resolved (keep both sides as the task describes; migration head assertions take `HEAD_REVISION`; the pact renewal keeps BOTH checks); afterwards `git grep -n -E '^(<<<<<<<|>>>>>>>)'` prints nothing. — Source: task, IMPORTANT paragraph
- Verification: `node scripts/check.mjs` exits 0 with the slice staged. — Source: task, Verification

### Derived Objectives

- `reports.closed_by` (a foreign key to `users`) is classified too; the union review's list omitted it. — Derived from: research §Selected Approach item 5
- The five 0009 text columns the coverage guard reads (`reports.target_kind`, `reason`, `status`, `outcome`, `legal_holds.subject_kind`) are classified `KEEP_NOT_PERSONAL`. — Derived from: research §Evidence, `tests/db/test_erasure_coverage.py:25-55`
- `tests/db/test_reports_migration.py` (main's, not conflicted) moves to `HEAD_REVISION` and to the new grant matrix. — Derived from: research §Beyond the markers
- `tests/test_settings.py` count becomes 100. — Derived from: research §Beyond the markers, assumption A4

## Root Cause and Fix

N/A - change: an integration round, not a defect fix. The cause of the merge failure is recorded in union review F-C1 and F-M1.

## Context

### Files this plan touches

The 20 conflicted files (modify: resolve every block):

- `docs/DECISIONS.md` — modify: resolve, then amend report-block decision 12, rewrite erasure items that name `NoLegalHoldYet`, add item 17 (round 4)
- `services/api/cotraining/adapters/db/grants.py` — modify: resolve the docstring; add the `legal_holds` column grants for `ct_erasure` and `ct_jobs`
- `services/api/cotraining/adapters/db/uow.py` — modify: resolve (docstring, `trust` and `erasure`/`exports` members)
- `services/api/cotraining/app/events.py` — modify: resolve (both properties)
- `services/api/cotraining/app/pact/commands.py` — modify: resolve as code (both renewal checks)
- `services/api/cotraining/app/ports.py` — modify: resolve (3 spots, keep both)
- `services/api/cotraining/composition.py` — modify: resolve; `legal_hold(engine)` returns `SqlLegalHold`
- `services/api/cotraining/settings.py` — modify: resolve (both blocks)
- `services/api/tests/db/test_checkin_migration.py` — modify: resolve (`HEAD_REVISION`)
- `services/api/tests/db/test_identity_migration.py` — modify: resolve (`HEAD_REVISION`)
- `services/api/tests/db/test_migration.py` — modify: resolve (`HEAD_REVISION`)
- `services/api/tests/db/test_migration_admin.py` — modify: resolve (`HEAD_REVISION`, both parametrised cases, one docstring naming 0009 and 0010)
- `services/api/tests/db/test_outbox_migration.py` — modify: resolve (`HEAD_REVISION`)
- `services/api/tests/db/test_pact_migration.py` — modify: resolve (`HEAD_REVISION`)
- `services/api/tests/db/test_planning_migration.py` — modify: resolve (`HEAD_REVISION`)
- `services/api/tests/db/test_rescue_migration.py` — modify: resolve (`HEAD_REVISION`)
- `services/api/tests/db/test_stats_migration.py` — modify: resolve (`HEAD_REVISION`)
- `services/api/tests/fakes.py` — modify: resolve 8 hunks; add `TrustLegalHold`
- `services/api/tests/http/conftest.py` — modify: resolve (both member pairs)
- `services/api/tests/test_settings.py` — modify: resolve (both key blocks, count 100)

The round's other files:

- `services/api/alembic/versions/0010_erasure_export_retention.py` — modify: `down_revision = "0009"`, docstring, two GRANTs and two REVOKEs
- `services/api/cotraining/adapters/legal_hold.py` — modify: `SqlLegalHold(engine)` replaces `NoLegalHoldYet`
- `services/api/cotraining/app/erasure/model.py` — modify: 13 `PERSONAL_DATA_MAP` entries
- `services/api/tests/test_legal_hold_seam.py` — modify: the seam test becomes a wiring test with a negative control
- `services/api/tests/db/test_grants.py` — modify: the head matrix gains the two column grants
- `services/api/tests/db/test_reports_migration.py` — modify: `HEAD_REVISION`; the hold grants asserted
- `services/api/tests/db/test_legal_hold_store.py` — add: `SqlLegalHold` as `ct_erasure` and `ct_jobs`
- `services/api/tests/db/test_erasure_store.py` — modify: a held user waits, a released one completes, blocks and reports survive the completion
- `services/api/tests/app/test_erasure_tick.py` — modify: one test with `TrustLegalHold` over a hold placed in the in-memory trust tables
- `services/api/tests/app/test_pact_commands.py` — modify: the merged renewal (block refusal, erasure refusal, both)
- `services/api/AGENTS.md` — modify: the legal-hold and erasure-grants sentences
- `docs/STORE-METADATA.md` — modify: lines 155 and 182
- `docs/RUNBOOK.md` — modify: two open items
- Modify only if the run shows it needs it: `services/api/tests/db/test_erasure_coverage.py` (a negative control that names a 0009 column), `services/api/tests/db/test_erasure_migration.py` (a grant or downgrade assertion that lists 0010's statements), `services/api/tests/app/test_retention_tick.py` (only if the fake's import moves), `services/api/tests/test_tick.py` (only if the composition signature reaches it; research says it does not, `:624-668`)
- Read-only: `services/api/alembic/versions/0009_reports_blocks.py` (main's, frozen), `services/api/cotraining/adapters/db/retention.py` (adapter pattern), `services/api/cotraining/adapters/db/erasure.py` (no new statement), `services/api/cotraining/app/erasure/tick.py`, `services/api/cotraining/app/retention/tick.py`, `services/api/cotraining/app/trust/commands.py`, `services/api/tests/db/support.py` (`HEAD_REVISION` stays `"0010"`), `C:/dev/af-wt/w10c-union/.rpi-tracking/reviews/2026-12-29/wf-wave-wp9-report-block-admin-r3-union-review.md`
- `.rpi-tracking/` — this plan; the implementer's changes log and the review's files are theirs

### Standards to follow

- `CLAUDE.md` and `AGENTS.md` (worktree) — commands; one verification entry point `node scripts/check.mjs`
- `services/api/AGENTS.md`, Migrations — revisions are frozen history (literals only, no `cotraining` import, `tests/test_alembic_revisions.py`); the head grant matrix lives in `grants.py` and `tests/db/test_grants.py` compares it with the catalog
- `docs/DECISIONS.md` — unattended decisions are numbered items with VERIFY (David) marks; round 3 is item 16, so round 4 is item 17
- Test discipline — DB tests run as the real roles against the compose Postgres (127.0.0.1:4711), one run at a time; every new guard has a negative control
- D6 bounds — no camera, media, push or realtime I/O; the export zip stays behind its port with the stub; synthetic data only; no secrets; no deploy, `az`, `gh`, `eas` or git remote; never edit `infra/` or `scripts/spikes/`

### External dependencies

- None new. Existing: Python 3.12 via `uv`, SQLAlchemy async (`text()` as `adapters/db/retention.py`), Alembic, Postgres in compose. Install first: `uv sync --project services/api` and `npm ci` (research: `.venv` and `node_modules` are absent).

## Adjacent Code

- `cotraining/adapters/db/erasure.py:120-132, 240-265` — the completion; it writes nothing to the 0009 tables and stays unchanged, because every 0009 key is `KEEP_PSEUDONYM` (the user row keeps no personal column after erasure, round-1 decision 1).
- `cotraining/app/erasure/tick.py:105` — calls `user_held` before the completion; unchanged, the port keeps its shape (`app/ports.py:1185-1196`).
- `cotraining/app/retention/tick.py:108-114` — calls `held_subjects(kind, ids)` and `held_subjects("user", users)`; unchanged.
- `cotraining/app/trust/commands.py:305-329` — writes a hold with `subject_kind = 'report_target'` and `subject_id = report.target_id`; main's, unchanged. The adapter reads what it writes.
- `tests/fakes.py:1589-1603` `StubLegalHold` — stays for the existing tick tests; `TrustLegalHold` is added beside it.
- `alembic/versions/0009_reports_blocks.py:24-25` — says `ct_jobs` and `ct_erasure` get nothing; main's frozen revision text, not edited; DECISIONS decision 12 and the 0010 docstring carry the supersession.

## Simplest Version Considered

The smallest change that runs the merged tree: resolve the markers, re-point 0010, and wire an adapter that reads `legal_holds.subject_id` for a user id only. That leaves a session report's hold unread (its subject is a planned session, not a user) and leaves 13 columns failing the coverage guard. This plan adds the session-owner lookup (V4), because a hold on a member's session is a hold on that member's evidence; the column classifications, because the guard fails without them; and the grant assertions in the 0009 test, because main's test asserts the old blanket refusal. It writes no statement to the 0009 tables (Alternative A rejected in research) and grants nothing on `reports` or `blocks` (Alternative C rejected).

## Implementation Checklist

### [ ] Phase 1: Install and resolve the 20 conflicts

<!-- parallelizable: false -->

- [ ] Step 1.1: Install: `uv sync --project services/api` and `npm ci` from the worktree root
  - Why: research header (nothing installed)
  - Success: both exit 0
  - Validation: `uv run --directory services/api python -c "import cotraining"`
- [ ] Step 1.2: Resolve `docs/DECISIONS.md` keeping both: main's W10 report-block and wp10 sections first, then this slice's W10 section, unchanged in this step
  - Why: task IMPORTANT paragraph; research §The 20 conflicts
  - Success: no marker in the file; all three `## W10 decisions` headings present once each
  - Validation: `git grep -n -E '^(<<<<<<<|=======|>>>>>>>)' -- docs/DECISIONS.md` prints nothing
- [ ] Step 1.3: Resolve the keep-both code files: `cotraining/adapters/db/uow.py` (docstring names both; members `trust`, `erasure`, `exports`), `cotraining/app/events.py` (the `trust` property and the `erasure`/`exports` properties), `cotraining/app/ports.py` (3 spots: unit properties, the trust record block, the erasure/export blocks), `cotraining/settings.py` (both setting blocks), `cotraining/composition.py` (the `Container` fields `reports`, `admin`, `erasure`, `exports`, and the hunk near `:179-195`), `tests/http/conftest.py` (`reports`, `admin`, `erasure`, `exports`)
  - Why: research §The 20 conflicts, "Keep both sides, no code"
  - Success: no marker in these files; `ruff check` and `mypy` see no duplicate name
  - Validation: `uv run --directory services/api mypy`
- [ ] Step 1.4: Resolve `cotraining/adapters/db/grants.py` docstring keeping both sentences (the 0009 trust tables and this slice's erasure roles); the matrix change is Step 2.3
  - Why: research §The 20 conflicts
  - Success: no marker in the file
  - Validation: `uv run --directory services/api ruff check cotraining/adapters/db/grants.py`
- [ ] Step 1.5: Resolve `cotraining/app/pact/commands.py:515-528` as code: in the loop over current members keep main's `blocked_between` pair test and this slice's `erasure_requested_at` test, both raising `PARTNER_LEFT`
  - Why: task ("the pact renewal check keeps BOTH"); research §The 20 conflicts
  - Success: both checks present once each; tests in Step 5.5 pass
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py`
- [ ] Step 1.6: Resolve `tests/fakes.py` (8 hunks): imports include both `LegalHoldRecord` and `LegalHold`; the fake unit's constructor, saved snapshots, members `trust`, `exports`, `erasure`, and `snapshot`/`restore` cover all three stores
  - Why: research §The 20 conflicts, "Code, not keep-both"
  - Success: no marker; `snapshot` then `restore` round-trips trust, export and erasure tables
  - Validation: `uv run --directory services/api pytest tests/app`
- [ ] Step 1.7: Resolve `tests/test_settings.py`: both key blocks, the count assertion at `:142-148` is 100
  - Why: research §Beyond the markers, assumption A4
  - Success: the test passes with 100; if the real count differs, the implementer records the measured number and its arithmetic in the changes log rather than forcing 100
  - Validation: `uv run --directory services/api pytest tests/test_settings.py`
- [ ] Step 1.8: Resolve the nine migration tests (`tests/db/test_checkin_migration.py`, `test_identity_migration.py`, `test_migration.py`, `test_migration_admin.py`, `test_outbox_migration.py`, `test_pact_migration.py`, `test_planning_migration.py`, `test_rescue_migration.py`, `test_stats_migration.py`): every head assertion takes this slice's `HEAD_REVISION` form; a literal `"0009"` that names a pre-head or downgrade target stays literal; `test_migration_admin.py` keeps both parametrised cases (`0009-without-schema-create`, `0010-without-schema-create`, `:241-251`) and one docstring (`:6-16`) naming 0009 (reports, blocks, legal holds) and 0010 (erasure and export)
  - Why: task; research §Beyond the markers
  - Success: no marker in the nine files
  - Validation: `git grep -n -E '^(<<<<<<<|=======|>>>>>>>)' -- services/api/tests/db` prints nothing
- [ ] Step 1.9: Whole-tree marker check
  - Why: task Verification
  - Success: prints nothing
  - Validation: `git grep -n -E '^(<<<<<<<|>>>>>>>)'`

### [ ] Phase 2: Migration chain and grants

<!-- parallelizable: false -->

- [ ] Step 2.1: In `alembic/versions/0010_erasure_export_retention.py` set `Revises: 0009` and `down_revision = "0009"` (`:58`); rewrite the docstring near `:49` to name 0009 (reports, blocks, legal holds) and 0010 (erasure and export), drop "whichever slice lands second" and "built in parallel", and state that `ct_erasure` and `ct_jobs` get no privilege on `reports` or `blocks`
  - Why: task item 1; union F-C1
  - Success: one alembic head, `0010`
  - Validation: `uv run --directory services/api alembic heads` prints one head `0010` (it reads files only); `uv run --directory services/api pytest tests/test_alembic_revisions.py`
- [ ] Step 2.2: In the same revision add to `_GRANTS` (`:114-164`) `GRANT SELECT (released_at, subject_id, subject_kind) ON legal_holds TO ct_erasure` and the same `TO ct_jobs`; add the two matching `REVOKE SELECT (released_at, subject_id, subject_kind) ON legal_holds FROM ...` to `_REVOKES` (`:166-201`) so the downgrade removes them before 0009's tables go; literals only
  - Why: task item 3; union F-M1; research §Selected Approach item 4
  - Success: after upgrade the catalog shows exactly those column privileges; after `downgrade 0009` neither role has any privilege on `legal_holds`
  - Validation: Step 5.2 and Step 5.3 tests
- [ ] Step 2.3: In `cotraining/adapters/db/grants.py` `"legal_holds"` (`:513-516`) add `RoleGrant` entries for `ct_erasure` and `ct_jobs` with `column_privileges` SELECT on `released_at`, `subject_id`, `subject_kind`, in the existing `RoleGrant(column_privileges=...)` shape (`:496-516`); `reports` and `blocks` unchanged
  - Why: research §Conventions Observed (the head matrix lives in `grants.py`)
  - Success: `tests/db/test_grants.py` matrix equals the live catalog
  - Validation: `uv run --directory services/api pytest tests/db/test_grants.py`
- [ ] Step 2.4: In `tests/db/test_grants.py` add the expectation for the two column grants (and an explicit "no privilege" for both roles on `reports` and `blocks` if the file lists per-table refusals)
  - Why: research §Selected Approach item 4
  - Success: the test fails if either grant is removed from 0010 (negative control in Testing)
  - Validation: `uv run --directory services/api pytest tests/db/test_grants.py`

### [ ] Phase 3: The real LegalHold and its wiring

<!-- parallelizable: false -->

- [ ] Step 3.1: In `cotraining/adapters/legal_hold.py` replace `NoLegalHoldYet` with `SqlLegalHold(engine: AsyncEngine)`, one short connection per call, plain `text()` as `adapters/db/retention.py:85-100`:
  - `user_held(user_id)`: `SELECT EXISTS (SELECT 1 FROM legal_holds h WHERE h.released_at IS NULL AND h.subject_kind = 'report_target' AND (h.subject_id = :u OR h.subject_id IN (SELECT id FROM planned_sessions WHERE user_id = :u)))`
  - `held_subjects(kind, ids)`: for kind `"user"` the same set-wise (`= ANY(:ids)`, returning the user ids held directly or through a session they own); for any other kind an empty frozenset, without a query
  - module docstring: what the adapter reads, which login runs it (`ct_erasure` in the erasure tick, `ct_jobs` in retention), that `media_asset` has no mapping until WP4 widens `reports.target_kind` (D6), and the known race between the check and the completion (named follow-up)
  - Why: task item 2; research §Selected Approach items 2 and V4
  - Success: no `NoLegalHoldYet` left anywhere
  - Validation: `git grep -n NoLegalHoldYet` prints nothing (DECISIONS history excepted only if quoted as superseded; Step 6.1 says how)
- [ ] Step 3.2: In `cotraining/composition.py` change `legal_hold()` (`:82-89`) to `legal_hold(engine: AsyncEngine) -> LegalHold` returning `SqlLegalHold(engine)`; `build_erasure_tick` passes its `ct_erasure` engine (`:269-276`) and `build_retention_tick` its `ct_jobs` engine (`:289-294`); update the docstrings
  - Why: research §Selected Approach item 3
  - Success: the erasure tick reads holds as `ct_erasure`, retention as `ct_jobs`
  - Validation: `uv run --directory services/api pytest tests/test_tick.py tests/test_legal_hold_seam.py`
- [ ] Step 3.3: In `tests/fakes.py` add `TrustLegalHold(trust: TrustTables, planning: PlanningTables)` beside `StubLegalHold`, with the same semantics as `SqlLegalHold` over `TrustTables.holds` and the in-memory planned sessions; `StubLegalHold` stays
  - Why: task item 2 ("wired in ... the fakes"); research §Evidence `tests/fakes.py:1589-1603`
  - Success: Step 5.4 test passes
  - Validation: `uv run --directory services/api pytest tests/app/test_erasure_tick.py`
- [ ] Step 3.4: Rewrite `tests/test_legal_hold_seam.py` as a wiring test: `composition.legal_hold(engine)` returns a `SqlLegalHold` (build the engine with `create_engine` on a dummy URL; no connection is made); `check_seam(versions, hold)` raises when a migration mentions `legal_hold` and the wired hold is not a `SqlLegalHold`; negative control: a stub object passed to `check_seam` with a tmp versions dir holding a `legal_holds` mention raises
  - Why: task item 1 ("the seam test ... must pass on the merged tree"); recurrence verdict mechanism
  - Success: both tests pass; the negative control raises
  - Validation: `uv run --directory services/api pytest tests/test_legal_hold_seam.py`

### [ ] Phase 4: The 0009 columns in the erasure map

<!-- parallelizable: false -->

- [ ] Step 4.1: In `cotraining/app/erasure/model.py` `PERSONAL_DATA_MAP` (`:60-107`) add `KEEP_PSEUDONYM` (`_P`) entries, each with a `Handling` comment saying why: `reports.reporter_id` (V3), `reports.closed_by`, `reports.target_id` (V2), `blocks.blocker_id` and `blocks.blocked_id` (V1), `legal_holds.subject_id`, `legal_holds.placed_by`, `legal_holds.released_by`; and `KEEP_NOT_PERSONAL` (`_N`) entries for `reports.target_kind`, `reports.reason`, `reports.status`, `reports.outcome`, `legal_holds.subject_kind`; follow the `pact_members`, `reschedule_requests`, `forfeit_entries` pattern (`:69-92`)
  - Why: task item 4; research §Selected Approach item 5
  - Success: the coverage guard passes on the merged tree; `adapters/db/erasure.py` gains no statement
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_coverage.py`
- [ ] Step 4.2: If the guard names a 0009 column not listed in Step 4.1, classify it by the same rule (a key to `users` or an unkeyed user/session id is `_P`; a code or status text is `_N`; a key to `pacts` or `reports` belongs to `NOT_A_USER_ID` if the guard asks) and record it in the changes log; edit `tests/db/test_erasure_coverage.py` only if a negative control names a column that has changed
  - Why: research §Evidence `tests/db/test_erasure_coverage.py:78-96`
  - Success: guard green; each extra entry logged
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_coverage.py`

### [ ] Phase 5: Tests

<!-- parallelizable: false -->

- [ ] Step 5.1: In `tests/db/test_reports_migration.py` replace the head assertions `== "0009"` at `:75`, `:175` and `:196` with `HEAD_REVISION` (import from `tests.db.support`); the comment at `:196` says why (one transaction wraps every revision, so a refused 0009 downgrade leaves 0010)
  - Why: research §Beyond the markers
  - Success: the file passes at head 0010
  - Validation: `uv run --directory services/api pytest tests/db/test_reports_migration.py`
- [ ] Step 5.2: In the same file's `test_the_grants_are_least_privilege` (`:144-155`): `JOBS` and `ERASURE` are refused `SELECT count(*)` on `reports` and `blocks`; on `legal_holds` both may `SELECT subject_id, subject_kind, released_at` and are refused `SELECT placed_by FROM legal_holds`, `UPDATE legal_holds SET released_at = now()` and `DELETE FROM legal_holds`
  - Why: task item 3 (least privilege); union F-M1
  - Success: passes; fails if 0010 grants table-level SELECT (negative control in Testing)
  - Validation: `uv run --directory services/api pytest tests/db/test_reports_migration.py`
- [ ] Step 5.3: Add `tests/db/test_legal_hold_store.py`: with synthetic users, a pact, a planned session, a profile report and a session report placed as `ct_api` (helpers as `test_reports_migration.py`), `SqlLegalHold` over an engine for `ct_erasure` and one for `ct_jobs` (as `tests/db/support.py` builds role engines) returns: `user_held` true for a profile target with an active hold, true for the owner of a held session, false after release, false for a reporter of a held report; `held_subjects("user", ids)` returns exactly the held ids; `held_subjects("refresh_token", ids)` is empty
  - Why: task item 2; research §Selected Approach item 2, V3, V4
  - Success: all cases pass as both roles
  - Validation: `uv run --directory services/api pytest tests/db/test_legal_hold_store.py`
- [ ] Step 5.4: In `tests/app/test_erasure_tick.py` add one test: a hold placed in `TrustTables.holds` on the requesting user defers completion (`held`) through `TrustLegalHold`; released, the next beat completes
  - Why: task item 2 ("erasure ... skip a held subject")
  - Success: passes
  - Validation: `uv run --directory services/api pytest tests/app/test_erasure_tick.py`
- [ ] Step 5.5: In `tests/app/test_pact_commands.py` cover the merged renewal: a blocked pair is refused `PARTNER_LEFT`, a member with a requested erasure is refused `PARTNER_LEFT`, and a pair with both still refuses once
  - Why: task (both checks kept); research §The 20 conflicts
  - Success: three cases pass
  - Validation: `uv run --directory services/api pytest tests/app/test_pact_commands.py`
- [ ] Step 5.6: In `tests/db/test_erasure_store.py` add: a user under an active hold stays `held` through the erasure tick run as `ct_erasure` with `SqlLegalHold`; after release it completes; after completion the user's `blocks` row and `reports` row still exist with the same ids (pseudonyms) and the surviving member's block still reads
  - Why: task items 2 and 4; V1, V3
  - Success: passes
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_store.py`
- [ ] Step 5.7: Run the conditional files: if `tests/db/test_erasure_migration.py` lists 0010's grant or revoke statements, or `tests/test_tick.py` or `tests/app/test_retention_tick.py` fail on the signature or fake change, fix them in place and log it
  - Why: research §Plan input (conditional files)
  - Success: each passes
  - Validation: `uv run --directory services/api pytest tests/db/test_erasure_migration.py tests/test_tick.py tests/app/test_retention_tick.py`

### [ ] Phase 6: Docs and decisions

<!-- parallelizable: false -->

- [ ] Step 6.1: `docs/DECISIONS.md`, this slice's W10 section: rewrite the items that say `NoLegalHoldYet` stays wired (near `:859`, `:877`) and the "whichever slice lands second" lines (near `:842`, `:845`) as "Superseded by item 17"; add item 17 "Round 4 (integration beside wp9-report-block-admin, union review F-C1, F-M1, F-m1, F-m2)": the re-point, the three-column grants and why nothing on `reports`/`blocks`, `SqlLegalHold` and the logins, the column classes, and V1 to V5 each marked VERIFY (David) with its alternative (V1 delete blocks needs DELETE on `blocks`; V2 an open report as a deferral; V3 reporter; V4 session owner; V5 the event-payload sweep), plus the named follow-ups (check-to-completion race, `media_asset` mapping, reports and blocks in the export, the hold on an already erased target)
  - Why: task items 4 and 6; research §Selected Approach item 6
  - Success: item 17 exists; each V carries "VERIFY (David)"
  - Validation: `grep -n "VERIFY (David)" docs/DECISIONS.md` shows the five V lines in item 17
- [ ] Step 6.2: `docs/DECISIONS.md`, report-block section decision 12 (`:799`): append one sentence: "Superseded in part by wp9-erasure-export-retention W10 item 17 (round 4): 0010 grants `ct_erasure` and `ct_jobs` SELECT on `legal_holds (released_at, subject_id, subject_kind)` and still nothing on `reports` or `blocks`; 0010 now revises 0009."
  - Why: task item 4
  - Success: the sentence is present; the rest of decision 12 unchanged
  - Validation: `(manual verification)` read the decision
- [ ] Step 6.3: `docs/STORE-METADATA.md`: line 155 says `DELETE /v1/me` (AC-9.2) has landed in the API (`wp9-erasure-export-retention`), completion after 30 days, and that the in-app screens and the web link are still open; reports, blocks and legal holds are kept with their user keys as pseudonyms (VERIFY, David), an active hold defers completion; line 182 row status: "API landed; in-app screens and web link open"
  - Why: task item 5; union F-m1
  - Success: no "not landed" sentence about `DELETE /me` remains
  - Validation: `grep -n "not landed" docs/STORE-METADATA.md` prints no deletion line
- [ ] Step 6.4: `docs/RUNBOOK.md` `## Open items` (`:80-88`): add "The hosted erasure login: a Key Vault secret for `COTRAINING_DATABASE_URL_ERASURE`, its wiring in `infra/main.bicep` and `infra/verify.mjs` (an infra slice; until then the hosted erasure completion is off, wp9-erasure-export-retention decision 7)" and "The weekly check reads the tick's `overdue=` count of erasure requests (none is alerted yet)"; named open items only, no `infra/` edit
  - Why: task item 5; union F-m2
  - Success: both items present
  - Validation: `grep -n "overdue=" docs/RUNBOOK.md`
- [ ] Step 6.5: `services/api/AGENTS.md`: replace the sentence about the legal-hold seam / `NoLegalHoldYet` with `SqlLegalHold` (who reads it, as which login) and add the 0010 `legal_holds` column grants to the grants paragraph
  - Why: CLAUDE.md rule "docs ship with the code"; research §Plan input
  - Success: no `NoLegalHoldYet` in AGENTS.md
  - Validation: `git grep -n NoLegalHoldYet -- services/api/AGENTS.md` prints nothing

### [ ] Phase 7: Validation

<!-- parallelizable: false -->

- [ ] Step 7.1: Run project-wide validation with the compose Postgres up and the slice staged
  - Commands: `git grep -n -E '^(<<<<<<<|>>>>>>>)'` (prints nothing), `node scripts/check.mjs` (exit 0). On SQLSTATE XX000 on `ct_owner`: a concurrent run on the shared database; wait, rerun, and note it in the changes log (assumption A3)
- [ ] Step 7.2: Fix minor issues inline (ruff, format, mypy)
- [ ] Step 7.3: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- No conflict marker in the tree — Command: `git grep -n -E '^(<<<<<<<|>>>>>>>)'` prints nothing — Traces to: task Verification
- One alembic head, 0010 revising 0009 — Command: `uv run --directory services/api alembic heads` — Traces to: task item 1
- The chain passes — Command: `node scripts/check.mjs` exits 0 — Traces to: task Verification
- The seam test, coverage guard, grant matrix and the 0009 test pass — Command: `uv run --directory services/api pytest tests/test_legal_hold_seam.py tests/db/test_erasure_coverage.py tests/db/test_grants.py tests/db/test_reports_migration.py tests/db/test_legal_hold_store.py` — Traces to: task items 1-3
- No stub left — Command: `git grep -n NoLegalHoldYet -- services/` prints nothing — Traces to: task item 2

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- V1 to V5 accepted or overturned — How to verify: David reads DECISIONS item 17 — Traces to: task item 4
- STORE-METADATA and RUNBOOK read correctly for a store submission — How to verify: read the two STORE-METADATA lines and the two RUNBOOK items — Traces to: task item 5

## Testing

Characterisation first: before Phase 2, after the conflicts are resolved, run `uv run --directory services/api pytest` once and record the expected reds in the changes log (two alembic heads, the seam test, the coverage guard, `test_reports_migration.py` head and grant asserts); every one of them must turn green by the end and nothing else may turn red. The existing erasure, export, retention, trust and pact suites are the behaviour to preserve.

Suites: `tests/app` (fakes), `tests/http`, `tests/db` (real roles on compose Postgres, one run at a time), `tests/test_legal_hold_seam.py`, then `node scripts/check.mjs`.

Negative controls (each run once, the result logged, then restored with `git checkout -- <file>` or by undoing the edit, never via a temp copy):

- N1: remove the `ct_erasure` GRANT from 0010 → `tests/db/test_grants.py` and `tests/db/test_legal_hold_store.py` fail.
- N2: change the grant to table-level `GRANT SELECT ON legal_holds TO ct_jobs` → `test_reports_migration.py` (refused `placed_by`) fails.
- N3: remove one 0009 entry (`blocks.blocker_id`) from `PERSONAL_DATA_MAP` → `test_erasure_coverage.py` fails.
- N4: make `composition.legal_hold` return `StubLegalHold()` → `test_legal_hold_seam.py` fails.
- N5: drop the session clause from `user_held` → the session-owner case in `test_legal_hold_store.py` fails.
- N6: drop main's block check from the renewal → `test_pact_commands.py` fails.

Why it was not caught: N/A - change: the merge failure was caught by the union review, as designed.

## Falsifiable Verification

- The merged tree has one migration head. Fails when: `alembic heads` prints two lines, or `0010` with `down_revision` `0008`.
- `ct_erasure` and `ct_jobs` read exactly three `legal_holds` columns and nothing of `reports` or `blocks`. Fails when: `test_reports_migration.py` succeeds a `SELECT count(*) FROM reports` as either role, or a `SELECT placed_by FROM legal_holds`, or `test_grants.py` reports a catalog/matrix difference.
- The downgrade removes the new grants. Fails when: after `downgrade 0009` `has_column_privilege('ct_erasure', 'legal_holds', 'subject_id', 'SELECT')` is true.
- An active hold defers erasure and a released one does not. Fails when: `test_erasure_store.py` shows the held user's request `completed`, or the released user's still `held` after a beat.
- A hold on a member's session holds that member. Fails when: `user_held(owner)` returns false in `test_legal_hold_store.py`.
- A block and a report survive the erasure of either party. Fails when: the `blocks` or `reports` row count for the erased user's ids drops after completion in `test_erasure_store.py`.
- Every 0009 column is classified. Fails when: `test_erasure_coverage.py` names a missing column.
- The renewal refuses for a block and for a requested erasure. Fails when: either case in `test_pact_commands.py` returns a renewed pact.
- No conflict marker and no stub remain. Fails when: `git grep -n -E '^(<<<<<<<|>>>>>>>)'` or `git grep -n NoLegalHoldYet -- services/` prints a line.

## Bug Class and Guard

N/A - change: an integration round. The recurrence mechanism (the seam wiring test, the coverage guard, the exact grant assertions) is described in the verdict line.

## Risks

- A resolution that silently drops one side of a keep-both hunk (a missing `Container` field or fake member) — Mitigation: `mypy` strict and the full `tests/app` and `tests/http` runs; Review compares each resolved hunk with both sides.
- The settings count differs from 100 — Mitigation: Step 1.7 records the measured count and its arithmetic instead of forcing it.
- A concurrent DB run on the shared compose Postgres (SQLSTATE XX000 on `ct_owner`) — Mitigation: wait and rerun, log it (A3).
- The hold check and completion race (a hold placed between `user_held` and the completion transaction in one beat) — Mitigation: named follow-up in item 17; holds are admin actions and the completion is 30 days after the request.
- The seal reads this round as an integration edit of the slice — Mitigation: expected; this round gets its own review and seal.
- Editing main's DECISIONS decision 12 — Mitigation: append one sentence only; the revision 0009 text stays frozen.

## Open Decisions (resolve before implementing)

- V1: a block keeps working after either party is erased (both ids kept as pseudonyms) — Recommended: keep the row (no DELETE grant on `blocks`). Impact if deferred: none; implemented as recommended and marked VERIFY (David); overturning needs a DELETE grant and a completion statement.
- V2: an open report under review is not a hold; only an admin placed hold defers completion — Recommended: as stated (24-hour review target vs 30-day completion). Impact if deferred: none; VERIFY (David).
- V3: an erased reporter's report stays as filed, `reporter_id` a pseudonym; the reporter is not held by a hold on the target — Recommended: as stated. Impact if deferred: none; VERIFY (David).
- V4: `user_held` reads a profile target by user id and a session target through the session's owner; other kinds hold nothing until WP4 — Recommended: as stated. Impact if deferred: none; VERIFY (David).
- V5: the existing event-payload sweep also strips the erased user's id from trust events, while the `reports` and `legal_holds` rows keep the link — Recommended: as stated. Impact if deferred: none; VERIFY (David).
- Reports and blocks in the data export (AC-9.3) — Recommended: not in this round, a named follow-up; it changes the export's content. Impact if deferred: the export shows trust actions only as events.
- A hold on an already erased target — Recommended: stays allowed, a note only. Impact if deferred: none.

## Out of Scope

- `infra/` (the hosted erasure login's Key Vault secret, `main.bicep`, `verify.mjs`) — Reason: task bound; named in RUNBOOK only.
- `scripts/spikes/`, `apps/` — Reason: task bound; no route or screen change, so the generated contract is not regenerated.
- Edits to revision 0009 or main's report-block code beyond the conflict resolution — Reason: landed history (research §Scope).
- The export zip's real sink, camera, media, push or realtime I/O — Reason: D6.
- Moving the hold check inside the completion transaction (research Alternative B) — Reason: a port change to code reviewed Complete; the race is a named follow-up.
- F-m12 (a test for the order among failed export rows) — Reason: round-3 Minor follow-up, not this integration round's task.
- Any deploy, `az`, `gh`, `eas` or git remote call; commits — Reason: D6 and A10; the main session owns commits.
