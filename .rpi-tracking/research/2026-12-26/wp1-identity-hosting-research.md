<!-- markdownlint-disable-file -->
<!-- skill: rpi-research 1.1.0 | e8878b30dd5a | workflow: wf-wave run wf-wave-wp1-identity-hosting | agent: research:wp1-identity-hosting -->
# Research: wp1-identity-hosting (hosted API wiring: database credentials, migration job, identity variables, dev sign-in switch, secret script)

**Commit:** e4b5a902b15abd154bab9cff47c7d17daf2fd563
**Branch:** run/wp1-identity-hosting
**Repo:** cotraining (worktree C:/dev/af-wt/wp1-identity-hosting of C:/dev/cotraining)
**Date:** 2026-12-26

The hosted API (Azure Container Apps, live since 2026-12-21) holds no database credential, runs no migration and carries none of the identity variables, so every identity route answers 503. This research maps what the template, the services and the scripts do today, and selects how to wire (1) the database connection, (2) a manually triggered migration job and its deploy.yml mode, (3) the identity variables, (4) the dev sign-in switch, and (5) a PowerShell script that David runs to create the secrets. No code was written, no cloud call made, no az or gh command run. Build and test commands come from `CLAUDE.md` (this repository has one). `.agentfabrikken`-style tracking dir is `.rpi-tracking/` in the worktree.

## Scope and Success Criteria

- Scope in: `infra/` (main.bicep, main.dev.bicepparam, verify.mjs, infra/AGENTS.md), `.github/workflows/deploy.yml`, one new PowerShell script under `scripts/` (plus a test if cheap), `docs/DEPLOY.md`, `services/worker/Dockerfile` (COPY lines for alembic), a new `W4 decisions (slice wp1-identity-hosting, 2026-12-26)` section in `docs/DECISIONS.md`. Out: `services/api/cotraining/domain/`, `apps/`, any cloud action, any value of a secret in any file, the pact routes themselves (only left wire-able), jobs' use of the database (the three jobs are idle heartbeat loops).
- Assumptions:
  - The earlier 2026-12-22 plan approval (two extra points: Dockerfile COPY lines; migration job signs in as the PostgreSQL admin login, a test-environment choice to tighten before real users) holds. No copy of that plan exists in any worktree or in this repository (glob for `wp1-identity-hosting*` under C:/dev/cotraining and C:/dev/af-wt found nothing), so the task text is the only record of it.
  - The vault and `pg-admin-password` already exist (first deploy 2026-12-21, `docs/DEPLOY.md` step 5), so the script can read the admin password from Key Vault.
  - David holds a role on the vault that lets him write secrets (the vault uses RBAC, `infra/main.bicep:272`); the script checks for this and, if missing, says so rather than assigning (see Open Decisions).
  - Bicep CLI 0.43.8 is at `~/.azure/bin/bicep` (it answers `--version`), so `node infra/verify.mjs` can run here.
- Success criteria for this research:
  - The planner can start without re-investigating secret names, env names, the database URL form, the migration invocation, or the verify.mjs extension.
  - The selected approach is supported by cited evidence; items nobody can verify offline are marked as unverified.

### Start Gates

- Already shipped: NO - `scripts/already-shipped.mjs` run from the platform with `--repo C:/dev/af-wt/wp1-identity-hosting`, terms `identity-hosting`, `migrate`, `caj-cotraining-migrate`, `database-url`: exit 1 with 73 hits, all dispositioned. The 10 pickaxe and the head-file/worktree-file hits for `migrate` are the generic word in wp2-event-store-roles (the alembic revisions, W2 decision 12 says "No hosted migration step yet") and wp1-identity-api tracking files: related, not the same change. The `identity-hosting` hits are research files of sibling W4 slices (`wp2-pact-api`, `wp1-mobile-signin-profile`, `wp1-identity-api-r3`) that mention this slice by name: unrelated to its content. The only branch and worktree for the slice are this one (`git worktree list`: `run/wp1-identity-hosting` at e4b5a90, the same commit as the identity round-3 base; no commit of its own). `caj-cotraining-migrate` and `database-url` have no hit in the tree: no migration job or URL secret exists. LEDGER.md:26 lists this slice as W4 `running`, which is this run.
- Task kind: change - STAGE-INPUT `taskKind` is not given; the task adds wiring to an existing feature (the hosted template, deploy workflow and DEPLOY.md exist), so `change`.
- Premise: CONFIRMED - each claim the task rests on, at commit e4b5a90:
  - The hosted API has no database credentials: the api container's `env` is `sharedEnv` only (`infra/main.bicep:406`), whose four entries are `AZURE_CLIENT_ID`, `CT_STORAGE_ACCOUNT`, `CT_PG_HOST`, `CT_KEY_VAULT_URI`, all values and none a secret (`infra/main.bicep:329-346`). The app reads `COTRAINING_DATABASE_URL`, not `CT_PG_HOST` (`services/api/cotraining/adapters/db/config.py:11,16-20`; `grep CT_PG_HOST` finds no reader in `services/api/cotraining`).
  - No migration step: `deploy.yml:16` says "Migrations before traffic arrive with W2 ...; W1a deploys infrastructure only", the workflow has only What-if and Deploy steps (`deploy.yml:76-96`), and `main.bicep` has no job but tick, moment and media (`infra/main.bicep:430,468,524`). W2 decision 12 (`docs/DECISIONS.md:168`) says alembic is not copied into the image: the Dockerfile copies only `services/api/cotraining` (`services/worker/Dockerfile:25-26`), so `alembic.ini` and `alembic/` are not in the image.
  - None of the identity variables is set: `docs/DEPLOY.md:27` says "`infra/main.bicep` sets none of them today"; `docs/DEPLOY.md:48` says no `env` entry uses `secretRef`; `main.dev.bicepparam:23` has `keyVaultSecretNames = []`.
  - Every identity route answers 503: `LazyContainer` turns a missing `COTRAINING_DATABASE_URL` or `COTRAINING_JWT_SIGNING_KEY` into 503 (`services/api/cotraining/composition.py:6,57`, `services/api/AGENTS.md:26`).
  - The vault references path exists and is unused: `vaultSecretRefs` builds `{name, keyVaultUrl, identity}` per name in `keyVaultSecretNames` (`infra/main.bicep:349-355`), declared on the app and all three jobs (`:394,:446,:500,:556`).

## Research Questions

1. Which variables does each service read, and which of them are secrets? (answered: Evidence, "Variables")
2. How can a database connection reach the API through `secretRef` when the service reads a single URL variable, not parts? (answered: composed URL secrets; "Database connection")
3. How does the migration run in the image, with which login, and how do the role passwords reach it? (answered: "Migration job")
4. What does `deploy.yml` need to start the job and wait, and what must `infra/verify.mjs` check? (answered)
5. How do the dev sign-in guards map to parameters that default off? (answered)
6. What must the script do to be idempotent, silent and ordered correctly against the first deploy? (answered)
7. Which risks does the existing secret scan put on the new script and docs? (answered: `url-credentials` rule)

## Selected Approach

**Composed connection-URL secrets in Key Vault, a manual Container Apps migration job, parameters for the non-secret variables, and one idempotent PowerShell script that creates the secrets.** No change to `services/api`.

**Rationale:** The API takes one URL variable (`config.py:11,16-20`) and Container Apps cannot concatenate a secret into an env value, so the URL itself is the secret: the script composes it from the generated role password and the server host and stores it as a Key Vault secret; bicep maps it with `secretRef` (the mechanism already built at `main.bicep:349-355`). This needs no API change and keeps passwords out of every file. The migration reads one password per role from `COTRAINING_DB_PASSWORD_<ROLE>` (`alembic/versions/0001_domain_events.py:92-101`, `roles.py:29-34`) and creates the roles and sets their passwords itself (`0001:96-140`), so "setting the DB role passwords to match" happens when the job runs, with no database access from the script. The job signs in as the admin login because the owner role cannot create roles (`roles.py:19-21`, `services/api/AGENTS.md:50`), as the earlier approval allowed.

**Pattern reference:** the secret-ref mechanism and job shape at `infra/main.bicep:349-355` and `:430-466` (tick job: Schedule trigger, `replicaTimeout`, `replicaRetryLimit`, `secrets`, `env`); the script shape at `scripts/hosting-setup.ps1` (`Step`, `Invoke-AzCli`, crypto RNG generation at `:134-139`, idempotence by "exists, leave it" at `:130-145`); the verify.mjs scan and self-test pattern at `infra/verify.mjs:83-100,139-193`.

**Implementation impact (preview, not a plan):**

- `infra/main.bicep`
  - New secret-name vars (fixed, not parameters): API `database-url-api`, `jwt-signing-key`; migration job `database-url-admin`, `db-password-ct-owner`, `-ct-api`, `-ct-jobs`, `-ct-erasure`, `-ct-readonly`. (Key Vault names allow letters, digits and hyphens only, so no underscores: this is why the names differ from the env names.)
  - The api's `secrets` becomes API names + optional names + `keyVaultSecretNames` (kept as the "extra" hook); `env` becomes `concat(sharedEnv, [secretRef entries], [value entries])`. Tick, moment and media keep `keyVaultSecretNames` only: they use no database today (`services/api/cotraining/jobs/heartbeat.py` only; `services/api/AGENTS.md:5` "jobs are still idle heartbeat loops"), so least privilege gives them none.
  - Non-secret params with safe defaults: `identityEnvironment` is not needed (set `COTRAINING_ENVIRONMENT=hosted` as a literal); `appleAudiences` (default empty, which leaves the code default `dk.dsgit.cotraining`, `auth/config.py:35,92-93`), `googleAudiences` (default empty: Google answers 503, `config.py:96-98`), `magicLinkBaseUrl` (empty: code default), `jwtIssuer` (empty: code default), `forwardedAllowIps` (empty: loopback only, `entrypoints.py:31-34`); each emitted only when non-empty.
  - Dev sign-in params: `devSignin` string `@allowed(['off','on'])` default `'off'`; `devSigninEmails` default `''`; `devSigninAllowHosted` `@allowed(['no','yes'])` default `'no'`; `devSigninPassphraseSecretName` default `''` (when non-empty: adds the secret ref and env `COTRAINING_DEV_SIGNIN_PASSPHRASE` via `secretRef`). When `devSignin` is `off` none of the four env entries is emitted, so the route answers 404 (`services/api/AGENTS.md:69`).
  - Optional previous signing key: `jwtPreviousKeySecretName` default `''` (`COTRAINING_JWT_SIGNING_KEY_PREVIOUS`, `AGENTS.md:57`).
  - New `Microsoft.App/jobs` `caj-cotraining-migrate`, `triggerType: 'Manual'` with `manualTriggerConfig` (`parallelism: 1`, `replicaCompletionCount: 1`), `replicaRetryLimit: 0`, a `replicaTimeout` of a few minutes, `command: ['alembic']` and `args: ['upgrade', 'head']`, its own six secrets as vault references, and `dependsOn: [vaultSecretsRole]`.
  - `output migrateJobName`.
- `services/worker/Dockerfile`: after `COPY services/api/cotraining ./cotraining` (`:26`) add `COPY services/api/alembic.ini ./alembic.ini` and `COPY services/api/alembic ./alembic`. `WORKDIR /app` (`:19`) makes `alembic.ini`'s `script_location = %(here)s/alembic` resolve to `/app/alembic` (`alembic.ini:7-9`); `alembic` is a runtime dependency (`pyproject.toml:11`, installed with `uv sync --frozen --no-dev`) and `PATH` has `/app/.venv/bin` (`Dockerfile:34`). `docker build` after the change must still pass in the compose smoke (`check.mjs --full`).
- `infra/main.dev.bicepparam`: the new non-secret params (dev sign-in all off). It must stay free of literals for secret-named params (`verify.mjs:32,93-97`): a parameter named `devSigninPassphraseSecretName` matches `SECRET_NAME` (`pass`, `secret`), so the scan would demand `''` or an env/KV form for it. Plan decision: either add it to `NOT_SECRET_NAMES` (as `keyVaultSecretNames` is, `verify.mjs:33`) with a self-test, or name it `devSigninKvName`. The first keeps names honest; the plan must choose.
- `.github/workflows/deploy.yml`: new `mode` option `migrate` (choice list at `:21-28`). In that mode: the input check runs without the password or tag rules; sign in; `az containerapp job start`, then poll the execution until `Succeeded` or a terminal failure, with a timeout; the step prints the execution name and status, never an env or secret. `image_tag` becomes `required: false` with the tag rule enforced by `verify.mjs --inputs` for what-if and deploy only.
- `infra/verify.mjs`: new checks (below, "verify.mjs extension").
- `scripts/hosting-secrets.ps1` (new; `scripts/` also holds `hosting-setup.ps1`) and, if cheap, a Node test beside the existing `scripts/*.test.mjs` pattern (`check.mjs` runs every `scripts/*.test.mjs`, `scripts/check.mjs:27-31`) that asserts structural properties of the script text (no `Write-Host` of a secret variable, `--only-show-errors`, `--if-not-exists`-style guard, no literal).
- `docs/DEPLOY.md`: rewrite "The identity API's variables and the dev sign-in" and replace the "W2 secrets" bullet (`:48`); add David's ordered hand steps (below). `infra/AGENTS.md` (Stack, Boundaries, Commands) updated to name the job and the new checks. `docs/DECISIONS.md` W4 section. `services/api/AGENTS.md:44-50` mentions the hosted migration path; one line to add.

## Evidence

### Codebase

- `infra/main.bicep:262-286` — Key Vault `kv-cotraining-<8>`: RBAC authorisation, soft delete 7 days, purge protection, public network enabled; `pg-admin-password` secret written from the `@secure()` parameter. Vault name is `kv-cotraining-${take(uniqueString(resourceGroup().id), 8)}` (`:48`); the script finds it with the deployment output `keyVaultName` (`:585`) or by listing the resource group.
- `infra/main.bicep:312-320,349-362` — `id-cotraining` holds Key Vault Secrets User; `vaultSecretRefs` entries use `keyVaultUrl` and `identity: identity.id`. A secret named in the array but absent from the vault fails the revision, and the template only waits for the role assignment's existence (`docs/DEPLOY.md:49`: "may therefore fail once on a secret reference; run it again").
- `infra/main.bicep:379-428` — api app: external ingress on 8000, `args: ['api']`, `minReplicas` param default 0 (`:37`), `dependsOn: [vaultSecretsRole]`.
- `infra/main.bicep:197-223,339-341` — PostgreSQL `psql-cotraining`, admin login param `pgAdminLogin` default `ctadmin` (`:22`), database `cotraining` (`:227-234`), FQDN available as `postgres.properties.fullyQualifiedDomainName`; `require_secure_transport = ON` (`:249-259`), so the URL needs TLS.
- `services/api/cotraining/adapters/db/config.py:11-20` — one variable, `COTRAINING_DATABASE_URL`, `postgresql+asyncpg://...`. `alembic/env.py:30-33` reads the same through `database_url()`. `engine.py:12-19` passes the URL to `create_async_engine` with no `connect_args`.
- `.venv` SQLAlchemy asyncpg dialect `create_connect_args` (C:/dev/cotraining/services/api/.venv, `sqlalchemy/dialects/postgresql/asyncpg.py:1231-1235`) — `opts.update(url.query)`: a `?ssl=require` query argument is handed to `asyncpg.connect` unchanged. That asyncpg accepts the string `require` for `ssl` is from my knowledge of asyncpg, not verified here (no network use allowed); the plan must keep a fallback note and David's first `/v1/auth/dev` call is the proof.
- `services/api/alembic/versions/0001_domain_events.py:92-140` — `_role_passwords` reads the five variables and stops before any DDL if one is missing; roles are created idempotently; password set through a transaction-local setting so no statement carries it. `roles.py:19-34` — `COTRAINING_DB_PASSWORD_CT_OWNER|CT_API|CT_JOBS|CT_ERASURE|CT_READONLY` (`password_env`), and `ct_owner` "cannot create roles, so an admin login runs migrations". `docs/DECISIONS.md:168` (W2 decision 6): an Azure Flexible Server admin has `CREATEROLE` only; the revision alters only attributes a role holds. Consequence: passwords are bound when revision 0001 first runs; rerunning `upgrade head` at head does not rotate them. A rotation therefore needs a plan of its own (parked below), and the script's "never overwrite unless asked" rule must warn that an overwrite after the migration breaks the API's login until the roles are re-set.
- `services/api/cotraining/adapters/auth/config.py:12-22,59-110` — variables and defaults: signing key required with at least 32 bytes (`settings.py:123`), issuer default `cotraining-api`, Apple audience default the bundle id, Google none, magic-link base URL default, environment `local` only when equal to `local`, dev sign-in flag, passphrase (24 characters minimum, `settings.py:124`), emails, allow-hosted. `services/api/AGENTS.md:52-67` lists the same table with secrets marked.
- `services/api/AGENTS.md:69-71` — D8 guards: route answers 404 unless `COTRAINING_DEV_SIGNIN=on`, passphrase set, emails non-empty and all `@example.test`, and `COTRAINING_ENVIRONMENT=local` or `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED=yes`; "Do not loosen a guard"; enabling is David's act. Templates carrying `on` in a committed parameter file are therefore not enabling anything until David edits and deploys it; the default file keeps `off`.
- `services/api/cotraining/entrypoints.py:22-34,40-44` — `COTRAINING_FORWARDED_ALLOW_IPS` read at start; unset means loopback only. The ingress hop's address is not knowable from the template (no VNet), so no safe default other than empty exists (Open Decisions).
- `services/worker/Dockerfile:19-34` — `WORKDIR /app`, `COPY services/api/cotraining ./cotraining`, user `app` (uid 10001), `ENTRYPOINT ["python","-m","cotraining.entrypoints"]`. A Container Apps job's `command` replaces the image ENTRYPOINT, so `command: ['alembic']` runs the alembic binary on `PATH`. That `command` overrides ENTRYPOINT in Container Apps is from my knowledge (no external check made; see External).
- `.github/workflows/deploy.yml:17-111` — `workflow_dispatch` with `mode` and `image_tag` (required); steps: lower-case image path, `verify.mjs --inputs`, `az bicep install`, offline verify, OIDC sign-in, What-if, Deploy (`--name cotraining-${run_number}`), outputs summary. Password reaches only What-if and Deploy (`:79,89`).
- `infra/verify.mjs:32-52,83-100,122-137,139-193,244-283` — the secret-literal scan covers the parameter file only; it does not read `main.bicep` env entries. So the task's negative control (a literal secret-looking value in a bicep env entry) fails nothing today: a new check is required, not optional. `ALLOWED_WARNINGS` is empty (`:45`): the new template must build with zero linter diagnostics.
- `scripts/hosting-setup.ps1:134-145` — generation by `RandomNumberGenerator`, alphanumeric (upper, lower, digit guaranteed) and idempotent by existence check; value never printed. `:31` `Invoke-AzCli` wrapper throws on non-zero. `:37-38` stops unless the subscription is AgentFabrikken-Central.
- `scripts/secret-scan.mjs:28-31` — rule `url-credentials` matches `scheme://user:pass@` where user and pass are runs of non-space characters. A PowerShell line such as `"postgresql+asyncpg://${role}:${pw}@${host}"` would match it. The new script and docs must build the URL by concatenation across quote boundaries (`'postgresql+asyncpg://' + $role + ':' + $pw + '@' + $host`) and never write a full example URL with a password placeholder in tracked text; the plan should include the scan in its verification.
- `scripts/check.mjs:27-31,91-92` — `scripts/*.test.mjs` are picked up automatically; `infra verify self-test` and `infra verify` are steps of both `--fast` and `--full`.
- `docs/DEPLOY.md:25-41,48` — the existing hand steps this slice replaces; `docs/DEPLOY.md:9` says `hosting-setup.ps1` prints steps 4 to 6.
- `delivery/cotraining/build/WAVE-PLAN.md` change 9 (platform) — scope of this slice: DB credentials from Key Vault, a manually triggered migration job before traffic, identity variables and signing key from Key Vault, dev sign-in off by default, scripts David runs; "nothing deploys without David"; rebase on main once identity lands.

### External

- None consulted. No web fetch or cloud call was made (task bounds). Three facts below are from knowledge and unverified today: (a) `command`/`args` on a Container Apps job container override the image ENTRYPOINT and CMD; (b) `az containerapp job start` and `az containerapp job execution show|list` exist in the `containerapp` CLI extension and an execution's `properties.status` ends in `Succeeded`, `Failed` or `Stopped`; (c) asyncpg accepts `ssl=require` as a string. Each is cheap for David to confirm on the first run; the plan should state them as assumptions in `docs/DEPLOY.md` and in the DECISIONS section, and the deploy.yml wait step should treat any status other than `Succeeded` as failure and print the execution name so David can read the logs in the portal.

### Conventions Observed

- Secrets only as Key Vault references; no literal in any file — `infra/AGENTS.md` Boundaries; `main.bicep:5-6`; `CLAUDE.md` Rules.
- Names in vault use hyphens; env names are the service's own — new, forced by Key Vault naming.
- Hand steps are David's, scripted where possible, idempotent, nothing printed that is a secret — `scripts/hosting-setup.ps1:1-12,130-145`.
- Every guard has a self-test on in-memory text — `infra/verify.mjs:139-193`.
- Decisions go in `docs/DECISIONS.md` in a numbered section headed by wave and slice, with a date — `docs/DECISIONS.md:54,157,258`.
- Line endings are LF; a script comparing text folds `\r\n` — `CLAUDE.md` Rules; `verify.mjs:66,85`.

### verify.mjs extension (what is cheap)

All on text of `main.bicep` and the parameter file, in the style of `scanParams`, each with a self-test case:

1. Env-literal scan: for each `name: '<X>'` entry in an `env`/`sharedEnv` array whose name matches the secret-name pattern (`pass`, `secret`, `key`, `token`, `connection`, plus `URL` for `DATABASE_URL`, with `CT_KEY_VAULT_URI` and other non-literal values passing), the next property must be `secretRef:` or a non-quoted expression; a quoted literal value fails. This is the negative control's detector.
2. Required wiring: the api env has `secretRef` for `COTRAINING_DATABASE_URL` and `COTRAINING_JWT_SIGNING_KEY`; every `secretRef: '<name>'` or secretRef variable names a secret in a declared list.
3. Dev sign-in defaults: in `main.bicep`, the `devSignin` param default is `'off'`, `devSigninAllowHosted` default `'no'`; in the parameter file, if `devSignin` is `'on'`, then `devSigninEmails` is non-empty, each address ends `@example.test`, `devSigninAllowHosted` is `'yes'` and the passphrase secret name is non-empty (mirrors the guard at `services/api/AGENTS.md:69`; it cannot hold a value because none is written).
4. Job exists: `caj-cotraining-migrate` has `triggerType: 'Manual'` and `command: ['alembic']`.
5. `--inputs`: accept `mode: migrate` with no password or tag rule.
Also keep the existing GUID and secret-parameter checks.

## Alternatives Evaluated

### Alternative A: change the API to compose the URL from parts

- Summary: add settings (`CT_PG_HOST`, user, password, database) and build the URL in `database_url()`; password a plain `secretRef`; no URL secret and no composition in the script.
- Pros: one secret per credential; `CT_PG_HOST` already exists in `sharedEnv` (`main.bicep:339-341`); no duplicated password.
- Cons: a code change in `services/api` that the task allows only if a setting name must be read differently; `alembic/env.py` and every test reading `COTRAINING_DATABASE_URL` keep the URL path, so two ways to configure the same thing; adds branching to a module the identity slice just stabilised.
- Rejected because: the task limits `services/api` edits and the URL secret needs none. Revisit when a real user need (rotation) appears.

### Alternative B: Container Apps secret values written by the script (not Key Vault)

- Summary: the script sets secrets on the app with `az containerapp secret set`.
- Pros: no vault role needed for David.
- Cons: bypasses the existing vault path and `id-cotraining`'s role; the next template deploy would drop or overwrite them (`docs/DEPLOY.md:41`: "replaced by the next template deploy"); the task says Key Vault.
- Rejected because: contradicts the task and the existing design (`main.bicep:349-355`).

### Alternative C: run the migration as a GitHub Actions step against the public endpoint

- Summary: install uv and alembic in the runner and run `alembic upgrade head` there.
- Pros: no image change.
- Cons: the server's firewall admits only Azure services (`main.bicep:236-247`), not runners; needs a firewall rule or the admin password in GitHub; much wider change.
- Rejected because: needs a new firewall opening and moves the admin credential out of the vault path.

### Alternative D: the migration as an init container or a start-up step of the api

- Summary: run `alembic upgrade head` before `uvicorn` in the api's entrypoint.
- Pros: "before traffic" by construction.
- Cons: the api would hold the admin credential and `ct_owner`-level reach; a failure keeps the revision from starting; role creation needs an admin login, which the api must never have (`roles.py:19-21`).
- Rejected because: breaks least privilege; the task asks for a manually triggered job.

### Alternative E: also wire database URLs to the three jobs now

- Summary: give tick, moment and media `database-url-jobs`.
- Pros: ready for later.
- Cons: they use no database (`jobs/heartbeat.py`), so a secret would be exposed to idle containers; `ct_jobs` grants exist but nothing consumes them.
- Rejected because: unused credentials; the slice that gives a job database work adds its secret (note in DECISIONS).

## Open Decisions for the User

- Dev sign-in values stay off in the parameter file (recommended). David turns it on by editing four parameters and the passphrase secret name, then deploying; alternative is workflow inputs, rejected for the added surface.
- `COTRAINING_FORWARDED_ALLOW_IPS` has no safe default; recommended: leave it empty (magic-link limit shares one client budget, `docs/DEPLOY.md:31`) until a real address is known from the first revision's logs; `*` is not recommended because it would let a caller spoof the key.
- Whether the script should assign David Key Vault Secrets Officer on the vault when he has no role that can write secrets. Recommended: the script checks and, if absent, stops with the exact `az role assignment create` command for him to run (an access grant on his own account); it does not grant it itself.
- Admin login for the migration job (approved earlier, 2026-12-22): record in DECISIONS as a test-environment choice, to tighten before real users (a dedicated migration role, or Entra authentication). No decision needed, a reminder only.
- `image_tag` becoming optional for `mode: migrate`: recommended; alternative is to keep it required and ignore it, which makes David type a tag that does nothing.

## Potential Next Research

- Password rotation for the five role passwords — Reason: revision 0001 binds passwords once, and rotation after the migration is not covered; the script's "overwrite" option would break the API's login. Reference: `alembic/versions/0001_domain_events.py:96-140`.
- Entra (managed-identity) authentication to PostgreSQL in place of passwords — Reason: removes the URL secrets and the admin login for migrations; larger change. Reference: `docs/DECISIONS.md:55` (public endpoint choice).
- Per-job database secrets when the jobs gain database work — Reason: Alternative E. Reference: `services/api/AGENTS.md:5`.
- The ingress hop addresses for `COTRAINING_FORWARDED_ALLOW_IPS` — Reason: magic-link rate limit keys. Reference: `entrypoints.py:22-34`.
- Pact routes' own variables — Reason: not known until `wp2-pact-api` lands; this slice leaves `keyVaultSecretNames` and the extra env hook as the extension point.

## Handoff notes for the planner

- The ordered hand steps to write in `docs/DEPLOY.md`: (1) `pwsh -File scripts/hosting-secrets.ps1` (signed in with `az login`); (2) run **image**, then **deploy** `mode: what-if`, then `mode: deploy` with the new tag (this builds the image carrying alembic and updates the app and the job); (3) run **deploy** `mode: migrate` and read its summary; (4) call `POST /v1/auth/dev` with a synthetic address only after David has turned the dev sign-in on (separate, documented, optional section) — otherwise check that an identity route (for example `POST /v1/auth/magic-link` with a synthetic address, or `/v1/me` without a token answering 401, not 503) no longer answers 503, which proves the database and key reach the API.
- Order matters: the vault secrets must exist before the deploy (a missing vault reference fails the revision, `docs/DEPLOY.md:49`), and the migration must run after the deploy because the job's image comes from it.
- Verification at the end: `node scripts/check.mjs --full` with the slice's files staged; negative control by planting a quoted secret-looking value in a bicep env entry, seeing `verify.mjs` fail, and restoring with `git checkout --`.
