<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp9-report-block-admin-r3 | agent: research:wp9-report-block-admin-r3 -->
# Research: wp9-report-block-admin round 3 (integration onto the new main)

**Commit:** 94c463362d05d55a3d019372e365e1318696575c (worktree C:/dev/af-wt/wp9-report-block-admin-r3; the slice is staged, nothing committed)
**Branch:** run/wp9-report-block-admin-r3
**Repo:** cotraining
**Date:** 2026-12-29

Round 3 re-applies the reviewed slice (round 2 Complete, 0 critical, 0 major, 3 minor) onto a main that gained 503c803 (PactProfileScreen shows the server's streak), 557197c ("Konsekvens" replaces "Indsats"), 600ee3f and 87bda29. The task is to confirm the integration and fix only integration defects. This research finds none, so the plan is one DECISIONS line.

## Scope and Success Criteria

- Scope: the four integration checks of the task (PactProfileScreen and its tests, forfeit copy, DECISIONS order, a11y helper) and the repository check. Out: the three round-2 minors (F-m1 to F-m3), which are not integration defects, and anything under scripts/spikes/ or infra/.
- Assumptions: the sibling slices (wp10-runbook-release-config-r3, wp9-erasure-export-retention-r3) are not in this tree and are not checked. The review's three minors stay as the review left them (open for David), since the task says change nothing else.
- Success criteria for this research:
  - the planner can begin without re-investigating any of the four checks;
  - the selected approach is supported by cited evidence and a repository check run today.

### Start Gates

- Already shipped: NO - scripts/already-shipped.mjs exited 2 on a stale worktree (C:/af-wt/wp9-erasure-export-retention-r2 is not a git repository), so I searched by hand as the skill gives: `git log --all -i -F --grep` and `-S` for ReportPanel, BlockPanel and 0009_reports_blocks returned nothing; `git branch -a --list "*wp9-report-block*"` shows only run/wp9-report-block-admin, -r2 and -r3 (the slice's own rework branches, none merged); main (94c4633) holds no trust API or migration 0009 (`git -C C:/dev/cotraining worktree list`). The slice is not on main.
- Task kind: change - STAGE-INPUT taskKind absent; the task confirms and fixes an integration of an existing slice.
- Premise: CONFIRMED - each claim the task rests on is cited in Evidence below (the integration is clean on all four counts; the repository check is green).

## Research Questions

1. Does PactProfileScreen hold both the streak view and the Report/Block entry points, and do its tests?
2. Does any new Danish copy of this slice use "Indsats" for the forfeit?
3. Are the DECISIONS sections whole and ordered, and was the keep-both resolution clean?
4. Does the a11y helper still run in each screen test of the slice?
5. Does `node scripts/check.mjs` exit 0 with the slice staged?

## Selected Approach

Make no code change; the only change is one line recording round 3 in the slice's W10 DECISIONS section (docs/DECISIONS.md, after the "Rework round 2 kept ..." paragraph at line 807 or in its follow-up paragraph, inside the W10 section that ends before "## David's decisions" at line 815).

**Rationale:** All four integration checks pass on the code at 94c4633 and the check exits 0 (Evidence). There is no defect to fix, and the task forbids other changes. The line states: round 3 re-applied the slice onto main 94c4633 (503c803, 557197c, 600ee3f, 87bda29), PactProfileScreen keeps streak view and Report/Block, no integration defect, no code change.

**Pattern reference:** docs/DECISIONS.md:807 ("Rework round 2 kept the round-1 fixes ...") is the form of a round's own closing line.

**Implementation impact (preview, not a plan):**

- docs/DECISIONS.md: one line inside the W10 section, nothing else.
- The slice's own tracking files for round 3 (plan, changes), written by their phases.

## Evidence

### Codebase

- apps/mobile/features/pact/PactProfileScreen.tsx:4 (header comment names useStreakView, wp6-pact-profile-streak), :32 (`import { useStreakView } from '../streak/useStreakView'`), :181 (`const { view } = useStreakView(pact)`) - the streak view survived the merge.
- apps/mobile/features/pact/PactProfileScreen.tsx:26-27 (imports of BlockPanel and ReportPanel), :40-41 (`BLOCKABLE` pending, active, paused), :252-257 (`pact-profile-safety` block: ReportPanel for the partner, BlockPanel only while BLOCKABLE) - the slice's entry points survived. `git diff --cached -U0` of the file shows only the slice's additions at those places, none touching the streak lines.
- apps/mobile/features/pact/PactProfileScreen.test.tsx:78 (`answerStats`), :155 ("shows the server's streak, not a placeholder"), :165 (empty streak line), and :370-429 (describe "Report and Block on the partner": active, paused, block-then-report, completed with Report only) - both sets of cases are present. Line :147 and :334 comments name both.
- Copy: `git diff --cached -U0 | grep '^+' | grep -i indsats` returns nothing; `grep -ril indsats apps packages e2e services` (excluding node_modules) returns nothing. apps/mobile/lib/i18n/da.ts:68, :190, :202 read "Konsekvenser" / "Konsekvens: {{text}}" (from 557197c). The slice adds no copy that names the forfeit.
- docs/DECISIONS.md:762 (W9 wp6-pact-profile-streak), :768 (W9 wp8-forfeit-word), :772 (W9 wp4-s2-ws-dep), :783 (W10 wp9-report-block-admin, 32 added lines, one hunk `@@ -782,0 +783,32 @@`), :815 ("## David's decisions"). No conflict markers (`grep '<<<<<<<\|>>>>>>>'` empty). The W10 section is whole: decisions 1 to 16, the "Rework round 2" heading with 17 to 20, the closing and follow-up paragraphs. The slice is the last wave section, before David's decisions, in the same place earlier waves append.
- a11y helper (`checkEachTest` from lib/testing/a11y): count per slice test file at HEAD+staged: AdminReportsScreen.test.tsx 2, PactProfileScreen.test.tsx 4, BlockPanel.test.tsx 2, ReportPanel.test.tsx 2, VerifyScreen.test.tsx 5. features/auth/routes.test.tsx has 0, and also 0 at HEAD (`git show HEAD:... | grep -c`), so it is not a screen test and unchanged in kind.
- Repository check, run today in this worktree: first `node scripts/check.mjs` (default) failed at `contracts` for a missing install (`npm ci` not yet run); after `npm ci`, `node scripts/check.mjs --fast` failed once at mobile test: components/PactBand.test.tsx, "StreakChip ... draws {state: building, weeks: 3}", a 5000 ms timeout on the first case while sibling slices ran concurrently. PactBand is not in the slice (`git diff --cached --name-only | grep -c PactBand` is 0), and the file passes alone (42 passed, 1.9 s). The rerun: `check: all 18 steps ok (--fast)`, exit 0; pytest 1969 passed (no SQLSTATE XX000), mobile 1427 tests (91 suites, 2 more than round 2's 1425 because main added tests), web build ok. The tree was unchanged after the run (`git status` shows only staged entries).

### External

None.

### Conventions Observed

- Each screen test file calls `checkEachTest(...)` once per describe - PactBand.test.tsx:45, PactProfileScreen.test.tsx.
- A round's last word in DECISIONS is a paragraph under the slice's own wave heading (docs/DECISIONS.md:807).
- This repository takes verification from CLAUDE.md: `node scripts/check.mjs --fast` is every slice's verification (CLAUDE.md:59).

## Alternatives Evaluated

### Alternative A: Also fix the round-2 minors (F-m1 profile report of a blocked person, F-m2 hold release guard, F-m3 test title)

- Summary: take the review's open minors while the tree is open.
- Pros: closes three known gaps.
- Cons: widens the slice and the sealed diff.
- Rejected because: the task says to fix only integration defects and change nothing else; the review marked all three as not blocking and F-m1 as a decision for David.

### Alternative B: Re-run only the affected tests instead of the whole check

- Pros: faster.
- Rejected because: the task names `node scripts/check.mjs` exit 0 as the verification; it ran in full.

## Open Decisions for the User

- None for this round. The review's open items stay open for David: whether a member may hold more than one running pact (W5 decision 9), a hold on a closed report (decision 20), and the report path of a blocked person or a partner who left (F-m1).

## Potential Next Research

- The PactBand.test.tsx first-case 5 s timeout under concurrent runs - Reason: it failed once while sibling slices ran checks and passed alone and on rerun; one case, a note for the flake tally, not for this slice. Reference: the check log of today's first --fast run.
- A two-connection database test of Start racing a block - Reason: the lock-order argument is unproven by a run (round 2's lower-confidence note). Reference: .rpi-tracking/reviews/2026-12-28/wp9-report-block-admin-r2-review.md.
