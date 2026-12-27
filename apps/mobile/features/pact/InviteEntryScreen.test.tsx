import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { Share } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { checkEachTest } from '../../lib/testing/a11y';
import { ApiError } from '../../lib/api/http';
import * as api from '../../lib/api/pact';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { me, opaque, pact, twoMembers, USER_B } from '../../lib/testing/fixtures';
import InviteEntryScreen from './InviteEntryScreen';

const mockRouter = { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: jest.fn(() => true) };
jest.mock('expo-router', () => ({ useRouter: () => mockRouter }));
jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/pact', () => ({
  ...jest.requireActual('../../lib/api/pact'),
  listPacts: jest.fn(),
  createPact: jest.fn(),
  issueInvite: jest.fn(),
}));

const mocked = api as jest.Mocked<typeof api>;
const realAuthed = useSession.getState().authed;
const code = opaque('invite');
let client: QueryClient;

const metrics = { frame: { x: 0, y: 0, width: 390, height: 844 }, insets: { top: 47, left: 0, right: 0, bottom: 34 } };
function wrapper({ children }: { children: ReactNode }) {
  return (
    <SafeAreaProvider initialMetrics={metrics}>
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    </SafeAreaProvider>
  );
}

let shareSpy: jest.SpyInstance;

beforeEach(() => {
  jest.clearAllMocks();
  client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: Infinity } } });
  useSession.setState({ status: 'signed-in', me: me(), authed: async (call) => call(opaque('access')) });
  mocked.issueInvite.mockResolvedValue({ code, expires_at: '2026-12-31T00:00:00Z' });
  shareSpy = jest.spyOn(Share, 'share').mockResolvedValue({ action: 'sharedAction', activityType: undefined });
});

afterEach(() => {
  client.clear();
  shareSpy.mockRestore();
  useSession.setState({ status: 'loading', me: null, authed: realAuthed });
});

describe('InviteEntryScreen', () => {
  checkEachTest();
  it('creates a pact, shows its code once and shares the link', async () => {
    const created = pact();
    mocked.listPacts.mockResolvedValueOnce([]).mockResolvedValue([created]);
    mocked.createPact.mockResolvedValue(created);
    const user = userEvent.setup();
    await render(<InviteEntryScreen />, { wrapper });
    await user.press(await screen.findByRole('button', { name: da.invite.create }));
    await waitFor(() => expect(screen.getByText(code)).toBeTruthy());
    expect(mocked.createPact).toHaveBeenCalledWith('http://api.synthetic.test', opaque('access'), { length_weeks: 4 });
    expect(mocked.issueInvite).toHaveBeenCalledWith('http://api.synthetic.test', opaque('access'), created.id);
    expect(screen.getByText(da.invite.codeOnce)).toBeTruthy();
    await user.press(screen.getByRole('button', { name: da.invite.share }));
    expect(shareSpy).toHaveBeenCalledWith({ message: `Træn sammen med mig på CoTraining: cotraining://i/${code}` });
  });

  it('the code is gone after the screen is left and opened again', async () => {
    mocked.listPacts.mockResolvedValue([pact()]);
    const user = userEvent.setup();
    const first = await render(<InviteEntryScreen />, { wrapper });
    await user.press(await screen.findByRole('button', { name: da.invite.share }));
    await waitFor(() => expect(screen.getByText(code)).toBeTruthy());
    await first.unmount();
    await render(<InviteEntryScreen />, { wrapper });
    await screen.findByRole('button', { name: da.invite.share });
    expect(screen.queryByText(code)).toBeNull();
  });

  it('alone in a pending pact, Share invite issues a new code without a new pact', async () => {
    mocked.listPacts.mockResolvedValue([pact()]);
    await render(<InviteEntryScreen />, { wrapper });
    await userEvent.setup().press(await screen.findByRole('button', { name: da.invite.share }));
    await waitFor(() => expect(screen.getByText(code)).toBeTruthy());
    expect(mocked.createPact).not.toHaveBeenCalled();
  });

  it('with a partner already in the pact, offers no new pact or invite', async () => {
    mocked.listPacts.mockResolvedValue([pact({ members: twoMembers() })]);
    await render(<InviteEntryScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.invite.inPact)).toBeTruthy());
    expect(screen.queryByRole('button', { name: da.invite.create })).toBeNull();
    expect(screen.queryByRole('button', { name: da.invite.share })).toBeNull();
  });

  it('beside a completed pact, offers to create a new one', async () => {
    const done = pact({ id: 'done-1', status: 'completed', members: twoMembers() });
    const created = pact({ id: 'new-1', created_at: '2026-12-20T10:00:00Z' });
    mocked.listPacts.mockResolvedValueOnce([done]).mockResolvedValue([done, created]);
    mocked.createPact.mockResolvedValue(created);
    await render(<InviteEntryScreen />, { wrapper });
    await userEvent.setup().press(await screen.findByRole('button', { name: da.invite.create }));
    await waitFor(() => expect(screen.getByText(code)).toBeTruthy());
    expect(screen.queryByText(da.invite.inPact)).toBeNull();
    expect(mocked.issueInvite).toHaveBeenCalledWith('http://api.synthetic.test', opaque('access'), created.id);
  });

  it('with the profile unread, a partner in the pact still counts: no new invite', async () => {
    useSession.setState({ me: null });
    mocked.listPacts.mockResolvedValue([pact({ members: twoMembers() })]);
    await render(<InviteEntryScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.invite.inPact)).toBeTruthy());
    expect(screen.queryByRole('button', { name: da.invite.share })).toBeNull();
  });

  it('a partner who left leaves me alone: Share invite again', async () => {
    mocked.listPacts.mockResolvedValue([pact({ members: twoMembers({}, { user_id: USER_B, left_at: '2026-12-03T10:00:00Z' }) })]);
    await render(<InviteEntryScreen />, { wrapper });
    expect(await screen.findByRole('button', { name: da.invite.share })).toBeTruthy();
  });

  it.each([`  ${code} `, `cotraining://i/${code}`, `https://links.synthetic.test/i/${code}`])(
    'entering %j opens its preview',
    async (text) => {
      mocked.listPacts.mockResolvedValue([]);
      const user = userEvent.setup();
      await render(<InviteEntryScreen />, { wrapper });
      await user.type(screen.getByLabelText(da.invite.enterLabel), text);
      await user.press(screen.getByRole('button', { name: da.invite.open }));
      expect(mockRouter.push).toHaveBeenCalledWith(`/invite/${code}`);
    },
  );

  it('an input that is no invite says so and goes nowhere', async () => {
    mocked.listPacts.mockResolvedValue([]);
    const user = userEvent.setup();
    await render(<InviteEntryScreen />, { wrapper });
    await user.type(screen.getByLabelText(da.invite.enterLabel), 'not an invite');
    await user.press(screen.getByRole('button', { name: da.invite.open }));
    expect(screen.getByText(da.invite.invalid)).toBeTruthy();
    expect(mockRouter.push).not.toHaveBeenCalled();
  });

  it('offline: a failed create says so, and Retry tries again', async () => {
    mocked.listPacts.mockResolvedValue([]);
    mocked.createPact.mockRejectedValueOnce(new ApiError('network', 'offline')).mockResolvedValue(pact());
    const user = userEvent.setup();
    await render(<InviteEntryScreen />, { wrapper });
    await user.press(await screen.findByRole('button', { name: da.invite.create }));
    await waitFor(() => expect(screen.getByText(da.invite.error.create)).toBeTruthy());
    await user.press(screen.getByRole('button', { name: da.retry }));
    await waitFor(() => expect(screen.getByText(code)).toBeTruthy());
  });

  it('a failed invite says so', async () => {
    mocked.listPacts.mockResolvedValue([pact()]);
    mocked.issueInvite.mockRejectedValue(new ApiError('unavailable', 'x', 503));
    await render(<InviteEntryScreen />, { wrapper });
    await userEvent.setup().press(await screen.findByRole('button', { name: da.invite.share }));
    await waitFor(() => expect(screen.getByText(da.invite.error.issue)).toBeTruthy());
  });

  it('shows a skeleton while the pact is loading, and an error with Retry when it cannot load', async () => {
    // The first load stays pending until the skeleton is seen; a promise rejected up front can settle
    // inside render's act under load, so the skeleton would be gone before the assertion.
    let fail: (e: unknown) => void = () => undefined;
    mocked.listPacts
      .mockImplementationOnce(() => new Promise((_, reject) => { fail = reject; }))
      .mockResolvedValue([]);
    await render(<InviteEntryScreen />, { wrapper });
    expect(screen.getByLabelText(da.loading)).toBeTruthy();
    await act(async () => fail(new ApiError('network', 'offline')));
    await waitFor(() => expect(screen.getByText(da.invite.error.load)).toBeTruthy());
    await act(async () => {
      await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    });
    await waitFor(() => expect(screen.getByRole('button', { name: da.invite.create })).toBeTruthy());
  });

  it('back goes back', async () => {
    mocked.listPacts.mockResolvedValue([]);
    await render(<InviteEntryScreen />, { wrapper });
    await userEvent.setup().press(screen.getByRole('button', { name: da.nav.back }));
    expect(mockRouter.back).toHaveBeenCalled();
  });
});
