// Negative control 1 (task): with the D8 flag off, the test sign-in screen cannot be reached, by link or by
// URL. Renders the real root layout and the real route modules through expo-router's test router.
import { act, userEvent } from '@testing-library/react-native';
import { router } from 'expo-router';
import { renderRouter, screen, waitFor } from 'expo-router/testing-library';

import RootLayout from '../../app/_layout';
import AdminReportsRoute from '../../app/admin/reports';
import HomeRoute from '../../app/index';
import InviteCodeRoute from '../../app/invite/[code]';
import InviteRoute from '../../app/invite/index';
import PactIndexRoute from '../../app/pact/index';
import PactTermsRoute from '../../app/pact/terms';
import ProfileRoute from '../../app/profile';
import SettingsRoute from '../../app/settings';
import AgeRoute from '../../app/welcome/age';
import DevRoute from '../../app/welcome/dev';
import EmailRoute from '../../app/welcome/email-link';
import WelcomeRoute from '../../app/welcome/index';
import LinkRoute from '../../app/welcome/magic-link';
import { verifyMagicLink } from '../../lib/api/auth';
import { usePendingMagicLink } from '../../lib/auth/pending-magic-link';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { queryClient } from '../../lib/query-client';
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
// W14d: the magic-link verify is the only auth call these cases make; the rest stay real (and unused).
jest.mock('../../lib/api/auth', () => ({ ...jest.requireActual('../../lib/api/auth'), verifyMagicLink: jest.fn() }));
jest.mock('../../lib/api/health', () => ({ getHealth: jest.fn(() => new Promise(() => {})) }));
// `/` is Today since W5: the synthetic signed-in user has no pact, so Today shows the invite path.
jest.mock('../../lib/api/pact', () => ({ ...jest.requireActual('../../lib/api/pact'), listPacts: jest.fn(async () => []) }));
jest.mock('../../lib/auth/providers/apple', () => ({
  appleAvailability: jest.fn(async () => 'not-configured'),
  signInWithApple: jest.fn(),
}));

const routes = {
  _layout: RootLayout,
  index: HomeRoute,
  profile: ProfileRoute,
  settings: SettingsRoute,
  'invite/index': InviteRoute,
  'invite/[code]': InviteCodeRoute,
  'pact/index': PactIndexRoute,
  'pact/terms': PactTermsRoute,
  'welcome/index': WelcomeRoute,
  'welcome/age': AgeRoute,
  'welcome/dev': DevRoute,
  'welcome/email-link': EmailRoute,
  'welcome/magic-link': LinkRoute,
  'admin/reports': AdminReportsRoute,
};

const realBootstrap = useSession.getState().bootstrap;

function setFlag(devSignIn: unknown, magicLink: unknown = undefined) {
  mockConstants.expoConfig = { extra: { apiBaseUrl: 'http://api.synthetic.test', devSignIn, magicLink } };
}

beforeEach(() => {
  jest.clearAllMocks();
  queryClient.clear();
  mockTokens.current = null;
  useSession.setState({ status: 'loading', me: null, notice: null, pending: null, bootstrap: realBootstrap });
  usePendingMagicLink.getState().clear();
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

  it('signed out, /settings shows the welcome screen and not settings (W6)', async () => {
    setFlag(false);
    const r = await renderRouter(routes, { initialUrl: '/settings' });
    await waitFor(() => expect(screen.getByText(da.auth.welcome.title)).toBeTruthy());
    expect(screen.queryByText(da.settings.title)).toBeNull();
    expect(r.getPathname()).not.toBe('/settings');
  });

  it('signed out, /admin/reports shows the welcome screen and not the admin queue (W10)', async () => {
    setFlag(false);
    const r = await renderRouter(routes, { initialUrl: '/admin/reports' });
    await waitFor(() => expect(screen.getByText(da.auth.welcome.title)).toBeTruthy());
    expect(screen.queryByText(da.admin.title)).toBeNull();
    expect(screen.queryByText(da.admin.signInLead)).toBeNull();
    expect(r.getPathname()).not.toBe('/admin/reports');
  });

  it('signed in, /admin/reports opens on the admin sign-in only, linked from nowhere (W10)', async () => {
    setFlag(false);
    mockTokens.current = { access: opaque('access-1'), refresh: opaque('refresh-1'), expiresAt: Date.now() + 600_000 };
    const r = await renderRouter(routes, { initialUrl: '/' });
    expect(await screen.findByText(da.today.none.title)).toBeTruthy();
    // Linked from nowhere: Today offers no way there. A deep link once signed in opens the sign-in, no data.
    expect(screen.queryByText(da.admin.title)).toBeNull();
    await act(async () => {
      router.push('/admin/reports');
    });
    await waitFor(() => expect(screen.getByText(da.admin.signInLead)).toBeTruthy());
    expect(r.getPathname()).toBe('/admin/reports');
  });

  it('signed in, the account bar links to Settings, which opens (W6)', async () => {
    setFlag(false);
    mockTokens.current = { access: opaque('access-1'), refresh: opaque('refresh-1'), expiresAt: Date.now() + 600_000 };
    const r = await renderRouter(routes, { initialUrl: '/' });
    await userEvent.setup().press(await screen.findByText(da.account.settings));
    await waitFor(() => expect(screen.getByText(da.settings.language)).toBeTruthy());
    expect(r.getPathname()).toBe('/settings');
  });

  it('signed in, the account bar links to the profile', async () => {
    setFlag(false);
    mockTokens.current = { access: opaque('access-1'), refresh: opaque('refresh-1'), expiresAt: Date.now() + 600_000 };
    await renderRouter(routes, { initialUrl: '/' });
    await waitFor(() => expect(screen.getByText(da.account.profile)).toBeTruthy());
    // Today loads the pacts list before its heading shows.
    expect(await screen.findByText(da.today.none.title)).toBeTruthy();
    expect(screen.queryByText(da.auth.welcome.title)).toBeNull();
  });

  it('signed in, the test sign-in route is gone even with the flag on', async () => {
    setFlag(true);
    mockTokens.current = { access: opaque('access-1'), refresh: opaque('refresh-1'), expiresAt: Date.now() + 600_000 };
    const r = await renderRouter(routes, { initialUrl: '/welcome/dev' });
    await waitFor(() => expect(screen.getByText(da.today.none.title)).toBeTruthy());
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

// W14d: the magic-link entry exists only with extra.magicLink on and signed out (negative control: flag off).
describe('the magic-link routes (W14d)', () => {
  it.each([false, undefined, 'on'])('/welcome/email-link cannot be reached with extra.magicLink = %j', async (flag) => {
    setFlag(false, flag);
    const r = await renderRouter(routes, { initialUrl: '/welcome/email-link' });
    await waitFor(() => expect(screen.getByText(da.auth.welcome.title)).toBeTruthy());
    expect(screen.queryByText(da.auth.magicLink.lead)).toBeNull();
    expect(screen.queryByText(da.auth.magicLink.entry)).toBeNull();
    expect(r.getPathname()).not.toBe('/welcome/email-link');
  });

  it('/welcome/email-link is reachable with the flag on, and linked from the welcome screen', async () => {
    setFlag(false, true);
    const r = await renderRouter(routes, { initialUrl: '/welcome/email-link' });
    await waitFor(() => expect(screen.getByText(da.auth.magicLink.lead)).toBeTruthy());
    expect(r.getPathname()).toBe('/welcome/email-link');
    await act(async () => {
      router.replace('/welcome');
    });
    await waitFor(() => expect(screen.getByText(da.auth.magicLink.entry)).toBeTruthy());
  });

  // expo-router falls back to the shortest unguarded route name: the new routes' names are longer than
  // welcome/index's, so a blocked route still lands on screen 1 (W14d decision 9).
  it('signed out with the flag on, /profile still shows the welcome screen', async () => {
    setFlag(false, true);
    const r = await renderRouter(routes, { initialUrl: '/profile' });
    await waitFor(() => expect(screen.getByText(da.auth.welcome.title)).toBeTruthy());
    expect(screen.queryByText(da.auth.magicLink.lead)).toBeNull();
    expect(screen.queryByText(da.auth.magicLink.invalid)).toBeNull();
    expect(r.getPathname()).not.toBe('/profile');
  });

  it('signed in, /welcome/email-link is gone even with the flag on', async () => {
    setFlag(false, true);
    mockTokens.current = { access: opaque('access-1'), refresh: opaque('refresh-1'), expiresAt: Date.now() + 600_000 };
    const r = await renderRouter(routes, { initialUrl: '/welcome/email-link' });
    await waitFor(() => expect(screen.getByText(da.today.none.title)).toBeTruthy());
    expect(r.getPathname()).not.toBe('/welcome/email-link');
  });

  it('signed out with the flag on, /welcome/magic-link opens, and without a held link says to ask for a new one', async () => {
    setFlag(false, true);
    const r = await renderRouter(routes, { initialUrl: '/welcome/magic-link' });
    await waitFor(() => expect(screen.getByText(da.auth.magicLink.invalid)).toBeTruthy());
    expect(r.getPathname()).toBe('/welcome/magic-link');
  });

  // Review F-m2: the open route has the entry's flag too (negative control: flag off).
  it.each([false, undefined, 'on'])('/welcome/magic-link cannot be reached with extra.magicLink = %j', async (flag) => {
    setFlag(false, flag);
    usePendingMagicLink.getState().hold(opaque('link'));
    const r = await renderRouter(routes, { initialUrl: '/welcome/magic-link' });
    await waitFor(() => expect(screen.getByText(da.auth.welcome.title)).toBeTruthy());
    expect(screen.queryByText(da.auth.magicLink.openTitle)).toBeNull();
    expect(r.getPathname()).not.toBe('/welcome/magic-link');
    expect(verifyMagicLink).not.toHaveBeenCalled();
  });

  // Review F-M1: a link that opens the app at a cold start waits for bootstrap. With a stored session it is
  // dropped unverified and the session stays; without one it is verified once the session settles signed out.
  it('cold start with a stored session and a held link: never verified, the session stays', async () => {
    setFlag(false, true);
    mockTokens.current = { access: opaque('access-1'), refresh: opaque('refresh-1'), expiresAt: Date.now() + 600_000 };
    let resolveMe: (value: unknown) => void = () => {};
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    (require('../../lib/api/me').getMe as jest.Mock).mockReturnValue(new Promise((resolve) => (resolveMe = resolve)));
    usePendingMagicLink.getState().hold(opaque('link'));
    const r = await renderRouter(routes, { initialUrl: '/welcome/magic-link' });
    await waitFor(() => expect(screen.getByText(da.auth.magicLink.opening)).toBeTruthy());
    expect(useSession.getState().status).toBe('loading');
    expect(verifyMagicLink).not.toHaveBeenCalled();
    await act(async () => {
      resolveMe(me());
    });
    await waitFor(() => expect(screen.getByText(da.today.none.title)).toBeTruthy());
    expect(useSession.getState().status).toBe('signed-in');
    expect(r.getPathname()).not.toBe('/welcome/magic-link');
    expect(verifyMagicLink).not.toHaveBeenCalled();
    expect(usePendingMagicLink.getState().token).toBeNull();
  });

  it('cold start with no stored session and a held link: verified after bootstrap', async () => {
    setFlag(false, true);
    const link = opaque('link');
    (verifyMagicLink as jest.Mock).mockReturnValue(new Promise(() => {}));
    usePendingMagicLink.getState().hold(link);
    await renderRouter(routes, { initialUrl: '/welcome/magic-link' });
    await waitFor(() => expect(verifyMagicLink).toHaveBeenCalledTimes(1));
    expect((verifyMagicLink as jest.Mock).mock.calls[0][1]).toMatchObject({ token: link, age_confirmed_16_plus: false });
    expect(usePendingMagicLink.getState().token).toBeNull();
  });

  it('signed in, /welcome/magic-link is gone', async () => {
    setFlag(false, true);
    mockTokens.current = { access: opaque('access-1'), refresh: opaque('refresh-1'), expiresAt: Date.now() + 600_000 };
    const r = await renderRouter(routes, { initialUrl: '/welcome/magic-link' });
    await waitFor(() => expect(screen.getByText(da.today.none.title)).toBeTruthy());
    expect(r.getPathname()).not.toBe('/welcome/magic-link');
  });
});
