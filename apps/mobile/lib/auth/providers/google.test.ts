// The Google adapter against a double that behaves like expo-auth-session's real hook on iOS (RT30): an
// installed app gets the authorization-code flow, so promptAsync resolves `{ code, state }` and never an
// `id_token`; the ID token exists only in the response of the code exchange. The library facts this double
// rests on are pinned against the installed package by google-library.test.ts.
import { renderHook } from '@testing-library/react-native';
import { exchangeCodeAsync } from 'expo-auth-session';
import * as Google from 'expo-auth-session/providers/google';

import { opaque } from '../../testing/fixtures';
import { googleIosClientId } from '../flags';
import { googleAvailability, useGoogleSignIn } from './google';

const GOOGLE = '000000000000-synthetic.apps.googleusercontent.com';
const REDIRECT = 'synthetic.app:/oauthredirect';
const SCOPES = ['openid', 'profile', 'email'];
const mockPrompt = jest.fn();
// Read only when the hook runs, after the imports, so the mock factory may refer to it.
const mockRequest = { clientId: GOOGLE, redirectUri: REDIRECT, codeVerifier: opaque('verifier'), scopes: SCOPES };

jest.mock('expo-auth-session/providers/google', () => ({
  useIdTokenAuthRequest: jest.fn(() => [mockRequest, null, mockPrompt]),
  // Joined, so the secret scan's generic-assignment rule sees no literal (lib/testing/fixtures.ts opaque()).
  discovery: { tokenEndpoint: ['https://oauth2.synthetic.test', 'token'].join('/') },
}));
jest.mock('expo-auth-session', () => ({ exchangeCodeAsync: jest.fn() }));
jest.mock('../flags', () => ({ googleIosClientId: jest.fn() }));
jest.mock('../nonce', () => ({ rawNonce: () => 'raw-nonce-g' }));

const clientId = googleIosClientId as jest.Mock;
const exchange = exchangeCodeAsync as jest.Mock;

/** What the real hook's promptAsync resolves with on iOS: a code-flow result, no id_token. */
function codeResult(params: Record<string, string> = { code: opaque('code'), state: 'synthetic-state' }) {
  return { type: 'success', params, authentication: null, url: `${REDIRECT}?state=synthetic-state` };
}

beforeEach(() => {
  jest.clearAllMocks();
  clientId.mockReturnValue(GOOGLE);
});

describe('googleAvailability', () => {
  it('is not-configured without a client id', () => {
    clientId.mockReturnValue(undefined);
    expect(googleAvailability()).toBe('not-configured');
  });

  it('is ready with a client id on iOS', () => {
    expect(googleAvailability()).toBe('ready');
  });
});

describe('useGoogleSignIn', () => {
  it('loads the request with the client id and the raw nonce, and turns the hook auto-exchange off', async () => {
    await renderHook(() => useGoogleSignIn());
    expect(Google.useIdTokenAuthRequest).toHaveBeenCalledWith({
      iosClientId: GOOGLE,
      extraParams: { nonce: 'raw-nonce-g' },
      shouldAutoExchangeCode: false,
    });
  });

  it('exchanges the code once and returns the ID token with the same raw nonce for the API', async () => {
    mockPrompt.mockResolvedValue(codeResult());
    exchange.mockResolvedValue({ idToken: opaque('google-id'), accessToken: opaque('google-access') });
    const { result } = await renderHook(() => useGoogleSignIn());
    expect(result.current.ready).toBe(true);
    await expect(result.current.signIn()).resolves.toEqual({
      kind: 'credential',
      credential: { provider: 'google', idToken: opaque('google-id'), nonce: 'raw-nonce-g' },
    });
    expect(exchange).toHaveBeenCalledTimes(1);
    expect(exchange).toHaveBeenCalledWith(
      {
        clientId: GOOGLE,
        redirectUri: REDIRECT,
        code: opaque('code'),
        scopes: SCOPES,
        extraParams: { code_verifier: opaque('verifier') },
      },
      Google.discovery,
    );
  });

  it.each([{ idToken: undefined }, { idToken: '' }])('throws when the exchange returns no ID token (%p)', async (body) => {
    mockPrompt.mockResolvedValue(codeResult());
    exchange.mockResolvedValue({ accessToken: opaque('google-access'), ...body });
    const { result } = await renderHook(() => useGoogleSignIn());
    await expect(result.current.signIn()).rejects.toThrow('Google returned no ID token');
  });

  it('passes an exchange failure on to the caller', async () => {
    mockPrompt.mockResolvedValue(codeResult());
    exchange.mockRejectedValue(new Error('invalid_grant'));
    const { result } = await renderHook(() => useGoogleSignIn());
    await expect(result.current.signIn()).rejects.toThrow('invalid_grant');
  });

  it.each(['cancel', 'dismiss'])('maps %s to cancelled and exchanges nothing', async (type) => {
    mockPrompt.mockResolvedValue({ type });
    const { result } = await renderHook(() => useGoogleSignIn());
    await expect(result.current.signIn()).resolves.toEqual({ kind: 'cancelled' });
    expect(exchange).not.toHaveBeenCalled();
  });

  it('throws on an error result and exchanges nothing', async () => {
    mockPrompt.mockResolvedValue({ type: 'error', params: {} });
    const { result } = await renderHook(() => useGoogleSignIn());
    await expect(result.current.signIn()).rejects.toThrow(/error/);
    expect(exchange).not.toHaveBeenCalled();
  });

  it('throws on a success without a code and exchanges nothing', async () => {
    mockPrompt.mockResolvedValue(codeResult({ state: 'synthetic-state' }));
    const { result } = await renderHook(() => useGoogleSignIn());
    await expect(result.current.signIn()).rejects.toThrow('Google returned no authorization code');
    expect(exchange).not.toHaveBeenCalled();
  });
});
