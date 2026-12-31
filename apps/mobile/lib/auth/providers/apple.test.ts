import * as AppleAuthentication from 'expo-apple-authentication';

import { opaque } from '../../testing/fixtures';
import { appleSignInConfigured } from '../flags';
import { appleAvailability, signInWithApple } from './apple';

jest.mock('expo-apple-authentication', () => ({
  isAvailableAsync: jest.fn(),
  signInAsync: jest.fn(),
  AppleAuthenticationScope: { FULL_NAME: 0, EMAIL: 1 },
}));
jest.mock('../flags', () => ({ appleSignInConfigured: jest.fn() }));
jest.mock('../nonce', () => ({
  makeNonce: jest.fn(async () => ({ raw: 'raw-nonce-1', sha256Hex: 'hashed-nonce-1' })),
}));

const configured = appleSignInConfigured as jest.Mock;
const isAvailable = AppleAuthentication.isAvailableAsync as jest.Mock;
const signIn = AppleAuthentication.signInAsync as jest.Mock;

beforeEach(() => jest.clearAllMocks());

describe('appleAvailability', () => {
  it('is not-configured without COTRAINING_APPLE_SIGNIN, and never asks the device', async () => {
    configured.mockReturnValue(false);
    await expect(appleAvailability()).resolves.toBe('not-configured');
    expect(isAvailable).not.toHaveBeenCalled();
  });

  it('is unavailable when the device cannot sign in with Apple', async () => {
    configured.mockReturnValue(true);
    isAvailable.mockResolvedValue(false);
    await expect(appleAvailability()).resolves.toBe('unavailable');
  });

  it('is ready when configured and available', async () => {
    configured.mockReturnValue(true);
    isAvailable.mockResolvedValue(true);
    await expect(appleAvailability()).resolves.toBe('ready');
  });
});

describe('signInWithApple', () => {
  it('gives Apple the hashed nonce and the API the raw nonce', async () => {
    signIn.mockResolvedValue({ identityToken: opaque('apple-id'), fullName: null });
    await expect(signInWithApple()).resolves.toEqual({
      kind: 'credential',
      credential: { provider: 'apple', idToken: opaque('apple-id'), nonce: 'raw-nonce-1', displayName: null },
    });
  });

  it('asks for the full name only, never the email (W14d)', async () => {
    signIn.mockResolvedValue({ identityToken: opaque('apple-id'), fullName: null });
    await signInWithApple();
    expect(signIn).toHaveBeenCalledWith({
      nonce: 'hashed-nonce-1',
      requestedScopes: [AppleAuthentication.AppleAuthenticationScope.FULL_NAME],
    });
    const scopes = signIn.mock.calls[0][0].requestedScopes as unknown[];
    expect(scopes).not.toContain(AppleAuthentication.AppleAuthenticationScope.EMAIL);
  });

  it('carries the first-sign-in name as the display name', async () => {
    signIn.mockResolvedValue({
      identityToken: opaque('apple-id'),
      fullName: { givenName: 'Test', familyName: 'Person', nickname: null },
    });
    const result = await signInWithApple();
    expect(result.kind === 'credential' && result.credential).toMatchObject({ displayName: 'Test Person' });
  });

  it('maps the user cancelling to cancelled', async () => {
    signIn.mockRejectedValue(Object.assign(new Error('canceled'), { code: 'ERR_REQUEST_CANCELED' }));
    await expect(signInWithApple()).resolves.toEqual({ kind: 'cancelled' });
  });

  it('throws any other failure, and a credential without an identity token', async () => {
    signIn.mockRejectedValueOnce(Object.assign(new Error('failed'), { code: 'ERR_REQUEST_FAILED' }));
    await expect(signInWithApple()).rejects.toThrow('failed');
    signIn.mockResolvedValueOnce({ identityToken: null });
    await expect(signInWithApple()).rejects.toThrow(/no identity token/);
  });
});
