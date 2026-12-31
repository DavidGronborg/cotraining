#!/usr/bin/env node
// Writes the two link-association files into the static export, after `next build`. The Apple file claims two
// paths for the app: the invite link `/i/*` (W5) and the mailed sign-in link `/auth/magic-link` (W14d,
// `/auth/magic-link?token=…`; round 1 narrowed it from `/auth/*`, review F-m10); every other path stays on the web.
//
//   out/.well-known/apple-app-site-association   (and a copy at out/apple-app-site-association)
//   out/.well-known/assetlinks.json
//
// The ids come from configuration only, never from the repository (apps/web/AGENTS.md):
//
//   COTRAINING_APPLE_APP_IDS        comma-separated TEAMID.bundle.id values
//   COTRAINING_ANDROID_PACKAGE      the Android package name (reverse DNS)
//   COTRAINING_ANDROID_CERT_SHA256  comma-separated SHA-256 certificate fingerprints (32 colon-separated hex pairs)
//
// Unset, the files are valid JSON with empty id lists and the plainly invalid package
// `invalid.cotraining.placeholder`, as apps/mobile/app.config.ts does outside a build. A set value must be
// well formed or the script exits 1. Strict mode (`--strict` or COTRAINING_WEB_STRICT=1, for David's deploy)
// also refuses an unset value. An error names the variable, never its value.
//
// Zero dependencies; the export directory is resolved from this file, never from the cwd.
import { copyFileSync, existsSync, mkdirSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

export const PLACEHOLDER_PACKAGE = 'invalid.cotraining.placeholder';
export const INVITE_COMPONENT = '/i/*';
export const AUTH_COMPONENT = '/auth/magic-link';

const APPLE_APP_ID = /^[A-Z0-9]{10}\.[A-Za-z0-9.-]+$/;
const ANDROID_PACKAGE = /^[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z][a-zA-Z0-9_]*)+$/;
const CERT_SHA256 = /^[0-9A-F]{2}(:[0-9A-F]{2}){31}$/;

export const ASSOCIATION_PATHS = [
  join('.well-known', 'apple-app-site-association'),
  'apple-app-site-association',
  join('.well-known', 'assetlinks.json'),
];

function list(value) {
  return value === undefined || value.trim() === ''
    ? []
    : value
        .split(',')
        .map((v) => v.trim())
        .filter((v) => v !== '');
}

// Pure: env -> { apple, android }. Throws an Error naming the variable on a malformed (or, strict, unset) value.
export function buildAssociation(env, { strict = false } = {}) {
  const problems = [];
  const appIds = list(env.COTRAINING_APPLE_APP_IDS);
  const certs = list(env.COTRAINING_ANDROID_CERT_SHA256);
  const pkgRaw = (env.COTRAINING_ANDROID_PACKAGE ?? '').trim();

  if (appIds.some((id) => !APPLE_APP_ID.test(id))) {
    problems.push('COTRAINING_APPLE_APP_IDS is malformed (expected comma-separated TEAMID.bundle.id)');
  } else if (strict && appIds.length === 0) {
    problems.push('COTRAINING_APPLE_APP_IDS is not set');
  }
  if (pkgRaw !== '' && !ANDROID_PACKAGE.test(pkgRaw)) {
    problems.push('COTRAINING_ANDROID_PACKAGE is malformed (expected a reverse-DNS package name)');
  } else if (strict && pkgRaw === '') {
    problems.push('COTRAINING_ANDROID_PACKAGE is not set');
  }
  if (certs.some((c) => !CERT_SHA256.test(c))) {
    problems.push('COTRAINING_ANDROID_CERT_SHA256 is malformed (expected 32 colon-separated upper-case hex pairs)');
  } else if (strict && certs.length === 0) {
    problems.push('COTRAINING_ANDROID_CERT_SHA256 is not set');
  }
  if (problems.length > 0) throw new Error(problems.join('; '));

  return {
    apple: { applinks: { details: [{ appIDs: appIds, components: [{ '/': INVITE_COMPONENT }, { '/': AUTH_COMPONENT }] }] } },
    android: [
      {
        relation: ['delegate_permission/common.handle_all_urls'],
        target: {
          namespace: 'android_app',
          package_name: pkgRaw === '' ? PLACEHOLDER_PACKAGE : pkgRaw,
          sha256_cert_fingerprints: certs,
        },
      },
    ],
  };
}

// Writes the three files under outDir. Throws when outDir does not exist (run `next build` first).
export function writeAssociation(outDir, env, options) {
  if (!existsSync(outDir)) throw new Error(`${outDir} does not exist: run next build first`);
  const { apple, android } = buildAssociation(env, options);
  const appleText = `${JSON.stringify(apple, null, 2)}\n`;
  const [appleWellKnown, appleRoot, assetlinks] = ASSOCIATION_PATHS.map((p) => join(outDir, p));
  mkdirSync(dirname(appleWellKnown), { recursive: true });
  writeFileSync(appleWellKnown, appleText);
  copyFileSync(appleWellKnown, appleRoot);
  writeFileSync(assetlinks, `${JSON.stringify(android, null, 2)}\n`);
  return [appleWellKnown, appleRoot, assetlinks];
}

const isMain = process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  const outDir = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'out');
  const strict = process.argv.includes('--strict') || process.env.COTRAINING_WEB_STRICT === '1';
  try {
    const written = writeAssociation(outDir, process.env, { strict });
    console.log(`write-association: wrote ${written.length} files${strict ? ' (strict)' : ''}`);
  } catch (err) {
    console.error(`write-association: ${err.message}`);
    process.exit(1);
  }
}
