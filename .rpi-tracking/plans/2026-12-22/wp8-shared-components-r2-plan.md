<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: plan:wp8-shared-components-r2 -->
# Implementation Plan: wp8-shared-components round 2 (AC-4.11 guard, one announcer, route-suite timeout)

**Research:** `.rpi-tracking/research/2026-12-22/wp8-shared-components-r2-research.md`
**Date:** 2026-12-22
**Task kind:** change - hardens the round-1 modal guard, the iOS announcement path and the route-level test (STAGE-INPUT `taskKind`)
Recurrence verdict: DOWN - the class "an AC-4.11 guard or announcement silently diverging from what the router and the tree actually do" goes down because the guard's presentation list is pinned to expo-router's own list by a drift test, the guard scans the whole workspace instead of a named directory list, and the announcement has exactly one mounted owner whose call count a test asserts.

Run context: unattended (wf-wave). Worktree `C:/dev/af-wt/wp8-shared-components-r2`, a worktree of the external repository `C:/dev/cotraining`, commit `98895c4` on `run/wp8-shared-components-r2`. The repository's rules are its `CLAUDE.md`, `AGENTS.md`, `apps/mobile/AGENTS.md` and `docs/DECISIONS.md`. The rpi-plan skill was read from the platform; the worktree has no `scripts/plan-sections.mjs`, so the section check runs from the platform with `--root <worktree>`. No Agent tool was available; the plan was written in this context.

## Overview

Close the four open round-1 review items of `wp8-shared-components` (RT21, RT22, RT23/RT33/RT34, RT27) inside `apps/mobile`, and record the ten items found fixed at HEAD with their evidence.

## Objectives

### User Requirements

- "RT21 (the modal guard's presentation pattern must include every presentation expo-router treats as modal, including pageSheet and containedTransparentModal, ideally from one list, with a test per presentation)" — Source: task text
- "RT22 (the guard also catches namespace imports, require and js/jsx files and scans lib)" — Source: task text
- "RT23/RT33/RT34 (iOS announces the pill's state change once, from one owner, using AccessibilityInfo.announceForAccessibility)" — Source: task text
- "RT27 (the route-level suite has an explicit timeout so it does not flake under load)" — Source: task text
- "Treat those as fixed: verify each against HEAD and record the evidence, but do not redo them ... If any of the items listed as fixed turns out still open, fix it too and say so. Record each item you leave with its reason." — Source: task text
- "File ownership: apps/mobile only and this slice's DECISIONS section. No expo-camera, expo-notifications or permission (D6)." — Source: task text
- "Verification: `node scripts/check.mjs` exits 0 with this slice's files staged; negative controls: a route using pageSheet without the pill fails the guard; the old halo pair fails the contrast test." — Source: task text

### Derived Objectives

- The guard's list cannot drift from the router's: a test reads `expo-router/build/utils/stackPresentation.js` and compares — Derived from: research §Selected Approach 1, §Alternative A
- The guard scans every source file of `apps/mobile` (including `lib/`, `types/` and the root config files), not a hand list — Derived from: research §Selected Approach 2, §Evidence RT22
- The pill no longer announces; a prop-less `LiveAnnouncer` mounted once in `app/_layout.tsx` does — Derived from: research §Selected Approach 3, §Alternatives C and D
- The docs that state the old five-value list, the three scanned directories and the pill-as-announcer change with the code (CLAUDE.md rule 7, docs ship with the code) — Derived from: research §Evidence RT21 (`docs/DECISIONS.md:262`), `apps/mobile/AGENTS.md:74-75`
- The ten items listed as fixed are recorded with evidence in the changes log; none is redone — Derived from: research §Evidence (RT1 to RT4, RT8, RT9, RT13, RT16, RT17, RT18 all fixed at `98895c4`)

## Root Cause and Fix

N/A - change: hardening of round-1 work flagged by review, not a defect report with a single root cause.

## Context

### Files this plan touches

- `apps/mobile/components/modal-guard.test.ts` — modify: one `MODAL_PRESENTATIONS` list, the drift test, per-presentation cases, workspace scan, header comment
- `apps/mobile/components/LiveAnnouncer.tsx` — add: the one iOS announcer, prop-less, renders `null`
- `apps/mobile/components/LiveAnnouncer.test.tsx` — add: iOS once per change, Android never, no props
- `apps/mobile/components/CameraLivePill.tsx` — modify: drop the announce effect, the `useEffect`, `AccessibilityInfo` and `Platform` imports; header comment lines 8-9
- `apps/mobile/components/CameraLivePill.test.tsx` — modify: move the two announce tests out; add one test that the pill itself never announces on iOS; drop imports left unused
- `apps/mobile/app/_layout.tsx` — modify: mount `<LiveAnnouncer />` once beside the root pill
- `apps/mobile/components/LiveAwareModal.test.tsx` — modify: one iOS test, announcer plus root pill plus an open `LiveAwareModal`, exactly one call per change and none on opening
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — modify: file-level `jest.setTimeout(ROUTE_TEST_TIMEOUT_MS)`; one iOS case through the real root layout
- `apps/mobile/AGENTS.md` — modify: components row (line 12), the pill line (74), the guard line (75)
- `docs/DECISIONS.md` — modify: this slice's section only (`## W3 decisions (slice wp8-shared-components, 2026-12-21)`), items 2 and 5, plus a new item 12 for round 2
- `node_modules/expo-router/build/utils/stackPresentation.js` — read-only reference (the router's `MODAL_PRESENTATIONS`, 58.1.1)
- `apps/mobile/components/LiveAwareModal.tsx`, `lib/live/live-store.ts`, `lib/tokens/tokens.contrast.test.ts`, `components/PactBand.tsx`, `components/metrics.ts`, `components/ScreenHeader.tsx` — read-only reference (evidence for the fixed items; the contrast test is edited only transiently by the negative control and restored with `git checkout --`)

### Standards to follow

- `C:/dev/af-wt/wp8-shared-components-r2/CLAUDE.md` — commands (`npm ci`, `node scripts/check.mjs`), no secrets, synthetic data
- `apps/mobile/AGENTS.md` — route files under `app/` only re-export screens; route-level tests live in `components/`; the pill takes no props
- Source-text tests fold `\r\n` first (`modal-guard.test.ts` `violations`)
- Native-module spies call `mockClear()` first (jest-expo's `AccessibilityInfo` mock keeps calls) and use `jest.replaceProperty(Platform, 'OS', ...)` (`CameraLivePill.test.tsx:106-129`)
- D6 bounds: no expo-camera, expo-notifications, permission, push, realtime, cloud or remote; no new dependency

### External dependencies

- `expo-router` 58.1.1 (installed, `node_modules/expo-router/package.json`); `./package.json` is in its `exports` map, so `require.resolve('expo-router/package.json')` is a supported way to find the package root
- `jest-expo` preset (`apps/mobile/jest.config.js`), `@testing-library/react-native`, `expo-router/testing-library`

## Adjacent Code

- `apps/mobile/components/LiveAwareModal.tsx:13-19` — renders `<CameraLivePill />` inside the `Modal`; unchanged: once the pill stops announcing, the modal's pill is visual and Android live-region only, which is exactly what removes the iOS duplicate.
- `apps/mobile/components/CameraLivePill.tsx:55` `accessibilityLiveRegion="polite"` — unchanged: Android's path. With a modal open two pills carry it; whether TalkBack speaks both is a device question (Open Decisions).
- `apps/mobile/lib/live/live-store.ts` — read by both pill and announcer through `useLiveStore`; unchanged.
- `apps/mobile/components/CameraLivePill.routes.test.tsx` `toUrl` and `files` — unchanged; the new iOS case reuses `renderRouter(APP, ...)`.
- `apps/mobile/jest.config.js` — unchanged: the timeout is file-level, not global (research §Alternative E).

## Simplest Version Considered

The smallest change: add `pageSheet|containedTransparentModal` to the regex, add `'lib'` to `SCANNED`, keep the pill's effect but skip it inside the modal through a prop, and add `jest.setTimeout`. This plan adds three things to it: the drift test against the router's list (a typed alternation drifts again on the next router release, which is how RT21 happened), a recursive workspace scan instead of a longer list (a list is how RT22 happened), and a separate announcer instead of a prop (a prop breaks the "takes no props" AC-4.11 invariant, research §Alternative D, and a module-level dedupe adds the shared state RT18 removed, §Alternative C).

## Implementation Checklist

### [ ] Phase 0: Setup and evidence of the fixed items

<!-- parallelizable: false -->

- [ ] Step 0.1: Install per `CLAUDE.md` at the worktree root: `npm ci` (and `uv sync --project services/api`, which `check.mjs` needs)
  - Why: task text "The worktree is fresh: install what CLAUDE.md says before running checks"
  - Success: both exit 0; `node_modules/expo-router/build/utils/stackPresentation.js` exists
  - Validation: `npm ci && uv sync --project services/api`
- [ ] Step 0.2: Characterise: run `npm test -w @cotraining/mobile` on the untouched tree and record the pass count in the changes log
  - Why: CLAUDE.md non-negotiable 2 (characterisation before changes)
  - Success: green, count recorded
  - Validation: `npm test -w @cotraining/mobile`
- [ ] Step 0.3: Record in the changes log, one line each, the HEAD evidence for RT1, RT2, RT3, RT4, RT8, RT9, RT13, RT16, RT17, RT18, re-checking each cited line from research §Evidence (`PactBand.tsx:29`, `tokens.contrast.test.ts:21,52-53,56`, `modal-guard.test.ts:14-27,62-81`, `CameraLivePill.test.tsx` has no reduced-motion test, `metrics.ts:15,18`, `ScreenHeader.tsx:31`, `CameraLivePill.tsx:37-40,58,73`, `grep reset lib/live/live-store.ts` empty). If one is not as cited, fix it in this round and say so.
  - Why: task text "verify each against HEAD and record the evidence, but do not redo them"
  - Success: ten lines in the changes log, each with file:line; no edit made for them
  - Validation: (manual verification) — read the cited lines; `grep -n reset apps/mobile/lib/live/live-store.ts` prints nothing

### [ ] Phase 1: The modal guard (RT21, RT22)

<!-- parallelizable: true -->

- [ ] Step 1.1: In `apps/mobile/components/modal-guard.test.ts` replace `MODAL_PRESENTATION` (lines 24-25) with `const MODAL_PRESENTATIONS = ['modal', 'transparentModal', 'fullScreenModal', 'formSheet', 'pageSheet', 'containedModal', 'containedTransparentModal'] as const;` (the router's order) and build `MODAL_PRESENTATION` from it: `new RegExp(String.raw`presentation\s*:\s*['"\`](?:` + MODAL_PRESENTATIONS.join('|') + String.raw`)['"\`]`)`, accepting single, double and backtick quotes
  - Why: RT21; research §Selected Approach 1
  - Success: the regex source names all seven values; no other hand-typed presentation list remains in the file
  - Validation: `npm test -w @cotraining/mobile -- modal-guard`
- [ ] Step 1.2: Add a drift test in the same file: resolve `require.resolve('expo-router/package.json')`, read `<dirname>/build/utils/stackPresentation.js`, extract the array after `MODAL_PRESENTATIONS =` with `/MODAL_PRESENTATIONS\s*=\s*\[([^\]]*)\]/`, parse its quoted strings, and `expect([...MODAL_PRESENTATIONS].sort()).toEqual(routerList.sort())`; also assert the router list is non-empty so a changed file shape fails rather than passes
  - Why: RT21 "ideally from one list"; research §Alternative A (read by file, not a deep import)
  - Success: test passes on 58.1.1; removing `'pageSheet'` from the guard's list fails it
  - Validation: `npm test -w @cotraining/mobile -- modal-guard`
- [ ] Step 1.3: Add `it.each(MODAL_PRESENTATIONS)('flags presentation %s (self-check)', ...)` asserting `violations('app/x/_layout.tsx', "<Stack.Screen options={{ presentation: '<p>' }} />")` has length 1, plus one case each for double quotes and a backtick on `pageSheet`, and a case that `presentation: 'card'` and `presentation: 'containedModalLike'` yield 0
  - Why: RT21 "with a test per presentation"
  - Success: seven named per-presentation tests in the jest output, plus the quote and negative cases
  - Validation: `npm test -w @cotraining/mobile -- modal-guard --verbose`
- [ ] Step 1.4: Replace `SCANNED` and both scan tests with a recursive scan of `ROOT` (`apps/mobile`) that skips directories named `node_modules`, `dist`, `.expo`, `ios`, `android`, and files matching `/\.test\./`, keeping `SOURCE`; the "finds no bare Modal" test title becomes "anywhere in apps/mobile"; the "scan is not empty" test asserts the scanned set contains `components/LiveAwareModal.tsx`, `app/_layout.tsx`, `lib/theme.ts` and `types/expo.d.ts`
  - Why: RT22 "scans lib"; research §Selected Approach 2 (no list to forget)
  - Success: the scan includes `lib/` and `types/` files and root `*.config.*` files; current tree yields no violation (research: only `LiveAwareModal.tsx` and the guard name Modal or presentation)
  - Validation: `npm test -w @cotraining/mobile -- modal-guard`
- [ ] Step 1.5: Update the header comment (lines 1-6) to say the presentation list is expo-router's, pinned by the drift test, and that the scan is the whole `apps/mobile` workspace; the namespace, default, require, re-export and js/jsx parts of RT22 stay as they are (fixed at HEAD, Step 0.3)
  - Why: RT22, CLAUDE.md rule 7
  - Success: the comment names no five-value list and no three directories
  - Validation: (manual verification) — read lines 1-8

### [ ] Phase 2: One announcer (RT23, RT33, RT34)

<!-- parallelizable: true -->

- [ ] Step 2.1: Add `apps/mobile/components/LiveAnnouncer.tsx`: `export function LiveAnnouncer(): null` reading `status` and `indicator` from `useLiveStore` and `t` from `useTranslation`, `words = t(`camera.state.${indicator}`)`, and the effect moved verbatim from `CameraLivePill.tsx:37-40` (`if (status !== 'live' || Platform.OS !== 'ios') return; AccessibilityInfo.announceForAccessibility(words);`, deps `[status, words]`); header comment: AC-4.11, iOS has no live region, mounted only in `app/_layout.tsx`, takes no props, never inside `LiveAwareModal`
  - Why: RT23/RT33 "once, from one owner"; research §Selected Approach 3
  - Success: file exists, takes no props, renders nothing
  - Validation: `npm run typecheck -w @cotraining/mobile`
- [ ] Step 2.2: In `apps/mobile/components/CameraLivePill.tsx` remove the effect (lines 37-40), `useEffect` from the react import, `AccessibilityInfo` and `Platform` from the react-native import, and rewrite header lines 8-9: Android announces through this pill's `accessibilityLiveRegion`; iOS through `LiveAnnouncer`, mounted once in the root layout
  - Why: RT23 (each mounted pill announced); research §Evidence
  - Success: `grep -n announceForAccessibility apps/mobile/components/CameraLivePill.tsx` prints nothing; lint has no unused import
  - Validation: `npm run lint -w @cotraining/mobile`
- [ ] Step 2.3: In `apps/mobile/app/_layout.tsx` import `LiveAnnouncer` and render `<LiveAnnouncer />` once, directly before `<CameraLivePill />` (the pill stays last, DECISIONS item 11)
  - Why: research §Selected Approach 3 (mount once, beside the root pill)
  - Success: `_layout.tsx` contains exactly one `<LiveAnnouncer />`; the pill is still the last child
  - Validation: `npm test -w @cotraining/mobile -- CameraLivePill.routes`
- [ ] Step 2.4: Add `apps/mobile/components/LiveAnnouncer.test.tsx` with the two announce tests moved from `CameraLivePill.test.tsx:106-129`, rendering `<LiveAnnouncer />` instead of the pill (iOS: none before live, live words on start, capturing words after `setIndicator('capturing')`, exactly 2 calls; Android: never called), plus a `@ts-expect-error` no-props render test; `afterEach` ends the session as the sibling suites do
  - Why: RT34 (a duplicate must fail a test); research §Selected Approach 3
  - Success: three tests pass
  - Validation: `npm test -w @cotraining/mobile -- LiveAnnouncer`
- [ ] Step 2.5: In `apps/mobile/components/CameraLivePill.test.tsx` delete the two moved tests, add one test "leaves the iOS announcement to LiveAnnouncer": `Platform.OS` `ios`, spy cleared, render the pill, start live, set capturing, expect `announceForAccessibility` not called; keep `AccessibilityInfo` and `Platform` imports only as that test uses them
  - Why: RT23 one owner; RT34
  - Success: the pill suite passes; the new test fails if the effect is put back into the pill
  - Validation: `npm test -w @cotraining/mobile -- CameraLivePill.test`
- [ ] Step 2.6: In `apps/mobile/components/LiveAwareModal.test.tsx` add "announces once on iOS with a modal open": `jest.replaceProperty(Platform, 'OS', 'ios')`, spy and `mockClear()`, start live, render `<><LiveAnnouncer /><CameraLivePill /><LiveAwareModal visible><Text>synthetic sheet body</Text></LiveAwareModal></>` in the existing `wrapper`; expect `getAllByLabelText(da.camera.name)` length 2; expect 1 call (`da.camera.state.live`); then rerender with the modal hidden and visible again and expect still 1 call; then `setIndicator('capturing')` and expect 2 calls total, the last with `da.camera.state.capturing`
  - Why: RT33 (two pills, one announcement), RT34 (the modal test never read `AccessibilityInfo`)
  - Success: test passes; with the effect restored in the pill it fails with 2 (then 3, 4) calls
  - Validation: `npm test -w @cotraining/mobile -- LiveAwareModal`

### [ ] Phase 3: Route suite timeout and the iOS route case (RT27)

<!-- parallelizable: true -->

- [ ] Step 3.1: In `apps/mobile/components/CameraLivePill.routes.test.tsx` add, after the imports, `const ROUTE_TEST_TIMEOUT_MS = 60_000;` and `jest.setTimeout(ROUTE_TEST_TIMEOUT_MS);` with a comment: each case renders the real `app/` tree; a cold run measured about 28 s and failed once in 282 under load against jest's default 5 s (round-1 review, RT27); file-level so a route a later slice adds is covered
  - Why: RT27; research §Selected Approach 4, §Alternative E
  - Success: the constant and call are present before any `describe`
  - Validation: `npm test -w @cotraining/mobile -- CameraLivePill.routes`
- [ ] Step 3.2: In the same file add one `describe('the root layout announces once on iOS (AC-4.11)')` with one test: `Platform.OS` `ios`, `announceForAccessibility` spy cleared, start live, `renderRouter(APP, { initialUrl: '/' })`, expect exactly one call with `da.camera.state.live`; then `setIndicator('capturing')` inside `act` and expect two calls
  - Why: research §Selected Approach 3 ("one iOS case that asserts one call through the real root layout")
  - Success: test passes; it fails if `<LiveAnnouncer />` is mounted twice or the pill announces again
  - Validation: `npm test -w @cotraining/mobile -- CameraLivePill.routes`

### [ ] Phase 4: Docs (this slice's section only)

<!-- parallelizable: false -->

- [ ] Step 4.1: `docs/DECISIONS.md`, section `## W3 decisions (slice wp8-shared-components, 2026-12-21)`: item 2 lists the seven presentations as expo-router's list pinned by a drift test and says the scan is the whole `apps/mobile` workspace; item 5 says iOS announces from `components/LiveAnnouncer.tsx`, mounted once in the root layout, so a `LiveAwareModal` adds a visible pill but no second announcement, and that whether TalkBack speaks both live regions with a modal open is an AC-4.11 device-check item; add item 12 "Review round 2" naming RT21, RT22, RT23/RT33/RT34, RT27 and the two negative controls with their outputs (filled after Phase 5)
  - Why: CLAUDE.md rule 7; task "this slice's DECISIONS section"; research §Open Decisions (Android)
  - Success: no line of other slices' sections changes (`git diff docs/DECISIONS.md` shows hunks only after line 258 and before `## David's decisions`)
  - Validation: `git -C C:/dev/af-wt/wp8-shared-components-r2 diff -U0 docs/DECISIONS.md`
- [ ] Step 4.2: `apps/mobile/AGENTS.md`: components row (line 12) adds `LiveAnnouncer` (the iOS announcement, mounted once); line 74 adds that `LiveAnnouncer` is mounted only in `app/_layout.tsx`, never inside `LiveAwareModal`; line 75 replaces `(modal, formSheet, ...)` with "expo-router's modal presentations, pinned by the guard's drift test" and says the guard scans every source file of `apps/mobile`
  - Why: CLAUDE.md rule 7; research §Conventions Observed
  - Success: the three lines read as stated
  - Validation: (manual verification) — read `apps/mobile/AGENTS.md:11-13,72-77`

### [ ] Phase 5: Validation and negative controls

<!-- parallelizable: false -->

- [ ] Step 5.1: Negative control 1 (task): create the untracked file `apps/mobile/app/nc-sheet.tsx` with a screen whose options set `presentation: 'pageSheet'` and no pill; run `npm test -w @cotraining/mobile -- modal-guard`; expect a failure naming `app/nc-sheet.tsx: uses a modal presentation`; delete the file (`rm`, it is untracked), rerun, expect green. Repeat with `containedTransparentModal`. Record both outputs in the changes log and DECISIONS item 12.
  - Why: task "a route using pageSheet without the pill fails the guard"; RT21
  - Success: red with that message, then green; `git status` shows no `nc-sheet.tsx`
  - Validation: `npm test -w @cotraining/mobile -- modal-guard`
- [ ] Step 5.2: Negative control 2 (task): add the row `band-edge` on `band` as `ui` to `apps/mobile/lib/tokens/tokens.contrast.test.ts`; run `npm test -w @cotraining/mobile -- tokens.contrast`; expect a failure at about 2.24:1 light (review line 103); restore with `git -C C:/dev/af-wt/wp8-shared-components-r2 checkout -- apps/mobile/lib/tokens/tokens.contrast.test.ts`, rerun, expect green; record both outputs
  - Why: task "the old halo pair fails the contrast test"; RT1 evidence
  - Success: red, then green; `git diff` on that file is empty afterwards
  - Validation: `npm test -w @cotraining/mobile -- tokens.contrast`
- [ ] Step 5.3: Negative control 3 (RT34): put the announce effect back into `CameraLivePill.tsx` temporarily; run `npm test -w @cotraining/mobile -- LiveAwareModal CameraLivePill`; expect the one-owner tests to fail; restore by removing it again (the file is modified in this round, so restore the round-2 text, not `git checkout --`), rerun green; record
  - Why: proves the new tests catch the RT23 duplicate
  - Success: red, then green
  - Validation: `npm test -w @cotraining/mobile -- LiveAwareModal CameraLivePill`
- [ ] Step 5.4: Stage this slice's files (`git -C <worktree> add apps/mobile docs/DECISIONS.md`) and run `node scripts/check.mjs` from the worktree root
  - Why: task "Verification: `node scripts/check.mjs` exits 0 with this slice's files staged"
  - Success: exit 0; mobile lint, typecheck and test steps green; the mobile test count is Step 0.2's count plus the new tests
  - Validation: `node scripts/check.mjs`
- [ ] Step 5.5: Run the route suite three times in a row and record the durations
  - Why: RT27 (no flake under load)
  - Success: three passes, none near 60 s
  - Validation: `npm test -w @cotraining/mobile -- CameraLivePill.routes`
- [ ] Step 5.6: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 5.7: For anything beyond minor (for example `check.mjs` failing on a step outside `apps/mobile`, such as a missing Bicep CLI for `infra/verify.mjs`): stop, record the exact output, and hand it to Review; do not edit outside `apps/mobile` and this slice's DECISIONS section

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The guard flags each of the seven expo-router modal presentations, one named test each — Command: `npm test -w @cotraining/mobile -- modal-guard --verbose` — Traces to: RT21
- The guard's list equals the installed router's `MODAL_PRESENTATIONS` — Command: `npm test -w @cotraining/mobile -- modal-guard` — Traces to: RT21 "from one list"
- The guard scans `lib/` and `types/` — Command: `npm test -w @cotraining/mobile -- modal-guard` (the "scan is not empty" test asserts `lib/theme.ts`, `types/expo.d.ts`) — Traces to: RT22
- One iOS announcement per state change with a modal open; none from the pill — Command: `npm test -w @cotraining/mobile -- LiveAnnouncer LiveAwareModal CameraLivePill` — Traces to: RT23, RT33, RT34
- The route suite sets a 60 s file-level timeout and passes three runs in a row — Command: `npm test -w @cotraining/mobile -- CameraLivePill.routes` — Traces to: RT27
- `pageSheet` route negative control red, then green after removal — Command: `npm test -w @cotraining/mobile -- modal-guard` — Traces to: task verification
- Old halo pair negative control red, then green after `git checkout --` — Command: `npm test -w @cotraining/mobile -- tokens.contrast` — Traces to: task verification, RT1
- The whole check exits 0 with the slice staged — Command: `node scripts/check.mjs` — Traces to: task verification

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- VoiceOver speaks each state change once with a `LiveAwareModal` open; TalkBack behaviour with two live regions — How to verify: the AC-4.11 device check on a development build — Traces to: RT23, research §Open Decisions
- The ten fixed items' evidence lines in the changes log match HEAD — How to verify: Review reads each cited line — Traces to: task "verify each against HEAD and record the evidence"

## Testing

Characterisation first: Step 0.2 runs the mobile suite on the untouched tree and records the count. The moved announce tests keep their assertions byte for byte apart from the rendered component, so the iOS and Android behaviour is preserved and now pinned on the announcer. New tests: the drift test, seven per-presentation cases and the quote and non-modal cases (guard); three `LiveAnnouncer` tests; one pill "does not announce" test; one modal "announces once" test; one route-level iOS case. Negative controls: a `pageSheet` and a `containedTransparentModal` route (guard red), the `band-edge` on `band` row (contrast red), and the effect restored in the pill (one-owner tests red). Suites run one at a time (`npm test -w @cotraining/mobile -- <name>`), then `node scripts/check.mjs` once with the slice staged.

Why it was not caught: N/A - change: these are review findings on round-1 work, not an escaped defect.

## Falsifiable Verification

- The guard catches every presentation expo-router treats as modal. Fails when: `npm test -w @cotraining/mobile -- modal-guard` stays green with `app/nc-sheet.tsx` using `presentation: 'pageSheet'` or `'containedTransparentModal'`.
- The guard's list cannot silently drift from the router's. Fails when: deleting one value from the guard's `MODAL_PRESENTATIONS` leaves the drift test green, or the drift test reads an empty router list and passes.
- The guard scans `lib/`. Fails when: the "scan is not empty" test passes without `lib/theme.ts` in the scanned set.
- iOS announces each state change once, from one owner. Fails when: the `LiveAwareModal` iOS test records more than one `announceForAccessibility` call for `startLive()` with two pills mounted, or any call when the modal opens, or `grep announceForAccessibility apps/mobile/components` finds it anywhere but `LiveAnnouncer.tsx` and tests.
- The route suite no longer fails on jest's 5 s default. Fails when: `CameraLivePill.routes.test.tsx` has no `jest.setTimeout`, or a run fails with "Exceeded timeout of 5000 ms".
- The old halo pair is still caught. Fails when: the re-added `band-edge` on `band` `ui` row passes `tokens.contrast`.
- The slice is green as a whole. Fails when: `node scripts/check.mjs` exits non-zero with the slice staged.

## Bug Class and Guard

N/A - change: no bug class is counted for this round; the guard this round extends is itself the mechanical guard of the AC-4.11 rule.

## Risks

- Under `jest-expo`, `require.resolve('expo-router/package.json')` might resolve through a condition to another path — Mitigation: the drift test reads `build/utils/stackPresentation.js` relative to the resolved package root and asserts the file exists and the list is non-empty, so a wrong path fails loudly; fall back to `join(ROOT, '..', '..', 'node_modules', 'expo-router', ...)` only if resolve fails, and record it.
- The workspace scan picks up a root config file or a future generated file that names `Modal` — Mitigation: today only `LiveAwareModal.tsx` and the guard name Modal or presentation (research §Evidence RT22); generated directories are skipped by name.
- Replacing `Platform.OS` with `ios` inside `renderRouter` may change the navigator's render under jest — Mitigation: `jest.replaceProperty` is restored after each test; if the route-level iOS case cannot render, drop only Step 3.2, keep the component-level proof (Step 2.6), and record why in the changes log.
- `node scripts/check.mjs` needs `uv`, Docker-free steps and a Bicep CLI (`infra/verify.mjs`) — Mitigation: Step 0.1 installs; a failure outside `apps/mobile` is recorded verbatim and handed to Review (Step 5.7), never fixed outside scope.
- A negative control leaves residue — Mitigation: the `nc-sheet.tsx` file is untracked and removed with `rm`; the contrast file is restored with `git checkout --`; `git status` checked after each.

## Open Decisions (resolve before implementing)

- Android may speak two live regions with a modal open (root pill and modal pill both `accessibilityLiveRegion="polite"`) — Recommended: leave it in this round; record it in DECISIONS item 5 as an AC-4.11 device-check item (research §Open Decisions). Impact if deferred: possible double speech on TalkBack, decided on device.
- The timeout value — Recommended: 60 s against a measured 28 s cold run (research §Open Decisions). Impact if deferred: none; a larger value only hides a hang.
- Leaving the review's NOTE rows unfixed — Recommended: leave RT5, RT29 (dark theme awaits `useTheme()`); RT6, RT19, RT30, RT31, RT38 (paint order, shadow, safe-area, reading order: the AC-4.11 device test decides); RT7, RT24, RT25, RT26 (accepted design or the W4 screens' slice); RT10 to RT12, RT14, RT20, RT28, RT32 (observations, no defect); RT37, RT39 (a presentation through a variable: documented limit of a source-text guard); RT15, RT35, RT36 were dismissed at review. Impact if deferred: none for this slice; each is listed in Out of Scope.

## Out of Scope

- A guard that flags any `presentation` other than `card` (closes the variable gap) — Reason: RT37 and RT39 were accepted as a documented limit and handed to the device test; research §Alternative B.
- RT5, RT29, RT36 (dark-theme contrast of pill and band strokes) — Reason: components read `themes.light` until `useTheme()` lands (W2 decision 7).
- RT6, RT19, RT30, RT31, RT38 (native paint order, shadow, safe-area, reading and focus order) — Reason: only the AC-4.11 device test on a development build can decide them.
- RT7, RT24, RT25, RT26 — Reason: accepted design, or owned by the W4 screens' slice.
- RT10 to RT12, RT14, RT20, RT28, RT32 — Reason: observations with no defect.
- RT15, RT35 — Reason: dismissed at review.
- Re-doing RT1 to RT4, RT8, RT9, RT13, RT16, RT17, RT18 — Reason: fixed at HEAD (research §Evidence); only their evidence is recorded (Step 0.3).
- A global `testTimeout` in `jest.config.js` — Reason: hides a hang in every suite (research §Alternative E).
- Any edit outside `apps/mobile` and this slice's DECISIONS section, any camera, push, realtime, permission, dependency, cloud or remote work — Reason: task file ownership and D6.
