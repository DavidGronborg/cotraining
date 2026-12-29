<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-report-block-admin-r4 | agent: plan:wp9-report-block-admin-r4 -->
# Implementation Plan: wp9-report-block-admin round 4 (confirm on main 15ae3bd, record the round)

**Research:** `.rpi-tracking/research/2026-12-29/wp9-report-block-admin-r4-research.md`
**Date:** 2026-12-29
**Task kind:** change - STAGE-INPUT `taskKind`; a re-review round that adds one DECISIONS line and no code
Recurrence verdict: DOWN - cross-slice obligations silently dropped between rounds goes down because the round 4 record names each deferred grant and column explicitly for erasure's integration round

## Overview

Confirm the staged wp9-report-block-admin slice on cotraining main 15ae3bd and record round 4 as one paragraph in the slice's W10 DECISIONS section, changing no code.

## Objectives

### User Requirements

- "confirm the slice on the new main and change nothing unless it is an integration defect." — Source: STAGE-INPUT `task`
- "Record round 4 in the slice's DECISIONS section in one line, naming that erasure's integration round settles the ct_erasure and ct_jobs grants on the 0009 tables and the erasure handling of reporter_id, target_id, blocker_id, blocked_id and the legal_holds columns (do not add those grants here)." — Source: STAGE-INPUT `task`
- "Verification: node scripts/check.mjs exits 0 with the slice staged." — Source: STAGE-INPUT `task`
- Bounds (D6): no camera, media, push or realtime I/O; no real users; synthetic only; no secrets; no deploy, az, gh or eas call; no git remote; do not edit `scripts/spikes/` or `infra/`. — Source: STAGE-INPUT `task`

### Derived Objectives

- No integration defect exists on 15ae3bd, so `docs/DECISIONS.md` is the only file edited. — Derived from: research §Research Questions and §Evidence (main moved only by `docs/spikes/S-2.md`; one alembic head; check run 3 exit 0)
- The round 4 line says "this round changed no code" (round 3 review RT2 wording). — Derived from: research §Selected Approach
- The line names the three `legal_holds` columns concretely (`subject_id`, `placed_by`, `released_by`) so erasure's round inherits a complete list. — Derived from: research §Selected Approach; union review F-C1/F-M1

## Root Cause and Fix

N/A - change: a re-review record, not a defect fix.

## Context

### Files this plan touches

- `docs/DECISIONS.md` — modify: add one paragraph after line 815 (round 3 line), before `## David's decisions` (line 817)
- `services/api/alembic/versions/0009_reports_blocks.py` — read-only reference (lines 24-25, 43-44: no erasure grants by design; down_revision 0008)
- `.rpi-tracking/reviews/2026-12-29/wp9-report-block-admin-r3-review.md` — read-only reference
- `C:/dev/af-wt/w10c-union/.rpi-tracking/reviews/2026-12-29/wf-wave-wp9-report-block-admin-r3-union-review.md` — read-only reference (F-C1, F-M1)
- `scripts/check.mjs` — read-only; run for verification

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `services/api/AGENTS.md`, `apps/mobile/AGENTS.md` in the worktree — install and verification commands (`uv sync --project services/api`, `npm ci`, `node scripts/check.mjs`)
- `docs/DECISIONS.md` round-line convention — one paragraph per round at the end of the slice's section (`:622`, `:815`)

### External dependencies

- cotraining compose Postgres on port 4711 (local only) for the DB tests under `COTRAINING_REQUIRE_DB=1`. No client endpoint, no remote.

## Adjacent Code

- `docs/DECISIONS.md:815` — round 3 line; stays as is, the new line follows it.
- `docs/DECISIONS.md` W10 follow-ups paragraph of this section — already defers retention and erasure of reports, blocks and holds to wp9-erasure-export-retention; not changed, the round 4 line sharpens it with the grants and columns.
- `services/api/alembic/versions/0009_reports_blocks.py:24-25` — docstring says `ct_jobs` and `ct_erasure` get nothing; not changed (task forbids adding the grants here).

## Simplest Version Considered

The simplest version is the whole plan: run the check, add one paragraph. Nothing is added beyond it; rewording decision 20 (round 3 RT1 minor) was considered and rejected as not an integration defect (research Alternative B).

## Implementation Checklist

### [ ] Phase 1: Record round 4

<!-- parallelizable: false -->

- [ ] Step 1.1: Insert one paragraph at `docs/DECISIONS.md` after line 815, separated by a blank line, before `## David's decisions`. Text (one line):
  `Round 4 (re-review after the cut from main 15ae3bd, 94c4633 plus the S-2 runbook line): the integration holds and this round changed no code; round 3's wave was not landed because its union review found the erasure slice cannot merge beside this one, and this slice does not depend on it, so it lands first. Erasure's integration round settles the ``ct_erasure`` and ``ct_jobs`` grants on the 0009 tables and the erasure handling of ``reports.reporter_id``, ``reports.target_id``, ``blocks.blocker_id``, ``blocks.blocked_id`` and the ``legal_holds`` columns (``subject_id``, ``placed_by``, ``released_by``); this slice adds none of them.` (use single backticks in the file, as line 815 does)
  - Why: user requirement (record round 4, naming erasure's round); research §Selected Approach
  - Success: `grep -c "^Round 4 (re-review after the cut from main 15ae3bd" docs/DECISIONS.md` prints 1, and the line sits between the round 3 line and `## David's decisions`
  - Validation: `grep -n "^Round 3 (re-review\|^Round 4 (re-review\|^## David's decisions" docs/DECISIONS.md` shows the order 3, 4, David's
- [ ] Step 1.2: Confirm no other tracked file changed beyond the round 1-3 staged set and `docs/DECISIONS.md`.
  - Why: user requirement "change nothing unless it is an integration defect"; bounds (no `scripts/spikes/`, `infra/`)
  - Success: `git -C C:/dev/af-wt/wp9-report-block-admin-r4 diff --name-only` (unstaged) lists only `docs/DECISIONS.md` and the round 4 tracking files; `git diff --cached --name-only 15ae3bd -- scripts/spikes infra` prints nothing
  - Validation: the two git commands above

### [ ] Phase 2: Validation

<!-- parallelizable: false -->

- [ ] Step 2.1: Stage `docs/DECISIONS.md` (`git -C <worktree> add docs/DECISIONS.md`; the slice is verified staged, never committed) and run project-wide validation with the DB required
  - Commands: `uv sync --project services/api`, `npm ci`, then `COTRAINING_REQUIRE_DB=1 node scripts/check.mjs`
  - Success: exit 0, "all 18 steps ok", pytest about 1969 passed with no skips for DB, mobile 1427 passed
- [ ] Step 2.2: Fix minor issues inline. SQLSTATE XX000 on `ct_owner` is a concurrent run on the shared compose Postgres: wait and rerun, and note it in the changes log. A lone timeout in a file outside the slice (for example `components/PactBand.test.tsx`) is checked alone with `npx jest <file>` and the check rerun.
- [ ] Step 2.3: For anything beyond minor (a real failure in a slice file, two alembic heads, a conflict with main): stop, document it in the changes log and hand back to Review; do not fix code in this round without it being an integration defect.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The round 4 line exists once in the slice's W10 section — Command: `grep -c "^Round 4 (re-review after the cut from main 15ae3bd" docs/DECISIONS.md` prints 1 — Traces to: user requirement (record round 4)
- The line names every deferred item — Command: `grep "^Round 4 (re-review" docs/DECISIONS.md | grep -c "ct_erasure.*ct_jobs.*reporter_id.*target_id.*blocker_id.*blocked_id.*legal_holds"` prints 1 — Traces to: user requirement
- One alembic head — Command: `ls services/api/alembic/versions | tail -1` is `0009_reports_blocks.py` and `grep -n down_revision services/api/alembic/versions/0009_reports_blocks.py` shows `"0008"` — Traces to: research §Start Gates premise (4)
- No grant added — Command: `git -C <worktree> diff -- services/api/alembic` prints nothing — Traces to: user requirement "do not add those grants here"
- The full check passes with the slice staged — Command: `COTRAINING_REQUIRE_DB=1 node scripts/check.mjs` exits 0 — Traces to: user requirement (verification)

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Landing into cotraining main is an A10 action — How to verify: David accepts the merge after the seal verify and rebase (rpi-conventions "Merging a reviewed slice") — Traces to: research §Open Decisions

## Testing

No behaviour changes, so no characterisation tests are added; the existing suites are the characterisation. The full `node scripts/check.mjs` with `COTRAINING_REQUIRE_DB=1` runs every API test against the local compose Postgres (closing the union review's "Outstanding" 227 DB tests skipped in round 3) and every mobile test. Negative control: the grep for the round 4 line prints 0 before Step 1.1 and 1 after.

Why it was not caught: N/A - change, not a bug fix

## Falsifiable Verification

- The slice holds on main 15ae3bd with no code change. Fails when: `COTRAINING_REQUIRE_DB=1 node scripts/check.mjs` exits non-zero on a failure that is not XX000 concurrency and not reproducible outside the slice's files.
- Round 4 is recorded once with every deferred item named. Fails when: the grep for the round 4 line prints other than 1, or the line lacks any of `ct_erasure`, `ct_jobs`, `reporter_id`, `target_id`, `blocker_id`, `blocked_id`, `legal_holds`.
- No grant or migration was added. Fails when: `git diff -- services/api/alembic` prints any line, or a `0010_*` file appears in `services/api/alembic/versions`.
- Only `docs/DECISIONS.md` changed in source this round. Fails when: `git diff --name-only` lists any non-tracking path other than `docs/DECISIONS.md`.

## Bug Class and Guard

N/A - change: no defect class is fixed in this round.

## Risks

- A concurrent DB test run on the shared compose Postgres gives XX000 on `ct_owner` — Mitigation: wait and rerun, note it in the changes log (task note; seen in research run 1).
- A load-sensitive mobile test timeout outside the slice (PactBand) — Mitigation: run the file alone, rerun the check, note it.
- The wording drifts into deciding erasure's choices — Mitigation: the line names the items as erasure's, adds no decision on delete or pseudonymise.

## Open Decisions (resolve before implementing)

- None blocking. Carried for David, not decided here: decision 20's overclaim (round 3 RT1), device checks of screens 23 and 25 and the copy awaiting counsel, the admin-token revocation follow-up (round 3 RT4) — Recommended: leave them carried. Impact if deferred: none for landing; they remain open Minors and follow-ups.
- Landing order — Recommended: land this slice before erasure, then give erasure its integration round re-pointing 0010 to 0009. Impact if deferred: erasure stays unmergeable.

## Out of Scope

- `ct_erasure` and `ct_jobs` grants on `reports`, `blocks`, `legal_holds` — Reason: the task forbids them here; erasure's integration round settles them (union review F-M1).
- Erasure handling of 0009's user keys and `PERSONAL_DATA_MAP` entries — Reason: union review F-C1/F-M1 assign them to erasure's round.
- Rewording decision 20 — Reason: not an integration defect (research Alternative B).
- `scripts/spikes/`, `infra/`, any deploy, az, gh or eas call, any git remote, any commit — Reason: D6 bounds and the main session owns commits.
