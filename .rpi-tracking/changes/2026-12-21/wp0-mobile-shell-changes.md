<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp0-mobile-shell | agent: implement:wp0-mobile-shell -->
# Changes: wp0-mobile-shell (CoTraining W1a: Expo dev-build shell and TestFlight track)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp0-mobile-shell-plan.md`
**Research:** `.rpi-tracking/research/2026-12-21/wp0-mobile-shell-research.md`
**Implementation date:** 2026-12-21
**Cadence:** run-to-handoff (unattended, wf-wave run `wf-wave-wp0-mobile-shell`; nobody to pause for)
**Repository:** `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp0-mobile-shell`, branch `run/wp0-mobile-shell`, base `a979753`. Commands taken from the repository's `CLAUDE.md` (`node scripts/check.mjs`), never the platform's. Nothing committed; nothing in the platform repository edited.

## Summary

`apps/mobile` is now an Expo SDK 58 development-build app (`@cotraining/mobile`, `expo-dev-client`, never Expo Go) with expo-router (one home route), TanStack Query, Zustand and i18next (`da` default and fallback, `en`). The home screen calls `GET /health` through a typed `fetch` wrapper over the `@cotraining/contracts` `HealthResponse` type and shows loading, ok, or a clear error state with a retry, plus a Dansk/English switch. The API base URL comes from `app.config.ts` (`EXPO_PUBLIC_API_BASE_URL`, default `http://localhost:4710`) through `lib/api/config.ts`, never from a component. `app.config.ts` takes the iOS bundle id and EAS project id from the environment and, whenever an EAS profile variable is set, refuses a missing, placeholder or malformed value with a message naming the variable and `docs/RELEASE-IOS.md`; it declares no camera, microphone, photo or push capability (D6). `eas.json` has `development` (internal, dev client), `preview` (internal) and `production` (store, iOS `autoIncrement`, remote version source) profiles and no credential or id. `docs/RELEASE-IOS.md` gives David's hand steps to TestFlight internal testing. The mobile lint, typecheck and test steps are wired into `scripts/check.mjs`; the root workspaces gain `apps/mobile`; the root lockfile holds one `react`. Tests were written first (red run below), then made green; 79 tests in 6 suites.

## Changes

### Added

- `apps/mobile/package.json` — workspace `@cotraining/mobile`, `main: expo-router/entry`, scripts `lint`, `typecheck`, `test`, `export:ios`; dependencies from `npx expo install` (SDK 58), `typescript` 5.9.3 exact
- `apps/mobile/app.config.ts` — pure, exported `buildConfig(env, base)` plus the default config function; strict guard on `COTRAINING_BUILD_PROFILE` / `EAS_BUILD_PROFILE`; `usesNonExemptEncryption: false`; no permission strings
- `apps/mobile/app.config.test.ts` — 64 cases: defaults, env pickup, every profile x both profile variables refusing missing/placeholder/malformed ids, D6 (no camera/mic/photo infoPlist key, no camera or notifications plugin, no `aps-environment`)
- `apps/mobile/eas.json` — `cli` (`>= 28.0.0`, `appVersionSource: remote`), `build.development|preview|production` each setting `COTRAINING_BUILD_PROFILE`, `submit.production: {}`
- `apps/mobile/tsconfig.json` — extends `expo/tsconfig.base`, strict; no typed routes
- `apps/mobile/types/expo.d.ts` — `/// <reference types="expo/types" />`, committed in place of the generated `expo-env.d.ts`
- `apps/mobile/babel.config.js` — `babel-preset-expo`
- `apps/mobile/jest.config.js` — preset `jest-expo`, ignores `dist/`, `.expo/`
- `apps/mobile/eslint.config.js` — `eslint-config-expo/flat`, ignores `dist/*`, `.expo/*`
- `apps/mobile/app/_layout.tsx` — imports i18n, one module-level `QueryClient`, `QueryClientProvider` around `<Stack />`, `StatusBar`
- `apps/mobile/app/index.tsx` — re-exports `features/home/HomeScreen`
- `apps/mobile/features/home/HomeScreen.tsx` — health status (loading / ok / error + retry), language switch; strings through `t()`, styles from `lib/theme`
- `apps/mobile/features/home/HomeScreen.test.tsx` — loading, ok, error and retry, runtime switch to English; `lib/api/health` and `lib/api/config` mocked
- `apps/mobile/lib/api/config.ts` — `apiBaseUrl()` from `expo-constants` `extra.apiBaseUrl`; `ConfigurationError` when missing
- `apps/mobile/lib/api/config.test.ts` — `expo-constants` mocked
- `apps/mobile/lib/api/health.ts` — `getHealth(baseUrl, fetchImpl)` typed by `HealthResponse`; `HealthError` with `kind` `http` | `network` | `shape`
- `apps/mobile/lib/api/health.test.ts` — fetch mocked; exact URL, trailing slash, 503, network failure, four bad bodies
- `apps/mobile/lib/i18n/da.ts`, `apps/mobile/lib/i18n/en.ts` — catalogues; `en: typeof da`
- `apps/mobile/lib/i18n/index.ts` — `createInstance()` + `initReactI18next`, synchronous (`initAsync: false`), `da` default and fallback
- `apps/mobile/lib/i18n/catalogues.test.ts` — key parity (lists missing keys per side), non-empty leaves, Danish at start (AC-8.6)
- `apps/mobile/lib/i18n/locale-store.ts` — Zustand `{ locale, setLocale }` driving `i18n.changeLanguage`
- `apps/mobile/lib/i18n/locale-store.test.ts`
- `apps/mobile/lib/theme.ts` — named colours, spacings, font sizes, radius (stop-gap until generated tokens)
- `apps/mobile/assets/icon.png` — 1024x1024 opaque RGB flat placeholder (4555 bytes), written by a throwaway scratch script (not committed)
- `docs/RELEASE-IOS.md` — David's ten hand steps to TestFlight internal testing, configuration table, troubleshooting, what never enters the repository

### Modified

- `package.json` — `workspaces` gains `apps/mobile`; `engines.node` `>=22.13`
- `package-lock.json` — regenerated by the installs; every pre-existing entry kept at its version (checked by script against `HEAD`); one `react` 19.3.0 and one `react-dom` 19.3.0
- `scripts/check.mjs` — `MOBILE` constant, `mobileBin()` (bin resolved lazily from `apps/mobile`, run with `process.execPath`, no shell), steps `mobile lint`, `mobile typecheck`, `mobile test` appended to `FAST`; header comment updated
- `.gitignore` — `.expo/`, `apps/mobile/dist/`, `apps/mobile/ios/`, `apps/mobile/android/`, `apps/mobile/expo-env.d.ts`
- `CLAUDE.md` — Node 22.13+, Structure row for `apps/mobile/`, Commands (`npm ci` scope, check steps, four mobile commands, pointer to `docs/RELEASE-IOS.md`)
- `AGENTS.md` — Commands: `npm ci` scope and the check's steps
- `apps/mobile/AGENTS.md` — Overview and layout, Stack (SDK 58), Boundaries (no permissions, no credentials, `eas` is David's), Commands, Configuration, Conventions
- `docs/DECISIONS.md` — new `## W1a decisions (slice wp0-mobile-shell, 2026-12-21)`, items 1 to 17

### Removed

- `apps/mobile/app.json` — written by `npx expo install` (plugin list) and deleted: the config is `app.config.ts`, and a static `app.json` beside it would be merged in silently

## Validation

### Phase 1: Workspace, dependencies and an early export smoke

- Step 1.1 `node -e "...workspaces.includes('apps/mobile')&&engines.node==='>=22.13'..."` — pass (exit 0)
- Step 1.2 `npm ls expo react typescript --workspace @cotraining/mobile` — pass (exit 0); after the react fix (see Deviations) `npm ls react react-dom --all` shows only `react@19.3.0` and `react-dom@19.3.0`
- Step 1.3 `git check-ignore -v apps/mobile/dist/x apps/mobile/ios/x apps/mobile/.expo/x` — pass (all three matched by `.gitignore:9-11`)
- Step 1.5 `npx expo export --platform ios --output-dir dist` on the stub — pass (exit 0, `_expo/static/js/ios/entry-51fd….hbc` 2.4 MB, 16 s); `dist` deleted
- Step 1.6 `npm run lint -w @cotraining/mobile`, `npm run typecheck -w @cotraining/mobile` on the stub — pass

### Phase 2: Tests first (red)

- Step 2.7 `npm test -w @cotraining/mobile` — **red, as intended** (exit 1):

  ```
  FAIL lib/api/config.test.ts        Cannot find module './config'
  FAIL lib/api/health.test.ts        Cannot find module './health'
  FAIL features/home/HomeScreen.test.tsx  Cannot find module '../../lib/api/health'
  FAIL ./app.config.test.ts          TypeError: (0 , _app.buildConfig) is not a function   (the Step 1.5 stub has no buildConfig export)
  FAIL lib/i18n/catalogues.test.ts   Cannot find module './da'
  FAIL lib/i18n/locale-store.test.ts Cannot find module './index'
  Test Suites: 6 failed, 6 total
  Tests:       0 total
  ```

  Every suite failed on a missing module or export; none on a Jest configuration error.

### Phase 3: Implementation (green)

- Step 3.1-3.5 `npm test -w @cotraining/mobile` — pass: `Test Suites: 6 passed, 6 total`, `Tests: 79 passed, 79 total`, no act() or console warnings in the output
- Step 3.2 icon check (`IHDR` 1024x1024, colour type 2) — pass
- Step 3.6 `eas.json` shape check — pass (exit 0)
- Step 3.7 `npm run lint -w @cotraining/mobile` — first run 1 warning (`import/no-named-as-default-member` on `i18n.use`), fixed with `createInstance()` (W1a decision 16), then pass; `npm run typecheck -w @cotraining/mobile` — pass

### Phase 4: Wire the checks

- Step 4.1 `node scripts/check.mjs` — pass (exit 0): `check: mobile lint ok`, `check: mobile typecheck ok`, `check: mobile test ok`, `check: all 10 steps ok (--fast)`
- Step 4.2 negative control: `da.ts` copied to the scratch directory, key `home.health.retry` renamed `retryy`, `node scripts/check.mjs --keep-going` — **exit 1** as intended: `mobile typecheck FAIL` (`TS2551 Property 'retry' does not exist …`, `TS2561 … 'retry' does not exist in type …` in `en.ts`) and `mobile test FAIL` (`missingInDa`/`missingInEn` non-empty); every other step `ok`. Restored by copying the saved file back; `cmp` against the saved copy: identical. The following full check (Phase 6) passes.

### Phase 6: Project-wide validation

- Step 6.1 `npm ci` — pass (exit 0, 53 s; proves the lockfile matches the manifests); then `node scripts/check.mjs` — pass (exit 0): uv sync, ruff check, ruff format, mypy, pytest, scan, contracts, mobile lint, mobile typecheck, mobile test all `ok`; 79 mobile tests passed
- Step 6.2 `npx expo export --platform ios --output-dir dist` in `apps/mobile` — pass (exit 0; `_expo/static/js/ios/entry-2b8574….hbc` 2.8 MB); `dist` deleted
- Step 6.3 `COTRAINING_IOS_BUNDLE_ID=dk.example.synthetic.cotraining COTRAINING_EAS_PROJECT_ID=00000000-0000-4000-8000-000000000000 npx expo config --type public` — pass (exit 0): `bundleIdentifier: 'dk.example.synthetic.cotraining'`, `extra.eas.projectId: '00000000-…'`, `extra.apiBaseUrl: 'http://localhost:4710'`; no `infoPlist` camera, microphone or photo key. With no variable set: `bundleIdentifier: 'invalid.cotraining.placeholder'`. Extra evidence: `npx expo config --type introspect` with the synthetic ids shows `infoPlist` usage keys only `NSLocalNetworkUsageDescription` (added by Expo's dev tooling, not a camera/photo/push permission) and `ITSAppUsesNonExemptEncryption: false`; `ios.entitlements` empty
- Step 6.4 negative control: `COTRAINING_BUILD_PROFILE=production` with `COTRAINING_IOS_BUNDLE_ID` unset, `npx expo config --type public` — **exit 1** as intended: `Error reading Expo config at …\apps\mobile\app.config.ts: cotraining app.config: COTRAINING_IOS_BUNDLE_ID is not set (open item O1) for build profile "production". See docs/RELEASE-IOS.md.` Restored (variable set again, same command) — exit 0, `bundleIdentifier: 'dk.example.synthetic.cotraining'`. Also the `EAS_BUILD_PROFILE=preview` route with the id unset — exit 1 with the same message for `"preview"`. The environment change was per command; no file was touched.
- Step 6.5 scans — pass: `git diff --name-only` and `git ls-files --others --exclude-standard` list only files this plan names (plus the two predecessor tracking files, which this stage did not write); `grep -rnEi "expo-camera|expo-notifications|expo-image-picker|WebSocket|NSCameraUsage|aps-environment" apps/mobile --exclude-dir=node_modules` matches only the three negative assertions in `app.config.test.ts` (the D6 guard itself) and nothing outside test files; `grep -nEi "appleId|ascAppId|BEGIN .*PRIVATE|token\s*[:=]" docs/RELEASE-IOS.md` prints nothing; `dk.example` appears only in test files; no `4710` or `http://` in `app/` or `features/` outside tests; no `expo-env.d.ts` or `.expo/` left behind
- Step 6.6 minor fixes: the lint warning in Step 3.7 only
- Line endings: no new text file contains `\r` (checked with `grep -l $'\r'`; only the binary `icon.png` matched)

### Manual verification (pending human)

- The app runs as a development build, not Expo Go — How to verify: David runs `eas build -p ios --profile development` (RELEASE-IOS.md step 10) and opens it on his iPhone — Status: **pending human verification**
- `docs/RELEASE-IOS.md` takes David from nothing to the build in TestFlight internal testing — How to verify: David follows steps 1 to 8 — Status: **pending human verification**
- `eas.json`'s per-profile `env` is applied when eas-cli evaluates `app.config.ts` — How to verify: David's first `eas build` with an id unset stops with the guard's message (the `EAS_BUILD_PROFILE` route is the fallback on the builder) — Status: **pending human verification**
- The home screen reads well in Danish and English — How to verify: David switches the language on the device — Status: **pending human verification**
- Export compliance (`usesNonExemptEncryption: false`, W1a decision 10) is a declaration to Apple in David's name — How to verify: David confirms or removes it before the first `eas submit` — Status: **pending human decision**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `package.json` |
| Step 1.2 | `[x]` | `apps/mobile/package.json`, `package-lock.json`; install route and react fix in Deviations |
| Step 1.3 | `[x]` | `.gitignore` |
| Step 1.4 | `[x]` | `babel.config.js`, `tsconfig.json`, `types/expo.d.ts` |
| Step 1.5 | `[x]` | stub `app/index.tsx`, minimal `app.config.ts`; export passed |
| Step 1.6 | `[x]` | `jest.config.js`, `eslint.config.js`; ESLint 9 (decision 14) |
| Step 2.1 | `[x]` | `app.config.test.ts` |
| Step 2.2 | `[x]` | `lib/api/health.test.ts` |
| Step 2.3 | `[x]` | `lib/api/config.test.ts` |
| Step 2.4 | `[x]` | `lib/i18n/catalogues.test.ts` |
| Step 2.5 | `[x]` | `lib/i18n/locale-store.test.ts` |
| Step 2.6 | `[x]` | `features/home/HomeScreen.test.tsx` |
| Step 2.7 | `[x]` | red run recorded above |
| Step 3.1 | `[x]` | `app.config.ts` |
| Step 3.2 | `[x]` | `assets/icon.png` |
| Step 3.3 | `[x]` | `lib/api/health.ts`, `lib/api/config.ts` |
| Step 3.4 | `[x]` | `lib/i18n/*` |
| Step 3.5 | `[x]` | `lib/theme.ts`, `features/home/HomeScreen.tsx`, `app/index.tsx`, `app/_layout.tsx` |
| Step 3.6 | `[x]` | `eas.json` |
| Step 3.7 | `[x]` | one lint warning fixed |
| Step 4.1 | `[x]` | `scripts/check.mjs` |
| Step 4.2 | `[x]` | negative control exit 1, restore byte-identical |
| Step 5.1 | `[x]` | `docs/RELEASE-IOS.md` |
| Step 5.2 | `[x]` | `CLAUDE.md` |
| Step 5.3 | `[x]` | `AGENTS.md` |
| Step 5.4 | `[x]` | `apps/mobile/AGENTS.md` |
| Step 5.5 | `[x]` | `docs/DECISIONS.md` W1a items 1-17 |
| Step 6.1 | `[x]` | `npm ci` + `node scripts/check.mjs` pass |
| Step 6.2 | `[x]` | iOS export pass |
| Step 6.3 | `[x]` | bundle id from the environment |
| Step 6.4 | `[x]` | negative control exit 1, restore exit 0 |
| Step 6.5 | `[x]` | scans clean (guard-test matches only) |
| Step 6.6 | `[x]` | nothing beyond the lint warning |
| Step 6.7 | `[x]` | nothing beyond minor to hand back |
| Step 1.2a (added) | `[x]` | `react-dom` direct dependency and lockfile react dedupe; see Deviations |

## Additional or Deviating Changes

- `react-dom` 19.3.0 added as a direct dependency of `@cotraining/mobile` (via `npx expo install react-dom`), and the root lockfile's `react`/`react-dom` entries re-resolved.
  - Reason: after the plan's installs, npm had hoisted `react@19.3.1` to the root (pulled by `react-dom@19.3.1`, an optional web peer of expo-router's Radix dependencies, whose own peer is `react ^19.3.1`) and nested the app's `react@19.3.0` under `apps/mobile/node_modules`: two Reacts, the failure the plan's Step 1.2 success criterion ("no second `react` copy") and Risk 1 exist to catch. `npm dedupe` did not fix it. Pinning `react-dom` to the SDK's 19.3.0 (as Expo's template does), then dropping the four `react`/`react-dom` lock entries and running `npm install`, leaves one `react@19.3.0` and one `react-dom@19.3.0`. Every other pre-existing lock entry is unchanged (checked against `HEAD`). Recorded as W1a decision 15.
  - Trace: Step 1.2
- `expo` itself installed with `npm install expo@~58.1.4 -w @cotraining/mobile` before the `npx expo install` calls (the first attempt warned "no workspace folder present" because the workspace was not yet in the lock; the second linked it).
  - Reason: `npx expo install` needs `expo` resolvable from the project. Every `npx expo install` then wrote to the root lockfile; no nested lockfile was created, so the plan's fallback was not needed. Recorded as W1a decision 15.
  - Trace: Step 1.2
- ESLint is 9.39.5 (what `npx expo install` chose for `eslint-config-expo` 58), not 10.
  - Reason: the plan's Step 1.6 contingency; recorded as W1a decision 14.
  - Trace: Step 1.6
- `lib/i18n/index.ts` uses `createInstance()` rather than the default `i18next` export.
  - Reason: the Expo lint rule flags `i18n.use` on the default import, and `--max-warnings 0` fails on it. Behaviour is the same; `initReactI18next` binds the instance. W1a decision 16.
  - Trace: Step 3.4, Step 3.7
- `apps/mobile/app.json`, written by `npx expo install` as a side effect, was deleted.
  - Reason: the plan has no `app.json`; `app.config.ts` is the configuration.
  - Trace: Step 1.2
- `app/_layout.tsx` also renders `expo-status-bar`'s `StatusBar`; `app.config.ts` lists only the `expo-router` plugin (not `expo-status-bar`, which `npx expo install` had added to the deleted `app.json`).
  - Reason: `expo-status-bar` is an installed dependency of the plan; its plugin is optional and changes nothing the shell needs.
  - Trace: Step 3.5
- `docs/DECISIONS.md` W1a has 17 items, not 13: the plan's 13 Open Decisions plus ESLint 9 (14), the install route and react fix (15), `createInstance` (16) and the typed-routes choice from the Derived Objectives (17).
  - Trace: Step 5.5
- Step 6.3 also ran `npx expo config --type introspect`, because the public config omits `ios.config` and `infoPlist`; it shows `NSLocalNetworkUsageDescription` (Expo dev tooling) and no camera, microphone, photo or push key.
  - Trace: Step 6.3
- The Step 6.5 bounds grep matches three lines in `app.config.test.ts`: the D6 guard's own negative assertions (`not.toContain('expo-camera')` …). No match outside tests.
  - Trace: Step 6.5

## Blockers

None.

## Release Summary

35 paths: 27 added (25 under `apps/mobile/`, `docs/RELEASE-IOS.md`, this log), 8 modified (`package.json`, `package-lock.json`, `scripts/check.mjs`, `.gitignore`, `CLAUDE.md`, `AGENTS.md`, `apps/mobile/AGENTS.md`, `docs/DECISIONS.md`), 1 side-effect file removed before it was ever tracked (`apps/mobile/app.json`).

Operator notes:

- Node 22.13 or later is now required (Expo 58). The build machine's 24.11.1 satisfies it.
- `npm ci` at the root now installs the Expo toolchain (~1,400 packages, about a minute); `node scripts/check.mjs` gains three steps (about 8 s together).
- Nothing was deployed, built on EAS, submitted, or logged in to; no git remote exists. The TestFlight path is David's, in `docs/RELEASE-IOS.md`: he chooses the bundle id (O1), creates the App Store Connect record and the EAS project, and confirms or removes the export-compliance declaration (W1a decision 10) before the first submit.
- `npm audit` reports 22 moderate advisories in the Expo toolchain's transitive dev dependencies; not addressed here (`npm audit fix --force` would break SDK pins). The W1 secret-scan and dependency work is a later slice.
- Landing note (WAVE-PLAN change 7): this slice changes the root `package.json`, `package-lock.json` and `scripts/check.mjs`, which `wp0-web-static` and `wp0-ci-secretscan` (W1b) also change; cut W1b from `main` after this lands.
