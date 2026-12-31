// The route-level test of AC-4.11: every route under app/, rendered through the real root layout,
// shows the camera-live indicator while a session is live, and none while idle. The routes are read
// from the file system, so a route a later slice adds is covered without editing this test. The session is
// seeded per route, because the root layout's guards decide which routes exist (see seed below). It lives
// in components/, not app/, because expo-router turns every file under app/ into a route. Since wp8-a11y-pass-2 each
// route is also checked, in the state each test ends in, for labelled, roled 44 pt controls and text that scales
// (pass 1's helper; no header asked, since a route may end on its loading state); the one camera announcement on
// `/` (1, then 2) is unchanged.
import { readdirSync, statSync } from 'fs';
import { join, relative, sep } from 'path';
import { AccessibilityInfo, Platform } from 'react-native';

import { act, renderRouter, screen } from 'expo-router/testing-library';

import { PACTS_KEY } from '../features/pact/queries';
import { getHealth } from '../lib/api/health';
import { getMe } from '../lib/api/me';
import { listPacts, previewInvite } from '../lib/api/pact';
import { devSignInEnabled, magicLinkEnabled } from '../lib/auth/flags';
import { type SessionState, useSession } from '../lib/auth/session';
import { da } from '../lib/i18n/da';
import { en } from '../lib/i18n/en';
import { useLocaleStore } from '../lib/i18n/locale-store';
import { checkEachTest } from '../lib/testing/a11y';
import { useLiveStore } from '../lib/live/live-store';
import { queryClient } from '../lib/query-client';
import { invitePreview, me, opaque, pact, twoMembers } from '../lib/testing/fixtures';

// Each case renders the real app/ tree through expo-router. A cold run of this suite measured about
// 28 s, and one case failed once in 282 under load against jest's default 5 s per test (round-1 review,
// RT27). The limit is set for the whole file, so a route a later slice adds is covered too; it is not
// global, so a hang in another suite still fails fast.
const ROUTE_TEST_TIMEOUT_MS = 60_000;
jest.setTimeout(ROUTE_TEST_TIMEOUT_MS);

jest.mock('../lib/api/health', () => {
  const actual = jest.requireActual('../lib/api/health');
  return { ...actual, getHealth: jest.fn() };
});
jest.mock('../lib/api/config', () => ({
  apiBaseUrl: () => 'http://api.synthetic.test',
}));

jest.mock('../lib/api/me', () => ({ getMe: jest.fn(), updateMe: jest.fn() }));
// The pact routes (W5) read the pact api: a synthetic pending pact of two members, so `/pact/terms` exists.
jest.mock('../lib/api/pact', () => ({
  ...jest.requireActual('../lib/api/pact'),
  listPacts: jest.fn(),
  createPact: jest.fn(),
  issueInvite: jest.fn(),
  signPact: jest.fn(),
  previewInvite: jest.fn(),
  acceptInvite: jest.fn(),
}));
// Plan week (W7) reads the planning api: a synthetic week, so `/plan` renders without a network.
jest.mock('../lib/api/planning', () => {
  const { week } = jest.requireActual('../lib/testing/fixtures');
  return {
    ...jest.requireActual('../lib/api/planning'),
    getCurrentWeek: jest.fn(async () => week()),
    getWeek: jest.fn(async () => week()),
    putWeekPlan: jest.fn(),
    requestReschedule: jest.fn(),
    respondReschedule: jest.fn(),
  };
});
// The verify view (wp5-manual-checkin-mobile) reads the check-in api: a synthetic submitted session of the partner, so
// `/verify/synthetic-1` renders without a network.
jest.mock('../lib/api/checkin', () => {
  const { session, USER_B } = jest.requireActual('../lib/testing/fixtures');
  return {
    ...jest.requireActual('../lib/api/checkin'),
    getSession: jest.fn(async () => session({ id: 'synthetic-1', user_id: USER_B, status: 'submitted' })),
    startSession: jest.fn(),
    endSession: jest.fn(),
    approveSession: jest.fn(),
    disputeSession: jest.fn(),
  };
});
// The rescue view (wp5-rescue-mobile) reads the same mocked session (a submitted one, not open to rescue) and claims
// through the rescue api: mocked, so `/rescue/synthetic-1` renders without a network and nothing is claimed.
jest.mock('../lib/api/rescue', () => ({ ...jest.requireActual('../lib/api/rescue'), rescueSession: jest.fn() }));
// The streak and the recap (wp6-streak-recap-mobile) read the stats api: synthetic stats, so `/streak` draws its band;
// `/recap/synthetic-1` is not a week, so the recap says not found and makes no call.
jest.mock('../lib/api/stats', () => {
  const actual = jest.requireActual('../lib/api/stats');
  const { pactStats, weekRecap } = jest.requireActual('../lib/testing/fixtures');
  return {
    ...actual,
    getPactStats: jest.fn(async () => actual.asPactStats(pactStats())),
    getWeekRecap: jest.fn(async () => weekRecap()),
  };
});
// The pair chat (wp4b-mobile-chat) reads the chat api: an empty thread, so `/chat` renders its empty state without a
// network, and nothing is sent.
jest.mock('../lib/api/chat', () => {
  const actual = jest.requireActual('../lib/api/chat');
  const { timelinePage } = jest.requireActual('../lib/testing/fixtures');
  return {
    ...actual,
    getTimeline: jest.fn(async () => actual.asTimelinePage(timelinePage([]))),
    sendMessage: jest.fn(),
    addReaction: jest.fn(),
  };
});
jest.mock('../lib/auth/token-store', () => ({
  loadTokens: jest.fn(async () => null),
  saveTokens: jest.fn(async () => {}),
  clearTokens: jest.fn(async () => {}),
}));
jest.mock('../lib/auth/flags', () => ({
  ...jest.requireActual('../lib/auth/flags'),
  devSignInEnabled: jest.fn(() => false),
  magicLinkEnabled: jest.fn(() => false),
}));

const realBootstrap = useSession.getState().bootstrap;
const realAuthed = useSession.getState().authed;
const mockedListPacts = listPacts as jest.MockedFunction<typeof listPacts>;
const mockedPreviewInvite = previewInvite as jest.MockedFunction<typeof previewInvite>;
const mockedDevSignIn = devSignInEnabled as jest.MockedFunction<typeof devSignInEnabled>;
const mockedMagicLink = magicLinkEnabled as jest.MockedFunction<typeof magicLinkEnabled>;
// The signed-out welcome routes; the magic-link ones are W14d's (`welcome/email-link` behind its flag).
const SIGNED_OUT = new Set(['/welcome', '/welcome/dev', '/welcome/email-link', '/welcome/magic-link']);
const mockedGetMe = getMe as jest.MockedFunction<typeof getMe>;

/**
 * The root layout's session guards (app/_layout.tsx) decide which routes exist, so each route is rendered
 * in the session state that reaches it. The welcome routes are signed out (the test sign-in with its flag
 * on), screen 2 holds a provider credential, and every other route, also one a later slice adds, is signed
 * in with a pact (seeded in the app's query cache, so the `hasPact` guard holds from the first render). The pact
 * is pending, so `/pact/terms` exists, except on `/plan`, which plans only an active pact: there it is active, so
 * the pill is tested over the planner itself rather than its inactive state. The guards themselves are tested
 * in features/auth/routes.test.tsx and features/pact/routes.test.tsx.
 */
function seed(route: string) {
  const authed: SessionState['authed'] = async (call) => call(opaque('access'));
  const base = { notice: null, bootstrap: async () => {}, authed };
  const pacts = [pact({ status: route === '/plan' ? 'active' : 'pending', members: twoMembers() })];
  mockedDevSignIn.mockReturnValue(route === '/welcome/dev');
  // Both W14d routes exist only with the magic-link flag on (review F-m2 gates the link route too).
  mockedMagicLink.mockReturnValue(route === '/welcome/email-link' || route === '/welcome/magic-link');
  mockedGetMe.mockResolvedValue(me());
  mockedListPacts.mockResolvedValue(pacts);
  mockedPreviewInvite.mockResolvedValue(invitePreview());
  queryClient.setQueryData(PACTS_KEY, pacts);
  if (SIGNED_OUT.has(route)) {
    useSession.setState({ ...base, status: 'signed-out', me: null, pending: null });
  } else if (route === '/welcome/age') {
    useSession.setState({
      ...base,
      status: 'age-needed',
      me: null,
      pending: { provider: 'apple', idToken: opaque('id'), nonce: opaque('nonce') },
    });
  } else {
    useSession.setState({ ...base, status: 'signed-in', me: me(), pending: null });
  }
}

const APP = join(__dirname, '..', 'app');

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const full = join(dir, name);
    return statSync(full).isDirectory() ? files(full) : [full];
  });
}

/** A file under app/, as path segments, to its URL; null when it is not a route (layout, `+` file, test). */
function toUrl(parts: string[]): string | null {
  const name = parts[parts.length - 1];
  if (!/\.tsx?$/.test(name) || name.startsWith('_layout.') || name.startsWith('+') || /\.test\./.test(name)) {
    return null;
  }
  const segments = parts
    .map((p, i) => (i === parts.length - 1 ? p.replace(/\.tsx?$/, '') : p))
    .filter((p) => !/^\(.*\)$/.test(p))
    .map((p) => (/^\[.*\]$/.test(p) ? 'synthetic-1' : p));
  if (segments[segments.length - 1] === 'index') segments.pop();
  return '/' + segments.join('/');
}

function routesUnder(dir: string): string[] {
  const urls = files(dir)
    .map((f) => toUrl(relative(dir, f).split(sep)))
    .filter((u): u is string => u !== null);
  return [...new Set(urls)].sort();
}

const routes = routesUnder(APP);
const mockedGetHealth = getHealth as jest.MockedFunction<typeof getHealth>;

beforeEach(() => {
  mockedGetHealth.mockReset();
  mockedGetHealth.mockReturnValue(new Promise(() => {}));
});

afterEach(async () => {
  await act(async () => {
    useLiveStore.getState().endLive();
    await useLocaleStore.getState().setLocale('da');
  });
  jest.restoreAllMocks();
  mockedDevSignIn.mockReturnValue(false);
  mockedMagicLink.mockReturnValue(false);
  useSession.setState({
    status: 'loading',
    me: null,
    pending: null,
    notice: null,
    bootstrap: realBootstrap,
    authed: realAuthed,
  });
  queryClient.clear();
});

describe('the route enumeration', () => {
  it('finds the home route at least', () => {
    expect(routes).toContain('/');
  });

  it('finds the invite, pact, plan, verify, rescue, streak, recap, profile and settings routes (W5, W6, W7, W8)', () => {
    expect(routes).toEqual(
      expect.arrayContaining([
        '/',
        '/invite',
        '/invite/synthetic-1',
        '/pact',
        '/pact/terms',
        '/plan',
        '/profile',
        '/rescue/synthetic-1',
        '/recap/synthetic-1',
        '/session/synthetic-1',
        '/settings',
        '/streak',
        '/verify/synthetic-1',
        '/welcome',
      ]),
    );
  });

  it('maps groups, params and index files to URLs, and skips what is not a route', () => {
    const cases: [string, string | null][] = [
      ['index.tsx', '/'],
      ['(tabs)/index.tsx', '/'],
      ['(tabs)/today.tsx', '/today'],
      ['pact/[id].tsx', '/pact/synthetic-1'],
      ['[...rest].tsx', '/synthetic-1'],
      ['_layout.tsx', null],
      ['pact/_layout.tsx', null],
      ['+not-found.tsx', null],
      ['index.test.tsx', null],
    ];
    for (const [path, url] of cases) expect(toUrl(path.split('/'))).toBe(url);
  });
});

describe.each(routes)('route %s through the real root layout (AC-4.11)', (route) => {
  checkEachTest({ header: false });
  beforeEach(() => seed(route));

  it('shows the indicator, named in da and en, while a session is live', async () => {
    useLiveStore.getState().startLive();
    await renderRouter(APP, { initialUrl: route });
    expect(screen).toHavePathname(route);
    // `/plan` renders the planner of its active pact under the pill, not its inactive state (round-1 review, RT8).
    if (route === '/plan') expect(await screen.findByTestId(/^plan-planning-/)).toBeTruthy();
    // `/verify/<id>` renders the verify view under the pill, not a loading state.
    if (route === '/verify/synthetic-1') expect(await screen.findByTestId('verify')).toBeTruthy();
    // `/rescue/<id>` renders the rescue view under the pill, not a loading state (wp5-rescue-mobile).
    if (route === '/rescue/synthetic-1') expect(await screen.findByTestId('rescue')).toBeTruthy();
    // `/streak` draws its band, and `/recap/<not a week>` its not-found state, under the pill (wp6-streak-recap-mobile).
    if (route === '/streak') expect(await screen.findByTestId('streak-building')).toBeTruthy();
    if (route === '/recap/synthetic-1') expect(await screen.findByTestId('recap-not-found')).toBeTruthy();
    // `/session/<id>` renders the camera session under the pill (wp4-mobile-start-live): the mocked session is the
    // partner's, so it says it cannot be started here, and it leaves the live store as the test set it.
    if (route === '/session/synthetic-1') expect(await screen.findByTestId('session-unavailable-not-startable')).toBeTruthy();
    expect(screen.getByLabelText(da.camera.name)).toBeTruthy();
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    expect(screen.getByLabelText(en.camera.name)).toBeTruthy();
  });

  it('shows the capturing state while a snap is taken', async () => {
    useLiveStore.getState().startLive();
    useLiveStore.getState().setIndicator('capturing');
    await renderRouter(APP, { initialUrl: route });
    expect(screen.getByLabelText(da.camera.name).props.accessibilityValue).toEqual({
      text: da.camera.state.capturing,
    });
  });

  it('shows no indicator while no session is live', async () => {
    await renderRouter(APP, { initialUrl: route });
    expect(screen.queryByLabelText(da.camera.name)).toBeNull();
  });
});

describe('the root layout announces once on iOS (AC-4.11)', () => {
  it('announces each state change once through the real root layout', async () => {
    jest.replaceProperty(Platform, 'OS', 'ios');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear(); // jest-expo's AccessibilityInfo mock keeps calls from earlier tests
    seed('/');
    useLiveStore.getState().startLive();
    await renderRouter(APP, { initialUrl: '/' });
    expect(screen.getByLabelText(da.camera.name)).toBeTruthy();
    expect(announce).toHaveBeenCalledTimes(1);
    expect(announce).toHaveBeenLastCalledWith(da.camera.state.live);
    await act(async () => {
      useLiveStore.getState().setIndicator('capturing');
    });
    expect(announce).toHaveBeenCalledTimes(2);
    expect(announce).toHaveBeenLastCalledWith(da.camera.state.capturing);
  });
});
