<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: plan:wp8-tokens-contrast -->
# Implementation Plan: wp8-tokens-contrast (OKLCH tokens, sRGB conversion, WCAG AA contrast test)

**Research:** `.rpi-tracking/research/2026-12-21/wp8-tokens-contrast-research.md`
**Date:** 2026-12-21
**Task kind:** new - no token module exists; `apps/mobile/lib` holds only `api/`, `i18n/`, `theme.ts` (research §Start Gates)
Recurrence verdict: DOWN - colour pairs shipping below WCAG AA go down because a jest contrast test over the converted token values fails the mobile test step of `node scripts/check.mjs`, and every new pair is added to its table

Repository: the CoTraining worktree `C:/dev/af-wt/wp8-tokens-contrast` (branch `run/wp8-tokens-contrast`, research commit 50b18a6). Every path below is relative to it. The platform repository (`C:/dev/AgentFabrikken/AgentFabrikken`) is read only: its `delivery/cotraining/prototypes/duo/tokens.base.css` and `tokens.take.css` are the value source, read, never edited. Commands come from the worktree's `CLAUDE.md` (`npm ci`, `node scripts/check.mjs`).

Planner's own verification (2026-12-21, beyond research): `tag-ink` and `tag-paper` exist in `tokens.take.css` (contrast.md pairs them; research's token list missed them). `lens-muted` is defined in no CSS or HTML file of `prototypes/duo/` (grep). `lock-1`, `lock-2`, `lock-ink` are in `tokens.take.css` under "the lock screen is system chrome, drawn as a plain placeholder". The status tokens (`success-solid` and the rest) are single-valued, not `light-dark()`. `features/home/HomeScreen.tsx` uses `theme.color.ok` and `theme.color.error` as text on `theme.color.ground`, `onSolid` text on an `ink` background, and no test snapshots exist in `apps/mobile`.

## Overview

Add an app-local token module `apps/mobile/lib/tokens/` holding the Duo OKLCH colour source for light and dark plus spacing, radius, type and motion numbers, converted to sRGB at module load by an own OKLCH function, guarded by a WCAG AA contrast test over every named pair in both themes, and re-base `apps/mobile/lib/theme.ts` on it with its exports unchanged.

## Objectives

### User Requirements

- "OKLCH colour tokens for light and dark, spacing, radius and type scale transcribed from DESIGN-SYSTEM.md into one source in the repository (a package such as packages/tokens, or apps/mobile/lib/tokens if a package is not warranted: decide and record it)" — Source: task (STAGE-INPUT)
- "generated or typed values the mobile app consumes (React Native needs sRGB: convert OKLCH at build or module load with a small own function, no new dependency unless unavoidable)" — Source: task
- "a contrast test that checks every text/background pair DESIGN-SYSTEM.md names against WCAG AA (4.5:1 body, 3:1 large text and UI) in both themes" — Source: task; SPEC AC-8.2 "a test fails below the threshold"
- "Replace the stop-gap theme.ts values with the tokens, keeping its exports so screens do not change. Test first." — Source: task
- "Record unattended decisions in docs/DECISIONS.md under a heading `W2 decisions (slice wp8-tokens-contrast, 2026-12-21)`" — Source: task
- "`node scripts/check.mjs` exits 0 with the contrast test included; a negative control: change one named pair to a failing colour and show the contrast test fails, then restore." — Source: task, Verification
- Do not edit `services/`, `infra/`, `scripts/check.mjs`, `.github/`; touch root `package.json` and the lockfile only for a new workspace (preferred not). No camera, push, realtime, secrets, cloud or git remote (D6). — Source: task, File ownership and Bounds

### Derived Objectives

- Tokens live in `apps/mobile/lib/tokens/`, not `packages/tokens`, so the lockfile and workspaces stay untouched — Derived from: research §Selected Approach, Alternative A
- The converter is checked against the hex comments in `tokens.base.css` (for example `--neutral-1` #FAFAFA, `--brand-9` #7B5518) and against reference ratios in `contrast.md` — Derived from: research §External (Ottosson matrices not verified online; the in-source hex is the check)
- Out-of-gamut values are clipped by reducing chroma at constant lightness and hue, and the module exports the list of clipped tokens so the decision record can name them — Derived from: research §Open Decisions (Gamut)
- `apps/mobile/AGENTS.md` layout row names the new module — Derived from: CLAUDE.md non-negotiable 7 (docs ship with the code); research §Implementation impact

## Root Cause and Fix

N/A - new work: no defect; the stop-gap `theme.ts` is replaced as the W1a comment planned (`apps/mobile/lib/theme.ts:2`).

## Context

### Files this plan touches

- `apps/mobile/lib/tokens/oklch.ts` — add: `oklchToSrgb`, gamut clip, `toHex`, `toRgba`
- `apps/mobile/lib/tokens/oklch.test.ts` — add: converter tests against the CSS hex comments
- `apps/mobile/lib/tokens/contrast.ts` — add: WCAG 2.x `relativeLuminance`, `contrastRatio`
- `apps/mobile/lib/tokens/source.ts` — add: the typed OKLCH source (light and dark), space, radius, type, motion
- `apps/mobile/lib/tokens/index.ts` — add: derived `themes.light`, `themes.dark` (sRGB strings), scales re-exported, `clippedTokens`
- `apps/mobile/lib/tokens/tokens.contrast.test.ts` — add: the pair table and the AA assertions, both themes
- `apps/mobile/lib/tokens/tokens.test.ts` — add: scale values and theme shape tests
- `apps/mobile/lib/theme.test.ts` — add: theme.ts keeps its keys and maps to tokens
- `apps/mobile/lib/theme.ts` — modify: values from tokens, same export shape
- `apps/mobile/AGENTS.md` — modify: layout row for `lib/tokens/` and `lib/theme.ts`, Conventions line 69
- `docs/DECISIONS.md` — modify: new section before `## David's decisions`
- `apps/mobile/features/home/HomeScreen.tsx` — read-only (the only `theme` consumer; must not change)
- `apps/mobile/jest.config.js`, `apps/mobile/tsconfig.json`, `apps/mobile/eslint.config.js`, `scripts/check.mjs` — read-only (the test runs with no wiring)
- `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/prototypes/duo/tokens.base.css`, `tokens.take.css`, `contrast.md`; `delivery/cotraining/design/DESIGN-SYSTEM.md` — read-only value and pair source (platform repo)

### Standards to follow

- `CLAUDE.md` (worktree) — commands; `node scripts/check.mjs` is the slice's verification; no remote
- `AGENTS.md` (worktree root) and `apps/mobile/AGENTS.md` — no raw colour or size in a component; Expo packages only via `npx expo install` (none added here)
- `docs/DECISIONS.md` — numbered decisions under a dated `##` heading, "Taken unattended on the plan's recommendation; David may override any of them." opener (W1b section pattern)
- `apps/mobile/lib/api/config.ts` + `config.test.ts` — module beside its test; `as const` value objects (research §Conventions)
- `apps/mobile/tsconfig.json` strict; `eslint . --max-warnings 0`

### External dependencies

- None added. jest-expo, TypeScript and eslint-config-expo are already in `apps/mobile/package.json`. OKLab matrices: Björn Ottosson, https://bottosson.github.io/posts/oklab/ (research: not fetched, verified in this plan by the hex-comment tests instead).

## Adjacent Code

- `apps/mobile/features/home/HomeScreen.tsx:23,90-118` — reads `theme.color.{ink,inkSoft,ground,ok,error,onSolid}`, `theme.space.{s,m,l}`, `theme.font.{title,body,label}`, `theme.radius`. Does not change: `theme.ts` keeps every key and type (numbers stay numbers, colours stay strings).
- `apps/mobile/features/home/HomeScreen.test.tsx` — renders the screen; no snapshot and no colour assertion (grep), so new colour values do not break it. Does not change.
- `scripts/check.mjs:23` (`MOBILE`) — runs the mobile jest bin over every `*.test.ts(x)`; does not change.

## Simplest Version Considered

The smallest change: paste converted hex values into `theme.ts` and add a contrast test over those few colours. It fails the task: AC-8.2 and the task name OKLCH tokens in light and dark, and pasted hex cannot be audited against the source (research Alternative B). This plan adds an OKLCH source plus one small converter (about 60 lines) so sRGB is always derived, both themes, the scales, and the full pair table from `contrast.md`, because DESIGN-SYSTEM.md section 3 makes that table the contrast contract. It does not add a generator script, a `useTheme()` hook, a lint rule or a workspace package (Out of Scope).

## Implementation Checklist

### [ ] Phase 0: Install

<!-- parallelizable: false -->

- [ ] Step 0.1: Run `npm ci` at the worktree root (and `uv sync --project services/api`, because `check.mjs` runs the Python steps too)
  - Why: research §Codebase, the worktree has no `node_modules`; CLAUDE.md Commands
  - Success: `apps/mobile/node_modules/.bin/jest` or root `node_modules/.bin/jest` exists; `git status --short package-lock.json` prints nothing
  - Validation: `npm test -w @cotraining/mobile` runs the 3 existing suites green before any change (characterisation baseline; record the test count)

### [ ] Phase 1: Converter and contrast maths, test first

<!-- parallelizable: false -->

- [ ] Step 1.1: Write `apps/mobile/lib/tokens/oklch.test.ts` first, asserting against the module of Step 1.2:
  - `toHex(oklchToSrgb([L, C, h]))` equals the `tokens.base.css` comment for at least `--neutral-1` (98.5, 0.0006, 75) #FAFAFA, `--neutral-12` (22, 0.0043, 75) #1C1A18, `--brand-1` #FCFAF7, `--brand-9` (48, 0.09, 75) #7B5518, `--brand-12` #241808, each channel within 1 unit of 255;
  - `oklchToSrgb([100, 0, 0])` gives white and `[0, 0, 0]` black;
  - an out-of-gamut input (`[86, 0.16, 95]`, the light `--band`) returns channels all in [0, 1] with `clipped: true`; an in-gamut input returns `clipped: false`;
  - `toRgba` with alpha 0.5 returns `rgba(r, g, b, 0.5)`.
  - Why: research §Implementation impact (verify against hex comments), §Open Decisions (Gamut)
  - Success: the file exists and fails because `./oklch` does not exist yet
  - Validation: `npm test -w @cotraining/mobile -- lib/tokens/oklch` fails with a module-not-found error
- [ ] Step 1.2: Add `apps/mobile/lib/tokens/oklch.ts`: type `Oklch = readonly [lPercent: number, c: number, hDeg: number, alpha?: number]`; `oklchToSrgb(v): { r: number; g: number; b: number; alpha: number; clipped: boolean }` doing L/100, a = C·cos h, b = C·sin h, OKLab to LMS' (Ottosson inverse M2), cube, LMS to linear sRGB (Ottosson inverse M1), sRGB transfer encode (`x <= 0.0031308 ? 12.92x : 1.055x^(1/2.4) - 0.055`); when any linear channel is outside [-1e-6, 1+1e-6], binary-search chroma between 0 and C (at fixed L and h, 24 iterations) to the largest in-gamut value and set `clipped: true`; clamp to [0, 1] last. `toHex` rounds each channel `Math.round(x·255)` to `#rrggbb` lower case; `toRgba` for alpha below 1. No imports.
  - Why: task (own small function, no dependency); research §Selected Approach
  - Success: Step 1.1 tests pass
  - Validation: `npm test -w @cotraining/mobile -- lib/tokens/oklch`
- [ ] Step 1.3: Add `apps/mobile/lib/tokens/contrast.ts`: `relativeLuminance(hex)` (WCAG 2.x: channel/255, `c <= 0.04045 ? c/12.92 : ((c+0.055)/1.055)^2.4`, 0.2126/0.7152/0.0722) and `contrastRatio(a, b)` = (Lmax+0.05)/(Lmin+0.05). Add to `oklch.test.ts` (or a `contrast` describe in the same file): black on white is 21 (within 0.001), equal colours give 1, the ratio is symmetric.
  - Why: task (WCAG AA); DESIGN-SYSTEM.md:16 "contrast test runs on the generated values"
  - Success: those assertions pass
  - Validation: `npm test -w @cotraining/mobile -- lib/tokens/oklch`

### [ ] Phase 2: Token source and derived themes, test first

<!-- parallelizable: false -->

- [ ] Step 2.1: Write `apps/mobile/lib/tokens/tokens.test.ts` first: `space` is `{1:4, 2:8, 3:12, 4:16, 5:24, 6:32, 7:48, 8:64, 9:96, 10:128, 11:160}`; `radius` is `{ base: 6, sm: 3, key: 14, panel: 6, chip: 8, frame: 44 }`; `type.step0 === 16`, `type.stepMinus2 === 12`, `type.fsLabel === 13`, `type.fsSmall === 15`; `motion` is `{ micro: 125, base: 250, slow: 450, press: 70, release: 340 }`; `edge === 5`, `edgeSm === 3`, `hairline === 1`; `Object.keys(themes.light)` equals `Object.keys(themes.dark)`; every value of both themes matches `/^#[0-9a-f]{6}$|^rgba\(/`; `themes.light.lens === themes.dark.lens` (camera surface dark in both).
  - Why: task (spacing, radius, type scale); DESIGN-SYSTEM.md:16 (1 rem = 16 pt, motion as numbers); research §Implementation impact
  - Success: fails on the missing module
  - Validation: `npm test -w @cotraining/mobile -- lib/tokens/tokens.test`
- [ ] Step 2.2: Add `apps/mobile/lib/tokens/source.ts`, transcribed by hand from `tokens.base.css:38-63,69-108` and `tokens.take.css:4-93` with a header comment naming both files and the platform path. `colorSource` is `{ light: Record<TokenName, Oklch>, dark: Record<TokenName, Oklch> } as const`, with `TokenName` a string union in kebab case matching the CSS names. `var(--neutral-N)`/`var(--brand-N)` references are written as the resolved literal (hue 75); a single-valued CSS token is written into both themes with the same value. Tokens: `surface-page`, `surface-raised`, `surface-sunken`, `border-subtle`, `border-strong`, `text-primary`, `text-secondary`, `text-on-solid`, `action-solid`, `action-subtle`, `focus-ring`, the 8 status tokens, `ink`, `ink-soft`, `stage`, `stage-far`, `shell`, `board`, `band`, `band-edge`, `band-glow`, `on-band`, `you`, `you-edge`, `you-soft`, `on-you`, `partner`, `partner-soft`, `key-face`, `key-edge`, `key-ring`, `lens`, `lens-2`, `lens-ink`, `wall`, `floor`, `rescue`, `rescue-soft`, `paper`, `tag-paper`, `tag-ink`, `tag-line`, `live`, `live-soft`, `on-live`, and the alpha tokens `ground-shadow`, `contact`, `pool`. Not transcribed: primitives (private per `tokens.base.css:2`), derived `action-hover/press/ghost` and `focus-halo` (relative colour and color-mix; a later slice computes them), `rim`, `pact-band*` (aliases), `lock-*` (prototype system chrome). Scales: `space` (rem·16), `radius` (`--radius` 6, `--radius-sm` 3, `--r-key` 14, `--r-panel` 6, `--r-chip` 8, `--r-frame` 44), `edge` 5, `edgeSm` 3, `hairline` 1, `type` (`stepMinus2..step6` at the clamp minimum ·16 with `step0` = 16 from the take layer's override, `fsLabel` 13, `fsSmall` 15), `fonts` (`display: 'Bricolage Grotesque'`, `body: 'Hanken Grotesk'` as names only, nothing loaded), `motion` (ms numbers), `easing` (the cubic-bezier control points as 4-tuples for `ease-out`, `ease-spring`, `spring`, `spring-soft`).
  - Why: task (one source, light and dark, spacing, radius, type); research §Selected Approach; DESIGN-SYSTEM.md section 2 table
  - Success: `tsc --noEmit` passes; every colour of the CSS listed above appears once per theme
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 2.3: Add `apps/mobile/lib/tokens/index.ts`: derive `themes = { light, dark }` by mapping each `colorSource` entry through `oklchToSrgb` then `toHex` (alpha 1) or `toRgba`, typed `Readonly<Record<TokenName, string>>`; export `clippedTokens: readonly { theme: 'light' | 'dark'; token: TokenName }[]`; re-export the scales, `contrastRatio` and the `TokenName`/`ThemeName` types.
  - Why: task (values the app consumes, converted at module load); research §Open Decisions (record which tokens clip)
  - Success: Step 2.1 tests pass
  - Validation: `npm test -w @cotraining/mobile -- lib/tokens/tokens.test`

### [ ] Phase 3: Contrast test

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `apps/mobile/lib/tokens/tokens.contrast.test.ts` with a pair table `{ fg: TokenName; bg: TokenName; kind: 'text' | 'ui'; themes: ('light' | 'dark')[]; why: string }[]` (thresholds: text 4.5, ui 3; no pair is marked large text, so 3:1 applies only to `ui`). Both themes unless noted:
  - from `contrast.md` table 1: ink/surface-page, ink-soft/surface-page, ink-soft/stage, ink/stage-far, on-band/band, on-you/you, partner/surface-page, partner/partner-soft, tag-ink/tag-paper, lens-ink/lens, ink/key-face (contrast.md's "ink on surface-raised key"), band-edge/surface-page (ui), key-ring/surface-page (ui);
  - from `contrast.md` round 4: on-live/live, ink/live-soft, live/surface-page (ui), ink/rescue-soft, ink/band-glow, ink/you-soft, ink/partner-soft, ink/stage, ink/border-subtle, live/lens (ui, dark only, as contrast.md names it), lens-ink/lens-2;
  - DESIGN-SYSTEM.md section 2 "one on-colour per solid" and the `theme.ts` consumers: text-on-solid/action-solid, text-on-solid/ink (the HomeScreen button), text-primary/surface-page, text-secondary/surface-page;
  - status as `theme.ts` uses it (light only, because `theme.ts` exports the light theme and the CSS gives status no dark value): success-solid/surface-page, danger-solid/surface-page.
  
  One `it.each` per theme asserts `contrastRatio(themes[t][fg], themes[t][bg]) >= threshold`, with the pair, theme and ratio in the test name. Guards: every `fg`/`bg` is a key of `themes.light` (fails on a typo); the table has no duplicate (fg, bg, theme). Cross-check: for ink/surface-page light (14.03), ink/surface-page dark (16.01), lens-ink/lens (17.72), on-live/live light (5.90) and key-ring/surface-page dark (3.57) the computed ratio is within 0.1 of `contrast.md`.
  - Why: task (contrast test, both themes); SPEC AC-8.2; DESIGN-SYSTEM.md:41 ("new token pairs are added to the test"); research §Open Decisions (pair list)
  - Success: every pair passes. If a pair fails, do not relax the threshold or change a source value: stop, record the failing pair and ratio in the changes log and DECISIONS, and hand back (Phase 6, Step 6.3). If a cross-check misses by more than 0.1, check the transcription and the matrices first; a clipped token in a cross-check pair is the only accepted cause, recorded.
  - Validation: `npm test -w @cotraining/mobile -- lib/tokens/tokens.contrast`

### [ ] Phase 4: Re-base theme.ts, test first

<!-- parallelizable: false -->

- [ ] Step 4.1: Write `apps/mobile/lib/theme.test.ts` first: `theme.color` has exactly the keys `ink, inkSoft, ground, ok, error, onSolid`; `theme.space` exactly `s, m, l`; `theme.font` exactly `title, body, label`; `typeof theme.radius === 'number'`; and the mapping `color.ink === themes.light.ink`, `inkSoft === themes.light['ink-soft']`, `ground === themes.light['surface-page']`, `ok === themes.light['success-solid']`, `error === themes.light['danger-solid']`, `onSolid === themes.light['text-on-solid']`, `space` = `{ s: space[2], m: space[4], l: space[5] }` (8/16/24, unchanged), `font` = `{ title: type.step4, body: type.step0, label: type.fsSmall }`, `radius === radius.chip` (8, unchanged); and that `theme.themes` and `theme.tokens` are not required (the shape stays as is).
  - Why: task ("keeping its exports so screens do not change", "Test first"); research §Implementation impact
  - Success: fails on the current hard-coded values
  - Validation: `npm test -w @cotraining/mobile -- lib/theme.test`
- [ ] Step 4.2: Rewrite `apps/mobile/lib/theme.ts` to import from `./tokens` and build the same `theme` object `as const`-compatible (keep `export const theme`), values per Step 4.1; replace the stop-gap comment with one naming `lib/tokens/` as the source and the light theme as the exported one until a `useTheme()` slice. No new export is needed; do not edit `HomeScreen.tsx`.
  - Why: task; research §Implementation impact
  - Success: Step 4.1 tests and `features/home/HomeScreen.test.tsx` pass; `git diff --stat -- apps/mobile/features` is empty
  - Validation: `npm test -w @cotraining/mobile`

### [ ] Phase 5: Docs

<!-- parallelizable: false -->

- [ ] Step 5.1: Update `apps/mobile/AGENTS.md`: a layout row `lib/tokens/` ("OKLCH token source (`source.ts`), converter (`oklch.ts`), derived light and dark sRGB themes and scales (`index.ts`), the contrast test; new text/background pairs go into `tokens.contrast.test.ts`"), the `lib/theme.ts` row ("the shell's named values, now mapped from `lib/tokens` light theme"), and Conventions line 69 to "use `lib/theme.ts` or `lib/tokens`".
  - Why: CLAUDE.md non-negotiable 7; research §Implementation impact
  - Success: the rows exist
  - Validation: (manual verification) read the diff
- [ ] Step 5.2: Add `## W2 decisions (slice \`wp8-tokens-contrast\`, 2026-12-21)` to `docs/DECISIONS.md` directly before `## David's decisions`, opener as W1b, numbered: (1) location `apps/mobile/lib/tokens/`, no workspace, lockfile untouched, lift to `packages/tokens` at a second consumer; (2) typed OKLCH source transcribed from the platform CSS, sRGB derived at module load, no generator or CI diff because the CSS lives in the platform repo (deviation from DESIGN-SYSTEM.md:16, recorded under Spec inconsistencies as well); (3) own converter (Ottosson OKLab), checked against the CSS hex comments; (4) gamut: chroma reduction at constant L and h, with the clipped tokens listed from `clippedTokens`; (5) the pair table and its sources; `lens-muted` left out (defined in no prototype CSS), `lock-*` left out (prototype system chrome, not app UI), dark status pairs not tested (status has no dark value; flag to David for the `useTheme()` slice); (6) type at the clamp minimum (RN has no vw), `step-0` 16 pt from the take layer, dynamic type scales it; (7) `theme.ts` maps to the light theme, so the shell's colours shift from the stop-gap to the Duo palette (ink #2b2a28 to the converted `ink`, and so on) and `font.title` goes from 28 to `step-4` (about 26.1), `font.body` 17 to 16; (8) the derived states and `focus-halo` are not computed yet. Add one bullet under `## Spec inconsistencies and their resolution` for item 2.
  - Why: task (decisions heading); research §Open Decisions
  - Success: the heading text matches the task's exactly (with the slug in backticks as the W1b heading does) and sits before `## David's decisions`
  - Validation: `grep -n "^## W2 decisions" docs/DECISIONS.md`

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Run project-wide validation
  - Commands: `npm run lint -w @cotraining/mobile`, `npm run typecheck -w @cotraining/mobile`, `npm test -w @cotraining/mobile`, then `node scripts/check.mjs` (exit 0); `node scripts/secret-scan.mjs` is part of it. `git status --short package.json package-lock.json services infra scripts .github` prints nothing.
- [ ] Step 6.2: Negative control. Copy `apps/mobile/lib/tokens/source.ts` to the session scratchpad; change the light `ink-soft` to `[75, 0.014, 70]` (a named text pair, ink-soft on surface-page, about 2:1); run `npm test -w @cotraining/mobile -- lib/tokens/tokens.contrast` and record that it fails naming `ink-soft` on `surface-page` (light) and `ink-soft` on `stage` (light); copy the saved file back (the file is untracked, so `git checkout --` cannot restore it), confirm `cmp` with the saved copy exits 0, and rerun to green. Record the failing output lines in the changes log.
- [ ] Step 6.3: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 6.4: For anything beyond minor (a named pair failing AA, a cross-check off by more than 0.1 not explained by clipping, `check.mjs` red on a step this slice does not touch such as a missing Bicep CLI): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The converter reproduces the CSS hex comments within 1/255 per channel — Command: `npm test -w @cotraining/mobile -- lib/tokens/oklch` — Traces to: research §Implementation impact
- Every named pair passes AA in both themes (light only for the two status pairs, dark only for live/lens) — Command: `npm test -w @cotraining/mobile -- lib/tokens/tokens.contrast` — Traces to: task; AC-8.2
- `theme.ts` keeps its keys and maps to tokens; HomeScreen test still passes — Command: `npm test -w @cotraining/mobile` — Traces to: task ("keeping its exports")
- The whole chain passes — Command: `node scripts/check.mjs` exits 0 — Traces to: task Verification
- No forbidden path or lockfile changed — Command: `git -C C:/dev/af-wt/wp8-tokens-contrast status --short package.json package-lock.json services infra scripts .github` prints nothing — Traces to: task File ownership
- Negative control fails then restores — Command: Step 6.2 sequence — Traces to: task Verification

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The transcribed OKLCH values match `tokens.base.css` and `tokens.take.css` value for value — How to verify: open `source.ts` beside the two CSS files and compare each token (the cross-checks catch only five pairs) — Traces to: task (transcribed from DESIGN-SYSTEM.md's source)
- The home screen looks right in the Duo palette — How to verify: David runs the dev build and looks at the home route (no device run in this slice) — Traces to: task ("screens do not change" in code; the colours do change by design)

## Testing

Characterisation first: Step 0.1 records the existing mobile suites green on the untouched tree; `HomeScreen.test.tsx` is the characterisation of the only consumer and must stay green after Step 4.2. Each module is test first (Steps 1.1, 2.1, 4.1 fail before their code exists). Suites: `oklch.test.ts` (converter, contrast maths), `tokens.test.ts` (scales, theme shape), `tokens.contrast.test.ts` (AA pairs, typo guard, reference cross-checks), `theme.test.ts` (export shape and mapping), all run by the existing mobile jest step of `scripts/check.mjs`. Negative control: Step 6.2 makes one named pair fail and shows the test red, then restores byte for byte.

Why it was not caught: N/A - new work, no defect to catch.

## Falsifiable Verification

- The converter is correct. Fails when: `oklch.test.ts` reports a channel of `--neutral-1`, `--neutral-12`, `--brand-1`, `--brand-9` or `--brand-12` more than 1/255 from its CSS hex comment.
- The contrast test actually gates. Fails when: in Step 6.2 the test stays green with light `ink-soft` at L 75%.
- Every named pair passes in both themes. Fails when: `tokens.contrast.test.ts` prints a failing `it.each` row naming a pair, theme and ratio below its threshold.
- The ratios match the design's own computation. Fails when: a cross-check differs from `contrast.md` by more than 0.1.
- Screens did not change. Fails when: `git diff --stat -- apps/mobile/features` is non-empty, or `HomeScreen.test.tsx` fails.
- No dependency or lockfile change. Fails when: `git status --short package-lock.json package.json apps/mobile/package.json` prints a line.

## Bug Class and Guard

N/A - new work, not a bug fix; the contrast test is the feature's own guard (AC-8.2), not a recurrence guard.

## Risks

- Ottosson matrices transcribed wrongly — Mitigation: the hex-comment tests in Step 1.1 and the contrast.md cross-checks in Step 3.1 catch any matrix or transfer-function error.
- Gamut clipping differs from the browser method the prototype ratios came from (`band` light is likely out of gamut) — Mitigation: AA is asserted on our clipped values, which are what RN renders; the cross-check pairs avoid `band`; clipped tokens are listed in DECISIONS.
- A named pair fails AA after conversion — Mitigation: Step 3.1 forbids relaxing the threshold or retuning the palette; Implement stops and hands back for David (Step 6.4).
- `node scripts/check.mjs` fails on a step outside this slice (`infra/verify.mjs` needs a Bicep CLI; Python steps need `uv sync`) — Mitigation: Step 0.1 runs `uv sync`; a red unrelated step is recorded and handed back, not worked around.
- Hand transcription drift from the platform CSS — Mitigation: the manual criterion; the source header names both CSS files; lifting to a generator is recorded as later work.
- CRLF in any source-text test — Mitigation: no test here parses source text; none needs folding.

## Open Decisions (resolve before implementing)

None blocking. Decided unattended on research's recommendations and recorded in DECISIONS by Step 5.2; David may override:

- Tokens location — Recommended: `apps/mobile/lib/tokens/` (no workspace, lockfile untouched). Impact if deferred: none; moving to `packages/tokens` later is a move.
- Pairs left out — Recommended: leave out `lens-muted` (no token defined), `lock-*` (prototype system chrome) and dark status pairs (status has no dark value), each recorded. Impact if deferred: a dark status use without a tested pair; the `useTheme()` slice must add it.
- theme.ts font mapping — Recommended: title `step-4` (26.1), body `step-0` (16), label `fs-small` (15). Impact if deferred: none; sizes move by 1 to 2 pt.

## Out of Scope

- `useTheme()` hook, dark mode switching in screens, the lint rule against raw values — Reason: later WP8 slices (`wp8-shared-components`, DESIGN-SYSTEM.md:16)
- A CSS-to-TS generator script and a CI drift diff — Reason: the CSS lives in the platform repository and there is no CI run here (research Alternative A)
- Font bundling (`ttf` files, `expo-font`) — Reason: licence check at WP0 (DESIGN-SYSTEM.md:35)
- Derived states `action-hover`, `action-press`, `action-ghost`, `focus-halo`, and `rim` — Reason: relative colour and color-mix; no consumer yet
- `packages/tokens`, root `package.json`, `package-lock.json` — Reason: task preference to keep the lockfile untouched
- `services/`, `infra/`, `scripts/check.mjs`, `.github/` and the platform repository — Reason: task file ownership
- Camera, push, realtime, secrets, cloud, git remote — Reason: D6 bounds
