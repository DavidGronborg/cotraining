<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: implement:wp8-shared-components-r2 -->
# Changes: wp8-shared-components round 2 (AC-4.11 guard, one announcer, route-suite timeout)

**Related plan:** `.rpi-tracking/plans/2026-12-22/wp8-shared-components-r2-plan.md`
**Research:** `.rpi-tracking/research/2026-12-22/wp8-shared-components-r2-research.md`
**Implementation date:** 2026-12-22 (the run's date; work done 2026-12-26)
**Cadence:** run-to-handoff (unattended, wf-wave; STAGE-INPUT `autonomy` is `pause`, but nobody is present to pause for, so no phase pause was taken)
**Worktree:** `C:/dev/af-wt/wp8-shared-components-r2`, branch `run/wp8-shared-components-r2`, base commit `98895c4`. This is a worktree of the external repository `C:/dev/cotraining`; its rules are its `CLAUDE.md`, `AGENTS.md`, `apps/mobile/AGENTS.md`. The commands come from that `CLAUDE.md`. The rpi skills were read from the platform. No Agent tool was available, so all work ran in this context.

## Summary

Closed the four open round-1 review items of `wp8-shared-components`, inside `apps/mobile` and this slice's DECISIONS section only.

- **RT21:** the modal guard's presentation list is now expo-router's seven values, one array, with a drift test against the installed router's `MODAL_PRESENTATIONS` and one named self-check per presentation.
- **RT22:** the guard scans the whole `apps/mobile` workspace (lib/ and types/ included) instead of three named directories.
- **RT23/RT33/RT34:** the iOS announcement moved out of `CameraLivePill` into a new prop-less `LiveAnnouncer`, mounted once in the root layout. A modal's second pill can no longer announce, and four tests count `announceForAccessibility` calls.
- **RT27:** the route suite sets a file-level 60 s timeout.

The ten items the task lists as fixed were checked at HEAD and are fixed; none was redone. The four negative controls (pageSheet, containedTransparentModal, the old halo pair, the effect put back into the pill) each went red, then green. `node scripts/check.mjs` exits 0 with the slice staged.

## Changes

### Added

- `apps/mobile/components/LiveAnnouncer.tsx` — the one iOS announcer of the camera-live state: takes no props, renders `null`, calls `AccessibilityInfo.announceForAccessibility(words)` while live on iOS (the effect moved verbatim from the pill).
- `apps/mobile/components/LiveAnnouncer.test.tsx` — iOS announces once per change (2 calls for live then capturing), Android never, and a `@ts-expect-error` no-props render that renders nothing.

### Modified

- `apps/mobile/components/modal-guard.test.ts` — `MODAL_PRESENTATIONS` (seven values in the router's order) builds the regex, which accepts `'`, `"` and backtick quotes. `SCANNED` is replaced by a recursive workspace scan (`SKIPPED`: node_modules, dist, .expo, ios, android; `.test.` files excluded) through `scanned()`. Tests added: the drift test (`routerModalPresentations()` reads `<expo-router root>/build/utils/stackPresentation.js` via `require.resolve('expo-router/package.json')`), `it.each` per presentation, quote and non-modal cases, and lib/ and types/ anchors. The header comment is updated.
- `apps/mobile/components/CameraLivePill.tsx` — the announce effect is removed, along with the `useEffect`, `AccessibilityInfo` and `Platform` imports. Header lines 8-10: Android announces through the live region; iOS through `LiveAnnouncer`; the pill itself never announces.
- `apps/mobile/components/CameraLivePill.test.tsx` — the two announce tests moved to `LiveAnnouncer.test.tsx`. Added "leaves the iOS announcement to LiveAnnouncer, so a second pill never speaks twice" (iOS, live then capturing, zero calls).
- `apps/mobile/app/_layout.tsx` — imports and mounts `<LiveAnnouncer />` once, directly before `<CameraLivePill />`, which stays the last child.
- `apps/mobile/components/LiveAwareModal.test.tsx` — added an iOS test with the announcer, the root pill and an open `LiveAwareModal`:
  - two labelled pills are mounted and there is 1 call;
  - closing and reopening the modal still leaves 1 call;
  - `setIndicator('capturing')` makes 2 calls, the last with the capturing words;
  - `jest.restoreAllMocks()` is in `afterEach`.
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — `ROUTE_TEST_TIMEOUT_MS = 60_000` and `jest.setTimeout` before the mocks, with the reason. Added `describe('the root layout announces once on iOS (AC-4.11)')` through `renderRouter(APP, { initialUrl: '/' })`, and `jest.restoreAllMocks()` in `afterEach`.
- `apps/mobile/AGENTS.md` — the layout table (`app/` row: the announcer; `components/` row: `LiveAnnouncer`). The convention lines: `LiveAnnouncer` is mounted only in `app/_layout.tsx`; the guard uses expo-router's presentations pinned by the drift test and scans every source file of `apps/mobile`.
- `docs/DECISIONS.md` — only the section `## W3 decisions (slice wp8-shared-components, 2026-12-21)` changed:
  - item 2: the seven presentations, the drift test and the workspace scan;
  - item 5: `LiveAnnouncer` is the one iOS owner, and TalkBack with two live regions is a device-check item;
  - new item 12: review round 2 and the negative controls.

  `git diff -U0` hunks are at lines 263, 266 and 273 only, inside that section, which starts at line 258 and ends before `## David's decisions` at line 274.

### Removed

- None.

## Validation

### Phase 0: Setup and evidence of the fixed items

- `npm ci` — pass (added 1423 packages). `uv sync --project services/api` — pass. `node_modules/expo-router/build/utils/stackPresentation.js` exists (expo-router 58.1.1).
- Characterisation, `npm test -w @cotraining/mobile` on the untouched tree — pass: 19 suites, **282 tests**, 37.8 s.
- The items the task lists as fixed, checked at HEAD `98895c4`. All are fixed and none was redone:
  - **RT1** fixed — `apps/mobile/components/PactBand.tsx:29`: "The halo is a UI line on the band ground: on-band clears 3:1 there in both themes, band-edge does not". `lib/tokens/tokens.contrast.test.ts:21` holds the row `on-band` on `band`, `text`, BOTH, "also the milestone halo". There is no `band-edge` on `band` row; line 28 is `band-edge` on `surface-page`.
  - **RT2** fixed — `tokens.contrast.test.ts:56`: `rescue` on `rescue-soft`, `ui`, BOTH, "at-risk ring, drawn on the rescue-soft chip".
  - **RT3** fixed — `tokens.contrast.test.ts:52-53` describe the tab bar only ("inactive tab label", "active tab marker and label"). No row claims header labels on `surface-raised`.
  - **RT4** fixed — `modal-guard.test.ts` (HEAD lines 14-24) has `MODAL_REEXPORT` and the re-export self-check `"export { Modal } from 'react-native';"`.
  - **RT9** fixed — `WHOLE_IMPORT` (namespace and default) and `RN_REQUIRE` exist, with self-checks for `RN.Modal`, `<RN.Modal />`, `ReactNative['Modal']`, `require('react-native').Modal` and the destructured require (HEAD lines 62-81).
  - **RT13** fixed — `SOURCE = /\.[jt]sx?$/` (HEAD line 27), and the self-check "scans js and jsx files as well as ts and tsx".
  - **RT8** fixed — `grep -n educed apps/mobile/components/CameraLivePill.test.tsx` prints nothing: the pill suite has no reduced-motion test.
  - **RT16** fixed — `components/metrics.ts:15` `PILL_OFFSET = space[1]`, `:18` `PILL_CLEARANCE = PILL_OFFSET + PILL_RESERVE`. `ScreenHeader.tsx:31` pads `insets.top + PILL_CLEARANCE`. `CameraLivePill.tsx:58` sets `top: insets.top + PILL_OFFSET`, and `:73` `minHeight: PILL_RESERVE`.
  - **RT17** fixed for one pill — `CameraLivePill.tsx:37-40` called `announceForAccessibility` on iOS at HEAD. The two-pill duplicate is RT23, fixed in this round by moving that effect into `LiveAnnouncer`.
  - **RT18** fixed — `grep -n reset apps/mobile/lib/live/live-store.ts` prints nothing; `endLive` is the one end path.

### Phase 1: The modal guard (RT21, RT22)

- `npx jest components/modal-guard --verbose` (from `apps/mobile`, which is what `npm test -w @cotraining/mobile -- modal-guard` runs) — pass, 14 tests (was 5): the seven `flags presentation <p> (self-check)` cases, the quote and non-modal case, the drift test, the workspace scan and the lib/ and types/ anchor test.

### Phase 2: One announcer (RT23, RT33, RT34)

- `npx jest components/LiveAnnouncer components/LiveAwareModal components/CameraLivePill.test` — pass, 3 suites, 15 tests.
- `npm run lint -w @cotraining/mobile` — pass (zero warnings). `npm run typecheck -w @cotraining/mobile` — pass.
- `grep -rn announceForAccessibility apps/mobile/{components,lib,app}`, tests excluded — only `components/LiveAnnouncer.tsx` (the comment on line 2 and the call on line 22).

### Phase 3: Route suite timeout and the iOS route case (RT27)

- `npx jest components/CameraLivePill.routes` — pass, 6 tests (was 5), 4.9 s.

### Phase 5: Negative controls and project-wide validation

- **Negative control 1, pageSheet:** untracked `apps/mobile/app/nc-sheet.tsx` with `<Stack.Screen options={{ presentation: 'pageSheet' }} />` and no pill. The guard went red: `+ "app/nc-sheet.tsx: uses a modal presentation"`, `Tests: 1 failed, 13 passed, 14 total`.
- **Negative control 1b, containedTransparentModal:** the same file and the same red result. After `rm app/nc-sheet.tsx` the guard is green (`14 passed`), and `git status` shows no `nc-sheet.tsx`.
- **Negative control 2, the old halo pair:** added the row `band-edge` on `band`, `ui`, BOTH to `lib/tokens/tokens.contrast.test.ts`. It went red:
  - `WCAG AA, light theme › band-edge on band ... 2.24:1`, Expected >= 3, Received 2.239269771709957;
  - dark theme 2.67:1, Received 2.6734476831123497;
  - `Tests: 2 failed, 77 passed, 79 total`.

  Restored with `git -C C:/dev/af-wt/wp8-shared-components-r2 checkout -- apps/mobile/lib/tokens/tokens.contrast.test.ts`, which gives `77 passed`; `git diff --stat lib/tokens` is empty.
- **Negative control 3, the effect back in the pill:** restored the effect and its imports in `CameraLivePill.tsx`, then ran `npx jest components/LiveAwareModal components/CameraLivePill`. It went red with `Tests: 3 failed, 15 passed, 18 total`. The failing tests:
  - `CameraLivePill › leaves the iOS announcement to LiveAnnouncer...`;
  - `LiveAwareModal › announces each state change once on iOS with a modal open...`;
  - `the root layout announces once on iOS › announces each state change once through the real root layout`.

  The round-2 file was restored from a copy taken before the control, which gives `18 passed`.
- **Project-wide check, with the slice staged** (`git add apps/mobile docs/DECISIONS.md`): `node scripts/check.mjs` — **exit 0**, `check: all 18 steps ok (--fast)`.
  - Steps: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest, scan, contracts, mobile lint, mobile typecheck, mobile test, web lint, web typecheck, web test, web build.
  - Mobile: 20 suites, **295 tests**. That is 282 + 13: guard +9, LiveAnnouncer +3, pill −2 +1, modal +1, route +1.
- **Route suite three times in a row** (`npx jest components/CameraLivePill.routes`) — 6/6 each time, in 6.0 s, 6.1 s and 5.8 s, well under 60 s.

### Manual verification (pending human)

- VoiceOver speaks each state change once with a `LiveAwareModal` open; TalkBack's behaviour with two live regions (root pill and modal pill). How to verify: the AC-4.11 device check on a development build. Status: **pending human verification**.
- The ten fixed items' evidence lines above match HEAD `98895c4`. How to verify: Review reads each cited line. Status: **pending human verification**.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci`, `uv sync --project services/api` both exit 0 |
| Step 0.2 | `[x]` | 282 tests green on the untouched tree |
| Step 0.3 | `[x]` | ten evidence lines under Validation, Phase 0; no edit made for them |
| Step 1.1 | `[x]` | `modal-guard.test.ts`: `MODAL_PRESENTATIONS` + regex from it, three quote styles |
| Step 1.2 | `[x]` | drift test via `require.resolve('expo-router/package.json')`; it resolved, so no fallback was needed |
| Step 1.3 | `[x]` | `it.each` seven cases + quote/negative test |
| Step 1.4 | `[x]` | recursive workspace scan, `SKIPPED` set, anchors incl. `lib/theme.ts`, `types/expo.d.ts` |
| Step 1.5 | `[x]` | header comment lines 1-9 |
| Step 2.1 | `[x]` | `LiveAnnouncer.tsx` added |
| Step 2.2 | `[x]` | `CameraLivePill.tsx` effect and imports removed; header rewritten |
| Step 2.3 | `[x]` | `app/_layout.tsx` mounts `<LiveAnnouncer />` once before the pill |
| Step 2.4 | `[x]` | `LiveAnnouncer.test.tsx`, three tests |
| Step 2.5 | `[x]` | `CameraLivePill.test.tsx`: two moved out, one "never announces" test added |
| Step 2.6 | `[x]` | `LiveAwareModal.test.tsx`: iOS once-with-modal test |
| Step 3.1 | `[x]` | `CameraLivePill.routes.test.tsx`: `ROUTE_TEST_TIMEOUT_MS`, `jest.setTimeout` |
| Step 3.2 | `[x]` | route-level iOS case rendered fine under `jest.replaceProperty`; kept |
| Step 4.1 | `[x]` | `docs/DECISIONS.md` items 2, 5, new 12; hunks only inside this slice's section |
| Step 4.2 | `[x]` | `apps/mobile/AGENTS.md` layout table and two convention lines |
| Step 5.1 | `[x]` | pageSheet and containedTransparentModal red, then green; file removed |
| Step 5.2 | `[x]` | halo pair red (2.24 / 2.67), restored with `git checkout --`, green |
| Step 5.3 | `[x]` | effect restored in pill: 3 red; round-2 text restored: green |
| Step 5.4 | `[x]` | slice staged; `node scripts/check.mjs` exit 0, 18 steps ok |
| Step 5.5 | `[x]` | three route-suite runs: 6.0 s, 6.1 s, 5.8 s |
| Step 5.6 | `[x]` | one minor fix: the pill's header comment no longer names `announceForAccessibility` (see Additional) |
| Step 5.7 | `[x]` | nothing beyond minor; no failure outside `apps/mobile` |

## Additional or Deviating Changes

- `CameraLivePill.tsx`'s new header first said "This pill never calls announceForAccessibility itself". It now says "This pill itself never announces."
  - Reason: the plan's Step 2.2 success criterion and its falsifiable check expect `grep announceForAccessibility` to find the name only in `LiveAnnouncer.tsx` and tests. The comment would have matched.
  - Trace: Step 2.2 / Step 5.6.
- `jest.restoreAllMocks()` added to the `afterEach` of `LiveAwareModal.test.tsx` and `CameraLivePill.routes.test.tsx`.
  - Reason: the new tests use `jest.replaceProperty(Platform, 'OS', 'ios')` and an `AccessibilityInfo` spy; without the restore, `Platform.OS` stays `ios` for later tests in the file. This mirrors `CameraLivePill.test.tsx`'s `afterEach`.
  - Trace: Steps 2.6, 3.2.
- The `ROUTE_TEST_TIMEOUT_MS` constant and `jest.setTimeout` sit after the imports and before the `jest.mock` calls, rather than at an unspecified spot "after the imports". Babel hoists the mocks either way.
  - Trace: Step 3.1.
- In `modal-guard.test.ts` the quote class is a named constant `QUOTE` rather than inline in the `RegExp`, for readability.
  - Trace: Step 1.1.
- The slice's files were left **staged** in the worktree index (`git add apps/mobile docs/DECISIONS.md`). The task's verification requires this. Nothing was committed.
  - Trace: Step 5.4.
- Not done: no update to `delivery/<slug>/STATUS.json`. The worktree is the external cotraining repository, which has no `delivery/` directory, and STAGE-INPUT `writes` is `**` rather than a named STATUS.json path.
  - Trace: out-of-band (agent procedure step 6).

### Items left, with reasons (from the plan's Out of Scope, unchanged)

- RT5, RT29, RT36 (dark-theme contrast of pill and band strokes): components read `themes.light` until `useTheme()` lands (W2 decision 7).
- RT6, RT19, RT30, RT31, RT38 (native paint order, shadow, safe-area, reading and focus order): only the AC-4.11 device test on a development build can decide them.
- RT7, RT24, RT25, RT26: accepted design, or owned by the W4 screens' slice.
- RT10 to RT12, RT14, RT20, RT28, RT32: observations with no defect.
- RT15, RT35: dismissed at review.
- RT37, RT39 (a presentation set through a variable): a documented limit of a source-text guard, handed to the device test.
- Android with a modal open: two pills carry `accessibilityLiveRegion="polite"`. Recorded in DECISIONS item 5 as an AC-4.11 device-check item.

## Blockers

None.

## Release Summary

- **Files:** 10 affected in the cotraining worktree (2 added, 8 modified), all staged and uncommitted:
  - 7 under `apps/mobile/components` and `app`;
  - `apps/mobile/AGENTS.md`;
  - `docs/DECISIONS.md`.
- **Scope:** no dependency, lockfile, config, permission, camera, push, realtime, cloud or remote change. Synthetic data only. No secrets.
- **Effect:** the guard now fails on `pageSheet` and `containedTransparentModal` routes and on any source file anywhere in `apps/mobile`. A future expo-router upgrade that changes its modal list fails the drift test until the guard's list is updated.
- **Merge:** the main session commits; merging into `C:/dev/cotraining` is David's (A10-style: no remote, a hand fast-forward).
