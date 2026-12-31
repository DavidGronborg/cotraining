import { opaque } from '../testing/fixtures';
import { parseMagicLinkPath } from './magic-link';
import { usePendingMagicLink } from './pending-magic-link';

// Synthetic tokens only, built by opaque() (never a credential-shaped literal).
const token = opaque('link');

describe('parseMagicLinkPath', () => {
  it.each([
    `cotraining://auth/magic-link?token=${token}`,
    `https://links.synthetic.test/auth/magic-link?token=${token}`,
    `https://links.synthetic.test/auth/magic-link/?token=${token}#x`,
    `/auth/magic-link?token=${token}`,
    `auth/magic-link?from=mail&token=${token}`,
  ])('reads the token from %s', (path) => {
    expect(parseMagicLinkPath(path)).toBe(token);
  });

  it.each([
    '',
    '/',
    `/i/${token}`,
    `cotraining://i/${token}`,
    `https://links.synthetic.test/i/${token}`,
    '/auth/magic-link',
    '/auth/magic-link?token=',
    `/auth/magic-link?code=${token}`,
    `/auth/magic-link/extra?token=${token}`,
    `/auth/magic-link?token=${token}&token=${token}`,
    '/auth/magic-link?token=has%20space',
    '/auth/magic-link?token=%E0%A4%A',
    `/auth/magic-link?token=${'a'.repeat(513)}`,
    `http://links.synthetic.test/auth/magic-link?token=${token}`,
    `ftp://links.synthetic.test/auth/magic-link?token=${token}`,
    'https://links.synthetic.test',
  ])('is null for %j', (path) => {
    expect(parseMagicLinkPath(path)).toBeNull();
  });

  it('never throws, even for a value that is not a string', () => {
    expect(parseMagicLinkPath(undefined as unknown as string)).toBeNull();
  });
});

describe('usePendingMagicLink', () => {
  afterEach(() => usePendingMagicLink.getState().clear());

  it('holds one token, gives it once, and a newer one replaces it', () => {
    const store = usePendingMagicLink.getState();
    store.hold(opaque('old'));
    store.hold(token);
    expect(usePendingMagicLink.getState().take()).toBe(token);
    expect(usePendingMagicLink.getState().take()).toBeNull();
  });

  it('clears', () => {
    usePendingMagicLink.getState().hold(token);
    usePendingMagicLink.getState().clear();
    expect(usePendingMagicLink.getState().token).toBeNull();
  });
});
