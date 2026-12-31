import { BASE, opaque, pair, response } from '../testing/fixtures';
import {
  refreshTokens,
  requestMagicLink,
  signInDev,
  signInWithProviderToken,
  signOut,
  verifyMagicLink,
} from './auth';
import { ApiError } from './http';

function sent(fetchImpl: jest.Mock): { url: string; method: string; body: unknown } {
  const [url, init] = fetchImpl.mock.calls[0];
  return { url, method: init.method, body: JSON.parse(init.body) };
}

describe('the sign-in calls', () => {
  it.each(['apple', 'google'] as const)('POST /v1/auth/%s sends the ProviderSignIn body', async (provider) => {
    const fetchImpl = jest.fn().mockResolvedValue(response(200, pair('p1')));
    const body = {
      id_token: opaque('id'),
      nonce: opaque('nonce'),
      age_confirmed_16_plus: false,
      locale: 'en' as const,
      timezone: 'Europe/Oslo',
    };
    await expect(signInWithProviderToken(BASE, provider, body, fetchImpl)).resolves.toEqual(pair('p1'));
    expect(sent(fetchImpl)).toEqual({ url: `${BASE}/v1/auth/${provider}`, method: 'POST', body });
  });

  it('POST /v1/auth/dev sends the address, the passphrase and the 16+ confirmation', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(200, pair('d1')));
    const body = {
      email: 'tester-a@example.test',
      passphrase: opaque('phrase'),
      age_confirmed_16_plus: true,
      locale: 'da' as const,
      timezone: 'Europe/Copenhagen',
    };
    await signInDev(BASE, body, fetchImpl);
    expect(sent(fetchImpl)).toEqual({ url: `${BASE}/v1/auth/dev`, method: 'POST', body });
  });

  it('rejects a 200 without a token pair as shape', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(200, { access_token: opaque('a') }));
    const err = await signInDev(
      BASE,
      { email: 'tester-a@example.test', passphrase: opaque('phrase'), age_confirmed_16_plus: true },
      fetchImpl,
    ).catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err).toMatchObject({ kind: 'shape' });
  });
});

describe('refresh and sign-out', () => {
  it('POST /v1/auth/refresh sends the refresh token and returns the rotated pair', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(200, pair('r2')));
    await expect(refreshTokens(BASE, opaque('refresh-r1'), fetchImpl)).resolves.toEqual(pair('r2'));
    expect(sent(fetchImpl)).toEqual({
      url: `${BASE}/v1/auth/refresh`,
      method: 'POST',
      body: { refresh_token: opaque('refresh-r1') },
    });
  });

  it('POST /v1/auth/logout sends the refresh token and accepts a 204', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(204));
    await expect(signOut(BASE, opaque('refresh-r1'), fetchImpl)).resolves.toBeUndefined();
    expect(sent(fetchImpl)).toEqual({
      url: `${BASE}/v1/auth/logout`,
      method: 'POST',
      body: { refresh_token: opaque('refresh-r1') },
    });
  });
});

describe('the magic link (W14d)', () => {
  it('POST /v1/auth/magic-link sends the address and accepts a 202 with no body', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(202));
    await expect(requestMagicLink(BASE, { email: 'tester-a@example.test' }, fetchImpl)).resolves.toBeUndefined();
    expect(sent(fetchImpl)).toEqual({
      url: `${BASE}/v1/auth/magic-link`,
      method: 'POST',
      body: { email: 'tester-a@example.test' },
    });
  });

  it('a 503 on the request is unavailable', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(503, { detail: 'not ready' }));
    await expect(requestMagicLink(BASE, { email: 'tester-a@example.test' }, fetchImpl)).rejects.toMatchObject({
      kind: 'unavailable',
    });
  });

  it('POST /v1/auth/magic-link/verify sends the token and returns the pair', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(200, pair('m1')));
    const body = { token: opaque('link'), age_confirmed_16_plus: false, locale: 'da' as const, timezone: 'Europe/Oslo' };
    await expect(verifyMagicLink(BASE, body, fetchImpl)).resolves.toEqual(pair('m1'));
    expect(sent(fetchImpl)).toEqual({ url: `${BASE}/v1/auth/magic-link/verify`, method: 'POST', body });
  });

  it.each([
    [401, { detail: 'invalid credentials' }, 'unauthorized'],
    [422, { detail: 'age_confirmation_required' }, 'age-required'],
    [503, { detail: 'not ready' }, 'unavailable'],
  ])('a %i on verify is %s', async (status, answer, kind) => {
    const fetchImpl = jest.fn().mockResolvedValue(response(status, answer));
    await expect(
      verifyMagicLink(BASE, { token: opaque('link'), age_confirmed_16_plus: false }, fetchImpl),
    ).rejects.toMatchObject({ kind });
  });
});
