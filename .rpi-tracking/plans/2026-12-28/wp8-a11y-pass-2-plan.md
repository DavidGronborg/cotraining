<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp8-a11y-pass-2 | agent: plan:wp8-a11y-pass-2 -->
# Implementation Plan: CoTraining accessibility pass 2 (slice wp8-a11y-pass-2)

**Research:** `.rpi-tracking/research/2026-12-28/wp8-a11y-pass-2-research.md`
**Date:** 2026-12-28
**Task kind:** change - STAGE-INPUT `taskKind`; hardens existing screens to AC-8.7, no defect report behind it
Recurrence verdict: DOWN - the class "a built screen ships without accessibility assertions" goes down because every in-scope screen and route test now calls pass 1's `checkEachTest()`, so an unlabelled, roleless or under-44-pt control fails `node scripts/check.mjs`

Paths are relative to `apps/mobile/` unless they start with `docs/`, `.rpi-tracking/` or `scripts/`. The worktree is `C:/dev/af-wt/wp8-a11y-pass-2` (external repository `C:/dev/cotraining`, branch `run/wp8-a11y-pass-2`, base 844fb5c). Its rules are the repo's `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md`; the verification command is theirs (`node scripts/check.mjs`). Skill texts read in the platform directory: `rpi-plan` v1.1.0 (9902e1db174e) and `rpi-conventions` v1.1.13 (67c025802547), both equal to `SKILLS.lock.json`. Nobody could be asked: the research's five open decisions are taken on its recommendation, listed under Open Decisions, and recorded by the implementer in `docs/DECISIONS.md` `W9 decisions`.

**Citation note.** Several of the research's line numbers do not match the files at 844fb5c (for example it cites `TodayStreak.tsx:261-300` and `RecapScreen.tsx:390-404`; the files are 74 and 196 lines long). The facts it states were re-checked by symbol at the commit and hold; this plan cites the lines read at 844fb5c and otherwise names the symbol. No finding was contradicted, so Research is not reopened.

## Overview

Apply pass 1's accessibility mechanisms (the `lib/testing/a11y.ts` helper, `useAnnounce`, joined-name status elements, headers, the shared 44 pt floor, the motion guard) to Today, Plan week, streak, recap, the rescue pieces they show, `app/_layout.tsx` and the two route tests, closing every item of pass 1's `## Pass 2 input`.

## Objectives

### User Requirements

- "accessibility pass 2, the same standard as pass 1 (labels and roles on every pressable and meaningful status, headers, reading order, 44 pt hit areas, dynamic type without clipping and with wrapping, announcements for state changes, reduced motion), over features/today, features/plan, features/streak (including TodayStreak and the streak band as used there), features/recap (including RecapLink), the rescue elements shown on Today and Plan week, app/_layout.tsx (the modal guard routes and the AccountBar mount) and the route tests where they need an a11y assertion." — Source: STAGE-INPUT `task`
- "Use pass 1's helper in each in-scope screen's test. Close every item in pass 1's `## Pass 2 input`." — Source: STAGE-INPUT `task`; list at `.rpi-tracking/changes/2026-12-27/wp8-a11y-pass-1-changes.md` `## Pass 2 input`
- "Copy: any new strings in da and en in their own catalogue block; the copy catalogue test stays green. No visual redesign: tokens and shared components only." — Source: STAGE-INPUT `task`
- "state in the changes log and in apps/mobile/AGENTS.md whether every built screen now meets AC-8.7 as far as tests can show, and list what only a VoiceOver or TalkBack check on a device can confirm" — Source: STAGE-INPUT `task`
- A new `W9 decisions (slice wp8-a11y-pass-2, 2026-12-28)` section in `docs/DECISIONS.md`; no edit under `services/`, `packages/`, `infra/`, `scripts/`, `apps/web` — Source: STAGE-INPUT `task` (file ownership)
- Bounds D6: synthetic only; no secrets, ids or keys; no cloud; no git remote; no camera, push, media or realtime code; no `eas` command — Source: STAGE-INPUT `task`
- Verification: `node scripts/check.mjs` exits 0 with the slice staged; negative controls: an unlabelled pressable on Today fails the helper's test; a streak or recap status without an accessible description fails its test; a touch target under 44 pt on Plan week fails — Source: STAGE-INPUT `task`

### Derived Objectives

- Plan's day chips carry a full spoken name (long weekday, day, month) while the visible short text stays — Derived from: research Open Decision 1; pass 1 `## Pass 2 input` (Plan bullet)
- One new string `a11y.refreshed` ("Updated" / "Opdateret") is spoken on iOS when a Retry the user pressed brings data back on Today, the streak screen, Today's streak chip or the recap; never on mount — Derived from: research Open Decision 2; pass 1 input (Today and streak/recap bullets)
- The saved plan line and the sent / answered reschedule lines are announced on iOS — Derived from: research §Evidence (`PlanScreen.tsx:140-144`, `SessionRow.tsx:164-168`)
- Plan's three sub-titles (`plan.yours`, `plan.partners`, `rescue.rescuesTitle`) are headers — Derived from: research §Start Gates premise (6)
- Recap's member figures read as one element each — Derived from: research §Selected Approach (RecapScreen row); pass 1 input (streak/recap bullet)
- Today's streak link names the hours left when the streak is at risk (today the link's name drops the chip's third word, `pact.hoursLeft`, and the link hides the chip from a screen reader) — Derived from: planner check of `TodayStreak.tsx:51-62` against `components/PactBand.tsx:42-48`, within research §Selected Approach (TodayStreak row: "a link name that contains the chip's words")
- The streak chip's and band's word rows wrap at large type — Derived from: research §Selected Approach (PactBand row)
- The layout's loading overlay is one named `progressbar` — Derived from: research §Evidence (`app/_layout.tsx:110-115` at 844fb5c)
- `features/today`, `plan`, `streak`, `recap` join the motion guard — Derived from: pass 1 input; `components/motion-guard.test.ts:7`
- The changes log and `AGENTS.md` carry the AC-8.7 statement and the device-only list — Derived from: user requirement 4; research §Selected Approach "AC-8.7 statement"

## Root Cause and Fix

N/A - change: an accessibility hardening pass over built screens, not a defect fix.

## Context

### Files this plan touches

Modify:

- `apps/mobile/features/today/TodayScreen.tsx` — refresh announcements (stale block and `ThisWeek` error)
- `apps/mobile/features/today/TodayScreen.test.tsx` — `checkEachTest()`, iOS announcement tests, negative control 1
- `apps/mobile/features/streak/TodayStreak.tsx` — link name carries the hours; refresh announcement
- `apps/mobile/features/streak/TodayStreak.test.tsx` — `checkEachTest({ header: false })`, per-state names, negative control 2
- `apps/mobile/features/streak/StreakScreen.tsx` — refresh announcement
- `apps/mobile/features/streak/StreakScreen.test.tsx` — `checkEachTest()`, band name assertion, announcement test
- `apps/mobile/components/PactBand.tsx` — word rows wrap (`flexWrap`, `flexShrink`)
- `apps/mobile/components/PactBand.test.tsx` — wrap assertion
- `apps/mobile/features/recap/RecapScreen.tsx` — `Member` as one accessible element; refresh announcement
- `apps/mobile/features/recap/RecapScreen.test.tsx` — `checkEachTest()`, member and streak names, announcement test, negative control 2 (recap)
- `apps/mobile/features/recap/RecapLink.test.tsx` — `checkEachTest({ header: false })`, per-state name
- `apps/mobile/features/plan/week.ts` — new `weekdayLongText`
- `apps/mobile/features/plan/week.test.ts` — `weekdayLongText` tests
- `apps/mobile/features/plan/SlotPicker.tsx` — `Chip` optional `name`; day chips named in full
- `apps/mobile/features/plan/SessionRow.tsx` — Move day chips named in full; sent / answered announcement
- `apps/mobile/features/plan/PlanScreen.tsx` — saved announcement; three headers
- `apps/mobile/features/plan/PlanScreen.test.tsx` — `checkEachTest()` in all 7 `describe`s, chip names, announcements, negative control 3
- `apps/mobile/app/_layout.tsx` — loading overlay as a named `progressbar`
- `apps/mobile/features/pact/routes.test.tsx` — helper per route, redirect-after-sign-in header assertion
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — helper per route, announcement count kept
- `apps/mobile/components/motion-guard.test.ts` — four directories in `SCANNED`
- `apps/mobile/lib/i18n/en.ts`, `apps/mobile/lib/i18n/da.ts` — new `a11y` block
- `apps/mobile/AGENTS.md` — Accessibility bullet: pass 2 scope, AC-8.7 statement, device-only list
- `docs/DECISIONS.md` — new `## W9 decisions (slice wp8-a11y-pass-2, 2026-12-28)` before `## David's decisions` (line 676)
- `.rpi-tracking/changes/2026-12-28/wp8-a11y-pass-2-changes.md` — the implementer's changes log (AC-8.7 statement)

Modify only if the helper reports a gap there once Today's and Plan's tests call it (otherwise untouched):

- `apps/mobile/features/rescue/RescueOffers.tsx`, `apps/mobile/features/rescue/RescueRowItem.tsx`, `apps/mobile/features/plan/CheckInEntry.tsx`, `apps/mobile/lib/testing/a11y.ts` (helper extension, only for a gap the helper cannot express)

Read-only references:

- `apps/mobile/lib/testing/a11y.ts` (`hitArea` 155-161, `expectAccessibleControls` 173-187, `expectTextScales` 189-206, `expectHeader` 208-216, `checkEachTest` 241-250)
- `apps/mobile/components/announce.ts` (`announce`, `useAnnounce`)
- `apps/mobile/features/auth/ui.tsx` (`ActionButton`, `ErrorText`, `TextLink`, `styles.chip`)
- `apps/mobile/features/checkin/WeekProgress.tsx:28-33` (joined-name pattern)
- `apps/mobile/features/settings/SettingsScreen.test.tsx:147-160` (iOS announcement test pattern)
- `apps/mobile/lib/i18n/catalogues.test.ts:141-186`
- `apps/mobile/lib/testing/a11y.test.tsx` (the helper's own negative controls)
- `.rpi-tracking/changes/2026-12-27/wp8-a11y-pass-1-changes.md` (`## Pass 2 input`)
- `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/SPEC.md` (AC-8.7), `design/UX-SPEC.md` (accessibility section; states of screens 5, 6, 18, 20), `design/DESIGN-SYSTEM.md` — platform record, never edited

### Standards to follow

- `CLAUDE.md` (repo) — commands; `node scripts/check.mjs` is the slice's verification; install with `npm ci` (and `uv sync --project services/api` for the API steps the chain runs) before any check
- `apps/mobile/AGENTS.md` Accessibility bullet (line 108) — `minHeight`, never `hitSlop`; joined-name status elements; headers; one `progressbar` per loading row; no `numberOfLines` / `allowFontScaling={false}` / `maxFontSizeMultiplier` / `adjustsFontSizeToFit`; `checkEachTest()` in each `describe` (`{ header: false }` for a component test)
- `components/announce.ts` — announce through `useAnnounce` (iOS only, first render skipped); never announce the camera state
- `docs/DECISIONS.md` W8 decisions of pass 1 (lines 661-675) and wp6-streak-recap-mobile decision 12 (line 658: a catalogue block of its own, away from `today`, `plan` and the end)
- Tokens and shared components only (`lib/theme`, `components/metrics.ts` `MIN_TARGET`, `features/auth/ui.tsx`); no new colour, size or font literal
- Files stay LF; a test that parses source folds `\r\n` first
- D6 bounds: synthetic data only, no secret, id or key in any file

### External dependencies

- None new. `Intl.DateTimeFormat` with `weekday: 'long'` (Node's full ICU in jest; Hermes on device) is already used by `week.ts` with `weekday: 'short'`. React Native Testing Library and jest-expo as installed by `npm ci`.

## Adjacent Code

- `features/plan/week.ts:109-112` `weekdayText` — used by `slotText` (session rows, Today's verdict prefixes); unchanged, the long form is a new sibling function so no visible text moves.
- `features/plan/SlotPicker.tsx:17-43` `Chip` — also used by `SessionRow.tsx` `MovePicker`; the new `name` prop is optional and defaults to `label`, so time chips and any other caller keep today's name.
- `components/PactBand.tsx:42-48` `useStreakWords` — builds the label both `StreakChip` and `PactBand` carry; unchanged. Only the two `row`/`chip` styles change, and `PactBand.test.tsx` already calls `checkEachTest`.
- `features/auth/ui.tsx` `ErrorText` — announces on mount (`skipInitial: false`); the refresh announcement speaks a different line on recovery, so an error followed by recovery speaks two different lines, never the same one twice.
- `components/LiveAnnouncer.tsx` and `CameraLivePill.routes.test.tsx:274-289` — the only camera announcer and its count on `/` (1, then 2); every new announcement here is gated on a user's Retry, save or send, none of which the route test performs, so the count holds.
- `features/auth/TopChrome.tsx`, `AccountBar.tsx`, `DevSignInBanner.tsx` — the `AccountBar` mount in the layout; already covered by `TopChrome.test.tsx` with `checkEachTest`; not edited.
- `app/_layout.tsx:66-78` `usePendingInviteRedirect` — stays silent (Open Decision 3); only a route-test assertion is added.
- `features/home/HomeScreen.tsx` — unrouted, two unlabelled pressables; not touched (Open Decision 4).

## Simplest Version Considered

The smallest change that meets the task is to add `checkEachTest()` to each in-scope test and fix only what it reports. That alone would miss four things the task and pass 1's input name and the helper cannot see: announcements (no tree check sees speech), the joined names of non-interactive statuses (the helper checks controls, not `text` elements), Plan's full chip names (the visible label passes the helper), and the motion-guard scan. This plan adds exactly those, each through a pass-1 mechanism, plus the at-risk hours in the streak link's name, a real gap found while checking the research's TodayStreak row. It adds no new helper, no new component and one catalogue key.

## Implementation Checklist

### [ ] Phase 0: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 0.1: Install dependencies in the worktree: `npm ci` and `uv sync --project services/api` from the worktree root
  - Why: research header ("`node_modules` is not installed in the worktree"); repo `CLAUDE.md` Commands
  - Success: both exit 0; `apps/mobile/node_modules` or the root `node_modules` exists
  - Validation: `npm ci && uv sync --project services/api`
- [ ] Step 0.2: Run the mobile suite once before any edit and record the pass count in the changes log (characterisation of today's behaviour)
  - Why: repo non-negotiable "characterisation before change"; gives the baseline every later step compares to
  - Success: `npm test -w @cotraining/mobile` exits 0; the count is recorded
  - Validation: `npm test -w @cotraining/mobile`

### [ ] Phase 1: Copy block

<!-- parallelizable: false -->

- [ ] Step 1.1: Add a top-level `a11y: { refreshed: 'Updated' }` block to `lib/i18n/en.ts` and `a11y: { refreshed: 'Opdateret' }` to `lib/i18n/da.ts`, each placed directly after the `recap` block and before `cast` (not inside `today` or `plan`, not at the end)
  - Why: Open Decision 2; user requirement "new strings in da and en in their own catalogue block"; `docs/DECISIONS.md:658` (decision 12 placement rule)
  - Success: both files hold the key at the same path; `catalogues.test.ts` "same keys" and "placeholders" pass. Its "no unused key" test fails until Phase 2 uses the key: run the catalogue test at the end of Phase 2, not here
  - Validation: `npm test -w @cotraining/mobile -- lib/i18n/catalogues.test.ts` (after Phase 2)

### [ ] Phase 2: Today, streak and recap

<!-- parallelizable: false -->

- [ ] Step 2.1: In `features/today/TodayScreen.tsx` `ThisWeek` (function starting near line 69), add `const [retried, setRetried] = useState(false)` before the first early return; the week-error Retry (`:91`) becomes `onPress={() => { setRetried(true); void current.refetch(); }}`; add `useAnnounce(retried && current.data !== undefined && !current.isError ? t('a11y.refreshed') : null)` before the early returns. Do the same, with its own state, for the previous-week Retry (block `today-previous-error`, query `previous`) and for `TodayScreen`'s stale block Retry (`:220`, block `today-stale`, its `current`)
  - Why: pass 1 input (Today: "announce the refresh result through `useAnnounce` (never on mount)"); Open Decision 2; research Alternative C (only a refresh the user asked for)
  - Success: on iOS, an error then Retry then data speaks `en/da a11y.refreshed` once; mount and background refetches speak nothing; hooks sit above every early return (no hook-order lint error)
  - Validation: `npm run lint -w @cotraining/mobile` and Step 2.2's test
- [ ] Step 2.2: In `features/today/TodayScreen.test.tsx`, add `checkEachTest()` (import from `../../lib/testing/a11y`) as the first line inside each of the four top-level `describe`s (lines 96, 129, 265, 474); add one test "on iOS, speaks the refreshed line once after Retry, and nothing on mount" following `SettingsScreen.test.tsx:147-160` (`jest.replaceProperty(Platform, 'OS', 'ios')`, spy `mockClear()` first; the `ErrorText` mount announcement is expected and filtered: assert `toHaveBeenCalledWith(da.a11y.refreshed)` exactly once); fix in the component, with tokens and shared components, every offender the helper reports
  - Why: pass 1 input (Today: "call `checkEachTest()`"); task "Use pass 1's helper in each in-scope screen's test"
  - Success: every Today test passes with the helper's `afterEach`; the iOS test passes
  - Validation: `npm test -w @cotraining/mobile -- features/today/TodayScreen.test.tsx`
- [ ] Step 2.3: Negative control 1 (committed) in `TodayScreen.test.tsx`: a test that renders Today in its loaded state with a scratch sibling `<Pressable onPress={() => {}} testID="unlabelled" />` (no label, no role) inside the same render, and asserts `expect(() => expectAccessibleControls()).toThrow(/no accessibilityLabel/)`; that test's `describe` must not be one with `checkEachTest()` (put it in its own `describe('accessibility negative control')`), so the throw is the assertion, not a failure
  - Why: task negative control 1 ("an unlabelled pressable on Today fails the helper's test")
  - Success: the test passes because the helper throws naming `testID=unlabelled`
  - Validation: `npm test -w @cotraining/mobile -- features/today/TodayScreen.test.tsx -t "negative control"`
- [ ] Step 2.4: In `features/streak/TodayStreak.tsx` (`:51-62`), build the link's name as `[t('streak.open', { state, weeks }), hours].filter(Boolean).join(', ')`, with `hours = props.state === 'at_risk' ? t('pact.hoursLeft', { count: props.hoursLeft }) : null` (no new copy; the join mirrors `WeekProgress.tsx:28`); add the Retry state and `useAnnounce(retried && view !== undefined ? t('a11y.refreshed') : null)` above the early return, Retry at `:35` setting `retried`
  - Why: research §Selected Approach (TodayStreak row: link name contains the chip's words); the chip inside an accessible `Pressable` is not read separately, so without this an at-risk streak's hours are silent to VoiceOver; pass 1 input (streak: "a polite announcement of a refreshed result")
  - Success: the at-risk link's name ends with the hours-left words; other states keep today's name
  - Validation: Step 2.5's test
- [ ] Step 2.5: In `features/streak/TodayStreak.test.tsx`, add `checkEachTest({ header: false })` inside its `describe` (line 55); add a `it.each` over the five states asserting `getByRole('link', { name })` with the expected joined name (at risk with hours) and, inside it, one `text` element `streak-chip` whose `accessibilityLabel` equals `words.label` (`state, weeks[, hours]`); add the iOS refreshed-announcement test after Retry
  - Why: task negative control 2's landing place; research §Selected Approach (TodayStreak row)
  - Success: all pass
  - Validation: `npm test -w @cotraining/mobile -- features/streak/TodayStreak.test.tsx`
- [ ] Step 2.6: In `components/PactBand.tsx` styles, add `flexWrap: 'wrap'` to `chip` (`:123-131`) and `row` (`:133`), and `flexShrink: 1` to `state` and `detail` (`:134-135`); no size, colour or spacing value changes
  - Why: research §Selected Approach (PactBand row; dynamic type "with wrapping"); user requirement "No visual redesign: tokens and shared components only"
  - Success: at default text size the layout is unchanged (wrap only engages when the row overflows); `PactBand.test.tsx` stays green
  - Validation: Step 2.7's test
- [ ] Step 2.7: In `components/PactBand.test.tsx`, add one test asserting `StyleSheet.flatten(getByTestId('streak-chip').props.style).flexWrap === 'wrap'` and the same for the band's word row (reach it as the `View` parent of the state `Text` inside `pact-band-block`)
  - Why: jest has no layout engine (`lib/testing/a11y.ts:10-11`), so the wrap is held by its style; keeps the step Testable
  - Success: passes; reverting Step 2.6 fails it
  - Validation: `npm test -w @cotraining/mobile -- components/PactBand.test.tsx`
- [ ] Step 2.8: In `features/streak/StreakScreen.tsx`, add the Retry state and `useAnnounce(retried && stats.data !== undefined && !stats.isError ? t('a11y.refreshed') : null)` above the first early return; Retry at `:46` sets `retried`. Headers: `ScreenHeader` is the screen's header; add none
  - Why: pass 1 input (streak); research §Selected Approach (StreakScreen row)
  - Success: as Step 2.1, for the streak screen
  - Validation: Step 2.9's test
- [ ] Step 2.9: In `features/streak/StreakScreen.test.tsx`, add `checkEachTest()` inside its `describe`; assert in the loaded test that `pact-band-block` is one `text` element whose `accessibilityLabel` equals the band's words (state, weeks[, hours]); add the iOS refreshed-announcement test
  - Why: task negative control 2 (streak status needs an accessible description); task "Use pass 1's helper"
  - Success: passes
  - Validation: `npm test -w @cotraining/mobile -- features/streak/StreakScreen.test.tsx`
- [ ] Step 2.10: In `features/recap/RecapScreen.tsx` `Member` (`:79-93`), make the outer `View` `accessible accessibilityRole="text" accessibilityLabel={[name, counted, missed, rescued].filter(Boolean).join(', ')}` where each part is the string already rendered in its `Text` (compute them once into consts and render the same consts); the visible `Text`s stay. In the streak block (`:154-167`) wrap the `StreakChip` and its `recap.reached` / `recap.ended` line in one `View` with `accessible accessibilityRole="text"` and a joined name (chip words, then the line) so they read as one status after the header. Add the Retry state and `useAnnounce(retried && recap.data !== undefined && !recap.isError ? t('a11y.refreshed') : null)` above the first early return; both `Failed` `onRetry`s (`:114`, `:129`) set `retried`. Reading order is render order; leave it
  - Why: pass 1 input (recap: "one grouped accessible name for ... the recap figures", "a polite announcement"); research §Selected Approach (RecapScreen row); `WeekProgress.tsx:28-33` pattern
  - Success: each member is one `text` element with the joined figures; the streak change is one `text` element; recovery after Retry speaks once on iOS
  - Validation: Step 2.11's test
- [ ] Step 2.11: In `features/recap/RecapScreen.test.tsx`, add `checkEachTest()` inside each of its three `describe`s; in the loaded test assert `getByTestId('recap-member-me')` has `accessible` true, role `text` and the joined label (synthetic name, counted, missed, rescued when > 0), and the streak block's joined label; add the iOS refreshed-announcement test after a failed load and Retry
  - Why: task negative control 2 (recap); task "Use pass 1's helper"
  - Success: passes
  - Validation: `npm test -w @cotraining/mobile -- features/recap/RecapScreen.test.tsx`
- [ ] Step 2.12: In `features/recap/RecapLink.test.tsx`, add `checkEachTest({ header: false })` inside its `describe` and assert the rendered link's name per state it renders (and null for an open week, already covered); no change to `RecapLink.tsx` unless the helper reports
  - Why: research §Selected Approach (RecapLink row)
  - Success: passes
  - Validation: `npm test -w @cotraining/mobile -- features/recap/RecapLink.test.tsx`
- [ ] Step 2.13: Run the catalogue test now that `a11y.refreshed` is used
  - Why: Step 1.1; user requirement "the copy catalogue test stays green"
  - Success: all `catalogues.test.ts` tests pass (no unused key, no stray literal: the `', '` join separator is a code literal outside JSX, as in `WeekProgress`)
  - Validation: `npm test -w @cotraining/mobile -- lib/i18n/catalogues.test.ts`

### [ ] Phase 3: Plan week

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `export function weekdayLongText(dateIso: string, language: string): string` to `features/plan/week.ts` beside `weekdayText` (`:109-112`): same noon-of-day construction, `Intl.DateTimeFormat(language, { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' })`
  - Why: Open Decision 1; pass 1 input (Plan: "an `accessibilityLabel` that names the day or time in full")
  - Success: returns e.g. "Monday, January 4" in `en` and "mandag den 4. januar" (whatever Intl gives) in `da` for a synthetic date; no zone can shift the day
  - Validation: Step 3.2
- [ ] Step 3.2: Add tests to `features/plan/week.test.ts`: `weekdayLongText` for one synthetic date in `en` and `da` contains the long weekday (`toContain` of `Intl` long weekday for that date, not a hard-coded string, so ICU data differences do not flake) and the day number; and it begins with the same weekday word as `weekdayText` minus any trailing full stop (label-in-name by prefix, research Alternative A)
  - Why: makes Step 3.1 Testable
  - Success: passes
  - Validation: `npm test -w @cotraining/mobile -- features/plan/week.test.ts`
- [ ] Step 3.3: In `features/plan/SlotPicker.tsx` `Chip` (`:17-43`) add an optional `name?: string` prop; `accessibilityLabel={name ?? label}`; the visible `Text` keeps `label`. In `SlotPicker`'s day chips (`:88-100`) pass `name={chosen ? `${weekdayLongText(day, lang)} ${clockText(choice[day])}` : weekdayLongText(day, lang)}` (build it with the same pattern the visible `label` uses on `:90`). Time chips unchanged (Open Decision 5)
  - Why: Open Decision 1
  - Success: day chips' `accessibilityLabel` is the long form; visible text unchanged
  - Validation: Step 3.7
- [ ] Step 3.4: In `features/plan/SessionRow.tsx` `MovePicker` (`:68-79`), pass `name={weekdayLongText(d.day, i18n.language)}` to the day chips; in `SessionRow` add `useAnnounce(sent === null ? null : t(sent === 'requested' ? 'plan.rescheduleSent' : 'plan.answered'))` beside the `sent` state; keep the existing `accessibilityLiveRegion` (Android)
  - Why: pass 1 input (Plan: "announce ... a sent reschedule"); research §Selected Approach (SessionRow row)
  - Success: on iOS a sent reschedule speaks `plan.rescheduleSent` once; an answer speaks `plan.answered` once; mount speaks nothing
  - Validation: Step 3.7
- [ ] Step 3.5: In `features/plan/PlanScreen.tsx` `PlanningWeek`, add `useAnnounce(saved ? t('plan.saved') : null)` next to the `saved` state (the `saved` line is at `:140-144`); in the locked view add `accessibilityRole="header"` to the `Text`s at `:186` (`plan.yours`), `:196` (`plan.partners`) and `:208` (`rescue.rescuesTitle`), styles unchanged
  - Why: pass 1 input (Plan: "announce a saved plan", "check the week's reading order"); research §Start Gates premise (6)
  - Success: a save speaks `plan.saved` once on iOS; the three titles are headers; render order (lock note, yours, your progress, sessions, partner, rescues) is the visual and reading order, recorded as checked in the changes log
  - Validation: Step 3.7
- [ ] Step 3.6: In `features/plan/PlanScreen.test.tsx`, add `checkEachTest()` as the first line inside each of its seven `describe`s (lines 127, 276, 386, 509, 590, 686, 800); fix in the component every offender the helper reports (including, if reported, `CheckInEntry.tsx`, `RescueRowItem.tsx` or `RescueOffers.tsx`, with tokens and shared components only)
  - Why: pass 1 input (Plan: "call `checkEachTest()` in their tests"); rescue elements on Plan week
  - Success: every Plan test passes with the helper
  - Validation: `npm test -w @cotraining/mobile -- features/plan/PlanScreen.test.tsx`
- [ ] Step 3.7: In `PlanScreen.test.tsx` add: (a) a test asserting a day chip's `accessibilityLabel` equals `weekdayLongText(day, 'da')` while its visible text is `weekdayText(day, 'da')`; (b) iOS announcement tests for saved, reschedule sent and answered (pattern `SettingsScreen.test.tsx:147-160`, each asserting one call with the catalogue string and none on mount); (c) negative control 3 (committed), in its own `describe` without `checkEachTest()`: render the planning week with a scratch sibling `<Pressable accessibilityRole="button" accessibilityLabel="synthetic" style={{ minHeight: MIN_TARGET - 1 }} onPress={() => {}} />` and assert `expect(() => expectAccessibleControls()).toThrow(/43 pt high, under 44/)`; and assert `expectAccessibleControls()` does not throw for the same render without the scratch control (the week's own chips and keys are at or over 44). The scratch label is a test literal, not rendered app copy, so the catalogue literal test (which scans app source) is unaffected
  - Why: task negative control 3; Derived objectives (chip names, announcements)
  - Success: all pass
  - Validation: `npm test -w @cotraining/mobile -- features/plan/PlanScreen.test.tsx`

### [ ] Phase 4: Layout, route tests and motion guard

<!-- parallelizable: false -->

- [ ] Step 4.1: In `app/_layout.tsx` `RootLayout` (`:94-120`), add `const { t } = useTranslation()` and make the loading overlay `View` (`:112-114`) `accessible accessibilityRole="progressbar" accessibilityLabel={t('loading')}`; the `ActivityIndicator` stays inside. The guard set (`Stack.Protected`) and `usePendingInviteRedirect` are not changed (Open Decision 3)
  - Why: research §Selected Approach (`_layout` row); AGENTS.md "a loading row is one `progressbar` element"
  - Success: while the session status is `loading`, one `progressbar` named `t('loading')` is on screen
  - Validation: Step 4.2
- [ ] Step 4.2: In `features/pact/routes.test.tsx`, call `expectAccessibleControls()` and `expectTextScales()` at the end of each test that renders a screen (or `checkEachTest({ header: false })` inside each of its four `describe`s, whichever the helper's redirect skip allows without false failures; record which in the changes log); in the held-invite test (`:412-436`) assert after sign-in that the invite preview and its `header` render (`expectHeader()`); add a test that while status is `loading` a `progressbar` named `da.loading` exists
  - Why: pass 1 input (route tests: "call `expectAccessibleControls()`/`expectTextScales()` per route"; `_layout` redirect); Open Decision 3
  - Success: passes
  - Validation: `npm test -w @cotraining/mobile -- features/pact/routes.test.tsx`
- [ ] Step 4.3: In `components/CameraLivePill.routes.test.tsx`, call `expectAccessibleControls()` and `expectTextScales()` after each route renders inside `describe.each(routes)` (`:236` on); keep the announcement test on `/` (`:274-289`) unchanged and still asserting 1 then 2 calls
  - Why: pass 1 input (CameraLivePill route test, "must keep exactly one camera announcement on `/`")
  - Success: passes with the count unchanged
  - Validation: `npm test -w @cotraining/mobile -- components/CameraLivePill.routes.test.tsx`
- [ ] Step 4.4: In `components/motion-guard.test.ts`, add `'features/today'`, `'features/plan'`, `'features/streak'`, `'features/recap'` to `SCANNED` (`:12-21`); add `toContain` for `features/today/TodayScreen.tsx`, `features/plan/PlanScreen.tsx`, `features/streak/StreakScreen.tsx`, `features/recap/RecapScreen.tsx` in "scans the source it claims to"; change the header comment's last line (`:7`) to say the four joined in pass 2
  - Why: pass 1 input (streak/recap: "add both directories to `components/motion-guard.test.ts`'s scan"); pass 1 decision 9; task "reduced motion"
  - Success: passes (no motion exists in those directories)
  - Validation: `npm test -w @cotraining/mobile -- components/motion-guard.test.ts`

### [ ] Phase 5: Negative controls by mutation (not committed)

<!-- parallelizable: false -->

Each mutation is made on the slice's edited file and undone by copying back a byte-for-byte copy taken first, never by `git checkout --` (which would also discard the slice's own uncommitted edits to that file). Before and after, record `sha256sum <file>`; the two hashes must match. Record each run's failing output line in the changes log.

- [ ] Step 5.1: Copy `features/streak/TodayStreak.tsx` aside; delete `accessibilityLabel={label}` from its `Pressable`; run `TodayStreak.test.tsx` and `TodayScreen.test.tsx`; expect a failure naming `no accessibilityLabel` (Today, unlabelled pressable, task control 1 against real code); restore and compare hashes
  - Why: task negative control 1; proves the helper sees Today's own controls, not only the scratch one
  - Success: both suites fail before restore and pass after; hashes match
  - Validation: `npm test -w @cotraining/mobile -- features/streak/TodayStreak.test.tsx features/today/TodayScreen.test.tsx`
- [ ] Step 5.2: Copy `components/PactBand.tsx` aside; delete `accessibilityLabel={words.label}` from `StreakChip` and from `PactBand`; run `TodayStreak.test.tsx`, `StreakScreen.test.tsx` and `RecapScreen.test.tsx`; expect each to fail on the status-name assertion; restore and compare. Then copy `features/recap/RecapScreen.tsx` aside, remove the `Member` view's `accessibilityLabel`, run `RecapScreen.test.tsx`, expect a failure; restore and compare
  - Why: task negative control 2 ("a streak or recap status without an accessible description fails its test")
  - Success: each named suite fails before restore and passes after; hashes match
  - Validation: `npm test -w @cotraining/mobile -- features/streak features/recap`
- [ ] Step 5.3: Copy `features/auth/ui.tsx` aside; change `styles.chip`'s `minHeight: MIN_TARGET` to `minHeight: MIN_TARGET - 1` (and, if the chip's padding plus line reaches 44 anyway, also reduce `paddingVertical` to 0 for the run); run `PlanScreen.test.tsx`; expect a failure naming `under 44` on a `plan-day-*` chip; restore and compare. `features/auth/ui.tsx` is not part of the slice's diff after this step
  - Why: task negative control 3 ("a touch target under 44 pt on Plan week fails") against the real chips
  - Success: Plan's suite fails before restore and passes after; hash matches; `git -C C:/dev/af-wt/wp8-a11y-pass-2 status --short apps/mobile/features/auth/ui.tsx` prints nothing
  - Validation: `npm test -w @cotraining/mobile -- features/plan/PlanScreen.test.tsx`

### [ ] Phase 6: Docs and the AC-8.7 statement

<!-- parallelizable: false -->

- [ ] Step 6.1: Add `## W9 decisions (slice wp8-a11y-pass-2, 2026-12-28)` to `docs/DECISIONS.md` immediately before `## David's decisions` (line 676), numbered items: (1) Plan day chips' long names via `weekdayLongText`, visible text unchanged, label-in-name by prefix; (2) `a11y.refreshed` and when it is spoken; (3) the held-invite redirect stays silent, focus move is a device check; (4) `HomeScreen` left for a clean-up slice; (5) time chips keep `HH:MM`; (6) Today's streak link names the hours at risk; (7) recap member and streak-change as one element each; (8) chip/band rows wrap; (9) the four directories join the motion guard; (10) the AC-8.7 statement and the device-only list (summary, pointing at AGENTS.md)
  - Why: user requirement (W9 decisions section); research §Open Decisions ("recorded in `W9 decisions`")
  - Success: the section exists once, before `## David's decisions`
  - Validation: `grep -n "^## W9 decisions (slice wp8-a11y-pass-2, 2026-12-28)" docs/DECISIONS.md`
- [ ] Step 6.2: Extend `apps/mobile/AGENTS.md`'s Accessibility bullet (line 108): name the slice; say every built routed screen (auth, pact, profile, settings, Today, Plan week, verify, rescue, streak, recap, with `components/`) is checked by `checkEachTest()`; the refresh-announcement rule (spoken only after a Retry the user pressed, `a11y.refreshed`); a chip's spoken `name` may be longer than its visible label and starts with it; then the AC-8.7 statement and the device-only list from research §Selected Approach ("AC-8.7 statement"), naming David's VoiceOver/TalkBack check on TestFlight (E8-6) as the hand step
  - Why: user requirement 4; repo non-negotiable "docs ship with the code"
  - Success: the bullet holds both the as-far-as-tests-show statement and the device list
  - Validation: `grep -n "wp8-a11y-pass-2" apps/mobile/AGENTS.md`
- [ ] Step 6.3: In the changes log `.rpi-tracking/changes/2026-12-28/wp8-a11y-pass-2-changes.md`, state the same AC-8.7 verdict and device list, close each item of pass 1's `## Pass 2 input` by name (with the one already done: Today's pending/miss/rescue headers), record the baseline and final test counts, each negative control's failing line, any jest rerun under load and any `ct_owner` SQLSTATE XX000 rerun
  - Why: user requirements 2 and 4; task Note on flakes
  - Success: every `## Pass 2 input` bullet has a line saying how it closed or why it is out of scope (HomeScreen)
  - Validation: (manual verification) reviewer reads the log against pass 1's list

### [ ] Phase 7: Validation

<!-- parallelizable: false -->

- [ ] Step 7.1: Run project-wide validation with the slice staged (`git -C C:/dev/af-wt/wp8-a11y-pass-2 add -A apps/mobile docs .rpi-tracking`; staging only, never commit)
  - Commands: `npm run lint -w @cotraining/mobile`, `npm run typecheck -w @cotraining/mobile`, `npm test -w @cotraining/mobile`, then `node scripts/check.mjs` from the worktree root
  - Success: each exits 0. A `ct_owner` `SQLSTATE XX000` in pytest's `tests/db` is a concurrent slice: wait a few minutes, rerun, record. A mobile jest test that fails once under load: rerun it alone, record
- [ ] Step 7.2: Confirm scope: `git -C C:/dev/af-wt/wp8-a11y-pass-2 diff --cached --name-only` lists nothing under `services/`, `packages/`, `infra/`, `scripts/`, `apps/web`, nor `features/home/`, `features/auth/ui.tsx`; `node scripts/secret-scan.mjs` exits 0
- [ ] Step 7.3: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 7.4: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole chain is green with the slice staged — Command: `node scripts/check.mjs` — Traces to: task Verification
- Every in-scope screen test calls the helper — Command: `grep -L "checkEachTest\|expectAccessibleControls" apps/mobile/features/today/TodayScreen.test.tsx apps/mobile/features/plan/PlanScreen.test.tsx apps/mobile/features/streak/StreakScreen.test.tsx apps/mobile/features/streak/TodayStreak.test.tsx apps/mobile/features/recap/RecapScreen.test.tsx apps/mobile/features/recap/RecapLink.test.tsx apps/mobile/features/pact/routes.test.tsx apps/mobile/components/CameraLivePill.routes.test.tsx` prints nothing — Traces to: user requirement 2
- Negative control 1 (committed) passes — Command: `npm test -w @cotraining/mobile -- features/today/TodayScreen.test.tsx -t "negative control"` — Traces to: task negative control 1
- Negative control 3 (committed) passes — Command: `npm test -w @cotraining/mobile -- features/plan/PlanScreen.test.tsx -t "negative control"` — Traces to: task negative control 3
- Catalogues stay green with the new block — Command: `npm test -w @cotraining/mobile -- lib/i18n/catalogues.test.ts` — Traces to: user requirement 3
- Motion guard scans the four directories — Command: `npm test -w @cotraining/mobile -- components/motion-guard.test.ts` — Traces to: pass 1 input
- The camera announcement count on `/` holds — Command: `npm test -w @cotraining/mobile -- components/CameraLivePill.routes.test.tsx` — Traces to: pass 1 input (route tests)
- No forbidden path changed — Command: `git -C C:/dev/af-wt/wp8-a11y-pass-2 diff --cached --name-only -- services packages infra scripts apps/web apps/mobile/features/home` prints nothing — Traces to: file ownership

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The mutation negative controls (Phase 5) each failed and each file was restored byte for byte — How to verify: read the changes log's failing lines and the before/after hashes — Traces to: task negative controls 1-3
- VoiceOver (iOS) and TalkBack (Android) on a TestFlight build, Danish and English: reading order and focus on Today, Plan week, streak and recap; the joined names read as one natural phrase; the long day names read well in Danish; `a11y.refreshed`, `plan.saved`, `plan.rescheduleSent` and `plan.answered` are spoken and not swallowed by a focus change; the streak link reads once (chip not read twice); after a held-invite sign-in, focus lands on the preview's title; at the largest accessibility text size nothing clips and the chip and band words wrap; every target measures at least 44 pt; Android live regions speak; switch control and external-keyboard focus; reduced motion with the OS setting on — How to verify: David's hand step on TestFlight (E8-6), with the Danish copy read of "Opdateret" — Traces to: AC-8.7; user requirement 4
- Visual check that no screen changed at default text size except chips already growing to 44 pt in pass 1 — How to verify: David compares Today, Plan, streak and recap on the device build with the previous one — Traces to: "No visual redesign"

## Testing

Characterisation first: Phase 0 runs the whole mobile suite before any edit and records its count; each screen's existing tests are kept and run with the helper's `afterEach` added, so existing behaviour is the acceptance baseline and any new failure is a gap the helper found. Suites touched: `TodayScreen`, `TodayStreak`, `StreakScreen`, `PactBand`, `RecapScreen`, `RecapLink`, `week`, `PlanScreen`, `routes`, `CameraLivePill.routes`, `motion-guard`, `catalogues`, all under `npm test -w @cotraining/mobile`, then the whole chain `node scripts/check.mjs`. Announcements are tested on iOS by `jest.replaceProperty(Platform, 'OS', 'ios')` with a cleared spy on `AccessibilityInfo.announceForAccessibility`, each asserting silence on mount and one call after the action. Negative controls: two committed (an unlabelled scratch pressable on Today; a 43 pt scratch control on Plan week, with the week's own controls asserted clean) and three mutation runs against real code (Today's streak link label removed; the streak chip / band / recap member labels removed; the shared chip's floor lowered to 43), each restored from a copy with matching hashes.

Why it was not caught: N/A - change, not a bug; the screens predate pass 1's helper and were left to pass 2 by plan.

## Falsifiable Verification

- Every in-scope screen fails its test when a control loses its label. Fails when: Step 5.1's mutation leaves `TodayStreak.test.tsx` or `TodayScreen.test.tsx` green.
- Streak and recap statuses are held by name assertions. Fails when: Step 5.2's mutations leave any of `TodayStreak.test.tsx`, `StreakScreen.test.tsx`, `RecapScreen.test.tsx` green.
- Plan week's chips are at or over 44 pt and the test sees it. Fails when: Step 5.3's 43 pt chip leaves `PlanScreen.test.tsx` green, or the committed control's clean render throws.
- The refresh, saved, sent and answered lines are spoken once on iOS and never on mount. Fails when: an announcement test sees zero calls after the action, more than one, or any call before it.
- The camera announcement count on `/` is unchanged. Fails when: `CameraLivePill.routes.test.tsx` reports a count other than 1 then 2.
- Plan's day chips speak the long day while showing the short one. Fails when: the chip-name test finds `accessibilityLabel` equal to `weekdayText(...)` or the visible text changed.
- The at-risk streak link names the hours left. Fails when: the `at_risk` case of `TodayStreak.test.tsx` finds a link name without `pact.hoursLeft`'s words.
- No motion exists in Today, Plan, streak or recap. Fails when: `motion-guard.test.ts` lists an offender, or its `toContain` checks fail because the directories are not scanned.
- The new copy is complete in both languages and used. Fails when: `catalogues.test.ts` reports a missing, unused or empty key.

## Bug Class and Guard

N/A - change: no defect class is being fixed; the recurrence mechanism is the helper's presence in every screen test (see the Recurrence verdict).

## Risks

- The helper reports offenders in shared rescue or check-in components when Today's and Plan's tests start calling it — Mitigation: fix them in place with tokens and shared components (files listed as modify-if-reported); if a fix would change a sibling screen's tested behaviour, stop and record it for Review.
- A new announcement fires in the camera route test and breaks its 1-then-2 count — Mitigation: every announcement is gated on a user action the route test never performs; Step 4.3 runs that test unchanged.
- `ErrorText`'s own mount announcement makes the refresh test's call count ambiguous — Mitigation: assert `toHaveBeenCalledWith(da.a11y.refreshed)` exactly once by filtering calls, and silence on the initial mount of a loaded screen.
- Intl long-date output differs between Node ICU and Hermes, or between ICU versions — Mitigation: tests compare against `Intl` output for the same date and assert by `toContain`, not a hard-coded string; the Danish reading is on the device list.
- `flexWrap` on the chip changes its look at default size — Mitigation: wrap engages only on overflow; listed under Manual visual check.
- Mutation restore overwrites a file with the wrong content — Mitigation: copy first, compare sha256 before and after, never `git checkout --` (it would discard the slice's edits).
- Concurrent slice `wp4-spike-s2-hosted-r3` holds the local Postgres (`ct_owner` SQLSTATE XX000) or load flakes a jest test — Mitigation: wait, rerun alone, record (task Note).
- Hook placed below an early return breaks hook order — Mitigation: each `useState`/`useAnnounce` is added above the first return; `npm run lint` (react-hooks rules) catches a miss.

## Open Decisions (resolve before implementing)

Each was taken unattended on the recommendation (nobody could be asked) and is recorded in `docs/DECISIONS.md` `W9 decisions`; David can overturn any at the plan gate.

- Plan chip names — Recommended: day chips named in full by `weekdayLongText` (long weekday, day, month, Intl, app language, no catalogue string), visible short text unchanged; time chips keep `HH:MM`. Impact if deferred: pass 1's input item for Plan stays open; the alternative (visible text as the name) keeps voice-control matching exact.
- One new string for a refresh the user asked for — Recommended: catalogue block `a11y` with `a11y.refreshed` ("Updated" / "Opdateret"), spoken on iOS only after a Retry brings data back on Today, Today's streak chip, the streak screen or the recap. Impact if deferred: recovery after an error stays silent on iOS; David reads the Danish word on the device check.
- Held-invite redirect after sign-in — Recommended: no announcement; the native stack moves focus to the preview, whose header the route test asserts. Impact if deferred: none in tests; the focus move is on the device list.
- `features/home/HomeScreen.tsx` — Recommended: leave it to a clean-up slice (unrouted since W5 decision 11, outside the task's list). Impact if deferred: two unlabelled pressables remain in unreachable code.
- Time chips' spoken form — Recommended: no change, `HH:MM` is its own full name. Impact if deferred: none.
- Refresh announcement mechanism — Recommended: a local `retried` state per Retry site feeding `useAnnounce`, not a new shared hook in `components/announce.ts` (keeps the diff inside the feature files the task names). Impact if deferred: five small duplicated blocks; a later slice can fold them into a hook.

## Out of Scope

- `services/`, `packages/`, `infra/`, `scripts/`, `apps/web` — Reason: file ownership; `wp4-spike-s2-hosted-r3` edits `scripts/`, `services/` and `infra/` in parallel.
- `features/home/HomeScreen.tsx` — Reason: unrouted and not in the task's list (Open Decision 4).
- Any visual redesign, new token or new shared component — Reason: task "tokens and shared components only".
- `features/auth/TopChrome.tsx`, `AccountBar.tsx`, `DevSignInBanner.tsx` — Reason: already labelled and covered by `TopChrome.test.tsx` with `checkEachTest` in pass 1.
- A chain-level jest worker cap in `scripts/check.mjs` — Reason: `scripts/` is outside this slice's ownership (research §Potential Next Research).
- Device VoiceOver / TalkBack checks, TestFlight builds, any `eas` command — Reason: D6 bounds; David's hand step (E8-6).
- Camera, push, media or realtime code; cloud; git remote — Reason: D6 bounds.
- Committing, pushing or merging — Reason: the main session owns commits; a merge on this client repository is David's A10 action.
