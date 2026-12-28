#!/usr/bin/env node
// The one verification entry point for this repository.
//
//   node scripts/check.mjs              same as --fast
//   node scripts/check.mjs --fast       secret scan (tracked tree + staged diff), scripts test (scripts/ and
//                                       scripts/spikes/*/), infra verify self-test, infra verify (Bicep build +
//                                       secret-literal scan), lint, format, types, tests, clock/random guard +
//                                       literal scan, contracts, mobile lint,
//                                       mobile typecheck, mobile test, web lint, web typecheck, web test, web build
//                                       (static export, association files, export verify)
//   node scripts/check.mjs --full       starts the compose postgres first and requires the database tests
//                                       (COTRAINING_REQUIRE_DB=1: they fail rather than skip), runs --fast, then
//                                       the compose smoke (six services healthy, /health 200, then down -v); when
//                                       a step fails before the smoke, it still runs down -v; it refuses to start
//                                       when compose project cotraining is already running (W2 decision 10)
//   node scripts/check.mjs --keep-going run every step and fail at the end instead of at the first failure
//
// Zero dependencies. Resolves the repository root from this file, never from the cwd. Every argument
// list is a constant; `uv` and `docker` are spawned directly and Node scripts as `node <script>`, never
// through a shell. The mobile steps run the workspace's own eslint, tsc and jest bins the same way, and the
// web steps its eslint, tsc and next bins, with Next's telemetry disabled.
import { spawnSync } from 'node:child_process';
import { existsSync, readdirSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const API = join(ROOT, 'services', 'api');
const MOBILE = join(ROOT, 'apps', 'mobile');
const WEB = join(ROOT, 'apps', 'web');
const COMPOSE = join(ROOT, 'infra', 'compose.yaml');
const API_HEALTH = 'http://127.0.0.1:4710/health';
// Every scripts/*.test.mjs and scripts/spikes/<dir>/*.test.mjs (the spike harnesses, docs/spikes/), found when
// the check starts, so a new scripts test runs without editing this file.
const testsIn = (dir) =>
  readdirSync(dir)
    .filter((f) => f.endsWith('.test.mjs'))
    .sort()
    .map((f) => join(dir, f));
const SPIKES = join(ROOT, 'scripts', 'spikes');
const SPIKE_DIRS = existsSync(SPIKES)
  ? readdirSync(SPIKES, { withFileTypes: true })
      .filter((d) => d.isDirectory())
      .map((d) => d.name)
      .sort()
  : [];
const SCRIPT_TESTS = [join(ROOT, 'scripts'), ...SPIKE_DIRS.map((d) => join(SPIKES, d))].flatMap(testsIn);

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

function spawnStep(cmd, argv, cwd, env = process.env) {
  return () => {
    const r = spawnSync(cmd, argv, { cwd, stdio: 'inherit', env });
    if (r.error) throw r.error;
    return r.status === 0;
  };
}

const uv = (...argv) => spawnStep('uv', argv, API);

// Runs a bin of apps/mobile's dependencies with this Node. The bin is resolved when the step runs, so
// a missing install reports "could not run" for that step instead of crashing the whole check.
function mobileBin(pkg, binPath, ...argv) {
  return () => {
    const pkgJson = createRequire(join(MOBILE, 'package.json')).resolve(`${pkg}/package.json`);
    return spawnStep(process.execPath, [join(dirname(pkgJson), binPath), ...argv], MOBILE)();
  };
}

// The same for apps/web, with NEXT_TELEMETRY_DISABLED=1 so the check makes no call beyond the install.
const WEB_ENV = { ...process.env, NEXT_TELEMETRY_DISABLED: '1' };
function webBin(pkg, binPath, ...argv) {
  return () => {
    const pkgJson = createRequire(join(WEB, 'package.json')).resolve(`${pkg}/package.json`);
    return spawnStep(process.execPath, [join(dirname(pkgJson), binPath), ...argv], WEB, WEB_ENV)();
  };
}

// next build, then the association files from configuration (non-strict), then the export check; stops at
// the first failure.
function webBuild() {
  return (
    webBin('next', join('dist', 'bin', 'next'), 'build')() &&
    spawnStep(process.execPath, [join(WEB, 'scripts', 'write-association.mjs')], WEB, WEB_ENV)() &&
    spawnStep(process.execPath, [join(WEB, 'scripts', 'verify-export.mjs')], WEB, WEB_ENV)()
  );
}

const FAST = [
  ['secret scan', spawnStep(process.execPath, [join(ROOT, 'scripts', 'secret-scan.mjs')], ROOT)],
  ['scripts test', spawnStep(process.execPath, ['--test', ...SCRIPT_TESTS], ROOT)],
  ['infra verify self-test', spawnStep(process.execPath, [join(ROOT, 'infra', 'verify.mjs'), '--self-test'], ROOT)],
  ['infra verify', spawnStep(process.execPath, [join(ROOT, 'infra', 'verify.mjs')], ROOT)],
  ['uv sync', uv('sync', '--frozen', '--quiet')],
  ['ruff check', uv('run', '--frozen', 'ruff', 'check')],
  ['ruff format', uv('run', '--frozen', 'ruff', 'format', '--check')],
  ['mypy', uv('run', '--frozen', 'mypy')],
  ['pytest', uv('run', '--frozen', 'pytest')],
  ['scan', uv('run', '--frozen', 'python', '-m', 'tools.scan')],
  ['contracts', spawnStep(process.execPath, [join(ROOT, 'packages', 'contracts', 'scripts', 'check-stale.mjs')], ROOT)],
  ['mobile lint', mobileBin('eslint', join('bin', 'eslint.js'), '.', '--max-warnings', '0')],
  ['mobile typecheck', mobileBin('typescript', join('bin', 'tsc'), '--noEmit', '-p', 'tsconfig.json')],
  ['mobile test', mobileBin('jest', join('bin', 'jest.js'), '--ci')],
  ['web lint', webBin('eslint', join('bin', 'eslint.js'), '.', '--max-warnings', '0')],
  ['web typecheck', webBin('typescript', join('bin', 'tsc'), '--noEmit', '-p', 'tsconfig.json')],
  [
    'web test',
    spawnStep(
      process.execPath,
      [
        '--test',
        join(WEB, 'scripts', 'write-association.test.mjs'),
        join(WEB, 'scripts', 'verify-export.test.mjs'),
        join(WEB, 'lib', 'copy.test.mjs'),
      ],
      WEB,
    ),
  ],
  ['web build', webBuild],
];

async function composeSmoke() {
  const docker = (...argv) => spawnStep('docker', argv, ROOT)();
  // With --keep-going a refused `postgres up` still reaches here: never touch a stack this run did not start.
  if (!ownsStack) {
    console.error('check: compose smoke skipped: the compose stack was not started by this run');
    return false;
  }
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

// --full only: the database tests under services/api/tests/db need the compose postgres before pytest runs.
// Every worktree shares compose project `cotraining` and its ports, so a stack that is already running
// belongs to someone else (another --full run, or one started by hand): --full refuses to start rather
// than run on it and later tear it down with `down -v`. Only a run that started the stack removes it.
let ownsStack = false;
function postgresUp() {
  const ps = spawnSync('docker', ['compose', '-f', COMPOSE, 'ps', '--quiet'], { cwd: ROOT, encoding: 'utf8' });
  if (ps.error) throw ps.error;
  if (ps.status !== 0) return false;
  if (ps.stdout.trim() !== '') {
    console.error(
      'check: compose project cotraining is already running (another --full run, or a stack started by hand); ' +
        'this run did not start it and will not tear it down. Wait for the other run, or stop it with ' +
        '`docker compose -f infra/compose.yaml down -v`, then run --full again.',
    );
    return false;
  }
  ownsStack = true;
  return spawnStep('docker', ['compose', '-f', COMPOSE, 'up', '-d', '--wait', '--wait-timeout', '180', 'postgres'], ROOT)();
}
if (full) process.env.COTRAINING_REQUIRE_DB = '1';

const steps = full ? [['postgres up', postgresUp], ...FAST, ['compose smoke', composeSmoke]] : FAST;

let failed = 0;
const ran = new Set();
for (const [name, step] of steps) {
  ran.add(name);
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

// The smoke tears the stack down itself; a run that stopped before it must not leave postgres behind.
// A run that found the stack already running never started it and leaves it alone.
if (full && ownsStack && !ran.has('compose smoke')) {
  spawnStep('docker', ['compose', '-f', COMPOSE, 'down', '-v'], ROOT)();
}

if (failed) {
  console.log(`check: ${failed} step(s) failed`);
  process.exit(1);
}
console.log(`check: all ${steps.length} steps ok (${full ? '--full' : '--fast'})`);
