#!/usr/bin/env node
// Offline verification of the hosted-environment Bicep. Makes no cloud call.
//
//   node infra/verify.mjs              build main.bicep, build-params main.dev.bicepparam, secret-literal scan
//   node infra/verify.mjs --self-test  run the scans and the input guard on in-memory texts only (they must still fire)
//   node infra/verify.mjs --inputs     check the deploy inputs deploy.yml passes in the environment, before sign-in
//
// The build steps fail on an error and on any linter warning whose rule is not in ALLOWED_WARNINGS; an entry
// there needs a justification in docs/DECISIONS.md (the W1a rule "no warnings you have not justified").
//
// The secret-literal scan exists because the Bicep linter does not flag a string literal assigned to a
// @secure() parameter in a .bicepparam file. It fails on:
//   - a quoted literal assigned to a parameter main.bicep marks @secure(), or whose name looks secret
//     (password, secret, key, token, connection), other than '' or readEnvironmentVariable('X'[, ''])
//     or az.getSecret(...);
//   - a GUID-shaped literal anywhere in the parameter file (a subscription or tenant id belongs in a
//     repository variable, never in a file).
//
// Zero dependencies. Resolves the repository root from this file, never from the cwd. Every argument list
// is a constant and the Bicep CLI is spawned directly, never through a shell. Compiled output goes to a
// pipe and is discarded, so no ARM JSON is written beside the source.
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const TEMPLATE = join(ROOT, 'infra', 'main.bicep');
const PARAMS = join(ROOT, 'infra', 'main.dev.bicepparam');

const SECRET_NAME = /pass(word)?|secret|key|token|connection/i;
const NOT_SECRET_NAMES = new Set(['keyVaultSecretNames']);
const GUID = /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i;
// Allowed right-hand sides for a secret parameter: empty, an environment read with no default or an
// empty default, or a Key Vault reference.
const SAFE_SECRET_VALUE = [
  /^''$/,
  /^readEnvironmentVariable\(\s*'[A-Za-z_][A-Za-z0-9_]*'\s*(,\s*''\s*)?\)$/,
  /^az\.getSecret\(/,
];

// Linter warning rules accepted in the build, each with its docs/DECISIONS.md reference. Empty: no warning
// is justified today, so any warning fails the check.
const ALLOWED_WARNINGS = new Map();

// The decommission placeholder in main.dev.bicepparam; `mode: deploy` refuses it (docs/DEPLOY.md step 5).
const DECOMMISSION_PLACEHOLDER = '2099-01-01';
// A ghcr.io repository with a lower-case owner (image references must be lower case).
const IMAGE_REF = /^ghcr\.io\/[a-z0-9][a-z0-9._-]*\/cotraining-api$/;
// A plain image tag (the OCI tag grammar); `latest` and the parameter file's fallbacks are refused separately.
const IMAGE_TAG = /^[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}$/;

const FLAGS = new Set(['--self-test', '--inputs']);
const args = new Set(process.argv.slice(2));
for (const a of args) {
  if (!FLAGS.has(a)) {
    console.error(`verify: unknown flag ${a} (use --self-test or --inputs)`);
    process.exit(2);
  }
}

/** Names of the parameters main.bicep marks @secure(), decorators on the lines before `param` included. */
export function secureParams(templateText) {
  const names = new Set();
  const lines = templateText.replace(/\r\n/g, '\n').split('\n');
  let secure = false;
  for (const raw of lines) {
    const line = raw.trim();
    if (line.startsWith('@secure()')) secure = true;
    const m = /^param\s+([A-Za-z_][A-Za-z0-9_]*)\b/.exec(line);
    if (m) {
      if (secure) names.add(m[1]);
      secure = false;
    } else if (line !== '' && !line.startsWith('@') && !line.startsWith('//')) {
      secure = false;
    }
  }
  return names;
}

/** Findings for one parameter-file text: [{ line, param, reason }]. */
export function scanParams(paramText, secure) {
  const findings = [];
  const lines = paramText.replace(/\r\n/g, '\n').split('\n');
  lines.forEach((raw, i) => {
    const line = i + 1;
    if (GUID.test(raw)) findings.push({ line, param: '-', reason: 'GUID-shaped literal' });
    const code = raw.replace(/\/\/.*$/, '').trim();
    const m = /^param\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)$/.exec(code);
    if (!m) return;
    const [, name, value] = m;
    const secretLike = secure.has(name) || (SECRET_NAME.test(name) && !NOT_SECRET_NAMES.has(name));
    if (!secretLike) return;
    if (!SAFE_SECRET_VALUE.some((re) => re.test(value.trim()))) {
      findings.push({ line, param: name, reason: 'literal value for a secret parameter' });
    }
  });
  return findings;
}

/** Warning diagnostics in Bicep CLI output whose rule is not allowed: [{ code, text }]. Errors fail by exit code. */
export function unjustifiedWarnings(output, allowed = ALLOWED_WARNINGS) {
  const found = [];
  for (const raw of `${output ?? ''}`.split(/\r?\n/)) {
    const m = /:\s*Warning\s+([A-Za-z0-9_-]+)\s*:/.exec(raw);
    if (m && !allowed.has(m[1])) found.push({ code: m[1], text: raw.trim() });
  }
  return found;
}

/** The decommissionDate literal of a parameter-file text, or null. */
export function decommissionDateOf(paramText) {
  const m = /^\s*param\s+decommissionDate\s*=\s*'([^']*)'/m.exec(paramText.replace(/\r\n/g, '\n'));
  return m ? m[1] : null;
}

/**
 * Problems with the inputs of one deploy run, before any cloud contact. `passwordSet` is the string
 * deploy.yml computes from `secrets.PG_ADMIN_PASSWORD != ''`; the password itself never reaches this check.
 */
export function checkDeployInputs({ mode, image, tag, passwordSet, decommissionDate }) {
  const problems = [];
  if (mode !== 'what-if' && mode !== 'deploy') problems.push(`mode must be what-if or deploy, not '${mode ?? ''}'`);
  if (!IMAGE_REF.test(image ?? '') || /owner-not-set/.test(image ?? '')) {
    problems.push(`image '${image ?? ''}' is not ghcr.io/<lower-case owner>/cotraining-api`);
  }
  if (/^latest$/i.test(tag ?? '')) problems.push('image tag latest is refused: deploy a pinned tag');
  else if (!IMAGE_TAG.test(tag ?? '') || tag === 'tag-not-set') problems.push(`image tag '${tag ?? ''}' is not a plain pinned tag`);
  if (passwordSet !== 'true') problems.push('the repository secret PG_ADMIN_PASSWORD is empty or unset');
  if (!/^\d{4}-\d{2}-\d{2}$/.test(decommissionDate ?? '')) {
    problems.push(`decommissionDate '${decommissionDate ?? ''}' is not a YYYY-MM-DD date`);
  } else if (mode === 'deploy' && decommissionDate === DECOMMISSION_PLACEHOLDER) {
    problems.push(`decommissionDate is still the placeholder ${DECOMMISSION_PLACEHOLDER}: set first deploy + 90 days (docs/DEPLOY.md step 5)`);
  }
  return problems;
}

function selfTest() {
  const template = "@secure()\n@description('x')\nparam pgAdminPassword string\nparam image string\n";
  const secure = secureParams(template);
  const clean = [
    "using './main.bicep'",
    "param image = readEnvironmentVariable('CT_IMAGE', 'ghcr.io/owner-not-set/cotraining-api')",
    "param pgAdminPassword = readEnvironmentVariable('PG_ADMIN_PASSWORD', '')",
    'param keyVaultSecretNames = []',
  ].join('\n');
  const planted = clean.replace(
    "readEnvironmentVariable('PG_ADMIN_PASSWORD', '')",
    "'Planted-not-a-real-1'",
  );
  const plantedDefault = clean.replace(
    "readEnvironmentVariable('PG_ADMIN_PASSWORD', '')",
    "readEnvironmentVariable('PG_ADMIN_PASSWORD', 'Planted-not-a-real-1')",
  );
  const plantedGuid = `${clean}\nparam subscriptionId = '00000000-0000-0000-0000-000000000000'`;
  const warningLine = 'C:/x/main.bicep(12,7) : Warning no-unused-params: Parameter "x" is declared but never used.';
  const goodInputs = {
    mode: 'what-if',
    image: 'ghcr.io/synthetic-owner/cotraining-api',
    tag: 'sha-1a2b3c4',
    passwordSet: 'true',
    decommissionDate: DECOMMISSION_PLACEHOLDER,
  };
  const inputs = (change) => checkDeployInputs({ ...goodInputs, ...change }).length;
  const cases = [
    ['secure param detected', secure.has('pgAdminPassword') && !secure.has('image') ? 0 : -1, 0],
    ['clean parameter text', scanParams(clean, secure).length, 0],
    ['planted password literal', scanParams(planted, secure).length, 1],
    ['planted literal default in readEnvironmentVariable', scanParams(plantedDefault, secure).length, 1],
    ['planted GUID literal', scanParams(plantedGuid, secure).length, 1],
    ['unjustified linter warning', unjustifiedWarnings(warningLine).length, 1],
    ['allowed linter warning', unjustifiedWarnings(warningLine, new Map([['no-unused-params', 'test']])).length, 0],
    ['error line is not a warning', unjustifiedWarnings('main.bicep(1,1) : Error BCP018: x').length, 0],
    ['decommissionDate read', decommissionDateOf("param decommissionDate = '2027-03-21'") === '2027-03-21' ? 0 : -1, 0],
    ['good what-if inputs', inputs({}), 0],
    ['good deploy inputs', inputs({ mode: 'deploy', decommissionDate: '2027-03-21' }), 0],
    ['empty password secret', inputs({ passwordSet: 'false' }), 1],
    ['tag latest', inputs({ tag: 'latest' }), 1],
    ['tag fallback tag-not-set', inputs({ tag: 'tag-not-set' }), 1],
    ['tag with a space', inputs({ tag: 'v1 2' }), 1],
    ['upper-case owner', inputs({ image: 'ghcr.io/Synthetic-Owner/cotraining-api' }), 1],
    ['image fallback owner-not-set', inputs({ image: 'ghcr.io/owner-not-set/cotraining-api' }), 1],
    ['deploy with the placeholder date', inputs({ mode: 'deploy' }), 1],
  ];
  let failed = 0;
  for (const [name, got, want] of cases) {
    const ok = got === want;
    if (!ok) failed += 1;
    console.log(`verify: self-test ${name}: ${ok ? 'ok' : 'FAIL'} (findings ${got}, expected ${want})`);
  }
  return failed === 0;
}

function run(cmd, argv) {
  const r = spawnSync(cmd, argv, { cwd: ROOT, stdio: ['ignore', 'pipe', 'pipe'], encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  return r;
}

/**
 * The Bicep CLI: the standalone `bicep` on PATH, else ~/.azure/bin/bicep(.exe) (where `az bicep install`
 * puts it), else `az bicep`. The standalone CLI comes first because it is the same compiler and needs no
 * Azure CLI session; `az` on Windows is a .cmd file that cannot be spawned without a shell anyway.
 */
function resolveBicep() {
  const exe = process.platform === 'win32' ? 'bicep.exe' : 'bicep';
  const candidates = ['bicep', join(homedir(), '.azure', 'bin', exe)];
  for (const cmd of candidates) {
    const v = run(cmd, ['--version']);
    if (!v.error && v.status === 0) {
      return {
        label: `${cmd} (${v.stdout.trim()})`,
        build: (file) => run(cmd, ['build', file, '--stdout']),
        buildParams: (file) => run(cmd, ['build-params', file, '--stdout']),
      };
    }
  }
  const az = run('az', ['bicep', 'version']);
  if (!az.error && az.status === 0) {
    return {
      label: 'az bicep',
      build: (file) => run('az', ['bicep', 'build', '--file', file, '--stdout']),
      buildParams: (file) => run('az', ['bicep', 'build-params', '--file', file, '--stdout']),
    };
  }
  return null;
}

function step(name, result) {
  const diagnostics = `${result.stderr ?? ''}`
    .split(/\r?\n/)
    .filter((l) => /\b(Warning|Error)\b/.test(l));
  for (const d of diagnostics) console.log(`verify: ${name}: ${d.trim()}`);
  const unjustified = unjustifiedWarnings(result.stderr);
  for (const w of unjustified) {
    console.log(`verify: ${name}: UNJUSTIFIED-WARNING ${w.code} (justify it in docs/DECISIONS.md and ALLOWED_WARNINGS, or fix it)`);
  }
  const ok = !result.error && result.status === 0 && unjustified.length === 0;
  if (result.error) console.error(`verify: ${name} could not run: ${result.error.message}`);
  console.log(`verify: ${name} ${ok ? 'ok' : 'FAIL'} (${diagnostics.length} diagnostic line(s))`);
  return ok;
}

if (args.has('--self-test')) {
  process.exit(selfTest() ? 0 : 1);
}

if (args.has('--inputs')) {
  const problems = checkDeployInputs({
    mode: process.env.CT_MODE,
    image: process.env.CT_IMAGE,
    tag: process.env.CT_IMAGE_TAG,
    passwordSet: process.env.PG_ADMIN_PASSWORD_SET,
    decommissionDate: decommissionDateOf(readFileSync(PARAMS, 'utf8')),
  });
  for (const p of problems) console.log(`verify: INPUT ${p}`);
  console.log(`verify: deploy inputs ${problems.length ? 'FAIL' : 'ok'} (${problems.length} problem(s))`);
  process.exit(problems.length ? 1 : 0);
}

let failed = 0;
const bicep = resolveBicep();
if (!bicep) {
  console.error('verify: no Bicep CLI found (az bicep, bicep on PATH, ~/.azure/bin)');
  failed += 1;
} else {
  console.log(`verify: using ${bicep.label}`);
  if (!step('build main.bicep', bicep.build(TEMPLATE))) failed += 1;
  if (!step('build-params main.dev.bicepparam', bicep.buildParams(PARAMS))) failed += 1;
}

const findings = scanParams(readFileSync(PARAMS, 'utf8'), secureParams(readFileSync(TEMPLATE, 'utf8')));
for (const f of findings) {
  console.log(`verify: SECRET-LITERAL ${relative(ROOT, PARAMS).replace(/\\/g, '/')}:${f.line} ${f.param} (${f.reason})`);
}
console.log(`verify: secret-literal scan ${findings.length ? 'FAIL' : 'ok'} (${findings.length} finding(s))`);
if (findings.length) failed += 1;

if (failed) {
  console.log(`verify: ${failed} check(s) failed`);
  process.exit(1);
}
console.log('verify: all checks ok');
