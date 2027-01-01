// Screen 15, the partner live view, on synthetic data and a fake socket, no network (W16b, wp4-mobile-live-client).
// The real useLive runs with the fake socket factory (wrapped by a jest module mock, since the screen takes no deps),
// so a session frame reaching the socket makes the screen read the week again and show the partner training. States:
// loading, error with Retry, idle with and without a next slot, live with its start time and no snap drawn, the
// reconnecting line, alone, and a pact that is not active (no week read, no socket). Rework round 2: the week's
// skeleton is told apart from the pact's, and a channel that ended for good says so and resumes.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { ApiError } from '../../lib/api/http';
import { listPacts } from '../../lib/api/pact';
import * as planning from '../../lib/api/planning';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { checkEachTest } from '../../lib/testing/a11y';
import { me, memberPlan, opaque, PACT_ID, pact, session, twoMembers, USER_A, USER_B, week } from '../../lib/testing/fixtures';
import { nowMs } from '../plan/clock';
import { slotText } from '../plan/week';
import { fakeFactory } from './fake-socket';
import PartnerLiveScreen from './PartnerLiveScreen';
import type { Live } from './useLive';

const mockRouter = { back: jest.fn(), replace: jest.fn(), push: jest.fn(), canGoBack: () => true };
jest.mock('expo-router', () => ({ useRouter: () => mockRouter }));
jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/pact', () => ({ ...jest.requireActual('../../lib/api/pact'), listPacts: jest.fn() }));
jest.mock('../../lib/api/planning', () => ({ ...jest.requireActual('../../lib/api/planning'), getCurrentWeek: jest.fn() }));
jest.mock('../plan/clock', () => ({ nowMs: jest.fn() }));

const mockSockets: { current: ReturnType<typeof fakeFactory> } = { current: fakeFactory() };
const mockOverride: { current: Live | null } = { current: null };
const mockPactIds: (string | undefined)[] = [];
// Stable, like the runtime defaults: a new function per render would be a new dependency and reconnect every render.
const mockRandom = () => 0.5;
jest.mock('./useLive', () => {
  const actual = jest.requireActual('./useLive');
  return {
    ...actual,
    useLive: (pactId: string | undefined) => {
      mockPactIds.push(pactId);
      const live = actual.useLive(pactId, { socket: mockSockets.current.factory, random: mockRandom });
      return mockOverride.current ?? live;
    },
  };
});

const mockedList = listPacts as jest.MockedFunction<typeof listPacts>;
const mockedWeek = planning.getCurrentWeek as jest.MockedFunction<typeof planning.getCurrentWeek>;
const mockedNow = nowMs as jest.MockedFunction<typeof nowMs>;
const NOW = Date.parse('2027-03-23T12:00:00Z');
const NEXT = '2027-03-24T17:00:00Z';
const STARTED = '2027-03-23T11:40:00Z';
const PARTNER_SESSION = '00000000-0000-7000-8000-0000000000c2';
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

function partnerWeek(status: string, extra: Partial<Parameters<typeof session>[0]> = {}) {
  return week({
    status: 'locked',
    plans: [
      memberPlan({ user_id: USER_A }),
      memberPlan({ user_id: USER_B, sessions: [session({ id: PARTNER_SESSION, user_id: USER_B, status, slot_start_at: NEXT, ...extra })] }),
    ],
  });
}

const name = 'user-synthetic-b';
const say = (text: string, values: Record<string, string>) => Object.entries(values).reduce((s, [k, v]) => s.replace(`{{${k}}}`, v), text);

async function flush(): Promise<void> {
  await act(async () => {
    for (let i = 0; i < 5; i += 1) await Promise.resolve();
  });
}

beforeEach(() => {
  jest.clearAllMocks();
  mockSockets.current = fakeFactory();
  mockOverride.current = null;
  mockPactIds.length = 0;
  client = new QueryClient({ defaultOptions: { queries: { retry: false, retryDelay: 0, gcTime: Infinity } } });
  useSession.setState({ status: 'signed-in', me: me(), authed: async (call) => call(bearer) });
  mockedNow.mockReturnValue(NOW);
  mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers() })]);
  mockedWeek.mockResolvedValue(partnerWeek('planned'));
});

afterEach(() => {
  client.clear();
  useSession.setState({ status: 'loading', me: null, authed: realAuthed });
});

describe('PartnerLiveScreen (screen 15)', () => {
  checkEachTest();

  it('shows a skeleton while the pact loads', async () => {
    mockedList.mockImplementation(() => new Promise(() => {}));
    await render(<PartnerLiveScreen />, { wrapper });
    expect(await screen.findByTestId('partner-loading-pact')).toBeTruthy();
    expect(screen.queryByTestId('partner-loading')).toBeNull();
    expect(mockedWeek).not.toHaveBeenCalled();
  });

  it('shows a skeleton while the week loads, once the pact has answered', async () => {
    mockedWeek.mockImplementation(() => new Promise(() => {}));
    await render(<PartnerLiveScreen />, { wrapper });
    expect(await screen.findByTestId('partner-loading')).toBeTruthy();
    expect(mockedWeek).toHaveBeenCalled();
    expect(screen.queryByTestId('partner-loading-pact')).toBeNull();
    expect(screen.getByRole('header', { name: da.live.title })).toBeTruthy();
  });

  it("says it could not load the partner's session, and Retry reads again", async () => {
    mockedWeek.mockRejectedValueOnce(new ApiError('network', 'offline'));
    await render(<PartnerLiveScreen />, { wrapper });
    expect(await screen.findByText(say(da.live.error, { name }))).toBeTruthy();
    await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    expect(await screen.findByTestId('partner-idle')).toBeTruthy();
    expect(mockedWeek).toHaveBeenCalledTimes(2);
  });

  it('idle: the partner is not training, with the next slot', async () => {
    await render(<PartnerLiveScreen />, { wrapper });
    const idle = await screen.findByTestId('partner-idle');
    const next = say(da.live.next, { slot: slotText(NEXT, 'Europe/Copenhagen', 'da') });
    expect(screen.getByText(say(da.live.idle, { name }))).toBeTruthy();
    expect(screen.getByText(next)).toBeTruthy();
    expect(idle.props.accessibilityLabel).toBe(`${say(da.live.idle, { name })}. ${next}`);
  });

  it('idle with no next slot says only that', async () => {
    mockedWeek.mockResolvedValue(partnerWeek('submitted'));
    await render(<PartnerLiveScreen />, { wrapper });
    await screen.findByTestId('partner-idle');
    expect(screen.getByText(say(da.live.idle, { name }))).toBeTruthy();
    expect(screen.queryByText(/^Næste: /)).toBeNull();
  });

  it('live: the partner is training, since when, and no snap is drawn', async () => {
    mockedWeek.mockResolvedValue(partnerWeek('live', { started_at: STARTED }));
    await render(<PartnerLiveScreen />, { wrapper });
    const live = await screen.findByTestId('partner-live');
    const time = new Date(STARTED).toLocaleTimeString('da', { hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Copenhagen' });
    expect(screen.getByText(say(da.live.training, { name }))).toBeTruthy();
    expect(screen.getByText(say(da.live.started, { time }))).toBeTruthy();
    expect(live.props.accessibilityLabel).toBe(`${say(da.live.training, { name })}. ${say(da.live.started, { time })}`);
    expect(screen.queryByTestId(/snap/)).toBeNull();
    // PartnerSnaps draws nothing for the seam's empty list; source-guard.test.ts forbids an image in features/live.
  });

  it('follows the pact on the socket, and a session frame shows the partner training', async () => {
    await render(<PartnerLiveScreen />, { wrapper });
    await screen.findByTestId('partner-idle');
    expect(mockPactIds).toContain(PACT_ID);
    const socket = mockSockets.current.last();
    await act(async () => socket.serverOpen());
    await flush();
    await act(async () => socket.serverSend({ type: 'ready' }));
    expect(socket.frames()).toEqual([{ type: 'auth', token: bearer }, { type: 'subscribe', pact_id: PACT_ID }]);
    mockedWeek.mockResolvedValue(partnerWeek('live', { started_at: STARTED }));
    await act(async () => socket.serverSend({ type: 'session.state', session_id: PARTNER_SESSION, pact_id: PACT_ID, status: 'live' }));
    expect(await screen.findByTestId('partner-live')).toBeTruthy();
    expect(mockedWeek).toHaveBeenCalledTimes(2);
  });

  it('shows the reconnecting line only when the hook says so', async () => {
    const { rerender } = await render(<PartnerLiveScreen />, { wrapper });
    await screen.findByTestId('partner-idle');
    expect(screen.queryByTestId('partner-reconnecting')).toBeNull();
    mockOverride.current = { status: 'reconnecting', reconnecting: true, stopped: false, resume: () => {} };
    await rerender(<PartnerLiveScreen />);
    expect(await screen.findByText(da.live.reconnecting)).toBeTruthy();
    expect(screen.getByTestId('partner-idle')).toBeTruthy();
  });

  it('a channel that ended for good says so, reads the week again, and Resume opens a new socket', async () => {
    await render(<PartnerLiveScreen />, { wrapper });
    await screen.findByTestId('partner-idle');
    const socket = mockSockets.current.last();
    await act(async () => socket.serverOpen());
    await flush();
    await act(async () => socket.serverSend({ type: 'ready' }));
    expect(screen.queryByTestId('partner-stopped')).toBeNull();
    await act(async () => socket.serverClose(4409));
    expect(await screen.findByText(da.live.stopped)).toBeTruthy();
    expect(screen.getByTestId('partner-idle')).toBeTruthy();
    await flush();
    expect(mockedWeek).toHaveBeenCalledTimes(2);
    await userEvent.setup().press(screen.getByRole('button', { name: da.live.resume }));
    expect(mockSockets.current.sockets).toHaveLength(2);
    expect(screen.queryByTestId('partner-stopped')).toBeNull();
  });

  it('alone in the pact: says so, reads no week and opens no socket', async () => {
    mockedList.mockResolvedValue([pact({ status: 'active' })]);
    await render(<PartnerLiveScreen />, { wrapper });
    expect(await screen.findByText(da.live.alone)).toBeTruthy();
    expect(mockedWeek).not.toHaveBeenCalled();
    expect(mockSockets.current.sockets).toHaveLength(0);
    expect(mockPactIds.every((id) => id === undefined)).toBe(true);
  });

  it.each(['pending', 'paused', 'completed'])('a %s pact: the partner is not training, no week read, no socket', async (status) => {
    mockedList.mockResolvedValue([pact({ status, members: twoMembers() })]);
    await render(<PartnerLiveScreen />, { wrapper });
    expect(await screen.findByText(say(da.live.idle, { name }))).toBeTruthy();
    expect(mockedWeek).not.toHaveBeenCalled();
    expect(mockSockets.current.sockets).toHaveLength(0);
  });

  it('closes the socket when the screen goes away', async () => {
    const { unmount } = await render(<PartnerLiveScreen />, { wrapper });
    await screen.findByTestId('partner-idle');
    const socket = mockSockets.current.last();
    await act(async () => unmount());
    expect(socket.closedWith).toBe(1000);
  });

  it('the back control goes back', async () => {
    await render(<PartnerLiveScreen />, { wrapper });
    await screen.findByTestId('partner-idle');
    await userEvent.setup().press(screen.getByRole('button', { name: da.nav.back }));
    expect(mockRouter.back).toHaveBeenCalled();
  });
});
