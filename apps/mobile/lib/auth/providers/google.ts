// Google sign-in, behind its configuration: expo-auth-session's ID-token request (W4 decision 6; the
// provider is marked deprecated upstream, so a native module can replace this file behind the same port).
// iOS only in this slice. Until EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID is set the screen says it is not set up,
// and the hook below is never mounted.
import * as Google from 'expo-auth-session/providers/google';
import { useCallback, useState } from 'react';
import { Platform } from 'react-native';

import { googleIosClientId } from '../flags';
import { rawNonce } from '../nonce';
import type { ProviderAvailability, ProviderResult } from './apple';

export function googleAvailability(): ProviderAvailability {
  if (googleIosClientId() === undefined) return 'not-configured';
  if (Platform.OS !== 'ios') return 'not-configured';
  return 'ready';
}

/**
 * Mount only when googleAvailability() is 'ready'. Google receives the raw nonce and puts it in the ID
 * token; the API receives the same raw nonce.
 */
export function useGoogleSignIn(): { ready: boolean; signIn: () => Promise<ProviderResult> } {
  const [nonce] = useState(rawNonce);
  const [request, , promptAsync] = Google.useIdTokenAuthRequest({
    iosClientId: googleIosClientId(),
    extraParams: { nonce },
  });

  const signIn = useCallback(async (): Promise<ProviderResult> => {
    const result = await promptAsync();
    if (result.type === 'cancel' || result.type === 'dismiss') return { kind: 'cancelled' };
    if (result.type !== 'success') throw new Error(`Google sign-in ended with ${result.type}`);
    const idToken = result.params.id_token;
    if (!idToken) throw new Error('Google returned no ID token');
    return { kind: 'credential', credential: { provider: 'google', idToken, nonce } };
  }, [nonce, promptAsync]);

  return { ready: request !== null, signIn };
}
