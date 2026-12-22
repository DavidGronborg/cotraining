<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-dom-week-close-streak-verdict | agent: implement:wp8-shared-components -->
# Changes: wp8-shared-components (W3, shared mobile components, synthetic only)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp8-shared-components-plan.md`
**Research:** `.rpi-tracking/research/2026-12-21/wp8-shared-components-research.md`
**Implementation date:** 2026-12-21 (the run's date; executed 2026-12-22)
**Cadence:** run-to-handoff (unattended; STAGE-INPUT `autonomy: pause` is the workflow's gate setting, nobody was present to verify phases)
**Repository:** worktree `C:/dev/af-wt/wp8-shared-components` of `C:/dev/cotraining`, branch `run/wp8-shared-components`, base `4440ada24763377be1ebf872aafde8188deaa174`. Commands from the worktree's `CLAUDE.md` and `apps/mobile/AGENTS.md`.
**Skills:** rpi-implement 1.0.4 (`fc18a1a671ed`, equal to `SKILLS.lock.json`), rpi-conventions 1.1.11 (`e98bc35f780e`). fabrik-data not run: no schema changes.

## Summary

Adds the camera-live indicator for AC-4.11 and the shared presentational components that the W4-W7 screens and the D8 manual check-in screens will use. Everything is synthetic and uses no new dependency. `CameraLivePill` takes no props. It reads a Zustand live-session store (`lib/live/live-store.ts`) that has no camera, AppState, timer or network code. It has four states (live, ready, capturing = "Snap now", off), and each state shows a colour, a drawn lens mark and its own words. The accessible name comes from UX-SPEC 7 in da and en, and state changes are announced politely (Android live region; iOS `announceForAccessibility`, added in rework round 2). It is mounted once in `app/_layout.tsx` and again inside `LiveAwareModal`, the only allowed `Modal`. A route-level test renders every route file under `app/` through the real root layout, and a static guard refuses any other `Modal` import or any modal `presentation`. Also added: `PactBand`/`StreakChip` (five streak states, each with its own shape), `MemberAvatar`/`Cast` (initials on token shapes, no photos), and the `ScreenHeader` and `TabBar` nav chrome. All are built from `lib/tokens`, with da and en copy, and the new contrast pairs pass in both themes (round 2 moved the milestone halo to `on-band` after review found `band-edge` on `band` under 3:1). `node scripts/check.mjs` exits 0 with the slice staged, and the negative control turns the route test red.

## Changes

### Added

- `apps/mobile/lib/live/live-store.ts`: the live-session store (`status` idle/live, `indicator` live/ready/capturing/off, `startLive`, `setIndicator` (no-op while idle), `endLive`; round 2 removed `reset`, which duplicated `endLive`). Synthetic only.
- `apps/mobile/lib/live/live-store.test.ts`: lifecycle, setIndicator ignored while idle, and a source check (CRLF folded, comments skipped) that bans `expo-camera`, `AppState`, `setTimeout`, `setInterval` and `fetch(` and allows only one import, `zustand`.
- `apps/mobile/components/metrics.ts`: `MIN_TARGET` 44, `AVATAR` {sm 32, md 48} from `space`, `PILL_RESERVE`, `Z_PILL`, `DIMMED` (at-risk band opacity), `ROUND`. Each has its source in a comment.
- `apps/mobile/components/useReducedMotion.ts`: a hook over `AccessibilityInfo.isReduceMotionEnabled` and `reduceMotionChanged`.
- `apps/mobile/components/useReducedMotion.test.ts`: initial read, the change event, unsubscribing on unmount.
- `apps/mobile/components/LensMark.tsx`: the drawn lens mark (ring + dot from Views), with `filled` and `struck` variants.
- `apps/mobile/components/CameraLivePill.tsx`: the AC-4.11 indicator.
- `apps/mobile/components/CameraLivePill.test.tsx`: null while idle; the da name and value; the en name after the switch; four distinct values, with a filled lens only while capturing and a strike only when off; goes away on end; not hidden from accessibility, `pointerEvents` none, polite live region, positioned under the safe-area top; a `@ts-expect-error` proves the pill accepts no `hidden` prop; capturing stays distinct under reduced motion.
- `apps/mobile/components/CameraLivePill.routes.test.tsx`: the route-level test. It enumerates `app/` from the file system (skipping `_layout.*`, `+*` files and tests; dropping `(group)` segments; `[param]` becomes `synthetic-1`; `index` becomes its parent path) and has a table test of the mapper. For every route it renders the real `app/` directory with `renderRouter`, with the api `health` and `config` modules mocked so no network call is made, and checks three cases: live (da name, then en name), capturing (the capturing value), idle (no indicator).
- `apps/mobile/components/LiveAwareModal.tsx`: the one wrapper of react-native `Modal`; it renders children and then the pill.
- `apps/mobile/components/LiveAwareModal.test.tsx`: children render; the pill shows inside while live and is absent while idle.
- `apps/mobile/components/modal-guard.test.ts`: a static guard over `app/`, `features/` and `components/`, with a self-check that the matchers fire on a bare `Modal` import (CRLF and multi-line), a `formSheet` presentation and a `"modal"` presentation, and do not fire on the wrapper or on `ModalLike`. A third test proves the scan covers the wrapper and `app/_layout.tsx`.
- `apps/mobile/components/PactBand.tsx`: `StreakState`, `StreakProps` (a discriminated union: `hoursLeft` is required at risk and refused otherwise), `StreakChip`, `PactBand`. Each state has its own mark: at risk dims the band (opacity) and adds a ring with the hours left, rescued has a repair mark, lost has a strike line with "Nobody's fault", milestone has a halo.
- `apps/mobile/components/PactBand.test.tsx`: per state and per component, the label words and the one distinguishing mark (`pact-ring`, `pact-repair`, `pact-strike`, `pact-halo`); no `Image` host element; dimming only at risk; plurals for 1 week in da and en; "Nobody's fault" in en; two `@ts-expect-error` type tests.
- `apps/mobile/components/MemberAvatar.tsx`: `initials()` and `MemberAvatar`. You are a circle on `you`; your partner is a rounded square on `partner-soft` with a `partner` ring. The props take no image, source or URL.
- `apps/mobile/components/Cast.tsx`: the two avatars, each paired with its name.
- `apps/mobile/components/Cast.test.tsx`: initials (including Danish letters and a name with no letters); da and en labels; the shapes differ; a smaller size; synthetic names `user-synthetic-a`/`-b`; no `Image`; `@ts-expect-error` for a photo prop and a `source` prop.
- `apps/mobile/components/ScreenHeader.tsx`: the title with `accessibilityRole="header"`; top padding of safe-area top plus `PILL_RESERVE`; an optional back control (44 pt minimum, label "Tilbage"/"Back", drawn chevron); an optional trailing slot.
- `apps/mobile/components/TabBar.tsx`: data-driven tabs. The container has `tablist` role and the label "Hovedmenu"/"Main menu". Each tab has `tab` role, `selected` state and a 44 pt minimum; the active tab gets a marker bar as well as the `ink` colour.
- `apps/mobile/components/nav.test.tsx`: header role and pill reserve; no back without `onBack`; back label in da and en, size and press; trailing slot; tablist role and label in da and en; exactly one selected tab with the marker; target sizes; `onSelect`.

### Modified

- `apps/mobile/app/_layout.tsx`: one import, and `<CameraLivePill />` after `<Stack />` inside `QueryClientProvider`. No provider was added, because expo-router's root already supplies the safe-area context (the route test passes without one).
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts`: the `camera`, `pact`, `cast` and `nav` groups from plan Step 1.3, with plurals as `_one`/`_other` in both languages.
- `apps/mobile/lib/tokens/tokens.contrast.test.ts`: seven pairs under `// W3 shared components`, all passing in both themes.
- `apps/mobile/AGENTS.md`: the Overview line, layout rows for `components/` and `lib/live/`, a boundary line for `lib/live`, and five conventions (pill mount, `Modal` only through the wrapper, route tests outside `app/`, colour and size sources, drawn marks and initials only).
- `docs/DECISIONS.md`: the new section `## W3 decisions (slice wp8-shared-components, 2026-12-21)` (11 items), placed before `## David's decisions`.

### Removed

- None.

## Validation

### Phase 0: Install and baseline

- `npm ci`: pass. `git status --short package.json package-lock.json apps/mobile/package.json` showed no output.
- `npm test -w @cotraining/mobile`: pass, **10 suites, 206 tests** (baseline).
- `npm run typecheck -w @cotraining/mobile`: pass.

### Phase 1: Shared foundations

- `npm test -w @cotraining/mobile -- lib/live lib/i18n lib/tokens`: pass, 6 suites, 111 tests (catalogues equal, all new contrast pairs pass in both themes, no swap needed).
- `npm run typecheck -w @cotraining/mobile`: pass.

### Phase 2: Indicator, layout mount, route test, modal guard

- `npm test -w @cotraining/mobile -- components/CameraLivePill.test`: pass, 8 tests.
- `npm test -w @cotraining/mobile -- components/CameraLivePill.routes`: pass, 5 tests (routes enumerated: `/`). It took about 28 s, because the real `app/` renders through `renderRouter` with a directory path. No mock-context fallback was needed.
- `npm test -w @cotraining/mobile -- components/LiveAwareModal components/modal-guard`: first run had 2 failures (see Additional or Deviating Changes, item 2); after the fix, 3 + 3 tests pass.
- `git diff --stat apps/mobile/app/_layout.tsx`: 3 lines added (import, blank line, JSX line).

### Phase 3: Pact band

- `npm test -w @cotraining/mobile -- components/PactBand`: the first run had 10 failures with `screen.UNSAFE_queryAllByType is not a function` (RNTL 14 removed the UNSAFE queries). The fix walks `screen.toJSON()` host types. After it, 17 tests pass.

### Phase 4: Cast

- `npm test -w @cotraining/mobile -- components/Cast components/PactBand`: pass, 27 tests.

### Phase 5: Nav chrome

- `npm test -w @cotraining/mobile -- components/nav`: the first run had 2 failures: `getByRole('tablist')` does not match a non-`accessible` container in RNTL. Making the container `accessible` would merge its tabs into one element, so the test reads the container's `accessibilityRole` and `accessibilityLabel` props instead. After that, 7 tests pass.

### Phase 6: Documentation

- `grep -c "^## W3 decisions (slice wp8-shared-components, 2026-12-21)" docs/DECISIONS.md` printed `1`.

### Phase 7: Project-wide validation

- `npm run lint -w @cotraining/mobile`: pass (0 warnings).
- `npm run typecheck -w @cotraining/mobile`: pass. Every `@ts-expect-error` (pill `hidden` prop, at-risk without hours, building with hours, Cast photo, avatar source) is consumed, so each of them is an actual type error.
- `npm test -w @cotraining/mobile`: pass, **19 suites, 278 tests** (baseline 10/206).
- Bound checks: `git diff --quiet -- package.json package-lock.json apps/mobile/package.json apps/mobile/app.config.ts` exits 0. `git status --short` shows only the plan's files plus `components/useReducedMotion.test.ts` (an added step) and the tracking directory. `grep -rniE "expo-camera|expo-notifications|expo-image-picker|expo-media-library|permission" apps/mobile/components apps/mobile/lib/live` finds one line, the banned-word list inside `lib/live/live-store.test.ts`, which is the guard itself. `grep -nE "expo-camera|AppState|setTimeout|setInterval|fetch\(" apps/mobile/lib/live/live-store.ts` finds nothing.
- `git add apps/mobile docs/DECISIONS.md` (staged, not committed), then `node scripts/check.mjs`: **exit 0, "check: all 14 steps ok (--fast)"**. Secret scan and scripts tests pass, pytest reports 786 passed and 59 skipped, mobile has 19 suites and 278 tests. Then six files whose line endings my edit script had written as CRLF were normalised to LF and staged again. The content is otherwise identical, and lint, typecheck and the route test were rerun green afterwards.
- **Negative control (Step 7.4):** the line `      <CameraLivePill />` was deleted from `apps/mobile/app/_layout.tsx` (`grep -c` printed `0`), and then `npm test -w @cotraining/mobile -- components/CameraLivePill.routes` ran **red**:
  ```
  ● route / through the real root layout (AC-4.11) › shows the indicator, named in da and en, while a session is live
    Unable to find an element with accessibility label: Kamera live. Dine snaps bliver taget.
  ● route / through the real root layout (AC-4.11) › shows the capturing state while a snap is taken
    Unable to find an element with accessibility label: Kamera live. Dine snaps bliver taget.
  Tests:       2 failed, 3 passed, 5 total
  ```
  It was restored with `git checkout -- apps/mobile/app/_layout.tsx` (from the index). `git diff --quiet -- apps/mobile/app/_layout.tsx` then exits 0, `grep -c "<CameraLivePill />"` prints `1`, and the route test reruns green with 5 passing.
- Other negative controls are built into the tests: the modal guard's self-check flags a synthetic bare `Modal` import and `formSheet`/`modal` presentations, and the live store's source check holds.

### Manual verification (pending human)

- The pill paints above a native modal, a form sheet and a `Stack` modal presentation on iOS and Android, and returns after the app comes back to the foreground. How to verify: run the AC-4.11 device test on a development build (W4-W7 or WP10 `e2e/`). Status: **pending human verification**.
- The pill is first in screen-reader focus order on a live screen (UX-SPEC 4, 12). It is the last child of the root layout and sits top-left. How to verify: VoiceOver/TalkBack on a development build. Status: **pending human verification**.
- The Danish copy reads natively. How to verify: a native Danish reader reviews the `camera`, `pact`, `cast` and `nav` groups in `apps/mobile/lib/i18n/da.ts`. Status: **pending human verification**.
- The components match the prototypes' look (pill, band states, avatars, tab bar). How to verify: compare a development build screen against `delivery/cotraining/prototypes/`. Status: **pending human verification**.

## Rework 2

Work list: `.rpi-tracking/reviews/2026-12-21/wp8-shared-components-review.md` (round 1, Needs Rework: F-M1 and F-m1 to F-m7). Date 2026-12-22, same run `wf-wave-dom-week-close-streak-verdict`. Only those items were changed; no path dirty at the start that this stage did not write was touched.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `apps/mobile/components/PactBand.tsx`, `apps/mobile/components/PactBand.test.tsx`, `apps/mobile/lib/tokens/tokens.contrast.test.ts`, `docs/DECISIONS.md` | Milestone `edge` is now `on-band` (was `band-edge`). Measured with the repo's `contrastRatio` on a scratch copy of `lib/tokens`: `on-band` on `band` 10.82 light / 10.14 dark (was 2.24 / 2.67). That pair is already a `text` row (4.5:1, stricter than the 3:1 UI bar), and a duplicate (fg, bg, theme) is refused by the table's own test, so the row's `why` now names the halo instead of adding a second row. A new PactBand test pins the halo's `borderColor` to `themes.light['on-band']`, tying the drawn mark to the table row. DECISIONS W3 item 7 rewritten. |
| F-m1 (RT4, RT9, RT13) | `apps/mobile/components/modal-guard.test.ts`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` | Guard widened: named import beside a default, re-export, namespace or default import used as `X.Modal` / `X['Modal']`, and `require('react-native')` in a file that names `Modal`; scans `.js`/`.jsx` too. New self-check cases for each bypass form plus three negatives (namespace `RN.View`, a `require` of `View`, a type import beside `LiveAwareModal`). Not caught, and now said in the file header, AGENTS.md and DECISIONS item 2: a presentation set through a variable, and a third-party sheet library. |
| F-m2 (RT2) | `apps/mobile/lib/tokens/tokens.contrast.test.ts`, `docs/DECISIONS.md` | At-risk ring row is now `rescue` on `rescue-soft` (4.95 light / 7.40 dark), the chip it is drawn on. |
| F-m3 (RT3) | `apps/mobile/lib/tokens/tokens.contrast.test.ts`, `docs/DECISIONS.md` | Removed the `text-primary` on `surface-raised` row: no component draws that pair (the header paints `surface-page`, covered by the existing `text-primary`/`surface-page` row; the tab bar uses `ink` and `text-secondary` on `surface-raised`, both still in the table). DECISIONS item 7 says so. |
| F-m4 (RT8) | `apps/mobile/components/CameraLivePill.test.tsx` | Dropped the reduced-motion test that could not fail (the capturing test already asserts the filled lens and the words). It returns with the pulse and the `useReducedMotion` read (AC-8.9). |
| F-m5 (RT16) | `apps/mobile/components/metrics.ts`, `apps/mobile/components/CameraLivePill.tsx`, `apps/mobile/components/ScreenHeader.tsx`, `apps/mobile/components/nav.test.tsx`, `apps/mobile/components/CameraLivePill.test.tsx`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md` | New `PILL_OFFSET` (`space[1]`) and `PILL_CLEARANCE` (`PILL_OFFSET + PILL_RESERVE`). The pill's top is `insets.top + PILL_OFFSET`; the header's `paddingTop` is `insets.top + PILL_CLEARANCE`, so the header row starts where the pill ends. New nav test: header padding >= pill top + pill minimum height. The pill test now pins `top` to `insets.top + PILL_OFFSET` (was `>= insets.top`). |
| F-m6 (RT17) | `apps/mobile/components/CameraLivePill.tsx`, `apps/mobile/components/CameraLivePill.test.tsx`, `docs/DECISIONS.md` | On iOS the pill calls `AccessibilityInfo.announceForAccessibility(words)` in an effect whenever the words change while live (Android keeps `accessibilityLiveRegion`). Two tests: iOS announces `live` on start and `capturing` on change, nothing while idle; Android announces nothing through this path. jest-expo's `AccessibilityInfo` mock keeps calls across tests, so each test clears the spy first. Negative control: removing the `Platform.OS !== 'ios'` condition turned the Android test red (1 failed, 8 passed); the file was restored from a copy and the condition is present once. Whether VoiceOver speaks it is still the device check's. |
| F-m7 (RT18) | `apps/mobile/lib/live/live-store.ts`, `apps/mobile/lib/live/live-store.test.ts`, `apps/mobile/components/CameraLivePill.test.tsx`, `apps/mobile/components/CameraLivePill.routes.test.tsx`, `apps/mobile/components/LiveAwareModal.test.tsx` | Removed `reset`; `endLive` sets the initial state and the tests' teardown calls `endLive`. |

Round 2 validation (worktree, slice staged with `git add apps/mobile docs/DECISIONS.md`):

- `node scripts/check.mjs`: **exit 0, "check: all 14 steps ok (--fast)"**; pytest 786 passed 59 skipped; contracts current; mobile lint ok (0 warnings), mobile typecheck ok, mobile jest **19 suites, 282 tests** (round 1: 278; +2 announce, +2 halo colour (one per component), +1 header clearance, +2 guard cases, -1 reduced-motion test, -2 for the removed contrast row in two themes: net +4). The contrast table passes in both themes with the changed rows.
- Route-test negative control re-run (its teardown changed): deleting `<CameraLivePill />` from `app/_layout.tsx` gave **2 failed, 3 passed**; `git checkout -- apps/mobile/app/_layout.tsx` restored it from the index (`git diff --stat` empty), and the route test reran **5 passed**.
- No CRLF in any staged file; no package, lockfile or `app.config.ts` change.

Not done, by design: RT5, RT6, RT7, RT10, RT11, RT12, RT14, RT19, RT20 are NOTEs, not on the work list; the lower-confidence focus-order note stays with the device check.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci`; no package file changed |
| Step 0.2 | `[x]` | baseline 10 suites, 206 tests; typecheck clean |
| Step 1.1 | `[x]` | `lib/live/live-store.ts` |
| Step 1.2 | `[x]` | `lib/live/live-store.test.ts` |
| Step 1.3 | `[x]` | `lib/i18n/da.ts`, `en.ts` |
| Step 1.4 | `[x]` | `components/metrics.ts` (adds `DIMMED`, `ROUND`; see Deviations) |
| Step 1.5 | `[x]` | `components/useReducedMotion.ts` |
| Step 1.6 | `[x]` | four planned pairs plus three UI boundaries; all pass, no swap |
| Step 2.1 | `[x]` | `components/LensMark.tsx` (adds `struck`) |
| Step 2.2 | `[x]` | `components/CameraLivePill.tsx` (no `reducedMotion` read; see Deviations) |
| Step 2.3 | `[x]` | `components/CameraLivePill.test.tsx` |
| Step 2.4 | `[x]` | `app/_layout.tsx`, import + one JSX line, no provider needed |
| Step 2.5 | `[x]` | `components/CameraLivePill.routes.test.tsx` |
| Step 2.6 | `[x]` | `components/LiveAwareModal.tsx` |
| Step 2.7 | `[x]` | `components/LiveAwareModal.test.tsx` |
| Step 2.8 | `[x]` | `components/modal-guard.test.ts` |
| Step 3.1 | `[x]` | `components/PactBand.tsx` |
| Step 3.2 | `[x]` | `components/PactBand.test.tsx` |
| Step 4.1 | `[x]` | `components/MemberAvatar.tsx` |
| Step 4.2 | `[x]` | `components/Cast.tsx` |
| Step 4.3 | `[x]` | `components/Cast.test.tsx` |
| Step 5.1 | `[x]` | `components/ScreenHeader.tsx` |
| Step 5.2 | `[x]` | `components/TabBar.tsx` |
| Step 5.3 | `[x]` | `components/nav.test.tsx` |
| Step 6.1 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 6.2 | `[x]` | `docs/DECISIONS.md` W3 section |
| Step 7.1 | `[x]` | lint, typecheck, 19 suites / 278 tests |
| Step 7.2 | `[x]` | bounds hold |
| Step 7.3 | `[x]` | staged; `node scripts/check.mjs` exit 0, 14 steps ok |
| Step 7.4 | `[x]` | red without the line, green after the index restore |
| Step 7.5 | `[x]` | minor fixes inline (RNTL 14 queries, tablist query, CRLF) |
| Step 7.6 | `[x]` | nothing beyond minor; no stop needed |
| Step 5.4 (added) | `[x]` | `components/useReducedMotion.test.ts`; see Deviations |

## Additional or Deviating Changes

1. **Phases 2 to 5 ran sequentially in one context, not as parallel subagents.**
   - Reason: the af-implementer role has no Agent tool. In a `/wf-*` workflow the script does the fan-out; inside a stage there is none. The phases' files are disjoint, so the order does not affect the result.
   - Trace: plan `<!-- parallelizable: true -->` on Phases 2-5; the relayed user request "build it in parallel".
2. **`LiveAwareModal` has no `SafeAreaProvider` of its own.**
   - Reason: a provider inside the modal without measured metrics rendered nothing under jest (the first two test failures). The pill reads the root layout's safe-area context, which reaches the modal's React content. The test wraps it in a provider with synthetic metrics, as the root does.
   - Trace: Step 2.6.
3. **`CameraLivePill` does not call `useReducedMotion()`.** The plan's "carry the branch point as a `reducedMotion` read" would leave an unused variable (lint fails at `--max-warnings 0`) or need an artificial use. No animation ships, so the steady capturing ring is the reduced-motion still for both settings. The header comment names where the read goes when the pulse lands. `PactBand` does not read it either, for the same reason.
   - Reason: avoid dead or invented code. The behaviour UX-SPEC 12 asks for (a steady ring) holds.
   - Trace: Steps 2.2, 3.1; DECISIONS W3 item 9.
4. **Added step: `components/useReducedMotion.test.ts`.**
   - Reason: with no component reading the hook yet (item 3), the plan's "tested there by mocking `AccessibilityInfo`" would leave the hook untested. Its own test covers the read, the event and the unsubscribe.
   - Trace: Step 1.5.
5. **Three more contrast pairs** beyond Step 1.6's four, all UI-kind (3:1): `partner` on `surface-raised`, `you-edge` on `surface-page`, `rescue` on `surface-page`.
   - Reason: the avatar rings and the at-risk ring are boundaries the components draw. The contrast test says "a new token pair is added here".
   - Trace: Steps 1.6, 3.1, 4.1.
6. **`metrics.ts` also exports `DIMMED` (0.45) and `ROUND` (999).**
   - Reason: Step 3.1 names "a named constant" for the dimmed band opacity, and circles need a radius that is not on the `radius` scale. Both are named and commented, not raw literals in components.
   - Trace: Steps 1.4, 3.1.
7. **`LensMark` takes `struck`** (a diagonal through the lens) as well as `filled`.
   - Reason: Step 2.2 asks for "the lens mark struck" when the camera is off. Putting the strike in the mark keeps the pill simple.
   - Trace: Steps 2.1, 2.2.
8. **No-image assertions walk `screen.toJSON()` host types** instead of using `UNSAFE_queryAllByType(Image)`.
   - Reason: `@testing-library/react-native` 14 has no UNSAFE queries.
   - Trace: Steps 3.2, 4.3.
9. **The tablist test reads the container's props** instead of using `getByRole('tablist')`.
   - Reason: RNTL matches roles only on accessibility elements, and making the tablist `accessible` would group its tabs into one element for screen readers.
   - Trace: Step 5.3.
10. **`Cast` uses `accessibilityRole="summary"` for the group label.**
    - Reason: the plan names the group label but not a role. React Native's View needs a role for the label to read as a group summary.
    - Trace: Step 4.2.
11. **DECISIONS W3 item 11 (focus order)** is extra. UX-SPEC 4 and 12 ask that the pill be first in focus order, and the plan mounts it last in the tree so it paints above the stack. The tension is recorded and handed to the device check.
    - Trace: Step 2.4; Manual verification.

## Blockers

None.

## Release Summary

Round 2 (review rework) changed 15 source and doc paths of these, plus this log, and added none: the contrast fix for the milestone halo, the wider modal guard, the header clearance, the iOS announcement and the removed `reset`; see `## Rework 2`. There are 27 paths: 21 added (20 under `apps/mobile/components/` and `apps/mobile/lib/live/`, plus this log) and 6 modified (`apps/mobile/app/_layout.tsx`, `lib/i18n/da.ts`, `lib/i18n/en.ts`, `lib/tokens/tokens.contrast.test.ts`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`). No dependency, lockfile, `app.config.ts` or permission change, and no camera, push, realtime or API code (D6). The slice's source files are staged in the worktree, not committed; the main session owns the commit. Nothing is deployed and there is no remote. The indicator renders only when the store says `live`, and nothing in the app sets it yet, so the current TestFlight build is visually unchanged. The device checks under Manual verification are open: native modal and sheet painting, the return to the foreground, and focus order. The native Danish read is open too.
