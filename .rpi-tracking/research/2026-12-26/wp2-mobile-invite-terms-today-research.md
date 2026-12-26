<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp7-outbox-pushsender | agent: research:wp2-mobile-invite-terms-today -->
# Research: Mobile invite flow, pact terms and Today (screens 3, 4, 5)

**Commit:** 2a8fe8e87147f8764f4bb9d4341419688219e107
**Branch:** run/wp2-mobile-invite-terms-today
**Repo:** cotraining (worktree C:/dev/af-wt/wp2-mobile-invite-terms-today; external repository, rules from its CLAUDE.md and AGENTS.md, check command `node scripts/check.mjs`)
**Date:** 2026-12-26

W5 slice of CoTraining BUILD (pipeline `cotraining`, decisions cotraining-D6 and cotraining-D8). It builds the mobile half of WP2 and the pact-facing part of WP8: screen 3 (create a pact and share its code, or enter or open a code and see the preview), screen 4 (the pact terms and signing) and screen 5 (Today), wired to the landed pact API through typed `lib/api` calls and TanStack Query, with the deep links `cotraining://i/{code}` and `/i/{code}`. With no pact, Today offers only the invite path (AC-8.5). Citations are at the commit above; the platform spec files are under `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/` (read only).

## Scope and Success Criteria

- Scope in: `apps/mobile` routes, `features/pact`, `features/today`, `lib/api/pact.ts` (and `invites` calls), a pending-invite holder, `+native-intent.ts`, da and en catalogues, `app.config.ts` only for a configured associated domain, tests, `apps/mobile/AGENTS.md` (docs ship with code), and a `W5 decisions (slice wp2-mobile-invite-terms-today, 2026-12-26)` section in `docs/DECISIONS.md`.
- Scope out: `services/`, `infra/`, `apps/web` (the `/i/{code}` web page is `wp0-web-invite-links`), pause, leave and renew UI (AC-2.4, AC-2.5 screens are not in the three screens; the API has them), plan week, camera, push, realtime, any `eas` command.
- Assumptions (nobody could be asked):
  - The route names follow UX-SPEC section 3: `/invite/[code]` (screen 3), `/pact/terms` (screen 4), `/` (screen 5), plus an entry route `/invite` for create and enter, because screen 3's route is a code route and "create a pact" has no code.
  - Strings that need numbers (snaps 2 or 3, 90 days, weekly target 1 to 6) are app constants mirroring `cotraining.settings`, because the contract carries no settings (see Open Decisions 3).
  - "Has a pact" means a pact in `pending`, `active`, `paused` or `completed` from `GET /v1/pacts`; `ended` counts as no pact (the partner left, `docs/DECISIONS.md` W4 pact-api decision 10).
- Success criteria for this research:
  - The planner can begin without re-investigating the API surface, the session's token path, the routing guards, or the deep-link route.
  - The selected approach is supported by cited evidence; the three decisions only David can make are listed.

### Start Gates

- Already shipped: NO - ran `node scripts/already-shipped.mjs --slug wp2-mobile-invite-terms-today --repo C:/dev/cotraining --term InviteScreen --term wp2-mobile-invite --term "cotraining://i"` from the platform: exit 1, one hit, source `branch`: the slice's own branch `run/wp2-mobile-invite-terms-today`, which is merged into HEAD because it was cut from main at 2a8fe8e (`git rev-parse HEAD` equals the branch tip). No commit, pickaxe, head-file, worktree-file or tracking hit. Disposition: the slice's own branch, not a same-change hit. A hand check agrees: `apps/mobile/app/` holds only `index`, `profile`, `welcome/*`; there is no `features/pact` or `features/today`.
- Task kind: new - STAGE-INPUT `taskKind` is `new`; nothing like screens 3 to 5 exists (`apps/mobile/app/` and `features/` listings at this commit).
- Premise: N/A - new work, no behaviour to confirm. The claims the task makes about landed pieces were checked anyway: the pact routes and the preview exist (`packages/contracts/src/schema.d.ts:167-200,271-335`), the shared components exist (`apps/mobile/components/PactBand.tsx`, `Cast.tsx`, `ScreenHeader.tsx`), and the camera-live pill is mounted in the root layout (`apps/mobile/app/_layout.tsx:60-61`).

## Research Questions

1. What is the API surface for screens 3 to 5, what does each call answer on refusal, and what does the contract not give the app?
2. How does a screen make an authenticated call (token, refresh, 401)?
3. How do routing and the session guards work today, and how do they carry AC-8.5 and a deep link that arrives before sign-in?
4. How does a link reach the app: scheme, universal link, route mapping?
5. Which shared components and tokens apply, and what do the UX-SPEC states require?
6. What must keep passing: the modal guard, the camera-live route test, the catalogue test?

## Selected Approach

**One signed-in pact layer on top of the landed session, three screens, a pending-invite holder and a `+native-intent` mapping.**

1. `lib/api/pact.ts`: typed calls `listPacts`, `createPact`, `getPact`, `issueInvite`, `signPact`, `previewInvite` (no bearer), `acceptInvite`, with response and request types from `@cotraining/contracts`, shape guards like `asMe`, and a `pactErrorKind` helper (404 expired, 429 too many, 409 with its `detail` code, `network`).
2. `lib/auth/session.ts` gains one additive member, `authed<T>(call)`, the existing private wrapper (refresh once, sign out on a second 401) exposed on the state. This is the only way to keep "only `session.ts` touches the token store" true (Open Decision 1).
3. `features/pact/`: `usePacts` and mutation hooks (TanStack Query, keys `['pacts']`), `InviteEntryScreen` (`/invite`: create a pact, show and share the code once, enter or paste a code), `InvitePreviewScreen` (`/invite/[code]`: skeleton, inviter name, reliability, terms, Accept), `PactTermsScreen` (`/pact/terms`: terms, Snaps row, 90-day line, screenshot line, receive-consent text, weekly target 1 to 6, Sign, waiting states), `rules.ts` (the mirrored numbers, each with its source), `parseInviteInput.ts`.
4. `features/today/TodayScreen`: no pact renders only the invite path; a pact renders `Cast`, `PactBand`, the one primary key that is owed (Sign terms, Share invite, or none), and the stale and error states. `app/index.tsx` re-exports it.
5. Guards in `app/_layout.tsx`: a `hasPact` flag (from the pacts query) gates `pact/terms`; `invite/index`, `invite/[code]` and `profile` stay available to a signed-in user. Today itself is always reachable and decides by data.
6. Deep links: `app/+native-intent.ts` exports `redirectSystemPath`, mapping `/i/{code}` (and `cotraining://i/{code}`) to `/invite/{code}` and storing the code in an in-memory holder (`lib/pact/pending-invite.ts`, never persisted, cleared on sign-out). A small effect in the layout navigates to `/invite/{code}` once the session is `signed-in`, because `Stack.Protected` drops the initial URL while the session is loading or signed out.
7. `app.config.ts`: `scheme` already holds `cotraining` (`app.config.ts:128`); add `ios.associatedDomains: ['applinks:<domain>']` only when a new env variable `COTRAINING_LINK_DOMAIN` is set (no domain in any file), and document it in `AGENTS.md`.

**Rationale:** Every piece mirrors a landed pattern: `me.ts` and `http.ts` for typed calls, `session.ts` for the token path, `Stack.Protected` plus `routes.test.tsx` for guards, `pending` in `session.ts:41,114` for an in-memory-only credential. The invite preview is public (`services/api/cotraining/http/invites.py:51-56`) but the app shows it signed in, as the task says "signed in or after sign-in", so the holder keeps a code across the sign-in and age screens. Building on the session avoids a second token path (rule in `apps/mobile/AGENTS.md` Boundaries).

**Pattern reference:** `apps/mobile/lib/api/me.ts:196-255` (typed call, shape guard), `apps/mobile/lib/auth/session.ts:136-148` (the `authed` wrapper), `apps/mobile/app/_layout.tsx:40-52` (guarded stack), `apps/mobile/features/auth/routes.test.tsx:1-80` (route guard test as negative control).

**Implementation impact (preview, not a plan):**

- New: `lib/api/pact.ts` and test, `lib/pact/pending-invite.ts` and test, `features/pact/*` and `features/today/*` with tests, `app/invite/index.tsx`, `app/invite/[code].tsx`, `app/pact/terms.tsx`, `app/+native-intent.ts` (each route re-exports a screen, `apps/mobile/AGENTS.md` Conventions).
- Changed: `app/index.tsx` (re-export Today), `app/_layout.tsx` (routes, `hasPact` guard, pending-invite effect), `lib/auth/session.ts` (`authed` exposed) and `session.test.ts`, `lib/i18n/da.ts` and `en.ts` (new groups `invite`, `pactTerms`, `today`), `components/CameraLivePill.routes.test.tsx` (mock the pact api so the new routes seed; the route list itself is read from the file system), `app.config.ts` and `app.config.test.ts` (associated domain), `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`.
- Untouched on purpose: `features/home/HomeScreen.tsx` and its test stay in place, unrouted (Open Decision 4).

## Evidence

### Codebase

- `packages/contracts/src/schema.d.ts:167-200` - `GET /v1/invites/{code}` public preview (`previewInvite`; responses 200, 404, 422, 429, 503 at lines 1094-1145), `POST /v1/invites/{code}/accept` (`acceptInvite`, returns `PactResponse`).
- `packages/contracts/src/schema.d.ts:271-335,435-448` - `GET/POST /v1/pacts`, `GET /v1/pacts/{id}`, `POST /v1/pacts/{id}/invites` (201), `POST /v1/pacts/{id}/sign`.
- `packages/contracts/src/schema.d.ts:537-560,635-710` - `InvitePreviewResponse {inviter_display_name|null, reliability:number, terms {length_weeks, forfeit_text|null}}`; `InviteResponse {code, expires_at}` "shown once"; `PactCreate {forfeit_text?, length_weeks=4}`; `PactResponse` with `status: string`, `members[] {display_name|null, signed_at|null, weekly_target|null, left_at|null, user_id}`, `paused_until`, `starts_on`; `PactSign {weekly_target}`. There is no streak, no `streak_state`, no today, no settings, no consent-text-version field anywhere in the contract (`grep -i "streak\|today"` on the schema: no match).
- `services/api/cotraining/http/invites.py:22-48,51-70` - an unknown, expired, used or own code, or a full or non-pending pact, all answer one 404; the preview can answer 429 (too many previews). `docs/DECISIONS.md:337` (W4 pact-api decision 4) gives the same and that the code is single use and returned once.
- `docs/DECISIONS.md:339,341` (W4 pact-api decisions 6 and 7) - 409 `detail` codes: `illegal_transition`, `terminal_state`, `already_signed`, `awaiting_partner`, `partner_left`, `pact_full`, `already_renewed`, others; sign on a pending pact with fewer than two members is `awaiting_partner`. `docs/DECISIONS.md:343-344` - `GET /pacts` lists current memberships only; an ended pact is still readable by the partner.
- `services/api/cotraining/domain/pact.py:41-46` - statuses `pending`, `active`, `paused`, `completed`, `ended`.
- `services/api/cotraining/settings.py:54-56,65,69-70,110,136-140` - `weekly_target_range` 1 to 6, `media_retention_days` 90, `snaps_per_session_min` 2 and `_max` 3, `reliability_scale` 100, `pact_length_weeks_range` 1 to 12, `invite_days` 14, `forfeit_text_max_chars` 200. The app has no way to read these.
- `apps/mobile/lib/api/http.ts:5-54,60-95,109-118` - `ApiError` kinds (`network`, `unauthorized`, `not-found`, `invalid`, `unavailable`, `http`, `shape`); a 429 and a 409 arrive as `http` with `status` set, `detail` is not kept; `withAuth` refreshes once. `409` and `429` need `status`, and the 409 code needs the body: `errorFor` drops `detail` for non-422 (`http.ts:43-54`). Plan must either read `err.status` and keep the 409 code out of copy (one "Couldn't save your signature. Retry." text), or extend `ApiError` additively; recommended: map by `status` only, no `http.ts` change.
- `apps/mobile/lib/auth/session.ts:136-148` - `authed` wraps `withAuth` and signs the user out on a second 401; it is a closure local to `createSessionStore` and not in `SessionState` (`session.ts:56-71`). Nothing outside the store can make a bearer call. `session.ts:41,114-118` - `pending` is memory only, the rule the invite holder copies.
- `apps/mobile/app/_layout.tsx:16,21-53` - one module-level `QueryClient`; `Stack.Protected` guards: signed-in routes `index`, `profile`; signed-out `welcome/index`; `welcome/age` on `age-needed`. `status === 'loading'` counts as signed out (`_layout.tsx:32`), so a link opened at a cold start meets the welcome route first; `Stack.Protected` removes a guarded screen and the initial URL does not return by itself (the pending-code effect in the approach covers this; a test with `renderRouter` shows it).
- `apps/mobile/app/_layout.tsx:60-61` and `apps/mobile/AGENTS.md` Conventions - the pill is mounted only in the root layout and takes no props; a new screen must not mount it.
- `apps/mobile/components/CameraLivePill.routes.test.tsx:94-111,119-139` - the route list is read from the file system, each route is seeded signed in by default, and it renders the route through the real root layout. It mocks `lib/api/me` and `health` only (`:36-45`); a new Today at `/` and `/invite`, `/pact/terms` would call the pact api unmocked, so the plan adds a `jest.mock('../lib/api/pact')` there. `[code]` becomes `synthetic-1` (`:97`). Files starting with `+` are skipped (`:90`), so `+native-intent.ts` is not a route.
- `apps/mobile/components/modal-guard.test.ts:1-30` - scans every source file for `Modal` imports and modal presentations; the new screens need neither (the terms screen is a plain stack screen, the share sheet is `Share` from react-native, which is not `Modal`).
- `apps/mobile/components/PactBand.tsx:15-60,85-107` - `PactBand` and `StreakChip` take `{state, weeks, hoursLeft?}`; the state is the server's `streak_state`; `Cast` takes `{you:{name}, partner:{name}}` (`Cast.tsx:12-16`); `ScreenHeader` takes `{title, onBack?, trailing?}` and reserves the pill clearance (`ScreenHeader.tsx:27-50`). `apps/mobile/AGENTS.md` notes `TopChrome` and `ScreenHeader` both take the top inset and "the first slice that adopts it settles which one owns it" (`docs/DECISIONS.md` W4 round 2 decision 15): this slice adopts `ScreenHeader`, so it settles it (plan item: confirm the double inset in a test).
- `apps/mobile/app.config.ts:128` - `scheme: 'cotraining'` is already set (plus Google's reversed scheme); no `associatedDomains` exists (`grep associatedDomains` over `apps` and `docs`: none). `apps/web/public/` holds only `staticwebapp.config.json` in this worktree and no AASA file, and `apps/web/AGENTS.md:5` says the association files exist; neither carries a domain, so the domain must come from the environment.
- `/c/dev/cotraining/node_modules/expo-router/build/types.d.ts:20,43` - `+native-intent` exports `redirectSystemPath({path, initial})`; the installed router supports it (checked in the main checkout's `node_modules`; this worktree has none until `npm ci`).
- `apps/mobile/lib/i18n/da.ts:1-121` and `catalogues.test.ts` - `en` is typed `typeof da`; a test compares key sets; plurals use `_one` and `_other` (`da.ts:33-36`); the `pact.state.*` words already exist.
- `apps/web/app/(da)/i/[code]/page.tsx:1-60` - the web `/i/{code}` is a static placeholder that "fills in" later (`wp0-web-invite-links`); not this slice.
- Platform spec: `SPEC.md:135-139` (AC-2.1 to AC-2.3: link end to end, preview fields, active only after both sign, the signing screen states in plain words that each partner receives automatic camera snaps, targets 1 to 6 may differ, default 4 weeks); `SPEC.md:212` (AC-8.5); `UX-SPEC.md:84-110` (routes, screen inventory), `:133-141` (states for screens 3, 4, 5: invalid code text, skeleton, retry, conflict shows the expired text and never who used it; terms show a "Snaps" row, the 90-day line and the screenshot line; Today no pact is the invite flow only, stale cache with "Couldn't refresh. Retry."); `UX-SPEC.md:166-170` (partner receive-consent, T8 [C4]); `UX-SPEC.md:211-222` (copy rules: sentence case, Retry not Try again, banned words, numbers from config); `BRIEF.md:365` (screenshots cannot be prevented; "the pact terms screen says so"); `UX-SPEC.md:196` (the screenshot wording "Mette can screenshot a snap. Only share what you'd be fine with her keeping.").
- Decision text that hands this slice work: `docs/DECISIONS.md:343` (W4 pact-api decision 13): "the signing screen's consent text are W5's".

### External

- None used. The installed expo-router version's `+native-intent` support was read from the installed package, not documentation (verified 2026-12-26).

### Conventions Observed

- Route files only re-export screens; screens and tests live in `features/` - `apps/mobile/AGENTS.md` Conventions; `app/index.tsx:1-2`.
- Typed calls take `(baseUrl, bearer, ..., fetchImpl?)`, shape-guard the body, and use types from the contracts package - `lib/api/me.ts:200-255`.
- Every screen string in both catalogues, via `t()`; no raw colour or size, no URL in a component - `AGENTS.md` Conventions; `HomeScreen.tsx`.
- Guards through `Stack.Protected` with a negative-control test - `features/auth/routes.test.tsx:1-80`.
- Synthetic fixtures built from `lib/testing/fixtures.ts` (`me()`, `opaque()`, `response()`); a credential-shaped literal is built by `opaque()` because of the secret scan's `generic-assignment` rule (`fixtures.ts:1-20`). An invite code in a test is a credential-shaped value: build it with `opaque('invite')`.
- Data states: the `HomeScreen` query pattern (`isPending` spinner, `isError` alert with a Retry button, `refetch`) - `HomeScreen.tsx:89-120`; UX-SPEC section 5 asks for skeletons, which the plan builds from tokens.
- Round-trip rule: the `@cotraining/contracts` client is generated; never hand-write a request or response type - `apps/mobile/AGENTS.md`.

## Alternatives Evaluated

### Alternative A: Public preview signed out (no pending-invite holder)

- Summary: allow `/invite/[code]` in the signed-out guard, since the preview needs no token; Accept sends the user to sign in.
- Pros: no holder; the preview shows before sign-in.
- Cons: AC-8.5 and UX flow 2.3 put the invite after sign-in and age (`UX-SPEC.md:73-82`); a signed-out screen reaches the API without a session, and sign-in then needs a return route, which `Stack.Protected` does not keep (`_layout.tsx:32`). It still needs a holder for the code across sign-in.
- Rejected because: it needs the holder anyway and adds a signed-out route to the surface; the holder-only path is smaller.

### Alternative B: A second token path in `lib/api`

- Summary: pact calls read the token store themselves.
- Pros: no `session.ts` change.
- Cons: breaks "only `lib/auth/session.ts` touches the token store" and forks the single-flight refresh (`session.ts:6-9`), which the API punishes by revoking the family.
- Rejected because: the refresh race is a real defect class (W4 sign-in decision 3).

### Alternative C: `app/i/[code].tsx` redirect route instead of `+native-intent`

- Summary: a route file at `/i/[code]` redirects to `/invite/[code]`.
- Pros: visible to the route test; no new file kind.
- Cons: a guarded route would drop the code while signed out; the redirect cannot store the code before the guard decides; an extra route to guard.
- Rejected because: `+native-intent` runs before navigation and is the router's documented hook for this (`types.d.ts:20`). Kept as the fallback if `redirectSystemPath` does not fire for the custom scheme on a device (see Potential Next Research).

### Alternative D: Hide Today's data client-side only (a flag), no `hasPact` guard

- Summary: Today renders the invite path for no pact; no `Stack.Protected` on `pact/terms`.
- Rejected because: `/pact/terms` would be reachable by URL with no pact (AC-8.5 "the only reachable content") and the negative control would only test one screen. The guard makes the rule structural.

## Open Decisions for the User

1. **Expose `authed` on the session (`lib/auth/session.ts`, additive).** Options: (a) add `authed<T>(call)` to `SessionState` and test it in `session.test.ts`; (b) a second token path (rejected above). Recommendation: (a). The task's file list does not name `lib/auth/`, but the slice cannot make a bearer call without it. Plan assumes (a), an additive change of about 5 lines, and records it in the W5 decisions.
2. **What Today shows for the streak, since the API has no `streak_state`.** The contract has no streak or today projection (W6 owns weeks and streaks, `docs/DECISIONS.md:343`). Options: (a) show `PactBand` in state `building` with 0 weeks once the pact is `active`, and no band while `pending`; (b) no band until the API supplies it, which drops the shared component the task asked for; (c) compute weeks on the device (rejected: the state must come from the server, `PactBand.tsx:1-6`). Recommendation: (a), labelled in the decisions as a placeholder until W6.
3. **The numbers in the terms copy** (Snaps 2 or 3, kept 90 days, targets 1 to 6, default length 4) are constants in `features/pact/rules.ts`, each with its source, and a test reads `services/api/cotraining/settings.py` as text and fails when a default drifts (the pattern of `modal-guard.test.ts` and `google-library.test.ts`, which pin source text). Options: that, or literals in the catalogues (UX-SPEC 11 forbids numbers as constants in copy). Recommendation: the mirrored constants with the drift test.
4. **What happens to the W1a home screen (health check, language switch).** Today replaces it at `/`. The language switch lives on the profile; the health line goes away from the home route. Options: keep `HomeScreen.tsx` unrouted and its test green (recommended, nothing deleted); delete it in a later slice that owns `features/home`.
5. **Consent text version.** UX-SPEC says each signature "records the text version" (`UX-SPEC.md:170`), but `PactSign` carries only `weekly_target` (`schema.d.ts:690-696`) and `services/` is out of this slice. The app keeps a `CONSENT_TEXT_VERSION` constant and does not send it. This needs David or an API slice before the pact can be called AC-2.3-complete on the server. Recommendation: record it as left over in the W5 decisions and cut a small `services/api` follow-up.
6. **Profile reachable with no pact.** AC-8.5 says the only reachable content is the invite flow; sign-out is on `/profile` and the account link (`AccountBar`) sits above every screen. Recommendation: keep `/profile` reachable (it is an account control, not content, and a user must be able to sign out); David may rule otherwise.
7. **Associated domain.** The domain is not in any file; `COTRAINING_LINK_DOMAIN` (unset means no `associatedDomains`) is proposed. The AASA file and the hosted domain are David's; the universal link cannot be device-checked in this slice (no `eas`).

## Potential Next Research

- Device check of `cotraining://i/{code}` and the universal link on a development build - Reason: `redirectSystemPath` for a custom scheme and the AASA file only prove out on a device. Reference: `types.d.ts:20`, `apps/web/AGENTS.md:5`.
- Streak and week projection on Today - Reason: Open Decision 2; W6. Reference: `docs/DECISIONS.md:343`.
- Pause, leave and renew screens - Reason: the API exists (`schema.d.ts:335-435`), AC-2.4 and AC-2.5 need UI; not in the three screens. Reference: `SPEC.md:138-139`.
- Consent text version on the server - Reason: Open Decision 5. Reference: `UX-SPEC.md:170`.
- Offline detection by network state - Reason: no NetInfo package is installed; the offline state here is a `network` `ApiError` on the call, which UX-SPEC section 5 names "unavailable" and "stale" and never as a banner. Reference: `apps/mobile/package.json`, `lib/api/http.ts:80-82`.
