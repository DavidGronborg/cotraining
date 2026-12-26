// Structural test of scripts/hosting-secrets.ps1. The script writes to Azure Key Vault, so it never runs
// here (no az call from an agent or the chain); this keeps its claims checked instead: every write goes
// through a temporary file and prints nothing, no output line names a value variable, the subscription
// guard and the existence check come before the first write, a role grant is only printed, and the script's
// Key Vault names equal the names infra/main.bicep wires, so the two cannot drift. When pwsh is on PATH the
// script must also parse.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const SCRIPT = join(ROOT, 'scripts', 'hosting-secrets.ps1');
const text = readFileSync(SCRIPT, 'utf8').replace(/\r\n/g, '\n');
const lines = text.split('\n');
const bicep = readFileSync(join(ROOT, 'infra', 'main.bicep'), 'utf8').replace(/\r\n/g, '\n');

// The script's variables that hold a secret value or something built from one.
const VALUE_VARS = /\$(value|current|back|rolePw|url|raw|chars|all)\b/i;
const OUTPUT = /\b(Write-Host|Write-Output|Write-Warning|Write-Error|Write-Information|Write-Verbose|throw)\b/;

/** Output lines that reference a value variable: [{ line, text }]. */
export function valueLeaks(scriptText) {
  return scriptText
    .replace(/\r\n/g, '\n')
    .split('\n')
    .map((t, i) => ({ line: i + 1, text: t }))
    .filter(({ text: t }) => !t.trim().startsWith('#') && OUTPUT.test(t) && VALUE_VARS.test(t));
}

test('every keyvault secret set writes from a file, prints nothing, and never takes --value', () => {
  const sets = lines.filter((l) => /keyvault secret set\b/.test(l) && !l.trim().startsWith('#'));
  assert.equal(sets.length, 1, 'one write path only');
  for (const l of sets) {
    assert.match(l, /--file\b/, l);
    assert.match(l, /-o none\b/, l);
    assert.doesNotMatch(l, /--value\b/, l);
  }
  assert.doesNotMatch(text, /--value\b/, 'a --value argument would put a secret on a command line');
});

test('the temporary file is removed in finally and the value is read back case-sensitively', () => {
  assert.match(text, /New-TemporaryFile/);
  assert.match(text, /finally\s*\{\s*\n\s*Remove-Item \$tmp\.FullName/);
  assert.match(text, /-ceq \$Value/);
});

test('no output line references a value variable', () => {
  assert.deepEqual(valueLeaks(text), []);
});

test('the leak check fires on a planted Write-Host of a value (in memory only)', () => {
  assert.equal(valueLeaks(`${text}\nWrite-Host $rolePw\n`).length, 1);
  assert.equal(valueLeaks('throw "bad $url"').length, 1);
  assert.equal(valueLeaks('Write-Host "created $n"').length, 0);
});

test('the subscription guard, the access probe and the existence check precede the first write', () => {
  const firstWrite = lines.findIndex((l) => /^\s*Set-VaultSecret\s+\$/.test(l));
  const guard = lines.findIndex((l) => /-ne 'AgentFabrikken-Central'.*throw/.test(l));
  const probe = lines.findIndex((l) => /keyvault secret list --vault-name/.test(l));
  const deleted = lines.findIndex((l) => /keyvault secret list-deleted/.test(l));
  const exists = lines.findIndex((l) => /\$exists -and \$Overwrite -notcontains/.test(l));
  for (const [name, at] of Object.entries({ guard, probe, deleted, exists })) {
    assert.ok(at >= 0 && at < firstWrite, `${name} (line ${at + 1}) is not before the first write (line ${firstWrite + 1})`);
  }
  assert.ok(firstWrite > 0);
});

test('a role grant is printed, never run', () => {
  const grants = lines.filter((l) => /role assignment create/.test(l) && !l.trim().startsWith('#'));
  assert.ok(grants.length >= 1, 'the grant hint is missing');
  for (const l of grants) {
    assert.match(l, /^\s*Write-Host "/, l);
    assert.doesNotMatch(l, /Invoke-AzCli|& az\b/, l);
  }
});

test("the script's Key Vault names equal main.bicep's, plus the optional dev passphrase", () => {
  const kvName = /^[a-z][a-z0-9-]+$/;
  const fromBicep = new Set(
    [...bicep.matchAll(/^var kv[A-Za-z]+ = '([^']+)'$/gm)].map((m) => m[1]).filter((n) => kvName.test(n)),
  );
  assert.equal(fromBicep.size, 8, 'main.bicep declares eight kv* names');
  const fromScript = new Set(
    [...text.matchAll(/'((?:db-password-ct-|database-url-|jwt-|dev-signin-)[a-z-]+)'/g)].map((m) => m[1]),
  );
  assert.deepEqual([...fromScript].sort(), [...fromBicep, 'dev-signin-passphrase'].sort());
});

test('no line has the credential-URL shape', () => {
  assert.doesNotMatch(text, /[a-z][a-z0-9+.-]*:\/\/[^\s:/@'"]+:[^\s@/'"]{3,}@/);
  assert.match(text, /'postgresql\+asyncpg:\/\/' \+ \$User \+ ':'/);
});

test('PowerShell parses the script', (t) => {
  const probe = spawnSync('pwsh', ['-NoProfile', '-Command', '$PSVersionTable.PSVersion.Major'], { encoding: 'utf8' });
  if (probe.error || probe.status !== 0) {
    t.skip('pwsh is not on PATH');
    return;
  }
  const parse = [
    '$errs = $null; $tokens = $null',
    `[void][System.Management.Automation.Language.Parser]::ParseFile($env:CT_SCRIPT, [ref]$tokens, [ref]$errs)`,
    'if ($errs.Count) { $errs | ForEach-Object { $_.Message }; exit 1 }',
  ].join('; ');
  const r = spawnSync('pwsh', ['-NoProfile', '-NonInteractive', '-Command', parse], {
    encoding: 'utf8',
    env: { ...process.env, CT_SCRIPT: SCRIPT },
  });
  assert.equal(r.status, 0, `${r.stdout}${r.stderr}`);
});
