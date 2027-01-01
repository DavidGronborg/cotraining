#!/usr/bin/env node
// Secret scan (AC-X9): the tracked tree and the staged diff, one rule set for the local check and CI.
//
//   node scripts/secret-scan.mjs               scan this repository (tracked files + staged blobs)
//   node scripts/secret-scan.mjs --root <dir>  scan another git work tree (the tests use a temp repo)
//
// Zero dependencies. `git` is spawned directly with constant argument lists, never through a shell.
// A finding prints path, line, rule id and a redacted shape (first 4 characters and the length), never
// the matched value, so a leak does not reach a CI log. Exit 0: no finding; 1: a finding or a stale
// allowlist entry; 2: a git error or an unknown flag.
//
// Every allowlist entry carries a reason (docs/DECISIONS.md, W1b). When the scan runs on this
// repository, an entry that no longer applies fails the scan, so the list cannot rot.
import { spawnSync } from 'node:child_process';
import { readFileSync, realpathSync, statSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');

const NAME_PATTERN = '[A-Za-z0-9_.-]*(?:password|passwd|pwd|secret|token|api[_-]?key|client[_-]?secret)[A-Za-z0-9_.-]*';

/** One regular expression per rule id. Each is global so every match in a text is reported. */
export const RULES = [
  ['aws-access-key-id', /\b(?:AKIA|ASIA)[A-Z0-9]{16}\b/g],
  ['private-key', /-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY(?: BLOCK)?-----/g],
  ['github-token', /\b(?:gh[pousr]_[A-Za-z0-9]{36}\b|github_pat_[A-Za-z0-9_]{60,})/g],
  ['slack-token', /\bxox[abprs]-[A-Za-z0-9-]{10,}/g],
  ['api-secret-key', /\bsk-(?:ant-)?[A-Za-z0-9_-]{20,}/g],
  ['azure-account-key', /AccountKey=[A-Za-z0-9+/=]{40,}/g],
  ['jwt', /\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}/g],
  ['url-credentials', /[a-z][a-z0-9+.-]*:\/\/[^\s:/@'"]+:[^\s@/'"]{3,}@/g],
  // A secret-named key assigned a literal of 8+ characters without whitespace: quoted (code, JSON) or
  // bare (YAML, .env). A value starting with `$` is a reference (`${{ secrets.X }}`, `${VAR}`, `$VAR`)
  // and passes. A bare value must end its line (an optional `# comment` aside) and hold a character
  // outside letters, `_` and `.`, so an identifier or dotted reference (`password: pgAdminPassword`),
  // a call and a template pass.
  [
    'generic-assignment',
    new RegExp(
      `\\b${NAME_PATTERN}["']?[ \\t]*[:=][ \\t]*(?:(["'])(?!\\$)[^\\s"']{8,}\\1|(?![$"'{(<\\[])(?=[^\\s"'#,;)}\\]]*[^A-Za-z_.\\s"'#,;)}\\]])[^\\s"'#,;)}\\]]{8,}(?=[ \\t]*(?:#.*)?$))`,
      'gim',
    ),
  ],
];

/**
 * Known-safe matches. `value`: the matched text contains `match`. `path`: the file's repository-relative
 * path equals `match`, and only for the rule ids in its `rules` list, so a path entry can never silence
 * every rule in a file (a credential URL in a lockfile is still flagged). Every entry needs a reason, and
 * every `path` entry a non-empty `rules` list. An optional `rules` list narrows a `value` entry too.
 *
 * No `path` entry is needed today: package-lock.json and services/api/uv.lock produce no finding (their
 * hashes match no rule), so the two earlier lockfile entries were removed (review F-M1, 2026-12-21).
 */
export const ALLOWLIST = [
  {
    kind: 'value',
    match: 'dev-only-not-a-secret',
    reason: 'Local compose Postgres placeholder, not a secret (docs/DECISIONS.md W0 decision 8, CLAUDE.md "No secrets")',
  },
  {
    kind: 'value',
    match: 'Planted-not-a-real-1',
    reason: 'Synthetic planted value of the infra/verify.mjs self-test, quoted in the W1a infra tracking logs',
  },
  {
    kind: 'value',
    match: '4633458b-17de-408a-b874-0445c86b69e6',
    reason: 'Built-in Azure role definition id (Key Vault Secrets User) in infra/main.bicep: public, not a credential',
  },
  {
    kind: 'value',
    match: 'scheme://user:pass@',
    reason:
      'Literal placeholder for the credential-URL shape, quoted in the wp2-event-store-roles tracking logs (round-1 plan, round-2 research): no host and no credential; docs/DECISIONS.md W2 decision 15',
  },
  {
    kind: 'value',
    match: 'dev-signin-passphrase',
    reason:
      'Key Vault secret name, not its value: infra/main.dev.bicepparam devSigninPassphraseSecretName (docs/DEPLOY.md "The dev sign-in"); the param name is fixed by infra/main.bicep',
  },
  {
    kind: 'value',
    match: 'jwt_tokens.py:41-117',
    rules: ['generic-assignment'],
    reason:
      'A file and line-range citation (services/api/cotraining/adapters/auth/jwt_tokens.py) in the wp9-report-block-admin research log, not a credential; W10',
  },
  {
    kind: 'value',
    match: 'ACCESS_TOKEN_ENV = "COTRAINING_EXPO_ACCESS_TOKEN"',
    rules: ['generic-assignment'],
    reason:
      'An environment variable name assigned to its constant, quoted in the wp7-expo-push-sender plan (services/api/cotraining/adapters/push/config.py), not a credential; W14c, allowlisted in W15e (wp1-signin-live-r1)',
  },
  {
    kind: 'value',
    match: 'token":"<synthetic>"',
    rules: ['generic-assignment'],
    reason:
      'A synthetic placeholder in the first-frame auth shape, quoted in the wp4-mobile-live-client plan (apps/mobile features/live), not a credential; W16b, allowlisted in Scenelys S1',
  },
];

const BINARY_PROBE = 8000;
const MAX_BYTES = 2 * 1024 * 1024;

const lf = (text) => text.replace(/\r\n/g, '\n');

/** Pure: every rule match in `text`, as `{ path, line, rule, match }`, before the allowlist. */
export function rawFindings(relPath, text) {
  const body = lf(text);
  const out = [];
  for (const [rule, re] of RULES) {
    re.lastIndex = 0;
    for (const m of body.matchAll(re)) {
      const line = body.slice(0, m.index).split('\n').length;
      out.push({ path: relPath, line, rule, match: m[0] });
    }
  }
  return out;
}

/** Which allowlist entry, if any, covers a finding. A `path` entry without a `rules` list covers nothing. */
export function allowedBy(finding, allowlist = ALLOWLIST) {
  const covers = (e) => {
    if (e.kind === 'path') return finding.path === e.match && Array.isArray(e.rules) && e.rules.includes(finding.rule);
    if (Array.isArray(e.rules) && !e.rules.includes(finding.rule)) return false;
    return finding.match.includes(e.match);
  };
  return allowlist.find(covers) ?? null;
}

/** Pure: the findings in `text` that no allowlist entry covers, as `{ path, line, rule }`. */
export function scanText(relPath, text, allowlist = ALLOWLIST) {
  return rawFindings(relPath, text)
    .filter((f) => !allowedBy(f, allowlist))
    .map(({ path, line, rule }) => ({ path, line, rule }));
}

/** The shape of a match without its value: first 4 characters and the length. */
export function redact(match) {
  return `${match.slice(0, 4)}…(${match.length} chars)`;
}

/**
 * Pure: allowlist entries that applied to nothing. `used` holds entries that suppressed a finding. A `path`
 * entry is stale when no tracked file has its path or when it suppressed nothing.
 */
export function staleEntries(allowlist, used, trackedPaths) {
  return allowlist.filter((e) => (e.kind === 'path' ? !trackedPaths.has(e.match) || !used.has(e) : !used.has(e)));
}

/** True when two paths name the same directory (symlinks, 8.3 short names and case resolved). */
function samePath(a, b) {
  try {
    return realpathSync.native(a) === realpathSync.native(b);
  } catch {
    return resolve(a) === resolve(b);
  }
}

function git(root, argv) {
  const r = spawnSync('git', ['-C', root, ...argv], { encoding: 'buffer', maxBuffer: 256 * 1024 * 1024 });
  if (r.error) throw new Error(`git could not run: ${r.error.message}`);
  if (r.status !== 0) throw new Error(`git ${argv[0]} failed: ${r.stderr.toString('utf8').trim()}`);
  return r.stdout;
}

const nulList = (buf) => buf.toString('utf8').split('\0').filter(Boolean);

function isBinary(buf) {
  return buf.subarray(0, BINARY_PROBE).includes(0);
}

/**
 * Scans the tracked tree (working-tree bytes of every tracked file that exists) and the staged diff
 * (each added, copied, modified or renamed blob in the index). Returns findings with their match, the
 * allowlist entries used, the tracked paths, the skipped large files and the file count.
 */
export function scanRepo(root, allowlist = ALLOWLIST) {
  const findings = [];
  const used = new Set();
  const skippedLarge = [];
  let files = 0;
  const tracked = nulList(git(root, ['ls-files', '-z']));
  const consider = (label, path, buf) => {
    if (buf.length > MAX_BYTES) {
      skippedLarge.push(label);
      return;
    }
    if (isBinary(buf)) return;
    files += 1;
    for (const f of rawFindings(path, buf.toString('utf8'))) {
      const entry = allowedBy(f, allowlist);
      if (entry) used.add(entry);
      else findings.push({ ...f, path: label });
    }
  };
  for (const path of tracked) {
    const abs = join(root, path);
    let st;
    try {
      st = statSync(abs);
    } catch {
      continue; // tracked but deleted in the working tree
    }
    if (!st.isFile()) continue;
    if (st.size > MAX_BYTES) {
      skippedLarge.push(path);
      continue;
    }
    consider(path, path, readFileSync(abs));
  }
  const staged = nulList(git(root, ['diff', '--cached', '--name-only', '-z', '--diff-filter=ACMR']));
  for (const path of staged) {
    consider(`${path} (staged)`, path, git(root, ['show', `:${path}`]));
  }
  return { findings, used, tracked: new Set(tracked), skippedLarge, files };
}

function main(argv) {
  let root = REPO_ROOT;
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] === '--root' && argv[i + 1]) {
      root = resolve(argv[i + 1]);
      i += 1;
    } else {
      console.error(`secret-scan: unknown flag ${argv[i]} (use --root <dir>)`);
      return 2;
    }
  }
  let result;
  try {
    result = scanRepo(root);
  } catch (err) {
    console.error(`secret-scan: ${err.message}`);
    return 2;
  }
  const { findings, used, tracked, skippedLarge, files } = result;
  for (const f of findings) console.log(`secret-scan: ${f.path}:${f.line} ${f.rule} ${redact(f.match)}`);
  for (const p of skippedLarge) console.log(`secret-scan: skipped ${p} (over ${MAX_BYTES} bytes)`);
  // The allowlist describes the repository this script lives in; another root (a test's temp repo) is not
  // checked for it. scripts/secret-scan.test.mjs runs a copy of this script inside a temp repo to cover it.
  const stale = samePath(root, REPO_ROOT) ? staleEntries(ALLOWLIST, used, tracked) : [];
  for (const e of stale) console.log(`secret-scan: stale allowlist entry ${e.kind} ${e.match}`);
  console.log(`secret-scan: ${files} files, ${findings.length} findings`);
  return findings.length || stale.length ? 1 : 0;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2));
}
