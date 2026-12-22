<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: research:wp8-shared-components -->
# Research: wp8-shared-components (W3, shared mobile components, synthetic only)

**Commit:** 4440ada24763377be1ebf872aafde8188deaa174
**Branch:** run/wp8-shared-components
**Repo:** wp8-shared-components (worktree of C:/dev/cotraining)
**Date:** 2026-12-21

The slice builds the shared React Native building blocks the W4-W7 screens and the D8 manual check-in screens will use: the camera-live indicator (AC-4.11) fed by a synthetic live-session store with no camera code, the pact band, the cast (initials and token shapes) and the nav chrome (tab bar, header), all from `lib/tokens`, with da and en copy, and a route-level test that fails when a route renders without the indicator while a session is live. Components only; no API calls; D6 bounds hold. Citations below are to this worktree at the commit above, and to the platform's `delivery/cotraining/` (read only).

## Scope and Success Criteria

- Scope in: `apps/mobile/components/` (per DESIGN-SYSTEM section 4), a live-session store, i18n strings in `lib/i18n/da.ts` and `en.ts`, tests, `apps/mobile/AGENTS.md`, new contrast pairs in `lib/tokens/tokens.contrast.test.ts` if a new pair appears, and a `W3 decisions (slice wp8-shared-components, 2026-12-21)` section in `docs/DECISIONS.md`.
- Scope out: camera, notifications, permissions (D6); API calls; the screens themselves; `Key`, `Viewfinder`, `SnapPrint`, `SnapStrip`, `CountdownRing`, `Stage`/`Figure`, `ConsentSheet`, `StoryViewer` (the other rows of DESIGN-SYSTEM 4, not named by the task); the root `package.json` and lockfile; any change to HomeScreen behaviour.
- Assumptions:
  1. No tab-bar or header spec exists in UX-SPEC, DESIGN-SYSTEM or PATTERNS (see Evidence), so the nav chrome is built presentational and data-driven (props), not wired into expo-router `Tabs`.
  2. "While foregrounded" is satisfied by the indicator being part of the in-app tree (nothing renders when the app is backgrounded); the store holds no AppState code.
  3. Tokens for initials avatars: `you` / `on-you` for the user, `partner` / `partner-soft` for the partner; no `on-partner` token exists.
- Success criteria for this research:
  - The planner can begin without re-investigating where the indicator mounts, how the route-level test enumerates routes, or which tokens each component uses.
  - The selected approach is supported by cited evidence; the one platform risk (native modals) is named with its mitigation.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp8-shared-components --term camera-live --term CameraLive --term pact-band --repo C:/dev/af-wt/wp8-shared-components` exited 1 with 12 hits. All dispositioned related, none the same change: the pickaxe hits dab38e3 and 99b54ab are wp8-tokens-contrast (W2), which added only the `on-live`/`live` token pair (`apps/mobile/lib/tokens/tokens.contrast.test.ts:31`) and the word "pact-band" in its plan; d1a6904 is the design art commit; the head-file and worktree-file hits are `.rpi-tracking/plans/2026-12-21/wp8-tokens-contrast-plan.md` copied through the other worktrees. Branch list has no `wp8-shared-components` other than this one (`git branch -a`), and `grep -rn "camera-live\|CameraLive" apps` finds only that test line; `apps/mobile/components/` does not exist.
- Task kind: change - STAGE-INPUT `taskKind` is `change` (adds shared components to the existing shell).
- Premise: CONFIRMED - the claims the task rests on, each checked: (a) the shell holds expo-router, i18next da/en and OKLCH tokens (`apps/mobile/package.json` deps; `lib/i18n/index.ts:11-24`; `lib/tokens/index.ts:16-26`); (b) a contrast test exists and takes new pairs (`lib/tokens/tokens.contrast.test.ts:15-49`, AGENTS.md "a new text/background pair goes into that test"); (c) the root layout is the one place to mount the indicator and has no indicator today (`app/_layout.tsx:9-17`); (d) `lib/i18n` has `en` typed as `typeof da` and a key-set test (`lib/i18n/catalogues.test.ts:5-30`); (e) there is no camera or permission code and no camera dependency (`package.json` deps list, `app.config.ts` untouched by this slice).

## Research Questions

1. Where does the indicator mount so it is on every route and above modals (AC-4.11, PATTERNS 12)?
2. What are its states, copy and accessibility contract?
3. How does a route-level test enumerate routes and fail when the indicator is missing?
4. What do the pact band, cast and nav chrome look like, from which tokens?
5. How do the new strings enter the catalogues, and which conventions bind the components?
6. Does the worktree run its checks as is?

## Selected Approach

**Presentational components in `apps/mobile/components/`, one Zustand live-session store, the indicator mounted once in the root layout, and a route test that renders every route file with a live session.**

**Rationale:** PATTERNS 12 and UX-SPEC 4 already fix the mount point ("rendered once by the root layout from the live-session store, above every route and modal"); DESIGN-SYSTEM 4 fixes the location and names (`CameraLivePill`, `PactBand`/`StreakChip`) and says components use semantic tokens only; and the repo already has the Zustand-store pattern (`lib/i18n/locale-store.ts:1-19`) and the key-set test. No alternative evidence points elsewhere.

**Pattern reference:** `app/_layout.tsx:9-17` (provider plus `Stack`, where the indicator goes as a sibling after the `Stack`); `lib/i18n/locale-store.ts:1-19` (Zustand store shape); `features/home/HomeScreen.tsx:93-119` (`StyleSheet` built from `lib/theme` only).

**Design (preview, not a plan):**

- **Store** `apps/mobile/lib/live/live-store.ts`: `{ status: 'idle' | 'live', indicator: 'armed' | 'ready' | 'capturing' | 'off' }` plus synthetic setters (`startLive`, `setIndicator`, `endLive`, `reset`). The four indicator states are UX-SPEC 7's table (Camera live, Camera ready, Capturing, Camera off). A later slice feeds it from the server (`GET /home`) and from `features/capture`; this slice feeds it only from tests and a synthetic seed. No `expo-camera`, no AppState, no timers.
- **`CameraLivePill`** `components/CameraLivePill.tsx`: renders null when `status !== 'live'`. Absolute, top left, safe-area aware (`react-native-safe-area-context` is already a dependency, `package.json`), highest `zIndex`/`elevation`, first in the tree order. Colours `live` / `on-live` (pair already in the contrast test, `tokens.contrast.test.ts:31`); lens mark drawn from Views (a ring and a dot, the product's own mark, no lucide icon, no emoji: UX-SPEC 11); words always present (never colour alone). Capturing state: a distinct label ("Capturing"/"Tager snap") and a filled ring, with a steady-ring branch (no pulse) under reduced motion (UX-SPEC 12; use `AccessibilityInfo.isReduceMotionEnabled`). Accessible name from UX-SPEC 7: "Camera live. Your snaps are being taken." in both languages, `accessibilityRole="text"` (or `alert` is avoided), `accessibilityLiveRegion="polite"` for the state change, `accessible` and not hideable (no press handler, no dismiss prop). `pointerEvents="none"` so it never blocks a tap on a screen below, while still painting above.
- **Root layout** `app/_layout.tsx`: render `<CameraLivePill />` after `<Stack />` inside the providers. Nothing else in `app/` changes; route files stay re-exports (AGENTS.md convention).
- **Modals.** A React Native `Modal`, and expo-router/react-native-screens `presentation: 'modal' | 'formSheet'` screens, are presented by the native layer; a sibling in the root view tree cannot be assumed to paint above them (platform behaviour, not verified in this environment: it is exactly what the device test of AC-4.11 checks). Mitigation in this slice: `components/LiveAwareModal.tsx`, a wrapper that renders the pill inside the modal content, plus a static test that fails if any file under `app/`, `features/` or `components/` imports `Modal` from `react-native` other than that wrapper, and any `presentation: 'modal'` or `'formSheet'` option outside the wrapper's documented use. Record the device check as an open item for the W4-W7 screens and the device test.
- **Route-level test** `app/live-indicator.routes.test.tsx` (or `components/CameraLivePill.routes.test.tsx`): use `renderRouter` from `expo-router/testing-library` (present in the installed 58 package: `C:/dev/cotraining/node_modules/expo-router/build/testing-library/index.js`) against the real `app/` directory, so the real `_layout.tsx` is under test. The test enumerates route files with `fs` (every `.tsx` under `app/` other than `_layout` and `+` files, mapped to a path, `index` to `/`), sets the store to `live`, and for each route navigates and asserts the indicator is present (query by its accessible name from the `da` catalogue, and again in `en`). A second test asserts absence while `idle`. Enumerating the directory means a future route is covered without editing the test. The existing `HomeScreen` calls `getHealth`, so the test mocks `lib/api/health` and `lib/api/config` exactly as `features/home/HomeScreen.test.tsx:8-17` does (no network).
- **Negative control** (verification): delete the `<CameraLivePill />` line from `app/_layout.tsx`, run `npm test -w @cotraining/mobile`, confirm the route test fails, restore with `git checkout -- apps/mobile/app/_layout.tsx` (never a copy from a temp directory).
- **`PactBand` and `StreakChip`**: presentational, props `{ state: 'building' | 'at_risk' | 'rescued' | 'lost' | 'milestone', weeks: number, hoursLeft?: number }`, the five AC-6.7 states (SPEC.md:193; UX-SPEC 10, PATTERNS-adjacent). Each state differs by shape and words, not colour alone: building is `band-glow` ground with a `band` band on a pale chip; at risk dims the band and adds a ring with the hours left; rescued adds a repair mark; lost is grey (`ink-soft` on `surface-sunken`) with a strike and "Nobody's fault"; milestone is a solid `band` chip with `on-band` text and a halo. No flame, no daily count, no emoji (UX-SPEC 10, 11). Reduced-motion branch: no glow animation (AC-8.9); the first slice may ship static styles with the branch stated and tested.
- **`Cast` (`MemberAvatar`, `Cast`)**: initials in a circle (or a token shape for the partner: circle versus rounded square, so colour is not the only signal), `you` ground with `on-you` text and `partner-soft` ground with `partner` text, ring colour `you-edge` / `partner`; sizes 32 to 56 pt from `space` (DESIGN-SYSTEM 3 "face crops at 32 to 56 pt with a partner-colour ring"); no `Image`, no photo, no source URL. Always paired with a name (DESIGN-SYSTEM 2 "always paired with a name or face"), so the accessible label is the name. Synthetic names only (`user-synthetic-a`, AGENTS.md rules; UX-SPEC says Jonas and Mette in demos, which are also synthetic).
- **Nav chrome**: `ScreenHeader` (title with `accessibilityRole="header"`, optional back control with an accessible label, optional trailing slot such as the chat chip; 44 by 44 pt targets, UX-SPEC 12) and `TabBar` (props: items `{ key, labelKey, active }`, `onSelect`; `accessibilityRole="tablist"`/`tab`, `selected` state, 44 pt targets, an active state that is not colour alone (underline or filled shape), safe-area bottom inset). Header leaves the top-left free for the pill (UX-SPEC 4: the pill is the first element under the status bar; a header's content sits below it, with the pill's height reserved from a shared constant). Not wired into `app/` this slice.
- **Copy**: new `camera`, `pact`, `cast`, `nav` groups in `da.ts` and `en.ts` (en typed `typeof da`, so a missing key is a type error and a catalogue-test failure, `lib/i18n/catalogues.test.ts`). Copy vocabulary: say "camera" and "snap" (UX-SPEC 11); sentence case; Danish natively ("Kamera live", "Snap nu" are named in UX-SPEC 11); none of the banned words; numbers such as the hours left are interpolated, never literal in the string. The Danish native read is open (UX-SPEC assumption 7), recorded in the decisions section.
- **Contrast**: reuse existing pairs where they apply (`on-live`/`live`, `on-band`/`band`, `on-you`/`you`, `partner`/`partner-soft`, `ink`/`band-glow`, `ink`/`surface-page`); add a pair to `tokens.contrast.test.ts` only for a new combination (likely: `ink-soft` on `surface-sunken` for the lost chip, `text-primary` on `surface-raised` for the tab bar, `on-band` on `band` is present). Dark-theme use: components read `themes.light` through `lib/theme.ts` until a `useTheme()` slice lands (DECISIONS W2 item 7); new tokens are read from `themes.light` via a small `lib/theme.ts` extension (not a raw hex), and the decisions section notes that dark switching is later.

Implementation impact (preview):

- `apps/mobile/components/` (new): `CameraLivePill.tsx`, `LiveAwareModal.tsx`, `PactBand.tsx` (with `StreakChip`), `MemberAvatar.tsx`, `Cast.tsx`, `ScreenHeader.tsx`, `TabBar.tsx`, each with a test.
- `apps/mobile/lib/live/live-store.ts` (+ test); `apps/mobile/lib/theme.ts` (additions only, keys unchanged).
- `apps/mobile/app/_layout.tsx` (one line); route-level test; a static guard test for `Modal` imports.
- `apps/mobile/lib/i18n/da.ts`, `en.ts`; `apps/mobile/lib/tokens/tokens.contrast.test.ts` (new pairs only).
- `apps/mobile/AGENTS.md` (layout table, `components/` and `lib/live/` rows, the boundary that `lib/live` holds synthetic state until the capture slice); `docs/DECISIONS.md` (new section).

## Evidence

### Codebase

- `apps/mobile/app/_layout.tsx:1-17` - root layout: `import '../lib/i18n'`, `QueryClientProvider`, `StatusBar`, `<Stack screenOptions={{ headerShown: false }} />`; no indicator. The mount point.
- `apps/mobile/app/index.tsx:1-2` - only route today, a re-export of `features/home/HomeScreen`.
- `apps/mobile/features/home/HomeScreen.test.tsx:8-17,30-44` - tests mock `lib/api/health` and `lib/api/config`, wrap in `QueryClientProvider` and reset the locale in `afterEach`; the route test copies these.
- `apps/mobile/lib/i18n/index.ts:11-24` - i18next, `da` default and fallback, `initAsync: false`; `lib/i18n/locale-store.ts:1-19` - Zustand store that switches the language at runtime (the live-store's pattern).
- `apps/mobile/lib/i18n/catalogues.test.ts:5-30` - leaf key set equality da/en and non-empty leaves.
- `apps/mobile/lib/theme.ts:6-31` - named values mapped from `themes.light`; keys `ink, inkSoft, ground, ok, error, onSolid`, `space s/m/l`, `font`, `radius`. Components take colours from here or from `lib/tokens`.
- `apps/mobile/lib/tokens/source.ts:14-69` - token names including `band, band-edge, band-glow, on-band, you, you-edge, you-soft, on-you, partner, partner-soft, live, live-soft, on-live, lens, lens-ink, rescue, rescue-soft, surface-raised, surface-sunken, border-subtle`; `source.ts:200-270` - `space`, `radius`, `edge`, `edgeSm`, `hairline`, `type`, `fonts`, `motion` (`micro` 125 ms ... `slow` 450 ms).
- `apps/mobile/lib/tokens/tokens.contrast.test.ts:15-49` - the pair table (`Pair = { fg, bg, kind, themes, why }`); existing pairs cover `on-live`/`live`, `on-band`/`band`, `on-you`/`you`, `partner`/`partner-soft`, `ink`/`band-glow`, `ink`/`rescue-soft`, `ink`/`you-soft`, `ink`/`partner-soft`; `text-secondary` on `surface-raised` and `ink-soft` on `surface-sunken` are not there.
- `apps/mobile/package.json` - `react-native-safe-area-context ~5.11.1`, `react-native-screens ~4.31.0`, `expo-router ~58.1.1`, `zustand ^5.1.0`, `@testing-library/react-native ^14.1.1`, `jest-expo ~58.0.17`; no camera, notifications or media dependency.
- `apps/mobile/jest.config.js:1-4` - preset `jest-expo`, ignores `dist` and `.expo`.
- `C:/dev/cotraining/node_modules/expo-router/build/testing-library/index.js` - `renderRouter` is shipped with the installed expo-router (the main checkout's install; this worktree has no `node_modules`).
- `docs/DECISIONS.md:123-135` - the `W2 decisions (slice wp8-tokens-contrast, ...)` section is the format for the new W3 section (numbered items, "taken unattended on the plan's recommendation; David may override").
- Worktree state: `ls apps/mobile` shows no `node_modules`; `ls ../../node_modules` fails. `npm ci` is the first step (CLAUDE.md Commands), then `node scripts/check.mjs`.

Platform sources (read only, `delivery/cotraining/`):

- `SPEC.md:165` - AC-4.11: indicator visible on every screen from `live` until the session ends while foregrounded, not hideable, not covered by modals, accessible label in both languages, changes state when a capture is happening, the OS indicator never suppressed, a screen-level test fails if a route renders without it while `live`.
- `design/PATTERNS.md:103` - "rendered by the root layout from the live-session store, above every route and modal"; `PATTERNS.md:101,104-105` - Zustand holds only ephemeral client state (the live-session store); every string through i18next; reduced-motion branch for every animation.
- `design/UX-SPEC.md:120,178-186` - the pill: top left under the status bar, first in focus order, four states (Camera live, Camera ready, Capturing, Camera off), redundancy (colour, lens icon, words), accessible name "Camera live. Your snaps are being taken.", polite state announcement, never hidden or covered, never used for anything else.
- `design/UX-SPEC.md:208-210` - pact band states and rules; `SPEC.md:193,216` - AC-6.7 states and AC-8.9 visuals with a reduced-motion version.
- `design/DESIGN-SYSTEM.md:43,50-65` - cast art as face crops with a partner-colour ring (here replaced by initials and shapes: the task says no photos); component inventory names `CameraLivePill`, `PactBand`/`StreakChip`, location `apps/mobile/components/`, "all four states", 44 pt minimum.
- `design/UX-SPEC.md:206-231` (copy guidelines and accessibility floor) - sentence case, banned words, closed icon vocabulary, 44 by 44 pt targets, tab and header roles, dynamic type, reduced motion.
- `decisions/2026-12-21-1.md` (cotraining-D8) - manual check-in screens reuse these components; no camera, media, push or realtime I/O.
- No tab bar, bottom navigation or header design exists in UX-SPEC, DESIGN-SYSTEM, PATTERNS or the prototype (`grep -i "tab bar\|tabbar\|bottom nav\|navigation"` across `design/*.md`, `DESIGN-DIRECTION.md` returned no layout spec; the UX-SPEC screen inventory section 3 lists routes only).

### External

- None used. The native-modal behaviour (a sibling in the root view tree not painting above a native modal) is stated from general React Native platform knowledge and is not verified here; it is deliberately handed to the AC-4.11 device test and covered in this slice by the wrapper and the import guard.

### Conventions Observed

- Route files under `app/` only re-export screens; screens and tests live in `features/` (`apps/mobile/AGENTS.md` Conventions; `app/index.tsx:1`). The root `_layout.tsx` is the one allowed exception (it is not a screen).
- Every screen string is in both catalogues, `en: typeof da`, plus a key-set test (`lib/i18n/catalogues.test.ts`).
- No raw colour or size in a component: `lib/theme.ts` or `lib/tokens` (`AGENTS.md`; `HomeScreen.tsx:93-119`).
- New text/background pairs go into the contrast test (`AGENTS.md` layout table, `tokens.contrast.test.ts`).
- Tests live beside the code and use `@testing-library/react-native` with `render` awaited (`HomeScreen.test.tsx:30`).
- Decision records per slice in `docs/DECISIONS.md` (`:17,32,94,123,136,157`).
- LF line endings; a test that reads source text folds `\r\n` first (CLAUDE.md Rules).

## Alternatives Evaluated

### Alternative A: Indicator inside each screen's own header

- Summary: every screen renders the pill through `ScreenHeader`.
- Pros: no overlay, no zIndex questions.
- Cons: a route that forgets the header has no indicator; modals and routes without a header (the Lens) are uncovered.
- Rejected because: AC-4.11 requires it on every screen and PATTERNS 12 / UX-SPEC 4 require one mount in the root layout.

### Alternative B: Indicator as a native overlay window (own native module)

- Summary: draw the pill in a separate native window so nothing, including native modals, can cover it.
- Pros: the only way to be certain about modals.
- Cons: native code and a new Expo module; outside "components only, no permission, no dependency" and D6.
- Rejected because: out of the slice's bounds; the modal question is recorded for the device test instead (Open Decisions 2).

### Alternative C: Wire the tab bar into expo-router `Tabs` now

- Summary: convert `app/` to `(tabs)` groups and put a real tab layout in place.
- Pros: shows the chrome working end to end.
- Cons: no tab spec exists; it moves the home route and changes `HomeScreen`'s test surface; it decides navigation for W4-W7 screens that are not built.
- Rejected because: the task says components only, and the route set is decided by the screens' slices; data-driven `TabBar` and `ScreenHeader` give them what they need.

### Alternative D: Store state inside React context instead of Zustand

- Summary: a provider in the root layout holds the live state.
- Pros: no store module.
- Cons: the repo and PATTERNS 12 both name Zustand for "the live-session store"; a later socket/capture feed outside React cannot set context state.
- Rejected because: `lib/i18n/locale-store.ts:1-19` is the existing pattern and PATTERNS 12 names the store.

## Open Decisions for the User

- Tab bar contents - no spec exists. Options: (a) data-driven `TabBar` with the items passed by the screens' slices (recommended, selected here); (b) fix four tabs now from the screen inventory (Today, Plan, Streak, Pact, with Settings under Pact). Recommendation: (a), and David or the designer fix the list when the W4 screens are cut.
- Native modals versus the indicator - the root sibling may be covered by a native modal or form sheet. Options: (a) the `LiveAwareModal` wrapper plus the import guard now, device test later (recommended); (b) forbid native modals and sheets until the device check passes (stricter, affects UX-SPEC screens 7, 23, 24 which are sheets). Recommendation: (a), with the AC-4.11 device test as the arbiter.
- Reading `themes.light` only until a `useTheme()` slice - recommended, as in W2 decision 7; components switch to dark with that slice. No decision needed unless David wants `useTheme()` in this slice (it is not in the task).
- Danish copy for the pill and band states is a draft; the native read is open (UX-SPEC assumption 7). Recommendation: ship the draft, record it in the W3 decisions section.

## Potential Next Research

- Device verification of the indicator against native modals, form sheets and the lock-screen return on iOS and Android - Reason: AC-4.11 requires a device test and the overlay order is a platform behaviour. Reference: `SPEC.md:165`; UX-SPEC 13 (spikes S-1 to S-3).
- A `useTheme()` slice with a dark value for status colours - Reason: W2 decision 5 and 7 leave dark status unresolved. Reference: `docs/DECISIONS.md:123-135`.
- The tab and navigation structure for W4-W7 - Reason: no spec exists. Reference: `design/UX-SPEC.md` section 3 (routes only).
- Fonts bundling (`expo-font`) - Reason: `fonts` is names only, so components use the system font today. Reference: `lib/tokens/source.ts:248-251`.
