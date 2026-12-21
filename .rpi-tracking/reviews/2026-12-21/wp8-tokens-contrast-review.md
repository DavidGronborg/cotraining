<!-- markdownlint-disable-file -->
<!-- skill: rpi-review 1.0.8 | 1e94c1dec59a | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: review:wp8-tokens-contrast -->
# Review: wp8-tokens-contrast (CoTraining W2: OKLCH tokens, sRGB conversion, WCAG AA contrast test)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp8-tokens-contrast-plan.md`
**Changes log:** `.rpi-tracking/changes/2026-12-21/wp8-tokens-contrast-changes.md`
**Research:** `.rpi-tracking/research/2026-12-21/wp8-tokens-contrast-research.md`
**Reviewed at commit:** 50b18a6cf79f6139ca74c41e6d9dc32fe64701a4 (uncommitted working tree on branch run/wp8-tokens-contrast, repository cotraining)
**Review date:** 2026-12-21

## Overall Status

✅ Complete

- Critical: 0
- Major: 0
- Minor: 4

The slice does what the task asked. It adds an app-local token module, apps/mobile/lib/tokens/, holding a typed OKLCH source for light and dark plus space, radius, type and motion. An own converter (Ottosson OKLab with a chroma-reduction gamut clip, no dependency) turns the source into sRGB at module load. A jest contrast test checks 30 named pairs (58 theme rows) at WCAG AA. theme.ts keeps its exact export shape and now reads the light tokens. The eight unattended decisions are recorded under the required heading. I re-ran node scripts/check.mjs (exit 0, 14 steps, 170 mobile tests). I also recomputed every contrast.md pair independently from the converted tokens: all are within 0.12 of the design's own ratios, and every one passes. The four minor findings are test hardening and a necessity option. None blocks the merge.

## Findings

Reported findings carry confidence ≥ 80. Lower-confidence observations (50–79) go in their own section below.

### Critical

None.

### Major

None.

### Minor

- **F-m1 (RT1, RT6):** No test pins clippedTokens against the list in DECISIONS W2 item 4 — apps/mobile/lib/tokens/index.ts:27 — Confidence: 95/100
  - Why: the zero-context reviewer and the test lens both raised it. I confirmed the list in DECISIONS matches today's clippedTokens exactly (11 light, 8 dark). Nothing would fail if a source edit changed it.
- **F-m2 (RT7):** Only 5 of the 52 contrast.md ratios are cross-checked in the test — apps/mobile/lib/tokens/tokens.contrast.test.ts:89 — Confidence: 90/100
  - Why: a transcription typo that still clears AA would go uncaught. The manual value-for-value check is still pending. My recomputation shows every row within 0.12, and ink on live-soft (light) is 0.12 off, so a test over all rows needs a tolerance of about 0.15, not 0.1.
- **F-m3 (RT8):** The negative control proved only the 4.5 text threshold in the light theme — apps/mobile/lib/tokens/tokens.contrast.test.ts:11 — Confidence: 85/100
  - Why: no evidence shows a ui (3:1) row or a dark-theme row going red. The code path is shared, so the risk is low.
- **F-m4 (RT14):** necessity: motion, easing, edge, edgeSm, hairline and fonts are exported with no consumer yet — apps/mobile/lib/tokens/source.ts:253 — Confidence: 80/100
  - Why: second opinion B raised it as a necessity option. The research scoped motion in, so this is an option, not a defect.

## Review team

Posture: team
Zero-context reviewer: ran
Fidelity: aligned (af-crosscheck, opus (assumed) implementer, other tier)
Second opinion A: ran
Second opinion B: ran
Lenses: test (score 124.5, pinned always) ran; security dropped (score 0, no critical path), covered by the lead in a spot-check: the new files hold colour numbers and token names only, with no credential, URL or network call and no git remote
Findings log: written

No member raised a BLOCK or REQUEST_CHANGES. I fact-checked every second-opinion claim against the code and dismissed three. RT11 claims font.label is fractional, but fsSmall is 15. RT12 asks for the size change to be recorded, and DECISIONS W2 item 7 already records it. RT15 claims the opaque-only guard reports an rgba pair, but the ratios are computed at module scope during collection, so relativeLuminance throws first. RT3 records that last point.

- RT1 | SUGGEST | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/tokens/index.ts:27 | clippedTokens is exported and listed in DECISIONS W2 item 4, but no test pins the list, so a clipping change would go unnoticed
- RT2 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/tokens/tokens.contrast.test.ts:96 | The cross-check title uses a percent-d placeholder, so 14.03 prints as 14; the assertion itself is correct
- RT3 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/tokens/tokens.contrast.test.ts:52 | Ratios are computed at module scope, so an rgba token in a pair throws during collection before the opaque-only guard can report it
- RT4 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/theme.ts:23 | font.title is now step4, a fractional 26.128 pt in place of 28; recorded in DECISIONS W2 item 7
- RT5 | NOTE | confirmed | - | af-reviewer | zero-context | apps/mobile/lib/tokens/tokens.contrast.test.ts:47 | Status colours are tested in light only; dark danger-solid on the dark page is 2.77 and must be fixed before a useTheme hook ships dark
- RT6 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/lib/tokens/index.ts:27 | No equality test holds clippedTokens to the DECISIONS item 4 list, so the record can drift silently
- RT7 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/lib/tokens/tokens.contrast.test.ts:89 | Only 5 of 52 contrast.md ratios are cross-checked; all rows sit within 0.12, so a wider table with about 0.15 tolerance would automate the manual check
- RT8 | SUGGEST | confirmed | - | af-reviewer | test | apps/mobile/lib/tokens/tokens.contrast.test.ts:11 | The negative control showed only a light text row failing; no ui or dark row was shown red
- RT9 | NOTE | confirmed | - | af-reviewer | test | apps/mobile/lib/tokens/oklch.test.ts:31 | The out-of-gamut test comment reads as self-contradicting about the light band value
- RT10 | NOTE | confirmed | - | af-crosscheck | fidelity | docs/DECISIONS.md:101 | Dark status pairs are untested because status has one value for both themes; flagged for the useTheme slice
- RT11 | NOTE | dismissed | - | af-crosscheck | second-opinion-a | apps/mobile/lib/theme.ts:23 | Claims font.title and font.label are fractional; label is fsSmall 15, a whole number, so the claim fails its fact-check (title is RT4)
- RT12 | SUGGEST | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/theme.ts:23 | Asks to record the title and body size change as intended; DECISIONS W2 item 7 already records it with the values
- RT13 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/tokens/source.ts:150 | Dark status tokens copy the light values and sit on no dark pair; safe while theme.ts exports light only
- RT14 | SUGGEST | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/tokens/source.ts:253 | necessity: motion, easing, edge, edgeSm, hairline and fonts have no consumer yet and could wait for the slice that uses them
- RT15 | NOTE | dismissed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/tokens/index.ts:15 | Claims the opaque-only guard covers an rgba pair; ratios are computed at collection, so the throw comes first (see RT3)
- RT16 | NOTE | confirmed | - | af-crosscheck | second-opinion-b | apps/mobile/lib/tokens/source.ts:14 | necessity: about 20 prototype-only tokens are transcribed, many of them used only by contrast pairs; an option to trim
- RT17 | NOTE | confirmed | - | af-crosscheck | fidelity | apps/mobile/lib/tokens/source.ts:9 | Tokens are hand-transcribed with no CI diff against the platform CSS; the deviation is recorded in W2 decision 2

## Lower-confidence notes (below report threshold)

Confidence 50–79 — surfaced for the record, not filed as findings. (Confidence < 50 is omitted.)

- The live vs lens pair in light is 3.28:1, just above the 3:1 UI floor. contrast.md names it for dark only, so the test is right to leave it out — apps/mobile/lib/tokens/tokens.contrast.test.ts:40 — Confidence: 55/100 — no light-theme use of the variant B frame is known.

## Documented Deviations (not findings)

- The out-of-gamut test input moved from the light band value to [90, 0.3, 140] — Rationale: the light band value is inside sRGB (from the changes log, Additional or Deviating Changes).
- The test-first red run was observed by moving the modules out of the tree after they had been written during the install — Rationale: the install was the bottleneck, and the red evidence is the same.
- An opaque-only guard was added to the pair table — Rationale: relativeLuminance takes no alpha.
- theme.test.ts asserts the exact top-level key list — Rationale: it states the unchanged shape directly.
- There is no generator and no CI diff against the CSS (DESIGN-SYSTEM section 2), recorded in W2 decision 2 and under Spec inconsistencies — Rationale: the CSS lives in the platform repository.

## Outstanding (not findings)

- The transcribed OKLCH values still need a value-for-value match against tokens.base.css and tokens.take.css — from the changes log, Manual verification. Partly covered: second opinion A and I both spot-checked values, including ink, partner, live, on-live, band-edge, key-ring and success-solid in both themes. Every recomputed pair ratio sits within 0.12 of contrast.md.
- David needs to look at the home screen in the Duo palette on a dev build — from the changes log, Manual verification.
- The secret scan in check.mjs reads tracked and staged files only. Rerun node scripts/check.mjs after the slice is committed, so the scan reads the new files.

## Validation Re-run (if performed)

- `node scripts/check.mjs` (worktree, node_modules present): pass, exit 0. Output: check all 14 steps ok (--fast); pytest 133 passed; mobile lint, typecheck and test ok; 10 suites, 170 tests.
- An independent recomputation of every contrast.md pair from the converted tokens (a scratchpad copy of lib/tokens run under node with type stripping; nothing was written in the worktree): pass. Every row clears its threshold, and the largest gap from contrast.md is 0.12 (ink on live-soft, light). clippedTokens equals the DECISIONS W2 item 4 list exactly.
- `git status --short package.json package-lock.json services infra scripts .github apps/mobile/features`: empty, so no forbidden path and no lockfile changed.

## Follow-Up Work

### Deferred from scope (planned)

- The useTheme() hook, dark-mode switching and the lint rule against raw values — Source: plan, Out of Scope.
- Dark status values with their contrast pairs, before dark mode ships. Today dark danger-solid on the dark page is 2.77 and success-solid is 3.20 — Source: DECISIONS W2 item 5.
- The derived states action-hover, action-press, action-ghost and focus-halo, and rim — Source: plan, Out of Scope.

### Discovered during review (new)

- Pin clippedTokens in a test, widen the contrast.md cross-check to every row with a tolerance of about 0.15, and show a ui row and a dark row going red in an in-test control — Reason: RT1, RT6, RT7 and RT8. Severity: Minor.

## Iteration Path

- ✅ Complete → review done. The user may proceed with commit and merge, but first clears the items under "Outstanding": the manual transcription check, David's look at the dev build, and a check.mjs rerun after commit.
