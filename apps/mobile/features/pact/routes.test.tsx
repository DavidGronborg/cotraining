// The pact routes through the real root layout and expo-router's test router. Negative control for AC-8.5:
// signed in with no pact, `/pact/terms` does not exist and lands on Today's invite path (it fails if the
// layout's guard is reduced to `signedIn`); the same holds for `/pact`, the pact profile (W6), and `/plan`, Plan week (W7), and `/verify/[session]`, the verify view (wp5-manual-checkin-mobile), `/rescue/[session]`, the rescue view (wp5-rescue-mobile), and `/streak` and `/recap/[week]` (wp6-streak-recap-mobile), and `/chat`, the pair chat (wp4b-mobile-chat), and `/session/[session]`, the camera session (wp4-mobile-start-live), and `/partner`, the partner live view (wp4-mobile-live-client). Also: an invite link opens its preview signed in, and after sign-in
// when it arrived signed out; sign-out forgets the pacts cache and a held code. Since wp8-a11y-pass-2 each describe
// checks the route each test ends on with pass 1's helper (labels, roles, 44 pt, text that scales, a header), the
// startup overlay is one named progressbar, and the preview a held invite opens after sign-in has its header.
import { userEvent } from '@testing-library/react-native';
import { router } from 'expo-router';
import { act, renderRouter, screen, waitFor } from 'expo-router/testing-library';

import RootLayout from '../../app/_layout';
import ChatRoute from '../../app/chat';
import HomeRoute from '../../app/index';
import InviteCodeRoute from '../../app/invite/[code]';
import InviteRoute from '../../app/invite/index';
import PactIndexRoute from '../../app/pact/index';
import PactTermsRoute from '../../app/pact/terms';
import PartnerRoute from '../../app/partner';
import PlanRoute from '../../app/plan';
import ProfileRoute from '../../app/profile';
import RescueRoute from '../../app/rescue/[session]';
import RecapRoute from '../../app/recap/[week]';
import SessionRoute from '../../app/session/[session]';
import SettingsRoute from '../../app/settings';
import StreakRoute from '../../app/streak';
import VerifyRoute from '../../app/verify/[session]';
import AgeRoute from '../../app/welcome/age';
import DevRoute from '../../app/welcome/dev';
import WelcomeRoute from '../../app/welcome/index';
import * as chatApi from '../../lib/api/chat';
import * as checkin from '../../lib/api/checkin';
import { ApiError } from '../../lib/api/http';
import * as api from '../../lib/api/pact';
import * as planning from '../../lib/api/planning';
import * as rescueApi from '../../lib/api/rescue';
import * as stats from '../../lib/api/stats';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { usePendingInvite } from '../../lib/pact/pending-invite';
import { queryClient } from '../../lib/query-client';
import { checkEachTest, expectHeader } from '../../lib/testing/a11y';
import {
  invitePreview,
  me,
  opaque,
  pact,
  pactStats,
  session,
  twoMembers,
  USER_B,
  week,
  timelinePage,
  weekRecap,
} from '../../lib/testing/fixtures';
import { PACTS_KEY } from './queries';

jest.setTimeout(60_000);

jest.mock('expo-constants', () => ({
  __esModule: true,
  default: { expoConfig: { extra: { apiBaseUrl: 'http://api.synthetic.test', devSignIn: false } } },
}));
jest.mock('../../lib/auth/token-store', () => ({
  loadTokens: jest.fn(async () => null),
  saveTokens: jest.fn(async () => {}),
  clearTokens: jest.fn(async () => {}),
}));
jest.mock('../../lib/api/me', () => ({ getMe: jest.fn(), updateMe: jest.fn() }));
jest.mock('../../lib/api/health', () => ({ getHealth: jest.fn(() => new Promise(() => {})) }));
jest.mock('../../lib/auth/providers/apple', () => ({
  appleAvailability: jest.fn(async () => 'not-configured'),
  signInWithApple: jest.fn(),
}));
jest.mock('../../lib/api/pact', () => ({
  ...jest.requireActual('../../lib/api/pact'),
  listPacts: jest.fn(),
  createPact: jest.fn(),
  issueInvite: jest.fn(),
  signPact: jest.fn(),
  previewInvite: jest.fn(),
  acceptInvite: jest.fn(),
}));

// Plan week (W7) reads the planning api: mocked, so no case reaches a network.
jest.mock('../../lib/api/planning', () => ({
  ...jest.requireActual('../../lib/api/planning'),
  getCurrentWeek: jest.fn(),
  getWeek: jest.fn(),
  putWeekPlan: jest.fn(),
  requestReschedule: jest.fn(),
  respondReschedule: jest.fn(),
}));

// The verify view (wp5-manual-checkin-mobile) reads the check-in api: mocked, so no case reaches a network.
jest.mock('../../lib/api/checkin', () => ({
  ...jest.requireActual('../../lib/api/checkin'),
  getSession: jest.fn(),
  startSession: jest.fn(),
  endSession: jest.fn(),
  approveSession: jest.fn(),
  disputeSession: jest.fn(),
}));

// The rescue view (wp5-rescue-mobile) claims through the rescue api: mocked, so no case reaches a network.
jest.mock('../../lib/api/rescue', () => ({ ...jest.requireActual('../../lib/api/rescue'), rescueSession: jest.fn() }));

// The streak and the recap (wp6-streak-recap-mobile) read the stats api: mocked, so no case reaches a network.
jest.mock('../../lib/api/stats', () => ({
  ...jest.requireActual('../../lib/api/stats'),
  getPactStats: jest.fn(),
  getWeekRecap: jest.fn(),
}));

// The pair chat (wp4b-mobile-chat) reads the chat api: mocked, so no case reaches a network.
jest.mock('../../lib/api/chat', () => ({
  ...jest.requireActual('../../lib/api/chat'),
  getTimeline: jest.fn(),
  sendMessage: jest.fn(),
  addReaction: jest.fn(),
}));

const mocked = api as jest.Mocked<typeof api>;
const mockedChat = chatApi as jest.Mocked<typeof chatApi>;
const mockedRescue = rescueApi as jest.Mocked<typeof rescueApi>;
const mockedStats = stats as jest.Mocked<typeof stats>;
const mockedCheckin = checkin as jest.Mocked<typeof checkin>;
const mockedPlanning = planning as jest.Mocked<typeof planning>;

const routes = {
  _layout: RootLayout,
  index: HomeRoute,
  profile: ProfileRoute,
  settings: SettingsRoute,
  'invite/index': InviteRoute,
  'invite/[code]': InviteCodeRoute,
  'pact/index': PactIndexRoute,
  'pact/terms': PactTermsRoute,
  plan: PlanRoute,
  'verify/[session]': VerifyRoute,
  'rescue/[session]': RescueRoute,
  streak: StreakRoute,
  chat: ChatRoute,
  partner: PartnerRoute,
  'recap/[week]': RecapRoute,
  'session/[session]': SessionRoute,
  'welcome/index': WelcomeRoute,
  'welcome/age': AgeRoute,
  'welcome/dev': DevRoute,
};

const real = { bootstrap: useSession.getState().bootstrap, authed: useSession.getState().authed };
const code = opaque('invite');

function signIn() {
  useSession.setState({
    status: 'signed-in',
    me: me(),
    notice: null,
    pending: null,
    bootstrap: async () => {},
    authed: async (call) => call(opaque('access')),
  });
}

function signedOut() {
  useSession.setState({
    status: 'signed-out',
    me: null,
    notice: null,
    pending: null,
    bootstrap: async () => {},
    authed: async (call) => call(opaque('access')),
  });
}

beforeEach(() => {
  jest.clearAllMocks();
  queryClient.clear();
  usePendingInvite.getState().clear();
  mocked.listPacts.mockResolvedValue([]);
  mocked.previewInvite.mockResolvedValue(invitePreview());
  mockedPlanning.getCurrentWeek.mockResolvedValue(week());
  // Today reads the week before for a pending verdict: outside the pact here.
  mockedPlanning.getWeek.mockRejectedValue(new ApiError('not-found', 'outside the pact', 404));
  mockedCheckin.getSession.mockResolvedValue(session({ id: 'synthetic-1', user_id: USER_B, status: 'submitted' }));
  mockedStats.getPactStats.mockResolvedValue(stats.asPactStats(pactStats()));
  mockedStats.getWeekRecap.mockResolvedValue(weekRecap({ week_start: '2027-03-15' }));
  mockedChat.getTimeline.mockResolvedValue(chatApi.asTimelinePage(timelinePage([])));
});

afterEach(() => {
  queryClient.clear();
  usePendingInvite.getState().clear();
  useSession.setState({ status: 'loading', me: null, notice: null, pending: null, ...real });
});

describe('signed in with no pact (AC-8.5)', () => {
  checkEachTest();
  it('/ shows only the invite path', async () => {
    signIn();
    await renderRouter(routes, { initialUrl: '/' });
    await waitFor(() => expect(screen.getByTestId('today-none')).toBeTruthy());
    expect(screen.queryByTestId('cast')).toBeNull();
  });

  it('/pact/terms does not exist: it lands on the invite path, never the terms', async () => {
    signIn();
    const r = await renderRouter(routes, { initialUrl: '/pact/terms' });
    await waitFor(() => expect(screen.getByTestId('today-none')).toBeTruthy());
    expect(r.getPathname()).not.toBe('/pact/terms');
    expect(screen.queryByText(da.pactTerms.title)).toBeNull();
    expect(screen.queryByText(da.pactTerms.consent)).toBeNull();
  });

  // The guard's own case: the terms screen would also send a user with no pact back to Today once the list
  // has answered, so only a list that has not answered yet shows whether the route exists at all.
  it('/pact/terms does not exist while the pacts list is still loading', async () => {
    signIn();
    mocked.listPacts.mockReturnValue(new Promise(() => {}));
    const r = await renderRouter(routes, { initialUrl: '/pact/terms' });
    await waitFor(() => expect(screen.getByLabelText(da.loading)).toBeTruthy());
    expect(r.getPathname()).toBe('/');
    expect(screen.queryByText(da.pactTerms.title)).toBeNull();
  });

  it('stays out of the terms after the pacts list answers no pact', async () => {
    signIn();
    const r = await renderRouter(routes, { initialUrl: '/' });
    await waitFor(() => expect(mocked.listPacts).toHaveBeenCalled());
    await act(async () => {
      router.push('/pact/terms');
    });
    expect(r.getPathname()).not.toBe('/pact/terms');
    expect(screen.queryByText(da.pactTerms.consent)).toBeNull();
  });

  it('/pact does not exist: it lands on the invite path, never the pact profile (W6)', async () => {
    signIn();
    const r = await renderRouter(routes, { initialUrl: '/pact' });
    await waitFor(() => expect(screen.getByTestId('today-none')).toBeTruthy());
    expect(r.getPathname()).not.toBe('/pact');
    expect(screen.queryByText(da.pactProfile.title)).toBeNull();
    expect(screen.queryByText(da.account.pact)).toBeNull();
  });

  it('/plan does not exist: it lands on the invite path, never Plan week (W7)', async () => {
    signIn();
    const r = await renderRouter(routes, { initialUrl: '/plan' });
    await waitFor(() => expect(screen.getByTestId('today-none')).toBeTruthy());
    expect(r.getPathname()).not.toBe('/plan');
    expect(screen.queryByText(da.plan.title)).toBeNull();
    expect(mockedPlanning.getCurrentWeek).not.toHaveBeenCalled();
  });

  it('/verify/<id> does not exist: it lands on the invite path, never the verify view (wp5-manual-checkin-mobile)', async () => {
    signIn();
    const r = await renderRouter(routes, { initialUrl: '/verify/synthetic-1' });
    await waitFor(() => expect(screen.getByTestId('today-none')).toBeTruthy());
    expect(r.getPathname()).not.toBe('/verify/synthetic-1');
    expect(screen.queryByText(da.verify.title)).toBeNull();
    expect(mockedCheckin.getSession).not.toHaveBeenCalled();
  });

  it('/rescue/<id> does not exist: it lands on the invite path, never the rescue view (wp5-rescue-mobile)', async () => {
    signIn();
    const r = await renderRouter(routes, { initialUrl: '/rescue/synthetic-1' });
    await waitFor(() => expect(screen.getByTestId('today-none')).toBeTruthy());
    expect(r.getPathname()).not.toBe('/rescue/synthetic-1');
    expect(screen.queryByText(da.rescue.title)).toBeNull();
    expect(mockedCheckin.getSession).not.toHaveBeenCalled();
    expect(mockedRescue.rescueSession).not.toHaveBeenCalled();
  });

  it('/streak does not exist: it lands on the invite path, never the streak (wp6-streak-recap-mobile)', async () => {
    signIn();
    const r = await renderRouter(routes, { initialUrl: '/streak' });
    await waitFor(() => expect(screen.getByTestId('today-none')).toBeTruthy());
    expect(r.getPathname()).not.toBe('/streak');
    expect(screen.queryByText(da.streak.title)).toBeNull();
    expect(mockedStats.getPactStats).not.toHaveBeenCalled();
  });

  it('/recap/<week> does not exist: it lands on the invite path, never the recap (wp6-streak-recap-mobile)', async () => {
    signIn();
    const r = await renderRouter(routes, { initialUrl: '/recap/2027-03-15' });
    await waitFor(() => expect(screen.getByTestId('today-none')).toBeTruthy());
    expect(r.getPathname()).not.toBe('/recap/2027-03-15');
    expect(screen.queryByText(da.recap.title)).toBeNull();
    expect(mockedStats.getWeekRecap).not.toHaveBeenCalled();
  });

  it('/session/<id> does not exist: it lands on the invite path, never the camera session (wp4-mobile-start-live)', async () => {
    signIn();
    const r = await renderRouter(routes, { initialUrl: '/session/synthetic-1' });
    await waitFor(() => expect(screen.getByTestId('today-none')).toBeTruthy());
    expect(r.getPathname()).not.toBe('/session/synthetic-1');
    expect(screen.queryByText(da.session.title)).toBeNull();
    expect(mockedCheckin.getSession).not.toHaveBeenCalled();
  });

  it('/chat does not exist: it lands on the invite path, never the chat (wp4b-mobile-chat)', async () => {
    signIn();
    const r = await renderRouter(routes, { initialUrl: '/chat' });
    await waitFor(() => expect(screen.getByTestId('today-none')).toBeTruthy());
    expect(r.getPathname()).not.toBe('/chat');
    expect(screen.queryByText(da.chat.title)).toBeNull();
    expect(mockedChat.getTimeline).not.toHaveBeenCalled();
  });

  it('/partner does not exist: it lands on the invite path, never the partner live view (wp4-mobile-live-client)', async () => {
    signIn();
    const r = await renderRouter(routes, { initialUrl: '/partner' });
    await waitFor(() => expect(screen.getByTestId('today-none')).toBeTruthy());
    expect(r.getPathname()).not.toBe('/partner');
    expect(screen.queryByRole('header', { name: da.live.title })).toBeNull();
    expect(screen.queryByTestId(/^partner-/)).toBeNull();
    expect(mockedPlanning.getCurrentWeek).not.toHaveBeenCalled();
  });

  it('/pact does not exist while the pacts list is still loading', async () => {
    signIn();
    mocked.listPacts.mockReturnValue(new Promise(() => {}));
    const r = await renderRouter(routes, { initialUrl: '/pact' });
    await waitFor(() => expect(screen.getByLabelText(da.loading)).toBeTruthy());
    expect(r.getPathname()).toBe('/');
    expect(screen.queryByText(da.pactProfile.title)).toBeNull();
  });

  it('the invite routes are reachable', async () => {
    signIn();
    const r = await renderRouter(routes, { initialUrl: '/invite' });
    await waitFor(() => expect(screen.getByRole('button', { name: da.invite.create })).toBeTruthy());
    expect(r.getPathname()).toBe('/invite');
    await act(async () => {
      router.push(`/invite/${code}`);
    });
    await waitFor(() => expect(screen.getByText('user-synthetic-b')).toBeTruthy());
    expect(r.getPathname()).toBe(`/invite/${code}`);
  });
});

describe('signed in with a pact', () => {
  checkEachTest();
  it('/pact/terms renders the terms', async () => {
    signIn();
    const p = pact({ members: twoMembers() });
    mocked.listPacts.mockResolvedValue([p]);
    queryClient.setQueryData(PACTS_KEY, [p]);
    const r = await renderRouter(routes, { initialUrl: '/pact/terms' });
    await waitFor(() => expect(screen.getByText(da.pactTerms.consent)).toBeTruthy());
    expect(r.getPathname()).toBe('/pact/terms');
  });

  it('/chat renders the pair chat with a pact (wp4b-mobile-chat)', async () => {
    signIn();
    const p = pact({ status: 'active', members: twoMembers() });
    mocked.listPacts.mockResolvedValue([p]);
    queryClient.setQueryData(PACTS_KEY, [p]);
    const r = await renderRouter(routes, { initialUrl: '/chat' });
    await waitFor(() => expect(screen.getByTestId('chat-empty')).toBeTruthy());
    expect(r.getPathname()).toBe('/chat');
    expect(mockedChat.getTimeline).toHaveBeenCalled();
  });

  it('/plan renders Plan week for an active pact (W7)', async () => {
    signIn();
    const p = pact({ status: 'active', members: twoMembers() });
    mocked.listPacts.mockResolvedValue([p]);
    queryClient.setQueryData(PACTS_KEY, [p]);
    const r = await renderRouter(routes, { initialUrl: '/plan' });
    await waitFor(() => expect(screen.getByTestId('plan')).toBeTruthy());
    expect(r.getPathname()).toBe('/plan');
    expect(screen.getByText(da.plan.title)).toBeTruthy();
  });

  it('/verify/<id> renders the verify view with a pact (wp5-manual-checkin-mobile)', async () => {
    signIn();
    const p = pact({ status: 'active', members: twoMembers() });
    mocked.listPacts.mockResolvedValue([p]);
    queryClient.setQueryData(PACTS_KEY, [p]);
    const r = await renderRouter(routes, { initialUrl: '/verify/synthetic-1' });
    await waitFor(() => expect(screen.getByTestId('verify')).toBeTruthy());
    expect(r.getPathname()).toBe('/verify/synthetic-1');
    expect(mockedCheckin.getSession).toHaveBeenCalledWith('http://api.synthetic.test', opaque('access'), 'synthetic-1');
    expect(screen.getByTestId('verify-approve')).toBeTruthy();
  });

  it('/rescue/<id> renders the rescue view with a pact, and the partner may take it (wp5-rescue-mobile)', async () => {
    signIn();
    const p = pact({ status: 'active', members: twoMembers() });
    mocked.listPacts.mockResolvedValue([p]);
    queryClient.setQueryData(PACTS_KEY, [p]);
    mockedCheckin.getSession.mockResolvedValue(session({ id: 'synthetic-1', user_id: USER_B, status: 'missed' }));
    mockedPlanning.getWeek.mockResolvedValue(week({ status: 'locked', rescues: [] }));
    const r = await renderRouter(routes, { initialUrl: '/rescue/synthetic-1' });
    await waitFor(() => expect(screen.getByTestId('rescue')).toBeTruthy());
    expect(r.getPathname()).toBe('/rescue/synthetic-1');
    expect(mockedCheckin.getSession).toHaveBeenCalledWith('http://api.synthetic.test', opaque('access'), 'synthetic-1');
    await waitFor(() => expect(screen.getByTestId('rescue-take')).toBeTruthy());
  });

  it('/streak renders the streak with a pact (wp6-streak-recap-mobile)', async () => {
    signIn();
    const p = pact({ status: 'active', members: twoMembers() });
    mocked.listPacts.mockResolvedValue([p]);
    queryClient.setQueryData(PACTS_KEY, [p]);
    const r = await renderRouter(routes, { initialUrl: '/streak' });
    await waitFor(() => expect(screen.getByTestId('streak-building')).toBeTruthy());
    expect(r.getPathname()).toBe('/streak');
    expect(screen.getByText(da.streak.title)).toBeTruthy();
  });

  it('/recap/<week> renders the recap of a closed week with a pact (wp6-streak-recap-mobile)', async () => {
    signIn();
    const p = pact({ status: 'active', members: twoMembers() });
    mocked.listPacts.mockResolvedValue([p]);
    queryClient.setQueryData(PACTS_KEY, [p]);
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: '2027-03-15', status: 'succeeded' }));
    const r = await renderRouter(routes, { initialUrl: '/recap/2027-03-15' });
    await waitFor(() => expect(screen.getByTestId('recap')).toBeTruthy());
    expect(r.getPathname()).toBe('/recap/2027-03-15');
    expect(screen.getByText(da.recap.title)).toBeTruthy();
  });

  it("Today's streak chip opens the streak (wp6-streak-recap-mobile)", async () => {
    signIn();
    mocked.listPacts.mockResolvedValue([pact({ status: 'active', members: twoMembers() })]);
    const r = await renderRouter(routes, { initialUrl: '/' });
    await userEvent.setup().press(await screen.findByTestId('today-streak-building'));
    await waitFor(() => expect(screen.getByTestId('streak-building')).toBeTruthy());
    expect(r.getPathname()).toBe('/streak');
  });

  it("Today's Plan your week key opens Plan week (W7)", async () => {
    signIn();
    mocked.listPacts.mockResolvedValue([pact({ status: 'active', members: twoMembers() })]);
    const r = await renderRouter(routes, { initialUrl: '/' });
    await userEvent.setup().press(await screen.findByRole('button', { name: da.today.plan }));
    await waitFor(() => expect(screen.getByTestId('plan')).toBeTruthy());
    expect(r.getPathname()).toBe('/plan');
  });

  it("the account bar's Pact link opens the pact profile (W6)", async () => {
    signIn();
    mocked.listPacts.mockResolvedValue([pact({ status: 'active', members: twoMembers() })]);
    const r = await renderRouter(routes, { initialUrl: '/' });
    await userEvent.setup().press(await screen.findByText(da.account.pact));
    await waitFor(() => expect(screen.getByTestId('pact-profile')).toBeTruthy());
    expect(r.getPathname()).toBe('/pact');
    expect(screen.getByText(da.pactProfile.title)).toBeTruthy();
  });

  it("Today's Sign the terms key opens the terms once the list has loaded", async () => {
    signIn();
    mocked.listPacts.mockResolvedValue([pact({ members: twoMembers() })]);
    const r = await renderRouter(routes, { initialUrl: '/' });
    await userEvent.setup().press(await screen.findByRole('button', { name: da.today.sign }));
    await waitFor(() => expect(screen.getByText(da.pactTerms.consent)).toBeTruthy());
    expect(r.getPathname()).toBe('/pact/terms');
  });

  it('accepting an invite opens the terms', async () => {
    signIn();
    const joined = pact({ members: twoMembers() });
    mocked.acceptInvite.mockResolvedValue(joined);
    const r = await renderRouter(routes, { initialUrl: `/invite/${code}` });
    mocked.listPacts.mockResolvedValue([joined]);
    await userEvent.setup().press(await screen.findByRole('button', { name: da.invite.preview.accept }));
    await waitFor(() => expect(screen.getByText(da.pactTerms.consent)).toBeTruthy());
    expect(r.getPathname()).toBe('/pact/terms');
  });
});

describe('invite deep links', () => {
  checkEachTest();
  it('signed out, a held code meets the welcome screen, then opens its preview right after sign-in', async () => {
    signedOut();
    usePendingInvite.getState().hold(code);
    const r = await renderRouter(routes, { initialUrl: `/invite/${code}` });
    await waitFor(() => expect(screen.getByText(da.auth.welcome.title)).toBeTruthy());
    expect(r.getPathname()).not.toBe(`/invite/${code}`);
    expect(usePendingInvite.getState().code).toBe(code);
    await act(async () => {
      signIn();
    });
    await waitFor(() => expect(screen.getByText('user-synthetic-b')).toBeTruthy());
    expect(r.getPathname()).toBe(`/invite/${code}`);
    expect(usePendingInvite.getState().code).toBeNull();
    // The redirect announces nothing of its own (W9 decision 3): the preview it opens has a header to land on.
    expect(() => expectHeader()).not.toThrow();
  });

  it('signed in, a held code opens its preview at once', async () => {
    signIn();
    usePendingInvite.getState().hold(code);
    const r = await renderRouter(routes, { initialUrl: '/' });
    await waitFor(() => expect(screen.getByText('user-synthetic-b')).toBeTruthy());
    expect(r.getPathname()).toBe(`/invite/${code}`);
    expect(mocked.previewInvite).toHaveBeenCalledWith('http://api.synthetic.test', code);
  });
});

describe('the startup overlay (wp8-a11y-pass-2)', () => {
  checkEachTest({ header: false });
  it('while the session is read, the overlay is one progressbar named loading', async () => {
    useSession.setState({ status: 'loading', me: null, notice: null, pending: null, bootstrap: async () => {} });
    await renderRouter(routes, { initialUrl: '/welcome' });
    const overlay = await screen.findByTestId('layout-loading');
    expect(overlay.props.accessible).toBe(true);
    expect(overlay.props.accessibilityRole).toBe('progressbar');
    expect(overlay.props.accessibilityLabel).toBe(da.loading);
  });
});

describe('sign-out', () => {
  checkEachTest();
  it('forgets the pacts cache and a held code', async () => {
    signIn();
    mocked.listPacts.mockResolvedValue([pact({ status: 'active', members: twoMembers() })]);
    await renderRouter(routes, { initialUrl: '/' });
    await waitFor(() => expect(screen.getByTestId('cast')).toBeTruthy());
    expect(queryClient.getQueryData(PACTS_KEY)).toBeDefined();
    await act(async () => {
      usePendingInvite.getState().hold(code);
      signedOut();
    });
    await waitFor(() => expect(screen.getByText(da.auth.welcome.title)).toBeTruthy());
    expect(queryClient.getQueryData(PACTS_KEY)).toBeUndefined();
    expect(usePendingInvite.getState().code).toBeNull();
  });

  it('a code held while signed out survives until sign-in', async () => {
    signedOut();
    await renderRouter(routes, { initialUrl: '/welcome' });
    await act(async () => {
      usePendingInvite.getState().hold(code);
    });
    await waitFor(() => expect(screen.getByText(da.auth.welcome.title)).toBeTruthy());
    expect(usePendingInvite.getState().code).toBe(code);
  });
});
