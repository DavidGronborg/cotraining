// Screen 18, the streak. Negative control 1 lives here: every member of STREAK_STATES the server returns has its own
// screen state (iterated, so a state with no branch fails), and a state the app does not draw (a synthetic 'frozen')
// is refused by the shape guard and shown as the error with Retry, never as a band. Since wp8-a11y-pass-2 the helper
// checks each test's end state, the band's spoken description is asserted per state (the task's negative control 2:
// a band without its description fails here), and a Retry that brings the stats back is spoken once on iOS.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { AccessibilityInfo, Platform } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { STREAK_STATES } from '../../components/PactBand';
import { ApiError } from '../../lib/api/http';
import { listPacts } from '../../lib/api/pact';
import * as planning from '../../lib/api/planning';
import * as stats from '../../lib/api/stats';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { checkEachTest } from '../../lib/testing/a11y';
import { me, opaque, PACT_ID, pact, pactStats, twoMembers, week } from '../../lib/testing/fixtures';
import { nowMs } from '../plan/clock';
import StreakScreen from './StreakScreen';

jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/pact', () => ({ ...jest.requireActual('../../lib/api/pact'), listPacts: jest.fn() }));
jest.mock('../../lib/api/planning', () => ({
  ...jest.requireActual('../../lib/api/planning'),
  getCurrentWeek: jest.fn(),
  getWeek: jest.fn(),
}));
// Only the network call is mocked: each answer runs through the real shape guard (asPactStats), as the call does.
jest.mock('../../lib/api/stats', () => {
  const actual = jest.requireActual('../../lib/api/stats');
  return { ...actual, getPactStats: jest.fn() };
});
jest.mock('../plan/clock', () => ({ nowMs: jest.fn() }));

const mockedList = listPacts as jest.MockedFunction<typeof listPacts>;
const mockedPlanning = planning as jest.Mocked<typeof planning>;
const mockedStats = stats as jest.Mocked<typeof stats>;
const mockedNow = nowMs as jest.MockedFunction<typeof nowMs>;
// Five hours before the week of 2027-03-22 ends (local midnight on 29 March, 22:00Z in CEST).
const NOW = Date.parse('2027-03-28T17:00:00Z');
const bearer = opaque('access');
const realAuthed = useSession.getState().authed;
let client: QueryClient;

const metrics = { frame: { x: 0, y: 0, width: 390, height: 844 }, insets: { top: 47, left: 0, right: 0, bottom: 34 } };
function wrapper({ children }: { children: ReactNode }) {
  return (
    <SafeAreaProvider initialMetrics={metrics}>
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    </SafeAreaProvider>
  );
}

/** The stats as the real call would answer them: through the shape guard. */
function answer(o: Parameters<typeof pactStats>[0]) {
  mockedStats.getPactStats.mockImplementation(async () => stats.asPactStats(pactStats(o)));
}

beforeEach(() => {
  jest.clearAllMocks();
  client = new QueryClient({ defaultOptions: { queries: { retry: false, retryDelay: 0, gcTime: Infinity } } });
  useSession.setState({ status: 'signed-in', me: me(), authed: async (call) => call(bearer) });
  mockedNow.mockReturnValue(NOW);
  mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers() })]);
  mockedPlanning.getCurrentWeek.mockResolvedValue(week({ week_start: '2027-03-22', status: 'locked' }));
  mockedPlanning.getWeek.mockRejectedValue(new ApiError('not-found', 'before the pact', 404));
});

afterEach(async () => {
  client.clear();
  useSession.setState({ status: 'loading', me: null, authed: realAuthed });
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('the streak screen (negative control 1)', () => {
  checkEachTest();

  it.each(STREAK_STATES)('reads the %s band as one element with its words', async (state) => {
    answer({ streak_state: state, streak: 4 });
    await render(<StreakScreen />, { wrapper });
    const words = [da.pact.state[state], '4 uger', ...(state === 'at_risk' ? ['5 timer tilbage'] : [])].join(', ');
    await waitFor(() => expect(screen.getByTestId('pact-band-block').props.accessibilityLabel).toBe(words));
    const band = screen.getByTestId('pact-band-block');
    expect(band.props.accessible).toBe(true);
    expect(band.props.accessibilityRole).toBe('text');
  });

  it('on iOS, a Retry that brings the stats back speaks the refreshed line once, and nothing on mount', async () => {
    const os = jest.replaceProperty(Platform, 'OS', 'ios');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear(); // jest-expo's AccessibilityInfo mock keeps calls from earlier tests
    answer({ streak_state: 'rescued', streak: 3 });
    mockedStats.getPactStats.mockRejectedValueOnce(new ApiError('shape', 'x'));
    await render(<StreakScreen />, { wrapper });
    const retry = await screen.findByRole('button', { name: da.retry });
    expect(announce).not.toHaveBeenCalledWith(da.a11y.refreshed);
    await userEvent.setup().press(retry);
    expect(await screen.findByTestId('streak-rescued')).toBeTruthy();
    await waitFor(() => expect(announce.mock.calls.filter(([m]) => m === da.a11y.refreshed)).toHaveLength(1));
    announce.mockRestore();
    os.restore();
  });

  it.each(STREAK_STATES)('draws the server state %s as its own screen state, with its words', async (state) => {
    answer({ streak_state: state, streak: 4 });
    await render(<StreakScreen />, { wrapper });
    expect(await screen.findByTestId(`streak-${state}`)).toBeTruthy();
    expect(screen.getByText(da.pact.state[state])).toBeTruthy();
    expect(screen.getByTestId(`streak-visual-${state}`)).toBeTruthy();
    for (const other of STREAK_STATES) if (other !== state) expect(screen.queryByTestId(`streak-${other}`)).toBeNull();
    expect(mockedStats.getPactStats).toHaveBeenCalledWith('http://api.synthetic.test', bearer, PACT_ID);
  });

  it('at risk says the hours left, bounded by the week end', async () => {
    answer({ streak_state: 'at_risk', streak: 4 });
    await render(<StreakScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText('5 timer tilbage')).toBeTruthy());
  });

  it('reads no week unless the streak is at risk', async () => {
    answer({ streak_state: 'building', streak: 2 });
    await render(<StreakScreen />, { wrapper });
    await screen.findByTestId('streak-building');
    expect(mockedPlanning.getCurrentWeek).not.toHaveBeenCalled();
  });

  it('refuses a state it does not draw: the error with Retry, and no band', async () => {
    mockedStats.getPactStats.mockImplementation(async () => stats.asPactStats(pactStats({ streak_state: 'frozen' })));
    await render(<StreakScreen />, { wrapper });
    expect(await screen.findByTestId('streak-error')).toBeTruthy();
    expect(screen.getByText(da.streak.loadError)).toBeTruthy();
    expect(screen.queryByTestId('pact-band-block')).toBeNull();
    for (const s of STREAK_STATES) expect(screen.queryByTestId(`streak-${s}`)).toBeNull();
  });

  it('says the empty line before the first streak week', async () => {
    answer({ streak_state: 'building', streak: 0 });
    await render(<StreakScreen />, { wrapper });
    expect(await screen.findByTestId('streak-empty')).toBeTruthy();
    expect(screen.getByText(da.streak.empty)).toBeTruthy();
    expect(screen.queryByTestId('pact-band-block')).toBeNull();
  });

  it('shows a skeleton while the stats load', async () => {
    mockedStats.getPactStats.mockReturnValue(new Promise(() => {}));
    await render(<StreakScreen />, { wrapper });
    expect(await screen.findByTestId('streak-loading')).toBeTruthy();
    expect(screen.getByLabelText(da.loading)).toBeTruthy();
  });

  it('says it is offline on a network error', async () => {
    mockedStats.getPactStats.mockRejectedValue(new ApiError('network', 'offline'));
    await render(<StreakScreen />, { wrapper });
    expect(await screen.findByTestId('streak-offline')).toBeTruthy();
    expect(screen.getByText(da.streak.offline)).toBeTruthy();
  });

  it('Retry reads the stats again', async () => {
    answer({ streak_state: 'rescued', streak: 3 });
    // A shape refusal is not retried by the query, so the error shows at once.
    mockedStats.getPactStats.mockRejectedValueOnce(new ApiError('shape', 'x'));
    await render(<StreakScreen />, { wrapper });
    await userEvent.setup().press(await screen.findByRole('button', { name: da.retry }));
    expect(await screen.findByTestId('streak-rescued')).toBeTruthy();
    expect(mockedStats.getPactStats).toHaveBeenCalledTimes(2);
  });
});
