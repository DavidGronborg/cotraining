import { buildConfig } from './app.config';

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

describe('D6: the shell declares no camera, microphone, photo or push capability', () => {
  const cfg = buildConfig(
    { COTRAINING_IOS_BUNDLE_ID: BUNDLE, COTRAINING_EAS_PROJECT_ID: PROJECT },
    base,
  );

  it('has no permission strings in infoPlist', () => {
    const keys = Object.keys(cfg.ios?.infoPlist ?? {});
    expect(keys.filter((k) => /Camera|Microphone|PhotoLibrary/.test(k))).toEqual([]);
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
