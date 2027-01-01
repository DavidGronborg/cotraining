// Tests for scripts/secret-scan.mjs. Every fake secret is assembled at runtime from fragments, so this
// file holds no secret-shaped literal and passes the scan it tests. The negative controls run in
// throwaway git repositories under the OS temp directory, never in this work tree.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { copyFileSync, mkdtempSync, rmSync, writeFileSync, mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { after, describe, test } from 'node:test';
import { fileURLToPath } from 'node:url';

import { ALLOWLIST, RULES, allowedBy, redact, scanText, staleEntries } from './secret-scan.mjs';

const SCANNER = join(resolve(dirname(fileURLToPath(import.meta.url))), 'secret-scan.mjs');

// Synthetic fakes, one per rule. None is a real credential; each only has the shape a rule looks for.
const pad = (s, n, c = '0') => s.padEnd(n, c);
const FAKE = {
  'aws-access-key-id': 'AK' + 'IA' + pad('SYNTHETIC', 16),
  'private-key': '-----BEGIN ' + 'RSA PRIVATE' + ' KEY-----',
  'github-token': 'gh' + 'p_' + pad('Synthetic', 36, 'x'),
  'slack-token': 'xo' + 'xb-' + 'synthetic-0000',
  'api-secret-key': 's' + 'k-' + pad('synthetic', 24, 'x'),
  'azure-account-key': 'Account' + 'Key=' + pad('c3ludGhldGlj', 44, 'A'),
  jwt: ['ey' + 'JhbGciOiJub25lIn0', 'ey' + 'JzdWIiOiJzeW50aGV0aWMifQ', 'c3ludGhldGljLXNpZw'].join('.'),
  'url-credentials': 'postgres://' + 'user-synthetic-a' + ':' + 'synthetic-pw' + '@localhost/db',
  'generic-assignment': 'api_' + 'key = "' + 'Synthetic-' + '0123456789' + '"',
};

const tmpDirs = [];
after(() => {
  for (const d of tmpDirs) rmSync(d, { recursive: true, force: true });
});

function tempRepo() {
  const dir = mkdtempSync(join(tmpdir(), 'secret-scan-'));
  tmpDirs.push(dir);
  const g = (...argv) => {
    const r = spawnSync('git', ['-C', dir, ...argv], { encoding: 'utf8' });
    assert.equal(r.status, 0, `git ${argv.join(' ')}: ${r.stderr}`);
    return r.stdout;
  };
  g('init', '-q');
  g('config', 'user.name', 'user-synthetic-a');
  g('config', 'user.email', 'user-synthetic-a@example.invalid');
  g('config', 'core.autocrlf', 'false');
  g('config', 'commit.gpgsign', 'false');
  g('config', 'core.hooksPath', join(dir, '.no-hooks'));
  return { dir, g };
}

function runScanner(root) {
  const r = spawnSync(process.execPath, [SCANNER, '--root', root], { encoding: 'utf8' });
  return { code: r.status, out: `${r.stdout}${r.stderr}` };
}

describe('scanText', () => {
  test('every rule has a sample, and each sample is flagged by its rule on its line', () => {
    assert.deepEqual(Object.keys(FAKE).sort(), RULES.map(([id]) => id).sort());
    for (const [rule, value] of Object.entries(FAKE)) {
      const text = `first line\r\nsecond line\r\nconst x = ${value}\n`;
      const found = scanText('sample.txt', text).filter((f) => f.rule === rule);
      assert.deepEqual(found, [{ path: 'sample.txt', line: 3, rule }], rule);
    }
  });

  test('the placeholder, secret references and lockfile hashes are not flagged', () => {
    const integrity = '"integrity": "sha512-' + pad('c3ludGhldGlj', 86, 'Q') + '=="';
    const cases = [
      ['infra/compose.yaml', '      POSTGRES_PASSWORD: dev-only-not-a-secret\n'],
      ['.github/workflows/x.yml', '          password: "${{ secrets.PG_ADMIN_PASSWORD }}"\n'],
      ['.github/workflows/x.yml', '          PG_ADMIN_PASSWORD: ${{ secrets.PG_ADMIN_PASSWORD }}\n'],
      ['infra/main.bicep', '    administratorLoginPassword: pgAdminPassword\n'],
      ['package-lock.json', `      ${integrity},\n`],
      ['docs/x.md', 'The token: see the settings page for where it lives.\n'],
    ];
    for (const [path, text] of cases) assert.deepEqual(scanText(path, text), [], `${path}: ${text}`);
  });

  test('a credential URL in a lockfile is flagged (no path entry silences every rule)', () => {
    const line = `      "resolved": "https://${'user-synthetic-a'}:${'synthetic-pw'}@registry.example.invalid/pkg.tgz",\n`;
    for (const path of ['package-lock.json', 'services/api/uv.lock', 'other.json']) {
      assert.deepEqual(scanText(path, line), [{ path, line: 1, rule: 'url-credentials' }], path);
    }
  });

  test('without its allowlist entry the placeholder is flagged', () => {
    const rest = ALLOWLIST.filter((e) => e.match !== 'dev-only-not-a-secret');
    const found = scanText('infra/compose.yaml', '      POSTGRES_PASSWORD: dev-only-not-a-secret\n', rest);
    assert.deepEqual(found, [{ path: 'infra/compose.yaml', line: 1, rule: 'generic-assignment' }]);
  });

  test('redact keeps four characters and the length, never the value', () => {
    const value = FAKE['aws-access-key-id'];
    const shown = redact(value);
    assert.ok(!shown.includes(value));
    assert.ok(shown.startsWith(value.slice(0, 4)) && shown.includes(`(${value.length} chars)`));
  });
});

describe('allowlist', () => {
  test('every entry has a kind, a match and a non-empty reason; a path entry names its rules', () => {
    const ids = new Set(RULES.map(([id]) => id));
    for (const e of ALLOWLIST) {
      assert.ok(e.kind === 'value' || e.kind === 'path', JSON.stringify(e));
      assert.ok(typeof e.match === 'string' && e.match.length > 0, JSON.stringify(e));
      assert.ok(typeof e.reason === 'string' && e.reason.trim().length > 0, JSON.stringify(e));
      if (e.kind === 'path') assert.ok(Array.isArray(e.rules) && e.rules.length > 0, JSON.stringify(e));
      for (const r of e.rules ?? []) assert.ok(ids.has(r), `unknown rule ${r} in ${JSON.stringify(e)}`);
    }
  });

  test('a path entry covers only the rules it names, and none without a rules list', () => {
    const scoped = { kind: 'path', match: 'a.lock', rules: ['jwt'], reason: 'r' };
    const bare = { kind: 'path', match: 'a.lock', reason: 'r' };
    const jwt = { path: 'a.lock', line: 1, rule: 'jwt', match: 'm' };
    const url = { path: 'a.lock', line: 1, rule: 'url-credentials', match: 'm' };
    assert.equal(allowedBy(jwt, [scoped]), scoped);
    assert.equal(allowedBy(url, [scoped]), null);
    assert.equal(allowedBy({ ...jwt, path: 'b.lock' }, [scoped]), null);
    assert.equal(allowedBy(jwt, [bare]), null);
  });

  test('the Expo access-token entry allows the quoted constant line, never a value assigned to the variable', () => {
    const name = 'COTRAINING_EXPO_' + 'ACCESS_TOKEN';
    const value = 'Synthetic-' + '0123456789ab';
    const constant = `ACCESS_TOKEN_ENV = "${name}"\n`;
    assert.deepEqual(scanText('services/api/x.py', constant), []);
    const without = ALLOWLIST.filter((e) => e.match !== `ACCESS_TOKEN_ENV = "${name}"`);
    assert.equal(without.length, ALLOWLIST.length - 1);
    assert.deepEqual(scanText('services/api/x.py', constant, without), [
      { path: 'services/api/x.py', line: 1, rule: 'generic-assignment' },
    ]);
    const assignments = [`${name}=${value}\n`, `${name} = "${value}"\n`, `"${name}": "${value}"\n`, `  ${name}: ${value}\n`];
    for (const text of assignments) {
      assert.deepEqual(scanText('deploy.env', text), [{ path: 'deploy.env', line: 1, rule: 'generic-assignment' }], text);
    }
  });

  test('an entry that applies to nothing is stale', () => {
    const value = { kind: 'value', match: 'x', reason: 'r' };
    const path = { kind: 'path', match: 'a.lock', rules: ['jwt'], reason: 'r' };
    assert.deepEqual(staleEntries([value, path], new Set(), new Set()), [value, path]);
    assert.deepEqual(staleEntries([value, path], new Set(), new Set(['a.lock'])), [value, path]);
    assert.deepEqual(staleEntries([value, path], new Set([value, path]), new Set(['a.lock'])), []);
  });
});

describe('negative controls in a temp repository', () => {
  test('a planted fake in a tracked file fails the scan, and passes once removed', () => {
    const { dir, g } = tempRepo();
    const fake = FAKE['aws-access-key-id'];
    mkdirSync(join(dir, 'config'));
    writeFileSync(join(dir, 'config', 'settings.txt'), `region = local\naws_key_id = ${fake}\n`);
    g('add', '.');
    const planted = runScanner(dir);
    assert.equal(planted.code, 1, planted.out);
    assert.match(planted.out, /config\/settings\.txt:2 aws-access-key-id/);
    assert.ok(!planted.out.includes(fake), 'the scanner printed the planted value');

    writeFileSync(join(dir, 'config', 'settings.txt'), 'region = local\n');
    g('add', '.');
    const clean = runScanner(dir);
    assert.equal(clean.code, 0, clean.out);
    assert.match(clean.out, / 0 findings/);
  });

  test('a planted fake only in the staged diff fails the scan, and passes once unstaged', () => {
    const { dir, g } = tempRepo();
    writeFileSync(join(dir, 'notes.txt'), 'clean\n');
    g('add', '.');
    g('commit', '-q', '-m', 'clean');
    writeFileSync(join(dir, 'notes.txt'), `clean\n${FAKE['private-key']}\n`);
    g('add', '.');
    writeFileSync(join(dir, 'notes.txt'), 'clean\n'); // the working tree is clean again; only the index holds it
    const staged = runScanner(dir);
    assert.equal(staged.code, 1, staged.out);
    assert.match(staged.out, /notes\.txt \(staged\):2 private-key/);

    g('reset', '-q');
    const clean = runScanner(dir);
    assert.equal(clean.code, 0, clean.out);
  });

  test('on its own repository a stale allowlist entry fails the scan end to end', () => {
    // A copy of the scanner inside a temp repo treats that repo as its own, so the stale check runs.
    const { dir, g } = tempRepo();
    mkdirSync(join(dir, 'scripts'));
    const copy = join(dir, 'scripts', 'secret-scan.mjs');
    copyFileSync(SCANNER, copy);
    // Each value entry quoted under a secret-named key: one finding per entry, each suppressed.
    const used = ALLOWLIST.filter((e) => e.kind === 'value').map((e) => `password = "${e.match}"`);
    writeFileSync(join(dir, 'config.txt'), `${used.join('\n')}\n`);
    g('add', 'config.txt');
    const own = (cwdRoot) => spawnSync(process.execPath, [copy, ...cwdRoot], { encoding: 'utf8' });
    const ok = own([]);
    assert.equal(ok.status, 0, `${ok.stdout}${ok.stderr}`);
    assert.doesNotMatch(ok.stdout, /stale/);

    writeFileSync(join(dir, 'config.txt'), `${used.slice(1).join('\n')}\n`);
    g('add', 'config.txt');
    const stale = own(['--root', dir]);
    assert.equal(stale.status, 1, `${stale.stdout}${stale.stderr}`);
    assert.match(stale.stdout, /stale allowlist entry value /);
    assert.match(stale.stdout, / 0 findings/);
  });

  test('an unknown flag exits 2', () => {
    const r = spawnSync(process.execPath, [SCANNER, '--nope'], { encoding: 'utf8' });
    assert.equal(r.status, 2);
  });
});
