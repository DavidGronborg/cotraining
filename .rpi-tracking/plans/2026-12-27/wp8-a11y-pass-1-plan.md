<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp8-a11y-pass-1 | agent: plan:wp8-a11y-pass-1 -->
# Implementation Plan: CoTraining accessibility pass 1 (slice wp8-a11y-pass-1)

**Research:** `.rpi-tracking/research/2026-12-27/wp8-a11y-pass-1-research.md`
**Date:** 2026-12-27
**Task kind:** change - STAGE-INPUT `taskKind`; hardens built screens and adds a test helper (research §Start Gates)
Recurrence verdict: DOWN - the class "a control or status ships without a label, a role, a 44 pt target or with clipped, unscalable text" goes down because a shared test helper asserts it on every rendered state of every in-scope screen and fails a new unlabelled or undersized control in the same test run

Repository: the external repo `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp8-a11y-pass-1`, branch `run/wp8-a11y-pass-1`, base `d5c9e20`. Rules: `CLAUDE.md`, `AGENTS.md`, `apps/mobile/AGENTS.md`. Paths below are relative to `apps/mobile/` unless they start with `docs/`, `scripts/` or `.rpi-tracking/`. The research's Start Gates are all non-blocking (Already shipped NO, Premise CONFIRMED). The `Agent` tool is not available to this role; nothing was delegated.

## Overview

Add a reusable accessibility test helper and an iOS announce helper, raise the shared controls to the 44 pt floor, and give every in-scope screen labels, roles, headers, scalable text and announcements, each asserted by that screen's own test.

## Objectives

### User Requirements

- "accessible labels and roles on every interactive element and every status that carries meaning (verdicts, states, progress, the camera-live pill)" — Source: STAGE-INPUT task
- "a sensible focus and reading order, headings marked as headers" — Source: STAGE-INPUT task
- "44 pt minimum touch targets" — Source: STAGE-INPUT task; UX-SPEC 12; `components/metrics.ts:6`
- "dynamic type (no clipped or overlapping text at the largest accessibility size; allowFontScaling not disabled; layouts that wrap)" — Source: STAGE-INPUT task; AC-8.7
- "announcements for state changes a screen reader would otherwise miss (accessibilityLiveRegion or AccessibilityInfo.announceForAccessibility through the shared helper if one exists)" — Source: STAGE-INPUT task
- "reduced motion respected where motion exists" — Source: STAGE-INPUT task; AC-8.7
- "Add a reusable test helper (for example lib/testing/a11y.ts) that asserts every pressable on a rendered screen has a label and a role and a minimum hit area, and use it in each in-scope screen's test" — Source: STAGE-INPUT task
- "any new label strings in da and en in their own catalogue block; the copy catalogue test stays green" — Source: STAGE-INPUT task
- "No visual redesign: tokens and shared components only" — Source: STAGE-INPUT task
- Out-of-scope files are not edited; what pass 2 should change there goes to the changes log — Source: STAGE-INPUT task
- Verification: `node scripts/check.mjs` exits 0 with the slice staged; negative controls: unlabelled pressable, sub-44 pt target, `allowFontScaling={false}` on body text each fail the helper's test — Source: STAGE-INPUT task

### Derived Objectives

- Fix sub-44 pt controls once, in the shared `features/auth/ui.tsx` styles, rather than per screen — Derived from: research §Evidence (Checkbox, Field, chip, link under 44 pt) and §Selected Approach (b)
- iOS announcements through one new helper with a `skipInitial` guard, so `components/CameraLivePill.routes.test.tsx` (out of scope, unchanged) still counts exactly one announcement — Derived from: research §Evidence "Announce guard facts", Open Decision 1
- `ErrorText` becomes audible on iOS when it appears after a tap — Derived from: research §Evidence `ui.tsx:65-72`
- The `Field` label is read once, not twice — Derived from: research §Evidence "Focus and reading order"
- A static motion guard keeps animation inside the reduced-motion hook — Derived from: research §Evidence "Reduced motion"
- W8 decisions recorded in `docs/DECISIONS.md` and the AGENTS.md "only caller" rule amended — Derived from: task file ownership; research Open Decision 1

## Root Cause and Fix

N/A - change task, not a bug; no single root cause. The gaps arose because no shared check existed (research §Start Gates premise 1).

## Context

### Files this plan touches

New:

- `lib/testing/a11y.ts` — add: `expectAccessibleControls`, `expectTextScales`, `expectHeader`, `hitArea`
- `lib/testing/a11y.test.tsx` — add: positive cases and the three negative controls
- `components/announce.ts` — add: `announce(message)` and `useAnnounce(message, { skipInitial })`
- `components/announce.test.tsx` — add
- `components/motion-guard.test.ts` — add: static guard, no Animated builder outside `components/streak-motion.tsx`

Modified (source):

- `features/auth/ui.tsx` — `MIN_TARGET` floors, `LINK_SLOP`, `Field` single read, `ErrorText` announce, `row` wrap
- `components/ScreenHeader.tsx` — drop `numberOfLines={2}` (line 46)
- `features/auth/WelcomeScreen.tsx` — dev link target and label (line 123)
- `features/auth/AgeScreen.tsx`, `features/auth/DevSignInScreen.tsx` — only if the helper finds a gap after the `ui.tsx` fix
- `features/profile/AccountBar.tsx` — labels and `hitSlop` on the three links (lines 20, 24, 27)
- `features/profile/ProfileScreen.tsx` — chip labels (76-83), saved line live region + announce (101), loading row (146-147)
- `features/settings/SettingsScreen.tsx` — section headers, policy and profile link targets (61, 122), chip floor (90-103), saved line announce (109), loading row
- `features/pact/PactProfileScreen.tsx` — section titles as headers (153, 217)
- `features/pact/PactTermsScreen.tsx` — `row` wrap (43)
- `features/pact/InviteEntryScreen.tsx`, `features/pact/InvitePreviewScreen.tsx` — only if the helper finds a gap
- `features/checkin/CheckInPanel.tsx` — started/ended announce (112)
- `features/checkin/VerdictLine.tsx`, `features/checkin/WeekProgress.tsx` — one accessible group with a joined label
- `features/verify/VerifyScreen.tsx`, `features/verify/PendingVerify.tsx` — done line announce (129); gaps the helper finds
- `features/rescue/RescueScreen.tsx`, `features/rescue/RescueRowItem.tsx` — sending/done announce (67, 138); gaps the helper finds. `features/rescue/RescueOffers.tsx` gets labels/targets only, no announcement (it renders on Today, route `/`)
- `lib/i18n/da.ts`, `lib/i18n/en.ts` — a new top-level `a11y` block
- `AGENTS.md` (`apps/mobile/AGENTS.md`) — Conventions: the helpers, the announce rule amendment
- `docs/DECISIONS.md` — new section `W8 decisions (slice wp8-a11y-pass-1, 2026-12-27)` before `## David's decisions` (line 643)

Modified (tests, each calls the helpers on every state it renders; `expo-router` `Link` mocks forward their props):

- `features/auth/AgeScreen.test.tsx`, `features/auth/DevSignInScreen.test.tsx`, `features/auth/WelcomeScreen.test.tsx`, `features/auth/TopChrome.test.tsx` (renders `AccountBar`)
- `features/pact/InviteEntryScreen.test.tsx`, `features/pact/InvitePreviewScreen.test.tsx`, `features/pact/PactTermsScreen.test.tsx`, `features/pact/PactProfileScreen.test.tsx`
- `features/profile/ProfileScreen.test.tsx`, `features/settings/SettingsScreen.test.tsx`
- `features/checkin/CheckInPanel.test.tsx`, `features/checkin/components.test.tsx`
- `features/verify/VerifyScreen.test.tsx`, `features/rescue/RescueScreen.test.tsx`
- `components/ScreenHeader.test.tsx`, `components/CameraLivePill.test.tsx`, `components/PactBand.test.tsx`

Written by Implement: `.rpi-tracking/changes/2026-12-27/wp8-a11y-pass-1-changes.md` (includes the pass-2 list).

Read-only reference: `components/metrics.ts`, `components/LiveAnnouncer.tsx`, `components/useReducedMotion.ts`, `components/streak-motion.tsx`, `lib/theme.ts`, `lib/i18n/catalogues.test.ts`, `components/CameraLivePill.routes.test.tsx`, `features/pact/routes.test.tsx`, `node_modules/react-native/Libraries/Components/Pressable/Pressable.js`, and the platform record `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/` (SPEC AC-8.7, UX-SPEC 12, DESIGN-SYSTEM).

Not touched (out of scope): `features/today`, `features/plan`, `features/streak`, `features/recap`, `features/home`, `app/_layout.tsx`, `features/pact/routes.test.tsx`, `components/CameraLivePill.routes.test.tsx`, `services/`, `packages/`, `infra/`, `apps/web`. No snapshot directory exists (`git ls-files | grep -i snap` is empty), so verification rewrites no golden file or lockfile.

### Standards to follow

- `CLAUDE.md` — `node scripts/check.mjs` is the one verification; `npm ci` first; no secrets; synthetic data only
- `apps/mobile/AGENTS.md` Conventions — pill and `LiveAnnouncer` only in the root layout; copy through the catalogue; `MIN_TARGET` never a raw 44
- `lib/i18n/catalogues.test.ts` — same keys in `da`/`en`, every key used, no literal copy in `app`, `components`, `features`; per-feature `rules.test.ts` forbid digits and banned words in check-in, pact and rescue copy, so new `a11y` strings carry no digit
- Tokens from `lib/theme.ts` only (`space`, `font`, `color`); `MIN_TARGET` from `components/metrics.ts`
- D6 bounds: no camera, push, media, realtime, cloud, git remote or `eas`

### External dependencies

- React Native 0.88.2, `@testing-library/react-native` 14.1.1, `jest-expo` 58 — installed; behaviour read from `node_modules` (research §External). No new dependency.

## Adjacent Code

- `components/LiveAnnouncer.tsx:15-26` — the camera state's announcer; unchanged. The new `announce.ts` mirrors its `Platform.OS === 'ios'` gate and never speaks camera state.
- `components/CameraLivePill.routes.test.tsx:257-273` — counts `announceForAccessibility` calls through the real layout on route `/` (Today). Unchanged; it must still pass. It stays green because no in-scope screen announces on mount (`skipInitial`) and `RescueOffers` (rendered on Today) gets no announcement.
- `components/CameraLivePill.tsx:41-49` — already role, label, value, live region, 44 pt; only gains a helper assertion in its own test.
- `features/plan/*`, `features/today/TodayScreen.tsx` — import `ui.styles.chip` and the controls; they gain the 44 pt floor through the shared style without a file edit (research §Assumptions). Their tests are run unchanged in validation.
- `components/streak-motion.tsx` and `components/PactBand.tsx` — the only motion; already gated by `useReducedMotion`. Unchanged; the motion guard allow-lists them.
- `lib/i18n/catalogues.test.ts` — scans `lib` for key use but not for literals, so the helper's assertion messages in `lib/testing/a11y.ts` are allowed; `components/announce.ts` takes its message from the caller and holds no copy.

## Simplest Version Considered

The smallest change: add `minHeight: MIN_TARGET` to the three shared styles in `ui.tsx` and a helper that checks label and role. This plan adds to it (1) the hit-area computation and the text-scaling and header assertions, because the task names the 44 pt and `allowFontScaling` negative controls; (2) the iOS announce helper, because `accessibilityLiveRegion` is Android-only and the task asks for announcements; (3) the motion guard, a small static test, because the task asks that reduced motion stay respected and nothing checks that new motion uses the hook. Nothing else: no focus-ring work, no device run, no out-of-scope edit.

## Implementation Checklist

### [ ] Phase 1: Baseline and probe

<!-- parallelizable: false -->

- [ ] Step 1.1: Run `npm ci` at the repo root, then `node scripts/check.mjs`, and record the baseline result in the changes log
  - Why: CLAUDE.md Commands; research §External (chain not yet run)
  - Success: the baseline exit code and any pre-existing red recorded; a `ct_owner` SQLSTATE XX000 pytest failure is a concurrent run: wait and rerun, record it
  - Validation: `node scripts/check.mjs`
- [ ] Step 1.2: Write a throwaway probe test (scratch, not committed, e.g. `lib/testing/probe.test.tsx`, deleted after) rendering a `Pressable` with role, label, `hitSlop` and style, a `Text` with `onPress`, a mocked `Link` and a `TextInput`, and print `screen.toJSON()` host props
  - Why: research Open Decision 3 (confirm host-prop shape before writing the helper)
  - Success: the changes log records which host props mark a pressable (expected: `accessible`, `onClick` and/or responder handlers, `hitSlop`, flattened `style`) and the file is deleted
  - Validation: `npx jest lib/testing/probe.test.tsx` from `apps/mobile`, then `git status` shows no probe file

### [ ] Phase 2: Test helper with its negative controls

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `lib/testing/a11y.ts` exporting `expectAccessibleControls(root = screen.toJSON())`
  - Detect an interactive host element as: a `TextInput` host, or any host whose props carry a press handler (`onPress`, `onClick`, `onResponderRelease`, `onStartShouldSetResponder` as the probe shows), or whose `accessibilityRole`/`role` is one of `button`, `link`, `checkbox`, `radio`, `switch`, `tab`, `togglebutton`, `menuitem`, `adjustable`, `combobox`
  - Each must have a non-empty `accessibilityLabel` (or `aria-label`), and a role (TextInput exempt from role: its native role; documented in the file)
  - Hit area via exported `hitArea(node)`: flatten `style` with `StyleSheet.flatten`; height = max(`height`, `minHeight`, vertical padding + vertical border + content line), where content line = the element's own text line (`lineHeight`, else 1.2 x `fontSize`) for a `Text`/`TextInput` host and 0 for a `View` host (conservative: a View must declare `minHeight` or `height`); add `hitSlop` top+bottom (a number counts twice). Width is checked the same way only when the element has no text descendant (icon-only controls must declare `minWidth`/`width`); otherwise text width is assumed to suffice (documented limitation). Both compared with `MIN_TARGET` from `components/metrics.ts`
  - Elements with `accessibilityState.disabled` are still checked; `pointerEvents="none"` statuses (the pill) are not interactive
  - The failure message lists every offender with its `testID`, role, label and computed size
  - Why: user requirement (helper); research §Selected Approach (a), Open Decision 3, §Evidence "Test seams"
  - Success: the file exports the functions and type-checks
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 2.2: Add `expectTextScales(root)` to `lib/testing/a11y.ts`: fails on any `Text`/`TextInput` host with `allowFontScaling === false`, `adjustsFontSizeToFit`, a `maxFontSizeMultiplier` set to anything but `0`, or `numberOfLines` (no allow-list in pass 1: the one in-scope use is removed in Step 4.2)
  - Why: user requirement (dynamic type); research §Evidence "Dynamic type", Alternative D
  - Success: function exported; type-checks
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 2.3: Add `expectHeader(root)` to `lib/testing/a11y.ts`: at least one host with role `header`, each with non-empty text or label
  - Why: user requirement (headings marked as headers)
  - Success: function exported; type-checks
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 2.4: Add `lib/testing/a11y.test.tsx`: positive cases (a labelled 44 pt button, a `Text` link with `hitSlop` reaching 44, a labelled `TextInput` with `minHeight`, a header) and the three negative controls, each asserting the helper throws: (a) a `Pressable` with role but no label; (b) a labelled `Pressable` with `minHeight: MIN_TARGET - 1` and no slop; (c) a body `Text` with `allowFontScaling={false}`; plus (d) a `Pressable` with label but no role, (e) an icon-only control without `minWidth`
  - Why: user requirement (negative controls); research §Conventions Observed (negative control per test)
  - Success: all cases pass, i.e. each negative control's `expect(() => ...).toThrow()` holds
  - Validation: `npx jest lib/testing/a11y.test.tsx` from `apps/mobile`

### [ ] Phase 3: Announce helper and motion guard

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `components/announce.ts`: `announce(message: string)` calls `AccessibilityInfo.announceForAccessibility` only when `Platform.OS === 'ios'` and the message is non-empty; `useAnnounce(message: string | null, { skipInitial = true } = {})` announces when `message` changes to a new non-empty value after mount, never on the first render when `skipInitial`
  - Why: user requirement (announcements); research §Selected Approach (c), Open Decision 1 (a), Alternative C rejected
  - Success: file exists; no import of `lib/live` or the camera store
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 3.2: Add `components/announce.test.tsx`: iOS announces on change; no call on mount with `skipInitial`; no call on Android (`jest.replaceProperty(Platform, 'OS', 'android')`); no call on an unchanged or empty message; `mockClear` first as `CameraLivePill.routes.test.tsx:260` does
  - Why: research §Evidence "Announce guard facts"
  - Success: tests pass
  - Validation: `npx jest components/announce.test.tsx`
- [ ] Step 3.3: Add `components/motion-guard.test.ts`: reads every non-test `.ts`/`.tsx` under `components/` and the in-scope feature dirs (`features/auth`, `pact`, `profile`, `settings`, `checkin`, `verify`, `rescue`), and fails when a file other than `components/streak-motion.tsx` calls an `Animated` builder (`Animated.timing|spring|decay|loop|sequence|parallel`, `new Animated.Value`) or imports `LayoutAnimation`; `Animated.View` use in `PactBand.tsx` is allowed. Fold `\r\n` before matching. Mirror the walk in `components/modal-guard.test.ts:45`
  - Why: user requirement (reduced motion); research §Evidence "Reduced motion"
  - Success: passes on the current tree; a scratch `Animated.timing` added to any in-scope screen makes it fail (record in the changes log, then revert with `git checkout --`)
  - Validation: `npx jest components/motion-guard.test.ts`

### [ ] Phase 4: Shared controls

<!-- parallelizable: false -->

- [ ] Step 4.1: In `features/auth/ui.tsx`: import `MIN_TARGET`; add `minHeight: MIN_TARGET` to `styles.button` (line 99), `styles.input` (130) and `styles.chip` (138), and `minWidth: MIN_TARGET` to `styles.chip`; give `Checkbox` its own style `checkRow` = `row` + `minHeight: MIN_TARGET` (line 50); add `flexWrap: 'wrap'` to `styles.row` (121); export `LINK_SLOP = { top: theme.space.m, bottom: theme.space.m }` for inline text links; in `Field`, hide the visible label from the reader (`accessibilityElementsHidden` and `importantForAccessibility="no-hide-descendants"` on a wrapping `View`) so the input's own label is read once; in `ErrorText`, add `accessibilityLiveRegion="assertive"` and call `useAnnounce` with the child text when it is a string
  - Why: research §Evidence (Checkbox, Field, chip, link under 44 pt; ErrorText silent on iOS; Field read twice; `ui.tsx:121` row no wrap), Open Decision 2 (a) for chips, checkbox, input
  - Success: helper passes on the shared controls in Phase 6; the visible look changes only by the minimum height where a control was under 44 pt
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 4.2: In `components/ScreenHeader.tsx:46`, remove `numberOfLines={2}` from the title
  - Why: research §Evidence "Dynamic type" (the one clip)
  - Success: `grep -rn numberOfLines components features/auth features/pact features/profile features/settings features/checkin features/verify features/rescue` finds no source line
  - Validation: `npx jest components/ScreenHeader.test.tsx`
- [ ] Step 4.3: Add a top-level `a11y` block in `lib/i18n/da.ts` (after the last block) and the same keys in `lib/i18n/en.ts`, holding only the strings Phase 5 needs (expected: `a11y.loading`, `a11y.saved`, the joined verdict and progress phrase templates with placeholders, link labels where the visible text is not the name); no digit in a value; the Danish text is the implementer's and goes to David to read
  - Why: user requirement (copy block); research Open Decision 4, §Evidence "Copy"
  - Success: every new key is used in Phase 5 (catalogue test fails otherwise)
  - Validation: `npx jest lib/i18n/catalogues.test.ts` after Phase 5

### [ ] Phase 5: In-scope screens

<!-- parallelizable: false -->

- [ ] Step 5.1: `features/auth/WelcomeScreen.tsx:123` dev link: `accessibilityLabel` and `hitSlop={LINK_SLOP}`; the "not configured" lines keep text roles
  - Why: research §Evidence `ui.tsx:156` link under 44 pt
  - Success: helper passes on every Welcome state in Step 6.1
  - Validation: `npx jest features/auth/WelcomeScreen.test.tsx`
- [ ] Step 5.2: `features/profile/AccountBar.tsx:20,24,27`: each `Link` gets `accessibilityLabel` (its catalogue text) and `hitSlop={LINK_SLOP}`; add `flexWrap: 'wrap'` to `styles.bar`
  - Why: research §Evidence `AccountBar.tsx:20,24,27`; Open Decision 2 (b) inline links
  - Success: helper passes in `TopChrome.test.tsx`
  - Validation: `npx jest features/auth/TopChrome.test.tsx`
- [ ] Step 5.3: `features/profile/ProfileScreen.tsx`: language chips (76-83) get `accessibilityLabel`; the saved line (101) gets `accessibilityLiveRegion="polite"` and `useAnnounce`; the loading row (146-147) becomes one `accessible` element with role `progressbar` and label `a11y.loading`
  - Why: research §Evidence `ProfileScreen.tsx:76-83,101,146-147`
  - Success: helper passes on loading, loaded and saved states
  - Validation: `npx jest features/profile/ProfileScreen.test.tsx`
- [ ] Step 5.4: `features/settings/SettingsScreen.tsx`: section titles (`settings.language`, `settings.policies`) get `accessibilityRole="header"`; policy link row (61) and profile link (122) get label and `hitSlop={LINK_SLOP}`; chips (90-103) take the floor from `ui.styles.chip`; the saved toast (109) adds `useAnnounce`; loading row as in 5.3
  - Why: research §Evidence `SettingsScreen.tsx:61,90-103,109,122`; Open Decision 2
  - Success: helper passes on every Settings state
  - Validation: `npx jest features/settings/SettingsScreen.test.tsx`
- [ ] Step 5.5: `features/pact/PactProfileScreen.tsx:153,217` section titles get `accessibilityRole="header"`; `features/pact/PactTermsScreen.tsx:43` `row` gets `flexWrap: 'wrap'`; fix any gap the helper reports in `InviteEntryScreen.tsx`, `InvitePreviewScreen.tsx` (expected: none beyond the shared `Field`/button floor)
  - Why: research §Evidence headers and `PactTermsScreen.tsx:43`
  - Success: helper passes on every pact screen state
  - Validation: `npx jest features/pact/PactProfileScreen.test.tsx features/pact/PactTermsScreen.test.tsx features/pact/InviteEntryScreen.test.tsx features/pact/InvitePreviewScreen.test.tsx`
- [ ] Step 5.6: `features/checkin/VerdictLine.tsx:42-52` and `features/checkin/WeekProgress.tsx:31-38`: the outer `View` becomes `accessible` with role `text` and a joined label from an `a11y` template (verdict + reason; progress phrase), children unchanged visually; `CheckInPanel.tsx:112` started/ended line adds `useAnnounce`
  - Why: user requirement (statuses: verdicts, progress); research §Evidence `VerdictLine`, `WeekProgress`, `CheckInPanel.tsx:112`
  - Success: `getByLabelText` finds the joined phrase in `components.test.tsx`; helper passes
  - Validation: `npx jest features/checkin`
- [ ] Step 5.7: `features/verify/VerifyScreen.tsx:129` (`verify-done`) and `features/rescue/RescueScreen.tsx:67,138` (sending, done) add `useAnnounce`; fix any gap the helper reports in `PendingVerify.tsx`, `RescueRowItem.tsx`, `RescueOffers.tsx` (labels and targets only; no announcement in `RescueOffers`, which renders on Today)
  - Why: research §Evidence `VerifyScreen.tsx:129`, `RescueScreen.tsx:67,138`; Adjacent Code (routes test count)
  - Success: helper passes; owner negative controls in those tests still pass
  - Validation: `npx jest features/verify features/rescue`
- [ ] Step 5.8: Fix any further gap Phase 6 reports in `AgeScreen.tsx`, `DevSignInScreen.tsx`, `components/*` by the same means (label, role, `MIN_TARGET`, `LINK_SLOP`), and nothing else
  - Why: user requirement (every interactive element)
  - Success: no helper failure in any in-scope test
  - Validation: `npm test -w @cotraining/mobile`

### [ ] Phase 6: Helper use in every in-scope test

<!-- parallelizable: false -->

- [ ] Step 6.1: In each test listed under "Files this plan touches → Modified (tests)", call `expectAccessibleControls()` and `expectTextScales()` after each rendered state (loading, loaded, error, saved, busy, empty as the test already renders them), and `expectHeader()` on each full screen; where a test mocks `expo-router` `Link`, make the mock forward its props (`({ children, href, ...rest }) => <Text accessibilityRole="link" testID={...} {...rest}>`) so label and `hitSlop` reach the host
  - Why: user requirement (use it in each in-scope screen's test); research §Evidence "Test seams"
  - Success: every in-scope screen test imports `lib/testing/a11y` (`grep -L "testing/a11y"` over the listed tests prints nothing)
  - Validation: `npm test -w @cotraining/mobile`
- [ ] Step 6.2: Add to `SettingsScreen.test.tsx` and `CheckInPanel.test.tsx` one iOS announcement assertion each (spy `AccessibilityInfo.announceForAccessibility`, `mockClear`, `Platform.OS = 'ios'`): no call on mount, one call with the saved/started text after the action
  - Why: user requirement (announcements); research Open Decision 1
  - Success: tests pass
  - Validation: `npx jest features/settings/SettingsScreen.test.tsx features/checkin/CheckInPanel.test.tsx`

### [ ] Phase 7: Docs and records

<!-- parallelizable: false -->

- [ ] Step 7.1: `apps/mobile/AGENTS.md` Conventions: amend line 92 to "`LiveAnnouncer` is the camera state's only announcer; screens announce their own state changes through `components/announce.ts` (`useAnnounce`, `skipInitial`), never on mount"; add a bullet: every screen test calls `expectAccessibleControls`, `expectTextScales`, `expectHeader` from `lib/testing/a11y.ts`; controls take `MIN_TARGET` or `LINK_SLOP`; no `numberOfLines`, `allowFontScaling={false}` or Animated builder outside `streak-motion.tsx`
  - Why: CLAUDE.md non-negotiable 7 (docs ship with the code); research Open Decision 1
  - Success: the text is present
  - Validation: `grep -n "announce.ts\|testing/a11y" apps/mobile/AGENTS.md`
- [ ] Step 7.2: `docs/DECISIONS.md`: add `## W8 decisions (slice wp8-a11y-pass-1, 2026-12-27)` before `## David's decisions`, recording: the announce helper and the amended rule; min-size policy (shared `minHeight` for chips, checkbox, input, button; `hitSlop` for inline links); how the helper computes the hit area and its width limitation; dynamic-type proof is structural, the device check at the largest size in both languages (AC-8.7, E8-6) stays David's; Danish `a11y` strings await David's read; the motion guard's scope
  - Why: task file ownership; research Open Decisions 1-5
  - Success: the section exists once
  - Validation: `grep -c "W8 decisions (slice wp8-a11y-pass-1, 2026-12-27)" docs/DECISIONS.md` prints 1
- [ ] Step 7.3: Changes log `.rpi-tracking/changes/2026-12-27/wp8-a11y-pass-1-changes.md`: a `## Pass 2 input` section copying research §"Out-of-scope findings for pass 2" plus anything found while implementing (Today, Plan, streak, recap, `app/_layout.tsx`, the two routes tests, `features/home`), and the visible size change Today and Plan inherit from `ui.styles.chip`
  - Why: user requirement (list what you would change there)
  - Success: the section names each out-of-scope file
  - Validation: (manual verification) review reads the section

### [ ] Phase 8: Validation

<!-- parallelizable: false -->

- [ ] Step 8.1: Run project-wide validation with the slice staged (`git -C C:/dev/af-wt/wp8-a11y-pass-1 add -A apps/mobile docs/DECISIONS.md .rpi-tracking`, staging only, no commit)
  - Commands: `node scripts/check.mjs` (from the repo root; includes mobile lint, typecheck, test); also alone `npx jest components/CameraLivePill.routes.test.tsx features/pact/routes.test.tsx features/today features/plan` from `apps/mobile` to show the out-of-scope tests pass unchanged
  - A mobile jest test that fails once under load: rerun it alone and record it; a `ct_owner` SQLSTATE XX000 pytest failure: wait, rerun, record
- [ ] Step 8.2: Negative controls, each a scratch edit reverted with `git checkout -- <file>` and recorded with its failing output in the changes log: (a) remove `accessibilityLabel` from `ActionButton` in `ui.tsx` → in-scope screen tests fail with the helper's message; (b) set `styles.chip.minHeight` to `MIN_TARGET - 1` → `SettingsScreen.test.tsx` fails; (c) add `allowFontScaling={false}` to `ui.styles.body` text in `Checkbox` → `AgeScreen.test.tsx` fails. Confirm `git status` shows each file restored (verify the verification step)
- [ ] Step 8.3: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 8.4: For anything beyond minor: stop, document in the changes log, hand back to Review
- [ ] Step 8.5: `git -C C:/dev/af-wt/wp8-a11y-pass-1 diff --cached --name-only` lists no path under `services/`, `packages/`, `infra/`, `apps/web`, or any out-of-scope file

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The full repo check is green with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification
- The helper's self-test, including the three negative controls, passes — Command: `npx jest lib/testing/a11y.test.tsx` (in `apps/mobile`) — Traces to: task Verification
- The announce helper and the motion guard pass — Command: `npx jest components/announce.test.tsx components/motion-guard.test.ts` — Traces to: user requirements (announcements, reduced motion)
- The camera announcement count through the real layout is unchanged — Command: `npx jest components/CameraLivePill.routes.test.tsx` — Traces to: research §Evidence "Announce guard facts"
- The catalogues stay complete — Command: `npx jest lib/i18n/catalogues.test.ts` — Traces to: user requirement (copy)
- Every in-scope screen test uses the helper — Command: `grep -L "testing/a11y" <the listed tests>` prints nothing — Traces to: user requirement (helper in each test)
- No `numberOfLines` or `allowFontScaling` in in-scope source — Command: `grep -rn "numberOfLines\|allowFontScaling" components features/auth features/pact features/profile features/settings features/checkin features/verify features/rescue --include=*.tsx | grep -v test` prints nothing — Traces to: user requirement (dynamic type)
- The out-of-scope files are untouched — Command: `git diff --cached --name-only` against the forbidden list — Traces to: task scope

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- No clipped or overlapping text at the largest accessibility text size, both languages, on a device — How to verify: David runs the app on an iPhone with Larger Accessibility Sizes at max, walks each in-scope screen in da and en — Traces to: AC-8.7, E8-6, research Open Decision 5
- VoiceOver reads each in-scope screen in a sensible order, the Field label once, and speaks save, send, done and errors — How to verify: David with VoiceOver on, per screen — Traces to: user requirements (focus order, announcements)
- The Danish `a11y` strings read naturally — How to verify: David reads the new `a11y` block in `lib/i18n/da.ts` — Traces to: research Open Decision 4

## Testing

Characterisation first: the baseline `node scripts/check.mjs` (Step 1.1) records the existing behaviour, and every existing assertion in the in-scope tests stays; the helper calls are added beside them, never replacing one. The probe (Step 1.2) characterises the host-prop shape before the helper relies on it. Suites: the mobile jest suite through `node scripts/check.mjs` (lint, typecheck, test), plus the out-of-scope route, Today and Plan tests run unchanged to show the shared-style change breaks nothing there. Negative controls: in `lib/testing/a11y.test.tsx` (unlabelled pressable, sub-44 pt target, `allowFontScaling={false}`, missing role, icon-only without width), in the motion guard (scratch `Animated.timing`), and against the real screens (Step 8.2), each reverted with `git checkout --` and confirmed restored.

Why it was not caught: N/A - change task; no defect escaped a test, the check did not exist.

## Falsifiable Verification

- Every interactive element in an in-scope screen has a label, a role and a 44 pt computed target. Fails when: any in-scope screen test reports `expectAccessibleControls` offenders, or Step 8.2 (a)/(b) edits leave those tests green
- The helper rejects an unlabelled pressable, a sub-44 pt target and unscalable body text. Fails when: any negative-control case in `lib/testing/a11y.test.tsx` does not throw
- No in-scope screen announces on mount, so the camera announcer stays the only speaker on route `/`. Fails when: `components/CameraLivePill.routes.test.tsx` reports a call count other than 1 then 2
- Screens announce their own state changes on iOS. Fails when: the Step 6.2 assertions see zero calls after save/start, or a call on mount
- In-scope text scales and wraps. Fails when: the `numberOfLines|allowFontScaling` grep prints a line, or `expectTextScales` reports an offender
- Motion stays inside the reduced-motion hook. Fails when: the motion guard passes with a scratch `Animated.timing` added to an in-scope screen
- The catalogue stays complete in both languages. Fails when: `lib/i18n/catalogues.test.ts` reports a missing, unused or literal string

## Bug Class and Guard

N/A - change task, not a bug fix; the helper is itself the mechanical guard for the class named in the recurrence verdict.

## Risks

- The helper's detection misses a host shape (e.g. RNTL v14 strips `onPress`) — Mitigation: Step 1.2 probe; the self-test's negative control (a) must throw before any screen relies on it
- The conservative hit-area rule forces `minHeight` on controls already about 51 pt (ActionButton) — Mitigation: adding `minHeight: MIN_TARGET` to a control already taller changes nothing visible; recorded as a W8 decision
- Raising `ui.styles.chip` and `input` changes Today and Plan's look slightly while wp6-streak-recap-mobile-r2 edits them — Mitigation: no file overlap; their tests run unchanged in Step 8.1; the size change is listed in the changes log for the sibling and pass 2
- An announcement fires on mount and breaks the out-of-scope routes test — Mitigation: `skipInitial` default true; no announcement in `RescueOffers`; Step 8.1 runs the routes test alone
- `ErrorText` announce double-speaks with a screen's own announce of the same failure — Mitigation: screens announce only success/progress lines; errors only through `ErrorText`
- A new `a11y` string with a digit or banned word fails a per-feature `rules.test.ts` — Mitigation: no digit in values; counts through placeholders
- Load from sibling slices flakes a jest test or pytest `ct_owner` — Mitigation: rerun alone, record (task note)

## Open Decisions (resolve before implementing)

All resolved by assumption (unattended run; recorded here and as W8 decisions); none blocks:

- Announcements on iOS through a new `components/announce.ts` with `skipInitial`, and the AGENTS.md rule amended to "the camera state's only announcer" — Recommended: adopt (research Open Decision 1 (a)). Impact if deferred: iOS users miss every save, send and error
- Min-size policy — Recommended: `minHeight: MIN_TARGET` on the shared button, chip, checkbox row and input; `hitSlop` (`LINK_SLOP`) on text links (research Open Decision 2). Impact if deferred: sub-44 pt targets stay
- Pressable detection — Recommended: handler-or-interactive-role detection, confirmed by the Step 1.2 probe; width checked only for controls without text (research Open Decision 3). Impact if deferred: the helper cannot be written
- Accessible name — Recommended: require an explicit `accessibilityLabel` on every interactive host, not text content alone, so the check is one rule. Impact if deferred: links named by their child text pass on some platforms and not others
- Danish label text — Recommended: implementer writes it, David reads it (research Open Decision 4). Impact if deferred: none for the tests
- Dynamic-type proof is structural in jest; the device check stays David's (research Open Decision 5). Impact if deferred: AC-8.7 device evidence stays open

## Out of Scope

- `features/today`, `features/plan`, `features/streak`, `features/recap`, `app/_layout.tsx`, `features/pact/routes.test.tsx`, `components/CameraLivePill.routes.test.tsx` — Reason: wp6-streak-recap-mobile-r2 edits them now; findings go to the changes log for pass 2
- `features/home/HomeScreen.tsx` — Reason: unrouted since W5 decision 11; listed for pass 2 or a clean-up slice
- A visible focus ring and external-keyboard focus — Reason: needs a device check and maybe a token (research §Potential Next Research)
- Voice Control name-contains-text (WCAG 2.5.3) — Reason: a later pass (research §Potential Next Research)
- A device run at the largest text size — Reason: AC-8.7 / E8-6, David's
- `services/`, `packages/`, `infra/`, `apps/web`, any `eas` command, cloud, remote, camera, push, media or realtime code — Reason: task file ownership and D6 bounds
