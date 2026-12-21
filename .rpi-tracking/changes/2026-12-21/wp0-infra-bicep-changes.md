<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp0-mobile-shell | agent: implement:wp0-infra-bicep -->
# Changes: wp0-infra-bicep (hosted environment Bicep, parameter file, manual OIDC deploy, David's hand steps)

**Related plan:** `.rpi-tracking/plans/2026-12-21/wp0-infra-bicep-plan.md`
**Implementation date:** 2026-12-21
**Cadence:** run-to-handoff (unattended; nobody to pause for)

Repository `C:/dev/cotraining`, worktree `C:/dev/af-wt/wp0-infra-bicep`, branch `run/wp0-infra-bicep`, base `a979753`. Commands taken from this repository's `CLAUDE.md`, `AGENTS.md` and `infra/AGENTS.md`. The Agent tool is not available to this role: every step ran in this context. Skill texts read from the platform: `rpi-implement` v1.0.4 `fc18a1a671ed`, `rpi-conventions` v1.1.11 `e98bc35f780e` (both equal `SKILLS.lock.json`). `fabrik-data` was not run: this slice changes no database schema (it provisions a server and an empty database; no table, migration or data).

## Summary

Added the Bicep for CoTraining's one hosted environment (`infra/main.bicep`: Log Analytics, user-assigned identity, storage with the `uploads`/`proofs` containers, the `moment-fires`/`media-jobs` queues and a lifecycle policy, PostgreSQL Flexible B1ms PG 16 with TLS required, Key Vault with RBAC and purge protection, three data-plane role assignments, the Container Apps environment, the api app and the tick, moment and media jobs from the one image), its one parameter file (`infra/main.dev.bicepparam`, no secret: the admin password is read from an environment variable), a linter config raising the secret and location rules to error, an offline verifier `infra/verify.mjs` with a secret-literal scan and a self-test, a `workflow_dispatch`-only OIDC `deploy.yml` whose identifiers all come from repository variables, `docs/DEPLOY.md` with David's six hand steps, and the `infra/AGENTS.md` and `docs/DECISIONS.md` (W1a heading, 14 decisions) updates. Everything compiles with zero diagnostics on the standalone Bicep CLI 0.43.8; the negative control was planted, caught and reverted with a matching hash; `node scripts/check.mjs` exits 0. Nothing was deployed, no `az login`, what-if or cloud call ran.

Rework round 2 (work list: `.rpi-tracking/reviews/2026-12-21/wp0-infra-bicep-review.md`, F-M1, F-M2, F-m1 to F-m7) fixed all nine findings. The PostgreSQL children are now chained. `deploy.yml` lower-cases the image owner, and `verify.mjs --inputs` checks the deploy inputs before sign-in: it refuses an empty password secret, `latest` or a malformed tag, a non-lower-case image and, in `mode: deploy`, the decommission placeholder. The password is step-level env on What-if and Deploy only. `verify.mjs` fails on any linter warning not in an allow list, which is empty. The self-test grew from 5 to 18 cases. DEPLOY.md now states that vault secrets reach no container until W2 and that a first deploy with vault references may need a rerun. W1a decisions 15 to 18 record what was decided unattended. Every check is green, with both negative controls planted, caught and restored (hashes equal).

## Changes

### Added

- `infra/main.bicep` — the hosted environment at resource-group scope; `location` defaults to `swedencentral`; `pgAdminPassword` is `@secure()`; outputs are names and hosts only
- `infra/main.dev.bicepparam` — the one parameter file; image, tag and admin password via `readEnvironmentVariable`; `decommissionDate` placeholder `2099-01-01`
- `infra/bicepconfig.json` — seven secret/location linter rules at error, `use-recent-api-versions` at warning
- `infra/verify.mjs` — zero-dependency offline check: Bicep build, build-params, secret-literal and GUID-literal scan; `--self-test` on in-memory texts
- `.github/workflows/deploy.yml` — `workflow_dispatch` only (`mode` what-if default / deploy, `image_tag`), OIDC via `azure/login@v2`, identifiers from `vars.*`, password from `secrets.PG_ADMIN_PASSWORD`
- `docs/DEPLOY.md` — David's hand steps (resource group, OIDC app registration and roles, environment/variables/secret, image, decommission date, what-if then deploy) and warnings

### Modified

- `infra/AGENTS.md` — Overview, Stack (Hosted, Deploy rows), Boundaries (no deployment, no secret literal, compiled JSON), Commands (`verify.mjs`); port line and compose commands unchanged
- `docs/DECISIONS.md` — `## W1a decisions (slice wp0-infra-bicep, 2026-12-21)` with 14 entries, and one line under `## Spec inconsistencies and their resolution` (SPEC section 5 push vs dispatch)

### Removed

- none

Round 2 modified (no file added or removed): `infra/main.bicep` (PostgreSQL child ordering), `.github/workflows/deploy.yml` (lower-case image step, input check step, password moved to step env), `infra/verify.mjs` (`--inputs`, `ALLOWED_WARNINGS`, 13 new self-test cases), `infra/main.dev.bicepparam` (two comment lines only), `docs/DEPLOY.md` (steps 4, 5, 6 and two warnings), `infra/AGENTS.md` (Commands), `docs/DECISIONS.md` (W1a decisions 15 to 18).

Not part of the slice but present in the worktree: `node_modules/` (gitignored), created by `npm ci --offline --ignore-scripts` from the local npm cache so the `contracts` step of `check.mjs` can run (see Validation, Phase 4).

## Validation

### Phase 1: Template and parameter file

- `~/.azure/bin/bicep.exe build infra/main.bicep --stdout` — first run: fail (BCP182: `vault.properties.vaultUri` inside the `keyVaultSecretNames` for-body, plus six `use-recent-api-versions` warnings on PostgreSQL 2024-08-01 and Key Vault 2024-11-01). Fixed inline: the reference URL is built from the vault name and `environment().suffixes.keyvaultDns`; the resource symbol `environment` was renamed `containerEnv` so it no longer shadows `environment()`; API versions raised to the ones the linter named (PostgreSQL 2025-08-01, Key Vault 2025-05-01). Rerun: pass, zero diagnostics.
- No "unknown rule" diagnostic from `bicepconfig.json` — pass (all seven rule names are known to 0.43.8).
- `grep -n swedencentral infra/main.bicep` — pass (line 13, the parameter default, only).
- Compiled JSON checks — pass: 3 `Microsoft.Authorization/roleAssignments`; `allowSharedKeyAccess: false`; the only `listKeys` is on the Log Analytics workspace (environment logs), none on storage; no scale rule `auth`; the moment job's rule carries `"identity": "[resourceId('Microsoft.ManagedIdentity/userAssignedIdentities', 'id-cotraining')]"`, so `Microsoft.App/jobs@2025-01-01` has the scale-rule identity property (no BCP037/BCP035).
- `~/.azure/bin/bicep.exe build-params infra/main.dev.bicepparam --stdout` — pass with every environment variable unset (the plan's Step 1.9 fallback was not needed).

### Phase 2: Secret-literal check and its negative control

- `node infra/verify.mjs --self-test` — pass, exit 0:

```
verify: self-test secure param detected: ok (findings 0, expected 0)
verify: self-test clean parameter text: ok (findings 0, expected 0)
verify: self-test planted password literal: ok (findings 1, expected 1)
verify: self-test planted literal default in readEnvironmentVariable: ok (findings 1, expected 1)
verify: self-test planted GUID literal: ok (findings 1, expected 1)
```

- Negative control on the real parameter file (Step 2.3), copy kept in the session scratchpad:

```
before: a008e1fea9eed28fd7e22aa879062c7f0caf071a1e43b4b828d2e1deb52e11eb *infra/main.dev.bicepparam
15:param pgAdminPassword = 'Planted-not-a-real-1'
--- planted verify:
verify: using C:\Users\astma\.azure\bin\bicep.exe (Bicep CLI version 0.43.8 (310735909d))
verify: build main.bicep ok (0 diagnostic line(s))
verify: build-params main.dev.bicepparam ok (0 diagnostic line(s))
verify: SECRET-LITERAL infra/main.dev.bicepparam:15 pgAdminPassword (literal value for a secret parameter)
verify: secret-literal scan FAIL (1 finding(s))
verify: 1 check(s) failed
exit=1
--- planted bicep build-params:
exit=0
after: a008e1fea9eed28fd7e22aa879062c7f0caf071a1e43b4b828d2e1deb52e11eb *infra/main.dev.bicepparam
--- restored verify:
verify: using C:\Users\astma\.azure\bin\bicep.exe (Bicep CLI version 0.43.8 (310735909d))
verify: build main.bicep ok (0 diagnostic line(s))
verify: build-params main.dev.bicepparam ok (0 diagnostic line(s))
verify: secret-literal scan ok (0 finding(s))
verify: all checks ok
exit=0
```

  The planted literal was caught by `verify.mjs` (exit 1, line 15, `pgAdminPassword`); the Bicep linter itself let it through (`build-params` exit 0, no diagnostic), which is why the own check exists. The restored file's sha256 equals the pre-plant hash. Note: the planted literal was `Planted-not-a-real-1`, a synthetic marker, never a real secret.

### Phase 3: Deploy workflow and documentation

- `grep -nE "^on:|push:|pull_request:|schedule:|[0-9a-f]{8}-[0-9a-f]{4}-|client-secret" .github/workflows/deploy.yml` — pass (prints only `15:on:`).
- `grep -nE "[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-" docs/DEPLOY.md` — pass (no output).
- `infra/AGENTS.md` port line unchanged — pass (only Overview, Stack, Boundaries and Commands edited).
- `grep -n "## W1a decisions" docs/DECISIONS.md` — pass (one line).

### Phase 4: Project-wide validation

- Bicep CLI that ran: the standalone **Bicep CLI 0.43.8** (`C:\Users\astma\.azure\bin\bicep.exe`). `az bicep build --file infra/main.bicep --stdout` was attempted and **denied by this session's permission layer** (as in research), so the task's allowed fallback was used.
- `~/.azure/bin/bicep.exe build infra/main.bicep --stdout > /dev/null` — pass, exit 0, zero warnings.
- `~/.azure/bin/bicep.exe build-params infra/main.dev.bicepparam --stdout > /dev/null` — pass, exit 0.
- `node infra/verify.mjs` — pass (`verify: all checks ok`).
- `node infra/verify.mjs --self-test` — pass.
- `node scripts/check.mjs` — first run: fail at `contracts` (`openapi-typescript is not installed: run npm ci at the repository root`): the fresh worktree had no `node_modules`, independent of this slice (nothing under `packages/` changed). Ran `npm ci --offline --ignore-scripts --no-audit --no-fund` (local npm cache only, no network; lockfile unchanged), then rerun: **pass, `check: all 7 steps ok (--fast)`, exit 0**.
- `git diff --stat -- scripts/check.mjs package.json package-lock.json .github/workflows/ci.yml` — pass (no output; `ci.yml` does not exist and was not created).
- `grep -rnE "<full GUID>" .github/workflows/deploy.yml docs/DEPLOY.md infra/main.dev.bicepparam` — pass (no match).
- `git status --short` — only `docs/DECISIONS.md`, `infra/AGENTS.md` (modified), `.github/`, `docs/DEPLOY.md`, `infra/bicepconfig.json`, `infra/main.bicep`, `infra/main.dev.bicepparam`, `infra/verify.mjs` and `.rpi-tracking/` (new); no ARM JSON beside the source.
- LF line endings: no new file reports CRLF.

### Rework 2: validation

The CLI that ran was the standalone Bicep CLI 0.43.8 (`C:\Users\astma\.azure\bin\bicep.exe`), as in round 1.

- `node infra/verify.mjs`: pass. Build 0 diagnostics, build-params 0 diagnostics, secret-literal scan 0 findings, exit 0.
- `node infra/verify.mjs --self-test`: pass, 18 of 18 cases ok, exit 0. The new cases cover an unjustified warning, an allowed warning, an error line, reading the decommission date, good what-if and deploy inputs, an empty password, `latest`, `tag-not-set`, a tag with a space, an upper-case owner, `owner-not-set` and deploy with the placeholder date.
- Compiled JSON (`bicep build --stdout`): the `databases` resource depends on the server. `firewallRules` depends on the server and `databases/cotraining`. `configurations` depends on the server and `firewallRules/AllowAllAzureServices`. That is serial (F-M1), with no new linter warning.
- The guard steps were simulated locally with synthetic values, no cloud. With owner `Synthetic-Owner`, the shell line gives `CT_IMAGE=ghcr.io/synthetic-owner/cotraining-api`.
  - Good what-if inputs: exit 0.
  - `deploy` with `latest`, `PG_ADMIN_PASSWORD_SET=false` and the placeholder date: exit 1 with 3 problems.
  - Upper-case image left as it was: exit 1.
  - Nothing set: exit 1 with 4 problems.
- Warning negative control (F-m5) on the real template:
  - Planted `param plantedUnused string = 'x'` at the end of `infra/main.bicep`.
  - `verify.mjs` printed `UNJUSTIFIED-WARNING no-unused-params` on build and build-params and exited 1.
  - Restored from the scratchpad copy. sha256 before and after: `8bfc2102058569765a8e08b1f11d23b986ea5aa0f8d284dde9b9ba8902f8a1e8`. Verify then exited 0.
- Secret negative control, re-run because `verify.mjs` changed. The parameter file was planted with `param pgAdminPassword = 'Planted-not-a-real-1'`, a synthetic marker. `verify.mjs` flagged `SECRET-LITERAL infra/main.dev.bicepparam:15` and exited 1. The file was restored, with sha256 `a008e1fe�52e11eb` before and after. The file's two new comment lines were added after this control.
- `node scripts/check.mjs`: pass, `check: all 7 steps ok (--fast)`, exit 0.
- The GUID grep over `deploy.yml`, `DEPLOY.md` and `main.dev.bicepparam` found no match.
- `git status --short` shows only the slice's files and `.rpi-tracking/`. `scripts/check.mjs`, `package.json` and `.github/workflows/ci.yml` are untouched.

### Manual verification (pending human)

- Negative control planted, flagged and reverted — How to verify: read the Phase 2 outputs and the two equal hashes above — Status: **pending human verification**
- The template deploys as intended — How to verify: after the `docs/DEPLOY.md` hand steps, David runs `deploy` with `mode: what-if` against `rg-cotraining` and confirms the resource list and the three role definition ids — Status: **pending human verification** (SPEC AC-0.3)
- `deploy.yml` YAML shape and triggers — How to verify: read the file; once a remote exists GitHub shows only "Run workflow" for it — Status: **pending human verification**
- Every linter warning left in the build is justified — How to verify: the Phase 4 build shows zero warnings; W1a decision 12 records it — Status: **pending human verification**

## Rework 2

Work list: `.rpi-tracking/reviews/2026-12-21/wp0-infra-bicep-review.md`.

| Finding or defect | Files changed | Note |
|---|---|---|
| F-M1 (RT1, RT21) | `infra/main.bicep`, `docs/DECISIONS.md` | Chained with `dependsOn`: database, then firewall rule, then TLS configuration. Decision 15. |
| F-M2 (RT20) | `.github/workflows/deploy.yml`, `infra/verify.mjs`, `docs/DEPLOY.md`, `infra/main.dev.bicepparam` (comment), `docs/DECISIONS.md` | A step lower-cases the owner into `CT_IMAGE` through `GITHUB_ENV`. `--inputs` refuses a non-lower-case image. DEPLOY.md step 4 states the lower-case path. Decision 16. |
| F-m1 (RT2) | `.github/workflows/deploy.yml` | `PG_ADMIN_PASSWORD` moved from job env to step env on What-if and Deploy. The guard step gets only `secrets.PG_ADMIN_PASSWORD != ''`. |
| F-m2 (RT3, RT11, RT18, RT22) | `.github/workflows/deploy.yml`, `infra/verify.mjs`, `infra/main.dev.bicepparam` (comment) | `node infra/verify.mjs --inputs` runs before sign-in. It fails on an empty password and on the `owner-not-set` and `tag-not-set` fallbacks. Self-test cases were added. `@minLength` was not used (decision 17). |
| F-m3 (RT4) | `infra/verify.mjs` | `--inputs` refuses `latest` (any case) and any tag outside the plain tag grammar. Self-test cases were added. |
| F-m4 (RT5) | `infra/verify.mjs`, `docs/DEPLOY.md` | `--inputs` refuses `mode: deploy` while `decommissionDate` is `2099-01-01`. DEPLOY.md step 5 says so. |
| F-m5 (RT10) | `infra/verify.mjs`, `infra/AGENTS.md`, `docs/DECISIONS.md` | The build steps fail on any warning whose rule is not in `ALLOWED_WARNINGS` (empty). There are self-test cases, and the planted-warning control is above. Decision 18. |
| F-m6 (RT17) | `docs/DEPLOY.md` | The W2 secrets bullet now says no `env` entry uses `secretRef` yet, so containers receive none of them until W2 adds the mapping. |
| F-m7 (RT19) | `docs/DEPLOY.md` | New bullet: a first deploy with a non-empty `keyVaultSecretNames` may fail once on a reference, and a rerun succeeds. |

No path outside this work list was changed. No dirty path written by anyone else was touched.

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 1.1 | `[x]` | `infra/bicepconfig.json`; all rule names known |
| Step 1.2 | `[x]` | parameters, tags, suffix in `infra/main.bicep`; `apiMinReplicas` bounded 0..2 |
| Step 1.3 | `[x]` | Log Analytics, identity, storage, containers, queues, lifecycle |
| Step 1.4 | `[x]` | PostgreSQL, TLS config, database, firewall rule, Key Vault, `pg-admin-password` secret |
| Step 1.5 | `[x]` | three role assignments at storage and vault scope |
| Step 1.6 | `[x]` | `cae-cotraining` (symbol `containerEnv`), `ca-cotraining-api`; reference URL built from the vault name (BCP182 fix) |
| Step 1.7 | `[x]` | three jobs; `Microsoft.App/jobs@2025-01-01` has scale-rule `identity` |
| Step 1.8 | `[x]` | four non-secret outputs |
| Step 1.9 | `[x]` | `infra/main.dev.bicepparam`; fallback not needed |
| Step 2.1 | `[x]` | `infra/verify.mjs`; CLI order changed (see Deviations) |
| Step 2.2 | `[x]` | `--self-test`, five cases (one added, see Deviations) |
| Step 2.3 | `[x]` | negative control, hashes equal |
| Step 3.1 | `[x]` | `.github/workflows/deploy.yml` (adds an `az bicep install` step) |
| Step 3.2 | `[x]` | `docs/DEPLOY.md`; role ids referenced by name, not GUID |
| Step 3.3 | `[x]` | `infra/AGENTS.md` |
| Step 3.4 | `[x]` | `docs/DECISIONS.md` W1a heading, 14 entries, spec-inconsistency line |
| Step 4.1 | `[x]` | all commands pass (standalone Bicep CLI) |
| Step 4.2 | `[x]` | forbidden files untouched |
| Step 4.3 | `[x]` | BCP182 and stale API versions fixed inline |
| Step 4.4 | `[x]` | nothing beyond minor; no blocker |
| Rework 2 (added) | `[x]` | F-M1, F-M2, F-m1 to F-m7, see `## Rework 2` |

## Additional or Deviating Changes

- `verify.mjs` tries the standalone Bicep CLI first and `az bicep` last, not `az bicep` first.
  - Reason: this session's permission layer denies spawning `az`, and on Windows `az` is a `.cmd` that `spawnSync` cannot start without a shell (the script never uses one). The compiler is the same.
  - Trace: Step 2.1; W1a decision 11.
- `deploy.yml` runs `az bicep install` before `node infra/verify.mjs`.
  - Reason: the runner then has `~/.azure/bin/bicep`, which `verify.mjs` finds first.
  - Trace: Step 3.1.
- The secret-literal scan also flags a non-empty default inside `readEnvironmentVariable` for a secret parameter, with a fifth self-test case (and a case asserting the `@secure()` detection).
  - Reason: `readEnvironmentVariable('PG_ADMIN_PASSWORD', '<literal>')` would otherwise smuggle a literal past the scan.
  - Trace: Steps 2.1, 2.2.
- API versions differ from the plan's unspecified choice: Microsoft.App 2025-01-01, Storage 2025-01-01, PostgreSQL 2025-08-01, Key Vault 2025-05-01, Log Analytics 2025-02-01, identity 2024-11-30, role assignments 2022-04-01, as the linter accepted.
  - Trace: Step 4.3.
- The Key Vault reference URL is `https://<vault name><keyvaultDns>/secrets/<name>` instead of `vault.properties.vaultUri`.
  - Reason: BCP182, a for-body needs values known at deployment start.
  - Trace: Step 1.6.
- `docs/DEPLOY.md` adds a warning that `psql-cotraining` is a globally unique name.
  - Trace: Step 3.2.
- Rework 2: the deploy-input guard went into `verify.mjs` (`--inputs`) instead of an inline shell step, as the review allowed.
  - Reason: this way it has self-test cases. The review asked for that for F-m2, and a shell step cannot be tested offline.
  - Trace: F-m2, F-m3 and F-m4; W1a decision 17.
- `npm ci --offline --ignore-scripts` created the gitignored `node_modules/` in the worktree.
  - Reason: `check.mjs`'s `contracts` step needs it; a fresh worktree has none. No network call, no tracked file changed.
  - Trace: Step 4.1.

## Blockers

None.

## Release Summary

Eight files: six added (`infra/main.bicep`, `infra/main.dev.bicepparam`, `infra/bicepconfig.json`, `infra/verify.mjs`, `.github/workflows/deploy.yml`, `docs/DEPLOY.md`), two modified (`infra/AGENTS.md`, `docs/DECISIONS.md`). Nothing deploys by itself: `deploy.yml` is manual, defaults to what-if, and needs David's hand steps in `docs/DEPLOY.md` (resource group, OIDC app registration with Contributor plus Role Based Access Control Administrator, the `hosted` environment, four repository variables, the `PG_ADMIN_PASSWORD` secret, a public GHCR image, the decommission date). Before the first deploy David should decide purge protection (W1a decision 4; irreversible once deployed), confirm the B1ms price, and confirm the three role definition ids in the what-if output. `wp0-ci-secretscan` may wire `node infra/verify.mjs` into `check.mjs` and CI.

After rework round 2, the run itself catches three things before sign-in: an empty `PG_ADMIN_PASSWORD` secret, a `latest` or malformed tag, and the decommission placeholder in deploy mode. The image path is published and referenced in lower case. The PostgreSQL children deploy one after another. The W2 secrets reach no container until W2 maps them through `secretRef`, and the first deploy with vault references may need one rerun (DEPLOY.md).
