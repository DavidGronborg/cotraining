<!-- markdownlint-disable-file -->
<!-- skill: rpi-plan 1.1.0 | 9902e1db174e | workflow: wf-wave run wf-wave-wp0-mobile-shell | agent: plan:wp0-infra-bicep -->
# Implementation Plan: wp0-infra-bicep (hosted environment Bicep, parameter file, manual OIDC deploy, David's hand steps)

**Research:** `.rpi-tracking/research/2026-12-21/wp0-infra-bicep-research.md`
**Date:** 2026-12-21
**Task kind:** new - no Bicep, parameter file or GitHub workflow exists in the repository yet (research §Start Gates; STAGE-INPUT `taskKind`)
Recurrence verdict: DOWN - the class "a secret value committed in an infrastructure parameter file" goes down because a zero-dependency check (`infra/verify.mjs`) fails the build on any string literal assigned to a secure or secret-named parameter, with a built-in self-test proving it still fires

Repository: `C:/dev/cotraining` (worktree `C:/dev/af-wt/wp0-infra-bicep`, branch `run/wp0-infra-bicep`, base `a979753`). This repository's `CLAUDE.md`, `AGENTS.md`, `infra/AGENTS.md` and `docs/DECISIONS.md` bind; `Repeat threshold: 3` (`CLAUDE.md:78`). Start gates (research §Start Gates): already shipped NO, task kind new, premise N/A; none blocks. Planned unattended: the Agent tool is not available to this role, so the design choices below were made in this context from the research, with no competing-approach subagent.

## Overview

Add `infra/main.bicep` (the one hosted environment ARCHITECTURE 2.3 names), `infra/main.dev.bicepparam`, a lint config, a secret-literal check with a negative control, a `workflow_dispatch`-only OIDC `deploy.yml`, and David's hand steps in `infra/AGENTS.md`, `docs/DEPLOY.md` and `docs/DECISIONS.md`, all verified offline with no cloud call.

## Objectives

### User Requirements

- "Build infra/main.bicep for the hosted environment the architecture names (Azure Container Apps environment with the api app and the tick, moment and media jobs from the one image, PostgreSQL flexible server, storage account with the queues and containers the architecture names, Key Vault, Log Analytics, managed identity with least-privilege role assignments), with a `location` parameter defaulting to swedencentral and one parameter file infra/main.dev.bicepparam" — Source: STAGE-INPUT `task`
- "no secret value in any file (Key Vault references and parameters marked @secure only)" — Source: STAGE-INPUT `task`
- "Add .github/workflows/deploy.yml as a manually triggered (workflow_dispatch) deploy using OIDC federated credentials, with every subscription and tenant identifier taken from repository variables, never literal" — Source: STAGE-INPUT `task`
- "Do not edit .github/workflows/ci.yml, scripts/check.mjs or the root package.json" — Source: STAGE-INPUT `task`
- "Document in infra/AGENTS.md and a short docs/DEPLOY.md David's hand steps: create rg-cotraining, the OIDC app registration, the repository variables, then what-if and deploy. Record any decision you take unattended in docs/DECISIONS.md under a W1a heading." — Source: STAGE-INPUT `task`
- "Bounds (D6): no deployment, no `az login`, no what-if against a real subscription, no cloud call of any kind, no git remote, no secrets." — Source: STAGE-INPUT `task`
- "Verification: `az bicep build --file infra/main.bicep` succeeds with no warnings you have not justified in DECISIONS.md (if the az CLI is missing, the standalone bicep CLI is acceptable; say which ran); `az bicep build-params --file infra/main.dev.bicepparam` succeeds; a negative control: plant a literal secret-like value in the parameter file and show your check or the linter flags it, then revert; `node scripts/check.mjs` still exits 0." — Source: STAGE-INPUT `task`

### Derived Objectives

- Resource names, sizes, triggers and tags exactly as ARCHITECTURE.md:92-102 and SPEC.md:268 give them — Derived from: research §Selected Approach (resource table), §Evidence
- The one deploy-time secret (PostgreSQL admin password) enters only through an environment variable read by the parameter file, and is stored by the template as a Key Vault secret — Derived from: research §Selected Approach (Rationale)
- Storage reached by managed identity only (`allowSharedKeyAccess: false`), including the queue scale rules of the two event jobs — Derived from: SPEC.md:253, ARCHITECTURE.md:99
- A mechanical check for secret literals in the parameter file, because the Bicep linter does not flag them there — Derived from: research §Selected Approach (Verification)
- Compiled ARM JSON is never written beside the source — Derived from: research §Evidence (`.gitignore` has `.tmp/` only), §Alternative D

## Root Cause and Fix

N/A - new work (task kind `new`); there is no defect to remove.

## Context

### Files this plan touches

- `infra/main.bicep` — add
- `infra/main.dev.bicepparam` — add
- `infra/bicepconfig.json` — add (linter rule levels)
- `infra/verify.mjs` — add (build, build-params, secret-literal check, `--self-test`)
- `.github/workflows/deploy.yml` — add (the `.github/` directory does not exist yet)
- `docs/DEPLOY.md` — add
- `infra/AGENTS.md` — modify (Overview, Stack, Boundaries, Commands)
- `docs/DECISIONS.md` — modify (append `## W1a decisions (slice wp0-infra-bicep, 2026-12-21)` before `## Spec inconsistencies and their resolution`)
- `services/worker/Dockerfile` — read-only reference (ENTRYPOINT `python -m cotraining.entrypoints`, CMD `api`, PORT 8000)
- `scripts/check.mjs` — read-only reference (pattern for `verify.mjs`; must not change)
- `infra/compose.yaml` — read-only reference (unchanged)
- `CLAUDE.md`, `AGENTS.md` — read-only reference (conventions; unchanged)
- Platform `C:/dev/AgentFabrikken/AgentFabrikken/delivery/cotraining/SPEC.md`, `design/ARCHITECTURE.md`, `design/TECH-SPEC.md`, `build/WAVE-PLAN.md` — read-only; never edited from this slice

### Standards to follow

- `infra/AGENTS.md` — pinned image tags, no `latest`; the only credential in the repo stays `dev-only-not-a-secret`; port table untouched
- `CLAUDE.md` / `AGENTS.md` (repo root) — zero-dependency Node scripts, constant argument lists, no shell spawning (`scripts/check.mjs:9-10`)
- `docs/DECISIONS.md:17-30` — numbered decisions under a dated per-slice heading
- `.gitattributes` — LF line endings in every new file
- Platform non-negotiables — no secrets, no cloud call, no deployment (D6)

### External dependencies

- Bicep CLI 0.43.8 at `~/.azure/bin/bicep.exe` (research §External); `az` at `/c/Program Files/Microsoft SDKs/Azure/CLI2/wbin/az`, `az bicep` untested under this session's permissions — try `az bicep build` first, fall back to the standalone CLI, and record which ran
- Azure resource API versions: chosen from the types bundled in Bicep 0.43.8 (the linter's `use-recent-api-versions` warns on stale ones); no web lookup (research Assumption 3)
- GitHub Actions `actions/checkout@v4`, `azure/login@v2` (OIDC) — pinned by major tag (see Open Decisions)
- Built-in role definition GUIDs (UNVERIFIED, research §Selected Approach): Storage Blob Data Contributor `ba92f5b4-2d11-453d-a403-e96b0029c9fe`, Storage Queue Data Contributor `974c5e8b-45b9-4653-ba55-5f855dd0fb88`, Key Vault Secrets User `4633458b-17de-408a-b874-0d17d4e0db1c`

## Adjacent Code

- `infra/compose.yaml` — the local environment with the same four entrypoints; does not change (hosted and local are separate files; the port table rule is untouched).
- `scripts/check.mjs:42-50` — the chain reads nothing under `infra/` except `compose.yaml` in `--full`; it does not change (off limits; `wp0-ci-secretscan` may call `infra/verify.mjs` later).
- `services/worker/Dockerfile` — defines the entrypoint the app and jobs start; does not change: each Container App/Job passes `args: ['<api|tick|moment|media>']` and no `command` override.
- `services/api/cotraining/settings.py` — has no environment overrides in W0 (DECISIONS W0-6), so the environment variables the template sets are inert until W2; does not change.

## Simplest Version Considered

The smallest change that meets the requirements: `main.bicep`, `main.dev.bicepparam`, `deploy.yml` and the three docs, verified with `bicep build` and `build-params`. This plan adds two files to it: `infra/verify.mjs`, because the task requires a negative control that flags a planted secret literal and the Bicep linter does not flag a literal assigned to a `@secure()` parameter in a `.bicepparam` (research §Selected Approach) — without it the control has nothing to fail; and `infra/bicepconfig.json`, so the secret-related linter rules are errors rather than warnings the build would let through. No private networking, ACR, budget resource or Static Web App is added (Out of Scope).

## Implementation Checklist

### [ ] Phase 1: Template and parameter file

<!-- parallelizable: false -->

- [ ] Step 1.1: Add `infra/bicepconfig.json` raising these linter rules to `error`: `secure-parameter-default`, `outputs-should-not-contain-secrets`, `use-secure-value-for-secure-inputs`, `no-hardcoded-env-urls`, `no-hardcoded-location`, `no-loc-expr-outside-params`, `secure-secrets-in-params`; leave `use-recent-api-versions` at `warning`
  - Why: research §Selected Approach (Implementation impact, `bicepconfig.json`); user requirement "no secret value in any file"
  - Success: the file is valid JSON; a rule name Bicep 0.43.8 does not know produces a build diagnostic, so drop any such rule and note it in the changes log
  - Validation: `~/.azure/bin/bicep.exe build infra/main.bicep --stdout > /dev/null` after Step 1.3 shows no "unknown rule" diagnostic
- [ ] Step 1.2: Write the parameters and shared values of `infra/main.bicep` (resource-group scope): `location` (default `'swedencentral'`), `image` (string, the repository without tag), `imageTag` (string, no default; no `@minLength` — see Risks), `pgAdminLogin` (default `'ctadmin'`), `@secure() pgAdminPassword` (no default), `decommissionDate` (string), `keyVaultSecretNames` (array, default `[]`), `apiMinReplicas` (int, default 0); `var tags` = `af-project: 'cotraining'`, `af-env: 'demo'`, `af-billed-to: 'dsg-it'`, `af-decommission: decommissionDate`; `var suffix = uniqueString(resourceGroup().id)`
  - Why: research §Implementation impact (parameters), ARCHITECTURE.md:102 (location never hard-coded, tags), `infra/AGENTS.md` (pinned tags, no `latest`)
  - Success: no literal location appears outside the parameter default; every resource below uses `location` and `tags`
  - Validation: `grep -n "swedencentral" infra/main.bicep` prints only the parameter default line
- [ ] Step 1.3: Add the observability, identity and storage resources to `infra/main.bicep`: `log-cotraining` (PerGB2018, `retentionInDays: 30`, `workspaceCapping.dailyQuotaGb: json('0.2')`); `id-cotraining` (user-assigned identity); storage `stcotraining${take(suffix, 12)}` (StorageV2, Standard_LRS, Hot, `allowSharedKeyAccess: false`, `allowBlobPublicAccess: false`, `minimumTlsVersion: 'TLS1_2'`, `supportsHttpsTrafficOnly: true`), blob containers `uploads` and `proofs` (publicAccess None), queues `moment-fires` and `media-jobs`, a management policy deleting blobs with prefix `uploads/` after 1 day and `proofs/` after 90 days since modification
  - Why: research resource table rows `log-cotraining`, `id-cotraining`, `stcotraining<uniqueString>`; ARCHITECTURE.md:99; SPEC.md:253, :268
  - Success: the name is at most 24 lowercase alphanumerics; the build emits these resource types
  - Validation: `~/.azure/bin/bicep.exe build infra/main.bicep --stdout` exits 0
- [ ] Step 1.4: Add the data and secret resources: `psql-cotraining` (Flexible Server, sku `Standard_B1ms` tier `Burstable`, version `'16'`, storage 32 GiB, backup retention 7 days, geo-redundant backup Disabled, high availability Disabled, `administratorLogin: pgAdminLogin`, `administratorLoginPassword: pgAdminPassword`), its configuration `require_secure_transport = ON`, database `cotraining`, firewall rule `AllowAllAzureServices` (`0.0.0.0`–`0.0.0.0`); Key Vault `kv-cotraining-${take(suffix, 8)}` (Standard, `enableRbacAuthorization: true`, soft delete on, `softDeleteRetentionInDays: 7`, `enablePurgeProtection: true`), secret `pg-admin-password` with `value: pgAdminPassword`
  - Why: research resource table rows `psql-cotraining` and Key Vault; research §Open Decisions (public endpoint with Azure-services rule; purge protection on); user requirement "Key Vault"
  - Success: no output in the template returns the password or a secret URI value; the linter's `outputs-should-not-contain-secrets` passes as an error-level rule
  - Validation: `~/.azure/bin/bicep.exe build infra/main.bicep --stdout` exits 0 with no error diagnostic
- [ ] Step 1.5: Add the least-privilege role assignments for `id-cotraining` (principalType `ServicePrincipal`, deterministic `guid(scope.id, identity.id, roleId)` names): Storage Blob Data Contributor and Storage Queue Data Contributor scoped to the storage account, Key Vault Secrets User scoped to the vault, each role id built with `subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '<guid>')` and a comment marking the GUID for confirmation at David's what-if
  - Why: research §Selected Approach (Role assignments, built-in role GUIDs UNVERIFIED); user requirement "managed identity with least-privilege role assignments"
  - Success: exactly three role assignments, none at resource-group or subscription scope, none Owner or Contributor
  - Validation: `~/.azure/bin/bicep.exe build infra/main.bicep --stdout | grep -c "Microsoft.Authorization/roleAssignments"` counts the three assignment resources
- [ ] Step 1.6: Add `cae-cotraining` (consumption Container Apps environment, `appLogsConfiguration` to `log-cotraining` using `listKeys`/`sharedKey` from the workspace resource symbol, never a literal) and `ca-cotraining-api`: user-assigned identity `id-cotraining`, external ingress `targetPort: 8000`, `allowInsecure: false`, transport `auto` (WebSocket over HTTPS), container image `'${image}:${imageTag}'`, `args: ['api']`, 0.25 vCPU / 0.5Gi, scale min `apiMinReplicas` max 2 with an HTTP rule, environment variables `AZURE_CLIENT_ID` (identity clientId), `CT_STORAGE_ACCOUNT`, `CT_PG_HOST`, `CT_KEY_VAULT_URI` (names and hosts only), and `secrets` built from `keyVaultSecretNames` as `{ name, keyVaultUrl: '${vault.properties.vaultUri}secrets/${name}', identity: identity.id }`; `dependsOn` the Key Vault Secrets User assignment
  - Why: ARCHITECTURE.md:94 (api row), research resource table, research §Selected Approach (`keyVaultSecretNames` hook; Key Vault references only), Dockerfile (args)
  - Success: no secret value in the app definition; with the default empty array the app declares no secrets, so a missing vault secret cannot fail the first deploy
  - Validation: `~/.azure/bin/bicep.exe build infra/main.bicep --stdout` exits 0
- [ ] Step 1.7: Add the three Container Apps jobs with the same identity, image, environment variables and Key Vault secret references: `caj-cotraining-tick` (`triggerType: 'Schedule'`, cron `*/5 * * * *`, parallelism 1, `replicaTimeout: 240`, 0.25 / 0.5Gi, `args: ['tick']`); `caj-cotraining-moment` (`triggerType: 'Event'`, scale rule type `azure-queue` with metadata `accountName`, `queueName: 'moment-fires'`, `queueLength: '1'` and `identity: identity.id` (no connection-string auth), `pollingInterval: 5`, `maxExecutions: 8`, `replicaTimeout: 600`, 0.5 / 1Gi, `args: ['moment']`); `caj-cotraining-media` (same shape, `media-jobs`, polling 10, `maxExecutions: 3`, `replicaTimeout: 300`, 0.5 / 1Gi, `args: ['media']`)
  - Why: ARCHITECTURE.md:95-97 (job rows), SPEC.md:253 (no storage key), research resource table
  - Success: no scale rule carries `auth` with a secret reference; every job uses `id-cotraining`. If Bicep 0.43.8's types for the chosen `Microsoft.App/jobs` API version lack the scale-rule `identity` property, pick the newest bundled API version that has it; if none has it, stop and record the gap in the changes log for Review (Risks)
  - Validation: `~/.azure/bin/bicep.exe build infra/main.bicep --stdout` exits 0 with no `BCP037`/`BCP035` type warnings on the jobs
- [ ] Step 1.8: Add outputs with non-secret values only: `apiFqdn`, `keyVaultName`, `storageAccountName`, `identityClientId`
  - Why: `docs/DEPLOY.md` (Step 3.1) tells David where to find them after deploy; linter rule `outputs-should-not-contain-secrets`
  - Success: no output references `pgAdminPassword`, a `listKeys` call or a secret
  - Validation: `~/.azure/bin/bicep.exe build infra/main.bicep --stdout` exits 0
- [ ] Step 1.9: Add `infra/main.dev.bicepparam`: `using './main.bicep'`; `location = 'swedencentral'`; `image = readEnvironmentVariable('CT_IMAGE', 'ghcr.io/owner-not-set/cotraining-api')`; `imageTag = readEnvironmentVariable('CT_IMAGE_TAG', 'tag-not-set')`; `pgAdminLogin = 'ctadmin'`; `pgAdminPassword = readEnvironmentVariable('PG_ADMIN_PASSWORD', '')`; `decommissionDate = '2099-01-01'` with a comment that David sets it to first deploy + 90 days (HOSTING.md:7); `keyVaultSecretNames = []`; `apiMinReplicas = 0`
  - Why: user requirement "one parameter file", research §Selected Approach (`readEnvironmentVariable` for the secret), research §Open Decisions (`af-decommission` placeholder; public GHCR image)
  - Success: the file contains no secret, subscription id, tenant id or GUID; `build-params` accepts it with the environment variables unset
  - Validation: `~/.azure/bin/bicep.exe build-params infra/main.dev.bicepparam --stdout > /dev/null` exits 0. Fallback if `readEnvironmentVariable` with a default fails `build-params` (research §External, unconfirmed): drop the `pgAdminPassword` assignment from the file, pass it in `deploy.yml` as `--parameters pgAdminPassword=...` from the secret, and record it as a W1a decision

### [ ] Phase 2: Secret-literal check and its negative control

<!-- parallelizable: false -->

- [ ] Step 2.1: Add `infra/verify.mjs` (zero dependencies; root from `import.meta.url`; `spawnSync` with constant argument lists, never a shell): (a) resolve the Bicep CLI — `az bicep` when `az` is on PATH and `az bicep version` exits 0, else `bicep` on PATH, else `~/.azure/bin/bicep(.exe)` — and print which one ran; (b) run `build --file infra/main.bicep --stdout` and `build-params --file infra/main.dev.bicepparam --stdout` (standalone form: `build infra/main.bicep --stdout`), discard stdout, fail on a non-zero exit, and print every `Warning`/`Error` diagnostic line from stderr; (c) the secret-literal scan: collect the names of parameters marked `@secure()` in `main.bicep`, then fail when `main.dev.bicepparam` assigns a quoted string literal (anything other than `readEnvironmentVariable(...)`, `az.getSecret(...)` or an empty string) to a secure parameter or to any parameter whose name matches `/pass(word)?|secret|key|token|connection/i` excluding `keyVaultSecretNames`, or contains a GUID-shaped literal (a literal subscription or tenant id); print each finding as `verify: SECRET-LITERAL <file>:<line> <param>`; exit 1 on any finding, 0 otherwise
  - Why: user requirement "a negative control: plant a literal secret-like value in the parameter file and show your check or the linter flags it"; research §Selected Approach (Verification); `scripts/check.mjs:9-38` pattern
  - Success: `node infra/verify.mjs` exits 0 on the clean files and names the CLI it used
  - Validation: `node infra/verify.mjs; echo exit=$?` prints `exit=0`
- [ ] Step 2.2: Add a `--self-test` flag to `infra/verify.mjs` that runs the scan function (c) on in-memory texts only — a clean parameter text (expect zero findings), one with `pgAdminPassword = 'Planted-not-a-real-1'` (expect one finding), one with a planted GUID-shaped literal (expect one finding) — and exits 1 if any expectation fails; it writes no file
  - Why: Recurrence verdict mechanism (the guard proves it still fires); CLAUDE.md `Repeat threshold: 3` favours an early mechanical guard
  - Success: `node infra/verify.mjs --self-test` exits 0 and prints the three cases
  - Validation: `node infra/verify.mjs --self-test; echo exit=$?` prints `exit=0`
- [ ] Step 2.3: Run the negative control on the real parameter file: record `sha256sum infra/main.dev.bicepparam`, copy the file to the session scratchpad, replace the `pgAdminPassword` line with `pgAdminPassword = 'Planted-not-a-real-1'`, run `node infra/verify.mjs` (expect exit 1 and a `SECRET-LITERAL` line naming `pgAdminPassword`), and also run `bicep build-params` on it to record whether the linter flags it; restore the file from the scratchpad copy, confirm the sha256 equals the recorded one, run `node infra/verify.mjs` again (expect exit 0); paste the three outputs into the changes log. The file is untracked, so `git checkout --` cannot restore it: the hash comparison is the proof of the revert
  - Why: user requirement (negative control, then revert); memory note "verify the verification step" (a restore must be proven, not assumed)
  - Success: planted run exits 1 naming the line; restored file hash matches; clean run exits 0
  - Validation: (manual verification) the three outputs and the two hashes in the changes log

### [ ] Phase 3: Deploy workflow and documentation

<!-- parallelizable: true -->

- [ ] Step 3.1: Add `.github/workflows/deploy.yml`: `name: deploy`; `on: workflow_dispatch` only, inputs `mode` (choice `what-if` default, `deploy`) and `image_tag` (string, required); `permissions: { id-token: write, contents: read }`; `concurrency: deploy`; one job on `ubuntu-latest` with `environment: hosted`, steps `actions/checkout@v4`, `azure/login@v2` with `client-id: ${{ vars.AZURE_CLIENT_ID }}`, `tenant-id: ${{ vars.AZURE_TENANT_ID }}`, `subscription-id: ${{ vars.AZURE_SUBSCRIPTION_ID }}`, then `node infra/verify.mjs`, then `az deployment group what-if` (mode what-if) or `az deployment group create` (mode deploy) with `--resource-group ${{ vars.AZURE_RESOURCE_GROUP }} --template-file infra/main.bicep --parameters infra/main.dev.bicepparam`, the job env carrying `CT_IMAGE: ghcr.io/${{ github.repository_owner }}/cotraining-api`, `CT_IMAGE_TAG: ${{ inputs.image_tag }}`, `PG_ADMIN_PASSWORD: ${{ secrets.PG_ADMIN_PASSWORD }}`; a header comment saying the workflow never runs on push, that SPEC.md:271's "on push to `main`" is narrowed by D6/W1a, and that migrations-before-traffic arrives with W2
  - Why: user requirement (workflow_dispatch, OIDC, identifiers from repository variables); SPEC.md:271; research §Selected Approach (defaults to what-if)
  - Success: no `on: push`/`pull_request`/`schedule`; no GUID, subscription or tenant literal; no `client-secret`; `PG_ADMIN_PASSWORD` comes from `secrets.` only
  - Validation: `grep -nE "^on:|push:|pull_request:|schedule:|[0-9a-f]{8}-[0-9a-f]{4}-" .github/workflows/deploy.yml` prints only the `on:` line; `node -e` cannot parse YAML without a dependency, so the YAML shape is checked by eye (manual verification)
- [ ] Step 3.2: Add `docs/DEPLOY.md` (short) with David's hand steps in order: (1) create `rg-cotraining` in `swedencentral` with the four `af-*` tags and a 200 DKK budget alert; (2) create the Entra app registration for GitHub OIDC with a federated credential whose subject is `repo:<owner>/cotraining:environment:hosted`, and grant it Contributor plus Role Based Access Control Administrator (constrained to the three roles in the template) scoped to `rg-cotraining` only; (3) create the GitHub environment `hosted` and the repository variables `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AZURE_RESOURCE_GROUP` and the secret `PG_ADMIN_PASSWORD` (generated by David, never written down in the repo); (4) make the GHCR package public or choose another registry (a spend decision); (5) set `decommissionDate` to first deploy + 90 days; (6) run the workflow with `mode: what-if`, confirm the three role definition GUIDs and the resource list, then run `mode: deploy`; plus warnings: purge protection keeps the vault name reserved 7 days after delete, deploying and production promotion are David's, the B1ms price is confirmed in the calculator first (SPEC.md:259)
  - Why: user requirement (David's hand steps); SPEC.md §5 Cloud row; research §Open Decisions (deploy identity roles, purge protection, image registry, decommission)
  - Success: the six steps are present in order; no real identifier, secret or tenant name appears
  - Validation: `grep -nE "[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-" docs/DEPLOY.md` prints nothing
- [ ] Step 3.3: Update `infra/AGENTS.md`: Overview names `main.bicep`, `main.dev.bicepparam`, `bicepconfig.json`, `verify.mjs` and `deploy.yml` as present; Stack row "Hosted" lists Container Apps (app + three jobs), PostgreSQL Flexible, Storage, Key Vault, Log Analytics, user-assigned identity; Boundaries adds "no secret literal in `main.dev.bicepparam` (`verify.mjs` fails it); compiled ARM JSON goes to stdout or `.tmp/`, never beside the source" and points to `docs/DEPLOY.md` for the hand steps; Commands adds `node infra/verify.mjs` and `node infra/verify.mjs --self-test`
  - Why: user requirement (document in `infra/AGENTS.md`); research §Evidence (`infra/AGENTS.md:5`, `:18` need updating); platform rule 7 (docs ship with the code)
  - Success: the port table and the compose commands are unchanged; the new lines are present
  - Validation: `git -C C:/dev/af-wt/wp0-infra-bicep diff infra/AGENTS.md` shows no change to the port line
- [ ] Step 3.4: Append to `docs/DECISIONS.md`, before `## Spec inconsistencies and their resolution`, a heading `## W1a decisions (slice wp0-infra-bicep, 2026-12-21)` with "Taken unattended on the plan's recommendation; David may override any of them." and numbered entries: deploy is `workflow_dispatch` only (narrows SPEC.md:271); Key Vault beside Container Apps secrets (references only, `keyVaultSecretNames` hook for W2); PostgreSQL public endpoint with the Azure-services rule and TLS required, no VNet; purge protection on, soft-delete retention 7 days; public GHCR image, no registry credential; `decommissionDate` placeholder `2099-01-01`; `verify.mjs` lives in `infra/` and is not wired into `check.mjs`; actions pinned by major tag; role GUIDs from knowledge, confirmed at what-if; the deploy identity needs Role Based Access Control Administrator on the group; which Bicep CLI ran; each linter warning left in the build with its reason (or "none"); `apiMinReplicas` defaults to 0 pending spike S-2; plus, if taken, the Step 1.9 fallback. Add a line under `## Spec inconsistencies and their resolution` for SPEC.md:271 (push vs dispatch)
  - Why: user requirement (record unattended decisions under a W1a heading); research §Open Decisions; verification requirement "no warnings you have not justified in DECISIONS.md"
  - Success: every Open Decision below appears as a numbered entry
  - Validation: `grep -n "## W1a decisions" docs/DECISIONS.md` prints one line

### [ ] Phase 4: Validation

<!-- parallelizable: false -->

- [ ] Step 4.1: Run project-wide validation from `C:/dev/af-wt/wp0-infra-bicep`
  - Commands: `az bicep build --file infra/main.bicep --stdout > /dev/null` (or, when `az bicep` is missing or denied, `~/.azure/bin/bicep.exe build infra/main.bicep --stdout > /dev/null`; record which ran and every warning); `az bicep build-params --file infra/main.dev.bicepparam --stdout > /dev/null` (same fallback); `node infra/verify.mjs`; `node infra/verify.mjs --self-test`; `node scripts/check.mjs`; `git -C C:/dev/af-wt/wp0-infra-bicep status --short` (expect only the files in "Files this plan touches" plus `.rpi-tracking/`, and no `*.json` ARM output beside the source)
- [ ] Step 4.2: Confirm the forbidden files are untouched: `git -C C:/dev/af-wt/wp0-infra-bicep diff --stat -- scripts/check.mjs package.json .github/workflows/ci.yml` prints nothing
- [ ] Step 4.3: Fix minor issues inline (lint diagnostics, formatting, an API version the linter calls stale when a newer bundled one exists)
- [ ] Step 4.4: For anything beyond minor (a missing type property, `build-params` refusing `readEnvironmentVariable`, a warning that cannot be justified): stop, document in the changes log, hand back to Review

## Success Criteria

### Automated (scriptable — Implement runs the command)

- The template compiles — Command: `az bicep build --file infra/main.bicep --stdout` (fallback `~/.azure/bin/bicep.exe build infra/main.bicep --stdout`) exits 0 — Traces to: user requirement (Verification)
- The parameter file compiles — Command: `az bicep build-params --file infra/main.dev.bicepparam --stdout` (same fallback) exits 0 — Traces to: user requirement (Verification)
- No secret literal in the parameter file — Command: `node infra/verify.mjs` exits 0 — Traces to: user requirement "no secret value in any file"
- The guard fires — Command: `node infra/verify.mjs --self-test` exits 0 — Traces to: Recurrence verdict
- The repository chain is unchanged — Command: `node scripts/check.mjs` exits 0 — Traces to: user requirement (Verification)
- Forbidden files untouched — Command: `git -C C:/dev/af-wt/wp0-infra-bicep diff --stat -- scripts/check.mjs package.json .github/workflows/ci.yml` prints nothing — Traces to: user requirement (do not edit)
- No identifier literal in the workflow or docs — Command: `grep -rnE "[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}" .github/workflows/deploy.yml docs/DEPLOY.md infra/main.dev.bicepparam` prints nothing — Traces to: user requirement "never literal"

### Manual (requires human verification — Review surfaces, Implement does not fake-pass)

- Negative control planted, flagged and reverted — How to verify: read the Step 2.3 outputs and matching hashes in the changes log — Traces to: user requirement (negative control)
- The template deploys as intended — How to verify: David runs `deploy.yml` with `mode: what-if` against `rg-cotraining` after the DEPLOY.md hand steps, and confirms the resource list and the three role definition GUIDs — Traces to: SPEC AC-0.3 (what-if pending `rg-cotraining`, WAVE-PLAN W1a)
- `deploy.yml` YAML shape and triggers — How to verify: read the file; GitHub shows only "Run workflow" for it once a remote exists — Traces to: user requirement (workflow_dispatch)
- Every linter warning left in the build is justified — How to verify: compare the Step 4.1 warning list with the W1a decisions — Traces to: user requirement (no unjustified warnings)

## Testing

There is no existing behaviour to characterise: `infra/` holds only `compose.yaml` and `AGENTS.md`, and nothing under `infra/` is read by `scripts/check.mjs` in its default mode, so `node scripts/check.mjs` exiting 0 before and after is the preservation check. The template is tested by compilation (`build`, `build-params`) under linter rules raised to error for the secret-related rules. The secret-literal check is tested by its in-memory `--self-test` (one clean, two planted cases) and by the negative control on the real parameter file (Step 2.3), whose revert is proven by a hash match. No what-if or deployment runs (D6); deploy-time behaviour is a manual criterion for David.

Why it was not caught: N/A - new work, nothing existed to catch

## Falsifiable Verification

- The template compiles offline with the bundled types. Fails when: `bicep build` exits non-zero or prints an `Error` diagnostic.
- The parameter file binds to the template with no secret in it. Fails when: `build-params` exits non-zero, or `node infra/verify.mjs` prints a `SECRET-LITERAL` line on the committed file.
- The secret check detects a planted literal. Fails when: Step 2.3's planted run exits 0, or `--self-test` exits 1.
- The planted literal was removed. Fails when: the restored file's sha256 differs from the pre-plant hash, or the final clean run exits 1.
- Storage is reached only by identity. Fails when: the compiled JSON contains `allowSharedKeyAccess` true, a `listKeys` on the storage account, or a scale rule `auth` entry.
- The workflow cannot deploy by itself. Fails when: `deploy.yml` contains a `push`, `pull_request` or `schedule` trigger, or a GUID literal.
- Nothing outside the slice's files changed. Fails when: `git status --short` lists a file outside "Files this plan touches" or `.rpi-tracking/`, or the forbidden-file diff is non-empty.

## Bug Class and Guard

N/A - task kind `new`; no defect class is being fixed. The secret-literal guard is a requirement of the task (negative control), not a response to a repeated bug.

## Risks

- `build-params` may refuse `readEnvironmentVariable(..., '')` for a `@secure()` parameter or apply decorators to it — Mitigation: Step 1.9 fallback (pass the password from the workflow) recorded as a decision; no `@minLength` on environment-read parameters.
- The `Microsoft.App/jobs` API version bundled in Bicep 0.43.8 may lack the scale-rule `identity` property for the `azure-queue` scaler — Mitigation: Step 1.7 picks the newest bundled version that has it; if none does, stop and hand to Review rather than fall back to a storage key (SPEC.md:253 forbids it).
- Built-in role GUIDs are from knowledge — Mitigation: commented in the template, listed in DEPLOY.md step 6 for David's what-if.
- `az bicep` may be denied by the permission layer, as in research — Mitigation: the standalone CLI is allowed by the task; `verify.mjs` and the changes log say which ran.
- The sibling W1a slice `wp0-mobile-shell` may also append to `docs/DECISIONS.md` — Mitigation: this slice appends one self-contained heading block before `## Spec inconsistencies…`; at landing both are appends, which the seal treats as `rebased` when kept byte for byte.
- Purge protection cannot be turned off once deployed — Mitigation: retention set to the 7-day minimum and DEPLOY.md warns; recorded as a decision David can override before the first deploy.
- A PostgreSQL public endpoint with the Azure-services rule admits any Azure tenant's traffic to the login prompt — Mitigation: TLS required, a generated admin password held only in GitHub secrets and Key Vault; VNet integration recorded as a later decision (research Alternative C).
- The negative control edits a real file — Mitigation: copy to the scratchpad first, restore, and prove by hash (Step 2.3).

## Open Decisions (resolve before implementing)

Nobody can be asked (unattended); each is taken on its recommendation and recorded in `docs/DECISIONS.md` under the W1a heading (Step 3.4).

- PostgreSQL network exposure — Recommended: public endpoint with the Azure-services firewall rule and TLS required (research Open Decision 1). Impact if deferred: none for W1a; VNet integration later changes the template and cost.
- Key Vault purge protection — Recommended: on, soft-delete retention 7 days. Impact if deferred: once deployed it cannot be switched off; David decides before the first deploy.
- Image registry — Recommended: public GHCR, no registry credential; ACR Basic is a spend decision not taken. Impact if deferred: a private image needs a registry secret before the first deploy.
- `decommissionDate` — Recommended: placeholder `2099-01-01`, which David sets to first deploy + 90 days (HOSTING.md:7). Impact if deferred: the tag is wrong until set; DEPLOY.md step 5.
- Where the secret-literal check lives — Recommended: `infra/verify.mjs`, not wired into `check.mjs` (off limits); `wp0-ci-secretscan` decides. Impact if deferred: the check runs only when called (by hand and in `deploy.yml`).
- Deploy identity's role — Recommended: Contributor plus Role Based Access Control Administrator, conditioned to the three roles, scoped to `rg-cotraining`. Impact if deferred: the first deploy fails on the role assignments.
- GitHub Actions pinning — Recommended: major tags (`@v4`, `@v2`); commit SHAs cannot be looked up offline; `wp0-ci-secretscan` or David may pin to SHAs. Impact if deferred: a moved tag could change the workflow.
- `apiMinReplicas` — Recommended: 0 (ARCHITECTURE.md:94) as a parameter, pending spike S-2 (a WebSocket may need 1, which changes cost). Impact if deferred: none until S-2.
- Deploy trigger — Recommended: `workflow_dispatch` only with `mode` defaulting to what-if, narrowing SPEC.md:271's "on push to `main`" (task, D6). Impact if deferred: SPEC wording should align at its next touch.

## Out of Scope

- `.github/workflows/ci.yml`, `scripts/check.mjs`, root `package.json` — Reason: owned by `wp0-ci-secretscan` and `wp0-web-static` (task; WAVE-PLAN W1b).
- Static Web App `swa-cotraining-web` — Reason: belongs to `wp0-web-static` (research §Scope).
- Any deployment, `az login`, what-if, cloud call, git remote or secret — Reason: D6 bounds.
- Private networking (VNet, private DNS, delegated PostgreSQL subnet) — Reason: outside SPEC.md:268 and the cost target (research Alternative C).
- Azure Container Registry, a budget resource in the template — Reason: ACR is a spend decision; the budget alert is David's hand step (SPEC §5).
- Database roles `ct_api`/`ct_jobs`, migrations before traffic — Reason: W2 `wp2-event-store-roles` (ARCHITECTURE.md:276); `keyVaultSecretNames` is the hook.
- Settings environment overrides in `cotraining.settings` — Reason: W0 decision 6; the first consumer adds them (W2).
- Wiring `node infra/verify.mjs` into `CLAUDE.md`'s command list or the chain — Reason: `infra/AGENTS.md` carries the command; the chain is `wp0-ci-secretscan`'s.
- Committed compiled ARM JSON — Reason: duplicates the source (research Alternative D).
- Any edit in the platform repository, SPEC amendment included — Reason: task ("Do not edit anything in the platform repository").
