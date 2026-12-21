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

## W1b decisions (slice `wp0-ci-secretscan`, 2026-12-21)

Taken unattended on the plan's recommendation; David may override any of them. Nothing was pushed or deployed and no cloud call was made (D6).

1. **Own scanner, no tool pinned.** `scripts/secret-scan.mjs` is a zero-dependency Node scanner that runs as the first step of `scripts/check.mjs`, so the local check and CI use one rule set (AC-0.2 "the same commands run locally"). gitleaks is not part of the chain: it would be a second rule set and a binary to pin on every machine. No npm or Python dependency was added.
2. **Rules:** `aws-access-key-id`, `private-key`, `github-token`, `slack-token`, `api-secret-key`, `azure-account-key`, `jwt`, `url-credentials` and `generic-assignment` (a key named like password, secret, token, api key or client secret assigned a literal of 8 or more characters). A value starting with `$` is a reference and passes (`${{ secrets.X }}`); a bare (unquoted) value must end its line and hold a character outside letters, `_` and `.`, so an identifier such as `administratorLoginPassword: pgAdminPassword` in Bicep passes. Output names path, line, rule and the first 4 characters with the length, never the value (AC-X9: no secret in CI logs).
3. **Allowlist,** each entry with its reason in the code: the value `dev-only-not-a-secret` (W0 decision 8); the value `Planted-not-a-real-1`, the synthetic planted value of `infra/verify.mjs --self-test` quoted in the W1a tracking logs; the value of the built-in Azure role definition id Key Vault Secrets User in `infra/main.bicep`, public and not a credential. A `path` entry must name the rule ids it covers (`rules`) and covers only those, so it can never silence every rule in a file; there is none today. The first version had path entries for `package-lock.json` and `services/api/uv.lock` that silenced every rule, a credential URL included, while suppressing nothing; they were removed in the review rework (F-M1), and both lockfiles scan clean. Files with a NUL byte in their first 8000 bytes are skipped as binary and files over 2 MB are skipped and named in the output. When the scan runs on this repository, an entry that suppressed nothing, or a `path` entry that names no tracked file, fails the scan as stale; "this repository" is the directory the script lives in, compared by real path, and `scripts/secret-scan.test.mjs` covers that CLI path end to end with a copy of the script in a temp repo.
4. **Scope:** the working-tree bytes of every tracked file and every staged blob (added, copied, modified, renamed). In CI the staged half always sees an empty index (a fresh checkout stages nothing), by design: there the tracked tree is the scan, and the staged half serves a local check run before a commit. History is not scanned by the chain. A one-off `gitleaks git --redact` (8.30.1, installed on the build machine) over the 8 commits on 2026-12-21 reported one finding, the role definition id of item 3 (`generic-api-key`, `infra/main.bicep:56`): a false positive. David runs it again before the first push.
5. **Actions pinned to commit SHAs** in `ci.yml`, each with its tag as a comment, resolved by an unauthenticated read-only `git ls-remote --tags` on the action's repository: `actions/checkout` v7.0.1, `actions/setup-node` v7.2.0, `astral-sh/setup-uv` v10.4.2 (lightweight tags, so the SHA is the commit). This replaces W1a infra decision 8 for `ci.yml`; `deploy.yml` keeps its major tags (not this slice's file). `scripts/ci-workflow.test.mjs` fails a `uses:` line without a SHA and tag. `actions/checkout` runs with `persist-credentials: false` (the job never pushes), the token stays `contents: read` with no job-level override, and only pull-request runs cancel their older run (`cancel-in-progress` on `pull_request` events), so a newer push to `main` never cancels a `main` run; the test checks the first two, and that no `secrets.` or `vars.` is read. `check.mjs` runs every `scripts/*.test.mjs`.
6. **`check.mjs` runs `infra/verify.mjs --self-test` and `infra/verify.mjs`,** closing the "not wired" note of W1a infra decision 7. The fast check now needs a Bicep CLI.
7. **CI toolchain:** Node 22 by `actions/setup-node`, uv 0.13.3 (the build machine's version) by `astral-sh/setup-uv`, Python 3.12 through `uv sync --project services/api --frozen`, Bicep 0.43.8 by `az bicep install --version v0.43.8` (W1a infra decision 11; the runner's Azure CLI is used only to download the binary, with no sign-in). The compose smoke uses the runner's Docker.
8. **`ci.yml` validated locally only:** a PyYAML 6.0.3 parse (the machine's Python, nothing added to a lockfile) reads `on` as `push` and `pull_request`, and `scripts/ci-workflow.test.mjs` checks the structure in the chain. actionlint is not installed and was not run. `ci.yml` has not run: there is no remote.
9. **Not in this slice:** `npm audit`, `pip-audit` and an SBOM (THREAT-MODEL T14), a pre-commit hook, and SHA pins for `deploy.yml`.

## W2 decisions (slice dom-time-rules, 2026-12-21)

Taken unattended on the plan's recommendation; David may override any of them. The rules live in `services/api/cotraining/domain/zone_time.py` and `planning_rules.py`; nothing was added to `settings.py`, `pyproject.toml` or `uv.lock`.

1. **tz data: the domain takes a `tzinfo`, and the project needs `tzdata`.** The uv environment has no tz database (`zoneinfo.TZPATH` is empty, `ZoneInfo('Europe/Copenhagen')` raises `ZoneInfoNotFoundError`) and the `python:3.12-slim-bookworm` base image ships none either, so `ZoneInfo(key)` would fail at the first handler call in production. The domain never resolves a key: the caller passes the pact's zone as a `tzinfo` (a `ZoneInfo` in production). The integrator adds `tzdata` as a runtime dependency to `services/api/pyproject.toml` and regenerates `uv.lock` (outside this slice's files). Until then the DST and half-hour tests run on the test-only rule zones in `services/api/tests/domain/zones.py` (Europe/Copenhagen, Asia/Kolkata, Australia/Adelaide, 2025-2029 rules), and `test_zones.py`'s `ZoneInfo` cross-check skips with that reason; it compares the UTC offset every half hour of 2026-2028 and, on every transition day, local-to-UTC for fold 0 and 1 every quarter hour, and passed 20/20 under the build machine's own Python 3.13, which has tz data.
2. **Lock week.** The plan for the week starting on Monday W locks at the last `plan_lock` weekday and time before W's Monday 00:00 (by default Sunday 20:00 of the preceding week), in the pact zone. "Last week" for auto-plan is that preceding week.
3. **Half-open week.** A pact week runs from local Monday 00:00 inclusive to the next local Monday 00:00 exclusive (BRIEF "Monday 00:00 to Sunday 23:59", without losing Sunday 23:59:30). A week with a DST change is 167 or 169 hours long.
4. **Gap and overlap policy: PEP 495 fold 0.** A local time that does not exist (spring forward, Copenhagen 2027-03-28 02:30) is placed with the offset before the change, so it lands at 03:30; a local time that occurs twice (fall back) takes its first occurrence. Local times are built from a date plus a time, never by adding days to a local aware datetime.
5. **Elapsed versus wall-clock.** `verify_timeout_hours`, `rescue_window_hours` and `callout_after_minutes` are exact elapsed durations added to a UTC instant, so a 24-hour window can end at 21:00 local across a fall-back night; week, day close and lock are wall-clock in the pact zone. Every instant the rules return is UTC (AC-X5: stored as UTC).
6. **Reschedule.** Checked in this order: the original slot has not started (`now < slot_start`), the user's count of approved and pending requests in that pact week is below `reschedules_per_user_per_week`, the new start is in the future, and the new start lies in the original slot's pact week. The partner's approval counts only when given strictly before both the original and the new start (the earlier of the two): an approval after a proposed earlier start has passed has nothing left to approve. Otherwise, or without approval, the original start stands (AC-3.4). Amended in the review rework (F-M1).
7. **Auto-plan.** For a user with no plan at lock (AC-3.3), last week's slots carry over on the same weekdays at the same local start times, chronologically, truncated to the weekly target by dropping the latest. Fewer slots than the target give a `shortfall` count and no invented day; a partial plan at lock is the handler's call. The target must lie in `weekly_target_range`.
8. **Missing keys.** None was needed: every number the rules use comes from `Settings` (`plan_lock`, `weekly_target_range`, `reschedules_per_user_per_week`, `callout_after_minutes`, `verify_timeout_hours`, `rescue_window_hours`). The Monday 07:00 week recap and quiet hours are WP7 and not computed here. A future rule number without a key becomes a keyword parameter recorded here, never a literal and never a `settings.py` edit outside its owner.
9. **`snap_window._require_aware` is not reused.** `zone_time.require_aware` is a public copy; folding the two is for the `dom-moment-draw` slice, which owns `snap_window.py`. `cotraining/domain/__init__.py` re-exports nothing; callers import the two modules directly.

## David's decisions

- **O1, iOS bundle identifier: `dk.dsgit.cotraining`** (proposed 2026-12-21 and unopposed by David; he can still change it before the first build). It is permanent for the App Store record. Builds run under the Expo owner `dsgronborgs-team` and the Azure subscription `AgentFabrikken-Central`, resource group `rg-cotraining` in swedencentral. Per W1a mobile decision 3, these identifiers are set in the build environment (`COTRAINING_IOS_BUNDLE_ID`) and recorded here, not in the config.
- **Build identifiers in `eas.json`** (2026-12-21). The first EAS build failed in *Read app config*: the builder re-evaluates `app.config.ts`, and the ids were set only in the local shell. Both ids now sit in every `eas.json` profile's `env`. This replaces W1a mobile decision 3's "set in the build environment" for these two; the config guard is unchanged.
- **Host now, before W3** (David, 2026-12-21, after the first TestFlight build): the hosted environment goes up now, so the TestFlight app reaches a real API and infrastructure problems surface early. With it David accepts Key Vault purge protection (W1a infra decision 4; the vault name stays reserved 7 days after a teardown) and PostgreSQL `Standard_B1ms` at about 15 USD a month. `decommissionDate` is 2027-03-21. Steps 1 to 3 of docs/DEPLOY.md are `scripts/hosting-setup.ps1`, which David runs; the image is built by the manual `image` workflow with the repository's own token. Creating the repository, pushing, and every deploy stay David's.

## Spec inconsistencies and their resolution

No spec file is edited from this repository; each is resolved in favour of the accepted architecture and recorded here.

- SPEC section 5 deploys "on push to `main`"; W1a makes `deploy.yml` manual (`workflow_dispatch`). See W1a decision 1.

- BRIEF:189 names `uvicorn cotraining.api:app` and three entrypoints; ARCHITECTURE:94 names `cotraining.http:app` and four. ARCHITECTURE wins (SPEC amended to four, D6).
- SPEC AC-X1/AC-X4 name `services/api/domain/`; ARCHITECTURE 2.2 names the package `cotraining.domain`. See W0 decision 1.
- The BRIEF repository layout (BRIEF:139-148) lacks `e2e/`; ARCHITECTURE 10 has it. ARCHITECTURE wins.
- BRIEF's `video_max_seconds` is retired by SPEC 6A (video dropped with D4); it is not a settings key.
