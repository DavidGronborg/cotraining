// Negative control 1 (task): with the D8 flag off, the test sign-in screen cannot be reached, by link or by
// URL. Renders the real root layout and the real route modules through expo-router's test router.
import { renderRouter, screen, waitFor } from 'expo-router/testing-library';

import RootLayout from '../../app/_layout';
import HomeRoute from '../../app/index';
import ProfileRoute from '../../app/profile';
import AgeRoute from '../../app/welcome/age';
import DevRoute from '../../app/welcome/dev';
import WelcomeRoute from '../../app/welcome/index';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { me, opaque } from '../../lib/testing/fixtures';

const mockConstants: { expoConfig: { extra: Record<string, unknown> } } = { expoConfig: { extra: {} } };
const mockTokens: { current: unknown } = { current: null };

jest.mock('expo-constants', () => ({
  __esModule: true,
  default: {
    get expoConfig() {
      // expo-router reads the config while the modules load, before this file's constants exist.
      return mockConstants?.expoConfig ?? null;
    },
  },
}));
jest.mock('../../lib/auth/token-store', () => ({
  loadTokens: jest.fn(async () => mockTokens.current),
  saveTokens: jest.fn(async () => {}),
  clearTokens: jest.fn(async () => {}),
}));
jest.mock('../../lib/api/me', () => ({ getMe: jest.fn(), updateMe: jest.fn() }));
jest.mock('../../lib/api/health', () => ({ getHealth: jest.fn(() => new Promise(() => {})) }));
jest.mock('../../lib/auth/providers/apple', () => ({
  appleAvailability: jest.fn(async () => 'not-configured'),
  signInWithApple: jest.fn(),
}));

const routes = {
  _layout: RootLayout,
  index: HomeRoute,
  profile: ProfileRoute,
  'welcome/index': WelcomeRoute,
  'welcome/age': AgeRoute,
  'welcome/dev': DevRoute,
};

const realBootstrap = useSession.getState().bootstrap;

function setFlag(devSignIn: unknown) {
  mockConstants.expoConfig = { extra: { apiBaseUrl: 'http://api.synthetic.test', devSignIn } };
}

beforeEach(() => {
  jest.clearAllMocks();
  mockTokens.current = null;
  useSession.setState({ status: 'loading', me: null, notice: null, pending: null, bootstrap: realBootstrap });
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  (require('../../lib/api/me').getMe as jest.Mock).mockResolvedValue(me());
});

describe('the D8 test sign-in route', () => {
  it.each([false, undefined, 'on'])('cannot be reached with extra.devSignIn = %j', async (flag) => {
    setFlag(flag);
    const r = await renderRouter(routes, { initialUrl: '/welcome/dev' });
    await waitFor(() => expect(screen.getByText(da.auth.welcome.title)).toBeTruthy());
    expect(screen.queryByText(da.devSignIn.lead)).toBeNull();
    expect(r.getPathname()).not.toBe('/welcome/dev');
    expect(screen.queryByText(da.devSignIn.link)).toBeNull();
    expect(screen.queryByText(da.devSignIn.banner)).toBeNull();
  });

  it('is reachable with the flag on, and the banner shows', async () => {
    setFlag(true);
    const r = await renderRouter(routes, { initialUrl: '/welcome/dev' });
    await waitFor(() => expect(screen.getByText(da.devSignIn.lead)).toBeTruthy());
    expect(r.getPathname()).toBe('/welcome/dev');
    expect(screen.getByText(da.devSignIn.banner)).toBeTruthy();
  });

  it('is linked from the welcome screen with the flag on', async () => {
    setFlag(true);
    await renderRouter(routes, { initialUrl: '/welcome' });
    await waitFor(() => expect(screen.getByText(da.devSignIn.link)).toBeTruthy());
  });
});

describe('the session guards', () => {
  it('signed out, /profile shows the welcome screen and not the profile', async () => {
    setFlag(false);
    const r = await renderRouter(routes, { initialUrl: '/profile' });
    await waitFor(() => expect(screen.getByText(da.auth.welcome.title)).toBeTruthy());
    expect(screen.queryByText(da.profile.title)).toBeNull();
    expect(r.getPathname()).not.toBe('/profile');
  });

  it('signed in, the account bar links to the profile', async () => {
    setFlag(false);
    mockTokens.current = { access: opaque('access-1'), refresh: opaque('refresh-1'), expiresAt: Date.now() + 600_000 };
    await renderRouter(routes, { initialUrl: '/' });
    await waitFor(() => expect(screen.getByText(da.account.profile)).toBeTruthy());
    expect(screen.getByText(da.home.title)).toBeTruthy();
    expect(screen.queryByText(da.auth.welcome.title)).toBeNull();
  });

  it('signed in, the test sign-in route is gone even with the flag on', async () => {
    setFlag(true);
    mockTokens.current = { access: opaque('access-1'), refresh: opaque('refresh-1'), expiresAt: Date.now() + 600_000 };
    const r = await renderRouter(routes, { initialUrl: '/welcome/dev' });
    await waitFor(() => expect(screen.getByText(da.home.title)).toBeTruthy());
    expect(r.getPathname()).not.toBe('/welcome/dev');
  });

  it('while screen 2 holds a provider credential, the test sign-in route is gone even with the flag on', async () => {
    setFlag(true);
    useSession.setState({
      status: 'age-needed',
      pending: { provider: 'apple', idToken: opaque('id'), nonce: opaque('nonce') },
      bootstrap: async () => {},
    });
    const r = await renderRouter(routes, { initialUrl: '/welcome/dev' });
    await waitFor(() => expect(screen.getByText(da.auth.age.title)).toBeTruthy());
    expect(screen.queryByText(da.devSignIn.lead)).toBeNull();
    expect(r.getPathname()).not.toBe('/welcome/dev');
  });
});
