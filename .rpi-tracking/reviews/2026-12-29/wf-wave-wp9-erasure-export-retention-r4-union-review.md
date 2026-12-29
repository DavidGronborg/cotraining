<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp9-erasure-export-retention-r4 | agent: union-review:wp9-erasure-export-retention-r4 -->
# Review: wf-wave-wp9-erasure-export-retention-r4 union review (wp9-erasure-export-retention-r4 on cotraining main)

**Related plan:** `.rpi-tracking/plans/2026-12-29/wp9-erasure-export-retention-r4-plan.md` (in the slice worktree C:/dev/af-wt/wp9-erasure-export-retention-r4)
**Changes log:** `.rpi-tracking/changes/2026-12-29/wp9-erasure-export-retention-r4-changes.md` (slice worktree)
**Research:** `.rpi-tracking/research/2026-12-29/wp9-erasure-export-retention-r4-research.md` (slice worktree)
**Reviewed at commit:** 6059f15aade5403bab44e70632fda507fc128b34 (cotraining main; the slice's rounds 1 to 4 staged on top)
**Review date:** 2026-12-29

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 0

The wave has one slice, wp9-erasure-export-retention-r4, so the union is the slice against main: main already holds the sibling slices wp9-report-block-admin (c1e5998, revision 0009) and wp10-runbook-release-config (c1bedd2). I looked for what this slice and those landed slices change in common, and I found no integration defect. The round-3 union review's findings (F-C1 two alembic heads and 43 conflict hunks, F-M1 no hold grant for ct_erasure and ct_jobs, F-m1 STORE-METADATA, F-m2 RUNBOOK) all hold as fixed on the integrated tree.

Run notes (unattended): mode union-review. The integration worktree C:/dev/af-wt/w11-union sits at 6059f15 and holds none of the slice's changes. I read the slice's artefacts in its own worktree and diffed it there with `git -C C:/dev/af-wt/wp9-erasure-export-retention-r4 diff --cached 6059f15`: 86 files, all staged, no unstaged change outside `.rpi-tracking/`. The research commit is 6059f15 and equals both the slice HEAD and cotraining main now, so no rebase sits between the slice review and this one. Skill texts were read in the platform checkout: rpi-review v1.0.8 1e94c1dec59a, and rpi-conventions v1.1.13 67c025802547 in both the project copy and the preloaded copy. Both equal `SKILLS.lock.json`. Commands came from the slice worktree's `CLAUDE.md`. There was no Agent tool, so every check ran in this context. I touched no client environment, remote or deploy. DB tests ran only against the local compose Postgres on 127.0.0.1:4711, after I checked that no other client connection was open.

## Findings

Reported findings carry confidence 80 or more. Lower-confidence observations (50 to 79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

None.

Integration surfaces checked, with evidence:

- Migration chain: 0010 revises 0009 (`services/api/alembic/versions/0010_erasure_export_retention.py`, `down_revision = "0009"`), and `uv run alembic heads` prints exactly `0010 (head)`. Main's `tests/db/test_reports_migration.py` now uses `HEAD_REVISION` and passes.
- Conflict residue: `git grep -n -E '^(<<<<<<<|>>>>>>>|=======$)'` and the `--cached` grep for markers print nothing.
- Grants on main's 0009 tables: `services/api/cotraining/adapters/db/grants.py` gives `legal_holds` column SELECT on `released_at`, `subject_id` and `subject_kind` to ERASURE and JOBS, and gives `reports` and `blocks` nothing new. `tests/db/test_grants.py` compares that matrix with the live catalog and passes.
- Erasure statements against main's foreign keys: `services/api/cotraining/adapters/db/erasure.py:120-155` deletes nothing that a 0009 key references. `users` is anonymised in place, and `pacts` and `planned_sessions` are only updated. So `reports.reporter_id`, `reports.closed_by`, `blocks.*_id`, `legal_holds.placed_by` and `released_by`, and `reports.pact_id` and `blocks.pact_id` cannot make the completion fail. `tests/db/test_erasure_coverage.py` covers every 0009 user key and passes.
- Hold round trip: main writes `subject_kind = 'report_target'` with the report's target id (`cotraining/app/trust/commands.py`). `services/api/cotraining/adapters/legal_hold.py:32-48` reads exactly that, by user id or through the owner of a planned session.
- Shared command: `services/api/cotraining/app/pact/commands.py:516-523` keeps both main's blocked-pair check and this slice's requested-deletion check. Both raise `PARTNER_LEFT`.
- Shared auth seam: `services/api/cotraining/http/deps.py:70` makes `current_user` refuse a user whose erasure is requested, so main's trust routes are covered too. `tests/http/test_erasure_access.py` enumerates the routes, and main's hidden admin routes keep their 404 through `require_admin`.
- Contract: the `packages/contracts/openapi.json` diff adds lines only, so main's trust routes are intact, and `npm run check -w @cotraining/contracts` reports "committed client is current and type-checks".

## Review team

Posture: union
Findings log: NOT_WRITTEN (reason: the review has no finding rows, so the writer writes no file)

No member ran: a union review has no team. This section holds no finding rows. The two observations below are lower-confidence notes on tooling and scope. They are not defects of the integrated tree, so they get no row.

## Lower-confidence notes (below report threshold)

Confidence 50 to 79: recorded here, not filed as findings.

- The wave's declared list for the slice leaves out five files that round 4 and its rework changed: `tests/app/test_trust_legal_hold.py`, `tests/db/test_retention_store.py`, `tests/http/test_erasure_access.py`, `tests/app/erasure_support.py` and `cotraining/app/retention/tick.py`. It also lowercases four document paths, for example `docs/decisions.md` for `docs/DECISIONS.md`. Confidence: 60/100. Each of those files is named, with its reason, in the changes log's deviations or rework tables, and the slice review accepted them. If a case-sensitive or declared-only check reads this list, it could misreport them.
- The data export does not carry the user's reports, blocks or holds as table rows, only as events. Confidence: 55/100. The research names this as an open decision for David, because it changes the export's content.

## Documented Deviations (not findings)

- The deviations the slice review lists (test_erasure_access 404 expectation, erasure_support trust store, TrustLegalHold over stores, the dropped count(*) refusal on legal_holds, the USER alias for HOLD_USER) were rechecked only where they touch main's code. Each holds on the integrated tree.

## Outstanding (not findings)

- V1 to V5 and the admin-token note in DECISIONS item 17 wait for David's verification.
- The STORE-METADATA deletion lines and the two RUNBOOK open items wait for David's reading before a store submission.
- Landing on the client repository's main is an A10 action that David accepts first.
- The full `node scripts/check.mjs` was not re-run here, because it takes about 7 minutes. The slice's changes log records exit 0 for rework round 2.

## Validation Re-run (if performed)

- `uv run alembic heads`: pass, `0010 (head)`.
- `uv run ruff check`: pass. `uv run ruff format --check`: pass, 263 files. `uv run mypy`: pass, 251 source files.
- `uv run pytest --ignore=tests/db`: pass, 1857 passed.
- `uv run pytest tests/db/test_grants.py tests/db/test_reports_migration.py tests/db/test_legal_hold_store.py tests/db/test_erasure_migration.py tests/db/test_erasure_coverage.py tests/db/test_migration_admin.py`: pass, 69 passed, against the compose Postgres on 127.0.0.1:4711.
- `npm run check -w @cotraining/contracts`: pass.
- After the runs, the slice worktree shows no new change outside its staged files and its untracked round-4 tracking files.

## Follow-Up Work

### Deferred from scope (planned)

- The pre-transaction hold race, the `media_asset` mapping, reports and blocks in the export, and the hosted erasure login and `overdue=` alert. Source: DECISIONS item 17 and the plan's Out of Scope.

### Discovered during review (new)

- None.

## Iteration Path

- ✅ Complete → review done. User may proceed with commit/merge — but first clears any items under "Outstanding" (e.g. manual success criteria the review could not certify on the user's behalf).
