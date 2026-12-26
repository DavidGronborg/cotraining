<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: research:wp1-mobile-signin-profile -->
# Research: wp1-mobile-signin-profile (WP1 mobile: sign-in, profile, token storage, D8 dev sign-in)

**Commit:** e4b5a902b15abd154bab9cff47c7d17daf2fd563
**Branch:** run/wp1-mobile-signin-profile
**Repo:** cotraining (worktree C:/dev/af-wt/wp1-mobile-signin-profile of C:/dev/cotraining)
**Date:** 2026-12-22

W4 slice (WAVE-PLAN change 9, decisions cotraining-D6 and D8): the Expo app gets sign-in (screen 1), the 16+ confirmation and profile (screen 2 and a profile surface), secure token storage, refresh, sign-out, profile read and update, the device-capability report, and a D8 dev sign-in screen behind an app config flag. The identity API (W3, round 3 branch) is on this branch. No `.rpi-tracking` or CLAUDE.md of the platform was edited. The repo's CLAUDE.md exists; its commands are used (`node scripts/check.mjs`).

## Scope and Success Criteria

- Scope in: `apps/mobile` (`features/auth`, `features/profile`, `lib/api`, `lib/auth`, `app/` routes, `app.config.ts` and its test, `eas.json` for the flag only), `docs/RELEASE-IOS.md` (flag), a new `W4 decisions (slice wp1-mobile-signin-profile, 2026-12-22)` section in `docs/DECISIONS.md`, root `package.json` and lockfile only through `npx expo install`. Out: `services/`, `infra/`, camera, push, realtime code, any `eas` command, any secret or id.
- Assumptions (nobody could be asked; each is also under Open Decisions where David may override):
  1. "Screen 2 (profile with 16+ confirmation and timezone)" is read as UX-SPEC screen 2 (age confirmation, `/welcome/age`) plus a post-sign-in profile surface for display name, language and timezone. UX-SPEC has no separate profile screen (UX-SPEC.md:90-91).
  2. The magic link is not built on screen 1 (see Evidence: the spec puts only Apple, Google on screen 1).
  3. The device registration call cannot be made in this slice (see the push-token finding); the capability report is built as a pure, tested function and the call is held back.
  4. Library versions are the `sdk-58` dist-tags (verified by `npm view` today); `npx expo install` picks the actual versions at implement time.
- Success criteria for this research:
  - The planner can start without re-reading the identity API: the request shapes, the 422/401/404/503 behaviour and the nonce contract are cited below.
  - One approach is selected with the conflicts between the task text, the spec and D6 recorded as decisions.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp1-mobile-signin-profile --term SecureStore --term "auth/dev" --term signin-profile --repo <worktree>` exited 0 with 35 hits, all dispositioned: the `auth/dev` hits are the identity API slice's own tracking files (research, plans, review, changes, findings) at HEAD and in the identity-api-r3, identity-hosting and pact-api worktrees: related (the API route this slice calls), not the same change; the `signin-profile` hits are sibling slices' research naming this slice in the wave plan; 5 pickaxe hits were the same API files. `git grep -i -e securestore -e secure-store -e DEV_SIGNIN -- apps` on this branch finds nothing under `apps/`; no branch or worktree other than this one is named for the slice (`git worktree list`).
- Task kind: change - STAGE-INPUT `taskKind`; the app exists as the W1a shell (`apps/mobile/AGENTS.md` Overview) and this extends it.
- Premise: CONFIRMED - the claims the task rests on, each cited: (a) the identity API and generated contracts are present (`packages/contracts/openapi.json` carries `signInApple`, `signInGoogle`, `signInDev`, `refreshTokens`, `signOut`, `getMe`, `updateMe`, `registerDevice`, `removeDevice`; read by script today); (b) `POST /v1/auth/dev` exists and is off by default (`services/api/AGENTS.md` "Dev sign-in (D8, W3 decision 9)", `docs/DECISIONS.md:258` onward, decision 9); (c) the app reads its config through `app.config.ts` `extra` (`apps/mobile/app.config.ts:94-97`, `apps/mobile/lib/api/config.ts`); (d) the app has no auth, no secure storage and no dev sign-in screen (`git ls-files apps/mobile` lists only `features/home`, `lib/api/{config,health}`, `lib/i18n`, `lib/tokens`, `lib/theme.ts`; `services/api/AGENTS.md` states "The mobile app has no dev sign-in screen yet"; `docs/DEPLOY.md:41` says the same); (e) the shared-components slice (pill, pact band) is not on this branch (`git ls-files apps/mobile` shows no `components/`), and the task says not to depend on it.

## Research Questions

1. What does the identity API accept and return, and what must the client do around 422, 401 and rotation?
2. What do the spec and UX spec put on screens 1 and 2, and is the magic link there?
3. Which libraries and config does sign-in need, and what does an unconfigured Apple or Google sign-in do?
4. How are tokens stored and refreshed so rotation reuse detection never revokes a good session?
5. How does the dev sign-in flag work, and how does David turn it on for TestFlight?
6. What does the device-capability report need, given D6 forbids push code?
7. What conventions (i18n, tokens, tests, secret scan, routes) bind the new code?

## Selected Approach

**A layered, injectable auth module in `apps/mobile`, with the dev sign-in and each provider gated by app config, the token pair only in `expo-secure-store`, a single-flight refresh, and the device registration held back until a push token exists.**

**Rationale:** The API already fixes the contract (Evidence, API): the app only needs adapters, a token store and screens. Rotation reuse detection (`docs/DECISIONS.md` decision 4 and 19, F-m14: no grace window) makes a single-flight refresh and write-before-use of the new refresh token mandatory, not optional. Config-gated screens follow the existing strict-config pattern (`app.config.ts:25-77`). The dev screen's negative control is cheap if the gate is one function of `extra` read in two places: the route (`Stack.Protected` guard) and the entry link.

**Pattern reference:** `apps/mobile/lib/api/health.ts:1-60` (typed fetch with an injected `fetchImpl`, a typed error class with a `kind`); `apps/mobile/lib/api/config.ts:1-20` (a value read from `Constants.expoConfig.extra`, error on missing); `apps/mobile/features/home/HomeScreen.test.tsx:11-19` (`jest.mock` of `lib/api/*`); `apps/mobile/lib/i18n/catalogues.test.ts:24-26` (key-set parity, `en` typed as `typeof da`).

**Implementation impact (preview, not a plan):**

- `apps/mobile/lib/api/`: `client.ts` (authenticated fetch over `@cotraining/contracts` types, one retry after refresh), `auth.ts` (typed calls: apple, google, dev, refresh, logout), `me.ts` (getMe, updateMe, device calls). Types only from `@cotraining/contracts` (add re-exports of the schema types in `packages/contracts/src/index.ts` is out of this slice's ownership: use `components['schemas'][...]` directly in `lib/api`).
- `apps/mobile/lib/auth/`: `token-store.ts` (SecureStore only), `session.ts` (Zustand: status `loading|signed-out|age-needed|signed-in`; single-flight refresh promise), `nonce.ts` (raw nonce and SHA-256 hex via `expo-crypto`), `providers/apple.ts`, `providers/google.ts` (each reports `configured` or `not-configured`), `capability.ts` (pure report builder).
- `apps/mobile/features/auth/`: `WelcomeScreen` (screen 1), `AgeScreen` (screen 2), `DevSignInScreen`; `features/profile/ProfileScreen`.
- `apps/mobile/app/`: `_layout.tsx` (session provider, `Stack.Protected` guards), `welcome/index.tsx`, `welcome/age.tsx`, `welcome/dev.tsx`, `profile.tsx`; each a re-export (AGENTS.md convention).
- `apps/mobile/app.config.ts` and its test: `extra.devSignIn` boolean, `extra.googleClientId` (public client id from env, no default), `extra.appleSignIn` boolean; conditional `expo-apple-authentication` plugin; `eas.json`: no profile sets the flag; the development profile gets an explicit off.
- `apps/mobile/lib/i18n/da.ts`, `en.ts`: `auth.*`, `profile.*`.
- `docs/DECISIONS.md` (W4 section), `docs/RELEASE-IOS.md` (flag steps), `apps/mobile/AGENTS.md` (layout table; docs ship with code).
- Dependencies by `npx expo install` from `apps/mobile`: `expo-secure-store`, `expo-apple-authentication`, `expo-crypto`, `expo-localization` (timezone), plus the Google adapter's library (Open Decision 3).

## Evidence

### Codebase

- `packages/contracts/openapi.json` (read by script today) - the API surface the app calls:
  - `POST /v1/auth/apple`, `/v1/auth/google`: body `ProviderSignIn` `{id_token (1..8192), nonce (1..200), age_confirmed_16_plus (default false), locale ('da'|'en'|null), timezone (<=200|null)}`; answers 200 `TokenPairResponse` `{access_token, refresh_token, expires_in, token_type}`, 401, 422, 503.
  - `POST /v1/auth/dev`: `DevSignIn` `{email (<=200), passphrase (1..8192), age_confirmed_16_plus, locale, timezone}`; answers 200, 401, 404, 422, 503.
  - `POST /v1/auth/refresh` `{refresh_token}` 200/401/422/503; `POST /v1/auth/logout` `{refresh_token, device_id?}` 204/422/503 (no bearer needed).
  - `GET /v1/me`, `PATCH /v1/me` (`MePatch` `{display_name?, locale?, timezone?}`, all optional), `POST /v1/me/devices`, `DELETE /v1/me/devices/{device_id}`: bearer required; 401/503 documented.
  - `MeResponse` `{id, email|null, display_name|null, timezone, locale, devices[]}`.
- `docs/DECISIONS.md` (W3 section) decisions 4, 5, 8, 9, 12, 15, 17-20, read in full:
  - Decision 5: an unknown identity without `age_confirmed_16_plus` answers 422 `age_confirmation_required`, writes nothing, and a magic link stays unconsumed so the client can retry. The confirmation travels in the sign-in request, so the 16+ choice must be known at sign-in or the sign-in is repeated.
  - Decision 4 and 19 (F-m14): a used or revoked refresh token presented while its family has a live token revokes the whole family; no grace window. Access tokens live 15 minutes (`access_token_minutes`, decision 19).
  - Decision 12: sign-up defaults `Europe/Copenhagen` and `da` when the client sends none. The client therefore must send the device timezone and locale at sign-up, or every user starts in Copenhagen.
  - Decision 20: a timezone must be in the pinned `tzdata` list, so a device-reported name the list lacks answers 422; the profile must show that error and keep the old value.
  - Decision 9 and `services/api/AGENTS.md` "Dev sign-in": 404 unless every guard holds; 401 on a wrong passphrase or unlisted address, and 401 for every attempt after `dev_signin_failures_per_window` (5) failures in the window, right passphrase included; 16+ still required; synthetic `@example.test` accounts only. The client sees 404 (off), 401 (refused or locked: the app cannot tell which), 422.
  - `services/api/AGENTS.md` "Nonce contract (F-m24)": the app makes a random raw nonce; Apple gets the SHA-256 hex of it, Google the raw one; `POST` sends the raw nonce with the ID token.
  - `services/api/AGENTS.md`: Google sign-in answers 503 until `COTRAINING_GOOGLE_AUDIENCES` is set; every identity route answers 503 until the hosted wiring lands (decision 13, slice `wp1-identity-hosting`). The app must treat 503 as "service not ready", not as a bad credential.
- `services/api/cotraining/http/me.py:53,131-150` and `openapi.json` `DeviceRegistration`: `expo_push_token` is required, `minLength 1`, with `platform` (`ios|android`), `dual_capture` (`simultaneous|sequential|none`), optional `os_version`, `app_version`. `cotraining/adapters/db/identity.py:106-108`: the device row is keyed on `expo_push_token` (`ON CONFLICT (expo_push_token)`). There is no way to record a device capability without a push token.
- `apps/mobile/AGENTS.md` Boundaries: "No camera, upload, push or realtime code before conditions C1 to C4 close (D6)... No camera, microphone, photo or push permission in `app.config.ts`"; `CLAUDE.md` Rules repeats it. `modules/dual-capture` (the source of capability, ARCHITECTURE.md:72, TECH-SPEC.md:85) does not exist yet (`git ls-files apps/mobile` shows no `modules/`).
- `apps/mobile/app.config.ts:25-77,93-98`: strict mode, `HOSTED_PROFILES = {preview, production}`, `extra: { apiBaseUrl, eas? }`; `plugins: ['expo-router']`; the file imports no repository file ("Expo's config loader only has to evaluate this one", header comment). `app.config.test.ts:1-40`: `buildConfig(env, base)` is tested with synthetic ids; the new flag tests go here.
- `apps/mobile/eas.json`: profiles `development`, `preview`, `production`, each with an `env` block. `docs/RELEASE-IOS.md` steps 6-7 build TestFlight builds with `--profile production` (distribution `store`), so David's TestFlight builds use the production profile, not preview.
- `apps/mobile/app/_layout.tsx:1-16`: `QueryClientProvider` and a headerless `Stack`; `app/index.tsx` re-exports `features/home`. `expo-router` 58.1.1 `Stack.Protected` exists (`node_modules/expo-router/build/layouts/StackClient.d.ts:14,26`).
- `apps/mobile/lib/i18n/locale-store.ts:1-20`: the locale is in-memory Zustand state with nothing persisted; the profile locale is therefore the only durable language and must set the store on sign-in.
- `apps/mobile/lib/theme.ts:1-30`: named colours `ink, inkSoft, ground, ok, error, onSolid`, spacing `s,m,l`, fonts `title, body, label`; raw values are forbidden in components (`apps/mobile/AGENTS.md` Conventions). A primary key and a text field style need names the theme lacks; they come from `lib/tokens` (`themes.light[...]`, `space`, `radius`, `type`), and a new text/background pair goes into `tokens.contrast.test.ts` (AGENTS.md table).
- `scripts/check.mjs:99-103`: `mobile lint` (eslint, zero warnings), `mobile typecheck`, `mobile test` are in the check; `CLAUDE.md` names `secret-scan.mjs` as step one. `services/api/AGENTS.md` Conventions: a string literal of 8 or more characters assigned to a name containing `token`, `secret` or `password` trips the scan's `generic-assignment` rule. Mobile tests that need a token or passphrase build it from a call (`Math.random`-free helper, `crypto.randomUUID()` or `String.fromCharCode`) or a neutrally named constant; test names and i18n keys such as `passphrase` label strings must also stay clear of that rule.
- `node_modules` holds none of `expo-secure-store`, `expo-apple-authentication`, `expo-crypto`, `expo-localization`, `expo-auth-session` (`ls node_modules | grep -i ^expo` today lists `expo, expo-asset, expo-constants, expo-dev-client, ..., expo-linking, expo-router, expo-status-bar`); `@react-native-async-storage` is absent too. No AsyncStorage is in the tree, so a negative control is a source-text and mock check, not a dependency check.

### External

- `npm view <pkg> dist-tags.sdk-58` (registry, verified 2026-12-22): expo-secure-store 58.0.4, expo-apple-authentication 58.0.3, expo-crypto 58.0.9, expo-localization 58.0.5, expo-auth-session 58.0.21, expo-web-browser 58.0.8, expo-device 58.0.5. All have an SDK 58 tag, so `npx expo install` resolves them. No docs page was fetched: the plan phase VERIFIES, against the Expo docs for SDK 58 with a URL and date, (a) that `expo-apple-authentication` takes a hashed nonce option and needs the `com.apple.developer.applesignin` entitlement from its config plugin, and (b) the Google ID-token flow chosen (Open Decision 3). These two are the claims this artefact does not assert.

### Conventions Observed

- Typed, injectable fetch with a typed error class carrying a `kind` - `apps/mobile/lib/api/health.ts:5-60`.
- Config value read through `Constants.expoConfig.extra`, error if missing, no URL in a component - `apps/mobile/lib/api/config.ts`; `apps/mobile/AGENTS.md` Conventions.
- Route files only re-export screens; screens and tests live in `features/` - `apps/mobile/app/index.tsx`; AGENTS.md Conventions.
- Every string in `da` and `en`; `en: typeof da`; key-parity test - `apps/mobile/lib/i18n/da.ts:1-20`, `catalogues.test.ts:24-26`.
- No raw colour or size in a component - `lib/theme.ts`, `lib/tokens`.
- `jest.mock('../../lib/api/...')` in screen tests; `QueryClientProvider` wrapper - `HomeScreen.test.tsx:11-19`.
- Config strictness and a synthetic-ids test table - `app.config.test.ts:1-40`.
- Decisions are numbered inside a dated per-slice section of `docs/DECISIONS.md` ("Taken unattended on the plan's recommendation; David may override any of them" at `docs/DECISIONS.md:260`).
- UX states per screen (UX-SPEC.md:139): sign-in button shows a spinner and stays labelled; error "Couldn't sign in. Retry." naming the provider; provider cancelled returns to the same screen with no error text; success continues to age or Today.

### What the specs put on screens 1 and 2

- `design/UX-SPEC.md:77,90-91`: flow Welcome -> Sign in -> Age 16+ confirm -> Invite or join; screen 1 `/welcome` "Welcome and sign-in" (AC-1.1, AC-1.5), screen 2 `/welcome/age` "Age confirmation" (AC-1.5). The route names are the plan's.
- `SPEC.md:127-131` AC-1.1 (Apple and Google), AC-1.4 (`PATCH /me` timezone and locale; a device records dual capture), AC-1.5 (no sign-up without 16+, stored as an event).
- The magic link appears in SPEC AC-1.2 (the API) and TECH-SPEC.md:20, ARCH-EVALUATION.md:114 ("magic link is the portable path") but in no screen row of UX-SPEC (grep of UX-SPEC.md for "magic" returns nothing). The only email sender is a logging one that never emits the link (`docs/DECISIONS.md` decision 8), so a mobile magic-link flow could not be exercised end to end. It is left out of this slice.
- TECH-SPEC.md:11 lists `expo-secure-store` and `expo-localization` in the mobile stack.

## Alternatives Evaluated

### Alternative A: Ask for the 16+ confirmation on screen 1, before any provider call

- Summary: a checkbox beside the sign-in buttons; every sign-in carries the flag.
- Pros: one request per sign-in; no held credential.
- Cons: departs from UX-SPEC.md:77,91, which makes screen 2 a step after sign-in; an existing user is asked a sign-up question; the flag is stored only on first sign-up, so it is noise for returning users.
- Rejected because: the spec orders sign-in before age, and the API answers 422 `age_confirmation_required` for new identities only (decision 5), which is exactly the signal that routes a new user to screen 2.

### Alternative B: Keep the sign-in result in memory and retry from screen 2 (selected for the 16+ step)

- Summary: screen 1 sends the sign-in with `age_confirmed_16_plus: false`; on 422 `age_confirmation_required` the session store holds the provider credential in memory only (never persisted) and routes to `/welcome/age`; confirming repeats the same call with the flag true.
- Rejected as an alternative: not rejected; it is the selected flow. Risk noted: an Apple ID token is a short-lived JWT bound to the nonce; the repeat must reuse the same raw nonce, and if the token has expired the API answers 401 and the app returns to screen 1 with a plain retry message (to be proven by a test, plan phase).

### Alternative C: AsyncStorage for the token pair

- Summary: the common default for React Native.
- Pros: no native module.
- Cons: plaintext on disk, in the backup set; the task and TECH-SPEC.md:11 name `expo-secure-store`; the task makes "tokens never written to AsyncStorage" a failing test.
- Rejected because: the task's negative control and TECH-SPEC.md:11.

### Alternative D: Add `expo-apple-authentication` with its config plugin unconditionally

- Summary: the plugin writes the Sign in with Apple entitlement into the build.
- Pros: simple config.
- Cons: David has not enabled the capability (task text); an entitlement the App ID lacks can fail the signed build, and `docs/RELEASE-IOS.md` records that the first build already failed on config once (step 5).
- Rejected because: a build that "must work and say so plainly when not configured" cannot depend on a capability that is not there. Selected instead: the plugin is added only when `COTRAINING_APPLE_SIGNIN=on` (read in `buildConfig`, covered by `app.config.test.ts`); without it the Apple button shows the plain "not set up yet" state. Whether the config plugin is the entitlement route is VERIFIED at plan time (External).

### Alternative E: A separate EAS profile for the dev sign-in build

- Summary: a `testflight-dev` profile in `eas.json` that sets `EXPO_PUBLIC_DEV_SIGNIN=on`.
- Pros: David chooses the flag by choosing a profile; the production profile can never carry it.
- Cons: a fourth profile to keep in step; `docs/RELEASE-IOS.md` and AGENTS.md tables change; the profile must also set the bundle id, project id and API URL (a copy of preview's `env`), and strict mode treats an unknown profile name as non-hosted, so the API-address refusal (`HOSTED_PROFILES`, `app.config.ts:25`) would not cover it.
- Rejected because: a copy of the env block with a weaker address check. Selected instead (Open Decision 2): no profile sets the flag; David adds one env line for the build he wants, per `docs/RELEASE-IOS.md`.

## Open Decisions for the User

(Defaults are applied when nobody answers; each is logged in the W4 decisions section.)

1. **The device-capability report cannot register a device without a push token.** `POST /v1/me/devices` requires `expo_push_token` (openapi `DeviceRegistration`, `me.py:53`) and push code is D6-locked (`apps/mobile/AGENTS.md` Boundaries), and `modules/dual-capture` (the capability source) does not exist. Options: (a) build the pure capability report (`platform`, `os_version`, `app_version`, `dual_capture`) with tests and the typed `registerDevice` call, wire nothing to the network until WP7 supplies a token; (b) send a placeholder token (rejected: it would pollute the `devices` table keyed on the token, THREAT-MODEL T10); (c) change the API to make the token optional (not this slice: `services/` is out of ownership). Recommendation: (a); `dual_capture` is reported as `none` until the module reports `simultaneous` or `sequential`, and the profile screen shows nothing about devices.
2. **How David turns the dev sign-in on.** Options: no profile sets it and David adds `"EXPO_PUBLIC_DEV_SIGNIN": "on"` to the `env` of the profile he builds (documented in `docs/RELEASE-IOS.md`); or a separate profile (Alternative E). The production profile is the TestFlight build (`docs/RELEASE-IOS.md` steps 6-7), so a hard refusal of the flag in production would block David's own use; a build-time notice does not. Recommendation: the one-line env, off by default everywhere, `development` explicitly `off`; `buildConfig` records `extra.devSignIn = true` only for the exact value `on`; the app also shows a plain banner on every screen while it is on ("Test sign-in is on"), and `docs/RELEASE-IOS.md` and `docs/DECISIONS.md` say it must be removed before any external release (W18). The API's own guard (404 unless every server guard holds) remains the second lock.
3. **Google sign-in library and client id.** `COTRAINING_GOOGLE_AUDIENCES` is unset (API answers 503) and no Google client id exists (decision 13 lists "the Google Cloud client id" for David). Options: (a) a thin `providers/google.ts` port that reports "not set up" while `EXPO_PUBLIC_GOOGLE_CLIENT_ID` is absent, with the real adapter (expo-auth-session or a native Google sign-in module) written at the plan phase against the docs, VERIFIED there; (b) pick the library now. Recommendation: (a); the button shows the plain "Google sign-in is not set up yet" text, tested, so the build works unconfigured.
4. **Where the 16+ step sits for a magic-link or dev sign-in.** The dev sign-in screen carries its own 16+ checkbox (the dev call requires it, decision 9), since the testers sign up as synthetic accounts. Recommendation: yes, on that one screen; the provider path uses screen 2.
5. **Profile surface.** UX-SPEC has no profile screen; the task asks for read and update. Recommendation: a minimal `/profile` route reached from Today's header later; in this slice reachable from the home route by a plain link, showing display name (optional, 1 to 50 characters, decision 15), language (da/en, applied to the locale store), and timezone (device zone, editable as text, 422 shown without losing the old value), plus sign-out. David may prefer to fold it into onboarding only.
6. **Pending dependency on `expo-localization`.** Needed to read the device timezone and locale at sign-up (decision 12 defaults to Copenhagen otherwise). `Intl.DateTimeFormat().resolvedOptions().timeZone` is the no-dependency alternative; recommendation: use `Intl` (one fewer native module) and add `expo-localization` only if the plan finds Hermes returns an empty zone. Not blocking.

## Potential Next Research

- Expo SDK 58 docs for `expo-apple-authentication` (nonce option, plugin, entitlement) and the Google ID-token route - Reason: unverified here (External). Reference: expo docs, to be fetched and dated by the plan phase.
- Reuse-detection hazard on app kill between the rotation response and the SecureStore write - Reason: a refresh whose response is lost, or an app killed before the write, presents a used token next launch and the API revokes the family (decision 4, 19 F-m14); the app can only shrink the window (write immediately, single flight). Reference: `docs/DECISIONS.md` decision 19; any grace window is David's and an API change.
- Deep link `cotraining://auth/magic-link?token=` (`COTRAINING_MAGIC_LINK_BASE_URL` default, `services/api/AGENTS.md`) - Reason: out of this slice until a real email sender exists (decision 8, 13). Reference: `docs/DECISIONS.md` decision 8.
- WP7 push registration will call the device endpoint the capability report prepares; the token store keys must not change then. Reference: ARCHITECTURE.md:70.
- Session-bound facts for the plan's test design: negative controls (a) flag off, the dev route is unreachable and the entry link absent (render the layout with `extra.devSignIn` false; assert the route is guarded and the screen text is absent), (b) tokens never reach AsyncStorage (assert `expo-secure-store` receives both tokens, and a source scan under `apps/mobile` finds no `async-storage` import; run each negative control red first by temporarily importing it, per the repo's habit of red-first tests, `services/api/AGENTS.md` Conventions).
