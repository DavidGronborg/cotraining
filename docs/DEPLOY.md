# Deploying the hosted environment

The hosted environment is `infra/main.bicep` with `infra/main.dev.bicepparam`, deployed into `rg-cotraining` by `.github/workflows/deploy.yml`, which only runs when started by hand. Nothing here has been deployed. Every step below is David's: creating cloud resources, granting roles, adding secrets, deploying and any production promotion. No agent performs them.

Before you start: confirm the Sweden Central price of PostgreSQL Flexible Server `Standard_B1ms` in the Azure pricing calculator (SPEC section 4, budget about 15 to 20 USD a month). Spend beyond that is your decision.

## Hand steps, in order

Steps 1 to 3 are scripted: `pwsh -File scripts/hosting-setup.ps1 -Owner <github owner>` from the repository root, signed in with `az login` and `gh auth login`. It creates the private GitHub repository and pushes `main` when there is no `origin`, then does steps 1 to 3 below. It stops before creating anything if the subscription is not AgentFabrikken-Central or if a role definition id in `infra/main.bicep` differs from Azure's. It generates `PG_ADMIN_PASSWORD` straight into the GitHub secret, is safe to run twice, and prints steps 4 to 6 when it finishes. The budget alert stays a portal step.

1. **Resource group.** Create `rg-cotraining` in `swedencentral` with the tags `af-project=cotraining`, `af-env=demo`, `af-billed-to=dsg-it` and `af-decommission=<first deploy + 90 days>`, and a budget alert at 200 DKK a month on it.
2. **Deploy identity (OIDC).** Create an Entra app registration for GitHub Actions. Add a federated credential with issuer `https://token.actions.githubusercontent.com` and subject `repo:<owner>/cotraining:environment:hosted`, and a second one with the subject `repo:<owner>@<owner id>/cotraining@<repo id>:environment:hosted`, the immutable-id form GitHub presented on the first deploy run. Give its service principal, scoped to `rg-cotraining` only:
   - **Contributor**, and
   - **Role Based Access Control Administrator**, with a condition that allows assigning only Storage Blob Data Contributor, Storage Queue Data Contributor and Key Vault Secrets User. The template assigns these three roles to `id-cotraining`; without this role the first deploy fails on them.
   No client secret is created: the workflow signs in with OIDC.
3. **GitHub environment, variables and secret.** In the repository create the environment `hosted`, then the repository variables `AZURE_CLIENT_ID` (the app registration's client id), `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` and `AZURE_RESOURCE_GROUP` (`rg-cotraining`), and the repository secret `PG_ADMIN_PASSWORD`: generate it, paste it into GitHub, and write it down nowhere else. The template copies it into Key Vault as `pg-admin-password`.
4. **Image.** Run the **image** workflow (`gh workflow run image`), which builds `services/worker/Dockerfile` and publishes `ghcr.io/<owner>/cotraining-api:<tag>`, tagged with the commit's 12-character SHA (the run summary names it), with the owner in lower case (image references must be lower case; the workflow lower-cases the repository owner, so `DavidGronborg` becomes `ghcr.io/davidgronborg/cotraining-api`), and make the package public; the template has no registry credential. A private image or Azure Container Registry is a later decision (ACR Basic is a spend decision).
5. **Decommission date.** Set to `2027-03-26` (first deploy 2026-12-26 + 90 days; David chose to host now on 2026-12-21, the deploy slipped to 2026-12-26). If the first deploy slips, move it to that deploy date + 90 days. `mode: deploy` refuses to run while the placeholder stands; `mode: what-if` allows it.
6. **What-if, then deploy.** In GitHub Actions run **deploy** with `mode: what-if` and the image tag. In the output check the resource list (one Container Apps environment, the app `ca-cotraining-api`, the jobs `caj-cotraining-tick`, `caj-cotraining-moment`, `caj-cotraining-media`, `caj-cotraining-migrate`, `psql-cotraining`, the storage account, Key Vault, `log-cotraining`, `id-cotraining`) and that the three role assignments name the built-in roles above: their role definition ids in `infra/main.bicep` were checked against Azure by `scripts/hosting-setup.ps1` on 2026-12-21, which caught and corrected the Key Vault Secrets User id. Then run it again with `mode: deploy`.

Before it signs in, the workflow runs `node infra/verify.mjs --inputs`, which stops the run on an empty or unset `PG_ADMIN_PASSWORD` secret, an image tag that is `latest` or not a plain tag, an image path that is not lower case, and (mode deploy) the decommission placeholder. The password reaches only the What-if and Deploy steps. Mode `migrate` deploys nothing and needs neither a tag nor the password; it checks only the mode.

After the deploy, the deployment outputs give `apiFqdn`, `keyVaultName`, `storageAccountName`, `identityClientId` and `migrateJobName`. The identity API needs the steps in the next section before it answers.

## Identity, database and migrations

The identity API (`/v1/auth/*`, `/v1/me`) needs its database URL and JWT signing key, and the database needs its schema and roles. `infra/main.bicep` wires both: the api reads `COTRAINING_DATABASE_URL` and `COTRAINING_JWT_SIGNING_KEY` from Key Vault through Container Apps `secretRef`s, and the job `caj-cotraining-migrate` runs `alembic upgrade head` when you start it. Until these steps are done the hosted API answers 503 on every identity route. Every step is yours; no value is written in this repository. Do them in this order: the vault secrets must exist before the deploy (a missing reference fails the revision), and the migration runs the image the deploy put on the job. A fresh environment needs one deploy from the hand steps above first: the script needs the vault and the `pg-admin-password` secret that deploy creates.

1. **Secrets.** From the repository root, signed in with `az login`: `pwsh -File scripts/hosting-secrets.ps1`. It finds the vault (`kv-cotraining-*`) and the server in `rg-cotraining` and creates, by Key Vault name: `db-password-ct-owner`, `db-password-ct-api`, `db-password-ct-jobs`, `db-password-ct-erasure`, `db-password-ct-readonly` (one per database role), `jwt-signing-key`, and the two URLs `database-url-api` (as `ct_api`) and `database-url-admin` (as the admin login, from the deploy's `pg-admin-password`). It prints names and `created`, `unchanged` or `updated`, never a value, and leaves an existing secret alone unless you name it in `-Overwrite`. `database-url-admin` copies the admin password: after a change of `PG_ADMIN_PASSWORD` (and a deploy), run the script again with `-Overwrite database-url-admin`. Writing secrets needs a data-plane role on the vault: if you have none, the script stops before writing and prints the `az role assignment create --role 'Key Vault Secrets Officer'` command for you to run.
2. **Image.** Run the **image** workflow for a commit that has this slice, so the image carries `alembic.ini` and the revisions. Note its tag.
3. **What-if, then deploy.** Run **deploy** with `mode: what-if` and the tag: expect the new job `caj-cotraining-migrate`, the api's new secret references and env entries. Then `mode: deploy`. The first deploy with the new references may fail once (see "First deploy with vault references" below); run it again.
4. **Migrate.** Run **deploy** with `mode: migrate` (no tag needed). It starts `caj-cotraining-migrate`, waits up to 12 minutes and fails on any status but `Succeeded`; the run summary names the execution. On a failure read that execution's logs in the portal (Container Apps job, Execution history). The first run creates the five roles and binds their passwords from the vault; a later run is a no-op at head.
5. **Check.** An identity route no longer answers 503: `GET https://<apiFqdn>/v1/me` without a token answers 401, which shows the URL and key reach the api. The database itself answers only on a sign-in: with the dev sign-in turned on (below), `POST https://<apiFqdn>/v1/auth/dev` with a JSON body of `email` (a synthetic `@example.test` address from the allow-list), `passphrase` (read it yourself from the vault secret `dev-signin-passphrase`) and `age_confirmed_16_plus: true` answers a token pair.

Five facts are from knowledge and unproven until these steps run (W4 hosting decisions 10 and 14): a Container Apps job's `command` replaces the image's entrypoint (step 4 proves it); `az containerapp job start` prints the execution name and `az containerapp job execution show` ends in `Succeeded`, `Failed`, `Stopped` or `Degraded` (step 4); asyncpg accepts the URL's `ssl=require` (step 5); the admin login owns the database `cotraining`, and Azure's admin accepts `GRANT <role> TO <admin> WITH SET TRUE, INHERIT TRUE`, which revision 0001 runs because the admin is not a superuser (step 4 proves both; the local test `services/api/tests/db/test_migration_admin.py` proves it on PostgreSQL 16 for a plain `CREATEROLE` admin). If one is wrong, the step fails visibly; the fix is a follow-up slice.

**The api's settings** are parameters of `infra/main.bicep`, set in `infra/main.dev.bicepparam`. Empty means the variable is not set and the code default applies (`services/api/AGENTS.md`):

| Parameter | Default | Sets |
| --- | --- | --- |
| `appleAudiences` | `''` (the bundle id) | `COTRAINING_APPLE_AUDIENCES` |
| `googleAudiences` | `''` (Google sign-in answers 503) | `COTRAINING_GOOGLE_AUDIENCES` |
| `magicLinkBaseUrl` | `''` (code default) | `COTRAINING_MAGIC_LINK_BASE_URL` |
| `jwtIssuer` | `''` (code default) | `COTRAINING_JWT_ISSUER` |
| `forwardedAllowIps` | `''` (loopback only: every caller shares one magic-link client budget, W3 decision 8) | `COTRAINING_FORWARDED_ALLOW_IPS`; set it to the ingress hop's addresses once known, never `*` |
| `jwtPreviousKeySecretName` | `''` | `COTRAINING_JWT_SIGNING_KEY_PREVIOUS` by `secretRef` to that vault name, during a key rotation |
| `devSignin`, `devSigninEmails`, `devSigninAllowHosted`, `devSigninPassphraseSecretName` | `off`, `''`, `no`, `''` | the dev sign-in, below |

`COTRAINING_ENVIRONMENT` is always `hosted` on the api. The three event jobs get no database secret: they do no database work yet (W4 hosting decision 5).

**The dev sign-in for TestFlight testing (D8).** It is off unless you turn it on, and you need it only when a tester must sign in without Apple, Google or a mailbox; your own TestFlight sign-in uses Apple. It signs the tester in as an allow-listed synthetic `@example.test` account, never as a real person, and locks itself for the window after `dev_signin_failures_per_window` wrong attempts. With `devSignin` off the template sets none of its variables, so `POST /v1/auth/dev` answers 404. To turn it on:

1. `pwsh -File scripts/hosting-secrets.ps1 -DevPassphrase` creates the vault secret `dev-signin-passphrase` (32 characters, over `dev_signin_passphrase_min_chars`). Read it from the vault yourself and give it to the tester out of band; write it nowhere else.
2. In `infra/main.dev.bicepparam` set `devSignin` to `'on'`, `devSigninEmails` to the synthetic addresses the tester may use (comma-separated, each ending `@example.test`), `devSigninAllowHosted` to `'yes'` and `devSigninPassphraseSecretName` to the vault name `'dev-signin-passphrase'`. `node infra/verify.mjs` refuses an `on` that misses any of the four or lists another domain.
3. Deploy (what-if, then deploy), then check `POST /v1/auth/dev` as in step 5 above before handing it over.

To turn it off, set `devSignin` back to `'off'` and deploy; delete the vault secret when the testing ends. The mobile app has no dev sign-in screen yet, so until a later app slice adds one the route is reachable only by a direct API call.

## Before you deploy, know that

- **Key Vault purge protection is on.** It cannot be switched off once deployed, and a deleted vault keeps its name reserved for the 7-day retention. Tearing the group down at `af-decommission` therefore leaves the name unusable for a week.
- **PostgreSQL has a public endpoint** with the "allow Azure services" firewall rule and TLS required; there is no VNet. The admin password lives only in the GitHub secret and Key Vault.
- **`psql-cotraining` is a global name.** If it is taken, the deploy fails on it; renaming it is a template change.
- **Identity and database secrets.** They are wired by name in `infra/main.bicep` (the api's `secretRef` env entries and the migrate job's) and created in the vault by `scripts/hosting-secrets.ps1` before the deploy ("Identity, database and migrations" above). `keyVaultSecretNames` stays empty: it is for later slices' extra names.
- **First deploy with vault references.** The template makes the app and jobs wait until the Key Vault Secrets User assignment exists, not until it has propagated. The first deploy with new references (the script's secrets, or a non-empty `keyVaultSecretNames`) may therefore fail once on a secret reference; run it again and it succeeds.
- **Verify offline at any time** with `node infra/verify.mjs`; it makes no cloud call.
