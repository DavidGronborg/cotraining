// The verify view for a manual session (screen 17). Holds the task's two screen-level negative controls: the owner
// is never shown Approve or Dispute on their own session (it fails when `canVerify` loses its owner term), and a
// dispute is never sent without a reason (it fails when Send stops going through `canSendDispute`). Also the states
// of UX-SPEC 5: loading, an error with Retry, not found, offline, the already-decided conflict, a stale refresh and
// the profile unread. No case reaches a network: every API module is mocked.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent, waitFor, within } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { AccessibilityInfo, Platform } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { checkEachTest } from '../../lib/testing/a11y';
import * as api from '../../lib/api/checkin';
import { ApiError } from '../../lib/api/http';
import { listPacts } from '../../lib/api/pact';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { me, opaque, pact, session, twoMembers, USER_A, USER_B } from '../../lib/testing/fixtures';
import { sessionKey } from '../checkin/queries';
import { DISPUTE_REASON_MAX_CHARS } from '../checkin/rules';
import { SNAPS_PER_SESSION_MAX, SNAPS_PER_SESSION_MIN } from '../pact/rules';
import { nowMs } from '../plan/clock';
import { slotText } from '../plan/week';
import VerifyScreen from './VerifyScreen';

const mockRouter = { push: jest.fn(), replace: jest.fn(), back: jest.fn() };
let mockParams: { session?: string } = {};
jest.mock('expo-router', () => ({ useRouter: () => mockRouter, useLocalSearchParams: () => mockParams }));
jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/pact', () => ({ ...jest.requireActual('../../lib/api/pact'), listPacts: jest.fn() }));
jest.mock('../../lib/api/checkin', () => ({
  ...jest.requireActual('../../lib/api/checkin'),
  getSession: jest.fn(),
  startSession: jest.fn(),
  endSession: jest.fn(),
  approveSession: jest.fn(),
  disputeSession: jest.fn(),
}));
jest.mock('../plan/clock', () => ({ nowMs: jest.fn() }));

const BASE = 'http://api.synthetic.test';
const TZ = 'Europe/Copenhagen';
const ID = 'synthetic-session-1';
const bearer = opaque('access');
const mocked = api as jest.Mocked<typeof api>;
const mockedList = listPacts as jest.MockedFunction<typeof listPacts>;
const mockedNow = nowMs as jest.MockedFunction<typeof nowMs>;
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

const LOCALES = [
  ['da', da],
  ['en', en],
] as const;

/** The partner's decide clause in each catalogue; the owner's own view never shows it in the snap area. */
const DECIDE = { da: /du bestemmer/i, en: /you decide/i } as const;

async function setLocale(locale: 'da' | 'en') {
  await act(async () => {
    await useLocaleStore.getState().setLocale(locale);
  });
}

async function press(testID: string) {
  await userEvent.setup().press(screen.getByTestId(testID));
}

/** The host types on screen; the snap area's D6 control asks that none is an image (wp8-verify-screen-static). */
function hostTypes(): string[] {
  const out: string[] = [];
  const walk = (n: unknown): void => {
    if (Array.isArray(n)) n.forEach(walk);
    else if (n !== null && typeof n === 'object' && 'type' in n) {
      const node = n as { type: string; children: unknown[] | null };
      out.push(node.type);
      (node.children ?? []).forEach(walk);
    }
  };
  walk(screen.toJSON());
  return out;
}

/** A manual session of the given owner, ended 45 minutes after its start and waiting for the verdict. */
function submitted(owner = USER_B, over: Partial<ReturnType<typeof session>> = {}) {
  return session({
    id: ID,
    user_id: owner,
    status: 'submitted',
    check_in_mode: 'manual',
    slot_start_at: '2027-03-23T07:00:00Z',
    started_at: '2027-03-23T07:05:00Z',
    ended_at: '2027-03-23T07:50:00Z',
    ...over,
  });
}

beforeEach(() => {
  jest.clearAllMocks();
  mockParams = { session: ID };
  // The session query retries a failed read twice (not a 404); no delay here, so an error shows at once.
  client = new QueryClient({ defaultOptions: { queries: { retry: false, retryDelay: 0, gcTime: Infinity } } });
  useSession.setState({ status: 'signed-in', me: me(), authed: async (call) => call(bearer) });
  mockedNow.mockReturnValue(Date.parse('2027-03-23T09:00:00Z'));
  mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers({ weekly_target: 3 }, { weekly_target: 3 }) })]);
  mocked.getSession.mockResolvedValue(submitted());
});

afterEach(async () => {
  client.clear();
  useSession.setState({ status: 'loading', me: null, authed: realAuthed, loadMe: realLoadMe });
  await setLocale('da');
});

describe('verify: negative controls', () => {
  checkEachTest();
  // Negative control 1: the owner is never shown Approve or Dispute on their own session (AC-5.1).
  it.each(LOCALES)('my own submitted session reads as my own, with no Approve and no Dispute (%s)', async (locale, c) => {
    await setLocale(locale);
    mocked.getSession.mockResolvedValue(submitted(USER_A));
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-own')).toBeTruthy());
    expect(screen.getByText(c.verify.ownSession)).toBeTruthy();
    expect(screen.queryByTestId('verify-approve')).toBeNull();
    expect(screen.queryByTestId('verify-dispute')).toBeNull();
    expect(screen.queryByText(c.verify.approve)).toBeNull();
    expect(screen.queryByText(c.verify.dispute)).toBeNull();
  });

  // Rework round 2 (F-M1, F-M2): on my own session the snap area never tells me to decide; my partner does.
  it.each(LOCALES)('my own session’s snap area says no snaps without telling me to decide (%s)', async (locale, c) => {
    await setLocale(locale);
    mocked.getSession.mockResolvedValue(submitted(USER_A));
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-snaps')).toBeTruthy());
    const area = within(screen.getByTestId('verify-snaps'));
    expect(area.queryAllByText(DECIDE[locale])).toEqual([]);
    const empty = c.verify.snaps.emptyOwn
      .replace('{{count}}', '0')
      .replace('{{min}}', String(SNAPS_PER_SESSION_MIN))
      .replace('{{max}}', String(SNAPS_PER_SESSION_MAX));
    expect(area.getByText(empty)).toBeTruthy();
    expect(screen.getByText(c.verify.ownSession)).toBeTruthy();
  });

  // Negative control 2: a dispute is never sent without a reason.
  it.each(['', '   '])('Send with the reason %j sends nothing and says a reason is required', async (reason) => {
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-dispute')).toBeTruthy());
    await press('verify-dispute');
    if (reason.length > 0) await userEvent.setup().type(screen.getByTestId('verify-reason'), reason);
    await press('verify-send-dispute');
    expect(screen.getByText(da.verify.reasonRequired)).toBeTruthy();
    expect(mocked.disputeSession).not.toHaveBeenCalled();
  });

  // D6 (wp8-verify-screen-static): before the gate the snap area loads no image, whatever the session's snap count.
  it.each([0, 2])('loads no image for a session with %d snaps', async (count) => {
    mocked.getSession.mockResolvedValue(submitted(USER_B, { snap_count: count }));
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-snaps')).toBeTruthy());
    const types = hostTypes();
    expect(types.length).toBeGreaterThan(0);
    expect(types.filter((t) => /image/i.test(t))).toEqual([]);
  });
});

describe('verify: my partner’s manual session', () => {
  checkEachTest();
  it.each(LOCALES)('shows the planned and actual times, the minutes, no snaps and when it approves itself (%s)', async (locale, c) => {
    await setLocale(locale);
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify')).toBeTruthy());
    expect(mocked.getSession).toHaveBeenCalledWith(BASE, bearer, ID);
    const at = (iso: string) => slotText(iso, TZ, locale);
    expect(screen.getByText(c.verify.lead.replace('{{name}}', 'user-synthetic-b'))).toBeTruthy();
    expect(screen.getByText(c.verify.planned.replace('{{time}}', at('2027-03-23T07:00:00Z')))).toBeTruthy();
    expect(screen.getByText(c.verify.started.replace('{{time}}', at('2027-03-23T07:05:00Z')))).toBeTruthy();
    expect(screen.getByText(c.verify.ended.replace('{{time}}', at('2027-03-23T07:50:00Z')))).toBeTruthy();
    expect(screen.getByText(c.verify.minutes_other.replace('{{count}}', '45'))).toBeTruthy();
    expect(screen.getByText(c.verify.autoApproves.replace('{{time}}', at('2027-03-24T07:50:00Z')))).toBeTruthy();
    expect(screen.getByText(c.checkin.state.submitted)).toBeTruthy();
    expect(screen.getByTestId('verify-approve')).toBeTruthy();
    expect(screen.getByTestId('verify-dispute')).toBeTruthy();
  });

  // wp8-verify-screen-static: the manual path's snap area says there are no snaps, with the pact's range.
  it.each(LOCALES)('shows the empty snap area with the pact’s snap range, and keeps Approve and Dispute (%s)', async (locale, c) => {
    await setLocale(locale);
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-snaps')).toBeTruthy());
    const empty = c.verify.snaps.empty
      .replace('{{name}}', 'user-synthetic-b')
      .replace('{{count}}', '0')
      .replace('{{min}}', String(SNAPS_PER_SESSION_MIN))
      .replace('{{max}}', String(SNAPS_PER_SESSION_MAX));
    expect(screen.getByText(empty)).toBeTruthy();
    expect(screen.getByText(c.verify.snaps.title)).toBeTruthy();
    expect(screen.getByTestId('verify-approve')).toBeTruthy();
    expect(screen.getByTestId('verify-dispute')).toBeTruthy();
  });

  it('reads counted snaps it cannot show as couldn’t load, and Approve still approves', async () => {
    mocked.getSession.mockResolvedValue(submitted(USER_B, { snap_count: 2 }));
    const approved = submitted(USER_B, { snap_count: 2, status: 'verified', verdict_source: 'partner' });
    mocked.approveSession.mockResolvedValue(approved);
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-snap-2')).toBeTruthy());
    expect(screen.queryByTestId('verify-snap-3')).toBeNull();
    expect(screen.getAllByText(da.verify.snaps.unavailable)).toHaveLength(2);
    expect(screen.queryByTestId('verify-snaps-empty')).toBeNull();
    mocked.getSession.mockResolvedValue(approved);
    await press('verify-approve');
    expect(mocked.approveSession).toHaveBeenCalledWith(BASE, bearer, ID);
    await waitFor(() => expect(screen.getByText(da.verify.done.approved)).toBeTruthy());
  });

  // wp5-rescue-mobile: a rescue row has no label by contract; it reads as a rescue, never a blank line.
  it.each(LOCALES)('my partner’s submitted rescue of my miss reads as a rescue, with Approve (%s)', async (locale, c) => {
    await setLocale(locale);
    mocked.getSession.mockResolvedValue(submitted(USER_B, { label: '', rescue_of: 'synthetic-missed-1' }));
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify')).toBeTruthy());
    expect(screen.getByText(c.rescue.verifyBody)).toBeTruthy();
    expect(screen.getByTestId('verify-approve')).toBeTruthy();
  });

  it('Approve approves it, says so and offers no more keys', async () => {
    const approved = submitted(USER_B, { status: 'verified', verdict_source: 'partner' });
    mocked.approveSession.mockResolvedValue(approved);
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-approve')).toBeTruthy());
    mocked.getSession.mockResolvedValue(approved);
    await press('verify-approve');
    expect(mocked.approveSession).toHaveBeenCalledWith(BASE, bearer, ID);
    await waitFor(() => expect(screen.getByText(da.verify.done.approved)).toBeTruthy());
    expect(screen.getByText(da.checkin.state.approved)).toBeTruthy();
    expect(screen.queryByTestId('verify-approve')).toBeNull();
    expect(screen.queryByTestId('verify-dispute')).toBeNull();
  });

  it('on iOS, speaks the verdict sent once when it appears, and nothing on mount (slice wp8-a11y-pass-1)', async () => {
    const os = jest.replaceProperty(Platform, 'OS', 'ios');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear(); // jest-expo's AccessibilityInfo mock keeps calls from earlier tests
    const approved = submitted(USER_B, { status: 'verified', verdict_source: 'partner' });
    mocked.approveSession.mockResolvedValue(approved);
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-approve')).toBeTruthy());
    expect(announce).not.toHaveBeenCalled();
    mocked.getSession.mockResolvedValue(approved);
    await press('verify-approve');
    await waitFor(() => expect(screen.getByText(da.verify.done.approved)).toBeTruthy());
    expect(announce).toHaveBeenCalledTimes(1);
    expect(announce).toHaveBeenCalledWith(da.verify.done.approved);
    announce.mockRestore();
    os.restore();
  });

  it('Dispute with a reason sends it and shows the disputed state', async () => {
    const disputed = submitted(USER_B, { status: 'disputed', dispute_reason: 'synthetic reason' });
    mocked.disputeSession.mockResolvedValue(disputed);
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-dispute')).toBeTruthy());
    await press('verify-dispute');
    expect(screen.getByTestId('verify-reason').props.maxLength).toBe(DISPUTE_REASON_MAX_CHARS);
    await userEvent.setup().type(screen.getByTestId('verify-reason'), 'synthetic reason');
    mocked.getSession.mockResolvedValue(disputed);
    await press('verify-send-dispute');
    expect(mocked.disputeSession).toHaveBeenCalledWith(BASE, bearer, ID, 'synthetic reason');
    await waitFor(() => expect(screen.getByText(da.verify.done.disputed)).toBeTruthy());
    expect(screen.getByText(da.checkin.state.disputed)).toBeTruthy();
    expect(screen.getByText(da.checkin.disputeReason.replace('{{reason}}', 'synthetic reason'))).toBeTruthy();
  });

  it('Cancel closes the reason field and sends nothing', async () => {
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-dispute')).toBeTruthy());
    await press('verify-dispute');
    await press('verify-cancel');
    expect(screen.queryByTestId('verify-reason')).toBeNull();
    expect(screen.getByTestId('verify-approve')).toBeTruthy();
    expect(mocked.disputeSession).not.toHaveBeenCalled();
  });

  it('an automatically approved session says so and offers no keys', async () => {
    mocked.getSession.mockResolvedValue(submitted(USER_B, { status: 'verified', verdict_source: 'auto' }));
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.checkin.state.autoApproved)).toBeTruthy());
    expect(screen.queryByTestId('verify-approve')).toBeNull();
  });

  it('after the verdict window no keys are offered', async () => {
    mockedNow.mockReturnValue(Date.parse('2027-03-24T07:50:00Z'));
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify')).toBeTruthy());
    expect(screen.queryByTestId('verify-approve')).toBeNull();
  });
});

describe('verify: states (UX-SPEC 5)', () => {
  checkEachTest();
  it('shows a skeleton while the session loads', async () => {
    mocked.getSession.mockReturnValue(new Promise(() => {}));
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-loading')).toBeTruthy());
    expect(screen.getByLabelText(da.loading)).toBeTruthy();
  });

  it.each(LOCALES)('an error with nothing cached says so, and Retry reads again (%s)', async (locale, c) => {
    await setLocale(locale);
    mocked.getSession.mockRejectedValue(new ApiError('http', 'x', 500));
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-error')).toBeTruthy());
    expect(screen.getByText(c.verify.loadError)).toBeTruthy();
    const failed = mocked.getSession.mock.calls.length;
    mocked.getSession.mockResolvedValue(submitted());
    await userEvent.setup().press(screen.getByRole('button', { name: c.retry }));
    await waitFor(() => expect(screen.getByTestId('verify')).toBeTruthy());
    expect(mocked.getSession).toHaveBeenCalledTimes(failed + 1);
  });

  it('offline with nothing cached says so with Retry', async () => {
    mocked.getSession.mockRejectedValue(new ApiError('network', 'offline'));
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-offline')).toBeTruthy());
    expect(screen.getByText(da.verify.offline)).toBeTruthy();
  });

  it('a session that is not there says so, with a key to Today', async () => {
    mocked.getSession.mockRejectedValue(new ApiError('not-found', 'x', 404));
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-not-found')).toBeTruthy());
    expect(screen.getByText(da.verify.notFound)).toBeTruthy();
    await userEvent.setup().press(screen.getByRole('button', { name: da.verify.backToday }));
    expect(mockRouter.replace).toHaveBeenCalledWith('/');
  });

  it('offline on Approve says nothing was sent, and the keys stay', async () => {
    mocked.approveSession.mockRejectedValue(new ApiError('network', 'offline'));
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-approve')).toBeTruthy());
    await press('verify-approve');
    await waitFor(() => expect(screen.getByText(da.checkin.refusal.network)).toBeTruthy());
    expect(screen.getByTestId('verify-approve')).toBeTruthy();
  });

  it.each(['terminal_state', 'illegal_transition', 'window_closed'])(
    'already decided: Approve refused with %s says so and reads the session again',
    async (code) => {
      mocked.approveSession.mockRejectedValue(new ApiError('http', 'x', 409, code));
      await render(<VerifyScreen />, { wrapper });
      await waitFor(() => expect(screen.getByTestId('verify-approve')).toBeTruthy());
      mocked.getSession.mockResolvedValue(submitted(USER_B, { status: 'verified', verdict_source: 'auto' }));
      await press('verify-approve');
      await waitFor(() => expect(screen.getByText(da.verify.alreadyDecided)).toBeTruthy());
      await waitFor(() => expect(screen.getByText(da.checkin.state.autoApproved)).toBeTruthy());
      expect(mocked.getSession).toHaveBeenCalledTimes(2);
      expect(screen.queryByTestId('verify-approve')).toBeNull();
    },
  );

  // Round-2 review, RT7: Dispute shares Approve's already-decided path; the session is read again and the keys go.
  it.each(['terminal_state', 'illegal_transition', 'window_closed'])(
    'already decided: Dispute refused with %s says so and reads the session again',
    async (code) => {
      mocked.disputeSession.mockRejectedValue(new ApiError('http', 'x', 409, code));
      await render(<VerifyScreen />, { wrapper });
      await waitFor(() => expect(screen.getByTestId('verify-dispute')).toBeTruthy());
      mocked.getSession.mockResolvedValue(submitted(USER_B, { status: 'verified', verdict_source: 'partner' }));
      await press('verify-dispute');
      await userEvent.setup().type(screen.getByTestId('verify-reason'), 'synthetic reason');
      await press('verify-send-dispute');
      await waitFor(() => expect(screen.getByText(da.verify.alreadyDecided)).toBeTruthy());
      await waitFor(() => expect(screen.getByText(da.checkin.state.approved)).toBeTruthy());
      expect(mocked.disputeSession).toHaveBeenCalledWith(BASE, bearer, ID, 'synthetic reason');
      expect(mocked.getSession).toHaveBeenCalledTimes(2);
      expect(screen.queryByTestId('verify-dispute')).toBeNull();
      expect(screen.queryByTestId('verify-send-dispute')).toBeNull();
    },
  );

  it('a refusal that is not a decision shows its own words (409 owner_cannot_verify)', async () => {
    mocked.disputeSession.mockRejectedValue(new ApiError('http', 'x', 409, 'owner_cannot_verify'));
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-dispute')).toBeTruthy());
    await press('verify-dispute');
    await userEvent.setup().type(screen.getByTestId('verify-reason'), 'synthetic reason');
    await press('verify-send-dispute');
    await waitFor(() => expect(screen.getByText(da.checkin.refusal.owner_cannot_verify)).toBeTruthy());
  });

  it('a failed refresh keeps the session with the last-updated time', async () => {
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify')).toBeTruthy());
    mocked.getSession.mockRejectedValue(new ApiError('network', 'offline'));
    await act(async () => {
      await client.refetchQueries({ queryKey: sessionKey(ID) });
    });
    await waitFor(() => expect(screen.getByTestId('verify-stale')).toBeTruthy());
    expect(screen.getByText(da.today.refreshError)).toBeTruthy();
    expect(screen.getByTestId('verify-approve')).toBeTruthy();
  });

  it('my profile unread says so with Retry, asks nothing and offers no verdict', async () => {
    const loadMe = jest.fn(async () => ({ ok: true }) as const);
    useSession.setState({ me: null, loadMe });
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-me-unknown')).toBeTruthy());
    expect(screen.getByText(da.pactTerms.meUnknown)).toBeTruthy();
    expect(mocked.getSession).not.toHaveBeenCalled();
    expect(screen.queryByTestId('verify-approve')).toBeNull();
    expect(screen.getAllByRole('button').map((b) => b.props.accessibilityLabel)).toEqual([da.retry]);
    await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    expect(loadMe).toHaveBeenCalledTimes(1);
  });
});

describe('verify: Report on my partner’s session (W10, screen 23)', () => {
  checkEachTest();
  it('offers Report on my partner’s checked-in session', async () => {
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify')).toBeTruthy());
    expect(screen.getByTestId('report-open')).toBeTruthy();
    expect(screen.queryByTestId('block-open')).toBeNull(); // Block lives on the pact profile (plan D6)
  });

  it('never on my own session', async () => {
    mocked.getSession.mockResolvedValue(submitted(USER_A));
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify-own')).toBeTruthy());
    expect(screen.queryByTestId('report-open')).toBeNull();
  });

  it('never before a check-in', async () => {
    mocked.getSession.mockResolvedValue(submitted(USER_B, { status: 'due', started_at: null, ended_at: null }));
    await render(<VerifyScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('verify')).toBeTruthy());
    expect(screen.queryByTestId('report-open')).toBeNull();
  });
});
