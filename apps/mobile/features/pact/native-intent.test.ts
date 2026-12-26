// app/+native-intent.ts, tested here because every file under app/ becomes a route.
import { redirectSystemPath } from '../../app/+native-intent';
import { usePendingInvite } from '../../lib/pact/pending-invite';
import { opaque } from '../../lib/testing/fixtures';

const code = opaque('invite');

afterEach(() => usePendingInvite.getState().clear());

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

  it('never throws, even for a path that is not a string', () => {
    const odd = undefined as unknown as string;
    expect(redirectSystemPath({ path: odd, initial: true })).toBe(odd);
  });
});
