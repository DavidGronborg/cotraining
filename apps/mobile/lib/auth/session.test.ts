import { ApiError } from '../api/http';
import { BASE, me, opaque, pair } from '../testing/fixtures';
import { useAdminSession, validAdminToken } from './admin-session';
import { usePendingMagicLink } from './pending-magic-link';
import { createSessionStore, type SessionDeps } from './session';
import type { StoredTokens } from './token-store';

const NOW = 1_800_000_000_000;

function fakeDeps(initial: StoredTokens | null = null) {
  let stored: StoredTokens | null = initial;
  const order: string[] = [];
  const deps = {
    baseUrl: () => BASE,
    api: {
      signInWithProviderToken: jest.fn(),
      signInDev: jest.fn(),
      requestMagicLink: jest.fn().mockResolvedValue(undefined),
      verifyMagicLink: jest.fn(),
      refreshTokens: jest.fn(),
      signOut: jest.fn().mockResolvedValue(undefined),
      getMe: jest.fn().mockResolvedValue(me()),
      updateMe: jest.fn(),
    },
    tokens: {
      save: jest.fn(async (t: StoredTokens) => {
        order.push(`save:${t.access}`);
        stored = t;
      }),
      load: jest.fn(async () => stored),
      clear: jest.fn(async () => {
        order.push('clear');
        stored = null;
      }),
    },
    now: () => NOW,
    locale: jest.fn(() => 'da' as const),
    applyLocale: jest.fn().mockResolvedValue(undefined),
    timeZone: () => 'Europe/Oslo',
  } satisfies SessionDeps;
  return { deps, order, stored: () => stored };
}

const live = (tag: string): StoredTokens => ({
  access: opaque(`access-${tag}`),
  refresh: opaque(`refresh-${tag}`),
  expiresAt: NOW + 600_000,
});

const unauthorized = () => new ApiError('unauthorized', 'answered 401', 401);
const ageRequired = () => new ApiError('age-required', 'answered 422', 422);
const unavailable = () => new ApiError('unavailable', 'answered 503', 503);

const credential = () => ({ provider: 'apple' as const, idToken: opaque('id'), nonce: opaque('nonce') });

// The admin store is a module singleton: clear it after every case, so a failing case cannot leak its token into the
// next (review F-m18).
afterEach(() => {
  useAdminSession.getState().clear();
});

describe('bootstrap', () => {
  it('is signed out with no stored tokens', async () => {
    const { deps } = fakeDeps();
    const s = createSessionStore(deps);
    expect(s.getState().status).toBe('loading');
    await s.getState().bootstrap();
    expect(s.getState().status).toBe('signed-out');
    expect(deps.api.getMe).not.toHaveBeenCalled();
  });

  it('signs in from stored tokens and applies the profile language', async () => {
    const { deps } = fakeDeps(live('1'));
    deps.api.getMe.mockResolvedValue(me({ locale: 'en' }));
    const s = createSessionStore(deps);
    await s.getState().bootstrap();
    expect(s.getState().status).toBe('signed-in');
    expect(s.getState().me?.locale).toBe('en');
    expect(deps.applyLocale).toHaveBeenCalledWith('en');
  });

  it('a refresh the API refuses clears the tokens and signs out', async () => {
    const { deps, stored } = fakeDeps(live('1'));
    deps.api.getMe.mockRejectedValue(unauthorized());
    deps.api.refreshTokens.mockRejectedValue(unauthorized());
    const s = createSessionStore(deps);
    await s.getState().bootstrap();
    expect(s.getState().status).toBe('signed-out');
    expect(stored()).toBeNull();
    expect(s.getState().notice).toBe('auth.error.expired');
  });

  it('a 503 keeps the tokens, stays signed in and says the service is not ready', async () => {
    const { deps, stored } = fakeDeps(live('1'));
    deps.api.getMe.mockRejectedValue(unavailable());
    const s = createSessionStore(deps);
    await s.getState().bootstrap();
    expect(stored()).toEqual(live('1'));
    expect(deps.tokens.clear).not.toHaveBeenCalled();
    expect(s.getState().status).toBe('signed-in');
    expect(s.getState().notice).toBe('auth.error.unavailable');
  });

  it('a 503 from refresh keeps the tokens too', async () => {
    const { deps, stored } = fakeDeps(live('1'));
    deps.api.getMe.mockRejectedValue(unauthorized());
    deps.api.refreshTokens.mockRejectedValue(unavailable());
    const s = createSessionStore(deps);
    await s.getState().bootstrap();
    expect(stored()).toEqual(live('1'));
    expect(s.getState().status).not.toBe('signed-out');
  });
});

describe('refresh rotation', () => {
  it('two concurrent 401s make exactly one refresh call', async () => {
    const { deps } = fakeDeps(live('1'));
    let release: (p: ReturnType<typeof pair>) => void = () => {};
    deps.api.refreshTokens.mockReturnValue(new Promise((r) => (release = r)));
    deps.api.getMe.mockImplementation(async (_base: string, bearer: string) => {
      if (bearer === opaque('access-1')) throw unauthorized();
      return me();
    });
    const s = createSessionStore(deps);
    const a = s.getState().loadMe();
    const b = s.getState().loadMe();
    await new Promise((r) => setTimeout(r, 0));
    release(pair('2'));
    await expect(Promise.all([a, b])).resolves.toEqual([{ ok: true }, { ok: true }]);
    expect(deps.api.refreshTokens).toHaveBeenCalledTimes(1);
    expect(deps.api.refreshTokens).toHaveBeenCalledWith(BASE, opaque('refresh-1'));
  });

  it('writes the rotated pair before the retried request uses it', async () => {
    const { deps, order } = fakeDeps(live('1'));
    deps.api.refreshTokens.mockResolvedValue(pair('2'));
    deps.api.getMe.mockImplementation(async (_base: string, bearer: string) => {
      order.push(`getMe:${bearer}`);
      if (bearer === opaque('access-1')) throw unauthorized();
      return me();
    });
    const s = createSessionStore(deps);
    await s.getState().loadMe();
    expect(order).toEqual([
      `getMe:${opaque('access-1')}`,
      `save:${opaque('access-2')}`,
      `getMe:${opaque('access-2')}`,
    ]);
  });

  it('refreshes first when the stored access token has expired', async () => {
    const { deps } = fakeDeps({ ...live('1'), expiresAt: NOW - 1 });
    deps.api.refreshTokens.mockResolvedValue(pair('2'));
    const s = createSessionStore(deps);
    await s.getState().loadMe();
    expect(deps.api.getMe).toHaveBeenCalledTimes(1);
    expect(deps.api.getMe).toHaveBeenCalledWith(BASE, opaque('access-2'));
  });

  it('refreshes first when the access token expires within the 30 second margin', async () => {
    const { deps } = fakeDeps({ ...live('1'), expiresAt: NOW + 30_000 });
    deps.api.refreshTokens.mockResolvedValue(pair('2'));
    const s = createSessionStore(deps);
    await s.getState().loadMe();
    expect(deps.api.refreshTokens).toHaveBeenCalledTimes(1);
    expect(deps.api.getMe).toHaveBeenCalledTimes(1);
    expect(deps.api.getMe).toHaveBeenCalledWith(BASE, opaque('access-2'));
  });

  it('uses the stored access token when it lives just past the margin', async () => {
    const { deps } = fakeDeps({ ...live('1'), expiresAt: NOW + 30_001 });
    const s = createSessionStore(deps);
    await s.getState().loadMe();
    expect(deps.api.refreshTokens).not.toHaveBeenCalled();
    expect(deps.api.getMe).toHaveBeenCalledWith(BASE, opaque('access-1'));
  });
});

describe('provider sign-in and the 16+ step', () => {
  it('signs a returning user straight in, sending the locale and the device timezone', async () => {
    const { deps, stored } = fakeDeps();
    deps.api.signInWithProviderToken.mockResolvedValue(pair('p'));
    const s = createSessionStore(deps);
    await expect(s.getState().signInWithProvider(credential())).resolves.toEqual({ ok: true });
    expect(deps.api.signInWithProviderToken).toHaveBeenCalledWith(BASE, 'apple', {
      id_token: opaque('id'),
      nonce: opaque('nonce'),
      age_confirmed_16_plus: false,
      locale: 'da',
      timezone: 'Europe/Oslo',
    });
    expect(s.getState().status).toBe('signed-in');
    expect(stored()?.access).toBe(opaque('access-p'));
    expect(stored()?.expiresAt).toBe(NOW + 900_000);
  });

  it('a 422 age_confirmation_required goes to screen 2 and holds the credential in memory only', async () => {
    const { deps } = fakeDeps();
    deps.api.signInWithProviderToken.mockRejectedValue(ageRequired());
    const s = createSessionStore(deps);
    await s.getState().signInWithProvider(credential());
    expect(s.getState().status).toBe('age-needed');
    expect(s.getState().pending).toEqual(credential());
    expect(deps.tokens.save).not.toHaveBeenCalled();
  });

  it('confirming repeats the call with the 16+ confirmation and the same raw nonce, then signs in', async () => {
    const { deps } = fakeDeps();
    deps.api.signInWithProviderToken.mockRejectedValueOnce(ageRequired()).mockResolvedValueOnce(pair('p'));
    const s = createSessionStore(deps);
    await s.getState().signInWithProvider(credential());
    await expect(s.getState().confirmAge()).resolves.toEqual({ ok: true });
    const second = deps.api.signInWithProviderToken.mock.calls[1][2];
    expect(second).toMatchObject({ age_confirmed_16_plus: true, nonce: opaque('nonce'), id_token: opaque('id') });
    expect(s.getState().status).toBe('signed-in');
    expect(s.getState().pending).toBeNull();
  });

  it('never reaches signed-in from an age-required answer without confirmAge', async () => {
    const { deps } = fakeDeps();
    deps.api.signInWithProviderToken.mockRejectedValue(ageRequired());
    const s = createSessionStore(deps);
    await s.getState().signInWithProvider(credential());
    await s.getState().bootstrap();
    expect(s.getState().status).not.toBe('signed-in');
  });

  it('an expired credential on screen 2 goes back to screen 1 with a plain notice', async () => {
    const { deps } = fakeDeps();
    deps.api.signInWithProviderToken.mockRejectedValueOnce(ageRequired()).mockRejectedValueOnce(unauthorized());
    const s = createSessionStore(deps);
    await s.getState().signInWithProvider(credential());
    await expect(s.getState().confirmAge()).resolves.toEqual({ ok: false, kind: 'unauthorized' });
    expect(s.getState()).toMatchObject({ status: 'signed-out', pending: null, notice: 'auth.error.expired' });
  });

  it('cancelling screen 2 drops the credential', async () => {
    const { deps } = fakeDeps();
    deps.api.signInWithProviderToken.mockRejectedValue(ageRequired());
    const s = createSessionStore(deps);
    await s.getState().signInWithProvider(credential());
    s.getState().cancelAge();
    expect(s.getState()).toMatchObject({ status: 'signed-out', pending: null });
  });

  it('a 503 returns unavailable and stores nothing', async () => {
    const { deps } = fakeDeps();
    deps.api.signInWithProviderToken.mockRejectedValue(unavailable());
    const s = createSessionStore(deps);
    await expect(s.getState().signInWithProvider(credential())).resolves.toEqual({ ok: false, kind: 'unavailable' });
    expect(s.getState().status).toBe('loading');
    expect(deps.tokens.save).not.toHaveBeenCalled();
  });
});

// W14d: Apple's first-sign-in name fills an empty profile name once, and is kept nowhere else.
describe('the first-sign-in name (W14d)', () => {
  const named = () => ({ ...credential(), displayName: 'Test Person' });

  it('fills an empty profile name once', async () => {
    const { deps } = fakeDeps();
    deps.api.signInWithProviderToken.mockResolvedValue(pair('p'));
    deps.api.getMe.mockResolvedValue(me({ display_name: null }));
    deps.api.updateMe.mockResolvedValue(me({ display_name: 'Test Person' }));
    const s = createSessionStore(deps);
    await expect(s.getState().signInWithProvider(named())).resolves.toEqual({ ok: true });
    expect(deps.api.updateMe).toHaveBeenCalledTimes(1);
    expect(deps.api.updateMe).toHaveBeenCalledWith(BASE, opaque('access-p'), { display_name: 'Test Person' });
    expect(s.getState().me?.display_name).toBe('Test Person');
  });

  it('never overwrites a profile that has a name', async () => {
    const { deps } = fakeDeps();
    deps.api.signInWithProviderToken.mockResolvedValue(pair('p'));
    const s = createSessionStore(deps);
    await s.getState().signInWithProvider(named());
    expect(deps.api.updateMe).not.toHaveBeenCalled();
    expect(s.getState().me?.display_name).toBe('user-synthetic-a');
  });

  it('sends nothing without a name', async () => {
    const { deps } = fakeDeps();
    deps.api.signInWithProviderToken.mockResolvedValue(pair('p'));
    deps.api.getMe.mockResolvedValue(me({ display_name: null }));
    const s = createSessionStore(deps);
    await s.getState().signInWithProvider({ ...credential(), displayName: null });
    expect(deps.api.updateMe).not.toHaveBeenCalled();
  });

  it('still fills it after the 16+ step', async () => {
    const { deps } = fakeDeps();
    deps.api.signInWithProviderToken.mockRejectedValueOnce(ageRequired()).mockResolvedValueOnce(pair('p'));
    deps.api.getMe.mockResolvedValue(me({ display_name: null }));
    deps.api.updateMe.mockResolvedValue(me({ display_name: 'Test Person' }));
    const s = createSessionStore(deps);
    await s.getState().signInWithProvider(named());
    expect(s.getState().status).toBe('age-needed');
    await s.getState().confirmAge();
    expect(deps.api.updateMe).toHaveBeenCalledWith(BASE, opaque('access-p'), { display_name: 'Test Person' });
  });

  it('a failed update leaves the user signed in', async () => {
    const { deps } = fakeDeps();
    deps.api.signInWithProviderToken.mockResolvedValue(pair('p'));
    deps.api.getMe.mockResolvedValue(me({ display_name: null }));
    deps.api.updateMe.mockRejectedValue(unavailable());
    const s = createSessionStore(deps);
    await expect(s.getState().signInWithProvider(named())).resolves.toEqual({ ok: true });
    expect(s.getState().status).toBe('signed-in');
    expect(s.getState().me?.display_name).toBeNull();
  });

  it('never writes the name to the token store', async () => {
    const { deps } = fakeDeps();
    deps.api.signInWithProviderToken.mockResolvedValue(pair('p'));
    deps.api.getMe.mockResolvedValue(me({ display_name: null }));
    deps.api.updateMe.mockResolvedValue(me({ display_name: 'Test Person' }));
    const s = createSessionStore(deps);
    await s.getState().signInWithProvider(named());
    for (const [saved] of deps.tokens.save.mock.calls) expect(JSON.stringify(saved)).not.toContain('Test Person');
  });
});

// W14d: a mailed link signs in like a provider credential, with the same 16+ retry.
describe('the magic link (W14d)', () => {
  const link = opaque('link');

  afterEach(() => usePendingMagicLink.getState().clear());

  it('asks for a link with the trimmed address', async () => {
    const { deps } = fakeDeps();
    const s = createSessionStore(deps);
    await expect(s.getState().requestMagicLink(' tester-a@example.test ')).resolves.toEqual({ ok: true });
    expect(deps.api.requestMagicLink).toHaveBeenCalledWith(BASE, { email: 'tester-a@example.test' });
  });

  it('a 503 on the request is unavailable', async () => {
    const { deps } = fakeDeps();
    deps.api.requestMagicLink.mockRejectedValue(unavailable());
    const s = createSessionStore(deps);
    await expect(s.getState().requestMagicLink('tester-a@example.test')).resolves.toEqual({
      ok: false,
      kind: 'unavailable',
    });
  });

  it('signs a known address in, sending the locale and the device timezone', async () => {
    const { deps, stored } = fakeDeps();
    deps.api.verifyMagicLink.mockResolvedValue(pair('m'));
    const s = createSessionStore(deps);
    await expect(s.getState().signInWithMagicLink(link)).resolves.toEqual({ ok: true });
    expect(deps.api.verifyMagicLink).toHaveBeenCalledWith(BASE, {
      token: link,
      age_confirmed_16_plus: false,
      locale: 'da',
      timezone: 'Europe/Oslo',
    });
    expect(s.getState().status).toBe('signed-in');
    expect(stored()?.access).toBe(opaque('access-m'));
  });

  it('a new address goes to screen 2, and confirming repeats the link with the confirmation', async () => {
    const { deps } = fakeDeps();
    deps.api.verifyMagicLink.mockRejectedValueOnce(ageRequired()).mockResolvedValueOnce(pair('m'));
    const s = createSessionStore(deps);
    await s.getState().signInWithMagicLink(link);
    expect(s.getState()).toMatchObject({ status: 'age-needed', pending: { provider: 'email', linkToken: link } });
    expect(deps.tokens.save).not.toHaveBeenCalled();
    await expect(s.getState().confirmAge()).resolves.toEqual({ ok: true });
    expect(deps.api.verifyMagicLink.mock.calls[1][1]).toMatchObject({ token: link, age_confirmed_16_plus: true });
    expect(deps.api.signInWithProviderToken).not.toHaveBeenCalled();
    expect(s.getState()).toMatchObject({ status: 'signed-in', pending: null });
  });

  it.each(['an expired', 'a used'])('%s link goes back to screen 1 with a plain notice', async () => {
    const { deps } = fakeDeps();
    deps.api.verifyMagicLink.mockRejectedValue(unauthorized());
    const s = createSessionStore(deps);
    await expect(s.getState().signInWithMagicLink(link)).resolves.toEqual({ ok: false, kind: 'unauthorized' });
    expect(s.getState()).toMatchObject({ status: 'signed-out', pending: null, notice: 'auth.error.expired' });
    expect(deps.tokens.save).not.toHaveBeenCalled();
  });

  it('a link that expires on screen 2 goes back to screen 1', async () => {
    const { deps } = fakeDeps();
    deps.api.verifyMagicLink.mockRejectedValueOnce(ageRequired()).mockRejectedValueOnce(unauthorized());
    const s = createSessionStore(deps);
    await s.getState().signInWithMagicLink(link);
    await expect(s.getState().confirmAge()).resolves.toEqual({ ok: false, kind: 'unauthorized' });
    expect(s.getState()).toMatchObject({ status: 'signed-out', pending: null, notice: 'auth.error.expired' });
  });

  it('sign-out forgets a held link token', async () => {
    const { deps } = fakeDeps(live('1'));
    usePendingMagicLink.getState().hold(link);
    const s = createSessionStore(deps);
    await s.getState().signOut();
    expect(usePendingMagicLink.getState().token).toBeNull();
  });
});

describe('dev sign-in', () => {
  it('sends the address, the passphrase, the 16+ toggle, the locale and the timezone', async () => {
    const { deps } = fakeDeps();
    deps.api.signInDev.mockResolvedValue(pair('d'));
    const s = createSessionStore(deps);
    await expect(s.getState().signInDev('tester-a@example.test', opaque('phrase'), true)).resolves.toEqual({
      ok: true,
    });
    expect(deps.api.signInDev).toHaveBeenCalledWith(BASE, {
      email: 'tester-a@example.test',
      passphrase: opaque('phrase'),
      age_confirmed_16_plus: true,
      locale: 'da',
      timezone: 'Europe/Oslo',
    });
    expect(s.getState().status).toBe('signed-in');
  });

  it('returns the kind of a refusal', async () => {
    const { deps } = fakeDeps();
    deps.api.signInDev.mockRejectedValue(new ApiError('not-found', 'answered 404', 404));
    const s = createSessionStore(deps);
    await expect(s.getState().signInDev('tester-a@example.test', opaque('phrase'), true)).resolves.toEqual({
      ok: false,
      kind: 'not-found',
    });
  });
});

describe('profile and sign-out', () => {
  it('updateProfile patches, keeps the answer and applies its language', async () => {
    const { deps } = fakeDeps(live('1'));
    deps.api.updateMe.mockResolvedValue(me({ locale: 'en', timezone: 'Europe/Oslo' }));
    const s = createSessionStore(deps);
    await expect(s.getState().updateProfile({ locale: 'en' })).resolves.toEqual({ ok: true });
    expect(deps.api.updateMe).toHaveBeenCalledWith(BASE, opaque('access-1'), { locale: 'en' });
    expect(s.getState().me?.timezone).toBe('Europe/Oslo');
    expect(deps.applyLocale).toHaveBeenCalledWith('en');
  });

  it('a 422 from the profile is returned and the old profile stays', async () => {
    const { deps } = fakeDeps(live('1'));
    const s = createSessionStore(deps);
    await s.getState().bootstrap();
    deps.api.updateMe.mockRejectedValue(new ApiError('invalid', 'answered 422', 422));
    await expect(s.getState().updateProfile({ timezone: 'Mars/Olympus' })).resolves.toEqual({
      ok: false,
      kind: 'invalid',
    });
    expect(s.getState().me?.timezone).toBe('Europe/Copenhagen');
  });

  it('sign-out revokes on the server and clears the device', async () => {
    const { deps, stored } = fakeDeps(live('1'));
    const s = createSessionStore(deps);
    await s.getState().bootstrap();
    await s.getState().signOut();
    expect(deps.api.signOut).toHaveBeenCalledWith(BASE, opaque('refresh-1'));
    expect(stored()).toBeNull();
    expect(s.getState()).toMatchObject({ status: 'signed-out', me: null });
  });

  it('sign-out waits for a refresh in flight, which then stores nothing', async () => {
    const { deps, stored, order } = fakeDeps(live('1'));
    let release: (p: ReturnType<typeof pair>) => void = () => {};
    deps.api.refreshTokens.mockReturnValue(new Promise((r) => (release = r)));
    deps.api.getMe.mockRejectedValue(unauthorized());
    const s = createSessionStore(deps);
    const reading = s.getState().loadMe();
    await new Promise((r) => setTimeout(r, 0));
    expect(deps.api.refreshTokens).toHaveBeenCalledTimes(1);
    const leaving = s.getState().signOut();
    await new Promise((r) => setTimeout(r, 0));
    expect(deps.tokens.clear).not.toHaveBeenCalled();
    release(pair('2'));
    await leaving;
    await reading;
    expect(order).not.toContain(`save:${opaque('access-2')}`);
    expect(stored()).toBeNull();
    expect(deps.api.signOut).toHaveBeenCalledWith(BASE, opaque('refresh-1'));
    expect(s.getState()).toMatchObject({ status: 'signed-out', me: null, notice: null });
  });

  it('a refresh started while the logout call is in flight sends nothing and stores nothing (RT32)', async () => {
    const { deps, stored, order } = fakeDeps(live('1'));
    let releaseLogout: () => void = () => {};
    let releaseRefresh: (p: ReturnType<typeof pair>) => void = () => {};
    deps.api.signOut.mockReturnValue(new Promise<void>((r) => (releaseLogout = r)));
    deps.api.refreshTokens.mockReturnValue(new Promise((r) => (releaseRefresh = r)));
    const s = createSessionStore(deps);
    await s.getState().bootstrap();
    const leaving = s.getState().signOut();
    while (deps.api.signOut.mock.calls.length === 0) await new Promise((r) => setTimeout(r, 0));
    const refreshing = s.getState().refresh().catch((err: unknown) => err);
    await new Promise((r) => setTimeout(r, 0));
    releaseLogout();
    await leaving;
    releaseRefresh(pair('2'));
    await refreshing;
    expect(deps.api.refreshTokens).not.toHaveBeenCalled();
    expect(order).not.toContain(`save:${opaque('access-2')}`);
    expect(stored()).toBeNull();
    expect(s.getState()).toMatchObject({ status: 'signed-out', me: null });
  });

  it('a finished sign-out leaves refresh open again: it fails on the missing token, not on the sign-out', async () => {
    const { deps } = fakeDeps(live('1'));
    const s = createSessionStore(deps);
    await s.getState().bootstrap();
    await s.getState().signOut();
    const err = await s
      .getState()
      .refresh()
      .catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err).toMatchObject({ kind: 'unauthorized', message: 'no refresh token stored' });
  });

  it('sign-out forgets the admin token, so the next member on the device cannot use it (review F-M1)', async () => {
    const { deps } = fakeDeps(live('1'));
    const s = createSessionStore(deps);
    await s.getState().bootstrap();
    expect(s.getState().status).toBe('signed-in');
    useAdminSession.getState().set(opaque('admin'), 900, NOW);
    await s.getState().signOut();
    expect(useAdminSession.getState()).toMatchObject({ token: null, expiresAt: null });
    expect(validAdminToken(useAdminSession.getState(), NOW)).toBeNull();
  });

  it('a session that ends signed out on a refused refresh forgets the admin token too (review F-M1)', async () => {
    const { deps } = fakeDeps(live('1'));
    const s = createSessionStore(deps);
    await s.getState().bootstrap();
    useAdminSession.getState().set(opaque('admin'), 900, NOW);
    deps.api.getMe.mockRejectedValue(unauthorized());
    deps.api.refreshTokens.mockRejectedValue(unauthorized());
    await s.getState().loadMe();
    expect(s.getState().status).toBe('signed-out');
    expect(useAdminSession.getState().token).toBeNull();
  });

  it('the admin token stays while the member stays signed in', async () => {
    const { deps } = fakeDeps(live('1'));
    const s = createSessionStore(deps);
    await s.getState().bootstrap();
    useAdminSession.getState().set(opaque('admin'), 900, NOW);
    await s.getState().loadMe();
    expect(useAdminSession.getState().token).toBe(opaque('admin'));
  });

  it('sign-out clears the device even when the logout call fails', async () => {
    const { deps, stored } = fakeDeps(live('1'));
    deps.api.signOut.mockRejectedValue(new ApiError('network', 'Network request failed'));
    const s = createSessionStore(deps);
    await s.getState().signOut();
    expect(stored()).toBeNull();
    expect(s.getState().status).toBe('signed-out');
  });

  it('runs the before-sign-out hook first, while authed still has the bearer (WP7 push)', async () => {
    const { deps, order } = fakeDeps(live('1'));
    const s = createSessionStore({
      ...deps,
      beforeSignOut: async () => {
        order.push('hook');
        await s.getState().authed(async (bearer) => order.push(`bearer:${bearer}`));
      },
    });
    deps.api.signOut.mockImplementation(async () => {
      order.push('logout');
    });
    await s.getState().bootstrap();
    await s.getState().signOut();
    expect(order).toEqual(['hook', `bearer:${opaque('access-1')}`, 'logout', 'clear']);
    expect(s.getState().status).toBe('signed-out');
  });

  it('a rejecting before-sign-out hook does not stop the sign-out', async () => {
    const { deps, stored } = fakeDeps(live('1'));
    const s = createSessionStore({ ...deps, beforeSignOut: () => Promise.reject(new Error('synthetic')) });
    await s.getState().bootstrap();
    await s.getState().signOut();
    expect(deps.api.signOut).toHaveBeenCalledWith(BASE, opaque('refresh-1'));
    expect(stored()).toBeNull();
    expect(s.getState().status).toBe('signed-out');
  });
});

describe('authed: the one bearer path for feature calls (W5 decision 1)', () => {
  it('runs the call with the stored access token', async () => {
    const { deps } = fakeDeps(live('1'));
    const s = createSessionStore(deps);
    const call = jest.fn(async (bearer: string) => bearer);
    await expect(s.getState().authed(call)).resolves.toBe(opaque('access-1'));
    expect(call).toHaveBeenCalledTimes(1);
    expect(deps.api.refreshTokens).not.toHaveBeenCalled();
  });

  it('refreshes once on a 401 and retries with the new token', async () => {
    const { deps } = fakeDeps(live('1'));
    deps.api.refreshTokens.mockResolvedValue(pair('2'));
    const s = createSessionStore(deps);
    const call = jest.fn(async (bearer: string) => {
      if (bearer === opaque('access-1')) throw unauthorized();
      return bearer;
    });
    await expect(s.getState().authed(call)).resolves.toBe(opaque('access-2'));
    expect(call).toHaveBeenCalledTimes(2);
    expect(deps.api.refreshTokens).toHaveBeenCalledTimes(1);
  });

  it('a second 401 signs out with the expired notice and throws', async () => {
    const { deps, stored } = fakeDeps(live('1'));
    deps.api.refreshTokens.mockResolvedValue(pair('2'));
    const s = createSessionStore(deps);
    s.setState({ status: 'signed-in' });
    const call = jest.fn(async () => {
      throw unauthorized();
    });
    await expect(s.getState().authed(call)).rejects.toMatchObject({ kind: 'unauthorized' });
    expect(call).toHaveBeenCalledTimes(2);
    expect(s.getState()).toMatchObject({ status: 'signed-out', notice: 'auth.error.expired' });
    expect(stored()).toBeNull();
  });
});
