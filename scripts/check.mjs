#!/usr/bin/env node
// The one verification entry point for this repository.
//
//   node scripts/check.mjs              same as --fast
//   node scripts/check.mjs --fast       lint, format, types, tests, clock/random guard + literal scan, contracts
//   node scripts/check.mjs --full       --fast, then the compose smoke (six services healthy, /health 200)
//   node scripts/check.mjs --keep-going run every step and fail at the end instead of at the first failure
//
// Zero dependencies. Resolves the repository root from this file, never from the cwd. Every argument
// list is a constant; `uv` and `docker` are spawned directly and Node scripts as `node <script>`, never
// through a shell.
import { spawnSync } from 'node:child_process';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const API = join(ROOT, 'services', 'api');
const COMPOSE = join(ROOT, 'infra', 'compose.yaml');
const API_HEALTH = 'http://127.0.0.1:4710/health';

const args = new Set(process.argv.slice(2));
const known = new Set(['--fast', '--full', '--keep-going']);
for (const a of args) {
  if (!known.has(a)) {
    console.error(`check: unknown flag ${a} (use --fast, --full, --keep-going)`);
    process.exit(2);
  }
}
const full = args.has('--full');
const keepGoing = args.has('--keep-going');

function spawnStep(cmd, argv, cwd) {
  return () => {
    const r = spawnSync(cmd, argv, { cwd, stdio: 'inherit' });
    if (r.error) throw r.error;
    return r.status === 0;
  };
}

const uv = (...argv) => spawnStep('uv', argv, API);

const FAST = [
  ['uv sync', uv('sync', '--frozen', '--quiet')],
  ['ruff check', uv('run', '--frozen', 'ruff', 'check')],
  ['ruff format', uv('run', '--frozen', 'ruff', 'format', '--check')],
  ['mypy', uv('run', '--frozen', 'mypy')],
  ['pytest', uv('run', '--frozen', 'pytest')],
  ['scan', uv('run', '--frozen', 'python', '-m', 'tools.scan')],
  ['contracts', spawnStep(process.execPath, [join(ROOT, 'packages', 'contracts', 'scripts', 'check-stale.mjs')], ROOT)],
];

async function composeSmoke() {
  const docker = (...argv) => spawnStep('docker', argv, ROOT)();
  try {
    if (!docker('compose', '-f', COMPOSE, 'up', '-d', '--build', '--wait', '--wait-timeout', '180')) return false;
    const res = await fetch(API_HEALTH);
    const body = await res.text();
    console.log(`check: GET ${API_HEALTH} -> ${res.status} ${body}`);
    return res.status === 200;
  } finally {
    docker('compose', '-f', COMPOSE, 'down', '-v');
  }
}

const steps = full ? [...FAST, ['compose smoke', composeSmoke]] : FAST;

let failed = 0;
for (const [name, step] of steps) {
  const t0 = Date.now();
  let ok = false;
  try {
    ok = await step();
  } catch (err) {
    console.error(`check: ${name} could not run: ${err.message}`);
  }
  console.log(`check: ${name} ${ok ? 'ok' : 'FAIL'} (${Date.now() - t0} ms)`);
  if (!ok) {
    failed += 1;
    if (!keepGoing) break;
  }
}

if (failed) {
  console.log(`check: ${failed} step(s) failed`);
  process.exit(1);
}
console.log(`check: all ${steps.length} steps ok (${full ? '--full' : '--fast'})`);
