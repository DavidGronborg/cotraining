import { buildConfig, withoutAppleSignIn } from './app.config';

// Synthetic identifiers only: never a real bundle id or EAS project id.
const BUNDLE = 'dk.example.synthetic.cotraining';
const PROJECT = '00000000-0000-4000-8000-000000000000';
const API = 'https://api.synthetic.test';

const base = { name: 'ignored-by-config', slug: 'ignored-by-config' };

describe('buildConfig outside an EAS build (tests, expo export, expo start)', () => {
  it('uses the plain placeholder bundle id, no project id and the local api', () => {
    const cfg = buildConfig({}, base);
    expect(cfg.ios?.bundleIdentifier).toBe('invalid.cotraining.placeholder');
    expect(cfg.extra?.eas).toBeUndefined();
    expect(cfg.extra?.apiBaseUrl).toBe('http://localhost:4710');
  });

  it('takes the api base url from EXPO_PUBLIC_API_BASE_URL', () => {
    const cfg = buildConfig({ EXPO_PUBLIC_API_BASE_URL: 'http://api.synthetic.test' }, base);
    expect(cfg.extra?.apiBaseUrl).toBe('http://api.synthetic.test');
  });

  it('takes the bundle id and project id from the environment', () => {
    const cfg = buildConfig(
      { COTRAINING_IOS_BUNDLE_ID: BUNDLE, COTRAINING_EAS_PROJECT_ID: PROJECT },
      base,
    );
    expect(cfg.ios?.bundleIdentifier).toBe(BUNDLE);
    expect(cfg.extra?.eas).toEqual({ projectId: PROJECT });
  });
});

describe.each(['COTRAINING_BUILD_PROFILE', 'EAS_BUILD_PROFILE'])(
  'buildConfig in an EAS build (%s set)',
  (profileVar) => {
    describe.each(['development', 'preview', 'production'])('profile %s', (profile) => {
      const ok = {
        [profileVar]: profile,
        COTRAINING_IOS_BUNDLE_ID: BUNDLE,
        COTRAINING_EAS_PROJECT_ID: PROJECT,
        EXPO_PUBLIC_API_BASE_URL: API,
      };

      it('accepts well-formed ids and a hosted https api', () => {
        const cfg = buildConfig(ok, base);
        expect(cfg.ios?.bundleIdentifier).toBe(BUNDLE);
        expect(cfg.extra?.eas).toEqual({ projectId: PROJECT });
        expect(cfg.extra?.apiBaseUrl).toBe(API);
      });

      it('refuses a missing bundle id, naming the variable and the release doc', () => {
        const env = { ...ok, COTRAINING_IOS_BUNDLE_ID: undefined };
        expect(() => buildConfig(env, base)).toThrow(/COTRAINING_IOS_BUNDLE_ID/);
        expect(() => buildConfig(env, base)).toThrow(/docs\/RELEASE-IOS\.md/);
      });

      it('refuses a missing project id', () => {
        const env = { ...ok, COTRAINING_EAS_PROJECT_ID: '' };
        expect(() => buildConfig(env, base)).toThrow(/COTRAINING_EAS_PROJECT_ID/);
      });

      it.each([
        'invalid.cotraining.placeholder',
        'dk.example.placeholder',
        'nodots',
        '1dk.example',
        'dk..example',
      ])('refuses the bundle id %s', (bad) => {
        expect(() => buildConfig({ ...ok, COTRAINING_IOS_BUNDLE_ID: bad }, base)).toThrow(
          /COTRAINING_IOS_BUNDLE_ID/,
        );
      });

      it('refuses a project id that is not a UUID', () => {
        expect(() =>
          buildConfig({ ...ok, COTRAINING_EAS_PROJECT_ID: 'not-a-uuid' }, base),
        ).toThrow(/COTRAINING_EAS_PROJECT_ID/);
      });
    });
  },
);

describe('the api address in an EAS build', () => {
  const ids = { COTRAINING_IOS_BUNDLE_ID: BUNDLE, COTRAINING_EAS_PROJECT_ID: PROJECT };

  describe.each(['preview', 'production'])('profile %s refuses an address the phone cannot use', (profile) => {
    const env = { ...ids, COTRAINING_BUILD_PROFILE: profile };

    it('refuses a missing address instead of falling back to localhost', () => {
      expect(() => buildConfig(env, base)).toThrow(/EXPO_PUBLIC_API_BASE_URL is not set/);
      expect(() => buildConfig({ ...env, EXPO_PUBLIC_API_BASE_URL: '  ' }, base)).toThrow(
        /EXPO_PUBLIC_API_BASE_URL is not set/,
      );
    });

    it.each([
      ['http://api.synthetic.test', /not https/],
      ['api.synthetic.test', /not a URL/],
      ['https://localhost:4710', /local address/],
      ['https://LOCALHOST', /local address/],
      ['https://api.localhost', /local address/],
      ['https://devbox.local', /local address/],
      ['https://127.0.0.1:4710', /local address/],
      ['https://0.0.0.0', /local address/],
      ['https://[::1]:4710', /local address/],
      ['https://10.1.2.3', /local address/],
      ['https://192.168.1.20', /local address/],
      ['https://172.16.0.5', /local address/],
      ['https://172.31.255.1', /local address/],
    ])('refuses %s', (url, reason) => {
      expect(() => buildConfig({ ...env, EXPO_PUBLIC_API_BASE_URL: url }, base)).toThrow(reason);
    });

    it.each(['https://api.synthetic.test', 'https://172.32.0.1', 'https://api.synthetic.test:8443/v1'])(
      'accepts %s',
      (url) => {
        expect(buildConfig({ ...env, EXPO_PUBLIC_API_BASE_URL: url }, base).extra?.apiBaseUrl).toBe(url);
      },
    );
  });

  it('lets a development build keep the local compose api', () => {
    const cfg = buildConfig({ ...ids, COTRAINING_BUILD_PROFILE: 'development' }, base);
    expect(cfg.extra?.apiBaseUrl).toBe('http://localhost:4710');
  });

  it('applies to the EAS-set EAS_BUILD_PROFILE too', () => {
    expect(() => buildConfig({ ...ids, EAS_BUILD_PROFILE: 'production' }, base)).toThrow(
      /EXPO_PUBLIC_API_BASE_URL/,
    );
  });
});

describe('W16b: the shell declares the camera only, and no microphone, photo or push capability', () => {
  const cfg = buildConfig(
    { COTRAINING_IOS_BUNDLE_ID: BUNDLE, COTRAINING_EAS_PROJECT_ID: PROJECT },
    base,
  );
  type Locales = Record<string, { ios?: Record<string, unknown> }>;
  const locales = (cfg.locales ?? {}) as Locales;

  it('declares the camera usage string in da by default, and in da and en through locales', () => {
    const plist = cfg.ios?.infoPlist ?? {};
    const da = locales.da?.ios?.NSCameraUsageDescription;
    const en = locales.en?.ios?.NSCameraUsageDescription;
    expect(typeof da).toBe('string');
    expect((da as string).trim()).not.toBe('');
    expect(typeof en).toBe('string');
    expect((en as string).trim()).not.toBe('');
    expect(en).not.toBe(da);
    expect(plist.NSCameraUsageDescription).toBe(da);
    expect(plist.CFBundleAllowMixedLocalizations).toBe(true);
  });

  it('declares the camera with the flags unset too (the module is autolinked into every build)', () => {
    const bare = buildConfig({}, base);
    expect(bare.ios?.infoPlist?.NSCameraUsageDescription).toBe(cfg.ios?.infoPlist?.NSCameraUsageDescription);
    expect(bare.android?.permissions).toEqual(['android.permission.CAMERA']);
  });

  it('has no microphone, photo library or background key, in infoPlist or any locale', () => {
    const keys = [
      ...Object.keys(cfg.ios?.infoPlist ?? {}),
      ...Object.values(locales).flatMap((l) => Object.keys(l.ios ?? {})),
    ];
    expect(keys.filter((k) => /Microphone|PhotoLibrary|UIBackgroundModes/.test(k))).toEqual([]);
    expect(Object.keys(locales).sort()).toEqual(['da', 'en']);
  });

  it('asks Android for the camera permission only', () => {
    expect(cfg.android?.permissions).toEqual(['android.permission.CAMERA']);
  });

  it('has no camera or notification plugin', () => {
    const names = (cfg.plugins ?? []).map((p) => (Array.isArray(p) ? p[0] : p));
    expect(names).not.toContain('expo-camera');
    expect(names).not.toContain('expo-notifications');
  });

  it('has no push entitlement', () => {
    expect(Object.keys(cfg.ios?.entitlements ?? {})).not.toContain('aps-environment');
  });
});

describe('the D8 dev sign-in flag (EXPO_PUBLIC_DEV_SIGNIN)', () => {
  it('is off when the variable is unset', () => {
    expect(buildConfig({}, base).extra?.devSignIn).toBe(false);
  });

  it.each(['off', 'ON ', 'On', 'true', '1', 'yes', ''])('is off for %j', (raw) => {
    expect(buildConfig({ EXPO_PUBLIC_DEV_SIGNIN: raw }, base).extra?.devSignIn).toBe(false);
  });

  it.each(['on', ' on '])('is on only for exactly "on" (trimmed): %j', (raw) => {
    expect(buildConfig({ EXPO_PUBLIC_DEV_SIGNIN: raw }, base).extra?.devSignIn).toBe(true);
  });

  it('is off in the development profile as eas.json sets it', () => {
    const eas = require('./eas.json') as { build: Record<string, { env?: Record<string, string> }> };
    const env = eas.build.development.env ?? {};
    expect(env.EXPO_PUBLIC_DEV_SIGNIN).toBe('off');
    expect(buildConfig(env, base).extra?.devSignIn).toBe(false);
  });

  it('is set by no eas.json profile other than development, which sets it off', () => {
    const eas = require('./eas.json') as { build: Record<string, { env?: Record<string, string> }> };
    const set = Object.entries(eas.build)
      .filter(([, p]) => p.env?.EXPO_PUBLIC_DEV_SIGNIN !== undefined)
      .map(([name, p]) => [name, p.env?.EXPO_PUBLIC_DEV_SIGNIN]);
    expect(set).toEqual([['development', 'off']]);
  });
});

// The strip is an entitlements mod registered on the config; ExpoConfig's type does not declare `mods`.
type WithMods = { mods?: { ios?: { entitlements?: unknown } } };

describe('Sign in with Apple (COTRAINING_APPLE_SIGNIN)', () => {
  const pluginNames = (cfg: ReturnType<typeof buildConfig>) =>
    (cfg.plugins ?? []).map((p) => (Array.isArray(p) ? p[0] : p));

  it('is not configured by default, and the build strips the entitlement', () => {
    const cfg = buildConfig({}, base);
    expect(cfg.extra?.appleSignIn).toBe(false);
    expect(pluginNames(cfg)).not.toContain('expo-apple-authentication');
    expect((cfg as WithMods).mods?.ios?.entitlements).toBeDefined();
  });

  it.each(['off', 'yes', 'ON'])('stays off for %j', (raw) => {
    expect(buildConfig({ COTRAINING_APPLE_SIGNIN: raw }, base).extra?.appleSignIn).toBe(false);
  });

  it('is configured for exactly "on", with the plugin and without the strip', () => {
    const cfg = buildConfig({ COTRAINING_APPLE_SIGNIN: 'on' }, base);
    expect(cfg.extra?.appleSignIn).toBe(true);
    expect(pluginNames(cfg)).toContain('expo-apple-authentication');
    expect((cfg as WithMods).mods?.ios?.entitlements).toBeUndefined();
  });

  it('the strip deletes only the Sign in with Apple entitlement', () => {
    const entitlements: Record<string, unknown> = {
      'com.apple.developer.applesignin': ['Default'],
      'keychain-access-groups': ['synthetic'],
    };
    expect(withoutAppleSignIn(entitlements)).toEqual({ 'keychain-access-groups': ['synthetic'] });
  });

  it('declares the usesAppleSignIn capability only with the flag', () => {
    expect(buildConfig({}, base).ios?.usesAppleSignIn).toBeUndefined();
    expect(buildConfig({ COTRAINING_APPLE_SIGNIN: 'on' }, base).ios?.usesAppleSignIn).toBe(true);
  });

  // W14d: the committed hosted profiles build with the button and the entitlement, so a TestFlight build
  // from eas.json can sign in with Apple; the development profile keeps it off.
  it.each(['preview', 'production'])('is on in the hosted %s profile as eas.json sets it', (profile) => {
    const eas = require('./eas.json') as { build: Record<string, { env?: Record<string, string> }> };
    const env = eas.build[profile].env ?? {};
    expect(env.COTRAINING_APPLE_SIGNIN).toBe('on');
    const cfg = buildConfig(env, base);
    expect(cfg.extra?.appleSignIn).toBe(true);
    expect(cfg.ios?.usesAppleSignIn).toBe(true);
    expect(pluginNames(cfg)).toContain('expo-apple-authentication');
    expect((cfg as WithMods).mods?.ios?.entitlements).toBeUndefined();
  });

  it('is set by the hosted profiles only', () => {
    const eas = require('./eas.json') as { build: Record<string, { env?: Record<string, string> }> };
    const set = Object.entries(eas.build)
      .filter(([, p]) => p.env?.COTRAINING_APPLE_SIGNIN !== undefined)
      .map(([name, p]) => [name, p.env?.COTRAINING_APPLE_SIGNIN]);
    expect(set).toEqual([
      ['preview', 'on'],
      ['production', 'on'],
    ]);
  });
});

describe('the magic-link entry flag (EXPO_PUBLIC_MAGIC_LINK, W14d)', () => {
  it('is off when the variable is unset', () => {
    expect(buildConfig({}, base).extra?.magicLink).toBe(false);
  });

  it.each(['off', 'On', 'ON', 'true', ''])('is off for %j', (raw) => {
    expect(buildConfig({ EXPO_PUBLIC_MAGIC_LINK: raw }, base).extra?.magicLink).toBe(false);
  });

  it('is on for exactly "on"', () => {
    expect(buildConfig({ EXPO_PUBLIC_MAGIC_LINK: 'on' }, base).extra?.magicLink).toBe(true);
  });

  it('is set by no eas.json profile (expo.dev only, once the API sends mail)', () => {
    const eas = require('./eas.json') as { build: Record<string, { env?: Record<string, string> }> };
    const set = Object.entries(eas.build).filter(([, p]) => p.env?.EXPO_PUBLIC_MAGIC_LINK !== undefined);
    expect(set).toEqual([]);
  });
});

describe('no eas.json profile commits a Google client id (W14d)', () => {
  it('leaves EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID to expo.dev', () => {
    const eas = require('./eas.json') as { build: Record<string, { env?: Record<string, string> }> };
    const set = Object.entries(eas.build).filter(
      ([, p]) => p.env?.EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID !== undefined,
    );
    expect(set).toEqual([]);
  });
});

describe('Google sign-in (EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID)', () => {
  // A synthetic client id in Google's shape; never a real one.
  const GOOGLE = '000000000000-synthetic.apps.googleusercontent.com';
  const ids = { COTRAINING_IOS_BUNDLE_ID: BUNDLE, COTRAINING_EAS_PROJECT_ID: PROJECT };

  it('is unset by default, and the scheme is cotraining alone', () => {
    const cfg = buildConfig({}, base);
    expect(cfg.extra?.googleIosClientId).toBeUndefined();
    expect(cfg.scheme).toBe('cotraining');
  });

  it('takes the client id and adds its reversed redirect scheme', () => {
    const cfg = buildConfig({ EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID: GOOGLE }, base);
    expect(cfg.extra?.googleIosClientId).toBe(GOOGLE);
    expect(cfg.scheme).toEqual(['cotraining', 'com.googleusercontent.apps.000000000000-synthetic']);
  });

  it('refuses a malformed client id in an EAS build', () => {
    expect(() =>
      buildConfig(
        { ...ids, COTRAINING_BUILD_PROFILE: 'development', EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID: 'not-a-client-id' },
        base,
      ),
    ).toThrow(/EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID/);
  });

  it('accepts a well-formed client id in an EAS build', () => {
    const cfg = buildConfig(
      { ...ids, COTRAINING_BUILD_PROFILE: 'development', EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID: GOOGLE },
      base,
    );
    expect(cfg.extra?.googleIosClientId).toBe(GOOGLE);
  });
});

describe('the invite universal link (COTRAINING_LINK_DOMAIN, W5)', () => {
  // A synthetic host only; the real domain and its association file are David's.
  const DOMAIN = 'links.synthetic.test';
  const ids = { COTRAINING_IOS_BUNDLE_ID: BUNDLE, COTRAINING_EAS_PROJECT_ID: PROJECT };

  it('is unset by default: no associated domain, no link domain, the scheme alone', () => {
    const cfg = buildConfig({}, base);
    expect(cfg.ios?.associatedDomains).toBeUndefined();
    expect(cfg.extra?.linkDomain).toBeUndefined();
    expect(cfg.scheme).toBe('cotraining');
  });

  it('adds the applinks domain and extra.linkDomain when set', () => {
    const cfg = buildConfig({ COTRAINING_LINK_DOMAIN: DOMAIN }, base);
    expect(cfg.ios?.associatedDomains).toEqual([`applinks:${DOMAIN}`]);
    expect(cfg.extra?.linkDomain).toBe(DOMAIN);
  });

  it.each(['https://links.synthetic.test', 'links.synthetic.test/i', 'links.synthetic.test:443', '*.synthetic.test', 'localhost'])(
    'ignores the malformed %j outside an EAS build',
    (domain) => {
      const cfg = buildConfig({ COTRAINING_LINK_DOMAIN: domain }, base);
      expect(cfg.ios?.associatedDomains).toBeUndefined();
      expect(cfg.extra?.linkDomain).toBeUndefined();
    },
  );

  it('refuses a malformed value in an EAS build, naming the variable', () => {
    expect(() =>
      buildConfig({ ...ids, COTRAINING_BUILD_PROFILE: 'development', COTRAINING_LINK_DOMAIN: 'https://x.synthetic.test' }, base),
    ).toThrow(/COTRAINING_LINK_DOMAIN/);
  });

  it('accepts a bare host name in an EAS build', () => {
    const cfg = buildConfig({ ...ids, COTRAINING_BUILD_PROFILE: 'development', COTRAINING_LINK_DOMAIN: DOMAIN }, base);
    expect(cfg.ios?.associatedDomains).toEqual([`applinks:${DOMAIN}`]);
  });
});
