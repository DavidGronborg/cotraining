<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp2-event-store-roles | agent: implement:wp8-tokens-contrast -->
# Changes: wp8-tokens-contrast (OKLCH tokens, sRGB conversion, WCAG AA contrast test)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp8-tokens-contrast-plan.md`
**Implementation date:** 2026-12-21
**Cadence:** run-to-handoff (unattended, wf-wave; STAGE-INPUT autonomy `pause` governs the gates, not phase pauses)

Repository: the CoTraining worktree `C:/dev/af-wt/wp8-tokens-contrast` (branch `run/wp8-tokens-contrast`, base 50b18a6). Commands come from this repository's `CLAUDE.md`. The platform repository was read only. The rpi-implement skill text was read from the platform (`.claude/skills/rpi-implement/SKILL.md`, header v1.0.4 fc18a1a671ed, equal to `SKILLS.lock.json`). The work was done in this agent's own context; no subagent was used (the role holds no Agent tool).

## Summary

Added an app-local token module `apps/mobile/lib/tokens/`: a typed OKLCH source for light and dark (55 colour tokens each) plus space, radius, edges, type, fonts, motion and easing, transcribed from the platform's Duo CSS (`tokens.base.css`, `tokens.take.css`); an own OKLCH-to-sRGB converter (Ottosson OKLab, chroma-reduction gamut clip) that derives both themes at module load; WCAG 2.x contrast maths; and a jest contrast test over 30 named pairs (58 theme rows) at AA, with a typo guard, a duplicate guard and five cross-checks against `contrast.md`. Every pair passes. `apps/mobile/lib/theme.ts` now maps its unchanged keys to the light tokens; no screen changed. `apps/mobile/AGENTS.md` and `docs/DECISIONS.md` (section `W2 decisions (slice wp8-tokens-contrast, 2026-12-21)`) record the module and eight unattended decisions. No dependency, no lockfile change, no workspace.

## Changes

### Added

- `apps/mobile/lib/tokens/oklch.ts` — `Oklch` type, `oklchToSrgb` (OKLab matrices, sRGB encode, bisection chroma clip with `clipped` flag), `toHex`, `toRgba`; no imports
- `apps/mobile/lib/tokens/contrast.ts` — `relativeLuminance`, `contrastRatio` (WCAG 2.x)
- `apps/mobile/lib/tokens/source.ts` — `tokenNames`, `TokenName`, `ThemeName`, `colorSource` (light, dark), `space`, `radius`, `edge`, `edgeSm`, `hairline`, `type`, `fonts`, `motion`, `easing`
- `apps/mobile/lib/tokens/index.ts` — `themes` (frozen sRGB light and dark), `clippedTokens`, re-exports of the scales, contrast maths and types
- `apps/mobile/lib/tokens/oklch.test.ts` — converter against five CSS hex comments, white/black, gamut clip, alpha, hex/rgba output, contrast maths (21, 1, symmetry)
- `apps/mobile/lib/tokens/tokens.test.ts` — scale values, theme key parity, value format, lens dark in both themes
- `apps/mobile/lib/tokens/tokens.contrast.test.ts` — the pair table and AA assertions per theme, guards, contrast.md cross-checks
- `apps/mobile/lib/theme.test.ts` — `theme` export shape and its mapping to the tokens

### Modified

- `apps/mobile/lib/theme.ts` — values from `lib/tokens` (light theme), same keys and `as const`; stop-gap comment replaced
- `apps/mobile/AGENTS.md` — layout row for `lib/tokens/`, `lib/theme.ts` row, the no-raw-values convention names `lib/tokens`
- `docs/DECISIONS.md` — `## W2 decisions (slice \`wp8-tokens-contrast\`, 2026-12-21)` before `## David's decisions` (8 decisions); one bullet under `## Spec inconsistencies and their resolution`

### Removed

- None.

## Validation

### Phase 0: Install

- `npm ci` — pass (exit 0); `uv sync --project services/api` — pass (exit 0); `git status --short package-lock.json package.json` — empty
- Characterisation baseline before the new tests ran: `npm test -w @cotraining/mobile -- --testPathIgnorePatterns lib/tokens` — pass, 6 suites, 79 tests (the plan expected 3 suites; the tree has 6, all green)

### Phase 1: Converter and contrast maths

- Red first: with `oklch.ts`, `contrast.ts`, `source.ts`, `index.ts` set aside, `npm test -w @cotraining/mobile -- lib/tokens` — fail as intended: `Cannot find module './contrast' from 'lib/tokens/oklch.test.ts'`, `Cannot find module './index' from 'lib/tokens/tokens.test.ts'` (the modules had been written before the install finished; they were moved out to observe the red run, then back)
- First green run: 1 fail — the plan's out-of-gamut example, light `band` `oklch(86% 0.16 95)`, is inside sRGB (`clipped: false`, #f2cf3b). Replaced by `[90, 0.3, 140]` (see Additional or Deviating Changes)
- `npm test -w @cotraining/mobile -- lib/tokens/oklch` — pass; every hex comment reproduced within 1/255

### Phase 2: Token source and derived themes

- `npm test -w @cotraining/mobile -- lib/tokens/tokens.test` — pass (red run above: module not found)
- `npm run typecheck -w @cotraining/mobile` — pass

### Phase 3: Contrast test

- `npm test -w @cotraining/mobile -- lib/tokens/tokens.contrast` — pass, 65 tests: 3 guards, 30 light rows, 28 dark rows, 5 cross-checks
- Computed ratios (light / dark), contrast.md in brackets: ink on page 14.01 [14.03] / 16.00 [16.01]; ink-soft on page 7.48 / 9.16; on-band on band 10.82 / 10.14; on-you on you 6.90 / 7.74; partner on page 6.09 / 9.17; tag-ink on tag-paper 14.11 / 14.11; lens-ink on lens 17.72 [17.72] / 17.72; band-edge vs page (UI) 3.27 / 4.53; key-ring vs page (UI) 3.80 / 3.58 [3.57]; on-live on live 5.90 [5.90] / 6.73; live vs lens (UI, dark) 6.89; text-on-solid on action-solid 6.48 / 7.79; text-on-solid on ink 14.24 / 15.78; text-secondary on page 8.13 / 7.95; success-solid on page (light) 5.91; danger-solid on page (light) 6.82. Lowest text pair: partner on partner-soft light 5.45. All cross-checks within 0.1

### Phase 4: theme.ts

- Red first: `npm test -w @cotraining/mobile -- lib/theme.test` — 2 failed, 1 passed (shape held, mapping failed on the stop-gap values)
- `npm test -w @cotraining/mobile` — pass, 10 suites, 170 tests (HomeScreen test included)
- `git diff --stat -- apps/mobile/features` — empty

### Phase 5: Docs

- `grep -n "^## W2 decisions" docs/DECISIONS.md` — line 94, before `## David's decisions`

### Phase 6: Project-wide validation

- `npm run lint -w @cotraining/mobile` — pass (0 warnings)
- `npm run typecheck -w @cotraining/mobile` — pass
- `npm test -w @cotraining/mobile` — pass, 10 suites, 170 tests
- `node scripts/check.mjs` — exit 0, `check: all 14 steps ok (--fast)` (secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest 133 passed, scan, contracts, mobile lint, mobile typecheck, mobile test 170 passed)
- `git status --short package.json package-lock.json apps/mobile/package.json services infra scripts .github` — empty
- No CR byte in any new or edited file (LF, per `.gitattributes`)
- Negative control (Step 6.2): `source.ts` saved to the session scratchpad; light `ink-soft` set to `[75, 0.014, 70]`; `npx jest --ci lib/tokens/tokens.contrast` exited 1 with exactly:
  - `failed WCAG AA, light theme | ink-soft on surface-page (text, ink-soft on page) 2.13:1`
  - `failed WCAG AA, light theme | ink-soft on stage (text, ink-soft on stage) 2.01:1`
  - `failed 2 of 65`
  
  The saved copy was copied back, `cmp` against it exited 0, and `npx jest --ci lib/tokens` reran green (88 passed).

### Manual verification (pending human)

- The transcribed OKLCH values match `tokens.base.css` and `tokens.take.css` value for value — How to verify: open `apps/mobile/lib/tokens/source.ts` beside the two CSS files and compare each token (the five hex checks and five ratio cross-checks cover only part of it) — Status: **pending human verification**
- The home screen looks right in the Duo palette — How to verify: David runs the dev build and looks at the home route — Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci`, `uv sync`; baseline 6 suites / 79 tests green; lockfile clean |
| Step 1.1 | `[x]` | `lib/tokens/oklch.test.ts`; out-of-gamut example changed (see Additional or Deviating Changes) |
| Step 1.2 | `[x]` | `lib/tokens/oklch.ts` |
| Step 1.3 | `[x]` | `lib/tokens/contrast.ts`, its tests in `oklch.test.ts` |
| Step 2.1 | `[x]` | `lib/tokens/tokens.test.ts` |
| Step 2.2 | `[x]` | `lib/tokens/source.ts` |
| Step 2.3 | `[x]` | `lib/tokens/index.ts` |
| Step 3.1 | `[x]` | `lib/tokens/tokens.contrast.test.ts`; all pairs pass, cross-checks within 0.1 |
| Step 4.1 | `[x]` | `lib/theme.test.ts`, red before 4.2 |
| Step 4.2 | `[x]` | `lib/theme.ts`; features unchanged |
| Step 5.1 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 5.2 | `[x]` | `docs/DECISIONS.md` W2 section and the Spec inconsistencies bullet |
| Step 6.1 | `[x]` | `node scripts/check.mjs` exit 0 |
| Step 6.2 | `[x]` | negative control red on the two named pairs, restored, `cmp` 0 |
| Step 6.3 | `[x]` | nothing minor to fix |
| Step 6.4 | `[x]` | nothing beyond minor arose |

## Additional or Deviating Changes

- Out-of-gamut test input changed from `[86, 0.16, 95]` (light `band`) to `[90, 0.3, 140]`.
  - Reason: light `band` is inside sRGB (converts unclipped to #f2cf3b); the plan said it was "likely" out of gamut. The test's intent, that an out-of-gamut input is clipped into [0, 1] and flagged, is unchanged. The tokens that do clip (19 theme/token entries, none in a cross-check pair) are listed in DECISIONS W2 item 4.
  - Trace: Step 1.1
- Test-first order in Phase 1 and 2: the four modules were written while `npm ci` ran, before the tests could run; the red run was then observed by moving the modules out of the tree (module-not-found), and they were moved back unchanged.
  - Reason: the install was the bottleneck; the red evidence is the same.
  - Trace: Steps 1.1, 2.1
- `tokens.contrast.test.ts` adds a guard the plan did not list: every paired value is opaque (`#rrggbb`), because `relativeLuminance` takes no alpha and the shadow tokens are `rgba()`.
  - Reason: an alpha token in a pair would throw, not measure.
  - Trace: Step 3.1
- `theme.test.ts` asserts the top-level keys of `theme` are exactly `color, font, radius, space` instead of a "not required" check on `themes`/`tokens`.
  - Reason: the plan's wording asks that the shape stays as is; an exact key list states that directly.
  - Trace: Step 4.1
- `apps/mobile/AGENTS.md` conventions line also says a token value changes in `source.ts` together with the platform CSS, never as a hex in code.
  - Reason: decision 2 makes the hand transcription the drift risk; the rule tells the next agent where to edit.
  - Trace: Step 5.1
- The secret scan in `check.mjs` covers tracked and staged files; the new files are untracked (the main session owns commits), so the scan did not read them. They hold no credential-like value (colour numbers and token names only).
  - Reason: this stage never stages or commits.
  - Trace: Step 6.1

## Blockers

None.

## Release Summary

11 files: 8 added (`apps/mobile/lib/tokens/` six files, `apps/mobile/lib/theme.test.ts`, this log), 3 modified (`apps/mobile/lib/theme.ts`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`). No dependency, lockfile, workspace, service, infra, script or CI change; nothing pushed, deployed or run against a cloud. The shell's colours and two font sizes change visibly (DECISIONS W2 item 7); David sees it on the next dev build. Open for the `useTheme()` slice (flagged in DECISIONS W2 item 5): status tokens have no dark value and fail AA on a dark page, so status must get dark values or stay off dark surfaces before dark mode switches on. Review should rerun `node scripts/check.mjs` after the slice is staged so the secret scan reads the new files.
