// Today (screen 5). The AC-8.5 negative control lives here: a signed-in user with no pact sees only the
// invite path, nothing of a pact. It fails if Today renders the cast, the band, the streak chip or a terms key
// for no pact (Step 7.2 checks that it does), and since W7 if it shows the Plan your week key without an active pact.
// Since wp5-manual-checkin-mobile it also holds negative control 1 on Today: my own submitted session is never
// offered to me for a verdict. Since wp8-a11y-pass-2 every describe checks the state each test ends in with pass 1's
// helper (checkEachTest), and its negative control lives here: an unlabelled pressable rendered beside Today fails it.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { AccessibilityInfo, Platform, Pressable } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import * as checkin from '../../lib/api/checkin';
import { ApiError } from '../../lib/api/http';
import { listPacts } from '../../lib/api/pact';
import * as planning from '../../lib/api/planning';
import * as stats from '../../lib/api/stats';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { checkEachTest, expectAccessibleControls } from '../../lib/testing/a11y';
import {
  me,
  memberPlan,
  opaque,
  PACT_ID,
  pact,
  pactStats,
  session,
  twoMembers,
  USER_A,
  USER_B,
  week,
} from '../../lib/testing/fixtures';
import { nowMs } from '../plan/clock';
import TodayScreen from './TodayScreen';

const mockRouter = { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: jest.fn(() => false) };
jest.mock('expo-router', () => ({ useRouter: () => mockRouter }));
jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/pact', () => ({ ...jest.requireActual('../../lib/api/pact'), listPacts: jest.fn() }));
// Since wp5-manual-checkin-mobile an active pact reads this week and the week before: mocked, so no case reaches a network.
jest.mock('../../lib/api/planning', () => ({
  ...jest.requireActual('../../lib/api/planning'),
  getCurrentWeek: jest.fn(),
  getWeek: jest.fn(),
}));

// Since wp6-streak-recap-mobile an active pact's chip reads the pact stats: mocked, so no case reaches a network.
jest.mock('../../lib/api/stats', () => ({ ...jest.requireActual('../../lib/api/stats'), getPactStats: jest.fn() }));

// Round 2: Today reads the clock (the verdict window, and End on a session still live from the week before).
jest.mock('../plan/clock', () => ({ nowMs: jest.fn() }));
jest.mock('../../lib/api/checkin', () => ({ ...jest.requireActual('../../lib/api/checkin'), endSession: jest.fn() }));

const mockedNow = nowMs as jest.MockedFunction<typeof nowMs>;
const mockedCheckin = checkin as jest.Mocked<typeof checkin>;
const NOW = Date.parse('2027-03-23T09:00:00Z');
const mockedList = listPacts as jest.MockedFunction<typeof listPacts>;
const mockedPlanning = planning as jest.Mocked<typeof planning>;
const mockedStats = stats as jest.Mocked<typeof stats>;
const BASE = 'http://api.synthetic.test';
const bearer = opaque('access');
const realAuthed = useSession.getState().authed;
const realLoadMe = useSession.getState().loadMe;
let client: QueryClient;

const metrics = { frame: { x: 0, y: 0, width: 390, height: 844 }, insets: { top: 47, left: 0, right: 0, bottom: 34 } };
function wrapper({ children }: { children: ReactNode }) {
  return (
    <SafeAreaProvider initialMetrics={metrics}>
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    </SafeAreaProvider>
  );
}

const PACT_PARTS = ['cast', 'pact-band', 'pact-band-block', 'streak-chip'];

beforeEach(() => {
  jest.clearAllMocks();
  // useWeek retries a failed read twice (not a 404); no delay here, so its error shows at once.
  client = new QueryClient({ defaultOptions: { queries: { retry: false, retryDelay: 0, gcTime: Infinity } } });
  useSession.setState({ status: 'signed-in', me: me(), authed: async (call) => call(bearer) });
  mockedNow.mockReturnValue(NOW);
  mockedPlanning.getCurrentWeek.mockResolvedValue(week());
  mockedPlanning.getWeek.mockRejectedValue(new ApiError('not-found', 'before the pact', 404));
  mockedStats.getPactStats.mockResolvedValue(stats.asPactStats(pactStats()));
});

afterEach(async () => {
  client.clear();
  useSession.setState({ status: 'loading', me: null, authed: realAuthed, loadMe: realLoadMe });
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('Today with no pact (AC-8.5)', () => {
  checkEachTest();
  it.each([
    ['no pacts', []],
    ['only an ended pact', [pact({ status: 'ended', members: twoMembers() })]],
  ])('with %s shows only the invite path', async (_what, pacts) => {
    mockedList.mockResolvedValue(pacts);
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('today-none')).toBeTruthy());
    expect(screen.getByRole('header', { name: da.today.none.title })).toBeTruthy();
    for (const id of PACT_PARTS) expect(screen.queryByTestId(id)).toBeNull();
    expect(screen.queryByText(da.today.sign)).toBeNull();
    expect(screen.queryByText(da.today.share)).toBeNull();
    expect(screen.queryByText(da.pactTerms.waitingJoin)).toBeNull();
    expect(screen.queryByText(da.today.plan)).toBeNull();
    // The one key on the screen is the invite path.
    const buttons = screen.getAllByRole('button');
    expect(buttons).toHaveLength(1);
    expect(buttons[0].props.accessibilityLabel).toBe(da.today.none.invite);
    await userEvent.setup().press(buttons[0]);
    expect(mockRouter.push).toHaveBeenCalledWith('/invite');
  });

  it('says it in English too', async () => {
    mockedList.mockResolvedValue([]);
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(en.today.none.invite)).toBeTruthy());
    expect(screen.getByText(en.today.none.lead)).toBeTruthy();
  });
});

describe('Today with a pact', () => {
  checkEachTest();
  it('shows a skeleton of both people and the band while loading', async () => {
    mockedList.mockReturnValue(new Promise(() => {}));
    await render(<TodayScreen />, { wrapper });
    expect(screen.getByLabelText(da.loading)).toBeTruthy();
    expect(screen.queryByTestId('today-none')).toBeNull();
  });

  it('active: both people, the streak chip, and Plan your week as the one key', async () => {
    mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers({ signed_at: 'x' }, { signed_at: 'x' }) })]);
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('cast')).toBeTruthy());
    expect(screen.getByText('user-synthetic-a')).toBeTruthy();
    expect(screen.getByText('user-synthetic-b')).toBeTruthy();
    // The chip reads the server's state (wp6-streak-recap-mobile) and is a link, not a second key.
    expect(await screen.findByTestId('today-streak-building')).toBeTruthy();
    expect(screen.getByTestId('streak-chip')).toBeTruthy();
    const buttons = screen.getAllByRole('button');
    expect(buttons.map((b) => b.props.accessibilityLabel)).toEqual([da.today.plan]);
    await userEvent.setup().press(buttons[0]);
    expect(mockRouter.push).toHaveBeenCalledWith('/plan');
  });

  it('active, in English: Plan your week', async () => {
    mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers({ signed_at: 'x' }, { signed_at: 'x' }) })]);
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    await render(<TodayScreen />, { wrapper });
    await userEvent.setup().press(await screen.findByRole('button', { name: en.today.plan }));
    expect(mockRouter.push).toHaveBeenCalledWith('/plan');
  });

  it('pending and alone: waiting for the partner, and Share invite is the one key', async () => {
    mockedList.mockResolvedValue([pact()]);
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.pactTerms.waitingJoin)).toBeTruthy());
    expect(screen.getByText(da.today.partner)).toBeTruthy();
    expect(screen.queryByTestId('pact-band-block')).toBeNull();
    expect(screen.queryByTestId('streak-chip')).toBeNull();
    const buttons = screen.getAllByRole('button');
    expect(buttons.map((b) => b.props.accessibilityLabel)).toEqual([da.today.share]);
    expect(screen.queryByText(da.today.plan)).toBeNull();
    await userEvent.setup().press(buttons[0]);
    expect(mockRouter.push).toHaveBeenCalledWith('/invite');
  });

  it('pending with two members, unsigned: Sign the terms is the one key', async () => {
    mockedList.mockResolvedValue([pact({ members: twoMembers() })]);
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.today.sign)).toBeTruthy());
    const buttons = screen.getAllByRole('button');
    expect(buttons.map((b) => b.props.accessibilityLabel)).toEqual([da.today.sign]);
    await userEvent.setup().press(buttons[0]);
    expect(mockRouter.push).toHaveBeenCalledWith('/pact/terms');
  });

  it('pending, I signed: no key owed', async () => {
    mockedList.mockResolvedValue([pact({ members: twoMembers({ signed_at: '2026-12-02T10:00:00Z', weekly_target: 3 }) })]);
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('cast')).toBeTruthy());
    expect(screen.queryAllByRole('button')).toHaveLength(0);
  });

  // wp4b-mobile-chat: the pair chat's entry is a link named for the partner, never a second key (AC-8.3).
  it('active with a partner: links to the chat by name, and Plan your week stays the one key', async () => {
    mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers({ signed_at: 'x' }, { signed_at: 'x' }) })]);
    await render(<TodayScreen />, { wrapper });
    const link = await screen.findByTestId('today-chat-link');
    expect(link.props.accessibilityRole).toBe('link');
    expect(link.props.accessibilityLabel).toBe(da.chat.link.replace('{{name}}', 'user-synthetic-b'));
    expect(screen.getAllByRole('button').map((b) => b.props.accessibilityLabel)).toEqual([da.today.plan]);
    await userEvent.setup().press(link);
    expect(mockRouter.push).toHaveBeenCalledWith('/chat');
  });

  // wp4-mobile-live-client: the partner live view's entry is a link too, shown only in an active pact (AC-8.3).
  it('active with a partner: links to the partner live view by name, still one key', async () => {
    mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers({ signed_at: 'x' }, { signed_at: 'x' }) })]);
    await render(<TodayScreen />, { wrapper });
    const link = await screen.findByTestId('today-live-link');
    expect(link.props.accessibilityRole).toBe('link');
    expect(link.props.accessibilityLabel).toBe(da.live.link.replace('{{name}}', 'user-synthetic-b'));
    expect(screen.getAllByRole('button').map((b) => b.props.accessibilityLabel)).toEqual([da.today.plan]);
    await userEvent.setup().press(link);
    expect(mockRouter.push).toHaveBeenCalledWith('/partner');
  });

  it('pending with a partner: no live link', async () => {
    mockedList.mockResolvedValue([pact({ members: twoMembers() })]);
    await render(<TodayScreen />, { wrapper });
    await screen.findByTestId('today-chat-link');
    expect(screen.queryByTestId('today-live-link')).toBeNull();
  });

  it('pending and alone: no chat link', async () => {
    mockedList.mockResolvedValue([pact()]);
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.pactTerms.waitingJoin)).toBeTruthy());
    expect(screen.queryByTestId('today-chat-link')).toBeNull();
  });

  it.each([
    ['paused', da.today.paused],
    ['completed', da.today.completed],
  ])('%s: says so, shows both people, no band and no key owed', async (status, line) => {
    mockedList.mockResolvedValue([pact({ status, members: twoMembers({ signed_at: 'x' }, { signed_at: 'x' }) })]);
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(line)).toBeTruthy());
    expect(screen.getByTestId('cast')).toBeTruthy();
    expect(screen.queryByTestId('pact-band-block')).toBeNull();
    expect(screen.queryByTestId('streak-chip')).toBeNull();
    expect(screen.queryByText(da.pactTerms.waitingJoin)).toBeNull();
    expect(screen.queryAllByRole('button')).toHaveLength(0);
  });

  it('profile unread, two members pending: never the invite key, says so with Retry', async () => {
    const loadMe = jest.fn(async () => ({ ok: true }) as const);
    useSession.setState({ me: null, loadMe });
    mockedList.mockResolvedValue([pact({ members: twoMembers() })]);
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('today-me-unknown')).toBeTruthy());
    expect(screen.getByText(da.pactTerms.meUnknown)).toBeTruthy();
    expect(screen.queryByText(da.pactTerms.waitingJoin)).toBeNull();
    expect(screen.queryByText(da.today.share)).toBeNull();
    expect(screen.queryByText(da.today.sign)).toBeNull();
    const buttons = screen.getAllByRole('button');
    expect(buttons.map((b) => b.props.accessibilityLabel)).toEqual([da.retry]);
    await userEvent.setup().press(buttons[0]);
    expect(loadMe).toHaveBeenCalledTimes(1);
  });

  it('profile unread and alone: still waiting for the partner with Share invite', async () => {
    useSession.setState({ me: null });
    mockedList.mockResolvedValue([pact({ members: twoMembers({}, { left_at: '2026-12-03T10:00:00Z' }) })]);
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.pactTerms.waitingJoin)).toBeTruthy());
    expect(screen.queryByTestId('today-me-unknown')).toBeNull();
    expect(screen.getAllByRole('button').map((b) => b.props.accessibilityLabel)).toEqual([da.today.share]);
  });

  it('a missing name shows its words, never a blank', async () => {
    useSession.setState({ me: me({ display_name: null }) });
    mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers({}, { display_name: null }) })]);
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('cast')).toBeTruthy());
    expect(screen.getByText(da.cast.you)).toBeTruthy();
    expect(screen.getByText(da.today.partner)).toBeTruthy();
  });

  it('an error with nothing cached says so, and Retry reads again', async () => {
    mockedList.mockRejectedValueOnce(new ApiError('network', 'offline'));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.today.loadError)).toBeTruthy());
    expect(screen.queryByTestId('today-none')).toBeNull();
    mockedList.mockResolvedValue([]);
    await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    await waitFor(() => expect(screen.getByTestId('today-none')).toBeTruthy());
  });

  it('stale: a failed refresh keeps the cached pact with the last-updated time', async () => {
    mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers() })]);
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('cast')).toBeTruthy());
    mockedList.mockRejectedValue(new ApiError('network', 'offline'));
    await act(async () => {
      await client.refetchQueries({ queryKey: ['pacts'] });
    });
    await waitFor(() => expect(screen.getByText(da.today.refreshError)).toBeTruthy());
    expect(screen.getByTestId('cast')).toBeTruthy();
    expect(screen.getByText(/^Sidst opdateret /)).toBeTruthy();
  });

  it('on iOS, speaks the refreshed line once after a Retry brings the pact back, and nothing on mount (wp8-a11y-pass-2)', async () => {
    const os = jest.replaceProperty(Platform, 'OS', 'ios');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear(); // jest-expo's AccessibilityInfo mock keeps calls from earlier tests
    mockedList.mockRejectedValueOnce(new ApiError('network', 'offline'));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.today.loadError)).toBeTruthy());
    // The error line announces itself when it mounts (ErrorText); the refreshed line is not said yet.
    expect(announce).not.toHaveBeenCalledWith(da.a11y.refreshed);
    mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers() })]);
    await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    await waitFor(() => expect(screen.getByTestId('cast')).toBeTruthy());
    await waitFor(() => expect(announce.mock.calls.filter(([m]) => m === da.a11y.refreshed)).toHaveLength(1));
    announce.mockRestore();
    os.restore();
  });

  it('on iOS, a background refetch that fails and recovers says no refreshed line (wp8-a11y-pass-2)', async () => {
    const os = jest.replaceProperty(Platform, 'OS', 'ios');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear();
    mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers() })]);
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('cast')).toBeTruthy());
    mockedList.mockRejectedValueOnce(new ApiError('network', 'offline'));
    await act(async () => {
      await client.refetchQueries({ queryKey: ['pacts'] });
    });
    await waitFor(() => expect(screen.getByTestId('today-stale')).toBeTruthy());
    await act(async () => {
      await client.refetchQueries({ queryKey: ['pacts'] });
    });
    await waitFor(() => expect(screen.queryByTestId('today-stale')).toBeNull());
    expect(announce).not.toHaveBeenCalledWith(da.a11y.refreshed);
    announce.mockRestore();
    os.restore();
  });
});

describe('Today: this week (wp5-manual-checkin-mobile)', () => {
  checkEachTest();
  const active = () => pact({ status: 'active', members: twoMembers({ signed_at: 'x', weekly_target: 3 }, { signed_at: 'x', weekly_target: 3 }) });
  const ended = (id: string, user: string, over: Partial<ReturnType<typeof session>> = {}) =>
    session({
      id,
      user_id: user,
      status: 'submitted',
      check_in_mode: 'manual',
      slot_start_at: '2027-03-23T07:00:00Z',
      started_at: '2027-03-23T07:00:00Z',
      ended_at: '2027-03-23T07:45:00Z',
      ...over,
    });
  const locked = (mine: ReturnType<typeof session>[], theirs: ReturnType<typeof session>[], weekStart = '2027-03-22') =>
    week({
      week_start: weekStart,
      status: 'locked',
      plans: [memberPlan({ planned: true, sessions: mine }), memberPlan({ user_id: USER_B, planned: true, sessions: theirs })],
    });

  beforeEach(() => mockedList.mockResolvedValue([active()]));

  it("my partner's submitted session waits for my verdict, and Verify opens it", async () => {
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([], [ended('their-1', USER_B)]));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('today-verify-their-1')).toBeTruthy());
    expect(mockedPlanning.getWeek).toHaveBeenCalledWith(BASE, bearer, PACT_ID, '2027-03-15');
    await userEvent.setup().press(screen.getByTestId('today-verify-their-1'));
    expect(mockRouter.push).toHaveBeenCalledWith('/verify/their-1');
    // Plan your week stays the one primary key; Verify is secondary and after it.
    expect(screen.getAllByRole('button')[0].props.accessibilityLabel).toBe(da.today.plan);
  });

  it('a session waiting from the week before shows too', async () => {
    mockedNow.mockReturnValue(Date.parse('2027-03-22T09:00:00Z'));
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([], []));
    mockedPlanning.getWeek.mockResolvedValue(locked([], [ended('their-old', USER_B, { ended_at: '2027-03-21T21:30:00Z' })], '2027-03-15'));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('today-verify-their-old')).toBeTruthy());
  });

  // Negative control 1 on Today: my own submitted session is never offered to me for a verdict.
  it('my own submitted session shows its state, and no Verify', async () => {
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([ended('mine-1', USER_A)], []));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verdict-mine-1')).toBeTruthy());
    expect(screen.queryByTestId('today-verify-mine-1')).toBeNull();
    expect(screen.queryByTestId('today-pending')).toBeNull();
    expect(screen.getAllByRole('button').map((b) => b.props.accessibilityLabel)).toEqual([da.today.plan]);
  });

  it.each([
    ['da', da],
    ['en', en],
  ] as const)('shows my progress and my disputed and missed sessions in words (%s)', async (locale, c) => {
    await act(async () => {
      await useLocaleStore.getState().setLocale(locale);
    });
    mockedPlanning.getCurrentWeek.mockResolvedValue(
      locked(
        [
          ended('ok', USER_A, { status: 'verified', verdict_source: 'partner' }),
          ended('d', USER_A, { status: 'disputed', dispute_reason: 'synthetic reason' }),
          ended('m', USER_A, { status: 'missed', missed_reason: 'day_ended' }),
          session({ id: 'p', status: 'planned' }),
        ],
        [],
      ),
    );
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('today-week')).toBeTruthy());
    expect(screen.getByText(c.checkin.progress.replace('{{verified}}', '1').replace('{{target}}', '3'))).toBeTruthy();
    expect(screen.getByTestId('verdict-d')).toBeTruthy();
    expect(screen.getByText(c.checkin.disputeReason.replace('{{reason}}', 'synthetic reason'))).toBeTruthy();
    expect(screen.getByText(c.checkin.missedReason.day_ended)).toBeTruthy();
    // A planned session has no state line on Today.
    expect(screen.queryByTestId('verdict-p')).toBeNull();
  });

  it('a running session says so, with a key to Plan week where it ends', async () => {
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([ended('live-1', USER_A, { status: 'live', ended_at: null })], []));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('today-running')).toBeTruthy());
    await userEvent.setup().press(screen.getByTestId('today-open-plan'));
    expect(mockRouter.push).toHaveBeenCalledWith('/plan');
  });

  // Round-2 review, RT2: past its verdict window a session may still read submitted (no tick ran); Today offers no Verify.
  it('a session whose verdict window has closed is not offered for a verdict', async () => {
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([], [ended('their-late', USER_B, { ended_at: '2027-03-22T08:59:00Z' })]));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('today-week')).toBeTruthy());
    expect(screen.queryByTestId('today-verify-their-late')).toBeNull();
    expect(screen.queryByTestId('today-pending')).toBeNull();
  });

  // Round-2 review, RT1: a session started late on Sunday is still live after midnight, when this week has rolled
  // over and Plan week no longer shows it. Today offers its End, secondary, after Plan your week.
  it('my session still live from the week before can be ended on Today', async () => {
    mockedNow.mockReturnValue(Date.parse('2027-03-22T00:20:00Z'));
    const live = ended('live-sun', USER_A, {
      status: 'live',
      week_start: '2027-03-15',
      scheduled_day: '2027-03-21',
      slot_start_at: '2027-03-21T22:00:00Z',
      started_at: '2027-03-21T22:00:00Z',
      ended_at: null,
    });
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([], []));
    mockedPlanning.getWeek.mockResolvedValue(locked([live], [], '2027-03-15'));
    mockedCheckin.endSession.mockResolvedValue({ ...live, status: 'submitted', ended_at: '2027-03-22T00:20:00Z' });
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('checkin-end-live-sun')).toBeTruthy());
    expect(screen.getByTestId('today-running-before')).toBeTruthy();
    expect(screen.getByTestId('verdict-live-sun')).toBeTruthy();
    expect(screen.getAllByRole('button')[0].props.accessibilityLabel).toBe(da.today.plan);
    await userEvent.setup().press(screen.getByTestId('checkin-end-live-sun'));
    await waitFor(() => expect(mockedCheckin.endSession).toHaveBeenCalledWith(BASE, bearer, 'live-sun'));
  });

  it("my partner's session live from the week before gets no End on Today", async () => {
    mockedNow.mockReturnValue(Date.parse('2027-03-22T00:20:00Z'));
    const theirs = ended('their-live', USER_B, { status: 'live', week_start: '2027-03-15', ended_at: null });
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([], []));
    mockedPlanning.getWeek.mockResolvedValue(locked([], [theirs], '2027-03-15'));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(mockedPlanning.getWeek).toHaveBeenCalled());
    await waitFor(() => expect(screen.getByTestId('today-week')).toBeTruthy());
    expect(screen.queryByTestId('today-running-before')).toBeNull();
    expect(screen.queryByTestId('checkin-end-their-live')).toBeNull();
  });

  it('a failed week read says so with Retry, and the pact stays', async () => {
    mockedPlanning.getCurrentWeek.mockRejectedValue(new ApiError('http', 'x', 500));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('today-week-error')).toBeTruthy());
    expect(screen.getByText(da.checkin.weekError)).toBeTruthy();
    expect(screen.getByTestId('cast')).toBeTruthy();
    expect(screen.getByRole('button', { name: da.today.plan })).toBeTruthy();
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([], []));
    await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    await waitFor(() => expect(screen.getByTestId('today-week')).toBeTruthy());
  });

  it('on iOS, a Retry that brings the week back speaks the refreshed line once (wp8-a11y-pass-2)', async () => {
    const os = jest.replaceProperty(Platform, 'OS', 'ios');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear();
    mockedPlanning.getCurrentWeek.mockRejectedValue(new ApiError('http', 'x', 500));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('today-week-error')).toBeTruthy());
    expect(announce).not.toHaveBeenCalledWith(da.a11y.refreshed);
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([], []));
    await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    await waitFor(() => expect(screen.getByTestId('today-week')).toBeTruthy());
    await waitFor(() => expect(announce.mock.calls.filter(([m]) => m === da.a11y.refreshed)).toHaveLength(1));
    announce.mockRestore();
    os.restore();
  });

  it('offline says the week shows when back', async () => {
    mockedPlanning.getCurrentWeek.mockRejectedValue(new ApiError('network', 'offline'));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.checkin.weekOffline)).toBeTruthy());
  });

  it("the chip shows the server's state and opens the streak (wp6-streak-recap-mobile)", async () => {
    mockedStats.getPactStats.mockResolvedValue(stats.asPactStats(pactStats({ streak_state: 'milestone', streak: 8 })));
    await render(<TodayScreen />, { wrapper });
    expect(await screen.findByTestId('today-streak-milestone')).toBeTruthy();
    expect(mockedStats.getPactStats).toHaveBeenCalledWith(BASE, bearer, PACT_ID);
    await userEvent.setup().press(screen.getByTestId('today-streak-milestone'));
    expect(mockRouter.push).toHaveBeenCalledWith('/streak');
  });

  it.each(['succeeded', 'failed'])('a %s week before links to its recap (wp6-streak-recap-mobile)', async (status) => {
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([], []));
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: '2027-03-15', status }));
    await render(<TodayScreen />, { wrapper });
    await userEvent.setup().press(await screen.findByTestId('recap-link'));
    expect(mockRouter.push).toHaveBeenCalledWith('/recap/2027-03-15');
  });

  it('a week before still open, or outside the pact, has no recap link', async () => {
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([], []));
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: '2027-03-15', status: 'locked' }));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('today-week')).toBeTruthy());
    await waitFor(() => expect(mockedPlanning.getWeek).toHaveBeenCalled());
    expect(screen.queryByTestId('recap-link')).toBeNull();
  });

  it('a week before the pact (404) is no error', async () => {
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([], []));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(mockedPlanning.getWeek).toHaveBeenCalled());
    await waitFor(() => expect(screen.getByTestId('today-week')).toBeTruthy());
    expect(screen.queryByTestId('today-previous-error')).toBeNull();
  });

  it('a failed read of the week before says so with Retry', async () => {
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([], []));
    mockedPlanning.getWeek.mockRejectedValue(new ApiError('http', 'x', 500));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('today-previous-error')).toBeTruthy());
  });

  it('a pending pact reads no week', async () => {
    mockedList.mockResolvedValue([pact({ members: twoMembers() })]);
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.today.sign)).toBeTruthy());
    expect(mockedPlanning.getCurrentWeek).not.toHaveBeenCalled();
    expect(screen.queryByTestId('today-week')).toBeNull();
  });

  it('with my profile unread no week is read and nothing is offered for a verdict', async () => {
    useSession.setState({ me: null });
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([], [ended('their-1', USER_B)]));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('cast')).toBeTruthy());
    expect(mockedPlanning.getCurrentWeek).not.toHaveBeenCalled();
    expect(screen.queryByTestId('today-verify-their-1')).toBeNull();
  });
});

describe('Today: rescue (wp5-rescue-mobile)', () => {
  checkEachTest();
  const active = () => pact({ status: 'active', members: twoMembers({ signed_at: 'x', weekly_target: 3 }, { signed_at: 'x', weekly_target: 3 }) });
  const missed = (id: string, user: string) => session({ id, user_id: user, status: 'missed', missed_reason: 'day_ended' });
  const rescueRow = (id: string, user: string, of: string, over: Partial<ReturnType<typeof session>> = {}) =>
    session({ id, user_id: user, status: 'due', label: '', slot_start_at: '2027-03-23T08:00:00Z', rescue_of: of, ...over });
  const locked = (
    mine: ReturnType<typeof session>[],
    theirs: ReturnType<typeof session>[],
    rescues: ReturnType<typeof session>[] = [],
    weekStart = '2027-03-22',
  ) =>
    week({
      week_start: weekStart,
      status: 'locked',
      plans: [memberPlan({ planned: true, sessions: mine }), memberPlan({ user_id: USER_B, planned: true, sessions: theirs })],
      rescues,
    });

  beforeEach(() => mockedList.mockResolvedValue([active()]));

  it.each([
    ['da', da],
    ['en', en],
  ] as const)("my partner's miss is offered to me with a secondary Rescue key that opens it (%s)", async (locale, c) => {
    await act(async () => {
      await useLocaleStore.getState().setLocale(locale);
    });
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([], [missed('their-miss', USER_B)]));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('today-rescue-their-miss')).toBeTruthy());
    expect(screen.getByText(c.rescue.offersTitle)).toBeTruthy();
    await userEvent.setup().press(screen.getByTestId('today-rescue-their-miss'));
    expect(mockRouter.push).toHaveBeenCalledWith('/rescue/their-miss');
    // Plan your week stays the one primary key; Rescue is secondary and after it.
    expect(screen.getAllByRole('button')[0].props.accessibilityLabel).toBe(c.today.plan);
  });

  it('my own miss still reads as missed, and is never offered to me', async () => {
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([missed('my-miss', USER_A)], []));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verdict-my-miss')).toBeTruthy());
    expect(screen.getByText(da.checkin.state.missed, { exact: false })).toBeTruthy();
    expect(screen.queryByTestId('today-rescue-offers')).toBeNull();
    expect(screen.getAllByRole('button').map((b) => b.props.accessibilityLabel)).toEqual([da.today.plan]);
  });

  it('a miss whose rescue is claimed, or whose week has none left, is not offered', async () => {
    const used = rescueRow('rescue-x', USER_A, 'their-other', { status: 'missed' });
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([], [missed('their-miss', USER_B)], [used]));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('today-week')).toBeTruthy());
    expect(screen.queryByTestId('today-rescue-offers')).toBeNull();
  });

  // Rework round 2, F-M1 (negative control): Today reads the week before too; once it has closed, every unrescued miss
  // of it is past its window, and Today offers none of them.
  it.each(['succeeded', 'failed'] as const)("a miss of the week before is not offered once that week reads %s", async (status) => {
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([], []));
    mockedPlanning.getWeek.mockResolvedValue({
      ...locked([], [missed('their-sunday', USER_B)], [], '2027-03-15'),
      status,
      closed_at: '2027-03-22T09:00:00Z',
    });
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(mockedPlanning.getWeek).toHaveBeenCalled());
    await waitFor(() => expect(screen.getByTestId('today-week')).toBeTruthy());
    expect(screen.queryByTestId('today-rescue-offers')).toBeNull();
    expect(screen.queryByTestId('today-rescue-their-sunday')).toBeNull();
  });

  it('a miss of the week before is offered while that week is locked', async () => {
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([], []));
    mockedPlanning.getWeek.mockResolvedValue(locked([], [missed('their-sunday', USER_B)], [], '2027-03-15'));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('today-rescue-their-sunday')).toBeTruthy());
  });

  it('my rescue row offers its Start here as a secondary key', async () => {
    mockedPlanning.getCurrentWeek.mockResolvedValue(
      locked([], [missed('their-miss', USER_B)], [rescueRow('my-rescue', USER_A, 'their-miss')]),
    );
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('today-rescue-row-my-rescue')).toBeTruthy());
    expect(screen.getByText(da.rescue.yourRescue)).toBeTruthy();
    expect(screen.getByTestId('checkin-start-my-rescue')).toBeTruthy();
    expect(screen.queryByTestId('today-rescue-offers')).toBeNull();
    expect(screen.getAllByRole('button')[0].props.accessibilityLabel).toBe(da.today.plan);
  });

  it('my rescue of a Sunday miss lives in the week before, and starts from Today', async () => {
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([], []));
    mockedPlanning.getWeek.mockResolvedValue(
      locked([], [missed('their-sunday', USER_B)], [rescueRow('my-rescue-old', USER_A, 'their-sunday')], '2027-03-15'),
    );
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('checkin-start-my-rescue-old')).toBeTruthy());
  });

  it("my partner's submitted rescue row waits for my verdict, in rescue words", async () => {
    const theirs = rescueRow('their-rescue', USER_B, 'my-miss', {
      status: 'submitted',
      started_at: '2027-03-23T08:00:00Z',
      ended_at: '2027-03-23T08:45:00Z',
    });
    mockedPlanning.getCurrentWeek.mockResolvedValue(locked([missed('my-miss', USER_A)], [], [theirs]));
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('today-verify-their-rescue')).toBeTruthy());
    const lead = da.rescue.pending.replace('{{name}}', 'user-synthetic-b').split('{{time}}')[0];
    expect(screen.getByText(new RegExp(`^${lead}`))).toBeTruthy();
    expect(screen.queryByTestId('today-rescue-row-their-rescue')).toBeNull();
    expect(screen.queryByTestId('checkin-start-their-rescue')).toBeNull();
    await userEvent.setup().press(screen.getByTestId('today-verify-their-rescue'));
    expect(mockRouter.push).toHaveBeenCalledWith('/verify/their-rescue');
  });
});

// Negative control (task, wp8-a11y-pass-2): the helper the describes above run after each test fails on an unlabelled,
// roleless pressable rendered on Today. Its own describe has no checkEachTest, so the throw is the assertion.
describe('accessibility negative control', () => {
  it('an unlabelled pressable on Today fails the helper', async () => {
    mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers({ signed_at: 'x' }, { signed_at: 'x' }) })]);
    await render(
      <>
        <TodayScreen />
        <Pressable onPress={() => {}} testID="unlabelled" />
      </>,
      { wrapper },
    );
    await waitFor(() => expect(screen.getByTestId('today-week')).toBeTruthy());
    expect(() => expectAccessibleControls()).toThrow(/testID=unlabelled .*no accessibilityLabel; no role/);
  });
});
