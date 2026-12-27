<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp8-a11y-pass-1 | agent: implement:wp8-a11y-pass-1 -->
# Changes: CoTraining accessibility pass 1 (slice wp8-a11y-pass-1)

**Related plan:** `.rpi-tracking/plans/2026-12-27/wp8-a11y-pass-1-plan.md`
**Implementation date:** 2026-12-27
**Cadence:** run-to-handoff (unattended `/wf-wave` stage; STAGE-INPUT `autonomy: pause` governs the workflow's gates, not phase pauses inside Implement)

External repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp8-a11y-pass-1`, branch `run/wp8-a11y-pass-1`, base `d5c9e20`. Commands come from the repository's `CLAUDE.md` and `apps/mobile/AGENTS.md`. Paths below are relative to `apps/mobile/` unless they start with `docs/` or `.rpi-tracking/`. The `Agent` tool is not available to this role; nothing was delegated. Skill texts read in the platform directory: `rpi-implement` v1.0.4 (fc18a1a671ed) and `rpi-conventions` v1.1.13 (67c025802547), both equal to `SKILLS.lock.json`. `fabrik-data` did not apply: no schema changed.

## Summary

Accessibility pass 1 over the auth, pact, profile, settings, check-in, verify and rescue screens and `components/`. Added: a reusable test helper `lib/testing/a11y.ts` (`expectAccessibleControls`, `expectTextScales`, `expectHeader`, `checkEachTest`, `hitArea`) with its own test holding the three negative controls; an iOS announce helper `components/announce.ts` (`announce`, `useAnnounce` with `skipInitial`); a static reduced-motion guard `components/motion-guard.test.ts`. Changed: the shared controls in `features/auth/ui.tsx` reach 44 pt (`minHeight: MIN_TARGET` on button, input, chip and checkbox row; `LINK_SLOP` for inline links through a new shared `TextLink`), `Field`'s label is read once, `ErrorText` is announced when it appears; `ScreenHeader` no longer clips its title; section titles are headers; the verdict and progress lines each read as one phrase; loading rows read as one progress element; save, start/end, verdict, sending and accepted lines are announced on iOS. Every in-scope screen and component test now calls `checkEachTest()` inside each `describe`, so the state each test ends in is checked. No new copy was needed. Records: `apps/mobile/AGENTS.md` and a new `W8 decisions (slice wp8-a11y-pass-1, 2026-12-27)` section in `docs/DECISIONS.md`. Rework round 2 (review `.rpi-tracking/reviews/2026-12-27/wp8-a11y-pass-1-review.md`): inline links and the Settings policy rows now reach 44 pt by `minHeight` (the shared `linkTarget` style) instead of `hitSlop`, which React Native clips to the parent; the helper no longer counts `hitSlop` at all; every announcement has an iOS test (Verify, Rescue, Profile, Session ended) and `ErrorText` has its own test file; the confirmed minor rows are fixed (see `## Rework 2`).

## Changes

### Added

- `lib/testing/a11y.ts` — the accessibility assertions: interactive-host detection, the computed hit area (style + padding + border + one text line + `hitSlop`), text-scaling and header checks, and `checkEachTest()` (a `describe`-level `afterEach` that runs before RNTL's cleanup)
- `lib/testing/a11y.test.tsx` — positive cases and the negative controls: unlabelled pressable, 43 pt target, `allowFontScaling={false}` body text, missing role, icon-only without width, link without slop, disabled control, clip/cap/shrink, missing and empty header (15 tests)
- `components/announce.ts` — `announce(message)` (iOS only, non-empty) and `useAnnounce(message, { skipInitial = true })`
- `components/announce.test.tsx` — iOS, Android, empty, first render skipped, unchanged message, `skipInitial: false` (6 tests)
- `features/auth/ui.test.tsx` (rework 2, F-M3) — `ErrorText`: speaks once when it appears on iOS, once when a screen mounts with it, silent when it goes away and again when it returns, new words speak but the same words do not twice, a non-string child is silent, nothing on Android (6 tests)
- `components/motion-guard.test.ts` — no `Animated` builder, `new Animated.Value` or `LayoutAnimation` outside `components/streak-motion.tsx` in `components/` and the in-scope features; scope check and a negative control on the pattern

### Modified

- `features/auth/ui.tsx` — imports `MIN_TARGET` and `useAnnounce`; `minHeight` on `button`, `input`, `chip` (also `minWidth`, centred content); new `checkRow` for `Checkbox`; `row` wraps; `shrink` style for a label beside a mark; `LINK_SLOP`; `TextLink` (expo-router `Link asChild` around a labelled `Pressable` with `LINK_SLOP`); `Field` hides its visible label from the reader; `ErrorText` gets `accessibilityLiveRegion="assertive"` and announces on appearance
- `components/ScreenHeader.tsx` — title loses `numberOfLines={2}`
- `features/auth/WelcomeScreen.tsx` — the dev link is a `TextLink`
- `features/profile/AccountBar.tsx` — the three links are `TextLink`s; the bar wraps
- `features/profile/ProfileScreen.tsx` — chips get `accessibilityLabel` and `disabled` state; the saved line gets a polite live region, a `testID` and `useAnnounce`; the loading row is one `progressbar` element
- `features/settings/SettingsScreen.tsx` — section titles are headers; policy rows take `LINK_SLOP`; the profile link is a `TextLink`; the saved line is announced; the loading row is one `progressbar` element
- `features/pact/PactProfileScreen.tsx` — the two section titles are headers
- `features/pact/PactTermsScreen.tsx` — the Snaps `row` wraps
- `features/checkin/CheckInPanel.tsx` — Session started/ended announced
- `features/checkin/VerdictLine.tsx` — one accessible `text` element whose name joins its lines
- `features/checkin/WeekProgress.tsx` — one accessible `text` element whose name joins name, progress and waiting
- `features/verify/VerifyScreen.tsx` — the verdict-sent line announced
- `features/rescue/RescueScreen.tsx` — Sending and the accepted lead announced from `Offer` (always mounted); `acceptedLead` helper
- `features/rescue/RescueScreen.test.tsx` — beside `checkEachTest()`, the first case's first wait takes `COLD_START_WAIT_MS` (see Validation, Phase 8)
- Tests, each with `checkEachTest()` in every `describe` (`{ header: false }` for components): `features/auth/AgeScreen.test.tsx`, `DevSignInScreen.test.tsx`, `WelcomeScreen.test.tsx`, `TopChrome.test.tsx` (plus middle-state checks; Link mocks honour `asChild`), `features/pact/InviteEntryScreen.test.tsx`, `InvitePreviewScreen.test.tsx`, `PactTermsScreen.test.tsx`, `PactProfileScreen.test.tsx`, `features/profile/ProfileScreen.test.tsx` (plus label-read-once and progress tests), `features/settings/SettingsScreen.test.tsx` (Link mock honours `asChild`; plus the iOS announcement test), `features/checkin/CheckInPanel.test.tsx` (plus the iOS announcement test), `features/checkin/components.test.tsx` (plus joined-name tests), `features/verify/VerifyScreen.test.tsx`, `features/rescue/RescueScreen.test.tsx`, `components/ScreenHeader.test.tsx`, `components/CameraLivePill.test.tsx`, `components/PactBand.test.tsx`
- `AGENTS.md` (`apps/mobile/AGENTS.md`) — the announcer rule amended; `lib/testing/` row; an Accessibility convention bullet
- `docs/DECISIONS.md` — new section `W8 decisions (slice wp8-a11y-pass-1, 2026-12-27)`, ten items, before `## David's decisions`

### Removed

- none (the Step 1.2 probe test was scratch and is deleted)

## Validation

### Phase 1: Baseline and probe

- `npm ci` (repo root) — pass (1430 packages)
- `node scripts/check.mjs` baseline — the first attempt's pytest step failed with `setting the password of role ct_owner failed (SQLSTATE XX000)` in `tests/db` (3 failed, 2 errors): a concurrent run against the shared compose Postgres, as the task notes. The rerun passed pytest (1627 passed, 208 skipped) and every step to mobile lint; its mobile typecheck failed only on this slice's own first draft of `lib/testing/a11y.test.tsx` (a `hitSlop` on `Text`), which had been written while the baseline ran; fixed in Phase 2 (see Additional or Deviating Changes). A separate `npm test -w @cotraining/mobile` started while `npm ci` was still relinking failed with `'jest' is not recognized`; environmental, not rerun as a baseline because the full mobile suite passed at the start of Phase 6 (1059/1059) before any test edit.
- Probe (`lib/testing/probe.test.tsx`, deleted) — RNTL v14 `render` is async (`await render`); a `Pressable` host is a `View` with `accessible`, `onClick`, the responder handlers, the caller's `hitSlop` and an unflattened `style` array; a pressable `Text` and a mocked `Link` keep `onPress`; a `TextInput` keeps its props. `git status` showed no probe file afterwards.

### Phase 2: Test helper with its negative controls

- `npx jest lib/testing/a11y.test.tsx` — pass, 15/15 (the three named negative controls each throw: `testID=unlabelled ... no accessibilityLabel`, `testID=small ... 43 pt high, under 44`, `testID=fixed ... allowFontScaling={false}`)
- `npm run typecheck -w @cotraining/mobile` — pass

### Phase 3: Announce helper and motion guard

- `npx jest components/announce.test.tsx` — pass, 6/6
- `npx jest components/motion-guard.test.ts` — pass, 3/3; negative control: `// Animated.timing(x, {}).start();` appended to `features/auth/AgeScreen.tsx` made it fail (`+ "features/auth/AgeScreen.tsx"`, 1 failed); restored with `git checkout -- features/auth/AgeScreen.tsx`, `git status` clean for that file

### Phase 4-5: Shared controls and screens

- `npm run typecheck -w @cotraining/mobile` — pass
- `npx jest features components lib` — pass, 1059/1059, before any test edit: the existing assertions, the out-of-scope route tests (`features/pact/routes.test.tsx`, `features/auth/routes.test.tsx`, `components/CameraLivePill.routes.test.tsx` with its 1-then-2 camera announcement count) and Today and Plan tests all green with the shared-style and announce changes

### Phase 6: Helper use in every in-scope test

- `npx jest features components lib` — first run 3 failed: three tests end on the `Redirect` stand-in (`InvitePreviewScreen` Accept x2, `PactTermsScreen` no pact), which has no header; `checkEachTest` now asks no header after a `testID="redirect"` stand-in; rerun of both files 25/25
- `npx jest features/settings/SettingsScreen.test.tsx features/checkin/CheckInPanel.test.tsx` — pass, 33/33 (with the two iOS announcement tests)
- `npx jest features/profile features/checkin/components.test.tsx` — pass, 20/20
- `npm run lint -w @cotraining/mobile` — pass (zero warnings)
- `grep -L "testing/a11y"` over the 17 listed tests — prints nothing
- `grep -rn "numberOfLines\|allowFontScaling" components features/{auth,pact,profile,settings,checkin,verify,rescue} --include=*.tsx | grep -v test` — prints nothing

### Phase 7: Docs and records

- `grep -c "W8 decisions (slice wp8-a11y-pass-1, 2026-12-27)" docs/DECISIONS.md` — 1
- `grep -n "announce.ts\|testing/a11y" apps/mobile/AGENTS.md` — present (Conventions and the layout table)

### Phase 8: Project-wide validation

- `node scripts/check.mjs` (slice staged, first run) — exit 1: every step ok to mobile typecheck; mobile test 1 failed, 1191 passed: `RescueScreen.test.tsx` "a claim refused with no_rescue_available says no rescues are left (da)", the file's first case, timed out waiting for `rescue-take` (the week still loading after waitFor's default second). Second run: the same, the same case. It passed alone (42/42, twice) and with `--maxWorkers=3` (1192/1192), and it failed in the full parallel run also with `RescueScreen.tsx` and its test at the base (`git show HEAD:...`, restored with `git checkout --`): a cold-start timing failure of that one wait under the full chain's parallelism, not this slice's screen change. Fixed by giving only that first wait `{ timeout: COLD_START_WAIT_MS }` (5 s, named and commented in the test); the case's assertions are unchanged. Full suite then 1192/1192.
- `node scripts/check.mjs` (slice staged, final) — **exit 0**, `all 18 steps ok (--fast)`: secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest (no `ct_owner` failure this time), scan, contracts, mobile lint, mobile typecheck, mobile test (1192/1192), web lint, web typecheck, web test, web build
- Out-of-scope tests unchanged and green inside that run: `components/CameraLivePill.routes.test.tsx` (the 1-then-2 camera announcement on `/`), `features/pact/routes.test.tsx`, `features/auth/routes.test.tsx`, `features/today`, `features/plan`

- Negative controls against the real screens (Step 8.2), each a scratch edit of `features/auth/ui.tsx` restored with `git checkout -- features/auth/ui.tsx` (the index held the slice's version) and confirmed by `git diff --stat` showing nothing unstaged:
  - (a) `accessibilityLabel` removed from `ActionButton` — `AgeScreen.test.tsx` failed: `View testID=- role=button label=- text="Fortsæt": no accessibilityLabel` (and "Tilbage"); after restore 4/4
  - (b) `styles.chip.minHeight` set to `MIN_TARGET - 1` — `SettingsScreen.test.tsx` 11 failed, 4 passed: `View testID=- role=button label=Dansk text="Dansk": hit area 43 pt high, under 44` (and English)
  - (c) `allowFontScaling={false}` on `Checkbox`'s label text — `AgeScreen.test.tsx` 4 failed: `Text testID=- role=- label=- text="Jeg er 16 år eller ældre": allowFontScaling={false}`

- `git diff --cached --name-only` — 37 files under `apps/mobile/` and `docs/DECISIONS.md`; none under `services/`, `packages/`, `infra/`, `apps/web`, `features/{today,plan,streak,recap,home}`, `app/_layout.tsx` or the two route tests

### Manual verification (pending human)

- No clipped or overlapping text at the largest accessibility text size, both languages — How to verify: David runs the app on an iPhone with Larger Accessibility Sizes at max and walks each in-scope screen in da and en — Status: **pending human verification**
- VoiceOver reads each in-scope screen in a sensible order, each field label once, and speaks save, send, start/end, done and errors — How to verify: VoiceOver on, per screen — Status: **pending human verification**
- The Danish `a11y` strings read naturally — not applicable: no new string was added (W8 decision 8); nothing to read — Status: **pending human verification** (confirm none is wanted)

### Phase 9: Rework round 2

- `npx jest lib/testing/a11y.test.tsx` — pass, 20/20 (new: a slop-only link fails in a bare parent and in a padded parent, both `18 pt high, under 44`; `checkEachTest` order, redirect skip and nothing-rendered skip)
- `npx jest features/auth/ui.test.tsx` — pass, 6/6
- `npx jest` over the screens with new announcement tests (Verify, Rescue, Profile, CheckInPanel) and Settings — pass
- `npm run typecheck -w @cotraining/mobile` — pass; `npm run lint -w @cotraining/mobile` — pass (zero warnings)
- `npx jest lib/testing components features/auth features/pact features/profile features/settings features/checkin features/verify features/rescue` (from `apps/mobile`) — pass, 42 suites, 600 tests
- Negative controls of this round, each a scratch edit restored from a copy in the session scratchpad (sha1 compared before and after, equal; `git checkout --` was not usable because the index holds the round-1 version):
  - `TextLink` back to `hitSlop={{ top: 16, bottom: 16 }}` instead of `styles.linkTarget`: the Settings, TopChrome and Welcome tests fail with `View testID=- role=link label=Indstillinger text="Indstillinger": hit area 18 pt high, under 44`
  - `ErrorText` with `skipInitial: true`: `features/auth/ui.test.tsx` 4 failed, 2 passed (the four that expect speech)
  - the `useAnnounce` call removed from Verify, Profile, CheckInPanel and Rescue: each iOS test fails with `Expected number of calls: 1, Received number of calls: 0` (CheckInPanel: both started and ended). The first Rescue mutation (`void (` before a trailing comma) was a syntax error and ran 0 tests; redone as an identity call, it failed as expected
- `node scripts/check.mjs` (slice staged) — **exit 0**, `all 18 steps ok (--fast)`, 3 m 48 s: pytest 1627 passed, 208 skipped (no `ct_owner` failure), mobile test 76 suites, 1207/1207 (1192 + 15 new), web lint, typecheck, test and build ok
- A `not wrapped in act(...)` console warning in `RescueScreen.test.tsx` comes from the `rescue: states` cases (`-t states` shows it; the new iOS case alone does not). It is not this round's and was not changed

## Rework 2

Work list: the review log's open findings F-M1 to F-M3 and F-m1 to F-m10, plus the cheap confirmed notes RT14, RT16 and RT28. No defect list (no TEST-PLAN.md for this slice). No path dirty at the start was restored, reverted or deleted; no stray path found.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1, RT2) | `features/auth/ui.tsx`, `features/profile/AccountBar.tsx`, `lib/testing/a11y.ts`, `lib/testing/a11y.test.tsx`, `docs/DECISIONS.md` | `LINK_SLOP` removed; `TextLink`'s `Pressable` takes the new shared `styles.linkTarget` (`minHeight: MIN_TARGET`, `justifyContent: 'center'`). The helper no longer counts `hitSlop` in any parent (the reviewer's second option: slop cannot be verified from style); two negative controls (bare and padded parent). AccountBar's top padding goes from `space.l` to `space.s`, so its words sit about 3 pt higher than before rather than 13 pt lower. W8 decisions 2 and 3 record the limit and why |
| F-M2 (RT11) | `features/verify/VerifyScreen.test.tsx`, `features/rescue/RescueScreen.test.tsx`, `features/profile/ProfileScreen.test.tsx`, `features/checkin/CheckInPanel.test.tsx` | one iOS spy test each, modelled on Settings: no call on mount, one call with the catalogue text after the action (Rescue: Sending, then the accepted line, two calls in all; CheckInPanel: Session ended) |
| F-M3 (RT12) | `features/auth/ui.test.tsx` (new) | iOS: one call on appearance, none when it goes away, again when it returns, none for a non-string child, not twice for the same words; none on Android |
| F-m1 (RT3) | `features/settings/SettingsScreen.tsx` | the policy rows take `[ui.block, ui.linkTarget]` instead of `LINK_SLOP`: no overlapping slop, nothing outside the block |
| F-m2 (RT4) | `features/settings/SettingsScreen.test.tsx`, `features/auth/TopChrome.test.tsx`, `features/auth/WelcomeScreen.test.tsx` | under `asChild` the Link mocks hand `href` and an `onPress` to the child and keep the child's own `testID`; Settings asserts the profile link's `href` and that pressing it navigates to `/profile`; Welcome asserts the dev link's `href` |
| F-m3 (RT5) | `features/auth/ui.tsx` (doc comment), `features/auth/ui.test.tsx`, `docs/DECISIONS.md` (W8 decision 1) | the string-only limit is documented and pinned by a test, not changed: every call site passes a `t()` string |
| F-m4 (RT6, RT18) | `features/checkin/VerdictLine.tsx` | each line is keyed by its slot index, with a comment |
| F-m5 (RT7) | `apps/mobile/AGENTS.md` | the Expo install rule is one line again, identical to the base; the Accessibility bullet now says `minHeight` on every control and never `hitSlop` |
| F-m6 (RT8, RT24) | `features/checkin/WeekProgress.tsx`, `features/settings/SettingsScreen.tsx`, `features/profile/ProfileScreen.tsx`, `features/rescue/RescueScreen.tsx`, `features/verify/VerifyScreen.tsx`, `lib/testing/a11y.ts` | the stray blank lines removed (also a double blank in Verify that the review did not list); a scan of the slice's files for a blank line before a closing bracket or a double blank prints nothing |
| F-m7 (RT13) | `components/PactBand.test.tsx` | `checkEachTest({ header: false })` in the main `describe.each` |
| F-m8 (RT17) | `features/auth/AgeScreen.test.tsx`, `features/checkin/CheckInPanel.test.tsx`, `features/profile/ProfileScreen.test.tsx`, `features/auth/DevSignInScreen.test.tsx`, `features/auth/WelcomeScreen.test.tsx`, `features/settings/SettingsScreen.test.tsx` | the split `findByText` joined; the stray blank lines in the tests removed |
| F-m9 (RT25, also RT10, RT21) | `docs/DECISIONS.md` (W8 decision 10), this log's `## Pass 2 input` | the inherited changes are listed for pass 2 and for a rerun of the sibling slice's tests after both land |
| F-m10 (RT26) | `docs/DECISIONS.md` (W8 decision 1), `features/auth/ui.tsx` (doc comment), `features/auth/ui.test.tsx` | decision note; the behaviour is pinned by a test |
| RT14 (note) | `features/settings/SettingsScreen.test.tsx`, `features/checkin/CheckInPanel.test.tsx` and the new tests | each `jest.replaceProperty(Platform, 'OS', ...)` is restored at the end of its test |
| RT16, RT28 (notes) | `lib/testing/a11y.test.tsx` | a `checkEachTest` describe with a second `afterEach` that asserts the tree is still rendered (pins the hook order), a redirect stand-in case and a nothing-rendered case |
| RT9, RT15 (notes) | none | the chain-level jest worker cap lives in `scripts/check.mjs`, outside this slice's file ownership; the Rescue `COLD_START_WAIT_MS` stays |
| RT19, RT20, RT22, RT23, RT27, RT29 (notes) | none | RT22 was dismissed by the review; the rest are device checks or documented deviations, already pending human verification |

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `npm ci`; baseline `check.mjs` recorded (concurrent `ct_owner` failure, then green to mobile lint) |
| Step 1.2 | `[x]` | probe run and deleted; host-prop shape recorded above |
| Step 2.1 | `[x]` | `lib/testing/a11y.ts` `expectAccessibleControls`, `hitArea` (View content line deviates, see below) |
| Step 2.2 | `[x]` | `expectTextScales` |
| Step 2.3 | `[x]` | `expectHeader` |
| Step 2.4 | `[x]` | `lib/testing/a11y.test.tsx`, 15 tests |
| Step 3.1 | `[x]` | `components/announce.ts` |
| Step 3.2 | `[x]` | `components/announce.test.tsx` |
| Step 3.3 | `[x]` | `components/motion-guard.test.ts`; scratch negative control recorded |
| Step 4.1 | `[x]` | `features/auth/ui.tsx` (`LINK_SLOP` used through `TextLink`, see below) |
| Step 4.2 | `[x]` | `components/ScreenHeader.tsx` |
| Step 4.3 | `[x]` | no `a11y` block needed: every name reuses visible catalogue text (see below) |
| Step 5.1 | `[x]` | `WelcomeScreen.tsx` dev link is a `TextLink` |
| Step 5.2 | `[x]` | `AccountBar.tsx` |
| Step 5.3 | `[x]` | `ProfileScreen.tsx` |
| Step 5.4 | `[x]` | `SettingsScreen.tsx` |
| Step 5.5 | `[x]` | `PactProfileScreen.tsx`, `PactTermsScreen.tsx`; Invite entry and preview needed nothing beyond the shared floor |
| Step 5.6 | `[x]` | `VerdictLine.tsx`, `WeekProgress.tsx`, `CheckInPanel.tsx` |
| Step 5.7 | `[x]` | `VerifyScreen.tsx`, `RescueScreen.tsx`; `PendingVerify`, `RescueRowItem`, `RescueOffers` needed nothing (no announcement in `RescueOffers`) |
| Step 5.8 | `[x]` | the helper found no further gap in `AgeScreen`, `DevSignInScreen` or `components/*` |
| Step 6.1 | `[x]` | all 17 tests import `lib/testing/a11y` (through `checkEachTest`, see below) |
| Step 6.2 | `[x]` | iOS announcement tests in `SettingsScreen.test.tsx` and `CheckInPanel.test.tsx` |
| Step 7.1 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 7.2 | `[x]` | `docs/DECISIONS.md` |
| Step 7.3 | `[x]` | `## Pass 2 input` below |
| Step 8.1 | `[x]` | see Phase 8 |
| Step 8.2 | `[x]` | see Phase 8 |
| Step 8.3 | `[x]` | none beyond the Phase 6 redirect case |
| Step 8.4 | `[x]` | nothing beyond minor |
| Step 8.5 | `[x]` | no forbidden path staged |
| Rework 2 (added) | `[x]` | review findings F-M1 to F-M3 and F-m1 to F-m10; see `## Rework 2` |

## Pass 2 input

Not edited in this pass (wp6-streak-recap-mobile-r2 edits them, or out of the task's scope); what pass 2 should change there:

- `features/today/TodayScreen.tsx` — call `checkEachTest()` in `TodayScreen.test.tsx`; mark the section titles of the pending, miss and rescue items as headers (`PendingVerify` and `RescueOffers` already mark theirs); announce the refresh result through `useAnnounce` (never on mount: the camera route test counts announcements on `/`); its keys gain the 44 pt floor from `ui.styles.button`/`chip` already.
- `features/plan/PlanScreen.tsx`, `SlotPicker.tsx`, `SessionRow.tsx`, `CheckInEntry.tsx` — the day and time chips and the Move, Approve and Decline keys inherit `minHeight`/`minWidth: MIN_TARGET` and centred content from `ui.styles.chip` (a visible size change: chips under 44 pt grow to 44 pt); give each chip an `accessibilityLabel` that names the day or time in full; check the week's reading order; call `checkEachTest()` in their tests; announce a saved plan and a sent reschedule.
- `features/streak/*`, `features/recap/*` — headers, one grouped accessible name for the streak chip and the recap figures, a polite announcement of a refreshed result; add both directories to `components/motion-guard.test.ts`'s scan.
- `app/_layout.tsx` — the held-invite redirect after sign-in has no announcement; the test sign-in strip and `AccountBar` mount here (`AccountBar`'s links are now `TextLink`s, covered by `TopChrome.test.tsx`).
- `features/pact/routes.test.tsx`, `components/CameraLivePill.routes.test.tsx` — call `expectAccessibleControls()`/`expectTextScales()` per route; the second must keep exactly one camera announcement on `/` (1, then 2), which any pass-2 announcement on Today must preserve (use `useAnnounce` with `skipInitial`).
- `features/home/HomeScreen.tsx` (unrouted since W5 decision 11) — two `Pressable`s at lines 34 and 57 with roles but no labels and no 44 pt floor; fix or delete in a clean-up slice.
- Inherited by Today, Plan week, streak and recap after rework 2 (review F-m9, RT10, RT21, RT25): `AccountBar` mounts in the layout above them, so its `TextLink`s (now 44 pt boxes) and its smaller top padding reach them; `VerdictLine` and `WeekProgress` read as one element each there too; a long `ScreenHeader` title wraps. Rerun wp6-streak-recap-mobile-r2's tests after both slices land, and check those screens with VoiceOver in pass 2.
- Shared-style inheritance to note for the sibling slice: `ui.styles.row` now wraps, `ui.styles.input` and `ui.styles.button` carry `minHeight: MIN_TARGET`, and `ErrorText` now announces on iOS when it mounts (a Today test that spies on `announceForAccessibility` while an error mounts would see it).

## Additional or Deviating Changes

- Rework 2 replaced the slop described in the next bullet with `minHeight` (the shared `linkTarget` style; F-M1): `LINK_SLOP` no longer exists and the helper no longer counts `hitSlop`. The next two bullets describe round 1.
  - Reason: React Native clips slop to the parent's bounds and gives an overlapping sibling the touch. The visible cost is taller link boxes, which the account bar offsets with a smaller top padding.
  - Trace: Rework 2, F-M1.
- `TextLink` in `features/auth/ui.tsx` instead of `hitSlop={LINK_SLOP}` on each `Link`.
  - Reason: React Native's `Text` has no `hitSlop` prop (typecheck refused it; `node_modules/react-native/Libraries/Text` has none), and expo-router's `Link` renders a `Text`; so a slop on the link itself would do nothing on a device. `Link asChild` around a `Pressable` (which takes `hitSlop`) keeps the look and gives the 44 pt area. Settings policy rows (already `Pressable`s) take `LINK_SLOP` directly.
  - Trace: Steps 4.1, 5.1, 5.2, 5.4.
- `hitArea` counts, for a View host, the tallest single text line it holds (the plan said 0 for a View).
  - Reason: with 0, a `Pressable` link with `LINK_SLOP` (the only working way to keep inline links unchanged, above) could never pass; one line is still conservative (never a sum of lines, padding and border counted only when declared). A View with no text still needs `minHeight`.
  - Trace: Step 2.1.
- No `a11y` catalogue block (plan Step 4.3 expected one).
  - Reason: every accessible name could reuse the visible catalogue text (link, chip, loading line, the joined verdict and progress lines), which also keeps the visible words inside the name (WCAG 2.5.3); the task says "any new label strings", so none is acceptable, and there is no new Danish string for David to read.
  - Trace: Steps 4.3, 5.3, 5.6.
- `checkEachTest()` (a `describe`-level `afterEach`) instead of a call after each state in every test.
  - Reason: RNTL's own cleanup is a root-level `afterEach` that runs before a root-level hook of the test file but after a `describe`-level one (verified with a scratch test, deleted), so a hook inside each `describe` checks the state every test ends in, covering every existing test without editing each; a few middle states are checked explicitly (Age, DevSignIn, Welcome, TopChrome). A test that ends on the `Redirect` stand-in is asked for no header.
  - Trace: Step 6.1.
- `ErrorText` announces on its own mount (`skipInitial: false`), not on a change.
  - Reason: an error line mounts when the error appears; with `skipInitial` it would never speak. The camera route test on `/` stayed at 1 then 2.
  - Trace: Step 4.1.
- Rescue's accepted line is announced from `Offer` (always mounted), not from `Accepted`.
  - Reason: `Accepted` mounts when the claim lands, so a hook there with `skipInitial` would never speak; `Offer` sees the change from no row to a row.
  - Trace: Step 5.7.
- Profile chips also carry `disabled` in `accessibilityState` (as Settings' chips do); Checkbox's label and the loading rows' text get `flexShrink: 1` to wrap beside their mark.
  - Reason: state the reader can hear; dynamic type in a row.
  - Trace: Steps 4.1, 5.3.
- `RescueScreen.test.tsx`'s first case waits up to 5 s for its first render (`COLD_START_WAIT_MS`).
  - Reason: under the full parallel chain that wait timed out 5 of 5 times, also with the base screen and test, never alone or with fewer workers; without it `node scripts/check.mjs` could not exit 0. Only the timeout changed; the negative control's assertions are as they were. A review may prefer a chain-level fix (fewer jest workers in `scripts/check.mjs`, outside this slice's file ownership).
  - Trace: Step 8.1.
- Files written by Python on Windows came out CRLF in one pass; restored to LF (`sed -i 's/\r$//'`) before staging; later edits kept LF.
  - Trace: out-of-band.

## Blockers

None. Open for David, not a blocker to this slice: the device pass at the largest accessibility size in both languages with VoiceOver (AC-8.7, E8-6). Rerun round 1 (conformance `headings`) added only this section.

## Release Summary

38 files staged in round 1: 36 under `apps/mobile/` (5 added, 31 modified), `docs/DECISIONS.md`, and this changes log (the research and plan are the predecessors'). No dependency, lockfile, config, schema, migration, route, permission or copy change; no `services/`, `packages/`, `infra/` or `apps/web` file. Visible change on a device: controls under 44 pt (language and target chips, the checkbox row, text inputs) grow to 44 pt, and the same chips, inputs and buttons on Today and Plan week inherit it through `ui.styles`; a long `ScreenHeader` title wraps instead of being cut after two lines; inline links look the same. Behaviour change: on iOS the saved, started/ended, verdict-sent, sending and accepted lines and every error line are spoken when they appear. Open for David: the device pass at the largest accessibility size in both languages with VoiceOver (AC-8.7, E8-6). For the sibling slice wp6-streak-recap-mobile-r2 and pass 2: see `## Pass 2 input` (the shared-style inheritance and `ErrorText`'s announcement). Rework 2 adds `features/auth/ui.test.tsx` and one visible change: inline links (the account bar, Settings' profile link and policy rows, Welcome's dev link) now sit in 44 pt boxes, so the space around them grows a little; the account bar's top padding shrinks from `space.l` to `space.s` to keep its words near their old place. Nothing to deploy; no migration window; no commit made (the main session owns commits).
