<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp1-identity-hosting | agent: plan:wp1-identity-hosting -->
# Implementation Plan: wp1-identity-hosting (hosted API wiring: database URL and role passwords from Key Vault, manual migration job, identity variables, dev sign-in switch off by default, secret script)

**Research:** `.rpi-tracking/research/2026-12-26/wp1-identity-hosting-research.md` (commit e4b5a902b15abd154bab9cff47c7d17daf2fd563, branch run/wp1-identity-hosting)
**Date:** 2026-12-26
**Repo:** cotraining, worktree `C:/dev/af-wt/wp1-identity-hosting`. Build, test and lint commands come from its `CLAUDE.md`; every path below is relative to the worktree.
**Task kind:** change - wiring added to the existing hosted template, deploy workflow and deploy guide (research §Start Gates)
Recurrence verdict: DOWN - the class "hosted configuration that silently lacks a secret wiring, or carries a secret literal in an env entry" goes down because `infra/verify.mjs` gains an env-literal scan, a required-secretRef check and a dev-sign-in default check that run in every `node scripts/check.mjs`, and a script test cross-checks the script's secret names against the template's

Start gates (research §Start Gates): Already shipped NO, Premise CONFIRMED, Task kind change. None blocks.

## Overview

Wire the hosted Container Apps environment so the API reads its database URL, JWT signing key and identity settings from Key Vault references and parameters, add a manually triggered `caj-cotraining-migrate` job started by a new `deploy.yml` mode `migrate`, keep the dev sign-in off by default, and give David one idempotent PowerShell script that generates the secrets into Key Vault.

## Objectives

### User Requirements

- "the API's (and worker's, where they need it) database connection: the role passwords or connection settings the services read (services/api settings) from Key Vault secrets via secretRef, never a literal" — Source: task (1)
- "migrations before traffic: a Container Apps Job (manual trigger) running the alembic upgrade, plus a deploy.yml mode or step that starts it and waits, documented in docs/DEPLOY.md" — Source: task (2)
- "the identity variables from services/api/AGENTS.md: non-secret ones as bicep parameters with safe defaults, the signing key(s) as Key Vault secrets" — Source: task (3)
- "the dev sign-in switch as parameters off by default (COTRAINING_DEV_SIGNIN, the allowed synthetic emails, ALLOW_HOSTED) and the passphrase as an optional Key Vault secret ref, matching docs/DEPLOY.md's existing steps, which you then simplify" — Source: task (4)
- "a script under scripts/ that David runs (PowerShell, like hosting-setup.ps1) generating the random secrets (DB role passwords, signing key, optionally the dev passphrase) straight into Key Vault with az, printing no secret value, idempotent (never overwrites an existing secret unless asked), and setting the DB role passwords to match" — Source: task (5)
- "infra/verify.mjs must keep its secret-literal scan green and gain checks for the new parameters where cheap" — Source: task
- "Write David's ordered hand steps in docs/DEPLOY.md: run the script, deploy, run the migration job, check POST /v1/auth/dev with a synthetic address" — Source: task
- Allowed by David's earlier approval (2026-12-22): Dockerfile COPY lines for alembic; the migration job signs in as the PostgreSQL admin login, recorded as a test-environment choice to tighten before real users — Source: task
- A new `W4 decisions (slice wp1-identity-hosting, 2026-12-26)` section in `docs/DECISIONS.md` — Source: task, file ownership
- Bounds: no secret in any file, no cloud, az or gh call by the implementer, no deploy, no git remote; synthetic data only; no edit to `services/api/cotraining/domain/` or `apps/` — Source: task

### Derived Objectives

- No `services/api` change: the API keeps reading one `COTRAINING_DATABASE_URL`, so the URL itself is the Key Vault secret, composed by the script — Derived from: research §Selected Approach, Alternative A
- "Setting the DB role passwords to match" happens when the migration job runs: revision 0001 creates each role and sets its password from `COTRAINING_DB_PASSWORD_<ROLE>`, which the job reads from the same vault secrets the script wrote — Derived from: research §Selected Approach (`0001_domain_events.py:92-140`)
- The three event jobs (tick, moment, media) get no database secret: they are idle heartbeat loops — Derived from: research Alternative E
- The negative control the task names (a literal in a bicep env entry) fails nothing today, so verify.mjs needs a template env scan, not only the parameter-file scan — Derived from: research §Evidence (`verify.mjs` scans the parameter file only)
- No tracked text may contain a full credential URL shape (`scheme://user:pw@`), or the repository's `url-credentials` secret-scan rule fires; the script and docs build or describe the URL in parts — Derived from: research §Evidence (`scripts/secret-scan.mjs:28-31`)

## Root Cause and Fix

N/A - change task: the hosted wiring was never built (W1a deployed infrastructure only; W2 decision 12 deferred the hosted migration step), so there is no defect to root-cause.

## Context

### Files this plan touches

- `infra/verify.mjs` — modify: new template scans, name-only parameter rule, dev-sign-in consistency, migrate job check, `--inputs` mode `migrate`, self-test cases
- `infra/main.bicep` — modify: new parameters, fixed secret-name variables, api secrets and env, new job `caj-cotraining-migrate`, output `migrateJobName`
- `infra/main.dev.bicepparam` — modify: the new non-secret parameters, dev sign-in off
- `infra/AGENTS.md` — modify: Stack (job, deploy modes), Boundaries (secrets via `secretRef`), Commands (new checks)
- `services/worker/Dockerfile` — modify: two COPY lines for `alembic.ini` and `alembic/`
- `.github/workflows/deploy.yml` — modify: mode `migrate`, `image_tag` optional, migrate start-and-wait step, header comment
- `scripts/hosting-secrets.ps1` — add: David's secret script
- `scripts/hosting-secrets.test.mjs` — add: structural test of the script, cross-check with `main.bicep` secret names, optional PowerShell parse check
- `scripts/deploy-workflow.test.mjs` — add: structural test of `deploy.yml`'s migrate mode (mirrors `scripts/ci-workflow.test.mjs`)
- `docs/DEPLOY.md` — modify: ordered hand steps for secrets, deploy, migrate and check; simplified dev sign-in section; replace the "W2 secrets" bullet
- `docs/DECISIONS.md` — modify: new section `## W4 decisions (slice wp1-identity-hosting, 2026-12-26)` placed directly before `## David's decisions`
- `services/api/cotraining/adapters/db/config.py`, `services/api/cotraining/adapters/auth/config.py`, `services/api/alembic/env.py`, `services/api/alembic/versions/0001_domain_events.py`, `services/api/alembic.ini`, `services/api/AGENTS.md`, `services/api/cotraining/http/auth.py` — read-only reference (variable names, migration inputs, `DevSignIn` body)
- `scripts/hosting-setup.ps1`, `scripts/secret-scan.mjs`, `scripts/ci-workflow.test.mjs`, `scripts/check.mjs` — read-only reference (script shape, scan rules, test pattern, the check entry point)

### Standards to follow

- `CLAUDE.md` (cotraining) Rules — no secrets, synthetic data only, LF line endings; `node scripts/check.mjs` is the verification entry point
- `infra/AGENTS.md` Boundaries — secrets only as Key Vault references, no deploy from the repository, no ARM JSON beside the source, zero linter warnings (`ALLOWED_WARNINGS` stays empty)
- `services/api/AGENTS.md` — the identity variable table and the D8 dev sign-in guard ("Do not loosen a guard"); enabling the dev sign-in is David's act
- `scripts/hosting-setup.ps1` conventions — `#Requires -Version 7.0`, `$ErrorActionPreference = 'Stop'`, `Step`, `Invoke-AzCli`, subscription guard, crypto RNG, "exists, leave it"
- `infra/verify.mjs` conventions — every scan is an exported pure function over text, with a self-test case on an in-memory text that must fire; fold `\r\n` before parsing
- `docs/DECISIONS.md` — numbered decisions under a wave-and-slice heading with a date

### External dependencies

- Bicep CLI 0.43.8 at `~/.azure/bin/bicep` (research §Assumptions); `union()`, `concat()`, `empty()`, `@allowed` are standard Bicep
- Azure CLI with the `containerapp` extension — used only by `deploy.yml` on the runner and by David; three facts are unverified (research §External): (a) a Container Apps job container's `command` overrides the image ENTRYPOINT; (b) `az containerapp job start` returns the execution name and `az containerapp job execution show ... --query properties.status` ends in `Succeeded`, `Failed`, `Stopped` or `Degraded`; (c) asyncpg accepts `ssl=require` from the URL query. Each is recorded as an assumption in `docs/DEPLOY.md` and the DECISIONS section; David's first migrate run and first `/v1/auth/dev` call prove them
- `az keyvault secret set --file <path> --encoding utf-8` (script; read back to confirm, so a trailing-newline difference is caught rather than assumed)

## Adjacent Code

- `infra/main.bicep:349-355` `vaultSecretRefs` — the existing Key Vault reference builder for `keyVaultSecretNames`; kept for the three event jobs unchanged, and generalised for the api and the migrate job by building one reference list per resource from a name list.
- `infra/main.bicep:329-346` `sharedEnv` — names and hosts only; unchanged. `CT_PG_HOST` stays (no reader in the API, but the jobs and future slices may use it).
- `infra/main.bicep:430-466` tick job — the shape the migrate job mirrors (identity, `replicaTimeout`, `replicaRetryLimit`, `secrets`, `dependsOn: [vaultSecretsRole]`); tick, moment and media change nothing.
- `infra/main.bicep:276-282` `pgAdminPasswordSecret` — writes `pg-admin-password` on every deploy; the script reads it to compose `database-url-admin`, and recomposes when it differs, so a changed GitHub secret does not leave a stale admin URL.
- `infra/verify.mjs:83-100` `scanParams` and `:32-33` `SECRET_NAME`/`NOT_SECRET_NAMES` — the new name-only parameters `devSigninPassphraseSecretName` and `jwtPreviousKeySecretName` match `SECRET_NAME`; they get a narrower rule (Key Vault name shape) instead of the secret rule, so a passphrase-shaped value is still refused.
- `infra/verify.mjs:122-137` `checkDeployInputs` — extended for `mode: migrate` only; what-if and deploy rules unchanged.
- `.github/workflows/deploy.yml:76-111` What-if, Deploy, outputs — unchanged apart from staying gated on their modes; the outputs step gains `migrateJobName`.
- `services/api/AGENTS.md:69-71` dev sign-in guard — not edited (outside file ownership); the template only passes the variables the guard reads, and the default emits none of them.
- `services/api/alembic/env.py:30-33` — reads `COTRAINING_DATABASE_URL` through `database_url()`; the migrate job sets exactly that variable plus the five role passwords, so nothing in `services/api` changes.

## Simplest Version Considered

The smallest change: add `COTRAINING_DATABASE_URL` and `COTRAINING_JWT_SIGNING_KEY` as `secretRef` env entries on the api, add their names to `keyVaultSecretNames`, and tell David to create the two secrets by hand. That leaves no migration (the database has no tables or roles, so the API still fails), no dev sign-in switch, and hand-typed secrets. This plan adds the migration job and its deploy mode (without it nothing works), the parameters for the remaining identity variables (the task asks), the script (the task asks; it removes hand-typed secrets), and verify.mjs checks (the task asks; without them the named negative control fails nothing). It does not add Entra database authentication, password rotation, per-job database secrets or the ingress address for `COTRAINING_FORWARDED_ALLOW_IPS` (Out of Scope).

## Implementation Checklist

### [ ] Phase 0: Install and characterise

<!-- parallelizable: false -->

- [ ] Step 0.1: Install the toolchain in the fresh worktree: `uv sync --project services/api` and `npm ci` from the worktree root
  - Why: task ("The worktree is fresh: install what CLAUDE.md says"); `CLAUDE.md` Commands
  - Success: both exit 0; `node_modules/` exists
  - Validation: `uv sync --project services/api && npm ci`
- [ ] Step 0.2: Record the baseline: `node infra/verify.mjs --self-test`, `node infra/verify.mjs` and `node scripts/check.mjs --fast` on the untouched tree; note pass counts in the changes log
  - Why: characterisation before behaviour changes (platform CLAUDE.md non-negotiable 2); existing checks that must stay green
  - Success: all three exit 0 (if one is red on the untouched tree, record it and stop: the slice must not start from red)
  - Validation: the three commands

### [ ] Phase 1: verify.mjs guards first

<!-- parallelizable: false -->

- [ ] Step 1.1: In `infra/verify.mjs`, add `export function scanTemplateEnv(templateText)` returning `[{ line, env, reason }]`. It folds `\r\n`, finds each line `name: '<X>'` whose next non-blank line starts with `value:` or `secretRef:` (an env entry), and reports (a) `secret env without secretRef` when `<X>` matches `/PASS|SECRET|KEY|TOKEN|CONNECTION|DATABASE_URL/i` and is not in `NOT_SECRET_ENV = new Set(['CT_KEY_VAULT_URI'])`, unless the next line is `secretRef:`; and (b) `secret-shaped literal` when any env entry's `value:` is a quoted literal of 16 or more characters with no whitespace holding an upper-case letter, a lower-case letter and a digit. Wire it into the main run beside the parameter scan, printing `verify: SECRET-LITERAL infra/main.bicep:<line> <env> (<reason>)` and counting one failed check when it finds anything
  - Why: task negative control ("a literal secret-looking value in a bicep env entry ... see verify.mjs fail"); research §verify.mjs extension item 1
  - Success: self-test cases (Step 1.6) for a planted literal on `COTRAINING_JWT_SIGNING_KEY`, a planted 20-character mixed literal on a neutral env name, a `secretRef` entry and `CT_KEY_VAULT_URI` give 1, 1, 0, 0 findings
  - Validation: `node infra/verify.mjs --self-test`
- [ ] Step 1.2: Add `export function missingSecretWiring(templateText)` returning the names from `REQUIRED_SECRET_ENV` (`COTRAINING_DATABASE_URL` at least twice, `COTRAINING_JWT_SIGNING_KEY`, `COTRAINING_DB_PASSWORD_CT_OWNER`, `_CT_API`, `_CT_JOBS`, `_CT_ERASURE`, `_CT_READONLY` once each) that do not appear as an env entry whose next line is `secretRef:`; wire it into the main run as `verify: WIRING missing secretRef for <name>`
  - Why: research §verify.mjs extension item 2; task (1), (3)
  - Success: on the unchanged `main.bicep` the main run reports the seven names missing (proves the check fires on today's template); after Phase 2 it reports none
  - Validation: `node infra/verify.mjs` (expected red until Phase 2; record the output in the changes log)
- [ ] Step 1.3: Add `export function devSigninProblems(templateText, paramText)`: the template must declare `param devSignin string = 'off'` and `param devSigninAllowHosted string = 'no'`; when the parameter file sets `param devSignin = 'on'`, it must set a non-empty `devSigninEmails` whose every comma-separated address ends `@example.test`, `devSigninAllowHosted = 'yes'`, and a non-empty `devSigninPassphraseSecretName`. Wire it into the main run as `verify: DEV-SIGNIN <problem>`
  - Why: task (4) "off by default"; research §verify.mjs extension item 3, mirroring the guard at `services/api/AGENTS.md:69`
  - Success: self-test cases for the default text (0), a template default of `'on'` (1), a parameter file with `on` and a non-`@example.test` address (1), `on` with every field consistent (0)
  - Validation: `node infra/verify.mjs --self-test`
- [ ] Step 1.4: Add `NAME_ONLY_PARAMS = new Set(['devSigninPassphraseSecretName', 'jwtPreviousKeySecretName'])` and change `scanParams` so a name in it is checked against `/^'([a-z][a-z0-9-]{0,62})?'$/` (a Key Vault secret name, lower case) with the reason `not a Key Vault secret name`, instead of the secret-literal rule; `keyVaultSecretNames` stays in `NOT_SECRET_NAMES`
  - Why: research §Implementation impact (`devSigninPassphraseSecretName` matches `SECRET_NAME`; the plan chooses an explicit rule over renaming, see Open Decisions); task "gain checks for the new parameters where cheap"
  - Success: self-test cases `param devSigninPassphraseSecretName = 'dev-signin-passphrase'` (0) and `= 'Planted-not-a-real-1'` (1)
  - Validation: `node infra/verify.mjs --self-test`
- [ ] Step 1.5: Add `export function migrateJobProblems(templateText)`: the text must contain `name: 'caj-cotraining-migrate'`, `triggerType: 'Manual'` and `command: ['alembic']`; wire it into the main run as `verify: MIGRATE-JOB <problem>`. Extend `checkDeployInputs` so `mode` may be `what-if`, `deploy` or `migrate`, and for `migrate` it skips the image, tag, password and decommission rules (returns no problem for those)
  - Why: research §verify.mjs extension items 4 and 5; task (2)
  - Success: self-test cases `good migrate inputs` with an empty tag and `passwordSet: 'false'` (0), `mode: 'drop'` (1), and the existing what-if/deploy cases unchanged
  - Validation: `node infra/verify.mjs --self-test`
- [ ] Step 1.6: Add the self-test cases named in Steps 1.1 to 1.5 to `selfTest()` as in-memory texts (no planted value may look like a real credential beyond `Planted-not-a-real-1`, the existing self-test's shape), and update the file's header comment to list the new scans
  - Why: `infra/verify.mjs` convention (every guard has a self-test that must fire)
  - Success: `node infra/verify.mjs --self-test` prints every case `ok` and exits 0
  - Validation: `node infra/verify.mjs --self-test`

### [ ] Phase 2: Template and parameter file

<!-- parallelizable: false -->

- [ ] Step 2.1: In `infra/main.bicep`, add the fixed secret-name variables (Key Vault names: letters, digits, hyphens): `dbUrlApiSecret = 'database-url-api'`, `dbUrlAdminSecret = 'database-url-admin'`, `jwtKeySecret = 'jwt-signing-key'`, and `dbRolePasswordSecrets` as an array of `{ env, secret }` for the five roles (`COTRAINING_DB_PASSWORD_CT_OWNER` / `db-password-ct-owner`, `_CT_API` / `db-password-ct-api`, `_CT_JOBS` / `db-password-ct-jobs`, `_CT_ERASURE` / `db-password-ct-erasure`, `_CT_READONLY` / `db-password-ct-readonly`), each with a comment that no value lives here
  - Why: research §Implementation impact (`main.bicep` secret-name vars); task (1)
  - Success: `bicep build` passes with no warning
  - Validation: `node infra/verify.mjs`
- [ ] Step 2.2: Add the parameters, each with `@description`: `appleAudiences string = ''`, `googleAudiences string = ''`, `magicLinkBaseUrl string = ''`, `jwtIssuer string = ''`, `forwardedAllowIps string = ''`, `jwtPreviousKeySecretName string = ''`, `@allowed(['off','on']) devSignin string = 'off'`, `devSigninEmails string = ''`, `@allowed(['no','yes']) devSigninAllowHosted string = 'no'`, `devSigninPassphraseSecretName string = ''`. Empty means "leave the code default" (research §Implementation impact: Apple defaults to the bundle id, Google unset answers 503, issuer and magic-link base URL have code defaults, forwarded IPs unset means loopback only)
  - Why: task (3), (4)
  - Success: build passes; every parameter is used (no `no-unused-params` warning)
  - Validation: `node infra/verify.mjs`
- [ ] Step 2.3: Build the api's secret list and env: `apiSecretNames = union([dbUrlApiSecret, jwtKeySecret], empty(jwtPreviousKeySecretName) ? [] : [jwtPreviousKeySecretName], devSignin == 'on' && !empty(devSigninPassphraseSecretName) ? [devSigninPassphraseSecretName] : [], keyVaultSecretNames)` and `apiSecretRefs` from it in the `vaultSecretRefs` shape; `apiEnv = concat(sharedEnv, [secretRef entries for COTRAINING_DATABASE_URL and COTRAINING_JWT_SIGNING_KEY, value entry COTRAINING_ENVIRONMENT = 'hosted'], <each optional entry only when its parameter is non-empty>, devSignin == 'on' ? [COTRAINING_DEV_SIGNIN = 'on', COTRAINING_DEV_SIGNIN_EMAILS = devSigninEmails, COTRAINING_DEV_SIGNIN_ALLOW_HOSTED = devSigninAllowHosted, COTRAINING_DEV_SIGNIN_PASSPHRASE secretRef devSigninPassphraseSecretName] : [])`. Every env object is written multi-line with `name:` then `value:` or `secretRef:` on the next line (the shape the verify scan reads). Point `api.properties.configuration.secrets` at `apiSecretRefs` and the container `env` at `apiEnv`
  - Why: task (1), (3), (4); research §Implementation impact; with `devSignin = 'off'` none of the four dev entries is emitted, so the route answers 404 (`services/api/AGENTS.md:69`)
  - Success: build passes; `missingSecretWiring` reports only the migrate job's names (until Step 2.4)
  - Validation: `node infra/verify.mjs`
- [ ] Step 2.4: Add `resource migrateJob 'Microsoft.App/jobs@2025-01-01'` named `caj-cotraining-migrate`: same tags, identity and environment as the tick job; `triggerType: 'Manual'`, `replicaTimeout: 600`, `replicaRetryLimit: 0`, `manualTriggerConfig: { parallelism: 1, replicaCompletionCount: 1 }`; `secrets` = references for `dbUrlAdminSecret` and the five role-password secrets; one container `migrate` with `image: containerImage`, `command: ['alembic']`, `args: ['upgrade', 'head']`, `cpu: json('0.25')`, `memory: '0.5Gi'`, `env` = `COTRAINING_DATABASE_URL` secretRef `dbUrlAdminSecret` plus the five `COTRAINING_DB_PASSWORD_*` secretRefs (no `sharedEnv`); `dependsOn: [vaultSecretsRole]`; a comment that it signs in as the admin login because `ct_owner` cannot create roles (test-environment choice, DECISIONS). Add `output migrateJobName string = migrateJob.name`
  - Why: task (2) and David's earlier approval (admin login); research §Implementation impact
  - Success: build passes; `missingSecretWiring` and `migrateJobProblems` report nothing
  - Validation: `node infra/verify.mjs`
- [ ] Step 2.5: Update `infra/main.bicep`'s header comment (secrets: `pg-admin-password` from the secure parameter; the rest are Key Vault references the script creates; the migrate job) and `keyVaultSecretNames`' description (now an extra hook for later slices such as pact)
  - Why: docs ship with the code; research §Potential Next Research (pact variables use the hook)
  - Success: comments name no value; build passes
  - Validation: `node infra/verify.mjs`
- [ ] Step 2.6: In `infra/main.dev.bicepparam`, add the new parameters with their off/empty values (`devSignin = 'off'`, `devSigninEmails = ''`, `devSigninAllowHosted = 'no'`, `devSigninPassphraseSecretName = ''`, `jwtPreviousKeySecretName = ''`, the five audience/URL/issuer/IP parameters `''`) under a comment block that says how David turns the dev sign-in on (the four values, pointing at docs/DEPLOY.md), and replace the `keyVaultSecretNames` comment ("W2 adds ...") with one saying the identity and database secrets are wired by name in the template and this list is for later slices
  - Why: task (3), (4); research §Implementation impact (`main.dev.bicepparam`)
  - Success: build-params passes; parameter scan, dev-sign-in check and GUID scan report nothing
  - Validation: `node infra/verify.mjs`

### [ ] Phase 3: Image carries alembic

<!-- parallelizable: true -->

- [ ] Step 3.1: In `services/worker/Dockerfile`, after `COPY services/api/cotraining ./cotraining` add `COPY services/api/alembic.ini ./alembic.ini` and `COPY services/api/alembic ./alembic`, with a one-line comment (the migrate job runs `alembic upgrade head` from `/app`; `script_location = %(here)s/alembic`)
  - Why: task (David's earlier approval); research §Implementation impact (`WORKDIR /app`, `alembic` is a runtime dependency, `/app/.venv/bin` on `PATH`)
  - Success: `docker build -f services/worker/Dockerfile -t cotraining:dev .` exits 0, and `docker run --rm --entrypoint alembic cotraining:dev --help` exits 0 (local, synthetic, no database)
  - Validation: the two docker commands; the compose smoke in `node scripts/check.mjs --full` (Phase 7)

### [ ] Phase 4: deploy.yml mode migrate

<!-- parallelizable: false -->

- [ ] Step 4.1: In `.github/workflows/deploy.yml`, add `migrate` to the `mode` options (description: what-if previews, deploy applies, migrate runs `caj-cotraining-migrate` and waits), make `image_tag` `required: false` with `default: ''` and a description saying migrate ignores it, and rewrite the header comment's last paragraph ("Migrations before traffic arrive with W2 ...") to describe the migrate mode
  - Why: task (2); research Open Decisions (`image_tag` optional for migrate, recommended)
  - Success: `scripts/deploy-workflow.test.mjs` (Step 5.3) passes
  - Validation: `node --test scripts/deploy-workflow.test.mjs`
- [ ] Step 4.2: Add a step `Migrate (start the job and wait)`, `if: ${{ inputs.mode == 'migrate' }}`, after sign-in, with no `secrets.` reference: `az extension add --name containerapp --upgrade --yes --only-show-errors`; start with `az containerapp job start --name caj-cotraining-migrate --resource-group "$RG" --query name -o tsv`; poll `az containerapp job execution show --name caj-cotraining-migrate --resource-group "$RG" --job-execution-name "$exec" --query properties.status -o tsv` every 10 seconds for at most 72 polls (12 minutes, over the job's 600-second timeout); exit 0 on `Succeeded`, exit 1 on any other terminal status or on the timeout; write only the execution name and final status to `$GITHUB_STEP_SUMMARY`, with a pointer to the job's logs in the portal. The resource group comes from `vars.AZURE_RESOURCE_GROUP` through `env:`
  - Why: task (2) "a deploy.yml mode or step that starts it and waits"; research §External (treat anything but `Succeeded` as failure, print the execution name)
  - Success: the deploy-workflow test passes; the step prints no env, secret or full execution JSON
  - Validation: `node --test scripts/deploy-workflow.test.mjs`
- [ ] Step 4.3: Add `migrateJobName: migrateJobName.value` to the `Deployment outputs` query
  - Why: research §Implementation impact (`output migrateJobName`)
  - Success: test passes; output names only
  - Validation: `node --test scripts/deploy-workflow.test.mjs`

### [ ] Phase 5: The secret script and its tests

<!-- parallelizable: false -->

- [ ] Step 5.1: Add `scripts/hosting-secrets.ps1` in the `hosting-setup.ps1` shape: header comment (David runs it, `pwsh -File scripts/hosting-secrets.ps1 [-DevPassphrase] [-Overwrite <name>,...]`, signed in with `az login`; nothing deployed; no value printed); `#Requires -Version 7.0`; parameters `-Subscription 'AgentFabrikken-Central'`, `-ResourceGroup 'rg-cotraining'`, `-PgServer 'psql-cotraining'`, `-PgAdminLogin 'ctadmin'`, `-Database 'cotraining'`, `[switch]$DevPassphrase`, `[string[]]$Overwrite = @()`; `$ErrorActionPreference = 'Stop'`; `Step`, `Invoke-AzCli`. Steps, in order:
  1. subscription guard (stop unless AgentFabrikken-Central), as `hosting-setup.ps1`;
  2. find the vault: the one `kv-cotraining-*` in the resource group (stop on zero or several), and the server FQDN with `az postgres flexible-server show --query fullyQualifiedDomainName -o tsv`;
  3. access probe: `az keyvault secret list --query '[].name' -o tsv`; on failure stop and print, without running it, the `az role assignment create --role 'Key Vault Secrets Officer' --assignee <signed-in object id> --scope <vault id>` command for David;
  4. refuse an `-Overwrite` name not in the script's generated set; stop with a recover hint when a name is soft-deleted but not active (`az keyvault secret list-deleted`);
  5. generated secrets, each created only when absent or named in `-Overwrite`: the five `db-password-ct-*` (32 alphanumeric characters, each class guaranteed, `RandomNumberGenerator`), `jwt-signing-key` (64 alphanumeric characters, over `signing_key_min_bytes` = 32), and with `-DevPassphrase` `dev-signin-passphrase` (32 characters, over `dev_signin_passphrase_min_chars` = 24); overwriting a `db-password-ct-*` name prints a warning that revision 0001 bound the role's password on first run and the role keeps the old one (rotation is not supported by this script);
  6. derived secrets, recomposed every run and set only when absent or different (compared in memory): `database-url-api` from `ct_api` and `db-password-ct-api`, `database-url-admin` from `-PgAdminLogin` and `pg-admin-password`; each URL is built by concatenation across quote boundaries (`'postgresql+asyncpg://' + $user + ':' + [uri]::EscapeDataString($pw) + '@' + $pgHost + '/' + $Database + '?ssl=require'`) so no tracked line has the credential-URL shape;
  7. every write goes through one function that writes the value to a `New-TemporaryFile`, runs `az keyvault secret set --vault-name $kv --name $n --file $tmp --encoding utf-8 -o none --only-show-errors`, deletes the file in `finally`, reads the secret back (`--query value -o tsv`, `\r` stripped) and throws `read-back mismatch for <name>` when it differs; values live only in local variables and are removed after use;
  8. print each name with `created`, `unchanged`, `updated` or `overwritten`, never a value, then the next hand steps (image, deploy what-if, deploy, deploy migrate, the check) as names and commands only.
  - Why: task (5); research §Selected Approach, §Open Decisions (role grant printed, not run), §Evidence (`url-credentials` rule, `hosting-setup.ps1:134-145`)
  - Success: the script parses (Step 5.2), and its structural test passes; the implementer never runs it (no az call)
  - Validation: `node --test scripts/hosting-secrets.test.mjs`
- [ ] Step 5.2: Add `scripts/hosting-secrets.test.mjs` (node:test, zero dependencies, LF-folded text): (a) every `keyvault secret set` line carries `-o none` and `--file`, never `--value`; (b) no `Write-Host`, `Write-Output` or string-interpolated message line references a value variable (`$pw`, `$value`, `$url`, `$current`, `$secretValue`, whatever names the script uses: the test lists them); (c) the subscription guard and the existence check precede the first write; (d) `az role assignment create` appears only inside a printed string, never as an `Invoke-AzCli` call; (e) the set of secret names in the script equals the set of Key Vault names `main.bicep` declares for the api and the migrate job (plus the optional `dev-signin-passphrase`), so the two cannot drift; (f) when `pwsh` is on `PATH`, `[System.Management.Automation.Language.Parser]::ParseFile` reports no error, else the case is skipped with its reason
  - Why: task (5) "printing no secret value, idempotent"; research §Implementation impact (structural test, if cheap); `check.mjs` runs every `scripts/*.test.mjs`
  - Success: `node --test scripts/hosting-secrets.test.mjs` passes; planting `Write-Host $pw` in a scratch copy of the text (in-memory, inside a test case) makes (b) fire
  - Validation: `node --test scripts/hosting-secrets.test.mjs`
- [ ] Step 5.3: Add `scripts/deploy-workflow.test.mjs` in the `ci-workflow.test.mjs` style: the only trigger is `workflow_dispatch`; `mode` options are exactly `what-if`, `deploy`, `migrate`; `image_tag` is not required; the migrate step is gated on `inputs.mode == 'migrate'`, references no `secrets.`, names `caj-cotraining-migrate`, has a bounded poll and writes only to `$GITHUB_STEP_SUMMARY` the execution name and status; the What-if and Deploy steps stay gated on their modes and are the only steps reading `secrets.PG_ADMIN_PASSWORD` besides the input check's `!= ''` test
  - Why: task (2); keeps the workflow's claims checked while no remote exists (the reason `ci-workflow.test.mjs` exists)
  - Success: `node --test scripts/deploy-workflow.test.mjs` passes
  - Validation: `node --test scripts/deploy-workflow.test.mjs`

### [ ] Phase 6: Docs and decisions

<!-- parallelizable: false -->

- [ ] Step 6.1: In `docs/DEPLOY.md`, replace the section "The identity API's variables and the dev sign-in" with "Identity, database and migrations" holding David's ordered hand steps: (1) `pwsh -File scripts/hosting-secrets.ps1` signed in with `az login` (what it creates, by name; the Secrets Officer note); (2) run **image** for a tag that carries alembic; (3) **deploy** `mode: what-if` (expect the new job `caj-cotraining-migrate` and the api's new secret references), then `mode: deploy`; (4) **deploy** `mode: migrate` and read its summary (`Succeeded`; otherwise the job execution's logs in the portal); (5) the check: with the dev sign-in turned on (next subsection), `POST https://<apiFqdn>/v1/auth/dev` with a JSON body of `email` (a synthetic `@example.test` address from the allow-list), `passphrase` (read by David from the vault) and `age_confirmed_16_plus: true` answers with a token pair, not 503. Then the parameters table (each new parameter, its default, the variable it sets). The dev sign-in subsection becomes: run the script with `-DevPassphrase`; in `infra/main.dev.bicepparam` set `devSignin = 'on'`, `devSigninEmails`, `devSigninAllowHosted = 'yes'`, `devSigninPassphraseSecretName = 'dev-signin-passphrase'`; deploy; to turn off, set `devSignin = 'off'` and deploy. Record the three unverified assumptions (research §External) and that the order matters (secrets before deploy, migrate after deploy). No line shows a credential-URL shape
  - Why: task ("Write David's ordered hand steps"; "matching docs/DEPLOY.md's existing steps, which you then simplify"); research §Handoff notes
  - Success: `node scripts/secret-scan.mjs` exits 0 with the file staged; the steps match the script's printed next steps and the workflow's mode names
  - Validation: `node scripts/secret-scan.mjs`
- [ ] Step 6.2: In `docs/DEPLOY.md` "Before you deploy, know that", replace the "W2 secrets" bullet with one saying the identity and database secrets are wired by name in the template and created by the script, and keep the "first deploy with vault references may fail once" bullet, now naming the script's secrets; update step 6's resource list to include `caj-cotraining-migrate`
  - Why: research §Implementation impact (`docs/DEPLOY.md:48` replaced)
  - Success: no sentence still says no `env` entry uses `secretRef`
  - Validation: `(manual verification)` read the section; `node scripts/secret-scan.mjs`
- [ ] Step 6.3: Update `infra/AGENTS.md`: Stack (the migrate job; deploy modes what-if, deploy, migrate), Boundaries (secrets reach containers only as Key Vault `secretRef`s, created by `scripts/hosting-secrets.ps1`; no env literal, checked by `verify.mjs`), Commands (`--inputs` reads `CT_MODE` including `migrate`; the new scans)
  - Why: platform CLAUDE.md non-negotiable 7 (docs ship with the code); `infra/AGENTS.md` describes what changed
  - Success: the file names the job, the script and the checks
  - Validation: `(manual verification)`
- [ ] Step 6.4: Add `## W4 decisions (slice wp1-identity-hosting, 2026-12-26)` to `docs/DECISIONS.md` directly before `## David's decisions`, numbered: (1) the URL is the secret (no `services/api` change; Alternative A rejected); (2) Key Vault names in hyphens, env names the service's; (3) the migrate job signs in as the PostgreSQL admin login (David's 2026-12-22 approval), a test-environment choice to tighten before real users (a dedicated migration role or Entra authentication); (4) role passwords bind on the first migration run, so the script never overwrites unless asked and rotation is a later slice; (5) the event jobs get no database secret until a slice gives them database work; (6) dev sign-in off by default, turned on only by David editing four parameters, checked by `verify.mjs`; (7) `COTRAINING_FORWARDED_ALLOW_IPS` stays empty until the ingress hop's address is known; (8) `image_tag` optional for `mode: migrate`; (9) the name-only parameter rule in `verify.mjs`; (10) the three unverified facts and how David's first run proves them; (11) the script prints, never runs, a role grant for David
  - Why: task (file ownership: the new DECISIONS section); research §Open Decisions
  - Success: section present with the decisions; secret scan clean
  - Validation: `node scripts/secret-scan.mjs`

### [ ] Phase 7: Validation

<!-- parallelizable: false -->

- [ ] Step 7.1: Stage this slice's files (`git -C <worktree> add` of the paths in "Files this plan touches" that changed, the plan and changes log included) and run `node scripts/check.mjs --full`
  - Commands: `node scripts/check.mjs --full` (secret scan of tree and staged diff, scripts tests including the two new ones, verify self-test, verify, Python and mobile steps, compose smoke that builds the image with the new COPY lines)
  - Success: exit 0
- [ ] Step 7.2: Negative control: in `infra/main.bicep`, change the `COTRAINING_JWT_SIGNING_KEY` entry's `secretRef: jwtKeySecret` to `value: 'Planted-not-a-real-1x'`; run `node infra/verify.mjs` and see it exit 1 with `SECRET-LITERAL infra/main.bicep:<line> COTRAINING_JWT_SIGNING_KEY` and `WIRING missing secretRef`; restore with `git -C <worktree> checkout -- infra/main.bicep` and re-stage; confirm with `git -C <worktree> diff --stat infra/main.bicep` (unstaged diff empty) and `node infra/verify.mjs` exit 0. Do not stage the planted text
  - Why: task Verification; memory note "verify the verification step" (the restore must be `git checkout --`, and its effect checked)
  - Success: the planted run exits 1 naming the line; the restored run exits 0
- [ ] Step 7.3: Fix minor issues inline (lint, formatting, a Bicep warning, a test's regex)
- [ ] Step 7.4: For anything beyond minor (a Bicep construct the CLI rejects, the compose smoke failing on the image): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The whole check is green with the slice staged — Command: `node scripts/check.mjs --full` — Traces to: task Verification
- verify.mjs self-test covers every new scan and still fires — Command: `node infra/verify.mjs --self-test` — Traces to: task ("gain checks for the new parameters where cheap")
- The template builds with zero warnings, the parameter scan and the new template scans are clean — Command: `node infra/verify.mjs` — Traces to: task (1)-(4)
- A literal in a bicep env entry fails verify.mjs — Command: Step 7.2 planted run of `node infra/verify.mjs` exits 1 — Traces to: task negative control
- `mode: migrate` passes the input guard without a tag or password — Command: `CT_MODE=migrate CT_IMAGE= CT_IMAGE_TAG= PG_ADMIN_PASSWORD_SET=false node infra/verify.mjs --inputs` exits 0 — Traces to: task (2)
- The script's secret names equal the template's and it prints no value — Command: `node --test scripts/hosting-secrets.test.mjs` — Traces to: task (5)
- deploy.yml's migrate mode is gated, bounded and secret-free — Command: `node --test scripts/deploy-workflow.test.mjs` — Traces to: task (2)
- No credential-shaped text in the slice — Command: `node scripts/secret-scan.mjs` — Traces to: task bounds
- The image carries alembic — Command: `docker build -f services/worker/Dockerfile -t cotraining:dev .` then `docker run --rm --entrypoint alembic cotraining:dev --help` — Traces to: task (David's approval: COPY lines)

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- The script creates the secrets and is idempotent — How to verify: David runs `pwsh -File scripts/hosting-secrets.ps1` twice; the first run reports `created`, the second `unchanged`, and no value appears in the terminal — Traces to: task (5)
- The deploy adds the job and the api references — How to verify: David's `mode: what-if` output lists `caj-cotraining-migrate` and the api's new secrets; `mode: deploy` succeeds (possibly on a second run, the known first-reference propagation delay) — Traces to: task (1), (2)
- The migration runs before traffic — How to verify: David's `mode: migrate` run summary reads `Succeeded` — Traces to: task (2); proves unverified facts (a) and (b)
- The API reaches the database with the key — How to verify: with the dev sign-in on, `POST /v1/auth/dev` with a synthetic `@example.test` address answers a token pair, not 503 — Traces to: task hand steps; proves unverified fact (c)

## Testing

Characterisation first: Phase 0 records the current `verify.mjs --self-test`, `verify.mjs` and `check.mjs --fast` results on the untouched tree; every existing self-test case and check must stay green. Test-first for the guards: Phase 1 adds the verify.mjs scans and their self-tests before the template changes, and Step 1.2 records the required-wiring check failing on today's template, so the check is shown to fire before it is shown to pass. The suites: `infra/verify.mjs --self-test` (in-memory cases for every new scan, positive and negative), `scripts/hosting-secrets.test.mjs` and `scripts/deploy-workflow.test.mjs` (structural, picked up by `check.mjs`), the existing `scripts/secret-scan.test.mjs` and `ci-workflow.test.mjs`, the Python and mobile suites unchanged (no source change there), and the compose smoke, which builds the image with the new COPY lines. Negative controls: the planted env literal (Step 7.2), the planted `Write-Host` of a value variable inside the script test (Step 5.2), the planted passphrase-shaped value in a name-only parameter (Step 1.4). Nothing calls Azure, GitHub or a client endpoint; every fixture is synthetic.

Why it was not caught: N/A - change task; nothing regressed, the wiring did not exist yet.

## Falsifiable Verification

- The api reads its database URL and signing key only through Key Vault references. Fails when: `node infra/verify.mjs` prints `WIRING missing secretRef for COTRAINING_DATABASE_URL` or `... COTRAINING_JWT_SIGNING_KEY`, or a `SECRET-LITERAL infra/main.bicep` line
- A literal in a bicep env entry is caught. Fails when: Step 7.2's planted run of `node infra/verify.mjs` exits 0
- The dev sign-in is off unless the parameter file turns it on consistently. Fails when: `node infra/verify.mjs` prints a `DEV-SIGNIN` line on the committed files, or the self-test case "template default on" reports 0 findings
- The migration job exists, is manual and runs alembic. Fails when: `node infra/verify.mjs` prints a `MIGRATE-JOB` line
- `mode: migrate` needs no tag and no password. Fails when: `CT_MODE=migrate CT_IMAGE= CT_IMAGE_TAG= PG_ADMIN_PASSWORD_SET=false node infra/verify.mjs --inputs` exits 1
- The script and the template name the same secrets. Fails when: `node --test scripts/hosting-secrets.test.mjs` reports the names case failing
- The script never prints a value. Fails when: the "no value variable in an output line" case fails, or its in-memory planted case passes without a finding
- The image carries alembic. Fails when: `docker run --rm --entrypoint alembic cotraining:dev --help` exits non-zero, or the compose smoke in `check.mjs --full` fails
- No credential-shaped text is committed. Fails when: `node scripts/secret-scan.mjs` reports `url-credentials` or `generic-assignment` on a slice file

## Bug Class and Guard

N/A - change task, not a bug fix; the verify.mjs checks are part of the requested change (task "gain checks"), not a recurrence guard.

## Risks

- A Bicep construct (`union` of arrays, conditional `concat`, `manualTriggerConfig`) is rejected or warns at build — Mitigation: Phase 2 builds after every step; a warning is fixed, never added to `ALLOWED_WARNINGS`; stop and hand back if the job API version lacks `manualTriggerConfig`
- The three unverified Azure and asyncpg facts are wrong (job `command` override, CLI status names, `ssl=require`) — Mitigation: recorded in DEPLOY.md and DECISIONS; the migrate step fails on anything but `Succeeded` and prints the execution name; David's first runs prove each; a fix is a follow-up, not a guess now
- The secret-scan `url-credentials` or `generic-assignment` rule fires on the script, a test or the docs — Mitigation: URL built across quote boundaries; tests use the synthetic `Planted-not-a-real-1` shape the existing self-test already uses; `node scripts/secret-scan.mjs` in Steps 6.x and 7.1
- `az keyvault secret set --file` stores a trailing newline or different bytes — Mitigation: read-back comparison throws by name, before David deploys
- Overwriting a role password after the first migration breaks the API's login — Mitigation: never overwrite unless named in `-Overwrite`; a warning on `db-password-ct-*`; DECISIONS records rotation as a later slice
- The first deploy with the new references fails once on propagation of the role assignment — Mitigation: documented, run again (existing DEPLOY.md note)
- `services/api/AGENTS.md` still describes the manual `secretRef` mapping for the dev sign-in — Mitigation: it points at DEPLOY.md, which is authoritative and updated; the stale sentence is listed Out of Scope for the identity slice owner
- The compose smoke needs Docker and a free compose project `cotraining` — Mitigation: `check.mjs --full` refuses to start when the project runs; run it alone

## Open Decisions (resolve before implementing)

- Name-only parameters that match the secret-name pattern (`devSigninPassphraseSecretName`, `jwtPreviousKeySecretName`) — Recommended: keep the honest names and give them a narrower verify rule (lower-case Key Vault name shape, Step 1.4), rather than rename them to dodge the pattern. Impact if deferred: none; the implementer follows the recommendation (assumed, nobody to ask)
- `COTRAINING_FORWARDED_ALLOW_IPS` — Recommended: parameter, empty by default, until the ingress hop's address is known from a revision's logs; `*` refused. Impact if deferred: every caller shares one magic-link budget (W3 decision 8), acceptable for TestFlight testing
- David's Key Vault write role — Recommended: the script probes and, when he lacks it, prints the `az role assignment create` command for him and stops; it never grants. Impact if deferred: none
- `image_tag` for `mode: migrate` — Recommended: optional, ignored by migrate. Impact if deferred: David types a tag that does nothing
- `database-url-admin` composed by the script (research) rather than by the template from the `@secure()` parameter — Recommended: the script, recomposed when it differs from `pg-admin-password`, so the template holds no expression that embeds a secure value and the what-if output never renders one. Impact if deferred: none
- Admin login for the migration job — Not open: approved by David 2026-12-22; recorded as DECISIONS item 3

## Out of Scope

- `services/api` code and `services/api/AGENTS.md` — Reason: no setting must be read from a different variable (the URL is the secret); the file-ownership rule allows `services/api` edits only for that. The AGENTS.md dev sign-in sentence about mapping `secretRef` by hand is now superseded by DEPLOY.md and goes to the next identity slice
- `services/api/cotraining/domain/` and `apps/` — Reason: task forbids
- Running the script, any az or gh command, a deploy, a migration or a git remote — Reason: task bounds (D6, A10-equivalent); every one is David's
- Database role password rotation — Reason: revision 0001 binds passwords once; needs its own slice (research §Potential Next Research)
- Entra (managed-identity) authentication to PostgreSQL and a dedicated migration role — Reason: larger change; DECISIONS records it as the tightening before real users
- Database secrets for the tick, moment and media jobs — Reason: they use no database today (research Alternative E)
- The ingress hop's address for `COTRAINING_FORWARDED_ALLOW_IPS` — Reason: not knowable offline
- The pact routes' variables — Reason: unknown until `wp2-pact-api` lands; `keyVaultSecretNames` stays as the hook
- A dev sign-in screen in the mobile app — Reason: an `apps/mobile` slice; `apps/` is forbidden here
- Root `CLAUDE.md` Structure row for `scripts/` — Reason: outside the slice's file ownership

## Assumptions (unattended run)

- Nobody could be asked; each Open Decision above is taken as recommended.
- The 2026-12-22 approval is recorded only in the task text (research §Assumptions); this plan relies on it for the Dockerfile COPY lines and the admin login.
- The vault and `pg-admin-password` exist since the 2026-12-21 deploy (research §Assumptions); the script stops with a clear message if not.
- `scripts/deploy-workflow.test.mjs` falls under the task's "scripts/ (new script and its test if any)" ownership as a test of this slice's deploy.yml change.
