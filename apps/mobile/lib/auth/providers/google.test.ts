import { renderHook } from '@testing-library/react-native';
import * as Google from 'expo-auth-session/providers/google';

import { opaque } from '../../testing/fixtures';
import { googleIosClientId } from '../flags';
import { googleAvailability, useGoogleSignIn } from './google';

const GOOGLE = '000000000000-synthetic.apps.googleusercontent.com';
const mockPrompt = jest.fn();

jest.mock('expo-auth-session/providers/google', () => ({
  useIdTokenAuthRequest: jest.fn(() => [{ loaded: true }, null, mockPrompt]),
}));
jest.mock('../flags', () => ({ googleIosClientId: jest.fn() }));
jest.mock('../nonce', () => ({ rawNonce: () => 'raw-nonce-g' }));

const clientId = googleIosClientId as jest.Mock;

beforeEach(() => jest.clearAllMocks());

describe('googleAvailability', () => {
  it('is not-configured without a client id', () => {
    clientId.mockReturnValue(undefined);
    expect(googleAvailability()).toBe('not-configured');
  });

  it('is ready with a client id on iOS', () => {
    clientId.mockReturnValue(GOOGLE);
    expect(googleAvailability()).toBe('ready');
  });
});

describe('useGoogleSignIn', () => {
  it('asks Google for an ID token with the client id and the raw nonce', async () => {
    clientId.mockReturnValue(GOOGLE);
    await renderHook(() => useGoogleSignIn());
    expect(Google.useIdTokenAuthRequest).toHaveBeenCalledWith({
      iosClientId: GOOGLE,
      extraParams: { nonce: 'raw-nonce-g' },
    });
  });

  it('returns the ID token with the same raw nonce for the API', async () => {
    clientId.mockReturnValue(GOOGLE);
    mockPrompt.mockResolvedValue({ type: 'success', params: { id_token: opaque('google-id') } });
    const { result } = await renderHook(() => useGoogleSignIn());
    expect(result.current.ready).toBe(true);
    await expect(result.current.signIn()).resolves.toEqual({
      kind: 'credential',
      credential: { provider: 'google', idToken: opaque('google-id'), nonce: 'raw-nonce-g' },
    });
  });

  it.each(['cancel', 'dismiss'])('maps %s to cancelled', async (type) => {
    clientId.mockReturnValue(GOOGLE);
    mockPrompt.mockResolvedValue({ type });
    const { result } = await renderHook(() => useGoogleSignIn());
    await expect(result.current.signIn()).resolves.toEqual({ kind: 'cancelled' });
  });

  it('throws on an error result', async () => {
    clientId.mockReturnValue(GOOGLE);
    mockPrompt.mockResolvedValue({ type: 'error', params: {} });
    const { result } = await renderHook(() => useGoogleSignIn());
    await expect(result.current.signIn()).rejects.toThrow(/error/);
  });
});
