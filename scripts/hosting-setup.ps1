# David's hand steps 1 to 3 of docs/DEPLOY.md as one script: the GitHub repository, rg-cotraining, the
# deploy identity (OIDC) with its two role assignments, and the GitHub environment, variables and secret.
# Run it yourself, in your own PowerShell, signed in with `az login` and `gh auth login`. No agent runs it:
# every step creates something on your accounts.
#
#   pwsh -File scripts/hosting-setup.ps1 -Owner DavidGronborg
#
# It is safe to run twice: each step reuses what already exists. It stops before anything is created
# when the role definition ids written in infra/main.bicep differ from Azure's, or when the subscription
# is not AgentFabrikken-Central. The PostgreSQL admin password is generated here, piped into the GitHub
# secret and printed or written nowhere else. Nothing is deployed: the image and deploy workflows are the next steps,
# which the script prints at the end.

#Requires -Version 7.0

param(
  [Parameter(Mandatory = $true)][string]$Owner,
  [string]$Repo = 'cotraining',
  [string]$Subscription = 'AgentFabrikken-Central',
  [string]$ResourceGroup = 'rg-cotraining',
  [string]$Location = 'swedencentral'
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Full = "$Owner/$Repo"
$AppName = 'gh-cotraining-deploy'

# PowerShell names are case-insensitive: a function called Az would call itself instead of az.
function Step($text) { Write-Host "`n== $text" -ForegroundColor Cyan }
function Invoke-AzCli { $out = & az @args; if ($LASTEXITCODE -ne 0) { throw "az $($args -join ' ') failed" }; $out }
function Invoke-GhCli { $out = & gh @args; if ($LASTEXITCODE -ne 0) { throw "gh $($args -join ' ') failed" }; $out }

Step 'Subscription'
Invoke-AzCli account set --subscription $Subscription | Out-Null
$sub = Invoke-AzCli account show --query '{id:id, tenant:tenantId, name:name}' -o json | ConvertFrom-Json
if ($sub.name -ne 'AgentFabrikken-Central') { throw "Signed in to '$($sub.name)', not AgentFabrikken-Central. Stopping." }
Write-Host "$($sub.name) ($($sub.id))"

Step 'Role definition ids in infra/main.bicep'
$bicep = Get-Content (Join-Path $Root 'infra/main.bicep') -Raw
$roles = [ordered]@{
  'Storage Blob Data Contributor'  = 'roleStorageBlobDataContributor'
  'Storage Queue Data Contributor' = 'roleStorageQueueDataContributor'
  'Key Vault Secrets User'         = 'roleKeyVaultSecretsUser'
}
$roleIds = @()
foreach ($name in $roles.Keys) {
  $actual = (Invoke-AzCli role definition list --name $name --query '[0].name' -o tsv).Trim()
  $m = [regex]::Match($bicep, "var $($roles[$name]) = '([0-9a-f-]+)'")
  if (-not $m.Success) { throw "infra/main.bicep has no var $($roles[$name])." }
  if ($m.Groups[1].Value -ne $actual) {
    throw "$name is $actual in Azure but $($m.Groups[1].Value) in infra/main.bicep. Fix the template first; nothing was created."
  }
  Write-Host "ok  $name $actual"
  $roleIds += $actual
}

Step "GitHub repository $Full (private)"
if ((git -C $Root remote) -contains 'origin') {
  Write-Host "origin is already $(git -C $Root remote get-url origin)"
} else {
  Invoke-GhCli repo create $Full --private --source $Root --remote origin --push | Out-Null
  Write-Host "created and pushed main"
}

Step "Resource group $ResourceGroup"
$decommission = (Get-Date).AddDays(90).ToString('yyyy-MM-dd')
Invoke-AzCli group create --name $ResourceGroup --location $Location --tags `
  af-project=cotraining af-env=demo af-billed-to=dsg-it "af-decommission=$decommission" -o none
$scope = "/subscriptions/$($sub.id)/resourceGroups/$ResourceGroup"
Write-Host "$scope (af-decommission $decommission)"

Step "Deploy identity $AppName (OIDC, no client secret)"
$appId = (Invoke-AzCli ad app list --display-name $AppName --query '[0].appId' -o tsv)
if (-not $appId) { $appId = (Invoke-AzCli ad app create --display-name $AppName --query appId -o tsv) }
$appId = $appId.Trim()
$spId = (Invoke-AzCli ad sp list --filter "appId eq '$appId'" --query '[0].id' -o tsv)
if (-not $spId) { $spId = (Invoke-AzCli ad sp create --id $appId --query id -o tsv) }
$spId = $spId.Trim()
# GitHub presents one of two subject formats: the classic name form, or the form with the owner's and the
# repository's immutable ids, which this repository uses (seen in the first deploy run, 2026-12-21). Trust both.
$ownerId = (Invoke-GhCli api "repos/$Full" --jq '.owner.id').Trim()
$repoId = (Invoke-GhCli api "repos/$Full" --jq '.id').Trim()
$subjects = [ordered]@{
  'github-hosted'     = "repo:${Full}:environment:hosted"
  'github-hosted-ids' = "repo:$Owner@$ownerId/$Repo@${repoId}:environment:hosted"
}
foreach ($credName in $subjects.Keys) {
  $subject = $subjects[$credName]
  $existing = Invoke-AzCli ad app federated-credential list --id $appId --query "[?subject=='$subject'].name" -o tsv | Where-Object { $_ }
  if (-not $existing) {
    $cred = New-TemporaryFile
    @{ name = $credName; issuer = 'https://token.actions.githubusercontent.com'; subject = $subject; audiences = @('api://AzureADTokenExchange') } |
      ConvertTo-Json | Set-Content $cred
    Invoke-AzCli ad app federated-credential create --id $appId --parameters "@$cred" -o none
    Remove-Item $cred
  }
  Write-Host "app $appId, federated subject $subject"
}

Step 'Role assignments, scoped to the resource group only'
function Assigned($role) {
  # No parentheses in an unquoted argument: az is az.cmd, and cmd.exe parses `length(@)` as a block.
  [bool](Invoke-AzCli role assignment list --assignee $spId --role $role --scope $scope --query '[].id' -o tsv | Where-Object { $_ })
}
if (-not (Assigned 'Contributor')) {
  Invoke-AzCli role assignment create --assignee-object-id $spId --assignee-principal-type ServicePrincipal `
    --role Contributor --scope $scope -o none
}
# Role Based Access Control Administrator, allowed to assign or remove only the template's three roles.
$guids = $roleIds -join ', '
$condition = "((!(ActionMatches{'Microsoft.Authorization/roleAssignments/write'})) OR " +
  "(@Request[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAnyValues:GuidEquals {$guids})) AND " +
  "((!(ActionMatches{'Microsoft.Authorization/roleAssignments/delete'})) OR " +
  "(@Resource[Microsoft.Authorization/roleAssignments:RoleDefinitionId] ForAnyOfAnyValues:GuidEquals {$guids}))"
if (-not (Assigned 'Role Based Access Control Administrator')) {
  Invoke-AzCli role assignment create --assignee-object-id $spId --assignee-principal-type ServicePrincipal `
    --role 'Role Based Access Control Administrator' --scope $scope `
    --condition $condition --condition-version 2.0 -o none
}
Write-Host 'Contributor + constrained RBAC Administrator'

Step 'GitHub environment, variables and secret'
Invoke-GhCli api -X PUT "repos/$Full/environments/hosted" --silent
Invoke-GhCli variable set AZURE_CLIENT_ID --body $appId -R $Full
Invoke-GhCli variable set AZURE_TENANT_ID --body $sub.tenant -R $Full
Invoke-GhCli variable set AZURE_SUBSCRIPTION_ID --body $sub.id -R $Full
Invoke-GhCli variable set AZURE_RESOURCE_GROUP --body $ResourceGroup -R $Full
$secretSet = (Invoke-GhCli secret list -R $Full --json name --jq '.[].name') -contains 'PG_ADMIN_PASSWORD'
if ($secretSet) {
  Write-Host 'PG_ADMIN_PASSWORD already set; left as it is'
} else {
  # Upper, lower and digits, each guaranteed: meets PostgreSQL's three-of-four rule with no shell-special character.
  $sets = 'ABCDEFGHJKLMNPQRSTUVWXYZ', 'abcdefghijkmnopqrstuvwxyz', '23456789'
  $all = -join $sets
  $chars = foreach ($i in 1..32) { $all[[System.Security.Cryptography.RandomNumberGenerator]::GetInt32($all.Length)] }
  foreach ($k in 0..2) { $chars[$k] = $sets[$k][[System.Security.Cryptography.RandomNumberGenerator]::GetInt32($sets[$k].Length)] }
  $pw = -join $chars
  gh secret set PG_ADMIN_PASSWORD -R $Full --body $pw | Out-Null
  $ok = $LASTEXITCODE -eq 0
  Remove-Variable pw, chars
  if (-not $ok) { throw 'gh secret set failed' }
  Write-Host 'PG_ADMIN_PASSWORD generated and stored in GitHub only'
}

Step 'Next, by hand'
Write-Host @"
1. Budget alert: in the portal, $ResourceGroup > Budgets, 200 DKK a month.
2. Image:   gh workflow run image -R $Full ; then gh run watch -R $Full
            The run summary names the tag. Make the package public once:
            https://github.com/users/$Owner/packages/container/cotraining-api/settings
3. What-if: gh workflow run deploy -R $Full -f mode=what-if -f image_tag=<tag>
            Check the resource list and the three role assignments (docs/DEPLOY.md step 6).
4. Deploy:  gh workflow run deploy -R $Full -f mode=deploy -f image_tag=<tag>
5. Paste the deploy run's apiFqdn output to Claude, for the TestFlight build's API address.
"@
