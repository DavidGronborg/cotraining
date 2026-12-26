// Structural test of .github/workflows/deploy.yml. The repository has no remote, so the workflow cannot
// run here; this keeps its claims checked in the chain (like ci-workflow.test.mjs): it runs only when
// started by hand, its modes are what-if, deploy and migrate, migrate needs no tag, the migrate step reads
// no secret, names the one job, polls a bounded number of times, survives one failed status call and
// summarises only the execution name and status, and the admin password reaches only the What-if and
// Deploy steps, never a job-level or workflow-level env. Each rule has a planted mutation, in memory only,
// that shows the check reports it.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const text = readFileSync(join(ROOT, '.github', 'workflows', 'deploy.yml'), 'utf8').replace(/\r\n/g, '\n');

const PASSWORD_REF = /secrets\.PG_ADMIN_PASSWORD \}\}/g;

/** Every indented block under a line matching `re`, each up to the next line indented `indent` or less. */
function blocksAfter(workflow, re, indent) {
  const lines = workflow.split('\n');
  const out = [];
  lines.forEach((line, start) => {
    if (!re.test(line)) return;
    const block = [];
    for (const l of lines.slice(start + 1)) {
      if (l.trim() && l.length - l.trimStart().length <= indent) break;
      block.push(l);
    }
    out.push(block);
  });
  return out;
}

/** The block under the first line matching `re`. */
function blockAfter(workflow, re, indent) {
  const blocks = blocksAfter(workflow, re, indent);
  assert.ok(blocks.length > 0, `no line matching ${re}`);
  return blocks[0];
}

/**
 * Each step as { name, text }: from its `      - <key>:` line (name, uses, id, if, env, ...) to the next.
 * The name is the step's `name:` value, else its `uses:` value, else its first line.
 */
export function steps(workflow) {
  const out = [];
  let cur = null;
  for (const line of workflow.split('\n')) {
    if (/^ {6}- [A-Za-z_-]+:/.test(line)) {
      cur = { name: null, text: `${line}\n` };
      out.push(cur);
    } else if (cur && /^ {7,}|^$/.test(line)) {
      cur.text += `${line}\n`;
    } else {
      cur = null;
    }
  }
  for (const s of out) {
    const name = /^ {6}- name: (.+)$|^ {8}name: (.+)$/m.exec(s.text);
    const uses = /^ {6}- uses: (.+)$|^ {8}uses: (.+)$/m.exec(s.text);
    s.name = name ? (name[1] ?? name[2]) : uses ? (uses[1] ?? uses[2]) : s.text.split('\n')[0].trim();
  }
  return out;
}

/**
 * Where the admin password is referenced: the steps holding it, the lines of any job-level (`    env:`) or
 * workflow-level (`env:`) block holding it (those reach every step, Migrate included), and the total count.
 */
export function passwordHolders(workflow) {
  const holds = (t) => new RegExp(PASSWORD_REF.source).test(t);
  const shared = [...blocksAfter(workflow, /^ {4}env:$/, 4), ...blocksAfter(workflow, /^env:$/, 0)];
  return {
    steps: steps(workflow)
      .filter((s) => holds(s.text))
      .map((s) => s.name),
    jobEnv: shared.flat().filter(holds),
    total: (workflow.match(PASSWORD_REF) ?? []).length,
  };
}

/** Every rule of the Migrate step that does not hold, as a list of messages (empty when all hold). */
export function migrateProblems(workflow) {
  const s = steps(workflow).find((x) => /^Migrate\b/.test(x.name));
  if (!s) return ['no Migrate step'];
  const problems = [];
  const need = (ok, message) => {
    if (!ok) problems.push(message);
  };
  need(/if: \$\{\{ inputs\.mode == 'migrate' \}\}/.test(s.text), 'not gated on mode migrate');
  need(!/secrets\./.test(s.text), 'the step reads a secret');
  need(/caj-cotraining-migrate/.test(s.text), 'the step does not name caj-cotraining-migrate');
  need(/az containerapp job start\b/.test(s.text), 'the step does not start the job');
  need(/for _ in \$\(seq 1 \d+\); do/.test(s.text), 'the poll is not bounded');
  need(/"\$status" != "Succeeded"/.test(s.text), 'the step does not fail on a status other than Succeeded');
  const poll = /status="\$\(az containerapp job execution show[\s\S]*?\)"/.exec(s.text);
  need(poll && /\|\| true\)"$/.test(poll[0]), 'one failed status call aborts the poll (no || true)');
  const open = s.text.indexOf('{\n');
  const close = s.text.indexOf('$GITHUB_STEP_SUMMARY');
  const echoed =
    open >= 0 && close > open
      ? s.text
          .slice(open, close)
          .split('\n')
          .filter((l) => /^\s*echo /.test(l))
      : [];
  need(
    echoed.some((l) => l.includes('$execution')),
    'the summary does not name the execution',
  );
  for (const l of echoed) {
    need(!/\$(?!JOB\b|execution\b|\{status)/.test(l), `summary prints more than name and status: ${l.trim()}`);
  }
  need(!/-o json|--output json|printenv|\benv\b\s*$/m.test(s.text), 'the step prints more than the status');
  return problems;
}

/** A copy of `workflow` with the one occurrence of `from` replaced; refuses a plant that changes nothing. */
function plant(workflow, from, to) {
  assert.equal(workflow.split(from).length - 1, 1, `the plant target occurs once: ${from}`);
  const out = workflow.replace(from, to);
  assert.notEqual(out, workflow, 'the plant changed nothing');
  return out;
}

test('the only trigger is workflow_dispatch', () => {
  const keys = blockAfter(text, /^on:$/, 0)
    .map((l) => l.match(/^ {2}([a-z_]+):/)?.[1])
    .filter(Boolean);
  assert.deepEqual(keys, ['workflow_dispatch']);
});

test('mode options are exactly what-if, deploy and migrate, default what-if', () => {
  const mode = blockAfter(text, /^ {6}mode:$/, 6).map((l) => l.trim());
  const opts = mode.filter((l) => l.startsWith('- ')).map((l) => l.slice(2));
  assert.deepEqual(opts, ['what-if', 'deploy', 'migrate']);
  assert.ok(mode.includes('default: what-if'));
});

test('image_tag is optional (migrate ignores it)', () => {
  const tag = blockAfter(text, /^ {6}image_tag:$/, 6).map((l) => l.trim());
  assert.ok(tag.includes('required: false'), tag.join('\n'));
});

test('a step is found whatever key its first line has (id-first step, in memory)', () => {
  const planted = plant(
    text,
    '      - name: What-if\n',
    '      - id: leak\n        name: Leak\n        run: echo "${{ secrets.PG_ADMIN_PASSWORD }}"\n\n      - name: What-if\n',
  );
  const leak = steps(planted).find((s) => s.name === 'Leak');
  assert.ok(leak, 'the id-first step is not parsed');
  assert.match(leak.text, /secrets\.PG_ADMIN_PASSWORD/);
  assert.ok(passwordHolders(planted).steps.includes('Leak'));
});

test('the migrate step: gated, no secret, the one job, bounded poll, error-tolerant status, summary of name and status only', () => {
  assert.deepEqual(migrateProblems(text), []);
});

test('the migrate rules report each planted mutation (in memory)', () => {
  const cases = {
    'a secret in the step': plant(
      text,
      '          JOB: caj-cotraining-migrate\n',
      '          JOB: caj-cotraining-migrate\n          X: ${{ secrets.OTHER }}\n',
    ),
    'an unbounded poll': plant(text, 'for _ in $(seq 1 72); do', 'while true; do'),
    'json output': plant(text, '--query properties.status -o tsv', '--query properties -o json'),
    'no || true on the status call': plant(text, '-o tsv || true)"', '-o tsv)"'),
    'a summary printing another variable': plant(
      text,
      'echo "Job $JOB, execution $execution: ${status:-unknown}"',
      'echo "Job $JOB, execution $execution: ${status:-unknown} $RG"',
    ),
  };
  for (const [name, planted] of Object.entries(cases)) {
    assert.ok(migrateProblems(planted).length > 0, `not reported: ${name}`);
  }
});

test('What-if and Deploy stay gated on their modes and are the only holders of the password', () => {
  const all = steps(text);
  const whatIf = all.find((x) => x.name === 'What-if');
  const deploy = all.find((x) => x.name === 'Deploy');
  assert.match(whatIf.text, /if: \$\{\{ inputs\.mode == 'what-if' \}\}/);
  assert.match(deploy.text, /if: \$\{\{ inputs\.mode == 'deploy' \}\}/);
  assert.deepEqual(passwordHolders(text), { steps: ['What-if', 'Deploy'], jobEnv: [], total: 2 });
  const checks = all.filter((x) => /secrets\.PG_ADMIN_PASSWORD != ''/.test(x.text)).map((x) => x.name);
  assert.deepEqual(checks, ['Check the deploy inputs']);
});

test('the password check reports a planted job-level env entry and an extra holder step (in memory)', () => {
  const jobEnv = plant(
    text,
    '    env:\n      CT_IMAGE_TAG:',
    '    env:\n      PG_ADMIN_PASSWORD: ${{ secrets.PG_ADMIN_PASSWORD }}\n      CT_IMAGE_TAG:',
  );
  const atJob = passwordHolders(jobEnv);
  assert.equal(atJob.jobEnv.length, 1);
  assert.equal(atJob.total, 3);
  assert.deepEqual(atJob.steps, ['What-if', 'Deploy']);

  const extraStep = plant(
    text,
    '      - name: Migrate (start the job and wait)\n',
    '      - name: Extra\n        env:\n          PG_ADMIN_PASSWORD: ${{ secrets.PG_ADMIN_PASSWORD }}\n        run: true\n\n      - name: Migrate (start the job and wait)\n',
  );
  assert.deepEqual(passwordHolders(extraStep).steps, ['What-if', 'Deploy', 'Extra']);
});

test('the deployment outputs name the migrate job', () => {
  assert.match(text, /migrateJobName: migrateJobName\.value/);
});

test('no tab characters (YAML indents with spaces only)', () => {
  assert.ok(!text.includes('\t'));
});
