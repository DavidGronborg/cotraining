// Negative control 2 (task): tokens are never written to AsyncStorage or any plaintext store.
// (a) no app source imports or names AsyncStorage, or writes localStorage; (b) no dependency is an
// async-storage package; (c) a full session (sign-in, refresh, sign-out) never calls AsyncStorage, and
// both tokens reach expo-secure-store.
import { readdirSync, readFileSync, statSync } from 'fs';
import { join, relative, sep } from 'path';

import { ApiError } from '../api/http';
import { BASE, me, opaque, pair } from '../testing/fixtures';
import { createSessionStore, defaultDeps } from './session';

const APP_ROOT = join(__dirname, '..', '..');
const SKIP_DIRS = new Set(['node_modules', 'dist', '.expo']);
const THIS_FILE = relative(APP_ROOT, __filename);
const SOURCE = /\.(ts|tsx|js|json)$/;
// Built from parts so this file's own text never matches what it looks for.
const FORBIDDEN = [
  new RegExp(['@react-native', '-async-storage'].join('')),
  new RegExp(['Async', 'Storage'].join('')),
  new RegExp(['local', 'Storage\\s*(\\.\\s*setItem|\\[)'].join('')),
];

function sources(dir: string): string[] {
  const out: string[] = [];
  for (const name of readdirSync(dir)) {
    if (SKIP_DIRS.has(name)) continue;
    const path = join(dir, name);
    if (statSync(path).isDirectory()) out.push(...sources(path));
    else if (SOURCE.test(name)) out.push(path);
  }
  return out;
}

const mockSecure = new Map<string, string>();
const mockAsyncSetItem = jest.fn();

jest.mock('expo-secure-store', () => ({
  WHEN_UNLOCKED_THIS_DEVICE_ONLY: 'mock-when-unlocked-this-device-only',
  setItemAsync: jest.fn(async (k: string, v: string) => {
    mockSecure.set(k, v);
  }),
  getItemAsync: jest.fn(async (k: string) => mockSecure.get(k) ?? null),
  deleteItemAsync: jest.fn(async (k: string) => {
    mockSecure.delete(k);
  }),
}));
// A spy in place of the package (which is not installed): any write to it fails (c).
jest.mock(
  ['@react-native', '-async-storage/async-storage'].join(''),
  () => ({ __esModule: true, default: { setItem: mockAsyncSetItem, multiSet: mockAsyncSetItem } }),
  { virtual: true },
);

describe('no AsyncStorage for tokens', () => {
  it('(a) no source file under apps/mobile names AsyncStorage or writes localStorage', () => {
    const hits = sources(APP_ROOT)
      .filter((path) => relative(APP_ROOT, path) !== THIS_FILE)
      .flatMap((path) => {
        const text = readFileSync(path, 'utf8').replace(/\r\n/g, '\n');
        return FORBIDDEN.filter((re) => re.test(text)).map((re) => `${relative(APP_ROOT, path).split(sep).join('/')}: ${re}`);
      });
    expect(hits).toEqual([]);
  });

  it('(b) no dependency of the app is an async-storage package', () => {
    const pkg = JSON.parse(readFileSync(join(APP_ROOT, 'package.json'), 'utf8')) as Record<string, unknown>;
    const names = ['dependencies', 'devDependencies', 'peerDependencies', 'optionalDependencies'].flatMap((k) =>
      Object.keys((pkg[k] as Record<string, string> | undefined) ?? {}),
    );
    expect(names.filter((n) => /async-storage/i.test(n))).toEqual([]);
  });

  it('(c) a full session writes both tokens to SecureStore and never to AsyncStorage', async () => {
    const SecureStore = jest.requireMock('expo-secure-store') as { setItemAsync: jest.Mock };
    const api = {
      ...defaultDeps.api,
      signInWithProviderToken: jest.fn().mockResolvedValue(pair('1')),
      refreshTokens: jest.fn().mockResolvedValue(pair('2')),
      signOut: jest.fn().mockResolvedValue(undefined),
      getMe: jest
        .fn()
        .mockResolvedValueOnce(me())
        .mockRejectedValueOnce(new ApiError('unauthorized', 'answered 401', 401))
        .mockResolvedValue(me()),
      updateMe: jest.fn(),
    };
    const s = createSessionStore({
      ...defaultDeps,
      baseUrl: () => BASE,
      api,
      // The production wiring itself (review F-m3): a plaintext store wired into defaultDeps fails here.
      applyLocale: async () => {},
    });

    await s.getState().signInWithProvider({ provider: 'apple', idToken: opaque('id'), nonce: opaque('nonce') });
    await s.getState().loadMe(); // 401, then the rotation
    await s.getState().signOut();

    const values = SecureStore.setItemAsync.mock.calls.map(([, v]) => v);
    expect(values).toEqual(
      expect.arrayContaining([opaque('access-1'), opaque('refresh-1'), opaque('access-2'), opaque('refresh-2')]),
    );
    expect(api.refreshTokens).toHaveBeenCalledTimes(1);
    expect(mockAsyncSetItem).not.toHaveBeenCalled();
    expect(mockSecure.size).toBe(0);
  });
});
