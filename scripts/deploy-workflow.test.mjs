// Structural test of .github/workflows/deploy.yml. The repository has no remote, so the workflow cannot
// run here; this keeps its claims checked in the chain (like ci-workflow.test.mjs): it runs only when
// started by hand, its modes are what-if, deploy and migrate, migrate needs no tag, the migrate step reads
// no secret, names the one job, polls a bounded number of times and summarises only the execution name and
// status, and the admin password reaches only the What-if and Deploy steps.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const text = readFileSync(join(ROOT, '.github', 'workflows', 'deploy.yml'), 'utf8').replace(/\r\n/g, '\n');
const lines = text.split('\n');

/** The indented block under the first line matching `re`, up to the next line indented `indent` or less. */
function blockAfter(re, indent) {
  const start = lines.findIndex((l) => re.test(l));
  assert.ok(start >= 0, `no line matching ${re}`);
  const block = [];
  for (const line of lines.slice(start + 1)) {
    if (line.trim() && line.length - line.trimStart().length <= indent) break;
    block.push(line);
  }
  return block;
}

/** Each step as { name, text }: from its `- name:` line to the next. */
function steps() {
  const out = [];
  let cur = null;
  for (const line of lines) {
    const m = /^ {6}- (?:name: (.+)|uses: (.+))$/.exec(line);
    if (m) {
      cur = { name: m[1] ?? m[2], text: `${line}\n` };
      out.push(cur);
    } else if (cur && /^ {7,}|^$/.test(line)) {
      cur.text += `${line}\n`;
    } else {
      cur = null;
    }
  }
  return out;
}

test('the only trigger is workflow_dispatch', () => {
  const keys = blockAfter(/^on:$/, 0)
    .map((l) => l.match(/^ {2}([a-z_]+):/)?.[1])
    .filter(Boolean);
  assert.deepEqual(keys, ['workflow_dispatch']);
});

test('mode options are exactly what-if, deploy and migrate, default what-if', () => {
  const mode = blockAfter(/^ {6}mode:$/, 6).map((l) => l.trim());
  const opts = mode.filter((l) => l.startsWith('- ')).map((l) => l.slice(2));
  assert.deepEqual(opts, ['what-if', 'deploy', 'migrate']);
  assert.ok(mode.includes('default: what-if'));
});

test('image_tag is optional (migrate ignores it)', () => {
  const tag = blockAfter(/^ {6}image_tag:$/, 6).map((l) => l.trim());
  assert.ok(tag.includes('required: false'), tag.join('\n'));
});

test('the migrate step: gated, no secret, the one job, bounded poll, summary of name and status only', () => {
  const s = steps().find((x) => /^Migrate\b/.test(x.name));
  assert.ok(s, 'no Migrate step');
  assert.match(s.text, /if: \$\{\{ inputs\.mode == 'migrate' \}\}/);
  assert.doesNotMatch(s.text, /secrets\./);
  assert.match(s.text, /caj-cotraining-migrate/);
  assert.match(s.text, /az containerapp job start\b/);
  assert.match(s.text, /for _ in \$\(seq 1 \d+\); do/, 'the poll is not bounded');
  assert.match(s.text, /"\$status" != "Succeeded"/);
  const summary = s.text.slice(s.text.indexOf('{\n'), s.text.indexOf('$GITHUB_STEP_SUMMARY'));
  const echoed = summary.split('\n').filter((l) => /^\s*echo /.test(l));
  assert.ok(echoed.some((l) => l.includes('$execution')), 'the summary does not name the execution');
  for (const l of echoed) assert.doesNotMatch(l, /\$(?!JOB\b|execution\b|\{status)/, `summary prints more than name and status: ${l}`);
  assert.doesNotMatch(s.text, /-o json|--output json|printenv|\benv\b\s*$/m, 'the step prints more than the status');
});

test('What-if and Deploy stay gated on their modes and are the only steps holding the password', () => {
  const all = steps();
  const whatIf = all.find((x) => x.name === 'What-if');
  const deploy = all.find((x) => x.name === 'Deploy');
  assert.match(whatIf.text, /if: \$\{\{ inputs\.mode == 'what-if' \}\}/);
  assert.match(deploy.text, /if: \$\{\{ inputs\.mode == 'deploy' \}\}/);
  const holders = all.filter((x) => /secrets\.PG_ADMIN_PASSWORD \}\}/.test(x.text)).map((x) => x.name);
  assert.deepEqual(holders, ['What-if', 'Deploy']);
  const checks = all.filter((x) => /secrets\.PG_ADMIN_PASSWORD != ''/.test(x.text)).map((x) => x.name);
  assert.deepEqual(checks, ['Check the deploy inputs']);
});

test('the deployment outputs name the migrate job', () => {
  assert.match(text, /migrateJobName: migrateJobName\.value/);
});

test('no tab characters (YAML indents with spaces only)', () => {
  assert.ok(!text.includes('\t'));
});
