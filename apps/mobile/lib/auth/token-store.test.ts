import * as SecureStore from 'expo-secure-store';

import { opaque } from '../testing/fixtures';
import { clearTokens, loadTokens, saveTokens, STORE_KEYS } from './token-store';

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

const setItem = SecureStore.setItemAsync as jest.Mock;
const tokens = () => ({ access: opaque('access-1'), refresh: opaque('refresh-1'), expiresAt: 1_900_000_000_000 });

beforeEach(() => {
  mockStore.clear();
  jest.clearAllMocks();
});

describe('token-store', () => {
  it('writes both tokens to SecureStore, this device only, the refresh token first', async () => {
    await saveTokens(tokens());
    const written = setItem.mock.calls.map(([key, value, options]) => [key, value, options.keychainAccessible]);
    expect(written).toEqual([
      [STORE_KEYS.refresh, opaque('refresh-1'), 'mock-when-unlocked-this-device-only'],
      [STORE_KEYS.access, opaque('access-1'), 'mock-when-unlocked-this-device-only'],
      [STORE_KEYS.expires, '1900000000000', 'mock-when-unlocked-this-device-only'],
    ]);
  });

  it('reads back what it wrote', async () => {
    await saveTokens(tokens());
    await expect(loadTokens()).resolves.toEqual(tokens());
  });

  it('reads null when nothing is stored or the pair is incomplete', async () => {
    await expect(loadTokens()).resolves.toBeNull();
    mockStore.set(STORE_KEYS.access, opaque('access-1'));
    await expect(loadTokens()).resolves.toBeNull();
  });

  it('clear deletes all three keys', async () => {
    await saveTokens(tokens());
    await clearTokens();
    expect((SecureStore.deleteItemAsync as jest.Mock).mock.calls.map(([k]) => k).sort()).toEqual(
      Object.values(STORE_KEYS).sort(),
    );
    expect(mockStore.size).toBe(0);
  });
});
