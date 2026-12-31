// Synthetic values only: no real Team id, package or certificate fingerprint appears here.
import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';

import { ASSOCIATION_PATHS, PLACEHOLDER_PACKAGE, buildAssociation, writeAssociation } from './write-association.mjs';

const SYNTHETIC_APP_ID = 'SYNTHAAAAA.dk.example.synthetic';
const SYNTHETIC_PACKAGE = 'dk.example.synthetic';
const SYNTHETIC_CERT = Array(32).fill('AA').join(':');

test('unset env gives empty id lists and the invalid placeholder package', () => {
  const { apple, android } = buildAssociation({});
  assert.deepEqual(apple.applinks.details[0].appIDs, []);
  assert.deepEqual(apple.applinks.details[0].components, [{ '/': '/i/*' }, { '/': '/auth/magic-link' }]);
  assert.equal(android[0].target.package_name, PLACEHOLDER_PACKAGE);
  assert.deepEqual(android[0].target.sha256_cert_fingerprints, []);
  assert.deepEqual(android[0].relation, ['delegate_permission/common.handle_all_urls']);
});

test('synthetic values set in env appear in the output', () => {
  const { apple, android } = buildAssociation({
    COTRAINING_APPLE_APP_IDS: `${SYNTHETIC_APP_ID}, SYNTHBBBBB.dk.example.other`,
    COTRAINING_ANDROID_PACKAGE: SYNTHETIC_PACKAGE,
    COTRAINING_ANDROID_CERT_SHA256: SYNTHETIC_CERT,
  });
  assert.deepEqual(apple.applinks.details[0].appIDs, [SYNTHETIC_APP_ID, 'SYNTHBBBBB.dk.example.other']);
  assert.equal(android[0].target.package_name, SYNTHETIC_PACKAGE);
  assert.deepEqual(android[0].target.sha256_cert_fingerprints, [SYNTHETIC_CERT]);
});

for (const [name, env, variable] of [
  ['a malformed app id', { COTRAINING_APPLE_APP_IDS: 'not-an-app-id' }, 'COTRAINING_APPLE_APP_IDS'],
  ['a malformed package', { COTRAINING_ANDROID_PACKAGE: 'no dots here' }, 'COTRAINING_ANDROID_PACKAGE'],
  ['a malformed fingerprint', { COTRAINING_ANDROID_CERT_SHA256: 'AA:BB:zz' }, 'COTRAINING_ANDROID_CERT_SHA256'],
]) {
  test(`${name} fails, naming the variable and never echoing the value`, () => {
    assert.throws(
      () => buildAssociation(env),
      (err) => err.message.includes(variable) && !err.message.includes(Object.values(env)[0]),
    );
  });
}

test('strict mode refuses unset values, naming every variable', () => {
  assert.throws(
    () => buildAssociation({}, { strict: true }),
    (err) =>
      ['COTRAINING_APPLE_APP_IDS', 'COTRAINING_ANDROID_PACKAGE', 'COTRAINING_ANDROID_CERT_SHA256'].every((v) =>
        err.message.includes(`${v} is not set`),
      ),
  );
});

test('strict mode accepts well-formed synthetic values', () => {
  const { apple } = buildAssociation(
    {
      COTRAINING_APPLE_APP_IDS: SYNTHETIC_APP_ID,
      COTRAINING_ANDROID_PACKAGE: SYNTHETIC_PACKAGE,
      COTRAINING_ANDROID_CERT_SHA256: SYNTHETIC_CERT,
    },
    { strict: true },
  );
  assert.deepEqual(apple.applinks.details[0].appIDs, [SYNTHETIC_APP_ID]);
});

test('writeAssociation writes the three files as JSON into an existing directory', () => {
  const dir = mkdtempSync(join(tmpdir(), 'cotraining-web-assoc-'));
  try {
    writeAssociation(dir, { COTRAINING_APPLE_APP_IDS: SYNTHETIC_APP_ID });
    for (const p of ASSOCIATION_PATHS) {
      assert.ok(existsSync(join(dir, p)), p);
      JSON.parse(readFileSync(join(dir, p), 'utf8'));
    }
    assert.equal(
      readFileSync(join(dir, ASSOCIATION_PATHS[0]), 'utf8'),
      readFileSync(join(dir, ASSOCIATION_PATHS[1]), 'utf8'),
    );
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('writeAssociation refuses a missing export directory', () => {
  assert.throws(() => writeAssociation(join(tmpdir(), 'cotraining-web-no-such-dir-synthetic'), {}), /next build/);
});
