<!-- markdownlint-disable-file -->
<!-- skill: rpi-implement 1.0.4 | fc18a1a671ed | workflow: wf-wave run wf-wave-wp1-identity-hosting | agent: implement:wp1-identity-hosting -->
# Changes: wp1-identity-hosting (hosted API wiring: database URLs and role passwords from Key Vault, manual migration job, identity variables, dev sign-in off by default, secret script)

**Related plan:** `.rpi-tracking/plans/2026-12-26/wp1-identity-hosting-plan.md`
**Research:** `.rpi-tracking/research/2026-12-26/wp1-identity-hosting-research.md`
**Implementation date:** 2026-12-26
**Cadence:** run-to-handoff (unattended run in wf-wave; nobody to pause for)
**Repo:** cotraining, worktree `C:/dev/af-wt/wp1-identity-hosting`, branch `run/wp1-identity-hosting`, base e4b5a902. Commands from the repository's `CLAUDE.md`.

## Summary

The hosted Container Apps environment is now wired for the identity API, offline only. `infra/main.bicep` gives the api its database URL (`database-url-api`, as `ct_api`) and JWT signing key (`jwt-signing-key`) as Key Vault `secretRef`s, sets `COTRAINING_ENVIRONMENT` to `hosted`, and turns the other identity variables into parameters that default to empty (code default). The D8 dev sign-in is four parameters, off by default: with `devSignin` off, none of its variables is set. A new manually triggered job, `caj-cotraining-migrate`, runs `alembic upgrade head` as the PostgreSQL admin login (David's 2026-12-22 approval) with the admin URL and the five role passwords as `secretRef`s. `deploy.yml` gains `mode: migrate`, which starts the job and waits for it with a bounded poll. The worker image now carries `alembic.ini` and the revisions. `scripts/hosting-secrets.ps1` is David's idempotent script that generates the role passwords, the signing key and (optionally) the dev passphrase straight into the vault, composes the two URLs, and prints no value. `infra/verify.mjs` now also scans the template: no secret literal in an env entry, the required `secretRef` wiring, the dev sign-in defaults, and the migrate job. `docs/DEPLOY.md` holds David's ordered hand steps, and `docs/DECISIONS.md` has a W4 section. No `services/api` change was needed. No script, az, gh, deploy or remote was run.

## Changes

### Added

- `scripts/hosting-secrets.ps1`: David's script. It checks the subscription, finds the vault and server, probes access to the vault and prints (never runs) the Key Vault Secrets Officer grant when access is missing. It refuses unknown `-Overwrite` names and soft-deleted secrets, generates the six (or seven) secrets when absent or named, and recomposes the two database URLs, setting each only when it is absent or different. Every write goes through one temporary-file path and is read back with a case-sensitive comparison. It prints names and statuses only, then the next hand steps.
- `scripts/hosting-secrets.test.mjs`: structural test with 9 cases: one write path with `--file` and `-o none` and never `--value`; the temporary file removed in finally; no output line names a value variable, with an in-memory planted case that must fire; the guard, probe and existence checks come before the first write; the grant is printed only; the script's Key Vault names equal main.bicep's `kv*` names plus `dev-signin-passphrase`; no credential-URL shape; PowerShell parses the script (skipped when there is no pwsh).
- `scripts/deploy-workflow.test.mjs`: structural test of deploy.yml with 7 cases: the only trigger is workflow_dispatch; the modes are exactly what-if, deploy and migrate; image_tag is optional; the migrate step is gated, reads no secret, names the one job, polls a bounded number of times and summarises only the execution name and status; only What-if and Deploy hold the password; the outputs name the migrate job; no tabs.

### Modified

- `infra/verify.mjs`: new exports `scanTemplateEnv`, `missingSecretWiring`, `devSigninProblems` and `migrateJobProblems`, with `NAME_ONLY_PARAMS` (a lower-case Key Vault name rule for `devSigninPassphraseSecretName` and `jwtPreviousKeySecretName`). `checkDeployInputs` accepts `migrate`, which skips the image, tag, password and date rules. Four new lines in the main run (template env scan, secret wiring, dev sign-in, migrate job), 20 new self-test cases (38 in all) and an updated header comment.
- `infra/main.bicep`: eight `kv*` Key Vault name variables. Parameters `appleAudiences`, `googleAudiences`, `magicLinkBaseUrl`, `jwtIssuer`, `forwardedAllowIps` and `jwtPreviousKeySecretName` (empty defaults), and `devSignin` (`@allowed` off/on, default off), `devSigninEmails`, `devSigninAllowHosted` (`@allowed` no/yes, default no) and `devSigninPassphraseSecretName`. New `apiSecretNames`/`apiSecretRefs`, `migrateSecretNames`/`migrateSecretRefs` and `apiEnv`. The api uses `apiSecretRefs` and `apiEnv`. New resource `migrateJob` (`caj-cotraining-migrate`, Manual, 600 s, no retry, `command: ['alembic']`, `args: ['upgrade', 'head']`, six `secretRef` env entries, `dependsOn: [vaultSecretsRole]`). New `output migrateJobName`. Header comment and the `keyVaultSecretNames` description updated. Tick, moment and media are unchanged.
- `infra/main.dev.bicepparam`: the new parameters with empty or off values, a comment on how David turns the dev sign-in on, and the `keyVaultSecretNames` comment updated.
- `services/worker/Dockerfile`: `COPY services/api/alembic.ini ./alembic.ini` and `COPY services/api/alembic ./alembic` after the package copy, with a comment, and a header line naming the migrate invocation.
- `.github/workflows/deploy.yml`: `migrate` in the mode options; `image_tag` is now `required: false` with `default: ''`; a new step `Migrate (start the job and wait)` (gated on mode migrate, no secret, `az containerapp job start`, at most 72 polls of 10 s, exits 1 on anything but `Succeeded`, and the summary holds only the job, execution name and status); `migrateJobName` in the outputs query; the header comment rewritten.
- `docs/DEPLOY.md`: the section "The identity API's variables and the dev sign-in" is replaced by "Identity, database and migrations": five ordered hand steps (script, image, what-if then deploy, migrate, check), the three unverified facts, a parameters table and a simplified dev sign-in subsection (script `-DevPassphrase`, four parameters, deploy). The "W2 secrets" bullet is replaced, the "first deploy with vault references" bullet now names the script's secrets, step 6's resource list gains `caj-cotraining-migrate`, the outputs sentence gains `migrateJobName`, and the inputs paragraph covers mode migrate.
- `infra/AGENTS.md`: Stack covers the migrate job, the deploy modes and a Secrets row for the script. Boundaries says secrets reach containers only as `secretRef`s, `verify.mjs` checks this, and the dev sign-in is off. Commands describes the new verify checks and `--inputs` for migrate.
- `docs/DECISIONS.md`: new section `## W4 decisions (slice wp1-identity-hosting, 2026-12-26)` with 12 numbered decisions, placed directly before `## David's decisions`.

### Removed

- None.

## Validation

### Phase 0: Install and characterise

- `uv sync --project services/api`: pass (45 packages resolved). `npm ci`: pass.
- `node infra/verify.mjs --self-test`: pass, 18 cases (baseline).
- `node infra/verify.mjs`: pass (build and build-params with 0 diagnostics, secret-literal scan with 0 findings; baseline).
- `node scripts/check.mjs --fast`: pass, all 18 steps ok (baseline on the untouched tree).

### Phase 1: verify.mjs guards first

- `node infra/verify.mjs --self-test`: pass, 38 cases ok, 0 FAIL.
- `node infra/verify.mjs` on the unchanged template (Step 1.2, expected red): exit 1, with `WIRING missing secretRef` for all seven required names, `DEV-SIGNIN` for both template defaults, and `MIGRATE-JOB` for all three problems. This shows each new check fires before the template satisfies it.

### Phase 2: Template and parameter file

- `node infra/verify.mjs`: pass. Bicep CLI 0.43.8, build main.bicep ok (0 diagnostic lines), build-params ok (0), secret-literal scan 0, template env scan 0, secret wiring 0 missing, dev sign-in 0, migrate job 0.
- Extra check (scratch copy outside the repository, not committed): a parameter file with the dev sign-in on, a synthetic `@example.test` address, a passphrase vault name and a synthetic Google audience compiles with `build-params` (exit 0). The compiled ARM shows `apiSecretNames` as the expected `union(...)`, and the migrate job is present.

### Phase 3: Image carries alembic

- `docker build -f services/worker/Dockerfile -t cotraining:dev .`: pass.
- `docker run --rm --entrypoint alembic cotraining:dev --help`: exit 0. `... alembic heads` prints `0002 (head)`, so alembic finds `/app/alembic.ini` and both revisions.

### Phase 4: deploy.yml mode migrate

- `node --test scripts/deploy-workflow.test.mjs`: pass, 7 of 7.
- `CT_MODE=migrate CT_IMAGE= CT_IMAGE_TAG= PG_ADMIN_PASSWORD_SET=false node infra/verify.mjs --inputs`: exit 0. The same inputs with `CT_MODE=deploy` fail with 3 problems, so the what-if and deploy rules are unchanged.

### Phase 5: The secret script and its tests

- `node --test scripts/hosting-secrets.test.mjs`: pass, 9 of 9, including the pwsh parse case (pwsh 7.7.1 on PATH, not skipped).
- Negative control for the parse case: a scratch file with a syntax error makes the same `ParseFile` command exit 1 with the parser's messages.

### Phase 6: Docs and decisions

- `node scripts/secret-scan.mjs`: pass, 0 findings over 403 tracked files. The staged run below covers the new files.

### Phase 7: Project-wide validation

- `node scripts/check.mjs --full` with the slice's 11 source and doc files staged: **pass**, all 20 steps ok (postgres up, secret scan, scripts test, infra verify self-test, infra verify, uv sync, ruff check, ruff format, mypy, pytest, scan, contracts, mobile lint, mobile typecheck, mobile test, web lint, web typecheck, web test, web build, and the compose smoke with `GET /health` returning 200, built from the image with the new COPY lines).
- Negative control (Step 7.2): in `infra/main.bicep`, the `COTRAINING_JWT_SIGNING_KEY` entry's `secretRef` was replaced by the planted literal value of the self-test shape. `node infra/verify.mjs` then exits 1 with `SECRET-LITERAL infra/main.bicep:457 COTRAINING_JWT_SIGNING_KEY (secret env without secretRef)`, `... (secret-shaped literal)` and `WIRING missing secretRef for COTRAINING_JWT_SIGNING_KEY`. It was restored with `git -C <worktree> checkout -- infra/main.bicep`, which restores the staged version. `git diff --stat infra/main.bicep` is then empty, `Planted` appears 0 times in the file, `secretRef: kvJwtSigningKey` is back at line 458, and `node infra/verify.mjs` exits 0. The planted text was never staged.
- Step 7.3: the minor fixes made inline were a line-continuation backslash lost while writing deploy.yml (restored), and one script line whose condition named a value variable on an output line (split into its own line).
- Step 7.4: nothing went beyond minor.

### Manual verification (pending human)

- The script creates the secrets and is idempotent. How to verify: David runs `pwsh -File scripts/hosting-secrets.ps1` twice. The first run reports `created`, the second `unchanged`, and no value appears in the terminal. Status: **pending human verification**
- The deploy adds the job and the api references. How to verify: David's `mode: what-if` lists `caj-cotraining-migrate` and the api's new secrets, and `mode: deploy` succeeds, possibly on a second run because of the known propagation delay of a first reference. Status: **pending human verification**
- The migration runs before traffic. How to verify: David's `mode: migrate` run summary reads `Succeeded`. This proves unverified facts (a) and (b). Status: **pending human verification**
- The API reaches the database with the key. How to verify: `GET /v1/me` without a token answers 401, not 503. With the dev sign-in on, `POST /v1/auth/dev` with a synthetic `@example.test` address answers a token pair. This proves fact (c). Status: **pending human verification**

## Plan step status

The plan is read-only after its gate: every step's mark lives here, never in the plan file.

| Step | Status | Note |
|---|---|---|
| Step 0.1 | `[x]` | uv sync and npm ci exit 0 |
| Step 0.2 | `[x]` | baseline green: self-test 18, verify ok, check --fast 18 of 18 |
| Step 1.1 | `[x]` | `scanTemplateEnv` in infra/verify.mjs; the planted signing-key case expects 2 findings (see Deviations) |
| Step 1.2 | `[x]` | `missingSecretWiring`; red on the old template with 7 names |
| Step 1.3 | `[x]` | `devSigninProblems` |
| Step 1.4 | `[x]` | `NAME_ONLY_PARAMS` rule in `scanParams` |
| Step 1.5 | `[x]` | `migrateJobProblems`; `checkDeployInputs` accepts migrate |
| Step 1.6 | `[x]` | 20 new self-test cases; header comment |
| Step 2.1 | `[x]` | `kv*` name variables (naming deviates, see Deviations) |
| Step 2.2 | `[x]` | ten parameters |
| Step 2.3 | `[x]` | `apiSecretNames`, `apiSecretRefs`, `apiEnv`; the api uses them |
| Step 2.4 | `[x]` | `migrateJob` resource, `output migrateJobName` |
| Step 2.5 | `[x]` | header comment, `keyVaultSecretNames` description |
| Step 2.6 | `[x]` | infra/main.dev.bicepparam |
| Step 3.1 | `[x]` | services/worker/Dockerfile COPY lines; the image runs `alembic heads` |
| Step 4.1 | `[x]` | deploy.yml mode, image_tag, header |
| Step 4.2 | `[x]` | Migrate step |
| Step 4.3 | `[x]` | `migrateJobName` output |
| Step 5.1 | `[x]` | scripts/hosting-secrets.ps1 |
| Step 5.2 | `[x]` | scripts/hosting-secrets.test.mjs |
| Step 5.3 | `[x]` | scripts/deploy-workflow.test.mjs |
| Step 6.1 | `[x]` | docs/DEPLOY.md new section |
| Step 6.2 | `[x]` | docs/DEPLOY.md bullets and step 6 list |
| Step 6.3 | `[x]` | infra/AGENTS.md |
| Step 6.4 | `[x]` | docs/DECISIONS.md W4 section (12 decisions) |
| Step 7.1 | `[x]` | check --full 20 of 20 with the slice's source and doc files staged; plan and research left unstaged (see Blockers) |
| Step 7.2 | `[x]` | negative control fired; restored with git checkout and re-verified |
| Step 7.3 | `[x]` | two minor inline fixes |
| Step 7.4 | `[x]` | nothing beyond minor |

## Additional or Deviating Changes

- **Key Vault name variables are called `kvDbUrlApi`, `kvDbUrlAdmin`, `kvJwtSigningKey` and `kvRoleOwner|Api|Jobs|Erasure|Readonly`, five scalars instead of one `{ env, secret }` array.** The plan's names would end in `Secret` or contain `Password` and be assigned a quoted literal of 8 or more characters. The repository's `generic-assignment` secret-scan rule flags that shape, which is also why the plan and research files fail the scan (see Blockers). The migrate job's five role entries are written out instead of built by a loop, so the `missingSecretWiring` text check can see each `name:` line followed by `secretRef:`. Trace: Steps 2.1 and 2.4.
- **The self-test case "planted literal on COTRAINING_JWT_SIGNING_KEY" expects 2 findings, not 1.** Both reasons fire on that line (secret env without secretRef, and a secret-shaped literal), which is the intended behaviour. Trace: Steps 1.1 and 1.6.
- **`COTRAINING_DEV_SIGNIN_PASSPHRASE` is emitted only when `devSignin` is on and `devSigninPassphraseSecretName` is non-empty.** This matches the condition that adds the secret reference, so an incomplete "on" cannot point a `secretRef` at a reference that does not exist (verify.mjs refuses that parameter file anyway). Trace: Step 2.3.
- **Extra self-test cases:** short plain env value (0), database URL wired only once (1), dev sign-in on without allow-hosted (1), a Schedule-triggered migrate job (1), no migrate job (3). Trace: Step 1.6.
- **The script also prints the grant hint when a write fails, not only when the list probe fails.** A read-only vault role can list secrets but not write them. Trace: Step 5.1.
- **The check step in DEPLOY.md adds `GET /v1/me` answering 401 as a lighter first sign.** It shows the URL and key reach the api, not that the database answers. The dev sign-in call remains the real check, as the task asks. Trace: Step 6.1.
- **DECISIONS gains a twelfth item**, saying verify.mjs reads the template because the parameter-file scan missed the task's negative control. Trace: Step 6.4.
- **DEPLOY.md, out-of-band small edits:** the inputs paragraph says mode migrate checks only the mode, and the outputs sentence names `migrateJobName`. The Dockerfile's header comment gains the migrate invocation. Trace: Steps 6.1, 6.2 and 3.1.
- **Docker Desktop was not running, so I started it locally** to run the image steps and the compose smoke. No cloud contact. Starting it also restarted three unrelated compose projects on David's machine that have restart policies (`akada-local-environment`, `hum-hollow`, `lampeshop-datafundament`). This run did not stop them. Trace: Steps 3.1 and 7.1.
- **The Agent tool is not available in this role**, so all work ran in this agent's own context, which the plan expected anyway.

## Blockers

No blocker for this phase. There is one landing issue for the main session:

- **The plan and research artefacts fail the repository's secret scan when staged or committed.** All the findings are false positives. Plan lines 126, 141 and 221 trip `generic-assignment`: they are Key Vault names, not secrets, assigned to identifiers that contain `Secret`. Research line 88 trips `url-credentials` with a PowerShell URL template that has no credential in it. With them staged, `node scripts/check.mjs --full` fails at the secret scan (12 findings, 6 lines counted twice for tree and staged). I may not edit those files (forbidden paths), so Step 7.1 ran with the slice's 11 source and doc files staged and the two tracking files left unstaged. Options: (a) commit the slice without these two tracking files, or keep them out of the cotraining tree; (b) add narrow `value` allowlist entries with reasons in `scripts/secret-scan.mjs`, as W2 decision 15 did for its tracking logs; this is outside this slice's file ownership and needs a decision. Recommended: (a) for this land; (b) only if David wants tracking files in the cotraining history. This changes log avoids both shapes and passes the scan when staged.

## Release Summary

Fourteen files: 11 source and doc files (8 modified, 3 added) plus the changes log. Nothing was deployed. Before the API answers, David's order is: run `scripts/hosting-secrets.ps1`, run **image** for a commit with this slice, run **deploy** what-if and then deploy (the first deploy may fail once on a new reference; run it again), run **deploy** `mode: migrate` until it reads `Succeeded`, then check (`/v1/me` answers 401; with the dev sign-in on, `POST /v1/auth/dev` with a synthetic address returns a token pair). Operator notes:

- The role passwords bind on the first migration, so do not use `-Overwrite db-password-ct-*` afterwards.
- The migrate job holds the admin password, a test-environment choice to tighten before real users.
- `COTRAINING_FORWARDED_ALLOW_IPS` stays empty until the ingress address is known.
- Three Azure and asyncpg facts are unverified until David's first run (DECISIONS W4 decision 10).
- `services/api/AGENTS.md`'s sentence on mapping the dev sign-in `secretRef` by hand is now superseded by DEPLOY.md. That file is outside this slice's ownership, so the next identity slice should update it.
