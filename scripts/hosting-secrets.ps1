# David's hand step before the identity deploy (docs/DEPLOY.md "Identity, database and migrations"): generate
# the hosted API's secrets straight into the environment's Key Vault. Run it yourself, in your own PowerShell,
# signed in with `az login`. No agent runs it: every write lands in your Azure subscription.
#
#   pwsh -File scripts/hosting-secrets.ps1                          create what is missing
#   pwsh -File scripts/hosting-secrets.ps1 -DevPassphrase           also the dev sign-in passphrase (D8)
#   pwsh -File scripts/hosting-secrets.ps1 -Overwrite jwt-signing-key   regenerate a named secret
#
# What it writes, by Key Vault name (infra/main.bicep wires each one by secretRef):
#   db-password-ct-owner, -ct-api, -ct-jobs, -ct-erasure, -ct-readonly   one password per database role
#   jwt-signing-key                                                     the HS256 access-token key
#   dev-signin-passphrase                                               only with -DevPassphrase
#   database-url-api     the api's URL, as ct_api with db-password-ct-api
#   database-url-jobs    the tick job's URL, as ct_jobs with db-password-ct-jobs
#   database-url-admin   the migrate job's URL, as the admin login with pg-admin-password (the deploy writes that one)
# The three URLs are recomposed on every run and updated only when they differ. The role passwords bind when the
# migrate job first runs revision 0001 (deploy.yml mode migrate), which creates the roles and sets them.
#
# It is safe to run twice: a secret that exists is left as it is unless named in -Overwrite. It prints names and
# what it did, never a value; each value goes to az through a temporary file that is deleted at once, and is read
# back to confirm. Nothing is deployed and no role is granted: if you cannot write secrets in the vault, it stops
# and prints the role assignment command for you to run. It stops when the subscription is not
# AgentFabrikken-Central.

#Requires -Version 7.0

param(
  [string]$Subscription = 'AgentFabrikken-Central',
  [string]$ResourceGroup = 'rg-cotraining',
  [string]$PgServer = 'psql-cotraining',
  [string]$PgAdminLogin = 'ctadmin',
  [string]$Database = 'cotraining',
  [switch]$DevPassphrase,
  [string[]]$Overwrite = @()
)

$ErrorActionPreference = 'Stop'

# PowerShell names are case-insensitive: a function called Az would call itself instead of az.
function Step($text) { Write-Host "`n== $text" -ForegroundColor Cyan }
function Invoke-AzCli { $out = & az @args; if ($LASTEXITCODE -ne 0) { throw "az $($args -join ' ') failed" }; $out }

# Generated secrets: Key Vault name and length. Upper, lower and digits, each guaranteed, no shell-special
# character. The signing key is over signing_key_min_bytes (32), the passphrase over
# dev_signin_passphrase_min_chars (24).
$Generated = [ordered]@{
  'db-password-ct-owner'    = 32
  'db-password-ct-api'      = 32
  'db-password-ct-jobs'     = 32
  'db-password-ct-erasure'  = 32
  'db-password-ct-readonly' = 32
  'jwt-signing-key'         = 64
}
$Optional = [ordered]@{ 'dev-signin-passphrase' = 32 }
$ApiUrlName = 'database-url-api'
$AdminUrlName = 'database-url-admin'
$JobsUrlName = 'database-url-jobs'
$AdminPwName = 'pg-admin-password'

function New-RandomValue([int]$Length) {
  $sets = 'ABCDEFGHJKLMNPQRSTUVWXYZ', 'abcdefghijkmnopqrstuvwxyz', '23456789'
  $all = -join $sets
  $chars = foreach ($i in 1..$Length) { $all[[System.Security.Cryptography.RandomNumberGenerator]::GetInt32($all.Length)] }
  foreach ($k in 0..2) { $chars[$k] = $sets[$k][[System.Security.Cryptography.RandomNumberGenerator]::GetInt32($sets[$k].Length)] }
  -join $chars
}

# A secret's value, or $null when the vault has no active secret of that name. Never printed.
function Read-VaultSecret([string]$Name) {
  if (-not $script:Active.Contains($Name)) { return $null }
  $raw = Invoke-AzCli keyvault secret show --vault-name $script:Vault --name $Name --query value -o tsv
  if ($null -eq $raw) { return '' }
  (($raw -join "`n") -replace "`r", '').TrimEnd("`n")
}

# Printed, never run: granting a role is David's own act on his account.
function Show-GrantHint {
  $me = (Invoke-AzCli ad signed-in-user show --query id -o tsv).Trim()
  $vaultId = (Invoke-AzCli keyvault show --name $script:Vault --query id -o tsv).Trim()
  Write-Host "If you lack a role that writes secrets in $script:Vault, grant it yourself, wait a minute, and run this script again:"
  Write-Host "  az role assignment create --role 'Key Vault Secrets Officer' --assignee $me --scope $vaultId"
}

# The one write path: the value goes through a temporary file (never a command-line argument) that is
# deleted in finally, then is read back and compared case-sensitively.
function Set-VaultSecret([string]$Name, [string]$Value) {
  $tmp = New-TemporaryFile
  try {
    [System.IO.File]::WriteAllText($tmp.FullName, $Value)
    try {
      Invoke-AzCli keyvault secret set --vault-name $script:Vault --name $Name --file $tmp.FullName --encoding utf-8 -o none --only-show-errors | Out-Null
    } catch {
      Show-GrantHint
      throw "Writing $Name failed. Secrets written before it stay; run the script again after the fix."
    }
  } finally {
    Remove-Item $tmp.FullName -Force -ErrorAction SilentlyContinue
  }
  [void]$script:Active.Add($Name)
  $back = Read-VaultSecret $Name
  $same = $back -ceq $Value
  Remove-Variable back
  if (-not $same) { throw "read-back mismatch for $Name" }
}

# The SQLAlchemy URL, built in parts so no line of this file has the credential-URL shape.
function New-DatabaseUrl([string]$User, [string]$Value) {
  'postgresql+asyncpg://' + $User + ':' + [uri]::EscapeDataString($Value) + '@' + $script:PgHost + '/' + $Database + '?ssl=require'
}

Step 'Subscription'
Invoke-AzCli account set --subscription $Subscription | Out-Null
$sub = Invoke-AzCli account show --query '{id:id, name:name}' -o json | ConvertFrom-Json
if ($sub.name -ne 'AgentFabrikken-Central') { throw "Signed in to '$($sub.name)', not AgentFabrikken-Central. Stopping." }
Write-Host "$($sub.name) ($($sub.id))"

Step 'Overwrite names'
$known = @($Generated.Keys) + @($Optional.Keys)
foreach ($n in $Overwrite) {
  if ($known -notcontains $n) { throw "-Overwrite $n is not a secret this script generates ($($known -join ', ')). Nothing was written." }
  if ($n -like 'db-password-ct-*') {
    Write-Warning "$n will be regenerated. Revision 0001 bound that role's password on the first migrate run, and rerunning it does not rotate it: the role keeps the old password and the api's login breaks until the role is re-set. Rotation is not supported by this script."
  }
}
Write-Host $(if ($Overwrite.Count) { "will regenerate: $($Overwrite -join ', ')" } else { 'none' })

Step "Key Vault and PostgreSQL in $ResourceGroup"
$vaults = @(Invoke-AzCli keyvault list --resource-group $ResourceGroup --query '[].name' -o tsv | Where-Object { $_ -like 'kv-cotraining-*' })
if ($vaults.Count -ne 1) { throw "Expected one kv-cotraining-* vault in $ResourceGroup, found $($vaults.Count). Run the first deploy (docs/DEPLOY.md step 6) first." }
$script:Vault = $vaults[0].Trim()
$script:PgHost = (Invoke-AzCli postgres flexible-server show --resource-group $ResourceGroup --name $PgServer --query fullyQualifiedDomainName -o tsv).Trim()
Write-Host "vault $script:Vault, server $script:PgHost"

Step 'Access to the vault'
try {
  $names = @(Invoke-AzCli keyvault secret list --vault-name $script:Vault --query '[].name' -o tsv | ForEach-Object { $_.Trim() })
} catch {
  Show-GrantHint
  throw "You cannot list secrets in $script:Vault. Nothing was written."
}
$script:Active = [System.Collections.Generic.HashSet[string]]::new([string[]]$names)
$deleted = @(Invoke-AzCli keyvault secret list-deleted --vault-name $script:Vault --query '[].name' -o tsv | ForEach-Object { $_.Trim() })
$wanted = @($Generated.Keys) + $(if ($DevPassphrase -or $Overwrite -contains 'dev-signin-passphrase') { @($Optional.Keys) } else { @() }) + @($ApiUrlName, $JobsUrlName, $AdminUrlName)
foreach ($n in $wanted) {
  if ($deleted -contains $n -and -not $script:Active.Contains($n)) {
    throw "$n is soft-deleted in $script:Vault (purge protection is on). Recover it with: az keyvault secret recover --vault-name $script:Vault --name $n ; then run this script again. Nothing was written."
  }
}
if (-not $script:Active.Contains($AdminPwName)) { throw "$AdminPwName is not in $script:Vault: the deploy writes it. Run the first deploy (docs/DEPLOY.md step 6) first." }
Write-Host "ok  $($script:Active.Count) active secret(s)"

Step 'Generated secrets'
$toGenerate = [ordered]@{}
foreach ($k in $Generated.Keys) { $toGenerate[$k] = $Generated[$k] }
if ($DevPassphrase -or $Overwrite -contains 'dev-signin-passphrase') { foreach ($k in $Optional.Keys) { $toGenerate[$k] = $Optional[$k] } }
foreach ($n in $toGenerate.Keys) {
  $exists = $script:Active.Contains($n)
  if ($exists -and $Overwrite -notcontains $n) {
    Write-Host "unchanged    $n"
    continue
  }
  $value = New-RandomValue $toGenerate[$n]
  Set-VaultSecret $n $value
  Remove-Variable value
  Write-Host "$(if ($exists) { 'overwritten' } else { 'created    ' })  $n"
}

Step 'Database URLs (recomposed, set when absent or different)'
$urls = [ordered]@{
  $ApiUrlName   = @{ User = 'ct_api'; From = 'db-password-ct-api' }
  $JobsUrlName  = @{ User = 'ct_jobs'; From = 'db-password-ct-jobs' }
  $AdminUrlName = @{ User = $PgAdminLogin; From = $AdminPwName }
}
foreach ($n in $urls.Keys) {
  $rolePw = Read-VaultSecret $urls[$n].From
  $missing = -not $rolePw
  if ($missing) { throw "$($urls[$n].From) is empty or missing in $script:Vault; $n was not written." }
  $url = New-DatabaseUrl $urls[$n].User $rolePw
  Remove-Variable rolePw
  $current = Read-VaultSecret $n
  $existed = $null -ne $current
  $same = $existed -and ($current -ceq $url)
  Remove-Variable current
  if ($same) {
    Write-Host "unchanged    $n"
  } else {
    Set-VaultSecret $n $url
    Write-Host "$(if ($existed) { 'updated    ' } else { 'created    ' })  $n"
  }
  Remove-Variable url
}

Step 'Next, by hand (docs/DEPLOY.md "Identity, database and migrations")'
Write-Host @"
1. Image:    gh workflow run image ; then gh run watch   (the run summary names the tag)
2. What-if:  gh workflow run deploy -f mode=what-if -f image_tag=<tag>
             Expect the job caj-cotraining-migrate, the api's and the tick job's secret references.
3. Deploy:   gh workflow run deploy -f mode=deploy -f image_tag=<tag>   (may fail once on a new reference; run it again)
4. Migrate:  gh workflow run deploy -f mode=migrate   (its summary must read Succeeded)
5. Check:    an identity route answers without 503; with the dev sign-in on, POST /v1/auth/dev with a
             synthetic @example.test address answers a token pair.
"@
