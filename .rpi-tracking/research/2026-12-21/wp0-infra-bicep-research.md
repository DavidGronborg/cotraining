<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp0-mobile-shell | agent: research:wp0-infra-bicep -->
# Research: wp0-infra-bicep (infra/main.bicep, parameter file, deploy.yml)

**Commit:** a979753e880c549ae4fc044909fd6bc64908a1ee
**Branch:** run/wp0-infra-bicep
**Repo:** cotraining (worktree C:/dev/af-wt/wp0-infra-bicep of C:/dev/cotraining)
**Date:** 2026-12-21

Wave W1a slice `wp0-infra-bicep` (WP0, E0-4, AC-0.3) writes the Bicep for CoTraining's one hosted environment, a manually triggered OIDC deploy workflow and David's hand-step docs. Nothing is deployed and no cloud call is made (D6). This research fixes the resource list, the secret handling and the verification so the plan can start without re-reading the delivery record. Loaded skill: rpi-research v1.1.0 e8878b30dd5a (matches `SKILLS.lock.json`: 1.1.0, sha256 prefix e8878b30dd5a).

## Scope and Success Criteria

- Scope in: `infra/main.bicep`, `infra/main.dev.bicepparam`, `.github/workflows/deploy.yml`, `infra/AGENTS.md` (update), `docs/DEPLOY.md` (new), `docs/DECISIONS.md` (a W1a heading), a verification script for the negative control. Out: `.github/workflows/ci.yml`, `scripts/check.mjs`, root `package.json` (owned by `wp0-ci-secretscan`, `wp0-web-static`; WAVE-PLAN.md:25, :44-45), the Static Web App `swa-cotraining-web` (SPEC.md:268; belongs to `wp0-web-static`), any deployment, `az login`, what-if or cloud call.
- Assumptions (nobody can be asked):
  1. Key Vault is built although SPEC.md:253 says "Secrets are Container Apps secrets": the task names it, and a Container Apps secret can be a Key Vault reference (both hold). Key Vault Standard is cents per month and absent from COST.md; not treated as spend beyond targets.
  2. The GHCR image is public for the first deploy (COST.md:41 names public image or ACR Basic as the fallbacks); no registry credential is modelled.
  3. Bicep API versions are chosen by the implementer from the types bundled in the installed Bicep CLI (0.43.8), whose linter warns on stale ones; no web lookup was possible for them.
  4. Built-in role definition GUIDs below are from knowledge, not verified today (no cloud call allowed); the plan must flag them for David's what-if.
- Success criteria for this research:
  - the planner can write the template without re-investigating resource sizes, names, triggers or roles;
  - the secret strategy and the negative control are decided with a reason.

### Start Gates

- Already shipped: NO - `node scripts/already-shipped.mjs --slug wp0-infra-bicep --repo C:/dev/af-wt/wp0-infra-bicep --term main.bicep --term wp0-infra-bicep --term deploy.yml` exited 1 with 15 hits, all unrelated to a shipped change: the pickaxe hit is commit 739d8fd (the W0 skeleton), and every file hit is `.rpi-tracking/plans/2026-12-20/wp0-skeleton-plan.md`, which names these files as future W1 work. No `infra/main.bicep` or `.github/workflows/` exists (`ls` of the worktree: `infra` holds only `AGENTS.md` and `compose.yaml`). Related, not same-change: the sibling worktree `wp0-mobile-shell` (a different slice) and `wp1a-union`.
- Task kind: new - STAGE-INPUT `taskKind`; no Bicep or workflow exists yet.
- Premise: N/A - new work; there is no existing behaviour to confirm.

## Research Questions

1. Which resources, names, sizes and triggers does the architecture require? (answered: Evidence, Codebase)
2. How are secrets kept out of every file while the template still deploys? (Selected Approach)
3. How does the job container start each entrypoint? (Dockerfile)
4. Which tool verifies the Bicep here, and how does the negative control work given `check.mjs` is off limits?
5. What does the workflow need from GitHub variables and what must David create?

## Selected Approach

One `infra/main.bicep` at resource-group scope, one param file, a `workflow_dispatch` deploy that defaults to what-if, a Node verification script for the negative control.

**Rationale:** The architecture fixes the topology (ARCHITECTURE.md:92-102; SPEC.md:268), so the open choices are secret handling and verification. Secrets: the one secret the template needs is the PostgreSQL admin password. Declare it `@secure()` with no literal anywhere; in `main.dev.bicepparam` read it with `readEnvironmentVariable('PG_ADMIN_PASSWORD', '')`, which `build-params` accepts with no value (to be confirmed by the implementer's run; fallback: omit the assignment and pass `--parameters` in the workflow from `secrets.PG_ADMIN_PASSWORD`). The template stores it as a Key Vault secret; the database role passwords and the JWT key (ARCHITECTURE.md:276) are created by David in Key Vault and enter the apps through an `array` parameter `keyVaultSecretNames` (default empty) that becomes Container Apps secrets with `keyVaultUrl` plus the managed identity, so a name that does not exist yet can never fail the first deploy. Verification: Bicep's linter does not flag a literal assigned to a `@secure()` parameter in a `.bicepparam`, so the negative control needs an own check: `infra/verify.mjs` (zero dependencies, spawns bicep directly, never through a shell) runs `build`, `build-params`, and fails if the param file assigns a string literal to any parameter the template marks `@secure()` or whose name matches password/secret/key/token. It is not wired into `check.mjs` (off limits); `wp0-ci-secretscan` may call it.

**Pattern reference:** `scripts/check.mjs:12-38` (zero-dependency Node, `spawnSync` with constant argument lists, repo root from `import.meta.url`); `infra/compose.yaml` port and credential conventions in `infra/AGENTS.md:16-17`; `docs/DECISIONS.md:17-30` (numbered W-heading decisions).

**Implementation impact (preview, not a plan):**

- `infra/main.bicep` (new): parameters `location` (default `'swedencentral'`, per ARCHITECTURE.md:102), `image`, `imageTag`, `pgAdminLogin`, `pgAdminPassword` (@secure), `decommissionDate`, `keyVaultSecretNames`; resources below.
- `infra/main.dev.bicepparam` (new): `using './main.bicep'`, non-secret values only.
- `infra/bicepconfig.json` (new, optional): linter rules raised to error where useful.
- `infra/verify.mjs` (new): build, build-params, secret-literal check, `--self-test` negative control.
- `.github/workflows/deploy.yml` (new), `infra/AGENTS.md`, `docs/DEPLOY.md`, `docs/DECISIONS.md` (edit).

Resource list for the template (names from SPEC.md:268 and ARCHITECTURE.md:94-100, all tagged `af-project=cotraining`, `af-env=demo`, `af-billed-to=dsg-it`, `af-decommission=<param>`, ARCHITECTURE.md:102):

| Resource | Settings |
|---|---|
| `log-cotraining` (Log Analytics) | PerGB2018, retention 30 days, daily cap 0.2 GB (SPEC.md:268) |
| `id-cotraining` (user-assigned identity) | on the app and all three jobs |
| `stcotraining<uniqueString>` | Standard_LRS hot, `allowSharedKeyAccess: false`, no public blob access, min TLS 1.2; containers `uploads`, `proofs`; queues `moment-fires`, `media-jobs`; lifecycle policy: delete `uploads` after 1 day, `proofs` after 90 days (ARCHITECTURE.md:99) |
| `psql-cotraining` | Flexible Server, Standard_B1ms Burstable, PG 16, 32 GiB, backup 7 days, TLS required (ARCHITECTURE.md:98); one database `cotraining`; firewall rule for Azure services (see Open Decisions) |
| Key Vault `kv-cotraining-<suffix>` | RBAC authorization, soft delete on, purge protection on (not reversible once set; Open Decisions), secret `pg-admin-password` |
| `cae-cotraining` | Container Apps environment (consumption), logs to `log-cotraining` |
| `ca-cotraining-api` | 0.25 vCPU / 0.5 GiB, min 0, max 2, HTTP scale rule, external ingress target port 8000, args `api` |
| `caj-cotraining-tick` | schedule trigger `*/5 * * * *`, 0.25 / 0.5, replica timeout 240, parallelism 1, args `tick` |
| `caj-cotraining-moment` | event trigger, azure-queue rule on `moment-fires`, polling 5 s, 0.5 / 1, timeout 600, max executions 8, args `moment` |
| `caj-cotraining-media` | event trigger on `media-jobs`, polling 10 s, 0.5 / 1, timeout 300, max executions 3, args `media` |
| Role assignments | `id-cotraining`: Storage Blob Data Contributor, Storage Queue Data Contributor, Key Vault Secrets User |

Built-in role GUIDs (from knowledge, UNVERIFIED today, to be matched by the implementer against Bicep's own docs and by David's what-if): Storage Blob Data Contributor `ba92f5b4-2d11-453d-a403-e96b0029c9fe`, Storage Queue Data Contributor `974c5e8b-45b9-4653-ba55-5f855dd0fb88`, Key Vault Secrets User `4633458b-17de-408a-b874-0d17d4e0db1c`.

## Evidence

### Codebase

- `delivery/cotraining/SPEC.md:121` — AC-0.3: `infra/main.bicep` passes `az deployment group what-if` against `rg-cotraining` without deploying; deployment waits for David (E0-4, human step). Here only `build` can run (WAVE-PLAN.md:38).
- `SPEC.md:253` — "Secrets are Container Apps secrets and GitHub secrets only; no storage key; managed identity for storage."
- `SPEC.md:259` — budget about 15 to 20 USD a month; alert 200 DKK; spend beyond is David's. `HOSTING.md:7` ceiling 200 DKK, decommission = first deploy + 90 days.
- `SPEC.md:268-269` — service names, PostgreSQL B1ms PG 16 32 GiB 7-day backup, Storage private container `proofs`, queues, 90-day lifecycle, Log Analytics 30 days 0.2 GB cap; image `ghcr.io/<owner>/cotraining-api`.
- `SPEC.md:271` — Deploy: "on push to `main`"; the task and WAVE-PLAN.md:38 narrow it to `workflow_dispatch`, which agrees with "Pushing, merging and deploying are David's" (SPEC.md:271) and with there being no git remote (CLAUDE.md:7). Recorded as a W1a decision.
- `SPEC.md:275` — target is David's demo tenant, not a client's; A10 does not apply, production promotion remains David's.
- `design/ARCHITECTURE.md:92-102` — runtime table (sizes, triggers, polling, timeouts, parallelism), identity roles, `location` parameter never hard-coded, tags. `ARCHITECTURE.md:99` says `uploads` lifecycle 1 day and `proofs` 90 days, shared-key access disabled.
- `design/ARCHITECTURE.md:276-282` — database roles `ct_api`, `ct_jobs` with passwords stored as Container Apps secrets (created in W2, `wp2-event-store-roles`).
- `design/TECH-SPEC.md:24-25` — CI/CD GitHub Actions with Azure OIDC and GHCR; IaC Bicep, one parameter file, `location` parameter.
- `services/worker/Dockerfile` (ENTRYPOINT `python -m cotraining.entrypoints`, CMD `api`, EXPOSE 8000, PORT=8000, non-root uid 10001): each job passes `api|tick|moment|media` as container `args`; the image needs no `command` override.
- `infra/AGENTS.md:18` — "`deploy.yml` (W1) runs only after David creates the resource group, identity and secrets"; `infra/AGENTS.md:5` names this slice. The file's Overview, Stack ("Hosted (W1+)") and Boundaries lines need updating, and its port table rule (CLAUDE.md:66) is untouched.
- `CLAUDE.md:70` and `AGENTS.md:31` — the only credential in the repository is `dev-only-not-a-secret`; the param file must add none.
- `scripts/check.mjs:42-50` — FAST steps are uv, ruff, mypy, pytest, scan, contracts; nothing reads `infra/`, so adding files there cannot change its exit code. It is off limits for this slice.
- `docs/DECISIONS.md:17-30` — decisions are numbered under a heading per slice; add `## W1a decisions (slice wp0-infra-bicep, 2026-12-21)`.
- `.gitattributes:1` — LF; `.gitignore` lacks `*.json` compiled output rules, so `bicep build` must write to stdout (`--stdout`) or a `.tmp/` path (`.gitignore` ignores `.tmp/`), never beside the source.

### External

- Tool run: `~/.azure/bin/bicep.exe --version` printed `Bicep CLI version 0.43.8 (310735909d)` (today). `az` exists at `/c/Program Files/Microsoft SDKs/Azure/CLI2/wbin/az`, but this research session's `az bicep version` call was denied by the permission layer, so whether `az bicep build` works here is UNCONFIRMED. The task allows the standalone CLI; the implementer says which ran.
- No web lookup done; API versions and the exact `.bicepparam` `readEnvironmentVariable` behaviour under `build-params` are therefore to be proven by the implementer's own build run, not assumed.

### Conventions Observed

- Numbered, dated decision headings in `docs/DECISIONS.md:17`; per-directory `AGENTS.md` with Overview, Stack, Boundaries, Commands, Conventions (`infra/AGENTS.md`).
- Zero-dependency Node scripts with constant argument lists, no shell (`scripts/check.mjs:9-10`).
- Pinned image tags, no `latest` (`infra/AGENTS.md:37`): the template takes `imageTag` as a required parameter with no default.

## Alternatives Evaluated

### Alternative A: secure parameter for every secret, passed on the command line

- Summary: no Key Vault reference, all secret values arrive via `--parameters` from GitHub secrets.
- Pros: simplest; no vault.
- Cons: ignores the task's Key Vault requirement; database role passwords would sit in GitHub secrets rather than a vault the identity reads.
- Rejected because: the task lists Key Vault and the identity's least-privilege role; SPEC.md:253 allows both.

### Alternative B: `az.getSecret()` in the param file

- Summary: the param file reads the admin password from an existing Key Vault at deploy time.
- Pros: no secret in the workflow.
- Cons: the vault would have to exist before the first deploy, so the template could not create it; the param file then needs a subscription id and vault name literal, against "every identifier from repository variables".
- Rejected because: chicken-and-egg and a literal identifier in a file.

### Alternative C: private networking (VNet-integrated environment and delegated PostgreSQL subnet)

- Summary: PostgreSQL reachable only from the environment's subnet.
- Pros: stronger isolation.
- Cons: larger template (subnets, private DNS zone), a workload-profile or /23 subnet requirement for the environment, not in SPEC.md:268, and more to what-if blind.
- Rejected because: out of the named scope and cost target; recorded as a decision with the compensating controls (TLS required, firewall limited to Azure services, no public blob access). David can raise it later.

### Alternative D: compiled ARM JSON committed beside the Bicep

- Rejected because: duplicates the source and a hand-edited JSON is a drift risk; `build` output goes to stdout or `.tmp/`.

## Open Decisions for the User

- PostgreSQL network exposure — options: (1) public endpoint with the "Azure services" firewall rule, TLS required (recommended for W1a: matches the cost target and the demo scope); (2) private VNet integration (Alternative C). Unattended choice: (1).
- Key Vault purge protection — on (recommended: it is the safe default, but a vault name then stays reserved for its retention period after delete, which matters when `af-decommission` tears the group down) or off. Unattended choice: soft delete on, purge protection on; DEPLOY.md warns.
- Image registry — public GHCR image for the first deploy (chosen) versus private GHCR with a pull secret versus ACR Basic (about 35 DKK a month, COST.md:41, a spend decision, therefore not taken).
- `af-decommission` value in `main.dev.bicepparam` — the first deploy date is unknown; the plan sets a placeholder date and DEPLOY.md tells David to set it to the deploy date + 90 days (HOSTING.md:7).
- Where the secret-literal check lives — `infra/verify.mjs` (chosen) now; `wp0-ci-secretscan` decides whether `check.mjs` calls it.
- The deploy identity needs a role that can create role assignments (Contributor plus Role Based Access Control Administrator or User Access Administrator, scoped to `rg-cotraining`); this widens the identity beyond Contributor and is David's to grant (DEPLOY.md hand step).

## Potential Next Research

- Spike S-2 (WebSocket on a scale-to-zero API) — Reason: min replica 0 may need 1; changes cost (HOSTING.md:19). Reference: SPEC.md:259, ARCHITECTURE.md:94.
- Static Web App `swa-cotraining-web` — Reason: listed in SPEC.md:268 but belongs to `wp0-web-static`; a later template edit.
- Container Apps secrets for the W2 role passwords — Reason: `keyVaultSecretNames` is the hook; `wp2-event-store-roles` populates them. Reference: ARCHITECTURE.md:276.
- Whether `az bicep build` runs under this session's permissions — Reason: untested (denied here). Reference: External above.
