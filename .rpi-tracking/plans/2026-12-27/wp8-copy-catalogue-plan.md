<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: plan:wp8-copy-catalogue -->
# Implementation Plan: wp8-copy-catalogue (AC-8.6 catalogue completeness)

**Research:** `.rpi-tracking/research/2026-12-27/wp8-copy-catalogue-research.md`
**Date:** 2026-12-27
**Task kind:** new - STAGE-INPUT `taskKind`; research Start Gates record `new`
Recurrence verdict: DOWN - copy that drifts out of the da/en catalogues (missing translations, placeholder mismatches, dead keys, hard-coded UI strings) is caught because generic catalogue tests fail `node scripts/check.mjs` on every slice

Planned from the platform checkout without the Agent tool, as the role agent's procedure says. Commands come from the worktree's `CLAUDE.md`: the platform's commands do not apply here.

## Overview

Extend the mobile catalogue test to the full AC-8.6 check (placeholders, unused keys, literals rendered outside the catalogue), add a da/en parity test for `apps/web/lib/copy.ts`, wire that test into the web test runs, and fix what the tests find in the catalogues.

## Objectives

### User Requirements

- Mobile catalogue completeness: every key present in both languages, no empty value, identical interpolation placeholders in both, no key the code does not use, and no string literal rendered outside the catalogue in apps/mobile screens and components (a short reasoned allow list in the test if needed). Source: STAGE-INPUT `task` (AC-8.6)
- The same key-parity check for `apps/web/lib/copy.ts`. Source: STAGE-INPUT `task`
- Fix the gaps the tests find in the catalogues only. Source: STAGE-INPUT `task`
- Generic test, no hard-coded key list, because other mobile slices add keys in parallel. Source: STAGE-INPUT `task`
- A `W7 decisions (slice wp8-copy-catalogue, 2026-12-27)` section in `docs/DECISIONS.md`. Source: STAGE-INPUT `task`
- Verification: `node scripts/check.mjs` exits 0 with the slice staged; negative controls: delete one key from en, change a placeholder in da, and see the test fail each time. Source: STAGE-INPUT `task`

### Derived Objectives

- Usage is decided by scanning string literals with the TypeScript compiler API, not `t()` call sites, so keys held in variables, template-literal keys and `t` passed as a parameter all count (research §Selected Approach; Evidence `PactProfileScreen.tsx:9,110`).
- The new web test runs in `node scripts/check.mjs` and `npm test -w @cotraining/web`: both list the web test files by name today (research Evidence `scripts/check.mjs:103-111`, `apps/web/package.json` `scripts.test`).

## Root Cause and Fix

N/A - new work: a new check, no defect behind it.

## Context

### Files this plan touches

- `apps/mobile/lib/i18n/catalogues.test.ts` — modify: placeholder, unused-key and literal tests, plus a source walker
- `apps/mobile/lib/i18n/da.ts` — modify only when a test finds a gap (empty value, placeholder mismatch, unused key, missing key for a literal moved into the catalogue)
- `apps/mobile/lib/i18n/en.ts` — modify, same condition
- `apps/web/lib/copy.test.mjs` — add: the web parity test
- `apps/web/lib/copy.ts` — modify only when the web test finds a gap
- `apps/web/package.json` — modify: append `lib/copy.test.mjs` to `scripts.test` (Open Decision 1)
- `scripts/check.mjs` — modify: append `join(WEB, 'lib', 'copy.test.mjs')` to the `web test` step at line 109 (Open Decision 1)
- `apps/web/AGENTS.md` — modify: the Tests row (line 26) and the `npm test` comment (line 46) name the new test (Open Decision 2)
- `docs/DECISIONS.md` — modify: append the W7 section after line 499 (the end of the wp5-manual-checkin-api section), before `## David's decisions`
- `apps/mobile/app/**`, `apps/mobile/components/**`, `apps/mobile/features/**` `.tsx` — modify only to replace a hard-coded rendered string with `t('<key>')`, if the literal test finds one
- `apps/mobile/lib/i18n/index.ts`, `apps/mobile/jest.config.js`, `apps/mobile/package.json`, `apps/web/scripts/verify-export.test.mjs` — read-only reference

### Standards to follow

- Worktree `CLAUDE.md` — install and verify commands (`npm ci`, `node scripts/check.mjs`); repeat threshold 3 (line 85)
- `apps/mobile/AGENTS.md`, `apps/web/AGENTS.md` — tests beside the code; web tests are plain `.mjs` with `node:test`
- Existing test style — `describe('catalogues (AC-8.6)')`, `leaves()` flattening (`catalogues.test.ts:5-18`)
- Windows tree is CRLF; the AST does not depend on line endings, and nothing in the tests splits on `\n`
- Synthetic data only; no secret; no cloud, no git remote, no eas command (STAGE-INPUT bounds)

### External dependencies

- `typescript` 5.9.3 — a mobile devDependency (`apps/mobile/package.json:44`) and present for `web typecheck`; used for `ts.createSourceFile` and `ts.transpileModule`
- `jest-expo` preset (mobile), `node:test` (web)

## Adjacent Code

- `apps/mobile/lib/i18n/catalogues.test.ts:20-40` — existing parity and non-empty tests; kept as they are, the new `it` blocks reuse `leaves()`.
- `apps/mobile/lib/i18n/en.ts:1-4` — `en: typeof da` already fails `tsc` on a missing key; unchanged, the runtime test still guards it (jest does not typecheck).
- `apps/mobile/lib/i18n/index.ts:15-23` — the i18next setup (one `translation` namespace, `escapeValue false`); unchanged, it fixes the `{{name}}` placeholder syntax the test parses.
- `apps/web/lib/copy.ts:7,34` — `COPY: Record<Locale, Copy>` already forces key parity at compile time; unchanged unless the test finds an empty value.
- `scripts/check.mjs:33-35` — scripts tests are globbed; the web step is not, which is why line 109 changes.

## Simplest Version Considered

Placeholders-only additions to the mobile test, plus a web test that is never wired. That meets the wording of the test but not the verification: `node scripts/check.mjs` would never run the web test. This plan adds the unused-key and literal scans because AC-8.6 asks for them, and the one-line wiring in `check.mjs` and `package.json` so the check runs.

## Implementation Checklist

### [ ] Phase 1: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 1.1: Run `npm ci` at the worktree root (CLAUDE.md Commands), then `node scripts/check.mjs` once and record which steps pass before any change in the changes log.
  - Why: research §Scope (node_modules not installed; nothing measured yet)
  - Success: `npm ci` exits 0; the baseline result of every check step is in the changes log (a red step that is not this slice's is noted, not fixed)
  - Validation: `npm ci`; `node scripts/check.mjs`

### [ ] Phase 2: Mobile catalogue test

<!-- parallelizable: true -->

- [ ] Step 2.1: Add a placeholder test to `apps/mobile/lib/i18n/catalogues.test.ts`: for every key in both `leaves(da)` and `leaves(en)`, extract the placeholder names with `/\{\{\s*-?\s*([\w.]+)\s*(?:,[^}]*)?\}\}/g`, sort and dedupe, and expect the list of keys whose da and en sets differ to equal `[]`, each entry reporting the key and both sets.
  - Why: user requirement (placeholders identical); research §Selected Approach (Placeholders)
  - Success: `it('has the same placeholders in da and en')` passes on the current catalogues, or names the keys to fix in Step 2.4
  - Validation: `npm test -w @cotraining/mobile -- lib/i18n/catalogues.test.ts` (the workspace name taken from `apps/mobile/package.json`; if it differs, run jest from `apps/mobile` as `check.mjs` does)
- [ ] Step 2.2: Add a source walker and an unused-key test to `catalogues.test.ts`. The walker reads every non-test `.ts`/`.tsx` file under `apps/mobile/{app,components,features,lib}` (resolved from `__dirname`, skipping `*.test.ts(x)` and `lib/i18n/da.ts`, `lib/i18n/en.ts`), parses each with `ts.createSourceFile(..., ts.ScriptTarget.Latest, true, ScriptKind.TSX or TS)`, and collects every `StringLiteral` and `NoSubstitutionTemplateLiteral` text, and every `TemplateExpression` head text. A da key counts as used when a literal equals it, or equals it with a trailing `_zero|_one|_two|_few|_many|_other` removed, or a non-empty template head is a proper prefix of it. Expect the list of unused keys to equal `[]`. No key list in the test.
  - Why: user requirement (no unused key; generic); research §Selected Approach (Used keys), Evidence template keys and `t(variable)` sites
  - Success: the test passes, or names the keys Step 2.4 deletes; a template key such as `camera.state.${...}` (`CameraLivePill.tsx:36`) keeps its keys used
  - Validation: as Step 2.1
- [ ] Step 2.3: Add a literal test to `catalogues.test.ts` over the walker's `.tsx` files under `app`, `components` and `features`: flag `JsxText` whose trimmed text contains a letter (`/\p{L}/u`); string literals (or no-substitution templates) that are the direct initialiser of the JSX attributes `accessibilityLabel`, `accessibilityHint`, `placeholder`, `title`, `label`, `alt`, directly or inside a `JsxExpression`; string literals that are the whole `JsxExpression` child of an element; and string arguments of `Alert.alert(...)`. Report each as `file:line text`. Compare against an `ALLOWED` array declared in the test, each entry `{ file, text, reason }`, starting empty; expect the unexplained list to equal `[]`.
  - Why: user requirement (no string literal rendered outside the catalogue; reasoned allow list); research §Selected Approach (Literals)
  - Success: the test passes, or names the literals Step 2.5 moves into the catalogue
  - Validation: as Step 2.1
- [ ] Step 2.4: Fix the gaps Steps 2.1-2.2 find, in `apps/mobile/lib/i18n/da.ts` and `en.ts` only: make the placeholder sets match the code's interpolation options (read the `t()` call to see which name it passes), and delete an unused key from both files. A key another parallel slice may add a use for is not this slice's concern: the test runs against this tree.
  - Why: user requirement (fix the gaps in the catalogues only)
  - Success: Steps 2.1-2.2's tests pass; `mobile typecheck` still passes (the `en: typeof da` shape holds)
  - Validation: as Step 2.1; `node scripts/check.mjs` step `mobile typecheck`
- [ ] Step 2.5: For each literal Step 2.3 finds, either add a key to both `da.ts` and `en.ts` (Danish wording per `delivery/cotraining/design/UX-SPEC.md` copy rules, read only) and replace the literal in the screen with `t('<key>')`, changing nothing else in the screen; or, when it is not user-facing copy (a brand name, a symbol), add it to `ALLOWED` with a reason.
  - Why: user requirement (screens only to swap a literal for a key; allow list with reasons)
  - Success: Step 2.3's test passes; every `ALLOWED` entry has a non-empty `reason`; a screen diff contains only literal-to-`t()` swaps (and a `useTranslation` import where the file had none)
  - Validation: as Step 2.1; `git -C C:/dev/af-wt/wp8-copy-catalogue diff -- apps/mobile/app apps/mobile/components apps/mobile/features`

### [ ] Phase 3: Web copy test

<!-- parallelizable: true -->

- [ ] Step 3.1: Add `apps/web/lib/copy.test.mjs` (node:test, `node:assert/strict`): read `copy.ts` beside it, `ts.transpileModule` it to CommonJS (`module: ts.ModuleKind.CommonJS`, `target: ES2022`), evaluate it with `new Function('exports', 'module', js)` (or `node:vm`) and take `COPY`. Assert: `Object.keys(COPY)` sorted equals `['da', 'en']`; flattened leaf paths (arrays flattened by index) of `da` and `en` are equal; every leaf is a non-empty trimmed string; `points` has length 3 in both; the placeholder set per leaf (the regex of Step 2.1, plus `{name}` single-brace tokens `/\{(\w+)\}/g` if the web copy uses them) is identical. No key list.
  - Why: user requirement (same key-parity check for web copy); research §Selected Approach (Web), Alternative C rejected (node 22.13 strip-types)
  - Success: `node --test apps/web/lib/copy.test.mjs` passes on the current `copy.ts`, or names a gap that Step 3.2 fixes
  - Validation: `node --test apps/web/lib/copy.test.mjs` from the worktree root
- [ ] Step 3.2: Fix any gap Step 3.1 finds in `apps/web/lib/copy.ts` only.
  - Why: user requirement (fix gaps in the catalogues only)
  - Success: Step 3.1's test passes; `web typecheck` still passes
  - Validation: `node --test apps/web/lib/copy.test.mjs`
- [ ] Step 3.3: Append `lib/copy.test.mjs` to `scripts.test` in `apps/web/package.json` (line 8) and `join(WEB, 'lib', 'copy.test.mjs')` to the `web test` argument list in `scripts/check.mjs` (line 109).
  - Why: Derived Objective (web test runs in the check); Open Decision 1
  - Success: `npm test -w @cotraining/web` output lists the copy tests; `node scripts/check.mjs` step `web test` runs them
  - Validation: `npm test -w @cotraining/web`
- [ ] Step 3.4: Update `apps/web/AGENTS.md` line 26 (Tests row) and line 46 (`npm test` comment) to name the copy test.
  - Why: worktree docs ship with the code; Open Decision 2
  - Success: both lines name `lib/copy.test.mjs`
  - Validation: `grep -n "copy.test" apps/web/AGENTS.md`

### [ ] Phase 4: Decisions record

<!-- parallelizable: false -->

- [ ] Step 4.1: Append `## W7 decisions (slice wp8-copy-catalogue, 2026-12-27)` to `docs/DECISIONS.md` after the wp5-manual-checkin-api section and before `## David's decisions`: the usage rule (literal, plural suffix, template prefix), the literal rule and its allow list, the web test's transpile approach and why (node 22.13), the wiring change, and every key deleted or added with its reason.
  - Why: user requirement (W7 section); research §Implementation impact (append conflict with parallel slices: keep both on rebase)
  - Success: the heading exists once; the section lists every catalogue change the slice made
  - Validation: `grep -n "W7 decisions (slice wp8-copy-catalogue" docs/DECISIONS.md`

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Run project-wide validation with the slice staged
  - Commands: `git -C C:/dev/af-wt/wp8-copy-catalogue add -A -- apps docs scripts` (staging only; never commit), then `node scripts/check.mjs` from the worktree root
- [ ] Step 5.2: Negative control 1: delete one leaf from `apps/mobile/lib/i18n/en.ts`, run the mobile catalogue test and see `has the same keys in da and en` fail naming that key; delete one leaf from the `en` block of `apps/web/lib/copy.ts`, run `node --test apps/web/lib/copy.test.mjs` and see it fail; restore both with `git -C C:/dev/af-wt/wp8-copy-catalogue checkout -- <file>` only if the file had no slice change, otherwise undo the edit by hand and confirm with `git diff` that only the slice's change remains.
- [ ] Step 5.3: Negative control 2: rename a placeholder in `apps/mobile/lib/i18n/da.ts` (`{{count}}` in a `weeks_*` leaf to `{{antal}}`), see `has the same placeholders in da and en` fail naming the key, restore as in Step 5.2. Also add a throwaway literal `<Text>Hej</Text>` to one screen and see the literal test fail, then restore. Record all three outputs in the changes log.
- [ ] Step 5.4: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 5.5: For anything beyond minor: stop, document, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole check is green with the slice staged — Command: `node scripts/check.mjs` — Traces to: STAGE-INPUT verification
- The mobile catalogue tests pass, including placeholders, unused keys and literals — Command: `npm test -w @cotraining/mobile -- lib/i18n/catalogues.test.ts` — Traces to: user requirement (AC-8.6 mobile)
- The web copy test passes and runs in the web test list — Command: `npm test -w @cotraining/web` — Traces to: user requirement (web parity)
- Deleting one en key fails the test — Command: Step 5.2 — Traces to: STAGE-INPUT negative control
- Changing a da placeholder fails the test — Command: Step 5.3 — Traces to: STAGE-INPUT negative control
- The tests carry no key list — Command: `grep -nE "'[a-z]+\.[a-z]+\.[a-zA-Z]+'" apps/mobile/lib/i18n/catalogues.test.ts` prints nothing — Traces to: user requirement (generic)

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Every `ALLOWED` entry is genuinely not user-facing copy and its reason holds — How to verify: read the array in `catalogues.test.ts` — Traces to: user requirement (reasoned allow list)
- New Danish keys read as natural Danish per the UX-SPEC copy rules — How to verify: read the da diff — Traces to: `delivery/cotraining/design/UX-SPEC.md`

## Testing

The existing parity and non-empty tests stay as the characterisation: they pass on 58b2d7a and must pass after. The new tests run in the mobile jest suite and the web `node --test` list, both inside `node scripts/check.mjs`. Negative controls: a deleted en key (mobile and web), a renamed da placeholder, and a throwaway JSX literal, each seen to fail and then restored.

Why it was not caught: N/A - new check; there was no earlier defect to miss.

## Falsifiable Verification

- A key missing in one language fails the check. Fails when: Step 5.2's deleted en key leaves `catalogues.test.ts` or `copy.test.mjs` green.
- A placeholder mismatch fails the check. Fails when: Step 5.3's renamed `{{count}}` leaves the placeholder test green.
- A JSX literal outside the catalogue fails the check. Fails when: Step 5.3's throwaway `<Text>Hej</Text>` leaves the literal test green.
- Dynamic keys are not reported as unused. Fails when: the unused-key test lists any `camera.state.*` key, or a key read through `t(variable)` in `DevSignInScreen.tsx` or `WelcomeScreen.tsx`.
- The web test runs in the check. Fails when: `node scripts/check.mjs` output for `web test` shows no copy test.

## Bug Class and Guard

N/A - new work, not a bug fix; this slice is itself a mechanical guard for the copy-drift class.

## Risks

- Parallel mobile slices add keys or screens; after rebase the unused-key or literal test may fail on their work — Mitigation: the test is generic, so the failing slice sees its own gap; the land order fixes it, not a key list. Recorded in the W7 section.
- Requiring `typescript` inside a jest-expo test may be slow or hit the transform — Mitigation: `require('typescript')` is CJS and in node_modules, which jest-expo does not transform by default; if it fails, read the worktree's error and record it, never add a transform ignore pattern outside `apps/mobile/lib/i18n` without stopping.
- A key used only through a computed string not visible as a literal or template head would be reported unused — Mitigation: inspect the code before deleting a key; if the use is real, add it to an `ALLOWED_UNUSED` list in the test with the file and reason, and say so in the W7 section.
- Web lint or typecheck may cover `lib/*.mjs` and complain about the test — Mitigation: follow the style of `scripts/verify-export.test.mjs`; fix inline (Step 5.4).
- `docs/DECISIONS.md` append conflicts with sibling slices — Mitigation: keep both sections on rebase (research §Implementation impact).

## Open Decisions (resolve before implementing)

1. Wiring the web test: `scripts/check.mjs:109` and `apps/web/package.json` are outside the stated file ownership, yet without them `node scripts/check.mjs` never runs the new test. — Recommended: append one entry to each (Step 3.3) and record it in the W7 section. Assumed, since nobody can be asked and AC-8.6 asks for a check that runs. Impact if deferred: the web parity test exists but the verification is blind to it.
2. `apps/web/AGENTS.md` names the web tests; updating it is outside the file ownership. — Recommended: update the two lines (Step 3.4), because docs ship with the code (CLAUDE.md rule 7 of the platform, and the worktree's AGENTS.md lists the tests). Assumed. Impact if deferred: AGENTS.md lists two tests while three run.
3. The literal allow list starts empty; each entry needs a reason in the test. — Recommended: as research assumed. Impact if deferred: none.

## Out of Scope

- `services/`, `packages/`, `infra/` — Reason: STAGE-INPUT forbids them.
- Screen edits beyond swapping a literal for `t('<key>')` — Reason: STAGE-INPUT file ownership.
- Date and number formatting through `Intl` (`PactProfileScreen.tsx:110`) — Reason: not a string literal; research §Potential Next Research.
- An ESLint rule against JSX literals — Reason: a tooling change, not this slice (research §Potential Next Research).
- A web literal scan of `apps/web` components — Reason: the task asks only key parity for `copy.ts`.
