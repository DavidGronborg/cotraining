<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp8-a11y-pass-1 | agent: research:wp8-a11y-pass-1 -->
# Research: CoTraining accessibility pass 1 (slice wp8-a11y-pass-1)

**Commit:** d5c9e200515b60ffe5fadc575cd625226dde8258
**Branch:** run/wp8-a11y-pass-1
**Repo:** cotraining (external repository, worktree `C:/dev/af-wt/wp8-a11y-pass-1`)
**Date:** 2026-12-27

CoTraining BUILD wave W8d, WAVE-PLAN row W14, SPEC AC-8.7 (labels, focus order and dynamic type; every animation has a reduced-motion version), decisions cotraining-D6 (synthetic, no cloud) and cotraining-D8 (manual check-in). The built mobile screens carry some accessibility props, added slice by slice, but nothing checks them as a whole and no shared test helper exists. This research maps what is there, what is missing in the in-scope features, and how to assert "label, role, 44 pt" in a jest-expo test that has no layout engine. Paths below are relative to `apps/mobile/` unless they start with `docs/`.

## Scope and Success Criteria

- Scope in: features auth (welcome, age, sign-in via `ui.tsx`, dev sign-in), pact (invite entry, invite preview, terms, pact profile), profile, settings, checkin (CheckInPanel, VerdictLine, WeekProgress), verify, rescue, and `components/`. New: a test helper `lib/testing/a11y.ts`, a shared announce helper, a `W8 decisions (slice wp8-a11y-pass-1, 2026-12-27)` section in `docs/DECISIONS.md`, an AGENTS.md update, a new copy block in `lib/i18n/da.ts` and `en.ts`.
- Scope out (wp6-streak-recap-mobile-r2 is editing them): `features/today`, `features/plan`, `features/streak`, `features/recap`, `app/_layout.tsx`, `features/pact/routes.test.tsx`, `components/CameraLivePill.routes.test.tsx`. Findings there go to the changes log as pass-2 input (list at the end of Evidence). Also not in the task's scope list: `features/home` (unrouted since W5 decision 11; `features/home/HomeScreen.tsx:34,57` have two Pressables with roles but no labels or 44 pt floor), and `features/plan/CheckInEntry.tsx`/`features/rescue/RescueOffers.tsx` live in out-of-scope or mixed directories (RescueOffers is in the in-scope rescue feature; it renders on Today).
- No visual redesign: tokens and shared components only. D6 bounds: no camera, push, media, realtime, cloud, remote; no `eas`.
- Assumptions:
  - The `ui.tsx` shared controls are in scope (features/auth) although Today and Plan also import them; a change there reaches those screens, which is intended and is the cheapest fix. It touches no out-of-scope file.
  - "Largest accessibility size" cannot be rendered in jest; the test proxy is structural (no `allowFontScaling={false}`, no `numberOfLines` or fixed `height` that clips text, wrapping rows). The on-device check is AC-8.7 / E8-6 and stays David's.
  - Where no catalogue line says otherwise, the Danish label text is written by the implementer and awaits David's read, as in W7 check-in-mobile decision 10.
- Success criteria for this research:
  - The planner can write steps without re-investigating which controls fall under 44 pt, which statuses lack an announcement, or how the helper detects a pressable.
  - The selected approach cites evidence for each of the eight task items (labels and roles, focus and reading order, headers, 44 pt, dynamic type, announcements, reduced motion, the helper).

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp8-a11y-pass-1 --term a11y --term accessibilityRole --term "testing/a11y" --repo C:/dev/af-wt/wp8-a11y-pass-1` exited 1 with 71 hits, all dispositioned: 13 pickaxe hits are earlier feature commits (wp0-web-static "a11y" in web markup, e03f729, bc9880e, 36e7027, 000001b, 4c9e607, 6aa9475, 0d60986, e8843ec, 98895c4, c846dd0, f958906) that added `accessibilityRole` to their own screens: related, not this change; the head-file and worktree-file hits are the plan, research and changes logs of those slices (and the sibling slice wp6-streak-recap-mobile-r2's plan mentioning "a11y", unrelated and out of scope); the one hit for `testing/a11y` is none. No commit, branch (`git branch -a --list "*wp8-a11y*"` finds only this run's branch) or worktree holds an a11y pass or a `lib/testing/a11y` file.
- Task kind: change - STAGE-INPUT `taskKind`; the task hardens existing screens and adds a test helper.
- Premise: CONFIRMED - each claim the task rests on, at commit d5c9e20:
  1. Accessibility props exist but are unchecked as a whole: `lib/testing/` holds only `fixtures.ts` (`git ls-files lib/testing` prints one file); no jest test asserts a label, a role and a size per pressable (grep of `*.test.ts*` for `hitSlop|MIN_TARGET` finds only the PactTermsScreen target and ScreenHeader/TabBar tests' own props).
  2. `allowFontScaling` is not disabled anywhere: `grep -rn "allowFontScaling|maxFontSizeMultiplier" apps/mobile` (excluding node_modules) returns no source line.
  3. No shared announce helper exists besides the camera one: the only non-test caller of `announceForAccessibility` is `components/LiveAnnouncer.tsx:24`.
  4. Reduced motion has one hook: `components/useReducedMotion.ts:10-27`; the only animation is `components/streak-motion.tsx` (read by PactBand and StreakChip); `features/pact/Skeleton.tsx:2` states it has no animation.
  5. The 44 pt floor constant exists: `components/metrics.ts:6` `MIN_TARGET = 44` (UX-SPEC 12), used by `ScreenHeader.tsx:61,64,70`, `TabBar.tsx:59-60`, `PactTermsScreen.tsx:156` and `CameraLivePill.tsx:69` (`minHeight: PILL_RESERVE`).

## Research Questions

1. Which interactive elements and meaningful statuses in scope lack a label, a role, a header mark, a 44 pt target, or an announcement?
2. How does a jest-expo + RNTL test assert "every pressable has a label, a role and a minimum hit area" with no layout engine?
3. How does a screen announce on iOS, where `accessibilityLiveRegion` does nothing, without breaking the camera announcer's single-owner rule and its tests?
4. Which dynamic-type hazards exist (clipping, fixed heights, `numberOfLines`)?
5. Where do reduced-motion and focus order stand?
6. Which catalogue shape do new strings take, so `lib/i18n/catalogues.test.ts` stays green?

## Selected Approach

**One shared helper pair, three shared-control fixes, per-screen test use.** (a) `lib/testing/a11y.ts` with `expectAccessibleControls(root)` (every interactive host element has an accessible name, a role and a computed hit area of at least `MIN_TARGET`), `expectTextScales(root)` (no `allowFontScaling={false}`, no `maxFontSizeMultiplier` below a floor, no `numberOfLines` on body text outside a named allow-list) and `expectHeader(root)` (at least one `header` role), each with a self-test file holding the three negative controls. (b) Fix the sub-44 pt controls once, in the shared pieces: `features/auth/ui.tsx` (chip, Checkbox row, Field input, link, ActionButton) and the inline link rows in `SettingsScreen`, `AccountBar`, `WelcomeScreen`, plus drop the `numberOfLines={2}` clip in `ScreenHeader`. (c) One announce helper in `components/` (`announce(message)` and `useAnnounce(message, { skipInitial })`) for iOS, gated on `Platform.OS === 'ios'` as `LiveAnnouncer` is, used for the status changes a screen reader would otherwise miss; Android keeps `accessibilityLiveRegion`. Each in-scope screen's test calls the helpers on every state it renders.

**Rationale:** The defects cluster in a handful of shared styles, so fixing `ui.tsx` once reaches every screen (and Today and Plan for free) with a small diff, which matches "tokens and shared components only". A structural helper is the only thing jest can check, since RNTL renders no layout; it must compute the hit area from style and `hitSlop` rather than measure it. Announcements follow the one working precedent (`LiveAnnouncer`, iOS only, `Platform.OS` gate), with a `skipInitial` guard so a screen that mounts already in an error state does not speak and the camera route test's call count stays at 1.

**Pattern reference:** `components/LiveAnnouncer.tsx:15-26` (iOS announce through `AccessibilityInfo`, effect on change); `components/metrics.ts:6` (`MIN_TARGET`); `features/pact/PactTermsScreen.tsx:156` (a chip raised to the floor with `minWidth`/`minHeight: MIN_TARGET`); `features/settings/SettingsScreen.test.tsx:60-76` (a tree walk over host props that the helper generalises); `features/auth/ui.tsx:25-35` (a control carrying role, label and state).

**Implementation impact (preview, not a plan):**

- New: `lib/testing/a11y.ts`, `lib/testing/a11y.test.ts` (three negative controls plus positive cases), `components/announce.ts` (+ test).
- Changed: `features/auth/ui.tsx` (min size on button, chip, checkbox row, input, link; `Checkbox` row and `Field`); `components/ScreenHeader.tsx` (no `numberOfLines`); `features/settings/SettingsScreen.tsx` (policy rows, profile link, the saved toast, announce); `features/profile/AccountBar.tsx` (three links to the floor, accessible names); `features/profile/ProfileScreen.tsx` (language chips get `accessibilityLabel`, the saved line a live region and announce, the loading row); `features/auth/WelcomeScreen.tsx` (dev link and the "not configured" lines); `features/checkin/CheckInPanel.tsx`, `features/verify/VerifyScreen.tsx`, `features/rescue/RescueScreen.tsx` (announce the done and sending lines); `features/checkin/WeekProgress.tsx` and `VerdictLine.tsx` (one accessible group with a joined label so the verdict reads as one phrase); `features/pact/PactProfileScreen.tsx` (headers for the section titles); `lib/i18n/da.ts` and `en.ts` (an `a11y` block); every in-scope screen test (call the helpers); `AGENTS.md`; `docs/DECISIONS.md` (the W8 section).
- Untouched: `services/`, `packages/`, `infra/`, `apps/web`, and the out-of-scope files.

## Evidence

### Codebase

Controls and their sizes (UX-SPEC 12: 44 by 44 pt; the helper's expected minimum is `components/metrics.ts:6`). Heights are estimates from tokens: `space[2]` 8 pt, `space[4]` 16 pt, `space[5]` 24 pt (`lib/theme.ts:14-18`), `fsSmall` 15 pt (`lib/tokens/source.ts:236-245`, `REM` 16), a default text line about 1.2 times the size.

- `features/auth/ui.tsx:25-35,119-130` ActionButton: role, label and `disabled`/`busy` state present; padding `space.m` twice (32 pt) plus a body line (about 19 pt), so about 51 pt: at or above the floor, but unguarded (no `minHeight`). OK today.
- `features/auth/ui.tsx:44-54,122-128` Checkbox: role `checkbox`, label, `checked` state present; the row is `alignItems: 'center'` with a 24 pt box and a body line, no padding: about 24 pt tall. **Under 44 pt.** Used by AgeScreen (`AgeScreen.tsx:30`) and DevSignInScreen.
- `features/auth/ui.tsx:60-63,134-137` Field: `accessibilityLabel={label}` present, a visible `Text` label above it that is not hidden from the reader (read twice); the input is `space.s` padding twice (16 pt) plus a body line: about 35 pt with the 1 pt border. **Under 44 pt.** Used by profile, dev sign-in, invite entry, verify dispute.
- `features/auth/ui.tsx:138-144` chip (language chips, term targets): `space.s` padding twice plus a label line (`fsSmall`): about 34 pt. **Under 44 pt.** `PactTermsScreen.tsx:156` already adds `minWidth`/`minHeight: MIN_TARGET` locally. `SettingsScreen.tsx:90-103` and `ProfileScreen.tsx:76-90` do not.
- `features/auth/ui.tsx:156` link style: a text line only (about 18 pt). **Under 44 pt** on `WelcomeScreen.tsx:123` (dev link), `SettingsScreen.tsx:122` (profile link), `SettingsScreen.tsx:61` (policy link row, `ui.block` has no padding), and `AccountBar.tsx:20,24,27` (three links, style `styles.link`; role `link` set, no label).
- `features/profile/ProfileScreen.tsx:76-83` language chips: role and `selected` state, but no `accessibilityLabel` (the name comes from the child text; `SettingsScreen.tsx:92` does set a label). `ProfileScreen.tsx:101` the "saved" line has no live region or announcement; Settings has one (`SettingsScreen.tsx:109`).
- `components/ScreenHeader.tsx:35-45` back button: role, label `nav.back`, 44 pt (`:64`), `hitSlop`: OK. `:46` the title has `accessibilityRole="header"` but `numberOfLines={2}`: at the largest accessibility size a long title is cut off. Hazard.
- `components/TabBar.tsx:23-40` tablist and tab roles, labels, `selected` state, 44 pt: OK.
- `components/CameraLivePill.tsx:41-49` role `text`, label, `accessibilityValue`, `accessibilityLiveRegion="polite"`, `minHeight` 44, `pointerEvents="none"`; iOS speech from `LiveAnnouncer.tsx:15-26`. OK; `words` text has `fontSize` only, wraps.
- `features/auth/ui.tsx:65-72` ErrorText: `accessibilityRole="alert"`. React Native documents no iOS announcement for it, and `accessibilityLiveRegion` is Android-only; `ErrorText` has neither a live region nor an announce call. A sign-in, save or send failure that appears after a tap is silent on iOS.
- `features/auth/ui.tsx:75-83` Screen title: `accessibilityRole="header"`: OK. Section titles in `features/pact/PactProfileScreen.tsx:153,217` (`checkin.weekTitle`, `pactProfile.members`) and `SettingsScreen.tsx` (`settings.language`, `settings.policies`) are plain `Text` with the label style, not headers.
- `features/pact/Skeleton.tsx:23` loading: `accessible`, role `progressbar`, label: OK. `ProfileScreen.tsx:146-147`, `SettingsScreen.tsx` and `HomeScreen.tsx:23-24` use `ActivityIndicator` beside a text line; they read as two elements and nothing announces the finish.
- `features/checkin/CheckInPanel.tsx:112` "started"/"ended" line has `accessibilityLiveRegion="polite"` (Android only); `VerifyScreen.tsx:129` (`verify-done`), `RescueScreen.tsx:67,138` likewise; `SettingsScreen.tsx:109` the same. None calls an iOS announcement.
- `features/checkin/VerdictLine.tsx:42-52`, `WeekProgress.tsx:31-38`: each is a `View` of two or three `Text` lines read as separate elements ("Verified", reason...). The verdict is text, not colour, so meaning is carried; grouping into one accessible element with a joined label is an improvement, not a defect.
- `features/auth/DevSignInBanner.tsx:14` role `text` on the strip: fine.
- Reduced motion: `components/useReducedMotion.ts:10-27` and `components/streak-motion.tsx`; the only animation, covered by `components/streak-motion.test.tsx` (spies on the builders). `Skeleton.tsx:2` has none. No new motion exists in scope, so the slice adds none and adds a test that no in-scope source calls `Animated` outside `streak-motion.tsx`.
- Dynamic type: no `allowFontScaling`, `maxFontSizeMultiplier` or `adjustsFontSizeToFit` in source (grep, all of `apps/mobile`, excluding `node_modules`). Fixed `height` only on non-text marks (`LensMark.tsx:29,35,39`, `PactBand.tsx:136-165`, `Skeleton.tsx:43-46`, `ui.tsx:123` the 24 pt checkbox box). The one clip is `ScreenHeader.tsx:46`. Rows that may overlap at large sizes: `PactTermsScreen.tsx:43` `row` (`flexDirection: 'row'`, `alignItems: 'baseline'`, no `flexWrap`), `ui.tsx:121` `row` with `flexDirection: 'row'` and no wrap (language chips, loading row), `ui.tsx:25` button row with spinner and label.
- Focus and reading order: no `accessibilityElementsHidden`, `importantForAccessibility` or `accessibilityViewIsModal` in source (grep). Reading order follows the render order, which matches the visual order; the pill is mounted in the root layout (`AGENTS.md` Conventions), out of scope. `Field` renders a visible label above an input whose own label repeats it: the text is read twice. The fix is `accessible={false}`/`importantForAccessibility` on the visible label or no label on the input, not both.
- Test seams: tests render through RNTL with `expo-router` mocked: `Link` becomes a `Text` with `accessibilityRole="link"` (`features/settings/SettingsScreen.test.tsx:29-37`), so a helper that only looks at Pressable misses links; the real `Link` also renders a text element. RN 0.88 `Pressable` renders a host `View` with `accessible`, the caller's `hitSlop` and the pressability handlers (`node_modules/react-native/Libraries/Components/Pressable/Pressable.js:276,284`).
- Announce guard facts: `AGENTS.md` (Conventions) names `LiveAnnouncer` as "the only caller of `announceForAccessibility`". The camera tests count calls (`components/CameraLivePill.routes.test.tsx:267-273` expects exactly 1, then 2; `LiveAwareModal.test.tsx:79-88`; `LiveAnnouncer.test.tsx:28-45`). The routes test renders every route through the real layout and is out of scope this pass; a screen that announces on mount would raise its count. Hence `skipInitial` and the AGENTS.md amendment ("the camera state's only announcer").
- Copy: `lib/i18n/catalogues.test.ts:1-25` requires the same keys in `da` and `en`, the same placeholders, non-empty values, every key used by code (a key held in a variable or template counts), and no literal copy in screens or components. `da.ts` blocks start at lines 4 (`home`), 18 (`camera`), 45 (`nav`), 100 (`profile`), 228 (`settings`); `en` is typed as `typeof da`. A new top-level `a11y` block is its own block.

### External

- No external source used. React Native's `Pressable`/`accessibilityLiveRegion` behaviour is read from the installed 0.88.2 package (`node_modules/react-native/Libraries/Components/Pressable/Pressable.js`, `.../View/ViewAccessibility.js` lists the `alert` role); the statement that `accessibilityLiveRegion` is Android-only is the repository's own (`components/LiveAnnouncer.tsx:2-3`). Verified 2026-12-27 by reading the installed files; no web claim is made.
- Environment: `npm ci` ran in the worktree (1430 packages, about 77 s). I did not run the mobile chain (baseline `node scripts/check.mjs` is the implementer's first step). A scratch jest probe to confirm the host-prop shape of a rendered Pressable did not run (the preset resolved outside the package root); the plan keeps that as its first step, see Open Decisions 3.

### Conventions Observed

- Control = role + label + state in one element: `features/auth/ui.tsx:25-35`, `TabBar.tsx:32-40`, `PactTermsScreen.tsx:63-70`, `SettingsScreen.tsx:90-96`.
- 44 pt through `MIN_TARGET` and `minWidth`/`minHeight`, never a raw number: `ScreenHeader.tsx:61-70`, `TabBar.tsx:59-60`, `PactTermsScreen.tsx:156`.
- Live-region text for a changed line, with a test reading the prop: `SettingsScreen.tsx:109` and `SettingsScreen.test.tsx:131`.
- Negative control in each screen's own test (WP9/WP7 control in `SettingsScreen.test.tsx`; AC-8.5 in Today; owner controls in verify and rescue): the helper's three controls follow it.
- A number or word in copy comes from the catalogue by key; `rules.test.ts` per feature fails on a digit or banned word in the copy of check-in, pact and rescue, so new a11y strings in those blocks carry no digit.
- Provenance and tracking: `.rpi-tracking/` inside the worktree; slices commit it with the code.

### Out-of-scope findings for pass 2 (input only; do not edit now)

- `features/plan/SlotPicker.tsx`, `features/plan/SessionRow.tsx` (Move, Approve, Decline keys), `features/plan/PlanScreen.tsx` day and time chips use `ui.chip`: they gain the 44 pt floor free from the `ui.tsx` fix; their own labels and the week's reading order need their own pass.
- `features/today/TodayScreen.tsx` (pending, miss and rescue items), `features/streak/*`, `features/recap/*`: headers, grouped labels for the streak chip and the recap, polite announcements for the refresh result.
- `app/_layout.tsx`: the test sign-in strip and `AccountBar` mount; the held-invite redirect has no announcement; the root has no `lang` handling to check.
- `features/pact/routes.test.tsx` and `components/CameraLivePill.routes.test.tsx`: add `expectAccessibleControls` per route; the second asserts exactly one camera announcement, which any pass-2 announcement must preserve.
- `features/home/HomeScreen.tsx:34,57`: two Pressables without labels or a 44 pt floor, unrouted.

## Alternatives Evaluated

### Alternative A: Per-screen fixes with no shared helper

- Summary: add `minHeight` and labels screen by screen and assert them with ad-hoc `getByRole` checks.
- Pros: no new module.
- Cons: the task asks for a reusable helper; 15 screens would repeat the same assertions; Today and Plan keep the same sub-44 chips.
- Rejected because: the sub-44 pt controls come from three shared styles (`ui.tsx:119-156`), so a per-screen fix repeats a shared defect, and the task names the helper and its negative controls.

### Alternative B: A real layout measurement (a device or a layout test renderer)

- Summary: measure each pressable's rendered frame.
- Pros: exact.
- Cons: jest-expo has no layout engine; a device run is E8-6 and David's; adds a dependency.
- Rejected because: RNTL host elements carry no frames in this chain (tests assert styles and props, `SettingsScreen.test.tsx:60-76`); the helper computes the size from style, `hitSlop` and the text line estimate instead, conservatively, and the device pass stays AC-8.7's.

### Alternative C: Announce every state change through the existing `LiveAnnouncer`

- Summary: extend `LiveAnnouncer` or `lib/live` to speak screen messages.
- Pros: one announcer.
- Cons: `LiveAnnouncer` owns the camera state alone by design (`AGENTS.md` Conventions, `LiveAnnouncer.tsx:4-8`), is mounted once in `app/_layout.tsx` (out of scope), and the store is camera state with a no-network, no-timer rule (`AGENTS.md` Boundaries).
- Rejected because: it would couple screen copy to the camera store and force an edit of the root layout.

### Alternative D: Disable text scaling with a cap (`maxFontSizeMultiplier`) to avoid clipping

- Summary: cap scaling so layouts never overflow.
- Pros: nothing clips.
- Cons: defeats dynamic type, which UX-SPEC 12 requires "to the largest setting"; the task says `allowFontScaling` stays enabled and layouts wrap.
- Rejected because: UX-SPEC 12 (Dynamic type) and the task's own bound.

## Open Decisions for the User

None block the plan. Recorded with a recommendation, to be written as W8 decisions:

1. **Announcements on iOS use a new shared helper and amend the "only caller" rule.** Options: (a) helper in `components/announce.ts`, `skipInitial`, iOS only, AGENTS.md says the camera announcer is the only announcer of camera state; (b) no iOS announcements, live regions only. Recommend (a): without it iOS users miss every save, send and error. The risk is the camera routes test count (Evidence, Announce guard facts); the plan must run it unchanged.
2. **Min-size policy for `ui.chip` and the link style.** Options: (a) raise the shared styles to `minHeight: MIN_TARGET` (visible change: chips and links grow a few points, tokens only); (b) keep the look and extend the hit area with `hitSlop`. Recommend (a) for chips, checkbox row, input and policy rows, and (b) for inline links in a text line (`AccountBar`), because the task says no visual redesign.
3. **How the helper finds a pressable.** Options: (a) host elements that are `accessible` or have an interactive role and an `onClick` or responder handler; (b) a fixed list of roles. Recommend (a) with (b) as the fallback, and the plan's step 1 confirms the host props with a throwaway probe test before the helper is written. The helper computes the target as the larger of the element's own size and size plus `hitSlop`, from flattened style (`width`, `height`, `minWidth`, `minHeight`, padding) and, when no height is set, the text line estimate (`lineHeight`, else 1.2 times `fontSize`); this is conservative on purpose and documented in the helper.
4. **Danish label text** for new `a11y` strings is the implementer's; David reads it.
5. **Dynamic-type proof is structural** in jest; the largest-size check on a device in both languages (AC-8.7, E8-6) stays open for David.

## Potential Next Research

- Pass 2 (the out-of-scope list above) after wp6-streak-recap-mobile-r2 lands — Reason: the files are being edited now. Reference: this artefact, Evidence.
- Focus ring and external-keyboard focus (UX-SPEC 12 "visible focus ring") — Reason: React Native has no cross-platform focus style; needs a device check and maybe a token. Reference: `delivery/cotraining/design/UX-SPEC.md` section 12.
- Voice Control and Switch Control labels (visible label equals the accessible name, WCAG 2.5.3) — Reason: `ActionButton` already repeats its text as the label; the helper can assert name-contains-text in a later pass. Reference: `features/auth/ui.tsx:25-35`.
- `features/home/HomeScreen.tsx` (unrouted) — Reason: delete or fix in a clean-up slice. Reference: W5 decision 11.
