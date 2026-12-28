<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp8-a11y-pass-2 | agent: research:wp8-a11y-pass-2 -->
# Research: CoTraining accessibility pass 2 (slice wp8-a11y-pass-2)

**Commit:** 844fb5cdee98abe31887ecf72b8c6503748dff72
**Branch:** run/wp8-a11y-pass-2
**Repo:** cotraining (worktree `C:/dev/af-wt/wp8-a11y-pass-2`, external repository `C:/dev/cotraining`)
**Date:** 2026-12-28

Accessibility pass 2 (AC-8.7; cotraining-D6, cotraining-D8) over the screens pass 1 left: Today, Plan week, streak, recap, the rescue pieces shown on Today and Plan week, `app/_layout.tsx` and the route tests. Same standard as pass 1 (labels and roles, headers, reading order, 44 pt, dynamic type, announcements, reduced motion), using pass 1's helper `lib/testing/a11y.ts`. Paths below are relative to `apps/mobile/` unless they start with `docs/` or `.rpi-tracking/`. Citations anchor to the commit above. Skill texts read in the platform directory: `rpi-research` v1.1.0 (e8878b30dd5a) and `rpi-conventions` v1.1.13 (67c025802547), both equal to `SKILLS.lock.json`. The `Agent` tool is not available to this role: no lens was delegated, every lens was run in this context. `node_modules` is not installed in the worktree, so no check was run (research changes no code); the implementer installs with `npm ci` first.

## Scope and Success Criteria

- Scope in: `features/today`, `features/plan`, `features/streak` (with `TodayStreak` and the `StreakChip`/`PactBand` in `components/PactBand.tsx` as used there), `features/recap` (with `RecapLink`), the rescue elements on Today and Plan week (`features/rescue/RescueOffers.tsx`, `RescueRowItem.tsx`), `app/_layout.tsx`, the route tests (`features/pact/routes.test.tsx`, `components/CameraLivePill.routes.test.tsx`), `components/motion-guard.test.ts`, the new `a11y` catalogue block, `apps/mobile/AGENTS.md`, a new `W9 decisions (slice wp8-a11y-pass-2, 2026-12-28)` section in `docs/DECISIONS.md`, and the changes log's statement on AC-8.7.
- Scope out: `services/`, `packages/`, `infra/`, `scripts/`, `apps/web`; any visual redesign; `features/home/HomeScreen.tsx` (unrouted, two unlabelled Pressables at lines 34 and 57 per pass 1; not in the task's list, so recorded under Open Decisions); camera, push, media, realtime, cloud, `eas`.
- Assumptions:
  - Nobody can be asked, so each choice below is taken on the recommendation and listed for David.
  - The changes log's `## Pass 2 input` (`.rpi-tracking/changes/2026-12-27/wp8-a11y-pass-1-changes.md:182-193`) is the work list; the task text agrees with it.
  - Pass 1's helper, announcer and motion guard are on `main` (6eba251) and are used as they are; `lib/testing/a11y.ts` is extended only if a gap shows (none found, see Evidence).
  - Mobile jest can flake once under load: rerun alone and record. A `ct_owner` failure in the API's db tests is another slice's concurrent run: record, wait, rerun.
- Success criteria for this research:
  - The planner can begin without re-investigating which file needs which change: the per-file table under Selected Approach covers every item of pass 1's `## Pass 2 input`.
  - The selected approach reuses pass 1's mechanisms (helper, `useAnnounce`, `TextLink`, shared `minHeight`), each cited.
  - The three negative controls named in the task each have a place to land.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp8-a11y-pass-2 --term a11y-pass-2 --term "accessibility pass 2" --term wp8-a11y --repo C:/dev/af-wt/wp8-a11y-pass-2`, run from the platform directory, exit 0 with 28 hits. Every hit is `wp8-a11y-pass-1` (commit 6eba251 and its union review log 844fb5c; its research, plan, changes, review and seal files at HEAD, in `C:/dev/cotraining` and in `C:/dev/af-wt/w9a-union`): related, the slice this one continues, not the same change. No hit names `wp8-a11y-pass-2`, `a11y-pass-2` or "accessibility pass 2": no branch, commit or worktree file holds pass 2 (`branches: 0`).
- Task kind: change - STAGE-INPUT `taskKind`; the task hardens existing screens.
- Premise: CONFIRMED - the claims the task rests on, each checked at the commit: (1) none of the in-scope tests uses the helper: the files importing `lib/testing/a11y` are the 18 listed by `grep -ln "lib/testing/a11y"` over `features components app` and none is under `features/today`, `plan`, `streak` or `recap`, nor a route test; `features/today/TodayScreen.test.tsx` has four `describe`s (lines 96, 129, 265, 474) and no call. (2) Plan's chips are labelled with the visible short text only: `SlotPicker.tsx:379-380` sets `accessibilityLabel={label}`, and the day label is `weekdayText` (`features/plan/week.ts:109-112`, `weekday: 'short'`) plus `clockText` when chosen (`SlotPicker.tsx:437`). (3) Plan's saved and sent lines have a live region and no iOS announcement: `PlanScreen.tsx:140-144`, `SessionRow.tsx:164-168`; `grep -rn "AccessibilityInfo\|accessibilityLiveRegion"` over today, plan, streak, recap finds only those two files' live regions. (4) Streak and recap are outside the motion guard: `components/motion-guard.test.ts:309-318` lists eight directories, neither `features/today`, `plan`, `streak` nor `recap`. (5) The layout's loading overlay is an unlabelled `ActivityIndicator` (`app/_layout.tsx:277-281`) and the held-invite redirect is silent (`app/_layout.tsx:237-244`). (6) One item of pass 1's input is already done: it says Today's pending, miss and rescue section titles need `header`, but `PendingVerify.tsx:28`, `RescueOffers.tsx:374` and `TodayScreen.tsx:106` are headers already; only Plan's sub-titles (`PlanScreen.tsx:186,196,208`) and Recap's `Member` names are plain `ui.body`. The narrowed item does not change the slice's need; recorded here so the plan does not redo it.

## Research Questions

- Q1. Which controls, statuses and titles in scope lack a label, a role, a header, a 44 pt floor or an announcement? (Answered per file under Evidence.)
- Q2. Does the shared floor pass 1 added already carry the Plan chips and keys to 44 pt, and does the helper see them? (Yes: `features/auth/ui.tsx:170-181` and `lib/testing/a11y.ts:154-161`.)
- Q3. How does Today announce a refresh result without breaking the camera route test's single announcement? (`useAnnounce` with `skipInitial`; the route test counts announcements on `/`, `components/CameraLivePill.routes.test.tsx:274-289`.)
- Q4. What names do the Plan chips need, and can they be had without new copy? (Intl long names, no catalogue string; Open Decision 1.)
- Q5. Which streak and recap statuses are already one accessible element, and which are loose lines? (`StreakChip`, `PactBand`, `Skeleton` are one element; recap's member lines are loose.)
- Q6. What does `app/_layout.tsx` need, and what do the route tests need? (Evidence below.)
- Q7. What can tests show for AC-8.7, and what only a device can? (Last section of Selected Approach.)

## Selected Approach

Extend pass 1 in place: no new mechanism, only its pieces applied to the files it left. Each in-scope screen test gets `checkEachTest()` in every `describe`; each gap the helper then reports is fixed in the component with tokens and shared components, and each announcement is a `useAnnounce` call with its own iOS spy test.

**Rationale:** pass 1 already built and reviewed the helper, the announcer, `TextLink`, the shared 44 pt floor, the grouped-name pattern (`VerdictLine`, `WeekProgress`) and the motion guard (`docs/DECISIONS.md:661-675`, decisions 1 to 9); pass 2's own input list reuses them one for one. Plan's chips and keys already inherit `minHeight: MIN_TARGET` and `minWidth` from `ui.styles.chip` and `button` (`features/auth/ui.tsx:170-181`), so the work there is names, headers and announcements, not geometry. A second mechanism would split the convention in two.

**Pattern reference:** `features/settings/SettingsScreen.tsx` with `features/settings/SettingsScreen.test.tsx:149-158` (a saved line announced on iOS, silent on mount, tested through a spy on `AccessibilityInfo.announceForAccessibility`); `features/checkin/VerdictLine.tsx:403-428` and `WeekProgress.tsx:17-59` (one accessible element with a joined name); `features/auth/ui.tsx:92-100` (`TextLink`).

**Implementation impact (preview, not a plan), by file:**

| File | Change | Basis |
| --- | --- | --- |
| `features/today/TodayScreen.test.tsx` | `checkEachTest()` in each of its 4 `describe`s; an iOS announcement test; negative control: a rendered unlabelled pressable fails the helper (a scratch component, as `lib/testing/a11y.test.tsx` does) | pass 1 input; task negative control 1 |
| `features/today/TodayScreen.tsx` | `useAnnounce` of the refresh result (Open Decision 2), never on mount; no other geometry change (every key is `ActionButton`, 44 pt) | `TodayScreen.tsx:216-222` |
| `features/streak/TodayStreak.tsx`, `TodayStreak.test.tsx` | The link (`:290-299`) wraps `StreakChip`, itself `accessible` with the same words (`PactBand.tsx:86-92`): one accessible element nested in another is read once on iOS, but the helper walks both; assert one name per state and a link name that contains the chip's words; negative control 2 here and in `StreakScreen.test.tsx` and `RecapScreen.test.tsx`: strip the chip's `accessibilityLabel` and the test fails | task negative control 2 |
| `components/PactBand.tsx` | `StreakChip`'s `row` (`:123-130`) and `PactBand`'s `row` (`:133`) have no `flexWrap` or shrink: add `flexWrap: 'wrap'` (and `flexShrink: 1` on the words) so the state and weeks wrap at large type; the band mark stays decorative (`accessible={false}`, `:55`) | dynamic type; `PactBand.test.tsx` already calls `checkEachTest` |
| `features/streak/StreakScreen.tsx`, `.test.tsx` | `checkEachTest()`; the screen has no header of its own beyond `ScreenHeader`: keep (a header exists); announce the band's words when a Retry succeeds (Open Decision 2) | `StreakScreen.tsx:263-306` |
| `features/recap/RecapScreen.tsx`, `.test.tsx` | `Member` (`:390-404`) becomes one accessible `text` element with a joined name (name, counted, missed, rescued), as `WeekProgress`; the `StreakChip` and its `recap.reached` line read in order under their header; `checkEachTest()`; announce after a successful Retry | `RecapScreen.tsx:390-404`, `:464-479` |
| `features/recap/RecapLink.tsx`, `.test.tsx` | already a labelled `link` at `minHeight: MIN_TARGET` (`:343-346`); add `checkEachTest({ header: false })` and a per-state assertion | component test |
| `features/plan/SlotPicker.tsx`, `week.ts` | day chip name in full: a new pure `weekdayLongText(day, language)` (Intl `weekday: 'long'`, `day`, `month: 'long'`) beside `weekdayText`; `Chip` takes an optional `name` for `accessibilityLabel` while the visible text stays the short one; time chips keep `HH:MM` as their name; the horizontal time row (`:453`) stays (nothing is clipped; scrolling is not clipping) | Open Decision 1 |
| `features/plan/SessionRow.tsx` | `MovePicker` chips get the same long names; `useAnnounce` of the sent line (`:164-168`) and of the answered line; Approve and Decline are `ActionButton`s (44 pt) | `SessionRow.tsx:48-111,164-168` |
| `features/plan/PlanScreen.tsx` | `useAnnounce(saved ? t('plan.saved') : null)` in `PlanningWeek` (`:140-144`); `plan.yours`, `plan.partners` and `rescue.rescuesTitle` (`:186,196,208`) get `accessibilityRole="header"`; reading order checked: render order is the visual order | `PlanScreen.tsx:186,196,208` |
| `features/plan/PlanScreen.test.tsx`, `CheckInEntry` (no file change) | `checkEachTest()` in each of its 7 `describe`s (`:127,276,386,509,590,686,800`); iOS announcement tests for saved, reschedule sent, answered; negative control 3: a 43 pt control on Plan week fails (the helper's 43 pt control exists in `lib/testing/a11y.test.tsx`; here a Plan-week-rendered case proves the screen's chips and keys sit at or over 44) | task negative control 3 |
| `features/rescue/RescueOffers.tsx`, `RescueRowItem.tsx` | already labelled `ActionButton`s and a header (`:374`); the row title (`RescueRowItem.tsx:431`) is a plain `ui.body`; leave as is unless the helper reports; covered by Today's and Plan's `checkEachTest` | `RescueRowItem.tsx:429-453` |
| `app/_layout.tsx` | the loading overlay (`:277-281`) becomes one `progressbar` element named `t('loading')` (the key Skeleton uses, `features/pact/Skeleton.tsx:19`); the held-invite redirect (`:237-244`) stays silent by decision (Open Decision 3); the modal guard routes need nothing (route set unchanged, `:210-218`); the `AccountBar` mount is `TopChrome` (`features/auth/TopChrome.tsx:23-24`), already covered by `TopChrome.test.tsx` | `_layout.tsx` |
| `features/pact/routes.test.tsx`, `components/CameraLivePill.routes.test.tsx` | `expectAccessibleControls()` and `expectTextScales()` after each route renders (the second keeps its count: 1, then 2 announcements on `/`); no header asserted on a redirect | pass 1 input |
| `components/motion-guard.test.ts` | add `features/today`, `features/plan`, `features/streak`, `features/recap` to `SCANNED` (`:309-318`) and a `toContain` for one file of each | pass 1 decision 9 |
| `lib/i18n/da.ts`, `en.ts` | one new `a11y` block, only if Open Decision 2 is taken (key used, in both languages, or `catalogues.test.ts:171` fails) | `catalogues.test.ts:141-186` |
| `AGENTS.md`, `docs/DECISIONS.md`, changes log | the AC-8.7 statement (below); a `W9 decisions (slice wp8-a11y-pass-2, 2026-12-28)` section placed before `## David's decisions` (`docs/DECISIONS.md:676`) | task |

**AC-8.7 statement the changes log and AGENTS.md should make:** every built routed screen (auth, pact, profile, settings, Today, Plan week, verify, rescue, streak, recap, with `components/`) is checked by `checkEachTest()` for a label, a role and a 44 pt computed target on every control, text that scales and wraps, and a header; announcements have iOS spy tests; no animation exists outside `components/streak-motion.tsx` (guard). What tests cannot show and only VoiceOver or TalkBack on a device can: the spoken reading order and focus movement; that a joined name reads as one natural phrase in Danish and English (and the long day names read well); that the iOS announcements are spoken and not swallowed by a focus change; that nested accessible elements (the streak link around the chip) read once; that the redirect after sign-in moves focus to the preview's title; real layout at the largest accessibility text size without clipping (jest has no layout engine, `lib/testing/a11y.ts:10-11`); the measured size of every target (the 44 pt is computed from style); Android's live regions; switch control and external-keyboard focus rings (UX-SPEC 12); reduced-motion behaviour with the OS setting on. That is David's hand step on TestFlight (E8-6), alongside the Danish copy read.

## Evidence

### Codebase

- `.rpi-tracking/changes/2026-12-27/wp8-a11y-pass-1-changes.md:182-193` - the `## Pass 2 input` list: Today `checkEachTest`, headers and refresh announcement; Plan chips, `checkEachTest`, saved and reschedule announcements; streak and recap grouped names, headers, announcement, motion-guard scan; `_layout` redirect, test sign-in strip and `AccountBar`; the two route tests keeping the one camera announcement; `HomeScreen` (out of this task's list); inherited shared styles, the `ErrorText` announcement and the `AccountBar` links.
- `lib/testing/a11y.ts:154-161,173-187,189-206,208-216,241-250` - `hitArea`, `expectAccessibleControls`, `expectTextScales`, `expectHeader`, `checkEachTest`. It ignores `hitSlop` (`:16-18`), requires label and role on every press handler or interactive role, and a height of 44 from `height`, `minHeight` or padding plus one line. No extension is needed for the in-scope screens; one possible gap: a `Link` or non-interactive-role host with `onPress` is covered, a `ScrollView` is not interactive.
- `features/auth/ui.tsx:18-41,52-64,82-100,113-190` - `ActionButton` (role, label, `minHeight`), `ErrorText` (announces on mount, `skipInitial: false`), `TextLink`, `styles.chip` (`minHeight`, `minWidth`, centred), `linkTarget`. Today's, Plan's, streak's and recap's keys are all `ActionButton` or `Chip` or a labelled `Pressable` at `MIN_TARGET`: `TodayStreak.tsx:303`, `RecapLink.tsx:344`, `SlotPicker.tsx:385` (`ui.chip`).
- `components/announce.ts:11-39` - `announce` (iOS only, non-empty) and `useAnnounce(message, { skipInitial = true })` (speaks a changed non-empty value; first render skipped).
- `features/today/TodayScreen.tsx:79-94,104-157,216-222` - states: loading (`Skeleton`, a labelled progressbar), error with Retry (`ErrorText`, announced), stale block with `ErrorText`, a `Text` last-updated line and Retry; the week block is a header (`:106`), `WeekProgress` and `VerdictLine` are grouped elements. The stale block clears silently when a refetch succeeds: no announcement.
- `features/today/TodayScreen.test.tsx:96,129,265,474` - four `describe`s, none with the helper; the file mocks `expo-router` with `useRouter` only (`:34`).
- `features/streak/TodayStreak.tsx:261-300` - loading block is an accessible progressbar named `loading` (`:277-283`); the loaded chip is a `Pressable` `link` whose name is `streak.open` with state and weeks (`:288-295`), minHeight and minWidth 44 (`:303`).
- `components/PactBand.tsx:42-48,82-120,122-166` - one words function (`useStreakWords`) builds the label `state, weeks[, hours]`; `StreakChip` and `PactBand` are `accessible`, role `text`, with that label; the `Band` mark is `accessible={false}`; rows have no wrap (`:123-135`).
- `features/streak/StreakScreen.tsx:263-306` - states: error or offline (`ErrorText`, Retry), loading (`Skeleton`), empty (`ui.body`), the band in a `View`. Its only header is `ScreenHeader`'s.
- `features/recap/RecapScreen.tsx:354-404,449-501` - headers on week, sessions, streak and forfeits; `Member` is four loose `Text` lines; the streak change reads `StreakChip` then a label line; forfeits are loose labelled lines.
- `features/recap/RecapLink.tsx:326-346` - labelled `link` at `minHeight: MIN_TARGET`; renders null for an open week.
- `features/plan/SlotPicker.tsx:364-390,429-467` and `features/plan/week.ts:103-118` - `Chip` role `button`, label = visible text, `selected` and `disabled` in state; `weekdayText` is `weekday: 'short'` plus `day`; `clockText` is `HH:MM`; the time row is a horizontal `ScrollView`.
- `features/plan/PlanScreen.tsx:107-152,156-224,226-235,260-341` - saved line with `accessibilityLiveRegion="polite"` only (`:140-144`); `WeekSection` title is a header (`:229`); `plan.yours`, `plan.partners` and `rescue.rescuesTitle` are plain `Text` (`:186,196,208`); states loading, inactive, me unknown, offline or error with Retry, planning, locked.
- `features/plan/SessionRow.tsx:48-111,164-168,189-205` - the Move picker chips (day short text, time `HH:MM`), a sent line with a live region only; Approve and Decline are `ActionButton`s.
- `features/rescue/RescueOffers.tsx:360-390`, `RescueRowItem.tsx:409-455` - header on the offers title; labelled `ActionButton`s for Rescue and Verify; the row's `VerdictLine` is grouped.
- `app/_layout.tsx:193-230,237-244,262-287` - guard set (one `hasPact` group: `pact/index`, `pact/terms`, `plan`, `verify/[session]`, `rescue/[session]`, `streak`, `recap/[week]`); the loading overlay is `ActivityIndicator` in an absolute-fill `View` with no name; `usePendingInviteRedirect` calls `router.replace` and announces nothing; the pill and `LiveAnnouncer` mount here.
- `features/auth/TopChrome.tsx:14-24` - mounts `DevSignInBanner` (`accessibilityRole="text"` on a `View`, `DevSignInBanner.tsx:14`) and `AccountBar` (three `TextLink`s, `AccountBar.tsx:12-22`), covered by `TopChrome.test.tsx` with `checkEachTest`.
- `components/CameraLivePill.routes.test.tsx:236-289` - renders every route through the real layout (`describe.each(routes)`) and holds the single-announcement count (1, then 2) on `/`. `features/pact/routes.test.tsx:176-463` - guards and deep links; its `describe`s have no helper call.
- `components/motion-guard.test.ts:309-362` - the scan list and its negative control; the header comment already says "features/today, plan, streak and recap join the scan in pass 2" (`:304`).
- `lib/i18n/catalogues.test.ts:141-186` - same keys in da and en, non-empty leaves, same placeholders, no unused key, no string literal outside the catalogue in screens and components.
- `docs/DECISIONS.md:661-675` - W8 decisions of pass 1 (items 1 to 10); item 8: no new copy in pass 1; item 10 lists pass 2.
- `apps/mobile/AGENTS.md` - the Accessibility convention bullet and the announcer rule to be extended; the layout table row for `lib/testing/`.

### External

- None. No library, platform document or URL was consulted: every claim above is from the repository at the recorded commit, and the platform record (`C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/SPEC.md:214` for AC-8.7; `design/UX-SPEC.md:224-237` for the accessibility floor, `:142,153,155` for the states of screens 5, 18 and 20) was read only.

### Conventions Observed

- Announce through `useAnnounce`, never on mount, iOS only, tested with a spy on `AccessibilityInfo.announceForAccessibility` and `mockClear()` first (`features/settings/SettingsScreen.test.tsx:149-158`).
- A status in several lines is one accessible `text` element with a joined name (`VerdictLine.tsx:413-419`, `WeekProgress.tsx:42`, `PactBand.tsx:105-110`).
- A section title is `accessibilityRole="header"` (`PendingVerify.tsx:28`, `RescueOffers.tsx:374`, `PlanScreen.tsx:229`).
- Targets by `minHeight`, never `hitSlop` (`AGENTS.md` Accessibility bullet; `lib/testing/a11y.ts:16-18`).
- A catalogue block of its own, away from `today`, `plan` and the end (`docs/DECISIONS.md` W8 wp6-streak-recap-mobile decision 12).
- Tests fold CRLF before parsing source (`components/motion-guard.test.ts:338-340`); files stay LF.

## Alternatives Evaluated

### Alternative A: reuse the visible text as the chip's name (pass 1's choice)

- Summary: leave `Chip`'s `accessibilityLabel` equal to its visible text ("Mon 4").
- Pros: no new code; keeps the visible words inside the name (WCAG 2.5.3 label in name), as pass 1 decision 8 chose.
- Cons: pass 1's own input asks for the day or time "in full"; a short Danish weekday with a full stop ("man. 4") reads poorly in a screen reader.
- Rejected because: pass 1 input line for Plan explicitly requires a full name; the selected approach keeps the visible number and weekday inside the longer name (the long name begins with the same weekday word), so label in name still holds by prefix.

### Alternative B: a per-screen helper or a second test utility for pass 2

- Summary: add new assertions for streak and recap.
- Pros: tailored messages.
- Cons: two helpers to maintain; the existing three assertions already cover label, role, target, scaling and header.
- Rejected because: `lib/testing/a11y.ts:173-250` already reports every gap found in the in-scope source; pass 1 decision 3 and 4 made it the one helper.

### Alternative C: announce every state change on Today, including each refetch

- Summary: speak whenever Today's data refetches.
- Pros: maximal feedback.
- Cons: Today refetches in the background; a spoken line on each would be noise, and the camera route test counts announcements on `/` (`components/CameraLivePill.routes.test.tsx:274-289`).
- Rejected because: UX-SPEC 12 asks for announced state changes, not every refetch (`design/UX-SPEC.md:229`); the selected approach speaks only the result of a refresh the user asked for (Retry after an error).

### Alternative D: reach 44 pt on any short control by `hitSlop`

- Summary: use slop on chips or links.
- Rejected because: pass 1 rework 2 removed it for the clipping reason (`docs/DECISIONS.md` W8 decision 2, `lib/testing/a11y.ts:16-18`); and no in-scope control is under 44 pt by style (`features/auth/ui.tsx:170-181`).

## Open Decisions for the User

Each is taken unattended on the recommendation and recorded in `W9 decisions`.

1. Names of the Plan chips - recommended: day chips named in full by a new `weekdayLongText` (long weekday, day, month, from Intl, in the app's language: no catalogue string), keeping the visible short text unchanged; time chips keep `HH:MM`. Alternative: keep the visible text (Alternative A), which keeps the name equal to what a voice-control user reads on screen. Needs a device check in Danish.
2. One new string for the result of a refresh the user asked for - recommended: a new catalogue block `a11y` with one key, `a11y.refreshed` (English "Updated", Danish "Opdateret"), spoken once on iOS when Today, the streak or the recap goes from an error to data after Retry; never on mount. David reads the Danish word (UX-SPEC 11). Alternative: no new string, reusing the band's or recap's own words as the announcement (no Danish to read, but a longer utterance and no "it worked" cue).
3. The held-invite redirect after sign-in - recommended: no announcement. `router.replace` moves to the preview, a new screen with its own title header (`features/pact/InvitePreviewScreen.tsx`, header asserted by `routes.test.tsx:412-436`), and the native stack moves VoiceOver focus; a second spoken line would double it. Add a route-test assertion that the preview and its header render after sign-in, and list the focus move under the device check. Alternative: announce the preview's title through `useAnnounce`.
4. `features/home/HomeScreen.tsx` - recommended: leave it (unrouted since W5 decision 11, outside the task's list) and carry it to a clean-up slice; it is not an AC-8.7 surface because the user cannot reach it. Alternative: delete it with its test.
5. A Chip's accessible name versus its visible text for the time row - recommended: no change (a clock time is its own full name). Alternative: a spoken form ("18:00" read as "six PM"), left to the screen reader.

## Potential Next Research

- Device pass at the largest accessibility size in Danish and English with VoiceOver and TalkBack (AC-8.7, E8-6) - Reason: jest cannot lay out or speak. Reference: `docs/DECISIONS.md:661-675` item 6; UX-SPEC 12.
- Chain-level jest worker cap in `scripts/check.mjs` - Reason: pass 1 found `RescueScreen.test.tsx`'s cold start times out in the parallel chain (`COLD_START_WAIT_MS`); out of this slice's file ownership. Reference: pass 1 changes log, `## Additional or Deviating Changes`.
- `features/home/HomeScreen.tsx` clean-up - Reason: unrouted, two unlabelled pressables. Reference: pass 1 `## Pass 2 input`.
- Rerun `wp6-streak-recap-mobile-r2`'s tests after both slices land - Reason: the shared 44 pt floor, the one-element `VerdictLine` and `WeekProgress`, and the taller account bar reach Today, Plan, streak and recap. Reference: pass 1 `## Pass 2 input`, last two bullets.
