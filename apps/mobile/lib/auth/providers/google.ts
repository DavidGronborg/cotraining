// Google sign-in, behind its configuration (W4 decision 6; the provider is marked deprecated upstream, so a
// native module can replace this file behind the same port). iOS only in this slice. Until
// EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID is set the screen says it is not set up, and the hook below is never
// mounted.
//
// On iOS expo-auth-session runs the authorization-code flow with PKCE (an installed app always gets
// ResponseType.Code), so the prompt result carries a code and no ID token. The adapter exchanges that code
// itself, once, with exchangeCodeAsync and reads the ID token from the token response. The hook's own
// auto-exchange is off: the code is single-use, and the hook's exchange has no error path (review RT29).
// The raw nonce is one per mounted hook; a retry reuses it (the API keeps no nonce state).
import { exchangeCodeAsync } from 'expo-auth-session';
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
    shouldAutoExchangeCode: false,
  });

  const signIn = useCallback(async (): Promise<ProviderResult> => {
    const result = await promptAsync();
    if (result.type === 'cancel' || result.type === 'dismiss') return { kind: 'cancelled' };
    if (result.type !== 'success') throw new Error(`Google sign-in ended with ${result.type}`);
    const code = result.params.code;
    if (!code) throw new Error('Google returned no authorization code');
    if (request === null) throw new Error('Google sign-in request is not loaded');
    const tokens = await exchangeCodeAsync(
      {
        clientId: request.clientId,
        redirectUri: request.redirectUri,
        code,
        scopes: request.scopes,
        extraParams: { code_verifier: request.codeVerifier ?? '' },
      },
      Google.discovery,
    );
    const idToken = tokens.idToken;
    if (!idToken) throw new Error('Google returned no ID token');
    return { kind: 'credential', credential: { provider: 'google', idToken, nonce } };
  }, [nonce, promptAsync, request]);

  return { ready: request !== null, signIn };
}
