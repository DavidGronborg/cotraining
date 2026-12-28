<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp8-a11y-pass-2 | agent: implement:wp8-a11y-pass-2 -->
# Changes: CoTraining accessibility pass 2 (slice wp8-a11y-pass-2)

**Related plan:** `.rpi-tracking/plans/2026-12-28/wp8-a11y-pass-2-plan.md`
**Implementation date:** 2026-12-28
**Cadence:** run-to-handoff (unattended; nobody could ask for pause-per-phase)

Worktree `C:/dev/af-wt/wp8-a11y-pass-2` of the external repository `C:/dev/cotraining`, branch `run/wp8-a11y-pass-2`, base 844fb5c. The rules followed are the repo's `CLAUDE.md`, `AGENTS.md` and `apps/mobile/AGENTS.md`; the verification command is theirs (`node scripts/check.mjs`). Skill texts were read in the platform directory: `rpi-implement` v1.0.4 (fc18a1a671ed) and `rpi-conventions` v1.1.13 (67c025802547), both equal to `SKILLS.lock.json`; the preloaded `rpi-conventions` copy carries the same header. `fabrik-data` did not apply: no schema changed. The `Agent` tool is not available to this role, so no step was delegated. Paths are relative to `apps/mobile/` unless they start with `docs/` or `.rpi-tracking/`.

## Summary

Accessibility pass 2 (AC-8.7) over Today, Plan week, the streak (Today's chip, the streak screen and the band), the recap (with its link), the rescue pieces shown on Today and Plan week, `app/_layout.tsx` and the two route tests, at the standard of pass 1 and with its mechanisms. Every in-scope screen test and both route tests now call pass 1's helper (`checkEachTest`) in each `describe`; the helper found no offender in the in-scope source, so the source changes are the gaps it cannot see. They are: refresh announcements after a Retry the user pressed (one new string, `a11y.refreshed`, in its own catalogue block); the saved, reschedule-sent and answered lines spoken on iOS; Plan's day chips named in full; the at-risk hours in Today's streak link name; the recap's member figures and streak change as one element each; Plan's three sub-titles as headers; wrapping word rows on the chip and band; the layout's startup overlay as one named progressbar; and four feature directories added to the motion guard. The three negative controls the task names hold, two committed and three as mutation runs. Every built routed screen now meets AC-8.7 as far as tests can show; the rest is a device check (see "AC-8.7 statement" below). The whole chain `node scripts/check.mjs` passes with the slice staged.

## Changes

### Added

- `.rpi-tracking/changes/2026-12-28/wp8-a11y-pass-2-changes.md`: this log.

### Modified

- `features/today/TodayScreen.tsx`: on iOS, `a11y.refreshed` is spoken once when a Retry the user pressed brings data back (the pact read on both the nothing-cached error and the stale block, this week, the week before). Each Retry keeps the `errorUpdatedAt` of the error it answered.
- `features/today/TodayScreen.test.tsx`: `checkEachTest()` in all four `describe`s; three iOS announcement tests (pact Retry, background refetch says nothing, week Retry); negative control 1 in its own `describe`.
- `features/streak/TodayStreak.tsx`: the link's name ends with the hours left when the streak is at risk; the Retry announcement.
- `features/streak/TodayStreak.test.tsx`: `checkEachTest({ header: false })`; a per-state link name and chip description test (5 states); an iOS announcement test.
- `features/streak/StreakScreen.tsx`: the Retry announcement.
- `features/streak/StreakScreen.test.tsx`: `checkEachTest()`; a per-state band description test (5 states); an iOS announcement test.
- `components/PactBand.tsx`: `flexWrap: 'wrap'` on the chip and the band's word row, `flexShrink: 1` on their words; `testID="pact-band-words"` on the band's word row; `useStreakWords` exported.
- `components/PactBand.test.tsx`: two wrap tests.
- `features/recap/RecapScreen.tsx`: `Member` is one accessible `text` element with a joined name. A new `StreakChange` groups the chip and its line into one element (`recap-streak-change`) with a joined name. The Retry announcement covers both the week and the recap read.
- `features/recap/RecapScreen.test.tsx`: `checkEachTest()` in all three `describe`s; joined-name and reading-order tests (succeeded, failed); iOS announcement tests (after Retry, none on a loaded recap).
- `features/recap/RecapLink.test.tsx`: `checkEachTest({ header: false })`; a per-state name and role test.
- `features/plan/week.ts`: new `weekdayLongText` (Intl long weekday, day, month).
- `features/plan/week.test.ts`: three `weekdayLongText` tests (da, en, zone).
- `features/plan/SlotPicker.tsx`: `Chip` takes an optional `name`. Day chips are named by `weekdayLongText`, with the chosen time appended as on screen. Time chips are unchanged.
- `features/plan/SessionRow.tsx`: the Move day chips are named in full; `useAnnounce` speaks the sent and answered lines.
- `features/plan/PlanScreen.tsx`: `useAnnounce` speaks the saved line; `plan.yours`, `plan.partners` and `rescue.rescuesTitle` are headers.
- `features/plan/PlanScreen.test.tsx`: `checkEachTest()` in all seven `describe`s. New tests for the day chip names, the Move chip names with the sent announcement, the saved and answered announcements, and the sub-title headers with their order. A Rescues header assertion. Negative control 3 in its own `describe`.
- `app/_layout.tsx`: the startup loading overlay is `accessible`, role `progressbar`, named `t('loading')`, `testID="layout-loading"`; a comment records why the held-invite redirect stays silent.
- `features/pact/routes.test.tsx`: `checkEachTest()` in each of its four `describe`s; the held-invite test asserts the preview's header after sign-in; a new `describe` for the startup overlay.
- `components/CameraLivePill.routes.test.tsx`: `checkEachTest({ header: false })` inside `describe.each(routes)`. The announcement test on `/` is unchanged and still asserts 1, then 2.
- `components/motion-guard.test.ts`: `features/today`, `features/plan`, `features/streak` and `features/recap` added to `SCANNED`, each with a `toContain` check; the header comment updated.
- `lib/i18n/en.ts`, `lib/i18n/da.ts`: a new top-level `a11y` block (`refreshed`: "Updated" / "Opdateret") after `recap`, before `cast`.
- `AGENTS.md` (apps/mobile): the Accessibility bullet gains pass 2's rules, the AC-8.7 statement and the device-only list.
- `docs/DECISIONS.md`: new `## W9 decisions (slice wp8-a11y-pass-2, 2026-12-28)` (10 items), before `## David's decisions`.

### Removed

- None.

## Validation

### Phase 0: Install and baseline

- `npm ci` (worktree root): pass (exit 0; deprecation warnings only).
- `uv sync --project services/api`: pass (exit 0).
- `npm test -w @cotraining/mobile` before any edit: 84 suites, 1316 tests, of which 1315 passed and 1 failed (`components/PactBand.test.tsx:44`). Rerun alone it passed 40/40, so this was the known load flake (task note) and is the baseline.

### Phase 1: Copy block

- Placement checked by reading both files: `a11y` sits after `recap` and before `cast` in each.

### Phase 2: Today, streak and recap

- `npx eslint features/today features/streak features/recap components --max-warnings 0`: pass. A first draft reset the Retry state in a `useEffect` and lint refused it (`react-hooks/set-state-in-effect`); see Additional or Deviating Changes.
- `npm test -w @cotraining/mobile -- features/today/TodayScreen.test.tsx`: pass (49/49).
- `... -- features/streak/TodayStreak.test.tsx`: pass (15/15).
- `... -- components/PactBand.test.tsx`: pass (42/42).
- `... -- features/streak/StreakScreen.test.tsx`: pass (18/18).
- `... -- features/recap`: pass (3 suites, 41 tests; RecapScreen 16/16 after the reading-order assertion was tightened).
- `... -- lib/i18n/catalogues.test.ts`: pass (7/7): same keys, placeholders, no unused key, no stray literal.

### Phase 3: Plan week

- `... -- features/plan/week.test.ts`: pass (19/19). The plan's "begins with the same weekday word" check failed in English and was replaced; see Additional or Deviating Changes.
- `... -- features/plan/PlanScreen.test.tsx` with `checkEachTest()` only: pass (68/68). The helper reported nothing on Plan week, and nothing on `RescueRowItem` or `RescueOffers` there or on Today, so neither file was changed. `CheckInEntry` is mocked in this suite; the real check-in panel is checked by `features/checkin/CheckInPanel.test.tsx` (pass 1).
- `... -- features/plan`: pass (99/99) after the new tests.
- Reading order on Plan week, checked against the render: lock note, yours (header), your progress, your sessions, quota line, partner (header), partner progress, partner sessions, shortfall, Rescues (header), rescue rows. This is the visual order, and a test asserts yours before partners.

### Phase 4: Layout, route tests and motion guard

- `... -- features/pact/routes.test.tsx`: pass (28/28). `checkEachTest()` was used with the header asked (not `{ header: false }`): every route a test ends on has a header, and redirects end on Today or the welcome screen.
- `... -- components/CameraLivePill.routes.test.tsx`: pass (49/49). The count on `/` is still 1, then 2.
- `... -- components/motion-guard.test.ts`: pass (3/3).

### Phase 5: Negative controls by mutation (not committed)

Each file was copied aside first and restored from that copy, never by `git checkout --`. sha256 was taken before the mutation and after the restore:

- 5.1, `features/streak/TodayStreak.tsx` without the link's `accessibilityLabel`: `TodayStreak.test.tsx`, `TodayScreen.test.tsx` and `features/pact/routes.test.tsx` all FAIL (52 failed, 40 passed, 92 total). Failing line: `View testID=today-streak-building role=link label=- text="Båndet holder3 uger": no accessibilityLabel`. The route test failing too shows the helper sees the route trees. Hash before and after: `5753367a5fe34f43f1a46a1652f9805fbbd61ea7babffb9dad4d90c26a57b5c0`.
- 5.2a, `components/PactBand.tsx` without `accessibilityLabel={words.label}` on `StreakChip` and `PactBand`: `TodayStreak.test.tsx` and `StreakScreen.test.tsx` FAIL (10 failed, 39 passed across the three suites run). `RecapScreen.test.tsx` stays green because the recap's streak change carries its own joined name, not the chip's; its controls are 5.2b and 5.2c. Hash before and after: `15cb81680272d1cc6ed245f2bcff43c6d70c6a487b959cfbab187061af42602d`.
- 5.2b, `features/recap/RecapScreen.tsx` without the `Member` view's `accessibilityLabel`: `RecapScreen.test.tsx` FAIL (1 failed, 15 passed).
- 5.2c, the same file without `StreakChange`'s `accessibilityLabel`: FAIL (2 failed, 14 passed). Hash before and after 5.2b and 5.2c: `d89577e115b708f3a8ce4067d08f77d772a1ed7d0477a26be8c15e395b6c0d4f`.
- 5.3, `features/auth/ui.tsx` with `styles.chip` `minHeight: MIN_TARGET - 1`: `PlanScreen.test.tsx` FAIL (24 failed, 50 passed). Failing line: `View testID=plan-day-2027-03-22 role=button label=mandag 22. marts text="man. den 22.": hit area 43 pt high, under 44`. Hash before and after: `e73a8f2c36760cfd81adf9e4834fa370e323efef3b4e4d1d4d15447d35d66051`. `git status --short apps/mobile/features/auth/ui.tsx` prints nothing.
- Extra, `features/today/TodayScreen.tsx` without the pact-level `useAnnounce`: `TodayScreen.test.tsx` FAIL (1 failed, 48 passed), so the announcement tests have teeth. Hash before and after: `1576e8c33a0362f9fe3256cef37f21804d7cd78837ed89fecc2f8102e92b8959`.
- Committed controls: negative control 1, in `TodayScreen.test.tsx` under `describe('accessibility negative control')`, asserts the helper throws `testID=unlabelled ... no accessibilityLabel; no role`. Negative control 3, in `PlanScreen.test.tsx` under the same `describe` name, asserts the week alone does not throw and a 43 pt scratch control throws `testID=short ... hit area 43 pt high, under 44`. Both pass.

### Phase 6: Docs and the AC-8.7 statement

- `grep -n "^## W9 decisions (slice wp8-a11y-pass-2, 2026-12-28)" docs/DECISIONS.md`: line 676, once, before `## David's decisions` (line 691).
- `grep -n "wp8-a11y-pass-2" apps/mobile/AGENTS.md`: line 108, the Accessibility bullet.
- Every edited file checked for control characters and CRLF: none. A Git Bash heredoc ate backslashes in two drafts (`week.test.ts`, a comment in `CameraLivePill.routes.test.tsx`); both were caught and rewritten with the Write and Edit tools.

### Phase 7: Project-wide validation

- `npm run lint -w @cotraining/mobile`: pass (exit 0, zero warnings).
- `npm run typecheck -w @cotraining/mobile`: pass.
- `npm test -w @cotraining/mobile`: pass, 84 suites, 1352/1352 tests (baseline 1316; 36 new).
- `node scripts/check.mjs` with the slice staged (28 paths staged; nothing committed): pass, `check: all 18 steps ok (--fast)`. The steps: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (117.9 s, no `ct_owner` SQLSTATE XX000: no concurrent-run collision), scan, contracts, mobile lint, mobile typecheck, mobile test (1352/1352), web lint, web typecheck, web test, web build. No jest test failed under the chain's load this time, so none was rerun.
- Scope: `git diff --cached --name-only -- services packages infra scripts apps/web apps/mobile/features/home apps/mobile/features/auth/ui.tsx` prints nothing. The 28 staged paths are the 25 files under `apps/mobile/` and `docs/` listed above, the predecessors' research and plan (untracked at the start, staged with `.rpi-tracking/` as Step 7.1 says), and this log.
- `node scripts/secret-scan.mjs`: pass (919 files, 0 findings; five design PNGs over 2 MB skipped, as on main).

### Manual verification (pending human)

- The mutation negative controls (Phase 5) each failed and each file was restored byte for byte. How to verify: read the failing lines and hashes above. Status: **pending human verification**.
- VoiceOver (iOS) and TalkBack (Android) on a TestFlight build, in Danish and English, over Today, Plan week, the streak and the recap. Check:
  - the reading order and where focus lands, including after the held-invite redirect to the preview's title;
  - that the joined names read as one natural phrase, and the long day names ("mandag 22. marts") read well;
  - that `a11y.refreshed` ("Opdateret"), `plan.saved`, `plan.rescheduleSent` and `plan.answered` are spoken and not swallowed by a focus change;
  - that the streak link is read once (the chip is not read twice);
  - that at the largest accessibility text size nothing clips and the chip and band words wrap;
  - that every target measures at least 44 pt;
  - Android's live regions, switch control and external-keyboard focus, and reduced motion with the OS setting on;
  - the Danish word "Opdateret".

  How to verify: David's hand step on TestFlight (E8-6). Status: **pending human verification**.
- No screen changed at the default text size. How to verify: David compares Today, Plan, streak and recap on the device build with the previous one. Status: **pending human verification**.

## AC-8.7 statement

**Every built routed screen now meets AC-8.7 as far as tests can show.** The screens are auth, pact, profile, settings, Today, Plan week, verify, rescue, streak and recap, with `components/`, and both route tests render every route through the real layout. On each, `checkEachTest()` checks that every control has a label, a role and a computed 44 pt target, that text scales and wraps, and that the screen has a header. Every spoken announcement has an iOS spy test: silent on mount, one call after its action. No animation exists outside `components/streak-motion.tsx`, and the motion guard now scans every feature with a screen. Outside it: `features/home/HomeScreen.tsx` is unrouted, so no user reaches it (W9 decision 4).

Only VoiceOver or TalkBack on a device can confirm:

- the spoken reading order and focus movement, including focus landing on the preview's title after the held-invite redirect;
- that each joined name reads as one natural phrase in Danish and English, and the long day names read well;
- that the iOS announcements are spoken and not swallowed by a focus change;
- that the streak link around its chip is read once;
- real layout at the largest accessibility text size without clipping, with wrapping (jest has no layout engine);
- the measured size of every target (the 44 pt is computed from style);
- Android's live regions;
- switch control and external-keyboard focus rings (UX-SPEC 12);
- reduced motion with the OS setting on;
- the Danish copy read of "Opdateret".

That is David's hand step on TestFlight (E8-6).

## Pass 2 input: how each item closed

From `.rpi-tracking/changes/2026-12-27/wp8-a11y-pass-1-changes.md` `## Pass 2 input`:

- **Today** (`checkEachTest`; headers on the pending, miss and rescue titles; refresh announcement; 44 pt keys): closed. `checkEachTest()` runs in all four `describe`s. The titles were already headers (`PendingVerify`, `RescueOffers`, the week block's `checkin.weekTitle`), as research found, so none was added. The refresh result is announced through `useAnnounce`, never on mount. The keys inherit the floor, and the helper confirms it.
- **Plan week** (`PlanScreen`, `SlotPicker`, `SessionRow`, `CheckInEntry`: chips named in full, reading order, `checkEachTest`, saved and reschedule announcements): closed. Day chips and Move day chips are named in full and time chips keep `HH:MM` (W9 decisions 1 and 5). The reading order was checked (Phase 3) and the sub-titles are now headers. `checkEachTest()` runs in all seven `describe`s. Saved, sent and answered are spoken on iOS. `CheckInEntry` needed no change: it only mounts `CheckInPanel`, which pass 1 covered.
- **Streak and recap** (headers, a grouped name for the streak chip and the recap figures, a refresh announcement, the motion-guard scan): closed. The chip and band were already one element each, and their descriptions are now asserted per state. The recap member figures and streak change are one element each. Headers already existed (`ScreenHeader`; recap's week, sessions, streak and forfeits), so none was needed. A Retry that brings data back is announced on Today's chip, the streak screen and the recap. All four directories are in the motion guard.
- **`app/_layout.tsx`** (held-invite redirect, test sign-in strip, `AccountBar`): closed. The redirect stays silent by decision (W9 decision 3) and the route test asserts the preview's header after sign-in. The strip and `AccountBar` mount through `TopChrome`, covered by `TopChrome.test.tsx` (pass 1) and now also by the helper in both route tests, which render the real layout. The startup overlay is now one named progressbar.
- **Route tests** (`expectAccessibleControls`/`expectTextScales` per route, one camera announcement on `/`): closed. `checkEachTest()` runs in `routes.test.tsx` (with a header), and `checkEachTest({ header: false })` inside `CameraLivePill.routes.test.tsx`'s `describe.each(routes)`. The announcement count on `/` is unchanged (1, then 2).
- **`features/home/HomeScreen.tsx`**: out of scope. It is unrouted and outside the task's list, and is carried to a clean-up slice (W9 decision 4).
- **Inherited by Today, Plan week, streak and recap** (the `AccountBar` `TextLink`s, the one-element `VerdictLine`/`WeekProgress`, the wrapping `ScreenHeader`, the 44 pt floor; rerun wp6-streak-recap-mobile-r2's tests): closed in tests. That slice's tests (`TodayStreak`, `StreakScreen`, `RecapScreen`, `RecapLink`, `PactBand`) all pass in this tree with the helper, and the route tests check the layout above them. A VoiceOver check of those screens is on the device list.
- **Shared-style inheritance** (`ui.styles.row` wraps, input and button `minHeight`, `ErrorText` announcing on mount): noted and handled. The new Today, streak and recap announcement tests filter for `a11y.refreshed`, so `ErrorText`'s mount announcement does not count. The Plan saved, sent and answered tests assert exactly one call because no error mounts there.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci`, `uv sync --project services/api` |
| Step 0.2 | `[x]` | baseline 1316 tests (one load flake, passes alone) |
| Step 1.1 | `[x]` | `lib/i18n/en.ts`, `lib/i18n/da.ts` |
| Step 2.1 | `[x]` | `features/today/TodayScreen.tsx` (error-token Retry state; see Deviations) |
| Step 2.2 | `[x]` | `features/today/TodayScreen.test.tsx` |
| Step 2.3 | `[x]` | negative control 1, committed |
| Step 2.4 | `[x]` | `features/streak/TodayStreak.tsx` |
| Step 2.5 | `[x]` | `features/streak/TodayStreak.test.tsx` |
| Step 2.6 | `[x]` | `components/PactBand.tsx` |
| Step 2.7 | `[x]` | `components/PactBand.test.tsx` (via `testID="pact-band-words"`; see Deviations) |
| Step 2.8 | `[x]` | `features/streak/StreakScreen.tsx` |
| Step 2.9 | `[x]` | `features/streak/StreakScreen.test.tsx` |
| Step 2.10 | `[x]` | `features/recap/RecapScreen.tsx` (`StreakChange`; `useStreakWords` exported) |
| Step 2.11 | `[x]` | `features/recap/RecapScreen.test.tsx` |
| Step 2.12 | `[x]` | `features/recap/RecapLink.test.tsx`; `RecapLink.tsx` unchanged |
| Step 2.13 | `[x]` | catalogue test 7/7 |
| Step 3.1 | `[x]` | `features/plan/week.ts` |
| Step 3.2 | `[x]` | `features/plan/week.test.ts` (prefix assertion corrected; see Deviations) |
| Step 3.3 | `[x]` | `features/plan/SlotPicker.tsx` |
| Step 3.4 | `[x]` | `features/plan/SessionRow.tsx` |
| Step 3.5 | `[x]` | `features/plan/PlanScreen.tsx` |
| Step 3.6 | `[x]` | `features/plan/PlanScreen.test.tsx`; the helper reported nothing |
| Step 3.7 | `[x]` | chip names, announcements, negative control 3 |
| Step 4.1 | `[x]` | `app/_layout.tsx` |
| Step 4.2 | `[x]` | `features/pact/routes.test.tsx` (`checkEachTest()` with header) |
| Step 4.3 | `[x]` | `components/CameraLivePill.routes.test.tsx` |
| Step 4.4 | `[x]` | `components/motion-guard.test.ts` |
| Step 5.1 | `[x]` | see Phase 5 |
| Step 5.2 | `[x]` | see Phase 5 (recap: its own labels, 5.2b and 5.2c) |
| Step 5.3 | `[x]` | see Phase 5 |
| Step 6.1 | `[x]` | `docs/DECISIONS.md` |
| Step 6.2 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 6.3 | `[x]` | this log |
| Step 7.1 | `[x]` | see Phase 7 |
| Step 7.2 | `[x]` | see Phase 7 |
| Step 7.3 | `[x]` | no lint or type issue left |
| Step 7.4 | `[x]` | nothing beyond minor |
| Step 5.4 (added) | `[x]` | announcement mutation on Today; see Phase 5 |

## Additional or Deviating Changes

- **The Retry state holds the error it answered, not a boolean** (Steps 2.1, 2.4, 2.8, 2.10).
  - Reason: with the plan's `retried` boolean, a later background error and recovery would say "Updated" again without a press. Resetting the boolean in a `useEffect` is refused by lint (`react-hooks/set-state-in-effect`). Each Retry instead stores the query's `errorUpdatedAt`, and the line is spoken only when that error's read comes back. A test pins that a background refetch says nothing. Today's ThisWeek uses one `useAnnounce` per Retry site, so recovering both weeks speaks each once.
  - Trace: Steps 2.1, 2.4, 2.8, 2.10; W9 decision 2.
- **Today's pact Retry covers the nothing-cached error too** (Step 2.1 named the stale block only).
  - Reason: both Retry keys read the same query, so one state serves both. A user who retries from the nothing-cached error hears the same line.
  - Trace: Step 2.1.
- **Label in name is weaker in English than the plan assumed** (Step 3.2).
  - Reason: Intl's English short form is "22 Mon" and the long form "Monday, March 22". The long name does not begin with the visible text's first word; it holds the visible weekday as the start of the long weekday word, plus the day number. The test asserts that property in both languages. W9 decision 1 records the voice-control cost.
  - Trace: Step 3.2; plan Open Decision 1.
- **`useStreakWords` is exported from `components/PactBand.tsx`, and the recap's streak change is a small `StreakChange` component.**
  - Reason: the joined name must use the chip's own words, not a second copy of how they are built.
  - Trace: Step 2.10.
- **`testID="pact-band-words"` on the band's word row** (Step 2.7).
  - Reason: React Native Testing Library's `parent` does not reach the host row, so the test finds it by testID instead. The testID is not visible and changes no style.
  - Trace: Step 2.7.
- **Mutation 5.2 on `PactBand.tsx` leaves the recap green.**
  - Reason: by design, the recap's streak status is described by its own joined name. The recap's negative control is therefore a mutation of its own labels (5.2b, 5.2c), and both fail.
  - Trace: Step 5.2.
- **An added mutation (Step 5.4)**: Today's pact `useAnnounce` removed makes `TodayScreen.test.tsx` fail.
  - Reason: shows the announcement tests are not vacuous.
  - Trace: out-of-band verification.
- **The routes test asks for a header** (`checkEachTest()`, not `{ header: false }`).
  - Reason: every route its tests end on has a header, so the stronger check holds (Step 4.2 left the choice to the implementer).
  - Trace: Step 4.2.
- **No STATUS.json**: STAGE-INPUT `writes` is `**` and names no `delivery/<slug>/STATUS.json`, and the external repository has no `delivery/` directory, so no STATUS.json was written.
  - Trace: out-of-band (agent procedure step 6).

## Blockers

None. Every plan step is done; no plan-research mismatch stopped the work (the English label-in-name finding is recorded as a deviation and in W9 decision 1 for David).

## Release Summary

26 files: 24 modified under `apps/mobile/`, `docs/DECISIONS.md` modified, and this log added. Changes under `apps/mobile/`, `docs/DECISIONS.md` and this log only. No dependency, lockfile, config, schema, migration, route or permission changed, and nothing under `services/`, `packages/`, `infra/`, `scripts/` or `apps/web`. One copy change: the new `a11y.refreshed` key ("Opdateret" / "Updated").

Visible change on a device at the default text size: none intended. Wrapping engages only when a row overflows at a large text size, and the extra `ui.block` around the recap's streak change uses the same gap.

Behaviour change on iOS: "Opdateret" / "Updated" is spoken after a Retry that brings data back (Today, its streak chip, the streak screen, the recap), and the plan saved, reschedule sent and answered lines are spoken. VoiceOver reads Plan's day chips in full ("mandag 22. marts"), names the hours left in Today's at-risk streak link, and reads each recap member and the streak change as one phrase.

Open for David: the device pass with VoiceOver and TalkBack in both languages (AC-8.7, E8-6), and the Danish word "Opdateret".

Nothing to deploy, no migration window, and no commit made (the main session owns commits; a merge into this client repository is David's A10 action).
