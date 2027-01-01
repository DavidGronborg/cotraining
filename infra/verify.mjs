#!/usr/bin/env node
// Offline verification of the hosted-environment Bicep. Makes no cloud call.
//
//   node infra/verify.mjs              build main.bicep, build-params main.dev.bicepparam, secret-literal scan,
//                                      template env scan, secret wiring, dev sign-in default, spike S-2 flag,
//                                      migrate job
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
//     repository variable, never in a file);
//   - a name-only parameter (NAME_ONLY_PARAMS: it names a Key Vault secret) whose value is not a
//     lower-case Key Vault secret name.
//
// The template scans (slice wp1-identity-hosting) read main.bicep's container env entries, written as
// `name: '<X>'` with `value:` or `secretRef:` on the next line, and fail on:
//   - SECRET-LITERAL: a secret-named env entry (pass, secret, key, token, connection, database_url) that
//     is not a secretRef, or any env value that is a quoted secret-shaped literal (16+ characters, no
//     whitespace, upper and lower case and a digit);
//   - WIRING: a required secretRef missing (REQUIRED_SECRET_ENV: the api's, the tick job's and the migrate
//     job's database URL, the api's signing key and the migrate job's five role passwords);
//   - DEV-SIGNIN: the dev sign-in not off by default in main.bicep, or turned on in the parameter file
//     without every guard's input (synthetic @example.test emails, allow-hosted yes, a passphrase name);
//   - SPIKE-S2: the S-2 spike flag (spikeS2) not off by default in main.bicep, its env entry not conditional on
//     spikeS2 == 'on' or written more than once, or spikeS2 on in the parameter file (refused always: the
//     runbook docs/spikes/S-2.md switches it on the running app, never in a committed file);
//   - MIGRATE-JOB: no manually triggered caj-cotraining-migrate job running alembic;
//   - TICK-JOB: the tick job without its own database URL secretRef (database-url-jobs, as ct_jobs, through
//     tickSecretRefs and tickEnv); the moment job not on exactly the tick's tickSecretRefs and tickEnv (W15b), or
//     with any other database access; the media job without its own lists carrying that URL (mediaSecretRefs
//     and mediaEnv, W14a wp4-media-pipeline: it claims snaps as ct_jobs), with the Expo access token or the
//     push switch in them (rework round 1 on the W14c base), or with any other database access (any job's
//     database references or env, a kvDbUrl*/kvRole* variable, a database-url-/db-password- name);
//   - STORAGE: the storage account without allowSharedKeyAccess: false or allowBlobPublicAccess: false, or the
//     uploads or proofs container without publicAccess: 'None' (W14a wp4-media-pipeline, rework round 2, F-M2:
//     AC-4.1 no account key, AC-4.4 no public URL rest on these flags).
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
// Parameters that hold the name of a Key Vault secret, never a value: checked against the Key Vault name
// shape (lower case here) instead of the secret rule, so a passphrase pasted there is still refused.
const NAME_ONLY_PARAMS = new Set(['devSigninPassphraseSecretName', 'jwtPreviousKeySecretName', 'expoAccessTokenSecretName', 'emailConnectionSecretName']);
const KEY_VAULT_NAME_VALUE = /^'([a-z][a-z0-9-]{0,62})?'$/;
// Template env entries: a secret-looking name must be a secretRef. CT_KEY_VAULT_URI is the vault's address.
const SECRET_ENV = /PASS|SECRET|KEY|TOKEN|CONNECTION|DATABASE_URL/i;
const NOT_SECRET_ENV = new Set(['CT_KEY_VAULT_URI']);
// The secretRef env entries main.bicep must carry, and how often (the api, the tick job and the migrate job
// read the URL).
const REQUIRED_SECRET_ENV = new Map([
  ['COTRAINING_DATABASE_URL', 3],
  ['COTRAINING_JWT_SIGNING_KEY', 1],
  ['COTRAINING_DB_PASSWORD_CT_OWNER', 1],
  ['COTRAINING_DB_PASSWORD_CT_API', 1],
  ['COTRAINING_DB_PASSWORD_CT_JOBS', 1],
  ['COTRAINING_DB_PASSWORD_CT_ERASURE', 1],
  ['COTRAINING_DB_PASSWORD_CT_READONLY', 1],
]);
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
    if (NAME_ONLY_PARAMS.has(name)) {
      if (!KEY_VAULT_NAME_VALUE.test(value.trim())) findings.push({ line, param: name, reason: 'not a Key Vault secret name' });
      return;
    }
    const secretLike = secure.has(name) || (SECRET_NAME.test(name) && !NOT_SECRET_NAMES.has(name));
    if (!secretLike) return;
    if (!SAFE_SECRET_VALUE.some((re) => re.test(value.trim()))) {
      findings.push({ line, param: name, reason: 'literal value for a secret parameter' });
    }
  });
  return findings;
}

/** Env entries of a template text: [{ line, env, kind: 'value' | 'secretRef', rhs }]. */
function envEntries(templateText) {
  const lines = templateText.replace(/\r\n/g, '\n').split('\n');
  const entries = [];
  lines.forEach((raw, i) => {
    const m = /^\s*name:\s*'([^']*)'\s*$/.exec(raw);
    if (!m) return;
    let j = i + 1;
    while (j < lines.length && lines[j].trim() === '') j += 1;
    const next = /^\s*(value|secretRef):\s*(.*?)\s*$/.exec(lines[j] ?? '');
    if (next) entries.push({ line: i + 1, env: m[1], kind: next[1], rhs: next[2] });
  });
  return entries;
}

/** Findings for main.bicep's env entries: [{ line, env, reason }]. */
export function scanTemplateEnv(templateText) {
  const findings = [];
  for (const e of envEntries(templateText)) {
    if (SECRET_ENV.test(e.env) && !NOT_SECRET_ENV.has(e.env) && e.kind !== 'secretRef') {
      findings.push({ line: e.line, env: e.env, reason: 'secret env without secretRef' });
    }
    const lit = /^'([^']*)'$/.exec(e.rhs);
    if (e.kind === 'value' && lit) {
      const v = lit[1];
      if (v.length >= 16 && !/\s/.test(v) && /[A-Z]/.test(v) && /[a-z]/.test(v) && /\d/.test(v)) {
        findings.push({ line: e.line, env: e.env, reason: 'secret-shaped literal' });
      }
    }
  }
  return findings;
}

/** REQUIRED_SECRET_ENV names that appear fewer times than required as a secretRef env entry. */
export function missingSecretWiring(templateText) {
  const counts = new Map();
  for (const e of envEntries(templateText)) {
    if (e.kind === 'secretRef') counts.set(e.env, (counts.get(e.env) ?? 0) + 1);
  }
  return [...REQUIRED_SECRET_ENV].filter(([name, n]) => (counts.get(name) ?? 0) < n).map(([name]) => name);
}

/** The quoted literal assigned to `param <name>` in a parameter-file text, or null when unset or not a literal. */
function paramLiteral(paramText, name) {
  const re = new RegExp(`^\\s*param\\s+${name}\\s*=\\s*'([^']*)'`, 'm');
  const m = re.exec(paramText.replace(/\r\n/g, '\n'));
  return m ? m[1] : null;
}

/**
 * The dev sign-in (D8) stays off unless the parameter file turns it on with every guard's input. Mirrors
 * the API's guard (services/api/AGENTS.md); it reads names and flags only, never a passphrase.
 */
export function devSigninProblems(templateText, paramText) {
  const problems = [];
  const tpl = templateText.replace(/\r\n/g, '\n');
  if (!/^\s*param\s+devSignin\s+string\s*=\s*'off'\s*$/m.test(tpl)) problems.push("main.bicep: param devSignin must default to 'off'");
  if (!/^\s*param\s+devSigninAllowHosted\s+string\s*=\s*'no'\s*$/m.test(tpl)) {
    problems.push("main.bicep: param devSigninAllowHosted must default to 'no'");
  }
  if (paramLiteral(paramText, 'devSignin') === 'on') {
    const emails = (paramLiteral(paramText, 'devSigninEmails') ?? '').split(',').map((e) => e.trim()).filter(Boolean);
    if (emails.length === 0) problems.push('devSignin is on but devSigninEmails is empty');
    for (const e of emails) {
      if (!e.toLowerCase().endsWith('@example.test')) problems.push(`devSigninEmails holds an address not ending @example.test: ${e}`);
    }
    if (paramLiteral(paramText, 'devSigninAllowHosted') !== 'yes') problems.push("devSignin is on but devSigninAllowHosted is not 'yes'");
    if (!paramLiteral(paramText, 'devSigninPassphraseSecretName')) problems.push('devSignin is on but devSigninPassphraseSecretName is empty');
  }
  return problems;
}

/**
 * The magic-link sender (W14d) stays the logging one unless the parameter file says acs with its
 * companions: the sender address, the Key Vault name of the connection string (never its value, which
 * NAME_ONLY_PARAMS checks against the vault name shape) and a magicLinkBaseUrl of exactly
 * https://<host>/auth/magic-link, because the API's cotraining:// default is not a link most mail clients make
 * tappable (review F-m3) and the app and the association open only that path (review F-m7); the API refuses
 * both too.
 */
export function emailSenderProblems(templateText, paramText) {
  const problems = [];
  const tpl = templateText.replace(/\r\n/g, '\n');
  if (!/^\s*param\s+emailSender\s+string\s*=\s*'log'\s*$/m.test(tpl)) problems.push("main.bicep: param emailSender must default to 'log'");
  if (paramLiteral(paramText, 'emailSender') === 'acs') {
    const address = (paramLiteral(paramText, 'emailSenderAddress') ?? '').trim();
    if (!address) problems.push('emailSender is acs but emailSenderAddress is empty');
    else if (!/^[^@\s]+@[^@\s]+$/.test(address)) problems.push('emailSender is acs but emailSenderAddress is not an address');
    if (!paramLiteral(paramText, 'emailConnectionSecretName')) problems.push('emailSender is acs but emailConnectionSecretName is empty');
    if (!/^https:\/\/[^\s/?#]+\/auth\/magic-link$/.test((paramLiteral(paramText, 'magicLinkBaseUrl') ?? '').trim())) {
      problems.push('emailSender is acs but magicLinkBaseUrl is not https://<host>/auth/magic-link');
    }
  }
  return problems;
}

/**
 * The spike S-2 flag (docs/spikes/S-2.md): off by default in the template, its one env entry emitted only when
 * spikeS2 == 'on', and never on in the committed parameter file (no allowance: the runbook turns it on the
 * running app for the measurement window only).
 */
export function spikeS2Problems(templateText, paramText) {
  const problems = [];
  const tpl = templateText.replace(/\r\n/g, '\n');
  if (!/^\s*param\s+spikeS2\s+string\s*=\s*'off'\s*$/m.test(tpl)) problems.push("main.bicep: param spikeS2 must default to 'off'");
  if (!spikeS2EntryGuarded(tpl)) problems.push("main.bicep: the COTRAINING_SPIKE_S2 env entry must be conditional on spikeS2 == 'on'");
  if ((tpl.match(/name: 'COTRAINING_SPIKE_S2'/g) ?? []).length > 1) problems.push('main.bicep: COTRAINING_SPIKE_S2 must be one env entry only');
  if (paramLiteral(paramText, 'spikeS2') === 'on') problems.push('spikeS2 is on in the committed parameter file');
  return problems;
}

/**
 * Push delivery (W14c, cotraining-D12): the template defaults pushSender to 'off', the parameter file sets it
 * to 'off' or 'expo' only, and names an Expo access token secret only while it is 'expo' (an unused reference
 * would wire a secret into nothing). It reads names and flags only, never a token.
 */
export function pushSenderProblems(templateText, paramText) {
  const problems = [];
  const tpl = templateText.replace(/\r\n/g, '\n');
  if (!/^\s*param\s+pushSender\s+string\s*=\s*'off'\s*$/m.test(tpl)) problems.push("main.bicep: param pushSender must default to 'off'");
  const value = paramLiteral(paramText, 'pushSender');
  if (value !== null && value !== 'off' && value !== 'expo') problems.push(`pushSender is neither 'off' nor 'expo': ${value}`);
  if (paramLiteral(paramText, 'expoAccessTokenSecretName') && value !== 'expo') {
    problems.push("expoAccessTokenSecretName is set but pushSender is not 'expo'");
  }
  return problems;
}

/**
 * Whether the condition guards the entry, not merely appears somewhere (review RT33), on the template's tokens
 * rather than its line layout (review RT15), so a harmless reformat still passes: with `//` comments removed
 * and every run of whitespace folded to one space, the entry must sit inside `spikeS2 == 'on' ? [ { name:
 * 'COTRAINING_SPIKE_S2' ... } ] : []` as the true branch's one object, and the condition must stand alone
 * (opened by `(`, `,`, `=` or the start, never the right side of `||` or `&&`). A comment never counts.
 */
function spikeS2EntryGuarded(tpl) {
  const flat = tpl
    .replace(/(^|\s)\/\/.*$/gm, '$1')
    .replace(/\s+/g, ' ');
  const guarded =
    /(?:^|[(,=])\s?spikeS2 ?== ?'on' ?\? ?\[ ?\{ ?name: ?'COTRAINING_SPIKE_S2'[^{}[\]]*\} ?,? ?\] ?: ?\[ ?\]/;
  return guarded.test(flat);
}

/** The manually triggered migration job: present, Manual, running alembic. */
export function migrateJobProblems(templateText) {
  const tpl = templateText.replace(/\r\n/g, '\n');
  const problems = [];
  if (!tpl.includes("name: 'caj-cotraining-migrate'")) problems.push('no job caj-cotraining-migrate');
  if (!tpl.includes("triggerType: 'Manual'")) problems.push("no job with triggerType 'Manual'");
  if (!tpl.includes("command: ['alembic']")) problems.push("no container with command ['alembic']");
  return problems;
}

/** A top-level block of main.bicep: from its declaration line to the next top-level declaration, or ''. */
function topLevelBlock(tpl, head) {
  const lines = tpl.split('\n');
  const start = lines.findIndex((l) => l.startsWith(head));
  if (start < 0) return '';
  let end = start + 1;
  while (end < lines.length && !/^(resource|var|param|output|module|func|type) /.test(lines[end])) end += 1;
  return lines.slice(start, end).join('\n');
}

// What gives a job database access (review F-m2): the tick's, the api's or the migrate job's references, names
// or env, any database URL or role password variable (kvDbUrl*, kvRole*), either secret's literal name, or the
// database URL env name itself.
const DB_ACCESS =
  /\b(tickSecretRefs|tickSecretNames|tickEnv|mediaSecretRefs|mediaSecretNames|mediaEnv|apiSecretRefs|apiSecretNames|apiEnv|migrateSecretRefs|migrateSecretNames|kvDbUrl[A-Za-z]+|kvRole[A-Za-z]+)\b|database-url-|db-password-|COTRAINING_DATABASE_URL|COTRAINING_DB_PASSWORD_/;

// The push wiring only the tick job carries (W14c): the Expo access token's name or env, and the push switch.
const PUSH_WIRING = /\bexpoAccessTokenSecretName\b|COTRAINING_EXPO_ACCESS_TOKEN|COTRAINING_PUSH_SENDER/;

/**
 * The tick job's database wiring (W7 wp0-hosted-jobs-db decision 1): its own references and env, carrying
 * COTRAINING_DATABASE_URL by secretRef to database-url-jobs. The moment job shares exactly the tick's references
 * and env (W15b wp4-moment-job: it reads the moments and writes the outbox as ct_jobs) and nothing else that gives
 * database access. The media job has its own references and env (mediaSecretRefs, mediaEnv) carrying the same
 * URL, never the Expo access token or the push switch the tick's lists carry since W14c, and no other database
 * access (W14a wp4-media-pipeline, DECISIONS W14a item 5: it claims snaps as ct_jobs; own lists since rework
 * round 1 on the W14c base).
 */
export function tickJobProblems(templateText) {
  const tpl = templateText.replace(/\r\n/g, '\n');
  const lines = tpl.split('\n');
  const problems = [];
  if (!lines.includes("var kvDbUrlJobs = 'database-url-jobs'")) problems.push("no var kvDbUrlJobs = 'database-url-jobs'");
  const names = lines.find((l) => l.startsWith('var tickSecretNames ')) ?? '';
  if (!/\bkvDbUrlJobs\b/.test(names)) problems.push('tickSecretNames lacks kvDbUrlJobs');
  const envLines = topLevelBlock(tpl, 'var tickEnv ').split('\n').map((l) => l.trim()).filter(Boolean);
  const at = envLines.indexOf("name: 'COTRAINING_DATABASE_URL'");
  if (at < 0 || envLines[at + 1] !== 'secretRef: kvDbUrlJobs') problems.push('tickEnv has no COTRAINING_DATABASE_URL secretRef kvDbUrlJobs');
  const tick = topLevelBlock(tpl, 'resource tickJob ');
  if (!tick) {
    problems.push('no resource tickJob');
  } else {
    if (!/^\s*secrets: tickSecretRefs$/m.test(tick)) problems.push('tick job: secrets is not tickSecretRefs');
    if (!/^\s*env: tickEnv$/m.test(tick)) problems.push('tick job: env is not tickEnv');
  }
  const moment = topLevelBlock(tpl, 'resource momentJob ');
  if (!moment) {
    problems.push('no resource momentJob');
  } else {
    const secrets = /^\s*secrets: tickSecretRefs$/m;
    const env = /^\s*env: tickEnv$/m;
    if (!secrets.test(moment)) problems.push('moment job: secrets is not tickSecretRefs');
    if (!env.test(moment)) problems.push('moment job: env is not tickEnv');
    const rest = moment.split('\n').filter((l) => !secrets.test(l) && !env.test(l)).join('\n');
    if (DB_ACCESS.test(rest)) problems.push('momentJob: has other database access');
  }
  const mediaNames = lines.find((l) => l.startsWith('var mediaSecretNames ')) ?? '';
  if (!/\bkvDbUrlJobs\b/.test(mediaNames)) problems.push('mediaSecretNames lacks kvDbUrlJobs');
  if (PUSH_WIRING.test(mediaNames)) problems.push('mediaSecretNames carries the push token');
  const mediaEnv = topLevelBlock(tpl, 'var mediaEnv ');
  const mediaEnvLines = mediaEnv.split('\n').map((l) => l.trim()).filter(Boolean);
  const mediaAt = mediaEnvLines.indexOf("name: 'COTRAINING_DATABASE_URL'");
  if (mediaAt < 0 || mediaEnvLines[mediaAt + 1] !== 'secretRef: kvDbUrlJobs') problems.push('mediaEnv has no COTRAINING_DATABASE_URL secretRef kvDbUrlJobs');
  if (PUSH_WIRING.test(mediaEnv)) problems.push('mediaEnv carries the push switch or token');
  const media = topLevelBlock(tpl, 'resource mediaJob ');
  if (!media) {
    problems.push('no resource mediaJob');
  } else {
    if (!/^\s*secrets: mediaSecretRefs$/m.test(media)) problems.push('media job: secrets is not mediaSecretRefs');
    if (!/^\s*env: mediaEnv$/m.test(media)) problems.push('media job: env is not mediaEnv');
    const rest = media.split('\n').filter((l) => !/^\s*(secrets: mediaSecretRefs|env: mediaEnv)$/.test(l)).join('\n');
    if (DB_ACCESS.test(rest)) problems.push('mediaJob: has database access beyond its own wiring');
    if (PUSH_WIRING.test(rest)) problems.push('mediaJob: carries the push switch or token');
  }
  return problems;
}

// The storage flags AC-4.1 and AC-4.4 rest on (W14a wp4-media-pipeline, rework round 2, F-M2).
const STORAGE_FLAGS = ['allowSharedKeyAccess: false', 'allowBlobPublicAccess: false'];
const PRIVATE_CONTAINERS = ['uploadsContainer', 'proofsContainer'];

/** The storage account's shared keys and public blob access off, and both containers private. */
export function storageAccessProblems(templateText) {
  const tpl = templateText.replace(/\r\n/g, '\n');
  const problems = [];
  const account = topLevelBlock(tpl, 'resource storage ');
  if (!account) problems.push('no resource storage');
  else {
    const lines = account.split('\n').map((l) => l.trim());
    for (const flag of STORAGE_FLAGS) if (!lines.includes(flag)) problems.push(`storage: no ${flag}`);
  }
  for (const name of PRIVATE_CONTAINERS) {
    const block = topLevelBlock(tpl, `resource ${name} `);
    if (!block) problems.push(`no resource ${name}`);
    else if (!block.split('\n').map((l) => l.trim()).includes("publicAccess: 'None'")) {
      problems.push(`${name}: publicAccess is not 'None'`);
    }
  }
  return problems;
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
  if (mode !== 'what-if' && mode !== 'deploy' && mode !== 'migrate') {
    problems.push(`mode must be what-if, deploy or migrate, not '${mode ?? ''}'`);
  }
  // migrate only starts the job the last deploy created: no image, tag, password or date reaches it.
  if (mode === 'migrate') return problems;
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

/** text with the last occurrence of from replaced (from must occur), for planting into the last job block. */
function replaceLast(text, from, to) {
  const at = text.lastIndexOf(from);
  if (at < 0) throw new Error(`self-test: ${from} not found`);
  return text.slice(0, at) + to + text.slice(at + from.length);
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
  // Template env entries in main.bicep's shape. Q builds quoted parameter values, so this source holds no
  // `<secret-named> = '<literal>'` line for the repository's secret scan to flag.
  const Q = "'";
  const env = (name, rhs) => `        {\n          name: '${name}'\n          ${rhs}\n        }`;
  const wired = [...REQUIRED_SECRET_ENV]
    .flatMap(([name, n]) => Array.from({ length: n }, () => env(name, 'secretRef: kvSomeName')))
    .join('\n');
  // The spike flag in main.bicep's shape: the parameter, then its one conditional env entry.
  const spikeTemplate = `@allowed(['off', 'on'])\nparam spikeS2 string = 'off'\nvar x = spikeS2 == 'on'\n  ? [\n${env('COTRAINING_SPIKE_S2', 'value: spikeS2')}\n  ]\n  : []\n`;
  const devTemplate = "@allowed(['off', 'on'])\nparam devSignin string = 'off'\n@allowed(['no', 'yes'])\nparam devSigninAllowHosted string = 'no'\n";
  const pushTemplate = "@allowed(['off', 'expo'])\nparam pushSender string = 'off'\nparam expoAccessTokenSecretName string = ''\n";
  const devOn = [
    `param devSignin = ${Q}on${Q}`,
    `param devSigninEmails = ${Q}tester-a@example.test, tester-b@example.test${Q}`,
    `param devSigninAllowHosted = ${Q}yes${Q}`,
    `param devSigninPassphraseSecretName = ${Q}dev-signin-passphrase${Q}`,
  ].join('\n');
  const emailTemplate = "@allowed([\n  'log'\n  'acs'\n])\nparam emailSender string = 'log'\n";
  const emailOn = [
    `param emailSender = ${Q}acs${Q}`,
    `param emailSenderAddress = ${Q}DoNotReply@mail.example.test${Q}`,
    `param emailConnectionSecretName = ${Q}acs-email-connection${Q}`,
    `param magicLinkBaseUrl = ${Q}https://links.example.test/auth/magic-link${Q}`,
  ].join('\n');
  const job = "name: 'caj-cotraining-migrate'\ntriggerType: 'Manual'\ncommand: ['alembic']\n";
  // The tick job's wiring in main.bicep's shape: the moment job on the tick's refs and env (W15b), the media job
  // on its own lists (W14a wp4-media-pipeline; own lists since rework round 1 on the W14c base).
  const tickTpl = [
    "var kvDbUrlJobs = 'database-url-jobs'",
    'var tickSecretNames = union([kvDbUrlJobs], keyVaultSecretNames)',
    'var tickEnv = concat(',
    '  sharedEnv,',
    '  [',
    env('COTRAINING_DATABASE_URL', 'secretRef: kvDbUrlJobs'),
    '  ]',
    ')',
    'var mediaSecretNames = union([kvDbUrlJobs], keyVaultSecretNames)',
    'var mediaEnv = concat(sharedEnv, [',
    env('COTRAINING_DATABASE_URL', 'secretRef: kvDbUrlJobs'),
    '])',
    "resource tickJob 'Microsoft.App/jobs@2025-01-01' = {",
    '      secrets: tickSecretRefs',
    '          env: tickEnv',
    '}',
    "resource momentJob 'Microsoft.App/jobs@2025-01-01' = {",
    '      secrets: tickSecretRefs',
    '          env: tickEnv',
    '}',
    "resource mediaJob 'Microsoft.App/jobs@2025-01-01' = {",
    '      secrets: mediaSecretRefs',
    '          env: mediaEnv',
    '}',
    '',
  ].join('\n');
  // The storage account and its two containers in main.bicep's shape (rework round 2, F-M2).
  const storageTpl = [
    "resource storage 'Microsoft.Storage/storageAccounts@2025-01-01' = {",
    '  properties: {',
    '    allowSharedKeyAccess: false',
    '    allowBlobPublicAccess: false',
    '  }',
    '}',
    "resource uploadsContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-01-01' = {",
    '  properties: {',
    "    publicAccess: 'None'",
    '  }',
    '}',
    "resource proofsContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2025-01-01' = {",
    '  properties: {',
    "    publicAccess: 'None'",
    '  }',
    '}',
    '',
  ].join('\n');
  // tickTpl with the moment job's secrets and env set, and an optional extra line inside its block.
  const momentBlock = "resource momentJob 'Microsoft.App/jobs@2025-01-01' = {\n      secrets: tickSecretRefs\n          env: tickEnv\n}";
  const momentWith = (secrets, envName, extra = '') => {
    if (!tickTpl.includes(momentBlock)) throw new Error('self-test: the moment block not found');
    const body = [`      secrets: ${secrets}`, `          env: ${envName}`, ...(extra ? [extra] : [])].join('\n');
    return tickTpl.replace(momentBlock, `resource momentJob 'Microsoft.App/jobs@2025-01-01' = {\n${body}\n}`);
  };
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
    ['good migrate inputs (no image, tag or password)', inputs({ mode: 'migrate', image: '', tag: '', passwordSet: 'false' }), 0],
    ['unknown mode', inputs({ mode: 'drop' }), 1],
    // Both reasons fire on a planted signing-key literal: not a secretRef, and secret-shaped.
    ['planted literal on COTRAINING_JWT_SIGNING_KEY', scanTemplateEnv(env('COTRAINING_JWT_SIGNING_KEY', "value: 'Planted-not-a-real-1x'")).length, 2],
    ['planted secret-shaped literal on a neutral env name', scanTemplateEnv(env('CT_NEUTRAL', "value: 'Planted-not-a-real-1z'")).length, 1],
    ['secretRef env entry', scanTemplateEnv(env('COTRAINING_JWT_SIGNING_KEY', 'secretRef: kvJwtSigningKey')).length, 0],
    ['CT_KEY_VAULT_URI is an address', scanTemplateEnv(env('CT_KEY_VAULT_URI', 'value: vault.properties.vaultUri')).length, 0],
    ['short plain env value', scanTemplateEnv(env('COTRAINING_ENVIRONMENT', "value: 'hosted'")).length, 0],
    ['every required secretRef wired', missingSecretWiring(wired).length, 0],
    ['no secretRef wired', missingSecretWiring('').length, REQUIRED_SECRET_ENV.size],
    ['database URL wired once only', missingSecretWiring(wired.replace("name: 'COTRAINING_DATABASE_URL'", "name: 'CT_OTHER'")).length, 1],
    ['dev sign-in default off, parameter file silent', devSigninProblems(devTemplate, '').length, 0],
    ['dev sign-in template default on', devSigninProblems(devTemplate.replace("string = 'off'", "string = 'on'"), '').length, 1],
    ['dev sign-in on with a non-synthetic address', devSigninProblems(devTemplate, devOn.replace('tester-b@example.test', 'tester-b@example.com')).length, 1],
    ['dev sign-in on, every input consistent', devSigninProblems(devTemplate, devOn).length, 0],
    ['dev sign-in on without allow-hosted', devSigninProblems(devTemplate, devOn.replace(`${Q}yes${Q}`, `${Q}no${Q}`)).length, 1],
    ['email sender default log, parameter file silent', emailSenderProblems(emailTemplate, '').length, 0],
    ['email sender template default acs', emailSenderProblems(emailTemplate.replace("string = 'log'", "string = 'acs'"), '').length, 1],
    ['email sender acs, both companions set', emailSenderProblems(emailTemplate, emailOn).length, 0],
    ['email sender acs without the secret name', emailSenderProblems(emailTemplate, emailOn.replace(`${Q}acs-email-connection${Q}`, `${Q}${Q}`)).length, 1],
    ['email sender acs without the address', emailSenderProblems(emailTemplate, emailOn.replace(`${Q}DoNotReply@mail.example.test${Q}`, `${Q}${Q}`)).length, 1],
    ['email sender acs with a non-address', emailSenderProblems(emailTemplate, emailOn.replace('DoNotReply@mail.example.test', 'DoNotReply')).length, 1],
    // Review F-m3: acs needs an https link base; a missing, empty or custom-scheme one is refused.
    ['email sender acs without magicLinkBaseUrl', emailSenderProblems(emailTemplate, emailOn.replace(/\nparam magicLinkBaseUrl.*$/m, '')).length, 1],
    ['email sender acs with an empty magicLinkBaseUrl', emailSenderProblems(emailTemplate, emailOn.replace('https://links.example.test/auth/magic-link', '')).length, 1],
    ['email sender acs with the cotraining:// link base', emailSenderProblems(emailTemplate, emailOn.replace('https://links.example.test/auth/magic-link', 'cotraining://auth/magic-link')).length, 1],
    // Review F-m7: the path must be /auth/magic-link.
    ['email sender acs with a host-only link base', emailSenderProblems(emailTemplate, emailOn.replace('https://links.example.test/auth/magic-link', 'https://links.example.test/')).length, 1],
    ['email sender acs with another link path', emailSenderProblems(emailTemplate, emailOn.replace('https://links.example.test/auth/magic-link', 'https://links.example.test/i/magic-link')).length, 1],
    ['email sender log ignores empty companions', emailSenderProblems(emailTemplate, `param emailSender = ${Q}log${Q}`).length, 0],
    ['spike S-2 default off, parameter off', spikeS2Problems(spikeTemplate, `param spikeS2 = ${Q}off${Q}`).length, 0],
    ['spike S-2 default off, parameter file silent', spikeS2Problems(spikeTemplate, '').length, 0],
    ['spike S-2 template default on', spikeS2Problems(spikeTemplate.replace("spikeS2 string = 'off'", "spikeS2 string = 'on'"), '').length, 1],
    ['spike S-2 on in the parameter file', spikeS2Problems(spikeTemplate, `param spikeS2 = ${Q}on${Q}`).length, 1],
    ['spike S-2 env entry unconditional', spikeS2Problems(spikeTemplate.replace("spikeS2 == 'on'", 'true'), '').length, 1],
    ['spike S-2 env entry written twice', spikeS2Problems(`${spikeTemplate}${env('COTRAINING_SPIKE_S2', "value: 'on'")}\n`, '').length, 1],
    // Review RT33: the condition's text stays (a comment, an unrelated expression), the entry sits outside it.
    [
      'spike S-2 env entry outside the conditional while the condition text remains',
      spikeS2Problems(
        `@allowed(['off', 'on'])\nparam spikeS2 string = 'off'\n// guarded by spikeS2 == 'on'\nvar spikeOn = spikeS2 == 'on' ? 1 : 0\nvar y = [\n${env('COTRAINING_SPIKE_S2', 'value: spikeS2')}\n]\n`,
        '',
      ).length,
      1,
    ],
    // Review RT15: the guard is read on tokens, so another layout of the same expression passes, and a guard
    // that is only a comment, or the right side of an ||, does not.
    [
      'spike S-2 guard reformatted onto one line',
      spikeS2Problems(`@allowed(['off', 'on'])
param spikeS2 string = 'off'
var x = concat([], spikeS2 == 'on' ? [ { name: 'COTRAINING_SPIKE_S2', value: spikeS2 } ] : [])
`, '').length,
      0,
    ],
    [
      'spike S-2 guard commented out',
      spikeS2Problems(
        `@allowed(['off', 'on'])
param spikeS2 string = 'off'
var x = [
  // spikeS2 == 'on' ? [
  {
    name: 'COTRAINING_SPIKE_S2'
    value: spikeS2
  }
  // ] : []
]
`,
        '',
      ).length,
      1,
    ],
    [
      'spike S-2 guard on the right of an ||',
      spikeS2Problems(spikeTemplate.replace("var x = spikeS2 == 'on'", "var x = true || spikeS2 == 'on'"), '').length,
      1,
    ],
    // W14c: push delivery off by default; a token name only beside an 'expo'.
    ['push sender default off, parameter file silent', pushSenderProblems(pushTemplate, '').length, 0],
    ['push sender default off, parameter off', pushSenderProblems(pushTemplate, `param pushSender = ${Q}off${Q}`).length, 0],
    ['push sender template default expo', pushSenderProblems(pushTemplate.replace("pushSender string = 'off'", "pushSender string = 'expo'"), '').length, 1],
    ['push sender expo with a token name', pushSenderProblems(pushTemplate, `param pushSender = ${Q}expo${Q}\nparam expoAccessTokenSecretName = ${Q}expo-access-token${Q}`).length, 0],
    ['push sender off with a token name', pushSenderProblems(pushTemplate, `param pushSender = ${Q}off${Q}\nparam expoAccessTokenSecretName = ${Q}expo-access-token${Q}`).length, 1],
    ['push sender an unknown value', pushSenderProblems(pushTemplate, `param pushSender = ${Q}fcm${Q}`).length, 1],
    ['push token name holds a secret-shaped value', scanParams(`param expoAccessTokenSecretName = ${Q}Planted-not-a-real-1${Q}`, secure).length, 1],
    ['name-only parameter holds a vault name', scanParams(`param devSigninPassphraseSecretName = ${Q}dev-signin-passphrase${Q}`, secure).length, 0],
    ['name-only parameter holds a secret-shaped value', scanParams(`param devSigninPassphraseSecretName = ${Q}Planted-not-a-real-1${Q}`, secure).length, 1],
    ['email connection name holds a vault name', scanParams(`param emailConnectionSecretName = ${Q}acs-email-connection${Q}`, secure).length, 0],
    ['email connection name holds a secret-shaped value', scanParams(`param emailConnectionSecretName = ${Q}endpoint=https://acs.example.test/;accesskey=Planted-not-a-real-1${Q}`, secure).length, 1],
    ['migrate job present', migrateJobProblems(job).length, 0],
    ['migrate job schedule-triggered', migrateJobProblems(job.replace("'Manual'", "'Schedule'")).length, 1],
    ['no migrate job', migrateJobProblems('').length, 3],
    ['tick job wired', tickJobProblems(tickTpl).length, 0],
    ['tick env without the database secretRef', tickJobProblems(tickTpl.replace("name: 'COTRAINING_DATABASE_URL'", "name: 'CT_OTHER'")).length, 1],
    ['tick job on the shared refs', tickJobProblems(tickTpl.replace('secrets: tickSecretRefs', 'secrets: vaultSecretRefs')).length, 1],
    ['tickSecretNames without the jobs URL', tickJobProblems(tickTpl.replace('union([kvDbUrlJobs], ', 'union([], ')).length, 1],
    // W15b: the moment job shares exactly the tick's references and env; anything else is refused.
    ['moment job on the tick refs and env', tickJobProblems(momentWith('tickSecretRefs', 'tickEnv')).length, 0],
    ['moment job on the shared refs', tickJobProblems(momentWith('vaultSecretRefs', 'tickEnv')).length, 1],
    ['moment job on the shared env', tickJobProblems(momentWith('tickSecretRefs', 'sharedEnv')).length, 1],
    // Review F-m3: the tick job's env branch. W14a: the media job takes its own wiring and nothing else.
    ['tick job on the shared env', tickJobProblems(tickTpl.replace('env: tickEnv', 'env: sharedEnv')).length, 1],
    ['media job on the shared env', tickJobProblems(tickTpl.replace('env: mediaEnv', 'env: sharedEnv')).length, 1],
    ['media job on the shared refs', tickJobProblems(tickTpl.replace('secrets: mediaSecretRefs', 'secrets: vaultSecretRefs')).length, 1],
    // Rework round 1 on the W14c base: the media job back on the tick's lists (which carry the Expo token), or
    // the push token or switch in its own lists, is refused. Back on a tick list counts twice: not its own
    // list, and database access beyond its own wiring.
    ['media job back on the tick refs', tickJobProblems(tickTpl.replace('secrets: mediaSecretRefs', 'secrets: tickSecretRefs')).length, 2],
    ['media job back on the tick env', tickJobProblems(tickTpl.replace('env: mediaEnv', 'env: tickEnv')).length, 2],
    ['mediaSecretNames given the Expo token', tickJobProblems(tickTpl.replace('var mediaSecretNames = union([kvDbUrlJobs], ', 'var mediaSecretNames = union([kvDbUrlJobs], [expoAccessTokenSecretName], ')).length, 1],
    ['mediaEnv given the Expo token', tickJobProblems(tickTpl.replace('var mediaEnv = concat(sharedEnv, [', `var mediaEnv = concat(sharedEnv, [\n${env('COTRAINING_EXPO_ACCESS_TOKEN', 'secretRef: expoAccessTokenSecretName')}`)).length, 1],
    ['mediaEnv given the push switch', tickJobProblems(tickTpl.replace('var mediaEnv = concat(sharedEnv, [', `var mediaEnv = concat(sharedEnv, [\n${env('COTRAINING_PUSH_SENDER', 'value: pushSender')}`)).length, 1],
    ['media job given the Expo token directly', tickJobProblems(tickTpl.replace('          env: mediaEnv', `          env: mediaEnv\n${env('COTRAINING_EXPO_ACCESS_TOKEN', 'secretRef: expoAccessTokenSecretName')}`)).length, 1],
    ['mediaSecretNames without the jobs URL', tickJobProblems(tickTpl.replace('var mediaSecretNames = union([kvDbUrlJobs], ', 'var mediaSecretNames = union([], ')).length, 1],
    // Review F-m2: the api's and the migrate job's database access are refused on the moment and media jobs too
    // (W15b: beside the moment job's tick refs and env). Round 3: the moment job on the media env counts twice,
    // not the tick env, and database access beyond it.
    ['moment job given the api refs', tickJobProblems(momentWith('tickSecretRefs', 'tickEnv', '      secrets: apiSecretRefs')).length, 1],
    ['moment job given the media env', tickJobProblems(momentWith('tickSecretRefs', 'mediaEnv')).length, 2],
    ['media job given the api env', tickJobProblems(tickTpl.replace('env: mediaEnv', 'env: apiEnv')).length, 2],
    ['media job given the migrate refs', tickJobProblems(tickTpl.replace('secrets: mediaSecretRefs', 'secrets: migrateSecretRefs')).length, 2],
    ['media job given a role password too', tickJobProblems(tickTpl.replace('          env: mediaEnv', `          env: mediaEnv\n${env('COTRAINING_DB_PASSWORD_CT_API', 'secretRef: kvRoleApi')}`)).length, 1],
    ['moment job given a role password', tickJobProblems(momentWith('tickSecretRefs', 'tickEnv', env('COTRAINING_DB_PASSWORD_CT_API', 'secretRef: kvRoleApi'))).length, 1],
    // An empty template: no kv name, no names list, no env entry, and none of the three jobs.
    ['no tick job', tickJobProblems('').length, 8], // 6, plus mediaSecretNames and mediaEnv (rework round 1)
    ['storage keys and public access off, containers private', storageAccessProblems(storageTpl).length, 0],
    ['storage shared keys on', storageAccessProblems(storageTpl.replace('allowSharedKeyAccess: false', 'allowSharedKeyAccess: true')).length, 1],
    ['storage public blob access on', storageAccessProblems(storageTpl.replace('allowBlobPublicAccess: false', 'allowBlobPublicAccess: true')).length, 1],
    ['uploads container public', storageAccessProblems(storageTpl.replace("publicAccess: 'None'", "publicAccess: 'Blob'")).length, 1],
    ['proofs container public', storageAccessProblems(replaceLast(storageTpl, "publicAccess: 'None'", "publicAccess: 'Container'")).length, 1],
    ['storage flag only in a comment', storageAccessProblems(storageTpl.replace('    allowSharedKeyAccess: false', '    // allowSharedKeyAccess: false')).length, 1],
    ['no storage account or containers', storageAccessProblems('').length, 3],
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

const templateText = readFileSync(TEMPLATE, 'utf8');
const paramText = readFileSync(PARAMS, 'utf8');
const findings = scanParams(paramText, secureParams(templateText));
for (const f of findings) {
  console.log(`verify: SECRET-LITERAL ${relative(ROOT, PARAMS).replace(/\\/g, '/')}:${f.line} ${f.param} (${f.reason})`);
}
console.log(`verify: secret-literal scan ${findings.length ? 'FAIL' : 'ok'} (${findings.length} finding(s))`);
if (findings.length) failed += 1;

const envFindings = scanTemplateEnv(templateText);
for (const f of envFindings) {
  console.log(`verify: SECRET-LITERAL ${relative(ROOT, TEMPLATE).replace(/\\/g, '/')}:${f.line} ${f.env} (${f.reason})`);
}
console.log(`verify: template env scan ${envFindings.length ? 'FAIL' : 'ok'} (${envFindings.length} finding(s))`);
if (envFindings.length) failed += 1;

const missing = missingSecretWiring(templateText);
for (const name of missing) console.log(`verify: WIRING missing secretRef for ${name}`);
console.log(`verify: secret wiring ${missing.length ? 'FAIL' : 'ok'} (${missing.length} missing)`);
if (missing.length) failed += 1;

const devProblems = devSigninProblems(templateText, paramText);
for (const p of devProblems) console.log(`verify: DEV-SIGNIN ${p}`);
console.log(`verify: dev sign-in ${devProblems.length ? 'FAIL' : 'ok'} (${devProblems.length} problem(s))`);
if (devProblems.length) failed += 1;

const pushProblems = pushSenderProblems(templateText, paramText);
for (const p of pushProblems) console.log(`verify: PUSH-SENDER ${p}`);
console.log(`verify: push sender switch ${pushProblems.length ? 'FAIL' : 'ok'} (${pushProblems.length} problem(s))`);
if (pushProblems.length) failed += 1;
const emailProblems = emailSenderProblems(templateText, paramText);
for (const p of emailProblems) console.log(`verify: EMAIL-SENDER ${p}`);
console.log(`verify: email sender ${emailProblems.length ? 'FAIL' : 'ok'} (${emailProblems.length} problem(s))`);
if (emailProblems.length) failed += 1;

const spikeProblems = spikeS2Problems(templateText, paramText);
for (const p of spikeProblems) console.log(`verify: SPIKE-S2 ${p}`);
console.log(`verify: spike S-2 flag ${spikeProblems.length ? 'FAIL' : 'ok'} (${spikeProblems.length} problem(s))`);
if (spikeProblems.length) failed += 1;

const jobProblems = migrateJobProblems(templateText);
for (const p of jobProblems) console.log(`verify: MIGRATE-JOB ${p}`);
console.log(`verify: migrate job ${jobProblems.length ? 'FAIL' : 'ok'} (${jobProblems.length} problem(s))`);
if (jobProblems.length) failed += 1;

const tickProblems = tickJobProblems(templateText);
for (const p of tickProblems) console.log(`verify: TICK-JOB ${p}`);
console.log(`verify: tick job database wiring ${tickProblems.length ? 'FAIL' : 'ok'} (${tickProblems.length} problem(s))`);
if (tickProblems.length) failed += 1;

const storageProblems = storageAccessProblems(templateText);
for (const p of storageProblems) console.log(`verify: STORAGE ${p}`);
console.log(`verify: storage access ${storageProblems.length ? 'FAIL' : 'ok'} (${storageProblems.length} problem(s))`);
if (storageProblems.length) failed += 1;

if (failed) {
  console.log(`verify: ${failed} check(s) failed`);
  process.exit(1);
}
console.log('verify: all checks ok');
