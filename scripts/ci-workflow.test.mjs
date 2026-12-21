// Structural test of .github/workflows/ci.yml. The repository has no remote, so the workflow cannot
// run here; this keeps its claims checked in the chain: it runs `node scripts/check.mjs --full` on push
// and pull request, installs Bicep first, reads no secret or variable, keeps the job token read-only and
// unpersisted, and pins every action to a commit SHA.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const text = readFileSync(join(ROOT, '.github', 'workflows', 'ci.yml'), 'utf8').replace(/\r\n/g, '\n');
const lines = text.split('\n');

test('triggers on push and pull_request', () => {
  const start = lines.indexOf('on:');
  assert.ok(start >= 0, 'no top-level on: block');
  const block = [];
  for (const line of lines.slice(start + 1)) {
    if (/^\S/.test(line)) break;
    block.push(line);
  }
  const keys = block.map((l) => l.match(/^ {2}([a-z_]+):/)?.[1]).filter(Boolean);
  assert.deepEqual(keys.sort(), ['pull_request', 'push']);
});

test('runs node scripts/check.mjs --full, after installing Bicep', () => {
  const run = lines.findIndex((l) => l.trim() === 'run: node scripts/check.mjs --full');
  assert.ok(run >= 0, 'no run: node scripts/check.mjs --full line');
  const bicep = lines.findIndex((l) => /^\s*run: az bicep install\b/.test(l));
  assert.ok(bicep >= 0 && bicep < run, 'Bicep is not installed before the check');
});

test('reads no secret and no repository variable', () => {
  assert.ok(!text.includes('secrets.'), 'ci.yml references a secret');
  assert.ok(!text.includes('vars.'), 'ci.yml references a repository variable');
});

test('the token is read-only: top-level permissions are exactly contents: read, and no job widens them', () => {
  const start = lines.indexOf('permissions:');
  assert.ok(start >= 0, 'no top-level permissions: block');
  const block = [];
  for (const line of lines.slice(start + 1)) {
    if (/^\S/.test(line)) break;
    if (line.trim()) block.push(line.trim());
  }
  assert.deepEqual(block, ['contents: read']);
  assert.equal(lines.filter((l) => /^\s*permissions:/.test(l)).length, 1, 'a job sets its own permissions');
});

test('checkout does not persist the job token', () => {
  const checkout = lines.findIndex((l) => /uses: actions\/checkout@/.test(l));
  assert.ok(checkout >= 0, 'no actions/checkout step');
  assert.equal(lines[checkout + 1]?.trim(), 'with:');
  assert.equal(lines[checkout + 2]?.trim(), 'persist-credentials: false');
});

test('every action is pinned to a 40-hex commit SHA with its release tag', () => {
  const uses = lines.filter((l) => /^\s*-?\s*uses:/.test(l));
  assert.ok(uses.length > 0);
  for (const l of uses) assert.match(l, /uses: [\w.-]+\/[\w.-]+@[0-9a-f]{40} # v\d+\.\d+\.\d+$/, l);
});

test('no tab characters (YAML indents with spaces only)', () => {
  assert.ok(!text.includes('\t'));
});
