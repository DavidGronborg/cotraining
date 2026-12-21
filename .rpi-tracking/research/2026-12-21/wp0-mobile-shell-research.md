<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp0-mobile-shell | agent: research:wp0-mobile-shell -->
# Research: wp0-mobile-shell (CoTraining W1a: Expo dev-build shell and TestFlight track)

**Commit:** a979753e880c549ae4fc044909fd6bc64908a1ee
**Branch:** run/wp0-mobile-shell
**Repo:** cotraining (worktree C:/dev/af-wt/wp0-mobile-shell)
**Date:** 2026-12-21

Build `apps/mobile`: an Expo development-build app with expo-router, TanStack Query, Zustand, i18next (da default, en), calling `GET /health` through `@cotraining/contracts`; plus `eas.json`, `app.config.ts` and `docs/RELEASE-IOS.md` so a build reaches David's iPhone through TestFlight internal testing; wired into `scripts/check.mjs` and the root workspaces. Researched so the plan needs no re-investigation. Repo rules: `CLAUDE.md`, `AGENTS.md`, `docs/DECISIONS.md` read; the check is `node scripts/check.mjs` (CLAUDE.md "Commands"). No platform script is used for build or test.

## Scope and Success Criteria

- Scope in: `apps/mobile/**`, root `package.json` workspaces and `package-lock.json`, `scripts/check.mjs` (mobile steps), `CLAUDE.md` commands, `apps/mobile/AGENTS.md`, `docs/RELEASE-IOS.md`, `docs/DECISIONS.md` (W1a heading), `.gitignore`. Out: camera, push, realtime and upload code; the web app; CI; any `eas build`, `eas submit` or login; any credential; the hosted API.
- Assumptions:
  - "Current stable SDK" is SDK 58: npm dist-tag `latest` of `expo` is 58.1.4 (`npm view expo dist-tags`, 2026-12-21); `next` is 59.0.5 (not stable).
  - Only iOS is exercised (David's iPhone); Android config stays default and unused.
  - Nobody can be asked: the choices under "Open Decisions" are taken on the recommendation and logged in `docs/DECISIONS.md`.
- Success criteria for this research:
  - the planner can start without re-investigating dependency versions, the fail-loudly mechanism or the check wiring;
  - the selected approach is supported by cited evidence.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp0-mobile-shell --term wp0-mobile-shell --term apps/mobile --term expo-dev-client --repo C:/dev/cotraining` exited 1 with 31 hits, all dispositioned unrelated or self. The pickaxe and head-file hits are W0's `wp0-skeleton` plan, research, changes and seal files, which only name this slice and the empty `apps/mobile/` directory (it holds only `AGENTS.md`: "Empty by design until W1"). The worktree-file hits repeat those files in sibling worktrees (`wp0-infra-bicep`, `wp1a-union`, this one). The branch hit is `run/wp0-mobile-shell` itself: this worktree's branch, at the same commit as HEAD (a979753), with no commits of its own. No Expo, `eas.json` or `app.config.ts` exists at the commit.
- Task kind: new - STAGE-INPUT `taskKind` is `new`; nothing like the Expo shell exists yet.
- Premise: N/A - new work, no existing behaviour to confirm. The facts it builds on were read anyway: `/health` exists with operationId `getHealth` and `HealthResponse` (`packages/contracts/openapi.json:27-50`, `packages/contracts/src/index.ts:5`).

## Research Questions

1. Which Expo SDK and dependency versions, and what do they require of Node, React and the test stack?
2. How does the app consume `@cotraining/contracts` (types only) to call `/health`?
3. How does `app.config.ts` take the bundle id, EAS project id and API base URL, and fail loudly at build time?
4. What does `eas.json` need for development, preview and production, and what are David's hand steps?
5. How do the mobile checks join `scripts/check.mjs` and the npm workspaces without breaking the lockfile and the contracts check?
6. What layout, test approach and i18n approach fit the architecture?

## Selected Approach

**Expo SDK 58 dev-client app as an npm workspace `@cotraining/mobile`, a typed `fetch` health call over `@cotraining/contracts` types, a config-time guard in `app.config.ts` keyed on an EAS profile variable, and mobile steps appended to `scripts/check.mjs`.**

**Rationale:** SDK 58 is `latest`, and `expo-dev-client`, `expo-router`, `jest-expo` and `expo-localization` all have 58.x releases (npm, 2026-12-21). The contracts package is types only and says "No runtime code here beyond type exports" (`packages/contracts/AGENTS.md`, Boundaries), so the HTTP call is app code; one `GET` does not justify a new runtime dependency (supply chain is a stated concern, TECH-SPEC.md:35,86 in the platform delivery record). Config comes from `app.config.ts` as a function of `process.env`, which keeps the base URL out of components and gives the build-time failure the task asks for. `check.mjs` already spawns Node scripts directly with constant arguments (`scripts/check.mjs:30-48`), so mobile steps follow the same shape.

**Pattern reference:** `scripts/check.mjs:41-49` (`FAST` step list, `spawnStep`); `packages/contracts/package.json` (workspace package with a `check` script); `packages/contracts/src/index.ts:5` (`HealthResponse` re-export); `packages/contracts/scripts/check-stale.mjs:14-25` (`tscBin()` locating `typescript/bin/tsc` without a shell).

**Implementation impact (preview, not a plan):**

- `apps/mobile/`: `package.json` (`@cotraining/mobile`, private), `app.config.ts`, `eas.json`, `tsconfig.json`, `babel.config.js` (`babel-preset-expo`), `metro.config.js` only if the export needs it, Jest config (preset `jest-expo`), ESLint config (`eslint-config-expo`), `app/_layout.tsx`, `app/index.tsx`, `lib/api/` (config reader, `getHealth`), `lib/i18n/` (`index.ts`, `da.ts`, `en.ts`), a Zustand locale store, tests beside code, and `AGENTS.md` with its Commands section filled.
- Root: `package.json` `workspaces` gains `apps/mobile`; `package-lock.json` regenerated by one `npm install`; `scripts/check.mjs` gains mobile lint, typecheck and test steps; `CLAUDE.md` Commands and Structure rows; `docs/RELEASE-IOS.md` new; `docs/DECISIONS.md` W1a section; `.gitignore` gains `.expo/`, `dist/`, `ios/`, `android/`.

## Evidence

### Codebase

- `CLAUDE.md` (Commands, Ports) - API on host port 4710; `curl -fsS http://localhost:4710/health` returns `{"status":"ok"}`; "Change a port in `infra/compose.yaml`, this table, `infra/AGENTS.md` and `scripts/check.mjs` together". The default base URL is `http://localhost:4710`.
- `apps/mobile/AGENTS.md` - promises `app/`, `features/*`, `lib/api/`, `lib/push/`, `lib/i18n/`, `modules/dual-capture/`. Boundaries: development and release builds only, never Expo Go (AC-0.4); "Every screen string is in both catalogues". Commands: "None yet ... W1 adds their test and build commands here and to `scripts/check.mjs`".
- `package.json:4-6` - `"workspaces": ["packages/*"]`, `engines.node >=20`. Machine: Node v24.11.1, npm 11.6.2 (`node -v`, `npm -v`). Expo 58 declares `engines.node ^22.13.0 || ^24.3.0 || ^26.0.0 || >=27.0.0` (`expo@58.1.4` package.json), so Node 20 does not satisfy it; root `engines` and CLAUDE.md "Node 20+" need aligning (Open Decision 4).
- `scripts/check.mjs:22-33,41-49` - `ROOT`/`API` constants; `spawnStep(cmd, argv, cwd)` with `stdio: 'inherit'`, no shell; `FAST` array of `[name, fn]`; the contracts step runs `node packages/contracts/scripts/check-stale.mjs`. Flags `--full` and `--keep-going` exist. Spawning `npm` directly fails on Windows without `npm.cmd`, so mobile steps run Node entry points (for example Jest's and tsc's bin files) the way `check-stale.mjs:14-25` finds `tsc`.
- `packages/contracts/package.json` - private, `type: module`, `types: src/index.ts`, exports `types` only; devDependencies `openapi-typescript 7.13.0` and `typescript 5.9.3`, pinned. `tsconfig.json`: strict, `moduleResolution: bundler`, `isolatedModules`.
- `packages/contracts/src/index.ts:2-5` - exports `paths`, `components`, `operations` and `HealthResponse`. `openapi.json:27-50` - `GET /health`, operationId `getHealth`, a 200 response of `HealthResponse`; no error response is declared.
- `.gitignore` has `node_modules/` and Python entries but no Expo entries. `.gitattributes`: `* text=auto eol=lf`.
- `docs/DECISIONS.md` - the W0 section's form: numbered items under "Taken unattended on the plan's recommendation; David may override any of them"; the W1a section follows it.
- `apps/web/` holds only `AGENTS.md`; `wp0-web-static` is a later slice (WAVE-PLAN change 7), so the root `package.json` and lockfile are this slice's alone in W1a.
- Platform delivery record (read-only): SPEC.md:122 (AC-0.4: app calls `/health` on the hosted environment once David has created it; dev or release build, not Expo Go), SPEC.md:213 (AC-8.6: every string in `da` and `en`, a test fails on a missing key, runtime locale switch), SPEC.md:226 (AC-10.1: TestFlight and Play internal), SPEC.md:243-262 (Constraints: Expo, expo-router, TanStack Query, Zustand, i18next; synthetic data only; no camera outside D4 rules); WAVE-PLAN.md:24 (change 6: EAS Build cloud approved, Apple Team ID, bundle id O1, Expo account and hosted backend are David's, slice writes no credential), WAVE-PLAN.md:25 (change 7: W1a split), WAVE-PLAN.md:33-37 (row `wp0-mobile-shell`); ARCHITECTURE.md:60-72 (mobile modules), ARCHITECTURE.md:313 (credentials are CI secrets or EAS-held, never in the repo); TECH-SPEC.md:11 (mobile row: expo-localization + i18next, dev and release builds only).

### External

- npm registry (2026-12-21): `expo` latest 58.1.4; `expo-dev-client` 58.0.23; `expo-router` 58.1.1; `jest-expo` 58.0.17; `@testing-library/react-native` 14.1.1; `@tanstack/react-query` 5.108.9; `zustand` 5.1.0; `i18next` 27.2.16; `react-i18next` 18.0.4; `expo-localization` 58.0.5; `eas-cli` 28.5.0; `jest` 30.5.2; `eslint` 10.17.0; `typescript` latest 7.1.2 (the repo pins 5.9.3).
- SDK 58 pins (`expo@58.1.4` `bundledNativeModules.json`, read from `npm pack` today): `react 19.3.0`, `react-native 0.88.2`, `expo-router ~58.1.1`, `expo-constants ~58.0.16`, `expo-linking ~58.0.17`, `expo-localization ~58.0.5`, `expo-status-bar ~58.0.6`, `expo-splash-screen ~58.0.15`, `expo-font ~58.0.12`, `expo-system-ui ~58.0.7`, `react-native-screens ~4.31.0`, `react-native-safe-area-context ~5.11.1`, `react-native-gesture-handler ~3.3.0`, `react-native-reanimated 4.7.1`, `jest-expo ~58.0.17`. The implementer installs with `npx expo install <packages>` so Expo picks the matching versions, then commits the result.
- Peer dependencies (`npm view <pkg> peerDependencies`, today): `expo-router` wants `expo-constants`, `expo-linking`, `react-native-screens`, `react-native-safe-area-context`, `@expo/metro-runtime` (several optional); `jest-expo` wants `jest ^29 || ^30` and `@react-native/jest-preset ^0.88.2`; `@testing-library/react-native@14.1.1` wants `test-renderer ^1.0.0` (not `react-test-renderer`) and `react >=19`; `react-i18next@18` wants `typescript ^5 || ^6 || ^7`.
- EAS build profile fields (https://docs.expo.dev/build-reference/eas-json/, verified 2026-12-21): `developmentClient`, `distribution` (`store` or `internal`), `ios.autoIncrement` (`true`, `"buildNumber"`, `"version"`), `cli.appVersionSource` (`local` or `remote`; when `autoIncrement` is set EAS CLI asks for it and writes it to `eas.json`; the page's example uses `remote`), submit profile `ios` keys `appleId`, `ascAppId`, `appleTeamId`, `groups`.
- https://docs.expo.dev/eas/environment-variables/ (verified 2026-12-21) describes an `environment` field on a build profile and says client-side variables are public. It does not say whether `EAS_BUILD_PROFILE` is set when eas-cli evaluates config on David's machine, nor confirm a per-profile `env` block in `eas.json`. UNVERIFIED here; see Open Decision 3 and Alternative C.

### Conventions Observed

- Constant argv, no shell, Node scripts run as `node <script>` - `scripts/check.mjs:7-8,30-35`.
- Generated types are consumed, never edited - `packages/contracts/AGENTS.md` (Boundaries).
- Every package has its own `AGENTS.md` - `CLAUDE.md` (Structure) and `AGENTS.md` (Conventions).
- Unattended decisions are numbered in `docs/DECISIONS.md` under a slice heading - its W0 section.
- Domain logic test first, the red run recorded in the changes log - `AGENTS.md` (Conventions).

## Alternatives Evaluated

### Alternative A: `openapi-fetch` (0.17.0) as the client

- Summary: the generator's companion; typed `GET("/health")` from the `paths` type.
- Pros: path-typed requests; less hand-written code as endpoints grow.
- Cons: a new runtime dependency for one call; contracts ships types only.
- Rejected because: weight and supply-chain surface (TECH-SPEC.md:86) against one endpoint. A typed wrapper in `lib/api/` keeps a later swap local; revisit when endpoints multiply.

### Alternative B: Expo Go

- Rejected because: AC-0.4 and `apps/mobile/AGENTS.md` forbid it; dual capture needs native code (SPEC.md:122).

### Alternative C: guard keyed only on `EAS_BUILD_PROFILE`

- Summary: throw when `EAS_BUILD_PROFILE` is `preview` or `production`.
- Rejected because: whether eas-cli sets it during its local config read is unverified (Evidence, External), so the guard could pass silently. The selected design sets an own variable per profile and also honours `EAS_BUILD_PROFILE`, so either route fails loudly.

### Alternative D: `eas.json` committed with placeholder ids

- Rejected because: a placeholder that builds is not "fails loudly"; ids are read from the environment in `app.config.ts` and `eas.json` holds only profiles.

## Open Decisions for the User

Taken unattended on the recommendation; David may override. Each goes to `docs/DECISIONS.md` under W1a.

1. **SDK 58, not 59.** 58 is `latest`, 59 is `next`. Recommendation: 58, with versions chosen by `npx expo install`.
2. **Typed `fetch`, not `openapi-fetch`** (Alternative A). Recommendation: a typed `fetch` wrapper in `lib/api/`.
3. **Fail-loudly mechanism.** `app.config.ts` is a function of `process.env`. Variables: `COTRAINING_IOS_BUNDLE_ID` (open item O1; no default), `COTRAINING_EAS_PROJECT_ID`, `EXPO_PUBLIC_API_BASE_URL` (default `http://localhost:4710`, CLAUDE.md Ports). Strict mode is on when `COTRAINING_BUILD_PROFILE` or `EAS_BUILD_PROFILE` is `preview` or `production`; in strict mode a missing or placeholder value throws a named error. Outside strict mode (development, tests, `expo export`) the bundle id falls back to the plainly fake `invalid.cotraining.placeholder` and the EAS project id is omitted. `eas.json` sets `COTRAINING_BUILD_PROFILE` through each profile's `env` block; the implementer verifies that block against eas-cli 28 offline (no login). If `env` is not supported, RELEASE-IOS.md has David export the variable. Negative control: with `COTRAINING_BUILD_PROFILE=production` and the bundle id unset, `npx expo config --type public` exits non-zero; with it set, the output shows the id. Recommendation: as described.
4. **Node engines.** Expo 58 needs Node `^22.13 || ^24.3`. Recommendation: raise root `engines.node` to `>=22.13` and update CLAUDE.md "Node 20+"; the machine runs 24.11.1.
5. **TypeScript** stays 5.9.3 (the contracts pin, one hoisted copy), not 7.1.2. Recommendation: pin the mobile devDependency to 5.9.3; a bump is its own change.
6. **`appVersionSource`.** Recommendation: `remote`, with `ios.autoIncrement: true` on `production`, so EAS owns the build number.
7. **Locale.** Danish default and `en` fallback; a Zustand store holds the locale and `i18n.changeLanguage` follows it; a minimal switch control on the home route makes the runtime switch testable (AC-8.6). Device-language detection (`expo-localization`) is not used in W1a.
8. **Store metadata** stays in W18 (WAVE-PLAN change 6); RELEASE-IOS.md covers only the TestFlight internal path. No decision needed.

## Potential Next Research

- Metro with hoisted workspace dependencies on Windows - Reason: no install was done in research (it writes no code); a long-path or duplicate-React failure would only show at `npx expo export --platform ios`, so the plan should run that export right after install, before app code. Reference: task Verification.
- `jest-expo` with RNTL 14 (`test-renderer`) on Node 24 / Windows - Reason: settled by the first red test run, not by reading.
- ESLint 10 with `eslint-config-expo` 58 - Reason: pairing not checked; fallback is the ESLint version Expo's template pins.
- Effect of the `expo-dev-client` config plugin on `expo config --type public` - Reason: it matters to the negative control only if the plugin throws without native folders.
