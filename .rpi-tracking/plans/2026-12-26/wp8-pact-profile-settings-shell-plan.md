<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp3-planning-api | agent: plan:wp8-pact-profile-settings-shell -->
# Implementation Plan: Pact profile (21) and Settings (22) shell

**Research:** `.rpi-tracking/research/2026-12-26/wp8-pact-profile-settings-shell-research.md`
**Date:** 2026-12-26
**Task kind:** new - two new screens on APIs that already exist (STAGE-INPUT `taskKind`)
Recurrence verdict: DOWN - the class "a screen renders a number literal, a WP9 action or a Modal ahead of its slice" goes down because the digit check in `rules.test.ts` widens to the new copy groups, a Settings test fails on any export or delete entry, and the modal guard and route enumeration cover the new routes

Planned unattended in one context (no Agent tool, no human present). Every open decision below is resolved by the research's recommendation and recorded as an assumption; nothing is left for Implement to decide. All paths are relative to the worktree `C:/dev/af-wt/wp8-pact-profile-settings-shell` (repo cotraining, branch `run/wp8-pact-profile-settings-shell`, base 4f58fa1). Commands come from the repo's `CLAUDE.md`.

## Overview

Add screen 21 (`/pact`, a read-only pact profile) and screen 22 (`/settings`, language, profile link, sign-out and policy links) to `apps/mobile` on the existing pact and me APIs, reached from `AccountBar`, with every UX-SPEC section 5 state tested, in da and en, and no export, delete-account or push control.

## Objectives

### User Requirements

- "screens 21 (Pact profile at /pact: the pact, both members, the weekly target and the streak from what the pact API already returns)" — Source: STAGE-INPUT task
- "22 (Settings at /settings: the settings the API already supports, language, sign-out, links to the policy pages) as a shell: no export and no delete-account actions ... and no push settings controls that call any push API" — Source: STAGE-INPUT task
- "Wire to the existing API through typed calls in lib/api and TanStack Query; navigation to both from the existing shell" — Source: STAGE-INPUT task
- "Use the landed shared components (PactBand, StreakChip, Cast, ScreenHeader) and tokens; the camera-live pill stays mounted as today" — Source: STAGE-INPUT task
- "All strings in da and en. States per UX-SPEC section 5 (loading, empty, error, offline, and 22's save error and saved toast) with tests" — Source: STAGE-INPUT task
- "a new `W6 decisions (slice wp8-pact-profile-settings-shell, 2026-12-26)` section in docs/DECISIONS.md. Do not edit services/, infra/ or apps/web" — Source: STAGE-INPUT task
- "Verification: `node scripts/check.mjs` exits 0 with this slice's files staged; negative controls: an export or delete-account action rendered on Settings fails a test; the modal guard and the camera-live route test still cover the new routes" — Source: STAGE-INPUT task
- Bounds D6: synthetic only, no secrets, ids or keys in any file, no cloud, no git remote, no camera, push or realtime code, no eas command — Source: STAGE-INPUT task

### Derived Objectives

- `/pact` exists only with a pact (`signedIn && hasPact`), `/settings` for any signed-in user — Derived from: research §Codebase (`app/_layout.tsx:34-41`, AC-8.5, W5 decision 6)
- The streak shows the W5 placeholder (`PactBand` `building`, 0 weeks, active pact only); the app computes no streak — Derived from: research §Codebase (no streak in `PactResponse`; W5 decision 3), Open Decision 2
- Pact copy holds no digit; numbers come from data or `rules.ts` by interpolation — Derived from: research §Conventions (W5 decision 4)
- The saved confirmation is inline text in a live region, never a Modal — Derived from: research §Codebase (`components/modal-guard.test.ts`), Open Decision 5
- `apps/mobile/AGENTS.md` names the two new screens (docs ship with code) — Derived from: research §Implementation impact; platform CLAUDE.md rule 7

## Root Cause and Fix

N/A - new screens, no defect.

## Context

### Files this plan touches

- `apps/mobile/app/pact/index.tsx` — add (re-export of `PactProfileScreen`)
- `apps/mobile/app/settings.tsx` — add (re-export of `SettingsScreen`)
- `apps/mobile/app/_layout.tsx` — modify (two `Stack.Screen` entries in the existing guard groups)
- `apps/mobile/features/pact/PactProfileScreen.tsx` — add
- `apps/mobile/features/pact/PactProfileScreen.test.tsx` — add
- `apps/mobile/features/settings/SettingsScreen.tsx` — add
- `apps/mobile/features/settings/SettingsScreen.test.tsx` — add
- `apps/mobile/features/settings/policy-links.ts` — add (policy URL builder from `extra.linkDomain`)
- `apps/mobile/features/settings/policy-links.test.ts` — add
- `apps/mobile/features/profile/AccountBar.tsx` — modify (Settings link; Pact link with a pact)
- `apps/mobile/features/auth/TopChrome.test.tsx` — modify (only if `AccountBar` now needs a `QueryClientProvider`; see Step 3.2)
- `apps/mobile/features/auth/routes.test.tsx` — modify (signed out, `/settings` is unreachable; the account bar links to Settings)
- `apps/mobile/features/pact/routes.test.tsx` — modify (`/pact` unreachable without a pact; reachable with one)
- `apps/mobile/features/pact/rules.test.ts` — modify (digit check covers `pactProfile` and `settings`)
- `apps/mobile/components/CameraLivePill.routes.test.tsx` — modify (enumeration expects `/pact` and `/settings`)
- `apps/mobile/lib/i18n/da.ts` — modify (keys `account.settings`, `account.pact`, `pactProfile.*`, `settings.*`)
- `apps/mobile/lib/i18n/en.ts` — modify (the same keys)
- `apps/mobile/AGENTS.md` — modify (layout table rows for `app/`, `features/pact/`, `features/profile/`, new `features/settings/`)
- `docs/DECISIONS.md` — modify (new section `## W6 decisions (slice wp8-pact-profile-settings-shell, 2026-12-26)`, placed after the last W5 section, before `## David's decisions`)
- Read-only references: `apps/mobile/features/today/TodayScreen.tsx`, `apps/mobile/features/profile/ProfileScreen.tsx`, `apps/mobile/features/pact/queries.ts` (`useCurrentPact`, `sides`), `apps/mobile/lib/api/pact.ts` (`listPacts`, `pactErrorKind`), `apps/mobile/lib/api/me.ts`, `apps/mobile/lib/auth/session.ts` (`loadMe`, `updateProfile`, `signOut`), `apps/mobile/lib/pact/invite-link.ts:43-46` (`linkDomain` pattern), `apps/mobile/components/{Cast,PactBand,ScreenHeader}.tsx`, `apps/mobile/features/pact/Skeleton.tsx`, `apps/mobile/features/auth/ui.tsx`, `apps/mobile/lib/testing/fixtures.ts`, `apps/mobile/components/modal-guard.test.ts`, `apps/mobile/lib/i18n/catalogues.test.ts`, `packages/contracts/openapi.json`

No `lib/api/` file changes: `listPacts`, `getMe` and `updateMe` are already typed against `@cotraining/contracts` (research §Selected Approach, Alternative D).

### Standards to follow

- `CLAUDE.md` and `AGENTS.md` (repo root) — commands, no secrets, synthetic fixtures
- `apps/mobile/AGENTS.md` Conventions — route files only re-export; route tests never in `app/`; a pact route that needs a pact sits under `hasPact`; numbers in pact copy by interpolation; bearer calls only via `useSession` `authed`
- `docs/DECISIONS.md` W4 decisions 9-10 and W5 decisions 2, 3, 4, 6, 9, 11, 13 — `ScreenHeader underChrome`, streak placeholder, no digits, account routes `signedIn` only, `useCurrentPact` single source
- Platform `delivery/cotraining/design/UX-SPEC.md` sections 3 (rows 21, 22) and 5 (state preamble; row 22) and `DESIGN-SYSTEM.md` — tokens via `lib/theme` / `lib/tokens`, no raw colour or size
- `fabrik-ui` (platform rule 5) — tokens, existing components first

### External dependencies

- `@tanstack/react-query`, `expo-router` (incl. `expo-router/testing-library`), `expo-constants`, `react-i18next`, `react-native` `Linking` — all already in `apps/mobile/package.json`; no dependency is added

## Adjacent Code

- `apps/mobile/features/today/TodayScreen.tsx:41-107` — reads the same `useCurrentPact` and draws Cast and PactBand; it does not change. `PactProfileScreen` mirrors its state ladder.
- `apps/mobile/features/profile/ProfileScreen.tsx:20-60` — writes the same `locale` through `updateProfile`; it keeps its language chips (W5 decision 11 kept `home.language.*`). Settings duplicates only the chips, not the form; recorded as W6 decision.
- `apps/mobile/app/_layout.tsx:27-28` — `useCurrentPact(signedIn)` drives `hasPact`; `/pact` joins the same guard as `pact/terms`, so the guard logic itself does not change.
- `apps/mobile/features/profile/AccountBar.tsx` — the only persistent entry (research §Codebase); it gains two links.
- `apps/mobile/components/TabBar.tsx` — unwired tab bar; does not change (Alternative B rejected).
- `apps/mobile/lib/pact/invite-link.ts:43-46` — reads `extra.linkDomain`; `policy-links.ts` reads the same key the same way rather than importing a private function; `invite-link.ts` does not change.

## Simplest Version Considered

Two route files and two screens that show the pact and a language switch, with a single link from `AccountBar`. This plan adds: the full section 5 state set for both screens (the task requires it), policy rows that are disabled with "Not published yet" while no link domain exists (the task asks for the links, and no published page exists: research Open Decision 1), the guard and enumeration test edits (the task's negative controls), and the digit-check widening (the guard that makes the verdict DOWN). Nothing else: no new API call, no tab bar, no pact actions.

## Implementation Checklist

### [ ] Phase 0: Install and characterise

<!-- parallelizable: false -->

- [ ] Step 0.1: Install dependencies at the worktree root: `npm ci`, then `uv sync --project services/api`
  - Why: research §Codebase (fresh worktree; `scripts/check.mjs` needs both)
  - Success: both exit 0
  - Validation: `npm ci && uv sync --project services/api`
- [ ] Step 0.2: Record the baseline: run `node scripts/check.mjs` before any edit and note the mobile test count in the changes log
  - Why: platform CLAUDE.md rule 2 (characterise first); the baseline makes a regression visible
  - Success: exits 0 on the untouched tree (if it does not, stop and report: the base is red, not this slice)
  - Validation: `node scripts/check.mjs`

### [ ] Phase 1: Copy

<!-- parallelizable: false -->

- [ ] Step 1.1: Add keys to `apps/mobile/lib/i18n/en.ts`: `account.settings` ("Settings"), `account.pact` ("Pact"); `pactProfile` { `title`, `members`, `you` reuse via `cast.you` (no new key), `weeklyTarget` (`"{{count}} sessions a week"` with i18next plural `_one`/`_other`), `targetNotSet` ("Not set"), `length` (`"{{count}} weeks"` plural), `status.{pending,active,paused,completed,ended}` (the five values of the `ck_pacts_status` constraint, `services/api/alembic/versions/0003_pacts.py:54-55`: `PactResponse.status` is a plain string in `openapi.json`), plus `status.unknown` ("Status not known") for any other string, `starts` (`"Starts {{date}}"`), `ends` (`"Ends {{date}}"`), `datesNotSet` ("Not set"), `forfeit` ("If one of you drops out"), `forfeitNotSet` ("Not set"), `waitingPartner` ("Waiting for your partner to join"), `loadError` ("Couldn't load the pact."), `offline` ("You're offline. The pact shows when you're back."), `none` ("No pact yet.") }; `settings` { `title`, `language`, `profile` ("Name and timezone"), `signOut` reuse `profile.signOut` (no new key), `policies` ("Policies"), `privacy` ("Privacy policy"), `terms` ("Terms of use"), `notPublished` ("Not published yet"), `saved` ("Saved."), `saveError` ("Couldn't save. Retry."), `loading` ("Loading settings …"), `loadError` ("Couldn't load your settings."), `offline` ("You're offline. Try again when you're back.") }. No digit in any value; numbers only via `{{count}}`/`{{date}}`.
  - Why: user requirement (da and en); research §UX-SPEC (section 5 words: "Not set", "Waiting for …", "Couldn't save. Retry."); W5 decision 4
  - Success: the keys exist; `en` still type-checks as `typeof da` after Step 1.2
  - Validation: Step 1.3
- [ ] Step 1.2: Add the same keys with Danish values to `apps/mobile/lib/i18n/da.ts` (e.g. "Indstillinger", "Pagt", "Ikke angivet", "Venter på at din makker slutter sig til", "Kunne ikke gemme. Prøv igen.", "Gemt.", "Ikke offentliggjort endnu", "Privatlivspolitik", "Vilkår for brug"), with Danish plural forms matching the en `_one`/`_other` keys
  - Why: user requirement (da and en); `lib/i18n/catalogues.test.ts:17-35`
  - Success: parity holds, no empty leaf
  - Validation: Step 1.3
- [ ] Step 1.3: Widen the digit check in `apps/mobile/features/pact/rules.test.ts:59-63` to `{ invite, pactTerms, today, pactProfile: c.pactProfile, settings: c.settings }` and rename the `it` to "holds no digit in the invite, pact terms, Today, pact profile and settings groups"
  - Why: research §Conventions (W5 decision 4); the mechanical guard behind the recurrence verdict
  - Success: passes with the new copy; fails if a digit is put into any `pactProfile` or `settings` string
  - Validation: `npm --workspace @cotraining/mobile exec jest -- lib/i18n features/pact/rules.test.ts`

### [ ] Phase 2: Screens

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `apps/mobile/features/pact/PactProfileScreen.tsx` (default export), header comment stating screen 21, its source of data and the streak placeholder (W5 decision 3). Body, in the order of `TodayScreen.tsx:41-107`:
  - `useCurrentPact()`; `me` from `useSession`; every branch renders `<ScreenHeader title={t('pactProfile.title')} underChrome />`
  - pending: `<Skeleton label={t('loading')} variant="people" />`
  - error with no data: if `pactErrorKind(current.error) === 'network'` show `pactProfile.offline`, else `pactProfile.loadError`; both with a secondary Retry (`current.refetch()`); testIDs `pact-profile-offline` / `pact-profile-error`
  - `pact === null` (reachable only on a race with the guard): `pactProfile.none` with testID `pact-profile-none`, no actions
  - with a pact: `Cast` (names as Today); for each present member (`sides()` gives mine and partner) a row with the name and `t('pactProfile.weeklyTarget', { count })` or `pactProfile.targetNotSet` when `weekly_target === null`; `pactTerms.waitingJoin` (existing key) when `alone`; status words from a `Record` of the five known statuses, falling back to `pactProfile.status.unknown` for any other string (never a raw key); `t('pactProfile.length', { count: pact.length_weeks })`; starts/ends dates via `toLocaleDateString(i18n.language)` or `datesNotSet` when null; `forfeit_text` under `pactProfile.forfeit` or `forfeitNotSet` when empty; `PactBand state="building" weeks={0}` only when `pact.status === 'active'`; stale block over cache (`today.refreshError`, `today.lastUpdated`, Retry) exactly as `TodayScreen.tsx:91-97`, testID `pact-profile-stale`
  - No pact actions (leave, pause, renew), no `Modal`, no raw colour or size: `theme`/tokens and `features/auth/ui` styles only
  - Why: user requirement (screen 21); research §Selected Approach, §UX-SPEC preamble (missing value shows words), Open Decision 2
  - Success: file compiles; nothing renders `null`, `undefined` or `NaN` for a null field
  - Validation: Step 2.2
- [ ] Step 2.2: Add `apps/mobile/features/pact/PactProfileScreen.test.tsx` with `fixtures.ts` (`me`, `member`, `pact`, `twoMembers`, `opaque`), mocking `lib/api/pact` `listPacts` as `features/pact/routes.test.tsx:41-48` does and wrapping in `QueryClientProvider` as `TodayScreen.test.tsx` does. Cases: loading shows the skeleton; error with nothing cached shows `loadError` and Retry refetches; an `ApiError` of kind `network` shows `offline`; an active pact with two members shows both names, both targets, length, status and the band (`streak-chip` or `pact-band` testID present); a member with `weekly_target: null` shows "Not set" and no text matches `/undefined|null|NaN/`; a pending pact with one member shows the waiting line and no band; a refetch error over cache shows the stale block; each of the five statuses and one unknown string shows its words, never a raw key; the rendered tree holds no `Modal`
  - Why: user requirement (states with tests); research §UX-SPEC
  - Success: all cases pass
  - Validation: `npm --workspace @cotraining/mobile exec jest -- features/pact/PactProfileScreen.test.tsx`
- [ ] Step 2.3: Add `apps/mobile/features/settings/policy-links.ts`: `policyLink(kind: 'privacy' | 'terms', locale: Locale): string | undefined` reading `Constants.expoConfig?.extra?.linkDomain` the way `invite-link.ts:43-46` does; returns `https://<domain>/privacy` or `/terms` for `da` and `https://<domain>/en/privacy` or `/en/terms` for `en`; `undefined` when no domain is configured. No URL literal other than the path segments; no host in code
  - Why: user requirement (links to the policy pages); research Open Decision 1 (a)
  - Success: returns undefined with no domain, the four URLs with a synthetic domain
  - Validation: Step 2.4
- [ ] Step 2.4: Add `apps/mobile/features/settings/policy-links.test.ts`: mock `expo-constants` with `linkDomain: 'links.synthetic.test'` and with none; assert the four URLs and the undefined case
  - Why: Step 2.3 testable
  - Success: passes
  - Validation: `npm --workspace @cotraining/mobile exec jest -- features/settings/policy-links.test.ts`
- [ ] Step 2.5: Add `apps/mobile/features/settings/SettingsScreen.tsx` (default export), header comment stating screen 22 and what it deliberately omits (export, delete account: WP9; push controls: WP7). Body:
  - `ScreenHeader title={t('settings.title')} underChrome`; `me`, `loadMe`, `updateProfile`, `signOut` from `useSession`; load `me` when null as `ProfileScreen.tsx:113-127` does, with loading (`settings.loading`), error (`settings.loadError`, or `settings.offline` when the `Outcome` kind is the network kind `session.ts` returns; read `session.ts:70-78` for its name) and Retry
  - Language: chips over `LOCALES` with `home.language.*` labels and `accessibilityState.selected`, as `ProfileScreen.tsx:69-84`; pressing another locale calls `updateProfile({ locale })`; busy disables the chips
  - Saved: on `outcome.ok`, `settings.saved` in a `Text` with `accessibilityLiveRegion="polite"` and `accessibilityRole="text"`, testID `settings-saved`; on failure `ErrorText` `settings.saveError` plus a Retry that re-sends the last patch, testID `settings-save-error`. Never a `Modal`, sheet or toast library (modal guard)
  - A `Link href="/profile"` row (`settings.profile`) for name and timezone (research Open Decision 4)
  - Policies: two rows; with a URL from `policyLink(kind, me.locale)` a `Pressable` with `accessibilityRole="link"` calling `Linking.openURL`; without one, the row is `disabled`, `accessibilityState={{ disabled: true }}`, and shows `settings.notPublished`
  - Sign-out: secondary `ActionButton` `profile.signOut` calling `signOut()`
  - Nothing reads or writes `me.devices`; no import from `lib/push`, no export or delete entry
  - Why: user requirement (screen 22 shell); research §Selected Approach, Open Decisions 1, 4, 5; UX-SPEC row 22
  - Success: compiles; renders the listed controls only
  - Validation: Step 2.6
- [ ] Step 2.6: Add `apps/mobile/features/settings/SettingsScreen.test.tsx` (mock `lib/api/me` and `lib/auth/token-store` as `features/auth/routes.test.tsx` does; seed `useSession` with a signed-in `me` fixture). Cases: `me` null then loading text; load failure shows `loadError` and Retry reloads; network failure shows `offline`; choosing the other language calls `updateMe` with `{ locale }` only and shows `settings-saved` with `accessibilityLiveRegion="polite"`; a failing save shows "Couldn't save. Retry." and Retry re-sends the same patch; sign-out calls `signOut`; with no link domain both policy rows are disabled and say "Not published yet"; with a synthetic domain they call `Linking.openURL` with the built URL. Negative control (the task's): `it('renders no export, delete-account or push control (WP9, WP7)')` collects every text and accessibility label in the rendered tree, in both `da` and `en`, and asserts none matches `/export|eksport|delete|slet|push|notifikation|notification/i`; and asserts the `settings` catalogue group in both languages has no key matching `/export|delete|push/i`
  - Why: user requirement (states with tests; negative control); research Alternative C
  - Success: all pass; the negative-control case fails when an "Export my data" button is added (Step 5.2)
  - Validation: `npm --workspace @cotraining/mobile exec jest -- features/settings`

### [ ] Phase 3: Routes and navigation

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `apps/mobile/app/pact/index.tsx` (`export { default } from '../../features/pact/PactProfileScreen';`) and `apps/mobile/app/settings.tsx` (`export { default } from '../features/settings/SettingsScreen';`), each with the one-line comment `app/profile.tsx` carries; in `apps/mobile/app/_layout.tsx` add `<Stack.Screen name="settings" />` after `profile` in the `signedIn` group and `<Stack.Screen name="pact/index" />` before `pact/terms` in the `signedIn && hasPact` group; extend the `Routes` doc comment to name both
  - Why: research §Codebase (guard groups); derived objective (AC-8.5, W5 decision 6)
  - Success: the routes resolve; `CameraLivePill` stays mounted in `RootLayout` unchanged
  - Validation: Step 3.3
- [ ] Step 3.2: In `apps/mobile/features/profile/AccountBar.tsx` add a `Link href="/settings"` (`account.settings`) and, when `useCurrentPact(signedIn).pact !== null`, a `Link href="/pact"` (`account.pact`), same `styles.link`, the row gaining `gap: theme.space.l`; update the file comment. Then run `features/auth/TopChrome.test.tsx`: if it fails for want of a `QueryClientProvider`, wrap its renders in one with a fresh `QueryClient` and mock `lib/api/pact` `listPacts` to an empty list; change nothing else there
  - Why: user requirement (navigation from the existing shell); research Open Decision 3
  - Success: signed in, the bar shows Profile and Settings; with a pact also Pact; signed out, nothing
  - Validation: `npm --workspace @cotraining/mobile exec jest -- features/auth/TopChrome.test.tsx`
- [ ] Step 3.3: Route tests through the real layout:
  - `apps/mobile/features/pact/routes.test.tsx`: register `'pact/index': PactIndexRoute`; add "signed in with no pact, `/pact` does not exist and lands on Today's invite path" (negative control for the guard: it fails if `pact/index` is moved to the `signedIn` group) and "with an active pact, the account bar's Pact link opens the pact profile"
  - `apps/mobile/features/auth/routes.test.tsx`: register `settings: SettingsRoute`; add "signed out, `/settings` shows the welcome screen and not settings" (as `:99-105`) and "signed in, the account bar links to Settings"
  - `apps/mobile/components/CameraLivePill.routes.test.tsx:158-162`: add `'/pact'` and `'/settings'` to the `arrayContaining` list and retitle "finds the invite, pact, profile and settings routes (W5, W6)", so the pill's every-route render provably includes both
  - Why: user requirement (the camera-live route test still covers the new routes); derived objective (guards)
  - Success: all pass; the enumeration test fails if either route file is removed
  - Validation: `npm --workspace @cotraining/mobile exec jest -- features/pact/routes.test.tsx features/auth/routes.test.tsx components/CameraLivePill.routes.test.tsx components/modal-guard.test.ts`

### [ ] Phase 4: Docs

<!-- parallelizable: false -->

- [ ] Step 4.1: Add `## W6 decisions (slice wp8-pact-profile-settings-shell, 2026-12-26)` to `docs/DECISIONS.md` after the last W5 section and before `## David's decisions`, numbered like the W5 sections: (1) `/pact` under `hasPact`, `/settings` under `signedIn` only; (2) the API serves no streak, so `/pact` keeps the W5 placeholder until `streak_state` is served; the app computes none; (3) navigation is `AccountBar` (Profile, Settings, Pact with a pact); a tab bar is a later slice's; (4) Settings holds language, a link to the profile, policies and sign-out; name and timezone stay on `/profile`; (5) the saved confirmation is inline live-region text, not a Modal; (6) policy URLs are `https://<link domain>/privacy`, `/terms`, `/en/privacy`, `/en/terms`, disabled with "Not published yet" while no link domain is configured: the contract for a later `apps/web` slice; the pages, the domain and counsel's review of `docs/legal/` are David's before launch; (7) no export, delete-account or push control until WP9 and WP7, enforced by a test; (8) `/pact` is read-only: leave, pause and renew stay for a later slice; (9) no new `lib/api` call: `useCurrentPact` stays the single pact source (W5 decision 9) and `me` stays in the session store, which is the typed `lib/api/me` client behind `authed`
  - Why: user requirement (W6 decisions section); research Open Decisions 1-5
  - Success: the section exists with those nine entries
  - Validation: `grep -n "W6 decisions (slice wp8-pact-profile-settings-shell, 2026-12-26)" docs/DECISIONS.md`
- [ ] Step 4.2: Update `apps/mobile/AGENTS.md`: the intro paragraph gains a "Since W6 (`wp8-pact-profile-settings-shell`)" sentence; the layout table's `app/` row names `pact/index.tsx` (screen 21, `hasPact`) and `settings.tsx` (screen 22); `features/pact/` row names `PactProfileScreen`; `features/profile/` row says the account bar links Profile, Settings and, with a pact, Pact; a new `features/settings/` row names `SettingsScreen`, `policy-links.ts` and their tests
  - Why: platform CLAUDE.md rule 7; research §Implementation impact
  - Success: the table names every new file
  - Validation: `grep -n "SettingsScreen\|PactProfileScreen" apps/mobile/AGENTS.md`

### [ ] Phase 5: Validation

<!-- parallelizable: false -->

- [ ] Step 5.1: Stage this slice's files (`git -C C:/dev/af-wt/wp8-pact-profile-settings-shell add` on exactly the paths in "Files this plan touches" plus this tracking directory) and run project-wide validation
  - Commands: `node scripts/check.mjs` (secret scan of tracked tree and staged diff, mobile lint with zero warnings, mobile typecheck, mobile test, and the rest)
  - Success: exit 0; mobile test count above the Step 0.2 baseline
- [ ] Step 5.2: Run the negative controls and restore with `git checkout --` (never a /tmp copy), recording each failing output in the changes log:
  - (a) add `<ActionButton label="Export my data" onPress={() => {}} />` to `SettingsScreen.tsx` → `features/settings/SettingsScreen.test.tsx` must fail on the WP9 case; restore; confirm the file's diff equals the Step 2.5 version (`git diff --stat` unchanged against the staged copy)
  - (b) move `<Stack.Screen name="pact/index" />` into the `signedIn` group of `_layout.tsx` → the new `/pact` case in `features/pact/routes.test.tsx` must fail; restore
  - (c) import `Modal` from `react-native` in `SettingsScreen.tsx` → `components/modal-guard.test.ts` must fail; restore
  - (d) put a digit into `en.settings.saved` → `features/pact/rules.test.ts` must fail; restore
  - Since the slice's files are staged, restore each control with `git checkout -- <file>` (restores from the index)
  - Success: each control fails as stated, and the tree after restoring matches the index (`git -C <worktree> diff --quiet` exits 0)
- [ ] Step 5.3: Fix minor issues inline (lint, formatting, obvious type errors) and rerun Step 5.1
- [ ] Step 5.4: For anything beyond minor (a base check red at Step 0.2, an API shape differing from research, a guard that cannot be expressed in `Stack.Protected`): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole check passes with the slice staged — Command: `node scripts/check.mjs` — Traces to: user requirement (verification)
- Both screens' states pass — Command: `npm --workspace @cotraining/mobile exec jest -- features/pact/PactProfileScreen.test.tsx features/settings` — Traces to: user requirement (states per UX-SPEC 5)
- Guards and route enumeration cover `/pact` and `/settings` — Command: `npm --workspace @cotraining/mobile exec jest -- features/pact/routes.test.tsx features/auth/routes.test.tsx components/CameraLivePill.routes.test.tsx components/modal-guard.test.ts` — Traces to: user requirement (negative controls); research §Codebase
- Catalogue parity and no digit in new copy — Command: `npm --workspace @cotraining/mobile exec jest -- lib/i18n features/pact/rules.test.ts` — Traces to: user requirement (da and en); W5 decision 4
- Nothing outside the slice's ownership changed — Command: `git -C C:/dev/af-wt/wp8-pact-profile-settings-shell status --short -- services infra apps/web packages` prints nothing — Traces to: user requirement (file ownership)
- Negative controls fail as stated — Commands: Step 5.2 (a)-(d) — Traces to: user requirement (negative controls)

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The two screens read well in da and en on a device and respect `TopChrome` clearance and the camera-live pill — How to verify: David runs the development build with the D8 test sign-in, opens Settings and Pact from the account bar in both languages — Traces to: UX-SPEC section 3 rows 21-22; DESIGN-SYSTEM
- The policy URL paths are the ones the later web slice will publish — How to verify: David reads W6 decision 6 — Traces to: research Open Decision 1

## Testing

Characterisation first: Step 0.2 runs the full check on the untouched base and records the mobile test count; existing Today, Profile, routes, TopChrome and camera-live tests must stay green throughout (they characterise the shell this slice extends). New suites: `PactProfileScreen.test.tsx` (loading, error, offline, none, two members, null target, waiting partner, stale), `SettingsScreen.test.tsx` (loading, load error, offline, saved live region, save error with Retry, sign-out, policy rows disabled and enabled, the WP9/WP7 negative control), `policy-links.test.ts`. Edited suites: `features/pact/routes.test.tsx` and `features/auth/routes.test.tsx` (guards), `CameraLivePill.routes.test.tsx` (enumeration), `rules.test.ts` (digit check), possibly `TopChrome.test.tsx` (provider only). Negative controls in Step 5.2. All fixtures are synthetic from `lib/testing/fixtures.ts`; no test calls a network endpoint.

Why it was not caught: N/A - new screens, no defect

## Falsifiable Verification

- `/pact` exists only with a pact. Fails when: the new `features/pact/routes.test.tsx` case shows the pact profile title, or a pathname of `/pact`, for a signed-in user whose `listPacts` returns `[]`
- `/settings` exists only signed in. Fails when: `features/auth/routes.test.tsx` renders `da.settings.title` while signed out
- Settings renders no export, delete-account or push control. Fails when: the WP9/WP7 case in `SettingsScreen.test.tsx` finds a text or label matching `/export|eksport|delete|slet|push|notifikation|notification/i`, or Step 5.2 (a) passes instead of failing
- A null weekly target or date never renders blank or as a literal. Fails when: the null-target case finds no "Not set" or finds `undefined`, `null` or `NaN` in the tree
- The saved confirmation is not a Modal. Fails when: `components/modal-guard.test.ts` reports `features/settings/SettingsScreen.tsx`, or the saved case finds no `accessibilityLiveRegion="polite"` on `settings-saved`
- The camera-live route test covers both routes. Fails when: `CameraLivePill.routes.test.tsx` enumeration lacks `/pact` or `/settings`
- New copy holds no digit and both catalogues match. Fails when: `rules.test.ts` lists a string from `pactProfile` or `settings`, or `catalogues.test.ts` reports a one-sided key
- The slice stays inside its ownership. Fails when: `git status --short -- services infra apps/web packages` prints a line

## Bug Class and Guard

N/A - new screens, not a bug fix; the guards this plan adds (digit check widened, WP9/WP7 negative control, route enumeration) are listed under Testing.

## Risks

- `AccountBar` now calls `useCurrentPact`, and `TopChrome.test.tsx` may render it without a `QueryClientProvider` — Mitigation: Step 3.2 wraps that test only if it fails; in the app, `TopChrome` already sits inside `QueryClientProvider` (`app/_layout.tsx`)
- An `AccountBar` query for pacts while signed in duplicates the layout's — Mitigation: same query key via `useCurrentPact`, so TanStack Query dedupes; no second request
- `PactResponse.status` is an untyped string in the contract — Mitigation: the five values come from the DB constraint (`0003_pacts.py:54-55`); an unknown string shows `pactProfile.status.unknown`, and `PactProfileScreen.test.tsx` renders all five plus one unknown
- The `session.ts` `Outcome` may not distinguish network failures — Mitigation: Step 2.5 reads `session.ts:70-78`; if no network kind exists, the offline line for Settings is dropped, the generic load error stays, and the changes log records it (a minor deviation, not a stop)
- Policy rows link to pages that do not exist yet — Mitigation: disabled with "Not published yet" until a link domain is configured; the domain is unset by default (W5 decision 7)
- LF/CRLF: the worktree is LF — Mitigation: no test parses source text with a raw `\n` split; `modal-guard.test.ts` is unchanged

## Open Decisions (resolve before implementing)

All resolved by assumption (unattended; research recommendations taken). Recorded here for the plan gate:

- Policy links have no published target — Recommended and assumed: rows built from `extra.linkDomain` (`/privacy`, `/terms`, `/en/...`), disabled with "Not published yet" while unset (research Open Decision 1 (a)). Impact if deferred: the rows could not be wired at all; the web slice and the domain stay David's
- Streak on `/pact` — Recommended and assumed: the W5 placeholder (`PactBand` `building`, 0 weeks, active only); the task's premise that the API returns a streak is false per `openapi.json` (research Open Decision 2). Impact if deferred: none; the server's `streak_state` replaces it later
- Navigation entry — Recommended and assumed: `AccountBar` links (research Open Decision 3). Impact if deferred: none
- Settings scope — Recommended and assumed: language, profile link, policies, sign-out; no duplicate name/timezone form (research Open Decision 4). Impact if deferred: none
- Saved "toast" — Recommended and assumed: inline live-region text (research Open Decision 5; modal guard). Impact if deferred: none
- "TanStack Query" for Settings — Recommended and assumed: the pact profile uses TanStack Query (`useCurrentPact`); Settings reads `me` through the session store, which already wraps the typed `lib/api/me` client and drives the i18n language; moving `me` into the query cache would split its source (W4 decisions). This deviates from the task's wording for Settings only and is recorded as W6 decision 9. Impact if deferred: none

## Out of Scope

- Export my data and delete account (AC-9.2) — Reason: WP9; no endpoint exists; the task forbids them
- Push and quiet-hours settings (AC-7.3), `me.devices` — Reason: WP7; no push API call allowed
- Pact leave, pause, renew controls on `/pact` — Reason: the task asks for a read-only profile; section 5 specifies no states for them
- A served streak (`streak_state`) — Reason: needs a `services/` change; services is not this slice's
- A tab bar wired to expo-router — Reason: a later slice's (`components/TabBar.tsx:1-3`)
- Publishing the policy pages and the link domain — Reason: `apps/web` and hosting are not this slice's; David's before launch
- Any `services/`, `infra/`, `apps/web`, `packages/` edit, any cloud, git remote or `eas` command — Reason: D6 bounds and file ownership
