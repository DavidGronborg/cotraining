<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: plan:wp8-shared-components -->
# Implementation Plan: wp8-shared-components (W3, shared mobile components, synthetic only)

**Research:** `.rpi-tracking/research/2026-12-21/wp8-shared-components-research.md`
**Date:** 2026-12-21
**Task kind:** change - adds shared presentational components, a synthetic live-session store and copy to the existing mobile shell (STAGE-INPUT `taskKind`, research Start Gates)
Recurrence verdict: DOWN - the class "a screen or modal renders during a live session without the camera-live indicator" goes down because a route test enumerates every file under `app/` and a static guard refuses any bare `Modal` or modal presentation, so a future route or sheet that bypasses the indicator fails the chain instead of reaching a device

Repository: worktree `C:/dev/af-wt/wp8-shared-components` of `C:/dev/cotraining`, branch `run/wp8-shared-components`, research commit `4440ada24763377be1ebf872aafde8188deaa174`. Every path below is relative to that worktree. The build, test and lint commands come from the worktree's `CLAUDE.md` and `apps/mobile/AGENTS.md`, not the platform's. Unattended run: the assumptions taken in place of a human are listed under Open Decisions, each with its recommendation, and this run acts on each recommendation.

## Overview

Build the camera-live indicator (AC-4.11) fed by a synthetic Zustand live-session store and mounted once in the root layout, with a route-level test and a modal guard, plus the presentational pact band, cast and nav chrome, all from `lib/tokens`, with da and en copy, and no camera, API, push or realtime code.

## Objectives

### User Requirements

- "the camera-live indicator per AC-4.11 (visible on every screen from live until the session ends while foregrounded, not hideable, not covered by modals, accessible label in da and en, a distinct state while a capture happens)" — Source: STAGE-INPUT task; `delivery/cotraining/SPEC.md:165`
- "with a route-level test that fails if any route renders without it while a session is live" — Source: STAGE-INPUT task; AC-4.11
- "its state comes from a store fed by synthetic state, with no camera code at all" — Source: STAGE-INPUT task; D6
- "The pact band, the cast (member avatars as initials or token shapes, no photos), and the nav chrome (tab bar and headers) per UX-SPEC and DESIGN-SYSTEM, built from the tokens, with da and en copy" — Source: STAGE-INPUT task
- "Components only; no API calls." — Source: STAGE-INPUT task
- "File ownership: apps/mobile only (components, the live-state store, i18n strings, tests, apps/mobile/AGENTS.md), plus a new `W3 decisions (slice wp8-shared-components, 2026-12-21)` section in docs/DECISIONS.md. Do not touch the root package.json or lockfile unless a dependency is essential" — Source: STAGE-INPUT task
- "Do not add expo-camera, expo-notifications or any permission (D6)." — Source: STAGE-INPUT task
- "Verification: `node scripts/check.mjs` exits 0 with this slice's files staged (mobile lint, typecheck, tests); the route-level indicator test fails when the indicator is removed from the root layout (negative control, then restore); contrast holds with the tokens." — Source: STAGE-INPUT task
- "build it in parallel so we finish faster" — Source: the user request relayed by the workflow harness; served by marking Phases 2 to 5 parallelizable with disjoint files and no shared verification artefact

### Derived Objectives

- Four indicator states from UX-SPEC 7 (live, ready, capturing, off), never colour alone, accessible name fixed and the state announced politely — Derived from: research §Selected Approach; UX-SPEC 7, 12
- The route test must not live under `app/` (expo-router turns every file there into a route) — Derived from: `apps/mobile/AGENTS.md` Conventions ("Route files under `app/` only re-export screens")
- Five pact-band states as props, each with its own shape and words, with a reduced-motion branch — Derived from: AC-6.7 (`SPEC.md:193`), UX-SPEC 10, 12
- No new dependency (no `react-native-svg`): marks drawn from `View`s — Derived from: research §Evidence (`apps/mobile/package.json` deps), task bound on the lockfile
- `lib/theme.ts` stays unchanged; components read `themes.light` from `lib/tokens` directly — Derived from: `lib/theme.test.ts` pins the exact key set of `theme.color`, and `lib/theme.ts:2-3` says "new code may read lib/tokens directly" (deviation from the research's "extend `lib/theme.ts`", recorded under Open Decisions)
- Every new text/background pair in the contrast test — Derived from: `apps/mobile/AGENTS.md` layout table; `lib/tokens/tokens.contrast.test.ts:1-4`

## Root Cause and Fix

N/A - change: no defect is fixed; the slice adds components that do not exist yet (`apps/mobile/components/` is absent, research Start Gates).

## Context

### Files this plan touches

New (add):

- `apps/mobile/lib/live/live-store.ts` — add: the Zustand live-session store (synthetic setters only)
- `apps/mobile/lib/live/live-store.test.ts` — add
- `apps/mobile/components/metrics.ts` — add: named sizes not on the `space` scale (44 pt target, pill reserve), each cited
- `apps/mobile/components/useReducedMotion.ts` — add: hook over `AccessibilityInfo.isReduceMotionEnabled` and its change event
- `apps/mobile/components/LensMark.tsx` — add: the product's drawn lens mark (ring plus dot, `View`s only), filled and steady variants
- `apps/mobile/components/CameraLivePill.tsx` — add
- `apps/mobile/components/CameraLivePill.test.tsx` — add: states, labels in da and en, null when idle
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — add: the route-level test (every route file under `app/`, real root layout)
- `apps/mobile/components/LiveAwareModal.tsx` — add: the only allowed wrapper of `react-native` `Modal`, renders the pill inside
- `apps/mobile/components/LiveAwareModal.test.tsx` — add
- `apps/mobile/components/modal-guard.test.ts` — add: static guard over `app/`, `features/`, `components/`
- `apps/mobile/components/PactBand.tsx` — add: `PactBand` and `StreakChip`
- `apps/mobile/components/PactBand.test.tsx` — add
- `apps/mobile/components/MemberAvatar.tsx` — add
- `apps/mobile/components/Cast.tsx` — add
- `apps/mobile/components/Cast.test.tsx` — add: covers `MemberAvatar` and `Cast`
- `apps/mobile/components/ScreenHeader.tsx` — add
- `apps/mobile/components/TabBar.tsx` — add
- `apps/mobile/components/nav.test.tsx` — add: covers `ScreenHeader` and `TabBar`

Modified:

- `apps/mobile/app/_layout.tsx` — modify: one import and one `<CameraLivePill />` after `<Stack />` (lines 1-17)
- `apps/mobile/lib/i18n/da.ts` — modify: new `camera`, `pact`, `cast`, `nav` groups
- `apps/mobile/lib/i18n/en.ts` — modify: the same groups (typed `typeof da`)
- `apps/mobile/lib/tokens/tokens.contrast.test.ts` — modify: new pairs only, appended to `pairs` (lines 15-49)
- `apps/mobile/AGENTS.md` — modify: layout table rows for `components/` and `lib/live/`, a boundary line, conventions for the pill and modals
- `docs/DECISIONS.md` — modify: append the section `W3 decisions (slice wp8-shared-components, 2026-12-21)`

Read-only references:

- `apps/mobile/lib/i18n/locale-store.ts` (store pattern), `apps/mobile/features/home/HomeScreen.tsx:93-119` (StyleSheet from tokens), `apps/mobile/features/home/HomeScreen.test.tsx:8-17,30-44` (mocks of `lib/api/health` and `lib/api/config`, awaited render, locale reset), `apps/mobile/lib/i18n/catalogues.test.ts`, `apps/mobile/lib/tokens/source.ts`, `apps/mobile/lib/tokens/index.ts`, `apps/mobile/lib/theme.ts`, `apps/mobile/lib/theme.test.ts`, `scripts/check.mjs`
- Platform, read only: `delivery/cotraining/SPEC.md:165,193,216`, `design/UX-SPEC.md` sections 4, 7, 10, 11, 12, `design/DESIGN-SYSTEM.md` sections 2-4, `design/PATTERNS.md` 12, `DESIGN-DIRECTION.md`

Not touched: root `package.json`, `package-lock.json`, `apps/mobile/package.json`, `apps/mobile/app.config.ts`, `apps/mobile/lib/theme.ts`, `apps/mobile/features/**`, `apps/mobile/app/index.tsx`, everything outside `apps/mobile/` except `docs/DECISIONS.md`.

### Standards to follow

- `CLAUDE.md` (worktree) Rules — no secrets, synthetic names only (`user-synthetic-a`, `pact-demo-1`), D6 bounds, AC-X12 stop list
- `apps/mobile/AGENTS.md` Conventions — every string in da and en; route files only re-export; no raw colour or size in a component; no URL in a component; no typed routes
- `apps/mobile/AGENTS.md` Boundaries — no camera, upload, push or realtime code; no permission in `app.config.ts`
- UX-SPEC 11 copy rules — sentence case; banned words (Submit, Apply, Next, Proceed, Finish, Yes, OK, Try again, Dismiss, Click here, …); "camera" and "snap", never "capture", "media" or "content" in user copy; no emoji; numbers interpolated, never literal in copy
- UX-SPEC 12 accessibility floor — 44 by 44 pt targets, header and tab roles, polite live regions, reduced motion, colour never the only signal
- Worktree `CLAUDE.md` / platform memory — a test that reads source text folds `\r\n` to `\n` first

### External dependencies

- None added. Uses the installed `expo-router ~58.1.1` (`expo-router/testing-library` `renderRouter`, `screen`, `act`; `renderRouter` is async and takes a directory path or mock context), `react-native-safe-area-context ~5.11.1`, `zustand ^5.1.0`, `react-i18next`, `@testing-library/react-native ^14.1.1`, `jest-expo ~58.0.17` (all in `apps/mobile/package.json`).

## Adjacent Code

- `apps/mobile/app/_layout.tsx:9-17` — the root layout renders the providers and `Stack`; it changes by one line so the pill sits after `Stack` inside the providers. `StatusBar` and `QueryClientProvider` stay.
- `apps/mobile/app/index.tsx:1-2` — the only route; unchanged. The route test renders it through the real layout and must mock `lib/api/health` and `lib/api/config` as `HomeScreen.test.tsx:8-17` does, so no network call happens.
- `apps/mobile/lib/theme.ts` and `lib/theme.test.ts` — the shell's named values; unchanged, because the test pins the key set. New components import `themes`, `space`, `radius`, `type`, `motion` from `lib/tokens` directly (the module comment permits it).
- `apps/mobile/lib/i18n/catalogues.test.ts:5-30` — compares leaf key sets and non-empty leaves of da and en; unchanged, it covers the new groups automatically.
- `apps/mobile/lib/i18n/locale-store.ts` — the existing Zustand store; the live store mirrors its shape and is independent of it.
- `apps/mobile/features/home/HomeScreen.tsx` — unchanged; it gets no header or tab bar in this slice (Alternative C rejected in research).

## Simplest Version Considered

The smallest change that meets AC-4.11 is a store, a pill with four states, one line in `_layout.tsx` and a route test over the one existing route. The task also names the pact band, cast and nav chrome, so those are in. This plan adds two things beyond that minimum: (1) the route test enumerates `app/` from the file system instead of naming `/`, so a route added by W4-W7 is covered without editing the test; (2) `LiveAwareModal` plus a static guard, because "not covered by modals" cannot be proven for a native modal by a root-tree sibling (research §Selected Approach, Modals) and the guard is the only in-repo check that a future sheet does not bypass the pill. It drops one thing from the research preview: extending `lib/theme.ts`, which would break `lib/theme.test.ts` for no gain.

## Implementation Checklist

### [ ] Phase 0: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 0.1: Install the workspaces in the fresh worktree with `npm ci` at the worktree root
  - Why: research §Evidence ("this worktree has no `node_modules`"); `CLAUDE.md` Commands
  - Success: `apps/mobile/node_modules` or root `node_modules` exists; `git status --short` shows no change to `package.json` or `package-lock.json`
  - Validation: `npm ci && git -C . status --short package.json package-lock.json apps/mobile/package.json` (empty output)
- [ ] Step 0.2: Record the baseline: `npm test -w @cotraining/mobile` and `npm run typecheck -w @cotraining/mobile` pass before any edit
  - Why: characterisation before change (platform CLAUDE.md non-negotiable 2); separates environment failures from slice failures
  - Success: both exit 0; test counts recorded in the changes log
  - Validation: `npm test -w @cotraining/mobile; npm run typecheck -w @cotraining/mobile`

### [ ] Phase 1: Shared foundations (store, copy, metrics, contrast pairs)

<!-- parallelizable: false -->

Phases 2 to 5 all read these files, so they land first and serially.

- [ ] Step 1.1: Add `apps/mobile/lib/live/live-store.ts`: `useLiveStore = create<LiveState>(...)` with `status: 'idle' | 'live'`, `indicator: 'live' | 'ready' | 'capturing' | 'off'`, and setters `startLive()` (status `live`, indicator `live`), `setIndicator(state)` (no-op unless `live`), `endLive()` (status `idle`, indicator `live`), `reset()`; export the `IndicatorState` and `LiveStatus` types. A header comment says it holds synthetic state only until the capture slice and the server feed it; no `expo-camera`, no `AppState`, no timers, no network import
  - Why: user requirement (store fed by synthetic state, no camera code); research §Selected Approach (Store); PATTERNS 12 names Zustand for the live-session store; pattern `lib/i18n/locale-store.ts:1-19`
  - Success: the module imports only `zustand`; `setIndicator('capturing')` while idle leaves the indicator unchanged
  - Validation: `npm test -w @cotraining/mobile -- lib/live`
- [ ] Step 1.2: Add `apps/mobile/lib/live/live-store.test.ts`: initial state idle; start, set each of the four indicator states, end; `setIndicator` ignored while idle; `reset()` in `afterEach`; plus a source-text assertion (CRLF folded) that the file contains none of `expo-camera`, `AppState`, `setTimeout`, `setInterval`, `fetch(`
  - Why: user requirement ("no camera code at all"); research §Selected Approach
  - Success: test passes
  - Validation: `npm test -w @cotraining/mobile -- lib/live`
- [ ] Step 1.3: Add to `apps/mobile/lib/i18n/da.ts` and `en.ts` four groups (draft copy; Danish native read open, UX-SPEC assumption 7):
  - `camera.name`: da "Kamera live. Dine snaps bliver taget." / en "Camera live. Your snaps are being taken." (UX-SPEC 7 accessible name)
  - `camera.state.live` "Kamera live" / "Camera live"; `camera.state.ready` "Kamera klar" / "Camera ready"; `camera.state.capturing` "Snap nu" / "Snap now"; `camera.state.off` "Kamera slukket" / "Camera off"
  - `pact.state.building` "Båndet holder" / "Band holding"; `pact.state.at_risk` "I fare" / "At risk"; `pact.state.rescued` "Reddet" / "Rescued"; `pact.state.lost` "Ingens skyld" / "Nobody's fault"; `pact.state.milestone` "Milepæl" / "Milestone"
  - `pact.weeks_one` `"{{count}} uge"` / `"{{count}} week"`; `pact.weeks_other` `"{{count}} uger"` / `"{{count}} weeks"`; `pact.hoursLeft_one` `"{{count}} time tilbage"` / `"{{count}} hour left"`; `pact.hoursLeft_other` `"{{count}} timer tilbage"` / `"{{count}} hours left"`
  - `cast.you` "Dig" / "You"; `cast.partner` `"{{name}}, din partner"` / `"{{name}}, your partner"`; `cast.label` "Jer to" / "You two"
  - `nav.back` "Tilbage" / "Back"; `nav.tabs` "Hovedmenu" / "Main menu"
  - Why: user requirement (da and en copy); UX-SPEC 7, 10, 11 (the capturing state says "Snap now", not "Capturing", because UX-SPEC 11 forbids "capture" in user copy — Open Decision 5); `apps/mobile/AGENTS.md` Conventions
  - Success: `en` still typed `typeof da`; `catalogues.test.ts` passes; no banned word from UX-SPEC 11 in either catalogue; every number is an interpolation
  - Validation: `npm test -w @cotraining/mobile -- lib/i18n && npm run typecheck -w @cotraining/mobile`
- [ ] Step 1.4: Add `apps/mobile/components/metrics.ts`: `MIN_TARGET = 44` (UX-SPEC 12, accessibility floor, not on the `space` scale), `AVATAR = { sm: space[6], md: space[7] }` (32 and 48 pt from `lib/tokens` `space`, inside DESIGN-SYSTEM 3's 32 to 56 pt range), `PILL_RESERVE` = the pill's height (`MIN_TARGET`, so `ScreenHeader` can reserve it), `Z_PILL` = the top z-order value; each with a one-line source comment
  - Why: `apps/mobile/AGENTS.md` ("No raw colour or size in a component"); research §Selected Approach (nav chrome reserves the pill's height)
  - Success: no component file in Phases 2 to 5 holds a numeric size literal other than `0`, `1` (hairline factors) or a `StyleSheet.hairlineWidth`
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 1.5: Add `apps/mobile/components/useReducedMotion.ts`: a hook returning a boolean from `AccessibilityInfo.isReduceMotionEnabled()` and the `reduceMotionChanged` event, removing the listener on unmount
  - Why: UX-SPEC 12 (pulse becomes a steady ring); AC-8.9 reduced-motion version (`SPEC.md:216`); PATTERNS 12
  - Success: typechecks; used by Phases 2 and 3; tested there by mocking `AccessibilityInfo`
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 1.6: Append the new pairs to `pairs` in `apps/mobile/lib/tokens/tokens.contrast.test.ts` (comment `// W3 shared components`): `ink-soft` on `surface-sunken` (text, BOTH, "lost streak chip, camera off pill"), `text-primary` on `surface-raised` (text, BOTH, "tab bar and header labels"), `text-secondary` on `surface-raised` (text, BOTH, "inactive tab label"), `ink` on `surface-raised` (text, BOTH, "active tab marker and label"). If a pair fails AA in a theme, do not lower a threshold and do not add a light-only exemption: pick the passing token for that use from the existing table (`ink` on `surface-page`) and record the swap in the decisions section
  - Why: user requirement ("contrast holds with the tokens"); `tokens.contrast.test.ts:1-4` ("A new token pair is added here"); research §Selected Approach (Contrast)
  - Success: the contrast test passes with every pair the components use present in the table
  - Validation: `npm test -w @cotraining/mobile -- lib/tokens`

### [ ] Phase 2: Camera-live indicator, layout mount, route test and modal guard

<!-- parallelizable: true -->

Files: `components/LensMark.tsx`, `components/CameraLivePill.tsx`, `components/CameraLivePill.test.tsx`, `components/CameraLivePill.routes.test.tsx`, `components/LiveAwareModal.tsx`, `components/LiveAwareModal.test.tsx`, `components/modal-guard.test.ts`, `app/_layout.tsx`. Disjoint from Phases 3 to 5.

- [ ] Step 2.1: Add `apps/mobile/components/LensMark.tsx`: the product's lens mark drawn from two `View`s (a ring with `borderWidth` from `edgeSm` or `hairline` in `lib/tokens`, and a centre dot), props `{ filled: boolean; color: string }`, `accessible={false}`, no lucide icon, no emoji, no image
  - Why: UX-SPEC 7 redundancy (lens icon), UX-SPEC 11 (product's own drawn marks; no emoji); no SVG dependency (task bound)
  - Success: renders without a dependency beyond `react-native`
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 2.2: Add `apps/mobile/components/CameraLivePill.tsx`: a component that takes no props (`function CameraLivePill(): ReactElement | null`, no `style`, `hidden`, `onPress` or dismiss prop). Reads `useLiveStore`; returns `null` unless `status === 'live'`. Renders an absolutely positioned `View` at top left, offset by `useSafeAreaInsets().top` and `.left`, `zIndex` and `elevation` from `Z_PILL`, `pointerEvents="none"`, min height `PILL_RESERVE`. Content: `LensMark` plus the state words `t('camera.state.<indicator>')`. Colours per state, from `themes.light`: `live` and `capturing` use `live` ground with `on-live` text; `capturing` adds the filled `LensMark` and a ring around the pill (`on-live` border); `ready` uses `live-soft` ground with `ink` text; `off` uses `surface-sunken` ground with `ink-soft` text and the lens mark struck (a diagonal `View`). Accessibility: `accessible`, `accessibilityRole="text"`, `accessibilityLabel={t('camera.name')}`, `accessibilityValue={{ text: t('camera.state.<indicator>') }}`, `accessibilityLiveRegion="polite"`, `testID="camera-live-pill"`, never `accessibilityElementsHidden` or `importantForAccessibility="no-hide-descendants"`. Under reduced motion the capturing ring is steady; without it, the slice still ships the steady ring (no animation is added in this slice) and the code carries the branch point as a `reducedMotion` read so the motion slice adds the pulse in one place
  - Why: user requirement (AC-4.11: not hideable, accessible label da/en, distinct capturing state); research §Selected Approach (CameraLivePill); UX-SPEC 7 (position, states, redundancy, accessible name, polite announcement), UX-SPEC 12; colours from pairs already in the contrast test (`on-live`/`live`, `ink`/`live-soft`) or added in Step 1.6
  - Success: renders null when idle; renders with the da label by default and the en label after `useLocaleStore.getState().setLocale('en')`; the four states give four distinct `accessibilityValue.text` values and capturing has the filled mark
  - Validation: `npm test -w @cotraining/mobile -- components/CameraLivePill.test`
- [ ] Step 2.3: Add `apps/mobile/components/CameraLivePill.test.tsx`, wrapping renders in `SafeAreaProvider` with `initialMetrics` (synthetic insets) and resetting the store and locale in `afterEach` as `HomeScreen.test.tsx:30-44` does: (a) idle renders nothing (`queryByTestId` null); (b) after `startLive()` the pill is found by label "Kamera live. Dine snaps bliver taget." with value "Kamera live"; (c) in en by "Camera live. Your snaps are being taken."; (d) each of `ready`, `capturing`, `off` gives its own value text, and capturing's differs from live's; (e) `endLive()` removes it; (f) the rendered pill has `pointerEvents` `none` and is not hidden from accessibility (`isHiddenFromAccessibility` false); (g) with `AccessibilityInfo.isReduceMotionEnabled` mocked to resolve `true`, capturing still renders its distinct state
  - Why: user requirement (accessible label in both languages, distinct capturing state, not hideable); UX-SPEC 7
  - Success: all cases pass
  - Validation: `npm test -w @cotraining/mobile -- components/CameraLivePill.test`
- [ ] Step 2.4: Mount the pill in `apps/mobile/app/_layout.tsx`: `import { CameraLivePill } from '../components/CameraLivePill';` and `<CameraLivePill />` as the last child inside `QueryClientProvider`, after `<Stack ... />`. Wrap the providers' children in `SafeAreaProvider` from `react-native-safe-area-context` only if `useSafeAreaInsets` throws without it in the route test (expo-router's root already provides one; check first, keep the diff to the minimum that passes)
  - Why: PATTERNS 12 and UX-SPEC 4 ("rendered once by the root layout … above every route and modal"); research §Selected Approach (Root layout); `app/_layout.tsx:9-17`
  - Success: `git diff apps/mobile/app/_layout.tsx` shows the import and one JSX line (plus at most the provider wrap); the app has one mount of the pill
  - Validation: `git -C C:/dev/af-wt/wp8-shared-components diff --stat apps/mobile/app/_layout.tsx`
- [ ] Step 2.5: Add `apps/mobile/components/CameraLivePill.routes.test.tsx` (not under `app/`, which would make it a route). Mock `../lib/api/health` and `../lib/api/config` exactly as `features/home/HomeScreen.test.tsx:8-17` does. Enumerate route files with `fs` from `path.join(__dirname, '..', 'app')`, recursively: every `.tsx`/`.ts` file except `_layout.*`, `+*` files and `*.test.*`; map each to a URL path (strip extension; `index` to its parent path; drop `(group)` segments; replace `[param]` with `synthetic-1` and `[...rest]` with `synthetic-1`). Assert the enumeration finds at least one route (`/`). For each route: `useLiveStore.getState().startLive()`, `await renderRouter(path.join(__dirname, '..', 'app'), { initialUrl: route })`, assert `screen.getByLabelText` of the da name is present; switch the locale to en and assert the en name; cleanup and reset. A second test with the store idle asserts the pill is absent on every route. A third test sets `capturing` and asserts the capturing value on every route
  - Why: user requirement (route-level test that fails if any route renders without it while live); AC-4.11; research §Selected Approach (Route-level test); `renderRouter` signature in `expo-router/build/testing-library/index.d.ts` (async, directory or mock context, `initialUrl`)
  - Success: passes with the pill mounted; enumerates `/` today; a new route file under `app/` is covered without editing the test
  - Validation: `npm test -w @cotraining/mobile -- components/CameraLivePill.routes`
- [ ] Step 2.6: Add `apps/mobile/components/LiveAwareModal.tsx`: the one wrapper around `react-native` `Modal`, props `ModalProps` minus nothing, rendering `children` and then `<CameraLivePill />` inside the modal's content, so the pill paints inside every in-app modal while live. Its header comment says it is the only allowed `Modal` import and why (a native modal is presented above the root tree; the device test of AC-4.11 is the arbiter)
  - Why: user requirement ("not covered by modals"); research §Selected Approach (Modals); DESIGN-SYSTEM 4 `Sheet` row ("the pill stays above it")
  - Success: a visible `LiveAwareModal` with a live session contains the pill
  - Validation: `npm test -w @cotraining/mobile -- components/LiveAwareModal`
- [ ] Step 2.7: Add `apps/mobile/components/LiveAwareModal.test.tsx`: visible plus live shows the pill by its da label inside the modal; visible plus idle does not; children render
  - Why: as Step 2.6
  - Success: passes
  - Validation: `npm test -w @cotraining/mobile -- components/LiveAwareModal`
- [ ] Step 2.8: Add `apps/mobile/components/modal-guard.test.ts`: read every `.ts`/`.tsx` file under `app/`, `features/`, `components/` (skip `*.test.*`), fold `\r\n` to `\n`, and fail naming the file when (a) a file other than `components/LiveAwareModal.tsx` imports `Modal` from `react-native` (an import specifier list containing `Modal`), or (b) any file sets `presentation: 'modal'`, `'formSheet'`, `'transparentModal'`, `'containedModal'` or `'fullScreenModal'`. Include an in-test self-check: the matcher flags a synthetic source string `import { Modal } from 'react-native';` and a synthetic `presentation: 'formSheet'`, so a broken regex cannot pass silently
  - Why: research §Selected Approach (Modals, import guard); the Recurrence verdict's mechanism; platform memory "Verify the verification step"
  - Success: passes on the tree; the self-check proves the matcher fires
  - Validation: `npm test -w @cotraining/mobile -- components/modal-guard`

### [ ] Phase 3: Pact band and streak chip

<!-- parallelizable: true -->

Files: `components/PactBand.tsx`, `components/PactBand.test.tsx`. Disjoint from Phases 2, 4, 5.

- [ ] Step 3.1: Add `apps/mobile/components/PactBand.tsx` exporting `StreakState = 'building' | 'at_risk' | 'rescued' | 'lost' | 'milestone'`, `StreakChip({ state, weeks, hoursLeft? })` and `PactBand({ state, weeks, hoursLeft? })` (the band object with the chip). Each state differs by shape and words, not colour alone (UX-SPEC 10): building = `band-glow` chip ground, `band` band, `ink` text; at_risk = dimmed band (`band` at reduced opacity from a named constant), a ring (`rescue` border) and `t('pact.hoursLeft', { count: hoursLeft })` on `rescue-soft`; rescued = band with a small repair mark (two crossed `View`s) on `band-glow`; lost = `surface-sunken` ground, `ink-soft` text, a strike line across the band, "Nobody's fault"; milestone = solid `band` chip, `on-band` text, a halo ring (`band-edge`). Weeks via `t('pact.weeks', { count: weeks })`. `accessibilityRole="text"`, `accessibilityLabel` = state words plus weeks (plus hours left when at risk). No flame, no daily count, no emoji. Reduced motion: no animation ships in this slice; `useReducedMotion` is read at the point the milestone halo would animate, so the later animation has its still branch in place. `hoursLeft` is required in the type when `state === 'at_risk'` (discriminated union)
  - Why: user requirement (pact band per UX-SPEC and DESIGN-SYSTEM, from the tokens); AC-6.7 states as props (`SPEC.md:193`; DESIGN-SYSTEM 4); UX-SPEC 10, 11, 12; AC-8.9 reduced motion; pairs `ink`/`band-glow`, `ink`/`rescue-soft`, `on-band`/`band`, `band-edge` boundary are in the contrast table, `ink-soft`/`surface-sunken` added in Step 1.6
  - Success: five states render five distinct labels and shapes; no colour or size literal in the file
  - Validation: `npm test -w @cotraining/mobile -- components/PactBand`
- [ ] Step 3.2: Add `apps/mobile/components/PactBand.test.tsx`: one case per state in da, asserting the label words and (for at_risk) the interpolated hours; plural forms for 1 and 3 weeks in da and en; lost shows "Ingens skyld"/"Nobody's fault"; each state's rendered tree carries its distinguishing `testID` mark (`pact-ring`, `pact-repair`, `pact-strike`, `pact-halo`) so the non-colour signal is asserted; no `Image` in the tree
  - Why: AC-6.7 (a test per state), UX-SPEC 12 (colour never the only signal)
  - Success: passes
  - Validation: `npm test -w @cotraining/mobile -- components/PactBand`

### [ ] Phase 4: Cast (member avatars)

<!-- parallelizable: true -->

Files: `components/MemberAvatar.tsx`, `components/Cast.tsx`, `components/Cast.test.tsx`. Disjoint from Phases 2, 3, 5.

- [ ] Step 4.1: Add `apps/mobile/components/MemberAvatar.tsx`: props `{ name: string; role: 'you' | 'partner'; size?: 'sm' | 'md' }`. Initials from the name (first letter of up to two words, upper case; a name with no letter gives the first character). `you` is a circle (`radius` full) with `you` ground and `on-you` initials and a `you-edge` ring; `partner` is a rounded square (`radius.chip`) with `partner-soft` ground and `partner` initials and a `partner` ring, so shape differs as well as colour. Sizes from `AVATAR`. `accessibilityLabel`: `t('cast.you')` for you, `t('cast.partner', { name })` for partner. No `Image`, no `source`, no URL prop
  - Why: user requirement (avatars as initials or token shapes, no photos); research §Selected Approach (Cast); DESIGN-SYSTEM 3; pairs `on-you`/`you`, `partner`/`partner-soft` already in the contrast table
  - Success: renders initials only; the type has no image prop
  - Validation: `npm test -w @cotraining/mobile -- components/Cast`
- [ ] Step 4.2: Add `apps/mobile/components/Cast.tsx`: props `{ you: { name: string }; partner: { name: string }; size? }`, renders the two `MemberAvatar`s side by side, each paired with its name in `ink` on the page (DESIGN-SYSTEM 2 "always paired with a name"), group `accessibilityLabel` `t('cast.label')`
  - Why: user requirement (the cast); DESIGN-SYSTEM 2, 3
  - Success: renders both members with names
  - Validation: `npm test -w @cotraining/mobile -- components/Cast`
- [ ] Step 4.3: Add `apps/mobile/components/Cast.test.tsx` with synthetic names (`user-synthetic-a`, `user-synthetic-b`, and "Jonas"/"Mette" as UX-SPEC's synthetic demo names): initials; you and partner labels in da and en; shapes differ (borderRadius of you differs from partner); no `Image` element in the tree (`UNSAFE_queryAllByType(Image)` empty)
  - Why: user requirement (no photos); CLAUDE.md synthetic data rule
  - Success: passes
  - Validation: `npm test -w @cotraining/mobile -- components/Cast`

### [ ] Phase 5: Nav chrome (header and tab bar)

<!-- parallelizable: true -->

Files: `components/ScreenHeader.tsx`, `components/TabBar.tsx`, `components/nav.test.tsx`. Disjoint from Phases 2, 3, 4.

- [ ] Step 5.1: Add `apps/mobile/components/ScreenHeader.tsx`: props `{ title: string; onBack?: () => void; trailing?: ReactNode }`. Top padding = safe-area top plus `PILL_RESERVE`, so the pill keeps the top-left spot above the header (UX-SPEC 4, 7). Title `Text` with `accessibilityRole="header"` in `text-primary` at `type` step from `lib/tokens`, on `surface-page`. Back control only when `onBack` is given: `Pressable` of at least `MIN_TARGET` by `MIN_TARGET`, `accessibilityRole="button"`, `accessibilityLabel={t('nav.back')}`, drawn chevron from `View`s (no icon library, no emoji)
  - Why: user requirement (headers per UX-SPEC and DESIGN-SYSTEM, from the tokens); UX-SPEC 12 (header role, 44 pt targets, back has an accessible label); research §Selected Approach (Nav chrome); Open Decision 1
  - Success: renders title as a header; back calls `onBack`; no back control without `onBack`
  - Validation: `npm test -w @cotraining/mobile -- components/nav`
- [ ] Step 5.2: Add `apps/mobile/components/TabBar.tsx`: props `{ items: readonly { key: string; label: string }[]; activeKey: string; onSelect: (key: string) => void }` (labels arrive translated from the screens' slices). Container `accessibilityRole="tablist"`, `accessibilityLabel={t('nav.tabs')}`, `surface-raised` ground with a `border-subtle` top hairline, bottom padding = safe-area bottom. Each item a `Pressable` with `accessibilityRole="tab"`, `accessibilityState={{ selected }}`, min `MIN_TARGET` height and width; active = `ink` label plus a filled marker bar under it (shape, not colour alone), inactive = `text-secondary` label and no marker
  - Why: user requirement (tab bar); UX-SPEC 12 (tab roles, targets, colour never the only signal); research Open Decisions (a) data-driven tab bar; pairs added in Step 1.6
  - Success: renders items; pressing one calls `onSelect(key)`; exactly one item selected
  - Validation: `npm test -w @cotraining/mobile -- components/nav`
- [ ] Step 5.3: Add `apps/mobile/components/nav.test.tsx` (wrapped in `SafeAreaProvider` with synthetic `initialMetrics`): header role and title; back label in da ("Tilbage") and en ("Back") and press calls `onBack`; no back without `onBack`; tab bar has role tablist with the da/en label, each tab role tab, the active one `selected: true` with the `tab-marker` testID and the others without it; press calls `onSelect`; header and tab targets have min height at least `MIN_TARGET`
  - Why: as Steps 5.1, 5.2
  - Success: passes
  - Validation: `npm test -w @cotraining/mobile -- components/nav`

### [ ] Phase 6: Documentation and decisions

<!-- parallelizable: false -->

- [ ] Step 6.1: Update `apps/mobile/AGENTS.md`: layout table rows for `components/` (the shared presentational components: `CameraLivePill`, `LiveAwareModal`, `PactBand`/`StreakChip`, `MemberAvatar`, `Cast`, `ScreenHeader`, `TabBar`, `LensMark`, `metrics.ts`, `useReducedMotion.ts`) and `lib/live/` (the live-session store, synthetic until the capture slice); Boundaries: `lib/live` holds no camera, AppState or network code; Conventions: the pill is mounted only in `app/_layout.tsx` and inside `LiveAwareModal`, never per screen; `Modal` from `react-native` is imported only by `LiveAwareModal` and no route uses a modal `presentation` (guarded by `components/modal-guard.test.ts`); route-level tests live in `components/`, never in `app/`; components read colours from `lib/tokens` `themes.light` until `useTheme()` lands; update the Overview's one-line description of what exists
  - Why: user requirement (file ownership names `apps/mobile/AGENTS.md`); platform non-negotiable 7 (docs ship with the code)
  - Success: every new file and rule is named; no stale statement remains ("one home route" stays true)
  - Validation: `(manual verification)` — read the diff
- [ ] Step 6.2: Append to `docs/DECISIONS.md` the section `## W3 decisions (slice wp8-shared-components, 2026-12-21)`, in the format of the W2 sections (`docs/DECISIONS.md:123-135`): opening line "Taken unattended on the plan's recommendation; David may override any of them. Synthetic only; no camera, push, realtime or API code, no permission, no dependency, no cloud call (D6)." and numbered items for Open Decisions 1 to 6 below as taken, plus: the contrast pairs added (or any swap made in Step 1.6), the avatar sizes chosen (32 and 48 pt), "while foregrounded" read as "the indicator is part of the in-app tree", and the device check of the pill against native modals and sheets handed to the AC-4.11 device test
  - Why: user requirement (the named section); research Open Decisions
  - Success: section present once, with the exact heading text
  - Validation: `grep -c "^## W3 decisions (slice wp8-shared-components, 2026-12-21)" docs/DECISIONS.md` prints `1`

### [ ] Phase 7: Validation

<!-- parallelizable: false -->

- [ ] Step 7.1: Run the mobile checks: `npm run lint -w @cotraining/mobile`, `npm run typecheck -w @cotraining/mobile`, `npm test -w @cotraining/mobile`
  - Success: all exit 0; test count above the Step 0.2 baseline
- [ ] Step 7.2: Bound checks: `git -C C:/dev/af-wt/wp8-shared-components status --short` lists only the files under "Files this plan touches" (plus the tracking directory); `git diff --quiet -- package.json package-lock.json apps/mobile/package.json apps/mobile/app.config.ts` exits 0; `grep -rniE "expo-camera|expo-notifications|expo-image-picker|expo-media-library|permission" apps/mobile/components apps/mobile/lib/live` finds nothing
  - Success: as stated
- [ ] Step 7.3: Stage the slice's files (`git -C C:/dev/af-wt/wp8-shared-components add apps/mobile docs/DECISIONS.md`) — staging only, no commit, as the task's verification requires — and run `node scripts/check.mjs` from the worktree root
  - Success: exits 0 (secret scan over the staged diff, mobile lint, typecheck, test, and the Python and infra steps unchanged). If a step outside `apps/mobile` fails for an environment reason (for example no Bicep CLI for `infra/verify.mjs`), record the step and its output, show it fails identically on the Step 0 tree, and hand it to Review rather than change anything outside the slice
- [ ] Step 7.4: Negative control, after Step 7.3 so the index holds the slice's `_layout.tsx`: delete the `<CameraLivePill />` line from `apps/mobile/app/_layout.tsx` (leave the import; if lint then fails on the unused import, delete it too), run `npm test -w @cotraining/mobile -- components/CameraLivePill.routes`, confirm it fails on route `/` with the indicator missing, then restore with `git -C C:/dev/af-wt/wp8-shared-components checkout -- apps/mobile/app/_layout.tsx` (restores from the index, which holds the slice's version; never a copy from a temp directory) and confirm `git -C C:/dev/af-wt/wp8-shared-components diff --quiet -- apps/mobile/app/_layout.tsx` exits 0 and `grep -c "<CameraLivePill />" apps/mobile/app/_layout.tsx` prints `1`; rerun the route test green. Record the failing output in the changes log
  - Success: red with the line removed, green restored, the file equal to the staged version
- [ ] Step 7.5: Fix minor issues inline (lint, formatting, obvious type errors), then rerun Step 7.1 and Step 7.3
- [ ] Step 7.6: For anything beyond minor (the route test cannot render the real layout, a contrast pair fails in both themes with no passing alternative, a dependency turns out essential): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- Full verification passes with the slice's files staged — Command: `node scripts/check.mjs` — Traces to: user requirement (Verification)
- Mobile lint, typecheck and tests pass — Command: `npm run lint -w @cotraining/mobile && npm run typecheck -w @cotraining/mobile && npm test -w @cotraining/mobile` — Traces to: user requirement (Verification)
- The route-level test passes with the pill mounted and covers every route file under `app/` — Command: `npm test -w @cotraining/mobile -- components/CameraLivePill.routes` — Traces to: AC-4.11; user requirement
- The route-level test fails when `<CameraLivePill />` is removed from `app/_layout.tsx`, and the file is restored from the index — Command: Step 7.4 sequence — Traces to: user requirement (negative control)
- Contrast holds for every pair the components use, both themes where stated — Command: `npm test -w @cotraining/mobile -- lib/tokens` — Traces to: user requirement ("contrast holds with the tokens")
- da and en catalogues have equal key sets — Command: `npm test -w @cotraining/mobile -- lib/i18n` — Traces to: AGENTS.md Conventions
- No bare `Modal` or modal presentation outside the wrapper — Command: `npm test -w @cotraining/mobile -- components/modal-guard` — Traces to: AC-4.11 "not covered by modals"
- No camera, push or permission code, no dependency change — Command: Step 7.2 commands — Traces to: D6; task bounds

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The pill paints above a native modal, form sheet and `Stack` modal presentation on iOS and Android, and returns after the app is foregrounded — How to verify: the AC-4.11 device test on a development build (W4-W7 or WP10 `e2e/`) — Traces to: AC-4.11 ("a device test checks it on both platforms"); research Potential Next Research
- The Danish copy reads natively — How to verify: a native Danish reader reviews `camera`, `pact`, `cast`, `nav` in `lib/i18n/da.ts` — Traces to: UX-SPEC 11, assumption 7
- The components match the prototypes' look (pill, band states, avatars, tab bar) — How to verify: compare a development build screen against `delivery/cotraining/prototypes/` — Traces to: task ("prototypes/ for the look")

## Testing

Characterisation first: Step 0.2 runs the existing mobile suite and typecheck on the untouched tree (home screen, catalogues, theme, tokens, app config); those tests stay unchanged and must still pass, so the home screen's behaviour and the theme's key set are preserved. New tests sit beside the code (`components/*.test.tsx`, `lib/live/live-store.test.ts`), use `@testing-library/react-native` with awaited renders, reset the live store and the locale in `afterEach`, and use synthetic names only. The route-level test renders the real `app/` directory through `renderRouter`, so the real root layout is under test, with `lib/api/health` and `lib/api/config` mocked (no network). Negative controls: Step 7.4 (remove the pill from the layout: the route test goes red); the modal guard's self-check (a synthetic bare `Modal` import and a `formSheet` presentation are flagged); the live store's source assertion (forbidden imports absent). Each negative control's red output goes in the changes log, and Step 7.4's restore is verified by `git diff --quiet` and a `grep -c`, because a restore that silently no-ops is the failure to catch.

Why it was not caught: N/A - change, no defect; the indicator does not exist yet

## Falsifiable Verification

- Every route renders the indicator while a session is live. Fails when: `npm test -w @cotraining/mobile -- components/CameraLivePill.routes` reports a route whose `getByLabelText("Kamera live. Dine snaps bliver taget.")` (or the en name) finds no element, or the enumeration finds zero routes
- The route test actually depends on the root-layout mount. Fails when: with `<CameraLivePill />` removed from `app/_layout.tsx` the route test still passes (Step 7.4)
- The indicator is absent when no session is live. Fails when: the idle case of the route test or `CameraLivePill.test.tsx` finds `testID="camera-live-pill"`
- Capturing is a distinct, announced state. Fails when: `CameraLivePill.test.tsx` finds the same `accessibilityValue.text` for `live` and `capturing`, or no filled lens mark in capturing
- The indicator cannot be hidden by a caller. Fails when: `npm run typecheck -w @cotraining/mobile` accepts a prop on `<CameraLivePill />` (a `// @ts-expect-error` line in `CameraLivePill.test.tsx` passing a `hidden` prop would then error as unused), or the pill is reported hidden from accessibility
- No modal can bypass the indicator in the repo's code. Fails when: `components/modal-guard.test.ts` passes while a file other than `LiveAwareModal.tsx` imports `Modal` from `react-native`, or its self-check does not flag the synthetic bare import
- The store holds no camera, timer or network code. Fails when: `grep -nE "expo-camera|AppState|setTimeout|setInterval|fetch\(" apps/mobile/lib/live/live-store.ts` prints a line
- Contrast holds. Fails when: `npm test -w @cotraining/mobile -- lib/tokens` reports a pair below 4.5:1 (text) or 3:1 (ui)
- Every new string exists in both languages. Fails when: `catalogues.test.ts` reports a key in one catalogue only, or `tsc` reports `en` not assignable to `typeof da`
- No photo in the cast. Fails when: `Cast.test.tsx` finds an `Image` element, or `MemberAvatar`'s props accept a `source` or URL
- The slice stays in its bounds. Fails when: `git diff --name-only` lists `package.json`, `package-lock.json`, `apps/mobile/package.json`, `apps/mobile/app.config.ts`, or any path outside `apps/mobile/` other than `docs/DECISIONS.md`

## Bug Class and Guard

N/A - change: no defect class is fixed. The modal guard and the enumerating route test are acceptance tests of AC-4.11, not a recurrence guard for a past fix.

## Risks

- `renderRouter` with the real `app/` directory fails under jest-expo 58 (require-context ponyfill, safe-area provider, Query provider) — Mitigation: try the directory path first; if it fails, pass a mock context built with `getMockContext`/`MockContextConfig` that maps `_layout` and `index` to the real modules required from `app/`, still enumerated from the file system; if neither works, stop at Step 7.6 rather than test a copy of the layout
- `useSafeAreaInsets` throws in a test or the router tree without a `SafeAreaProvider` — Mitigation: tests wrap in `SafeAreaProvider` with synthetic `initialMetrics`; the layout gets a provider only if Step 2.4's check shows it is missing
- A native modal or sheet covers the root-tree pill on a device — Mitigation: `LiveAwareModal` renders the pill inside modals; the guard forbids bare modals and modal presentations; the device test of AC-4.11 is recorded as the arbiter (Open Decision 2)
- A new contrast pair fails AA in the dark theme — Mitigation: use an existing passing pair for that use (Step 1.6), never lower a threshold, record the swap
- `node scripts/check.mjs` fails on a non-mobile step for an environment reason (Bicep CLI, uv, Docker not needed for `--fast`) — Mitigation: Step 7.3 records it and compares with the Step 0 tree; nothing outside the slice is edited
- Parallel phases collide — Mitigation: Phases 2 to 5 edit disjoint files and rewrite no shared snapshot, fixture or lockfile; all shared files (store, catalogues, metrics, contrast test) land in Phase 1 first. Jest runs are read-only on the tree
- i18next plural keys (`_one`, `_other`) differ between da and en — Mitigation: both languages use exactly `_one` and `_other`; `catalogues.test.ts` compares the key sets
- The negative control's restore overwrites the slice's `_layout.tsx` with `HEAD` — Mitigation: stage first (Step 7.3), restore from the index, verify with `git diff --quiet` and `grep -c`

## Open Decisions (resolve before implementing)

Unattended: each is taken on its recommendation and written into the W3 decisions section; David may override.

1. Tab bar contents (no tab or header spec exists in UX-SPEC, DESIGN-SYSTEM or PATTERNS) — Recommended: data-driven `TabBar` and `ScreenHeader`, not wired into expo-router `Tabs`; the W4 screens' slice fixes the tab list. Impact if deferred: none for this slice; W4 decides the route groups.
2. Native modals versus the indicator — Recommended: `LiveAwareModal` plus the static guard now, with the AC-4.11 device test as the arbiter; native-modal behaviour is not verified in this environment. Impact if deferred: a sheet built in W4-W7 might cover the pill on a device; the guard forces it through the wrapper.
3. Theme source — Recommended: components read `themes.light` from `lib/tokens` directly and `lib/theme.ts` stays unchanged (its test pins the key set), as W2 decision 7; dark switching comes with `useTheme()`. This deviates from the research preview's "extend `lib/theme.ts`" because that would break `lib/theme.test.ts`. Impact if deferred: none.
4. "While foregrounded" — Recommended: satisfied by the pill being part of the in-app tree; no `AppState` code in the store (research assumption 2). Impact if deferred: none; the device test checks the lock-screen return.
5. The capturing state's words — Recommended: "Snap now"/"Snap nu", because UX-SPEC 11 forbids "capture" in user copy although UX-SPEC 7 names the state "Capturing"; the accessible name stays UX-SPEC 7's fixed sentence and the state is the accessibility value. Impact if deferred: a later copy pass may rename it in the catalogues only.
6. Danish copy is a draft — Recommended: ship it and record that the native read (UX-SPEC assumption 7) is open. Impact if deferred: copy changes later touch only `da.ts`.

## Out of Scope

- `expo-camera`, `expo-notifications`, any permission, any camera, upload, push or realtime code — Reason: D6 bounds; task
- API calls and data fetching for the components — Reason: task ("Components only; no API calls")
- Wiring the tab bar into expo-router `Tabs` or changing routes — Reason: no tab spec; screens' slices decide (research Alternative C)
- Screens (W4-W7, D8 manual check-in) — Reason: later slices consume these components
- `Key`, `Viewfinder`, `SnapPrint`, `SnapStrip`, `CountdownRing`, `Stage`/`Figure`, `ConsentSheet`, `StoryViewer`, `Sheet`, `Toast` and the other DESIGN-SYSTEM 4 rows — Reason: not named by the task
- Animations (pill pulse, band glow, milestone halo motion) — Reason: static styles with the reduced-motion branch point in place; motion comes with the screens (AC-8.9)
- `useTheme()` and dark-theme switching — Reason: W2 decision 7; own slice
- Font bundling (`expo-font`) — Reason: fonts are names only today (`lib/tokens/source.ts:248-251`)
- The native overlay window for the pill — Reason: native module, outside D6 and the task (research Alternative B)
- Root `package.json`, lockfiles, `app.config.ts`, `lib/theme.ts`, `features/home` — Reason: file ownership and no essential dependency
- Committing, pushing or merging — Reason: the main session and David own them; the repository has no remote
