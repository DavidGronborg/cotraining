// The submit profiles in eas.json (W10, slice wp10-runbook-release-config).
//
// Rule: eas.json submits Android to the Play internal track as a draft, names no credential, key file or store
// id but one, and its production build profile raises the Android version code (android.autoIncrement, with
// cli.appVersionSource: remote), so Play accepts every new upload. The one store id is submit.production.ios's
// ascAppId, the numeric Apple ID of the App Store Connect app (David, 2026-12-31, DECISIONS "David's
// decisions"): it is not a credential, and without it eas submit reads the bundle id from the local config,
// which outside a build is the placeholder, and creates a stray App Store Connect app for it. The App Store
// Connect API key stays on expo.dev and the Google service account key on expo.dev and in Google Cloud
// (docs/RELEASE-ANDROID.md, docs/RELEASE-IOS.md step 7). The EXPO_PUBLIC_DEV_SIGNIN
// rule for the build profiles is guarded in app.config.test.ts, not here.
//
// The deny-lists below hold key names and file suffixes only: never a real id or key path.

type Json = string | number | boolean | null | Json[] | { [key: string]: Json };

const eas = require('./eas.json') as {
  build: {
    production: { android?: Record<string, Json>; ios?: Record<string, Json> } & Record<string, Json>;
  } & Record<string, Json>;
  submit: Record<string, { android?: Record<string, Json>; ios?: Json } & Record<string, Json>>;
} & Record<string, Json>;

const CREDENTIAL_KEYS = [
  'serviceAccountKeyPath',
  'ascApiKeyPath',
  'ascApiKeyId',
  'ascApiKeyIssuerId',
  'appleId',
  'appleTeamId',
  'companyName',
];

const KEY_FILE = /\.(json|p8|p12|pem|jks|keystore)$/i;

/** Every [path, key] pair in a JSON tree. */
function keysOf(node: Json, path = ''): [string, string][] {
  if (node === null || typeof node !== 'object') return [];
  if (Array.isArray(node)) return node.flatMap((v, i) => keysOf(v, `${path}[${i}]`));
  return Object.entries(node).flatMap(([k, v]) => [
    [`${path}.${k}`, k] as [string, string],
    ...keysOf(v, `${path}.${k}`),
  ]);
}

/** Every [path, value] pair of a string value in a JSON tree. */
function stringsOf(node: Json, path = ''): [string, string][] {
  if (typeof node === 'string') return [[path, node]];
  if (node === null || typeof node !== 'object') return [];
  if (Array.isArray(node)) return node.flatMap((v, i) => stringsOf(v, `${path}[${i}]`));
  return Object.entries(node).flatMap(([k, v]) => stringsOf(v, `${path}.${k}`));
}

describe('eas.json submit profiles', () => {
  it('submits Android to the Play internal track', () => {
    expect(eas.submit.production.android?.track).toBe('internal');
  });

  it('lands each Android upload as a draft, released by hand in the Play Console', () => {
    expect(eas.submit.production.android?.releaseStatus).toBe('draft');
  });

  it('names no credential, key path or store id anywhere under submit', () => {
    const found = keysOf(eas.submit as unknown as Json, 'submit').filter(([, k]) => CREDENTIAL_KEYS.includes(k));
    expect(found).toEqual([]);
  });

  it('names no key file anywhere in eas.json', () => {
    const found = stringsOf(eas as unknown as Json).filter(([, v]) => KEY_FILE.test(v.trim()));
    expect(found).toEqual([]);
  });

  it('names the App Store Connect app by its numeric Apple ID in the production iOS profile, and nothing else', () => {
    const ios = eas.submit.production.ios as Record<string, Json> | undefined;
    expect(Object.keys(ios ?? {})).toEqual(['ascAppId']);
    expect(String(ios?.ascAppId)).toMatch(/^[0-9]{9,10}$/);
  });

  it('has an iOS submit profile only in production', () => {
    const found = Object.entries(eas.submit)
      .filter(([name, profile]) => name !== 'production' && Object.keys(profile).includes('ios'))
      .map(([name]) => name);
    expect(found).toEqual([]);
  });

  it('raises the Android version code on every production build (appVersionSource: remote)', () => {
    expect(eas.build.production.android?.autoIncrement).toBe(true);
  });
});
