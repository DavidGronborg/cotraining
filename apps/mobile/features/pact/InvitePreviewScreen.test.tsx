import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { checkEachTest } from '../../lib/testing/a11y';
import { ApiError } from '../../lib/api/http';
import * as api from '../../lib/api/pact';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { usePendingInvite } from '../../lib/pact/pending-invite';
import { invitePreview, me, member, opaque, pact, twoMembers, USER_B } from '../../lib/testing/fixtures';
import InvitePreviewScreen from './InvitePreviewScreen';

const mockRouter = { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: jest.fn(() => false) };
const mockParams: { code?: string } = {};
jest.mock('expo-router', () => {
  const { Text: RNText } = jest.requireActual('react-native');
  return {
    useRouter: () => mockRouter,
    useLocalSearchParams: () => mockParams,
    Redirect: ({ href }: { href: string }) => <RNText testID="redirect">{href}</RNText>,
  };
});
jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/pact', () => ({
  ...jest.requireActual('../../lib/api/pact'),
  listPacts: jest.fn(),
  previewInvite: jest.fn(),
  acceptInvite: jest.fn(),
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

beforeEach(() => {
  jest.clearAllMocks();
  mockParams.code = code;
  // retryDelay 0: the preview's own retry rule runs, without the real back-off (seconds) under load.
  client = new QueryClient({ defaultOptions: { queries: { retry: false, retryDelay: 0, gcTime: Infinity } } });
  useSession.setState({ status: 'signed-in', me: me(), authed: async (call) => call(opaque('access')) });
  mocked.listPacts.mockResolvedValue([]);
});

afterEach(() => {
  client.clear();
  usePendingInvite.getState().clear();
  useSession.setState({ status: 'loading', me: null, authed: realAuthed });
});

describe('InvitePreviewScreen (screen 3)', () => {
  checkEachTest();
  it('shows a skeleton of the inviter card while loading', async () => {
    mocked.previewInvite.mockReturnValue(new Promise(() => {}));
    await render(<InvitePreviewScreen />, { wrapper });
    expect(screen.getByLabelText(da.loading)).toBeTruthy();
    expect(mocked.previewInvite).toHaveBeenCalledWith('http://api.synthetic.test', code);
  });

  it('shows the inviter, the reliability out of the scale and the terms', async () => {
    mocked.previewInvite.mockResolvedValue(invitePreview({ terms: { length_weeks: 4, forfeit_text: 'synthetic forfeit' } }));
    await render(<InvitePreviewScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText('user-synthetic-b')).toBeTruthy());
    expect(screen.getByText('Pålidelighed: 87 af 100')).toBeTruthy();
    expect(screen.getByText('Længde: 4 uger')).toBeTruthy();
    expect(screen.getByText('Konsekvens: synthetic forfeit')).toBeTruthy();
    expect(screen.getByRole('button', { name: da.invite.preview.accept })).toBeTruthy();
  });

  it('a missing inviter name reads "Not set", and no forfeit says so', async () => {
    mocked.previewInvite.mockResolvedValue(invitePreview({ inviter_display_name: null }));
    await render(<InvitePreviewScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.invite.preview.notSet)).toBeTruthy());
    expect(screen.getByText(da.invite.preview.noForfeit)).toBeTruthy();
  });

  it('an expired, used or unknown code says so, with no name and no Accept', async () => {
    mocked.previewInvite.mockRejectedValue(new ApiError('not-found', 'x', 404));
    await render(<InvitePreviewScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.invite.preview.expired)).toBeTruthy());
    expect(screen.queryByText('user-synthetic-b')).toBeNull();
    expect(screen.queryByRole('button', { name: da.invite.preview.accept })).toBeNull();
  });

  it.each([
    ['a 404', new ApiError('not-found', 'x', 404)],
    ['a 409', new ApiError('http', 'x', 409)],
  ])('conflict: %s on Accept shows the expired words and never who used it', async (_what, err) => {
    mocked.previewInvite.mockResolvedValue(invitePreview());
    mocked.acceptInvite.mockRejectedValue(err);
    await render(<InvitePreviewScreen />, { wrapper });
    await userEvent.setup().press(await screen.findByRole('button', { name: da.invite.preview.accept }));
    await waitFor(() => expect(screen.getByText(da.invite.preview.expired)).toBeTruthy());
    expect(screen.queryByText('user-synthetic-b')).toBeNull();
    expect(screen.queryByText('user-synthetic-a')).toBeNull();
  });

  it('offline: a failed load says so after the retries, and Retry reads again', async () => {
    const offline = new ApiError('network', 'offline');
    // The app retries a network failure twice before the error shows (the test client sets no back-off).
    mocked.previewInvite
      .mockRejectedValueOnce(offline)
      .mockRejectedValueOnce(offline)
      .mockRejectedValueOnce(offline)
      .mockResolvedValue(invitePreview());
    await render(<InvitePreviewScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.invite.preview.error)).toBeTruthy());
    expect(mocked.previewInvite).toHaveBeenCalledTimes(3);
    await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    await waitFor(() => expect(screen.getByText('user-synthetic-b')).toBeTruthy());
  });

  it('too many previews says so', async () => {
    mocked.previewInvite.mockRejectedValue(new ApiError('http', 'x', 429));
    await render(<InvitePreviewScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.invite.preview.tooMany)).toBeTruthy());
  });

  it('Accept joins and opens the terms once the pact is in the list', async () => {
    const joined = pact({ members: twoMembers() });
    mocked.previewInvite.mockResolvedValue(invitePreview());
    mocked.acceptInvite.mockResolvedValue(joined);
    await render(<InvitePreviewScreen />, { wrapper });
    mocked.listPacts.mockResolvedValue([joined]);
    await userEvent.setup().press(await screen.findByRole('button', { name: da.invite.preview.accept }));
    await waitFor(() => expect(screen.getByTestId('redirect')).toBeTruthy());
    expect(screen.getByTestId('redirect').props.children).toBe('/pact/terms');
    expect(mocked.acceptInvite).toHaveBeenCalledWith('http://api.synthetic.test', opaque('access'), code);
  });

  it('Accept beside an older pact waits for the joined pact, not the old one', async () => {
    const own = pact({ id: 'own-1', created_at: '2026-12-01T10:00:00Z' });
    const joined = pact({
      id: 'joined-1',
      created_at: '2026-11-20T10:00:00Z',
      created_by: USER_B,
      members: [member({ user_id: USER_B, joined_at: '2026-11-20T10:00:00Z' }), member({ joined_at: '2026-12-05T10:00:00Z' })],
    });
    mocked.listPacts.mockResolvedValue([own]);
    mocked.previewInvite.mockResolvedValue(invitePreview());
    let release: (p: typeof joined) => void = () => undefined;
    mocked.acceptInvite.mockReturnValue(new Promise((r) => (release = r)));
    await render(<InvitePreviewScreen />, { wrapper });
    await userEvent.setup().press(await screen.findByRole('button', { name: da.invite.preview.accept }));
    expect(screen.queryByTestId('redirect')).toBeNull();
    mocked.listPacts.mockResolvedValue([joined, own]); // server order: oldest first
    await act(async () => {
      release(joined);
    });
    await waitFor(() => expect(screen.getByTestId('redirect').props.children).toBe('/pact/terms'));
    expect(client.getQueryData<(typeof joined)[]>(['pacts'])?.map((p) => p.id)).toEqual(['joined-1', 'own-1']);
  });

  it('takes the held code, so the layout does not open it again', async () => {
    usePendingInvite.getState().hold(code);
    mocked.previewInvite.mockReturnValue(new Promise(() => {}));
    await render(<InvitePreviewScreen />, { wrapper });
    expect(usePendingInvite.getState().code).toBeNull();
  });

  it('reads in English', async () => {
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    mocked.previewInvite.mockRejectedValue(new ApiError('not-found', 'x', 404));
    await render(<InvitePreviewScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(en.invite.preview.expired)).toBeTruthy());
    await act(async () => {
      await useLocaleStore.getState().setLocale('da');
    });
  });
});
