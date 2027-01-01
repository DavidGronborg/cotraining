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

// First deploy (2026-12-21) + 90 days, set when David chose to host now (docs/DEPLOY.md step 5).
param decommissionDate = '2027-03-26'

// The identity and database secrets are wired by name in main.bicep and created by
// scripts/hosting-secrets.ps1; this list is for later slices' extra Key Vault secret names (for example pact).
param keyVaultSecretNames = []

// 0 per ARCHITECTURE 2.3; spike S-2 decides whether WebSockets need 1 (a cost change).
param apiMinReplicas = 0

// Identity settings (services/api/AGENTS.md). Empty: the code default (Google sign-in answers 503 until
// googleAudiences is set). forwardedAllowIps stays empty until the ingress hop's address is known.
param appleAudiences = ''
param googleAudiences = ''
param magicLinkBaseUrl = ''
param jwtIssuer = ''
param forwardedAllowIps = ''
param jwtPreviousKeySecretName = ''

// The magic-link sender (W14d): log, which sends nothing. To turn it on (David only, docs/DEPLOY.md
// "Email sender"): create the ACS Email resource and the vault secret by hand, then set emailSender to acs,
// emailSenderAddress to the sender address and emailConnectionSecretName to the vault name, and deploy.
param emailSender = 'log'
param emailSenderAddress = ''
param emailConnectionSecretName = ''

// The D8 dev sign-in: off. To turn it on (David only, docs/DEPLOY.md "The dev sign-in"): run
// scripts/hosting-secrets.ps1 -DevPassphrase, then set devSignin to on, devSigninEmails to synthetic
// @example.test addresses, devSigninAllowHosted to yes and devSigninPassphraseSecretName to the vault
// name dev-signin-passphrase, and deploy. infra/verify.mjs refuses an "on" missing any of the four.
param devSignin = 'on'
param devSigninEmails = 'tester-synthetic-a@example.test,tester-synthetic-b@example.test'
param devSigninAllowHosted = 'yes'
param devSigninPassphraseSecretName = 'dev-signin-passphrase'

// Push delivery (W14c, cotraining-D12): off. To turn it on (David only, docs/DEPLOY.md "Push delivery (D12)"):
// optionally create the vault secret expo-access-token and set expoAccessTokenSecretName to that name, then
// set pushSender to expo and deploy. Only David's own devices and the synthetic testers until C1 to C4 close.
// infra/verify.mjs refuses a token name while pushSender is off.
param pushSender = 'expo'
param expoAccessTokenSecretName = ''

// Spike S-2 (docs/spikes/S-2.md): stays off here; the runbook switches it on the running app, never in this
// file (infra/verify.mjs).
param spikeS2 = 'off'
