# Agent instructions: apps/mobile

## Overview

The CoTraining Expo app (iOS and Android), npm workspace `@cotraining/mobile`. Since W1a (`wp0-mobile-shell`) it is a development-build shell: one home route that calls `GET /health` through the `@cotraining/contracts` types and shows ok or an error state, a Danish/English switch, and the EAS profiles that take a build to TestFlight internal testing (`docs/RELEASE-IOS.md`). Per ARCHITECTURE 2.1 and 10 it grows `features/*`, `lib/push/` and `modules/dual-capture/` (own Expo module, ADR-04) in later waves.

Layout today:

| Path | Holds |
| --- | --- |
| `app/` | expo-router routes: `_layout.tsx` (i18n, TanStack Query provider, stack) and `index.tsx` (re-exports the home screen) |
| `features/home/` | `HomeScreen.tsx` and its test |
| `lib/api/` | `config.ts` (the API base URL from the app config) and `health.ts` (typed `GET /health`) |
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
- No camera, upload, push or realtime code before conditions C1 to C4 close (D6). No gallery or media-library picker (AC-4.14). No camera, microphone, photo or push permission in `app.config.ts` until then.
- Development and release builds only, never Expo Go (AC-0.4).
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

Strict rule: when `COTRAINING_BUILD_PROFILE` or `EAS_BUILD_PROFILE` is set, a missing, placeholder or malformed bundle id, or a missing or non-UUID project id, throws. In the preview and production profiles a missing, non-https or local api address (localhost, loopback, a private network) throws too; `eas.json` sets the hosted address there. If the api port changes, change the default here and in `app.config.ts` with the files CLAUDE.md names.

## Conventions

- API types come from `@cotraining/contracts`; never hand-write a request or response type.
- Every screen string is in both catalogues (da, en); `en` is typed as `typeof da` and a test compares the key sets.
- Route files under `app/` only re-export screens: expo-router turns every file there into a route, so screens and their tests live in `features/`.
- No typed routes (`experiments.typedRoutes`): the generated types make `tsc` fail until a dev server has run. `types/expo.d.ts` replaces the generated `expo-env.d.ts`.
- No raw colour or size in a component: use `lib/theme.ts` or `lib/tokens`. A token value changes in `lib/tokens/source.ts` together with the platform's Duo CSS, never as a hex in code.
- No URL in a component: the base URL comes from `lib/api/config.ts`.
- Install Expo packages with `npx expo install <pkg>` from this directory, so versions match the SDK, and keep one copy of `react` in the root lockfile (`npm ls react`).
