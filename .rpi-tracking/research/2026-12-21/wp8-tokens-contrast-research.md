<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: research:wp8-tokens-contrast -->
# Research: wp8-tokens-contrast (OKLCH tokens, contrast test)

**Commit:** 50b18a6cf79f6139ca74c41e6d9dc32fe64701a4
**Branch:** run/wp8-tokens-contrast
**Repo:** cotraining (worktree of C:/dev/cotraining)
**Date:** 2026-12-21

CoTraining BUILD wave W2 (decision cotraining-D6). Replace the stop-gap `apps/mobile/lib/theme.ts` with tokens transcribed from the Duo prototype CSS (the source DESIGN-SYSTEM.md section 2 names), converted from OKLCH to sRGB, and add a WCAG AA contrast test over the named pairs in both themes (SPEC AC-8.2, WAVE-PLAN row W2).

## Scope and Success Criteria

- Scope in: one token source, a small own OKLCH-to-sRGB function, light and dark themes, spacing, radius, type scale and motion numbers, a jest contrast test, `theme.ts` re-based on the tokens with its exports kept, a decisions entry. Out: components, a `useTheme()` hook and the lint rule against raw values (later WP8 slices), fonts, `services/`, `infra/`, `scripts/check.mjs`, `.github/`.
- Assumptions: (1) the platform repo is read-only and the CSS in `delivery/cotraining/prototypes/duo/` is the source (DESIGN-SYSTEM.md:14); (2) the product repo holds no copy of that CSS, so values are transcribed by hand into typed OKLCH TypeScript; (3) "pairs DESIGN-SYSTEM.md names" means the pairs in `prototypes/duo/contrast.md` that DESIGN-SYSTEM.md:41 points at, plus text-on-surface and status pairs.
- Success criteria for this research:
  - the planner can begin without re-investigating token values, the pair list or the file layout;
  - the selected approach is supported by cited evidence and runs inside the existing mobile jest step.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp8-tokens-contrast --repo <worktree> --term packages/tokens --term oklch --term wp8-tokens-contrast` exited 1 with two pickaxe hits: f958906 (the W1a shell; its theme.ts comment names packages/tokens as future, related) and d1a6904 (design art originals mentioning oklch, unrelated). No token module exists; `git worktree list` shows no other worktree with this slice.
- Task kind: new - STAGE-INPUT taskKind `new`; `apps/mobile/lib` holds only `api/`, `i18n/`, `theme.ts`.
- Premise: N/A - new work, no behaviour to confirm.

## Research Questions

- Where is the token source and what are its values? Answered: `delivery/cotraining/prototypes/duo/tokens.base.css` (ramps, surfaces, type, space, status) plus `tokens.take.css` (ink, band, you/partner, live, lens, key, radii, motion); `tokens.css` (222 lines) is their concatenation (`--ink` at tokens.css:142).
- Which pairs must the test cover? Answered: `prototypes/duo/contrast.md` (26 plus 26 pairs; 4.5 text, 3 UI).
- Package or app-local module? Answered under Selected Approach.
- How does the app consume it without touching screens? Answered under Selected Approach.

## Selected Approach

App-local module `apps/mobile/lib/tokens/` (no new workspace package): typed OKLCH source, a pure `oklchToHex` converter, `light` and `dark` sRGB themes derived at module load, and `theme.ts` re-based on them with its exports kept.

**Rationale:** A `packages/tokens` workspace changes the root workspaces glob effect and `package-lock.json` (package.json:3-6), which the task asks to avoid, and its only consumer is `apps/mobile`. DESIGN-SYSTEM.md:16 speaks of generating the package from the CSS and diffing in CI, but the CSS lives in the platform repo and there is no CI (CLAUDE.md), so there is nothing to diff against; typed OKLCH source plus conversion gives the same guarantee (sRGB is derived, never hand-written) and the contrast test runs on the converted values as AC-8.2 requires. Jest in apps/mobile already runs every `*.test.ts` (apps/mobile/jest.config.js:1-4) and check.mjs runs the mobile test step, so the test needs no wiring. The module imports nothing from the app, so lifting it into `packages/tokens` later is a move.

**Pattern reference:** `apps/mobile/lib/api/config.ts` with `config.test.ts` (module beside its test); `apps/mobile/lib/theme.ts:1-27` (`as const` object consumed by name).

**Implementation impact (preview, not a plan):**

- New `apps/mobile/lib/tokens/oklch.ts` and `oklch.test.ts`: OKLCH to linear sRGB (Ottosson matrices), gamut clip by reducing chroma at constant lightness and hue (some values such as `oklch(86% 0.16 95)` are likely outside sRGB), hex output, alpha for the shadow tokens. Verify against the hex comments in tokens.base.css (for example `--neutral-1` #FAFAFA, `--brand-9` #7B5518) in a test.
- New `apps/mobile/lib/tokens/tokens.ts`: OKLCH source for `light` and `dark` semantic tokens (surface-page/raised/sunken, border-subtle/strong, ink, ink-soft, text-on-solid, action-solid, focus-ring, stage, stage-far, shell, board, band, band-edge, band-glow, on-band, you, you-edge, you-soft, on-you, partner, partner-soft, key-face/edge/ring, lens, lens-2, lens-ink, live, live-soft, on-live, rescue, rescue-soft, paper, status solid and surface); space-1..11 in pt (1 rem = 16 pt, DESIGN-SYSTEM.md:16); radii r-key 14, r-panel 6, r-chip 8, r-frame 44, base 6; type steps `step--2..step-6` as fixed pt from the clamp minimum; motion 125/250/450 ms, press 70, release 340.
- New `apps/mobile/lib/tokens/tokens.contrast.test.ts`: pair table, WCAG 2.x relative luminance, `>= 4.5` for text and `>= 3` for UI or large text, both themes; a guard that every pair names an existing token.
- `apps/mobile/lib/theme.ts`: keep `color.{ink,inkSoft,ground,ok,error,onSolid}`, `space.{s,m,l}`, `font.{title,body,label}`, `radius`, mapped from light tokens (ground = surface-page, ok = success-solid, error = danger-solid, onSolid = text-on-solid); add `themes` and the scales. `features/home/HomeScreen.tsx` (the only importer) stays untouched.
- `apps/mobile/AGENTS.md` layout row updated; `docs/DECISIONS.md` gets `## W2 decisions (slice wp8-tokens-contrast, 2026-12-21)` after the W1b section.
- Verification: `npm ci`, then `node scripts/check.mjs`; negative control: change one pair's colour in `tokens.ts` to a failing value, show the contrast test fails, restore with `git checkout --`.

## Evidence

### Codebase

- apps/mobile/lib/theme.ts:1-27 - stop-gap; color ink #2b2a28, inkSoft #5f5c57, ground #faf8f4, ok #2f6b3a, error #a3302a, onSolid #ffffff; space 8/16/24; font 28/17/15; radius 8; comment names packages/tokens as successor.
- apps/mobile/AGENTS.md (layout table, Conventions) - no raw colour or size in a component, use lib/theme.ts "later the generated tokens"; install Expo packages via `npx expo install`.
- apps/mobile/jest.config.js:1-4 - preset jest-expo, ignores node_modules, dist, .expo; existing tests lib/api/config.test.ts, app.config.test.ts, features/home/HomeScreen.test.tsx.
- apps/mobile/tsconfig.json - strict, includes `**/*.ts`; apps/mobile/package.json scripts - lint `eslint . --max-warnings 0`, typecheck `tsc --noEmit`, test `jest --ci`.
- package.json:3-6 - workspaces `packages/*` and `apps/mobile` (packages holds only contracts).
- CLAUDE.md Commands - `npm ci` then `node scripts/check.mjs`; the worktree has no node_modules yet (`ls ../../node_modules` failed).
- docs/DECISIONS.md - last decision section is `## W1b decisions (slice wp0-ci-secretscan, 2026-12-21)`, followed by `## David's decisions`.
- Grep for `theme` in apps/mobile (excluding node_modules) finds only features/home/HomeScreen.tsx and lib/theme.ts.

### External

- Platform record, read 2026-12-21: design/DESIGN-SYSTEM.md:14-16 (OKLCH source, RN needs sRGB, no light-dark, color-mix or relative colour, 1 rem = 16 pt, contrast test on generated values), :18-33 (semantic roles), :39-41 (tokens are law; "new token pairs are added to the test, not eyeballed"); SPEC.md:209 (AC-8.2); build/WAVE-PLAN.md:62 (this slice) and :64 (`wp8-shared-components` depends on W2 tokens).
- prototypes/duo/contrast.md:1-66 - the pair list and reference ratios (ink on page light 14.03, band-edge vs page light 3.25 UI, key-ring vs page dark 3.57 UI, on-live on live light 5.90): use as converter cross-checks with a tolerance near 0.05.
- prototypes/duo/tokens.base.css:19-45, 56-63 and tokens.take.css:10-80 - every OKLCH value to transcribe. Note tokens.take.css redefines `--step-0` as `clamp(1rem, ...)`.
- OKLab conversion matrices (Ottosson, https://bottosson.github.io/posts/oklab/) were not fetched today and are not claimed verified; the hex comments in tokens.base.css are the in-repo check.

### Conventions Observed

- Value objects are `as const` TS in `lib/` with a sibling test (lib/api/config.ts, config.test.ts, lib/theme.ts).
- Decisions are numbered items under a dated heading (docs/DECISIONS.md, W1b section).
- A test comparing source text folds `\r\n` first (CLAUDE.md Rules).

## Alternatives Evaluated

### Alternative A: `packages/tokens` workspace with a generator

- Summary: what DESIGN-SYSTEM.md:16 describes: a generated TS package diffed against the CSS.
- Pros: matches the design doc wording; reusable by `apps/web` later.
- Cons: touches the lockfile; the CSS source is in another repository so there is nothing in-repo to diff; apps/web is empty.
- Rejected because: the task prefers an untouched lockfile and the drift check cannot exist here (CLAUDE.md: spec and design live in the platform).

### Alternative B: precomputed hex pasted in

- Summary: convert once, paste sRGB.
- Cons: AC-8.2 names OKLCH tokens; hex cannot be audited against the source.
- Rejected because: the task asks for OKLCH source with conversion.

### Alternative C: a colour library (culori, colorjs.io)

- Summary: dependency for conversion.
- Rejected because: the task forbids a new dependency unless unavoidable; the conversion is small and checkable against the CSS hex comments.

## Open Decisions for the User

None blocking. Decided unattended, to be recorded in docs/DECISIONS.md; David may override:

- Tokens location: `apps/mobile/lib/tokens/`, not `packages/tokens` (recommended; lockfile untouched).
- Gamut: clip out-of-gamut OKLCH by reducing chroma at constant lightness and hue; the test runs on the clipped values; record which tokens clip.
- Pair list: contrast.md's pairs plus ink and ink-soft on surface-page, raised and sunken, and status solid on surface, in both themes. If a status pair fails AA (those are not in contrast.md), record it and flag it to David rather than relax the threshold; do not silently change the palette.
- `lens-muted` (contrast.md round 4, "lens-muted on lens") has no definition in tokens.take.css or tokens.base.css as read; the plan should search `tokens.css` and `index.html`, or leave the pair out with a recorded reason. `lock-1`, `lock-2` and `lock-ink` are placeholder system chrome: include or exclude with a reason.
- Type scale: clamp minimum at 1x (RN has no vw), dynamic type scales it; step-0 = 16 pt.
- Dark mode: both themes ship; `theme.ts` exports the light values until a `useTheme()` slice.

## Potential Next Research

- `useTheme()` hook and the lint rule against raw colours - Reason: outside this slice's ownership. Reference: DESIGN-SYSTEM.md:16, WAVE-PLAN `wp8-shared-components`.
- Font bundling (Bricolage Grotesque, Hanken Grotesk as ttf) - Reason: licence check at WP0. Reference: DESIGN-SYSTEM.md:35.
- Moving the module to `packages/tokens` once `apps/web` needs it - Reason: second consumer.
