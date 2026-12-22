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
5. **Decommission date.** Set to `2027-03-21` (first deploy 2026-12-21 + 90 days) when David chose to host now. If the first deploy slips, move it to that deploy date + 90 days. `mode: deploy` refuses to run while the placeholder stands; `mode: what-if` allows it.
6. **What-if, then deploy.** In GitHub Actions run **deploy** with `mode: what-if` and the image tag. In the output check the resource list (one Container Apps environment, the app `ca-cotraining-api`, the jobs `caj-cotraining-tick`, `caj-cotraining-moment`, `caj-cotraining-media`, `psql-cotraining`, the storage account, Key Vault, `log-cotraining`, `id-cotraining`) and that the three role assignments name the built-in roles above: their role definition ids in `infra/main.bicep` were checked against Azure by `scripts/hosting-setup.ps1` on 2026-12-21, which caught and corrected the Key Vault Secrets User id. Then run it again with `mode: deploy`.

Before it signs in, the workflow runs `node infra/verify.mjs --inputs`, which stops the run on an empty or unset `PG_ADMIN_PASSWORD` secret, an image tag that is `latest` or not a plain tag, an image path that is not lower case, and (mode deploy) the decommission placeholder. The password reaches only the What-if and Deploy steps.

After the deploy, the deployment outputs give `apiFqdn`, `keyVaultName`, `storageAccountName` and `identityClientId`.

## The identity API's variables and the dev sign-in

The identity API (`/v1/auth/*`, `/v1/me`) reads its configuration from environment variables; `services/api/AGENTS.md` lists every one. `infra/main.bicep` sets none of them today, so until they are set the hosted API answers 503 on every identity route. Setting them is your act, like every step on this page; no agent sets a variable or a secret in the hosted environment, and no value is written in this repository.

- `COTRAINING_JWT_SIGNING_KEY`: a secret you generate into Key Vault (at least `signing_key_min_bytes` bytes), mapped to the app with a Container Apps `secretRef`. `COTRAINING_DATABASE_URL` the same way, as `ct_api`.
- `COTRAINING_ENVIRONMENT`: leave it unset or set anything but `local` on the hosted API.
- `COTRAINING_FORWARDED_ALLOW_IPS`: the Container Apps ingress hop's addresses (the environment's infrastructure subnet). Without it every caller shares one magic-link client budget (W3 decision 8).
- `COTRAINING_APPLE_AUDIENCES`, `COTRAINING_GOOGLE_AUDIENCES`: the client ids; Google sign-in answers 503 until the second is set.

**The dev sign-in for TestFlight testing (D8).** It is off unless you turn it on, and you need it only when a tester must sign in without Apple, Google or a mailbox; your own TestFlight sign-in uses Apple. It signs the tester in as an allow-listed synthetic `@example.test` account, never as a real person, and locks itself for the window after `dev_signin_failures_per_window` wrong attempts. To enable it on the hosted API:

1. Generate a passphrase of at least `dev_signin_passphrase_min_chars` characters and create it as a secret in the environment's Key Vault yourself. Do not write it anywhere else; give it to the tester out of band.
2. Add that secret's name to `keyVaultSecretNames`, and map it to `COTRAINING_DEV_SIGNIN_PASSPHRASE` on `ca-cotraining-api` with a `secretRef` (no `env` entry does this yet: the same mapping step as the W2 secrets below).
3. On `ca-cotraining-api` set `COTRAINING_DEV_SIGNIN=on`, `COTRAINING_DEV_SIGNIN_EMAILS` to the synthetic addresses the tester may use (comma-separated, each ending `@example.test`; any other address keeps the route at 404) and `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED=yes`.
4. Deploy a new revision. `POST /v1/auth/dev` then answers instead of 404; check it with one of the synthetic addresses before handing it over.

To turn it off, unset `COTRAINING_DEV_SIGNIN` (or `COTRAINING_DEV_SIGNIN_ALLOW_HOSTED`) and deploy a revision; delete the Key Vault secret when the testing ends. The mobile app has no dev sign-in screen yet, so until a later app slice adds one the route is reachable only by a direct API call. A variable set by hand on the app is replaced by the next template deploy unless the template carries it.

## Before you deploy, know that

- **Key Vault purge protection is on.** It cannot be switched off once deployed, and a deleted vault keeps its name reserved for the 7-day retention. Tearing the group down at `af-decommission` therefore leaves the name unusable for a week.
- **PostgreSQL has a public endpoint** with the "allow Azure services" firewall rule and TLS required; there is no VNet. The admin password lives only in the GitHub secret and Key Vault.
- **`psql-cotraining` is a global name.** If it is taken, the deploy fails on it; renaming it is a template change.
- **W2 secrets.** Database role passwords and the JWT key (W2) are created by you in the vault first; their names then go into `keyVaultSecretNames`, which turns them into Container Apps secret references. That alone does not hand them to a container: no `env` entry uses `secretRef` yet, so the app and jobs receive none of them until W2 (`wp2-event-store-roles`) adds that mapping.
- **First deploy with vault references.** The template makes the app and jobs wait until the Key Vault Secrets User assignment exists, not until it has propagated. The first deploy with a non-empty `keyVaultSecretNames` may therefore fail once on a secret reference; run it again and it succeeds.
- **Verify offline at any time** with `node infra/verify.mjs`; it makes no cloud call.
