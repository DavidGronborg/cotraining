// Screen 21, the pact profile. States per UX-SPEC 5: loading, an error or offline with nothing cached, stale
// over a cached pact, and a missing value that shows its words (never blank, `null`, `undefined` or `NaN`).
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
import PactProfileScreen, { formatDay, pactDays, statusKey } from './PactProfileScreen';
import { PACTS_KEY } from './queries';

jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/pact', () => ({ ...jest.requireActual('../../lib/api/pact'), listPacts: jest.fn() }));

const mockedList = listPacts as jest.MockedFunction<typeof listPacts>;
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

/** Every text in the rendered tree, joined: a field rendered from a missing value would show here. */
function allText(): string {
  const out: string[] = [];
  const walk = (node: unknown): void => {
    if (typeof node === 'string') out.push(node);
    else if (Array.isArray(node)) node.forEach(walk);
    else if (node !== null && typeof node === 'object' && 'children' in node) walk((node as { children: unknown }).children);
  };
  walk(screen.toJSON());
  return out.join(' | ');
}

beforeEach(() => {
  jest.clearAllMocks();
  client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: Infinity } } });
  useSession.setState({ status: 'signed-in', me: me(), authed: async (call) => call(opaque('access')) });
});

afterEach(async () => {
  client.clear();
  useSession.setState({ status: 'loading', me: null, authed: realAuthed });
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('the pact profile (screen 21)', () => {
  it('shows a skeleton of both people while loading', async () => {
    mockedList.mockReturnValue(new Promise(() => {}));
    await render(<PactProfileScreen />, { wrapper });
    expect(screen.getByLabelText(da.loading)).toBeTruthy();
    expect(screen.getByRole('header', { name: da.pactProfile.title })).toBeTruthy();
  });

  it('with nothing cached, an error says so and Retry reads the list again', async () => {
    mockedList.mockRejectedValue(new ApiError('http', 'synthetic failure', 500));
    await render(<PactProfileScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('pact-profile-error')).toBeTruthy());
    expect(screen.getByText(da.pactProfile.loadError)).toBeTruthy();
    mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers() })]);
    await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    await waitFor(() => expect(screen.getByTestId('pact-profile')).toBeTruthy());
  });

  it('offline with nothing cached says the pact shows when back', async () => {
    mockedList.mockRejectedValue(new ApiError('network', 'no answer'));
    await render(<PactProfileScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('pact-profile-offline')).toBeTruthy());
    expect(screen.getByText(da.pactProfile.offline)).toBeTruthy();
    expect(screen.getByRole('button', { name: da.retry })).toBeTruthy();
  });

  it('with no pact (a race with the guard) says so and offers nothing', async () => {
    mockedList.mockResolvedValue([]);
    await render(<PactProfileScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('pact-profile-none')).toBeTruthy());
    expect(screen.queryAllByRole('button')).toHaveLength(0);
    expect(screen.queryByTestId('cast')).toBeNull();
  });

  it('an active pact shows both people, both targets, status, length, dates, forfeit and the band', async () => {
    mockedList.mockResolvedValue([
      pact({
        status: 'active',
        starts_on: '2026-12-07',
        ends_at: '2027-01-03T23:00:00Z',
        forfeit_text: 'synthetic forfeit: buy the coffee',
        members: twoMembers({ weekly_target: 3 }, { weekly_target: 2 }),
      }),
    ]);
    await render(<PactProfileScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('pact-profile')).toBeTruthy());
    expect(screen.getByTestId('cast')).toBeTruthy();
    expect(screen.getAllByText('user-synthetic-a').length).toBeGreaterThan(0);
    expect(screen.getAllByText('user-synthetic-b').length).toBeGreaterThan(0);
    expect(screen.getByText('3 træninger om ugen')).toBeTruthy();
    expect(screen.getByText('2 træninger om ugen')).toBeTruthy();
    expect(screen.getByText(da.pactProfile.status.active)).toBeTruthy();
    expect(screen.getByText('4 uger')).toBeTruthy();
    // The first and the last day of the pact: Mon 7 Dec 2026 to Sun 3 Jan 2027 (W6 decision 11).
    expect(screen.getByText('Starter 7.12.2026 · Slutter 3.1.2027')).toBeTruthy();
    expect(screen.getByText('synthetic forfeit: buy the coffee')).toBeTruthy();
    expect(screen.getByTestId('pact-band')).toBeTruthy();
    expect(screen.queryByTestId('streak-chip')).toBeNull();
    // Read-only: no pact actions.
    expect(screen.queryAllByRole('button')).toHaveLength(0);
  });

  it('a missing target, date or forfeit shows its words, never a literal', async () => {
    mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers({ weekly_target: null }, { weekly_target: 1 }) })]);
    await render(<PactProfileScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('pact-profile')).toBeTruthy());
    expect(screen.getByText(da.pactProfile.targetNotSet)).toBeTruthy();
    expect(screen.getByText('1 træning om ugen')).toBeTruthy();
    // "Not set" for the dates and for the forfeit: the same words, twice.
    expect(screen.getAllByText(da.pactProfile.datesNotSet)).toHaveLength(2);
    expect(da.pactProfile.forfeitNotSet).toBe(da.pactProfile.datesNotSet);
    expect(allText()).not.toMatch(/undefined|null|NaN/);
  });

  it('a pending pact with one member says it waits for the partner and shows no band', async () => {
    mockedList.mockResolvedValue([pact()]);
    await render(<PactProfileScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('pact-profile')).toBeTruthy());
    expect(screen.getByText(da.pactTerms.waitingJoin)).toBeTruthy();
    expect(screen.getByText(da.pactProfile.status.pending)).toBeTruthy();
    expect(screen.queryByTestId('pact-band')).toBeNull();
    expect(screen.queryByTestId('streak-chip')).toBeNull();
    expect(allText()).not.toMatch(/undefined|null|NaN/);
  });

  it('with the profile unread, it still names both sides in words', async () => {
    useSession.setState({ me: null });
    mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers() })]);
    await render(<PactProfileScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('pact-profile')).toBeTruthy());
    expect(screen.getAllByText(da.cast.you).length).toBeGreaterThan(0);
    expect(allText()).not.toMatch(/undefined|null|NaN/);
  });

  it('a refresh error over a cached pact keeps it, with the stale line and Retry', async () => {
    const p = pact({ status: 'active', members: twoMembers() });
    client.setQueryData(PACTS_KEY, [p]);
    mockedList.mockRejectedValue(new ApiError('network', 'no answer'));
    await render(<PactProfileScreen />, { wrapper });
    await act(async () => {
      await client.refetchQueries({ queryKey: PACTS_KEY });
    });
    await waitFor(() => expect(screen.getByTestId('pact-profile-stale')).toBeTruthy());
    expect(screen.getByTestId('cast')).toBeTruthy();
    expect(screen.getByText(da.today.refreshError)).toBeTruthy();
    expect(screen.getByText(/^Sidst opdateret \d{2}[.:]\d{2}$/)).toBeTruthy();
    const calls = mockedList.mock.calls.length;
    mockedList.mockResolvedValue([p]);
    await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    await waitFor(() => expect(screen.queryByTestId('pact-profile-stale')).toBeNull());
    expect(mockedList.mock.calls.length).toBeGreaterThan(calls);
    expect(screen.getByTestId('cast')).toBeTruthy();
  });

  it.each([
    ['pending', da.pactProfile.status.pending],
    ['active', da.pactProfile.status.active],
    ['paused', da.pactProfile.status.paused],
    ['completed', da.pactProfile.status.completed],
  ])('status %s reads in words', async (status, words) => {
    mockedList.mockResolvedValue([pact({ status, members: twoMembers() })]);
    await render(<PactProfileScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(words)).toBeTruthy());
    expect(allText()).not.toMatch(/pactProfile\./);
  });

  // The pacts list drops an ended or unknown pact (no pact, AC-8.5), so those two are checked on the mapping.
  it('maps ended and any unknown status to words, never a raw key', () => {
    expect(statusKey('ended')).toBe('pactProfile.status.ended');
    expect(statusKey('synthetic-unknown')).toBe('pactProfile.status.unknown');
    expect(da.pactProfile.status.ended).toBeTruthy();
    expect(en.pactProfile.status.unknown).toBeTruthy();
  });

  // Jest cannot change the process zone, so the zone-free reading is pinned on its two halves: the days come from
  // the date string's parts, and the formatter reads them in UTC, never in the device zone.
  it('reads the start as a calendar day, the same on a device in any zone', () => {
    expect(pactDays({ starts_on: '2026-12-07', ends_at: '2027-01-03T23:00:00Z', length_weeks: 4, timezone: 'Europe/Copenhagen' })).toEqual({
      first: { y: 2026, m: 12, d: 7 },
      last: { y: 2027, m: 1, d: 3 },
    });
    const spy = jest.spyOn(Date.prototype, 'toLocaleDateString');
    try {
      expect(formatDay({ y: 2026, m: 12, d: 7 }, 'en-US')).toBe('12/7/2026');
      expect(spy).toHaveBeenCalledWith('en-US', { timeZone: 'UTC' });
      expect((spy.mock.contexts[0] as Date).toISOString()).toBe('2026-12-07T00:00:00.000Z');
    } finally {
      spy.mockRestore();
    }
  });

  it('without a start, the last day is the day before the end instant in the pact zone', () => {
    // Local midnight 4 Jan 2027 in New York is 05:00Z; its last day is 3 Jan.
    expect(pactDays({ starts_on: null, ends_at: '2027-01-04T05:00:00Z', length_weeks: 4, timezone: 'America/New_York' })).toEqual({
      first: null,
      last: { y: 2027, m: 1, d: 3 },
    });
    // An unreadable zone or instant shows no end rather than a wrong one.
    expect(pactDays({ starts_on: null, ends_at: '2027-01-04T05:00:00Z', length_weeks: 4, timezone: 'Synthetic/Nowhere' }).last).toBeNull();
    expect(pactDays({ starts_on: null, ends_at: 'not a time', length_weeks: 4, timezone: 'UTC' }).last).toBeNull();
  });

  it('reads in English too', async () => {
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers({ weekly_target: 1 }, { weekly_target: 4 }) })]);
    await render(<PactProfileScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('pact-profile')).toBeTruthy());
    expect(screen.getByRole('header', { name: en.pactProfile.title })).toBeTruthy();
    expect(screen.getByText('1 session a week')).toBeTruthy();
    expect(screen.getByText('4 sessions a week')).toBeTruthy();
    expect(screen.getByText('4 weeks')).toBeTruthy();
    expect(screen.getByText(en.pactProfile.status.active)).toBeTruthy();
  });

  it('shows the dates in English as the same days', async () => {
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    mockedList.mockResolvedValue([
      pact({ status: 'active', starts_on: '2026-12-07', ends_at: '2027-01-03T23:00:00Z', members: twoMembers() }),
    ]);
    await render(<PactProfileScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('pact-profile')).toBeTruthy());
    expect(screen.getByText(`Starts ${formatDay({ y: 2026, m: 12, d: 7 }, 'en')} · Ends ${formatDay({ y: 2027, m: 1, d: 3 }, 'en')}`)).toBeTruthy();
  });
});
