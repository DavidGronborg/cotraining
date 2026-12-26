<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: research:wp8-shared-components-r2 -->
# Research: wp8-shared-components round 2 (AC-4.11 guard, announcement owner, route-suite timeout)

**Commit:** 98895c4302b1a4c7b58905537637d7ff722f005e
**Branch:** run/wp8-shared-components-r2
**Repo:** wp8-shared-components-r2 (worktree of C:/dev/cotraining)
**Date:** 2026-12-22

Round 2 of slice `wp8-shared-components` (CoTraining W3; decisions cotraining-D6, D8). The round-1 commit is HEAD. The round-1 review (`.rpi-tracking/reviews/2026-12-21/wp8-shared-components-review.md`, rows RT1 to RT39) lists open work: RT21, RT22, RT23/RT33/RT34, RT27. The task names RT1 to RT4, RT8, RT9, RT13, RT16, RT17, RT18 as already fixed at HEAD. This research verifies those, and selects one approach for each open item. No code is written. No install or check was run in this stage (research writes only the artefact); the plan's verification runs `node scripts/check.mjs`.

## Scope and Success Criteria

- Scope in: `apps/mobile` only, plus this slice's section of `docs/DECISIONS.md` (`## W3 decisions (slice wp8-shared-components, 2026-12-21)`, line 258) and `apps/mobile/AGENTS.md`. Out: expo-camera, expo-notifications, any permission, camera/push/realtime code, cloud, remote (D6). Out: the NOTE rows RT5 to RT7, RT10 to RT12, RT14, RT19, RT20, RT24 to RT26, RT28 to RT32, RT37 to RT39 (confirmed observations handed to the device check or accepted design; see Open Decisions for the reasons).
- Assumptions:
  - The task's list of already-fixed items is a claim about the code; each is verified below, not trusted.
  - The `expo-router` in `node_modules` (58.1.1, `node_modules/expo-router/package.json:3`) is the version the app builds with.
  - "iOS announces once, from one owner" means one `announceForAccessibility` call per state change while live, regardless of how many `CameraLivePill` instances are mounted.
- Success criteria for this research:
  - The planner can begin without re-investigating the guard, the announcement path or the route suite.
  - Each open item has one selected fix with cited evidence, and each left item has a reason.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs` exited 2 (it searched the stale worktree `C:/dev/af-wt/wp7-trigger-copy`, listed `prunable`, `fatal: not a git repository`), so the search was run by hand per the skill: `git log --all -i -F --grep` and `-S` for `pageSheet` and `announceForAccessibility` hit only the two round-1 commits of this slice (`98895c4`, `c846dd0`), which are the earlier round of the same slice and hold the guard and the announce code this round amends, not the round-2 change; `git branch -a --list "*wp8-shared*"` shows only `run/wp8-shared-components` and this branch; `git worktree list` shows no other worktree on this slice.
- Task kind: change - STAGE-INPUT `taskKind` is `change`: it hardens an existing guard, announcement path and test.
- Premise: CONFIRMED - each claim the task rests on is cited under Evidence: the guard's presentation regex omits two presentations (`modal-guard.test.ts:24-25`, versus the router's list `stackPresentation.js` lines 9-17); the guard scans three directories (`modal-guard.test.ts:11`); two pills mount with a `LiveAwareModal` and each announces on iOS (`LiveAwareModal.tsx:21-22`, `CameraLivePill.tsx:37-40`); the route suite has no timeout (`jest.config.js`, `CameraLivePill.routes.test.tsx` has no `setTimeout`). The nine "fixed" items are confirmed fixed below.

## Research Questions

1. Is each of RT1 to RT4, RT8, RT9, RT13, RT16, RT17, RT18 fixed at HEAD?
2. Which presentations does expo-router treat as modal, and can the guard take them from one list (RT21)?
3. What does the guard scan today, and what should it scan (RT22)?
4. How do the pills announce today, and what is one owner that works with a `LiveAwareModal` open (RT23, RT33, RT34)?
5. Why does the route suite flake, and where does an explicit timeout go (RT27)?

## Selected Approach

Four edits, all inside `apps/mobile`, plus the DECISIONS and AGENTS text.

1. **RT21: one list, taken from expo-router.** In `components/modal-guard.test.ts` replace the hand-typed alternation with a `MODAL_PRESENTATIONS` array of the seven values (`modal`, `transparentModal`, `fullScreenModal`, `formSheet`, `pageSheet`, `containedModal`, `containedTransparentModal`) and build `MODAL_PRESENTATION` from it (quote styles `'`, `"` and a backtick). Add a drift test that reads the installed `expo-router/build/utils/stackPresentation.js`, extracts its `MODAL_PRESENTATIONS` array and expects the guard's list to equal it, so a router that adds a presentation fails the chain. Add `it.each(MODAL_PRESENTATIONS)` self-checks: a route option with that presentation is flagged (one test per presentation), and `presentation: 'card'` is not.
2. **RT22: scan the whole workspace, not three named directories.** Replace `SCANNED = ['app','features','components']` with a recursive scan of `apps/mobile` that skips `node_modules`, `dist`, `.expo`, `ios`, `android` and `.test.` files. That covers `lib/`, `types/`, `modules/` (ADR-04, later) and the root `*.ts` files, with no list to forget. The "scan is not empty" test keeps its two anchors and adds one under `lib/` and one under `types/`. The namespace, `require` and js/jsx parts of RT22 are already done at HEAD (see Q1).
3. **RT23/RT33/RT34: one announcer, mounted once.** Move the iOS `announceForAccessibility` effect out of `CameraLivePill` into a new prop-less `components/LiveAnnouncer.tsx` that renders `null`, and mount it once in `app/_layout.tsx` beside the root pill. The pill keeps `accessibilityLiveRegion` (Android) and its value. A `LiveAwareModal` mounts only the pill, so opening a modal cannot re-announce and a state change is announced once. Tests: a `LiveAnnouncer` test takes over the two announce tests now in `CameraLivePill.test.tsx:106-129` (iOS announces once per change; Android never calls it); `LiveAwareModal.test.tsx` gains a test that renders the announcer and a `LiveAwareModal` together, with `Platform.OS` `ios`, asserts two labelled pills are mounted, and expects exactly one `announceForAccessibility` call per state change and none when the modal opens; the route suite gains one iOS case that asserts one call through the real root layout. `modal-guard`-style rule in AGENTS: the announcer is mounted only in `app/_layout.tsx`.
4. **RT27: explicit timeout.** Add `jest.setTimeout(ROUTE_TEST_TIMEOUT_MS)` (60 000) at the top of `CameraLivePill.routes.test.tsx`, with a comment giving the measured cold run (about 28 s, review line 41) as the reason. File-level, so a route the next slice adds is covered without editing a test.

**Rationale:** The review rows name exactly these defects, and each fix removes the defect's cause rather than adding a second check. A single list taken from the router (item 1) cannot drift silently; a workspace scan (item 2) cannot miss a directory; one mounted announcer (item 3) makes the "once" a property of the tree and not of how many pills a modal adds; the timeout (item 4) is the minimal change for a failure caused by the default 5 s limit on a 28 s render.

**Pattern reference:** the guard's own style in `modal-guard.test.ts:1-30` (named regex constants, a `violations()` function, self-check cases); `useReducedMotion.ts:1-12` for a small hook-only file; the root layout mount pattern at `app/_layout.tsx:16`.

**Implementation impact (preview, not a plan):**

- `apps/mobile/components/modal-guard.test.ts` (list, drift test, per-presentation cases, workspace scan)
- `apps/mobile/components/LiveAnnouncer.tsx` (new), `LiveAnnouncer.test.tsx` (new)
- `apps/mobile/components/CameraLivePill.tsx` (drop the effect, `Platform` and `AccessibilityInfo` imports, header comment lines 8-9), `CameraLivePill.test.tsx` (move the two announce tests)
- `apps/mobile/app/_layout.tsx` (mount the announcer), `LiveAwareModal.test.tsx`, `CameraLivePill.routes.test.tsx` (timeout, one iOS case)
- `apps/mobile/AGENTS.md` (components row, the pill and guard convention lines), `docs/DECISIONS.md` W3 items 2 and 5 (guard list and scope; announcer owner)

## Evidence

### Codebase

Verification of the items the task lists as fixed (all at commit 98895c4):

- RT1 fixed - `apps/mobile/components/PactBand.tsx:29` the milestone edge is `on-band` ("The halo is a UI line on the band ground: on-band clears 3:1 there in both themes, band-edge does not"); the pair is a `text` row in both themes at `lib/tokens/tokens.contrast.test.ts:21` (`on-band` on `band`, `why` names the halo). Negative control "old halo pair fails the contrast test": the old pair was `band-edge` on `band`; no row for it exists (line 28 is `band-edge` on `surface-page`), so the control means re-adding the row `band-edge` on `band` as `ui` and seeing it fail at 2.24 light (review line 103). The plan runs it.
- RT2 fixed - `tokens.contrast.test.ts:56` row `rescue` on `rescue-soft`, `ui`, "at-risk ring, drawn on the rescue-soft chip".
- RT3 fixed - the row that claimed header labels on `surface-raised` is gone: lines 52-53 describe only the tab bar (`inactive tab label`, `active tab marker and label`); `ScreenHeader` paints `surface-page`.
- RT4, RT9, RT13 fixed - `modal-guard.test.ts:14-24` has `MODAL_REEXPORT`, `WHOLE_IMPORT` (namespace and default) and `RN_REQUIRE`; `:27` `SOURCE = /\.[jt]sx?$/` scans js and jsx; `:62-81` self-check cases for each bypass; `:48-50` and the second `it` cover `RN.Modal`, `ReactNative['Modal']`, `require('react-native').Modal`.
- RT8 fixed - `CameraLivePill.test.tsx` has no reduced-motion test (the only `educed` match is none in the file; the tests at 106-129 are the announce tests).
- RT16 fixed - `components/metrics.ts:15,18` `PILL_OFFSET = space[1]`, `PILL_CLEARANCE = PILL_OFFSET + PILL_RESERVE`; `ScreenHeader.tsx:31` pads `insets.top + PILL_CLEARANCE`; the pill's top is `insets.top + PILL_OFFSET` (`CameraLivePill.tsx:58`) with `minHeight: PILL_RESERVE` (`:73`).
- RT17 fixed (for one pill) - `CameraLivePill.tsx:37-40` calls `AccessibilityInfo.announceForAccessibility(words)` on iOS; the new defect with two pills is RT23.
- RT18 fixed - `grep reset lib/live/live-store.ts` finds nothing; `endLive` is the one end path.

Open items:

- RT21 - `modal-guard.test.ts:24-25` `/presentation\s*:\s*['"](?:modal|formSheet|transparentModal|containedModal|fullScreenModal)['"]/` lists five. `node_modules/expo-router/build/utils/stackPresentation.js:9-17` `MODAL_PRESENTATIONS` lists seven: also `pageSheet` and `containedTransparentModal`. `getModalRoutesKeys.js:15` treats the same seven as modal for the native stack. So a route with `pageSheet` or `containedTransparentModal` passes the guard today. `modal-guard.test.ts:2` header comment and DECISIONS item 2 (`docs/DECISIONS.md:262`) repeat the five-value list and must change with the code.
- RT22 - `modal-guard.test.ts:11` `SCANNED = ['app', 'features', 'components']`. `apps/mobile` also holds `lib/`, `types/` and root `.ts` files (`ls apps/mobile`); `grep -rln "Modal\|presentation"` over `lib types app features` finds none today, so the widened scan passes on the current tree. The "scan is not empty" test is at the end of the file and checks two paths.
- RT23/RT33/RT34 - `LiveAwareModal.tsx:21-22` renders `<CameraLivePill />` inside `Modal`; `app/_layout.tsx:16` keeps the root `<CameraLivePill />` mounted. `CameraLivePill.tsx:37-40` effect `[status, words]` runs per mounted pill, so on iOS: opening a modal mounts a second pill, whose first effect announces the current words again; each later change calls announce twice. `LiveAwareModal.test.tsx` (58 lines) has three tests and never reads `AccessibilityInfo`, so a duplicate passes (RT34). `CameraLivePill.test.tsx:106-129` tests one pill only.
- RT27 - `jest.config.js` is `preset: 'jest-expo'` with no `testTimeout`; `CameraLivePill.routes.test.tsx` has no `setTimeout`; the suite renders the real `app/` per route through `renderRouter` (three tests per route, `:90-121`). Review line 41 records a cold run of about 28 s and one failure in 282 under load.

### External

- No external source used. The expo-router list is read from the installed package in `node_modules` (version 58.1.1), not from the web.

### Conventions Observed

- Guards are source-text jest tests in `components/` with a `violations()` function and self-checks (`modal-guard.test.ts`; `lib/live/live-store.test.ts` reads source for the D6 rule).
- Route files under `app/` only re-export screens; route-level tests live in `components/` (`apps/mobile/AGENTS.md`, Conventions).
- The pill is "mounted only in `app/_layout.tsx` and inside `LiveAwareModal`, never per screen, and takes no props" (`apps/mobile/AGENTS.md`); the announcer follows the same shape.
- A source-text test folds `\r\n` first (`modal-guard.test.ts` `violations`, line `text = source.replace(/\r\n/g, '\n')`).
- A test that asserts native-module calls resets `jest-expo`'s `AccessibilityInfo` mock (`CameraLivePill.test.tsx:109,124` `announce.mockClear()`) and uses `jest.replaceProperty(Platform, 'OS', ...)`.

## Alternatives Evaluated

### Alternative A: import `isModalPresentation` from expo-router's build

- Summary: the guard calls the router's own function on each literal presentation.
- Pros: no second list.
- Cons: `expo-router/build/utils/stackPresentation` is not in the package's `exports` map as far as read (`package.json:55-75` lists `.`, `./internal/*`, `./build/Route`, ...); a deep import is unsupported and may break on a router upgrade or resolve to `src` under the `expo-source` condition.
- Rejected because: the drift test gives the same protection (it fails when the router's list changes) without a deep import into production-adjacent code. The plan must confirm how `require.resolve('expo-router')` resolves under jest-expo (it may point at `src/`, so the test finds the package root from the resolved path and reads `build/utils/stackPresentation.js` by file).

### Alternative B: deny everything but `presentation: 'card'`

- Summary: flag any `presentation` key whose value is not the literal `card`, which also catches a variable.
- Pros: closes the "set through a variable" gap (RT37, RT39).
- Cons: false positives on unrelated uses of the word; `containedModal`-style non-modal values do not exist in the router's list, but the router could add a non-modal value; a spread of `options` from elsewhere is still invisible.
- Rejected because: the review accepted that gap as documented and handed to the device test (RT37, RT39 are NOTE); it is a scope growth the review did not ask for. Recorded under Potential Next Research.

### Alternative C: announce from the modal pill only, or de-duplicate in the pill (module-level "last announced" ref)

- Summary: keep the effect in the pill; a module variable stores the last announced words so a second pill skips.
- Pros: no new component or mount.
- Cons: module state outlives tests and renders (the same hazard the store reset removed, RT18); the pill's behaviour then depends on mount order; `LiveAwareModal`'s pill would still re-announce after the root pill's words change if the order of effects differs.
- Rejected because: one owner mounted once is deterministic and testable by counting calls; global dedupe state is not.

### Alternative D: give the pill an `announce` prop, true only for the root pill

- Summary: the pill stays the owner; the layout passes `announce`.
- Pros: no new file.
- Cons: breaks "takes no props", the property that stops a caller hiding or restyling the pill (`CameraLivePill.tsx:1-3`); the modal wrapper could pass the wrong value.
- Rejected because: it spends a deliberate AC-4.11 invariant to avoid one small component.

### Alternative E: raise the timeout in `jest.config.js` for every test

- Summary: `testTimeout: 60000` globally.
- Pros: one line.
- Cons: hides a hang in every other suite for 60 s.
- Rejected because: RT27 names this suite only; a file-level `jest.setTimeout` is local and explicit.

## Open Decisions for the User

None block the plan; each is taken on the recommendation and logged in the plan's assumptions.

- Android double announcement with a modal open - the root pill and the modal pill both carry `accessibilityLiveRegion="polite"`; RT23 and RT33 describe iOS. Whether TalkBack speaks both pills under a native modal window is a device question. Recommendation: leave it, record it in DECISIONS item 5 as an AC-4.11 device-check item (the announcer fix is iOS-only by design).
- NOTE rows left unfixed - RT5, RT29 (dark theme needs `useTheme()`), RT6, RT19, RT30, RT31, RT38 (paint order, shadow, safe-area, reading order: only the AC-4.11 device test on a development build can decide), RT7, RT24, RT25, RT26 (design accepted or later screens' slice), RT10 to RT12, RT14, RT20, RT28, RT32 (observations; no defect), RT37, RT39 (documented limit of a source-text guard). Dismissed at review: RT15, RT35, RT36. Recommendation: leave all, as the review did.
- The timeout value - 60 s against a 28 s cold run. Recommendation: 60 s; a larger value only hides a hang.

## Potential Next Research

- A guard that denies any `presentation` other than `card` - Reason: closes the variable gap (Alternative B). Reference: review RT37, RT39.
- The AC-4.11 device test on a development build - Reason: native modal and sheet paint order, reading order, TalkBack behaviour with two pills, shadow from elevation 1000. Reference: DECISIONS W3 items 2, 5, 11; RT6, RT19, RT30, RT31, RT38.
- Dark-theme contrast for the pill and the band strokes when `useTheme()` lands - Reason: RT5, RT29, RT36. Reference: `tokens.contrast.test.ts`.
