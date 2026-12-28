import * as SecureStore from 'expo-secure-store';

import { opaque } from '../testing/fixtures';
import { DEV_PASSPHRASE_KEY, forgetDevPassphrase, loadDevPassphrase, rememberDevPassphrase } from './dev-passphrase';

const mockStore = new Map<string, string>();

jest.mock('expo-secure-store', () => ({
  WHEN_UNLOCKED_THIS_DEVICE_ONLY: 'mock-when-unlocked-this-device-only',
  setItemAsync: jest.fn(async (key: string, value: string) => {
    mockStore.set(key, value);
  }),
  getItemAsync: jest.fn(async (key: string) => mockStore.get(key) ?? null),
  deleteItemAsync: jest.fn(async (key: string) => {
    mockStore.delete(key);
  }),
}));

beforeEach(() => {
  mockStore.clear();
  jest.clearAllMocks();
});

describe('dev-passphrase', () => {
  it('writes the passphrase to SecureStore, this device only', async () => {
    await rememberDevPassphrase(opaque('phrase'));
    const [[key, value, options]] = (SecureStore.setItemAsync as jest.Mock).mock.calls;
    expect([key, value, options.keychainAccessible]).toEqual([
      DEV_PASSPHRASE_KEY,
      opaque('phrase'),
      'mock-when-unlocked-this-device-only',
    ]);
  });

  it('reads back what it wrote, and null once forgotten', async () => {
    await rememberDevPassphrase(opaque('phrase'));
    await expect(loadDevPassphrase()).resolves.toBe(opaque('phrase'));
    await forgetDevPassphrase();
    await expect(loadDevPassphrase()).resolves.toBeNull();
  });

  it('reads null when the Keychain throws', async () => {
    (SecureStore.getItemAsync as jest.Mock).mockRejectedValueOnce(new Error('locked'));
    await expect(loadDevPassphrase()).resolves.toBeNull();
  });
});
