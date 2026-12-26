<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: plan:wp1-mobile-signin-profile -->
# Implementation Plan: wp1-mobile-signin-profile (WP1 mobile: sign-in, 16+, profile, secure tokens, D8 dev sign-in)

**Research:** `.rpi-tracking/research/2026-12-22/wp1-mobile-signin-profile-research.md`
**Date:** 2026-12-22
**Task kind:** change - STAGE-INPUT `taskKind`; the W1a Expo shell exists and this slice extends it with auth and profile
Recurrence verdict: DOWN - two classes go down: tokens that leak to plaintext storage, and a test-only sign-in that ships switched on. Both are blocked by tests in `node scripts/check.mjs` (a source scan for AsyncStorage, a SecureStore-only token store test, and a router test that fails when the dev route is reachable with the flag off), and by the flag defaulting off in `app.config.ts`

Repo: the external repository cotraining, worktree `C:/dev/af-wt/wp1-mobile-signin-profile`, branch `run/wp1-mobile-signin-profile`, research commit `e4b5a90`. Every path below is relative to that worktree. Commands come from the repo's `CLAUDE.md` "Commands" and `apps/mobile/AGENTS.md`. This ran unattended: every open decision below was resolved on its recommendation and is logged. David may override any of them at the plan gate. No answer from David reached this stage's input (STAGE-INPUT `approvals` and `memory` are empty), so the research's defaults stand.

**Verified at plan time (research §External asked for it).** No web fetch tool was available. Instead, the sdk-58 packages were downloaded with `npm pack` into a scratch directory outside the repo on 2026-12-26 and their shipped type definitions and plugin code were read:
- `expo-apple-authentication@58.0.3`: `signInAsync({ requestedScopes, state, nonce })` takes a `nonce` (`build/AppleAuthentication.types.d.ts:55`). It rejects with `ERR_REQUEST_CANCELED` when the user cancels (`build/AppleAuthentication.d.ts:24`). `isAvailableAsync()` exists. Its config plugin writes `com.apple.developer.applesignin: ['Default']` (`plugin/build/withAppleAuthIOS.js:39`).
- **Finding that changes research Alternative D:** `@expo/prebuild-config` auto-applies that plugin whenever the package is installed and autolinked: `expo-apple-authentication` is in `versionedExpoSDKPackages` (`node_modules/@expo/prebuild-config/build/plugins/withDefaultPlugins.js:153,165`). Leaving it out of `plugins` therefore does not keep the entitlement out of the build. Step 1.3 strips the entitlement explicitly and checks the result with `npx expo config --type introspect`.
- `expo-auth-session@58.0.21`: `Google.useIdTokenAuthRequest({ iosClientId, ... })` exists. The ID-token request carries a raw nonce in `extraParams.nonce` and generates one when none is given (`build/providers/Google.js:64-68`). The Google provider is marked `@deprecated` in favour of the "Google authentication" guide (`build/providers/Google.d.ts:8`).
- `expo-secure-store@58.0.4`: `setItemAsync`, `getItemAsync`, `deleteItemAsync`, `keychainAccessible`, `WHEN_UNLOCKED_THIS_DEVICE_ONLY` (`build/SecureStore.d.ts:39,110-142`).
- `expo-crypto@58.0.9`: `getRandomBytes` and `digestStringAsync(SHA256, data)` (`build/Crypto.d.ts:13,41`).
- `expo-router` (installed): `Stack.Protected` (`build/layouts/StackClient.d.ts:14,26`) and `renderRouter` (`build/testing-library/index.d.ts:24`).

## Overview

Add sign-in (screen 1: Apple and Google behind their configuration), the 16+ confirmation (screen 2), a profile surface (display name, language, timezone, sign-out), Keychain-only token storage with single-flight refresh rotation, a pure device-capability report, and a D8 dev sign-in screen that exists only when `EXPO_PUBLIC_DEV_SIGNIN=on`. All of it goes in `apps/mobile`, with da/en copy and the docs.

## Objectives

### User Requirements

- Screens 1 and 2: sign-in, and profile with the 16+ confirmation and timezone. Source: task text; UX-SPEC.md:90-91 (screen 1 `/welcome`, screen 2 `/welcome/age`); research Assumption 1.
- Secure token storage with `expo-secure-store`. Source: task text; TECH-SPEC.md:11.
- Refresh through the identity API's refresh rotation, sign-out, profile read and update. Source: task text; SPEC AC-1.3, AC-1.4.
- The device-capability report the API takes. Source: task text; SPEC AC-1.4.
- Sign in with Apple and Google as the spec says, behind their configuration. The build must work, and say so plainly, while Apple is not configured. Source: task text; SPEC AC-1.1.
- The magic link only if the spec puts it on screen 1. Source: task text. It does not: research §What the specs put on screens 1 and 2.
- A dev sign-in screen calling `POST /v1/auth/dev` (a synthetic `@example.test` address and a passphrase), shown only when an app config flag (`EXPO_PUBLIC_DEV_SIGNIN`, read through `app.config.ts` `extra`) is on. It is off by default and in the development profile's default. Source: task text.
- Record in `docs/DECISIONS.md` and `docs/RELEASE-IOS.md` how David turns the flag on for a TestFlight build, and that it must be off before any external release (W18). Source: task text.
- Use the landed design tokens. Do not depend on the shared components slice. Source: task text.
- All strings in da and en. Source: task text; `apps/mobile/AGENTS.md` Conventions.
- Verification: `node scripts/check.mjs` exits 0 with this slice's files staged. Two negative controls: with the flag off the dev sign-in screen is not reachable, and tokens are never written to AsyncStorage. Source: task text.
- Bounds (D6): synthetic data only; no secrets, ids or keys in any file; no cloud; no git remote; no camera, push or realtime code; no `eas` command. Source: task text; CLAUDE.md Rules.

### Derived Objectives

- Send the device timezone and the current locale at sign-up. Without them every user starts in Copenhagen and `da`. Derived from: research §Evidence, W3 decision 12.
- Treat 503 as "service not ready", never as a bad credential. Derived from: research §Evidence, W3 decisions 10, 13, 17.
- Make refresh single-flight, and write the rotated pair to SecureStore before the new access token is used. Rotation reuse detection has no grace window. Derived from: research §Selected Approach; W3 decisions 4, 19 (F-m14).
- Keep the Sign in with Apple entitlement out of the build unless `COTRAINING_APPLE_SIGNIN=on`. Derived from: the plan-time verification above (the auto-applied plugin); research Alternative D.
- After sign-in, apply the profile's locale to the in-memory locale store. Derived from: research §Evidence, `lib/i18n/locale-store.ts`.

## Root Cause and Fix

N/A - change: new client features on an existing shell; no defect is being fixed.

## Context

### Files this plan touches

- `apps/mobile/package.json`: modify, only through `npx expo install` (adds `expo-secure-store`, `expo-apple-authentication`, `expo-crypto`, `expo-auth-session`, `expo-web-browser`).
- `package-lock.json` (root): modify, only through `npx expo install`.
- `apps/mobile/app.config.ts`: modify. Adds the flags `extra.devSignIn`, `extra.appleSignIn` and `extra.googleIosClientId`, the Google redirect scheme, and the entitlement strip.
- `apps/mobile/app.config.test.ts`: modify (flag and entitlement tests).
- `apps/mobile/eas.json`: modify. Only `"EXPO_PUBLIC_DEV_SIGNIN": "off"` in the `development` profile `env`.
- `apps/mobile/lib/api/http.ts`, `http.test.ts`: add. Typed JSON fetch, the `ApiError` kinds, and the bearer call with one retry after refresh.
- `apps/mobile/lib/api/auth.ts`, `auth.test.ts`: add (apple, google, dev, refresh, logout).
- `apps/mobile/lib/api/me.ts`, `me.test.ts`: add (getMe, updateMe, registerDevice, removeDevice).
- `apps/mobile/lib/auth/flags.ts`, `flags.test.ts`: add (`devSignInEnabled`, `appleSignInConfigured`, `googleIosClientId` from `Constants.expoConfig.extra`).
- `apps/mobile/lib/auth/token-store.ts`, `token-store.test.ts`: add (SecureStore only).
- `apps/mobile/lib/auth/nonce.ts`, `nonce.test.ts`: add.
- `apps/mobile/lib/auth/device-zone.ts`, `device-zone.test.ts`: add (`Intl` timezone).
- `apps/mobile/lib/auth/capability.ts`, `capability.test.ts`: add (pure device report).
- `apps/mobile/lib/auth/session.ts`, `session.test.ts`: add (Zustand session store, single-flight refresh).
- `apps/mobile/lib/auth/providers/apple.ts`, `apple.test.ts`: add.
- `apps/mobile/lib/auth/providers/google.ts`, `google.test.ts`: add.
- `apps/mobile/lib/auth/no-async-storage.test.ts`: add (negative control 2, source scan).
- `apps/mobile/features/auth/WelcomeScreen.tsx`, `WelcomeScreen.test.tsx`: add (screen 1).
- `apps/mobile/features/auth/AgeScreen.tsx`, `AgeScreen.test.tsx`: add (screen 2).
- `apps/mobile/features/auth/DevSignInScreen.tsx`, `DevSignInScreen.test.tsx`: add.
- `apps/mobile/features/auth/DevSignInBanner.tsx`: add (covered by `routes.test.tsx`).
- `apps/mobile/features/auth/routes.test.tsx`: add (negative control 1, `renderRouter` over the real layout).
- `apps/mobile/features/profile/ProfileScreen.tsx`, `ProfileScreen.test.tsx`: add.
- `apps/mobile/features/profile/AccountBar.tsx`: add (the profile link while signed in; covered by `routes.test.tsx`).
- `apps/mobile/app/_layout.tsx`: modify (session bootstrap, `Stack.Protected` guards, banner, account bar).
- `apps/mobile/app/welcome/index.tsx`, `app/welcome/age.tsx`, `app/welcome/dev.tsx`, `app/profile.tsx`: add (re-exports only).
- `apps/mobile/app/index.tsx`: read-only (stays the home re-export, now behind the signed-in guard).
- `apps/mobile/lib/i18n/da.ts`, `en.ts`: modify (`auth.*`, `profile.*`, `devSignIn.*`).
- `apps/mobile/AGENTS.md`: modify (layout table, Configuration table; docs ship with code).
- `docs/DECISIONS.md`: modify. Only a new section `## W4 decisions (slice wp1-mobile-signin-profile, 2026-12-22)`, inserted before `## David's decisions`.
- `docs/RELEASE-IOS.md`: modify (the dev sign-in flag, Apple and Google configuration rows, the W18 off rule).
- Read-only references: `apps/mobile/lib/api/health.ts`, `lib/api/config.ts`, `lib/theme.ts`, `lib/tokens/index.ts`, `features/home/HomeScreen.tsx` and its test, `lib/i18n/catalogues.test.ts`, `packages/contracts/src/index.ts`, `packages/contracts/src/schema.d.ts`, `services/api/cotraining/http/auth.py`, `services/api/AGENTS.md`, `docs/DEPLOY.md`, `scripts/secret-scan.mjs`, `scripts/check.mjs`.

### Standards to follow

- `CLAUDE.md` Rules: no secrets, synthetic data, D6 bounds, no remote, LF line endings.
- `apps/mobile/AGENTS.md` Conventions:
  - Types come from `@cotraining/contracts` (`components['schemas'][...]`; `packages/` is not this slice's to edit).
  - Route files only re-export.
  - Every string in da and en, with `en: typeof da`.
  - No raw colour or size: `lib/theme.ts` and `lib/tokens`, with existing text/background pairs only, so `tokens.contrast.test.ts` needs no new pair.
  - No URL in a component.
  - `npx expo install` from `apps/mobile`, and one copy of `react` (`npm ls react`).
- Boundaries: no camera, microphone, photo or push permission or plugin. `app.config.test.ts`'s D6 block must stay green.
- `scripts/secret-scan.mjs:21,39-43`: the `generic-assignment` rule fires on a name containing `token`, `secret`, `password`, `pwd` or `api_key`, assigned a quote-free literal of 8 or more characters. Test fixtures build token values with a helper (`opaque('r1')` returns ``synthetic-${tag}``, called rather than assigned as a literal) and use neutral constant names. The dev field is named `passphrase`, which the rule does not match.
- UX-SPEC.md:139, screen 1 states:
  - Loading: the button shows a spinner and keeps its label.
  - Error: "Couldn't sign in. Retry.", naming the provider.
  - Cancel: back to the same screen, with no error text.
  - Success: on to the age screen or to Today.
- Red first: each negative control is run failing once before it is made to pass (`services/api/AGENTS.md` Conventions).

### External dependencies

- `expo-secure-store` 58.0.4, `expo-apple-authentication` 58.0.3, `expo-crypto` 58.0.9, `expo-auth-session` 58.0.21, `expo-web-browser` 58.0.8. These are the sdk-58 dist-tags, checked with `npm view` on 2026-12-22 (research) and by `npm pack` on 2026-12-26 (above). `npx expo install` picks the final versions.
- Docs: <https://docs.expo.dev/versions/latest/sdk/apple-authentication/>, <https://docs.expo.dev/versions/latest/sdk/securestore/>, <https://docs.expo.dev/guides/google-authentication/>. These were not fetched. The claims above rest on the shipped types, read 2026-12-26.
- The identity API, from `packages/contracts/openapi.json`, as in research §Evidence:
  - The 422 body for an unknown identity without the confirmation is `{"detail": "age_confirmation_required"}` (`services/api/cotraining/http/auth.py:46,115`).
  - 503 detail is `provider not configured` or `provider unavailable` (`auth.py:130-152`).

## Adjacent Code

- `apps/mobile/lib/api/health.ts:1-60`: the existing typed fetch. Not changed. `http.ts` mirrors its error-kind pattern, and `getHealth` keeps its own signature, so `HomeScreen.test.tsx` stays valid.
- `apps/mobile/lib/api/config.ts`: `apiBaseUrl()`. Not changed. Every new call reads its base URL from it.
- `apps/mobile/features/home/HomeScreen.tsx`: not changed. It becomes the signed-in home route through the layout guard. Its language switch writes the same `useLocaleStore` that the profile writes. That is accepted: the switch is a local preview, and the profile's PATCH is the durable language. Both write one store, so they cannot disagree on screen.
- `apps/mobile/app/_layout.tsx:1-16`: changed (guards). `QueryClientProvider` stays.
- `apps/mobile/lib/i18n/locale-store.ts`: not changed. The session calls `setLocale(me.locale)` after `getMe`.
- `services/api/cotraining/http/auth.py`, `me.py`: the server side of every call. Not changed (out of ownership).
- `docs/DEPLOY.md:41` and `services/api/AGENTS.md` ("The mobile app has no dev sign-in screen yet"): this slice makes that sentence stale. Neither file is this slice's to edit, so W4 decision 12 records the supersession, and Open Decision 6 asks for the one-line fix.

## Simplest Version Considered

The smallest version: a dev sign-in screen plus token storage, without Apple, Google or profile. It meets the D8 testing need and both negative controls, but not WP1's screens 1 and 2 or AC-1.4. This plan adds, each because the task names it:

- the Apple and Google adapters behind config, each with a plain "not set up yet" state, so the unconfigured build still works;
- screen 2 for the 16+ step, driven by the API's 422;
- the profile surface (read, update, sign-out);
- the device-capability report, as a pure function and not sent.

It leaves out the magic link, device registration over the network, and a Google native module (Out of Scope).

## Implementation Checklist

### [ ] Phase 0: Install and baseline

<!-- parallelizable: false -->

- [ ] Step 0.1: Install the repository in the fresh worktree: `npm ci` at the root and `uv sync --project services/api`.
  - Why: task ("The worktree is fresh: install what CLAUDE.md says before running checks"); CLAUDE.md Commands.
  - Success: both exit 0.
  - Validation: `npm ci && uv sync --project services/api`
- [ ] Step 0.2: Characterise before any change: run `node scripts/check.mjs` and record each step's result in the changes log. If `infra verify` fails only because no Bicep CLI is installed, record it as environmental (CLAUDE.md says the check fails without one) and compare against it in Phase 8.
  - Why: CLAUDE.md non-negotiable 2 (characterisation first); the existing mobile tests (`HomeScreen.test.tsx`, `app.config.test.ts`, the token and i18n tests) are the behaviour to preserve.
  - Success: a recorded baseline in which every mobile step is green.
  - Validation: `node scripts/check.mjs --keep-going`
- [ ] Step 0.3: From `apps/mobile`, run `npx expo install expo-secure-store expo-apple-authentication expo-crypto expo-auth-session expo-web-browser`. Then check that `npm ls react` shows one copy.
  - Why: research §Selected Approach; plan-time verification; `apps/mobile/AGENTS.md` Conventions (expo install, one react).
  - Success: the five appear in `apps/mobile/package.json` at `~58.x`. `package-lock.json` changed. No `@react-native-async-storage/*` was added, directly or as a dependency (`npm ls @react-native-async-storage/async-storage` prints empty).
  - Validation: `npm ls react && npm ls @react-native-async-storage/async-storage`

### [ ] Phase 1: App config flags

<!-- parallelizable: false -->

- [ ] Step 1.1: In `apps/mobile/app.config.test.ts`, add the failing tests first:
  - `extra.devSignIn` is `false` with the variable unset, `off`, `ON `, `true`, `1` or `yes`, and `true` only for exactly `on` (trimmed).
  - The development profile (`COTRAINING_BUILD_PROFILE=development` plus the eas.json env read from the file) yields `devSignIn: false`.
  - `extra.appleSignIn` is `true` only for `COTRAINING_APPLE_SIGNIN=on`.
  - `extra.googleIosClientId` is taken from `EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID`, using the synthetic `000000000000-synthetic.apps.googleusercontent.com`. Strict mode throws on a value not matching `^\d+-[a-z0-9]+\.apps\.googleusercontent\.com$`.
  - When the id is set, `scheme` holds `cotraining` and the reversed id (`com.googleusercontent.apps.000000000000-synthetic`). When it is unset, `scheme` is `cotraining` alone.
  - The D6 block is unchanged.
  - Why: task (flag off by default and in development; read through `extra`); research Open Decisions 2, 3; Alternative D.
  - Success: the new tests fail against the current `app.config.ts`.
  - Validation: `npm test -w @cotraining/mobile -- app.config` (expect red)
- [ ] Step 1.2: Implement the flags in `apps/mobile/app.config.ts` `buildConfig`, beside the existing `value()` reads:
  - `devSignIn: value(env,'EXPO_PUBLIC_DEV_SIGNIN') === 'on'`, `appleSignIn`, and `googleIosClientId` when set. A strict-mode refusal for a malformed Google id goes through `refuse()`.
  - Update the header comment's variable list. Keep "imports no other repository file".
  - Why: research §Selected Approach (config-gated, strict pattern `app.config.ts:25-77`).
  - Success: Step 1.1's tests pass, and so do the existing ones.
  - Validation: `npm test -w @cotraining/mobile -- app.config`
- [ ] Step 1.3: Strip the Apple entitlement unless `appleSignIn` is on. Add a config plugin defined inside `app.config.ts`, using `withEntitlementsPlist` from `expo/config-plugins` (an Expo import, not a repository file). It deletes `com.apple.developer.applesignin` when the flag is off. When the flag is on, add `'expo-apple-authentication'` to `plugins` explicitly. Add a test that the plugin list holds the strip plugin when off, and `expo-apple-authentication` when on.
  - Why: plan-time verification (prebuild auto-applies the plugin, `withDefaultPlugins.js:153,165`); task (the build must work while David has not enabled the Apple capability).
  - Success, three conditions:
    - Run from `apps/mobile`, `npx expo config --type introspect --json` shows `ios.entitlements` without `com.apple.developer.applesignin`.
    - With `COTRAINING_APPLE_SIGNIN=on` the same command shows it with `["Default"]`.
    - Both outputs are recorded in the changes log.
  - If the strip does not hold, implement no workaround: stop, record it, and hand back (Open Decision 1's fallback).
  - Validation: `cd apps/mobile && npx expo config --type introspect --json` and `COTRAINING_APPLE_SIGNIN=on npx expo config --type introspect --json`
- [ ] Step 1.4: In `apps/mobile/eas.json`, add `"EXPO_PUBLIC_DEV_SIGNIN": "off"` to `build.development.env` only. Change no other key.
  - Why: task ("off by default and in the development profile's default"; "eas.json only for the flag").
  - Success: `git diff apps/mobile/eas.json` shows one added line. The Step 1.1 test that reads `eas.json` passes.
  - Validation: `git diff --stat apps/mobile/eas.json`

### [ ] Phase 2: API layer

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `apps/mobile/lib/api/http.ts`:
  - `ApiError` with `kind: 'network'|'unauthorized'|'not-found'|'age-required'|'invalid'|'unavailable'|'http'|'shape'` and `status`. A 422 whose `detail === 'age_confirmation_required'` maps to `age-required`; any other 422 maps to `invalid`; 503 maps to `unavailable`.
  - `requestJson(baseUrl, method, path, body?, { fetchImpl, bearer? })`.
  - `withAuth(call, session)`: one retry after `session.refresh()` on `unauthorized`, and no second retry.
  - Tests in `http.test.ts` with an injected `fetchImpl`, one per mapping plus the single retry.
  - Why: research §Pattern reference (`health.ts`); W3 decisions 5, 10, 17.
  - Success: the tests pass, and a 503 never maps to `unauthorized`.
  - Validation: `npm test -w @cotraining/mobile -- lib/api/http`
- [ ] Step 2.2: Add `apps/mobile/lib/api/auth.ts`:
  - `signInApple`, `signInGoogle` (body `ProviderSignIn`), `signInDev` (`DevSignIn`), `refreshTokens`, `signOut` (`{refresh_token}`, 204).
  - Types come from `components['schemas']`; the request and response bodies follow `@cotraining/contracts`.
  - Tests in `auth.test.ts` check the paths and bodies, including `age_confirmed_16_plus`, `locale` and `timezone`.
  - Why: research §Evidence (openapi).
  - Success: the tests pass, and `tsc` accepts each body against the contract types.
  - Validation: `npm test -w @cotraining/mobile -- lib/api/auth && npm run typecheck -w @cotraining/mobile`
- [ ] Step 2.3: Add `apps/mobile/lib/api/me.ts`:
  - `getMe`, `updateMe(MePatch)`, `registerDevice(DeviceRegistration)`, `removeDevice(id)`, all bearer calls.
  - `me.test.ts` covers the 422 from PATCH (timezone) as `invalid`.
  - Why: AC-1.4; research §Evidence; W3 decision 20.
  - Success: the tests pass.
  - Validation: `npm test -w @cotraining/mobile -- lib/api/me`

### [ ] Phase 3: Auth core

<!-- parallelizable: false -->

- [ ] Step 3.1: Add `apps/mobile/lib/auth/token-store.ts`:
  - `saveTokens({access, refresh, expiresAt})`, `loadTokens()`, `clearTokens()` over `expo-secure-store`, with `keychainAccessible: WHEN_UNLOCKED_THIS_DEVICE_ONLY` and keys `cotraining.auth.access`, `cotraining.auth.refresh` and `cotraining.auth.expires`. The refresh token is written first.
  - `token-store.test.ts` mocks `expo-secure-store` with an in-memory map. It asserts that both tokens reach `setItemAsync` with the option, and that clear deletes all three keys.
  - Why: task (expo-secure-store); research Alternative C; THIS_DEVICE_ONLY keeps tokens out of backups and device migration.
  - Success: the tests pass.
  - Validation: `npm test -w @cotraining/mobile -- token-store`
- [ ] Step 3.2: Add `apps/mobile/lib/auth/nonce.ts`:
  - `makeNonce()` returns `{ raw, sha256Hex }`. `raw` is the hex of `Crypto.getRandomBytes(32)`; `sha256Hex` comes from `digestStringAsync(SHA256, raw)`.
  - `nonce.test.ts` checks against a known vector (the SHA-256 of `abc`) through the mocked `expo-crypto`, and that two calls differ.
  - Why: `services/api/AGENTS.md` Nonce contract (F-m24).
  - Success: the tests pass.
  - Validation: `npm test -w @cotraining/mobile -- nonce`
- [ ] Step 3.3: Add `apps/mobile/lib/auth/flags.ts`:
  - `devSignInEnabled()`: `Constants.expoConfig?.extra?.devSignIn === true`.
  - `appleSignInConfigured()` and `googleIosClientId()`.
  - Add `device-zone.ts`: `deviceTimeZone()` from `Intl.DateTimeFormat().resolvedOptions().timeZone`, or `undefined` when it is empty or not a string.
  - Each module gets a test.
  - Why: research Open Decisions 2, 6; W3 decision 12.
  - Success: the tests pass. `devSignInEnabled()` is false for a missing `extra`, and for `'on'` as a string (only boolean `true` counts).
  - Validation: `npm test -w @cotraining/mobile -- flags device-zone`
- [ ] Step 3.4: Add `apps/mobile/lib/auth/capability.ts`:
  - `capabilityReport({ platform, osVersion, appVersion, dualCapture = 'none' })` returns `Omit<DeviceRegistration,'expo_push_token'>`, with the strings capped at 200 characters (W3 decision 15).
  - `deviceReport()` reads `Platform.OS`, `Platform.Version` and `Constants.expoConfig?.version`.
  - Nothing calls `registerDevice` in this slice.
  - `capability.test.ts` covers the report.
  - Why: research Open Decision 1 (a); task (the device-capability report).
  - Success: the tests pass, and `git grep -n registerDevice apps/mobile` lists only `lib/api/me.ts` and its test.
  - Validation: `npm test -w @cotraining/mobile -- capability`
- [ ] Step 3.5: Add `apps/mobile/lib/auth/session.ts`, a Zustand store:
  - `status: 'loading'|'signed-out'|'age-needed'|'signed-in'`, `me`, `notice` (a catalogue key), and `pending` (an in-memory provider credential for the age retry, never persisted).
  - `bootstrap()`: load tokens. With none, `signed-out`. Otherwise call `getMe`, refreshing on 401. A refresh 401 clears the tokens and goes to `signed-out`.
  - `signInWithProvider({provider, idToken, nonce})` sends `age_confirmed_16_plus: false` with the locale and `deviceTimeZone()`. An `age-required` answer stores `pending` and sets `age-needed`.
  - `confirmAge()` repeats the call with `true` and the same nonce. A 401 clears `pending` and returns to `signed-out` with `notice: 'auth.error.expired'`.
  - `cancelAge()`.
  - `signInDev(email, passphrase, ageConfirmed)`.
  - `refresh()`: single flight, one shared promise. It saves the rotated pair to SecureStore before resolving.
  - `signOut()` calls `POST /v1/auth/logout` best effort, then always clears the tokens and resets.
  - `updateProfile(patch)` and `applyLocale`, which calls `useLocaleStore.setLocale(me.locale)` after every `getMe` or PATCH.
  - Dependencies (the api, the token store, the clock) are injectable for tests.
  - `session.test.ts` covers:
    - two concurrent 401s cause exactly one refresh call;
    - `saveTokens` is called before the retried request;
    - the 422-to-age-to-success path;
    - the expired-credential path;
    - sign-out clears the store even when logout fails with `network`;
    - 503 leaves the tokens in place and sets `notice: 'auth.error.unavailable'`.
  - Why: research §Selected Approach, Alternative B; W3 decisions 4, 5, 19; derived objectives.
  - Success: the tests pass.
  - Validation: `npm test -w @cotraining/mobile -- session`
- [ ] Step 3.6: Add the provider adapters.
  - `apps/mobile/lib/auth/providers/apple.ts`:
    - `appleAvailability()` returns `'not-configured'` when `!appleSignInConfigured()`, `'unavailable'` when `Platform.OS !== 'ios'` or `isAvailableAsync()` is false, and `'ready'` otherwise.
    - `signInWithApple()` makes a nonce, calls `signInAsync({ nonce: sha256Hex, requestedScopes: [] })`, and returns `{provider:'apple', idToken: identityToken, nonce: raw}`. It maps `ERR_REQUEST_CANCELED` to `cancelled`.
  - `apps/mobile/lib/auth/providers/google.ts`:
    - `googleAvailability()` returns `'not-configured'` without `googleIosClientId()`, or on a non-iOS platform, which has no client id in this slice.
    - The hook `useGoogleSignIn()` wraps `Google.useIdTokenAuthRequest({ iosClientId, extraParams: { nonce: raw } })` and is mounted only when configured. It returns `{provider:'google', idToken: params.id_token, nonce: raw}`, or `cancelled` on `dismiss` or `cancel`.
  - Tests mock `expo-apple-authentication` and `expo-auth-session/providers/google`. They assert that Apple receives the hash and the API receives the raw nonce, and that Google receives and returns the raw nonce.
  - Why: task (Apple and Google behind configuration); Nonce contract; plan-time verification.
  - Success: the tests pass.
  - Validation: `npm test -w @cotraining/mobile -- providers`

### [ ] Phase 4: Copy

<!-- parallelizable: true -->

- [ ] Step 4.1: Add the keys to `apps/mobile/lib/i18n/da.ts` and `en.ts`, in parallel structure:
  - `auth.welcome.{title,lead}`.
  - `auth.apple.{button,notConfigured,unavailable}`, `auth.google.{button,notConfigured}`. The not-configured lines say plainly that Apple or Google sign-in is not set up in this build yet.
  - `auth.error.{failed}` with the provider interpolated (en `Couldn't sign in with {{provider}}. Retry.`, plus da), `auth.error.{unavailable,expired,network}`, and `auth.retry`.
  - `auth.age.{title,body,confirm,continue,back}`.
  - `devSignIn.{link,title,email,passphrase,age,submit,banner,emailDomain,error.off,error.refused,error.invalid}`. `error.refused` says that the server refused or the sign-in is locked for a while.
  - `profile.{title,displayName,language,timezone,useDeviceZone,save,saved,error.timezone,error.save,signOut}` and `account.profile`.
  - No new key name contains `token`, `secret`, `password` or `pwd`.
  - Why: task (all strings in da and en); UX-SPEC.md:139 states.
  - Success: `catalogues.test.ts` passes (key parity), and `en` type-checks as `typeof da`.
  - Validation: `npm test -w @cotraining/mobile -- catalogues && npm run typecheck -w @cotraining/mobile`

### [ ] Phase 5: Screens

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `apps/mobile/features/auth/WelcomeScreen.tsx`, screen 1:
  - Title and lead text.
  - An Apple button when `'ready'`. When not configured or unavailable, the plain `auth.apple.notConfigured` or `unavailable` text, never a dead button.
  - A Google button when configured, rendered in a child that mounts `useGoogleSignIn`. Otherwise the `notConfigured` text.
  - While signing in: a spinner and the label kept. Cancel shows no error. A failure shows `auth.error.failed` with the provider named. 503 shows `auth.error.unavailable`.
  - The session `notice` is shown.
  - A `devSignIn.link` only when `devSignInEnabled()`.
  - Styles come only from `lib/theme`.
  - `WelcomeScreen.test.tsx` covers: unconfigured (both texts shown, no button, no crash); Apple ready and pressed (spinner, then the session called); cancel (no error text); failure (the provider named); dev link absent with the flag off and present with it on.
  - Why: task; UX-SPEC.md:90,139; AC-1.1.
  - Success: the tests pass.
  - Validation: `npm test -w @cotraining/mobile -- WelcomeScreen`
- [ ] Step 5.2: Add `apps/mobile/features/auth/AgeScreen.tsx`, screen 2:
  - A checkbox-style toggle (`accessibilityRole="checkbox"`) "I am 16 or older".
  - Continue, disabled until checked, calls `confirmAge()`.
  - Back calls `cancelAge()`.
  - Errors are shown as in screen 1.
  - Tests: Continue disabled until confirmed; confirm calls the session; back clears `pending`.
  - Why: AC-1.5; UX-SPEC.md:91; research Alternative B.
  - Success: the tests pass.
  - Validation: `npm test -w @cotraining/mobile -- AgeScreen`
- [ ] Step 5.3: Add `apps/mobile/features/auth/DevSignInScreen.tsx`:
  - Fields: an email field (`keyboardType="email-address"`, no autofill of a real address), a passphrase field (`secureTextEntry`), and the 16+ toggle.
  - Submit is refused client side unless the address ends in `@example.test` (`devSignIn.emailDomain`).
  - Error mapping: 404 shows `devSignIn.error.off`, 401 shows `error.refused`, 422 shows `error.invalid` or the age message, 503 shows `auth.error.unavailable`.
  - The passphrase is never logged and never stored. It is cleared from state after every attempt.
  - Tests use the synthetic `tester-a@example.test`, and a passphrase built by a helper.
  - Why: task (dev sign-in calling `POST /v1/auth/dev`, synthetic address and passphrase); W3 decision 9; research Open Decision 4.
  - Success: the tests pass, including that a non-`example.test` address makes no API call.
  - Validation: `npm test -w @cotraining/mobile -- DevSignInScreen`
- [ ] Step 5.4: Add `apps/mobile/features/auth/DevSignInBanner.tsx`, a one-line "Test sign-in is on" strip, rendered only when `devSignInEnabled()`. Add `apps/mobile/features/profile/AccountBar.tsx`, a `Link href="/profile"` with `account.profile`, rendered only while `signed-in`.
  - Why: research Open Decision 2 (a visible banner while on); Open Decision 5 (a profile surface reachable without editing `features/home`).
  - Success: covered by Step 6.3's tests.
  - Validation: `npm test -w @cotraining/mobile -- routes`
- [ ] Step 5.5: Add `apps/mobile/features/profile/ProfileScreen.tsx`:
  - Shows `me.display_name` (empty means "Not set"), with an edit field capped at 50 characters.
  - Language chips da/en: PATCH `locale`, then apply it to the locale store.
  - Timezone text field prefilled with `me.timezone`, plus `profile.useDeviceZone`, which fills `deviceTimeZone()`.
  - Save calls PATCH with the changed fields only. A 422 shows `profile.error.timezone` and keeps the last saved value on screen.
  - Sign out calls `signOut()`.
  - No device section (Open Decision 3).
  - Tests: renders `me`; saves only the changed fields; a 422 keeps the old timezone; language change sets the store; sign-out calls the session.
  - Why: task (profile read and update, timezone, sign-out); AC-1.4; W3 decisions 12, 15, 20.
  - Success: the tests pass.
  - Validation: `npm test -w @cotraining/mobile -- ProfileScreen`

### [ ] Phase 6: Routes and the two negative controls

<!-- parallelizable: false -->

- [ ] Step 6.1: Add the route files, each a one-line re-export: `apps/mobile/app/welcome/index.tsx` (WelcomeScreen), `app/welcome/age.tsx` (AgeScreen), `app/welcome/dev.tsx` (DevSignInScreen) and `app/profile.tsx` (ProfileScreen).
  - Why: `apps/mobile/AGENTS.md` (route files only re-export); UX-SPEC routes.
  - Success: the files exist and contain only the re-export and a comment.
  - Validation: `npm run lint -w @cotraining/mobile`
- [ ] Step 6.2: Change `apps/mobile/app/_layout.tsx`:
  - Call `bootstrap()` once on mount. While `loading`, show a neutral spinner.
  - Wrap the Stack in guards:
    - `Stack.Protected guard={status==='signed-in'}` holds `index` and `profile`.
    - `guard={status==='signed-out'}` holds `welcome/index`.
    - `guard={status==='age-needed'}` holds `welcome/age`.
    - `guard={devSignInEnabled() && status!=='signed-in'}` holds `welcome/dev`.
  - Render `DevSignInBanner` and `AccountBar` above the Stack. Keep `QueryClientProvider` and `StatusBar`.
  - Why: research §Selected Approach (the gate as one function read in two places: the route guard and the entry link).
  - Success: Step 6.3 passes.
  - Validation: `npm test -w @cotraining/mobile -- routes`
- [ ] Step 6.3: Add negative control 1, `apps/mobile/features/auth/routes.test.tsx`. It uses `renderRouter` from `expo-router/testing-library` with the real `app/_layout` and the four route modules plus `index`. `expo-constants` is mocked per test, and so is the session's api, with the status forced `signed-out`.
  - (a) Flag off, `initialUrl: '/welcome/dev'`: the dev title is absent, the pathname is not `/welcome/dev`, there is no `devSignIn.link` on welcome, and there is no banner.
  - (b) Flag on: the dev screen renders at `/welcome/dev` and the banner shows.
  - (c) Signed out at `/profile`: the welcome screen shows, not the profile.
  - (d) Signed in: the account bar links to the profile.
  - **Red first:** temporarily set the dev guard to `true` and run (a). It must fail. Restore it and record both runs in the changes log.
  - Why: task negative control ("with the flag off the dev sign-in screen is not reachable (test fails if it is)").
  - Success: all four pass with the guard in place. (a) fails with the guard forced open.
  - Validation: `npm test -w @cotraining/mobile -- routes`
- [ ] Step 6.4: Add negative control 2, `apps/mobile/lib/auth/no-async-storage.test.ts`:
  - (a) A source scan of every `.ts`, `.tsx`, `.js` and `.json` under `apps/mobile`, excluding `node_modules`, `dist`, `.expo` and this test file. Line endings are folded first. It fails on `@react-native-async-storage`, `AsyncStorage`, or a `localStorage` write.
  - (b) It reads `apps/mobile/package.json` and fails when any dependency names `async-storage`.
  - (c) It runs a full session flow (provider sign-in, refresh, sign-out) through `session.ts` with a virtual `jest.mock('@react-native-async-storage/async-storage')` spy. It asserts the spy's `setItem` was never called, and that `expo-secure-store`'s mock received both tokens.
  - **Red first:** add a scratch file `apps/mobile/lib/auth/__red.ts` importing `@react-native-async-storage/async-storage` and run the test. It must fail on (a). Delete the scratch file (`git status` shows it gone) and record both runs.
  - Why: task negative control ("tokens are never written to AsyncStorage (test fails if they are)"); research §Potential Next Research.
  - Success: it passes on the slice, and fails with the scratch import present.
  - Validation: `npm test -w @cotraining/mobile -- no-async-storage`

### [ ] Phase 7: Docs

<!-- parallelizable: true -->

- [ ] Step 7.1: Add `## W4 decisions (slice wp1-mobile-signin-profile, 2026-12-22)` to `docs/DECISIONS.md`, inserted directly before `## David's decisions`. It opens with "Taken unattended on the plan's recommendation; David may override any of them." Numbered entries:
  1. The layered auth module.
  2. Tokens only in SecureStore, `WHEN_UNLOCKED_THIS_DEVICE_ONLY`, never AsyncStorage (with the test that guards it).
  3. Single-flight refresh, write before use, and the residual reuse hazard on an app kill, which an API grace window would close and is David's.
  4. The 16+ flow: a 422 leads to screen 2, and the credential is held in memory only.
  5. Apple sign-in behind `COTRAINING_APPLE_SIGNIN=on`, the auto-applied plugin and the entitlement strip, and the introspect evidence.
  6. Google through `expo-auth-session`'s ID-token request, deprecated upstream, behind `EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID`. iOS only in this slice.
  7. The magic link is not on screen 1.
  8. The D8 dev sign-in: exactly `on` turns it on. Off in every profile by default, with an explicit `off` in development. A banner shows while it is on. **It must be off before any external release (W18).** The API's 404 guard is the second lock.
  9. The capability report is built and not sent until WP7 gives a push token.
  10. The profile surface at `/profile`, reached through the account bar.
  11. The timezone comes from `Intl`; `expo-localization` was not added.
  12. `docs/DEPLOY.md:41` and `services/api/AGENTS.md`'s "no dev sign-in screen yet" are superseded by this slice. They are not edited here (file ownership).
  - Why: task (a new W4 section; record the flag); `docs/DECISIONS.md:260` convention.
  - Success: one new section, and no other line of the file changed (`git diff docs/DECISIONS.md` shows only additions in that block).
  - Validation: `git diff --numstat docs/DECISIONS.md`
- [ ] Step 7.2: In `docs/RELEASE-IOS.md`:
  - Add a step after step 9, "Test sign-in for a TestFlight build (D8)". It covers:
    - adding `"EXPO_PUBLIC_DEV_SIGNIN": "on"` to the `env` of the profile David builds, usually `production` (steps 6-7);
    - building;
    - that the API side must also be on (`docs/DEPLOY.md` "The identity API's variables and the dev sign-in");
    - the banner the app shows;
    - removing the line and building again afterwards.
  - State plainly that it **must be off before any external release or store submission beyond internal testing (W18)**.
  - Add rows to Configuration for `EXPO_PUBLIC_DEV_SIGNIN` (default off), `COTRAINING_APPLE_SIGNIN` (default off: with it on the build carries the Sign in with Apple entitlement, so the App ID needs the capability) and `EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID` (default unset: the Google button says "not set up").
  - Write no value or id beyond what is already there.
  - Why: task (`docs/RELEASE-IOS.md` for the flag).
  - Success: the new text names all three variables, their defaults and the W18 rule.
  - Validation: `git diff docs/RELEASE-IOS.md` (manual read)
- [ ] Step 7.3: In `apps/mobile/AGENTS.md`, extend the Layout table (`features/auth`, `features/profile`, `lib/auth`, the new `lib/api` files, the new routes) and the Configuration table (the three new variables). Add one Boundaries line: tokens live only in `expo-secure-store`, and `no-async-storage.test.ts` guards it.
  - Why: CLAUDE.md non-negotiable 7 (docs ship with code); the AGENTS.md layout table would otherwise be wrong.
  - Success: the tables list every new directory and variable.
  - Validation: (manual verification)

### [ ] Phase 8: Validation

<!-- parallelizable: false -->

- [ ] Step 8.1: Stage this slice's files (`git -C <worktree> add` on the paths above, never `.agentfabrikken/` or `data/`). Then run project-wide validation:
  - Commands: `node scripts/check.mjs` (secret scan of the tracked tree and the staged diff, the scripts tests, mobile lint, typecheck and test, and the rest). Also `npm ls react` and `git grep -n -i -e "async-storage" -e AsyncStorage -- apps/mobile ':!apps/mobile/lib/auth/no-async-storage.test.ts'`, which must print nothing.
  - Success: exit 0. A step that failed in the Step 0.2 baseline for an environmental reason (Bicep CLI) is reported as such, never hidden.
- [ ] Step 8.2: Fix minor issues inline (lint, formatting, obvious type errors, a secret-scan hit on a fixture name).
- [ ] Step 8.3: For anything beyond minor (the entitlement strip not holding, `renderRouter` unable to load the layout, a dependency pulling in AsyncStorage), stop, document it in the changes log, and hand back to Review.

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole check is green with the slice staged. Command: `node scripts/check.mjs`. Traces to: task Verification.
- The dev route is unreachable with the flag off. Command: `npm test -w @cotraining/mobile -- routes`. Traces to: task negative control 1.
- Tokens never reach AsyncStorage, and both reach SecureStore. Command: `npm test -w @cotraining/mobile -- no-async-storage token-store`. Traces to: task negative control 2.
- The flag is off by default and in development; only exactly `on` turns it on. Command: `npm test -w @cotraining/mobile -- app.config`. Traces to: task (off by default and in the development profile).
- Without `COTRAINING_APPLE_SIGNIN=on`, the introspected entitlements lack `com.apple.developer.applesignin`. Command: `cd apps/mobile && npx expo config --type introspect --json`. Traces to: task (the build works while Apple is not configured).
- Concurrent 401s make one refresh call, and the rotated pair is written before reuse. Command: `npm test -w @cotraining/mobile -- session`. Traces to: W3 decisions 4, 19.
- da and en have the same keys. Command: `npm test -w @cotraining/mobile -- catalogues`. Traces to: task (da and en).
- No camera, push or notification plugin or permission. Command: `npm test -w @cotraining/mobile -- app.config` (D6 block). Traces to: D6 bounds.

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- An unconfigured build shows "Apple sign-in is not set up in this build yet" and the Google equivalent, and does not crash. How to verify: David installs a TestFlight build (his `eas build`, never an agent's) without `COTRAINING_APPLE_SIGNIN` and opens the app. Traces to: task.
- A TestFlight build with `EXPO_PUBLIC_DEV_SIGNIN=on` and the hosted API's dev sign-in on signs a synthetic `@example.test` tester in, shows the banner, and reaches Today and the profile. How to verify: David follows the new `docs/RELEASE-IOS.md` step. Traces to: task (D8 testing on TestFlight).
- Apple sign-in completes on a device once David enables the capability and builds with `COTRAINING_APPLE_SIGNIN=on`. How to verify: a device sign-in by David. Traces to: AC-1.1.
- The `docs/RELEASE-IOS.md` and `docs/DECISIONS.md` text states the W18 off rule plainly. How to verify: read the diff. Traces to: task.

## Testing

Characterisation first: Step 0.2 records the full check before any edit. The existing mobile suites must stay green unchanged: `HomeScreen.test.tsx`, `app.config.test.ts` (including its D6 block), `config.test.ts`, `health.test.ts`, the i18n and token tests. The suites added are jest-expo and React Native Testing Library, one test file per module, with every native module mocked (`expo-secure-store`, `expo-crypto`, `expo-apple-authentication`, `expo-auth-session/providers/google`, `expo-constants`) and every fetch injected. No test calls a network endpoint; addresses are `*.synthetic.test` and `*@example.test`.

The two task negative controls (Steps 6.3, 6.4) are each run red first by a temporary, recorded change, then green. The config flag tests run red before the implementation (Step 1.1). Fixture token values are built by a helper, never assigned as literals, so the secret scan stays quiet without an allowlist.

Why it was not caught: N/A - change: no defect; these are new behaviours with new tests.

## Falsifiable Verification

- With `EXPO_PUBLIC_DEV_SIGNIN` unset or anything but `on`, `/welcome/dev` cannot be reached and no link to it renders. Fails when: `routes.test.tsx` case (a) finds the dev title or the pathname `/welcome/dev`, or `app.config.test.ts` gets `extra.devSignIn === true` for `off`, `ON` or unset.
- The development profile does not enable the dev sign-in. Fails when: `eas.json` `build.development.env.EXPO_PUBLIC_DEV_SIGNIN` is anything but `off`, or the `app.config` test built from that env yields `devSignIn: true`.
- Tokens are stored only in `expo-secure-store`. Fails when: `no-async-storage.test.ts` finds an AsyncStorage import or dependency, the spy records a `setItem`, or `token-store.test.ts` sees a token passed without `WHEN_UNLOCKED_THIS_DEVICE_ONLY`.
- A refresh never runs twice concurrently, and the new pair is stored before use. Fails when: `session.test.ts` counts two `refreshTokens` calls for two concurrent 401s, or the retried request runs before `saveTokens` resolves.
- An unconfigured Apple build carries no Sign in with Apple entitlement. Fails when: `npx expo config --type introspect --json` without the flag lists `com.apple.developer.applesignin`.
- A 503 never signs the user out or reads as a bad credential. Fails when: `session.test.ts`'s 503 case clears the tokens or sets `signed-out`.
- A new user cannot finish sign-up without the 16+ confirmation. Fails when: `session.test.ts` reaches `signed-in` from an `age-required` answer without `confirmAge()`, or the repeated call does not carry `age_confirmed_16_plus: true` with the same raw nonce.
- No secret, id or key enters the repository. Fails when: `node scripts/secret-scan.mjs` reports a hit in the staged diff, or `git diff` adds a client id, team id or token value beyond the synthetic test values.

## Bug Class and Guard

N/A - change: no defect class is fixed; the guards for the task's two negative controls are Steps 6.3 and 6.4.

## Risks

- The auto-applied Apple plugin adds the entitlement even with the strip, because of mod ordering. Mitigation: the introspect check in Step 1.3 is the evidence. If it fails, stop and fall back to Open Decision 1's alternative; never ship a silent entitlement.
- `expo-auth-session`'s Google provider is deprecated upstream. Mitigation: it is behind a port (`providers/google.ts`), so a native module can replace it without touching the screens. W4 decision 6 records it. It is unreachable until David creates a client id.
- Rotation reuse: an app killed between the refresh response and the SecureStore write presents a used token at the next launch, and the API revokes the family (W3 decision 19, F-m14). Mitigation: single flight and write before use shrink the window. The user just signs in again. A grace window is an API change and David's (W4 decision 3).
- `renderRouter` with the real layout may need `expo-router` mocks that jest-expo lacks. Mitigation: Step 8.3 says stop and hand back. Do not replace the route test with a weaker assertion.
- The secret scan trips on test fixture names. Mitigation: the helper-built values and neutral names (Standards).
- A later wave forgets to drop the dev flag before an external release. Mitigation: the banner on every screen while it is on, the W18 line in both docs, and the API's own guard.
- `Intl` returns an empty or unknown zone on some devices. Mitigation: `deviceTimeZone()` returns `undefined` (the API defaults to Copenhagen), and the profile lets the user correct it. A 422 is shown and the old value kept.

## Open Decisions (resolve before implementing)

Resolved unattended on the recommendation and logged in W4 decisions; David may override at the plan gate.

1. **Keeping the Apple entitlement out of an unconfigured build.** Recommended: an in-file strip plugin plus the explicit plugin when `COTRAINING_APPLE_SIGNIN=on`, proven by introspect (Step 1.3). Fallback if the strip does not hold: accept the entitlement always, and let EAS's managed credentials sync the capability on David's App ID at his next build. That is his account change, so it would be his decision. Impact if deferred: the unconfigured build may fail signing or silently enable a capability.
2. **How David turns the dev sign-in on.** Recommended: one env line in the profile he builds. No profile sets it; development is explicitly `off`; there is a banner while on; only exactly `on` counts. Rejected: a fourth EAS profile (research Alternative E: weaker API-address check). Impact if deferred: none for the code; the docs say how.
3. **The device-capability report.** Recommended: build the pure report and the typed call, and send nothing until WP7 supplies a push token (research Open Decision 1 (a)). No device section on the profile. Impact if deferred: AC-1.4's device half completes in WP7.
4. **The Google library.** Recommended: `expo-auth-session`'s ID-token request now (it is SDK-versioned, carries the raw nonce and needs no native plugin), iOS only, behind the client id variable. A native Google module is a later swap behind the same port. Impact if deferred: Google sign-in stays "not set up" until David creates the client id anyway (W3 decision 13).
5. **The profile surface.** Recommended: `/profile` reached from an account bar in the layout (not an edit to `features/home`), with display name, language, timezone and sign-out (research Open Decision 5). Impact if deferred: none; it can move into Today's header later.
6. **The stale sentence in `docs/DEPLOY.md:41` and `services/api/AGENTS.md`** ("The mobile app has no dev sign-in screen yet"). Recommended: allow a one-line edit to each in a follow-up, or in this slice if David extends file ownership. Until then W4 decision 12 records the supersession. Impact if deferred: a reader of DEPLOY.md is told the app lacks a screen it has.
7. **The 16+ step for the dev sign-in.** Recommended: its own toggle on the dev screen, since the dev call requires the flag (research Open Decision 4). The provider path uses screen 2. Impact if deferred: none.

## Out of Scope

- The magic link on screen 1, and its deep link. Reason: UX-SPEC puts no magic link on any screen, and the only email sender never sends the link (W3 decision 8; research).
- Sending `POST /v1/me/devices`. Reason: it needs a push token, and push code is D6-locked (research Open Decision 1).
- Android Google sign-in and an Android client id. Reason: TestFlight (iOS) is the only build in use. The port allows it later.
- A native Google Sign-In module. Reason: the deprecation is noted, and the port keeps the swap cheap (Open Decision 4).
- Any edit under `services/`, `infra/`, `packages/`, `features/home/` or `lib/tokens/`. Reason: task file ownership.
- Shared components (camera-live pill, pact band). Reason: not on this branch; the task says not to depend on them.
- `eas build`, `eas submit`, `eas init`, and any cloud or remote call. Reason: D6 bounds; `apps/mobile/AGENTS.md` Boundaries.
- Enabling the dev sign-in on the hosted API, and enabling the Apple capability on the App ID. Reason: David's configuration acts (W3 decision 9; RELEASE-IOS).
- An API refresh grace window. Reason: an API change and David's decision (W3 decision 19).
