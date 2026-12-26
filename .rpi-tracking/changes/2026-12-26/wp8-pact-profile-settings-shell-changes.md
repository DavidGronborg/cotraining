<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp3-planning-api | agent: implement:wp8-pact-profile-settings-shell -->
# Changes: Pact profile (21) and Settings (22) shell

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp8-pact-profile-settings-shell-plan.md`
**Implementation date:** 2026-12-26
**Cadence:** run-to-handoff (unattended inside `/wf-wave`; nobody present to ask for pause-per-phase)

Worktree `C:/dev/af-wt/wp8-pact-profile-settings-shell` (repo cotraining, branch `run/wp8-pact-profile-settings-shell`, base `4f58fa1`). Commands come from the repo's `CLAUDE.md`. Run in one context, with no subagents (no Agent tool). Nothing was committed: every slice file is staged in the index, and the main session commits.

## Summary

This slice adds screen 21 (`/pact`, a read-only pact profile on `useCurrentPact`: Cast, the W5 placeholder band for an active pact, both members with their weekly target or "Weekly target not set", status in words, length, dates, forfeit) and screen 22 (`/settings`: language chips saving `locale` through the session's typed `updateProfile`, an inline polite live-region "Saved.", "Couldn't save. Retry." with a Retry that re-sends the same patch, a link to `/profile`, privacy and terms rows built from `extra.linkDomain` and disabled with "Not published yet" while it is unset, and sign-out). Both are reached from `AccountBar`. `/pact` is guarded by `hasPact`; `/settings` is open only when signed in. Every string is in da and en. There is no export, delete-account or push control, and a test fails if one renders. No `lib/api`, `services/`, `infra/`, `apps/web` or `packages/` file changed. Rework round 2 fixed the dates line on screen 21. The start is a calendar day that reads the same in every device zone. "Ends" now shows the pact's last day, not the exclusive end instant (W6 decision 11). It also tightened the tests the review named and made Settings' language chips fall back the way the session does.

## Changes

### Added

- `apps/mobile/app/pact/index.tsx`: route re-export of `PactProfileScreen`
- `apps/mobile/app/settings.tsx`: route re-export of `SettingsScreen`
- `apps/mobile/features/pact/PactProfileScreen.tsx`: screen 21 with the loading, error, offline, none, stale and missing-value states, plus `statusKey()` (known status to catalogue key, with an unknown fallback)
- `apps/mobile/features/pact/PactProfileScreen.test.tsx`: 15 cases (states, two members, null target, waiting partner, profile unread, stale, status words, English)
- `apps/mobile/features/settings/SettingsScreen.tsx`: screen 22
- `apps/mobile/features/settings/SettingsScreen.test.tsx`: 12 cases (loading, load error and Retry, offline, saved live region, unchanged locale sends nothing, save error and Retry with the same patch, profile link, policy rows disabled and enabled, sign-out, the WP9/WP7 negative control in da and en, no forbidden key in the settings copy)
- `apps/mobile/features/settings/policy-links.ts`: `policyLink(kind, locale)` from `extra.linkDomain`
- `apps/mobile/features/settings/policy-links.test.ts`: the undefined case and the four URLs

### Modified

- `apps/mobile/app/_layout.tsx`: `settings` in the `signedIn` group, `pact/index` in the `signedIn && hasPact` group; `Routes` doc comment names both
- `apps/mobile/features/profile/AccountBar.tsx`: links to Settings and, with a pact (`useCurrentPact(signedIn)`), to Pact; `gap` from `theme.space.l`
- `apps/mobile/features/auth/TopChrome.test.tsx`: renders inside a `QueryClientProvider`, with `listPacts` mocked to stay pending and `authed` stubbed (see Additional or Deviating Changes)
- `apps/mobile/features/auth/routes.test.tsx`: registers `settings` and `pact/index`; adds "signed out, /settings shows the welcome screen" and "signed in, the account bar links to Settings, which opens"
- `apps/mobile/features/pact/routes.test.tsx`: registers `pact/index` and `settings`; adds "/pact does not exist" (after the list answers none, and while it loads) and "the account bar's Pact link opens the pact profile"
- `apps/mobile/components/CameraLivePill.routes.test.tsx`: the enumeration expects `/pact` and `/settings`; retitled (W5, W6)
- `apps/mobile/features/pact/rules.test.ts`: the digit check also covers `pactProfile` and `settings`
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts`: `account.settings`, `account.pact`, the `pactProfile` group and the `settings` group
- `apps/mobile/AGENTS.md`: overview sentence for W6; layout rows for `app/`, `features/profile/`, `features/pact/` and a new `features/settings/` row
- `docs/DECISIONS.md`: new section `## W6 decisions (slice wp8-pact-profile-settings-shell, 2026-12-26)`, placed before `## David's decisions` (11 entries after rework round 2)

### Removed

- none

## Validation

### Phase 0: Install and characterise

- `npm ci` and then `uv sync --project services/api`: pass (both exit 0)
- `node scripts/check.mjs` on the untouched base: pass, `check: all 18 steps ok (--fast)`, mobile `Test Suites: 51 passed`, `Tests: 670 passed`. The base was clean, but I had already written the catalogue edits and the first screen file before running this. I copied those files to the session scratchpad, restored the base files with `git checkout --`, moved the new file out, ran the check, then put them back (see Additional or Deviating Changes).

### Phase 1: Copy

- `npm --workspace @cotraining/mobile exec jest -- features/pact/PactProfileScreen.test.tsx features/pact/rules.test.ts lib/i18n`: catalogue parity and digit check pass

### Phase 2: Screens

- `jest -- features/pact/PactProfileScreen.test.tsx`: pass, 15/15, after three test fixes. (1) da and en "Not set" appear twice. (2) An unknown status never reaches the screen through the list, so it is tested on `statusKey`. (3) The English case waits for the content, not just the header.
- `jest -- features/settings`: pass, 14/14 (SettingsScreen 12, policy-links 2)

### Phase 3: Routes and navigation

- `jest -- features/auth/TopChrome.test.tsx`: it first failed with "No QueryClient set", as plan Step 3.2 expected. After the provider wrap it failed once more, because the real `authed`, holding no stored pair, signed the session out. With `authed` stubbed it passes 6/6. React's "not wrapped in act" warnings remain from `AccountBar` and `TopChrome`; they are warnings, not failures.
- `jest -- features/pact/routes.test.tsx features/auth/routes.test.tsx components/CameraLivePill.routes.test.tsx components/modal-guard.test.ts`: pass, 4 suites, 74 tests

### Phase 4: Docs

- `grep -n "W6 decisions (slice wp8-pact-profile-settings-shell, 2026-12-26)" docs/DECISIONS.md`: one hit
- `grep -n "SettingsScreen\|PactProfileScreen" apps/mobile/AGENTS.md`: both named

### Phase 5: Project-wide validation

- `npm run typecheck -w @cotraining/mobile`: first run failed on two minor type errors (the `t` parameter type in `dates()`, now `TFunction`; and `Linking.openURL` mocked with `true`, now `undefined`). Fixed, then pass.
- `npm run lint -w @cotraining/mobile`: pass (zero warnings)
- `node scripts/check.mjs` with the slice staged, run 1: **fail** in `mobile test`, 709/710. The failing case was `features/pact/InviteEntryScreen.test.tsx` › "shows a skeleton while the pact is loading, and an error with Retry when it cannot load". This slice did not change that file. It ran 14.8 s under the full chain's load. Run alone it passed 15/15 three times in a row. (Likely cause: `mockRejectedValueOnce` settles before the synchronous `getByLabelText(da.loading)` assertion.)
- `node scripts/check.mjs` with the slice staged, run 2: **pass**, `check: all 18 steps ok (--fast)`, mobile `Test Suites: 54 passed, 54 total`, `Tests: 710 passed, 710 total` (baseline 51 / 670)
- `git status --short -- services infra apps/web packages`: prints nothing
- Negative controls (Step 5.2), each restored with `git checkout -- <file>` from the index, with `git diff --quiet` exit 0 after each:
  - (a) `<ActionButton label="Export my data" … />` added to `SettingsScreen.tsx`: `SettingsScreen.test.tsx` **failed** on "renders no export, delete-account or push control (WP9, WP7)" and listed `"Export my data"` (1 failed, 11 passed)
  - (b) `<Stack.Screen name="pact/index" />` moved into the `signedIn` group: `features/pact/routes.test.tsx` **failed** on "/pact does not exist: it lands on the invite path …" and "/pact does not exist while the pacts list is still loading" (2 failed, 13 passed)
  - (c) `Modal` imported from `react-native` in `SettingsScreen.tsx`: `components/modal-guard.test.ts` **failed**: `features/settings/SettingsScreen.tsx: imports Modal from react-native`
  - (d) `en.settings.saved` set to `'Saved 1.'`: `features/pact/rules.test.ts` **failed** on the widened digit check and listed `"Saved 1."`

### Rework round 2

- `npx jest features/pact/PactProfileScreen.test.tsx features/settings/SettingsScreen.test.tsx` (in `apps/mobile`): first run 2 failed. A heredoc dropped the backslashes from the last-updated regex, and the device-zone control did nothing, because jest's sandboxed `process.env.TZ` does not change the zone (a probe with `jest.requireActual('process')` gave the same result). I fixed the regex. I replaced the zone switch with pins on the two halves: `pactDays` returns calendar parts, and `formatDay` calls `toLocaleDateString(language, { timeZone: 'UTC' })` on UTC midnight. Rerun: pass, 32/32.
- `npx tsc --noEmit` and `npx eslint features/pact features/settings --max-warnings 0`: pass
- Negative control: I set the last day to the start plus `length_weeks` weeks (no minus one) and removed `{ timeZone: 'UTC' }` from `formatDay`. `PactProfileScreen.test.tsx` then failed 3 of 18. I restored the file from a scratchpad copy and confirmed the restore with grep: both strings are back.
- `node scripts/check.mjs` with the slice staged (`git add apps/mobile docs/DECISIONS.md`): **pass**, `check: all 18 steps ok (--fast)`

### Manual verification (pending human)

- The two screens read well in da and en on a device and respect `TopChrome` clearance and the camera-live pill. How to verify: David runs the development build with the D8 test sign-in and opens Settings and Pact from the account bar in both languages. Status: **pending human verification**
- The policy URL paths are the ones the later web slice will publish. How to verify: David reads W6 decision 6 in `docs/DECISIONS.md`. Status: **pending human verification**

## Rework 2

Work list: `.rpi-tracking/reviews/2026-12-26/wp8-pact-profile-settings-shell-review.md` (Needs Rework, 0 critical, 2 major, 6 minor). The NOTE rows RT9 to RT19 call for no change and were left alone.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1) | `apps/mobile/features/pact/PactProfileScreen.tsx` | `starts_on` is now read as calendar parts (`parseDay`) and formatted by `formatDay` at UTC midnight with `timeZone: 'UTC'`, so every device shows the same day |
| F-M2 (RT2) | `apps/mobile/features/pact/PactProfileScreen.tsx`, `docs/DECISIONS.md` | "Ends" now shows the last day: the start plus `length_weeks` weeks less one day. Without a start, it is the day before `ends_at` in `pact.timezone` (`Intl.DateTimeFormat`), or nothing when the zone or the instant is unreadable. The label stays "Ends" / "Slutter". Recorded as W6 decision 11 |
| F-m1 (RT3, RT15) | `apps/mobile/features/pact/PactProfileScreen.test.tsx` | The fixture `ends_at` is now what the API computes (`2027-01-03T23:00:00Z`), and the line is pinned exactly: `Starter 7.12.2026 · Slutter 3.1.2027`. New cases: the English dates; `pactDays` and `formatDay` zone-free (calendar parts and a `toLocaleDateString` spy); the no-start case in `America/New_York`; an unreadable zone or instant |
| F-m2 (RT4) | `apps/mobile/features/pact/PactProfileScreen.test.tsx` | Pins `pact-band`, and that no `streak-chip` renders |
| F-m3 (RT5) | `apps/mobile/features/pact/PactProfileScreen.test.tsx` | The stale case pins the "Sidst opdateret HH.MM" line, presses Retry, and checks that the list is read again and the stale block clears |
| F-m4 (RT6) | `apps/mobile/features/settings/SettingsScreen.test.tsx` | New case: with an English profile and UI, the rows open `/en/privacy` and `/en/terms` |
| F-m5 (RT7) | `apps/mobile/features/settings/SettingsScreen.tsx`, `apps/mobile/features/settings/SettingsScreen.test.tsx` | `asLocale(value, shown)` (exported) falls back to the language the app shows, then to `da`, as `session.applyMe` does. A unit case and a screen case show the `en` chip selected for an unknown profile locale under an English UI |
| F-m6 (RT8) | none | Necessity only. W6 decision 6 already records the `/en` prefix and the not-published row for David, and the manual item "The policy URL contract" stays pending |

## Plan step status

The plan is read-only after its gate. Every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci`, `uv sync --project services/api` |
| Step 0.2 | `[x]` | baseline 18/18, mobile 51 suites / 670 tests (run after edits were set aside, see deviations) |
| Step 1.1 | `[x]` | `lib/i18n/en.ts` |
| Step 1.2 | `[x]` | `lib/i18n/da.ts` |
| Step 1.3 | `[x]` | `features/pact/rules.test.ts` |
| Step 2.1 | `[x]` | `features/pact/PactProfileScreen.tsx` |
| Step 2.2 | `[x]` | `features/pact/PactProfileScreen.test.tsx` |
| Step 2.3 | `[x]` | `features/settings/policy-links.ts` |
| Step 2.4 | `[x]` | `features/settings/policy-links.test.ts` |
| Step 2.5 | `[x]` | `features/settings/SettingsScreen.tsx` |
| Step 2.6 | `[x]` | `features/settings/SettingsScreen.test.tsx` |
| Step 3.1 | `[x]` | `app/pact/index.tsx`, `app/settings.tsx`, `app/_layout.tsx` |
| Step 3.2 | `[x]` | `features/profile/AccountBar.tsx`, `features/auth/TopChrome.test.tsx` |
| Step 3.3 | `[x]` | `features/pact/routes.test.tsx`, `features/auth/routes.test.tsx`, `components/CameraLivePill.routes.test.tsx` |
| Step 4.1 | `[x]` | `docs/DECISIONS.md` W6 section |
| Step 4.2 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 5.1 | `[x]` | staged; `node scripts/check.mjs` exit 0 (second run) |
| Step 5.2 | `[x]` | controls (a)-(d) failed as stated; tree restored to the index |
| Step 5.3 | `[x]` | two minor type errors fixed, check rerun |
| Step 5.4 | `[x]` | nothing beyond minor; no stop |
| Rework 2 (added) | `[x]` | F-M1, F-M2, F-m1 to F-m5 fixed; F-m6 left for David (see Rework 2) |

## Additional or Deviating Changes

- I ran the baseline (Step 0.2) after the first edits instead of before them.
  - Reason: the catalogue edits and `PactProfileScreen.tsx` were written while `npm ci` ran. To measure the untouched tree, I copied them to the session scratchpad, restored the base files with `git checkout --`, moved the new file out, ran the check, then copied them back.
  - Trace: Step 0.2
- I added copy keys the plan did not list: `pactProfile.statusLabel`, `lengthLabel`, `datesLabel` (labels for the facts). `pactProfile.length` became `length_one` / `length_other`, and `weeklyTarget` became `weeklyTarget_one` / `weeklyTarget_other` (i18next plurals). I left out `pactProfile.waitingPartner` and reused the existing `pactTerms.waitingJoin`, as Step 2.1 says.
  - Reason: Step 1.1 and Step 2.1 differed on the waiting key, so I followed Step 2.1. The fact labels give each value a name on screen.
  - Trace: Steps 1.1 and 2.1
- `pactProfile.targetNotSet` reads "Weekly target not set" / "Ugemål ikke angivet", not the bare "Not set".
  - Reason: under a member's name, a bare "Not set" does not say what is missing. The UX-SPEC preamble asks for words, never blank.
  - Trace: Step 1.1
- `statusKey()` is exported from `PactProfileScreen.tsx`. The `ended` status and an unknown status are tested on that mapping, not on the rendered screen.
  - Reason: `currentPact` (`features/pact/queries.ts`) ranks `ended` and any unknown status 0 and drops them, so neither can reach the screen through the list. The plan's "each of the five statuses and one unknown string shows its words" cannot be rendered for those two.
  - Trace: Step 2.2
- `TopChrome.test.tsx` changed beyond the provider wrap. `listPacts` is mocked to stay pending, not to return `[]`, and `useSession` `authed` is stubbed with `opaque('access')` and restored in `afterEach`.
  - Reason: with no stored pair, the real `authed` signed the session out, so the account bar disappeared. A pending list also avoids a late state update after the frame is measured.
  - Trace: Step 3.2
- The Settings "offline" state uses `Outcome.kind === 'network'`. That kind exists (`lib/api/http.ts` `ApiErrorKind`), so the plan's fallback (drop offline) was not needed.
  - Trace: Step 2.5
- The policy rows use the profile's locale (`me.locale`), as the plan says, not the UI language. The two are normally the same, because saving the locale switches the app language.
  - Trace: Step 2.5
- `TabBar`, `StreakChip` and `ScreenHeader` back control are unused. `PactBand` (which draws the band placeholder), `Cast` and `ScreenHeader` are used.
  - Reason: the plan selects the W5 placeholder band and no tab bar (Alternative B rejected).
  - Trace: out-of-band note against the task's component list

## Blockers

- none

## Release Summary

- 19 files: 8 added and 10 modified in `apps/mobile`, plus `docs/DECISIONS.md`. This changes log comes on top of those. Every one is staged in the worktree's index; nothing is committed, pushed or deployed (D6).
- No dependency, schema, contract, API, configuration or environment change, and no migration. `extra.linkDomain` stays unset by default, so the policy rows show "Not published yet" until David configures `COTRAINING_LINK_DOMAIN` and a web slice publishes `/privacy`, `/terms`, `/en/privacy` and `/en/terms` (W6 decision 6).
- For David, a flaky test outside this slice: `features/pact/InviteEntryScreen.test.tsx` › "shows a skeleton while the pact is loading, …" failed once in the full chain and passed alone 3/3 and in the second full run. It is the first case seen here and looks like a timing race in a W5 test. If it recurs, propose a fix slice.
- Manual checks pending: both screens on a device in da and en; the policy URL contract.
- Rework round 2 touched no new file. It changed `PactProfileScreen.tsx`, its test, `SettingsScreen.tsx`, its test and `docs/DECISIONS.md` (decision 11), all staged. The full check is green again. The device-zone reading is pinned by construction (UTC formatting on calendar parts), not by switching the zone, because jest cannot switch it in-process. A device in another zone is worth a glance during the manual check.
