// Sign in with Apple, behind its configuration. While COTRAINING_APPLE_SIGNIN is not `on` the build has
// no entitlement (app.config.ts), so the button is never offered: the screen says plainly it is not set up.
import * as AppleAuthentication from 'expo-apple-authentication';
import { Platform } from 'react-native';

import { displayNameFromApple } from '../apple-name';
import { appleSignInConfigured } from '../flags';
import { makeNonce } from '../nonce';
import type { PendingCredential } from '../session';

export type ProviderAvailability = 'ready' | 'not-configured' | 'unavailable';

export type ProviderResult = { kind: 'credential'; credential: PendingCredential } | { kind: 'cancelled' };

export async function appleAvailability(): Promise<ProviderAvailability> {
  if (!appleSignInConfigured()) return 'not-configured';
  if (Platform.OS !== 'ios') return 'unavailable';
  try {
    return (await AppleAuthentication.isAvailableAsync()) ? 'ready' : 'unavailable';
  } catch {
    return 'unavailable';
  }
}

function isCancel(err: unknown): boolean {
  return typeof err === 'object' && err !== null && (err as { code?: unknown }).code === 'ERR_REQUEST_CANCELED';
}

/**
 * Apple gets the SHA-256 of the nonce; the API gets the raw nonce with the ID token. The full name only,
 * never the email (W14d): Apple sends it on the first authorization, and it prefills an empty profile name.
 */
export async function signInWithApple(): Promise<ProviderResult> {
  const nonce = await makeNonce();
  let result: AppleAuthentication.AppleAuthenticationCredential;
  try {
    result = await AppleAuthentication.signInAsync({
      nonce: nonce.sha256Hex,
      requestedScopes: [AppleAuthentication.AppleAuthenticationScope.FULL_NAME],
    });
  } catch (err) {
    if (isCancel(err)) return { kind: 'cancelled' };
    throw err;
  }
  if (!result.identityToken) throw new Error('Apple returned no identity token');
  return {
    kind: 'credential',
    credential: {
      provider: 'apple',
      idToken: result.identityToken,
      nonce: nonce.raw,
      displayName: displayNameFromApple(result.fullName),
    },
  };
}
