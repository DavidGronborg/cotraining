// CoTraining: the one hosted environment (SPEC section 5, ARCHITECTURE 2.3).
//
// Resource-group scope. Deployed only by .github/workflows/deploy.yml, which David runs by hand
// (workflow_dispatch) after the hand steps in docs/DEPLOY.md. No secret value lives in this file or in
// main.dev.bicepparam: the PostgreSQL admin password arrives as a @secure() parameter and is stored in
// Key Vault as pg-admin-password; every other secret is a Key Vault reference by name. The identity and
// database secrets (the three database URLs: the api's as ct_api, the tick job's as ct_jobs and the migrate
// job's as admin; the five role passwords, the JWT signing key and the optional dev sign-in passphrase) are created in the vault by scripts/hosting-secrets.ps1, which David runs
// before the deploy; keyVaultSecretNames adds further names for later slices.
//
// The manually triggered job caj-cotraining-migrate runs `alembic upgrade head` (deploy.yml mode migrate)
// after a deploy and before traffic needs the schema.
//
// Verify offline with `node infra/verify.mjs` (build, build-params, secret-literal scans, secret wiring,
// dev sign-in default, migrate job, tick job database wiring).

targetScope = 'resourceGroup'

@description('Azure region for every resource. Never hard-coded below (ARCHITECTURE 2.3).')
param location string = 'swedencentral'

@description('Container image repository without a tag, for example ghcr.io/<owner>/cotraining-api.')
param image string

@description('Pinned image tag; never latest (infra/AGENTS.md).')
param imageTag string

@description('PostgreSQL administrator login name (not a secret).')
param pgAdminLogin string = 'ctadmin'

@secure()
@description('PostgreSQL administrator password. Supplied at deploy time from the GitHub secret PG_ADMIN_PASSWORD; stored in Key Vault as pg-admin-password.')
param pgAdminPassword string

@description('Value of the af-decommission tag: first deploy + 90 days (HOSTING.md).')
param decommissionDate string

@description('Further Key Vault secret names the app and the event jobs receive as Container Apps secret references, for later slices (for example pact). The identity and database secrets are wired by name below and need no entry here. David creates each secret in the vault first.')
param keyVaultSecretNames array = []

@description('Minimum replicas of the api app. 0 per ARCHITECTURE 2.3; spike S-2 may raise it to 1 for WebSockets (a cost change).')
@minValue(0)
@maxValue(2)
param apiMinReplicas int = 0

// Identity settings of the api (services/api/AGENTS.md). Empty means "not set": the code default applies.

@description('COTRAINING_APPLE_AUDIENCES: comma-separated Apple client ids. Empty: the code default, the bundle id.')
param appleAudiences string = ''

@description('COTRAINING_GOOGLE_AUDIENCES: comma-separated Google client ids. Empty: Google sign-in answers 503.')
param googleAudiences string = ''

@description('COTRAINING_MAGIC_LINK_BASE_URL. Empty: the code default.')
param magicLinkBaseUrl string = ''

// The magic-link sender (W14d), off by default: log sends nothing. Turning it on is David's act
// (docs/DEPLOY.md "Email sender"): the ACS Email resource and the vault secret are made by hand, no
// resource here. infra/verify.mjs refuses an "acs" without the address and the secret name.

@description('COTRAINING_EMAIL_SENDER: log (default, sends nothing) or acs (Azure Communication Services Email).')
@allowed([
  'log'
  'acs'
])
param emailSender string = 'log'

@description('COTRAINING_EMAIL_SENDER_ADDRESS: the ACS sender address, e.g. DoNotReply@<domain>. Used only with acs.')
param emailSenderAddress string = ''

@description('Name (not value) of the Key Vault secret holding the ACS connection string (COTRAINING_ACS_EMAIL_CONNECTION). Used only with acs.')
param emailConnectionSecretName string = ''

@description('COTRAINING_JWT_ISSUER. Empty: the code default.')
param jwtIssuer string = ''

@description('COTRAINING_FORWARDED_ALLOW_IPS: the ingress hop addresses uvicorn trusts. Empty: loopback only (W4 decision 7). Never *.')
param forwardedAllowIps string = ''

@description('Name (not value) of the Key Vault secret holding the previous JWT signing key during a rotation (COTRAINING_JWT_SIGNING_KEY_PREVIOUS). Empty: none.')
param jwtPreviousKeySecretName string = ''

// The D8 dev sign-in, off by default (services/api/AGENTS.md "the guard"). Turning it on is David's act:
// all four values in main.dev.bicepparam, then a deploy (docs/DEPLOY.md). infra/verify.mjs checks both
// the defaults here and that an "on" in the parameter file carries every guard's input.

@description('COTRAINING_DEV_SIGNIN. off: none of the dev sign-in variables is set and the route answers 404.')
@allowed([
  'off'
  'on'
])
param devSignin string = 'off'

@description('COTRAINING_DEV_SIGNIN_EMAILS: comma-separated synthetic addresses, each ending @example.test.')
param devSigninEmails string = ''

@description('COTRAINING_DEV_SIGNIN_ALLOW_HOSTED: yes allows the dev sign-in outside local.')
@allowed([
  'no'
  'yes'
])
param devSigninAllowHosted string = 'no'

@description('Name (not value) of the Key Vault secret holding the dev sign-in passphrase (COTRAINING_DEV_SIGNIN_PASSPHRASE); scripts/hosting-secrets.ps1 -DevPassphrase creates dev-signin-passphrase.')
param devSigninPassphraseSecretName string = ''

// Push delivery (W14c, cotraining-D12): off by default. Turning it on is David's act: optionally the vault
// secret expo-access-token, then pushSender expo in main.dev.bicepparam and a deploy (docs/DEPLOY.md
// "Push delivery (D12)"). infra/verify.mjs refuses another default here and an unused token name there.

@description('COTRAINING_PUSH_SENDER on the tick job. off: the tick sends no push (the drain stays off). expo: the tick sends through the Expo push service (D12).')
@allowed([
  'off'
  'expo'
])
param pushSender string = 'off'

@description('Name (not value) of the Key Vault secret holding the optional Expo access token (COTRAINING_EXPO_ACCESS_TOKEN). Empty: no token is sent.')
param expoAccessTokenSecretName string = ''

// Spike S-2 (docs/spikes/S-2.md): the api's synthetic WebSocket echo /spike/s2/ws. Off here and in the
// committed parameter file, always (infra/verify.mjs refuses it on); the runbook switches it on the running
// app with az containerapp update for the measurement window and a deploy.yml run restores this template.

@description('COTRAINING_SPIKE_S2 on the api: on opens the synthetic WebSocket echo /spike/s2/ws (docs/spikes/S-2.md). Never on in a committed parameter file; infra/verify.mjs refuses it.')
@allowed([
  'off'
  'on'
])
param spikeS2 string = 'off'

var tags = {
  'af-project': 'cotraining'
  'af-env': 'demo'
  'af-billed-to': 'dsg-it'
  'af-decommission': decommissionDate
}

var suffix = uniqueString(resourceGroup().id)
var storageName = 'stcotraining${take(suffix, 12)}'
var keyVaultName = 'kv-cotraining-${take(suffix, 8)}'
var momentQueue = 'moment-fires'
var mediaQueue = 'media-jobs'

// Key Vault secret names (letters, digits and hyphens; the env names are the services' own). Names only:
// no value lives here. scripts/hosting-secrets.ps1 creates each one; its test checks the two lists match.
var kvDbUrlApi = 'database-url-api'
var kvDbUrlAdmin = 'database-url-admin'
var kvDbUrlJobs = 'database-url-jobs'
var kvJwtSigningKey = 'jwt-signing-key'
var kvRoleOwner = 'db-password-ct-owner'
var kvRoleApi = 'db-password-ct-api'
var kvRoleJobs = 'db-password-ct-jobs'
var kvRoleErasure = 'db-password-ct-erasure'
var kvRoleReadonly = 'db-password-ct-readonly'

// Built-in role definition ids. From knowledge, not looked up (no cloud call in W1a): David confirms
// them in the what-if output before the first deploy (docs/DEPLOY.md step 6).
var roleStorageBlobDataContributor = 'ba92f5b4-2d11-453d-a403-e96b0029c9fe'
var roleStorageQueueDataContributor = '974c5e8b-45b9-4653-ba55-5f855dd0fb88'
var roleKeyVaultSecretsUser = '4633458b-17de-408a-b874-0445c86b69e6'

// ---------------------------------------------------------------------------------------------------
// Observability and identity
// ---------------------------------------------------------------------------------------------------

resource logs 'Microsoft.OperationalInsights/workspaces@2025-02-01' = {
  name: 'log-cotraining'
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
    workspaceCapping: {
      dailyQuotaGb: json('0.2')
    }
  }
}

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' = {
  name: 'id-cotraining'
  location: location
  tags: tags
}

// ---------------------------------------------------------------------------------------------------
// Storage: reached by managed identity only (SPEC section 4: no storage key)
// ---------------------------------------------------------------------------------------------------

resource storage 'Microsoft.Storage/storageAccounts@2025-01-01' = {
  name: storageName
  location: location
  tags: tags
  kind: 'StorageV2'
  sku: {
    name: 'Standard_LRS'
  }
  properties: {
    accessTier: 'Hot'
    allowSharedKeyAccess: false
    allowBlobPublicAccess: false
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
  }
}

resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2025-01-01' = {
  parent: storage
  name: 'default'
}

resource uploadsContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-01-01' = {
  parent: blobService
  name: 'uploads'
  properties: {
    publicAccess: 'None'
  }
}

resource proofsContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-01-01' = {
  parent: blobService
  name: 'proofs'
  properties: {
    publicAccess: 'None'
  }
}

resource queueService 'Microsoft.Storage/storageAccounts/queueServices@2025-01-01' = {
  parent: storage
  name: 'default'
}

resource momentFiresQueue 'Microsoft.Storage/storageAccounts/queueServices/queues@2025-01-01' = {
  parent: queueService
  name: momentQueue
}

resource mediaJobsQueue 'Microsoft.Storage/storageAccounts/queueServices/queues@2025-01-01' = {
  parent: queueService
  name: mediaQueue
}

// Lifecycle (ARCHITECTURE 2.3): uploads after 1 day, proofs after 90 days since last modification.
resource lifecycle 'Microsoft.Storage/storageAccounts/managementPolicies@2025-01-01' = {
  parent: storage
  name: 'default'
  properties: {
    policy: {
      rules: [
        {
          enabled: true
          name: 'delete-uploads-after-1-day'
          type: 'Lifecycle'
          definition: {
            filters: {
              blobTypes: ['blockBlob']
              prefixMatch: ['uploads/']
            }
            actions: {
              baseBlob: {
                delete: {
                  daysAfterModificationGreaterThan: 1
                }
              }
            }
          }
        }
        {
          enabled: true
          name: 'delete-proofs-after-90-days'
          type: 'Lifecycle'
          definition: {
            filters: {
              blobTypes: ['blockBlob']
              prefixMatch: ['proofs/']
            }
            actions: {
              baseBlob: {
                delete: {
                  daysAfterModificationGreaterThan: 90
                }
              }
            }
          }
        }
      ]
    }
  }
  dependsOn: [
    uploadsContainer
    proofsContainer
  ]
}

// ---------------------------------------------------------------------------------------------------
// Data and secrets
// ---------------------------------------------------------------------------------------------------

// Public endpoint, Azure-services firewall rule, TLS required; no VNet (docs/DECISIONS.md W1a).
resource postgres 'Microsoft.DBforPostgreSQL/flexibleServers@2025-08-01' = {
  name: 'psql-cotraining'
  location: location
  tags: tags
  sku: {
    name: 'Standard_B1ms'
    tier: 'Burstable'
  }
  properties: {
    version: '16'
    administratorLogin: pgAdminLogin
    administratorLoginPassword: pgAdminPassword
    storage: {
      storageSizeGB: 32
    }
    backup: {
      backupRetentionDays: 7
      geoRedundantBackup: 'Disabled'
    }
    highAvailability: {
      mode: 'Disabled'
    }
    network: {
      publicNetworkAccess: 'Enabled'
    }
  }
}

// The flexible server takes one management operation at a time and refuses a concurrent child write
// (ServerIsBusy), so its three children are chained: database, then firewall rule, then configuration.
resource postgresDatabase 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2025-08-01' = {
  parent: postgres
  name: 'cotraining'
  properties: {
    charset: 'UTF8'
    collation: 'en_US.utf8'
  }
}

// 0.0.0.0 to 0.0.0.0 is Azure's convention for "allow Azure services", not an open range.
resource postgresAzureServices 'Microsoft.DBforPostgreSQL/flexibleServers/firewallRules@2025-08-01' = {
  parent: postgres
  name: 'AllowAllAzureServices'
  properties: {
    startIpAddress: '0.0.0.0'
    endIpAddress: '0.0.0.0'
  }
  dependsOn: [
    postgresDatabase
  ]
}

resource postgresTls 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2025-08-01' = {
  parent: postgres
  name: 'require_secure_transport'
  properties: {
    value: 'ON'
    source: 'user-override'
  }
  dependsOn: [
    postgresAzureServices
  ]
}

// Purge protection cannot be switched off once deployed; retention is the 7-day minimum (DEPLOY.md).
resource vault 'Microsoft.KeyVault/vaults@2025-05-01' = {
  name: keyVaultName
  location: location
  tags: tags
  properties: {
    tenantId: subscription().tenantId
    sku: {
      family: 'A'
      name: 'standard'
    }
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 7
    enablePurgeProtection: true
    publicNetworkAccess: 'Enabled'
  }
}

resource pgAdminPasswordSecret 'Microsoft.KeyVault/vaults/secrets@2025-05-01' = {
  parent: vault
  name: 'pg-admin-password'
  properties: {
    value: pgAdminPassword
  }
}

// ---------------------------------------------------------------------------------------------------
// Least-privilege role assignments for id-cotraining: data-plane roles on the one account and vault
// ---------------------------------------------------------------------------------------------------

resource blobDataRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: storage
  name: guid(storage.id, identity.id, roleStorageBlobDataContributor)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleStorageBlobDataContributor)
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

resource queueDataRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: storage
  name: guid(storage.id, identity.id, roleStorageQueueDataContributor)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleStorageQueueDataContributor)
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

resource vaultSecretsRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: vault
  name: guid(vault.id, identity.id, roleKeyVaultSecretsUser)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleKeyVaultSecretsUser)
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

// ---------------------------------------------------------------------------------------------------
// Container Apps: one image, four entrypoints (services/worker/Dockerfile ENTRYPOINT, args select)
// ---------------------------------------------------------------------------------------------------

var containerImage = '${image}:${imageTag}'

// Names and hosts only; no value here is a secret.
var sharedEnv = [
  {
    name: 'AZURE_CLIENT_ID'
    value: identity.properties.clientId
  }
  {
    name: 'CT_STORAGE_ACCOUNT'
    value: storage.name
  }
  {
    name: 'CT_PG_HOST'
    value: postgres.properties.fullyQualifiedDomainName
  }
  {
    name: 'CT_KEY_VAULT_URI'
    value: vault.properties.vaultUri
  }
]

// Key Vault references read with id-cotraining; never a secret value. Every container has its own list below,
// each with keyVaultSecretNames: the api's, the migrate job's, the tick job's (W7 wp0-hosted-jobs-db decision 1,
// superseding W4 decision 5 for the tick), which the moment job shares (W15b wp4-moment-job decision 13), and
// the media job's, with the same database URL and no push token (W14a wp4-media-pipeline: it claims snaps as
// ct_jobs). The shared list vaultSecretRefs went in integration round 3: no job used it any more.

// The api's references: its database URL (as ct_api) and signing key, the optional previous key and dev
// sign-in passphrase, and the extra names.
var apiSecretNames = union(
  [kvDbUrlApi, kvJwtSigningKey],
  empty(jwtPreviousKeySecretName) ? [] : [jwtPreviousKeySecretName],
  devSignin == 'on' && !empty(devSigninPassphraseSecretName) ? [devSigninPassphraseSecretName] : [],
  emailSender == 'acs' && !empty(emailConnectionSecretName) ? [emailConnectionSecretName] : [],
  keyVaultSecretNames
)
var apiSecretRefs = [
  for secretName in apiSecretNames: {
    name: secretName
    keyVaultUrl: 'https://${keyVaultName}${environment().suffixes.keyvaultDns}/secrets/${secretName}'
    identity: identity.id
  }
]

// The migrate job's references: the admin URL and the five role passwords revision 0001 binds.
var migrateSecretNames = [kvDbUrlAdmin, kvRoleOwner, kvRoleApi, kvRoleJobs, kvRoleErasure, kvRoleReadonly]
var migrateSecretRefs = [
  for secretName in migrateSecretNames: {
    name: secretName
    keyVaultUrl: 'https://${keyVaultName}${environment().suffixes.keyvaultDns}/secrets/${secretName}'
    identity: identity.id
  }
]

// The tick job's references: its database URL as ct_jobs (W7 wp0-hosted-jobs-db decision 1), the optional
// Expo access token when push is on (W14c) and the extra names. Its plan-lock, auto-plan and check-in steps
// connect with it, and so does the moment job (W15b, the same ct_jobs login, with tickEnv); the media job has
// its own lists below (no push token).
var tickSecretNames = union([kvDbUrlJobs], pushSender == 'expo' && !empty(expoAccessTokenSecretName) ? [expoAccessTokenSecretName] : [], keyVaultSecretNames)
var tickSecretRefs = [
  for secretName in tickSecretNames: {
    name: secretName
    keyVaultUrl: 'https://${keyVaultName}${environment().suffixes.keyvaultDns}/secrets/${secretName}'
    identity: identity.id
  }
]

// The tick job's env: shared names and hosts, then its database URL by secretRef only. With pushSender
// expo the push switch, and the optional Expo access token by secretRef only (W14c); off, neither is set.
var tickEnv = concat(
  sharedEnv,
  [
    {
      name: 'COTRAINING_DATABASE_URL'
      secretRef: kvDbUrlJobs
    }
  ],
  pushSender == 'expo'
    ? [
        {
          name: 'COTRAINING_PUSH_SENDER'
          value: pushSender
        }
      ]
    : [],
  pushSender == 'expo' && !empty(expoAccessTokenSecretName)
    ? [
        {
          name: 'COTRAINING_EXPO_ACCESS_TOKEN'
          secretRef: expoAccessTokenSecretName
        }
      ]
    : []
)

// The media job's references and env (W14a, own lists since rework round 1 on the W14c base): its database
// URL as ct_jobs and the extra names, never the Expo access token or the push switch (infra/verify.mjs).
var mediaSecretNames = union([kvDbUrlJobs], keyVaultSecretNames)
var mediaSecretRefs = [
  for secretName in mediaSecretNames: {
    name: secretName
    keyVaultUrl: 'https://${keyVaultName}${environment().suffixes.keyvaultDns}/secrets/${secretName}'
    identity: identity.id
  }
]
var mediaEnv = concat(sharedEnv, [
  {
    name: 'COTRAINING_DATABASE_URL'
    secretRef: kvDbUrlJobs
  }
])

// The api's env: shared names and hosts, then secrets by secretRef only (infra/verify.mjs refuses a
// secret-named env entry with a value). An optional setting is emitted only when its parameter is set,
// so the code default applies otherwise. With devSignin off no dev sign-in variable is set (route 404).
// With spikeS2 off no spike variable is set (the S-2 handshake is refused).
var apiEnv = concat(
  sharedEnv,
  [
    {
      name: 'COTRAINING_DATABASE_URL'
      secretRef: kvDbUrlApi
    }
    {
      name: 'COTRAINING_JWT_SIGNING_KEY'
      secretRef: kvJwtSigningKey
    }
    {
      name: 'COTRAINING_ENVIRONMENT'
      value: 'hosted'
    }
  ],
  empty(jwtPreviousKeySecretName)
    ? []
    : [
        {
          name: 'COTRAINING_JWT_SIGNING_KEY_PREVIOUS'
          secretRef: jwtPreviousKeySecretName
        }
      ],
  empty(appleAudiences)
    ? []
    : [
        {
          name: 'COTRAINING_APPLE_AUDIENCES'
          value: appleAudiences
        }
      ],
  empty(googleAudiences)
    ? []
    : [
        {
          name: 'COTRAINING_GOOGLE_AUDIENCES'
          value: googleAudiences
        }
      ],
  empty(magicLinkBaseUrl)
    ? []
    : [
        {
          name: 'COTRAINING_MAGIC_LINK_BASE_URL'
          value: magicLinkBaseUrl
        }
      ],
  empty(jwtIssuer)
    ? []
    : [
        {
          name: 'COTRAINING_JWT_ISSUER'
          value: jwtIssuer
        }
      ],
  empty(forwardedAllowIps)
    ? []
    : [
        {
          name: 'COTRAINING_FORWARDED_ALLOW_IPS'
          value: forwardedAllowIps
        }
      ],
  devSignin == 'on'
    ? [
        {
          name: 'COTRAINING_DEV_SIGNIN'
          value: devSignin
        }
        {
          name: 'COTRAINING_DEV_SIGNIN_EMAILS'
          value: devSigninEmails
        }
        {
          name: 'COTRAINING_DEV_SIGNIN_ALLOW_HOSTED'
          value: devSigninAllowHosted
        }
      ]
    : [],
  devSignin == 'on' && !empty(devSigninPassphraseSecretName)
    ? [
        {
          name: 'COTRAINING_DEV_SIGNIN_PASSPHRASE'
          secretRef: devSigninPassphraseSecretName
        }
      ]
    : [],
  emailSender == 'acs'
    ? [
        {
          name: 'COTRAINING_EMAIL_SENDER'
          value: emailSender
        }
        {
          name: 'COTRAINING_EMAIL_SENDER_ADDRESS'
          value: emailSenderAddress
        }
      ]
    : [],
  emailSender == 'acs' && !empty(emailConnectionSecretName)
    ? [
        {
          name: 'COTRAINING_ACS_EMAIL_CONNECTION'
          secretRef: emailConnectionSecretName
        }
      ]
    : [],
  spikeS2 == 'on'
    ? [
        {
          name: 'COTRAINING_SPIKE_S2'
          value: spikeS2
        }
      ]
    : []
)

var userAssigned = {
  type: 'UserAssigned'
  userAssignedIdentities: {
    '${identity.id}': {}
  }
}

resource containerEnv 'Microsoft.App/managedEnvironments@2025-01-01' = {
  name: 'cae-cotraining'
  location: location
  tags: tags
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logs.properties.customerId
        sharedKey: logs.listKeys().primarySharedKey
      }
    }
  }
}

resource api 'Microsoft.App/containerApps@2025-01-01' = {
  name: 'ca-cotraining-api'
  location: location
  tags: tags
  identity: userAssigned
  properties: {
    environmentId: containerEnv.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        targetPort: 8000
        transport: 'auto'
        allowInsecure: false
      }
      secrets: apiSecretRefs
    }
    template: {
      containers: [
        {
          name: 'api'
          image: containerImage
          args: ['api']
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
          env: apiEnv
        }
      ]
      scale: {
        minReplicas: apiMinReplicas
        maxReplicas: 2
        rules: [
          {
            name: 'http'
            http: {
              metadata: {
                concurrentRequests: '50'
              }
            }
          }
        ]
      }
    }
  }
  dependsOn: [
    vaultSecretsRole
  ]
}

// Migrations before traffic: started by hand (deploy.yml mode migrate) after a deploy, never on a schedule.
// The image's command is replaced by alembic, run from /app where the Dockerfile puts alembic.ini.
// It signs in as the PostgreSQL admin login (database-url-admin), because ct_owner cannot create roles:
// a test-environment choice approved by David on 2026-12-22, to tighten before real users (W4 decision 3).
// Revision 0001 creates the five roles and sets their passwords from the COTRAINING_DB_PASSWORD_* variables.
resource migrateJob 'Microsoft.App/jobs@2025-01-01' = {
  name: 'caj-cotraining-migrate'
  location: location
  tags: tags
  identity: userAssigned
  properties: {
    environmentId: containerEnv.id
    configuration: {
      triggerType: 'Manual'
      replicaTimeout: 600
      replicaRetryLimit: 0
      manualTriggerConfig: {
        parallelism: 1
        replicaCompletionCount: 1
      }
      secrets: migrateSecretRefs
    }
    template: {
      containers: [
        {
          name: 'migrate'
          image: containerImage
          command: ['alembic']
          args: ['upgrade', 'head']
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
          env: [
            {
              name: 'COTRAINING_DATABASE_URL'
              secretRef: kvDbUrlAdmin
            }
            {
              name: 'COTRAINING_DB_PASSWORD_CT_OWNER'
              secretRef: kvRoleOwner
            }
            {
              name: 'COTRAINING_DB_PASSWORD_CT_API'
              secretRef: kvRoleApi
            }
            {
              name: 'COTRAINING_DB_PASSWORD_CT_JOBS'
              secretRef: kvRoleJobs
            }
            {
              name: 'COTRAINING_DB_PASSWORD_CT_ERASURE'
              secretRef: kvRoleErasure
            }
            {
              name: 'COTRAINING_DB_PASSWORD_CT_READONLY'
              secretRef: kvRoleReadonly
            }
          ]
        }
      ]
    }
  }
  dependsOn: [
    vaultSecretsRole
  ]
}

resource tickJob 'Microsoft.App/jobs@2025-01-01' = {
  name: 'caj-cotraining-tick'
  location: location
  tags: tags
  identity: userAssigned
  properties: {
    environmentId: containerEnv.id
    configuration: {
      triggerType: 'Schedule'
      replicaTimeout: 240
      replicaRetryLimit: 0
      scheduleTriggerConfig: {
        cronExpression: '*/5 * * * *'
        parallelism: 1
        replicaCompletionCount: 1
      }
      secrets: tickSecretRefs
    }
    template: {
      containers: [
        {
          name: 'tick'
          image: containerImage
          args: ['tick']
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
          env: tickEnv
        }
      ]
    }
  }
  dependsOn: [
    vaultSecretsRole
  ]
}

resource momentJob 'Microsoft.App/jobs@2025-01-01' = {
  name: 'caj-cotraining-moment'
  location: location
  tags: tags
  identity: userAssigned
  properties: {
    environmentId: containerEnv.id
    configuration: {
      triggerType: 'Event'
      replicaTimeout: 600
      replicaRetryLimit: 1
      eventTriggerConfig: {
        parallelism: 1
        replicaCompletionCount: 1
        scale: {
          minExecutions: 0
          maxExecutions: 8
          pollingInterval: 5
          rules: [
            {
              name: momentQueue
              type: 'azure-queue'
              metadata: {
                accountName: storage.name
                queueName: momentQueue
                queueLength: '1'
              }
              identity: identity.id
            }
          ]
        }
      }
      secrets: tickSecretRefs
    }
    template: {
      containers: [
        {
          name: 'moment'
          image: containerImage
          args: ['moment']
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          env: tickEnv
        }
      ]
    }
  }
  dependsOn: [
    vaultSecretsRole
    queueDataRole
    momentFiresQueue
  ]
}

resource mediaJob 'Microsoft.App/jobs@2025-01-01' = {
  name: 'caj-cotraining-media'
  location: location
  tags: tags
  identity: userAssigned
  properties: {
    environmentId: containerEnv.id
    configuration: {
      triggerType: 'Event'
      replicaTimeout: 300
      replicaRetryLimit: 1
      eventTriggerConfig: {
        parallelism: 1
        replicaCompletionCount: 1
        scale: {
          minExecutions: 0
          maxExecutions: 3
          pollingInterval: 10
          rules: [
            {
              name: mediaQueue
              type: 'azure-queue'
              metadata: {
                accountName: storage.name
                queueName: mediaQueue
                queueLength: '1'
              }
              identity: identity.id
            }
          ]
        }
      }
      // W14a (wp4-media-pipeline): the media job claims snaps as ct_jobs, with its own database wiring
      // and no push token.
      secrets: mediaSecretRefs
    }
    template: {
      containers: [
        {
          name: 'media'
          image: containerImage
          args: ['media']
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          env: mediaEnv
        }
      ]
    }
  }
  dependsOn: [
    vaultSecretsRole
    queueDataRole
    mediaJobsQueue
  ]
}

// ---------------------------------------------------------------------------------------------------
// Outputs: names and hosts only, never a secret
// ---------------------------------------------------------------------------------------------------

output apiFqdn string = api.properties.configuration.ingress.fqdn
output keyVaultName string = vault.name
output storageAccountName string = storage.name
output identityClientId string = identity.properties.clientId
output migrateJobName string = migrateJob.name
