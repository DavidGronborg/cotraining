// The token pair, in the Keychain only (expo-secure-store), never in a plaintext key-value store
// (the guard test beside this file fails on one). WHEN_UNLOCKED_THIS_DEVICE_ONLY keeps the tokens out of backups and
// off a migrated device. The refresh token is written first: it is the one that cannot be recovered.
import * as SecureStore from 'expo-secure-store';

export type StoredTokens = {
  access: string;
  refresh: string;
  /** Epoch milliseconds when the access token expires. */
  expiresAt: number;
};

export const STORE_KEYS = {
  access: 'cotraining.auth.access',
  refresh: 'cotraining.auth.refresh',
  expires: 'cotraining.auth.expires',
} as const;

const OPTIONS: SecureStore.SecureStoreOptions = {
  keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
};

export async function saveTokens(tokens: StoredTokens): Promise<void> {
  await SecureStore.setItemAsync(STORE_KEYS.refresh, tokens.refresh, OPTIONS);
  await SecureStore.setItemAsync(STORE_KEYS.access, tokens.access, OPTIONS);
  await SecureStore.setItemAsync(STORE_KEYS.expires, String(tokens.expiresAt), OPTIONS);
}

/** The stored pair, or null when there is none or it is incomplete. */
export async function loadTokens(): Promise<StoredTokens | null> {
  const [access, refresh, expires] = await Promise.all([
    SecureStore.getItemAsync(STORE_KEYS.access, OPTIONS),
    SecureStore.getItemAsync(STORE_KEYS.refresh, OPTIONS),
    SecureStore.getItemAsync(STORE_KEYS.expires, OPTIONS),
  ]);
  if (!access || !refresh) return null;
  const expiresAt = Number(expires);
  return { access, refresh, expiresAt: Number.isFinite(expiresAt) ? expiresAt : 0 };
}

export async function clearTokens(): Promise<void> {
  await Promise.all(Object.values(STORE_KEYS).map((key) => SecureStore.deleteItemAsync(key, OPTIONS)));
}
