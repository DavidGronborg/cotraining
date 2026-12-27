// Today (screen 5). The AC-8.5 negative control lives here: a signed-in user with no pact sees only the
// invite path, nothing of a pact. It fails if Today renders the cast, the band, the streak chip or a terms key
// for no pact (Step 7.2 checks that it does), and since W7 if it shows the Plan your week key without an active pact.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { ApiError } from '../../lib/api/http';
import { listPacts } from '../../lib/api/pact';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { me, opaque, pact, twoMembers } from '../../lib/testing/fixtures';
import TodayScreen from './TodayScreen';

const mockRouter = { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: jest.fn(() => false) };
jest.mock('expo-router', () => ({ useRouter: () => mockRouter }));
jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/pact', () => ({ ...jest.requireActual('../../lib/api/pact'), listPacts: jest.fn() }));

const mockedList = listPacts as jest.MockedFunction<typeof listPacts>;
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
  client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: Infinity } } });
  useSession.setState({ status: 'signed-in', me: me(), authed: async (call) => call(opaque('access')) });
});

afterEach(async () => {
  client.clear();
  useSession.setState({ status: 'loading', me: null, authed: realAuthed, loadMe: realLoadMe });
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('Today with no pact (AC-8.5)', () => {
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
  it('shows a skeleton of both people and the band while loading', async () => {
    mockedList.mockReturnValue(new Promise(() => {}));
    await render(<TodayScreen />, { wrapper });
    expect(screen.getByLabelText(da.loading)).toBeTruthy();
    expect(screen.queryByTestId('today-none')).toBeNull();
  });

  it('active: both people, the band, and Plan your week as the one key', async () => {
    mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers({ signed_at: 'x' }, { signed_at: 'x' }) })]);
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('cast')).toBeTruthy());
    expect(screen.getByText('user-synthetic-a')).toBeTruthy();
    expect(screen.getByText('user-synthetic-b')).toBeTruthy();
    expect(screen.getByTestId('pact-band-block')).toBeTruthy();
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

  it.each([
    ['paused', da.today.paused],
    ['completed', da.today.completed],
  ])('%s: says so, shows both people, no band and no key owed', async (status, line) => {
    mockedList.mockResolvedValue([pact({ status, members: twoMembers({ signed_at: 'x' }, { signed_at: 'x' }) })]);
    await render(<TodayScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(line)).toBeTruthy());
    expect(screen.getByTestId('cast')).toBeTruthy();
    expect(screen.queryByTestId('pact-band-block')).toBeNull();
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
});
