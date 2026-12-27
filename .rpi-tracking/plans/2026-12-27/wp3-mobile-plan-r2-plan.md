<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp3-mobile-plan-r2 | agent: plan:wp3-mobile-plan-r2 -->
# Implementation Plan: wp3-mobile-plan-r2 (rework round 2: the W7a union review's F-C1 and F-m)

**Research:** `.rpi-tracking/research/2026-12-27/wp3-mobile-plan-r2-research.md`
**Date:** 2026-12-27
**Task kind:** new - STAGE-INPUT taskKind (authoritative); a rework round repairing round-1 test fixtures and one decisions paragraph
Recurrence verdict: DOWN - ambiguous unqualified W7 decision references go down because a References paragraph qualifies them by slice, and typed fixtures without casts keep contract drift failing the mobile typecheck

Procedure: rpi-plan 1.1.0 (9902e1db174e) and rpi-conventions 1.1.13 (67c025802547), read from the platform; both equal `SKILLS.lock.json`. The repo's commands come from its `CLAUDE.md` (`npm ci`, `node scripts/check.mjs`). Start gates (research §Start Gates): already shipped NO, task kind new, premise N/A; none blocks. The research's failing state was spot-checked here: `fixtures.ts:121-137` (`session()`) and `:152-163` (`week()`) lack the fields `packages/contracts/src/schema.d.ts:1025-1067` and `:1135`, `:1153` require.

## Overview

Make the staged round-1 change (screen 6, Plan week) compile against wp5's regenerated contract by completing the two mobile fixture builders, and add a References paragraph to the wp3-mobile-plan W7 section of `docs/DECISIONS.md`.

## Objectives

### User Requirements

- "F-C1 (Critical): with wp5's contract, apps/mobile/lib/testing/fixtures.ts fails the mobile type check: give session() the nine new session fields (started_at, ended_at, check_in_mode, verdict_source, verified_at, missed_reason, dispute_reason as null; snap_count and reproof_count as 0) and week() closed_at and streak as null, and fix any other compile or test error the new contract causes in the staged change." — Source: STAGE-INPUT `task`
- "F-m (Minor, the DECISIONS references): add a References line to the wp3-mobile-plan W7 section, as the W4 pact-api section does, saying unqualified W7 references in apps/mobile mean the Plan-week section and in services/api the check-in section." — Source: STAGE-INPUT `task`
- "Keep every round-1 behaviour; build no check-in UI (that is the next slice)." — Source: STAGE-INPUT `task`
- "Verification: `node scripts/check.mjs` exits 0 with this slice's files staged (its mobile type check now compiles against wp5's contract); round 1's negative controls still hold (a reschedule offered after the slot has started fails a test; planning more sessions than the weekly target is refused in the UI)." — Source: STAGE-INPUT `task`

### Derived Objectives

- No other compile or test error exists: the typecheck shows exactly two TS2322 errors, both in `fixtures.ts`, and mobile jest passes 58 suites, 807 tests — Derived from: research §Research Questions
- Defaults sit before `...overrides`, so every existing override still wins — Derived from: research §Selected Approach, §Conventions Observed

## Root Cause and Fix

N/A - task kind is new; for the record, wp5 (f75adbd) added required fields to `SessionResponse` and `WeekResponse`, and round 1's fixture literals predate them (research §Start Gates, Premise).

## Context

### Files this plan touches

- `apps/mobile/lib/testing/fixtures.ts` — modify: `session()` and `week()` gain the new fields
- `docs/DECISIONS.md` — modify: one References paragraph in the wp3-mobile-plan W7 section only
- `packages/contracts/src/schema.d.ts` — read-only reference: the field names and types
- `apps/mobile/features/plan/PlanScreen.test.tsx`, `apps/mobile/features/plan/week.test.ts` — read-only: round 1's negative controls, rerun unchanged

### Standards to follow

- `CLAUDE.md`, `AGENTS.md`, `apps/mobile/AGENTS.md` — install with `npm ci`, verify with `node scripts/check.mjs`; synthetic data only (D6)
- Fixture convention: every nullable contract field listed explicitly, overrides spread last (`fixtures.ts:100-118`, `pact()`)
- References convention: `docs/DECISIONS.md:352`, the W4 pact-api `References.` paragraph

### External dependencies

- None new. The repo's Node workspaces as installed by `npm ci`.

## Adjacent Code

- `apps/mobile/lib/testing/fixtures.ts:139-150` (`memberPlan()`) — its contract type gained nothing in f75adbd (the typecheck names only lines 122 and 153), so it does not change.
- `apps/mobile/features/plan/week.ts:12` ("W7 decision 2") and `services/api/cotraining/http/fields.py:65` ("W7 decision 9") — the unqualified references the new paragraph disambiguates; neither file changes (services/ is out of ownership, and the paragraph makes the existing wording correct).
- `docs/DECISIONS.md:482-499` (the wp5-manual-checkin-api W7 section) — not edited; it is wp5's section.

## Simplest Version Considered

The two object-literal additions and one paragraph are the smallest change that meets the requirements. Nothing is added beyond them: no cast, no contract change (research Alternatives A and B rejected), no new test, because the existing typecheck is the guard that caught this.

## Implementation Checklist

### [ ] Phase 0: Install and characterise

<!-- parallelizable: false -->

- [ ] Step 0.1: In `C:/dev/af-wt/wp3-mobile-plan-r2`, run `npm ci`, then `npm run typecheck -w @cotraining/mobile` and `npm run test -w @cotraining/mobile`, and record the result in the changes log
  - Why: research §Research Questions (two TS2322 errors, 58 suites / 807 tests); the worktree is fresh (task)
  - Success: the typecheck fails with exactly `lib/testing/fixtures.ts(122,3)` and `(153,3)` TS2322; jest 58 suites, 807 tests pass. Any other error: stop and record it under the changes log rather than widen the plan silently
  - Validation: the two commands above

### [ ] Phase 1: Fixtures

<!-- parallelizable: true -->

- [ ] Step 1.1: In `apps/mobile/lib/testing/fixtures.ts` `session()`, after `reschedule: null,` and before `...overrides`, add `started_at: null`, `ended_at: null`, `check_in_mode: null`, `verdict_source: null`, `verified_at: null`, `missed_reason: null`, `dispute_reason: null`, `snap_count: 0`, `reproof_count: 0`
  - Why: user requirement F-C1; research §Selected Approach
  - Success: the TS2322 at line 122 is gone
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 1.2: In the same file's `week()`, after `plans: [...]` and before `...overrides`, add `closed_at: null` and `streak: null`
  - Why: user requirement F-C1
  - Success: the TS2322 at line 153 is gone; the typecheck exits 0
  - Validation: `npm run typecheck -w @cotraining/mobile`

### [ ] Phase 2: Decisions paragraph

<!-- parallelizable: true -->

- [ ] Step 2.1: In `docs/DECISIONS.md`, in the `## W7 decisions (slice wp3-mobile-plan, 2026-12-27)` section, insert after its intro paragraph and before decision 1 (where the W4 pact-api section places its paragraph) one paragraph: `References. The two W7 sections number their decisions from 1. A reference names the slice: "W7 check-in decision N" or "W7 plan-week decision N". Older unqualified references stay as written: in \`apps/mobile\` (code, comments, tests) they mean this section; in \`services/api\` they mean the check-in section (slice wp5-manual-checkin-api).`
  - Why: user requirement F-m; pattern `docs/DECISIONS.md:352`. Placement deviates from the research's end-of-section assumption to mirror W4's position (see Open Decisions)
  - Success: the paragraph exists once, inside the wp3 W7 section; no line of the wp5 W7 section changed (`git diff docs/DECISIONS.md` shows only added lines in the wp3 section)
  - Validation: `git -C C:/dev/af-wt/wp3-mobile-plan-r2 diff -- docs/DECISIONS.md`

### [ ] Phase 3: Validation

<!-- parallelizable: false -->

- [ ] Step 3.1: Stage this slice's files (`git -C <worktree> add apps/mobile/lib/testing/fixtures.ts docs/DECISIONS.md`) and run `node scripts/check.mjs`
  - Why: user requirement (verification)
  - Success: exit 0, mobile typecheck green, mobile jest still 58 suites, 807 tests
  - Validation: `node scripts/check.mjs`
- [ ] Step 3.2: Rerun round 1's negative controls by name: `npm test -w @cotraining/mobile -- features/plan/PlanScreen.test.tsx -t "target"` and `-t "reschedule"`, and `features/plan/week.test.ts`; then prove each still bites once: loosen `canAddSlot` in `apps/mobile/features/plan/week.ts` (over-target case fails) and drop the time term of `canOfferReschedule` (after-start cases fail), recording each failing output, and restore with `git -C <worktree> checkout -- apps/mobile/features/plan/week.ts` (week.ts is staged, so this restores round 1's staged bytes), confirming `git -C <worktree> diff -- apps/mobile/features/plan/week.ts` is empty
  - Why: user requirement ("round 1's negative controls still hold")
  - Success: green unchanged; each mutation turns its case red; after restore the suite is green and `week.ts` matches the index
  - Validation: the commands above
- [ ] Step 3.3: Fix minor issues inline (lint, formatting, obvious type errors) inside `apps/mobile` only
- [ ] Step 3.4: For anything beyond minor, or any error outside `fixtures.ts`: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The mobile typecheck compiles against wp5's contract — Command: `npm run typecheck -w @cotraining/mobile` — Traces to: F-C1
- The full verification exits 0 with the slice staged — Command: `node scripts/check.mjs` — Traces to: user requirement (verification)
- The over-target control holds — Command: `npm test -w @cotraining/mobile -- features/plan/PlanScreen.test.tsx -t "target"` — Traces to: user requirement (negative control 2)
- The after-start control holds — Command: `npm test -w @cotraining/mobile -- features/plan/PlanScreen.test.tsx -t "reschedule"` — Traces to: user requirement (negative control 1)

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The References paragraph reads correctly and sits only in the wp3 W7 section — How to verify: read `docs/DECISIONS.md` around the `## W7 decisions (slice wp3-mobile-plan` heading — Traces to: F-m

## Testing

Characterisation first: Step 0.1 records the two typecheck errors and the jest count before any edit. No test changes: `fixtures.ts` is a test helper (no app module imports it, research §Selected Approach), its new values are null and 0 placed before the overrides, so all 807 existing tests must pass unchanged. The negative controls are round 1's own (Step 3.2), each mutated once and restored. No test reaches a network.

Why it was not caught: N/A - task kind is new; round 1 was reviewed before wp5's contract landed on main.

## Falsifiable Verification

- `session()` and `week()` satisfy the regenerated contract types. Fails when: `npm run typecheck -w @cotraining/mobile` prints any TS2322 in `lib/testing/fixtures.ts`
- Round-1 behaviour is unchanged. Fails when: mobile jest reports fewer than 807 passing tests or any failure
- The over-target refusal still bites. Fails when: loosening `canAddSlot` leaves the `-t "target"` cases green
- The after-start refusal still bites. Fails when: dropping the time term of `canOfferReschedule` leaves the `-t "reschedule"` cases green
- The References paragraph is scoped to the wp3 section. Fails when: `git diff -- docs/DECISIONS.md` shows a change outside the `## W7 decisions (slice wp3-mobile-plan` section

## Bug Class and Guard

N/A - task kind is new; the existing mobile typecheck over cast-free fixtures is already the mechanical guard that caught this, and the plan keeps it (no cast).

## Risks

- A later contract field breaks the fixtures again — Mitigation: none in scope; the typecheck catches it, and the union review's follow-up names the process lesson
- A mutation in Step 3.2 is left in `week.ts` — Mitigation: restore and confirm `git diff -- apps/mobile/features/plan/week.ts` is empty against the index before Step 3.1's final run (rerun check.mjs after Step 3.2 if it ran first)
- Editing the wrong W7 section after the keep-both merge — Mitigation: locate by the exact heading `## W7 decisions (slice wp3-mobile-plan, 2026-12-27)`

## Open Decisions (resolve before implementing)

- Placement of the References paragraph — Recommended: after the wp3 W7 section's intro paragraph, before decision 1, mirroring W4 pact-api (`docs/DECISIONS.md:350-352`); the research assumed end of section. Impact if deferred: none on behaviour; a docs-only position.
- Wording of the qualified names ("W7 check-in decision N", "W7 plan-week decision N") — Recommended: as in Step 2.1, following W4's "W4 hosting / W4 pact-api" form. Impact if deferred: none; David may rename.

## Out of Scope

- Any check-in UI, or showing session states beyond `planned` and the week streak on `/plan` — Reason: slice wp5-manual-checkin-mobile (task; union review Follow-Up Work)
- Editing `services/`, `packages/`, `infra/`, `apps/web`, the wp5 W7 section, or round 1's tracking logs — Reason: file ownership (task)
- Rewording `week.ts:12` or `fields.py:65` to qualified references — Reason: the References paragraph resolves them; services/ is not owned
- A mechanical guard naming the mobile fixtures an additive API slice breaks — Reason: a process follow-up (union review Follow-Up Work), not this rework
