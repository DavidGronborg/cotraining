// The identity API's sign-in calls (/v1/auth/*). Bodies and answers are the contract's types.
// None of these takes a bearer: the credential is in the body.
import type { components } from '@cotraining/contracts';

import { ApiError, requestJson } from './http';

type Schemas = components['schemas'];
export type TokenPair = Schemas['TokenPairResponse'];
export type ProviderSignIn = Schemas['ProviderSignIn'];
export type DevSignIn = Schemas['DevSignIn'];
export type Provider = 'apple' | 'google';

type Fetch = typeof fetch;

function asTokenPair(body: unknown, what: string): TokenPair {
  const b = body as Partial<TokenPair> | undefined;
  if (
    typeof b !== 'object' ||
    b === null ||
    typeof b.access_token !== 'string' ||
    typeof b.refresh_token !== 'string' ||
    typeof b.expires_in !== 'number'
  ) {
    throw new ApiError('shape', `${what} answered an unexpected body`);
  }
  return {
    access_token: b.access_token,
    refresh_token: b.refresh_token,
    expires_in: b.expires_in,
    token_type: typeof b.token_type === 'string' ? b.token_type : 'bearer',
  };
}

export async function signInWithProviderToken(
  baseUrl: string,
  provider: Provider,
  body: ProviderSignIn,
  fetchImpl?: Fetch,
): Promise<TokenPair> {
  const path = `/v1/auth/${provider}`;
  return asTokenPair(await requestJson(baseUrl, 'POST', path, body, { fetchImpl }), path);
}

export async function signInDev(baseUrl: string, body: DevSignIn, fetchImpl?: Fetch): Promise<TokenPair> {
  return asTokenPair(await requestJson(baseUrl, 'POST', '/v1/auth/dev', body, { fetchImpl }), '/v1/auth/dev');
}

/** Rotate: the old refresh token is spent the moment the server answers. */
export async function refreshTokens(baseUrl: string, refresh: string, fetchImpl?: Fetch): Promise<TokenPair> {
  const body: Schemas['RefreshRequest'] = { refresh_token: refresh };
  return asTokenPair(
    await requestJson(baseUrl, 'POST', '/v1/auth/refresh', body, { fetchImpl }),
    '/v1/auth/refresh',
  );
}

/** Revoke the refresh token's family. Answers 204. */
export async function signOut(baseUrl: string, refresh: string, fetchImpl?: Fetch): Promise<void> {
  const body: Schemas['LogoutRequest'] = { refresh_token: refresh };
  await requestJson(baseUrl, 'POST', '/v1/auth/logout', body, { fetchImpl });
}
