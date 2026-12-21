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

## W1a decisions (slice `wp0-infra-bicep`, 2026-12-21)

Taken unattended on the plan's recommendation; David may override any of them. Nothing was deployed and no cloud call was made (D6).

1. **Deploy trigger.** `.github/workflows/deploy.yml` runs on `workflow_dispatch` only, with `mode` defaulting to `what-if`. SPEC section 5 says "on push to `main`"; D6 and the W1a task narrow it, since pushing, merging and deploying are David's.
2. **Key Vault beside Container Apps secrets.** SPEC section 4 says secrets are Container Apps secrets; they are, as Key Vault references read by `id-cotraining`. The array parameter `keyVaultSecretNames` (default empty) is the hook for W2's database role passwords and JWT key, so a secret not yet created cannot fail the first deploy. The one deploy-time secret, the PostgreSQL admin password, is a `@secure()` parameter read from the environment variable `PG_ADMIN_PASSWORD` (GitHub secret) and stored in the vault as `pg-admin-password`. `build-params` accepts `readEnvironmentVariable('PG_ADMIN_PASSWORD', '')` with the variable unset, so the plan's fallback was not needed.
3. **PostgreSQL network.** Public endpoint with the "allow Azure services" firewall rule (`0.0.0.0`) and `require_secure_transport = ON`; no VNet. VNet integration is outside SPEC section 5 and the cost target; David can raise it later.
4. **Key Vault purge protection on,** soft-delete retention 7 days (the minimum). It cannot be switched off once deployed; `docs/DEPLOY.md` warns.
5. **Image registry.** Public GHCR image, no registry credential. Private GHCR or ACR Basic is a later (spend) decision.
6. **`decommissionDate`** is the placeholder `2099-01-01` in `main.dev.bicepparam`; David sets it to first deploy + 90 days (DEPLOY.md step 5).
7. **Secret-literal check in `infra/verify.mjs`,** not wired into `scripts/check.mjs` (owned by `wp0-ci-secretscan`, which may call it). The Bicep linter does not flag a literal assigned to a `@secure()` parameter in a `.bicepparam` (shown by the negative control), hence the own check. It also fails a literal default inside `readEnvironmentVariable` and any GUID-shaped literal in the parameter file.
8. **GitHub Actions pinned by major tag** (`actions/checkout@v4`, `azure/login@v2`); commit SHAs cannot be looked up offline. `wp0-ci-secretscan` or David may pin to SHAs.
9. **Role definition ids from knowledge.** Storage Blob Data Contributor, Storage Queue Data Contributor and Key Vault Secrets User are written in `main.bicep` unverified; David confirms them in the what-if output (DEPLOY.md step 6). The three assignments are scoped to the storage account and the vault, never the group.
10. **Deploy identity** needs Contributor plus Role Based Access Control Administrator (conditioned to the three roles) on `rg-cotraining`, because the template creates role assignments. Granting it is David's hand step.
11. **Bicep CLI.** The standalone Bicep CLI 0.43.8 (`~/.azure/bin/bicep.exe`) ran the verification; `az bicep` was denied by the build session's permission layer. `verify.mjs` therefore tries the standalone CLI first and falls back to `az bicep` (the deploy workflow runs `az bicep install` first, so the runner uses the standalone binary too).
12. **Linter warnings: none.** `bicepconfig.json` raises the secret and location rules to error and enables `use-recent-api-versions` as a warning; the build ends with zero diagnostics on API versions current in Bicep 0.43.8's types (Microsoft.App 2025-01-01, Storage 2025-01-01, PostgreSQL 2025-08-01, Key Vault 2025-05-01).
13. **`apiMinReplicas` defaults to 0** (ARCHITECTURE 2.3) as a parameter; spike S-2 decides whether WebSockets need 1, which is a cost change.
14. **Container Apps environment logs** go to `log-cotraining` with the workspace shared key read by `listKeys()` at deploy time; the key never appears in a file or an output.

Review round 2 (rework of the W1a review, same slice):

15. **PostgreSQL children are chained** with `dependsOn`: database, then the firewall rule, then the `require_secure_transport` configuration. A flexible server takes one management operation at a time, so parallel child writes would fail the first deploy (ServerIsBusy). Known platform behaviour, not observed: no cloud call was allowed.
16. **Image path lower-cased in the workflow.** `deploy.yml` lower-cases `github.repository_owner` into `CT_IMAGE`, because image references must be lower case; the published package path is lower case too (DEPLOY.md step 4). A repository variable for the image was not chosen: it would add a fifth variable to set by hand.
17. **Deploy inputs checked before sign-in** by `node infra/verify.mjs --inputs`: an empty or unset password secret, `latest` or a malformed tag, a non-lower-case image path, the parameter file's fallbacks, and in `mode: deploy` the decommission placeholder `2099-01-01`. The check receives only `secrets.PG_ADMIN_PASSWORD != ''`, never the password, which is now step-level env on What-if and Deploy only. `@minLength` on `pgAdminPassword` was not used, because `build-params` must keep passing offline with the variable unset.
18. **Linter warnings fail `verify.mjs`** unless their rule is in `ALLOWED_WARNINGS` (empty), so decision 12's "no warnings" now has a failing check, shown by a planted unused parameter.

## David's decisions

- **O1, iOS bundle identifier: `dk.dsgit.cotraining`** (proposed 2026-12-21 and unopposed by David; he can still change it before the first build). It is permanent for the App Store record. Builds run under the Expo owner `dsgronborgs-team` and the Azure subscription `AgentFabrikken-Central`, resource group `rg-cotraining` in swedencentral. Per W1a mobile decision 3, these identifiers are set in the build environment (`COTRAINING_IOS_BUNDLE_ID`) and recorded here, not in the config.
- **Build identifiers in `eas.json`** (2026-12-21). The first EAS build failed in *Read app config*: the builder re-evaluates `app.config.ts`, and the ids were set only in the local shell. Both ids now sit in every `eas.json` profile's `env`. This replaces W1a mobile decision 3's "set in the build environment" for these two; the config guard is unchanged.

## Spec inconsistencies and their resolution

No spec file is edited from this repository; each is resolved in favour of the accepted architecture and recorded here.

- SPEC section 5 deploys "on push to `main`"; W1a makes `deploy.yml` manual (`workflow_dispatch`). See W1a decision 1.

- BRIEF:189 names `uvicorn cotraining.api:app` and three entrypoints; ARCHITECTURE:94 names `cotraining.http:app` and four. ARCHITECTURE wins (SPEC amended to four, D6).
- SPEC AC-X1/AC-X4 name `services/api/domain/`; ARCHITECTURE 2.2 names the package `cotraining.domain`. See W0 decision 1.
- The BRIEF repository layout (BRIEF:139-148) lacks `e2e/`; ARCHITECTURE 10 has it. ARCHITECTURE wins.
- BRIEF's `video_max_seconds` is retired by SPEC 6A (video dropped with D4); it is not a settings key.
