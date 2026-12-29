<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp9-report-block-admin-r3 | agent: plan:wp9-report-block-admin-r3 -->
# Implementation Plan: wp9-report-block-admin round 3 (integration onto the new main)

**Research:** `.rpi-tracking/research/2026-12-29/wp9-report-block-admin-r3-research.md`
**Date:** 2026-12-29
**Task kind:** change - confirm and record the integration of an already reviewed slice onto main 94c4633
Recurrence verdict: DOWN - integration rounds resting on an unverified merge go down because each round records its four integration checks in DECISIONS

## Overview

Record round 3 of wp9-report-block-admin in its W10 DECISIONS section in one line, after re-confirming that the 3-way apply onto main 94c4633 left no integration defect, with no code change.

## Objectives

### User Requirements

- "confirm the integration on the new main and fix only integration defects: PactProfileScreen and its tests hold both the streak view and this slice's Report/Block entry points; any new Danish copy of this slice that names the forfeit uses 'Konsekvens', not 'Indsats'; the DECISIONS sections are whole and ordered; the a11y helper still runs in each screen test." — Source: task (STAGE-INPUT)
- "Change nothing else. Record round 3 in the slice's DECISIONS section in one line." — Source: task
- "Verification: node scripts/check.mjs exits 0 with the slice staged." — Source: task

### Derived Objectives

- No source, test, migration or contract file changes, because research found no integration defect on any of the four counts — Derived from: research §Selected Approach, §Evidence
- The round-2 minors (F-m1 to F-m3) stay open for David — Derived from: research §Alternatives Evaluated A

## Root Cause and Fix

N/A - change task: no defect; research found the integration clean.

## Context

### Files this plan touches

- docs/DECISIONS.md — modify: one line (a paragraph of one sentence) inside "## W10 decisions (slice wp9-report-block-admin, 2026-12-28)", after the "Follow-ups named by this slice: ..." paragraph and before "## David's decisions"
- apps/mobile/features/pact/PactProfileScreen.tsx — read-only reference (streak view :32, :181; Report/Block :26-27, :40-41, :252-257)
- apps/mobile/features/pact/PactProfileScreen.test.tsx — read-only reference (streak :155, :165; Report/Block describe :370-429)
- apps/mobile/features/admin/AdminReportsScreen.test.tsx, apps/mobile/features/report/BlockPanel.test.tsx, apps/mobile/features/report/ReportPanel.test.tsx, apps/mobile/features/verify/VerifyScreen.test.tsx — read-only reference (`checkEachTest` present)
- apps/mobile/lib/i18n/da.ts, apps/mobile/lib/i18n/en.ts — read-only reference (no "Indsats")
- .rpi-tracking/changes/2026-12-29/wp9-report-block-admin-r3-changes.md — add, written by the implement phase

### Standards to follow

- C:/dev/af-wt/wp9-report-block-admin-r3/CLAUDE.md — `node scripts/check.mjs --fast` (= default) is the slice's verification (CLAUDE.md:38, :59); Repeat threshold 3 (:85)
- docs/DECISIONS.md:807 — a round's closing paragraph under the slice's own wave heading is the form to mirror
- Bounds (D6): no camera, media, push or realtime I/O; no deploy, az, gh or eas; no git remote; nothing under scripts/spikes/ or infra/

### External dependencies

- None new. `npm ci` was already run in the worktree by research; the compose Postgres is shared with sibling slices (SQLSTATE XX000 on ct_owner means a concurrent run: wait, rerun, note it).

## Adjacent Code

- docs/DECISIONS.md:807 ("Rework round 2 kept ...") — the slice's round-2 closing line; stays, round 3's line follows the section's last paragraph.
- docs/DECISIONS.md:762-781 (W9 sections of wp6-pact-profile-streak, wp8-forfeit-word, wp4-s2-ws-dep) — main's sections the keep-both resolution kept; unchanged.
- apps/mobile/features/pact/PactProfileScreen.tsx — both main's streak lines and the slice's Report/Block lines; unchanged, since both are present.

## Simplest Version Considered

The smallest change is exactly this plan: re-run the four greps and the check, add one DECISIONS line. Nothing is added beyond it; fixing the round-2 minors was rejected (research §Alternatives A).

## Implementation Checklist

### [ ] Phase 1: Re-confirm the four integration checks

<!-- parallelizable: false -->

- [ ] Step 1.1: Confirm `apps/mobile/features/pact/PactProfileScreen.tsx` holds `useStreakView` and both `ReportPanel` and `BlockPanel`, and that `PactProfileScreen.test.tsx` holds the streak case and the "Report and Block on the partner" describe
  - Why: user requirement 1; research §Evidence Codebase
  - Success: `grep -c "useStreakView\|ReportPanel\|BlockPanel"` on the screen returns at least 5; the test file contains "shows the server's streak" and "Report and Block on the partner"
  - Validation: `grep -n "useStreakView\|ReportPanel\|BlockPanel" apps/mobile/features/pact/PactProfileScreen.tsx` and `grep -n "server's streak\|Report and Block on the partner" apps/mobile/features/pact/PactProfileScreen.test.tsx`
- [ ] Step 1.2: Confirm no added line of the slice and no app copy names the forfeit "Indsats"
  - Why: user requirement 1 (copy); research §Evidence
  - Success: both commands print nothing
  - Validation: `git -C C:/dev/af-wt/wp9-report-block-admin-r3 diff --cached -U0 | grep '^+' | grep -i indsats` and `grep -ril indsats apps/mobile/lib apps/mobile/features`
- [ ] Step 1.3: Confirm docs/DECISIONS.md has no conflict markers and the W10 section follows the three W9 sections and precedes "## David's decisions"
  - Why: user requirement 1 (DECISIONS); research §Evidence
  - Success: no `<<<<<<<`/`>>>>>>>` lines; `grep -n "^## " docs/DECISIONS.md` lists W9 sections, then W10, then David's decisions
  - Validation: `grep -n "^<<<<<<<\|^>>>>>>>\|^=======$" docs/DECISIONS.md` and `grep -n "^## " docs/DECISIONS.md`
- [ ] Step 1.4: Confirm `checkEachTest` runs in each of the slice's screen tests
  - Why: user requirement 1 (a11y); research §Evidence
  - Success: count at least 1 in AdminReportsScreen.test.tsx, PactProfileScreen.test.tsx, BlockPanel.test.tsx, ReportPanel.test.tsx, VerifyScreen.test.tsx
  - Validation: `grep -c checkEachTest apps/mobile/features/admin/AdminReportsScreen.test.tsx apps/mobile/features/pact/PactProfileScreen.test.tsx apps/mobile/features/report/BlockPanel.test.tsx apps/mobile/features/report/ReportPanel.test.tsx apps/mobile/features/verify/VerifyScreen.test.tsx`
- [ ] Step 1.5: If any of 1.1-1.4 fails, stop and hand back: that is an integration defect research did not see, and the plan does not cover its fix
  - Why: research §Selected Approach rests on all four passing (CLAUDE.md non-negotiable 1)
  - Success: either all four pass, or the changes log names the failing check and the phase stops
  - Validation: (manual verification)

### [ ] Phase 2: Record round 3

<!-- parallelizable: false -->

- [ ] Step 2.1: Add one paragraph of one sentence to `docs/DECISIONS.md` after the W10 section's "Follow-ups named by this slice: ..." paragraph and before "## David's decisions", reading: "Round 3 (re-review after the apply onto main 94c4633: 503c803, 557197c, 600ee3f, 87bda29): the integration holds - PactProfileScreen and its tests keep both the server's streak and Report/Block, the slice adds no copy naming the forfeit (main's 'Konsekvens' stands), the W9 and W10 sections are whole and in order, `checkEachTest` runs in each screen test; no code changed."
  - Why: user requirement 2; research §Selected Approach, pattern docs/DECISIONS.md:807
  - Success: `git diff --cached --stat docs/DECISIONS.md` plus the unstaged diff shows exactly one added line (and its blank separator) inside the W10 section
  - Validation: `git -C C:/dev/af-wt/wp9-report-block-admin-r3 diff -U0 docs/DECISIONS.md`
- [ ] Step 2.2: Stage the DECISIONS edit so the check runs with the slice staged
  - Why: user requirement 3 ("with the slice staged")
  - Success: `git diff docs/DECISIONS.md` is empty and `git diff --cached` contains the round-3 line
  - Validation: `git -C C:/dev/af-wt/wp9-report-block-admin-r3 add docs/DECISIONS.md && git -C C:/dev/af-wt/wp9-report-block-admin-r3 diff docs/DECISIONS.md`

### [ ] Phase 3: Validation

<!-- parallelizable: false -->

- [ ] Step 3.1: Run project-wide validation from the worktree root
  - Commands: `node scripts/check.mjs` (= `--fast`, CLAUDE.md:38)
  - Success: `check: all 18 steps ok`, exit 0. On SQLSTATE XX000 on ct_owner, wait and rerun, and note it in the changes log. On a mobile timeout in a file outside the slice (research names PactBand.test.tsx), run that file alone, then rerun the check once, and note it.
- [ ] Step 3.2: Fix minor issues inline (formatting of the added DECISIONS line only)
- [ ] Step 3.3: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The repository check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: user requirement 3
- PactProfileScreen holds the streak view and Report/Block — Command: `grep -n "useStreakView\|ReportPanel\|BlockPanel" apps/mobile/features/pact/PactProfileScreen.tsx` — Traces to: user requirement 1
- No "Indsats" in the slice's additions — Command: `git diff --cached -U0 | grep '^+' | grep -i indsats` (empty) — Traces to: user requirement 1
- DECISIONS has no conflict markers — Command: `grep -n "^<<<<<<<\|^>>>>>>>" docs/DECISIONS.md` (empty) — Traces to: user requirement 1
- `checkEachTest` in each screen test — Command: the Step 1.4 grep (every count at least 1) — Traces to: user requirement 1
- Exactly one DECISIONS line added this round, and no other file changed by Implement — Command: `git diff --cached --stat` compared with the research's staged set (only docs/DECISIONS.md and round-3 tracking files differ) — Traces to: user requirement 2

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The round-3 line reads in the slice's DECISIONS voice and sits inside W10, before "## David's decisions" — How to verify: read docs/DECISIONS.md around the W10 section's end — Traces to: user requirement 2

## Testing

No behaviour changes, so no new characterisation: the existing suites the check runs (pytest, mobile jest with the a11y helper, contracts, lint, typecheck) are the characterisation of the integrated slice, and research ran them green today (pytest 1969 passed, mobile 1427 tests). Negative control: Step 1.2's grep would print the line if any added line named "Indsats"; Step 1.3's grep would print a conflict marker.

Why it was not caught: N/A - change task, no defect.

## Falsifiable Verification

- The integrated tree passes the repository check. Fails when: `node scripts/check.mjs` prints a failed step or exits non-zero after one rerun for a concurrent-DB or out-of-slice timeout.
- PactProfileScreen keeps both features. Fails when: the Step 1.1 grep finds no `useStreakView` or no `ReportPanel`/`BlockPanel`, or the test file lacks either case.
- The slice adds no "Indsats". Fails when: the Step 1.2 grep prints any line.
- DECISIONS is whole and ordered. Fails when: a conflict marker prints, or `grep -n "^## "` lists the W10 section after "## David's decisions" or before a W9 section.
- Round 3 is recorded in one line. Fails when: `git diff --cached -U0 docs/DECISIONS.md` against the round-2 staged content shows more than one added text line or a removed line.

## Bug Class and Guard

N/A - change task: no defect is fixed, so no class is counted and no guard is added.

## Risks

- A concurrent sibling check holds the compose Postgres (SQLSTATE XX000 on ct_owner) — Mitigation: wait, rerun, note it in the changes log.
- A mobile test outside the slice times out under load (PactBand.test.tsx seen by research) — Mitigation: run the file alone, rerun the check once, note it for the flake tally; do not edit it.
- The implementer widens the round to the round-2 minors — Mitigation: Out of Scope names them; the task says change nothing else.

## Open Decisions (resolve before implementing)

- Where exactly the round-3 line goes inside W10 — Recommended: as its own paragraph after "Follow-ups named by this slice: ..." and before "## David's decisions", so the round-2 and follow-up paragraphs stay byte-identical (keeps the seal's rebased check simple). Impact if deferred: none; this is the assumption Implement acts on.

## Out of Scope

- Review round 2's minors F-m1 (report path of a blocked person or a partner who left), F-m2 (hold release guard), F-m3 (test title) — Reason: not integration defects; the task says change nothing else; F-m1 is David's decision.
- The PactBand.test.tsx timeout under concurrent runs — Reason: not in the slice; a flake-tally note only.
- The sibling slices wp10-runbook-release-config-r3 (store metadata, runbook) and wp9-erasure-export-retention-r3 (legal_hold port) — Reason: separate slices in this wave, not in this tree.
- scripts/spikes/, infra/, any deploy, az, gh, eas or git remote call — Reason: D6 bounds in the task.
