<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp2-event-store-roles-r2 | agent: plan:wp8-tokens-contrast-r2 -->
# Implementation Plan: wp8-tokens-contrast round 2 (re-verification on the rebased tree)

**Research:** `.rpi-tracking/research/2026-12-21/wp8-tokens-contrast-r2-research.md`
**Date:** 2026-12-21
**Task kind:** change - STAGE-INPUT taskKind; round 2 re-verifies the round-1 OKLCH tokens and contrast test on the rebased branch
Recurrence verdict: DOWN - merging a slice on a stale verification goes down because the rebased tree is re-checked and every Outstanding review item is dispositioned with evidence in the changes log

## Overview

Re-verify the round-1 wp8-tokens-contrast work on the rebased branch, change no source, and record the result and the Outstanding-item dispositions in the changes log.

## Objectives

### User Requirements

- "Confirm the round-1 work still passes on the rebased branch (main moved by two hosting commits that touch no file of this slice)" — Source: STAGE-INPUT task
- "clear any open item from the round-1 review's Outstanding section that can be cleared without a device" — Source: STAGE-INPUT task
- "Make no other change. If nothing needs changing, record that in the changes log." — Source: STAGE-INPUT task
- "Verification: `node scripts/check.mjs` exits 0 with the contrast test included." — Source: STAGE-INPUT task

### Derived Objectives

- Re-confirm, at implement time, that main's commits since the merge-base touch no slice file — Derived from: research §Start Gates, Premise (3)
- Disposition each of the three Outstanding items: transcription (cleared), secret scan after commit (cleared), David's dev-build look (open, needs a device) — Derived from: research §Research Questions
- Carry the four minor findings (RT1, RT6, RT7, RT8) and the options (RT5/RT13, RT14, RT16, RT17) forward unchanged as Follow-Up Work — Derived from: research §Selected Approach, §Alternatives Evaluated

## Root Cause and Fix

N/A - change, not a bug: round 2 is a re-verification with no defect to remove.

## Context

### Files this plan touches

- `.rpi-tracking/changes/2026-12-21/wp8-tokens-contrast-r2-changes.md` — add (Implement's changes log; the only file written)
- `apps/mobile/lib/tokens/source.ts` — read-only reference (transcription check)
- `apps/mobile/lib/tokens/index.ts` — read-only reference
- `apps/mobile/lib/theme.ts`, `apps/mobile/lib/theme.test.ts` — read-only reference (the contrast test check.mjs runs)
- `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` — read-only reference (slice's own text, unchanged)
- `scripts/check.mjs` — read-only (the verification entry point)
- `.rpi-tracking/reviews/2026-12-21/wp8-tokens-contrast-review.md` — read-only reference (Outstanding and Follow-Up Work)
- `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/prototypes/duo/tokens.base.css`, `tokens.take.css` — read-only reference in the platform repository (never edited)

### Standards to follow

- `CLAUDE.md` (worktree) Commands — `npm ci` per its install instructions, then `node scripts/check.mjs` as the verification entry point
- `CLAUDE.md` Rules — source-text comparisons fold `\r\n` first
- `apps/mobile/AGENTS.md` — the slice's file ownership; nothing in it is edited this round
- D6 bounds — no camera, push or realtime; no secrets; no cloud; no git remote

### External dependencies

- None beyond the packages `npm ci` installs from the committed lockfile (no lockfile change).

## Adjacent Code

- `apps/mobile/lib/tokens/index.ts:15-30` — `derive()` and `clippedTokens`; RT1 (no test pins `clippedTokens`) sits here and stays out of scope per the task.
- `docs/DECISIONS.md:94` — the slice's W2 decisions section; dark status pairs (RT5/RT13) are recorded there and do not change this round.

## Simplest Version Considered

The smallest change that meets the task: run `node scripts/check.mjs` on the rebased tree and write a changes log saying nothing changed. This plan adds two things: re-running the main-diff check at implement time (the research's result could age if main moves again) and re-running the value-for-value transcription comparison so the cleared Outstanding item is backed by this round's own evidence, not only research's scratch run. Both are read-only.

## Implementation Checklist

### [ ] Phase 1: Re-verify the premise

<!-- parallelizable: false -->

- [ ] Step 1.1: Confirm the branch still sits on main and main's newer commits touch no slice file, with `git -C C:/dev/af-wt/wp8-tokens-contrast-r2 merge-base main HEAD` and `git -C C:/dev/af-wt/wp8-tokens-contrast-r2 diff --name-only main HEAD`
  - Why: user requirement "main moved by two hosting commits that touch no file of this slice"; research §Start Gates, Premise (2)-(3)
  - Success: the merge-base equals `git rev-parse main`; outside `.rpi-tracking/` the diff lists only `apps/mobile/AGENTS.md`, `apps/mobile/lib/theme.ts`, `apps/mobile/lib/theme.test.ts`, `apps/mobile/lib/tokens/*`, `docs/DECISIONS.md`. If main moved and touches a slice file, stop and record it under the changes log's deviations (do not rebase: the main session owns history)
  - Validation: the two git commands above
- [ ] Step 1.2: Confirm the worktree is clean before verification with `git -C C:/dev/af-wt/wp8-tokens-contrast-r2 status --short`
  - Why: user requirement "Make no other change"; research §Evidence (status empty)
  - Success: no modified tracked file outside `.rpi-tracking/`
  - Validation: `git -C C:/dev/af-wt/wp8-tokens-contrast-r2 status --short`

### [ ] Phase 2: Run the binding check

<!-- parallelizable: false -->

- [ ] Step 2.1: Install per `CLAUDE.md` (`npm ci` where it says; skip when node_modules is already present from the research run and the lockfile is unchanged), then run `node scripts/check.mjs` in the worktree, writing its output to `C:/dev/af-wt/check-wp8r2-impl.log` (outside the worktree)
  - Why: user requirement "Verification: `node scripts/check.mjs` exits 0 with the contrast test included"; research §Research Questions (14 steps ok)
  - Success: exit 0, "all 14 steps ok", and the mobile test step lists `lib/theme.test.ts` among the passing suites (10 suites, 170 tests, or more, with 0 failures)
  - Validation: `node scripts/check.mjs; echo exit=$?`
- [ ] Step 2.2: Record that the secret-scan step passed on the committed tree (72a7a55 or its rebased equivalent), which clears review Outstanding item 3
  - Why: review "Outstanding" item 3; research §Research Questions ("Does the secret scan now read the slice's files? Yes")
  - Success: the check log from 2.1 shows the secret-scan step ok, and `git -C C:/dev/af-wt/wp8-tokens-contrast-r2 ls-files apps/mobile/lib/tokens` lists the token files (tracked, so the scan reads them)
  - Validation: `git -C C:/dev/af-wt/wp8-tokens-contrast-r2 ls-files apps/mobile/lib/tokens`

### [ ] Phase 3: Clear the transcription item

<!-- parallelizable: false -->

- [ ] Step 3.1: Re-run a read-only value-for-value comparison of `colorSource` in `apps/mobile/lib/tokens/source.ts` against the platform's `tokens.base.css` and `tokens.take.css` (resolving `var(--neutral-N)`, `var(--brand-N)`, `var(--hue-brand)` and `light-dark()`, folding `\r\n` first), from a script kept in the session scratchpad, never in the worktree or the platform repository
  - Why: review "Outstanding" item 1 ("Partly covered"); research §Research Questions (110 entries, 0 mismatches)
  - Success: every token in both themes has a CSS counterpart and 0 mismatches at tolerance 1e-9 across L, C, h and alpha; the count (expected 110 = 55 tokens x 2 themes) is recorded. Any mismatch: stop, record it, change nothing (a fix is a new round)
  - Validation: `node <scratchpad>/xcheck.mjs` (read-only; prints compared count and mismatch count)

### [ ] Phase 4: Write the changes log

<!-- parallelizable: false -->

- [ ] Step 4.1: Write `.rpi-tracking/changes/2026-12-21/wp8-tokens-contrast-r2-changes.md` recording: no source, test, AGENTS.md or DECISIONS change; the Phase 1 premise result; the check.mjs result (exit code, step count, suites and tests); the transcription result; the Outstanding dispositions (items 1 and 3 cleared with evidence, item 2 open, owner David, needs a device); RT1, RT6, RT7, RT8, RT5/RT13, RT14, RT16, RT17 carried forward as Follow-Up Work
  - Why: user requirement "If nothing needs changing, record that in the changes log"; research §Selected Approach, Implementation impact
  - Success: the file exists with its provenance line and a `## Plan step status` section marking each step
  - Validation: `git -C C:/dev/af-wt/wp8-tokens-contrast-r2 status --short` shows only `.rpi-tracking/` paths as new or modified

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Run project-wide validation
  - Commands: `node scripts/check.mjs` (the result of Step 2.1 counts if nothing outside `.rpi-tracking/` changed since), then `git -C C:/dev/af-wt/wp8-tokens-contrast-r2 status --short` and `git -C C:/dev/af-wt/wp8-tokens-contrast-r2 diff --name-only HEAD -- . ':!.rpi-tracking'`
  - Success: check exits 0; the diff outside `.rpi-tracking/` is empty
- [ ] Step 5.2: Fix minor issues inline (only in the changes log; no source edit is allowed this round)
- [ ] Step 5.3: For anything beyond minor (check red, a main commit touching a slice file, a transcription mismatch): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The rebased tree passes the full fast check with the contrast test — Command: `node scripts/check.mjs` (exit 0, 14 steps ok, `lib/theme.test.ts` passing) — Traces to: user requirement "Verification"
- Main's newer commits touch no slice file — Command: `git diff --name-only main HEAD` (slice paths and tracking only) — Traces to: user requirement "main moved by two hosting commits that touch no file of this slice"
- No change outside the tracking directory — Command: `git diff --name-only HEAD -- . ':!.rpi-tracking'` (empty) — Traces to: user requirement "Make no other change"
- Transcription matches value for value — Command: the scratchpad comparison script (0 mismatches over 110 entries) — Traces to: review Outstanding item 1

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- David looks at the home screen in the Duo palette on a dev build — How to verify: open the app on a device (the pending TestFlight build) and compare with the prototype — Traces to: review Outstanding item 2; research §Open Decisions

## Testing

No behaviour changes, so there is no new characterisation: the round-1 tests are the characterisation, and this round re-runs them on the rebased tree through `node scripts/check.mjs` (secret scan, scripts tests, infra verify, ruff, mypy, pytest, contracts, mobile lint, typecheck and the 10 mobile suites including `lib/theme.test.ts`). The transcription comparison is an extra read-only check against the platform CSS. Negative control: the round-1 review already showed the contrast test going red on a broken pair; this round does not re-run it because it would require editing a slice file, which the task forbids.

Why it was not caught: N/A - change, not a bug

## Falsifiable Verification

- The round-1 work passes on the rebased tree. Fails when: `node scripts/check.mjs` exits non-zero, or its mobile test step does not list `lib/theme.test.ts` as passing.
- Main's two hosting commits touch no slice file. Fails when: `git diff --name-only main HEAD` outside `.rpi-tracking/` lists a path not in the slice's ownership, or the merge-base differs from main's tip.
- The OKLCH transcription equals the platform CSS. Fails when: the comparison script prints a mismatch count above 0, or a token with no CSS counterpart.
- Round 2 changed nothing but tracking. Fails when: `git diff --name-only HEAD -- . ':!.rpi-tracking'` prints any path.

## Bug Class and Guard

N/A - change, not a bug: no defect class is fixed, so no guard decision applies.

## Risks

- Main moves again before implement and touches a slice file — Mitigation: Step 1.1 re-checks and stops rather than rebasing.
- A flaky suite in check.mjs reads as a slice failure — Mitigation: rerun once; compare with main; record both runs in the changes log.
- The comparison script is written inside the worktree or the platform repo and shows up in the diff — Mitigation: Step 3.1 keeps it in the session scratchpad.

## Open Decisions (resolve before implementing)

- David's look at a dev build (review Outstanding item 2) stays open — Recommended: leave it to David with the pending TestFlight build; it does not block the union review. Impact if deferred: the visual check happens later; no code depends on it.
- Whether to schedule RT1, RT6, RT7, RT8 and the dark status pairs (RT5/RT13) as a later slice — Recommended: yes, bundled with the useTheme() slice before dark mode ships. Impact if deferred: none this round; dark mode must not ship before RT5/RT13.

## Out of Scope

- The four minor findings RT1, RT6, RT7, RT8 (test hardening) — Reason: the task says "Make no other change"; editing tests would invalidate the round-1 seal.
- Trimming unused tokens (RT14, RT16) — Reason: a design option, not re-verification.
- Dark status pair fixes (RT5/RT13) and a CI token diff (RT17) — Reason: future slices; outside this round's bounds.
- Rebasing, committing or writing the review seal — Reason: the main session owns history; the review stage writes the seal.
- Any edit in the platform repository — Reason: the task forbids it; the CSS is read only.
