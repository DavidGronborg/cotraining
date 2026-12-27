<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp0-hosted-jobs-db | agent: research:wp8-copy-catalogue -->
# Research: wp8-copy-catalogue (AC-8.6 catalogue completeness)

**Commit:** 58b2d7a0a2070f2e4c952cab7da8329986d75cc6
**Branch:** run/wp8-copy-catalogue
**Repo:** cotraining (worktree C:/dev/af-wt/wp8-copy-catalogue)
**Date:** 2026-12-27

Extend the mobile catalogue test from key parity and non-empty to the full AC-8.6 check (placeholders identical, no unused key, no string rendered outside the catalogue), and add a key-parity test for the web copy. Fix the catalogue gaps it finds. Other mobile slices add keys in parallel, so nothing may be hard-coded.

## Scope and Success Criteria

- Scope in: `apps/mobile/lib/i18n/` (catalogues, `catalogues.test.ts`), `apps/web/lib/copy.ts` plus a new test beside it, a `W7 decisions (slice wp8-copy-catalogue, 2026-12-27)` section in `docs/DECISIONS.md`. Out: services, packages, infra, screens beyond swapping a literal for a key.
- Assumptions: node_modules is not installed in the worktree (no `node_modules` at its root), so the implementer runs `npm ci` first (CLAUDE.md Commands). I could not run jest here, so what the test will find (unused keys, literals) is not measured yet.
- Success: the planner can write the test without re-investigating how keys are used or how the web test is wired.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp8-copy-catalogue --repo <worktree> --term catalogues.test --term "copy catalogue" --term AC-8.6` exited 1 with 277 hits. All are related or unrelated: AC-8.6 mentions in earlier slices' tracking files and in sibling worktrees (same base 58b2d7a), plus the existing key-parity test (`catalogues.test.ts:20`). No branch or commit adds placeholder, unused-key or literal checks or a web copy test.
- Task kind: new - STAGE-INPUT `taskKind`.
- Premise: N/A - new work, no behaviour to confirm (the existing test's coverage is recorded under Evidence).

## Research Questions

1. What does the existing catalogue test cover, and how are keys consumed in the code?
2. How can "key unused" be decided given dynamic keys?
3. How can "literal rendered outside the catalogue" be detected?
4. How can the web `copy.ts` be tested, and how does a new web test get run by `check.mjs`?

## Selected Approach

Extend `apps/mobile/lib/i18n/catalogues.test.ts` with a source scan built on the TypeScript compiler API; add `apps/web/lib/copy.test.mjs` that transpiles `copy.ts` with `typescript` and compares the two locales; wire it into the web test lists.

**Rationale:**
- Parity and non-empty exist already (`catalogues.test.ts:25-38`), so only placeholders, unused keys and literals are new.
- Used keys: walk `apps/mobile/{app,components,features,lib}` non-test `.ts/.tsx` with `ts.createSourceFile` and collect every string literal and template head. A catalogue key is used if some literal equals it, or equals it with a plural suffix removed (`_one`, `_other`, `_zero`, `_two`, `_few`, `_many`), or a template literal head is a proper prefix of it (`camera.state.${...}`). This covers all three idioms present: direct `t('a.b')` (186 calls), template keys (`CameraLivePill.tsx:36`, `PactBand.tsx:35`, `HomeScreen.tsx:65`, `WelcomeScreen.tsx:47`) and keys held in variables (`DevSignInScreen.tsx:90`, `WelcomeScreen.tsx:93`), which still appear as literals in the same file. A key that appears nowhere as a literal is unused. No key list in the test.
- Literals: in the same AST flag `JsxText` containing a letter, and string-literal values of the JSX attributes `accessibilityLabel`, `accessibilityHint`, `placeholder`, `title`, `label`, `alt`, plus string arguments to `Alert.alert` and `{'...'}` JSX children. A grep of non-test `.tsx` for such attributes and for `>text</` found none, so the allow list starts empty; each entry the AST finds is either replaced by a key or listed in the test with a reason.
- Placeholders: extract `{{name}}` (also `{{- name}}` and `{{name, format}}`, normalised to the name) per leaf and compare the sets per key between da and en. Plural leaves compare key by key (`weeks_one`, `weeks_other` exist in both, `en.ts:36-39`, `da.ts:35-38`).
- Web: `copy.ts` has no imports (`copy.ts:1-91`), but CLAUDE.md's node floor is 22.13, which does not strip types by default. The test therefore reads the file and runs `ts.transpileModule` (typescript is installed for `web typecheck`), evaluates the result and compares `COPY.da` with `COPY.en`: same keys, `points` length 3 in both, non-empty, placeholders identical. TypeScript already forces key parity at compile time (`COPY: Record<Locale, Copy>`, `copy.ts:7,34`); the runtime test adds empties and placeholders.

**Pattern reference:** `apps/mobile/lib/i18n/catalogues.test.ts:5-18` (`leaves()` flattening); `apps/web/scripts/verify-export.test.mjs` (node:test style, plain `.mjs`).

**Implementation impact (preview, not a plan):**
- `apps/mobile/lib/i18n/catalogues.test.ts`: new `it` blocks and a shared source walker; fix any gap in `da.ts`/`en.ts` it finds (an unused key is deleted from both, a missing translation added).
- New `apps/web/lib/copy.test.mjs`.
- Wiring (see Open Decisions): `scripts/check.mjs:109` lists the two web test files explicitly and `apps/web/package.json` `scripts.test` lists the same two, so the new test runs in neither until both are extended.
- `docs/DECISIONS.md`: a new W7 section; the file already has `## W7 decisions (slice wp5-manual-checkin-api, 2026-12-27)` at line 482 and parallel slices add theirs, so expect an append conflict to resolve by keeping both.

## Evidence

### Codebase

- apps/mobile/lib/i18n/catalogues.test.ts:20-40 - existing tests: same keys, non-empty string at every leaf, starts in Danish. No placeholder, unused or literal checks.
- apps/mobile/lib/i18n/en.ts:1-4 - `en: typeof da`, so a key missing from en fails `tsc`; the runtime test still guards it.
- apps/mobile/lib/i18n/en.ts:36-39 and da.ts:35-38 - plural keys `_one/_other` with `{{count}}`; `en.ts:44` has `{{name}}`.
- apps/mobile/lib/i18n/index.ts:15-23 - `escapeValue false`, one `translation` namespace.
- apps/mobile/components/CameraLivePill.tsx:36, LiveAnnouncer.tsx:18, PactBand.tsx:35, features/home/HomeScreen.tsx:65, features/auth/WelcomeScreen.tsx:47 - template-literal keys.
- apps/mobile/features/auth/DevSignInScreen.tsx:25,90 and WelcomeScreen.tsx:93 - `t(variable)`; the key strings are literals elsewhere in the file.
- apps/mobile/features/pact/PactProfileScreen.tsx:9,110 - `t` passed as a `TFunction` parameter, so scanning for `useTranslation` call sites would miss keys; scanning literals does not.
- apps/mobile/jest.config.js - `preset: 'jest-expo'`; `typescript` 5.9.3 is a mobile devDependency (package.json:44), so the test may import it.
- apps/web/lib/copy.ts:5-91 - `Copy` type, `COPY` with `points` a 3-tuple; no placeholders today.
- apps/web/package.json `scripts.test` and scripts/check.mjs:103-111 - the web test runs only two named files.
- scripts/check.mjs:33-35 - scripts tests are globbed; web tests are not (mobile jest globs itself).

### External

- None.

### Conventions Observed

- Tests beside the code, `describe('... (AC-x)')` naming - catalogues.test.ts:20.
- Plain `.mjs` with node:test in the web package - apps/web/AGENTS.md (Tests row) and the two `scripts/*.test.mjs`.
- Windows tree is CRLF; the AST scan does not depend on line endings.

## Alternatives Evaluated

### Alternative A: regex scan of source text

- Summary: grep for `t('...')` and JSX text.
- Pros: no compiler dependency.
- Cons: template heads, variables and JSX text each need their own pattern; a key mentioned in a comment would count as used.
- Rejected because: the AST is exact and typescript is already installed in both packages.

### Alternative B: a `t()` spy at runtime

- Summary: render every screen and record the keys asked for.
- Pros: measures real use.
- Cons: needs every screen in every state; misses error branches; slow and fragile with parallel slices.
- Rejected because: static literals are complete for the idioms present and need no fixtures.

### Alternative C: import `copy.ts` with node's strip-types

- Summary: `import('../lib/copy.ts')` under the web `node --test`.
- Pros: simplest.
- Cons: node 22.13 (CLAUDE.md floor) needs an experimental flag.
- Rejected because: `ts.transpileModule` works on every supported node.

## Open Decisions for the User

- Wiring the web test into `scripts/check.mjs:109` and `apps/web/package.json` is outside the stated file ownership, yet without it `node scripts/check.mjs` never runs the new test. Recommendation: append `lib/copy.test.mjs` to each list (one line each) and record it in the W7 section. Assumed, because AC-8.6 asks for the check. Alternative: leave it unwired, which makes the verification blind to it.
- The literal allow list starts empty; an entry needs a reason inside the test. Assumed.

## Potential Next Research

- Date and number formatting through `Intl` with the active language (`PactProfileScreen.tsx:110`) is locale-dependent output outside the catalogue; not a string literal, so out of this check.
- An ESLint rule against JSX literals would catch the same strings at edit time; a tooling change, not this slice.
