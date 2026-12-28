// Today's streak chip: the server's state on the chip for every member of STREAK_STATES, a link to /streak with a
// 44 pt target, a still block while loading, and an error with Retry. Since wp8-a11y-pass-2 the helper checks each test's
// end state, the link's name and the chip's description are asserted per state (the task's negative control 2: a chip
// without its description fails here), and a Retry that brings the stats back is spoken once on iOS.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen, userEvent, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { AccessibilityInfo, Platform, StyleSheet } from 'react-native';

import { MIN_TARGET } from '../../components/metrics';
import { STREAK_STATES } from '../../components/PactBand';
import { ApiError } from '../../lib/api/http';
import * as planning from '../../lib/api/planning';
import * as stats from '../../lib/api/stats';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { checkEachTest } from '../../lib/testing/a11y';
import { opaque, pact, pactStats, twoMembers, week } from '../../lib/testing/fixtures';
import { nowMs } from '../plan/clock';
import { TodayStreak } from './TodayStreak';

const mockRouter = { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: jest.fn(() => false) };
jest.mock('expo-router', () => ({ useRouter: () => mockRouter }));
jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/planning', () => ({
  ...jest.requireActual('../../lib/api/planning'),
  getCurrentWeek: jest.fn(),
  getWeek: jest.fn(),
}));
jest.mock('../../lib/api/stats', () => ({ ...jest.requireActual('../../lib/api/stats'), getPactStats: jest.fn() }));
jest.mock('../plan/clock', () => ({ nowMs: jest.fn() }));

const mockedPlanning = planning as jest.Mocked<typeof planning>;
const mockedStats = stats as jest.Mocked<typeof stats>;
const mockedNow = nowMs as jest.MockedFunction<typeof nowMs>;
const realAuthed = useSession.getState().authed;
const active = pact({ status: 'active', members: twoMembers() });
let client: QueryClient;

function wrapper({ children }: { children: ReactNode }) {
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}

beforeEach(() => {
  jest.clearAllMocks();
  client = new QueryClient({ defaultOptions: { queries: { retry: false, retryDelay: 0, gcTime: Infinity } } });
  useSession.setState({ status: 'signed-in', authed: async (call) => call(opaque('access')) });
  mockedNow.mockReturnValue(Date.parse('2027-03-28T17:00:00Z'));
  mockedPlanning.getCurrentWeek.mockResolvedValue(week({ week_start: '2027-03-22', status: 'locked' }));
  mockedPlanning.getWeek.mockRejectedValue(new ApiError('not-found', 'before the pact', 404));
});

afterEach(() => {
  client.clear();
  useSession.setState({ status: 'loading', authed: realAuthed });
});

describe("Today's streak chip", () => {
  checkEachTest({ header: false });

  // At 17:00Z on 28 March the week of 22 March has five hours left (StreakScreen.test.tsx), so at risk says 5.
  it.each(STREAK_STATES)('names the %s link with every word the chip shows, and the chip carries them too', async (state) => {
    mockedStats.getPactStats.mockImplementation(async () => stats.asPactStats(pactStats({ streak_state: state, streak: 4 })));
    await render(<TodayStreak pact={active} />, { wrapper });
    const words = [da.pact.state[state], '4 uger', ...(state === 'at_risk' ? ['5 timer tilbage'] : [])].join(', ');
    const open = da.streak.open.replace('{{state}}', da.pact.state[state]).replace('{{weeks}}', '4 uger');
    const name = state === 'at_risk' ? `${open}, 5 timer tilbage` : open;
    await waitFor(() => expect(screen.getByRole('link', { name })).toBeTruthy());
    const chip = screen.getByTestId('streak-chip');
    expect(chip.props.accessible).toBe(true);
    expect(chip.props.accessibilityRole).toBe('text');
    expect(chip.props.accessibilityLabel).toBe(words);
  });

  it('on iOS, a Retry that brings the stats back speaks the refreshed line once, and nothing on mount', async () => {
    const os = jest.replaceProperty(Platform, 'OS', 'ios');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear(); // jest-expo's AccessibilityInfo mock keeps calls from earlier tests
    mockedStats.getPactStats.mockResolvedValue(stats.asPactStats(pactStats({ streak_state: 'lost', streak: 0 })));
    mockedStats.getPactStats.mockRejectedValueOnce(new ApiError('shape', 'x'));
    await render(<TodayStreak pact={active} />, { wrapper });
    expect(await screen.findByTestId('today-streak-error')).toBeTruthy();
    expect(announce).not.toHaveBeenCalledWith(da.a11y.refreshed);
    await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    expect(await screen.findByTestId('today-streak-lost')).toBeTruthy();
    await waitFor(() => expect(announce.mock.calls.filter(([m]) => m === da.a11y.refreshed)).toHaveLength(1));
    announce.mockRestore();
    os.restore();
  });

  it.each(STREAK_STATES)('shows the server state %s on the chip', async (state) => {
    mockedStats.getPactStats.mockImplementation(async () => stats.asPactStats(pactStats({ streak_state: state, streak: 4 })));
    await render(<TodayStreak pact={active} />, { wrapper });
    expect(await screen.findByTestId(`today-streak-${state}`)).toBeTruthy();
    expect(screen.getByTestId('streak-chip')).toBeTruthy();
    expect(screen.getByTestId(`streak-visual-${state}`)).toBeTruthy();
    expect(screen.getByText(da.pact.state[state])).toBeTruthy();
  });

  it('links to the streak screen with a 44 pt target', async () => {
    mockedStats.getPactStats.mockResolvedValue(stats.asPactStats(pactStats({ streak: 3 })));
    await render(<TodayStreak pact={active} />, { wrapper });
    const link = await screen.findByRole('link');
    expect(link.props.accessibilityLabel).toBe('Åbn båndet: Båndet holder, 3 uger');
    expect(StyleSheet.flatten(link.props.style).minHeight).toBeGreaterThanOrEqual(MIN_TARGET);
    await userEvent.setup().press(link);
    expect(mockRouter.push).toHaveBeenCalledWith('/streak');
  });

  it('reads building with no weeks before the first streak week', async () => {
    mockedStats.getPactStats.mockResolvedValue(stats.asPactStats(pactStats({ streak: 0 })));
    await render(<TodayStreak pact={active} />, { wrapper });
    expect(await screen.findByTestId('today-streak-building')).toBeTruthy();
    expect(screen.getByText('0 uger')).toBeTruthy();
  });

  it('stands in a still block while loading', async () => {
    mockedStats.getPactStats.mockReturnValue(new Promise(() => {}));
    await render(<TodayStreak pact={active} />, { wrapper });
    expect(screen.getByTestId('today-streak-loading')).toBeTruthy();
    expect(screen.getByLabelText(da.loading)).toBeTruthy();
  });

  it('says an error with Retry, and Retry reads again', async () => {
    mockedStats.getPactStats.mockResolvedValue(stats.asPactStats(pactStats({ streak_state: 'lost', streak: 0 })));
    mockedStats.getPactStats.mockRejectedValueOnce(new ApiError('shape', 'x'));
    await render(<TodayStreak pact={active} />, { wrapper });
    expect(await screen.findByTestId('today-streak-error')).toBeTruthy();
    expect(screen.getByText(da.streak.loadError)).toBeTruthy();
    await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    expect(await screen.findByTestId('today-streak-lost')).toBeTruthy();
  });
});
