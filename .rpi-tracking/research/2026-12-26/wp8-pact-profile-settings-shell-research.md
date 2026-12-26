<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp3-planning-api | agent: research:wp8-pact-profile-settings-shell -->
# Research: Pact profile (21) and Settings (22) shell

**Commit:** 4f58fa1d8fae41fc7ed193d622f2bbcd90d45a3a
**Branch:** run/wp8-pact-profile-settings-shell
**Repo:** wp8-pact-profile-settings-shell (worktree of cotraining)
**Date:** 2026-12-26

W6 slice of the CoTraining build (decisions cotraining-D6, cotraining-D8): screens 21 (`/pact`) and 22 (`/settings`) in `apps/mobile` as a shell on the landed identity and pact APIs. No export, no delete-account, no push controls. Research was done in one context (no Agent tool). Read: the repo's CLAUDE.md, AGENTS.md, apps/mobile/AGENTS.md, docs/DECISIONS.md (W4 and W5 sections), and the platform's UX-SPEC sections 3 and 5. `services/api/AGENTS.md` was not needed: nothing in `services/` changes.

## Scope and Success Criteria

- Scope in: `apps/mobile` (`features/pact` profile screen, `features/settings`, `app/` routes `pact/index.tsx` and `settings.tsx`, `lib/i18n` da and en, the navigation entry), tests, and a `W6 decisions (slice wp8-pact-profile-settings-shell, 2026-12-26)` section in `docs/DECISIONS.md`. Out: `services/`, `infra/`, `apps/web`, export, delete account, any push control or push API call, camera, realtime, `eas`.
- Assumptions: (1) nobody can be asked, so each open decision below carries a recommendation the plan takes; (2) the repo has no `scripts/already-shipped.mjs` of its own, so the platform's was run with `--repo`; (3) "the streak from what the pact API already returns" cannot be literal: the API returns no streak (see Evidence).
- Success criteria for this research:
  - the planner can build both screens without re-investigating the API shape, the guards, the navigation entry or the test hooks;
  - the selected approach is supported by cited evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp8-pact-profile-settings-shell --term PactProfile --term SettingsScreen --term pact-profile-settings --repo <worktree>` exit 0, 0 hits across commits, pickaxe, branches, files and 3 worktrees. No `app/pact/index.tsx` or `app/settings.tsx` exists (`apps/mobile/app` holds `+native-intent.ts`, `_layout.tsx`, `index.tsx`, `invite`, `pact/terms.tsx`, `profile.tsx`, `welcome`).
- Task kind: new - STAGE-INPUT `taskKind`.
- Premise: N/A - new screens; no existing behaviour is claimed. (The one premise in the task text, that the pact API returns a streak, is checked under Evidence and is false. It is handled as a recorded decision, not a block, because the task itself says "from what the API already returns".)

## Research Questions

1. What do the pact and identity APIs return that screens 21 and 22 can show, and what do they not? Answered under Evidence, Codebase.
2. How are routes guarded, and which guard do `/pact` and `/settings` take? Answered: `_layout.tsx` guard groups.
3. How does the shell reach a new screen? Answered: `AccountBar`.
4. Which data, state and save patterns to mirror? Answered: Today and Profile.
5. What does UX-SPEC require for 21 and 22 states? Answered.
6. Which tests keep covering the new routes (modal guard, camera-live route test, i18n parity)? Answered.
7. Where do the policy-page links point? Nowhere published yet: Open Decision 1.

## Selected Approach

Two feature screens on the existing patterns: `PactProfileScreen` (route `/pact`) reading `useCurrentPact`, and `SettingsScreen` (route `/settings`) reading and saving the profile through the session store; both reached from `AccountBar`.

**Rationale:** every needed datum is already served: members, per-member `weekly_target`, `length_weeks`, status, dates and `forfeit_text` (`packages/contracts/openapi.json` PactResponse and MemberResponse), and the profile's `locale` is patchable (`MePatch`). Today already shows the fetch, skeleton, error and stale pattern (`apps/mobile/features/today/TodayScreen.tsx:41-107`) and the profile already shows the save, saved and error pattern (`apps/mobile/features/profile/ProfileScreen.tsx:20-48,98-102`). Reusing both keeps the slice inside `apps/mobile` with no API or contract change.

**Pattern reference:** `features/today/TodayScreen.tsx:41-107` (pact states, Cast, PactBand, `ScreenHeader underChrome`); `features/profile/ProfileScreen.tsx:20-60` (`updateProfile`, language chips, message keys); `app/profile.tsx` (route files only re-export).

**Implementation impact (preview, not a plan):**

- `app/pact/index.tsx`, `app/settings.tsx`: re-exports.
- `app/_layout.tsx`: `pact/index` joins the `signedIn && hasPact` group beside `pact/terms`; `settings` joins the `signedIn` group beside `profile`.
- `features/pact/PactProfileScreen.tsx` (+ test): Cast, PactBand (placeholder, see Open Decision 2), both members' weekly target ("Not set" when null), length, status, dates, forfeit text. States: loading (Skeleton `people`), error with nothing cached (Retry), stale over cache ("Couldn't refresh. Retry." plus last-updated, as Today), offline (ApiError `network`), partial (profile unread or partner absent: "Waiting for ...", never blank).
- `features/settings/SettingsScreen.tsx` (+ test): language chips saving `locale` via `updateProfile`, sign-out, policy links, "Couldn't save. Retry." and an inline saved line in a live region (not a Modal), loading and error for the profile read (Retry).
- `features/profile/AccountBar.tsx`: add links to `/settings` and, when a pact exists, `/pact`.
- `lib/i18n/da.ts`, `en.ts`: new keys; parity enforced by `lib/i18n/catalogues.test.ts`.
- `docs/DECISIONS.md`: the W6 section. `apps/mobile/AGENTS.md` layout table gains the two screens (docs ship with code).
- `lib/api/`: no new call is required (pacts via `listPacts`, profile via `getMe` and `updateMe`, both typed). Add one only if the plan wants a single-pact read; rejected below.

## Evidence

### Codebase

- `packages/contracts/openapi.json` (generated, at 4f58fa1): `PactResponse` = id, status, created_by, created_at, timezone, length_weeks, forfeit_text, starts_on, ends_at, activated_at, pause_requested_by, paused_until, renewed_at, renewed_from, members. `MemberResponse` = user_id, display_name, joined_at, signed_at, weekly_target (integer or null), left_at. No streak, `streak_state` or stats field exists in any schema. Paths: auth, invites, me, me/devices, pacts (list, create, get, invites, leave, pause, pause/respond, pause/resume, renew, sign). **The task's premise that a streak is returned is false.** `docs/DECISIONS.md:414` (W5 decision 3) records the settled treatment: an `active` pact shows `PactBand` in `building` with 0 weeks until W6 projections serve `streak_state`; the app never computes a streak. `TodayScreen.tsx:83` does exactly this.
- `MePatch` (openapi.json): `display_name`, `timezone`, `locale` (enum da, en), all optional. `MeResponse` carries `devices`, which Settings must not act on (push is out). No settings endpoint exists beyond `/v1/me`; AC-7.3 quiet hours and AC-9.2 export and delete have no routes (no `/v1/me/export`, no `DELETE /v1/me` in paths), so a disabled entry would point at nothing.
- `apps/mobile/lib/api/pact.ts` `listPacts` returns full pacts; `features/pact/queries.ts` `useCurrentPact` (rank and join-time choice, W5 decision 9) and `sides()` are reused unchanged.
- `apps/mobile/lib/auth/session.ts:70-78,287-298`: `loadMe`, `updateProfile`, `authed`; `authed` does the one refresh. A save returns an `Outcome` with `kind` (`invalid` for a 422), used at `ProfileScreen.tsx:34-40`.
- `apps/mobile/app/_layout.tsx:34-41` guard groups: `signedIn` (index, profile, invite/*) and `signedIn && hasPact` (`pact/terms`). `hasPact` is false while the list loads, so a cold start at `/pact` lands on Today, as `/pact/terms` does. `/settings` is an account control like `/profile` (W5 decision 6): `signedIn` only.
- Navigation: there is no tab navigator; `TabBar` is data-driven and not wired to expo-router (`components/TabBar.tsx:1-3`, used only in `components/nav.test.tsx`). The only persistent entry is `features/profile/AccountBar.tsx:12-23`, mounted by `TopChrome` (`features/auth/TopChrome.tsx:24`).
- `components/CameraLivePill.routes.test.tsx:100-135` enumerates every route file under `app/` and renders each through the real layout, so `app/pact/index.tsx` and `app/settings.tsx` are covered with no edit; its list test (`:158-162`) only uses `arrayContaining`, so added routes do not break it. `components/modal-guard.test.ts` scans all of `apps/mobile` for `Modal` imports and modal presentations: the saved "toast" must be inline text, not a Modal or sheet.
- `lib/i18n/catalogues.test.ts:17-35` fails on a key in one catalogue only or an empty leaf; `en` is typed `typeof da`.
- Reusable keys: `loading`, `retry` (`lib/i18n/en.ts:122-123`), `today.refreshError`, `today.lastUpdated`, `cast.you`, `today.partner`, `profile.error.save`, `profile.saved`, `profile.signOut`, `home.language.*` (kept by W5 decision 11).
- No offline library: no NetInfo or `onlineManager` in `features` or `lib`. Offline is the `ApiError` kind `network` (`lib/api/pact.ts` `pactErrorKind`; tests at `features/pact/InviteEntryScreen.test.tsx:146`, `PactTermsScreen.test.tsx:132`).
- Policy links: `docs/legal/*.md` are DRAFT and "not published" (`docs/DECISIONS.md:230`); `apps/web/app` holds only the landing and invite pages. The only configured public host is `extra.linkDomain` from `COTRAINING_LINK_DOMAIN` (`lib/pact/invite-link.ts:43-52`, W5 decision 7), unset by default. `app.config.ts` is in `apps/mobile`, so a config key would be inside this slice's ownership.
- `scripts/check.mjs` (CLAUDE.md Commands) runs mobile lint (zero warnings), typecheck and jest; this fresh worktree needs `npm ci` and `uv sync --project services/api` first.

### UX-SPEC (platform `delivery/cotraining/design/UX-SPEC.md`)

- Section 3: row 21 `/pact` (AC: Brief, spec only) and row 22 `/settings` (AC-7.3, AC-9.2, spec only).
- Section 5 has no row for 21. Row 22: empty n/a, loading n/a, error "Couldn't save. Retry.", success "saved toast", other "export in progress ...; delete account: a destructive confirmation" (WP9: shown as nothing in this slice, per the task). The preamble: every data-bound surface considers empty, partial, conflict, stale, slow and unavailable; a missing value shows its words ("Not set", "Waiting for Mette"), never blank; nothing renders null, undefined or NaN.
- AC-7.3 (quiet hours, non-switchable pushes) concerns push settings: out of scope. Nothing in the spec requires a disabled export or delete entry now.

### Conventions Observed

- Route files only re-export; screens and tests live in `features/` (`apps/mobile/AGENTS.md` Conventions; `app/profile.tsx`).
- A screen inside the root layout passes `underChrome` to `ScreenHeader` (W5 decision 2; `TodayScreen.tsx:38,56`).
- Bearer calls only through `useSession` `authed`; no token handling in features (`features/pact/queries.ts:70-76`).
- No raw colour, size or URL in components: tokens, `components/metrics.ts`, `lib/api/config.ts`.
- A number in pact copy comes from `features/pact/rules.ts` by interpolation, never a literal (W5 decision 4; `rules.test.ts` fails on a digit in invite, terms and Today copy). The pact profile shows `length_weeks` and `weekly_target` from data; copy holds no digit.
- Synthetic fixtures with `opaque()` for credential-shaped values (`lib/testing/fixtures.ts`: `me`, `member`, `pact`, `twoMembers`).
- Route tests through `expo-router/testing-library` `renderRouter` with the real layout (`features/pact/routes.test.tsx:1-60`).

## Alternatives Evaluated

### Alternative A: fold both screens into `/profile`

- Summary: add pact and settings sections to the existing profile screen.
- Pros: no new routes.
- Cons: UX-SPEC section 3 lists `/pact` and `/settings` as separate screens; the pact section would be reachable with no pact, against AC-8.5 and the `hasPact` guard pattern.
- Rejected because: the task names the routes, and `features/pact/routes.test.tsx` shows the route-level guard is the established AC-8.5 control.

### Alternative B: wire `TabBar` into expo-router Tabs now

- Summary: make Today, Pact and Settings tabs.
- Pros: matches the component's purpose.
- Cons: restructures the root layout and every route test; `TabBar.tsx:1-3` says the tab list and routes are fixed by a later slice; the pill and `TopChrome` clearance would be laid out again.
- Rejected because: "navigation from the existing shell" means the shell as it is: `AccountBar`.

### Alternative C: a disabled "Export my data" and "Delete account" in Settings

- Summary: placeholders for WP9.
- Pros: previews the final screen.
- Cons: UX-SPEC requires neither now; their endpoints do not exist; the task's negative control fails a test if either renders.
- Rejected because: the task says show nothing unless UX-SPEC requires it, and it does not.

### Alternative D: a typed `getPact` and a per-pact query

- Summary: read `GET /v1/pacts/{id}` for the profile.
- Cons: the list already carries full pacts; a second cache entry could disagree with the guard's list (W5 decision 9).
- Rejected because: `useCurrentPact` stays the single source.

## Open Decisions for the User

1. **Policy links have no published target.** Options: (a) rows for the privacy policy and terms of use that open `https://<COTRAINING_LINK_DOMAIN host>/privacy` and `/terms` (`/en/...` in English) and are disabled with "Not published yet" while the domain is unset; (b) hide the rows until a domain exists; (c) a separate `COTRAINING_POLICY_BASE_URL`. Recommendation: (a), the paths recorded in the W6 decisions as the contract for a later web slice (`apps/web` is not ours). The pages, the domain and counsel's review (`docs/legal/`) are David's before launch.
2. **Streak on `/pact`.** The API serves none. Recommendation: the Today placeholder (`PactBand` in `building`, 0 weeks, only for an `active` pact), recorded as "until the server serves `streak_state`"; the app computes nothing.
3. **Navigation entry.** Recommendation: extend `AccountBar` with Settings and, with a pact, Pact; a tab bar is a later slice's.
4. **Settings scope.** Recommendation: language only (the one setting `MePatch` offers beyond name and timezone, which stay on `/profile`), plus a link to `/profile`, sign-out and the policy rows; no duplicate form.
5. **Saved toast** is inline text in a live region, never a Modal (modal guard). Recommendation as stated.

## Potential Next Research

- Pact leave, pause and renew controls on `/pact` — Reason: the API has them (openapi.json paths) but the task asks for a read-only profile and section 5 specifies no states for them. Reference: SPEC AC-2.4, AC-2.5.
- A streak and `streak_state` served by the API — Reason: removes the placeholder. Reference: W5 decision 3, SPEC AC-6.7.
- Export, delete and push settings with WP9 and WP7 — Reason: AC-9.2, AC-7.3. Reference: UX-SPEC section 5 row 22.
- Published policy pages and link domain — Reason: Open Decision 1. Reference: `docs/legal/README.md`, W5 decision 7.
