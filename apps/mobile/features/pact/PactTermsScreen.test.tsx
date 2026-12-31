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
import { me, opaque, pact, twoMembers } from '../../lib/testing/fixtures';
import PactTermsScreen from './PactTermsScreen';
import { CONSENT_TEXT_VERSION } from './rules';

const mockRouter = { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: jest.fn(() => false) };
jest.mock('expo-router', () => {
  const { Text: RNText } = jest.requireActual('react-native');
  return {
    useRouter: () => mockRouter,
    Redirect: ({ href }: { href: string }) => <RNText testID="redirect">{href}</RNText>,
  };
});
jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/pact', () => ({
  ...jest.requireActual('../../lib/api/pact'),
  listPacts: jest.fn(),
  signPact: jest.fn(),
}));

const mocked = api as jest.Mocked<typeof api>;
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

const SIGNED = '2026-12-02T10:00:00Z';
const unsignedPair = () => pact({ members: twoMembers() });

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

describe('PactTermsScreen (screen 4)', () => {
  checkEachTest();
  it('profile unread, two members: the terms stay, no sign form and no waiting-to-join, Retry reads the profile', async () => {
    const loadMe = jest.fn(async () => ({ ok: true }) as const);
    useSession.setState({ me: null, loadMe });
    mocked.listPacts.mockResolvedValue([unsignedPair()]);
    await render(<PactTermsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('pact-me-unknown')).toBeTruthy());
    expect(screen.getByTestId('pact-terms')).toBeTruthy();
    expect(screen.getByText(da.pactTerms.meUnknown)).toBeTruthy();
    expect(screen.queryByText(da.pactTerms.waitingJoin)).toBeNull();
    expect(screen.queryByTestId('target-1')).toBeNull();
    await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    expect(loadMe).toHaveBeenCalledTimes(1);
  });

  it('shows a skeleton while the pact loads', async () => {
    mocked.listPacts.mockReturnValue(new Promise(() => {}));
    await render(<PactTermsScreen />, { wrapper });
    expect(screen.getByLabelText(da.loading)).toBeTruthy();
  });

  it.each([
    ['da', da, ['Snaps', '2 eller 3, tilfældigt', 'Snaps gemmes i 90 dage.', da.pactTerms.consent]],
    ['en', en, ['Snaps', '2 or 3, random', 'Snaps are kept 90 days.', en.pactTerms.consent]],
  ] as const)('states the Snaps row, the 90-day line, the screenshot line and the receive-consent in %s', async (locale, cat, lines) => {
    await act(async () => {
      await useLocaleStore.getState().setLocale(locale);
    });
    mocked.listPacts.mockResolvedValue([unsignedPair()]);
    await render(<PactTermsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('pact-terms')).toBeTruthy());
    for (const line of lines) expect(screen.getByText(line)).toBeTruthy();
    const screenshot =
      locale === 'da'
        ? 'user-synthetic-b kan tage et skærmbillede af et snap. Del kun det, du er okay med, at user-synthetic-b beholder.'
        : "user-synthetic-b can screenshot a snap. Only share what you'd be fine with user-synthetic-b keeping.";
    expect(screen.getByText(screenshot)).toBeTruthy();
    expect(screen.getByRole('header', { name: cat.pactTerms.title })).toBeTruthy();
  });

  it('offers exactly the targets 1 to 6, none picked, and Sign stays disabled until one is', async () => {
    mocked.listPacts.mockResolvedValue([unsignedPair()]);
    await render(<PactTermsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('target-1')).toBeTruthy());
    for (const n of [1, 2, 3, 4, 5, 6]) {
      expect(screen.getByTestId(`target-${n}`).props.accessibilityState).toEqual({ selected: false });
    }
    expect(screen.queryByTestId('target-0')).toBeNull();
    expect(screen.queryByTestId('target-7')).toBeNull();
    const sign = screen.getByRole('button', { name: da.pactTerms.sign });
    expect(sign.props.accessibilityState).toMatchObject({ disabled: true });
    await userEvent.setup().press(sign);
    expect(mocked.signPact).not.toHaveBeenCalled();
  });

  it('signs with the picked target', async () => {
    const p = unsignedPair();
    mocked.listPacts.mockResolvedValue([p]);
    mocked.signPact.mockResolvedValue(pact({ members: twoMembers({ signed_at: SIGNED, weekly_target: 4 }) }));
    const user = userEvent.setup();
    await render(<PactTermsScreen />, { wrapper });
    await user.press(await screen.findByRole('button', { name: '4 træninger om ugen' }));
    expect(screen.getByTestId('target-4').props.accessibilityState).toEqual({ selected: true });
    mocked.listPacts.mockResolvedValue([pact({ members: twoMembers({ signed_at: SIGNED, weekly_target: 4 }) })]);
    await user.press(screen.getByRole('button', { name: da.pactTerms.sign }));
    // W15a decision 4: the signature carries the receive-consent text version and the language it was read in.
    expect(mocked.signPact).toHaveBeenCalledWith('http://api.synthetic.test', opaque('access'), p.id, {
      weekly_target: 4,
      consent_version: CONSENT_TEXT_VERSION,
      consent_locale: 'da',
    });
    await waitFor(() => expect(screen.getByText('Venter på, at user-synthetic-b skriver under')).toBeTruthy());
  });

  it('a refused signature says so with Retry while the pact still waits for it', async () => {
    mocked.listPacts.mockResolvedValue([unsignedPair()]);
    mocked.signPact.mockRejectedValue(new ApiError('network', 'offline'));
    const user = userEvent.setup();
    await render(<PactTermsScreen />, { wrapper });
    await user.press(await screen.findByTestId('target-2'));
    await user.press(screen.getByRole('button', { name: da.pactTerms.sign }));
    await waitFor(() => expect(screen.getByText(da.pactTerms.signError)).toBeTruthy());
    expect(screen.getByRole('button', { name: da.pactTerms.sign })).toBeTruthy();
  });

  it('alone in the pact: waiting for the partner to join, no Sign', async () => {
    mocked.listPacts.mockResolvedValue([pact()]);
    await render(<PactTermsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.pactTerms.waitingJoin)).toBeTruthy());
    expect(screen.queryByRole('button', { name: da.pactTerms.sign })).toBeNull();
    expect(screen.getByText(/^Din partner kan tage et skærmbillede/)).toBeTruthy();
  });

  it('signed by me only: waiting for the partner to sign', async () => {
    mocked.listPacts.mockResolvedValue([pact({ members: twoMembers({ signed_at: SIGNED, weekly_target: 2 }) })]);
    await render(<PactTermsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText('Venter på, at user-synthetic-b skriver under')).toBeTruthy());
    expect(screen.queryByRole('button', { name: da.pactTerms.sign })).toBeNull();
  });

  it('a nameless partner is "your partner" in the waiting line', async () => {
    mocked.listPacts.mockResolvedValue([pact({ members: twoMembers({ signed_at: SIGNED }, { display_name: null }) })]);
    await render(<PactTermsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText('Venter på, at din partner skriver under')).toBeTruthy());
  });

  it('both signed: the signed line and a key to Today', async () => {
    mocked.listPacts.mockResolvedValue([
      pact({ status: 'active', members: twoMembers({ signed_at: SIGNED }, { signed_at: SIGNED }) }),
    ]);
    await render(<PactTermsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.pactTerms.signed)).toBeTruthy());
    await userEvent.setup().press(screen.getByRole('button', { name: da.pactTerms.toToday }));
    expect(mockRouter.replace).toHaveBeenCalledWith('/');
  });

  it('a failed load says so with Retry', async () => {
    mocked.listPacts.mockRejectedValueOnce(new ApiError('network', 'offline')).mockResolvedValue([unsignedPair()]);
    await render(<PactTermsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.pactTerms.loadError)).toBeTruthy());
    await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    await waitFor(() => expect(screen.getByTestId('pact-terms')).toBeTruthy());
  });

  it('with no pact (it ended meanwhile) it goes back to Today', async () => {
    mocked.listPacts.mockResolvedValue([pact({ status: 'ended' })]);
    await render(<PactTermsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('redirect').props.children).toBe('/'));
  });
});
