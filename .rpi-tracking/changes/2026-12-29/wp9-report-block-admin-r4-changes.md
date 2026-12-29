<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp9-report-block-admin-r4 | agent: implement:wp9-report-block-admin-r4 -->
# Changes: wp9-report-block-admin round 4 (confirm on main 15ae3bd, record the round)

**Related plan:** `.rpi-tracking/plans/2026-12-29/wp9-report-block-admin-r4-plan.md`
**Implementation date:** 2026-12-29
**Cadence:** run-to-handoff (unattended, wf-wave)

## Summary

Round 4 confirms the staged wp9-report-block-admin slice on cotraining main 15ae3bd (94c4633 plus the one-line S-2 runbook fix). There was no integration defect, so this round changed no code. The only edit is one round 4 paragraph in the slice's W10 section of `docs/DECISIONS.md`. It records why round 3's wave was not landed (the union review found the erasure slice cannot merge beside this one, and this slice does not depend on erasure, so it lands first). It also names what erasure's integration round settles: the `ct_erasure` and `ct_jobs` grants on the 0009 tables, and the erasure handling of `reports.reporter_id`, `reports.target_id`, `blocks.blocker_id`, `blocks.blocked_id` and the `legal_holds` columns (`subject_id`, `placed_by`, `released_by`). No grant or migration was added. `COTRAINING_REQUIRE_DB=1 node scripts/check.mjs` exits 0 with the slice staged.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-29/wp9-report-block-admin-r4-changes.md`: this log.

### Modified

- `docs/DECISIONS.md`: added the round 4 paragraph (line 817) after the round 3 line and before `## David's decisions`. The file is staged with the rest of the slice (`git add`) and is not committed.

### Removed

- None.

## Validation

### Phase 1: Record round 4

- `grep -c "^Round 4 (re-review after the cut from main 15ae3bd" docs/DECISIONS.md`: pass (1; it was 0 before the edit, which is the negative control)
- `grep "^Round 4 (re-review" docs/DECISIONS.md | grep -c "ct_erasure.*ct_jobs.*reporter_id.*target_id.*blocker_id.*blocked_id.*legal_holds"`: pass (1)
- `grep -n "^Round 3 (re-review\|^Round 4 (re-review\|^## David's decisions" docs/DECISIONS.md`: pass (815, 817, 819, in that order)
- `git diff --name-only` before staging: pass (only `docs/DECISIONS.md`; the untracked files are only the round 4 research, plan and this log)
- `git diff --cached --name-only 15ae3bd -- scripts/spikes infra`: pass (empty)
- `git diff -- services/api/alembic`: pass (empty). `ls services/api/alembic/versions` ends at `0009_reports_blocks.py`, and its `down_revision` is `"0008"` (line 44), so there is one head.

### Phase 2: Project-wide validation

- `uv sync --project services/api`: pass (46 resolved, 45 checked)
- `npm ci`: pass
- `COTRAINING_REQUIRE_DB=1 node scripts/check.mjs`: pass, exit 0 on the first run. Output: "check: all 18 steps ok (--fast)", pytest "1969 passed in 309.04s" (DB required, no skips), mobile "Tests: 1427 passed, 1427 total" (91 suites). There was no SQLSTATE XX000 from a concurrent run and no PactBand timeout this time, so no rerun was needed.

### Manual verification (pending human)

- Landing into cotraining main is an A10 action. How to verify: David accepts the merge after the seal verify and the rebase (rpi-conventions "Merging a reviewed slice"). Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `docs/DECISIONS.md:817`, the round 4 paragraph |
| Step 1.2 | `[x]` | only `docs/DECISIONS.md` changed in source; nothing under `scripts/spikes/`, `infra/` or `services/api/alembic` |
| Step 2.1 | `[x]` | staged `docs/DECISIONS.md`; installs done; the check exited 0 |
| Step 2.2 | `[x]` | nothing to fix: no XX000 and no timeout |
| Step 2.3 | `[x]` | no failure needed a stop; no integration defect found |

## Additional or Deviating Changes

- None. The paragraph text is the plan's Step 1.1 text, with single backticks as the plan specifies.

## Blockers

- None.

## Release Summary

One source file changed this round: `docs/DECISIONS.md`, documentation only. The slice from rounds 1 to 3 is unchanged and staged: the trust API, migration 0009, screens 23 and 25, and the slice's DECISIONS section. There is no deploy, no remote and no migration run outside the local compose Postgres on localhost 4711. Landing order is this slice before wp9-erasure-export-retention. Erasure then gets an integration round that re-points 0010 to 0009 and settles the grants and column handling named in the round 4 line. The merge into cotraining main is David's A10 decision.
