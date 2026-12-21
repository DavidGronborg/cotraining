<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp0-mobile-shell | agent: plan:wp0-mobile-shell -->
# Implementation Plan: wp0-mobile-shell (CoTraining W1a: Expo dev-build shell and TestFlight track)

**Research:** `.rpi-tracking/research/2026-12-21/wp0-mobile-shell-research.md`
**Date:** 2026-12-21
**Task kind:** new - `apps/mobile/` holds only `AGENTS.md`; no Expo code, `eas.json` or `app.config.ts` exists at a979753 (research Start Gates)
Recurrence verdict: DOWN - the class "mobile builds shipping placeholder or hard-coded identifiers, and mobile code changing with no check" goes down through a config-time guard that throws on every EAS profile plus mobile lint, typecheck and test steps in `scripts/check.mjs`

Repository: `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp0-mobile-shell`, branch `run/wp0-mobile-shell`. Every path below is relative to the worktree. The repository's own rules bind (`CLAUDE.md`, `AGENTS.md`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`); the verification command is `node scripts/check.mjs` (CLAUDE.md "Commands"), never a platform command. Planned unattended: every Open Decision below is taken on its recommendation and recorded in `docs/DECISIONS.md` under W1a.

## Overview

Add `apps/mobile` as an Expo SDK 58 development-build app (`@cotraining/mobile`) whose single home route calls `GET /health` through `@cotraining/contracts` types and shows ok or an error state in Danish or English, plus `app.config.ts`, `eas.json` and `docs/RELEASE-IOS.md` for the TestFlight track, wired into `scripts/check.mjs` and the root npm workspaces.

## Objectives

### User Requirements

- "Build apps/mobile: an Expo app (current stable SDK) as a development build with expo-dev-client, not Expo Go" — Source: task; SPEC AC-0.4 (research Evidence, SPEC.md:122)
- "expo-router with a single home route; TanStack Query; Zustand; i18next with da and en catalogues (Danish default) for every string the shell shows" — Source: task; SPEC section 4 Constraints, AC-8.6 (SPEC.md:213,243-262)
- "the generated client from packages/contracts calling GET /health and showing the result (ok, or a clear error state)" — Source: task; AC-0.4
- "The API base URL comes from configuration (app.config.ts reading an EXPO_PUBLIC_ variable, defaulting to the local compose api port from CLAUDE.md), never hard-coded in a component" — Source: task; CLAUDE.md Ports (api 4710)
- "Domain logic and components test first (jest-expo with React Native Testing Library; the /health call mocked)" — Source: task; AGENTS.md Conventions
- "eas.json with development (internal, dev client), preview (internal) and production (store, iOS autoIncrement build number) profiles" — Source: task; WAVE-PLAN change 6
- "app.config.ts takes the iOS bundle identifier and the EAS project id from environment variables with obvious placeholders that fail loudly at build time when unset, and declares no camera or push permission yet (D6)" — Source: task
- "Write docs/RELEASE-IOS.md: David's exact hand steps from nothing to the build on his iPhone in TestFlight internal testing" — Source: task; AC-10.1
- "No Apple or Expo credential, token or key in any file; EAS manages signing remotely. Do not run eas build, eas submit or any login" — Source: task; ARCHITECTURE.md:313
- "Wire the mobile checks into scripts/check.mjs (lint, typecheck, tests) and the root package.json workspaces; keep the root lockfile consistent. Update CLAUDE.md's commands and add apps/mobile/AGENTS.md content as needed. Record any decision you take unattended in docs/DECISIONS.md under a W1a heading" — Source: task
- "Bounds (D6): pure and synthetic only. No camera, push, realtime or upload code; no real users or personal data; no secrets; no cloud deployment; no git remote" — Source: task; CLAUDE.md Rules
- Verification: `node scripts/check.mjs` exits 0 with mobile steps; `npx expo export --platform ios` bundles; `npx expo config --type public` shows the bundle id from the environment; negative control with the bundle id unset — Source: task

### Derived Objectives

- Raise the Node floor to `>=22.13` (root `engines`, CLAUDE.md, root AGENTS.md): Expo 58 declares `^22.13.0 || ^24.3.0 || ...` — Derived from: research Open Decision 4
- Keep `typescript` at the repository pin 5.9.3 so one copy hoists — Derived from: research Open Decision 5
- Run the iOS export right after install, before app code, to surface Metro/workspace hoisting problems early — Derived from: research §Potential Next Research
- Keep route files free of tests: expo-router turns every file under `app/` into a route, so the screen lives in `features/home/` and its test beside it — Derived from: `apps/mobile/AGENTS.md` (`features/*` layout) and expo-router's file routing
- Do not enable typed routes: generated `.expo/types` make `tsc --noEmit` fail until a dev server has run (seen in another Expo repo on this machine) — Derived from: the mobile typecheck step must pass from a clean checkout

## Root Cause and Fix

N/A - new work; there is no defect to remove.

## Context

### Files this plan touches

Added:

- `apps/mobile/package.json` — add: workspace `@cotraining/mobile`, private, `main: "expo-router/entry"`, scripts `lint`, `typecheck`, `test`, `export:ios`
- `apps/mobile/app.config.ts` — add: config function, exported pure `buildConfig(env, base)`, the strict guard
- `apps/mobile/app.config.test.ts` — add: guard and env tests (beside the config, outside `app/`)
- `apps/mobile/eas.json` — add: `cli`, `build.development|preview|production`, `submit.production`
- `apps/mobile/tsconfig.json` — add: extends `expo/tsconfig.base`, strict
- `apps/mobile/types/expo.d.ts` — add: `/// <reference types="expo/types" />` (committed replacement for the generated `expo-env.d.ts`)
- `apps/mobile/babel.config.js` — add: `babel-preset-expo`
- `apps/mobile/jest.config.js` — add: preset `jest-expo`, ignore `dist/`, `.expo/`
- `apps/mobile/jest.setup.ts` — add only if RNTL 14 needs a setup file (matchers); otherwise not created
- `apps/mobile/eslint.config.js` — add: flat config from `eslint-config-expo/flat`, ignores `dist/`, `.expo/`
- `apps/mobile/app/_layout.tsx` — add: root layout; i18n import, `QueryClientProvider`, `Stack`
- `apps/mobile/app/index.tsx` — add: the home route, re-exports `features/home/HomeScreen`
- `apps/mobile/features/home/HomeScreen.tsx` — add: title, health state, language switch
- `apps/mobile/features/home/HomeScreen.test.tsx` — add: screen tests, `lib/api/health` mocked
- `apps/mobile/lib/api/config.ts` — add: `apiBaseUrl()` from `expo-constants` `extra.apiBaseUrl`
- `apps/mobile/lib/api/config.test.ts` — add
- `apps/mobile/lib/api/health.ts` — add: `getHealth(baseUrl, fetchImpl)` typed by `HealthResponse`, `HealthError`
- `apps/mobile/lib/api/health.test.ts` — add: fetch mocked
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts` — add: catalogues; `en` typed as `typeof da`
- `apps/mobile/lib/i18n/index.ts` — add: synchronous i18next init, `da` default
- `apps/mobile/lib/i18n/catalogues.test.ts` — add: key parity (AC-8.6)
- `apps/mobile/lib/i18n/locale-store.ts` — add: Zustand store `{ locale, setLocale }` driving `i18n.changeLanguage`
- `apps/mobile/lib/i18n/locale-store.test.ts` — add
- `apps/mobile/lib/theme.ts` — add: the handful of named colours and spacings the shell uses, so components hold no raw values
- `apps/mobile/assets/icon.png` — add: 1024x1024 opaque solid-colour placeholder icon (Open Decision 11)
- `docs/RELEASE-IOS.md` — add: David's hand steps to TestFlight internal testing

Modified:

- `package.json` — modify: `workspaces` gains `apps/mobile`; `engines.node` to `>=22.13`
- `package-lock.json` — modify: regenerated by the installs (verification artefact)
- `scripts/check.mjs` — modify: header comment, three mobile steps appended to `FAST`
- `.gitignore` — modify: `.expo/`, `apps/mobile/dist/`, `apps/mobile/ios/`, `apps/mobile/android/`, `apps/mobile/expo-env.d.ts`
- `CLAUDE.md` — modify: toolchain Node line, Structure row for `apps/mobile/`, Commands (install, mobile commands, the check description)
- `AGENTS.md` — modify: the two Commands lines that say "(packages/contracts)" and list the check's steps
- `apps/mobile/AGENTS.md` — modify: Overview (no longer empty), Commands, Configuration (the three variables), Boundaries kept
- `docs/DECISIONS.md` — modify: new `## W1a decisions (slice wp0-mobile-shell, 2026-12-21)` section

Read-only reference:

- `packages/contracts/src/index.ts:5` — `HealthResponse` (`{ status: "ok" }`, `openapi.json` components)
- `packages/contracts/scripts/check-stale.mjs:14-25` — how a bin is located without a shell
- `scripts/check.mjs:31-49` — `spawnStep` and `FAST`
- Platform delivery record (read-only, never edited): `delivery/cotraining/SPEC.md`, `build/WAVE-PLAN.md`, `design/ARCHITECTURE.md`

### Standards to follow

- `CLAUDE.md` Rules — no secrets, synthetic data, D6 bounds, LF line endings, no remote or deployment
- `AGENTS.md` Conventions — test first with the red run recorded in the changes log; docs ship with the code
- `apps/mobile/AGENTS.md` — never Expo Go; every screen string in both catalogues; API types from `@cotraining/contracts`, never hand-written
- `scripts/check.mjs` header — constant argv, no shell, Node scripts run as `node <script>`
- `docs/DECISIONS.md` W0 form — numbered items under "Taken unattended on the plan's recommendation; David may override any of them"

### External dependencies

All installed with `npx expo install` (from `apps/mobile`) so Expo picks SDK-58-matching versions; versions as read from npm on 2026-12-21 (research §External):

- `expo` ~58.1.4, `react` 19.3.0, `react-native` 0.88.2 — https://docs.expo.dev
- `expo-dev-client` ~58.0.23, `expo-router` ~58.1.1 with peers `expo-constants`, `expo-linking`, `expo-status-bar`, `react-native-screens`, `react-native-safe-area-context`, `@expo/metro-runtime`
- `@tanstack/react-query` ^5.108.9, `zustand` ^5.1.0, `i18next` ^27.2.16, `react-i18next` ^18.0.4
- dev: `jest-expo` ~58.0.17, `jest` ^30, `@react-native/jest-preset` ^0.88.2 (jest-expo peer), `@testing-library/react-native` ^14.1.1 with peer `test-renderer` ^1, `@types/jest`, `eslint` and `eslint-config-expo` (versions from `npx expo install`; ESLint 10 pairing unverified, research), `typescript` 5.9.3 exact
- EAS: https://docs.expo.dev/build-reference/eas-json/ (profile fields `developmentClient`, `distribution`, `env`, `ios.autoIncrement`, `cli.appVersionSource`); `eas-cli` is David's tool and is not a dependency of the repository

## Adjacent Code

- `scripts/check.mjs:41-49` — `FAST` runs the Python steps and the contracts check; it gains three mobile steps after `contracts`. The existing steps do not change; `--full` still appends the compose smoke after them.
- `packages/contracts/package.json` — consumed as types only (`import type`); unchanged. Its `typescript` 5.9.3 pin is matched, not bumped, so the contracts `tsc --noEmit` keeps the same compiler.
- `packages/contracts/scripts/check-stale.mjs` — locates `tsc` the way the new mobile steps locate their bins; unchanged.
- `package.json` workspaces `["packages/*"]` — `apps/web` stays out (`wp0-web-static` is a later slice, WAVE-PLAN change 7), so only `apps/mobile` is added, not `apps/*`.
- `infra/compose.yaml` — the api's host port 4710 is the default base URL; no port changes, so the "change a port together" rule is not triggered.

## Simplest Version Considered

The smallest change that meets the requirements: one `app/index.tsx` calling `fetch` inline, a static `app.json`, `eas.json`, and a single Jest test. It fails the task in three places: a static `app.json` cannot read the bundle id from the environment or fail at build time; an inline `fetch` puts the base URL in a component; and without catalogues and a locale store there is no Danish default or runtime switch (AC-8.6). This plan adds, and only adds: `app.config.ts` with a pure, tested `buildConfig`; a `lib/api` pair (config reader, typed `getHealth`) so the screen holds no URL; two catalogues plus a parity test and a Zustand locale store; and the three check steps. No `openapi-fetch`, no device-language detection, no design-system work, no extra screens.

## Implementation Checklist

### [ ] Phase 1: Workspace, dependencies and an early export smoke

<!-- parallelizable: false -->

- [ ] Step 1.1: Edit root `package.json`: `workspaces` to `["packages/*", "apps/mobile"]`, `engines.node` to `">=22.13"`
  - Why: task (root workspaces); research Open Decision 4
  - Success: `node -e "console.log(require('./package.json').workspaces)"` prints both entries
  - Validation: `node -e "const p=require('./package.json');process.exit(p.workspaces.includes('apps/mobile')&&p.engines.node==='>=22.13'?0:1)"`
- [ ] Step 1.2: Create `apps/mobile/package.json` (`name @cotraining/mobile`, `private: true`, `version 0.1.0`, `main: "expo-router/entry"`, scripts `"lint": "eslint . --max-warnings 0"`, `"typecheck": "tsc --noEmit"`, `"test": "jest --ci"`, `"export:ios": "expo export --platform ios --output-dir dist"`), with `dependencies` and `devDependencies` empty, then from `apps/mobile` run `npx expo install expo` first (pulls SDK 58.x), then `npx expo install expo-dev-client expo-router expo-constants expo-linking expo-status-bar react-native-screens react-native-safe-area-context @expo/metro-runtime react react-native @tanstack/react-query zustand i18next react-i18next`, then `npx expo install --dev jest-expo jest @react-native/jest-preset @testing-library/react-native test-renderer @types/jest eslint eslint-config-expo`, and `npm install -D -E typescript@5.9.3 -w @cotraining/mobile` from the root
  - Why: research §Selected Approach, §External (install via `npx expo install`), Open Decisions 1 and 5
  - Success: `apps/mobile/package.json` lists `expo` `~58.x` and `typescript` `5.9.3`; the root `package-lock.json` has a `node_modules/expo` entry at 58.x and no second `react` copy
  - Validation: `npm ls expo react typescript --workspace @cotraining/mobile` exits 0 with one `react` version
  - If `npx expo install` tries to write into a lockfile other than the root one, stop and run the same packages with `npm install -w @cotraining/mobile` at the versions it reported; record which route was used in the changes log
- [ ] Step 1.3: Add `.gitignore` entries `.expo/`, `apps/mobile/dist/`, `apps/mobile/ios/`, `apps/mobile/android/`, `apps/mobile/expo-env.d.ts`
  - Why: research §Implementation impact; no native folders are committed (EAS prebuilds remotely)
  - Success: `git check-ignore apps/mobile/dist/x apps/mobile/ios/x apps/mobile/.expo/x` prints all three
  - Validation: `git -C C:/dev/af-wt/wp0-mobile-shell check-ignore -v apps/mobile/dist/x apps/mobile/ios/x apps/mobile/.expo/x`
- [ ] Step 1.4: Add `apps/mobile/babel.config.js` (`presets: ['babel-preset-expo']`), `apps/mobile/tsconfig.json` (`extends: "expo/tsconfig.base"`, `compilerOptions.strict: true`, `include: ["**/*.ts", "**/*.tsx", "types/**/*.d.ts"]`, `exclude: ["node_modules", "dist"]`) and `apps/mobile/types/expo.d.ts` (`/// <reference types="expo/types" />`); do not set `experiments.typedRoutes`
  - Why: research §Implementation impact; Derived Objective (typed routes)
  - Success: the files exist; `tsc --noEmit` has a project to check
  - Validation: run in Step 1.6
- [ ] Step 1.5: Add a stub `apps/mobile/app/index.tsx` returning `null` and a minimal `apps/mobile/app.config.ts` (`name`, `slug: "cotraining"`, `scheme: "cotraining"`) and run the iOS export from `apps/mobile`: `npx expo export --platform ios --output-dir dist`, then delete `apps/mobile/dist`
  - Why: research §Potential Next Research (Metro with hoisted workspace dependencies on Windows, before app code)
  - Success: the export exits 0 and writes `dist/_expo/static/js/ios/*.hbc` or `.js`
  - Validation: `npx expo export --platform ios --output-dir dist` (exit 0). On failure (duplicate React, long paths, unresolved hoisted module) stop here, record the error in the changes log and hand back: the plan's structure assumes this works
- [ ] Step 1.6: Add `apps/mobile/jest.config.js` (`preset: 'jest-expo'`, `testPathIgnorePatterns: ['/node_modules/', '/dist/', '/.expo/']`) and `apps/mobile/eslint.config.js` (`const expoConfig = require('eslint-config-expo/flat'); module.exports = defineConfig([expoConfig, { ignores: ['dist/*', '.expo/*'] }])` with `defineConfig` from `eslint/config`), then run `npm run lint -w @cotraining/mobile` and `npm run typecheck -w @cotraining/mobile` on the stub
  - Why: task (lint, typecheck, tests); research §Implementation impact
  - Success: both exit 0 on the stub. If ESLint 10 and `eslint-config-expo` refuse each other, pin `eslint` to the major `eslint-config-expo` declares as peer and record it under W1a decisions
  - Validation: `npm run lint -w @cotraining/mobile` and `npm run typecheck -w @cotraining/mobile`

### [ ] Phase 2: Tests first (red)

<!-- parallelizable: false -->

Write every test of this phase before any implementation of Phase 3, run Jest once, and paste the red summary into the changes log (AGENTS.md Conventions). Fixtures use synthetic values only (`dk.example.synthetic.cotraining`, `00000000-0000-4000-8000-000000000000`, `http://api.synthetic.test`).

- [ ] Step 2.1: Write `apps/mobile/app.config.test.ts` against `buildConfig(env, base)` exported from `../app.config`:
  - no profile variable, no ids: returns `ios.bundleIdentifier === 'invalid.cotraining.placeholder'`, no `extra.eas.projectId`, `extra.apiBaseUrl === 'http://localhost:4710'`;
  - `EXPO_PUBLIC_API_BASE_URL` set: `extra.apiBaseUrl` equals it;
  - `COTRAINING_IOS_BUNDLE_ID` and `COTRAINING_EAS_PROJECT_ID` set: both appear (`ios.bundleIdentifier`, `extra.eas.projectId`);
  - for each of `COTRAINING_BUILD_PROFILE` and `EAS_BUILD_PROFILE` and each value `development`, `preview`, `production`: a missing bundle id throws an error whose message names `COTRAINING_IOS_BUNDLE_ID` and `docs/RELEASE-IOS.md`; a missing project id throws naming `COTRAINING_EAS_PROJECT_ID`; a bundle id containing `placeholder` or not matching `^[A-Za-z][A-Za-z0-9-]*(\.[A-Za-z][A-Za-z0-9-]*)+$` throws; a project id that is not a UUID throws;
  - D6: the result has no `ios.infoPlist` key matching `/Camera|Microphone|PhotoLibrary/`, no `expo-camera` or `expo-notifications` plugin, and `ios.entitlements` has no `aps-environment`
  - Why: task (ids from environment, fail loudly, no camera or push permission); research Open Decision 3, refined by Open Decision 9
  - Success: the file exists and fails (module or export missing) in the red run
- [ ] Step 2.2: Write `apps/mobile/lib/api/health.test.ts` for `getHealth(baseUrl, fetchImpl)` with a `jest.fn()` fetch: 200 `{"status":"ok"}` resolves to `{ status: 'ok' }` and calls exactly `${baseUrl}/health` with method GET; a trailing slash on `baseUrl` is not doubled; a 503 rejects with `HealthError` carrying `kind: 'http'` and the status; a fetch rejection rejects with `kind: 'network'`; a 200 with `{"status":"down"}` or non-JSON rejects with `kind: 'shape'`
  - Why: task (generated client types, /health mocked, clear error state); research Open Decision 2
  - Success: red run fails on the missing module
- [ ] Step 2.3: Write `apps/mobile/lib/api/config.test.ts`: with `expo-constants` mocked (`jest.mock('expo-constants', ...)`) to `extra.apiBaseUrl = 'http://api.synthetic.test'`, `apiBaseUrl()` returns it; with no `extra.apiBaseUrl` it throws a named error (configuration missing), never falls back silently inside the app
  - Why: task (base URL from configuration, never hard-coded in a component)
  - Success: red run fails on the missing module
- [ ] Step 2.4: Write `apps/mobile/lib/i18n/catalogues.test.ts`: the flattened key sets of `da` and `en` are equal (the test lists the keys missing on each side), every leaf is a non-empty string, and `i18n.language` is `da` after init
  - Why: AC-8.6 (a test fails on a missing key); task (Danish default)
  - Success: red run fails on the missing modules
- [ ] Step 2.5: Write `apps/mobile/lib/i18n/locale-store.test.ts`: the store's initial `locale` is `da`; `setLocale('en')` sets `locale` to `en` and `i18n.language` to `en`; reset to `da` in `afterEach`
  - Why: AC-8.6 runtime switch; research Open Decision 7
  - Success: red run fails on the missing module
- [ ] Step 2.6: Write `apps/mobile/features/home/HomeScreen.test.tsx` with `jest.mock('../../lib/api/health')` and `jest.mock('../../lib/api/config')`, rendering inside a fresh `QueryClientProvider` (`retry: false`): while pending it shows the Danish loading text; on `{status:'ok'}` it shows the Danish ok text; on a rejected `HealthError` it shows the Danish error text and a retry button, and pressing retry calls `getHealth` again; pressing the "English" control shows the English title. Texts are asserted through the catalogues (`da.home.title`, ...), never as duplicated literals
  - Why: task (show ok or a clear error state; components test first); AC-8.6
  - Success: red run fails on the missing module
- [ ] Step 2.7: Run `npm test -w @cotraining/mobile` and record the red summary (suites failed, reason: modules missing) in the changes log
  - Why: AGENTS.md Conventions (red run recorded)
  - Success: Jest exits non-zero with every new suite failing for a missing module, none for a config error of Jest itself
  - Validation: `npm test -w @cotraining/mobile`

### [ ] Phase 3: Implementation (green)

<!-- parallelizable: false -->

- [ ] Step 3.1: Implement `apps/mobile/app.config.ts`: `export function buildConfig(env: Record<string, string | undefined>, base: Partial<ExpoConfig>): ExpoConfig` and `export default ({ config }: ConfigContext) => buildConfig(process.env, config)`; types imported with `import type` from `expo/config`; no import of another repository file (keeps Expo's config loader on one file). Content: `name: 'CoTraining'`, `slug: 'cotraining'`, `scheme: 'cotraining'`, `version: '0.1.0'`, `orientation: 'portrait'`, `icon: './assets/icon.png'`, `userInterfaceStyle: 'automatic'`, `ios: { bundleIdentifier, supportsTablet: false, config: { usesNonExemptEncryption: false } }`, `plugins: ['expo-router']`, `extra: { apiBaseUrl, eas?: { projectId } }`. Strict mode when `COTRAINING_BUILD_PROFILE` or `EAS_BUILD_PROFILE` is set to any non-empty value; in strict mode the checks of Step 2.1 throw `Error('cotraining app.config: COTRAINING_IOS_BUNDLE_ID is not set (open item O1). See docs/RELEASE-IOS.md.')` and its siblings. No `infoPlist` permission strings, no camera or notification plugin
  - Why: task; research Open Decision 3; Open Decisions 9, 10, 11
  - Success: `app.config.test.ts` passes
  - Validation: `npx jest app.config.test.ts` from `apps/mobile`
- [ ] Step 3.2: Create `apps/mobile/assets/icon.png`: a 1024x1024 opaque RGB PNG of one flat colour, written once by a throwaway Node snippet using `node:zlib` (snippet not committed; scratch directory)
  - Why: Open Decision 11 (App Store Connect rejects an upload without an app icon)
  - Success: the file exists, is a PNG of 1024x1024 with no alpha channel
  - Validation: `node -e "const b=require('fs').readFileSync('apps/mobile/assets/icon.png');process.exit(b.readUInt32BE(16)===1024&&b.readUInt32BE(20)===1024&&b[25]===2?0:1)"`
- [ ] Step 3.3: Implement `apps/mobile/lib/api/health.ts` (`import type { HealthResponse } from '@cotraining/contracts'`; `class HealthError extends Error { kind: 'http' | 'network' | 'shape'; status?: number }`; `getHealth(baseUrl: string, fetchImpl: typeof fetch = fetch): Promise<HealthResponse>`) and `apps/mobile/lib/api/config.ts` (`apiBaseUrl()` reads `Constants.expoConfig?.extra?.apiBaseUrl` from `expo-constants`)
  - Why: task (generated client types, base URL from configuration); research Open Decision 2
  - Success: `health.test.ts` and `config.test.ts` pass
  - Validation: `npx jest lib/api` from `apps/mobile`
- [ ] Step 3.4: Implement `apps/mobile/lib/i18n/da.ts` and `en.ts` (keys `home.title`, `home.health.loading`, `home.health.ok`, `home.health.error`, `home.health.retry`, `home.language.label`, `home.language.da`, `home.language.en`; `en` declared `export const en: typeof da`), `apps/mobile/lib/i18n/index.ts` (`i18next.use(initReactI18next).init({ resources: { da: { translation: da }, en: { translation: en } }, lng: 'da', fallbackLng: 'da', interpolation: { escapeValue: false } })` initialised synchronously, with the option name i18next 27 uses for that, checked in its typings) and `apps/mobile/lib/i18n/locale-store.ts` (Zustand `create<{ locale: 'da' | 'en'; setLocale(l): void }>`, `setLocale` calls `i18n.changeLanguage`)
  - Why: task (i18next, da and en, Danish default; Zustand); AC-8.6; research Open Decision 7
  - Success: `catalogues.test.ts` and `locale-store.test.ts` pass; `tsc` flags a key added to only one catalogue
  - Validation: `npx jest lib/i18n` from `apps/mobile`
- [ ] Step 3.5: Implement `apps/mobile/lib/theme.ts` (named colours `ink`, `ground`, `ok`, `error`, spacings `s`, `m`, `l`, one font size per text role), `apps/mobile/features/home/HomeScreen.tsx` (`useQuery({ queryKey: ['health'], queryFn: () => getHealth(apiBaseUrl()) })`, `useTranslation()`, the locale store's switch; every string through `t()`, every style value from `theme`), `apps/mobile/app/index.tsx` (`export { default } from '../features/home/HomeScreen'`) and `apps/mobile/app/_layout.tsx` (imports `../lib/i18n`, one module-level `QueryClient`, `QueryClientProvider` around `<Stack />`)
  - Why: task (single home route, TanStack Query, show the result); `apps/mobile/AGENTS.md` layout
  - Success: `HomeScreen.test.tsx` passes and every suite is green
  - Validation: `npm test -w @cotraining/mobile`
- [ ] Step 3.6: Add `apps/mobile/eas.json`: `cli: { version: ">= 28.0.0", appVersionSource: "remote" }`; `build.development: { developmentClient: true, distribution: "internal", env: { COTRAINING_BUILD_PROFILE: "development" } }`; `build.preview: { distribution: "internal", env: { COTRAINING_BUILD_PROFILE: "preview" } }`; `build.production: { distribution: "store", ios: { autoIncrement: true }, env: { COTRAINING_BUILD_PROFILE: "production" } }`; `submit.production: {}` (no Apple id, ASC app id or team id: `eas submit` asks David interactively). No credential, no id
  - Why: task (three profiles, iOS autoIncrement); research Open Decision 6; WAVE-PLAN change 6 (the slice writes no credential)
  - Success: valid JSON with the three profiles; a scan finds no `appleId`, `ascAppId`, `appleTeamId`, token or key
  - Validation: `node -e "const e=require('./apps/mobile/eas.json');const b=e.build;process.exit(b.development.developmentClient&&b.preview.distribution==='internal'&&b.production.distribution==='store'&&b.production.ios.autoIncrement===true?0:1)"`
- [ ] Step 3.7: Run lint and typecheck on the full app and fix findings
  - Why: task (lint, typecheck)
  - Success: both exit 0
  - Validation: `npm run lint -w @cotraining/mobile` and `npm run typecheck -w @cotraining/mobile`

### [ ] Phase 4: Wire the checks

<!-- parallelizable: false -->

- [ ] Step 4.1: In `scripts/check.mjs` add `const MOBILE = join(ROOT, 'apps', 'mobile');`, a helper that resolves a package's bin lazily inside the step (`createRequire(join(MOBILE, 'package.json')).resolve('<pkg>/package.json')`, then `join(dirname(...), '<bin path>')`, so a missing install reports "could not run" instead of crashing at import), and append to `FAST`: `['mobile lint', node eslint/bin/eslint.js . --max-warnings 0]`, `['mobile typecheck', node typescript/bin/tsc --noEmit -p tsconfig.json]`, `['mobile test', node jest/bin/jest.js --ci]`, each with `cwd: MOBILE` and `process.execPath` as the command. Update the header comment's `--fast` line to name the mobile steps
  - Why: task (wire lint, typecheck, tests into check.mjs); research `scripts/check.mjs:30-48` and `check-stale.mjs:14-25` (no `npm` spawn: `npm.cmd` on Windows)
  - Success: `node scripts/check.mjs` prints `check: mobile lint ok`, `check: mobile typecheck ok`, `check: mobile test ok` and exits 0
  - Validation: `node scripts/check.mjs`
- [ ] Step 4.2: Negative control for the wiring: temporarily change one `da.ts` value's key name, run `node scripts/check.mjs --keep-going`, confirm `mobile typecheck FAIL` and `mobile test FAIL` and exit 1, then restore it by re-applying the original key (copy the file to the scratch directory before the change and copy it back; the file is not committed yet, so `git checkout --` cannot restore it) and confirm the restore with a byte comparison against the saved copy
  - Why: Falsifiable Verification (a check that cannot fail is decoration)
  - Success: the failing run and the restore are both recorded in the changes log
  - Validation: `node scripts/check.mjs --keep-going` (expect exit 1), then `node scripts/check.mjs` (expect exit 0)

### [ ] Phase 5: Documentation and decisions

<!-- parallelizable: true -->

- [ ] Step 5.1: Write `docs/RELEASE-IOS.md`: prerequisites (Apple Developer Program membership, a Mac is not needed, an Expo account, `npm i -g eas-cli` or `npx eas-cli@28`); numbered hand steps: (1) find the Apple Developer Team ID; (2) choose the bundle id, which closes open item O1, and register nothing by hand (EAS can register it); (3) create the App Store Connect app record with that bundle id; (4) `eas login`, then in `apps/mobile` `eas init` and copy the project id it prints; (5) export `COTRAINING_IOS_BUNDLE_ID` and `COTRAINING_EAS_PROJECT_ID` in the shell (bash and PowerShell forms), or set them as EAS environment variables, and note that `eas.json` sets `COTRAINING_BUILD_PROFILE` per profile so a missing id stops the build; (6) `eas build -p ios --profile production`, letting EAS create and hold the distribution certificate and provisioning profile; (7) `eas submit -p ios --profile production --latest`; (8) in App Store Connect TestFlight, add himself as an internal tester and install through the TestFlight app; (9) once the hosted API exists, set `EXPO_PUBLIC_API_BASE_URL` to its `https://` URL and rebuild (iOS blocks plain `http` to non-local hosts; the localhost default only proves the pipeline and shows the error state on a phone); (10) a development build for the dev client: `eas build -p ios --profile development` and device registration with `eas device:create`. A troubleshooting section names the guard's error messages. States plainly that no credential belongs in the repository and that store metadata is W18
  - Why: task (RELEASE-IOS.md steps); AC-10.1; WAVE-PLAN change 6; research Open Decisions 3, 8
  - Success: the file holds every step the task lists, in order, and no id, key or token value
  - Validation: (manual verification) David reads it; automated part: `grep -nEi "appleId|ascAppId|BEGIN .*PRIVATE|token\s*[:=]" docs/RELEASE-IOS.md` prints nothing
- [ ] Step 5.2: Update `CLAUDE.md`: toolchain line "Node 22.13+ with npm"; Structure row `apps/mobile/` to "Expo app (SDK 58 development build; `modules/dual-capture/` from WP4)"; Commands: `npm ci` comment to "(packages/contracts, apps/mobile)", the check comment to include the mobile steps, and add `npm run lint -w @cotraining/mobile`, `npm run typecheck -w @cotraining/mobile`, `npm test -w @cotraining/mobile`, `npm run export:ios -w @cotraining/mobile` (JS bundle only, no native build) and a pointer to `docs/RELEASE-IOS.md` for TestFlight
  - Why: task (update CLAUDE.md's commands); research Open Decision 4
  - Success: each command line in CLAUDE.md runs as written (checked in Phase 6)
- [ ] Step 5.3: Update `AGENTS.md` Commands: `npm ci` comment and the check comment as in 5.2
  - Why: AGENTS.md would otherwise state that npm installs only `packages/contracts` (docs ship with the code)
  - Success: the two lines name the mobile workspace and steps
- [ ] Step 5.4: Update `apps/mobile/AGENTS.md`: Overview (W1a shell present, what it holds now); Stack row "Expo SDK 58"; Commands (the four `-w @cotraining/mobile` commands and `npx expo config --type public`); a Configuration section with `COTRAINING_IOS_BUNDLE_ID`, `COTRAINING_EAS_PROJECT_ID`, `EXPO_PUBLIC_API_BASE_URL` (default `http://localhost:4710`), `COTRAINING_BUILD_PROFILE` and the strict rule; Conventions gain "route files under `app/` only re-export screens; tests live beside the screen in `features/`" and "no typed routes"; Boundaries unchanged
  - Why: task (apps/mobile/AGENTS.md content); Derived Objectives
  - Success: the section exists and matches `app.config.ts`
- [ ] Step 5.5: Add `## W1a decisions (slice wp0-mobile-shell, 2026-12-21)` to `docs/DECISIONS.md` after the W0 section, in its form, with one numbered item per Open Decision below (1 to 13) and the final ESLint and install route from Steps 1.2 and 1.6
  - Why: task (record unattended decisions under a W1a heading)
  - Success: the heading exists with numbered items matching this plan's Open Decisions

### [ ] Phase 6: Validation

<!-- parallelizable: false -->

- [ ] Step 6.1: Run project-wide validation from the worktree root
  - Commands: `npm ci` (proves the lockfile is consistent), then `node scripts/check.mjs` (exit 0, the three mobile steps listed `ok`)
- [ ] Step 6.2: Bundle for iOS: from `apps/mobile`, `npx expo export --platform ios --output-dir dist` exits 0; then delete `apps/mobile/dist`
- [ ] Step 6.3: Public config from the environment: from `apps/mobile`, with `COTRAINING_IOS_BUNDLE_ID=dk.example.synthetic.cotraining` and `COTRAINING_EAS_PROJECT_ID=00000000-0000-4000-8000-000000000000`, `npx expo config --type public` prints `"bundleIdentifier": "dk.example.synthetic.cotraining"` and no `infoPlist` camera, microphone or photo key
- [ ] Step 6.4: Negative control: with `COTRAINING_BUILD_PROFILE=production` and `COTRAINING_IOS_BUNDLE_ID` unset, `npx expo config --type public` exits non-zero and prints the guard's message naming `COTRAINING_IOS_BUNDLE_ID`; restore by setting it again and rerun: exit 0 and the bundle id shown. Record both outputs in the changes log
- [ ] Step 6.5: Secret and bounds scan of the diff: `git -C C:/dev/af-wt/wp0-mobile-shell diff --name-only` and `git ls-files --others --exclude-standard` list only files this plan names; `grep -rnEi "expo-camera|expo-notifications|expo-image-picker|WebSocket|NSCameraUsage|aps-environment" apps/mobile --exclude-dir=node_modules` prints nothing
- [ ] Step 6.6: Fix minor issues inline (lint, formatting, obvious type errors)
- [ ] Step 6.7: For anything beyond minor: stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The repository check passes with the mobile steps — Command: `node scripts/check.mjs` (exit 0; output contains `check: mobile lint ok`, `check: mobile typecheck ok`, `check: mobile test ok`) — Traces to: task Verification
- The lockfile is consistent — Command: `npm ci` (exit 0) — Traces to: task ("keep the root lockfile consistent")
- The JS bundle builds on Windows — Command: `npx expo export --platform ios --output-dir dist` in `apps/mobile` (exit 0) — Traces to: task Verification
- The bundle id comes from the environment — Command: `COTRAINING_IOS_BUNDLE_ID=dk.example.synthetic.cotraining npx expo config --type public` in `apps/mobile` (output shows that id) — Traces to: task Verification
- The production config refuses a missing bundle id — Command: `COTRAINING_BUILD_PROFILE=production npx expo config --type public` with the id unset (non-zero exit, message names `COTRAINING_IOS_BUNDLE_ID`) — Traces to: task Verification (negative control)
- A missing translation key fails the check — Command: the Step 4.2 negative control (`node scripts/check.mjs --keep-going` exit 1) — Traces to: AC-8.6
- No credential or out-of-bounds API in the slice — Command: the Step 6.5 greps (no output) — Traces to: task Bounds (D6), CLAUDE.md No secrets

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The app runs as a development build, not Expo Go — How to verify: David builds `--profile development` on EAS and opens it on his iPhone; not possible on this Windows machine without his login — Traces to: AC-0.4
- `docs/RELEASE-IOS.md` takes David from nothing to the build in TestFlight internal testing — How to verify: David follows it; the `eas` steps are his — Traces to: AC-10.1, WAVE-PLAN change 6
- `eas.json`'s per-profile `env` is applied when eas-cli evaluates `app.config.ts` — How to verify: David's first `eas build` with an id unset stops with the guard's message; offline this is unverifiable without a login (research §External, UNVERIFIED) — Traces to: research Open Decision 3
- The home screen reads well in Danish and English — How to verify: David switches the language on the device — Traces to: AC-8.6

## Testing

- Test first: Phase 2 writes all six suites before any implementation; the red run is recorded (AGENTS.md Conventions). There is no existing behaviour to characterise (task kind new); the existing Python and contracts steps of `check.mjs` are the regression guard for the files this slice touches outside `apps/mobile`, and they must stay `ok`.
- Suites (jest-expo, RNTL 14): `app.config.test.ts` (config guard, env, D6 permissions), `lib/api/health.test.ts` and `lib/api/config.test.ts` (network mocked, no real endpoint is ever called: no test reaches a client or hosted endpoint), `lib/i18n/catalogues.test.ts` and `locale-store.test.ts` (AC-8.6), `features/home/HomeScreen.test.tsx` (loading, ok, error and retry, locale switch; `/health` mocked).
- Negative controls: Step 4.2 (a key drift fails `check.mjs`), Step 6.4 (the production config refuses a missing bundle id). Restore with `git checkout --` or by re-applying the recorded original text, and confirm the restore by `git diff`.

Why it was not caught: N/A - new work, nothing escaped an existing test

## Falsifiable Verification

- `node scripts/check.mjs` runs the mobile lint, typecheck and test steps. Fails when: its output lacks any of `check: mobile lint ok`, `check: mobile typecheck ok`, `check: mobile test ok`, or it exits non-zero
- A catalogue key drift is caught. Fails when: after renaming one key in `da.ts`, `node scripts/check.mjs --keep-going` still exits 0
- The bundle id comes only from the environment. Fails when: `npx expo config --type public` with `COTRAINING_IOS_BUNDLE_ID=dk.example.synthetic.cotraining` shows any other `bundleIdentifier`, or `grep -rn "dk.example" apps/mobile --exclude-dir=node_modules` finds it outside a test file
- Every EAS profile fails loudly without ids. Fails when: `COTRAINING_BUILD_PROFILE=production npx expo config --type public` with the bundle id unset exits 0, or any `app.config.test.ts` strict case passes without a throw
- The base URL is configuration, not component code. Fails when: `grep -rn "4710\|http://" apps/mobile/app apps/mobile/features --include=*.tsx` finds a match outside a test file
- The iOS bundle builds. Fails when: `npx expo export --platform ios --output-dir dist` exits non-zero
- The lockfile matches the manifests. Fails when: `npm ci` exits non-zero
- The shell declares no camera or push capability (D6). Fails when: the public config contains `NSCameraUsageDescription`, `NSMicrophoneUsageDescription`, `NSPhotoLibraryUsageDescription` or `aps-environment`, or the Step 6.5 grep prints a line

## Bug Class and Guard

N/A - task kind new; no defect class is being fixed

## Risks

- Metro or Jest fails with hoisted workspace dependencies on Windows (duplicate React, long paths) — Mitigation: the export smoke runs in Step 1.5 before app code; `npm ls react` in Step 1.2 proves one copy; on failure the implementer stops and hands back rather than adding a `metro.config.js` workaround not in this plan
- ESLint 10 and `eslint-config-expo` 58 do not pair — Mitigation: versions come from `npx expo install`; fallback pin recorded as a W1a decision (Step 1.6)
- `npx expo install` writes an `apps/mobile/package-lock.json` instead of updating the root lockfile — Mitigation: Step 1.2's fallback (`npm install -w`) and the Step 6.1 `npm ci`; no nested lockfile is committed
- The `eas.json` per-profile `env` is not applied during eas-cli's local config read — Mitigation: the guard also honours `EAS_BUILD_PROFILE`, which EAS sets on its builders, so the build fails at the latest on the builder; RELEASE-IOS.md tells David to export the ids before building
- `expo-router` treats a test file under `app/` as a route — Mitigation: screens live in `features/`, `app/` files only re-export (Derived Objective)
- Typed routes break `tsc` until a dev server ran — Mitigation: typed routes stay off; `types/expo.d.ts` is committed instead of the generated `expo-env.d.ts`
- Spawning `npm` from `check.mjs` fails on Windows — Mitigation: the steps run the bins with `process.execPath`, like the contracts step
- A real credential or real identifier slips into a file — Mitigation: only synthetic ids in tests (`dk.example.synthetic.cotraining`, an all-zero UUID); the Step 5.1 and 6.5 scans
- The Node floor bump to 22.13 breaks someone on Node 20 — Mitigation: the build machine runs 24.11.1 and Expo 58 itself refuses Node 20; recorded as a decision

## Open Decisions (resolve before implementing)

Nobody can be asked in this run: each is taken on its recommendation, logged in `docs/DECISIONS.md` under W1a (Step 5.5), and David may override any of them at the plan gate.

- 1. Expo SDK — Recommended: SDK 58 (npm `latest` 58.1.4; 59 is `next`), versions chosen by `npx expo install`. Impact if deferred: none; a bump is a later slice
- 2. HTTP client — Recommended: a typed `fetch` wrapper in `lib/api/health.ts` over `@cotraining/contracts` types, not `openapi-fetch` (research Alternative A). Impact if deferred: none; the wrapper keeps a later swap local
- 3. Configuration variables — Recommended: `COTRAINING_IOS_BUNDLE_ID` (O1, no default), `COTRAINING_EAS_PROJECT_ID`, `EXPO_PUBLIC_API_BASE_URL` (default `http://localhost:4710`), `COTRAINING_BUILD_PROFILE` set by each `eas.json` profile. Impact if deferred: RELEASE-IOS.md names these; renaming later touches both
- 4. Node floor — Recommended: root `engines.node` `>=22.13` and CLAUDE.md "Node 22.13+". Impact if deferred: CLAUDE.md states a Node version Expo 58 refuses
- 5. TypeScript — Recommended: pin 5.9.3 in the mobile workspace (the contracts pin), not 7.x. Impact if deferred: none
- 6. App version source — Recommended: `cli.appVersionSource: "remote"` with `ios.autoIncrement: true` on `production`, so EAS owns the build number. Impact if deferred: eas-cli asks David on the first build
- 7. Locale — Recommended: Danish default and fallback, a Zustand store drives `i18n.changeLanguage`, a da/en switch on the home route; no device-language detection (`expo-localization`) in W1a. Impact if deferred: AC-8.6's runtime switch would have no testable surface
- 8. Store metadata — Recommended: stays in W18 (WAVE-PLAN change 6); RELEASE-IOS.md covers TestFlight internal testing only. Impact if deferred: none
- 9. Strict scope (deviation from research Open Decision 3, which made only `preview` and `production` strict) — Recommended: strict on every EAS profile, `development` included, whenever `COTRAINING_BUILD_PROFILE` or `EAS_BUILD_PROFILE` is set: a development build on EAS also needs the real bundle id and project id, and the task asks every build to fail loudly. Local tooling (tests, `expo export`, `expo start`) sets neither variable and keeps the placeholder. Impact if deferred: a development build could be signed with `invalid.cotraining.placeholder`
- 10. Export compliance — Recommended: `ios.config.usesNonExemptEncryption: false` (the app uses only the platform's HTTPS), so TestFlight does not hold each build for the encryption question. Impact if deferred: David answers it in App Store Connect per build. David confirms this at the gate, since it is a declaration to Apple in his name
- 11. App icon — Recommended: a flat single-colour 1024x1024 placeholder `assets/icon.png`, because App Store Connect rejects an upload without one; the art-direction icon (`design/art/`) is a later design slice. Impact if deferred: `eas submit` fails validation
- 12. Screen layout — Recommended: `app/` route files only re-export; the screen and its test live in `features/home/`. Impact if deferred: none
- 13. No `eas-cli` dependency — Recommended: `eas-cli` is not added to any `package.json`; David runs it globally or by `npx eas-cli@28`. Impact if deferred: none

## Out of Scope

- Running `eas build`, `eas submit`, `eas init`, `eas login` or any Apple or Expo sign-in — Reason: David's actions (task; WAVE-PLAN change 6)
- Camera, microphone, photo library, push, realtime, upload code or permissions; `modules/dual-capture/`; `lib/push/` — Reason: D6 bounds until C1 to C4 close
- The hosted API and pointing the app at it — Reason: no hosted environment exists yet; RELEASE-IOS.md tells David how once it does (AC-0.4 later)
- `apps/web` and adding `apps/*` to the workspaces — Reason: `wp0-web-static` is a later slice (WAVE-PLAN change 7)
- Android build profiles beyond the defaults, Play internal testing — Reason: only iOS is exercised in W1a (research Assumptions)
- Device-language detection (`expo-localization`) — Reason: Open Decision 7
- Design-system tokens, art-direction icon and real screens — Reason: later design and feature slices; `lib/theme.ts` only keeps raw values out of the one component
- Store metadata, screenshots, privacy labels — Reason: W18 (WAVE-PLAN change 6)
- CI, a git remote, deployment, the secret-scan step promised for W1 in W0 decision 7 — Reason: not this slice's task; no remote exists
- Device flows (Maestro, `e2e/`) — Reason: WP10
- Any edit in the AgentFabrikken platform repository — Reason: task
