# Agent instructions: apps/mobile

## Overview

The CoTraining Expo app (iOS and Android), npm workspace `@cotraining/mobile`. Since W1a (`wp0-mobile-shell`) it is a development-build shell: one home route that calls `GET /health` through the `@cotraining/contracts` types and shows ok or an error state, a Danish/English switch, and the EAS profiles that take a build to TestFlight internal testing (`docs/RELEASE-IOS.md`). Since W3 (`wp8-shared-components`) it also holds the shared presentational components the screens build on, and the camera-live indicator (AC-4.11), mounted in the root layout and fed by a synthetic live-session store. Since W4 (`wp1-mobile-signin-profile`) it signs in: screen 1 (Apple and Google behind their configuration), screen 2 (16+), the profile, Keychain token storage with refresh rotation, and the D8 test sign-in behind `EXPO_PUBLIC_DEV_SIGNIN` (`docs/DECISIONS.md` W4 decisions). Since W5 (`wp2-mobile-invite-terms-today`) it holds screens 3 to 5 on the pact API: the invite flow (create a pact and share its code, or enter or open a code and see its preview), the pact terms and signing, and Today, which with no pact offers only the invite path (AC-8.5); invite links open the preview signed in or after sign-in (`docs/DECISIONS.md` W5 decisions). Since W6 (`wp8-pact-profile-settings-shell`) it holds screen 21, the read-only pact profile at `/pact` (only with a pact), and screen 22, Settings at `/settings` (language, a link to the profile, the policy pages, sign-out; no export, delete-account or push control until WP9 and WP7), both reached from the account bar (`docs/DECISIONS.md` W6 decisions). Since W7 (`wp3-mobile-plan`) it holds screen 6, Plan week at `/plan` (only with a pact, reached from Today's Plan your week key): plan the coming week against the weekly target in the pact's zone, see both plans after the lock, and ask for, see and answer a reschedule, on the planning API (`docs/DECISIONS.md` W7 decisions, slice wp3-mobile-plan). Per ARCHITECTURE 2.1 and 10 it grows `features/*`, `lib/push/` and `modules/dual-capture/` (own Expo module, ADR-04) in later waves.

Layout today:

| Path | Holds |
| --- | --- |
| `app/` | expo-router routes: `_layout.tsx` (i18n, TanStack Query provider, session bootstrap, the camera-live announcer and pill, `Stack.Protected` guards including `hasPact` on `pact/index`, `pact/terms` and `plan`, the held-invite redirect after sign-in, the cache and held-invite clear on sign-out, the test sign-in strip and the account link), `index.tsx` (Today, screen 5), `invite/index.tsx` (create or enter an invite), `invite/[code].tsx` (the preview, screen 3), `pact/index.tsx` (the pact profile, screen 21, under `hasPact`), `pact/terms.tsx` (screen 4), `plan.tsx` (Plan week, screen 6, under `hasPact`), `profile.tsx`, `settings.tsx` (Settings, screen 22, signed in), `welcome/index.tsx` (screen 1), `welcome/age.tsx` (screen 2) and `welcome/dev.tsx` (the D8 test sign-in, only while `extra.devSignIn` is on); each re-exports a screen. `+native-intent.ts` is not a route: its `redirectSystemPath` maps `cotraining://i/{code}` and `https://<link domain>/i/{code}` to `/invite/{code}` and holds the code (tested in `features/pact/native-intent.test.ts`) |
| `components/` | shared presentational components, no data fetching: `CameraLivePill` (the AC-4.11 indicator) and its `LensMark`, `LiveAnnouncer` (the indicator's one iOS announcement, mounted once in the root layout), `LiveAwareModal` (the only `Modal`), `PactBand` and `StreakChip`, `MemberAvatar` and `Cast`, `ScreenHeader`, `TabBar`; `metrics.ts` (named sizes off the `space` scale, each with its source) and `useReducedMotion.ts` (`useReducedMotion` and `useReduceMotionSetting`, `null` until read), `streak-motion.tsx` (`useStreakMotion`, the pact band's movement, read by `PactBand` and `StreakChip`); their tests, including the route-level indicator test `CameraLivePill.routes.test.tsx` and the modal guard `modal-guard.test.ts` |
| `features/auth/` | `WelcomeScreen` (screen 1: Apple and Google behind their configuration), `AgeScreen` (screen 2: the 16+ confirmation), `DevSignInScreen`, `DevSignInBanner`, `TopChrome` (the top safe-area inset under the status bar, then the strip and the account bar; while a session is live it also reserves the camera-live pill's clearance; `ScreenHeader` and `CameraLivePill` read the inset themselves), the shared controls in `ui.tsx`, their tests, and `routes.test.tsx` (the real layout under expo-router's test router: the dev route is unreachable with the flag off) |
| `features/profile/` | `ProfileScreen` (display name, language, timezone, sign-out) and `AccountBar` (while signed in, the links to Profile and Settings, and to Pact once there is a pact) |
| `features/pact/` | `InviteEntryScreen` (`/invite`), `InvitePreviewScreen` (screen 3), `PactTermsScreen` (screen 4), `PactProfileScreen` (screen 21: both people, the targets, status, length, dates and forfeit; read-only), `Skeleton`, `queries.ts` (TanStack Query hooks: the pacts list, the current pact, create, issue, preview, accept, sign), `rules.ts` (the numbers in copy, mirrored from `cotraining.settings`; `rules.test.ts` fails on drift), their tests, `native-intent.test.ts` and `routes.test.tsx` (the pact guards and deep links through the real layout) |
| `features/plan/` | `PlanScreen` (screen 6: the current week and, once it has locked, the next; states loading, inactive, profile unread, empty, error, offline, locked), `SlotPicker` (day and time chips; never more days than the target), `SessionRow` (a session of a locked week, its reschedule state, Move and the partner's Approve and Decline, inline), `CheckInEntry` (the manual check-in's entry point on my planned session, empty until `wp5-manual-checkin-mobile`), `week.ts` (pure pact-zone arithmetic and the plan and reschedule rules, `now` passed in), `clock.ts` (the screen's one wall-clock read, mocked in tests), `useNow.ts` (re-reads it every `TICK_MS`, so an open screen withdraws a move once its slot starts), `refusal.ts` (a planning refusal to its catalogue key), `queries.ts` (TanStack Query hooks: current week, a week, plan, reschedule, answer), and their tests, including both negative controls in `PlanScreen.test.tsx` |
| `features/settings/` | `SettingsScreen` (screen 22: language, a profile link, the policy rows and sign-out; its test holds the WP9/WP7 negative control) and `policy-links.ts` (the policy page URLs from `extra.linkDomain`, none while it is unset), with their tests |
| `features/today/` | `TodayScreen` (screen 5; the Plan your week key once the pact is active) and its test, which holds the AC-8.5 negative control |
| `features/home/` | `HomeScreen.tsx` and its test: the W1a home, unrouted since W5 (W5 decision 11) |
| `lib/api/` | `config.ts` (the API base URL from the app config), `health.ts` (typed `GET /health`), `http.ts` (typed JSON calls, `ApiError` kinds, `withAuth`: one refresh and one retry on a 401), `auth.ts` (`/v1/auth/*`), `me.ts` (`/v1/me`, `/v1/me/devices`), `pact.ts` (`/v1/pacts`, `/v1/invites`: typed calls, shape guards and `pactErrorKind`) and `planning.ts` (`/v1/pacts/{id}/weeks`, `/v1/sessions/{id}/reschedule`: typed calls, shape guards and `planningErrorKind`, which reads a 409's code from `ApiError.code`) |
| `lib/auth/` | `token-store.ts` (the pair in `expo-secure-store` only), `session.ts` (the Zustand session: bootstrap, sign-in, the 16+ retry, single-flight refresh, profile, sign-out), `flags.ts` (the sign-in switches from `extra`), `nonce.ts`, `device-zone.ts`, `capability.ts` (the device report, not sent until WP7), `providers/apple.ts`, `providers/google.ts` (the authorization-code flow: the hook's auto-exchange is off and the adapter exchanges the code once with `exchangeCodeAsync`, pinned to the installed library by `google-library.test.ts`), and `no-async-storage.test.ts` |
| `lib/pact/` | `pending-invite.ts` (one invite code held in memory across sign-in, never persisted, cleared on sign-out) and `invite-link.ts` (parse an invite path, link or typed code; build the share link from `extra.linkDomain`) |
| `lib/query-client.ts` | the app's one TanStack Query client, provided and cleared by the root layout |
| `lib/live/` | `live-store.ts` (Zustand): whether a session is live and the indicator's state (live, ready, capturing, off); synthetic until the capture slice and the server feed it |
| `lib/testing/` | test fixtures only (synthetic values; credential-shaped values built by `opaque()`); no app module imports it |
| `lib/i18n/` | `da.ts`, `en.ts` (catalogues), `index.ts` (i18next), `locale-store.ts` (Zustand) |
| `lib/tokens/` | the design tokens: OKLCH source for light and dark plus space, radius, type and motion (`source.ts`), the OKLCH-to-sRGB converter (`oklch.ts`), WCAG contrast maths (`contrast.ts`), the derived sRGB themes and scales (`index.ts`), and the AA contrast test (`tokens.contrast.test.ts`); a new text/background pair goes into that test |
| `lib/theme.ts` | the shell's named colours and sizes, mapped from the `lib/tokens` light theme until a `useTheme()` hook switches themes |
| `app.config.ts`, `eas.json` | configuration from the environment; the EAS build profiles |

## Stack

| Concern | Choice |
| --- | --- |
| Runtime | Expo SDK 58, React Native 0.88, React 19.3, TypeScript 5.9 (strict); `expo-dev-client` |
| Navigation and data | expo-router, TanStack Query, Zustand |
| Language | i18next + react-i18next, `da` default and fallback, `en` |
| Camera | own Expo module `modules/dual-capture` (ADR-04), from WP4 only |
| Tests | jest-expo + React Native Testing Library; device flows in `e2e/` |
| Build | EAS Build (cloud) and EAS Submit, run by David only |

## Boundaries

- `modules/dual-capture/` is imported only from `features/capture/` (ADR-04, T17); a code-level check will enforce it.
- No camera, upload, push or realtime code before conditions C1 to C4 close (D6). `lib/live/` holds state only: no camera, `AppState`, timer or network code (its test reads the source). No gallery or media-library picker (AC-4.14). No camera, microphone, photo or push permission in `app.config.ts` until then.
- Development and release builds only, never Expo Go (AC-0.4).
- Tokens live only in `expo-secure-store` (`WHEN_UNLOCKED_THIS_DEVICE_ONLY`), never in a plaintext key-value store; `lib/auth/no-async-storage.test.ts` fails on an import of one, a dependency on one, or a session that writes to one. Only `lib/auth/session.ts` touches the token store.
- Synthetic data only; no secrets in the app bundle or its config. No Apple or Expo credential, token, key or id in any file: the ids come from the environment, EAS holds the signing material.
- An agent never runs `eas login`, `eas init`, `eas build` or `eas submit`: those are David's (`docs/RELEASE-IOS.md`).

## Commands

Run from the repository root (`node scripts/check.mjs` runs the first three):

```bash
npm run lint -w @cotraining/mobile        # eslint-config-expo, zero warnings
npm run typecheck -w @cotraining/mobile   # tsc --noEmit
npm test -w @cotraining/mobile            # jest-expo
npm run export:ios -w @cotraining/mobile  # the iOS JS bundle into apps/mobile/dist (no native build)
```

From `apps/mobile`: `npx expo config --type public` prints the resolved config (the bundle id from the environment).

## Configuration

`app.config.ts` is a function of the environment:

| Variable | Used for | Default |
| --- | --- | --- |
| `COTRAINING_IOS_BUNDLE_ID` | `ios.bundleIdentifier` (open item O1) | `invalid.cotraining.placeholder` outside a build |
| `COTRAINING_EAS_PROJECT_ID` | `extra.eas.projectId` | omitted outside a build |
| `EXPO_PUBLIC_API_BASE_URL` | `extra.apiBaseUrl`, read by `lib/api/config.ts` | `http://localhost:4710` (the compose api, CLAUDE.md Ports) |
| `COTRAINING_BUILD_PROFILE` | strict mode; set by each `eas.json` profile | unset |
| `EXPO_PUBLIC_DEV_SIGNIN` | `extra.devSignIn`: exactly `on` shows the D8 test sign-in and its strip (`docs/RELEASE-IOS.md` step 11); must be off before any external release (W18) | off; `development` sets `off` explicitly |
| `COTRAINING_APPLE_SIGNIN` | `extra.appleSignIn`: exactly `on` adds `expo-apple-authentication` and its entitlement; otherwise `app.config.ts` strips the entitlement the auto-applied plugin writes | off |
| `EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID` | `extra.googleIosClientId` and the reversed-id URL scheme for the Google redirect; strict mode refuses a malformed id | unset (Google sign-in not set up) |
| `COTRAINING_LINK_DOMAIN` | a bare host name: `ios.associatedDomains` `applinks:<host>` and `extra.linkDomain`, so invites share `https://<host>/i/{code}`; strict mode refuses a malformed value, outside it is ignored | unset (invites use `cotraining://i/{code}` only; the domain and its association file are David's) |

Strict rule: when `COTRAINING_BUILD_PROFILE` or `EAS_BUILD_PROFILE` is set, a missing, placeholder or malformed bundle id, or a missing or non-UUID project id, throws. In the preview and production profiles a missing, non-https or local api address (localhost, loopback, a private network) throws too; `eas.json` sets the hosted address there. If the api port changes, change the default here and in `app.config.ts` with the files CLAUDE.md names.

## Conventions

- API types come from `@cotraining/contracts`; never hand-write a request or response type.
- Every screen string is in both catalogues (da, en); `en` is typed as `typeof da` and a test compares the key sets.
- Route files under `app/` only re-export screens: expo-router turns every file there into a route, so screens and their tests live in `features/`.
- No typed routes (`experiments.typedRoutes`): the generated types make `tsc` fail until a dev server has run. `types/expo.d.ts` replaces the generated `expo-env.d.ts`.
- No raw colour or size in a component: use `lib/theme.ts` or `lib/tokens`. A token value changes in `lib/tokens/source.ts` together with the platform's Duo CSS, never as a hex in code.
- No URL in a component: the base URL comes from `lib/api/config.ts`.
- The camera-live pill is mounted only in `app/_layout.tsx` and inside `LiveAwareModal`, never per screen, and takes no props. `LiveAnnouncer`, the only caller of `announceForAccessibility`, is mounted only in `app/_layout.tsx`, never inside `LiveAwareModal`, so a modal's second pill never announces a second time. `CameraLivePill.routes.test.tsx` renders every route file under `app/` through the real root layout and fails if one shows no indicator while a session is live; a new route is covered without editing it.
- `Modal` from `react-native` is imported only by `components/LiveAwareModal.tsx`, and no route or screen uses a modal `presentation` (expo-router's modal presentations, pinned by the guard's drift test against the installed router): `components/modal-guard.test.ts` fails otherwise, because a native modal would cover the root layout's pill. It scans every source file of `apps/mobile` (`node_modules`, `dist`, `.expo`, `ios` and `android` skipped). It catches a named import or re-export, `X.Modal` through a namespace or default import, and a `require` in a file that names `Modal`, in ts, tsx, js and jsx; it cannot see a presentation set through a variable or a third-party sheet library, so review those by hand.
- A pill offset or height lives in `metrics.ts` (`PILL_OFFSET`, `PILL_RESERVE`, `PILL_CLEARANCE`); `ScreenHeader` starts its content at `PILL_CLEARANCE`, so change them there, never in a component.
- Route-level tests live in `components/` (or `features/`), never in `app/`, where every file becomes a route.
- A feature's bearer call goes through `useSession` `authed` (one refresh on a 401, sign-out on a second), never a token of its own: only `lib/auth/session.ts` touches the token store.
- A screen inside the root layout passes `underChrome` to `ScreenHeader`: `TopChrome` already takes the top inset and the pill clearance (W5 decision 2).
- An invite code is a credential: it lives in component state or `lib/pact/pending-invite.ts` (memory only), never in any other store, and a test builds it with `opaque('invite')`. In the query cache it appears only as the preview query's key while the preview screen is mounted (`gcTime: 0`, removed on unmount); an issued code never enters it, and the issue mutation's answer is dropped once unobserved (`gcTime: 0`). `features/pact/queries.test.tsx` inspects the keys, the data and the mutation cache.
- A pact route that needs a pact sits under the `hasPact` guard in `app/_layout.tsx`, so it does not exist without one (AC-8.5); Today decides by data. A number in pact copy comes from `features/pact/rules.ts` by interpolation, never as a literal.
- Plan days and times are the pact's zone (`PactResponse.timezone`), computed only in `features/plan/week.ts`, which takes `now` as an argument; `features/plan/clock.ts` is the plan screen's one wall-clock read, ticked by `features/plan/useNow.ts`. The UI offers only what the server accepts (W6 decisions 6 and 12) and shows a 409 code's own words (`plan.refusal.*`).
- Components read colours from `lib/tokens` `themes.light` until a `useTheme()` hook lands; sizes come from `lib/tokens` or `components/metrics.ts`. Marks (lens, chevron, band marks) are drawn from Views: no icon library, no emoji, no image; avatars are initials, never photos.
- An animation starts only when `useReduceMotionSetting()` is known and `false` (AC-8.9): while it is `null` or `true` no `Animated` builder runs, and the still render carries the same marks and words. Motion uses core `Animated` on the native driver, durations and curves from `lib/tokens` `motion` and `easing`, scales from `components/metrics.ts`; `components/streak-motion.test.tsx` spies on the builders.
- Install Expo packages with `npx expo install <pkg>` from this directory, so versions match the SDK, and keep one copy of `react` in the root lockfile (`npm ls react`).
