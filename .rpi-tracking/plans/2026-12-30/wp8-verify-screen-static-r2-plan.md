<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp8-verify-screen-static-r2 | agent: plan:wp8-verify-screen-static-r2 -->
# Implementation Plan: wp8-verify-screen-static, re-review round 2 on main a961e6a

**Research:** `.rpi-tracking/research/2026-12-30/wp8-verify-screen-static-r2-research.md`
**Date:** 2026-12-30
**Task kind:** change - STAGE-INPUT `taskKind`; a confirmation round of an already reviewed slice, no defect found
Recurrence verdict: DOWN - the class "a slice blocked by a concurrent shared-DB test run" goes down because the plan records every check.mjs attempt and classifies a ct_owner XX000 failure as concurrent by its signature, with a bounded wait-and-rerun, instead of reopening the slice

## Overview

Confirm the staged wp8-verify-screen-static slice on the new main a961e6a without code changes, mark the two open English copy Minors (RT27, RT28) for David's read in DECISIONS item 9, record round 2 in one line, and prove `node scripts/check.mjs` and the mobile steps pass.

## Objectives

### User Requirements

- "confirm the slice on the new main (main gained mobile recap and the admin/analytics slices: check for integration defects in shared files, i18n catalogues, fixtures, Settings or navigation) and change nothing unless it is a defect" — Source: STAGE-INPUT `task`
- "Address the open copy Minors only by marking them for David's read in DECISIONS (do not rewrite copy)" — Source: STAGE-INPUT `task`
- "Record round 2 in one line" — Source: STAGE-INPUT `task`
- "node scripts/check.mjs exits 0 with the slice staged … wait 5 minutes and rerun, up to 8 times, and record each attempt. Also run the mobile steps on their own … and record that they pass" — Source: STAGE-INPUT `task` (Verification)
- D6 bounds: no camera, media, push or realtime I/O; synthetic only; no secrets; no deploy, az, gh or eas call; no git remote; no edit under `services/`, `scripts/spikes/`, `infra/` — Source: STAGE-INPUT `task` (Bounds)

### Derived Objectives

- No code, test, catalogue or fixture file changes this round — Derived from: research §Selected Approach (no integration defect found in catalogues, fixtures, Settings or navigation; research §Evidence)
- The DECISIONS mark extends item 9 of the slice's own W12b section, keep-both layout preserved — Derived from: research §Conventions Observed, `docs/DECISIONS.md:944-956`

## Root Cause and Fix

N/A - change: a confirmation round; the previous block (RT26) was a concurrent DB run on the shared `ct_owner` role, not a defect in this slice (research §Premise and §Evidence).

## Context

### Files this plan touches

- `docs/DECISIONS.md` — modify: append one sentence to item 9 of "## W12b decisions (slice wp8-verify-screen-static, 2026-12-30)" (line 955 at research time)
- `.rpi-tracking/changes/2026-12-30/wp8-verify-screen-static-changes.md` — modify: add one round-2 line under a new `### Round 2 (re-review on main a961e6a)` subsection at the end of `## Validation`, before `### Manual verification (pending human)`
- `.rpi-tracking/changes/2026-12-30/wp8-verify-screen-static-r2-changes.md` — add: this round's changes log (implement stage's mechanical output), recording each check.mjs attempt and the mobile steps
- `apps/mobile/lib/i18n/en.ts` — read-only reference (lines 418-426, the `verify.snaps` copy the mark quotes)
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/testing/fixtures.ts`, `apps/mobile/features/verify/*` — read-only reference (integration re-check)
- `.rpi-tracking/reviews/2026-12-30/wp8-verify-screen-static-review.md` — read-only reference (RT26 to RT33)
- `scripts/check.mjs` — read-only reference (mobile steps at lines 111-113)

### Standards to follow

- `CLAUDE.md` and `AGENTS.md` (worktree) — build and test commands; `node scripts/check.mjs` is the binding check
- `apps/mobile/AGENTS.md` — mobile conventions; catalogue parity (`en: typeof da`, `catalogues.test.ts`)
- `docs/DECISIONS.md` — "VERIFY (David)" mark for drafted copy, never a rewrite

### External dependencies

- None new. `npm ci` and `uv sync` per CLAUDE.md (already done in research, no lockfile change).

## Adjacent Code

- `docs/DECISIONS.md:899`, `:921`, `:933` — main's three W12b sections (admin metrics crash, metrics analytics, mobile recap) sit before this slice's section; they do not change.
- `apps/mobile/lib/i18n/en.ts:418-426` and the matching `da.ts` block — the `verify.snaps` copy RT27/RT28 question; they do not change (copy is David's call).
- `apps/mobile/lib/testing/fixtures.ts:148-159` — `snapSlot()` beside main's fixtures; no conflict, does not change.

## Simplest Version Considered

The smallest change: no file edit at all, only rerunning the checks. This plan adds the one DECISIONS sentence and the one changes-log line because the task asks for both explicitly; it adds nothing else (Alternatives A and B of research rejected).

## Implementation Checklist

### [ ] Phase 1: Integration re-check (read-only)

<!-- parallelizable: false -->

- [ ] Step 1.1: Confirm the staged tree is unchanged from research: `git -C C:/dev/af-wt/wp8-verify-screen-static-r2 status --short` shows the 16 staged `A`/`M` entries and no unstaged edit under `apps/` or `docs/`, and `git diff --cached --stat -- services scripts infra packages` is empty
  - Why: research §Scope assumptions; user requirement "change nothing unless it is a defect"
  - Success: same 16 staged paths; no path under the forbidden directories
  - Validation: the two git commands above
- [ ] Step 1.2: Grep the staged files for conflict markers and duplicate catalogue keys: `git diff --cached --name-only | xargs grep -nE '^(<<<<<<<|=======|>>>>>>>)'` returns nothing
  - Why: research §Evidence (keep-both DECISIONS; catalogues)
  - Success: no match. A match is a defect: stop and record it under Blockers (do not fix beyond the marker)
  - Validation: the command above

### [ ] Phase 2: Mark and record

<!-- parallelizable: false -->

- [ ] Step 2.1: In `docs/DECISIONS.md`, append to the end of item 9 of "## W12b decisions (slice wp8-verify-screen-static, 2026-12-30)" (the line beginning `9. **VERIFY (David): the Danish copy.**`), on the same line, this text verbatim: ` **VERIFY (David), round 2 (RT27, RT28):** the English empty-state copy names the pact's random range and "ended with 0", which a manual owner may read as a failure; and "The session still counts: you decide" may read as a contradiction. Both are marked for your read; neither was rewritten.`
  - Why: user requirement "marking them for David's read in DECISIONS (do not rewrite copy)"; research §Open Decisions (text for the implement stage)
  - Success: `grep -c "round 2 (RT27, RT28)" docs/DECISIONS.md` gives 1; `git diff -- docs/DECISIONS.md` shows only that line changed; `en.ts` and `da.ts` unchanged (`git diff -- apps/` empty)
  - Validation: the two commands above
- [ ] Step 2.2: In `.rpi-tracking/changes/2026-12-30/wp8-verify-screen-static-changes.md`, add a subsection `### Round 2 (re-review on main a961e6a)` at the end of `## Validation`, directly before `### Manual verification (pending human)`, holding one line: `Round 2 (re-review on main a961e6a, which gained wp10-admin-metrics-crash, wp10-metrics-analytics and wp6-mobile-recap): no defect and no code change; node scripts/check.mjs exit <code> on attempt <n> of 8; apps/mobile eslint, tsc and jest <suites>/<suites> suites, <tests> tests pass; RT27 and RT28 marked for David's read in DECISIONS item 9.` with the placeholders filled from Phase 3's actual results (written after Phase 3)
  - Why: user requirement "Record round 2 in one line"; research §Open Decisions (round-2 line)
  - Success: exactly one new line under the new subsection; figures match Phase 3's recorded output
  - Validation: (manual verification) compare the line with the r2 changes log's Validation section

### [ ] Phase 3: Validation

<!-- parallelizable: false -->

- [ ] Step 3.1: Run `node scripts/check.mjs` from the worktree root with the slice staged; record the exit code and the step summary lines. If it exits non-zero and every failure is under `services/api/tests/db` with SQLSTATE XX000 on `ct_owner`, a lock or a duplicate-object error, record it as a concurrent run, wait 5 minutes and rerun; up to 8 attempts total, each recorded (attempt number, time, exit, failing step and signature). Any other failure is not concurrent: stop and hand back to Review.
  - Why: user requirement (Verification); review RT26
  - Success: an attempt exits 0 with `check: all ... steps ok`
  - Validation: `node scripts/check.mjs`
- [ ] Step 3.2: Run the mobile steps on their own from `apps/mobile`, the same bins check.mjs uses (`scripts/check.mjs:111-113`): `npx eslint . --max-warnings 0`, `npx tsc --noEmit -p tsconfig.json`, `npx jest --ci`; record exit codes and the jest suite and test counts. A single jest failure in a file outside the slice (for example `components/PactBand.test.tsx`, research §Evidence) is rerun alone and the full run once more; record both, do not fix it.
  - Why: user requirement "Also run the mobile steps on their own … and record that they pass"
  - Success: all three exit 0 (jest: every suite passed)
  - Validation: the three commands above
- [ ] Step 3.3: Fix minor issues inline only if they are in Phase 2's two edits (a typo in the appended text); no code edit.
- [ ] Step 3.4: For anything beyond minor (a real failure, a conflict marker, a catalogue mismatch): stop, document under Blockers in the r2 changes log, hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- check.mjs exits 0 with the slice staged — Command: `node scripts/check.mjs` — Traces to: user requirement (Verification)
- Mobile lint, typecheck, test pass on their own — Command: `npx eslint . --max-warnings 0`, `npx tsc --noEmit -p tsconfig.json`, `npx jest --ci` (in `apps/mobile`) — Traces to: user requirement (Verification)
- Only DECISIONS and the tracking files changed this round — Command: `git -C C:/dev/af-wt/wp8-verify-screen-static-r2 diff --stat` (unstaged, against the staged slice) lists only `docs/DECISIONS.md` and the changes log — Traces to: user requirement "change nothing unless it is a defect"
- The mark exists once — Command: `grep -c "round 2 (RT27, RT28)" docs/DECISIONS.md` gives 1 — Traces to: user requirement (copy Minors)

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- David reads the English and Danish verify copy (DECISIONS item 9) — How to verify: David reads `apps/mobile/lib/i18n/en.ts:418-426` and the `da.ts` block — Traces to: research §Open Decisions
- Plate look and VoiceOver reading on a device (E8-6) — How to verify: on a device build, out of this round — Traces to: research §Potential Next Research

## Testing

No characterisation change: the slice's tests (SnapSet, snaps, VerifyScreen, catalogues) already exist and passed with their negative controls in rework round 2 (changes log `### Rework round 2`). This round runs the full chain (`node scripts/check.mjs`) and the mobile eslint, tsc and jest on their own; no new negative control, since no behaviour changes.

Why it was not caught: N/A - change; no defect in this round.

## Falsifiable Verification

- The slice passes the binding check on the new main. Fails when: every one of up to 8 `node scripts/check.mjs` attempts exits non-zero, or any attempt fails outside `services/api/tests/db` or without the ct_owner/XX000/lock/duplicate-object signature.
- The mobile app builds and tests clean with the slice and main's recap/admin slices together. Fails when: `npx tsc --noEmit -p tsconfig.json` reports an error (for example a catalogue key mismatch between `en` and `da`), eslint reports a warning, or jest reports a failed suite that reruns red.
- No code or copy changed this round. Fails when: `git diff -- apps/` (unstaged) is non-empty, or `git diff -- docs/DECISIONS.md` shows a changed line other than item 9.

## Bug Class and Guard

N/A - change: no defect class is fixed in this round.

## Risks

- A concurrent wave keeps the shared Postgres busy for all 8 attempts — Mitigation: record each attempt; on the 8th failure with the concurrent signature, stop and report status Blocked on the environment, with the non-DB steps' results (as rework round 2 did).
- The PactBand jest flake recurs in Step 3.2 — Mitigation: rerun alone and full once more, record both; it is not this slice's file.
- Appending to item 9 breaks the keep-both layout — Mitigation: same-line append, no new heading; Step 2.1's diff check.

## Open Decisions (resolve before implementing)

- Where the round-2 line lives — Recommended: in the slice's existing changes log (`wp8-verify-screen-static-changes.md`, Step 2.2), with full attempt detail in the r2 changes log. Impact if deferred: none; assumed unattended.
- RT29, RT33, RT10 (code SUGGESTs) — Recommended: leave, as research Alternative B; none is a defect. Impact if deferred: none.

## Out of Scope

- Rewriting `verify.snaps.empty`, `missed`, `missedOwn` copy (RT27, RT28) — Reason: task forbids rewriting copy; David's read.
- A per-run DB role or a DB-test lock in cotraining — Reason: touches `services/`/`scripts/`, forbidden here; research §Potential Next Research names it as its own slice.
- Fixing `components/PactBand.test.tsx` flake — Reason: not this slice's file; first case.
- Any camera, media, push, realtime, deploy, az, gh, eas or git remote action — Reason: D6 bounds.
