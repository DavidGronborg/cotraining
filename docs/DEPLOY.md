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

## Before you deploy, know that

- **Key Vault purge protection is on.** It cannot be switched off once deployed, and a deleted vault keeps its name reserved for the 7-day retention. Tearing the group down at `af-decommission` therefore leaves the name unusable for a week.
- **PostgreSQL has a public endpoint** with the "allow Azure services" firewall rule and TLS required; there is no VNet. The admin password lives only in the GitHub secret and Key Vault.
- **`psql-cotraining` is a global name.** If it is taken, the deploy fails on it; renaming it is a template change.
- **W2 secrets.** Database role passwords and the JWT key (W2) are created by you in the vault first; their names then go into `keyVaultSecretNames`, which turns them into Container Apps secret references. That alone does not hand them to a container: no `env` entry uses `secretRef` yet, so the app and jobs receive none of them until W2 (`wp2-event-store-roles`) adds that mapping.
- **First deploy with vault references.** The template makes the app and jobs wait until the Key Vault Secrets User assignment exists, not until it has propagated. The first deploy with a non-empty `keyVaultSecretNames` may therefore fail once on a secret reference; run it again and it succeeds.
- **Verify offline at any time** with `node infra/verify.mjs`; it makes no cloud call.
