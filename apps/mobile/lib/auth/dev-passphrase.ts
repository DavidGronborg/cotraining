// The D8 test sign-in's passphrase, remembered on this phone only when the tester asks for it, so signing in
// as tester A or B is one tap. Keychain only (expo-secure-store, WHEN_UNLOCKED_THIS_DEVICE_ONLY), like the
// token pair: never in a plaintext key-value store, never in a backup or on a migrated device. Only the test
// sign-in screen reads it, and that screen exists only while extra.devSignIn is on.
import * as SecureStore from 'expo-secure-store';

export const DEV_PASSPHRASE_KEY = 'cotraining.dev.passphrase';

const OPTIONS: SecureStore.SecureStoreOptions = {
  keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
};

export async function rememberDevPassphrase(passphrase: string): Promise<void> {
  await SecureStore.setItemAsync(DEV_PASSPHRASE_KEY, passphrase, OPTIONS);
}

/** The remembered passphrase, or null when there is none or the Keychain cannot be read. */
export async function loadDevPassphrase(): Promise<string | null> {
  try {
    const phrase = await SecureStore.getItemAsync(DEV_PASSPHRASE_KEY, OPTIONS);
    return phrase ? phrase : null;
  } catch {
    return null;
  }
}

export async function forgetDevPassphrase(): Promise<void> {
  await SecureStore.deleteItemAsync(DEV_PASSPHRASE_KEY, OPTIONS);
}
