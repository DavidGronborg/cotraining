# CoTraining: decisions

The decision log for this repository. Architecture decisions are ADRs under `docs/adr/`; smaller choices made while building are recorded below with their reason. The delivery record (SPEC, ARCHITECTURE, TECH-SPEC, decisions D1 to D7) lives in the AgentFabrikken platform at `delivery/cotraining/` and is not copied here.

## ADRs

| No. | Title | Status | File |
| --- | --- | --- | --- |
| 0001 | Moment scheduler: delayed queue message and a moment job | Proposed (for David at the architecture gate) | [0001-moment-scheduler.md](adr/0001-moment-scheduler.md) |
| 0002 | Real-time: WebSocket in the API, `LISTEN`/`NOTIFY` fan-out | Proposed | [0002-realtime-websocket.md](adr/0002-realtime-websocket.md) |
| 0003 | Live snaps are processed by the warm moment job | Proposed | [0003-live-snap-processing.md](adr/0003-live-snap-processing.md) |
| 0004 | Own Expo module for dual capture | Proposed; S-1 confirms or sends it back | [0004-dual-capture-module.md](adr/0004-dual-capture-module.md) |
| 0005 | Erasure against the append-only log | Proposed; closes condition C5 | [0005-erasure-append-only.md](adr/0005-erasure-append-only.md) |

The statuses are transcribed as TECH-SPEC section 3 gives them. A recorded acceptance by David changes the status line of the ADR and this table, nothing else.

## W0 decisions (slice `wp0-skeleton`, 2026-12-20)

Taken unattended on the plan's recommendation; David may override any of them.

1. **Package path.** The Python package is `services/api/cotraining/`, so the domain is `services/api/cotraining/domain/` (import `cotraining.domain`, ARCHITECTURE 2.2). SPEC AC-X4 names `services/api/domain/`; the clock/random guard scans both roots, so either reading is enforced. The AC-X4 wording should be aligned at the next SPEC touch.
2. **Host ports.** api 4710, postgres 4711, azurite blob 4712, queue 4713, table 4714, all bound to `127.0.0.1`. Chosen clear of AgentFabrikken's 4000, 4900-4901 and the 4930 block, and of 3000, 5432, 5433 and 8080, which are taken on the build machine.
3. **Repeat threshold.** `Repeat threshold: 3` in `CLAUDE.md` (the platform default is 7). There is no history here, so a repeated bug class gets a mechanical guard early.
4. **Literal-scan allowlist.** `tools/scan.py` flags every int or float literal in `cotraining/` (outside `settings.py`) equal to a settings default. Allowed everywhere: `0`, `1`, `-1`. Allowed at one site each: the entries of `services/api/tools/scan_allowlist.py`, each with a reason. There is no inline waiver comment. A stale site entry fails a test.
5. **Operational key `job_heartbeat_seconds`** (default 5), marked "Operational (W0)" in `cotraining.settings`. It is in no spec list; it exists so the idle workers' interval is not a literal the scan would have to waive.
6. **Settings without environment override in W0.** `Settings` is a frozen dataclass with code defaults only. Overrides arrive with the first consumer that needs one (W2 connection settings).
7. **`check.mjs` modes.** No flag equals `--fast` (lint, format, types, tests, scan, contracts). `--full` adds the compose smoke. W1 adds the secret scan.
8. **Compose credentials.** The Postgres password is `dev-only-not-a-secret`, a local development placeholder and not a secret. Azurite's published account key is written nowhere; W0 services need no storage access.
9. **Idle workers.** `tick`, `moment` and `media` start through their real entrypoints and write a heartbeat file; they consume no queue (D6: no WP4 I/O). Their healthcheck checks the heartbeat's age.
10. **Exemplar domain function.** `cotraining.domain.snap_window` (`window_end`, `in_window`) exists so W0 has test-first domain code and the guard scans a non-empty package. W2 `dom-moment-draw` absorbs or deletes it.

## W1a decisions (slice `wp0-mobile-shell`, 2026-12-21)

Taken unattended on the plan's recommendation; David may override any of them.

1. **Expo SDK 58.** npm `latest` (58.1.4); 59 is `next`. Versions chosen by `npx expo install`, so they match the SDK (React 19.3.0, React Native 0.88.2, expo-router 58.1).
2. **A typed `fetch` wrapper, not `openapi-fetch`.** `lib/api/health.ts` uses the `HealthResponse` type from `@cotraining/contracts`; one endpoint does not justify a new runtime dependency. Revisit when endpoints multiply; the swap stays inside `lib/api/`.
3. **Configuration variables.** `COTRAINING_IOS_BUNDLE_ID` (open item O1, no default), `COTRAINING_EAS_PROJECT_ID`, `EXPO_PUBLIC_API_BASE_URL` (default `http://localhost:4710`, the compose api), and `COTRAINING_BUILD_PROFILE`, set by each `eas.json` profile. Outside a build the bundle id is the plainly invalid `invalid.cotraining.placeholder`.
4. **Node floor 22.13.** Root `engines.node` is `>=22.13` and CLAUDE.md says Node 22.13+: Expo 58 declares `^22.13.0 || ^24.3.0 || ...` and refuses Node 20. The build machine runs 24.11.1.
5. **TypeScript 5.9.3** in the mobile workspace, the contracts pin, so one copy hoists. A bump is its own change.
6. **EAS owns the iOS build number.** `cli.appVersionSource: "remote"` with `ios.autoIncrement: true` on `production`.
7. **Locale.** Danish default and fallback; a Zustand store drives `i18n.changeLanguage`; a Dansk/English switch on the home route makes the runtime switch testable (AC-8.6). No device-language detection (`expo-localization`) in W1a.
8. **Store metadata stays in W18** (WAVE-PLAN change 6). `docs/RELEASE-IOS.md` covers TestFlight internal testing only.
9. **Strict on every EAS profile.** `app.config.ts` refuses a missing, placeholder or malformed bundle id and a missing or non-UUID project id whenever `COTRAINING_BUILD_PROFILE` or `EAS_BUILD_PROFILE` is set, `development` included: a development build on EAS also needs the real ids. (Research had made only `preview` and `production` strict.)
10. **Export compliance declared.** `ios.config.usesNonExemptEncryption: false` (the app uses only the platform's HTTPS), so TestFlight does not hold each build for the encryption question. This is a declaration to Apple in David's name: **David confirms it** before the first `eas submit`, or removes it and answers per build.
11. **Placeholder app icon.** `assets/icon.png` is a flat 1024x1024 RGB square without alpha, because App Store Connect rejects an upload without an icon. The art-direction icon (`design/art/`) is a later design slice.
12. **Route files only re-export.** The screen and its test live in `features/home/`; expo-router would turn a test file under `app/` into a route.
13. **No `eas-cli` dependency.** David runs it globally or by `npx eas-cli@28`.
14. **ESLint 9, as `npx expo install` chose it.** `eslint-config-expo` 58 pairs with ESLint 9 (`^9.39.5`); ESLint 10 was not taken. npm marks 9.39 as out of support; move with the Expo template.
15. **Install route.** `expo` was installed with `npm install -w @cotraining/mobile` (`npx expo install` needs `expo` present), everything else with `npx expo install` from `apps/mobile`, which wrote to the root lockfile; no nested lockfile exists. `react-dom` 19.3.0 is a direct dependency, as in Expo's template: without it npm hoisted `react-dom` 19.3.1 for expo-router's web peers, which pulled a second `react` (19.3.1) to the root beside the app's 19.3.0. The lockfile now holds one `react` and one `react-dom`.
16. **`i18next.createInstance()`.** `lib/i18n/index.ts` creates its own instance rather than configuring the default export, which the Expo lint rule `import/no-named-as-default-member` flags; `initReactI18next` binds it to `useTranslation()`.
17. **No typed routes.** `experiments.typedRoutes` stays off; `types/expo.d.ts` is committed in place of the generated `expo-env.d.ts`, so `tsc --noEmit` passes from a clean checkout.

## Spec inconsistencies and their resolution

No spec file is edited from this repository; each is resolved in favour of the accepted architecture and recorded here.

- BRIEF:189 names `uvicorn cotraining.api:app` and three entrypoints; ARCHITECTURE:94 names `cotraining.http:app` and four. ARCHITECTURE wins (SPEC amended to four, D6).
- SPEC AC-X1/AC-X4 name `services/api/domain/`; ARCHITECTURE 2.2 names the package `cotraining.domain`. See W0 decision 1.
- The BRIEF repository layout (BRIEF:139-148) lacks `e2e/`; ARCHITECTURE 10 has it. ARCHITECTURE wins.
- BRIEF's `video_max_seconds` is retired by SPEC 6A (video dropped with D4); it is not a settings key.
