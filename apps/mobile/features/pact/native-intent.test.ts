// app/+native-intent.ts, tested here because every file under app/ becomes a route.
import { redirectSystemPath } from '../../app/+native-intent';
import { magicLinkEnabled } from '../../lib/auth/flags';
import { usePendingMagicLink } from '../../lib/auth/pending-magic-link';
import { usePendingInvite } from '../../lib/pact/pending-invite';
import { opaque } from '../../lib/testing/fixtures';

jest.mock('../../lib/auth/flags', () => ({ ...jest.requireActual('../../lib/auth/flags'), magicLinkEnabled: jest.fn(() => true) }));
const mockedMagicLink = magicLinkEnabled as jest.MockedFunction<typeof magicLinkEnabled>;

const code = opaque('invite');

beforeEach(() => mockedMagicLink.mockReturnValue(true));

afterEach(() => {
  usePendingInvite.getState().clear();
  usePendingMagicLink.getState().clear();
});

describe('redirectSystemPath', () => {
  it.each([
    `cotraining://i/${code}`,
    `https://links.synthetic.test/i/${code}`,
    `https://links.synthetic.test/i/${code}?from=share`,
    `/i/${code}`,
  ])('maps %s to the preview and holds the code', (path) => {
    expect(redirectSystemPath({ path, initial: true })).toBe(`/invite/${code}`);
    expect(usePendingInvite.getState().code).toBe(code);
  });

  it.each([
    '/',
    '/profile',
    '/welcome',
    `/invite/${code}`,
    'com.googleusercontent.apps.synthetic:/oauthredirect?code=x',
    'cotraining://oauthredirect',
  ])('passes %s through unchanged and holds nothing', (path) => {
    expect(redirectSystemPath({ path, initial: false })).toBe(path);
    expect(usePendingInvite.getState().code).toBeNull();
  });

  // W14d: a magic link opens the signed-out link route; its token is held, never put in the route.
  it.each([
    `https://links.synthetic.test/auth/magic-link?token=${code}`,
    `cotraining://auth/magic-link?token=${code}`,
    `/auth/magic-link?token=${code}`,
  ])('maps the magic link %s to /welcome/magic-link and holds the token', (path) => {
    expect(redirectSystemPath({ path, initial: true })).toBe('/welcome/magic-link');
    expect(usePendingMagicLink.getState().token).toBe(code);
    expect(usePendingInvite.getState().code).toBeNull();
  });

  // Review F-m2: with extra.magicLink off a magic link is dropped, its token never held (negative control).
  it.each([
    `https://links.synthetic.test/auth/magic-link?token=${code}`,
    `cotraining://auth/magic-link?token=${code}`,
  ])('with the magic-link flag off, maps %s to / and holds nothing', (path) => {
    mockedMagicLink.mockReturnValue(false);
    expect(redirectSystemPath({ path, initial: true })).toBe('/');
    expect(usePendingMagicLink.getState().token).toBeNull();
    expect(usePendingInvite.getState().code).toBeNull();
  });

  it('never reads an invite link as a magic link', () => {
    expect(redirectSystemPath({ path: `https://links.synthetic.test/i/${code}`, initial: true })).toBe(`/invite/${code}`);
    expect(usePendingMagicLink.getState().token).toBeNull();
  });

  it('passes a malformed magic link through and holds nothing', () => {
    const path = '/auth/magic-link?token=';
    expect(redirectSystemPath({ path, initial: true })).toBe(path);
    expect(usePendingMagicLink.getState().token).toBeNull();
  });

  it('never throws, even for a path that is not a string', () => {
    const odd = undefined as unknown as string;
    expect(redirectSystemPath({ path: odd, initial: true })).toBe(odd);
  });
});
