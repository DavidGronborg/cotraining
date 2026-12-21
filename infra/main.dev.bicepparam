// Parameters for the one hosted environment (rg-cotraining). Non-secret values only.
//
// Values that differ per run come from environment variables, which .github/workflows/deploy.yml sets:
//   CT_IMAGE           ghcr.io/<owner>/cotraining-api (the repository owner from GitHub, lower-cased)
//   CT_IMAGE_TAG       the pinned tag to deploy (workflow input; never latest)
//   PG_ADMIN_PASSWORD  from the GitHub secret PG_ADMIN_PASSWORD; never written in this file
// `node infra/verify.mjs` fails the build on a string literal assigned to a secret parameter here.
// The fallbacks below only keep build-params working offline: deploy.yml runs `node infra/verify.mjs --inputs`
// before sign-in, which refuses them, an empty password and (mode deploy) the decommission placeholder.

using './main.bicep'

param location = 'swedencentral'
param image = readEnvironmentVariable('CT_IMAGE', 'ghcr.io/owner-not-set/cotraining-api')
param imageTag = readEnvironmentVariable('CT_IMAGE_TAG', 'tag-not-set')
param pgAdminLogin = 'ctadmin'
param pgAdminPassword = readEnvironmentVariable('PG_ADMIN_PASSWORD', '')

// Placeholder: David sets this to the first deploy date + 90 days before deploying (HOSTING.md, docs/DEPLOY.md step 5).
param decommissionDate = '2099-01-01'

// W2 (wp2-event-store-roles) adds the Key Vault secret names here once David has created them in the vault.
param keyVaultSecretNames = []

// 0 per ARCHITECTURE 2.3; spike S-2 decides whether WebSockets need 1 (a cost change).
param apiMinReplicas = 0
