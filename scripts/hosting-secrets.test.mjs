// Structural test of scripts/hosting-secrets.ps1. The script writes to Azure Key Vault, so it never runs
// here (no az call from an agent or the chain); this keeps its claims checked instead: every write goes
// through a temporary file and prints nothing, no output line names a value variable, the subscription
// guard and the existence check come before the first write, a role grant is only printed, and the script's
// Key Vault names equal the names infra/main.bicep wires, and its server, admin login and database defaults
// equal the template's, so the two cannot drift; each database URL is composed as its own role from its own
// password and is in the soft-deleted guard list. When pwsh is on PATH the script must also parse.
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

// The script's variables that hold a secret value or something built from one, plain ($url) or braced (${url}).
const VALUE_VARS = /\$\{?(value|current|back|rolePw|url|raw|chars|all)\b/i;
const OUTPUT = /\b(Write-Host|Write-Output|Write-Warning|Write-Error|Write-Information|Write-Verbose|throw)\b/;
// A line that is only a value variable, or only a string holding one, writes it to the output stream.
const BARE = /^\s*(\$\{?(value|current|back|rolePw|url|raw|chars|all)\}?|"[^"]*\$\{?(value|current|back|rolePw|url|raw|chars|all)\b[^"]*")\s*$/i;
const HERE_OPEN = /@["']\s*$/;
const HERE_CLOSE = /^["']@/;

/**
 * Lines that can print a value variable: [{ line, text }]. An output line (cmdlet or throw) naming one, a line
 * that is only one or only a string holding one, and any here-string body line naming one.
 */
export function valueLeaks(scriptText) {
  let inHere = false;
  const out = [];
  scriptText
    .replace(/\r\n/g, '\n')
    .split('\n')
    .forEach((t, i) => {
      let leak;
      if (inHere && HERE_CLOSE.test(t)) {
        inHere = false;
        leak = false;
      } else if (inHere) {
        leak = VALUE_VARS.test(t);
      } else {
        leak = !t.trim().startsWith('#') && ((OUTPUT.test(t) && VALUE_VARS.test(t)) || BARE.test(t));
        if (HERE_OPEN.test(t)) inHere = true;
      }
      if (leak) out.push({ line: i + 1, text: t });
    });
  return out;
}

/** The default of `[string]$<name> = '<value>'` in a script's param block, or null. */
function scriptDefault(scriptText, name) {
  const m = new RegExp(`^\\s*\\[string\\]\\$${name} = '([^']+)',?$`, 'm').exec(scriptText);
  return m ? m[1] : null;
}

/** The literal `name:` of the bicep resource `resource <symbol> '<type>' = {`, or null. */
function bicepResourceName(bicepText, symbol) {
  const m = new RegExp(`^resource ${symbol} '[^']+' = \\{\\n(?:  .*\\n)*?  name: '([^']+)'$`, 'm').exec(bicepText);
  return m ? m[1] : null;
}

/** The script's defaults that differ from the template's values (review F-m2): a list of messages. */
export function defaultDrift(scriptText, bicepText) {
  const expected = {
    PgServer: bicepResourceName(bicepText, 'postgres'),
    PgAdminLogin: /^param pgAdminLogin string = '([^']+)'$/m.exec(bicepText)?.[1] ?? null,
    Database: bicepResourceName(bicepText, 'postgresDatabase'),
  };
  return Object.entries(expected)
    .filter(([name, value]) => value === null || scriptDefault(scriptText, name) !== value)
    .map(([name, value]) => `$${name} default ${scriptDefault(scriptText, name)} differs from main.bicep's ${value}`);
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

test('the leak check fires on a bare value line, the braced form and a here-string body (in memory only)', () => {
  assert.equal(valueLeaks(`${text}\n$rolePw\n`).length, 1, 'a bare variable line');
  assert.equal(valueLeaks(`${text}\n  "pw: $rolePw"\n`).length, 1, 'a bare string holding one');
  assert.equal(valueLeaks(`${text}\nWrite-Host "created \${url}"\n`).length, 1, 'the braced form');
  assert.equal(valueLeaks(`${text}\nWrite-Host @"\nthe url is $url\n"@\n`).length, 1, 'a here-string body');
  assert.equal(valueLeaks(`${text}\n$x = @'\n$value\n'@\n`).length, 1, 'a single-quoted here-string body');
  assert.equal(valueLeaks('Write-Host @"\nno value here\n"@\n$n\n').length, 0, 'a clean here-string, a neutral line');
});

test("the script's server, admin login and database defaults equal main.bicep's", () => {
  assert.deepEqual(defaultDrift(text, bicep), []);
  assert.equal(scriptDefault(text, 'PgServer'), 'psql-cotraining');
});

test('the default comparison reports a planted drift in either file (in memory only)', () => {
  const from = "[string]$PgAdminLogin = '";
  assert.equal(text.split(from).length - 1, 1);
  const script = text.replace(from, `${from}x`);
  assert.notEqual(script, text);
  assert.equal(defaultDrift(script, bicep).length, 1);
  const db = "  name: 'cotraining'\n";
  assert.equal(bicep.split(db).length - 1, 1);
  const template = bicep.replace(db, "  name: 'cotraining-x'\n");
  assert.notEqual(template, bicep);
  assert.equal(defaultDrift(text, template).length, 1);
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
  assert.equal(fromBicep.size, 9, 'main.bicep declares nine kv* names');
  const fromScript = new Set(
    [...text.matchAll(/'((?:db-password-ct-|database-url-|jwt-|dev-signin-)[a-z-]+)'/g)].map((m) => m[1]),
  );
  assert.deepEqual([...fromScript].sort(), [...fromBicep, 'dev-signin-passphrase'].sort());
});

/** The script's `$<Name> = '<value>'` top-level assignments: { Name: value }. */
function scriptVars(scriptText) {
  const vars = {};
  for (const m of scriptText.matchAll(/^\$([A-Za-z]+) = '([^']+)'$/gm)) vars[m[1]] = m[2];
  return vars;
}

/**
 * The database URLs the script composes (review F-M1): { '<secret name>': { user, from } }, from the
 * `$urls = [ordered]@{ ... }` block, the key and the From resolved through the script's name variables. A
 * value that is a variable (`$PgAdminLogin`) stays as written.
 */
export function urlEntries(scriptText) {
  const t = scriptText.replace(/\r\n/g, '\n');
  const vars = scriptVars(t);
  const block = /^\$urls = \[ordered\]@\{\n([\s\S]*?)\n\}$/m.exec(t);
  if (!block) return {};
  const resolve = (s) => (s.startsWith('$') ? (vars[s.slice(1)] ?? s) : s.replace(/^'|'$/g, ''));
  const out = {};
  for (const line of block[1].split('\n')) {
    const m = /^\s*(\$[A-Za-z]+)\s*= @\{ User = ('[^']+'|\$[A-Za-z]+); From = ('[^']+'|\$[A-Za-z]+) \}$/.exec(line);
    if (m) out[resolve(m[1])] = { user: resolve(m[2]), from: resolve(m[3]) };
  }
  return out;
}

/** The URL names the `$urls` block composes that the soft-deleted guard's `$wanted` list lacks (review F-m1). */
export function unguardedUrls(scriptText) {
  const t = scriptText.replace(/\r\n/g, '\n');
  const wanted = /^\$wanted = .*$/m.exec(t)?.[0] ?? '';
  const block = /^\$urls = \[ordered\]@\{\n([\s\S]*?)\n\}$/m.exec(t)?.[1] ?? '';
  const keys = [...block.matchAll(/^\s*(\$[A-Za-z]+)\s*= @\{/gm)].map((m) => m[1]);
  return keys.filter((k) => !new RegExp(`\\${k}\\b`).test(wanted));
}

test('each database URL is composed as its own role from its own password (review F-M1)', () => {
  assert.deepEqual(urlEntries(text), {
    'database-url-api': { user: 'ct_api', from: 'db-password-ct-api' },
    'database-url-jobs': { user: 'ct_jobs', from: 'db-password-ct-jobs' },
    'database-url-admin': { user: '$PgAdminLogin', from: 'pg-admin-password' },
  });
});

test('the role check fails on a planted swap to the api role or password (in memory only)', () => {
  const jobsUser = "$JobsUrlName  = @{ User = 'ct_jobs';";
  assert.equal(text.split(jobsUser).length - 1, 1);
  const asApi = text.replace(jobsUser, "$JobsUrlName  = @{ User = 'ct_api';");
  assert.notEqual(asApi, text);
  assert.equal(urlEntries(asApi)['database-url-jobs'].user, 'ct_api');
  assert.notDeepEqual(urlEntries(asApi), urlEntries(text));
  const jobsFrom = "From = 'db-password-ct-jobs' }";
  assert.equal(text.split(jobsFrom).length - 1, 1);
  const apiPw = text.replace(jobsFrom, "From = 'db-password-ct-api' }");
  assert.notEqual(apiPw, text);
  assert.equal(urlEntries(apiPw)['database-url-jobs'].from, 'db-password-ct-api');
  const apiUser = "$ApiUrlName   = @{ User = 'ct_api';";
  assert.equal(text.split(apiUser).length - 1, 1);
  assert.equal(urlEntries(text.replace(apiUser, "$ApiUrlName   = @{ User = 'ct_jobs';"))['database-url-api'].user, 'ct_jobs');
});

test('every composed URL is in the soft-deleted guard list (review F-m1)', () => {
  assert.deepEqual(unguardedUrls(text), []);
  assert.equal(Object.keys(urlEntries(text)).length, 3);
});

test('the guard-list check fails when a URL is dropped from $wanted (in memory only)', () => {
  const from = '@($ApiUrlName, $JobsUrlName, $AdminUrlName)';
  assert.equal(text.split(from).length - 1, 1);
  const dropped = text.replace(from, '@($ApiUrlName, $AdminUrlName)');
  assert.notEqual(dropped, text);
  assert.deepEqual(unguardedUrls(dropped), ['$JobsUrlName']);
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
