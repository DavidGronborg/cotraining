<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp1-identity-api-r3 | agent: implement:wp1-mobile-signin-profile -->
# Changes: wp1-mobile-signin-profile (WP1 mobile: sign-in, 16+, profile, secure tokens, D8 dev sign-in)

**Related plan:** `.rpi-tracking/plans/2026-12-22/wp1-mobile-signin-profile-plan.md`
**Research:** `.rpi-tracking/research/2026-12-22/wp1-mobile-signin-profile-research.md`
**Implementation date:** 2026-12-26 (artefact dated 2026-12-22, the run's date)
**Cadence:** run-to-handoff (unattended, wf-wave)
**Rework:** round 2 (2026-12-26), work list `.rpi-tracking/reviews/2026-12-22/wp1-mobile-signin-profile-review.md` (F-M1, F-M2, F-m1 to F-m7); see `## Rework 2`.
**Repo:** cotraining (external), worktree `C:/dev/af-wt/wp1-mobile-signin-profile`, branch `run/wp1-mobile-signin-profile`, HEAD `e4b5a90`. Commands from the repo's `CLAUDE.md` and `apps/mobile/AGENTS.md`. No subagent was used: the whole plan ran in this agent's context (no Agent tool in a workflow role).

## Summary

The Expo app now signs in. Screen 1 (`/welcome`) offers Sign in with Apple and Google, each behind its configuration. While neither is configured it says so in plain words, never with a dead button. Screen 2 (`/welcome/age`) takes the 16+ confirmation when the API answers 422 `age_confirmation_required`, holding the provider credential in memory only. The profile (`/profile`, reached from an account link while signed in) reads and updates the display name, language and timezone, and signs out. Tokens live only in the Keychain (`expo-secure-store`, `WHEN_UNLOCKED_THIS_DEVICE_ONLY`). Refresh is single flight and writes the rotated pair before use. A 503 or a network failure never signs the user out. The device-capability report is built and typed, and not sent until WP7 supplies a push token. The D8 test sign-in (`/welcome/dev`, `POST /v1/auth/dev`, synthetic `@example.test` address and passphrase) exists only when `EXPO_PUBLIC_DEV_SIGNIN=on`: off by default, explicitly `off` in the development profile, with a visible strip on every screen while on. Both task negative controls are tests that were run red first. One finding from plan time held and was proven: Expo's prebuild auto-applies the Apple plugin, so `app.config.ts` strips the Sign in with Apple entitlement unless `COTRAINING_APPLE_SIGNIN=on`. The introspect evidence is below. `node scripts/check.mjs` exits 0 with the slice staged (18 of 18 steps, 361 mobile tests).

Rework round 2 closed all nine review findings. Sign-out now waits for a refresh in flight, and a refresh overtaken by a sign-out stores nothing (F-M1). A new `TopChrome` frame takes the top safe-area inset, so the test sign-in strip and the account bar sit below the iOS status bar (F-M2). The Google button locks while an Apple sign-in runs (F-m1). RELEASE-IOS step 11 and W4 decision 8 now turn the dev flag on as an expo.dev environment variable, never in `eas.json`, and say why (F-m2). The no-async-storage runtime part uses the production `defaultDeps.tokens` (F-m3). New tests cover the expiry-margin edge (F-m4) and the display-name save (F-m5). The dev route guard is signed-out or loading only (F-m6). The unused `signInApple` and `signInGoogle` wrappers are gone (F-m7). Each new test was run red first against a temporary revert. `node scripts/check.mjs` exits 0 with the slice staged (18 of 18 steps, 371 mobile tests in 28 suites).

## Changes

### Added

- `apps/mobile/lib/api/http.ts`, `http.test.ts`: typed JSON calls, the `ApiError` kinds (401 `unauthorized`, 404 `not-found`, 422 `age-required` or `invalid`, 503 `unavailable`, `network`, `http`, `shape`), and `withAuth` (refresh first when there is no live access token; one refresh and one retry on a 401, never a second).
- `apps/mobile/lib/api/auth.ts`, `auth.test.ts`: `signInWithProviderToken` (the plan's `signInApple` and `signInGoogle` wrappers were dropped in rework 2, F-m7), `signInDev`, `refreshTokens`, `signOut`, with bodies typed from `@cotraining/contracts` and a token-pair shape check.
- `apps/mobile/lib/api/me.ts`, `me.test.ts`: `getMe`, `updateMe`, `registerDevice` (not called) and `removeDevice`.
- `apps/mobile/lib/auth/token-store.ts`, `token-store.test.ts`: `saveTokens`, `loadTokens` and `clearTokens` over `expo-secure-store` only, refresh token first.
- `apps/mobile/lib/auth/nonce.ts`, `nonce.test.ts`: `rawNonce()` (32 random bytes as hex), `sha256Hex()`, `makeNonce()`.
- `apps/mobile/lib/auth/flags.ts`, `flags.test.ts`: `devSignInEnabled()`, `appleSignInConfigured()` and `googleIosClientId()` from `Constants.expoConfig.extra`. Only a boolean `true` counts.
- `apps/mobile/lib/auth/device-zone.ts`, `device-zone.test.ts`: `deviceTimeZone()` from `Intl`, `undefined` when empty or throwing.
- `apps/mobile/lib/auth/capability.ts`, `capability.test.ts`: `capabilityReport()` and `deviceReport()`, with no push token and strings capped at 200 characters.
- `apps/mobile/lib/auth/session.ts`, `session.test.ts`: the Zustand session (`createSessionStore(deps)`, `useSession`). It covers bootstrap, provider sign-in, the 16+ retry, the dev sign-in, single-flight refresh, `loadMe`, `updateProfile` and `signOut`.
- `apps/mobile/lib/auth/providers/apple.ts`, `apple.test.ts`: `appleAvailability()` and `signInWithApple()`. Apple gets the hashed nonce and the API the raw one; a cancel maps to `cancelled`.
- `apps/mobile/lib/auth/providers/google.ts`, `google.test.ts`: `googleAvailability()` and `useGoogleSignIn()` (the expo-auth-session ID-token request with the raw nonce).
- `apps/mobile/lib/auth/no-async-storage.test.ts`: negative control 2, in three parts: a source scan, a dependency check, and a full session that never writes to a plaintext store.
- `apps/mobile/lib/testing/fixtures.ts`: synthetic test fixtures (`opaque()`, `response()`, `pair()`, `me()`). No app module imports it.
- `apps/mobile/features/auth/ui.tsx`: shared controls (`ActionButton`, `Checkbox`, `Field`, `ErrorText`, `Screen`) and styles, all from `lib/theme`.
- `apps/mobile/features/auth/WelcomeScreen.tsx`, `WelcomeScreen.test.tsx`: screen 1.
- `apps/mobile/features/auth/AgeScreen.tsx`, `AgeScreen.test.tsx`: screen 2.
- `apps/mobile/features/auth/DevSignInScreen.tsx`, `DevSignInScreen.test.tsx`: the D8 test sign-in.
- `apps/mobile/features/auth/DevSignInBanner.tsx`: the "Test sign-in is on" strip.
- `apps/mobile/features/auth/routes.test.tsx`: negative control 1 (the real layout and route modules under `expo-router/testing-library`).
- `apps/mobile/features/profile/ProfileScreen.tsx`, `ProfileScreen.test.tsx`: the profile.
- `apps/mobile/features/profile/AccountBar.tsx`: the profile link while signed in.
- `apps/mobile/app/welcome/index.tsx`, `app/welcome/age.tsx`, `app/welcome/dev.tsx`, `app/profile.tsx`: re-export routes.
- `apps/mobile/features/auth/TopChrome.tsx`, `TopChrome.test.tsx` (rework 2, F-M2): the top frame with the safe-area inset, holding the strip and the account bar.

### Modified

- `apps/mobile/app.config.ts`: adds `extra.devSignIn` (exactly `on`), `extra.appleSignIn`, `extra.googleIosClientId` (a strict-mode refusal of a malformed id) and the reversed-id URL scheme. Adds the plugins `expo-secure-store` (`faceIDPermission: false`) and `expo-web-browser`, and `expo-apple-authentication` only when the Apple flag is on. When it is off, an entitlements mod strips `com.apple.developer.applesignin` (`withoutAppleSignIn`, `stripAppleSignInEntitlement`). The header comment lists the new variables. The file still imports no repository file.
- `apps/mobile/app.config.test.ts`: tests for the dev flag (values, the development profile read from `eas.json`, no other profile sets it), the Apple flag and strip, and the Google id and scheme. The D6 block is unchanged and green.
- `apps/mobile/eas.json`: `"EXPO_PUBLIC_DEV_SIGNIN": "off"` in `build.development.env`.
- `apps/mobile/app/_layout.tsx`: bootstraps the session once, adds the `Stack.Protected` guards (signed-in: `index`, `profile`; signed-out or loading: `welcome/index`; age-needed: `welcome/age`; `devSignInEnabled() && !signedIn`: `welcome/dev`), the strip, the account bar and a loading overlay. `QueryClientProvider` and `StatusBar` are kept.
- `apps/mobile/lib/i18n/da.ts`, `en.ts`: adds `auth.*`, `devSignIn.*`, `profile.*` and `account.profile`. No key name contains token, secret, password or pwd.
- `apps/mobile/package.json`, `package-lock.json`: via `npx expo install expo-secure-store expo-apple-authentication expo-crypto expo-auth-session expo-web-browser` (resolved `~58.0.4`, `~58.0.3`, `~58.0.9`, `~58.0.21`, `~58.1.0`).
- `apps/mobile/AGENTS.md`: the overview, the Layout table (`features/auth`, `features/profile`, `lib/auth`, the new `lib/api` files, the routes, `lib/testing`), three Configuration rows, and one Boundaries line on token storage.
- `docs/DECISIONS.md`: one new section, `## W4 decisions (slice wp1-mobile-signin-profile, 2026-12-22)`, with 13 entries, inserted before `## David's decisions`. It is additions only (`git diff --numstat`: 18 0).
- `docs/RELEASE-IOS.md`: step 11 "Test sign-in for a TestFlight build (D8)" with the W18 off rule, three Configuration rows, and two Troubleshooting lines.
- Rework 2 modified, besides the new files: `lib/auth/session.ts` and `session.test.ts`, `app/_layout.tsx`, `features/auth/WelcomeScreen.tsx` and its test, `features/auth/routes.test.tsx`, `features/profile/ProfileScreen.test.tsx`, `lib/auth/no-async-storage.test.ts`, `lib/api/auth.ts` and `auth.test.ts`, `apps/mobile/AGENTS.md` (the `TopChrome` entry), `docs/RELEASE-IOS.md` (step 11.2 to 11.4 and the Configuration row) and `docs/DECISIONS.md` (one sentence of W4 decision 8). The rows are in `## Rework 2`.

### Removed

- None.

## Validation

### Phase 0: Install and baseline

- `npm ci` and `uv sync --project services/api`: pass.
- `node scripts/check.mjs --keep-going` (baseline before any edit): pass, all 18 steps green, `infra verify` included (a Bicep CLI is present).
- `npx expo install …` (from `apps/mobile`): pass. It printed `{"plugins":["expo-secure-store","expo-web-browser"]}`, which it could not write into the dynamic config; both were added by hand in Step 1.2.
- `npm ls react`: one copy, 19.3.0 (every other entry `deduped`). `npm ls @react-native-async-storage/async-storage`: `(empty)`.

### Phase 1: App config flags

- `npm test -w @cotraining/mobile -- app.config` before the implementation: **red as planned**, 21 failed and 97 passed. After: 118 of 118 pass.
- Introspect, run from `apps/mobile` with `npx expo config --type introspect --json`, three runs:
  - flag unset: `ios.entitlements` is `{}`, no `NSFaceIDUsageDescription`, `scheme` is `"cotraining"`;
  - `COTRAINING_APPLE_SIGNIN=on`: `ios.entitlements` is `{"com.apple.developer.applesignin":["Default"]}`;
  - negative control, the strip removed temporarily and the flag unset: `{"com.apple.developer.applesignin":["Default"]}`. This proves the auto-applied plugin writes the entitlement and the strip removes it. The file was restored from a copy, and `grep` confirmed the strip line was back.
- The strip was re-checked after it moved from the `plugins` list onto the config (see Additional or Deviating Changes): off gives `{}`, on gives `{"com.apple.developer.applesignin":["Default"]}`.
- `git diff --stat apps/mobile/eas.json`: 2 insertions and 1 deletion. The deletion is the comma JSON needs after the previous last key.

### Phase 2: API layer

- `npm test -w @cotraining/mobile -- lib/api`: pass, 38 of 38. 503 maps to `unavailable`, never `unauthorized`.
- `npm run typecheck -w @cotraining/mobile`: pass.

### Phase 3: Auth core

- `npm test -w @cotraining/mobile -- lib/auth`, which covers token-store, nonce, flags, device-zone and capability: pass, 31 of 31.
- `npm test -w @cotraining/mobile -- session`: pass, 21 of 21. Two concurrent 401s make one refresh call. The order is `getMe(access-1)`, then `save(access-2)`, then `getMe(access-2)`. The 422 goes to age and on to success with the same nonce and `true`. An expired credential goes to `signed-out` with `auth.error.expired`. A 503 keeps the tokens. Sign-out clears even when logout fails.
- `npm test -w @cotraining/mobile -- providers`: pass, 13 of 13.

### Phase 4: Copy

- `npm test -w @cotraining/mobile -- catalogues`: pass (key parity, no empty leaf). `npm run typecheck`: pass (`en: typeof da`).

### Phase 5: Screens

- `npm test -w @cotraining/mobile -- features catalogues`: pass, 36 of 36 (WelcomeScreen, AgeScreen, DevSignInScreen, ProfileScreen, HomeScreen, catalogues).

### Phase 6: Routes and the two negative controls

- `npm test -w @cotraining/mobile -- routes`: pass, 8 of 8. With `extra.devSignIn` `false`, unset or the string `'on'`, a start at `/welcome/dev` lands on the welcome screen. In each case there is no dev screen, no link and no strip. With the flag on, the dev screen renders and the strip shows. Signed out, `/profile` shows the welcome screen. Signed in, the account link shows over Today. Signed in with the flag on, `/welcome/dev` is not reachable.
- **Red first, negative control 1:** with the dev guard forced to `true || (...)` in `app/_layout.tsx`, the run was `routes -t "cannot be reached"`: **3 failed**, 5 skipped. `_layout.tsx` was restored from a copy (`grep -c "guard={true"` gives 0), and the full run then passed 8 of 8.
- `npm test -w @cotraining/mobile -- no-async-storage`: pass, 3 of 3.
- **Red first, negative control 2:** with the scratch file `apps/mobile/lib/auth/__red.ts` importing `@react-native-async-storage/async-storage`, the run gave **1 failed** (part (a), listing `lib/auth/__red.ts: /@react-native-async-storage/` and `/AsyncStorage/`) and 2 passed. The scratch file was deleted (`git status` no longer lists it), and the test passed 3 of 3 again.
- `npm run lint -w @cotraining/mobile`: pass after two unused `eslint-disable` lines were removed from `app.config.test.ts`.

### Phase 7: Docs

- `git diff --numstat docs/DECISIONS.md`: `18 0`, additions only, in the one new section.
- `docs/RELEASE-IOS.md` was read: it names `EXPO_PUBLIC_DEV_SIGNIN`, `COTRAINING_APPLE_SIGNIN` and `EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID`, their defaults, and the W18 off rule in bold.

### Phase 8: Project-wide validation

- `git add apps/mobile docs/DECISIONS.md docs/RELEASE-IOS.md package-lock.json` (51 files staged; no `.agentfabrikken/` and no `data/` exist in this repo). Then `node scripts/check.mjs`: **exit 0**, all 18 steps ok (`--fast`). The steps: secret scan (tracked tree and staged diff), scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest, scan, contracts, mobile lint, mobile typecheck, mobile test (27 suites, 361 tests), web lint, web typecheck, web test, web build. The log has no `console.error`, `console.warn` or act warning.
- `npm ls react`: one copy.
- `git grep -n -i -e "async-storage" -e AsyncStorage -- apps/mobile ':!apps/mobile/lib/auth/no-async-storage.test.ts'`: no source hit. The only hits are two lines in `apps/mobile/AGENTS.md` that name the guard test file itself (see Additional or Deviating Changes).
- `git grep -n registerDevice apps/mobile`: only `lib/api/me.ts` and `lib/api/me.test.ts`.
- `npm run export:ios -w @cotraining/mobile` (extra, not in the plan): pass. Metro bundles the new packages; the output goes to `apps/mobile/dist`, which is ignored.

### Rework 2 (2026-12-26)

- `npm test -w @cotraining/mobile -- WelcomeScreen`: pass, 11 of 11. **Red first:** with `locked={false}`, 1 failed (the new lock test). Restored from a copy, and `grep` confirmed the line.
- `npm test -w @cotraining/mobile -- session`: pass, 24 of 24. **Red first:** with `generation += 1` and the wait loop commented out, 1 failed (sign-out with a refresh in flight). With `EXPIRY_MARGIN_MS = 0`, 1 failed (the margin edge). Restored from a copy each time, and `grep` confirmed it.
- `npm test -w @cotraining/mobile -- routes`: pass, 9 of 9. **Red first:** with the dev guard back at `!signedIn`, 1 failed (the age-needed case). Restored.
- `npm test -w @cotraining/mobile -- TopChrome`: pass, 3 of 3. **Red first:** without `paddingTop: insets.top`, 3 failed. Restored.
- `npm test -w @cotraining/mobile -- no-async-storage`: pass, 3 of 3. **Red first:** with `defaultDeps.tokens` wired to an in-memory plaintext store in `session.ts`, part (c) failed. Before rework 2 that wiring passed. Restored.
- `npm test -w @cotraining/mobile -- ProfileScreen`: pass, 8 of 8. **Red first:** saving the untrimmed name, 1 failed. Restored.
- `npm test -w @cotraining/mobile -- lib/api`: pass, 38 of 38. `npm run typecheck` and `npm run lint` (`--max-warnings 0`): pass.
- `git add apps/mobile docs/DECISIONS.md docs/RELEASE-IOS.md`, then `node scripts/check.mjs`: **exit 0**, all 18 steps ok (`--fast`), with 28 suites and 371 mobile tests. pytest passed this time. The log has no `console.error`, `console.warn` or act warning. `git diff --cached --stat -- services infra packages` is empty.

### Manual verification (pending human)

- An unconfigured build shows "Log ind med Apple er ikke sat op i denne version endnu." and the Google equivalent, and does not crash. How to verify: David installs a TestFlight build without `COTRAINING_APPLE_SIGNIN` (his own `eas build`, never an agent's) and opens the app. Status: **pending human verification**.
- A TestFlight build with `EXPO_PUBLIC_DEV_SIGNIN=on`, and the hosted API's dev sign-in on, signs a synthetic `@example.test` tester in, shows the strip, and reaches Today and the profile. How to verify: David follows `docs/RELEASE-IOS.md` step 11. Status: **pending human verification**.
- Apple sign-in completes on a device once David enables the capability and builds with `COTRAINING_APPLE_SIGNIN=on`. How to verify: David signs in on a device. Status: **pending human verification**.
- The text of `docs/RELEASE-IOS.md` and `docs/DECISIONS.md` states the W18 off rule plainly. How to verify: read the diff (W4 decision 8, RELEASE-IOS step 11 and its Configuration row). Status: **pending human verification**.

## Rework 2

Work list: `.rpi-tracking/reviews/2026-12-22/wp1-mobile-signin-profile-review.md`, all nine findings. No path that was dirty at the start and that this round did not write was restored, reverted or deleted.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT24, RT9) | `apps/mobile/lib/auth/session.ts`, `lib/auth/session.test.ts` | `signOut` increments a session `generation` and then waits for every refresh in flight (`while (inflight) await inflight.catch(...)`) before it loads, logs out and clears. A refresh checks the generation after its load and after the API answers. If the generation changed, it throws `SignedOutDuringRefresh`, a plain `Error` rather than an `ApiError`, so `authed` does not sign out a second time or set the "expired" notice. It never calls `save`. Logout then sends the spent refresh token. The API revokes a family from any of its tokens (`commands.py` `logout` finds the row by digest and revokes its family), so the rotated pair, which was never stored, is dead on the server. New test: a refresh is held open across `signOut()`. The test asserts no clear before the release, no save of the rotated pair, an empty store, logout with `refresh-1`, and `signed-out` with no notice. |
| F-M2 (RT4) | `apps/mobile/features/auth/TopChrome.tsx` (new), `TopChrome.test.tsx` (new), `app/_layout.tsx`, `apps/mobile/AGENTS.md` | One frame at the top of the layout takes `useSafeAreaInsets().top` as its top padding and holds `DevSignInBanner` and `AccountBar`. While the flag is on, the frame is the strip's ink colour, so the strip reads as one band from the top edge. Otherwise it is the ground colour. The frame also pads the screens below when neither bar shows (signed out, flag off). `expo-router`'s `ExpoRoot` already provides the `SafeAreaProvider`. The test mocks the insets (top 59) and checks the padding and colour in three states. Not checked on a device. |
| F-m1 (RT5) | `apps/mobile/features/auth/WelcomeScreen.tsx`, `WelcomeScreen.test.tsx` | `GoogleButton` takes `locked={busy !== null}` and is disabled while any provider sign-in runs. The test checks that the button is enabled, then disabled while Apple is busy, then enabled again after a cancel. |
| F-m2 (RT8) | `docs/RELEASE-IOS.md`, `docs/DECISIONS.md` | Step 11.2 now sets `EXPO_PUBLIC_DEV_SIGNIN=on` as an expo.dev environment variable of the built environment. It says plainly that putting the variable in `eas.json` makes `app.config.test.ts`, and with it `node scripts/check.mjs` and the pre-commit run, fail on purpose. Step 11.3 says how to recognise a build that missed the variable. Step 11.4 deletes the variable. The Configuration row and W4 decision 8 say the same. The test is unchanged: it is the guard. |
| F-m3 (RT15) | `apps/mobile/lib/auth/no-async-storage.test.ts` | Part (c) no longer rebuilds `tokens`. It spreads `defaultDeps`, so it exercises the production wiring. The now-unused `token-store` import is gone. |
| F-m4 (RT16) | `apps/mobile/lib/auth/session.test.ts` | Two edge tests: `expiresAt = NOW + 30_000` refreshes first, and `NOW + 30_001` uses the stored token. |
| F-m5 (RT17) | `apps/mobile/features/profile/ProfileScreen.test.tsx` | Two tests: a changed name is saved trimmed and alone, and an unchanged or blank name sends nothing. |
| F-m6 (RT26) | `apps/mobile/app/_layout.tsx`, `features/auth/routes.test.tsx` | The dev route's guard is `devSignInEnabled() && signedOut`, where `signedOut` is `signed-out` or `loading`, the same states as the welcome route. It is no longer open in `age-needed`. New route test: with the flag on and `age-needed` holding a credential, `/welcome/dev` lands on screen 2. The test stubs `bootstrap`, and `beforeEach` restores the real one. |
| F-m7 (RT28) | `apps/mobile/lib/api/auth.ts`, `lib/api/auth.test.ts` | Dropped `signInApple` and `signInGoogle`. No app code called them. The API test now calls `signInWithProviderToken` for both providers. |

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | `npm ci`, `uv sync --project services/api` |
| Step 0.2 | `[x]` | baseline: all 18 steps green |
| Step 0.3 | `[x]` | five packages via `npx expo install`; one react; no async-storage |
| Step 1.1 | `[x]` | `app.config.test.ts`, red: 21 failed |
| Step 1.2 | `[x]` | `app.config.ts` flags |
| Step 1.3 | `[x]` | entitlement strip; introspect evidence off, on, and with the strip removed |
| Step 1.4 | `[x]` | `eas.json` development `env` |
| Step 2.1 | `[x]` | `lib/api/http.ts` and its test |
| Step 2.2 | `[x]` | `lib/api/auth.ts` and its test |
| Step 2.3 | `[x]` | `lib/api/me.ts` and its test |
| Step 3.1 | `[x]` | `lib/auth/token-store.ts` and its test |
| Step 3.2 | `[x]` | `lib/auth/nonce.ts` and its test |
| Step 3.3 | `[x]` | `lib/auth/flags.ts`, `device-zone.ts` and their tests |
| Step 3.4 | `[x]` | `lib/auth/capability.ts` and its test |
| Step 3.5 | `[x]` | `lib/auth/session.ts` and its test |
| Step 3.6 | `[x]` | `lib/auth/providers/apple.ts`, `google.ts` and their tests |
| Step 4.1 | `[x]` | `lib/i18n/da.ts`, `en.ts` |
| Step 5.1 | `[x]` | `features/auth/WelcomeScreen.tsx` and its test |
| Step 5.2 | `[x]` | `features/auth/AgeScreen.tsx` and its test |
| Step 5.3 | `[x]` | `features/auth/DevSignInScreen.tsx` and its test |
| Step 5.4 | `[x]` | `features/auth/DevSignInBanner.tsx`, `features/profile/AccountBar.tsx` |
| Step 5.5 | `[x]` | `features/profile/ProfileScreen.tsx` and its test |
| Step 6.1 | `[x]` | four re-export routes |
| Step 6.2 | `[x]` | `app/_layout.tsx` guards |
| Step 6.3 | `[x]` | `features/auth/routes.test.tsx`; red 3 failed, then green 8 of 8 |
| Step 6.4 | `[x]` | `lib/auth/no-async-storage.test.ts`; red 1 failed, then green 3 of 3 |
| Step 7.1 | `[x]` | `docs/DECISIONS.md` W4 section |
| Step 7.2 | `[x]` | `docs/RELEASE-IOS.md` step 11 and rows |
| Step 7.3 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 8.1 | `[x]` | `node scripts/check.mjs` exits 0 with the slice staged |
| Step 8.2 | `[x]` | minor fixes: two unused eslint-disable lines, `StyleSheet.absoluteFill`, the `mods` cast in a test |
| Step 8.3 | `[x]` | nothing beyond minor: the strip holds, `renderRouter` loads the real layout, no dependency brings in a plaintext store |
| Step 8.4 (added) | `[x]` | `lib/testing/fixtures.ts` and `features/auth/ui.tsx`; see Additional or Deviating Changes |
| Rework 2 (added) | `[x]` | F-M1, F-M2, F-m1 to F-m7; see `## Rework 2` |

## Additional or Deviating Changes

- **The strip is registered on the config, not in `plugins`.**
  - Reason: `ExpoConfig['plugins']` is typed as strings and tuples only, so a function plugin in the list fails `tsc` (TS2322). `buildConfig` instead returns `stripAppleSignInEntitlement(config)` when the flag is off. An entitlements mod registered on the config before the plugins list is applied runs after every plugin's mod, and that includes the auto-applied Apple plugin. The introspect runs above prove it.
  - Effect on tests: the test checks `mods.ios.entitlements` and the pure `withoutAppleSignIn`, not a plugin name.
  - Trace: Step 1.3.
- **The `expo-secure-store` and `expo-web-browser` plugins were added to `plugins`.**
  - Reason: `npx expo install` asked for them and cannot edit a dynamic config. `expo-secure-store` takes `faceIDPermission: false`, so the build declares no Face ID usage string (introspect shows no `NSFaceIDUsageDescription`). Neither plugin adds a camera, microphone, photo or push permission, and the D6 block passes.
  - Trace: Step 0.3 and Step 1.2.
- **`eas.json` shows one modified line besides the added one.**
  - Reason: the comma JSON needs after the previous last key. No other key changed.
  - Trace: Step 1.4.
- **Two shared files the plan did not list.**
  - `apps/mobile/lib/testing/fixtures.ts` holds the test helpers (`opaque()` keeps the secret scan quiet, as the plan's Standards ask). `apps/mobile/features/auth/ui.tsx` holds the button, checkbox, field and screen frame that four screens share.
  - Reason: no duplicated styles across the screens. Both are inside the slice's ownership.
  - Trace: Steps 2.1 and 5.1 to 5.5.
- **API function names.**
  - `lib/api/auth.ts` exports `signInWithProviderToken(baseUrl, provider, body)`, which the session uses, plus the plan's `signInApple` and `signInGoogle` as thin wrappers.
  - Trace: Step 2.2.
- **Outcomes, not throws.**
  - The session's sign-in and profile actions return `{ ok } | { ok: false, kind }` instead of throwing, so each screen maps the kind to copy without a try block.
  - `signInWithProvider` returns `{ ok: true }` for the age-needed branch too; the layout guard then routes to screen 2.
  - A bootstrap whose profile read fails with 503 or a network error stays `signed-in`, keeps the tokens and sets the notice. The profile screen then reads the profile itself (`loadMe`, with a retry button).
  - Trace: Steps 3.5 and 5.5.
- **Access-token expiry is checked before a call.**
  - A stored access token within 30 seconds of `expiresAt` counts as absent, so `withAuth` refreshes first instead of waiting for a 401. This is what the stored `expiresAt` and the injected clock exist for.
  - Trace: Steps 2.1 and 3.5.
- **The Google nonce is one per mounted hook.**
  - `useGoogleSignIn` keeps one raw nonce for the hook's life, because the request is built with it when the hook loads. The welcome screen unmounts on success, so a new visit gets a new nonce.
  - Trace: Step 3.6.
- **Extra copy keys beyond the plan's list.**
  - `auth.loading`, `auth.provider.{apple,google}` (the interpolated provider name), `devSignIn.{lead,back,error.age}`, and `profile.{displayNameEmpty,loading,error.load}`. No key name trips the secret-scan pattern.
  - Trace: Step 4.1.
- **RELEASE-IOS step number.**
  - The test sign-in step is step 11, after the existing step 10 (development build), not inserted after step 9, so no existing step was renumbered. W4 decision 8 cites step 11.
  - Trace: Step 7.2.
- **The Step 8.1 `git grep` has two hits outside source.**
  - Both are in `apps/mobile/AGENTS.md`, which names `lib/auth/no-async-storage.test.ts`, as Step 7.3 requires.
  - The test's own source scan covers `.ts`, `.tsx`, `.js` and `.json`, not Markdown. It passes, and so does the only source comment that mentioned the store, in `token-store.ts`, now reworded.
  - Trace: Steps 7.3 and 8.1.
- **Extra verification:** `npm run export:ios` bundles the app with the new packages. Trace: out-of-band.
- **Rework 2: the dev guard keeps `loading` (F-m6).**
  - Reason: the review suggested signed-out only. With signed-out only, a cold start at `/welcome/dev` with the flag on is redirected while the Keychain is read, and the existing positive route test failed (1 of 8). `loading` is the welcome route's own guard, and it never holds a credential. `age-needed`, the state the finding named, is closed.
  - Trace: F-m6.
- **Rework 2: the inset sits in a new `TopChrome`, not in the banner and bar themselves (F-M2).**
  - Reason: one place takes the inset whichever bar is showing, including neither. The banner's ink fills the inset while the flag is on.
  - Trace: F-M2.
- **STATUS.json was not written.**
  - STAGE-INPUT `writes` is `**` in a worktree of the external repository, which has no `delivery/` folder. The task says "Do not edit anything in the platform repository", so no `delivery/<slug>/STATUS.json` was created or changed.
  - Trace: out-of-band (agent procedure, step 6).

## Blockers

None.

## Release Summary

After rework 2 there are 53 staged files: the 51 below plus `features/auth/TopChrome.tsx` and its test. Originally there were 51 staged files: 5 modified in `apps/mobile` source and config, 2 catalogues, `apps/mobile/package.json`, the root `package-lock.json`, 3 docs, and about 38 new files under `apps/mobile`. Nothing under `services/`, `infra/`, `packages/`, `features/home/` or `lib/tokens/` changed. There is no schema change, no migration, no cloud call, no remote and no `eas` command.

For David (operator notes):

- **Unconfigured builds.** A TestFlight build made today opens on the sign-in screen. Neither provider is configured, and both say so plainly. Signing in needs one of two things:
  - the D8 test sign-in: the API side per `docs/DEPLOY.md`, plus `EXPO_PUBLIC_DEV_SIGNIN=on` as an expo.dev environment variable per `docs/RELEASE-IOS.md` step 11 (never in `eas.json`: the profile test fails on it); or
  - Apple: the Sign in with Apple capability on the App ID, plus `COTRAINING_APPLE_SIGNIN=on`.
- **The W18 rule.** The test sign-in must be off before any external release or store submission beyond internal testing. While it is on, every screen shows the strip "Test-login er slået til".
- **Google** stays "not set up" until David creates the iOS client id and sets `EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID`. The API also needs `COTRAINING_GOOGLE_AUDIENCES` (W3 decision 13).
- **Stale docs outside this slice.** The sentence "The mobile app has no dev sign-in screen yet" in `docs/DEPLOY.md` and `services/api/AGENTS.md` is now stale. A one-line follow-up is needed in a slice that owns those files (W4 decision 12).
- **Refresh-reuse hazard.** An app killed between the refresh answer and the Keychain write signs the user out at the next launch. A grace window in the API would close it, and that is David's decision (W4 decision 3).
